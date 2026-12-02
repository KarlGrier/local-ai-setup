"""sample.py OUT_DIR - the before/after sample of the fetch-failure list (Karl 11-30 item 3), from OUT_DIR/urls.jsonl
(extract_urls.py). A fixed seed; stratified so every change has its own cases:
  failed web 403 (headers, archive) 250, 404 (archive) 150, 429 (retry) 150, 202 (bot challenge: no change targets it) 80,
  failed web with no logged status (reader failures: any cause, incl. non-HTML types) 300, failed web 5xx / other statuses 60,
  failed PDF 80, empty web 40, and SUCCESSES 200 (web 170, pdf 30: no change may break a page that worked).
arXiv is left out (98.8 % success on the 11-18 check). Each stratum takes every URL if it has fewer. URLs of the product
question set (shop-7e) are tagged so the report can give their rate apart. Writes OUT_DIR/sample.jsonl; prints counts only.
Usage: python3 -I -B sample.py OUT_DIR
"""
import collections
import json
import os
import random
import sys

SEED = 20261130
STRATA = [("f403", 250), ("f404", 150), ("f429", 150), ("f202", 80), ("fnone", 300), ("fother", 60), ("fpdf", 80),
          ("empty", 40), ("ok_web", 170), ("ok_pdf", 30)]


def stratum(d):
    o, k, s = d["outcome"], d["kind"], d["status"]
    if k == "arxiv":
        return None
    if o == "success":
        return "ok_pdf" if k == "pdf" else "ok_web"
    if o == "empty":
        return "empty" if k == "web" else None
    if k == "pdf":
        return "fpdf"
    if s in (403, 404, 429, 202):
        return f"f{s}"
    return "fnone" if s is None else "fother"


def main(out_dir):
    pools = collections.defaultdict(list)
    for line in open(os.path.join(out_dir, "urls.jsonl")):
        d = json.loads(line)
        st = stratum(d)
        if st:
            pools[st].append(d)
    rng = random.Random(SEED)
    n = collections.Counter()
    with open(os.path.join(out_dir, "sample.jsonl"), "w") as f:
        for st, want in STRATA:
            pool = sorted(pools[st], key=lambda d: d["url"])
            pick = pool if len(pool) <= want else rng.sample(pool, want)
            for d in pick:
                f.write(json.dumps(dict(d, stratum=st, shop="shop-7e" in d["sets"])) + "\n")
                n[st] += 1
                n["shop"] += "shop-7e" in d["sets"]
            n[st + "_pool"] = len(pool)
    print("sample: " + ", ".join(f"{st} {n[st]} of {n[st + '_pool']}" for st, _ in STRATA) + f"; product-question URLs {n['shop']}; "
          f"total {sum(n[st] for st, _ in STRATA)}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1]))
