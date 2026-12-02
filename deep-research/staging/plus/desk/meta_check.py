#!/usr/bin/env python3
"""Metadata-only check over the whole proxy log (logs/llm-calls.jsonl; allowed fields only, never `head`):
  * lead vs subagent within cls=agent: tool set per conversation (research_subtopic = lead), n_msgs;
  * what cls=other is: calls whose conv also has tool-bearing calls (agent wrap-ups) vs stand-alone calls;
  * large calls (prompt > 100K tokens) per class, all time and since the Phase 5 start (2026-11-07).
Writes meta_check.json in the work folder. Prints counts only."""
from __future__ import annotations

import collections
import json
from datetime import datetime, timezone, timedelta
from pathlib import Path

LOG = Path("/home/USER/ai/deep-research/logs/llm-calls.jsonl")
OUT = Path(__file__).resolve().parent
ALLOWED = ("id", "t0", "cls", "conv", "n_msgs", "tools", "prompt_chars", "usage", "status", "finish", "effort",
           "content_chars", "reasoning_chars", "n_tool_calls", "duration_s")
CST = timezone(timedelta(hours=-6))
P5_START = datetime(2026, 11, 7, 0, 0, tzinfo=CST).timestamp()


def main():
    rows = []
    with open(LOG, encoding="utf-8") as f:
        for line in f:
            rec = json.loads(line)
            rows.append({k: rec.get(k) for k in ALLOWED})
            del rec
    by_conv = collections.defaultdict(list)
    for r in rows:
        by_conv[r["conv"]].append(r)
    conv_kind = {}
    mixed = 0
    for cv, rs in by_conv.items():
        tsets = {tuple(r["tools"] or ()) for r in rs if r["tools"]}
        has_rs = any("research_subtopic" in t for t in tsets)
        no_rs = any(t and "research_subtopic" not in t for t in tsets)
        if has_rs and no_rs:
            mixed += 1
        conv_kind[cv] = "lead" if has_rs else ("sub" if no_rs else "none")
    out = {"records": len(rows), "convs": len(by_conv),
           "convs_with_and_without_research_subtopic": mixed}
    agent = [r for r in rows if r["cls"] == "agent"]
    out["agent_calls_by_conv_kind"] = dict(collections.Counter(conv_kind[r["conv"]] for r in agent))
    out["agent_convs"] = dict(collections.Counter(conv_kind[cv] for cv in {r["conv"] for r in agent}))
    # tool sets: lead convs vs sub convs (names only)
    ts = collections.Counter((conv_kind[r["conv"]], tuple(sorted(r["tools"] or ()))) for r in agent)
    out["tool_sets"] = [{"kind": k, "tools": list(t), "calls": n} for (k, t), n in ts.most_common(30)]
    # n_msgs of the first call per conv
    first_n = collections.Counter()
    for cv, rs in by_conv.items():
        if conv_kind[cv] in ("lead", "sub"):
            first_n[(conv_kind[cv], min(r["n_msgs"] for r in rs))] += 1
    out["min_n_msgs_per_conv"] = {f"{k}:{n}": v for (k, n), v in sorted(first_n.items())}
    # cls=other
    other = [r for r in rows if r["cls"] == "other"]
    oc = collections.Counter()
    for r in other:
        k = conv_kind.get(r["conv"], "none")
        oc[("wrapup_of_" + k) if k in ("lead", "sub") else f"standalone_n{min(r['n_msgs'], 9)}"] += 1
    out["other_calls"] = dict(oc)
    oc5 = collections.Counter()
    for r in other:
        if r["t0"] >= P5_START:
            k = conv_kind.get(r["conv"], "none")
            oc5[("wrapup_of_" + k) if k in ("lead", "sub") else f"standalone_n{min(r['n_msgs'], 9)}"] += 1
    out["other_calls_since_1107"] = dict(oc5)
    # large calls

    def pt(r):
        return ((r.get("usage") or {}).get("prompt_tokens")) or 0

    def klass(r):
        if r["cls"] in ("agent", "other") and conv_kind.get(r["conv"]) in ("lead", "sub"):
            return conv_kind[r["conv"]]
        return r["cls"]
    for label, sel in (("all", rows), ("since_1107", [r for r in rows if r["t0"] >= P5_START])):
        big = collections.Counter(klass(r) for r in sel if pt(r) > 100_000)
        tot = collections.Counter(klass(r) for r in sel)
        mx = {}
        for r in sel:
            k = klass(r)
            mx[k] = max(mx.get(k, 0), pt(r))
        out[f"large_{label}"] = {k: {"calls": tot[k], "over_100k": big.get(k, 0), "max_prompt_tokens": mx[k]}
                                 for k in sorted(tot)}
    (OUT / "meta_check.json").write_text(json.dumps(out, indent=1))
    print(json.dumps({k: v for k, v in out.items() if k != "tool_sets"}, indent=1))


if __name__ == "__main__":
    main()
