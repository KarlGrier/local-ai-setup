"""pdf_report.py OUT_DIR - the PDF variant's verdict (Karl 11-30: "Adopt it only if it rescues more PDFs than it breaks;
otherwise keep LDR's own agent string for PDFs"), AGGREGATES ONLY. Arms on the same 110 PDF URLs, run in the order B, PV, H, B2:
B = LDR as it is, PV = LDR's own agent first and Chrome's PDF headers only after a 403, H = Chrome's agent from the start (the
headers arm of the main run, for reference), B2 = B again (drift).
  rescued = usable in the arm, usable in neither B nor B2;  broken = usable in both B and B2, not usable in the arm;
  (also against B alone, the plain count). Pool-weighted: the failed PDFs' pool (fpdf) and the worked PDFs' pool (ok_pdf);
  the verdict is judged on the pool-weighted counts.
Usage: python3 -I -B pdf_report.py OUT_DIR
"""
import collections
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import report as RP   # noqa: E402
import sample as S    # noqa: E402


def main(out):
    pools = collections.Counter()
    for line in open(os.path.join(out, "urls.jsonl")):
        st = S.stratum(json.loads(line))
        if st:
            pools[st] += 1
    R = {a: {json.loads(x)["url"]: json.loads(x) for x in open(os.path.join(out, f"{a}.jsonl"))} for a in ("B", "PV", "H", "B2")}
    urls = list(R["B"])
    assert all(set(R[a]) == set(urls) for a in R), "the arms do not hold the same URLs"
    u = {a: {k: RP.usable(r) for k, r in R[a].items()} for a in R}
    print("| PDFs (sample of pool) | B usable | PV usable | H usable | B2 usable |")
    print("|---|---|---|---|---|")
    for st in ("fpdf", "ok_pdf"):
        ks = [k for k in urls if R["B"][k]["stratum"] == st]
        print(f"| {st} ({len(ks)} of {pools[st]}) | " + " | ".join(f"{sum(u[a][k] for k in ks)}" for a in ("B", "PV", "H", "B2")) + " |")
    print()
    for a in ("PV", "H"):
        resc = [k for k in urls if u[a][k] and not u["B"][k] and not u["B2"][k]]
        brok = [k for k in urls if u["B"][k] and u["B2"][k] and not u[a][k]]
        resc_b = [k for k in urls if u[a][k] and not u["B"][k]]
        brok_b = [k for k in urls if u["B"][k] and not u[a][k]]
        w = lambda ks: sum(pools[R["B"][k]["stratum"]] / sum(1 for x in urls if R["B"][x]["stratum"] == R["B"][k]["stratum"]) for k in ks)   # noqa: E731
        by = lambda ks: dict(collections.Counter(R["B"][k]["stratum"] for k in ks))   # noqa: E731
        print(f"**{a}:** rescued {len(resc)} {by(resc)}, broken {len(brok)} {by(brok)}; pool-weighted +{w(resc):.0f} / -{w(brok):.0f}"
              f" PDFs; against B alone: +{len(resc_b)} / -{len(brok_b)}")
        if a == "PV":
            m = collections.Counter(R["PV"][k]["mech"] or "-" for k in urls if u["PV"][k])
            fired = sum(1 for k in urls if "403" in R["PV"][k]["chain"])
            print(f"- PV: usable by mechanism {dict(m)}; a 403 seen on {fired} PDFs (the variant's second try fired there)")
            print("- PV's broken ones, how PV saw them (outcome, first status): "
                  + str(dict(collections.Counter((R['PV'][k]['outcome'], R['PV'][k]['chain'][0] if R['PV'][k]['chain'] else 'none') for k in brok))))
    secs = {a: sum(r["s"] for r in R[a].values()) / len(R[a]) for a in R}
    print()
    print("**Seconds per PDF (mean):** " + ", ".join(f"{a} {secs[a]:.2f}" for a in R))
    resc = [k for k in urls if u["PV"][k] and not u["B"][k] and not u["B2"][k]]
    brok = [k for k in urls if u["B"][k] and u["B2"][k] and not u["PV"][k]]
    wr, wb = w(resc), w(brok)   # (judged on the pool-weighted counts: a worked PDF stands for ~13 in the runs, a failed one ~2.5)
    print()
    print(f"VERDICT (Karl's rule, pool-weighted): PV {'RESCUES MORE THAN IT BREAKS' if wr > wb else 'DOES NOT RESCUE MORE THAN IT BREAKS'}"
          f" (+{wr:.0f} v -{wb:.0f} PDFs in the pool; in the sample {len(resc)} rescued v {len(brok)} broken)")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1]))
