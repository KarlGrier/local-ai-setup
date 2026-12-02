#!/usr/bin/env python3
"""make_configsocqs.py - the OCQ SPEED GATE (2026-11-30, Karl 11-30 item 2: OWN_CPU_QUANT=ON, exactness then speed; the exactness: OCQ EXACT,
results/r26/GATE-OCQ-RESULT-1130.md), written by work/r26/gate-ocqs/scratch/make_gateocqs.py from the reviewed final speed
comparison (work/r26/gate-0217p3f, run 11-23). THE ARMS NOW: B = the daily as served = P3 (results/r26/port0217/r26-port0217-p3.json
on engine-r26p0217s2 f078f2684360, its own reader at 2,000); P3 = THE CANDIDATE, the same served file with one difference - the engine
engine-r26p0217s2-ocq 02bb6c6da19f (-DSTRATA_OWN_CPU_QUANT=ON; the arm keeps its letter P). Every verdict word says ON. The rest is the
reviewed gate's: decode 4 v 4 on the seeded six (the adjusted metric at 2.3 / 3.03 / 4.2), cold 16K / 128K / 200K with the warm
follow-ups, the mid-size 24K / 32K / 45K (finite), the short prompts, the needles; INSTR the one deviation on both arms.
The original's text follows, renamed (old daily -> P3, P3's engine -> the ON engine):
make_configsocqs.py - r26 (written 2026-11-23 by work/r26/gate-ocqs/scratch/make_gateocqs.py from gate 2B's
work/r25/gate-0216s2b/make_configsocqs.py, every change counted there; NOT RUN on a gap - only `make` / `check` into scratch/ and the
rules' selftest ran): the arm configs of THE FINAL SPEED COMPARISON P3 V THE DAILY (the driver work/r26/gate-ocqs/
gap-gateocqs.sh, the rules gateocqs_rules.py). The gate's configs are written AT RUN TIME into the gate's own folder
(results/r26/gate-ocqs*/configs/; the dry run and the mock: their scratch), never into configs/. Every source config is
only read; nothing is written outside OUTDIR and --log-dir.

  make OUTDIR --log-dir DIR [--src-s2a P] [--src-s2 P] [--src-p3 P] [--reader EXE] [--no-sha] [--gate G --gates F]   configs + manifest, check
  check OUTDIR [--no-sha] [--gate G --gates F]          every config = its recipe recomputed now

SOURCES (read only): results/r26/port0217/r26-port0217-p3.json (the daily: engine-r26p0217s2 f078f2684360, server strata-r26p0217/terminal),
results/r25/port0216/r25-port0216-s2.json (2A's P2: P2's recipe source), results/r26/port0217/r26-port0217-s2.json (P2: P3's
recipe source), results/r26/port0217/r26-port0217-p3.json (P3, Karl 11-21: the port's served config), work/r26/p3/make_p3.py
and work/r26/gate-0217id/make_configs0217id.py (the two recipe checks, imported read only). --src-s2a / --src-s2 / --src-p3
replace them ONLY for the mock test and the selftest; --reader names the own picture reader make_p3.py's check wants
executable (default P3's own; this gate's arms strip the reader, as 2B's did).

P3's RECIPE CHECK: P3 = make_p3.py's output from P2 - its own check (the only changes against P2 are its list + _comment_p3, the
new values, the reader executable) AND its build from P2 = the P3 file, key by key (p3_problems with mkid / mkp3, copied verbatim
from the 2C-serve gate on P3, work/r26/gate-0217p3c/make_configs0217p3c.py); P2 = its recipe from 2A's P2 (the identity gate's
s2_problems).

RECIPES (each its own engine log in --log-dir, engine-gocqs-NAME.log: never a served or shared config's log):
  B    results/r26/port0217/r26-port0217-p3.json EXACTLY AS SERVED (review S3, Karl 11-19: its --vision flag and its vision block - the daily's mtmd
       reader engine-r25p0216vision/strata-vision at max_tokens 1000, on the CPU -, the fallback and guard keys, every arg and env value)
       + the decode instrumentation INSTR (STRATA_DEBUG=1, STRATA_DECODE_TIMING=1, STRATA_SPEC_DEPTH=1: the stats lines the decode
       metric needs) + its own log. Every start of arm B (cold / warm, mid-size, short, decode).
  P3   r26-port0217-p3.json EXACTLY AS SERVED (its --vision and its vision block: P3's own reader engine-r25p0216vision/
       strata-vision at max_tokens 2000, on the CPU; STRATA_ADAPT_FETCH=2, the fork ON, STRATA_POOL_DEP=1, --max-context
       262144, --prefill auto:16384) + INSTR + its own log. Every start of arm P3.
  INSTR (and the log) is THE ONE DEVIATION from the served files (2B's arms also stripped the picture reader; these do not). No
  picture is ever sent.

CHECKS (`check`; every one must hold, else CONFIG CHECK FAILED and the gate does not open):
  - P3's and P2's recipe checks (above); the sources' (and the two makers') sha256 at `make` = now (manifest.json); P3's own
    reader an executable file (make_p3.py's check);
  - every config = its recipe recomputed now (key by key); each = ITS SERVED FILE beyond its log, its comment and the INSTR
    keys (no INSTR key in the served file); --vision and the vision block present in both; the readers P3's own at
    2,000 on both arms, the two vision blocks otherwise the same;
  - B's exe is the daily's engine-r26p0217s2/strata and its server strata-r26p0217/terminal's; P3's exe engine-r26p0217s2-ocq/strata and its
    server strata-r26p0217/terminal/serve/server.py;
  - P3 = B apart from the paths, the logs, the comments and the port's keys (drafting, user_args, tool_markup_retry,
    undeclared_tool_calls): the same args + the argument pins (--conversation-spill-mib 0, --short-read 64); every env value
    of B carried (the fork 1 on both now); P3's env beyond B's only PINS3 pins at P3's pin values;
  - both: the standard sampling (T 1.0 / 0.95 / 20 / min-p 0.05); STRATA_HC_UPMIX=1; STRATA_PREFILL_V2=1; STRATA_ADAPT_FETCH=2
    and no other fetch / read-back key; INSTR exactly; --max-context 262144 (the 200K prompts fit); --prefill auto:16384 (the
    configs' own chunking: the mid-size prompts' point); STRATA_GR_FORK=1; P3: NEW_PINS, ARG_PINS, STRATA_POOL_DEP=1 and
    v0.2.17's other pins; B: STRATA_GR_FORK as the daily's (1); its log in --log-dir under the gate's name;
  - unless --no-sha: P3's exe exists and = its SHA256 file; B's exe = f078f2684360 (the daily's binary); the daily's reader =
    5f99ff778671; P3's own reader = its strata-vision.SHA256 file.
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
CFG_B = WS / "results/r26/port0217/r26-port0217-p3.json"   # (ocq) B = the daily now: P3 as served
MKID = WS / "work/r26/gate-0217id/make_configs0217id.py"   # (the r26 P2 recipe, read only)
MKP3 = WS / "work/r26/p3/make_p3.py"                       # (P3's maker: P3 = its output from P2, read only)
SRC_S2A = WS / "results/r25/port0216/r25-port0216-s2.json"
S2 = WS / "results/r26/port0217/r26-port0217-s2.json"
P3 = WS / "results/r26/port0217/r26-port0217-p3.json"      # (Karl 11-21: the port's served config)
NEW_READER = WS / "engine-r25p0216vision/strata-vision"    # P3's own picture reader (make_p3.py's READER)
E2 = WS / "engine-r26p0217s2-ocq/strata"
EAF = WS / "engine-r26p0217s2/strata"
B_SHA = "f078f2684360"
SRV2 = WS / "strata-r26p0217/terminal/serve/server.py"
SRV28 = WS / "strata-r26p0217/terminal/serve/server.py"
V2 = "STRATA_PREFILL_V2"
FORK = "STRATA_GR_FORK"
S2_ENV = {"STRATA_PREFILL_V2": "1", "STRATA_GR_FORK": "1"}    # (P3: v2 on, THE FORK ON - Karl 11-21)
V0217_ENV = {"STRATA_L2_PF": "0", "STRATA_Q80_ROWS1": "0", "STRATA_EXP_MODE": "0", "STRATA_POOL_DEP": "1",
             "STRATA_PREFILL_CPU_SHARE_AUTO": "0", "STRATA_SPLIT_CPU_SHARE": "0", "STRATA_NO_KQ512": "1"}   # (PINS3 at P3's values)
PREFILL = "auto:16384"         # (the configs' own prefill chunking: the mid-size prompts run at it)
INSTR = {"STRATA_DEBUG": "1", "STRATA_DECODE_TIMING": "1", "STRATA_SPEC_DEPTH": "1"}
NEW_PINS = {"STRATA_KV_HOST_DMA": "0", "STRATA_MTP_BATCH_F16": "0", "STRATA_WINDOW_WARM": "0",
            "STRATA_TOOL_MARKUP_RETRY": "0", "STRATA_OOMD_PACER": "0"}   # (stage 1's / 2A's, unchanged)
ARG_PINS = {"--conversation-spill-mib": "0", "--short-read": "64"}
FETCH_PREFIX = "STRATA_ADAPT_FETCH"
VERIFY = ("STRATA_ADAPT_FETCH_VERIFY", "STRATA_ADAPT_CHECKRES")
SERVED_CTX = "262144"
NAMES = ("B", "P3")
STANDARD = {"temperature": 1.0, "top_p": 0.95, "top_k": 20, "min_p": 0.05}
TOP_P_VS_B = {"exe", "server", "log", "_comment", "_comment_r25", "_comment_s2", "_comment_undeclared", "drafting", "user_args",
              "tool_markup_retry", "undeclared_tool_calls", "vision"}   # (vision: each arm its own reader - checked apart below)
OLD_READER = WS / "engine-r25p0216vision/strata-vision"         # the daily's mtmd reader (P3's vision.exe)
OLD_READER_SHA = "5f99ff778671"
_M = {}


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def swr():
    """switch_rules.py (test_form, port_pins): read-only, loaded once"""
    if "swr" not in _M:
        _M["swr"] = load("switch_rules_gos", SWR)
    return _M["swr"]


def pins3():
    """PINS3 at P3's values (the identity gate's list, the 2C-serve gate on P3's values): the v0.2.13 port's 19 (switch_rules.py
    port_pins) + stage 1's five new defaults pinned off + STRATA_PREFILL_V2=1, STRATA_GR_FORK=1 + v0.2.17's seven env pins
    (STRATA_POOL_DEP=1)"""
    return dict(swr().port_pins(), **NEW_PINS, **S2_ENV, **V0217_ENV)


def mkid():
    """the identity gate's maker (read-only): s2_problems (r26's P2 = its recipe from 2A's P2 file), verbatim"""
    if "mkid" not in _M:
        _M["mkid"] = load("make_configs0217id_gos", MKID)
    return _M["mkid"]

def mkp3():
    """work/r26/p3/make_p3.py (read-only; its module level defines the recipe, writes nothing)"""
    if "mkp3" not in _M:
        _M["mkp3"] = load("make_p3_gos", MKP3)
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
    return str(Path(log_dir) / f"engine-gocqs-{n}.log")


# ------------------------------------------------------------------------------------------------ the arms
COMMENTS = {
    "B": "the daily as served = P3 (r26-port0217-p3.json's test form on engine-r26p0217s2) + the decode instrumentation",
    "P3": "the candidate: P3 as served with ONE difference, the engine engine-r26p0217s2-ocq (OWN_CPU_QUANT=ON) + the decode "
          "instrumentation",
}


def recipe(n, log_dir, src_p3=P3):
    c = json.loads((CFG_B if n == "B" else Path(src_p3)).read_text())   # (review S3, Karl 11-19: exactly as served - --vision and the vision block kept)
    if n == "P3":   # (ocq) the candidate: the same served file, the engine swapped for the ON build - the one difference
        c["exe"] = str(E2)
    c["env"] = dict(c["env"], **INSTR)
    c["log"] = logname(log_dir, n)
    c["_comment"] = (f"r26 P3 speed gate (work/r26/gate-ocqs/make_configsocqs.py): arm {n} = {COMMENTS[n]}. "
                     "Measurement only, never served.")
    return c


def cmd_make(a):
    out = Path(a.outdir)
    out.mkdir(parents=True, exist_ok=True)
    s1 = Path(a.src_s2a) if getattr(a, "src_s2a", None) else SRC_S2A
    s2 = Path(a.src_s2) if getattr(a, "src_s2", None) else S2
    p3 = Path(a.src_p3) if getattr(a, "src_p3", None) else P3
    reader = Path(a.reader) if getattr(a, "reader", None) else NEW_READER
    for n in NAMES:
        (out / f"{n}.json").write_text(json.dumps(recipe(n, a.log_dir, p3), indent=1) + "\n")
    man = {"log_dir": str(a.log_dir), "made": list(NAMES), "src_s2a": str(s1), "src_s2": str(s2), "src_p3": str(p3), "reader": str(reader),
           "_shas": {"r26-port0217-p3.json": sha(CFG_B), "s2a": sha(s1) if s1.exists() else None, "s2": sha(s2) if s2.exists() else None,
                     "p3": sha(p3) if p3.exists() else None, "make_p3.py": sha(MKP3), "make_configs0217id.py": sha(MKID)}}
    (out / "manifest.json").write_text(json.dumps(man, indent=1) + "\n")
    print(f"gate configs in {out}: {', '.join(NAMES)} (P3 {p3.name}, from P2 {s2.name}, from 2A's P2 {s1.name})")
    return cmd_check(a)


def arg_of(c, k):
    a = [str(x) for x in c.get("args", [])]
    return [a[i + 1] if i + 1 < len(a) else None for i, x in enumerate(a) if x == k]


def problems(out, no_sha=False):
    bad = []
    try:
        man = json.loads((out / "manifest.json").read_text())
    except (OSError, ValueError):
        return ["manifest.json missing"]
    log_dir = man.get("log_dir")
    s1, s2, p3 = Path(man.get("src_s2a") or SRC_S2A), Path(man.get("src_s2") or S2), Path(man.get("src_p3") or P3)
    reader = Path(man.get("reader") or NEW_READER)
    if sha(CFG_B) != man.get("_shas", {}).get("r26-port0217-p3.json"):
        bad.append("results/r26/port0217/r26-port0217-p3.json changed since the configs were made")
    for nm, p in (("s2a", s1), ("s2", s2), ("p3", p3), ("make_p3.py", MKP3), ("make_configs0217id.py", MKID)):
        if not p.exists() or sha(p) != man.get("_shas", {}).get(nm):
            bad.append(f"{p.name} changed since the configs were made")
    if bad:
        return bad
    bad += p3_problems(s2, p3, reader)[0]
    bad += mkid().s2_problems(s2, s1)
    cfgs = {}
    for n in NAMES:
        p = out / f"{n}.json"
        if not p.exists():
            bad.append(f"{n}: config missing")
            continue
        cfgs[n] = json.loads(p.read_text())
        want = recipe(n, log_dir, p3)
        d = sorted(k for k in set(cfgs[n]) | set(want) if k != "_comment" and cfgs[n].get(k) != want.get(k))
        if d:
            bad.append(f"{n}: differs from its recipe now in {d}")
    if bad:
        return bad
    b, p = cfgs["B"], cfgs["P3"]
    dd = sorted(k for k in set(p) | set(b) if k not in ("exe", "log", "_comment") and p.get(k) != b.get(k))   # (ocq, review L1)
    if dd:
        bad.append(f"the candidate differs from B beyond the engine, the log and the comment in {dd}")
    if p.get("exe") == b.get("exe"):
        bad.append("the candidate runs the same engine as B")
    pins = pins3()
    if b.get("exe") != str(EAF) or b.get("server") != str(SRV28):
        bad.append(f"B is not the daily's engine / server ({b.get('exe')}, {b.get('server')})")
    if p.get("exe") != str(E2) or p.get("server") != str(SRV2):
        bad.append(f"P3 is not engine-r26p0217s2-ocq / strata-r26p0217's server ({p.get('exe')}, {p.get('server')})")
    # P3 = B apart from the allowed keys (stage 1's P vs B check; the fork is 1 on both now, so every value of B is carried)
    dtop = sorted(k for k in set(p) | set(b) if k not in TOP_P_VS_B | {"env", "args"} and not k.startswith("_comment")
                  and p.get(k) != b.get(k))
    if dtop:
        bad.append(f"P3 and B differ beyond the paths, logs, comments and the port's keys in {dtop}")
    _argpin = [x for k, v in ARG_PINS.items() for x in (k, v)]
    if p.get("args") != list(b.get("args") or []):   # (ocq) the same served file: the same args
        bad.append("P3's args are not B's (the candidate is the daily's served file with only the engine swapped)")
    if any(arg_of(p, k) != [v] for k, v in ARG_PINS.items()):
        bad.append(f"P3's args do not hold {' '.join(_argpin)}")
    lost = sorted(k for k in b["env"] if p["env"].get(k) != b["env"][k])
    if lost:
        bad.append(f"P3 does not carry B's env value for {lost}")
    extra = {k: v for k, v in p["env"].items() if k not in b["env"]}
    nonpin = sorted(k for k in extra if k not in pins or extra[k] != pins[k])
    if nonpin:
        bad.append(f"P3's env beyond B's holds keys that are not PINS3 at P3's pin values: {nonpin}")
    for n, c in cfgs.items():
        e = c.get("env", {})
        if c.get("sampling") != STANDARD:
            bad.append(f"{n}: sampling {c.get('sampling')}")
        if e.get("STRATA_HC_UPMIX") != "1":
            bad.append(f"{n}: STRATA_HC_UPMIX is not 1")
        if e.get(V2) != "1":
            bad.append(f"{n}: {V2}={e.get(V2)} (want 1)")
        fk = {k: v for k, v in e.items() if k.startswith(FETCH_PREFIX) or k in VERIFY}
        if fk != {"STRATA_ADAPT_FETCH": "2"}:
            bad.append(f"{n}: fetch keys {fk} (want STRATA_ADAPT_FETCH=2 only)")
        ik = {k: e[k] for k in INSTR if k in e}
        if ik != INSTR:
            bad.append(f"{n}: instrumentation keys {ik}")
        if arg_of(c, "--max-context") != [SERVED_CTX]:
            bad.append(f"{n}: --max-context {arg_of(c, '--max-context')} (want [{SERVED_CTX!r}]: the served form, the 200K prompts fit)")
        if arg_of(c, "--prefill") != [PREFILL]:
            bad.append(f"{n}: --prefill {arg_of(c, '--prefill')} (want [{PREFILL!r}]: the configs' own chunking)")
        src = json.loads((CFG_B if n == "B" else p3).read_text())   # (review S3: everything as the served file but the log, the comment, INSTR)
        d_ = sorted(k for k in set(c) | set(src) if k not in ("log", "_comment", "env") + (("exe",) if n == "P3" else ())
                    and c.get(k) != src.get(k))   # (ocq: the candidate's engine is the one difference, checked above)
        if d_:
            bad.append(f"{n}: differs from its served file ({'r26-port0217-p3.json' if n == 'B' else p3.name}) beyond the log, the comment and INSTR in {d_}")
        if {k: v for k, v in e.items() if k not in INSTR} != src.get("env", {}) or any(k in src.get("env", {}) for k in INSTR):
            bad.append(f"{n}: env differs from its served file beyond INSTR (the one deviation)")
        if "--vision" not in [str(x) for x in c.get("args", [])] or not isinstance(c.get("vision"), dict):
            bad.append(f"{n}: no --vision / vision block (the served form keeps the picture reader)")
        if e.get(FORK) != "1":
            bad.append(f"{n}: {FORK}={e.get(FORK)} (want 1: the fork ON on both)")
        if c.get("log") != logname(log_dir, n):
            bad.append(f"{n}: log {c.get('log')}")
    e = p.get("env", {})
    if any(e.get(k) != v for k, v in NEW_PINS.items()):
        bad.append(f"P3: {', '.join(f'{k}={e.get(k)}' for k in NEW_PINS)} (want each 0)")
    for k, v in ARG_PINS.items():
        if arg_of(p, k) != [v]:
            bad.append(f"P3: {k} {arg_of(p, k)} (want [{v!r}])")
    for k, v in dict(S2_ENV, **V0217_ENV).items():
        if e.get(k) != v:
            bad.append(f"P3: {k}={e.get(k)} (want {v})")
    vb, vp = b.get("vision") or {}, p.get("vision") or {}
    if vb.get("exe") != str(OLD_READER) or vb.get("max_tokens") != 2000 or vp.get("exe") != str(NEW_READER) or vp.get("max_tokens") != 2000:
        bad.append(f"the readers are not P3's own at 2,000 on both arms (B: {vb.get('exe')}, {vb.get('max_tokens')}) and P3's own at 2,000 (P3: {vp.get('exe')}, {vp.get('max_tokens')})")
    if {k: v for k, v in vb.items() if k not in ("exe", "max_tokens")} != {k: v for k, v in vp.items() if k not in ("exe", "max_tokens")}:
        bad.append("the two vision blocks differ beyond the reader and its budget (mmproj, model, threads, gpu must be the same)")
    if b["env"].get(FORK) != json.loads(CFG_B.read_text()).get("env", {}).get(FORK):
        bad.append(f"B: {FORK} is not the daily's")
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
    line = ("CONFIG CHECK OK: P3 (r26-port0217-p3.json) = make_p3.py's output from P2 (its check and its build), P2 = its recipe "
            "from 2A's P2; B = the daily = r26-port0217-p3.json EXACTLY AS SERVED (its own reader at 2,000) + INSTR; P3 = the same "
            "file with ONE difference, the engine engine-r26p0217s2-ocq (OWN_CPU_QUANT=ON), + INSTR - INSTR the one deviation besides the engine; "
            "both with the fork ON, STRATA_POOL_DEP=1; both at "
            "--max-context 262144, --prefill auto:16384, STRATA_ADAPT_FETCH=2, v2 on" + ("" if getattr(a, "no_sha", False) else
            "; the engines' and the readers' sha256 as recorded")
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
