#!/usr/bin/env python3
"""make_configs_confirm.py - the arm configs of THE v0.2.13 PORT'S DECODE CONFIRMATION GAP (Karl 11-10;
work/r23/confirm-0213/gap-confirm0213.sh, the rules confirm0213_rules.py's THE ARMS). Written 2026-11-10 at the desk.
The configs are written AT RUN TIME into the gap's own folder (results/r23/port-0213/confirm/configs/; the dry run and the
mock: their scratch), never into configs/. Every source is only read: the baseline gate's own configs
(results/r23/port-0213/gate/configs/, made by work/r23/gate-0213/make_configs0213.py at 11-10 18:04 and run by the gate).

  make OUTDIR --log-dir DIR [--gate-dir D] [--no-sha] [--gate G --gates F]   the configs + manifest.json, then `check`
  check OUTDIR [--gate-dir D] [--no-sha] [--gate G --gates F]                every config = its recipe recomputed now

RECIPES (each its own engine log in --log-dir, engine-c0213-NAME.log):
  B   the gate's B.json    + STRATA_DECODE_TIMING=1 + STRATA_DEBUG=1
  P   the gate's P.json    + STRATA_DECODE_TIMING=1 + STRATA_DEBUG=1
  PX  the gate's P.json    + STRATA_DECODE_TIMING=1 + STRATA_DEBUG=1 + STRATA_NO_IQ4XS512=1 + STRATA_DISPATCH_STATS=0
  FX  the gate's X28U.json + STRATA_DECODE_TIMING=1 + STRATA_DEBUG=1   (the fallback: x28h + U on engine-r22p028x, fetch off)
  FP  the gate's PH.json   + STRATA_DECODE_TIMING=1 + STRATA_DEBUG=1   (the fallback: the port's CLI form, fetch off)

CHECKS (`check`; every one must hold, else CONFIG CHECK FAILED and the gap does not open):
  - the gate's configs are what the gate ran: make_configs0213.py's own problems() on the gate's configs folder is empty
    (each = its recipe recomputed now, the source configs' sha256 = the gate's manifest, the engine shas unless --no-sha);
  - the gate's B / P / X28U / PH and its manifest have the sha256 recorded here at `make` (manifest.json);
  - each config = its recipe now (every key but _comment), and = its source config + exactly its added keys (the env only;
    log and _comment aside, nothing else differs);
  - the standard sampling (T 1.0 / 0.95 / 20 / min-p 0.05), 127.0.0.1:8081; STRATA_ADAPT_FETCH = 2 on B / P / PX and absent on
    FX / FP; no other STRATA_ADAPT_FETCH* key; the exe and the server.py per arm (B, FX: strata-r22p028x's server; P, PX, FP:
    strata-r23p0213's); its log in --log-dir under this gap's name, never a served or shared config's log;
  - unless --no-sha: the binaries (B engine-r23afetch 153ce47d3ef0, P / PX / FP engine-r23p0213 639dfb1b7042, FX
    engine-r22p028x f4c4f654fb24); STRATA_DECODE_TIMING's name in all three binaries, STRATA_NO_IQ4XS512 and
    STRATA_DISPATCH_STATS in the port's, STRATA_DEBUG in none (server-side only).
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
GATE_CFG = WS / "results/r23/port-0213/gate/configs"
MK13 = WS / "work/r23/gate-0213/make_configs0213.py"
NAMES = ("B", "P", "PX", "FX", "FP")
SRC = {"B": "B.json", "P": "P.json", "PX": "P.json", "FX": "X28U.json", "FP": "PH.json"}
BOTH = {"STRATA_DECODE_TIMING": "1", "STRATA_DEBUG": "1"}
ADD = {"B": BOTH, "P": BOTH, "PX": dict(BOTH, STRATA_NO_IQ4XS512="1", STRATA_DISPATCH_STATS="0"), "FX": BOTH, "FP": BOTH}
EXE = {"B": WS / "engine-r23afetch/strata", "P": WS / "engine-r23p0213/strata", "PX": WS / "engine-r23p0213/strata",
       "FX": WS / "engine-r22p028x/strata", "FP": WS / "engine-r23p0213/strata"}
SHA = {"B": "153ce47d3ef0", "P": "639dfb1b7042", "PX": "639dfb1b7042", "FX": "f4c4f654fb24", "FP": "639dfb1b7042"}
SRV = {"B": WS / "strata-r22p028x/serve/server.py", "FX": WS / "strata-r22p028x/serve/server.py",
       "P": WS / "strata-r23p0213/serve/server.py", "PX": WS / "strata-r23p0213/serve/server.py",
       "FP": WS / "strata-r23p0213/serve/server.py"}
FETCH = {"B": "2", "P": "2", "PX": "2", "FX": None, "FP": None}
STANDARD = {"temperature": 1.0, "top_p": 0.95, "top_k": 20, "min_p": 0.05}
SERVED_LOGS = ("engine-P028x.log", "engine-P0213x.log", "engine-P0213x-af2.log")
COMMENTS = {"B": "the daily as served (the gate's B.json)", "P": "the port as served (the gate's P.json)",
            "PX": "the port as served + STRATA_NO_IQ4XS512=1 + STRATA_DISPATCH_STATS=0 (the gate's P.json)",
            "FX": "the fallback: x28h + U, fetch off, served (the gate's X28U.json)",
            "FP": "the fallback: the port's CLI form, fetch off, served (the gate's PH.json)"}
_M = {}


def mk13():
    if "mk" not in _M:
        spec = importlib.util.spec_from_file_location("make_configs0213_cm", MK13)
        m = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(m)
        _M["mk"] = m
    return _M["mk"]


def sha(p, n=None):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 22), b""):
            h.update(b)
    return h.hexdigest()[:n] if n else h.hexdigest()


def gate(a, status, detail):
    if getattr(a, "gates", None) and getattr(a, "gate", None):
        with open(a.gates, "a") as f:
            f.write(f"{a.gate} {status} {detail}\n")


def logname(log_dir, n):
    return str(Path(log_dir) / f"engine-c0213-{n}.log")


def recipe(n, log_dir, gate_dir):
    c = json.loads((Path(gate_dir) / SRC[n]).read_text())
    c["env"] = dict(c.get("env", {}), **ADD[n])
    c["log"] = logname(log_dir, n)
    c["_comment"] = (f"r23 v0.2.13 decode confirmation gap (work/r23/confirm-0213/make_configs_confirm.py): arm {n} = "
                     f"{COMMENTS[n]} + STRATA_DECODE_TIMING=1 + STRATA_DEBUG=1. Measurement only, never served.")
    return c


def cmd_make(a):
    out = Path(a.outdir)
    out.mkdir(parents=True, exist_ok=True)
    for n in NAMES:
        (out / f"{n}.json").write_text(json.dumps(recipe(n, a.log_dir, a.gate_dir), indent=1) + "\n")
    gd = Path(a.gate_dir)
    man = {"log_dir": str(a.log_dir), "gate_dir": str(gd), "made": list(NAMES),
           "_shas": {f: sha(gd / f) for f in sorted(set(SRC.values())) + ["manifest.json"]}}
    (out / "manifest.json").write_text(json.dumps(man, indent=1) + "\n")
    print(f"confirmation configs in {out}: {', '.join(NAMES)}")
    return cmd_check(a)


def problems(out, gate_dir, no_sha=False):
    bad = []
    out, gd = Path(out), Path(gate_dir)
    try:
        man = json.loads((out / "manifest.json").read_text())
    except (OSError, ValueError):
        return ["manifest.json missing"]
    if man.get("gate_dir") != str(gd):
        bad.append(f"made from {man.get('gate_dir')}, checked against {gd}")
    p13 = mk13().problems(gd, no_sha)
    if p13:
        bad.append("the gate's configs are not what the gate ran (make_configs0213.py check): " + "; ".join(p13)[:400])
    for f, s in man.get("_shas", {}).items():
        if not (gd / f).exists() or sha(gd / f) != s:
            bad.append(f"the gate's {f} changed since the configs were made")
    log_dir = man.get("log_dir")
    for n in NAMES:
        p = out / f"{n}.json"
        if not p.exists():
            bad.append(f"{n}: config missing")
            continue
        c = json.loads(p.read_text())
        want = recipe(n, log_dir, gd)
        d = sorted(k for k in set(c) | set(want) if k != "_comment" and c.get(k) != want.get(k))
        if d:
            bad.append(f"{n}: differs from its recipe now in {d}")
        src = json.loads((gd / SRC[n]).read_text())
        dtop = sorted(k for k in set(c) | set(src) if k not in ("env", "log", "_comment") and c.get(k) != src.get(k))
        if dtop:
            bad.append(f"{n}: differs from the gate's {SRC[n]} beyond the env / log in {dtop}")
        e, se = c.get("env", {}), src.get("env", {})
        extra = {k: v for k, v in e.items() if se.get(k) != v}
        gone = sorted(k for k in se if k not in e)
        if extra != ADD[n] or gone:
            bad.append(f"{n}: env beyond the gate's {SRC[n]} is {extra} (want {ADD[n]}), dropped {gone}")
        if c.get("sampling") != STANDARD:
            bad.append(f"{n}: sampling {c.get('sampling')}")
        if c.get("port") != 8081 or c.get("host") != "127.0.0.1":
            bad.append(f"{n}: {c.get('host')}:{c.get('port')} (want 127.0.0.1:8081)")
        fk = {k: v for k, v in e.items() if k.startswith("STRATA_ADAPT_FETCH")}
        if fk != ({"STRATA_ADAPT_FETCH": FETCH[n]} if FETCH[n] else {}):
            bad.append(f"{n}: fetch keys {fk}")
        if c.get("exe") != str(EXE[n]):
            bad.append(f"{n}: exe {c.get('exe')} (want {EXE[n]})")
        if c.get("server") != str(SRV[n]):
            bad.append(f"{n}: server {c.get('server')} (want {SRV[n]})")
        if c.get("log") != logname(log_dir, n) or Path(c.get("log", "")).name in SERVED_LOGS:
            bad.append(f"{n}: log {c.get('log')}")
        if e.get("STRATA_ROUTE_TAIL_SKIP") != "0" or len([x for x in e.get("CUDA_VISIBLE_DEVICES", "").split(",") if x]) != 2:
            bad.append(f"{n}: not the two-GPU form with STRATA_ROUTE_TAIL_SKIP=0")
    if not no_sha:
        data = {}
        for n in NAMES:
            if not EXE[n].is_file() or sha(EXE[n], 12) != SHA[n]:
                bad.append(f"{n}: {EXE[n]} is not {SHA[n]}")
                continue
            if EXE[n] not in data:
                data[EXE[n]] = EXE[n].read_bytes()
        for exe, b in data.items():
            want = [b"STRATA_DECODE_TIMING\0"] + ([b"STRATA_NO_IQ4XS512\0", b"STRATA_DISPATCH_STATS\0"]
                                                  if exe == EXE["P"] else [])
            miss = [w.decode().rstrip("\0") for w in want if w not in b]
            if miss:
                bad.append(f"{exe} does not read {miss}")
            if b"STRATA_DEBUG" in b:
                bad.append(f"{exe} reads STRATA_DEBUG (it must stay server-side)")
    return bad


def cmd_check(a):
    bad = problems(a.outdir, a.gate_dir, getattr(a, "no_sha", False))
    line = ("CONFIG CHECK OK: B / P / PX = the gate's B / P / P + STRATA_DECODE_TIMING=1 + STRATA_DEBUG=1 (PX + STRATA_NO_IQ4XS512=1 + "
            "STRATA_DISPATCH_STATS=0); FX / FP = the gate's X28U / PH + the same two (fetch off); the gate's configs are its "
            "recipes now (make_configs0213.py check)" + ("" if getattr(a, "no_sha", False) else
                                                       "; engines 153ce47d3ef0 / 639dfb1b7042 / f4c4f654fb24 read their switches")
            if not bad else "CONFIG CHECK FAILED: " + "; ".join(bad))
    print(line)
    gate(a, "FAIL" if bad else "PASS", line[:300])
    return 1 if bad else 0


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    sp = ap.add_subparsers(dest="cmd", required=True)
    for name in ("make", "check"):
        p = sp.add_parser(name)
        p.add_argument("outdir")
        if name == "make":
            p.add_argument("--log-dir", required=True)
        p.add_argument("--gate-dir", default=str(GATE_CFG))
        p.add_argument("--no-sha", action="store_true")
        p.add_argument("--gate")
        p.add_argument("--gates")
    a = ap.parse_args()
    return {"make": cmd_make, "check": cmd_check}[a.cmd](a)


if __name__ == "__main__":
    sys.exit(main())
