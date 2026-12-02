#!/usr/bin/env python3
"""make_configs0217pic.py - r26 (written 2026-11-20 at the desk, NOT RUN on a gap: only `make` / `check` into scratch/ and the rules'
selftest ran): the arm configs of THE PICTURE A/B (work/r26/gate-0217pic/; results/r25/STAGE2-PLAN-1119.md "The picture A/B";
Karl 11-20: "drop the GPU arm for now; no VRAM given up. Instead, in the picture A/B, run the own CPU reader at about 1,000 and
about 2,000 picture tokens and judge small-text accuracy ... against time to first word."). ALL ARMS ARE THE PORT'S SERVER P2
(results/r26/port0217/r26-port0217-s2.json on engine-r26p0217s2) in its SERVED form (--vision, the vision section, the fallback and
guard keys) with a CPU picture reader ("gpu": false); they differ ONLY in the vision section:
  PM   gate 2C-serve's SP recipe (work/r26/gate-0217s2c/make_configs0217s2c.py, imported read-only): P2 as written - the
       daily's mtmd reader engine-r22p021/strata-vision at P2's (= the daily's) budget vision.max_tokens 1000. THE REFERENCE.
  P1K  gate 2C-serve's SV recipe: vision.exe = the own reader engine-r25p0216vision/strata-vision (= v0.2.17's own: 2C's
       reader_src), vision.max_tokens 1000
  P2K  P1K with vision.max_tokens 2000 (the ONLY change; no min_tokens: every picture of the set has far more native tokens)
HOW THE SERVER SETS THE BUDGET (strata-r26p0217/terminal/serve/server.py, read 11-20): the reader is started with
"--max-tokens <vision.max_tokens>" (default: GPU 1024, CPU 300 - token_limit), and "--min-tokens <vision.min_tokens>" only when
that key is set (#767); the reader scales a picture so its tokens stay at or under the limit. The gate confirms each arm's budget
from the prompt tokens every answer reports (the rules' budget_ok).
  make OUTDIR --log-dir DIR [--src-s2a P] [--src-s2 P] [--no-sha] [--gate G --gates F]   configs + manifest, then check
  check OUTDIR [--no-sha] [--gate G --gates F]
CHECKS: P2's file = its recipe from 2A's P2 now (the identity gate's s2_problems, imported); the sources' sha256 at `make` = now;
every config = its recipe recomputed now; PM = 2C's SP recipe, P1K = 2C's SV recipe (the log and the comment apart); P2K = P1K but
vision.max_tokens 2000; every arm: the port's engine and server, --vision, "gpu": false, the same mmproj / model / threads, its
own log; PM's reader the daily's mtmd reader (4829c210f71d), P1K / P2K's the own reader (= its SHA256 file); unless --no-sha, the
engine = its SHA256 file.
"""
import argparse
import copy
import hashlib
import importlib.util
import json
import sys
from pathlib import Path

sys.dont_write_bytecode = True

WS = Path("/home/USER/ai-speed-testing/strata-compare")
MK2C = WS / "work/r26/gate-0217s2c/make_configs0217s2c.py"
MKID = WS / "work/r26/gate-0217id/make_configs0217id.py"
SRC_S2A = WS / "results/r25/port0216/r25-port0216-s2.json"
S2 = WS / "results/r26/port0217/r26-port0217-s2.json"
E2 = WS / "engine-r26p0217s2/strata"
SRV2 = WS / "strata-r26p0217/terminal/serve/server.py"
OLD_READER = WS / "engine-r22p021/strata-vision"
OLD_READER_SHA = "4829c210f71d"
NEW_READER = WS / "engine-r25p0216vision/strata-vision"
NAMES = ("PM", "P1K", "P2K")
BUDGET = {"PM": 1000, "P1K": 1000, "P2K": 2000}
READER = {"PM": "mtmd", "P1K": "own", "P2K": "own"}
COMMENTS = {"PM": "P2 as written (gate 2C-serve's SP): the daily's mtmd reader on the CPU at the 1,000-token budget - the reference",
            "P1K": "gate 2C-serve's SV: the own reader (engine-r25p0216vision) on the CPU at 1,000 tokens",
            "P2K": "the own reader on the CPU at 2,000 tokens (vision.max_tokens 2000: the only change from P1K)"}
_M = {}


def load(name, path):
    if name not in _M:
        spec = importlib.util.spec_from_file_location(name, path)
        m = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(m)
        _M[name] = m
    return _M[name]


def mk2c():
    return load("make_configs0217s2c_pic", MK2C)


def mkid():
    return load("make_configs0217id_pic", MKID)


def sha(p, n=None):
    h = hashlib.sha256(Path(p).read_bytes()).hexdigest()
    return h[:n] if n else h


def gate(a, status, detail):
    if getattr(a, "gates", None) and getattr(a, "gate", None):
        with open(a.gates, "a") as f:
            f.write(f"{a.gate} {status} {detail}\n")


def logname(log_dir, n):
    return str(Path(log_dir) / f"engine-g0217pic-{n}.log")


def recipe(n, log_dir, src_s2=S2):
    c = mk2c().recipe("SP" if n == "PM" else "SV", log_dir, src_s2, NEW_READER)
    if n == "P2K":
        c["vision"] = dict(c["vision"], max_tokens=BUDGET["P2K"])
    c["log"] = logname(log_dir, n)
    c["_comment"] = f"r26 v0.2.17 picture A/B (work/r26/gate-0217pic/make_configs0217pic.py): arm {n} = {COMMENTS[n]}. Measurement only, never served."
    return c


def cmd_make(a):
    out = Path(a.outdir)
    out.mkdir(parents=True, exist_ok=True)
    s1 = Path(a.src_s2a) if getattr(a, "src_s2a", None) else SRC_S2A
    s2 = Path(a.src_s2) if getattr(a, "src_s2", None) else S2
    for n in NAMES:
        (out / f"{n}.json").write_text(json.dumps(recipe(n, a.log_dir, s2), indent=1) + "\n")
    man = {"log_dir": str(a.log_dir), "made": list(NAMES), "src_s2a": str(s1), "src_s2": str(s2),
           "_shas": {"s2a": sha(s1) if s1.exists() else None, "s2": sha(s2) if s2.exists() else None, "mk2c": sha(MK2C), "mkid": sha(MKID)}}
    (out / "manifest.json").write_text(json.dumps(man, indent=1) + "\n")
    print(f"gate configs in {out}: {', '.join(NAMES)}")
    return cmd_check(a)


def problems(out, no_sha=False):
    bad = []
    try:
        man = json.loads((out / "manifest.json").read_text())
    except (OSError, ValueError):
        return ["manifest.json missing"]
    log_dir = man.get("log_dir")
    s1, s2 = Path(man.get("src_s2a") or SRC_S2A), Path(man.get("src_s2") or S2)
    for nm, p in (("s2a", s1), ("s2", s2), ("mk2c", MK2C), ("mkid", MKID)):
        if not p.exists() or sha(p) != man.get("_shas", {}).get(nm):
            bad.append(f"{p.name} changed since the configs were made")
    if bad:
        return bad
    bad += mkid().s2_problems(s2, s1)
    cf = {}
    for n in NAMES:
        p = out / f"{n}.json"
        if not p.exists():
            bad.append(f"{n}: config missing")
            continue
        cf[n] = json.loads(p.read_text())
        want = recipe(n, log_dir, s2)
        d = sorted(k for k in set(cf[n]) | set(want) if k != "_comment" and cf[n].get(k) != want.get(k))
        if d:
            bad.append(f"{n}: differs from its recipe now in {d}")
    if bad:
        return bad
    nolog = lambda c: {k: v for k, v in c.items() if k not in ("log", "_comment")}   # noqa: E731
    if nolog(cf["PM"]) != nolog(mk2c().recipe("SP", log_dir, s2, NEW_READER)):
        bad.append("PM is not gate 2C-serve's SP recipe (the log and the comment apart)")
    if nolog(cf["P1K"]) != nolog(mk2c().recipe("SV", log_dir, s2, NEW_READER)):
        bad.append("P1K is not gate 2C-serve's SV recipe (the log and the comment apart)")
    a_, b_ = copy.deepcopy(nolog(cf["P2K"])), copy.deepcopy(nolog(cf["P1K"]))
    a_["vision"].pop("max_tokens", None)
    b_["vision"].pop("max_tokens", None)
    if a_ != b_:
        bad.append("P2K differs from P1K beyond vision.max_tokens")
    for n, c in cf.items():
        v = c.get("vision") or {}
        args = [str(x) for x in c.get("args", [])]
        if c.get("exe") != str(E2) or c.get("server") != str(SRV2):
            bad.append(f"{n}: not engine-r26p0217s2 / strata-r26p0217's server")
        if "--vision" not in args:
            bad.append(f"{n}: no --vision")
        if v.get("gpu") is not False:
            bad.append(f"{n}: vision.gpu {v.get('gpu')!r} (want false: the CPU reader)")
        if v.get("max_tokens") != BUDGET[n]:
            bad.append(f"{n}: vision.max_tokens {v.get('max_tokens')!r} (want {BUDGET[n]})")
        if "min_tokens" in v:
            bad.append(f"{n}: vision.min_tokens set ({v['min_tokens']}): the budget is max_tokens alone")
        want_r = OLD_READER if READER[n] == "mtmd" else NEW_READER
        if v.get("exe") != str(want_r):
            bad.append(f"{n}: vision.exe {v.get('exe')} (want {want_r})")
        if c.get("log") != logname(log_dir, n):
            bad.append(f"{n}: log {c.get('log')}")
    if [{k: v for k, v in (c.get("vision") or {}).items() if k not in ("exe", "max_tokens")} for c in cf.values()].count(
            {k: v for k, v in (cf["PM"].get("vision") or {}).items() if k not in ("exe", "max_tokens")}) != 3:
        bad.append("the arms' vision sections differ beyond exe / max_tokens (mmproj, model, threads, gpu must be the same)")
    if not no_sha:
        if not OLD_READER.is_file() or sha(OLD_READER, 12) != OLD_READER_SHA:
            bad.append(f"{OLD_READER} is not the daily's mtmd reader {OLD_READER_SHA}")
        rs = NEW_READER.parent / "strata-vision.SHA256"
        if not NEW_READER.is_file() or not rs.is_file() or sha(NEW_READER, 12) != rs.read_text()[:12]:
            bad.append(f"{NEW_READER} missing or not its SHA256 file's")
        es = E2.parent / "SHA256"
        if not E2.is_file() or not es.is_file() or sha(E2, 12) != es.read_text()[:12]:
            bad.append(f"{E2} missing or not its SHA256 file's")
    return bad


def cmd_check(a):
    bad = problems(Path(a.outdir), getattr(a, "no_sha", False))
    line = ("CONFIG CHECK OK: PM = gate 2C-serve's SP (the daily's mtmd reader, 1,000 tokens), P1K = its SV (the own reader, 1,000), "
            "P2K = P1K at vision.max_tokens 2000 (the only change); all P2's served form on engine-r26p0217s2 with a CPU reader"
            + ("" if getattr(a, "no_sha", False) else "; the engine and both readers = their recorded sha256")
            if not bad else "CONFIG CHECK FAILED: " + "; ".join(bad))
    print(line)
    gate(a, "FAIL" if bad else "PASS", line[:400])
    return 1 if bad else 0


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    sp = ap.add_subparsers(dest="cmd", required=True)
    p = sp.add_parser("make")
    p.add_argument("outdir")
    p.add_argument("--log-dir", required=True)
    p.add_argument("--src-s2a")
    p.add_argument("--src-s2")
    q = sp.add_parser("check")
    q.add_argument("outdir")
    for x in (p, q):
        x.add_argument("--no-sha", action="store_true")
        x.add_argument("--gate")
        x.add_argument("--gates")
    a = ap.parse_args()
    return {"make": cmd_make, "check": cmd_check}[a.cmd](a)


if __name__ == "__main__":
    sys.exit(main())
