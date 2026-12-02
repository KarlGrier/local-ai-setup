#!/usr/bin/env python3
"""Markdown tables for DESK-COST-1111.md from per_run.json + summary.json (work folder). Prints to stdout."""
import json
import statistics as st
from pathlib import Path

D = Path(__file__).resolve().parent
P = json.loads((D / "per_run.json").read_text())
S = json.loads((D / "summary.json").read_text())


def k(n):
    return f"{n / 1000:,.0f}K" if n >= 1000 else str(round(n))


def money(x):
    return f"${x:,.2f}"


print("### Qwen tokens per run by class (median over runs: calls / prompt / completion / Strata-cached)\n")
print("| class | side | open (4) | checkable (29) |")
print("|---|---|---|---|")
side = {"lead": "thinking", "compact_lead": "thinking", "report": "thinking", "verify": "thinking",
        "checks": "thinking", "sub": "reading", "extract": "reading", "compact_sub": "reading",
        "thinking": "**sum**", "reading": "**sum**"}
for cl in ("lead", "compact_lead", "report", "verify", "checks", "thinking", "sub", "extract", "compact_sub",
           "reading"):
    cells = []
    for g in ("open", "checkable"):
        t = S["tokens_median"][g][cl]
        cells.append(f"{t['calls']} / {k(t['prompt'])} / {k(t['completion'])} / {k(t['strata_cached'])}")
    print(f"| {cl} | {side[cl]} | {cells[0]} | {cells[1]} |")

print("\n### Per run (Qwen tokens; thinking classes; Opus 5.5 cost with the 5-min TTL, low-high bound)\n")
print("| run | kind | lead turns (+wrap) | lead compactions | subagents | lead prompt / compl | report prompt / compl |"
      " verify prompt / compl | checks prompt / compl | lead-compact prompt / compl | claims checked | Opus 5m |")
print("|---|---|---|---|---|---|---|---|---|---|---|---|")
for r in P:
    b = r["by_class"]
    c = r["cost"]
    print(f"| {r['run'].split('/')[1]} | {r['kind']} | {r['lead_turns']} (+{r['lead_wrapups']}) | "
          f"{len(r['lead_compactions'])} | {r['subagents']} | "
          f"{k(b['lead']['prompt'])} / {k(b['lead']['completion'])} | "
          f"{k(b['report']['prompt'])} / {k(b['report']['completion'])} | "
          f"{k(b['verify']['prompt'])} / {k(b['verify']['completion'])} | "
          f"{k(b['checks']['prompt'])} / {k(b['checks']['completion'])} | "
          f"{k(b['compact_lead']['prompt'])} / {k(b['compact_lead']['completion'])} | "
          f"{r['claims_checked']} of {r['claims_total']} | "
          f"{money(c['opus55|low|5m']['total'])}-{money(c['opus55|high|5m']['total'])} |")


def row(g, key):
    v = S["cost"][g][key]
    return v


print("\n### Cost per run (median [p25-p75] min-max; share < $4; runs per $50 at the median), low / high bound\n")
for model, label in (("opus55", "Claude Opus 5.5"), ("fable52", "Claude Fable 5.2")):
    print(f"\n**{label}**\n")
    print("| caching | group | low bound | high bound | < $4 (low / high) | runs per $50 (low / high) |")
    print("|---|---|---|---|---|---|")
    for cache, cl in (("none", "(a) none"), ("5m", "(b) 5-min TTL"), ("1h", "(c) 1-hour TTL"),
                      ("5m+ping", "(b') 5-min + keep-alive")):
        for g in ("open", "checkable", "all"):
            lo, hi = row(g, f"{model}|low|{cache}"), row(g, f"{model}|high|{cache}")
            print(f"| {cl} | {g} ({lo['n']}) | {money(lo['median'])} [{money(lo['p25'])}-{money(lo['p75'])}] "
                  f"{money(lo['min'])}-{money(lo['max'])} | {money(hi['median'])} [{money(hi['p25'])}-{money(hi['p75'])}] "
                  f"{money(hi['min'])}-{money(hi['max'])} | {lo['share_under_4']:.0%} / {hi['share_under_4']:.0%} | "
                  f"{lo['runs_per_50_median']} / {hi['runs_per_50_median']} |")

print("\n### Variants (median per run, low-high bound; 5-min TTL unless named)\n")
print("| variant | model | open | checkable | all | < $4 all (low / high) |")
print("|---|---|---|---|---|---|")
VAR = (("5m", "as simulated (b)"),
       ("5m|wrapup_tools", "wrap-up keeps its tool list (tool_choice none)"),
       ("5m|compact_lead_on_qwen", "lead compaction stays on Qwen"),
       ("5m|nocompact", "no lead compaction (Claude's 1M context; wrap-up keeps tools)"),
       ("5m|checks_on_qwen", "setup/critic/arith/consist/version checks stay on Qwen"),
       ("5m|vmed", "verify + checks on Claude at medium (Qwen xhigh completion x 0.31)"),
       ("5m|lean", "lean: vmed + wrap-up keeps tools"),
       ("5m|lean_nocompact", "lean + no lead compaction"),
       ("5m|cap120", "citation check at its 120-claim cap (runs the time plan cut)"),
       ("5m|vmed|cap120", "vmed + 120-claim cap"))
for key, label in VAR:
    for model in ("opus55", "fable52"):
        try:
            cells = []
            for g in ("open", "checkable", "all"):
                lo, hi = row(g, f"{model}|low|{key}"), row(g, f"{model}|high|{key}")
                cells.append(f"{money(lo['median'])}-{money(hi['median'])}")
            lo, hi = row("all", f"{model}|low|{key}"), row("all", f"{model}|high|{key}")
            print(f"| {label} | {model} | {cells[0]} | {cells[1]} | {cells[2]} | "
                  f"{lo['share_under_4']:.0%} / {hi['share_under_4']:.0%} |")
        except KeyError:
            pass

print("\n### Cost split, Opus 5.5, 5-min TTL (median per run, low-high)\n")
print("| group | lead | lead compaction | report | verify | checks | total |")
print("|---|---|---|---|---|---|---|")
for g in ("open", "checkable"):
    lo, hi = S["cost_split"][f"{g}|opus55|low|5m"], S["cost_split"][f"{g}|opus55|high|5m"]
    print(f"| {g} | " + " | ".join(f"{money(lo[c])}-{money(hi[c])}" for c in
                                   ("lead", "compact_lead", "report", "verify", "checks", "total")) + " |")

print("\n### Start-to-start gaps between consecutive lead requests\n")
print("| set | gaps | p10 | p25 | p50 | p75 | p90 | max | <= 5 min | 5-60 min | > 60 min |"
      " prefix tokens at <= 5 / 5-60 / > 60 min |")
print("|---|---|---|---|---|---|---|---|---|---|---|---|")
for g, label in (("all", "all 33 runs"), ("open", "open"), ("checkable", "checkable"),
                 ("intact_next_turn_only", "next turn appends only (cacheable)"),
                 ("with_lead_compaction_in_gap", "a lead compaction in the gap")):
    t = S["gaps"][g]
    print(f"| {label} | {t['n']} | {t['p10']} s | {t['p25']} s | {t['p50']} s | {t['p75']} s | {t['p90']} s | "
          f"{t['max'] / 60:.0f} min | {t['le_5m']} | {t['5m_60m']} | {t['gt_60m']} | "
          f"{t['prefix_tokens_share_le_5m']:.0%} / {t['prefix_tokens_share_5m_60m']:.0%} / "
          f"{t['prefix_tokens_share_gt_60m']:.0%} |")
