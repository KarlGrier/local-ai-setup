#!/usr/bin/env python3
"""make_configs0216s2d.py - the arm configs of THE v0.2.16 PORT'S GATE 2D (the pinned defaults one at a time;
results/r25/STAGE2-PLAN-1119.md "2D"; the driver work/r25/gate-0216s2d/gap-gate0216s2d.sh, the rules gate0216s2d_rules.py).
Written 2026-11-20 at the desk, NOT RUN on a gap (only `make` / `check` into scratch/ and the rules' selftest ran). The gate's
configs are written AT RUN TIME into the gate's own folder (results/r25/gate-0216s2d-PART/configs/; the dry run and the mock:
their scratch), never into configs/. Every source config is only read; nothing is written outside OUTDIR and --log-dir.

  make OUTDIR --part d1|d2 --log-dir DIR [--src-s1 P] [--src-s2 P] [--no-sha] [--gate G --gates F]   configs + manifest, check
  check OUTDIR [--no-sha] [--gate G --gates F]          every config = its recipe recomputed now

THE TWO PARTS (one arm each, judged on its own against P2; Karl's order 11-19: KV host DMA first):
  d1 (gate 2D-1)  PD = P2 + STRATA_KV_HOST_DMA=1   (P2 pins it to 0: the one value that changes)
  d2 (gate 2D-2)  PK = P2 + STRATA_KV_PREFETCH=1   (P2 does not set it: the one key added; the engine's default is off)

SOURCES (read only): results/r25/port0216/r25-port0216-s1.json and r25-port0216-s2.json (P2, written by gate 2A's maker
`s2 --write`; never served), and the two reviewed makers whose recipes are reused UNCHANGED (imported, never copied):
work/r25/gate-0216s2b/make_configs0216s2b.py (2B's served P2) and work/r25/gate-0216s2a/make_configs0216s2a.py (2A's CLI
form P2H, and its s2_problems). --src-s1 / --src-s2 replace the s1 / s2 files ONLY for the mock test and the selftest.

RECIPES (each its own engine log in --log-dir, engine-g0216s2d-NAME.log: never a served or shared config's log):
  P2    gate 2B's P2, exactly (make_configs0216s2b.recipe("P2")): r25-port0216-s2.json's test form + the decode
        instrumentation INSTR, --max-context 262144, STRATA_ADAPT_FETCH=2 - the port as served on the test port. Every cold
        start of the base arm (tag letter P).
  PD    P2 with STRATA_KV_HOST_DMA "0" -> "1"; nothing else (d1; tag letter D).
  PK    P2 with STRATA_KV_PREFETCH "1" added; nothing else (d2; tag letter K).
  P2H   gate 2A's P2H, exactly (make_configs0216s2a.recipe("P2H")): P2's test form without STRATA_ADAPT_FETCH at
        --max-context 131072 - the CLI form 2A's exact7 reference (e7ref.json) and its long40 run p216 ran on.
  PDH   P2H with STRATA_KV_HOST_DMA "0" -> "1" (d1).          PKH   P2H with STRATA_KV_PREFETCH "1" added (d2).
  Part d1 makes P2, PD, P2H, PDH; part d2 makes P2, PK, P2H, PKH.

CHECKS (`check`; every one must hold, else CONFIG CHECK FAILED and the gate does not open):
  - the s2 file = its recipe from the s1 file now (gate 2A's s2_problems, imported); the sources' sha256 at `make` = now;
  - every config = its recipe recomputed now (key by key, the comment apart);
  - P2 = 2B's P2 recipe and P2H = 2A's P2H recipe, apart from the log and the comment;
  - THE ONLY CHANGE: the arm (PD / PK) = P2 and its CLI form (PDH / PKH) = P2H in every key - args, server, exe, sampling,
    every other env value - apart from the log, the comment and exactly the one env key of the part, at "1"; in P2 / P2H
    that key is "0" (d1, the pin) or absent (d2);
  - the served pair: engine-r25p0216s2/strata, strata-r25p0216's server; --max-context 262144; STRATA_ADAPT_FETCH=2 and no
    other fetch / read-back key; INSTR exactly; the CLI pair: no fetch / read-back key, no INSTR key, --max-context 131072;
  - all: the standard sampling (T 1.0 / 0.95 / 20 / min-p 0.05); STRATA_HC_UPMIX=1; STRATA_PREFILL_V2=1; STRATA_GR_FORK=0;
    --kv-resident 32768 (args and user_args); the other four new pins (MTP_BATCH_F16, WINDOW_WARM, TOOL_MARKUP_RETRY,
    OOMD_PACER) at 0 and --conversation-spill-mib 0; its log in --log-dir under the gate's name;
  - unless --no-sha: the engine exists and = its SHA256 file.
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
SRC_S1 = WS / "results/r25/port0216/r25-port0216-s1.json"
S2 = WS / "results/r25/port0216/r25-port0216-s2.json"
MK2A = WS / "work/r25/gate-0216s2a/make_configs0216s2a.py"
MK2B = WS / "work/r25/gate-0216s2b/make_configs0216s2b.py"
E2 = WS / "engine-r25p0216s2/strata"
SRV2 = WS / "strata-r25p0216/terminal/serve/server.py"     # (v0.2.16 layout)
SWITCH = {"d1": ("STRATA_KV_HOST_DMA", "1"), "d2": ("STRATA_KV_PREFETCH", "1")}
BASE_VAL = {"d1": "0", "d2": None}                         # the key's value in P2 / P2H (None: not set)
ARM = {"d1": "PD", "d2": "PK"}
NAMES = {"d1": ("P2", "PD", "P2H", "PDH"), "d2": ("P2", "PK", "P2H", "PKH")}
BASE_OF = {"PD": "P2", "PK": "P2", "PDH": "P2H", "PKH": "P2H"}
SERVED, CLI = ("P2", "PD", "PK"), ("P2H", "PDH", "PKH")
INSTR = {"STRATA_DEBUG": "1", "STRATA_DECODE_TIMING": "1", "STRATA_SPEC_DEPTH": "1"}
OTHER_PINS = {"STRATA_MTP_BATCH_F16": "0", "STRATA_WINDOW_WARM": "0", "STRATA_TOOL_MARKUP_RETRY": "0", "STRATA_OOMD_PACER": "0"}
ARG_PINS = {"--conversation-spill-mib": "0"}
FETCH_PREFIX = "STRATA_ADAPT_FETCH"
VERIFY = ("STRATA_ADAPT_FETCH_VERIFY", "STRATA_ADAPT_CHECKRES")
CTX = {"served": "262144", "cli": "131072"}
STANDARD = {"temperature": 1.0, "top_p": 0.95, "top_k": 20, "min_p": 0.05}
COMMENTS = {
    "P2": "gate 2B's P2 (r25-port0216-s2.json's test form + INSTR: the port as served, v2 on, the fork off, KV host DMA pinned 0)",
    "PD": "P2 + STRATA_KV_HOST_DMA=1 (the only change: the prompt path's K/V reaches the host copy by DMA)",
    "PK": "P2 + STRATA_KV_PREFETCH=1 (the only change: the next streamed layer's K/V prefix staged on its own stream)",
    "P2H": "gate 2A's P2H (P2's CLI form, no STRATA_ADAPT_FETCH, --max-context 131072: 2A's exact7 reference and long40 p216)",
    "PDH": "P2H + STRATA_KV_HOST_DMA=1 (exact7 against 2A's reference, long40 against 2A's p216)",
    "PKH": "P2H + STRATA_KV_PREFETCH=1 (exact7 against 2A's reference, long40 against 2A's p216)",
}
_M = {}


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def mk2a():
    if "a" not in _M:
        _M["a"] = load("make_configs0216s2a_g2d", MK2A)
    return _M["a"]


def mk2b():
    if "b" not in _M:
        _M["b"] = load("make_configs0216s2b_g2d", MK2B)
    return _M["b"]


def sha(p, n=None):
    h = hashlib.sha256(Path(p).read_bytes()).hexdigest()
    return h[:n] if n else h


def gate(a, status, detail):
    if getattr(a, "gates", None) and getattr(a, "gate", None):
        with open(a.gates, "a") as f:
            f.write(f"{a.gate} {status} {detail}\n")


def logname(log_dir, n):
    return str(Path(log_dir) / f"engine-g0216s2d-{n}.log")


def part_of(n):
    return "d1" if n in ("PD", "PDH") else "d2" if n in ("PK", "PKH") else None


def recipe(n, log_dir, src_s2=S2):
    """the config NAME: P2 = 2B's recipe, P2H = 2A's recipe (their own functions), an arm = its base + the one key"""
    if n in BASE_OF:
        c = recipe(BASE_OF[n], log_dir, src_s2)
        k, v = SWITCH[part_of(n)]
        c["env"] = dict(c["env"], **{k: v})
    elif n == "P2":
        c = mk2b().recipe("P2", log_dir, src_s2)
    elif n == "P2H":
        c = mk2a().recipe("P2H", log_dir, src_s2)
    else:
        raise ValueError(n)
    c["log"] = logname(log_dir, n)
    c["_comment"] = (f"r25 v0.2.16 gate 2D (work/r25/gate-0216s2d/make_configs0216s2d.py): arm {n} = {COMMENTS[n]}. "
                     "Measurement only, never served.")
    return c


def cmd_make(a):
    out = Path(a.outdir)
    out.mkdir(parents=True, exist_ok=True)
    s1 = Path(a.src_s1) if getattr(a, "src_s1", None) else SRC_S1
    s2 = Path(a.src_s2) if getattr(a, "src_s2", None) else S2
    for n in NAMES[a.part]:
        (out / f"{n}.json").write_text(json.dumps(recipe(n, a.log_dir, s2), indent=1) + "\n")
    man = {"part": a.part, "log_dir": str(a.log_dir), "made": list(NAMES[a.part]), "src_s1": str(s1), "src_s2": str(s2),
           "_shas": {"s1": sha(s1) if s1.exists() else None, "s2": sha(s2) if s2.exists() else None,
                     "mk2a": sha(MK2A), "mk2b": sha(MK2B)}}
    (out / "manifest.json").write_text(json.dumps(man, indent=1) + "\n")
    print(f"gate configs in {out}: {', '.join(NAMES[a.part])} (part {a.part}; stage-2 source {s2}, from {s1.name})")
    return cmd_check(a)


def arg_of(c, k):
    x = [str(v) for v in c.get("args", [])]
    return [x[i + 1] if i + 1 < len(x) else None for i, v in enumerate(x) if v == k]


def only_change(arm, base, key, val, base_val):
    """the arm differs from its base only in the log, the comment and env[key] (arm: val; base: base_val / unset)"""
    bad = []
    top = sorted(k for k in set(arm) | set(base) if k not in ("log", "_comment", "env") and arm.get(k) != base.get(k))
    if top:
        bad.append(f"differs from its base beyond the log / comment / env in {top}")
    ea, eb = arm.get("env", {}), base.get("env", {})
    de = sorted(k for k in set(ea) | set(eb) if ea.get(k) != eb.get(k))
    if de != [key]:
        bad.append(f"its env differs from its base's in {de} (want exactly [{key!r}])")
    if ea.get(key) != val:
        bad.append(f"{key}={ea.get(key, 'unset')} (want {val})")
    if eb.get(key) != base_val:
        bad.append(f"the base's {key}={eb.get(key, 'unset')} (want {base_val if base_val is not None else 'unset'})")
    return bad


def problems(out, no_sha=False):
    bad = []
    try:
        man = json.loads((out / "manifest.json").read_text())
    except (OSError, ValueError):
        return ["manifest.json missing"]
    part, log_dir = man.get("part"), man.get("log_dir")
    if part not in NAMES:
        return [f"manifest part {part!r} (want d1 or d2)"]
    s1, s2 = Path(man.get("src_s1") or SRC_S1), Path(man.get("src_s2") or S2)
    for nm, p in (("s1", s1), ("s2", s2), ("mk2a", MK2A), ("mk2b", MK2B)):
        if not p.exists() or sha(p) != man.get("_shas", {}).get(nm):
            bad.append(f"{p.name} changed since the configs were made")
    if bad:
        return bad
    bad += mk2a().s2_problems(s2, s1)
    cfgs = {}
    for n in NAMES[part]:
        p = out / f"{n}.json"
        if not p.exists():
            bad.append(f"{n}: config missing")
            continue
        cfgs[n] = json.loads(p.read_text())
        want = recipe(n, log_dir, s2)
        d = sorted(k for k in set(cfgs[n]) | set(want) if k != "_comment" and cfgs[n].get(k) != want.get(k))
        if d:
            bad.append(f"{n}: differs from its recipe now in {d}")
    if bad:
        return bad
    noskip = lambda c: {k: v for k, v in c.items() if k not in ("log", "_comment")}   # noqa: E731
    if noskip(cfgs["P2"]) != noskip(mk2b().recipe("P2", log_dir, s2)):
        bad.append("P2 is not gate 2B's P2 recipe (the log and the comment apart)")
    if noskip(cfgs["P2H"]) != noskip(mk2a().recipe("P2H", log_dir, s2)):
        bad.append("P2H is not gate 2A's P2H recipe (the log and the comment apart)")
    key, val = SWITCH[part]
    arm = ARM[part]
    for a_, b_ in ((arm, "P2"), (arm + "H", "P2H")):
        bad += [f"{a_}: {x}" for x in only_change(cfgs[a_], cfgs[b_], key, val, BASE_VAL[part])]
    for n, c in cfgs.items():
        e = c.get("env", {})
        served = n in SERVED
        if c.get("exe") != str(E2) or c.get("server") != str(SRV2):
            bad.append(f"{n}: not engine-r25p0216s2 / strata-r25p0216's server ({c.get('exe')}, {c.get('server')})")
        if c.get("sampling") != STANDARD:
            bad.append(f"{n}: sampling {c.get('sampling')}")
        for k, v in (("STRATA_HC_UPMIX", "1"), ("STRATA_PREFILL_V2", "1"), ("STRATA_GR_FORK", "0")):
            if e.get(k) != v:
                bad.append(f"{n}: {k}={e.get(k, 'unset')} (want {v})")
        fk = {k: v for k, v in e.items() if k.startswith(FETCH_PREFIX) or k in VERIFY}
        if fk != ({"STRATA_ADAPT_FETCH": "2"} if served else {}):
            bad.append(f"{n}: fetch / read-back keys {fk} (want {'STRATA_ADAPT_FETCH=2 only' if served else 'none: the CLI form'})")
        ik = {k: e[k] for k in INSTR if k in e}
        if ik != (INSTR if served else {}):
            bad.append(f"{n}: instrumentation keys {ik} (want {'INSTR exactly' if served else 'none: the CLI form'})")
        ctx = CTX["served" if served else "cli"]
        if arg_of(c, "--max-context") != [ctx]:
            bad.append(f"{n}: --max-context {arg_of(c, '--max-context')} (want [{ctx!r}])")
        if arg_of(c, "--kv-resident") != ["32768"] or c.get("user_args") != ["--kv-resident", "32768"]:
            bad.append(f"{n}: --kv-resident {arg_of(c, '--kv-resident')} / user_args {c.get('user_args')} (want 32768: K/V streams past it)")
        for k, v in OTHER_PINS.items():
            if e.get(k) != v:
                bad.append(f"{n}: {k}={e.get(k, 'unset')} (want {v})")
        for k, v in ARG_PINS.items():
            if arg_of(c, k) != [v]:
                bad.append(f"{n}: {k} {arg_of(c, k)} (want [{v!r}])")
        want_sw = val if n in (arm, arm + "H") else BASE_VAL[part]
        if e.get(key) != want_sw:
            bad.append(f"{n}: {key}={e.get(key, 'unset')} (want {want_sw if want_sw is not None else 'unset'})")
        other = SWITCH["d2" if part == "d1" else "d1"]
        want_other = "0" if other[0] == "STRATA_KV_HOST_DMA" else None
        if e.get(other[0]) != want_other:
            bad.append(f"{n}: {other[0]}={e.get(other[0], 'unset')} (want {want_other if want_other is not None else 'unset'}: "
                       "the other part's switch stays as in P2)")
        if c.get("log") != logname(log_dir, n):
            bad.append(f"{n}: log {c.get('log')}")
    if not no_sha:
        sf = E2.parent / "SHA256"
        if not E2.is_file() or not sf.is_file() or sha(E2, 12) != sf.read_text()[:12]:
            bad.append(f"{E2} missing or not its SHA256 file's")
    return bad


def cmd_check(a):
    out = Path(a.outdir)
    bad = problems(out, getattr(a, "no_sha", False))
    try:
        part = json.loads((out / "manifest.json").read_text()).get("part")
    except (OSError, ValueError):
        part = None
    k, v = SWITCH.get(part, ("?", "?"))
    line = (f"CONFIG CHECK OK: part {part}: P2 = gate 2B's P2, P2H = gate 2A's P2H (r25-port0216-s2.json its recipe); "
            f"{ARM.get(part)} = P2 and {ARM.get(part)}H = P2H with only {k}={v} changed (in P2: "
            f"{BASE_VAL.get(part) if BASE_VAL.get(part) is not None else 'unset'}); served at 262144 with STRATA_ADAPT_FETCH=2 "
            "and INSTR, the CLI forms at 131072; --kv-resident 32768 everywhere"
            + ("" if getattr(a, "no_sha", False) else "; the engine = its SHA256 file")
            if not bad else "CONFIG CHECK FAILED: " + "; ".join(bad))
    print(line)
    gate(a, "FAIL" if bad else "PASS", line[:400])
    return 1 if bad else 0


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    sp = ap.add_subparsers(dest="cmd", required=True)
    p = sp.add_parser("make")
    p.add_argument("outdir")
    p.add_argument("--part", required=True, choices=sorted(NAMES))
    p.add_argument("--log-dir", required=True)
    p.add_argument("--src-s1")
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
