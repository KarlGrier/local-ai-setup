"""report_extra.py OUT_DIR - aggregates beside report.py (AGGREGATES ONLY: no URL, no host, no text):
1. the failure-list-only population estimate per arm (the eight failure strata weighted by their pools), all and shop-7e;
2. the ok_web / ok_pdf strata: usable by rescue mechanism per arm (is the gain there a mechanism or drift?);
3. the Archive rescues' snapshot ages (archive-avail.json timestamps against the run date), all and shop-7e;
4. B v B2 per-URL flips (the drift), by stratum group;
5. seconds per URL on the failure list v the worked pages.
Usage: python3 -I -B report_extra.py OUT_DIR
"""
import collections
import datetime
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import report as RP   # noqa: E402
import sample as S    # noqa: E402

RUN_DATE = datetime.datetime(2026, 11, 30)


def main(out):
    pools = collections.Counter()
    for line in open(os.path.join(out, "urls.jsonl")):
        st = S.stratum(json.loads(line))
        if st:
            pools[st] += 1
    R = {a: [json.loads(x) for x in open(os.path.join(out, f"{a}.jsonl"))] for a in RP.ARMS}
    by = {a: collections.defaultdict(list) for a in RP.ARMS}
    for a in RP.ARMS:
        for r in R[a]:
            by[a][r["stratum"]].append(r)

    print(f"**Failure list only, population estimate** (the {len(RP.FAILED)} failure strata, pool "
          f"{sum(pools[s] for s in RP.FAILED):,} URLs):")
    for label, sel in (("all", lambda r: True), ("product questions (shop-7e)", lambda r: r["shop"])):
        cells = []
        for a in RP.ARMS:
            num = den = 0.0
            for st in RP.FAILED:
                rows = [r for r in by[a][st] if sel(r)]
                if not rows:
                    continue
                w = pools[st] * len(rows) / len(by[a][st])
                num += w * sum(RP.usable(r) for r in rows) / len(rows)
                den += w
            cells.append(f"{a} {100 * num / den:.1f} %")
        print(f"- {label}: " + ", ".join(cells))
    print()

    print("**Worked pages (ok_web + ok_pdf, 200 in the sample): usable by mechanism**")
    for a in RP.ARMS:
        m = collections.Counter(r["mech"] or "-" for st in ("ok_web", "ok_pdf") for r in by[a][st] if RP.usable(r))
        n = sum(len(by[a][st]) for st in ("ok_web", "ok_pdf"))
        print(f"- {a}: usable {sum(m.values())} of {n}: " + ", ".join(f"{k} {v}" for k, v in m.most_common()))
    print()

    avail = json.load(open(os.path.join(out, "archive-avail.json")))
    print("**Archive rescues: the snapshot's age at the run date** (archive-avail.json timestamps):")
    buckets = ((30, "< 1 month"), (182, "1-6 months"), (365, "6-12 months"), (3 * 365, "1-3 years"), (10 ** 6, "> 3 years"))
    for a in ("RAT", "ALL"):
        for label, sel in (("all", lambda r: True), ("shop-7e", lambda r: r["shop"])):
            c = collections.Counter()
            for r in R[a]:
                if r["mech"] == "archive" and RP.usable(r) and sel(r):
                    ts = avail.get(r["url"])
                    if not ts:
                        c["?"] += 1
                        continue
                    age = (RUN_DATE - datetime.datetime.strptime(ts[:8], "%Y%m%d")).days
                    c[next(name for lim, name in buckets if age < lim)] += 1
            order = [name for _, name in buckets] + ["?"]
            print(f"- {a} {label}: {sum(c.values())} rescues: " + ", ".join(f"{k} {c[k]}" for k in order if c[k]))
    print()

    print("**Drift, B v B2 (the same URLs, B first, B2 last):**")
    b = {r["url"]: RP.usable(r) for r in R["B"]}
    for label, sts in (("failure list", RP.FAILED), ("worked pages", ("ok_web", "ok_pdf"))):
        rows = [r for st in sts for r in by["B2"][st]]
        up = sum(1 for r in rows if RP.usable(r) and not b[r["url"]])
        down = sum(1 for r in rows if b[r["url"]] and not RP.usable(r))
        print(f"- {label}: {len(rows)} URLs, not usable in B -> usable in B2 {up}, usable in B -> not in B2 {down}")
    flips = collections.Counter()
    for r in R["B2"]:
        if r["stratum"] in ("ok_web", "ok_pdf") and RP.usable(r) and not b[r["url"]]:
            rb = next(x for x in R["B"] if x["url"] == r["url"])
            flips[(rb["outcome"], rb["junk"] or "-", rb["chain"][0] if rb["chain"] else "none")] += 1
    print("- the worked pages usable only in B2, how B saw them (outcome, junk class, first status): "
          + ", ".join(f"{k[0]}/{k[1]}/{k[2]} {v}" for k, v in flips.most_common(8)))
    print()

    print("**Seconds per URL (mean), failure list v worked pages:**")
    for a in RP.ARMS:
        f = [r["s"] for st in RP.FAILED for r in by[a][st]]
        w = [r["s"] for st in ("ok_web", "ok_pdf") for r in by[a][st]]
        print(f"- {a}: failure list {sum(f) / len(f):.2f}, worked pages {sum(w) / len(w):.2f}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1]))
