#!/usr/bin/env python3
"""make_configs0217s2c.py - r26 (written 2026-11-20 by work/r26/gate-0217s2c/scratch/make_gate0217s2c.py from the reviewed
work/r25/gate-0216s2c/make_configs0216s2c.py, every change counted there): the arm configs of GATE 2C-SERVE ON v0.2.17. P2 =
results/r26/port0217/r26-port0217-s2.json (engine-r26p0217s2, strata-r26p0217/terminal); its recipe check is the identity gate's
(work/r26/gate-0217id/make_configs0217id.py s2_problems: r26's file = its recipe from 2A's r26-port0217-s2.json, imported
read-only) in place of 2B's; SV's reader is engine-r25p0216vision/strata-vision, REUSED (no reader input changed between v0.2.16
and v0.2.17: the driver's reader_src). The r25 text, renamed:
the arm configs of THE v0.2.17 PORT'S GATE 2C-SERVE (results/r25/GATE-2C-PLAN-1120.md parts 2-6;
results/r25/GATE-2C-1120.md; the driver work/r26/gate-0217s2c/gap-gate0217s2c.sh, the rules gate0217s2c_rules.py). Written
2026-11-20 at the desk, NOT RUN on a gap (only `make` / `check` into scratch/ and the rules' selftest ran). Copied, then changed:
gate 2B's work/r25/gate-0216s2b/make_configs0216s2b.py (its recipes, its checks; P2's recipe check s2_problems imported from it,
read-only). The gate's configs are written AT RUN TIME into the gate's own folder (results/r26/gate-0217s2c/configs/; the dry run
and the mock: their scratch), never into configs/. Every source config is only read; nothing is written outside OUTDIR.

  make OUTDIR --log-dir DIR [--src-s2a P] [--src-s2 P] [--reader EXE] [--no-sha] [--gate G --gates F]   configs + manifest, check
  check OUTDIR [--no-sha] [--gate G --gates F]          every config = its recipe recomputed now

SOURCES (read only): configs/P028x.json (the daily), results/r25/port0216/r25-port0216-s2.json (2A's P2: the recipe's source) and
results/r26/port0217/r26-port0217-s2.json (P2, never served). --src-s2a / --src-s2 replace them ONLY for the mock test and the selftest.

RECIPES (each its own engine log in --log-dir, engine-g0217s2c-NAME.log):
  TB   the daily's TEST FORM (switch_rules.py test_form: no --vision / vision / fallback / guard key) + the model guard's key
       ("model_not_running", the daily's own) back - the live tool-call test, the undeclared probe and the guard on the daily
  TP   P2's test form + P2's guard key - the same three on the port (STRATA_GR_FORK=0, STRATA_PREFILL_V2=1, "undeclared_tool_calls":
       "call", "tool_markup_retry": false)
  SP   P2 exactly as written in r26-port0217-s2.json (its SERVED form: --vision, the vision section with the daily's mtmd reader
       engine-r22p021/strata-vision, the fallback key, the guard key) with its own log - the server-process pins, keep=1's engine
       half, the guard, the pictures through the mtmd reader
  SV   SP with ONE change: vision.exe = v0.2.17's own reader (the port's strata-vision, work/r25/gate-0216s2c/build-vision0216.sh
       -> engine-r25p0216vision/strata-vision) - the pictures through the own reader. Not made while that reader is not built
       (manifest "sv": "not built"; the rules then say pictures NOT DECIDED)
CHECKS (`check`; every one must hold, else CONFIG CHECK FAILED and the gate does not open):
  - the s2 file = its recipe from 2A's P2 file now (the identity gate's check, via make_configs0217id.py); the sources' sha256 at
    `make` = now;
  - every config = its recipe recomputed now (key by key);
  - TB's exe / server = the daily's (engine-r23afetch 153ce47d3ef0, strata-r22p028x); TP / SP / SV's = engine-r26p0217s2 /
    strata-r26p0217/terminal/serve/server.py;
  - every config: "undeclared_tool_calls": "call"; the guard key with the DeepSeek text; the standard sampling; STRATA_ADAPT_FETCH=2;
    P2's: "tool_markup_retry": false, STRATA_GR_FORK=0, STRATA_PREFILL_V2=1, STRATA_STREAM_WRITE_TIMEOUT_S=0,
    STRATA_BLOCKING_CONSOLE=1 (the server-process pins);
  - TB / TP without --vision / vision / fallback; SP / SV with --vision, the same vision section apart from the exe (gpu false:
    the CPU reader), SP's exe the daily's mtmd reader (its sha 4829c210f71d), SV's the port's reader (= its SHA256 file);
  - unless --no-sha: the engines' sha256 as above.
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
C = WS / "configs"
SWR = WS / "work/r23/switch-gap/switch_rules.py"
MKID = WS / "work/r26/gate-0217id/make_configs0217id.py"   # (the r26 P2 recipe, read only)
CFG_B = C / "P028x.json"
SRC_S2A = WS / "results/r25/port0216/r25-port0216-s2.json"
S2 = WS / "results/r26/port0217/r26-port0217-s2.json"
E2 = WS / "engine-r26p0217s2/strata"
EAF = WS / "engine-r23afetch/strata"
B_SHA = "153ce47d3ef0"
OLD_READER = WS / "engine-r22p021/strata-vision"         # the daily's mtmd reader (P028x / P2 vision.exe)
OLD_READER_SHA = "4829c210f71d"
NEW_READER = WS / "engine-r25p0216vision/strata-vision"   # v0.2.17's own reader, built by build-vision0216.sh (reused: reader_src)
SRV2 = WS / "strata-r26p0217/terminal/serve/server.py"
SRV28 = WS / "strata-r22p028x/serve/server.py"
GUARD = "model_not_running"
DS_MODEL = "deepseek-v4.1-flash"
GUARD_TEXT = "DeepSeek isn't running"
SERVER_PINS = {"STRATA_STREAM_WRITE_TIMEOUT_S": "0", "STRATA_BLOCKING_CONSOLE": "1"}
STANDARD = {"temperature": 1.0, "top_p": 0.95, "top_k": 20, "min_p": 0.05}
NAMES = ("TB", "TP", "SP", "SV")
_M = {}


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def swr():
    if "swr" not in _M:
        _M["swr"] = load("switch_rules_g17c", SWR)
    return _M["swr"]


def mkid():
    """the identity gate's maker (read-only): s2_problems (r26's P2 = its recipe from 2A's P2 file), verbatim"""
    if "mkid" not in _M:
        _M["mkid"] = load("make_configs0217id_g17c", MKID)
    return _M["mkid"]


def sha(p, n=None):
    h = hashlib.sha256(Path(p).read_bytes()).hexdigest()
    return h[:n] if n else h


def gate(a, status, detail):
    if getattr(a, "gates", None) and getattr(a, "gate", None):
        with open(a.gates, "a") as f:
            f.write(f"{a.gate} {status} {detail}\n")


def logname(log_dir, n):
    return str(Path(log_dir) / f"engine-g0217s2c-{n}.log")


COMMENTS = {
    "TB": "the daily's test form (configs/P028x.json on engine-r23afetch, no picture reader) + its model guard key",
    "TP": "P2's test form (r26-port0217-s2.json on engine-r26p0217s2, no picture reader) + its model guard key",
    "SP": "P2 as written (its served form: the daily's mtmd picture reader, the fallback and guard keys)",
    "SV": "P2 as written with vision.exe = v0.2.17's own picture reader (engine-r25p0216vision/strata-vision)",
}


def recipe(n, log_dir, src_s2=S2, reader=NEW_READER):
    if n == "TB":
        c = swr().test_form(CFG_B)
        c[GUARD] = copy.deepcopy(json.loads(CFG_B.read_text())[GUARD])
    elif n == "TP":
        c = swr().test_form(Path(src_s2))
        c[GUARD] = copy.deepcopy(json.loads(Path(src_s2).read_text())[GUARD])
    else:
        c = json.loads(Path(src_s2).read_text())
        if n == "SV":
            c["vision"] = dict(c["vision"], exe=str(reader))
    c["log"] = logname(log_dir, n)
    c["_comment"] = f"r26 v0.2.17 gate 2C-serve (work/r26/gate-0217s2c/make_configs0217s2c.py): arm {n} = {COMMENTS[n]}. Measurement only, never served."
    return c


def arg_of(c, k):
    a = [str(x) for x in c.get("args", [])]
    return [a[i + 1] if i + 1 < len(a) else None for i, x in enumerate(a) if x == k]


def cmd_make(a):
    out = Path(a.outdir)
    out.mkdir(parents=True, exist_ok=True)
    s1 = Path(a.src_s2a) if getattr(a, "src_s2a", None) else SRC_S2A
    s2 = Path(a.src_s2) if getattr(a, "src_s2", None) else S2
    reader = Path(a.reader) if getattr(a, "reader", None) else NEW_READER
    made = []
    for n in NAMES:
        p = out / f"{n}.json"
        p.unlink(missing_ok=True)
        if n == "SV" and not reader.is_file():
            continue
        p.write_text(json.dumps(recipe(n, a.log_dir, s2, reader), indent=1) + "\n")
        made.append(n)
    man = {"log_dir": str(a.log_dir), "made": made, "src_s2a": str(s1), "src_s2": str(s2), "reader": str(reader),
           "sv": "made" if "SV" in made else "not built",
           "_shas": {"P028x.json": sha(CFG_B), "s2a": sha(s1) if s1.exists() else None, "s2": sha(s2) if s2.exists() else None}}
    (out / "manifest.json").write_text(json.dumps(man, indent=1) + "\n")
    print(f"gate configs in {out}: {', '.join(made)}" + ("" if "SV" in made else f" (SV not made: the port's reader {reader} is not built)"))
    return cmd_check(a)


def problems(out, no_sha=False):
    bad = []
    try:
        man = json.loads((out / "manifest.json").read_text())
    except (OSError, ValueError):
        return ["manifest.json missing"]
    log_dir = man.get("log_dir")
    s1, s2, reader = Path(man.get("src_s2a") or SRC_S2A), Path(man.get("src_s2") or S2), Path(man.get("reader") or NEW_READER)
    if sha(CFG_B) != man.get("_shas", {}).get("P028x.json"):
        bad.append("configs/P028x.json changed since the configs were made")
    for nm, p in (("s2a", s1), ("s2", s2)):
        if not p.exists() or sha(p) != man.get("_shas", {}).get(nm):
            bad.append(f"{p.name} changed since the configs were made")
    if bad:
        return bad
    bad += mkid().s2_problems(s2, s1)
    cfgs = {}
    for n in man.get("made", []):
        p = out / f"{n}.json"
        if not p.exists():
            bad.append(f"{n}: config missing")
            continue
        cfgs[n] = json.loads(p.read_text())
        want = recipe(n, log_dir, s2, reader)
        d = sorted(k for k in set(cfgs[n]) | set(want) if k != "_comment" and cfgs[n].get(k) != want.get(k))
        if d:
            bad.append(f"{n}: differs from its recipe now in {d}")
    for n in ("TB", "TP", "SP"):
        if n not in cfgs:
            bad.append(f"{n}: not made")
    if bad:
        return bad
    if (man.get("sv") == "made") != ("SV" in cfgs):
        bad.append("the manifest's SV state does not match the folder")
    for n, c in cfgs.items():
        e = c.get("env", {})
        port = n != "TB"
        exe, srv = (str(E2), str(SRV2)) if port else (str(EAF), str(SRV28))
        if c.get("exe") != exe or c.get("server") != srv:
            bad.append(f"{n}: exe / server {c.get('exe')}, {c.get('server')} (want {exe}, {srv})")
        if c.get("undeclared_tool_calls") != "call":
            bad.append(f"{n}: undeclared_tool_calls {c.get('undeclared_tool_calls')!r} (want 'call')")
        if not isinstance(c.get(GUARD), dict) or GUARD_TEXT not in str(c[GUARD].get(DS_MODEL, "")):
            bad.append(f"{n}: no guard key for {DS_MODEL} with the text '{GUARD_TEXT}'")
        if c.get("sampling") != STANDARD:
            bad.append(f"{n}: sampling {c.get('sampling')}")
        if e.get("STRATA_ADAPT_FETCH") != "2":
            bad.append(f"{n}: STRATA_ADAPT_FETCH={e.get('STRATA_ADAPT_FETCH')} (want 2)")
        if port:
            if c.get("tool_markup_retry") is not False:
                bad.append(f"{n}: tool_markup_retry {c.get('tool_markup_retry')!r} (want false)")
            for k, v in dict(SERVER_PINS, STRATA_GR_FORK="0", STRATA_PREFILL_V2="1").items():
                if e.get(k) != v:
                    bad.append(f"{n}: {k}={e.get(k)} (want {v})")
        served = n in ("SP", "SV")
        has_v = "--vision" in [str(x) for x in c.get("args", [])]
        if served and (not has_v or not isinstance(c.get("vision"), dict)):
            bad.append(f"{n}: no picture reader (--vision / the vision section)")
        if not served and (has_v or "vision" in c or "fallback" in c):
            bad.append(f"{n}: a picture reader / fallback left in its test form")
        if served and c["vision"].get("gpu") is not False:
            bad.append(f"{n}: vision.gpu {c['vision'].get('gpu')!r} (want false: the CPU reader)")
    if "SV" in cfgs:
        a_, b_ = dict(cfgs["SP"]["vision"]), dict(cfgs["SV"]["vision"])
        if {k: v for k, v in a_.items() if k != "exe"} != {k: v for k, v in b_.items() if k != "exe"}:
            bad.append("SV's vision section differs from SP's beyond the exe")
        rest = sorted(k for k in set(cfgs["SP"]) | set(cfgs["SV"]) if k not in ("vision", "log", "_comment") and cfgs["SP"].get(k) != cfgs["SV"].get(k))
        if rest:
            bad.append(f"SV differs from SP beyond the reader in {rest}")
        if b_.get("exe") != str(reader):
            bad.append(f"SV's reader {b_.get('exe')} is not {reader}")
    if cfgs["SP"]["vision"].get("exe") != str(OLD_READER):
        bad.append(f"SP's reader {cfgs['SP']['vision'].get('exe')} is not the daily's {OLD_READER}")
    if not no_sha:
        sf = E2.parent / "SHA256"
        if not E2.is_file() or not sf.is_file() or sha(E2, 12) != sf.read_text()[:12]:
            bad.append(f"{E2} missing or not its SHA256 file's")
        if not EAF.is_file() or sha(EAF, 12) != B_SHA:
            bad.append(f"{EAF} missing or not the daily's binary {B_SHA}")
        if not OLD_READER.is_file() or sha(OLD_READER, 12) != OLD_READER_SHA:
            bad.append(f"{OLD_READER} missing or not the daily's reader {OLD_READER_SHA}")
        if "SV" in cfgs:
            rf = reader.parent / "strata-vision.SHA256"
            if not rf.is_file() or sha(reader, 12) != rf.read_text()[:12]:
                bad.append(f"{reader} is not its strata-vision.SHA256 file's")
    return bad


def cmd_check(a):
    out = Path(a.outdir)
    bad = problems(out, getattr(a, "no_sha", False))
    try:
        sv = json.loads((out / "manifest.json").read_text()).get("sv")
    except (OSError, ValueError):
        sv = "?"
    line = ("CONFIG CHECK OK: TB = the daily's test form + its guard key; TP = P2's test form + its guard key; SP = P2 as written "
            "(the mtmd reader); SV = SP with v0.2.17's own reader" + ("" if sv == "made" else " - NOT MADE (the port's reader is not built)")
            + "; every arm undeclared_tool_calls call and the guard key; P2's arms tool_markup_retry false, the fork off, v2 on, the "
            "two server pins" + ("" if getattr(a, "no_sha", False) else "; the engines' and readers' sha256 as recorded")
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
    p.add_argument("--reader")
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
