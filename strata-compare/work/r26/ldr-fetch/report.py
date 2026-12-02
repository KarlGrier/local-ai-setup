"""report.py OUT_DIR - the before/after of the LDR fetch changes (Karl 11-30 item 3), AGGREGATES ONLY (no URL, no host, no text):
per stratum and arm the usable rate (success and not junk by the 11-18 heuristic), the success rate, the rescues by mechanism, the
regressions on pages that worked, the product-question (shop-7e) URLs apart, and a population estimate: each stratum weighted by its
pool in urls.jsonl (all non-arXiv URLs of the 219 test runs). Prints the tables (markdown) to stdout.
Usage: python3 -I -B report.py OUT_DIR
"""
import collections
import json
import os
import sys

ARMS = ("B", "H", "RAT", "ALL", "B2")   # (B2: B again at the end - the drift check)
STRATA = ("f403", "f404", "f429", "f202", "fnone", "fother", "fpdf", "empty", "ok_web", "ok_pdf")
FAILED = STRATA[:8]
JUNK = ("J_tiny", "J_block", "J_js", "J_paywall", "J_cookie", "J_errorpage", "J_nav")


def usable(r):
    return r["outcome"] == "success" and r["junk"] not in JUNK


def main(out):
    pools = collections.Counter()
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import sample as S   # noqa: E402 (the same strata rule)
    for line in open(os.path.join(out, "urls.jsonl")):
        st = S.stratum(json.loads(line))
        if st:
            pools[st] += 1
    R = {}
    for a in ARMS:
        p = os.path.join(out, f"{a}.jsonl")
        R[a] = [json.loads(x) for x in open(p)] if os.path.exists(p) else []
    by = {a: collections.defaultdict(list) for a in ARMS}
    for a in ARMS:
        for r in R[a]:
            by[a][r["stratum"]].append(r)
    pct = lambda k, n: f"{100 * k / n:5.1f}" if n else "  -  "   # noqa: E731
    print("| stratum (sample of pool) | " + " | ".join(f"{a} usable %" for a in ARMS) + " |")
    print("|---|" + "---|" * len(ARMS))
    for st in STRATA:
        n0 = len(by["B"][st])
        print(f"| {st} ({n0} of {pools[st]}) | " + " | ".join(pct(sum(usable(r) for r in by[a][st]), len(by[a][st])) for a in ARMS) + " |")
    print()
    for label, sel in (("all non-arXiv URLs", lambda r: True), ("product questions (shop-7e)", lambda r: r["shop"])):
        print(f"**Population estimate, {label}** (each stratum's rate x its pool):")
        for a in ARMS:
            num = den = 0.0
            for st in STRATA:
                rows = [r for r in by[a][st] if sel(r)]
                if not rows:
                    continue
                w = pools[st] * (len(rows) / max(1, len(by[a][st])))   # (the shop share of the stratum's sample)
                num += w * sum(usable(r) for r in rows) / len(rows)
                den += w
            print(f"- {a}: usable {100 * num / den:.1f} %" if den else f"- {a}: -")
        print()
    print("**Rescues on the failure list by mechanism (RAT, ALL):**")
    for a in ("RAT", "ALL"):
        m = collections.Counter(r["mech"] or "-" for st in FAILED for r in by[a][st] if usable(r))
        print(f"- {a}: " + ", ".join(f"{k} {v}" for k, v in m.most_common()))
    print()
    print("**Regressions (pages that worked in the test runs, usable in B, not usable in the arm):**")
    for a in ARMS[1:]:
        bu = {r["url"] for st in ("ok_web", "ok_pdf") for r in by["B"][st] if usable(r)}
        lost = sum(1 for st in ("ok_web", "ok_pdf") for r in by[a][st] if r["url"] in bu and not usable(r))
        print(f"- {a}: {lost} of {len(bu)}")
    print()
    print("**Status of the failures now (B), first status of the chain:**")
    c = collections.Counter(r["chain"][0] if r["chain"] else "none" for st in FAILED for r in by["B"][st] if not usable(r))
    print("- " + ", ".join(f"{k} {v}" for k, v in c.most_common(10)))
    print()
    print("**By LDR's URL type (API-type URLs go to LDR's API downloaders first in real runs; here all through HTML / PDF):**")
    types = sorted({r.get("utype", "?") for r in R["B"]})
    for ty in types:
        cells = []
        for a in ("B", "ALL", "B2"):
            rows = [r for r in R[a] if r.get("utype", "?") == ty and r["stratum"] in FAILED]
            cells.append(f"{a} {pct(sum(usable(r) for r in rows), len(rows)).strip()} % of {len(rows)}")
        print(f"- {ty} (failure list): " + ", ".join(cells))
    print()
    secs = {a: sum(r["s"] for r in R[a]) / max(1, len(R[a])) for a in ARMS}
    print("**Seconds per URL (mean):** " + ", ".join(f"{a} {secs[a]:.2f}" for a in ARMS))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1]))
