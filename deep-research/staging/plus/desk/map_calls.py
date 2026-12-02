#!/usr/bin/env python3
"""Desk study for deep research+ (11-11): label every call of our Phase 5 final-setup test runs by call site.

Reads, per run folder results/bench2/runs/*-deep-p5final/<q>/:
  * marks.json            -> the run's line range in logs/llm-calls.jsonl (call_log_line0 .. call_log_line1)
  * capture/calls.jsonl   -> our own test run's full requests (used only to name the call site and to measure
                             message-level prefix reuse; no text is written out)
and from logs/llm-calls.jsonl ONLY the allowed metadata fields (never `head`).

Writes (work folder): calls_p5final.jsonl  - one row per call: run, metadata, site, role, prefix-reuse numbers.
No prompt text or question text is written.
"""
from __future__ import annotations

import hashlib
import json
import re
import sys
from pathlib import Path

WS = Path("/home/USER/ai/deep-research")
OUT = Path(__file__).resolve().parent
LOG = WS / "logs" / "llm-calls.jsonl"
RUNS = sorted(p for p in (WS / "results" / "bench2" / "runs").glob("*-deep-p5final/*") if p.is_dir())
ALLOWED = ("id", "t0", "t_end", "t_headers", "t_first_token", "duration_s", "cls", "conv", "n_msgs", "tools",
           "prompt_chars", "max_tokens", "client_effort", "effort", "usage", "content_chars", "reasoning_chars",
           "n_tool_calls", "finish", "status", "chat_cache", "held_s")

LEAD_SYS = "You are a research assistant writing a research report."
SUB_SYS = "You are a focused research assistant working for a lead researcher."
EXTRACT_MARK = "You are a content-extraction step inside a multi-step research agent."
COMPACT_MARK = "You are the history-compaction step of a research agent."
REPORT_MARK = "You are the report-writing step of a research system."
VERIFY_MARK = "You are the claim-verification step of a research system."
# (site, phrase that follows the class mark) - deep/prompts.py, checks.py, setup.py, advisory.py, notyet.py, tried.py
REPORT_SITES = (("outline", "Research agents have finished investigating a task; plan the final report"),
                ("section", "Write one section of the final report."),
                ("opening", "The sections of the final report are written (below)."))
VERIFY_SITES = (("verify_source", "A research report cites the source below for the claims listed."),
                ("verify_joint", "Below are sentences from a research report, each followed by passages of the"),
                ("arith", "Below is a research report. Find every CALCULATION"),
                ("engine_dirs", "A research task is about one program, or one engine of a project."),
                ("version", "A research report for the task below names the settings listed after it"),
                ("consist", "Below are a research task and the report written for it. Find statements"),
                ("consist_focus", "A research report recommends the settings below for the user's setup."),
                ("critic", "Below are a research task and the final"),
                ("verify2", "Below are sentences from a research"),
                ("setupcheck", "Below are the facts of the user's"),
                ("notyet_find", "Below is a research report written on"),
                ("notyet_judge", "A research report written on"),
                ("tried_map", "Below is part "),
                ("tried_merge", "Below are entries extracted part by part"))


def text_of(content) -> str:
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        return "".join(p.get("text", "") for p in content if isinstance(p, dict))
    return ""


def conv_id(msgs) -> str:          # as tools/strata-proxy.py conv_id()
    head = json.dumps([[m.get("role"), text_of(m.get("content"))[:4000]] for m in msgs[:2]], ensure_ascii=False)
    return hashlib.sha1(head.encode()).hexdigest()[:10]


def msg_key(m) -> tuple[str, int]:
    s = json.dumps([m.get("role"), text_of(m.get("content")), m.get("tool_calls"), m.get("tool_call_id")],
                   ensure_ascii=False, sort_keys=True)
    return hashlib.sha1(s.encode()).hexdigest(), len(s)


def lcp(a: str, b: str) -> int:
    n = min(len(a), len(b))
    lo, hi = 0, n                  # binary search on prefix equality (fast for long strings)
    while lo < hi:
        mid = (lo + hi + 1) // 2
        if a[:mid] == b[:mid]:
            lo = mid
        else:
            hi = mid - 1
    return lo


def site_of(cls: str, msgs: list) -> tuple[str, str]:
    """(role, site) from the prompt template (fixed template text only)."""
    sys_t = next((text_of(m.get("content")) for m in msgs if m.get("role") == "system"), "")
    first_user = next((text_of(m.get("content")) for m in msgs if m.get("role") == "user"), "")
    first = next((text_of(m.get("content")) for m in msgs if m.get("role") in ("system", "user")), "")
    if cls in ("agent", "other"):
        if sys_t.startswith(LEAD_SYS):
            return "lead", "lead_turn" if cls == "agent" else "lead_wrapup"
        if sys_t.startswith(SUB_SYS):
            return "sub", "sub_turn" if cls == "agent" else "sub_wrapup"
        if first.startswith("Synthesize a comprehensive answer to:"):
            return "lead", "fallback_synthesis"
        return "?", "other_unknown"
    if cls == "extract":
        return "-", "extract"
    if cls == "compact":
        return "?", "compact"          # owner decided by the caller (task match)
    head = first[:400]
    if cls == "report":
        for s, ph in REPORT_SITES:
            if ph in head:
                return "-", s
        return "-", "report_unknown"
    if cls == "verify":
        for s, ph in VERIFY_SITES:
            if ph in head:
                return "-", s
        return "-", "verify_unknown"
    return "?", "other_unknown"


TASK_RE = re.compile(r"<task>\n(.*?)\n</task>", re.S)


def main() -> int:
    ranges = []
    for run in RUNS:
        mk = json.loads((run / "marks.json").read_text())
        ranges.append((mk["call_log_line0"], mk["call_log_line1"], run))
    meta: dict[Path, dict] = {r: {} for _, _, r in ranges}
    with open(LOG, encoding="utf-8") as f:
        for i, line in enumerate(f):
            hit = [r for a, b, r in ranges if a <= i < b]
            if not hit:
                continue
            rec = json.loads(line)
            row = {k: rec.get(k) for k in ALLOWED}
            del rec
            meta[hit[0]][(row["id"], row["t0"])] = row
    out = open(OUT / "calls_p5final.jsonl", "w", encoding="utf-8")
    problems = []
    for a, b, run in ranges:
        name = f"{run.parent.name}/{run.name}"
        mk = json.loads((run / "marks.json").read_text())
        question = mk.get("question") or ""
        bench = json.loads((run / "bench.json").read_text())
        slice_ids = {(json.loads(l)["id"], json.loads(l)["t0"]) for l in (run / "calls.jsonl").open() if l.strip()}
        if set(meta[run]) != slice_ids:
            problems.append(f"{name}: log slice {len(meta[run])} vs run calls.jsonl {len(slice_ids)}")
        prev_conv: dict[str, dict] = {}     # conv -> previous request's message keys / tools
        prev_site: dict[str, tuple] = {}    # site -> (text, t0)
        prev_cls: dict[str, tuple] = {}     # one-shot cls -> (text, t0)
        seen = set()
        with open(run / "capture" / "calls.jsonl", encoding="utf-8") as f:
            for line in f:
                if not line.strip():
                    continue
                c = json.loads(line)
                key = (c["id"], c["t0"])
                m = meta[run].get(key)
                if m is None:
                    problems.append(f"{name}: capture id {c['id']} not in log slice")
                    continue
                seen.add(key)
                msgs = c.get("messages") or []
                role, site = site_of(c.get("cls") or m["cls"], msgs)
                row = dict(m)
                row.update(run=name, kind=bench.get("kind"), budget_min=bench.get("budget_min"), role=role, site=site,
                           conv_check=(conv_id(msgs) == m["conv"]),
                           tc_arg_chars=sum(len(t.get("arguments") or "") for t in (c.get("tool_calls") or [])),
                           req_effort=c.get("reasoning_effort"))
                if site == "compact":
                    mt = TASK_RE.search(text_of(msgs[0].get("content")) if msgs else "")
                    task = mt.group(1).strip() if mt else ""
                    row["role"] = "lead" if task and task == question.strip() else ("sub" if task else "?")
                    row["site"] = "compact_lead" if row["role"] == "lead" else "compact_sub"
                if m["cls"] in ("agent", "other") and role in ("lead", "sub") and site != "fallback_synthesis":
                    keys = [msg_key(x) for x in msgs]
                    total = sum(n for _, n in keys)
                    p = prev_conv.get(m["conv"])
                    notes = [i for i, x in enumerate(msgs) if x.get("role") == "user"
                             and text_of(x.get("content")).startswith("[Research notes:")]
                    if p:
                        k = 0
                        while k < min(len(keys), len(p["keys"])) and keys[k][0] == p["keys"][k][0]:
                            k += 1
                        common = sum(n for _, n in keys[:k])
                        pk = {h for h, _ in p["keys"]}
                        # messages this request adds that the previous one did not carry (not the compaction notes):
                        # the growth an uncompacted history would have had (for the no-compaction variant)
                        new = sum(n for i, (h, n) in enumerate(keys) if h not in pk and i not in notes)
                        row.update(prev_all_prefix=(k == len(p["keys"])), common_msgs=k,
                                   common_share=round(common / total, 4) if total else 0.0,
                                   tools_same=(tuple(c.get("tools") or ()) == p["tools"]),
                                   prev_t0=p["t0"], new_chars=new)
                    row.update(ser_chars=total, notes_chars=sum(keys[i][1] for i in notes))
                    prev_conv[m["conv"]] = {"keys": keys, "tools": tuple(c.get("tools") or ()), "t0": m["t0"]}
                elif m["cls"] in ("compact", "report", "verify", "extract", "other"):
                    text = "\n".join(text_of(x.get("content")) for x in msgs)
                    row["text_chars"] = len(text)
                    for store, k2, label in ((prev_site, row["site"], "site"), (prev_cls, m["cls"], "cls")):
                        p = store.get(k2)
                        if p:
                            row[f"lcp_{label}_chars"] = lcp(text, p[0])
                            row[f"lcp_{label}_t0"] = p[1]
                        store[k2] = (text, m["t0"])
                out.write(json.dumps(row) + "\n")
        miss = set(meta[run]) - seen
        if miss:
            problems.append(f"{name}: {len(miss)} log calls without capture (status: "
                            f"{sorted({meta[run][k].get('status') for k in miss}, key=str)})")
            for k in miss:
                row = dict(meta[run][k])
                row.update(run=name, kind=bench.get("kind"), budget_min=bench.get("budget_min"), role="?",
                           site="no_capture")
                out.write(json.dumps(row) + "\n")
    out.close()
    (OUT / "map_problems.txt").write_text("\n".join(problems) + "\n")
    print(f"{len(RUNS)} runs; problems: {len(problems)}")
    for p in problems[:40]:
        print(" ", p)
    return 0


if __name__ == "__main__":
    sys.exit(main())
