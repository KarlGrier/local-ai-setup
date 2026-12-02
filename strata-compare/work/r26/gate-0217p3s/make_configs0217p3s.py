#!/usr/bin/env python3
"""make_configs0217p3s.py - r26 (written 2026-11-23 by work/r26/gate-0217p3s/scratch/make_gate0217p3s.py, NOT RUN on a gap: only
`make` / `check` / `sampled` into scratch/ and the rules' selftest ran): the configs of THE SAMPLED-DISTRIBUTION TEST ON P3 (the
driver work/r26/gate-0217p3s/gap-gate0217p3s.sh, the rules gate0217p3s_rules.py). Gate 2A's make_configs0217p3s.py (work/r25/gate-0216s2a/,
read only) cut to the sampled part: this gate has NO CLI arm (2A's P2H / P2OFF / ST served exact7 and long40) and writes no
config but its manifest; the sampled arms are sq.py derive's (spec-p3s.json), checked here (`sampled`, 2A's check with X = P3).
Every source config is only read; nothing is written outside OUTDIR.

  make OUTDIR --log-dir DIR [--src-s2a P] [--src-s2 P] [--src-p3 P] [--reader EXE] [--no-sha] [--gate G --gates F]   manifest + check
  check OUTDIR [--no-sha] [--gate G --gates F]          P3's and P2's recipes and the sources' sha256, now
  sampled SQO [--src-p3 P] [--gate G --gates F]         sq.py derive's arm configs = the gate's arms (cfg_sampled)

SOURCES (read only): configs/P028x.json (the daily), results/r25/port0216/r25-port0216-s2.json (2A's P2: P2's recipe source),
results/r26/port0217/r26-port0217-s2.json (P2: P3's recipe source), results/r26/port0217/r26-port0217-p3.json (P3),
work/r26/p3/make_p3.py (P3's maker), work/r26/gate-0217id/make_configs0217id.py (P2's recipe check). --src-s2a / --src-s2 /
--src-p3 replace them ONLY for the mock test and the selftest; --reader names the own picture reader make_p3.py's check wants
executable (default P3's own, engine-r25p0216vision/strata-vision; this gate's arms strip the reader, as 2A's did).

CHECKS (`check`; every one must hold, else CONFIG CHECK FAILED and the gate does not open):
  - P3 = make_p3.py's output from P2: its own check (the only changes against P2 are its list + _comment_p3, the new values, the
    reader executable) AND its build from P2 = the P3 file, key by key (p3_problems, copied verbatim from the 2C-serve gate on P3,
    work/r26/gate-0217p3c/make_configs0217p3c.py, with mkid / mkp3);
  - P2 = its recipe from 2A's P2 now (the identity gate's make_configs0217id.py s2_problems, imported read only);
  - the sources' (and make_p3.py's, make_configs0217id.py's) sha256 at `make` = now (manifest.json);
  - P3 itself: exe engine-r26p0217s2/strata, server strata-r26p0217/terminal/serve/server.py, STRATA_GR_FORK=1,
    STRATA_POOL_DEP=1, STRATA_PREFILL_V2=1, STRATA_ADAPT_FETCH=2, the standard sampling (T 1.0 / 0.95 / 20 / min-p 0.05);
  - unless --no-sha: engine-r26p0217s2 = its SHA256 file; engine-r23afetch = the daily's 153ce47d3ef0.
`sampled` (cfg_sampled): sq.py derive's cfg/R1, R2, X: R1 = R2 = configs/P028x.json's test form (switch_rules.py test_form), X =
P3's test form, each + STRATA_DEBUG=1 (sq.py's HARNESS_ENV), compared key by key (sq.py diff_keys: the comments and the log
apart); X on engine-r26p0217s2 with strata-r26p0217's server, STRATA_GR_FORK=1, STRATA_POOL_DEP=1, STRATA_PREFILL_V2=1; R1 on
engine-r23afetch with strata-r22p028x's server.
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
SQ = WS / "work/r23/sampled-qwen/sq.py"
MKID = WS / "work/r26/gate-0217id/make_configs0217id.py"   # (the r26 P2 recipe, read only)
MKP3 = WS / "work/r26/p3/make_p3.py"                       # (P3's maker: P3 = its output from P2, read only)
CFG_B = C / "P028x.json"
SRC_S2A = WS / "results/r25/port0216/r25-port0216-s2.json"
S2 = WS / "results/r26/port0217/r26-port0217-s2.json"
P3 = WS / "results/r26/port0217/r26-port0217-p3.json"      # (Karl 11-21: the port's served config)
E2 = WS / "engine-r26p0217s2/strata"
EAF = WS / "engine-r23afetch/strata"
B_SHA = "153ce47d3ef0"
NEW_READER = WS / "engine-r25p0216vision/strata-vision"    # P3's own picture reader (make_p3.py's READER)
SRV2 = WS / "strata-r26p0217/terminal/serve/server.py"
SRV28 = WS / "strata-r22p028x/serve/server.py"
V2 = "STRATA_PREFILL_V2"
P3_ENV = {"STRATA_GR_FORK": "1", "STRATA_POOL_DEP": "1", "STRATA_PREFILL_V2": "1", "STRATA_ADAPT_FETCH": "2"}
STANDARD = {"temperature": 1.0, "top_p": 0.95, "top_k": 20, "min_p": 0.05}
HARNESS_ENV = {"STRATA_DEBUG": "1"}            # (sq.py derive adds it to every sampled arm)
_M = {}


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def swr():
    """switch_rules.py (test_form, port_pins): read-only, loaded once"""
    if "swr" not in _M:
        _M["swr"] = load("switch_rules_g3s", SWR)
    return _M["swr"]


def sqm():
    """sq.py of the sampled harness (diff_keys): read-only, loaded once (its own folder on sys.path, as switch_rules does)"""
    if "sq" not in _M:
        if str(SQ.parent) not in sys.path:
            sys.path.insert(0, str(SQ.parent))
        _M["sq"] = load("sq_g3s", SQ)
    return _M["sq"]


def mkid():
    """the identity gate's maker (read-only): s2_problems (r26's P2 = its recipe from 2A's P2 file), verbatim"""
    if "mkid" not in _M:
        _M["mkid"] = load("make_configs0217id_g3s", MKID)
    return _M["mkid"]

def mkp3():
    """work/r26/p3/make_p3.py (read-only; its module level defines the recipe, writes nothing)"""
    if "mkp3" not in _M:
        _M["mkp3"] = load("make_p3_g3s", MKP3)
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



def make_paths(a):
    s1 = Path(a.src_s2a) if getattr(a, "src_s2a", None) else SRC_S2A
    s2 = Path(a.src_s2) if getattr(a, "src_s2", None) else S2
    p3 = Path(a.src_p3) if getattr(a, "src_p3", None) else P3
    reader = Path(a.reader) if getattr(a, "reader", None) else NEW_READER
    return s1, s2, p3, reader


def cmd_make(a):
    out = Path(a.outdir)
    out.mkdir(parents=True, exist_ok=True)
    s1, s2, p3, reader = make_paths(a)
    man = {"log_dir": str(a.log_dir), "made": [], "src_s2a": str(s1), "src_s2": str(s2), "src_p3": str(p3), "reader": str(reader),
           "_shas": {"P028x.json": sha(CFG_B), "s2a": sha(s1) if s1.exists() else None, "s2": sha(s2) if s2.exists() else None,
                     "p3": sha(p3) if p3.exists() else None, "make_p3.py": sha(MKP3), "make_configs0217id.py": sha(MKID)}}
    (out / "manifest.json").write_text(json.dumps(man, indent=1) + "\n")
    print(f"gate manifest in {out}: no CLI arm (the sampled arms are sq.py derive's); P3 {p3.name}, P2 {s2.name}, 2A's P2 {s1.name}")
    return cmd_check(a)


def problems(out, no_sha=False):
    bad = []
    try:
        man = json.loads((out / "manifest.json").read_text())
    except (OSError, ValueError):
        return ["manifest.json missing"]
    s1, s2, p3 = Path(man.get("src_s2a") or SRC_S2A), Path(man.get("src_s2") or S2), Path(man.get("src_p3") or P3)
    reader = Path(man.get("reader") or NEW_READER)
    if sha(CFG_B) != man.get("_shas", {}).get("P028x.json"):
        bad.append("configs/P028x.json changed since the configs were made")
    for nm, p in (("s2a", s1), ("s2", s2), ("p3", p3), ("make_p3.py", MKP3), ("make_configs0217id.py", MKID)):
        if not p.exists() or sha(p) != man.get("_shas", {}).get(nm):
            bad.append(f"{p.name} changed since the configs were made")
    if bad:
        return bad
    bad += p3_problems(s2, p3, reader)[0]
    bad += mkid().s2_problems(s2, s1)
    try:
        c = json.loads(p3.read_text())
    except (OSError, ValueError) as e:
        return bad + [f"{p3.name} cannot be read ({type(e).__name__})"]
    e = c.get("env", {})
    if c.get("exe") != str(E2) or c.get("server") != str(SRV2):
        bad.append(f"P3: exe / server {c.get('exe')}, {c.get('server')} (want {E2}, {SRV2})")
    for k, v in P3_ENV.items():
        if e.get(k) != v:
            bad.append(f"P3: {k}={e.get(k)} (want {v})")
    if c.get("sampling") != STANDARD:
        bad.append(f"P3: sampling {c.get('sampling')}")
    if not no_sha:
        sf = E2.parent / "SHA256"
        if not E2.is_file() or not sf.is_file() or sha(E2, 12) != sf.read_text()[:12]:
            bad.append(f"{E2} missing or not its SHA256 file's")
        if not EAF.is_file() or sha(EAF, 12) != B_SHA:
            bad.append(f"{EAF} missing or not the daily's binary {B_SHA}")
    return bad


def cmd_check(a):
    out = Path(a.outdir)
    bad = problems(out, getattr(a, "no_sha", False))
    line = ("CONFIG CHECK OK: P3 (r26-port0217-p3.json) = make_p3.py's output from P2 (its check and its build), P2 = its recipe "
            "from 2A's P2; P3 on engine-r26p0217s2 with the fork ON, STRATA_POOL_DEP=1, v2 on, STRATA_ADAPT_FETCH=2, the standard "
            "sampling" + ("" if getattr(a, "no_sha", False) else "; the engines' sha256 as recorded")
            if not bad else "CONFIG CHECK FAILED: " + "; ".join(bad))
    print(line)
    gate(a, "FAIL" if bad else "PASS", line[:400])
    return 1 if bad else 0


def sampled_problems(sqo, src_p3=P3):
    """sq.py derive's cfg/R1, R2, X = the gate's sampled arms: R1 = R2 = configs/P028x.json's test form (the daily as served,
    engine-r23afetch, its own server tree), X = P3's test form (engine-r26p0217s2, strata-r26p0217's server); each +
    STRATA_DEBUG=1 (sq.py's HARNESS_ENV), compared key by key (sq.py diff_keys: the comments and the log apart)"""
    sq = sqm()
    bad = []
    want = {"R1": swr().test_form(CFG_B), "R2": swr().test_form(CFG_B), "X": swr().test_form(Path(src_p3))}
    for r, w in want.items():
        try:
            sc = json.loads((Path(sqo) / "cfg" / f"{r}.json").read_text())
        except (OSError, ValueError) as e:
            bad.append(f"sampled arm {r}: {type(e).__name__}")
            continue
        w = copy.deepcopy(w)
        w["env"] = dict(w["env"], **HARNESS_ENV)
        d = sq.diff_keys(sc, w)
        if d:
            bad.append(f"sampled {r} is not its test form + STRATA_DEBUG=1 (differs in {d})")
    try:
        x = json.loads((Path(sqo) / "cfg" / "X.json").read_text())
        if x.get("exe") != str(E2) or x.get("server") != str(SRV2):
            bad.append(f"sampled X is not engine-r26p0217s2 / strata-r26p0217's server ({x.get('exe')})")
        if any(x.get("env", {}).get(k) != v for k, v in P3_ENV.items()):
            bad.append("sampled X does not carry STRATA_GR_FORK=1, STRATA_POOL_DEP=1, STRATA_PREFILL_V2=1 and STRATA_ADAPT_FETCH=2")
        r1 = json.loads((Path(sqo) / "cfg" / "R1.json").read_text())
        if r1.get("exe") != str(EAF) or r1.get("server") != str(SRV28):
            bad.append(f"sampled R1 is not the daily's engine-r23afetch / strata-r22p028x server ({r1.get('exe')})")
    except (OSError, ValueError):
        pass
    return bad


def cmd_sampled(a):
    p3 = Path(a.src_p3) if getattr(a, "src_p3", None) else P3
    bad = sampled_problems(a.sqo, p3)
    line = ("SAMPLED ARMS OK: R1 = R2 = configs/P028x.json's test form (the daily as served) + STRATA_DEBUG=1, X = P3's test "
            "form + STRATA_DEBUG=1 (engine-r26p0217s2, the fork ON, STRATA_POOL_DEP=1, v2 on)" if not bad else
            "SAMPLED ARMS FAILED: " + "; ".join(bad))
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
    r = sp.add_parser("sampled")
    r.add_argument("sqo")
    r.add_argument("--src-p3")
    r.add_argument("--gate")
    r.add_argument("--gates")
    a = ap.parse_args()
    return {"make": cmd_make, "check": cmd_check, "sampled": cmd_sampled}[a.cmd](a)


if __name__ == "__main__":
    sys.exit(main())
