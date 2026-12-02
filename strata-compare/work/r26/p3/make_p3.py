"""P3 = the port's served config (Karl 11-21): P2 (results/r26/port0217/r26-port0217-s2.json) + STRATA_GR_FORK=1 (the fork ON:
it equals the daily bit for bit and passes the long-text NLL rule) + STRATA_POOL_DEP=1 (adopted: exact, +0.6 % decode, upstream's
default) + the picture reader = the port's own (engine-r25p0216vision, proven = v0.2.17's) at vision max_tokens 2000 (the picture
A/B's P2K arm). --short-read stays 64 (not adopted). Writes r26-port0217-p3.json and checks the ONLY changes against P2.
usage: make_p3.py make | check"""
import json, sys, copy, hashlib
W = "/home/USER/ai-speed-testing/strata-compare"
P2 = f"{W}/results/r26/port0217/r26-port0217-s2.json"
P3 = f"{W}/results/r26/port0217/r26-port0217-p3.json"
READER = f"{W}/engine-r25p0216vision/strata-vision"
WANT = {("env", "STRATA_GR_FORK"): ("0", "1"), ("env", "STRATA_POOL_DEP"): ("0", "1"),
        ("vision", "exe"): (f"{W}/engine-r22p021/strata-vision", READER), ("vision", "max_tokens"): (1000, 2000),
        ("log",): (f"{W}/logs/engine-r26p0217-s2.log", f"{W}/logs/engine-r26p0217-p3.log")}   # (review LOW 11-23: its own log)
def build():
    c = copy.deepcopy(json.load(open(P2)))
    for key, (old, new) in WANT.items():
        d = c if len(key) == 1 else c[key[0]]
        assert d[key[-1]] == old, f"P2 {'.'.join(key)} = {d[key[-1]]!r}, not {old!r}"
        d[key[-1]] = new
    c["_comment_p3"] = ("P3 (Karl 11-21): P2 + STRATA_GR_FORK=1 + STRATA_POOL_DEP=1 + the own picture reader at max_tokens 2000; "
                        "--short-read stays 64. Built by work/r26/p3/make_p3.py from P2 (sha " +
                        hashlib.sha256(open(P2, "rb").read()).hexdigest()[:12] + ").")
    return c
def diff(a, b, path=""):
    out = []
    if isinstance(a, dict) and isinstance(b, dict):
        for k in sorted(set(a) | set(b)):
            if k not in a or k not in b or a[k] != b[k]:
                if isinstance(a.get(k), dict) and isinstance(b.get(k), dict):
                    out += diff(a[k], b[k], f"{path}{k}.")
                else:
                    out.append((f"{path}{k}", a.get(k, "<absent>"), b.get(k, "<absent>")))
    return out
def check():
    a, b = json.load(open(P2)), json.load(open(P3))
    d = diff(a, b)
    want = {".".join(k) for k in WANT} | {"_comment_p3"}
    got = {p for p, _, _ in d}
    ok = got == want and all((b if len(k) == 1 else b[k[0]])[k[-1]] == n for k, (_, n) in WANT.items())
    import os
    ok = ok and os.access(READER, os.X_OK)
    for p, x, y in d:
        print(f"  {p}: {str(x)[:70]!r} -> {str(y)[:90]!r}")
    print(("P3 CHECK OK: the only changes against P2 are " if ok else "P3 CHECK FAILED: changes ") + ", ".join(sorted(got)))
    return 0 if ok else 1
if __name__ == "__main__":
    if sys.argv[1:] == ["make"]:
        json.dump(build(), open(P3, "w"), indent=2); open(P3, "a").write("\n")
        print("wrote", P3, hashlib.sha256(open(P3, "rb").read()).hexdigest()[:12])
    sys.exit(check())
