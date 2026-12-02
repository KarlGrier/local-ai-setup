#!/usr/bin/env python3
"""gate0217p3s_rules.py - r26 (written 2026-11-23 at the desk by work/r26/gate-0217p3s/scratch/make_gate0217p3s.py from the P3 sampled gate's
reviewed rules, NOT RUN on gate data; only its selftest ran, on stored and synthetic data): THE SAMPLED-DISTRIBUTION TEST ON P3,
THE PORT'S SERVED CONFIG (Karl 11-19: "Before any switch, the final port-vs-daily speed comparison uses exactly the config that
would be served"; Karl 11-21: P3 is that config). P3 = results/r26/port0217/r26-port0217-p3.json (work/r26/p3/make_p3.py: P2 =
results/r26/port0217/r26-port0217-s2.json + STRATA_GR_FORK=1 + STRATA_POOL_DEP=1 + the port's own picture reader at vision
max_tokens 2000 + its own log) on engine-r26p0217s2 (f078f2684360 = v0.2.17 + 39 commits). The model: gate 2A's sampled part
(work/r25/gate-0216s2a/: its step 5, its start gates, its decision form; results/r25/GATE-2A-RESULT-1119.md "SAMPLED PASS" on P2: D2
2.515 <= the noise bound 11.345) with ONLY the candidate arm changed (P2 -> P3); 2A's GPU unit tests, v2's bits, exact7, long40,
fixtures and CPU ctest are not here (the identity gate covered exactness: results/r26/IDENTITY-0217-RESULT-1120.md). The driver:
work/r26/gate-0217p3s/gap-gate0217p3s.sh (started by gate-start.sh); the configs: make_configs0217p3s.py; the sampled test's
spec: spec-p3s.json. Written down BEFORE any run; the driver freezes this text (and the sha256 of every file the gap runs) into
the gate's rules.txt before the gap opens; `decide` flags a later change. NOTHING SWITCHES: 8080 stays the daily (P028x on the
fetch build); every verdict is a PROPOSAL to Karl.

THE BUILDS: engine-r26p0217s2 (results/r26/port/build-r26p0217.sh engine: branch r26-port0217 = v0.2.17 + 39 commits, v0.2.17's
default no-MMQ build, -DSTRATA_OWN_CPU_QUANT=OFF; f078f2684360, the build P3 and spec-p3s.json's X name), the daily
engine-r23afetch (153ce47d3ef0, configs/P028x.json), the sampled test's scorer engine-r22p028x (f4c4f654fb24: configs/x28h.json's
exe).

ARMS (sq.py derive of spec-p3s.json, written at run time into OUTDIR/sampled/cfg): R1 = R2 = configs/P028x.json's test form (the
daily as served, its picture reader stripped), X = P3's test form (its picture reader stripped - sq.py's strip, as for 2A's X),
each + STRATA_DEBUG=1 (sq.py's harness switch) and its own log. spec-p3s.json = 2A's spec-p3s.json with X's base, exe_sha12,
binary_has (+ STRATA_POOL_DEP) and desc changed and fresh seed bases (7400000 / 7500000 / 7600000: no earlier spec used them);
the plan, the prompts, K, the scorer, the exercise checks and the taint list are 2A's.

PINS3 WITH P3'S VALUES (`pins`, REQUIRED on P3 = r26-port0217-p3.json AND on the sampled arm X = pins_x, before the gap; 35 pins
and 4 keys, the counts always derived from the lists): the identity gate's PINS3 (2A's 27 env / argument pins - stage 1's 25 +
STRATA_PREFILL_V2=1 + STRATA_GR_FORK - and v0.2.17's eight: STRATA_L2_PF / Q80_ROWS1 / EXP_MODE / PREFILL_CPU_SHARE_AUTO /
SPLIT_CPU_SHARE = 0, STRATA_NO_KQ512=1, --short-read 64, STRATA_POOL_DEP) with P3's two values: STRATA_GR_FORK=1 (the fork ON,
Karl 11-21) and STRATA_POOL_DEP=1 (Karl's 11-21 adoption), as the 2C-serve gate on P3 has them; the keys "drafting": "mtp",
"user_args": ["--kv-resident", "32768"], "tool_markup_retry": false and "undeclared_tool_calls": "call". Not there: a hard
refusal before the gap.

0 BEFORE THE GAP (no GPU; REQUIRED unless INFO):
  build_p3   engine-r26p0217s2/strata = f078f2684360 = its SHA256 file = strata-r26p0217/build-r26/strata; SOURCE names
             "v0.2.17 + 39 commits (branch r26-port0217 HEAD)" at the worktree's HEAD now; 39 commits on v0.2.17; the tree clean
  build8 / buildopts   gate 2B's, the port's tree only (its configure log says 8-row windows; no STRATA_MMQ line and
             STRATA_OWN_CPU_QUANT:BOOL=OFF in its CMakeCache.txt; its SOURCE names STRATA_OWN_CPU_QUANT=OFF)
  cfg        make_configs0217p3s.py make + check: P3 = make_p3.py's output from P2 (make_p3.py's own check - the only changes
             against P2 are its list, the new values, its reader executable - AND its build from P2 = the P3 file key by key:
             the 2C-serve gate on P3's check, copied), P2 = its recipe from 2A's P2 (the identity gate's make_configs0217id.py
             s2_problems), the sources' sha256 at make = now; unless --no-sha, the engines' sha256 as recorded
  pins / pins_x   PINS3 with P3's values (above)
  cfg_sampled   sq.py derive's R1 / R2 / X = the daily's / P3's test forms + STRATA_DEBUG=1; X on engine-r26p0217s2 with
             strata-r26p0217's server, STRATA_GR_FORK=1, STRATA_POOL_DEP=1, STRATA_PREFILL_V2=1; R1 on the daily's engine and
             server tree
  render     the plan's prompts rendered by the daily's server tree (strata-r22p028x) and by the port's (strata-r26p0217/
             terminal) to the same ids, else sq.py ids would void X
2 THE SAMPLED-DISTRIBUTION TEST, ITS SERVED FORM (work/r23/sampled-qwen/sq.py, unchanged math; 2A's step 5 but for X): R1 =
  the daily as served (K 8 = 32 requests), X = P3 as served (K 8), R2 = the daily again (K 4, the noise twin); W1-think,
  W2-code, C-conv, C-prose, thinking off, 512 tokens; the x28h scorer (one CLI engine, checked as it starts: sq.py envwatch
  --kill -> envwatch_score). sq.py's own rule (sq.py rule -> sampled/rule.txt before any engine start; sq.py decide refuses a
  changed rule.txt). `sampled` = sq.py decide's candidate verdict for X (sampled/decision.json candidates.X): PASS = D2(X, R1)
  <= band = max(11.345, D2(R2, R1)) (with the harness's validity and power rules), FAIL = above the band; NOT DECIDED otherwise.
  A start gate of sqR1 / sqX / sqR2 not clean, or envwatch_score not PASS, or the scorer's step left out: a PASS or FAIL
  becomes NOT DECIDED (the start gates' own FAILs count as below).
  THE BASELINE (as 2A): sq.py has no stored-baseline mode (every earlier use - 11-09 adaptfetch, 11-10 switch gap, 11-16 GBAL,
  11-19 the P3 sampled gate - ran its reference arms live in the same gap, with one scorer over every arm); the daily's arms R1 / R2 run
  live here the same way: a fresh daily arm by design. (2A's stored R1 / R2 ran on the daily as it is now - engine-r23afetch
  153ce47d3ef0, configs/P028x.json 88e6f86797e2, x28h 328fa021f8bb, sq.py 477ca4033184 - but are not reused: the scorer and
  the noise bound belong to one gap.)
3 AFTER THE GAP (CPU, on P3's served start sqX): startlines_P3 = ALL FIVE of port0211's wanted start lines - the Q8_K doorbell,
  EXACT sampling, the cumulative draft length, the cost gate AND the v2 kernels' line - none of the unwanted lines, AND THE FORK
  ON: the engine's environment read from /proc as it served (armenv --dump) holds STRATA_GR_FORK=1 and STRATA_PREFILL_V2=1, in
  the engine and its server (v0.2.17 prints no line for the fork); lost_answers (#3961's line not in sqX's server log); lossless
  (patchtest.sh lossless on X's config and sqX's engine-log slice, TREE strata-r26p0217) - all REQUIRED.

START GATES (every server start; 2A's rule): env_TAG (port0211_rules.py envcheck --ngpu 2 --pins), fenv_TAG (this
file's armenv: one engine of the arm's binary sha, the fetch / instrumentation / fork / v2 / v0.2.17-pin keys -
STRATA_POOL_DEP among them - as configured in the engine and its server, the parent server.py's --config), envsq_TAG (sq.py envcheck), line_TAG (switch_rules.py startline: the fetch=2
start line; only when the start served), fatal_TAG (no fatal GPU error / stall / engine restart / non-finite line): a FAIL =
FAIL (named). foreign_ / void_ / swap_ (THE STANDING SWAP RULE, Karl 10-26 / 10-27, as work/ds41/tune/tunearm.sh applies it:
an engine of this gate with VmSwap > 0, or swap-ins in 5 samples in a row (2 s apart) while swap use is not falling adding up
to >= 4 MB, or swap-outs in 5 samples in a row adding up to >= 4 MB after the step's first swap-out episode (a new episode
after >= 30 s without swap-outs; the first one - a one-off push-out of other programs' idle pages - is logged only,
info_swap_TAG) / rc_ / timeout_ / mem_ (MemAvailable < 12 GB on 2 polls in a row): the start is LEFT OUT -> INCOMPLETE
(named) when it was needed. THE KERNEL-ERROR STOP as 2A: every gate inside the stop's window or of the step it names is
"seen at the stop" (INCOMPLETE, stopped first), never a FAIL reason.

THE DECISION (verdict.txt: four lines; decision.txt / .json; result-line.txt). Line 1, in this order:
  P3 SAMPLED GATE FAIL (named)          a REQUIRED check failed, or the sampled test FAILED, or a start gate failed
  P3 SAMPLED GATE NOT DECIDED (named)   a REQUIRED check not run / not decided / left out, the sampled test NOT DECIDED, or a
                                        stop (kernel error, the priority rule)
  P3 SAMPLED GATE PASS                  every REQUIRED check passed and the sampled test PASSED
  Line 2 SAMPLED PASS / FAIL / NOT DECIDED; line 3 START LINES (P3, sqX); line 4 NOTHING SWITCHES (the switch proposal is
  Karl's). All are proposals to Karl.

Subcommands (the driver calls them; Python: .venv/bin/python -I -B, nice 19):
  pins CONFIG / armenv EXE CONFIG --sha S [--dump F] [--mock-env F] / startlines STARTLOG [SERVERLOG...] --env F
  render SPEC / sampled OUTDIR / window MINUTES / rules OUT / decide OUTDIR / selftest SCRATCH
  (every gate subcommand also takes --gate --gates)
"""
from __future__ import annotations

import argparse
import contextlib
import datetime as dt
import hashlib
import importlib.util
import io
import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

sys.dont_write_bytecode = True
WS = Path("/home/USER/ai-speed-testing/strata-compare")
GD = WS / "work/r26/gate-0217p3s"
RU = WS / "work/r23/port0211_rules.py"
SWR = WS / "work/r23/switch-gap/switch_rules.py"
SQ = WS / "work/r23/sampled-qwen/sq.py"
MK = GD / "make_configs0217p3s.py"
SPEC = GD / "spec-p3s.json"
WORKWIN = WS / "work/r24/schedule/workwin.py"
S2A = WS / "results/r25/port0216/r25-port0216-s2.json"     # 2A's P2 (P2's recipe source)
S2 = WS / "results/r26/port0217/r26-port0217-s2.json"      # P2 (P3's recipe source; the pins' negative control)
P3 = WS / "results/r26/port0217/r26-port0217-p3.json"      # P3 (Karl 11-21: the port's served config) - the arm X
MKP3 = WS / "work/r26/p3/make_p3.py"
MKID = WS / "work/r26/gate-0217id/make_configs0217id.py"
O2A = WS / "results/r25/gate-0216s2a"                                     # the P3 sampled gate's stored run (its real sampled decision: the selftest)
B_SHA = "153ce47d3ef0"
P_SHA = "f078f2684360"                                     # engine-r26p0217s2 (spec-p3s.json's X exe_sha12)
NEW_PINS = {"STRATA_KV_HOST_DMA": "0", "STRATA_MTP_BATCH_F16": "0", "STRATA_WINDOW_WARM": "0",
            "STRATA_TOOL_MARKUP_RETRY": "0", "STRATA_OOMD_PACER": "0"}   # (stage 1's, unchanged)
S2_PINS = {"STRATA_PREFILL_V2": "1", "STRATA_GR_FORK": "1"}           # (P3: v2 on, THE FORK ON - Karl 11-21; the P3 sampled gate's P2 had it off)
V0217_ENV = {"STRATA_L2_PF": "0", "STRATA_Q80_ROWS1": "0", "STRATA_EXP_MODE": "0", "STRATA_POOL_DEP": "1",
             "STRATA_PREFILL_CPU_SHARE_AUTO": "0", "STRATA_SPLIT_CPU_SHARE": "0", "STRATA_NO_KQ512": "1"}   # (the identity gate's PINS3; POOL_DEP 1: Karl 11-21)
PIN_NOTE = {"STRATA_POOL_DEP": ": Karl's 11-21 adoption", "STRATA_GR_FORK": ": the fork ON, Karl 11-21"}   # (named in a pin problem)
ARG_PINS = {"--conversation-spill-mib": "0", "--short-read": "64"}
KEYS = {"drafting": "mtp", "user_args": ["--kv-resident", "32768"], "tool_markup_retry": False,
        "undeclared_tool_calls": "call"}
FETCH_KEYS = ("STRATA_ADAPT_FETCH", "STRATA_ADAPT_FETCH_VERIFY", "STRATA_ADAPT_CHECKRES", "STRATA_ADAPT_FETCH_MIN",
              "STRATA_ADAPT_FETCH_MARGIN")
INSTR = ("STRATA_DEBUG", "STRATA_DECODE_TIMING", "STRATA_SPEC_DEPTH")
ARMENV_KEYS = FETCH_KEYS + INSTR + tuple(S2_PINS) + tuple(V0217_ENV)   # as configured in the engine and its server ("set behind" otherwise)
SQ_TAGS = ("sqR1", "sqX", "sqR2")
V2_LINE = "prompt experts: v2 kernels"
REQUIRED = ["build_p3", "build8", "buildopts", "cfg", "pins", "pins_x", "cfg_sampled", "render", "startlines_P3", "lost_answers",
            "lossless"]
START_FAIL = ("env_", "fenv_", "envsq_", "line_", "fatal_")
START_VOID = ("foreign_", "void_", "swap_", "rc_", "timeout_", "mem_")
NO_ENGINE_RE = re.compile(r"no engine \S+ started in job")
STOP_KEYS = ("kstop", "kfail")
INFO_KEYS = ["kstop", "gapend", "window", "ids", "score", "sampled_decide", "priority_override", "lock_sweep"]
INFO_NOTES = {}
NEXT_LINE = ("NOTHING SWITCHES: the sampled test is one of P3's gates (beside 2C-serve on P3 and the final speed comparison P3 v "
             "the daily); the switch proposal is Karl's; the daily stays P028x")
GATE_TAG_RE = re.compile(r" \[g3s \d\d-\d\d \d\d:\d\d(?::\d\d)?\]$")
RULE_FILES = [GD / "gap-gate0217p3s.sh", GD / "gate0217p3s_rules.py", MK, SPEC, GD / "gate-start.sh", SWR, RU,
              WS / "work/r22/g17_rules.py", WS / "work/r23/afetch-gap/afetch_rules.py", SQ,
              WS / "work/r23/sampled-qwen/sq_stat.py", WS / "work/r23/sampled-qwen/sq_client.py", WS / "bringup/lib/with_server.sh",
              WS / "bringup/lib/srv.sh", WS / "bringup/lib/guard.py", WS / "bringup/lib/kcheck.sh", WS / "bringup/patchtest.sh",
              WS / "work/r22/port_gap4.sh", WORKWIN, MKP3, MKID, WS / "results/r26/port/build-r26p0217.sh",
              WS / "configs/P028x.json", WS / "configs/x28h.json", S2A, S2, P3, WS / "strata-r22p028x/serve/server.py",
              WS / "strata-r26p0217/terminal/serve/server.py"]
_M = {}


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def ru():
    """port0211_rules.py (it imports g17_rules.py): envcheck / lost / BASE_PRESENT / BASE_ABSENT"""
    if "ru" not in _M:
        _M["ru"] = load("port0211_rules_g3s", RU)
    return _M["ru"]


def swr():
    if "swr" not in _M:
        _M["swr"] = load("switch_rules_g3s", SWR)
    return _M["swr"]


def mk():
    if "mk" not in _M:
        _M["mk"] = load("make_configs0217p3s_g3s", MK)
    return _M["mk"]


def sqm():
    """sq.py (resolve_prompts / resolve_arm / build_config / Renderer): read-only, its own folder on sys.path"""
    if "sq" not in _M:
        if str(SQ.parent) not in sys.path:
            sys.path.insert(0, str(SQ.parent))
        _M["sq"] = load("sq_g3s", SQ)
    return _M["sq"]


def pins3():
    """PINS3 (the identity gate's pin list: 2A's 27 env / argument pins + v0.2.17's eight) with P3's STRATA_GR_FORK=1 and
    STRATA_POOL_DEP=1 (Karl 11-21)"""
    return dict(swr().port_pins(), **NEW_PINS, **S2_PINS, **V0217_ENV)


def sha(p, n=None):
    h = hashlib.sha256(Path(p).read_bytes()).hexdigest()
    return h[:n] if n else h


def gate(a, status, detail):
    if getattr(a, "gates", None) and getattr(a, "gate", None):
        with open(a.gates, "a") as f:
            f.write(f"{a.gate} {status} {detail}\n")


def read_gates(o):
    g = {}
    p = Path(o) / "gates.txt"
    for line in p.read_text(errors="replace").splitlines() if p.exists() else []:
        k, _, rest = line.partition(" ")
        s, _, det = rest.partition(" ")
        if k:
            g[k] = (s, GATE_TAG_RE.sub("", det))   # the last line of a gate counts
    return g


def is_info(k):
    return k in INFO_KEYS or k.startswith(("skip_", "start_", "pcie_", "info", "priority_")) or k.endswith("_info")


def start_counts(g, tag):
    """(counts, why): a start counts when its env check PASSED and none of its start gates FAILed (stage 1's left_out)"""
    st = lambda k: (g.get(k) or ("", ""))[0]   # noqa: E731
    bad = [f"{p}{tag}" for p in START_FAIL + START_VOID if st(f"{p}{tag}") == "FAIL"]
    if bad:
        return False, ", ".join(bad) + " FAIL"
    if st(f"env_{tag}") != "PASS":
        return False, f"env_{tag} {st(f'env_{tag}') or 'not written'}"
    return True, "ok"


# ------------------------------------------------------------------------------------------------ before the gap
def pin_problems(c):
    """([key problems], [pin problems]) of a config against KEYS and PINS3 (P3's values)"""
    e = c.get("env", {})
    kb = [f"{k}={c.get(k)!r} (want {v!r})" for k, v in KEYS.items() if c.get(k) != v]   # (the keys first: the line is cut)
    pb = [f"{k}={e.get(k, 'unset')} (want {v}{PIN_NOTE.get(k, '')})" for k, v in pins3().items() if e.get(k) != v]
    args = [str(x) for x in c.get("args", [])]
    for k, v in ARG_PINS.items():
        got = [args[i + 1] if i + 1 < len(args) else None for i, x in enumerate(args) if x == k]
        if got != [v]:
            pb.append(f"{k} {got[0] if len(got) == 1 else ('unset' if not got else got)} (want {v})")
    return kb, pb


def cmd_pins(a):
    c = json.loads(Path(a.config).read_text())
    kb, pb = pin_problems(c)
    bad = kb + pb
    npin, nkey = len(pins3()) + len(ARG_PINS), len(KEYS)   # (the counts derived from the lists, pins and keys apart)
    line = f"{Path(a.config).name}: " + (f"all {npin} pins and all {nkey} keys" if not bad else
                                          f"{len(pb)} of {npin} pins and {len(kb)} of {nkey} keys missing or wrong: " + "; ".join(bad))
    print(line + (" -> PASS" if not bad else " -> FAIL"))
    gate(a, "FAIL" if bad else "PASS", line[:600])
    return 0


def proc_env(pid):
    env = {}
    for kv in Path(f"/proc/{pid}/environ").read_bytes().split(b"\0"):
        if b"=" in kv:
            k, _, v = kv.partition(b"=")
            env[k.decode(errors="replace")] = v.decode(errors="replace")
    argv = [x.decode(errors="replace") for x in Path(f"/proc/{pid}/cmdline").read_bytes().split(b"\0") if x]
    st = Path(f"/proc/{pid}/stat").read_text()
    ppid = st.rsplit(")", 1)[1].split()[1]
    return env, argv, ppid


def armenv_problems(procs, cfg_path, cfg, want_sha):
    """procs: [(pid, env, sha12, parent_argv, parent_env)] - 2A's armenv with the v0.2.17 pins added to the keys (the identity
    gate's; STRATA_POOL_DEP among them)"""
    bad = []
    if len(procs) != 1:
        bad.append(f"{len(procs)} running engine(s) of {cfg['exe']} (want exactly 1: this arm's)")
    want = {k: v for k, v in cfg.get("env", {}).items() if k in ARMENV_KEYS}
    for pid, env, sha12, pargv, penv in procs:
        if sha12 != want_sha:
            bad.append(f"pid {pid}: binary sha256 {sha12} is not {want_sha}")
        for where, e in (("engine", env), ("server", penv)):
            bad += [f"{where} {k}={e.get(k, 'unset')} (want {v})" for k, v in want.items() if e.get(k) != v]
            bad += [f"{where} {k}={e[k]} set behind the config" for k in ARMENV_KEYS if k not in want and k in e]
        if cfg.get("server") not in pargv:
            bad.append(f"pid {pid}: its parent is not {cfg.get('server')}")
        if "--config" not in pargv or pargv[pargv.index("--config") + 1:pargv.index("--config") + 2] != [str(cfg_path)]:
            bad.append(f"pid {pid}: its parent's --config is not {cfg_path}")
    return bad


def cmd_armenv(a):
    cfg_path = os.path.abspath(a.config)
    cfg = json.loads(Path(cfg_path).read_text())
    exe = os.path.realpath(a.exe)
    procs = []
    if a.mock_env:
        for p in json.loads(Path(a.mock_env).read_text())["procs"]:
            procs.append((p.get("pid", "mock"), p.get("env", {}), p.get("sha12"), p.get("parent_argv", []), p.get("parent_env", {})))
    else:
        for d in Path("/proc").iterdir():
            if not d.name.isdigit():
                continue
            try:
                if os.readlink(d / "exe") != exe:
                    continue
                env, argv, ppid = proc_env(d.name)
                penv, pargv, _ = proc_env(ppid)
                procs.append((d.name, env, sha(d / "exe", 12), pargv, penv))
            except (OSError, ValueError, IndexError):
                continue
    if getattr(a, "dump", None):   # (2A: the engine's environment as it serves - the start-line check reads the fork from it)
        keep = lambda e: {k: v for k, v in e.items() if k.startswith("STRATA_") or k == "CUDA_VISIBLE_DEVICES"}   # noqa: E731
        Path(a.dump).write_text(json.dumps({"config": cfg_path, "exe": exe, "procs": [
            {"pid": p, "sha12": s, "engine": keep(e), "server": keep(pe)} for p, e, s, _pa, pe in procs]}, indent=1) + "\n")
    bad = armenv_problems(procs, cfg_path, cfg, a.sha)
    line = (f"ARM ENV OK: 1 engine, binary {a.sha}, the fetch / instrumentation / fork / v2 / v0.2.17-pin keys as configured in "
            f"the engine and its server (STRATA_GR_FORK={cfg.get('env', {}).get('STRATA_GR_FORK', 'unset')}, STRATA_POOL_DEP="
            f"{cfg.get('env', {}).get('STRATA_POOL_DEP', 'unset')}, STRATA_PREFILL_V2="
            f"{cfg.get('env', {}).get('STRATA_PREFILL_V2', 'unset')}), the parent server.py names the config" if not bad else
            "ARM ENV FAILED - this start is not the arm: " + "; ".join(bad))
    print(line)
    gate(a, "PASS" if not bad else "FAIL", line[:300])
    return 0 if not bad else 1


def render_check(spec_path, arms=("R1", "X")):
    """the sampled plan's prompts rendered by the R1 arm's and the X arm's own server trees (sq.py's Renderer, thinking off):
    (ok, line). The same ids, else sq.py ids would void X (the switch gap's render, its tree names taken from the configs)"""
    sq = sqm()
    spec = json.loads(Path(spec_path).read_text())
    prompts, bad = sq.resolve_prompts(spec)
    if bad:
        return False, "RENDER FAILED: " + "; ".join(bad)
    ids, trees = {}, {}
    for r in arms:
        c = sq.build_config(sq.resolve_arm(spec, r))
        trees[r] = Path(c["server"]).resolve().parent.parent
        R = sq.Renderer(c)
        ids[r] = {q: R(m) for q, m in prompts.items()}
    diff = [q for q in prompts if ids[arms[0]][q] != ids[arms[1]][q]]
    lens = {q: len(v) for q, v in ids[arms[0]].items()}
    line = (f"RENDER {'OK' if not diff else 'FAILED'}: the plan's prompts through {arms[0]}'s server code "
            f"({trees[arms[0]].relative_to(WS) if trees[arms[0]].is_relative_to(WS) else trees[arms[0]]}) and {arms[1]}'s "
            f"({trees[arms[1]].relative_to(WS) if trees[arms[1]].is_relative_to(WS) else trees[arms[1]]}): {lens}"
            + (f"; DIFFER: {diff}" if diff else "; identical ids"))
    return not diff, line


def cmd_render(a):
    try:
        ok, line = render_check(a.spec)
    except Exception as e:   # (a tree's import failing is a FAIL with its reason, never a crash of the driver)
        ok, line = False, f"RENDER FAILED: {type(e).__name__}: {str(e)[:200]}"
    print(line)
    gate(a, "PASS" if ok else "FAIL", line[:400])
    return 0 if ok else 1


# ------------------------------------------------------------------------------------------------ the window (2B's, verbatim)
# (Karl 11-19 22:30, "Open night tonight ... This overrides the 18:00 pause tonight, desk work included"): the one override
# that may stand in for the weekday clause - recorded by `workwin.py set until 07:00 "Karl 11-19 22:30: open night ..."`.
# Any other override (a scoped window, an open-ended one, the night icon) keeps the weekday clause (re-review SHOULD, 11-19).
KARL_NIGHT_1119 = "ok: work window (Karl 11-19 22:30: open night"
# (Karl 11-20 18:35, "Usage has reset. Karl is away until about 1 AM, so this message opens an evening window: now until 00:45
# tonight ... GPU work is allowed for the whole window"): the second such override, recorded by `workwin.py set until 00:45
# "Karl 11-20 18:35: evening window ..."`; the run must still end inside it (may-start). Nothing else is accepted.
KARL_EVENING_1120 = "ok: work window (Karl 11-20 18:35: evening window"


def window_ok(minutes, now=None, ww_env=None):
    """(ok, line): Karl's working window (workwin.py may-start MINUTES) AND the whole run inside 07:00-18:00 of a weekday -
    or inside the one window Karl opened on 11-19 at 22:30 ("open night ... overrides the 18:00 pause": KARL_NIGHT_1119; the
    run must still end inside it, which may-start checks). No other override stands in for the weekday clause."""
    t = now or dt.datetime.now().replace(microsecond=0)
    env = dict(os.environ, **(ww_env or {}))
    try:
        r = subprocess.run(["/usr/bin/python3", "-I", "-B", str(WORKWIN), "may-start", str(int(minutes))], capture_output=True,
                           text=True, env=env, timeout=30)
        wr, wout = r.returncode, (r.stdout + r.stderr).strip().splitlines()[-1:] or [""]
    except (OSError, subprocess.SubprocessError) as e:
        wr, wout = 2, [f"workwin.py could not run ({type(e).__name__})"]
    end = t + dt.timedelta(minutes=minutes)
    day_ok = (t.weekday() < 5 and t.time() >= dt.time(7, 0) and end.date() == t.date() and end.time() <= dt.time(18, 0))
    karl_window = wr == 0 and (wout[0].startswith(KARL_NIGHT_1119) or wout[0].startswith(KARL_EVENING_1120))   # (Karl 11-19 22:30) ONLY that night's window (re-review SHOULD)
    day_ok = day_ok or karl_window
    why = []
    if wr != 0:
        why.append(f"workwin.py: {wout[0][:160]}")
    if not day_ok:
        why.append(f"{t:%a %H:%M} + {int(minutes)} min ends {end:%a %H:%M}: not inside 07:00-18:00 of a weekday")
    line = ((f"the working window: a {int(minutes)}-min run from {t:%a %H:%M} ends {end:%H:%M}, inside a window Karl opened "
             f"({wout[0][:140]})" if karl_window else
             f"the working window: a {int(minutes)}-min run from {t:%a %H:%M} ends {end:%H:%M}, inside 07:00-18:00 of a weekday "
             f"and Karl's window ({wout[0][:120]})") if not why else "outside the working window: " + "; ".join(why))
    return not why, line


def cmd_window(a):
    now = None
    if os.environ.get("G3S_NOW"):          # (tests and the mock only)
        now = dt.datetime.strptime(os.environ["G3S_NOW"], "%Y-%m-%d %H:%M")
    ok, line = window_ok(a.minutes, now)
    print(line)
    gate(a, "INFO", line[:300])
    return 0 if ok else 2


# ------------------------------------------------------------------------------------------------ after the gap
def startlines_state(texts, env_dump):
    """(ok, line): all five wanted lines (v2's among them), none of the unwanted, THE FORK ON in the engine's environment (P3)"""
    txt = "".join(texts)
    want, nogo = list(ru().BASE_PRESENT), list(ru().BASE_ABSENT)
    miss = [x for x in want if x not in txt]
    found = [x for x in nogo if x in txt]
    fork = []
    try:
        d = json.loads(Path(env_dump).read_text()) if env_dump else None
    except (OSError, ValueError):
        d = None
    if not d or len(d.get("procs") or []) != 1:
        fork.append("no environment record of exactly one engine (armenv --dump)")
    else:
        p = d["procs"][0]
        for where in ("engine", "server"):
            e = p.get(where) or {}
            if e.get("STRATA_GR_FORK") != "1":
                fork.append(f"{where} STRATA_GR_FORK={e.get('STRATA_GR_FORK', 'unset')} (want 1: the fork ON, P3)")
            if e.get("STRATA_PREFILL_V2") != "1":
                fork.append(f"{where} STRATA_PREFILL_V2={e.get('STRATA_PREFILL_V2', 'unset')} (want 1)")
    line = (f"{len(want) - len(miss)}/{len(want)} wanted lines (the v2 kernels' line required)"
            + (f" (missing: {'; '.join(miss)})" if miss else "")
            + (f"; UNWANTED: {'; '.join(found)}" if found else "; none of the unwanted lines")
            + ("; the fork ON and v2 on in the engine's environment as it served (STRATA_GR_FORK=1, STRATA_PREFILL_V2=1, "
               "engine and server; v0.2.17 prints no line for the fork)" if not fork else "; " + "; ".join(fork)))
    return bool(txt) and not miss and not found and not fork, (line if txt else "no start log")


def cmd_startlines(a):
    texts = []
    for f in [a.startlog] + list(a.serverlog or []):
        try:
            texts.append(Path(f).read_text(errors="replace"))
        except OSError:
            pass
    ok, line = startlines_state(texts, a.env)
    print(line + (" -> PASS" if ok else " -> FAIL"))
    gate(a, "PASS" if ok else "FAIL", line[:500])
    return 0


def sampled_state(o, g):
    """(PASS / FAIL / NOT DECIDED, line, info) - sq.py decide's candidate X, judged with this gate's start gates"""
    p = Path(o) / "sampled" / "decision.json"
    try:
        d = json.loads(p.read_text()) if p.exists() else None
    except ValueError:
        d = None
    gs = {k: (v if isinstance(v, tuple) else (v, "")) for k, v in g.items()}
    if d is None:
        sk = next((gs[k][1] for k in ("skip_sampled", "skip_score") if k in gs), "")
        return "NOT DECIDED", f"the sampled part gave no sampled/decision.json ({sk or 'not run'})", {}
    c = (d.get("candidates") or {}).get("X", {})
    v, why = c.get("verdict", "NOT DECIDED"), c.get("why", "")
    nd = []
    for t in SQ_TAGS:
        ok, w = start_counts(gs, t)
        if not ok:
            nd.append(f"{t}: {w}")
    if (gs.get("envwatch_score") or ("", ""))[0] != "PASS":
        nd.append(f"envwatch_score {(gs.get('envwatch_score') or ('not written', ''))[0]}")
    sv = [f"{k}" for k in gs if k.startswith(START_VOID) and k.endswith("_score") and gs[k][0] == "FAIL"]
    if sv:
        nd.append(f"the scorer left out ({', '.join(sv)})")
    if nd and v in ("PASS", "FAIL"):
        why = f"sq.py gave {v} ({why[:120]}), but this gate's checks on its starts are not clean: {'; '.join(nd)}"
        v = "NOT DECIDED"
    if v not in ("PASS", "FAIL"):
        why = why or f"sq.py's verdict {c.get('verdict', 'missing')}"
        v = "NOT DECIDED"
    info = {"d2_x_ref": c.get("d2_x_ref"), "band": c.get("band") or d.get("band"), "sq_verdict": d.get("verdict"),
            "flags": d.get("flags") or []}
    return v, f"{v} - {why}"[:500], info


def cmd_sampled(a):
    v, line, _ = sampled_state(a.outdir, read_gates(a.outdir))
    print(f"the sampled test (X = P3 vs R1 = the daily): {line}")
    return 0


# ------------------------------------------------------------------------------------------------ the rules text
def rules_text():
    shas = "\n".join(f"  {p.relative_to(WS)} {sha(p, 16) if p.exists() else 'MISSING'}" for p in RULE_FILES)
    return (__doc__.strip() + "\n\nThe files this gate runs, imports or reads as configs (sha256, first 16 hex, at the freeze):\n"
            + shas + "\n")


def cmd_rules(a):
    t = rules_text()
    Path(a.out).write_text(t)
    print(f"rules frozen: {a.out} sha {hashlib.sha256(t.encode()).hexdigest()[:12]}")
    return 0


# ------------------------------------------------------------------------------------------------ the decision
def gate_lines(o):
    p = Path(o) / "gates.txt"
    out = []
    for i, line in enumerate(p.read_text(errors="replace").splitlines() if p.exists() else []):
        k, _, rest = line.partition(" ")
        st, _, det = rest.partition(" ")
        out.append((i, k, st, det))
    return out


def gate_tag(k):
    """the step a gate belongs to: fatal_sqX -> sqX, env_p216a_e7 -> e7p216a, ut_gr_parity / ut_v2_5080 -> ut"""
    if k.startswith("ut_"):
        return "ut"
    t = k.split("_", 1)[1] if "_" in k else k
    return "e7" + t[:-3] if t.endswith("_e7") else t


def stop_scope(o, g):
    if g.get("kfail", ("", ""))[0] != "FAIL":
        return None
    gl = gate_lines(o)
    first = min((i for i, k, _, _ in gl if k in STOP_KEYS), default=None)
    gapend = min((i for i, k, _, _ in gl if k == "gapend" and (first is None or i > first)), default=len(gl))
    tags = set()
    for _, k, _, det in gl:
        m = re.search(r"during (\S+)", det) if k == "kstop" else re.search(r"after (\S+)", det) if k == "kfail" else None
        if m:
            tags.add(m.group(1).rstrip(".,;)"))
    last = {k: i for i, k, _, _ in gl}
    return first, tags, last, gapend


def decide(o):
    """-> (checks, names, lines, sampled verdict, result line, json)"""
    o = Path(o)
    g = read_gates(o)
    s = lambda k: g.get(k, ("MISSING", ""))[0]   # noqa: E731
    reasons, missing, flags = [], [], []
    rp = o / "rules.txt"
    rsha = hashlib.sha256(rp.read_bytes()).hexdigest()[:12] if rp.exists() else "missing"
    if not rp.exists() or rp.read_text() != rules_text():
        flags.append(f"the rule text (or a file it names) differs from the one frozen at the gap's start (rules.txt {rsha})")
    unmatched = lambda k: k.startswith("e7_") and s(k) == "FAIL" and "slots MATCHED" not in g[k][1]   # noqa: E731
    sc = stop_scope(o, g)
    seen_stop = []

    def at_stop(k):
        if not sc:
            return False
        i = sc[2].get(k, -1)
        return ((sc[0] is not None and sc[0] <= i < sc[3])
                or (k.startswith(START_FAIL + START_VOID + ("ut_",)) and gate_tag(k) in sc[1] and i < sc[3]))
    for k in REQUIRED:
        if s(k) == "MISSING":
            missing.append(k)
        elif unmatched(k):
            missing.append(f"{k} (not decided: {g[k][1][:80]} - exact7 compares builds only at MATCHED slots)")
        elif s(k) != "PASS" and at_stop(k):
            seen_stop.append(f"{k} {s(k)}")
        elif s(k) != "PASS" and NO_ENGINE_RE.search(g[k][1]):
            missing.append(f"{k} (left out: {g[k][1][:100]})")
        elif s(k) in ("NOT-DECIDED", "SKIP", "NOTRUN"):
            missing.append(f"{k} ({s(k)}: {g[k][1][:140]})")
        elif s(k) != "PASS":
            reasons.append((k, f"{k}: {s(k)} {g[k][1]}".strip()[:300]))
    for k in sorted(g):
        if is_info(k) or k in REQUIRED:
            continue
        bad = (k.startswith(START_FAIL) and s(k) != "PASS") or (k.startswith(START_VOID) and s(k) == "FAIL")
        if bad and at_stop(k):
            seen_stop.append(f"{k} {s(k)}")
        elif k.startswith("line_") and s(k) != "PASS" and f"env_{gate_tag(k)}" not in g:
            missing.append(f"{k} (left out: the start never served - no env check ran)")
        elif k.startswith(START_FAIL) and s(k) != "PASS" and NO_ENGINE_RE.search(g[k][1]):
            missing.append(f"{k} (left out: {g[k][1][:100]})")
        elif k.startswith(START_FAIL) and s(k) != "PASS":
            reasons.append((k, f"{k}: {g[k][0]} {g[k][1]}"[:300]))
        elif k.startswith(START_VOID) and s(k) == "FAIL":
            missing.append(f"{k} (left out: {g[k][1][:120]})")
        elif k == "envwatch_score" and s(k) != "PASS":
            missing.append(f"{k} ({s(k)}: {g[k][1][:120]})")
    stopped = []
    if s("kfail") == "FAIL":
        stopped.append(f"a kernel error / kernel check failure stopped the gap ({g['kfail'][1][:160]}"
                       + (f"; {g['kstop'][1][:100]}" if "kstop" in g else "") + ")"
                       + (f"; seen at the stop (not judged as the port's): {', '.join(seen_stop)}" if seen_stop else ""))
    if s("priority") == "FAIL":
        stopped.append(f"the priority rule stopped the gap ({g['priority'][1][:160]})")
    if s("kcheck_after") == "FAIL":
        stopped.append(f"the kernel check after the gap failed ({g['kcheck_after'][1][:160]}); kwatch not cleared")
    for k, (s_, d_) in sorted(g.items()):
        if k.startswith("priority_") and k != "priority_override" and s_ == "INFO":
            flags.append(f"the priority check could not read the watch state ({k}): {d_[:120]}")
    sv, sline, sinfo = sampled_state(o, g)
    if sv == "FAIL":
        reasons.append(("sampled", f"sampled: FAIL (the distribution) - {sline}"[:300]))
    elif sv != "PASS":
        missing.append(f"sampled ({sline[:160]})")
    for fl in sinfo.get("flags") or []:
        flags.append(f"(sampled) {str(fl)[:200]}")
    checks = "FAIL" if reasons else "INCOMPLETE" if (missing or stopped) else "PASS"
    names = ([k for k, _ in reasons] if checks == "FAIL" else
             (["stopped"] if stopped else []) + [m.split(" (")[0] for m in missing] if checks == "INCOMPLETE" else [])
    also = " - and the gap was STOPPED (see the STOPPED line)" if stopped and checks == "FAIL" else ""
    if checks == "FAIL" and missing:   # (review LOW 1, 11-19) a FAIL also names what was left undecided
        also += f"; also not decided: {', '.join(dict.fromkeys(m_.split(' (')[0] for m_ in missing))}"
    nm = f" ({', '.join(dict.fromkeys(names))})" if names else ""
    stage = (f"P3 SAMPLED GATE FAIL{nm}{also}" if checks == "FAIL" else f"P3 SAMPLED GATE NOT DECIDED{nm}" if checks == "INCOMPLETE"
             else "P3 SAMPLED GATE PASS")
    head = [f"v0.2.17 P3 SAMPLED GATE (work/r26/gate-0217p3s/gap-gate0217p3s.sh; rules gate0217p3s_rules.py, frozen {rsha}): X = P3 "
            "(r26-port0217-p3.json on engine-r26p0217s2 f078f2684360: STRATA_GR_FORK=1, STRATA_POOL_DEP=1, STRATA_PREFILL_V2=1, "
            "undeclared_tool_calls call) against the daily as served (configs/P028x.json on engine-r23afetch 153ce47d3ef0) - "
            "the P3 sampled gate's sampled part; measurements only, nothing switches",
            f"VERDICT: {stage}",
            f"SAMPLED (X = P3 vs R1 = the daily as served, the noise twin R2): {sline}",
            "THE BASELINE: the daily's arms R1 / R2 ran live in this gap (the P3 sampled gate's form: sq.py has no stored-baseline mode; one "
            "scorer over every arm)",
            f"START LINES (P3's served start sqX): {s('startlines_P3')} - {g.get('startlines_P3', ('', 'not checked'))[1][:300]}",
            f"LOSSLESS (X's config + sqX's slice): {s('lossless')}; LOST ANSWERS (sqX): {s('lost_answers')}"]
    head += [f"STOPPED: {x}; the daily was brought back (see result.txt)" for x in stopped]
    body = [f"P3 SAMPLED CHECKS: {checks}"]
    body += [f"  - {r}" for _, r in reasons] + [f"  - not run / not decided / left out: {m_}" for m_ in missing]
    for k in INFO_KEYS:
        if k in g:
            body.append((f"  (info) {k}: {g[k][0]} {g[k][1]}"[:560] + INFO_NOTES.get(k, ""))[:700])
    for k in sorted(g):
        if k.startswith(("pcie_", "skip_", "info_swap_")):
            body.append(f"  (info) {k}: {g[k][1][:160]}")
    body += [f"FLAG {f}" for f in flags]
    body.append("NOT COVERED here: exactness (the identity gate: results/r26/IDENTITY-0217-RESULT-1120.md), the serve gates "
                "(2C-serve on P3), speed (the final comparison P3 v the daily), pictures.")
    nxt = ("the sampled distribution holds on P3 within the noise bound; with 2C-serve on P3 and the speed comparison, the switch "
           "proposal is Karl's" if stage == "P3 SAMPLED GATE PASS" else "Karl decides (see the lines above)")
    body.append(f"NEXT: {nxt}. Nothing switches (8080 stays the daily); every line here is a proposal to Karl.")
    rl = f"{stage} | SAMPLED {sv} | START LINES {s('startlines_P3')} | LOSSLESS {s('lossless')}"
    res = {"rules_sha": rsha, "gate": stage, "checks": checks, "names": names, "reasons": [r for _, r in reasons],
           "missing": missing, "stopped": stopped, "seen_at_the_stop": seen_stop,
           "sampled": {"verdict": sv, "why": sline, **sinfo}, "startlines_P3": s("startlines_P3"), "lossless": s("lossless"),
           "lost_answers": s("lost_answers"), "flags": flags, "result_line": rl}
    verdict = [stage, f"SAMPLED {sv}", f"START LINES (P3, sqX) {s('startlines_P3')}", NEXT_LINE]
    return checks, names, head + body, sv, rl, res, verdict


def cmd_decide(a):
    o = Path(a.outdir)
    checks, names, lines, sv, rl, res, verdict = decide(o)
    txt = "\n".join(lines) + "\n"
    (o / "decision.txt").write_text(txt)
    (o / "decision.json").write_text(json.dumps(res, indent=1, default=str) + "\n")
    (o / "verdict.txt").write_text("\n".join(verdict) + "\n")
    (o / "result-line.txt").write_text(rl + "\n")
    if not a.quiet:
        print(txt, end="")
    return 0


# ------------------------------------------------------------------------------------------------ selftest
def selftest(scratch):
    root = Path(scratch)
    shutil.rmtree(root, ignore_errors=True)
    root.mkdir(parents=True)
    fails, n = [], [0]
    ns = argparse.Namespace

    def check(name, cond, txt=""):
        n[0] += 1
        print(f"{'ok  ' if cond else 'FAIL'} {name}")
        if not cond:
            fails.append(name)
            print("     " + str(txt).replace("\n", "\n     ")[:2000])

    def quiet(fn, *x, **kw):
        with contextlib.redirect_stdout(io.StringIO()):
            return fn(*x, **kw)
    gf = root / "g.txt"
    last = lambda: gf.read_text().splitlines()[-1]   # noqa: E731
    # 1. the pins (35 pins, 4 keys, derived from the lists): the real P3 PASS; P2 itself FAIL naming both of P3's values (the
    # negative control: the check catches a config that is not P3); a P3 copy at --short-read 16 FAIL
    npin, nkey = len(pins3()) + len(ARG_PINS), len(KEYS)
    quiet(cmd_pins, ns(config=str(P3), gate="p", gates=str(gf)))
    check(f"pins: the real r26-port0217-p3.json -> PASS (all {npin} pins - PINS3 with the fork ON and STRATA_POOL_DEP=1 - and all "
          f"{nkey} keys)", npin == 35 and nkey == 4 and last().startswith(f"p PASS r26-port0217-p3.json: all {npin} pins and all {nkey} keys"), last())
    quiet(cmd_pins, ns(config=str(S2), gate="p", gates=str(gf)))
    check("pins (the negative control): P2 itself (the fork off, POOL_DEP 0) -> FAIL '2 of 35 pins', both named, POOL_DEP as Karl's "
          "11-21 adoption", last().startswith(f"p FAIL r26-port0217-s2.json: 2 of {npin} pins and 0 of {nkey} keys")
          and "STRATA_GR_FORK=0 (want 1: the fork ON, Karl 11-21)" in last()
          and "STRATA_POOL_DEP=0 (want 1: Karl's 11-21 adoption)" in last(), last())
    c = json.loads(P3.read_text())
    av = [str(x) for x in c["args"]]
    av[av.index("--short-read") + 1] = "16"
    c["args"] = av
    (root / "p3-sr16.json").write_text(json.dumps(c))
    quiet(cmd_pins, ns(config=str(root / "p3-sr16.json"), gate="p", gates=str(gf)))
    check("pins: a P3 copy at --short-read 16 -> FAIL naming it", last().startswith("p FAIL") and "--short-read 16 (want 64)" in last(), last())
    # 2. the configs: make + check on the real files (--no-sha) PASS; a P3 copy with STRATA_POOL_DEP 0 FAIL naming make_p3.py; a
    # P2 copy with the fork on FAIL; a source changed after make FAIL
    cfgd = root / "configs"

    def mkns(**kw):
        return ns(**dict(dict(outdir=str(cfgd), log_dir=str(root / "logs"), src_s2a=None, src_s2=None, src_p3=None, reader=None,
                              no_sha=True, gate="c", gates=str(gf)), **kw))
    quiet(mk().cmd_make, mkns())
    check("make_configs: make + check on the real 2A P2 / P2 / P3 files -> PASS (P3 = make_p3.py's output from P2; P2 = its "
          "recipe from 2A's P2)", last().startswith("c PASS CONFIG CHECK OK"), last())
    c = json.loads(P3.read_text())
    c["env"]["STRATA_POOL_DEP"] = "0"
    (root / "p3-pooldep0.json").write_text(json.dumps(c, indent=2) + "\n")
    quiet(mk().cmd_make, mkns(outdir=str(root / "configs-pd0"), src_p3=str(root / "p3-pooldep0.json")))
    check("make_configs: a P3 copy with STRATA_POOL_DEP back to 0 -> CONFIG CHECK FAILED naming make_p3.py",
          last().startswith("c FAIL") and "make_p3.py" in last(), last())
    c = json.loads(S2.read_text())
    c["env"]["STRATA_GR_FORK"] = "1"
    (root / "s2-forkon.json").write_text(json.dumps(c, indent=2) + "\n")
    quiet(mk().cmd_make, mkns(outdir=str(root / "configs-s2"), src_s2=str(root / "s2-forkon.json")))
    check("make_configs: a P2 copy with the fork on (not its recipe from 2A's P2, and not make_p3.py's source) -> CONFIG CHECK FAILED",
          last().startswith("c FAIL") and ("is not its recipe" in last() or "make_p3.py" in last()), last())
    man = json.loads((cfgd / "manifest.json").read_text())
    man["_shas"]["P028x.json"] = "0" * 64
    (cfgd / "manifest.json").write_text(json.dumps(man))
    quiet(mk().cmd_check, ns(outdir=str(cfgd), no_sha=True, gate="c", gates=str(gf)))
    check("make_configs: a source changed since make (the manifest's P028x sha) -> CONFIG CHECK FAILED naming it",
          last().startswith("c FAIL") and "changed since the configs were made" in last(), last())
    # 3. the sampled arms: sq.py derive of the real spec (CPU, read only, into the scratch) -> OK; cfg_sampled PASS; pins_x PASS;
    # X with the fork off -> FAIL
    sqo = root / "sq"
    with contextlib.redirect_stdout(io.StringIO()):
        drc, drep = sqm().cmd_derive(str(SPEC), str(sqo), quiet=True)
    check("derive: spec-p3s.json -> OK (R1's check_equal OK: the daily's config as 2A had it; X = engine-r26p0217s2 f078f2684360, "
          "STRATA_POOL_DEP in the binary)", drc == 0 and drep["arms"].get("R1", {}).get("check_equal") == "OK", drep.get("problems"))
    if drc == 0:
        quiet(mk().cmd_sampled, ns(sqo=str(sqo), src_p3=None, gate="s", gates=str(gf)))
        check("sampled arms: R1 = R2 = the daily's test form, X = P3's (each + STRATA_DEBUG=1) -> PASS",
              last().startswith("s PASS SAMPLED ARMS OK"), last())
        quiet(cmd_pins, ns(config=str(sqo / "cfg" / "X.json"), gate="p", gates=str(gf)))
        check("pins_x: sq.py derive's X (P3's test form + STRATA_DEBUG=1) carries every pin and key -> PASS",
              last().startswith(f"p PASS X.json: all {npin} pins and all {nkey} keys"), last())
        keep = (sqo / "cfg" / "X.json").read_text()
        x = json.loads(keep)
        x["env"]["STRATA_GR_FORK"] = "0"
        (sqo / "cfg" / "X.json").write_text(json.dumps(x))
        quiet(mk().cmd_sampled, ns(sqo=str(sqo), src_p3=None, gate="s", gates=str(gf)))
        check("sampled arms: X with the fork off -> FAIL", last().startswith("s FAIL"), last())
        (sqo / "cfg" / "X.json").write_text(keep)
        xc = json.loads(keep)
    else:
        xc = swr().test_form(P3)
        xc["env"] = dict(xc["env"], STRATA_DEBUG="1")
    # 4. armenv on fake /proc readings (+ the dump the start-line check reads)
    me, dump = root / "menv.json", root / "dump.json"
    xp = root / "X.json"
    xp.write_text(json.dumps(xc))
    ok_proc = {"pid": 1, "env": dict(xc["env"]), "sha12": P_SHA, "parent_env": dict(xc["env"]),
               "parent_argv": ["python", xc["server"], "--config", str(xp)]}

    def arm_rc(proc, sha_=P_SHA, dump_=None):
        me.write_text(json.dumps({"procs": [proc]}))
        return quiet(cmd_armenv, ns(exe=xc["exe"], config=str(xp), sha=sha_, mock_env=str(me), dump=dump_, gate="a", gates=str(gf)))
    rc = arm_rc(ok_proc, dump_=str(dump))
    dj = json.loads(dump.read_text())
    check("armenv: P3's sha, the fetch / fork / v2 / v0.2.17-pin keys in engine and server, the parent's --config -> PASS; the dump "
          "holds STRATA_GR_FORK=1 and STRATA_POOL_DEP=1", rc == 0 and dj["procs"][0]["engine"].get("STRATA_GR_FORK") == "1"
          and dj["procs"][0]["server"].get("STRATA_POOL_DEP") == "1" and "STRATA_POOL_DEP=1" in last(), last())
    rc1 = arm_rc(dict(ok_proc, env=dict(xc["env"], STRATA_GR_FORK="0")))
    rc2 = arm_rc(dict(ok_proc, parent_env=dict(xc["env"], STRATA_POOL_DEP="0")))
    l2 = last()
    rc3 = arm_rc(dict(ok_proc, env={k: v for k, v in xc["env"].items() if k != "STRATA_PREFILL_V2"}))
    rc4 = arm_rc(ok_proc, "f2a94d8c83a9")
    check("armenv: the fork off in the engine -> FAIL; STRATA_POOL_DEP=0 in the server -> FAIL naming it; STRATA_PREFILL_V2 missing "
          "-> FAIL; 2A's P2 engine sha -> FAIL", rc1 == 1 and rc2 == 1 and "server STRATA_POOL_DEP=0 (want 1)" in l2 and rc3 == 1
          and rc4 == 1, l2)
    # 5. the start lines: all five (v2's required), the fork ON from the dump
    five = ("strata verify: the doorbell writes the CPU pool's Q8_K rows (STRATA_ROUTER_Q8K)\nstrata mtp: EXACT speculative "
            "sampling on (STRATA_SPEC_EXACT)\nstrata: cumulative draft length ON (STRATA_DRAFT_CUM)\nstrata: the cost gate prices "
            "draft steps 1-7\nstrata: prompt experts: v2 kernels for IQ3_XXS gate/up (17 of 48 layers), IQ4_NL down (39 of 48 "
            "layers) (STRATA_PREFILL_V2=1, adapted from Basalt)\n")
    arm_rc(ok_proc, dump_=str(dump))
    ok_, line_ = startlines_state([five], str(dump))
    check("startlines: the five lines (the v2 kernels' among them) + the fork ON in the dump -> PASS", ok_ and "5/5 wanted" in line_
          and "the fork ON" in line_, line_)
    ok_, line_ = startlines_state([five.replace("prompt experts: v2 kernels", "prompt experts: native kernels")], str(dump))
    check("startlines: no v2 kernels' line -> FAIL naming it", not ok_ and "missing: prompt experts: v2 kernels" in line_, line_)
    ok_, line_ = startlines_state([five + "NVIDIA: --prefill auto may take chunks up to 32768\n"], str(dump))
    check("startlines: an unwanted line -> FAIL", not ok_ and "UNWANTED" in line_, line_)
    fork_off = root / "dump-forkoff.json"
    fork_off.write_text(json.dumps({"procs": [{"pid": 1, "engine": dict(xc["env"], STRATA_GR_FORK="0"), "server": dict(xc["env"])}]}))
    ok_, line_ = startlines_state([five], str(fork_off))
    ok2, line2 = startlines_state([five], str(root / "none.json"))
    check("startlines: the fork OFF in the engine's environment -> FAIL; no environment record -> FAIL",
          not ok_ and "STRATA_GR_FORK=0 (want 1" in line_ and not ok2 and "no environment record" in line2, (line_, line2))
    # 6. the sampled verdict: the P3 sampled gate's stored real decision.json (X PASS, D2 2.515) under clean start gates; FAIL; a void start;
    # the scorer's env check; no decision; sq.py NOT DECIDED
    def sqdir(name, verdict="PASS", gates=None, real=False):
        d = root / name
        (d / "sampled").mkdir(parents=True)
        if real:
            shutil.copy(O2A / "sampled" / "decision.json", d / "sampled" / "decision.json")
        elif verdict:
            (d / "sampled" / "decision.json").write_text(json.dumps({"verdict": f"ALL {verdict}", "band": 11.3449, "candidates": {
                "X": {"verdict": verdict, "why": f"D2(X, R1) {1.3 if verdict == 'PASS' else 22.0} vs the noise bound 11.345",
                      "d2_x_ref": 1.3}}}))
        gg = {f"env_{t}": ("PASS", "") for t in SQ_TAGS}
        gg["envwatch_score"] = ("PASS", "")
        gg.update(gates or {})
        return d, gg
    d, gg = sqdir("sq-real", real=True)
    check("sampled: the P3 sampled gate's stored decision.json (X PASS, D2 2.515) with clean start gates -> PASS",
          sampled_state(d, gg)[0] == "PASS" and "2.515" in sampled_state(d, gg)[1], sampled_state(d, gg))
    d, gg = sqdir("sq-fail", "FAIL")
    check("sampled: X FAIL (D2 above the band) -> FAIL", sampled_state(d, gg)[0] == "FAIL")
    d, gg = sqdir("sq-void", "PASS", {"swap_sqX": ("FAIL", "synthetic")})
    v_, l_, _ = sampled_state(d, gg)
    check("sampled: PASS but swap_sqX FAIL -> NOT DECIDED naming it", v_ == "NOT DECIDED" and "swap_sqX FAIL" in l_, l_)
    d, gg = sqdir("sq-env", "PASS", {"envwatch_score": ("FAIL", "ENV CHECK FAILED")})
    d2, gg2 = sqdir("sq-none", None)
    d3, gg3 = sqdir("sq-nd", "NOT DECIDED")
    check("sampled: the scorer's env check FAIL -> NOT DECIDED; no decision.json -> NOT DECIDED; sq.py NOT DECIDED -> NOT DECIDED",
          sampled_state(d, gg)[0] == "NOT DECIDED" and sampled_state(d2, gg2)[0] == "NOT DECIDED"
          and sampled_state(d3, gg3)[0] == "NOT DECIDED")
    # 7. the render: the real spec's R1 (the daily's server tree) and X (the port's, terminal/) to the same ids
    try:
        ok_, line_ = render_check(SPEC)
    except Exception as e:   # noqa: BLE001
        ok_, line_ = False, f"{type(e).__name__}: {e}"
    check("render: spec-p3s.json's prompts through strata-r22p028x's and strata-r26p0217/terminal's server code -> identical ids",
          ok_ and "identical ids" in line_ and "strata-r26p0217/terminal" in line_, line_)
    # 8. decide on synthetic gates (+ a sampled decision)
    allpass = {k: "PASS" for k in REQUIRED}
    allpass.update({f"env_{t}": "PASS" for t in SQ_TAGS})
    allpass["envwatch_score"] = "PASS"

    def mk_dir(name, gates, sq="PASS", extra=()):
        d = root / name
        (d / "sampled").mkdir(parents=True)
        if sq:
            (d / "sampled" / "decision.json").write_text(json.dumps({"verdict": f"ALL {sq}", "candidates": {"X": {
                "verdict": sq, "why": "D2(X, R1) 1.3 <= the noise bound 11.345"}}}))
        (d / "gates.txt").write_text("".join(f"{k} {v} synthetic [g3s 11-24 10:00]\n" for k, v in gates.items())
                                     + "".join(x + "\n" for x in extra))
        (d / "rules.txt").write_text(rules_text())
        return d

    def run(d):
        cmd_decide(ns(outdir=str(d), quiet=True))
        return ((d / "verdict.txt").read_text(), (d / "decision.txt").read_text(), json.loads((d / "decision.json").read_text()))
    v, t, j = run(mk_dir("all", allpass))
    check("decide: every REQUIRED gate PASS and the sampled test PASS -> P3 SAMPLED GATE PASS | SAMPLED PASS | START LINES ... PASS "
          "| NEXT; the BASELINE line", v.splitlines() == ["P3 SAMPLED GATE PASS", "SAMPLED PASS", "START LINES (P3, sqX) PASS", NEXT_LINE]
          and "THE BASELINE: the daily's arms R1 / R2 ran live in this gap" in t and "the switch proposal is Karl's" in t, v + t[:1500])
    v, t, j = run(mk_dir("sqf", allpass, sq="FAIL"))
    check("decide: the sampled test FAIL -> P3 SAMPLED GATE FAIL (sampled), SAMPLED FAIL",
          v.splitlines()[:2] == ["P3 SAMPLED GATE FAIL (sampled)", "SAMPLED FAIL"], v)
    v, t, j = run(mk_dir("env", dict(allpass, env_sqX="FAIL")))
    check("decide: env_sqX FAIL -> P3 SAMPLED GATE FAIL (env_sqX), and the sampled test NOT DECIDED (sqX does not count)",
          v.startswith("P3 SAMPLED GATE FAIL (env_sqX)") and v.splitlines()[1] == "SAMPLED NOT DECIDED", v)
    v, t, j = run(mk_dir("void", dict(allpass, timeout_sqR2="FAIL", mem_score="FAIL")))
    check("decide: timeout_sqR2 / mem_score FAIL -> NOT DECIDED naming them and the sampled test, not FAIL",
          v.startswith("P3 SAMPLED GATE NOT DECIDED") and all(x in v for x in ("timeout_sqR2", "mem_score", "sampled"))
          and not j["reasons"], v)
    v, t, j = run(mk_dir("startl", dict(allpass, startlines_P3="FAIL")))
    check("decide: startlines_P3 FAIL (the v2 line or the fork) -> P3 SAMPLED GATE FAIL (startlines_P3)",
          v.startswith("P3 SAMPLED GATE FAIL (startlines_P3)"), v)
    g_ = dict(allpass)
    g_.pop("pins_x")
    v, t, j = run(mk_dir("nopx", g_))
    check("decide: pins_x not written -> P3 SAMPLED GATE NOT DECIDED (pins_x)", v.startswith("P3 SAMPLED GATE NOT DECIDED (pins_x)"), v)
    v, t, j = run(mk_dir("kstop", allpass, extra=["kstop INFO a kernel-error marker seen during sqX [g3s 11-24 10:30:02]",
                                                  "kfail FAIL a kernel error is recorded (kwatch not cleared) [g3s 11-24 10:30]",
                                                  "fatal_sqX FAIL 1 line(s): the engine had stopped [g3s 11-24 10:30]",
                                                  "kfail FAIL after sqX [g3s 11-24 10:30]"]))
    check("decide: a kernel error during sqX whose kill leaves fatal_sqX -> NOT DECIDED (stopped first), fatal_sqX seen at the stop",
          v.startswith("P3 SAMPLED GATE NOT DECIDED (stopped") and "fatal_sqX FAIL" in str(j["seen_at_the_stop"])
          and not j["reasons"], v + t)
    d = mk_dir("rules", allpass)
    (d / "rules.txt").write_text("edited\n")
    v, t, j = run(d)
    check("decide: a rules.txt that differs from the rules now -> FLAG", "FLAG the rule text" in t, t)
    # 9. the working window (gate 2B's window_ok and its cases, verbatim) and the frozen rules
    wst = root / "ww.json"
    wst.write_text("[]")
    cases = [("2026-11-20 09:00", 105, True), ("2026-11-20 16:20", 105, False), ("2026-11-21 10:00", 105, False),
             ("2026-11-20 06:30", 30, False), ("2026-11-20 16:15", 105, True), ("2026-11-20 16:25", 95, True)]
    res_w = [window_ok(m, dt.datetime.strptime(t_, "%Y-%m-%d %H:%M"), {"WORKWIN_NOW": t_, "WORKWIN_STATE": str(wst)})[0] for t_, m, _ in cases]
    check("window: Fri 09:00 +105 ok; Fri 16:20 +105 (ends 18:05) no; Sat no; 06:30 no; Fri 16:15 +105 ok; Fri 16:25 +95 (begin) ok",
          res_w == [x for _, _, x in cases], res_w)
    # (Karl 11-19 22:30) an override he opened by message: 'until 07:00' set Thu 22:30 -> the weekday clause yields to it
    t0 = dt.datetime(2026, 11, 19, 22, 30).timestamp(); t1 = dt.datetime(2026, 11, 20, 7, 0).timestamp()
    wov = root / "ww-night.json"
    wov.write_text(json.dumps([{"day": "2026-11-19", "mode": "until", "start": t0, "end": t1,
                                "why": "Karl 11-19 22:30: open night - test"}]))
    cases2 = [("2026-11-19 22:40", 95, True), ("2026-11-20 06:00", 95, False), ("2026-11-19 22:20", 95, False)]
    res_n = [window_ok(m, dt.datetime.strptime(t_, "%Y-%m-%d %H:%M"), {"WORKWIN_NOW": t_, "WORKWIN_STATE": str(wov)}) for t_, m, _ in cases2]
    check("window (Karl's override): Thu 22:40 +95 inside his 'until 07:00' -> ok, naming his window; Fri 06:00 +95 (past its end) "
          "no; Thu 22:20 +95 (before it began, the weekday pause) no",
          [r[0] for r in res_n] == [x for _, _, x in cases2] and "inside a window Karl opened" in res_n[0][1], res_n)
    wpz = root / "ww-pause.json"
    t2 = dt.datetime(2026, 11, 20, 9, 0).timestamp()
    wpz.write_text(json.dumps([{"day": "2026-11-20", "mode": "pause", "start": t2, "end": None, "why": "Karl: pause (test)"}]))
    rp = window_ok(60, dt.datetime(2026, 11, 20, 10, 0), {"WORKWIN_NOW": "2026-11-20 10:00", "WORKWIN_STATE": str(wpz)})
    check("window: a pause Karl set on a weekday morning -> no, though 10:00 + 60 is inside weekday hours", not rp[0], rp)
    # (re-review SHOULD) any OTHER live override keeps the weekday clause: a scoped weekend window, the night icon
    t3, t4 = dt.datetime(2026, 11, 21, 9, 0).timestamp(), dt.datetime(2026, 11, 21, 18, 0).timestamp()
    wsc = root / "ww-scoped.json"
    wsc.write_text(json.dumps([{"day": "2026-11-21", "mode": "until", "start": t3, "end": t4, "why": "Karl: resume until 6 PM, X only"}]))
    rs_ = window_ok(60, dt.datetime(2026, 11, 21, 10, 0), {"WORKWIN_NOW": "2026-11-21 10:00", "WORKWIN_STATE": str(wsc)})
    t5, t6 = dt.datetime(2026, 11, 20, 20, 0).timestamp(), dt.datetime(2026, 11, 21, 7, 0).timestamp()
    wni = root / "ww-icon.json"
    wni.write_text(json.dumps([{"day": "2026-11-20", "mode": "night", "start": t5, "end": t6, "why": "Run GPU work tonight (icon)"}]))
    ri_ = window_ok(60, dt.datetime(2026, 11, 20, 21, 0), {"WORKWIN_NOW": "2026-11-20 21:00", "WORKWIN_STATE": str(wni)})
    check("window: another override (a scoped Saturday window; the night icon) keeps the weekday clause -> no", not rs_[0] and not ri_[0],
          (rs_, ri_))
    rt = rules_text()
    check("rules.txt: the baseline's and the fork's rule words, the driver's / sq.py's / P3's sha lines",
          "THE BASELINE (as 2A)" in rt and "AND THE FORK" in rt and "work/r26/gate-0217p3s/gap-gate0217p3s.sh " in rt
          and "work/r23/sampled-qwen/sq.py " in rt and "results/r26/port0217/r26-port0217-p3.json " in rt, rt[-900:])
    print(f"gate0217p3s selftest: {n[0]} checks, {len(fails)} failure(s)")
    return 1 if fails else 0


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    sp = ap.add_subparsers(dest="cmd", required=True)

    def sub(name, *pos):
        p = sp.add_parser(name)
        for x in pos:
            p.add_argument(x)
        p.add_argument("--gate")
        p.add_argument("--gates")
        return p
    sub("pins", "config")
    p = sub("armenv", "exe", "config")
    p.add_argument("--sha", required=True)
    p.add_argument("--dump")
    p.add_argument("--mock-env")
    p = sub("startlines", "startlog")
    p.add_argument("serverlog", nargs="*")
    p.add_argument("--env")
    sub("render", "spec")
    p = sub("window")
    p.add_argument("minutes", type=int)
    sp.add_parser("sampled").add_argument("outdir")
    sp.add_parser("rules").add_argument("out")
    p = sp.add_parser("decide")
    p.add_argument("outdir")
    p.add_argument("--quiet", action="store_true")
    sp.add_parser("selftest").add_argument("scratch")
    a = ap.parse_args()
    if a.cmd == "selftest":
        return selftest(a.scratch)
    return {"pins": cmd_pins, "armenv": cmd_armenv, "startlines": cmd_startlines, "render": cmd_render, "window": cmd_window,
            "sampled": cmd_sampled, "rules": cmd_rules, "decide": cmd_decide}[a.cmd](a)


if __name__ == "__main__":
    sys.exit(main())
