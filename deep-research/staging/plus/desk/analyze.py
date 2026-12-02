#!/usr/bin/env python3
"""Deep research+ desk study (11-11): per-run token tables and the Claude cost simulation of the thinking calls.

Input: calls_p5final.jsonl (map_calls.py; our 33 Phase 5 final-setup test runs, metadata + call-site labels only).
Output: per_run.json, summary.json (work folder). Prints the tables used in DESK-COST-1111.md.

Model of a Claude call (all assumptions are in DESK-COST-1111.md):
  input  I = f * Qwen prompt tokens (+ the lead's earlier thinking, which Claude keeps in the history: o * R)
  output O = o * Qwen completion tokens (Qwen's completion includes its reasoning)
  bounds: low f=1.0, o=0.5; high f=1.3, o=1.0
Caching (API mechanics): a request reads the previous request's input prefix of the same conversation when the
history was only appended to, the tool list is unchanged and the previous request (or a keep-alive) STARTED within the
TTL; the rest of the input is written (write price). The output of turn k is input (a write) on turn k+1. After a
history rewrite (compaction) only the head (system + tools + task, a breakpoint there) can be read. One-shot calls
(report / verify / checks / lead compaction) cache only the prefix they share with the previous call of the same site
(a breakpoint at the end of that shared part) when it is >= 512 tokens; the rest is plain input.
"""
from __future__ import annotations

import json
import math
import statistics
from collections import defaultdict
from pathlib import Path

OUT = Path(__file__).resolve().parent
RUNS_DIR = Path("/home/USER/ai/deep-research/results/bench2/runs")
ROWS = [json.loads(l) for l in (OUT / "calls_p5final.jsonl").open()]

PRICES = {   # $ per MTok
    "opus55": {"in": 4.0, "out": 20.0, "read": 0.20, "w5m": 5.0, "w1h": 8.0},
    "fable52": {"in": 8.0, "out": 40.0, "read": 0.20, "w5m": 10.0, "w1h": 16.0},
}
BOUNDS = {"low": (1.0, 0.5), "high": (1.3, 1.0)}
TTL = {"5m": 300.0, "1h": 3600.0}
MIN_CACHE = 512
PING_EVERY = 270.0          # keep-alive: re-send the last request with max_tokens 0 every 4.5 min while idle
# Qwen's verify completion per prompt token: medium 0.19-0.225 (screen/hard-screen/screen-extra -deep-medium, 10-18/19),
# xhigh 0.59-0.74 (screen-deep, hard-screen-deep, p4base, p4s2, p5final) -> medium/xhigh ~0.31
XSCALE = 0.31

SITE_CLASS = {
    "lead_turn": "lead", "lead_wrapup": "lead", "fallback_synthesis": "lead",
    "sub_turn": "sub", "sub_wrapup": "sub", "extract": "extract",
    "compact_lead": "compact_lead", "compact_sub": "compact_sub",
    "outline": "report", "section": "report", "opening": "report",
    "verify_joint": "verify", "verify_source": "verify", "verify2": "verify",
    "setupcheck": "checks", "critic": "checks", "arith": "checks", "consist": "checks", "consist_focus": "checks",
    "version": "checks", "engine_dirs": "checks", "notyet_find": "checks", "notyet_judge": "checks",
    "tried_map": "checks", "tried_merge": "checks",
}
THINKING = ("lead", "compact_lead", "report", "verify", "checks")
READING = ("sub", "extract", "compact_sub")


def u(r, k):
    us = r.get("usage") or {}
    if k == "cached":
        return (us.get("prompt_tokens_details") or {}).get("cached_tokens") or 0
    return us.get(k) or 0


def pct(xs, p):
    xs = sorted(xs)
    if not xs:
        return None
    i = (len(xs) - 1) * p
    lo, hi = math.floor(i), math.ceil(i)
    return xs[lo] + (xs[hi] - xs[lo]) * (i - lo)


def reasoning_tokens(r):
    """Qwen completion tokens that were reasoning (char share of reasoning vs answer + tool-call arguments)."""
    rc, cc, tc = r.get("reasoning_chars") or 0, r.get("content_chars") or 0, r.get("tc_arg_chars") or 0
    tot = rc + cc + tc
    return u(r, "completion_tokens") * rc / tot if tot else 0.0


# ---------------------------------------------------------------------------------------------------------------------
def lead_sim(turns, price, f, o, cache, wrapup_keeps_tools=False, nocompact=False, out_in_prefix=False,
             keep_thinking=True):
    """Cost ($) of one lead conversation. cache: None | '5m' | '1h' | '5m+ping'. Returns (cost, detail)."""
    ttl = TTL.get((cache or "").split("+")[0], 0.0)
    ping = cache == "5m+ping"
    wkey = "w1h" if cache == "1h" else "w5m"
    cost = 0.0
    det = {"in": 0.0, "out": 0.0, "read": 0.0, "write": 0.0, "pings": 0, "ping_cost": 0.0, "misses_ttl": 0,
           "misses_rewrite": 0, "misses_tools": 0, "max_input": 0.0}
    prev_I = prev_O = None
    prev_t = None
    head = None
    carry = 0.0                  # earlier thinking kept in the history (Claude keeps thinking blocks)
    U = None                     # uncompacted history size (nocompact variant), Qwen tokens
    for k, r in enumerate(turns):
        Q = u(r, "prompt_tokens")
        C = u(r, "completion_tokens")
        R = reasoning_tokens(r)
        intact = bool(r.get("prev_all_prefix")) if k else False
        tools_same = bool(r.get("tools_same")) if k else True
        if r["site"] == "lead_wrapup" and wrapup_keeps_tools:
            tools_same = True
        if nocompact:
            if k == 0:
                U = Q
            elif intact:
                U += Q - u(turns[k - 1], "prompt_tokens")
            else:                    # rewrite: add what this request adds (new messages, not the notes)
                U += Q * (r.get("new_chars") or 0) / max(1, r.get("ser_chars") or 1)
            Qe, intact = U, True
        else:
            Qe = Q
            if k and not intact:
                carry = 0.0          # compaction re-renders the history: earlier thinking is gone
        I = f * Qe + o * carry
        O = o * C
        if k == 0:
            head = f * Q             # system + tools + task
        det["max_input"] = max(det["max_input"], I)
        if cache is None:
            cost += I * price["in"] / 1e6 + O * price["out"] / 1e6
            det["in"] += I
        else:
            cached = 0.0
            if k:
                gap = r["t0"] - prev_t
                alive = gap <= ttl
                if not alive and ping and intact and tools_same:
                    n = int((gap - 1e-9) // PING_EVERY)
                    pc = n * prev_I * price["read"] / 1e6
                    miss_c = prev_I * (price[wkey] - price["read"]) / 1e6
                    if pc < miss_c:
                        cost += pc
                        det["pings"] += n
                        det["ping_cost"] += pc
                        alive = True
                if not tools_same:
                    det["misses_tools"] += 1
                elif not alive:
                    det["misses_ttl"] += 1
                elif intact:
                    cached = min(prev_I + (prev_O if out_in_prefix else 0.0), I)
                else:
                    det["misses_rewrite"] += 1
                    cached = head if head >= MIN_CACHE else 0.0
            if cached < MIN_CACHE:
                cached = 0.0
            wr = I - cached
            cost += cached * price["read"] / 1e6 + wr * price[wkey] / 1e6 + O * price["out"] / 1e6
            det["read"] += cached
            det["write"] += wr
        det["out"] += O
        carry += R if keep_thinking else 0.0
        prev_I, prev_t, prev_O = I, r["t0"], O
    return cost, det


def oneshot_sim(calls, price, f, o, cache, xscale=1.0):
    """Cost of one-shot calls of ONE site in one run (time order). xscale: factor on the completion of calls that ran
    at xhigh on Qwen (the 'Opus at medium' sensitivity: Qwen's own medium/xhigh completion ratio on verify calls)."""
    ttl = TTL.get((cache or "").split("+")[0], 0.0)
    wkey = "w1h" if cache == "1h" else "w5m"
    cost = 0.0
    S = []
    for r in calls:
        Q = u(r, "prompt_tokens")
        lc = r.get("lcp_site_chars")
        S.append(f * Q * lc / max(1, r.get("text_chars") or 1) if lc is not None else None)
    if S and S[0] is None:
        S[0] = S[1] if len(S) > 1 and S[1] is not None else 0.0
    touch = None
    for i, r in enumerate(calls):
        I = f * u(r, "prompt_tokens")
        O = o * u(r, "completion_tokens") * (xscale if r.get("req_effort") == "xhigh" else 1.0)
        s = min(S[i] or 0.0, I)
        if cache is None or s < MIN_CACHE:
            cost += I * price["in"] / 1e6
        else:
            if i and touch is not None and r["t0"] - touch <= ttl:
                cost += s * price["read"] / 1e6 + (I - s) * price["in"] / 1e6
            else:
                cost += s * price[wkey] / 1e6 + (I - s) * price["in"] / 1e6
            touch = r["t0"]
        cost += O * price["out"] / 1e6
    return cost


def run_costs(rows, model, bound, cache, compact_lead_thinking=True, wrapup_keeps_tools=False, nocompact=False,
              xscale=1.0, checks_thinking=True):
    price = PRICES[model]
    f, o = BOUNDS[bound]
    lead = sorted([r for r in rows if SITE_CLASS.get(r["site"]) == "lead"], key=lambda r: r["t0"])
    out = {}
    lc, ld = lead_sim(lead, price, f, o, cache, wrapup_keeps_tools, nocompact)
    out["lead"] = lc
    by_site = defaultdict(list)
    for r in sorted(rows, key=lambda r: r["t0"]):
        cl = SITE_CLASS.get(r["site"])
        if cl in ("report", "verify") or (cl == "checks" and checks_thinking) or \
                (cl == "compact_lead" and compact_lead_thinking and not nocompact):
            by_site[r["site"]].append(r)
    for site, calls in by_site.items():
        cl = SITE_CLASS[site]
        out[cl] = out.get(cl, 0.0) + oneshot_sim(calls, price, f, o, cache, xscale)
    out["total"] = sum(v for k, v in out.items())
    return out, ld


# ---------------------------------------------------------------------------------------------------------------------
def main():
    runs = defaultdict(list)
    for r in ROWS:
        runs[r["run"]].append(r)
    per_run = []
    all_gaps = []          # (gap_s, prev_prefix_qwen_tokens, run, kind, compaction_in_gap)
    for name in sorted(runs):
        rs = sorted(runs[name], key=lambda r: r["t0"])
        kind = rs[0]["kind"]
        rec = {"run": name, "kind": kind, "budget_min": rs[0]["budget_min"],
               "span_min": round((max(r.get("t_end") or r["t0"] for r in rs) - rs[0]["t0"]) / 60, 1)}
        cls_tab = {}
        for cl in THINKING + READING:
            sel = [r for r in rs if SITE_CLASS.get(r["site"]) == cl]
            cls_tab[cl] = {"calls": len(sel), "prompt": sum(u(r, "prompt_tokens") for r in sel),
                           "completion": sum(u(r, "completion_tokens") for r in sel),
                           "strata_cached": sum(u(r, "cached") for r in sel),
                           "prompt_chars": sum(r.get("prompt_chars") or 0 for r in sel),
                           "max_prompt": max([u(r, "prompt_tokens") for r in sel], default=0),
                           "max_completion": max([u(r, "completion_tokens") for r in sel], default=0)}
        rec["by_class"] = cls_tab
        for grp, members in (("thinking", THINKING), ("reading", READING)):
            rec[grp] = {k: sum(cls_tab[c][k] for c in members) for k in ("calls", "prompt", "completion",
                                                                          "strata_cached")}
        lead = [r for r in rs if SITE_CLASS.get(r["site"]) == "lead"]
        rec["lead_turns"] = sum(1 for r in lead if r["site"] == "lead_turn")
        rec["lead_wrapups"] = sum(1 for r in lead if r["site"] == "lead_wrapup")
        gaps = []
        comp_t = [r["t0"] for r in rs if r["site"] == "compact_lead"]
        for a, b in zip(lead, lead[1:]):
            g = b["t0"] - a["t0"]
            cin = any(a["t0"] < t < b["t0"] for t in comp_t)
            gaps.append(round(g, 1))
            all_gaps.append((g, u(a, "prompt_tokens"), name, kind, cin, bool(b.get("prev_all_prefix"))))
        rec["lead_gaps_s"] = gaps
        rec["lead_rewrites"] = sum(1 for r in lead[1:] if not r.get("prev_all_prefix"))
        comps = []
        for r in [r for r in rs if r["site"] == "compact_lead"]:
            before = [x for x in lead if x["t0"] < r["t0"]]
            after = [x for x in lead if x["t0"] > r["t0"]]
            comps.append({"t_min": round((r["t0"] - rs[0]["t0"]) / 60, 1),
                          "lead_prompt_before": u(before[-1], "prompt_tokens") if before else None,
                          "lead_prompt_after": u(after[0], "prompt_tokens") if after else None,
                          "compact_prompt": u(r, "prompt_tokens"), "compact_completion": u(r, "completion_tokens")})
        rec["lead_compactions"] = comps
        rec["sub_compactions"] = sum(1 for r in rs if r["site"] == "compact_sub")
        rec["subagents"] = len({r["conv"] for r in rs if SITE_CLASS.get(r["site"]) == "sub"})
        rec["report_calls"] = {s: sum(1 for r in rs if r["site"] == s) for s in ("outline", "section", "opening")}
        rec["verify_calls"] = sum(1 for r in rs if SITE_CLASS.get(r["site"]) == "verify")
        rec["checks_calls"] = {s: sum(1 for r in rs if r["site"] == s) for s in
                               sorted({r["site"] for r in rs if SITE_CLASS.get(r["site"]) == "checks"})}
        # costs
        costs = {}
        for model in PRICES:
            for bound in BOUNDS:
                for cache in (None, "5m", "1h", "5m+ping"):
                    c, ld = run_costs(rs, model, bound, cache)
                    costs[f"{model}|{bound}|{cache or 'none'}"] = {k: round(v, 4) for k, v in c.items()}
                    if model == "opus55":
                        rec.setdefault("lead_cache_detail", {})[f"{bound}|{cache or 'none'}"] = {
                            k: (round(v, 4) if k == "ping_cost" else round(v) if isinstance(v, float) else v)
                            for k, v in ld.items()}
                # variants (Opus / Fable, 5m and 1h): wrap-up keeps its tools; no lead compaction (1M context)
                for cache in ("5m", "1h"):
                    c, _ = run_costs(rs, model, bound, cache, wrapup_keeps_tools=True)
                    costs[f"{model}|{bound}|{cache}|wrapup_tools"] = {k: round(v, 4) for k, v in c.items()}
                    c, ld = run_costs(rs, model, bound, cache, wrapup_keeps_tools=True, nocompact=True)
                    costs[f"{model}|{bound}|{cache}|nocompact"] = {k: round(v, 4) for k, v in c.items()}
                    if model == "opus55" and bound == "high":
                        rec[f"nocompact_max_lead_input_{cache}"] = round(ld["max_input"])
                c, _ = run_costs(rs, model, bound, "5m", compact_lead_thinking=False)
                costs[f"{model}|{bound}|5m|compact_lead_on_qwen"] = {k: round(v, 4) for k, v in c.items()}
                c, _ = run_costs(rs, model, bound, "5m", checks_thinking=False)
                costs[f"{model}|{bound}|5m|checks_on_qwen"] = {k: round(v, 4) for k, v in c.items()}
                # verify + checks on Claude at medium effort: their Qwen xhigh completions scaled by XSCALE
                for cache in (None, "5m", "1h"):
                    c, _ = run_costs(rs, model, bound, cache, xscale=XSCALE)
                    costs[f"{model}|{bound}|{cache or 'none'}|vmed"] = {k: round(v, 4) for k, v in c.items()}
                # the lean build: 5m TTL, wrap-up keeps its tools, verify/checks at medium; with / without compaction
                c, _ = run_costs(rs, model, bound, "5m", wrapup_keeps_tools=True, xscale=XSCALE)
                costs[f"{model}|{bound}|5m|lean"] = {k: round(v, 4) for k, v in c.items()}
                c, _ = run_costs(rs, model, bound, "5m", wrapup_keeps_tools=True, xscale=XSCALE, nocompact=True)
                costs[f"{model}|{bound}|5m|lean_nocompact"] = {k: round(v, 4) for k, v in c.items()}
        rec["cost"] = costs
        # lead-only sensitivities (Opus): the brief's prefix rule (previous prompt + its output cached), no thinking kept
        lead_sorted = sorted(lead, key=lambda r: r["t0"])
        sens = {}
        for bound in BOUNDS:
            f_, o_ = BOUNDS[bound]
            for cache in ("5m", "1h"):
                sens[f"{bound}|{cache}|api"] = round(lead_sim(lead_sorted, PRICES["opus55"], f_, o_, cache)[0], 4)
                sens[f"{bound}|{cache}|out_in_prefix"] = round(lead_sim(lead_sorted, PRICES["opus55"], f_, o_, cache,
                                                                        out_in_prefix=True)[0], 4)
                sens[f"{bound}|{cache}|no_thinking_kept"] = round(lead_sim(lead_sorted, PRICES["opus55"], f_, o_, cache,
                                                                           keep_thinking=False)[0], 4)
        rec["lead_sensitivity_opus"] = sens
        # the citation check at its cap: runs whose check the Qwen time plan cut (stats.json) scaled to 120 claims
        try:
            st_ = json.loads((RUNS_DIR / name / "deep" / "stats.json").read_text())
            claims, total = st_.get("claims") or 0, st_.get("claims_total") or 0
        except (OSError, ValueError):
            claims = total = 0
        rec["claims_checked"], rec["claims_total"] = claims, total
        rec["verify_cap_factor"] = round(min(120, total) / claims, 3) if claims else 1.0
        for k in ("opus55|low|5m", "opus55|high|5m", "opus55|low|5m|vmed", "opus55|high|5m|vmed",
                  "fable52|low|5m", "fable52|high|5m"):
            c = dict(costs[k])
            extra = c.get("verify", 0.0) * (rec["verify_cap_factor"] - 1)
            c["verify"] = round(c.get("verify", 0.0) + extra, 4)
            c["total"] = round(c["total"] + extra, 4)
            costs[k + "|cap120"] = c
        # large thinking calls
        th = [r for r in rs if SITE_CLASS.get(r["site"]) in THINKING]
        rec["thinking_over_100k_qwen"] = sum(1 for r in th if u(r, "prompt_tokens") > 100_000)
        rec["thinking_over_100k_claude_high"] = sum(1 for r in th if 1.3 * u(r, "prompt_tokens") > 100_000)
        big = max(th, key=lambda r: u(r, "prompt_tokens"))
        rec["largest_thinking_call"] = {"site": big["site"], "prompt": u(big, "prompt_tokens"),
                                        "completion": u(big, "completion_tokens"), "max_tokens": big.get("max_tokens")}
        rec["chars_per_qwen_token"] = {cl: round(cls_tab[cl]["prompt_chars"] / cls_tab[cl]["prompt"], 2)
                                       for cl in THINKING if cls_tab[cl]["prompt"]}
        per_run.append(rec)
    (OUT / "per_run.json").write_text(json.dumps(per_run, indent=1))

    # ---- summary -----------------------------------------------------------------------------------------------------
    S = {}
    groups = {"all": per_run, "open": [r for r in per_run if r["kind"] == "open"],
              "checkable": [r for r in per_run if r["kind"] == "checkable"]}
    keys = sorted(per_run[0]["cost"])
    S["cost"] = {}
    for g, rr in groups.items():
        S["cost"][g] = {}
        for k in keys:
            v = [r["cost"][k]["total"] for r in rr]
            S["cost"][g][k] = {"n": len(v), "median": round(statistics.median(v), 2), "mean": round(sum(v) / len(v), 2),
                               "min": round(min(v), 2), "p25": round(pct(v, .25), 2), "p75": round(pct(v, .75), 2),
                               "max": round(max(v), 2), "share_under_4": round(sum(1 for x in v if x < 4) / len(v), 3),
                               "runs_per_50_median": round(50 / statistics.median(v), 1),
                               "runs_per_50_mean": round(50 / (sum(v) / len(v)), 1)}
    # class split of the cost (median over runs) for opus 5m
    S["cost_split"] = {}
    for g, rr in groups.items():
        for k in ("opus55|low|5m", "opus55|high|5m", "opus55|low|none", "opus55|high|none"):
            S["cost_split"][f"{g}|{k}"] = {cl: round(statistics.median([r["cost"][k].get(cl, 0) for r in rr]), 3)
                                           for cl in THINKING + ("total",)}
    # gaps
    gs = [g for g, *_ in all_gaps]

    def gap_tab(sel):
        g = [x[0] for x in sel]
        w = [x[1] for x in sel]
        tot_w = sum(w) or 1
        return {"n": len(g), "p10": round(pct(g, .1)), "p25": round(pct(g, .25)), "p50": round(pct(g, .5)),
                "p75": round(pct(g, .75)), "p90": round(pct(g, .9)), "max": round(max(g)),
                "le_5m": sum(1 for x in g if x <= 300), "5m_60m": sum(1 for x in g if 300 < x <= 3600),
                "gt_60m": sum(1 for x in g if x > 3600),
                "prefix_tokens_share_le_5m": round(sum(wi for gi, wi in zip(g, w) if gi <= 300) / tot_w, 3),
                "prefix_tokens_share_5m_60m": round(sum(wi for gi, wi in zip(g, w) if 300 < gi <= 3600) / tot_w, 3),
                "prefix_tokens_share_gt_60m": round(sum(wi for gi, wi in zip(g, w) if gi > 3600) / tot_w, 3)}
    S["gaps"] = {"all": gap_tab(all_gaps), "open": gap_tab([x for x in all_gaps if x[3] == "open"]),
                 "checkable": gap_tab([x for x in all_gaps if x[3] == "checkable"]),
                 "intact_next_turn_only": gap_tab([x for x in all_gaps if x[5]]),
                 "with_lead_compaction_in_gap": gap_tab([x for x in all_gaps if x[4]]) if any(x[4] for x in all_gaps)
                 else None}
    S["gaps_over_5m_list"] = sorted([{"gap_min": round(g / 60, 1), "prefix_qwen": p, "run": n, "next_intact": i}
                                     for g, p, n, k, c, i in all_gaps if g > 300], key=lambda x: -x["gap_min"])
    # token totals per class (median per run)
    S["tokens_median"] = {}
    for g, rr in groups.items():
        S["tokens_median"][g] = {cl: {k: round(statistics.median([r["by_class"][cl][k] for r in rr]))
                                      for k in ("calls", "prompt", "completion", "strata_cached")}
                                 for cl in THINKING + READING}
        S["tokens_median"][g]["thinking"] = {k: round(statistics.median([r["thinking"][k] for r in rr]))
                                             for k in ("calls", "prompt", "completion", "strata_cached")}
        S["tokens_median"][g]["reading"] = {k: round(statistics.median([r["reading"][k] for r in rr]))
                                            for k in ("calls", "prompt", "completion", "strata_cached")}
    # large calls
    th_all = [r for r in ROWS if SITE_CLASS.get(r["site"]) in THINKING]
    S["large"] = {"thinking_calls": len(th_all),
                  "over_100k_qwen": sum(1 for r in th_all if u(r, "prompt_tokens") > 100_000),
                  "over_100k_claude_high": sum(1 for r in th_all if 1.3 * u(r, "prompt_tokens") > 100_000),
                  "runs_with_over_100k_claude_high": sum(1 for r in per_run if r["thinking_over_100k_claude_high"]),
                  "top10": [{"run": r["run"], "site": r["site"], "prompt": u(r, "prompt_tokens"),
                             "completion": u(r, "completion_tokens"), "max_tokens": r.get("max_tokens")}
                            for r in sorted(th_all, key=lambda r: -u(r, "prompt_tokens"))[:10]],
                  "max_completion": [{"run": r["run"], "site": r["site"], "prompt": u(r, "prompt_tokens"),
                                      "completion": u(r, "completion_tokens"), "max_tokens": r.get("max_tokens")}
                                     for r in sorted(th_all, key=lambda r: -u(r, "completion_tokens"))[:5]],
                  "max_tokens_by_site": {}}
    for r in th_all:
        s = r["site"]
        S["large"]["max_tokens_by_site"][s] = max(S["large"]["max_tokens_by_site"].get(s, 0), r.get("max_tokens") or 0)
    # most expensive single thinking call (no cache, high bound)
    worst = []
    for r in th_all:
        for model, p in PRICES.items():
            I = 1.3 * u(r, "prompt_tokens")
            O = u(r, "completion_tokens")
            worst.append((I * p["in"] / 1e6 + O * p["out"] / 1e6, model, r["run"], r["site"], u(r, "prompt_tokens"), O))
    worst.sort(reverse=True)
    S["large"]["costliest_calls_high_nocache"] = [{"usd": round(w[0], 3), "model": w[1], "run": w[2], "site": w[3],
                                                   "qwen_prompt": w[4], "qwen_completion": w[5]} for w in worst[:6]]
    # tokenizer sanity: chars per Qwen token per thinking class (all runs pooled)
    S["chars_per_qwen_token"] = {}
    for cl in THINKING:
        sel = [r for r in ROWS if SITE_CLASS.get(r["site"]) == cl]
        pc = sum(r.get("prompt_chars") or 0 for r in sel)
        pt_ = sum(u(r, "prompt_tokens") for r in sel)
        S["chars_per_qwen_token"][cl] = round(pc / pt_, 2) if pt_ else None
    S["lead_sensitivity_opus_median"] = {}
    for g, rr in groups.items():
        S["lead_sensitivity_opus_median"][g] = {k: round(statistics.median([r["lead_sensitivity_opus"][k] for r in rr]), 3)
                                                for k in rr[0]["lead_sensitivity_opus"]}
    S["ttl_1h_cheaper_runs"] = {f"{m}|{b}": sum(1 for r in per_run if r["cost"][f"{m}|{b}|1h"]["total"] <
                                                 r["cost"][f"{m}|{b}|5m"]["total"])
                                for m in PRICES for b in BOUNDS}
    S["cache_cheaper_than_none_runs"] = {f"{m}|{b}": sum(1 for r in per_run if r["cost"][f"{m}|{b}|5m"]["total"] <
                                                          r["cost"][f"{m}|{b}|none"]["total"])
                                         for m in PRICES for b in BOUNDS}
    (OUT / "summary.json").write_text(json.dumps(S, indent=1))
    print(json.dumps({k: S[k] for k in ("gaps", "large", "chars_per_qwen_token")}, indent=1))


if __name__ == "__main__":
    main()
