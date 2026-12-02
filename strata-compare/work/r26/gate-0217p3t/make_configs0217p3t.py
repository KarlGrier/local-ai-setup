#!/usr/bin/env python3
"""make_configs0217p3t.py - r26 (P3T, 2026-11-23: work/r26/gate-0217p3c/make_configs0217p3c.py (4ee35d70b1e9) with the names only, by
work/r26/gate-0217p3t/scratch/make_gate0217p3t.py; the P3 tool-call gate starts only TB and TP - SP / SV are made and checked as in
p3c, P3's recipe check covers its served form - and its combine compares TB / TP and this manifest with p3c's run's). p3c's text:
make_configs0217p3t.py - r26 (written 2026-11-23 by work/r26/gate-0217p3t/scratch/make_gate0217p3t.py from the live, reviewed
work/r26/gate-0217s2c/make_configs0217s2c.py (ceca90e009e9), every change counted there): the arm configs of GATE 2C-SERVE ON P3
(Karl 11-21). P3 = results/r26/port0217/r26-port0217-p3.json (engine-r26p0217s2, strata-r26p0217/terminal; work/r26/p3/make_p3.py:
P2 + STRATA_GR_FORK=1 + STRATA_POOL_DEP=1 + the port's own picture reader at vision.max_tokens 2000 + its own log). P3's recipe
check = make_p3.py's own (`check`: the only changes against P2 are its list, the new values, its reader executable) AND its
build from P2 equal to the file key by key; P2's = the identity gate's (make_configs0217id.py s2_problems: r26's P2 = its recipe
from 2A's P2), as before. Both makers are imported read-only. The 2C text, renamed:
the arm configs of THE v0.2.17 PORT'S GATE 2C-SERVE (results/r25/GATE-2C-PLAN-1120.md parts 2-6;
results/r25/GATE-2C-1120.md; the driver work/r26/gate-0217p3t/gap-gate0217p3t.sh, the rules gate0217p3t_rules.py). The gate's
configs are written AT RUN TIME into the gate's own folder (results/r26/gate-0217p3t/configs/; the dry run and the mock: their
scratch), never into configs/. Every source config is only read; nothing is written outside OUTDIR.

  make OUTDIR --log-dir DIR [--src-s2a P] [--src-s2 P] [--src-p3 P] [--reader EXE] [--no-sha] [--gate G --gates F]   configs + manifest, check
  check OUTDIR [--no-sha] [--gate G --gates F]          every config = its recipe recomputed now

SOURCES (read only): configs/P028x.json (the daily), results/r25/port0216/r25-port0216-s2.json (2A's P2: P2's recipe source),
results/r26/port0217/r26-port0217-s2.json (P2: P3's recipe source and SV's picture section) and
results/r26/port0217/r26-port0217-p3.json (P3, never served by this gate). --src-s2a / --src-s2 / --src-p3 replace them ONLY for
the mock test and the selftest; --reader names the own reader's file P3's check wants executable (default: P3's own reader; the
mock: a stand-in).

RECIPES (each its own engine log in --log-dir, engine-g0217p3t-NAME.log):
  TB   the daily's TEST FORM (switch_rules.py test_form: no --vision / vision / fallback / guard key) + the model guard's key
       ("model_not_running", the daily's own) back - the live tool-call test, the undeclared probe and the guard on the daily
  TP   P3's test form + P3's guard key - the same three on the port (STRATA_GR_FORK=1, STRATA_POOL_DEP=1, STRATA_PREFILL_V2=1,
       "undeclared_tool_calls": "call", "tool_markup_retry": false)
  SP   P3 exactly as written in r26-port0217-p3.json (its SERVED form: --vision, the vision section with P3's own reader
       engine-r25p0216vision/strata-vision at max_tokens 2000, the fallback key, the guard key) with its own log - the
       server-process pins, keep=1's engine half, the guard, P3's served pictures
  SV   SP with ONE change: the vision section = P2's (= configs/P028x.json's: the daily's mtmd reader engine-r22p021/strata-vision
       at max_tokens 1000) - the pictures' comparison
CHECKS (`check`; every one must hold, else CONFIG CHECK FAILED and the gate does not open):
  - P3 = make_p3.py's output from P2 (its check + its build); the s2 file = its recipe from 2A's P2 file now (the identity gate's
    check); the sources' (and make_p3.py's) sha256 at `make` = now;
  - every config = its recipe recomputed now (key by key);
  - TB's exe / server = the daily's (engine-r23afetch 153ce47d3ef0, strata-r22p028x); TP / SP / SV's = engine-r26p0217s2 /
    strata-r26p0217/terminal/serve/server.py;
  - every config: "undeclared_tool_calls": "call"; the guard key with the DeepSeek text; the standard sampling; STRATA_ADAPT_FETCH=2;
    P3's arms: "tool_markup_retry": false, STRATA_GR_FORK=1, STRATA_POOL_DEP=1, STRATA_PREFILL_V2=1, STRATA_STREAM_WRITE_TIMEOUT_S=0,
    STRATA_BLOCKING_CONSOLE=1 (the server-process pins);
  - TB / TP without --vision / vision / fallback; SP / SV with --vision (gpu false: the CPU reader); SP's vision = P3's (its own
    reader, max_tokens 2000), SV's = P2's = the daily's (the mtmd reader, its sha 4829c210f71d, max_tokens 1000); SV = SP beyond
    the vision section;
  - unless --no-sha: the engines' sha256 as above, P3's own reader = its strata-vision.SHA256 file.
"""
import argparse
import contextlib
import copy
import hashlib
import importlib.util
import io
import json
import os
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
P3 = WS / "results/r26/port0217/r26-port0217-p3.json"   # (Karl 11-21: the port's served config)
MKP3 = WS / "work/r26/p3/make_p3.py"                     # (its maker: P3 = its output from P2, read only)
E2 = WS / "engine-r26p0217s2/strata"
EAF = WS / "engine-r23afetch/strata"
B_SHA = "153ce47d3ef0"
OLD_READER = WS / "engine-r22p021/strata-vision"         # the daily's mtmd reader (P028x / P2 vision.exe)
OLD_READER_SHA = "4829c210f71d"
NEW_READER = WS / "engine-r25p0216vision/strata-vision"   # v0.2.17's own reader, built by build-vision0216.sh (reused: reader_src) - P3's
BUDGET = {"SP": 2000, "SV": 1000}                          # (P3's own reader at 2,000; the daily's mtmd at 1,000)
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
        _M["swr"] = load("switch_rules_g3t", SWR)
    return _M["swr"]


def mkid():
    """the identity gate's maker (read-only): s2_problems (r26's P2 = its recipe from 2A's P2 file), verbatim"""
    if "mkid" not in _M:
        _M["mkid"] = load("make_configs0217id_g3t", MKID)
    return _M["mkid"]


def mkp3():
    """work/r26/p3/make_p3.py (read-only; its module level defines the recipe, writes nothing)"""
    if "mkp3" not in _M:
        _M["mkp3"] = load("make_p3_g3t", MKP3)
    return _M["mkp3"]


def p3_problems(s2, p3, reader):
    """P3 = make_p3.py's output from P2: its own check() with its P2 / P3 / READER pointed at the files in use (the only changes
    against P2 are its list + _comment_p3, the new values, the reader executable), and its build() from that P2 = the P3 file, key
    by key. -> (problems, make_p3.py's verdict line)"""
    m = mkp3()
    old = (m.P2, m.P3, m.READER)
    out = io.StringIO()
    bad, built, rc = [], None, 1
    try:
        m.P2, m.P3, m.READER = str(s2), str(p3), str(reader)
        with contextlib.redirect_stdout(out):
            rc = m.check()
        built = m.build()
    except Exception as e:  # noqa: BLE001 - a P2 that is not P2 (build's assert), an unreadable file: a problem, never a crash
        bad.append(f"make_p3.py could not check / build P3 from {Path(s2).name} ({type(e).__name__}: {str(e)[:140]})")
    finally:
        m.P2, m.P3, m.READER = old
    vline = (out.getvalue().strip().splitlines() or ["(no line)"])[-1]
    if rc != 0:
        bad.append(f"make_p3.py check: {vline[:200]}")
    if built is not None:
        cur = json.loads(Path(p3).read_text())
        d = sorted(k for k in set(cur) | set(built) if cur.get(k) != built.get(k))
        if d:
            bad.append(f"{Path(p3).name} is not make_p3.py's build from {Path(s2).name} (differs in {d})")
    return bad, vline


def sha(p, n=None):
    h = hashlib.sha256(Path(p).read_bytes()).hexdigest()
    return h[:n] if n else h


def gate(a, status, detail):
    if getattr(a, "gates", None) and getattr(a, "gate", None):
        with open(a.gates, "a") as f:
            f.write(f"{a.gate} {status} {detail}\n")


def logname(log_dir, n):
    return str(Path(log_dir) / f"engine-g0217p3t-{n}.log")


COMMENTS = {
    "TB": "the daily's test form (configs/P028x.json on engine-r23afetch, no picture reader) + its model guard key",
    "TP": "P3's test form (r26-port0217-p3.json on engine-r26p0217s2, no picture reader) + its model guard key",
    "SP": "P3 as written (its served form: its own picture reader at 2,000 tokens, the fallback and guard keys)",
    "SV": "P3 as written with the daily's picture reader (P2's vision section: the mtmd reader at 1,000) - the pictures' comparison",
}


def recipe(n, log_dir, src_s2=S2, src_p3=P3):
    if n == "TB":
        c = swr().test_form(CFG_B)
        c[GUARD] = copy.deepcopy(json.loads(CFG_B.read_text())[GUARD])
    elif n == "TP":
        c = swr().test_form(Path(src_p3))
        c[GUARD] = copy.deepcopy(json.loads(Path(src_p3).read_text())[GUARD])
    else:
        c = json.loads(Path(src_p3).read_text())
        if n == "SV":
            c["vision"] = copy.deepcopy(json.loads(Path(src_s2).read_text())["vision"])
    c["log"] = logname(log_dir, n)
    c["_comment"] = f"r26 v0.2.17 P3 tool-call gate (work/r26/gate-0217p3t/make_configs0217p3t.py): arm {n} = {COMMENTS[n]}. Measurement only, never served."
    return c


def arg_of(c, k):
    a = [str(x) for x in c.get("args", [])]
    return [a[i + 1] if i + 1 < len(a) else None for i, x in enumerate(a) if x == k]


def cmd_make(a):
    out = Path(a.outdir)
    out.mkdir(parents=True, exist_ok=True)
    s1 = Path(a.src_s2a) if getattr(a, "src_s2a", None) else SRC_S2A
    s2 = Path(a.src_s2) if getattr(a, "src_s2", None) else S2
    p3 = Path(a.src_p3) if getattr(a, "src_p3", None) else P3
    reader = Path(a.reader) if getattr(a, "reader", None) else NEW_READER
    made = []
    for n in NAMES:
        p = out / f"{n}.json"
        p.unlink(missing_ok=True)
        p.write_text(json.dumps(recipe(n, a.log_dir, s2, p3), indent=1) + "\n")
        made.append(n)
    man = {"log_dir": str(a.log_dir), "made": made, "src_s2a": str(s1), "src_s2": str(s2), "src_p3": str(p3), "reader": str(reader),
           "sv": "made", "budget": BUDGET,
           "_shas": {"P028x.json": sha(CFG_B), "s2a": sha(s1) if s1.exists() else None, "s2": sha(s2) if s2.exists() else None,
                     "p3": sha(p3) if p3.exists() else None, "make_p3.py": sha(MKP3)}}
    (out / "manifest.json").write_text(json.dumps(man, indent=1) + "\n")
    print(f"gate configs in {out}: {', '.join(made)}")
    return cmd_check(a)


def problems(out, no_sha=False):
    bad = []
    try:
        man = json.loads((out / "manifest.json").read_text())
    except (OSError, ValueError):
        return ["manifest.json missing"]
    log_dir = man.get("log_dir")
    s1, s2, reader = Path(man.get("src_s2a") or SRC_S2A), Path(man.get("src_s2") or S2), Path(man.get("reader") or NEW_READER)
    p3 = Path(man.get("src_p3") or P3)
    if sha(CFG_B) != man.get("_shas", {}).get("P028x.json"):
        bad.append("configs/P028x.json changed since the configs were made")
    for nm, p in (("s2a", s1), ("s2", s2), ("p3", p3), ("make_p3.py", MKP3)):
        if not p.exists() or sha(p) != man.get("_shas", {}).get(nm):
            bad.append(f"{p.name} changed since the configs were made")
    if bad:
        return bad
    if not (reader.is_file() and os.access(reader, os.X_OK)):
        bad.append(f"P3's own reader {reader} is not an executable file (not built): P3 cannot serve its pictures")
    bad += p3_problems(s2, p3, reader)[0]
    bad += mkid().s2_problems(s2, s1)
    cfgs = {}
    for n in man.get("made", []):
        p = out / f"{n}.json"
        if not p.exists():
            bad.append(f"{n}: config missing")
            continue
        cfgs[n] = json.loads(p.read_text())
        want = recipe(n, log_dir, s2, p3)
        d = sorted(k for k in set(cfgs[n]) | set(want) if k != "_comment" and cfgs[n].get(k) != want.get(k))
        if d:
            bad.append(f"{n}: differs from its recipe now in {d}")
    for n in NAMES:
        if n not in cfgs:
            bad.append(f"{n}: not made")
    if bad:
        return bad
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
            for k, v in dict(SERVER_PINS, STRATA_GR_FORK="1", STRATA_POOL_DEP="1", STRATA_PREFILL_V2="1").items():   # (P3: Karl 11-21)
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
    a_, b_ = dict(cfgs["SP"]["vision"]), dict(cfgs["SV"]["vision"])
    vb = json.loads(CFG_B.read_text()).get("vision")
    v2 = json.loads(s2.read_text()).get("vision")
    if a_ != json.loads(p3.read_text()).get("vision") or a_.get("exe") != str(NEW_READER) or a_.get("max_tokens") != BUDGET["SP"]:
        bad.append(f"SP's vision section is not P3's own reader at {BUDGET['SP']} ({a_.get('exe')}, {a_.get('max_tokens')})")
    if b_ != v2 or b_ != vb or b_.get("exe") != str(OLD_READER) or b_.get("max_tokens") != BUDGET["SV"]:
        bad.append(f"SV's vision section is not P2's = the daily's (the mtmd reader at {BUDGET['SV']}): {b_.get('exe')}, {b_.get('max_tokens')}")
    if {k: v for k, v in a_.items() if k not in ("exe", "max_tokens")} != {k: v for k, v in b_.items() if k not in ("exe", "max_tokens")}:
        bad.append("SV's vision section differs from SP's beyond the exe and the budget (mmproj, model, threads, gpu must be the same)")
    rest = sorted(k for k in set(cfgs["SP"]) | set(cfgs["SV"]) if k not in ("vision", "log", "_comment") and cfgs["SP"].get(k) != cfgs["SV"].get(k))
    if rest:
        bad.append(f"SV differs from SP beyond the reader in {rest}")
    if not no_sha:
        sf = E2.parent / "SHA256"
        if not E2.is_file() or not sf.is_file() or sha(E2, 12) != sf.read_text()[:12]:
            bad.append(f"{E2} missing or not its SHA256 file's")
        if not EAF.is_file() or sha(EAF, 12) != B_SHA:
            bad.append(f"{EAF} missing or not the daily's binary {B_SHA}")
        if not OLD_READER.is_file() or sha(OLD_READER, 12) != OLD_READER_SHA:
            bad.append(f"{OLD_READER} missing or not the daily's reader {OLD_READER_SHA}")
        rf = NEW_READER.parent / "strata-vision.SHA256"
        if not NEW_READER.is_file() or not rf.is_file() or sha(NEW_READER, 12) != rf.read_text()[:12]:
            bad.append(f"{NEW_READER} (P3's own reader) is not its strata-vision.SHA256 file's")
    return bad


def cmd_check(a):
    out = Path(a.outdir)
    bad = problems(out, getattr(a, "no_sha", False))
    try:
        sv = json.loads((out / "manifest.json").read_text()).get("sv")
    except (OSError, ValueError):
        sv = "?"
    line = ("CONFIG CHECK OK: TB = the daily's test form + its guard key; TP = P3's test form + its guard key; SP = P3 as written "
            "(its own reader at 2,000); SV = SP with the daily's picture reader (P2's vision section: the mtmd reader at 1,000)"
            + ("" if sv == "made" else " - SV NOT MADE") + "; P3 = make_p3.py's output from P2 (its check and its build), P2 = its "
            "recipe from 2A's P2; every arm undeclared_tool_calls call and the guard key; P3's arms tool_markup_retry false, the fork "
            "ON, STRATA_POOL_DEP=1, v2 on, the two server pins" + ("" if getattr(a, "no_sha", False) else "; the engines' and readers' sha256 as recorded")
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
    p.add_argument("--src-p3")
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
