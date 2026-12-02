"""extract_urls.py OUT_DIR - 2026-11-30 (Karl 11-30 item 3: the LDR fetch fixes from results/LDR-FETCH-CHECK-1118.md, "with a
before/after on the fetch-failure list"). The per-URL list of the bench2 TEST runs (results/bench2/runs only - never research runs,
deep-runs, quick-runs, jobs, reports or data/), built with the 11-18 check's own readers (work/day-1118/ldr-fetch/fetch_aggregate.py,
imported read-only): for each distinct page URL its best outcome over all runs (success > empty > fail, the 11-18 rule), its kind
(web / pdf / arxiv), the last HTTP status the agents' log lines name for it (when one does), and its question sets.

Writes OUT_DIR/urls.jsonl (one URL per line; the work folder only, never results/ and never printed) and prints COUNTS ONLY.
No page text is read into the output (the readers' texts are dropped). Read-only on the run folders.
Usage: python3 -I -B extract_urls.py OUT_DIR
"""
import collections
import glob
import importlib.util
import json
import os
import re
import sys

FA = "/home/USER/ai-speed-testing/strata-compare/work/day-1118/ldr-fetch/fetch_aggregate.py"
BYSET = "/home/USER/ai-speed-testing/strata-compare/work/day-1118/ldr-fetch/by_set.py"
HTTP_URL = re.compile(r"^HTTP (\d{3}) fetching (\S+)")


def load(name, path):
    s = importlib.util.spec_from_file_location(name, path)
    m = importlib.util.module_from_spec(s)
    s.loader.exec_module(m)
    return m


def main(out_dir):
    fa, bs = load("fa", FA), load("bs", BYSET)
    os.makedirs(out_dir, exist_ok=True)
    best, kinds, status, sets, nruns = {}, {}, {}, collections.defaultdict(set), 0
    rank = lambda c: 0 if c.startswith("S_") else (1 if c.startswith("E_") else 2)   # noqa: E731
    unknown = collections.Counter()
    for bdir in sorted(glob.glob(f"{fa.ROOT}/*/")):
        batch = os.path.basename(bdir.rstrip("/"))
        qs = bs.qset(batch)
        for rdir in sorted(glob.glob(f"{bdir}*/")):
            if not os.path.exists(rdir + "summary.json"):
                continue
            nruns += 1
            reader, agent_ok = [], []
            if os.path.exists(rdir + "deep/evidence.jsonl"):
                reader, agent_ok, _texts = fa.read_evidence(rdir + "deep/evidence.jsonl")
                del _texts
            caps = fa.read_capture(rdir + "capture/calls.jsonl", unknown) if os.path.exists(rdir + "capture/calls.jsonl") else []
            for u, c in fa.combine(reader, caps, agent_ok).items():
                if u not in best or rank(c) < rank(best[u]):
                    best[u] = c
                kinds[u] = fa.url_kind(u)
                sets[u].add(qs)
            try:
                logs = json.load(open(rdir + "research-logs.json", encoding="utf-8", errors="replace"))
            except (OSError, ValueError):
                logs = []
            for e in logs:
                m = HTTP_URL.match((e.get("message") or "").split("\n", 1)[0])
                if m:
                    status[m.group(2).rstrip(").,")] = int(m.group(1))
    n = collections.Counter()
    with open(os.path.join(out_dir, "urls.jsonl"), "w") as f:
        for u, c in best.items():
            outc = "success" if c.startswith("S_") else "empty" if c.startswith("E_") else "failed"
            st = status.get(u) if outc == "failed" else None
            f.write(json.dumps({"url": u, "outcome": outc, "cls": c, "kind": kinds[u], "status": st,
                                "sets": sorted(sets[u])}) + "\n")
            n[(outc, kinds[u])] += 1
            if outc == "failed":
                n[("failed_status", str(st) if st else "none")] += 1
                if "shop-7e" in sets[u]:
                    n[("failed_shop", "all")] += 1
            if "shop-7e" in sets[u]:
                n[("shop", outc)] += 1
    print(f"runs {nruns}; distinct URLs {len(best)}")
    for k in sorted(n):
        print(f"  {k[0]:14s} {k[1]:8s} {n[k]:6d}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1]))
