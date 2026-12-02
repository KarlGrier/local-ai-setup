#!/usr/bin/env python3
"""gate0217id_rules.py - r26 (written 2026-11-20 at the desk, NOT RUN on gate data; only its selftest ran, on stored and
synthetic data): THE v0.2.17 REBASE'S IDENTITY GATE (Karl 11-20: "Rebase the port onto v0.2.17 ..., with every new upstream
default pinned off, and re-run the cheap identity checks (exact7 vs stock v0.2.17, self-repeat) so the stage-2 results carry
over. Tell me if anything doesn't carry over."; results/r26/REBASE-0217.md). P2 = results/r26/port0217/r26-port0217-s2.json:
2A's P2 (results/r25/port0216/r25-port0216-s2.json) on engine-r26p0217s2 = v0.2.17 + the same 39 commits (branch r26-port0217),
v0.2.17's new defaults pinned off (STRATA_L2_PF / Q80_ROWS1 / EXP_MODE / POOL_DEP / PREFILL_CPU_SHARE_AUTO / SPLIT_CPU_SHARE =
0, STRATA_NO_KQ512=1, --short-read 64). The driver: work/r26/gate-0217id/gap-gate0217id.sh (started by gate-start.sh); the
configs: make_configs0217id.py; the served start's client: sv_client.py. The model: gate 2A (work/r25/gate-0216s2a/: its
machinery and decision form, reviewed 11-19) with the sampled test, the fixtures' state, the CPU ctest (run at the desk after the
build: REBASE-0217.md) and the GPU unit tests other than the guards and v2's bits REMOVED; one served start (SV) added for the
start lines, which 2A read on its sampled arm X. Written down BEFORE any run; the driver freezes this text (and the sha256 of
every file the gap runs) into the gate's rules.txt before the gap opens; `decide` flags a later change. NOTHING SWITCHES: 8080
stays the daily (P028x on the fetch build); every verdict is a PROPOSAL to Karl.

THE BUILDS: engine-r26p0217s2 (results/r26/port/build-r26p0217.sh engine: branch r26-port0217 = v0.2.17 12d491da4 + 39 commits,
v0.2.17's default no-MMQ build, -DSTRATA_OWN_CPU_QUANT=OFF), its tests tree strata-r26p0217/build-r26-tests (the same recipe's
tests mode), the release reference engine-v0217stock (results/r26/port/build-v0217stock.sh, built alike), the daily
engine-r23afetch (153ce47d3ef0, configs/P028x.json: port_gap4.sh brings it back).

ARMS (make_configs0217id.py; written at run time into OUTDIR/configs): P2H = P2's CLI form (test form, no STRATA_ADAPT_FETCH,
--max-context 131072); P2OFF = P2H with our five switches unset (STRATA_SPEC_EXACT, STRATA_GR_FORK, STRATA_ROUTER_Q8K,
STRATA_COST_GATE, STRATA_DRAFT_CUM) and no --chat-cache flags, STRATA_PREFILL_V2=1 KEPT; ST = P2OFF on stock v0.2.17; SV = P2's
served form (its test form: STRATA_ADAPT_FETCH=2, --max-context 262144).

PINS3 (`pins`, REQUIRED on P2 = r26-port0217-s2.json AND on P2H, before the gap; 34 env pins + 2 argument pins and 4 keys, the
counts always derived from the lists): 2A's 27 (the v0.2.13 port's 19, STRATA_KV_HOST_DMA / MTP_BATCH_F16 / WINDOW_WARM /
TOOL_MARKUP_RETRY / OOMD_PACER = 0, STRATA_PREFILL_V2=1, STRATA_GR_FORK=0, the engine argument --conversation-spill-mib 0) +
v0.2.17's eight: STRATA_L2_PF=0, STRATA_Q80_ROWS1=0, STRATA_EXP_MODE=0, STRATA_POOL_DEP=0, STRATA_PREFILL_CPU_SHARE_AUTO=0,
STRATA_SPLIT_CPU_SHARE=0, STRATA_NO_KQ512=1 and --short-read 64; the keys "drafting": "mtp", "user_args": ["--kv-resident",
"32768"], "tool_markup_retry": false and "undeclared_tool_calls": "call". Not there: a hard refusal before the gap.

0 BEFORE THE GAP (no GPU; REQUIRED unless INFO):
  build_p2   engine-r26p0217s2/strata = its SHA256 file = strata-r26p0217/build-r26/strata; SOURCE names "v0.2.17 + 39 commits
             (branch r26-port0217 HEAD)" at the worktree's HEAD now; 39 commits on v0.2.17; the worktree clean
  build_st   engine-v0217stock: its SHA256 file, SOURCE = stock v0.2.17 at its commit, strata-v0217stock at v0.2.17 and clean
  build8 / buildopts / testbins   both configure logs say 8-row windows; no STRATA_MMQ line and STRATA_OWN_CPU_QUANT:BOOL=OFF in
             both trees, both SOURCE files say so; the tests tree's patch_guard_test and prefill_fused_iq_test newer than HEAD
  cfg        make_configs0217id.py make + check (P2 = its recipe from 2A's P2 file; P2H / P2OFF / ST / SV their recipes); pins /
             pins_h (PINS3)
  s2aref     INFO: 2A's exact7 reference (results/r25/gate-0216s2a/e7ref.json, label g2a11191353-p216a) and its 7 stored
             outputs, and 2A's long40 logit files (results/r25/gate-0216s2a/pfy/p216, 40) are there (else a hard refusal)
2 GPU UNIT TESTS (in the gap, before any server; each program run directly from the tests tree, its own cap):
  ut_patch_guard_test (its GGUF + MTP args, both GPUs visible) - exit 0 PASS, 77 SKIP (-> NOT DECIDED), else FAIL (a cap = FAIL).
  PREFILL_V2's bits ON EACH CARD (2A's rule, unchanged): prefill_fused_iq_test --v2 --no-timing with CUDA_VISIBLE_DEVICES = the
  RTX 5080 alone (ut_v2_5080), then the RTX 4060 Ti alone (ut_v2_4060ti). PASS = exit 0 AND its output: >= 1 "v2 part:" line,
  each "H codes moved 0 of", "scales max rel 0.00e+00" and "down v2 vs current rel RMS 0.000e+00 worst row 0.000e+00"; >= 1
  "mode 3" line, each "0.000e+00 worst row 0.000e+00"; no "v2 part: ... (skipped)" line; the "parity passed" line; the
  4060 Ti's v2 pair list = the 5080's. Exit 77 -> SKIP (NOT DECIDED); any other exit, a cap, or a line not bit for bit -> FAIL.
3 EXACT7 at pin 2500, slots MATCHED (bringup/lib/exact7.sh; port0211_rules.py e7gate), 2A's machinery:
  e7_release  P2OFF vs ST 7/7 ("the port with our switches off = stock v0.2.17"; FIRST)
  guards      "strata patch guards: 7 checked, 0 off" in P2H's x-math - judged only when no kernel stop came and the item
              finished
  e7_repeat   P2H vs P2H 7/7: stored as THE REBASED PORT'S EXACT7 REFERENCE (e7ref.json) only when it PASSES
  e7_vs_2a    INFO (the carry-over question, Karl 11-20): P2H vs 2A's reference on v0.2.16 (g2a11191353-p216a). 7/7 = the
              stage-2 numbers carry over as measured; a difference is v0.2.17's own (stock moved too) and is named, never a FAIL
  v2line_e7   INFO: the v2 kernels' start line in P2H's exact7 prompt items (x-p2000 / x-32k / x-112k .err files)
  A pair whose slots are not MATCHED is NOT DECIDED (INCOMPLETE), never a FAIL (the 10-22 slot-pin rule); a run whose 7
  items do not all have an "output :" line is left out (rc_e7NAME); a pair runs only against a clean reference run.
4 LONG40 on P2H: pf_yardstick long40 (env_pfy); kl2_p217 = work/r22/kernel_rule2.py and kl3_p217 = kernel_rule3.py (KL mean,
  p90, KL > 1, top-1 AND the text NLL) against gap 8's references (ref; unfused, cpushare), as 2A - REQUIRED.
  logits_vs_p216 INFO (the carry-over question): P2H's 40 first-token logit files byte-compared with 2A's p216 (v0.2.16, the
  same config: results/r25/gate-0216s2a/pfy/p216, itself byte-identical to stock S16E); every differing file is named.
5 THE SERVED START SV (one fresh test server, P2's served form; the start gates below): sv_client.py sends ONE request (a
  ~1,300-token prompt - longer than --short-read 64, so the prompt path and its plan run - 256 tokens, the config's sampling)
  and requires a 200 with text or reasoning and a finish reason -> its chain rc. Then (CPU, after the end): startlines_P2 =
  ALL FIVE of port0211's wanted start lines - the Q8_K doorbell, EXACT sampling, the cumulative draft length, the cost gate
  AND the v2 kernels' line - none of the unwanted lines, AND the fork off and v2 on in the environment the engine and its
  server had as it served (armenv --dump: STRATA_GR_FORK=0, STRATA_PREFILL_V2=1) - REQUIRED.

START GATES (the SV start; 2A's rule): env_sv (port0211_rules.py envcheck --ngpu 2 --pins), fenv_sv (this file's armenv: one
engine of the arm's binary sha, the fetch / instrumentation / fork / v2 / v0.2.17-pin keys as configured in the engine and its
server, the parent server.py's --config), line_sv (switch_rules.py startline: the fetch=2 start line; only when the start
served), fatal_sv (no fatal GPU error / stall / engine restart / non-finite line): a FAIL = FAIL (named). foreign_ / void_ /
swap_ (THE STANDING SWAP RULE, Karl 10-26 / 10-27, as 2A) / rc_ / timeout_ / mem_ (MemAvailable < 12 GB on 2 polls in a row):
the start is LEFT OUT -> its checks NOT DECIDED (named). THE KERNEL-ERROR STOP as 2A: every gate inside the stop's window or of
the step it names is "seen at the stop" (NOT DECIDED, stopped first), never a FAIL reason.

THE DECISION (verdict.txt: five lines; decision.txt / .json; result-line.txt). Line 1, in this order:
  IDENTITY FAIL (named)          a REQUIRED check failed, or a start gate failed
  IDENTITY NOT DECIDED (named)   a REQUIRED check not run / not decided / left out, or a stop (kernel error, the priority rule)
  IDENTITY PASS                  every REQUIRED check passed
  Line 2 CARRY-OVER: exact7 vs 2A's v0.2.16 reference and the long40 bytes vs 2A's p216 (both INFO: "AS MEASURED" when 7/7 and
  0 of 40, else the differences named); line 3 LONG40 kl2 / kl3; line 4 V2 bits on both cards; line 5 NOTHING SWITCHES (2D
  next, on the rebased engine). All are proposals to Karl.

Subcommands (the driver calls them; Python: .venv/bin/python -I -B, nice 19):
  pins CONFIG / armenv EXE CONFIG --sha S [--dump F] [--mock-env F] / startlines STARTLOG [SERVERLOG...] --env F
  v2log LOG --rc N --card C [--other LOG] / bytes DIR REFDIR / e7outs PROF LABEL / e7ref PROF LABEL REPEAT OUT --sha S
  window MINUTES / rules OUT / decide OUTDIR / selftest SCRATCH       (every gate subcommand also takes --gate --gates)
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
GD = WS / "work/r26/gate-0217id"
RU = WS / "work/r23/port0211_rules.py"
SWR = WS / "work/r23/switch-gap/switch_rules.py"
MK = GD / "make_configs0217id.py"
SVC = GD / "sv_client.py"
WORKWIN = WS / "work/r24/schedule/workwin.py"
SRC_S2 = WS / "results/r25/port0216/r25-port0216-s2.json"
S2 = WS / "results/r26/port0217/r26-port0217-s2.json"
O2A = WS / "results/r25/gate-0216s2a"
S2A_E7REF = O2A / "e7ref.json"
P216 = O2A / "pfy/p216"
S16E = WS / "results/r25/klstock-1119/pfy/s16e"
PROF = WS / "bringup/out/logs/prof"
B_SHA = "153ce47d3ef0"
E7_ITEMS = ("x-math", "s-math", "x-code", "s-code", "x-p2000", "x-32k", "x-112k")
E7_PROMPT_ITEMS = ("x-p2000", "x-32k", "x-112k")
OUTPUT_RE = re.compile(r"^output\s*:", re.M)
GUARDS_RE = re.compile(r"strata patch guards: 7 checked, 0 off")
NEW_PINS = {"STRATA_KV_HOST_DMA": "0", "STRATA_MTP_BATCH_F16": "0", "STRATA_WINDOW_WARM": "0",
            "STRATA_TOOL_MARKUP_RETRY": "0", "STRATA_OOMD_PACER": "0"}   # (stage 1's, unchanged)
S2_PINS = {"STRATA_PREFILL_V2": "1", "STRATA_GR_FORK": "0"}           # (stage 2: v2 on, the fork off)
V0217_ENV = {"STRATA_L2_PF": "0", "STRATA_Q80_ROWS1": "0", "STRATA_EXP_MODE": "0", "STRATA_POOL_DEP": "0",
             "STRATA_PREFILL_CPU_SHARE_AUTO": "0", "STRATA_SPLIT_CPU_SHARE": "0", "STRATA_NO_KQ512": "1"}   # (v0.2.17's, off)
ARG_PINS = {"--conversation-spill-mib": "0", "--short-read": "64"}
KEYS = {"drafting": "mtp", "user_args": ["--kv-resident", "32768"], "tool_markup_retry": False,
        "undeclared_tool_calls": "call"}
FETCH_KEYS = ("STRATA_ADAPT_FETCH", "STRATA_ADAPT_FETCH_VERIFY", "STRATA_ADAPT_CHECKRES", "STRATA_ADAPT_FETCH_MIN",
              "STRATA_ADAPT_FETCH_MARGIN")
INSTR = ("STRATA_DEBUG", "STRATA_DECODE_TIMING", "STRATA_SPEC_DEPTH")
ARMENV_KEYS = FETCH_KEYS + INSTR + tuple(S2_PINS) + tuple(V0217_ENV)   # as configured in the engine and its server
UT_REQ = ("patch_guard_test",)
CARDS = ("5080", "4060ti")
UT_V2 = tuple(f"ut_v2_{c}" for c in CARDS)
V2_LINE = "prompt experts: v2 kernels"
REQUIRED = (["build_p2", "build_st", "build8", "buildopts", "testbins", "cfg", "pins", "pins_h"]
            + [f"ut_{x}" for x in UT_REQ] + list(UT_V2)
            + ["e7_release", "guards", "e7_repeat", "env_pfy", "kl2_p217", "kl3_p217", "startlines_P2"])
START_FAIL = ("env_", "fenv_", "line_", "fatal_")
START_VOID = ("foreign_", "void_", "swap_", "rc_", "timeout_", "mem_")
NO_ENGINE_RE = re.compile(r"no engine \S+ started in job")
STOP_KEYS = ("kstop", "kfail")
INFO_KEYS = ["kstop", "gapend", "e7_vs_2a", "v2line_e7", "logits_vs_p216", "e7ref", "window", "priority_override", "lock_sweep",
             "s2aref", "sv_answer"]
INFO_NOTES = {"e7_vs_2a": " [INFO: the carry-over question - 2A's reference ran the same config on v0.2.16]",
              "logits_vs_p216": " [INFO: the carry-over question - 2A's p216, v0.2.16, byte-identical to stock S16E]"}
NEXT_LINE = ("NOTHING SWITCHES: 2D (the pinned defaults, one at a time: KV host DMA, KV prefetch, then v0.2.17's) runs on the "
             "rebased engine next, with its own review and .ready; the daily stays P028x")
GATE_TAG_RE = re.compile(r" \[g17id \d\d-\d\d \d\d:\d\d(?::\d\d)?\]$")
RULE_FILES = [GD / "gap-gate0217id.sh", GD / "gate0217id_rules.py", MK, SVC, GD / "gate-start.sh", SWR, RU,
              WS / "work/r22/g17_rules.py", WS / "work/r23/afetch-gap/afetch_rules.py", WS / "work/r23/basalt_rules.py",
              WS / "work/r23/basalt_fix_rules.py", WS / "work/r23/sampled-qwen/sq.py", WS / "bringup/lib/exact7.sh",
              WS / "bringup/lib/run.sh", WS / "bringup/lib/with_server.sh", WS / "bringup/lib/srv.sh",
              WS / "bringup/lib/guard.py", WS / "bringup/lib/kcheck.sh", WS / "bringup/lib/p0_table.py",
              WS / "work/r22/pf_yardstick.py", WS / "work/r22/kernel_rule2.py", WS / "work/r22/kernel_rule3.py",
              WS / "work/r22/port_gap4.sh", WORKWIN, WS / "results/r26/port/build-r26p0217.sh",
              WS / "results/r26/port/build-v0217stock.sh", WS / "configs/P028x.json", SRC_S2, S2, S2A_E7REF]
KARL_NIGHT_1119 = "ok: work window (Karl 11-19 22:30: open night"
_M = {}


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def ru():
    """port0211_rules.py (it imports g17_rules.py): e7cmp / envcheck / BASE_PRESENT / BASE_ABSENT"""
    if "ru" not in _M:
        _M["ru"] = load("port0211_rules_g17id", RU)
    return _M["ru"]


def swr():
    if "swr" not in _M:
        _M["swr"] = load("switch_rules_g17id", SWR)
    return _M["swr"]


def mk():
    if "mk" not in _M:
        _M["mk"] = load("make_configs0217id_g17id", MK)
    return _M["mk"]


def pins3():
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


# ------------------------------------------------------------------------------------------------ before the gap
def pin_problems(c):
    """([key problems], [pin problems]) of a config against KEYS and PINS3"""
    e = c.get("env", {})
    kb = [f"{k}={c.get(k)!r} (want {v!r})" for k, v in KEYS.items() if c.get(k) != v]   # (the keys first: the line is cut)
    pb = [f"{k}={e.get(k, 'unset')} (want {v})" for k, v in pins3().items() if e.get(k) != v]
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
    """procs: [(pid, env, sha12, parent_argv, parent_env)] - 2A's armenv with the v0.2.17 pins added to the keys"""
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
    if getattr(a, "dump", None):   # (the engine's environment as it serves - the start-line check reads the fork from it)
        keep = lambda e: {k: v for k, v in e.items() if k.startswith("STRATA_") or k == "CUDA_VISIBLE_DEVICES"}   # noqa: E731
        Path(a.dump).write_text(json.dumps({"config": cfg_path, "exe": exe, "procs": [
            {"pid": p, "sha12": s, "engine": keep(e), "server": keep(pe)} for p, e, s, _pa, pe in procs]}, indent=1) + "\n")
    bad = armenv_problems(procs, cfg_path, cfg, a.sha)
    line = (f"ARM ENV OK: 1 engine, binary {a.sha}, the fetch / instrumentation / fork / v2 / v0.2.17-pin keys as configured in "
            f"the engine and its server (STRATA_GR_FORK={cfg.get('env', {}).get('STRATA_GR_FORK', 'unset')}, STRATA_PREFILL_V2="
            f"{cfg.get('env', {}).get('STRATA_PREFILL_V2', 'unset')}), the parent server.py names the config" if not bad else
            "ARM ENV FAILED - this start is not the arm: " + "; ".join(bad))
    print(line)
    gate(a, "PASS" if not bad else "FAIL", line[:300])
    return 0 if not bad else 1


# ------------------------------------------------------------------------------------------------ in the gap (2A's, unchanged)
V2_PART_RE = re.compile(r"^(?P<pair>.+?) - v2 part: (?P<rest>.*)$", re.M)
V2_MODE3_RE = re.compile(r"^\s*mode 3 \(v2 down alone, the same H\): (?P<rest>.*)$", re.M)


def v2log_state(text, rc):
    """(PASS / SKIP / FAIL, line) of one prefill_fused_iq_test --v2 --no-timing run (part 3 read back)"""
    parts = [(m.group("pair"), m.group("rest")) for m in V2_PART_RE.finditer(text)]
    skipped = [p for p, r in parts if "do not run on this device" in r]
    run = [(p, r) for p, r in parts if "do not run on this device" not in r]
    bits = lambda r: ("H codes moved 0 of" in r and "scales max rel 0.00e+00" in r   # noqa: E731
                      and "down v2 vs current rel RMS 0.000e+00 worst row 0.000e+00" in r)
    m3 = [m.group("rest") for m in V2_MODE3_RE.finditer(text)]
    notbit = [p for p, r in run if not bits(r)] + [f"mode 3 ({r[:60]})" for r in m3 if "0.000e+00 worst row 0.000e+00" not in r]
    passed = "prefill fused MoE (native formats) parity passed" in text
    head = f"rc {rc}; {len(run)} v2 pair(s), {len(m3)} mode-3 line(s)"
    if rc == 77:
        return "SKIP", f"{head}: skipped (exit 77: v2 does not run on this card) - {text.strip().splitlines()[-1][:120] if text.strip() else ''}"
    if rc != 0:
        return "FAIL", f"{head}: the test failed - {(text.strip().splitlines() or [''])[-1][:160]}"
    why = []
    if not run:
        why.append("no 'v2 part:' line")
    if skipped:
        why.append(f"v2 part skipped for {', '.join(skipped)[:80]}")
    if not m3:
        why.append("no 'mode 3' line (the IQ3_XXS / IQ4_NL pair)")
    if notbit:
        why.append(f"NOT bit for bit: {', '.join(notbit)[:160]}")
    if not passed:
        why.append("no 'parity passed' line")
    if why:
        return "FAIL", f"{head}: " + "; ".join(why)
    return "PASS", f"{head}: H and the down rows bit for bit in every pair (H codes moved 0, scales 0, down rel RMS 0), modes 2 / 3 too; parity passed"


def v2_pairs(text):
    return [m.group("pair") for m in V2_PART_RE.finditer(text) if "do not run on this device" not in m.group("rest")]


def cmd_v2log(a):
    t = Path(a.log).read_text(errors="replace") if Path(a.log).exists() else ""
    v, line = v2log_state(t, a.rc)
    if v == "PASS" and getattr(a, "other", None):   # (2A review LOW 2) the same v2 pairs as the other card's run
        o = Path(a.other).read_text(errors="replace") if Path(a.other).exists() else ""
        po, pm = v2_pairs(o), v2_pairs(t)
        if po and sorted(po) != sorted(pm):
            v, line = "FAIL", f"{line}; the v2 pair list differs from the other card's ({len(pm)} here, {len(po)} there: " \
                              f"{', '.join(sorted(set(po) ^ set(pm)))[:120]})"
        elif not po:
            line += "; (the other card ran no v2 pair: lists not compared)"
    line = f"{a.card}: {line}"
    print(f"{line} -> {v}")
    gate(a, v, line[:400])
    return 0


def e7_outs(prof, label):
    miss = []
    for it in E7_ITEMS:
        try:
            ok = bool(OUTPUT_RE.search((Path(prof) / f"{label}-{it}.out").read_text(errors="replace")))
        except OSError:
            ok = False
        if not ok:
            miss.append(it)
    return miss


def cmd_e7outs(a):
    miss = e7_outs(a.prof, a.label)
    line = (f"exact7 {a.label}: every item wrote its output" if not miss else
            f"exact7 {a.label}: item {', '.join(miss)} wrote no output (no 'output :' line) - the run is left out, its pairs "
            "not judged")
    print(line)
    if miss:
        gate(a, "FAIL", line[:300])
    return 1 if miss else 0


def e7_hash(prof, label, item):
    t = (Path(prof) / f"{label}-{item}.out").read_text(errors="replace")
    m = re.search(r"^output\s*:\s*(.*)$", t, re.M)
    return hashlib.sha256((m.group(1) if m else "").encode()).hexdigest()[:16]


def cmd_e7ref(a):
    """THE REBASED PORT'S EXACT7 REFERENCE (written only after e7_repeat PASSED): both labels, each item's output hash (equal in
    the two runs), the slot counts (exact7.sh's .err lines), the engine sha and the config's sha"""
    items, slots = {}, set()
    for it in E7_ITEMS:
        h1, h2 = e7_hash(a.prof, a.label, it), e7_hash(a.prof, a.repeat, it)
        if h1 != h2:
            print(f"e7ref: {it} differs between {a.label} and {a.repeat} - no reference written")
            return 1
        items[it] = h1
        e = (Path(a.prof) / f"{a.label}-{it}.err")
        t = e.read_text(errors="replace") if e.exists() else ""
        s, c = re.findall(r"expert cache (\d+) slots", t), re.findall(r"CUDA1: (\d+) additional experts", t)
        slots.add((int(s[-1]) if s else 0, int(c[-1]) if c else 0))
    ref = {"what": "the v0.2.17 rebase's exact7 reference (identity gate, P2H = P2's CLI form: v2 on, the fork off, pin 2500)",
           "label": a.label, "repeat": a.repeat, "engine_sha": a.sha, "config_sha": sha(a.config, 16) if a.config else None,
           "items": items, "slots": sorted(slots), "use": f"exact7.sh REF={a.label}"}
    Path(a.out).write_text(json.dumps(ref, indent=1) + "\n")
    line = f"the rebased port's exact7 reference: {a.label} (= {a.repeat}, 7/7), slots {sorted(slots)} -> {a.out}"
    print(line)
    gate(a, "INFO", line[:300])
    return 0


def bytes_cmp(d, ref):
    """(differ, total, [names]) over D's first.* files against REF's of the same name (a missing one counts as differing)"""
    names = sorted(p.name for p in Path(d).glob("first.*"))
    bad = [n for n in names if not (Path(ref) / n).exists() or (Path(d) / n).read_bytes() != (Path(ref) / n).read_bytes()]
    return len(bad), len(names), bad


def cmd_bytes(a):
    nd, nf, bad = bytes_cmp(a.dir, a.ref)
    line = (f"{nd} of {nf} first-token logit files differ from {Path(a.ref).name} ({a.ref})"
            + (f": {' '.join(bad)[:300]}" if bad else (" - byte-identical" if nf else " - no logit files")))
    print(line)
    gate(a, "INFO", line[:500])
    return 0


# ------------------------------------------------------------------------------------------------ the window (2B's, verbatim)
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
    karl_window = wr == 0 and wout[0].startswith(KARL_NIGHT_1119)   # (Karl 11-19 22:30) ONLY that night's window (re-review SHOULD)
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
    if os.environ.get("G17ID_NOW"):          # (tests and the mock only)
        now = dt.datetime.strptime(os.environ["G17ID_NOW"], "%Y-%m-%d %H:%M")
    ok, line = window_ok(a.minutes, now)
    print(line)
    gate(a, "INFO", line[:300])
    return 0 if ok else 2


# ------------------------------------------------------------------------------------------------ after the gap
def startlines_state(texts, env_dump):
    """(ok, line): all five wanted lines (v2's among them), none of the unwanted, the fork off in the engine's environment"""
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
            if e.get("STRATA_GR_FORK") != "0":
                fork.append(f"{where} STRATA_GR_FORK={e.get('STRATA_GR_FORK', 'unset')} (want 0: the fork OFF)")
            if e.get("STRATA_PREFILL_V2") != "1":
                fork.append(f"{where} STRATA_PREFILL_V2={e.get('STRATA_PREFILL_V2', 'unset')} (want 1)")
    line = (f"{len(want) - len(miss)}/{len(want)} wanted lines (the v2 kernels' line required)"
            + (f" (missing: {'; '.join(miss)})" if miss else "")
            + (f"; UNWANTED: {'; '.join(found)}" if found else "; none of the unwanted lines")
            + ("; the fork OFF and v2 on in the engine's environment as it served (STRATA_GR_FORK=0, STRATA_PREFILL_V2=1, "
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
    """the step a gate belongs to: fatal_sv -> sv, env_p217a_e7 -> e7p217a, ut_patch_guard_test / ut_v2_5080 -> ut"""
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


def carry_over(g):
    """(as_measured, line) of the INFO carry-over pair: exact7 vs 2A's v0.2.16 reference, long40 bytes vs 2A's p216"""
    e7s, e7d = g.get("e7_vs_2a", ("", "not run"))   # (e7gate --info: INFO "exact7 LABEL: N/7, slots MATCHED|DIFFER")
    lb = g.get("logits_vs_p216", ("", "not compared"))[1]
    m7 = re.search(r"(\d+|\?)/7, slots (\S+)", e7d)
    mb = re.match(r"(\d+) of (\d+) first-token logit files differ", lb)
    e7ok = m7 is not None and m7.group(1) == "7" and m7.group(2) == "MATCHED"
    bok = mb is not None and mb.group(1) == "0" and mb.group(2) == "40"
    e7t = (f"exact7 vs 2A's v0.2.16 reference {m7.group(1)}/7" + ("" if m7.group(2) == "MATCHED" else
           f" at slots {m7.group(2)} (not comparable: exact7 compares builds only at MATCHED slots)") if m7
           else f"exact7 vs 2A's reference: {e7s or 'not run'}")
    bt = (f"long40 {mb.group(1)} of {mb.group(2)} logit files differ from 2A's p216" if mb else "long40 not compared with 2A's p216") \
        + (f" ({lb[:200]})" if mb and not bok else "")
    as_m = e7ok and bok
    # (review SHOULD 11-20) three states: a real difference measured, or the comparison could not be made
    e7_diff = m7 is not None and m7.group(2) == "MATCHED" and m7.group(1) != "7"
    b_diff = mb is not None and not bok
    e7_undec = m7 is None or m7.group(2) != "MATCHED"
    b_undec = mb is None
    if as_m:
        head = "CARRY-OVER AS MEASURED: "
    elif e7_diff or b_diff:
        head = "CARRY-OVER NOT BYTE FOR BYTE: "
    else:
        head = "CARRY-OVER NOT DECIDED (a comparison could not be made): "
    return as_m, head + f"{e7t}; {bt}"


def decide(o):
    """-> (checks, names, lines, result line, json, verdict)"""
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
    checks = "FAIL" if reasons else "INCOMPLETE" if (missing or stopped) else "PASS"
    names = ([k for k, _ in reasons] if checks == "FAIL" else
             (["stopped"] if stopped else []) + [m.split(" (")[0] for m in missing] if checks == "INCOMPLETE" else [])
    also = " - and the gap was STOPPED (see the STOPPED line)" if stopped and checks == "FAIL" else ""
    if checks == "FAIL" and missing:
        also += f"; also not decided: {', '.join(dict.fromkeys(m_.split(' (')[0] for m_ in missing))}"
    nm = f" ({', '.join(dict.fromkeys(names))})" if names else ""
    stage = (f"IDENTITY FAIL{nm}{also}" if checks == "FAIL" else f"IDENTITY NOT DECIDED{nm}" if checks == "INCOMPLETE"
             else "IDENTITY PASS")
    as_m, coline = carry_over(g)
    kl = f"kl2 {s('kl2_p217')}, kl3 {s('kl3_p217')}"
    v2s = ", ".join(f"{c} {s(f'ut_v2_{c}')}" for c in CARDS)
    head = [f"v0.2.17 REBASE IDENTITY GATE (work/r26/gate-0217id/gap-gate0217id.sh; rules gate0217id_rules.py, frozen {rsha}): "
            "P2 (r26-port0217-s2.json on engine-r26p0217s2: v0.2.17 + the same 39 commits, every v0.2.17 default pinned off) - "
            "the cheap identity checks; measurements only, nothing switches",
            f"VERDICT: {stage}",
            f"EXACT7 (pin 2500): P2OFF = stock v0.2.17 {s('e7_release')}; P2 repeats itself {s('e7_repeat')}"
            + ("; the repeat is THE REBASED PORT'S EXACT7 REFERENCE (e7ref.json)" if s("e7_repeat") == "PASS" and "e7ref" in g else "")
            + f"; the patch guards {s('guards')} (7 checked, 0 off)",
            coline,
            f"LONG40 KL (P2H, gap 8's references): {kl}",
            f"V2 BITS (prefill_fused_iq_test --v2 --no-timing, part 3, each card alone): {v2s}; patch_guard_test {s('ut_patch_guard_test')}",
            f"START LINES (P2's served start sv): {s('startlines_P2')} - {g.get('startlines_P2', ('', 'not checked'))[1][:300]}"]
    head += [f"STOPPED: {x}; the daily was brought back (see result.txt)" for x in stopped]
    body = [f"IDENTITY CHECKS: {checks}"]
    body += [f"  - {r}" for _, r in reasons] + [f"  - not run / not decided / left out: {m_}" for m_ in missing]
    for k in INFO_KEYS:
        if k in g:
            body.append((f"  (info) {k}: {g[k][0]} {g[k][1]}"[:560] + INFO_NOTES.get(k, ""))[:700])
    for k in sorted(g):
        if k.startswith(("pcie_", "skip_", "info_swap_")):
            body.append(f"  (info) {k}: {g[k][1][:160]}")
    body += [f"FLAG {f}" for f in flags]
    body.append("WHAT CARRIES OVER: with IDENTITY PASS, 2A's correctness results carry over as THE PORT = STOCK v0.2.17 + OUR "
                "SWITCHES (e7_release) and the KL gates passed again on the rebased P2; byte for byte as measured on v0.2.16 only "
                "when the CARRY-OVER line says AS MEASURED (else v0.2.17's own changes moved the bytes - stock and port alike). "
                "Speed (2B) and the serve gates (2C) are not identity results: they are re-measured where the switch needs them.")
    body.append("NOT COVERED here: the sampled-distribution test, the fixtures, the CPU ctest (at the desk: REBASE-0217.md), "
                "decode and prompt speed, the serve suite, pictures, the q4 shapes, the pinned defaults (2D).")
    nxt = ("a proposal: 2D (the pinned defaults) may run on engine-r26p0217s2 on Karl's OK" if stage == "IDENTITY PASS"
           else "Karl decides (see the lines above)")
    body.append(f"NEXT: {nxt}. Nothing switches (8080 stays the daily); every line here is a proposal to Karl.")
    rl = (f"{stage} | {coline.split(':')[0]} | EXACT7 release "
          f"{s('e7_release')}, repeat {s('e7_repeat')}, vs 2A {s('e7_vs_2a')} | LONG40 {kl} | V2 {v2s} | START LINES "
          f"{s('startlines_P2')}")
    res = {"rules_sha": rsha, "identity": stage, "checks": checks, "names": names, "reasons": [r for _, r in reasons],
           "missing": missing, "stopped": stopped, "seen_at_the_stop": seen_stop,
           "carry_over": {"as_measured": as_m, "line": coline, "e7_vs_2a": g.get("e7_vs_2a"), "logits_vs_p216": g.get("logits_vs_p216")},
           "v2_bits": {c: s(f"ut_v2_{c}") for c in CARDS},
           "exact7": {k: s(k) for k in ("e7_release", "e7_repeat", "guards", "e7_vs_2a")},
           "long40": {"kl2": s("kl2_p217"), "kl3": s("kl3_p217")}, "startlines": s("startlines_P2"),
           "flags": flags, "result_line": rl}
    verdict = [stage, coline, f"LONG40 {kl}", f"V2 {v2s}", NEXT_LINE]
    return checks, names, head + body, rl, res, verdict


def cmd_decide(a):
    o = Path(a.outdir)
    checks, names, lines, rl, res, verdict = decide(o)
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
    # 1. the pins (34 env + 2 argument pins, 4 keys, derived from the lists): the real r26 P2 PASS; 2A's P2 FAIL (the 8 new
    # pins named); a copy without --short-read FAIL
    npin, nkey = len(pins3()) + len(ARG_PINS), len(KEYS)
    quiet(cmd_pins, argparse.Namespace(config=str(S2), gate="p", gates=str(gf)))
    check(f"pins: the real r26-port0217-s2.json -> PASS (all {npin} pins - 2A's 27 + v0.2.17's 8 - and all {nkey} keys)",
          npin == 35 and nkey == 4 and last().startswith(f"p PASS r26-port0217-s2.json: all {npin} pins and all {nkey} keys"), last())
    quiet(cmd_pins, argparse.Namespace(config=str(SRC_S2), gate="p", gates=str(gf)))
    check("pins: 2A's P2 (r25-port0216-s2.json) -> FAIL '8 of 35 pins' - the seven v0.2.17 env pins and --short-read named",
          last().startswith("p FAIL r25-port0216-s2.json: 8 of 35 pins and 0 of 4 keys missing or wrong")
          and all(f"{k}=unset" in last() for k in V0217_ENV) and "--short-read unset (want 64)" in last(), last())
    c = json.loads(S2.read_text())
    c["args"] = mk().drop_args(c["args"], ("--short-read",))
    (root / "noshort.json").write_text(json.dumps(c))
    quiet(cmd_pins, argparse.Namespace(config=str(root / "noshort.json"), gate="p", gates=str(gf)))
    check("pins: P2 without --short-read -> FAIL naming it", last().startswith("p FAIL") and "--short-read unset" in last(), last())
    # 2. the configs: make / check on the real files (--no-sha); P2 = its recipe; tampered copies
    cfgd = root / "configs"
    quiet(mk().cmd_make, argparse.Namespace(outdir=str(cfgd), log_dir=str(root / "logs"), src_s2=None, src_p2=None, no_sha=True,
                                            gate="c", gates=str(gf)))
    check("make_configs: make + check on the real 2A P2 / r26 P2 files -> PASS (P2H, P2OFF, ST, SV)",
          last().startswith("c PASS CONFIG CHECK OK") and all((cfgd / f"{x}.json").exists() for x in ("P2H", "P2OFF", "ST", "SV")), last())
    ph, off, st, sv = (json.loads((cfgd / f"{x}.json").read_text()) for x in ("P2H", "P2OFF", "ST", "SV"))
    check("P2H: engine-r26p0217s2, v2 on, the fork 0, no fetch, 131072, the v0.2.17 pins and --short-read 64; P2OFF: none of the "
          "five, no chat-cache flag, v2 kept; ST = P2OFF on engine-v0217stock; SV: fetch 2 at 262144",
          ph["exe"].endswith("engine-r26p0217s2/strata") and ph["env"].get("STRATA_PREFILL_V2") == "1"
          and ph["env"].get("STRATA_GR_FORK") == "0" and "STRATA_ADAPT_FETCH" not in ph["env"]
          and mk().arg_values(ph["args"], "--max-context") == ["131072"] and mk().arg_values(ph["args"], "--short-read") == ["64"]
          and all(ph["env"].get(k) == v for k, v in V0217_ENV.items()) and "--chat-cache" in ph["args"]
          and not any(k in off["env"] for k in mk().OURS) and "--chat-cache" not in off["args"]
          and off["env"].get("STRATA_PREFILL_V2") == "1" and st["exe"].endswith("engine-v0217stock/strata")
          and st["server"].endswith("strata-v0217stock/terminal/serve/server.py") and st["env"] == off["env"] and st["args"] == off["args"]
          and sv["env"].get("STRATA_ADAPT_FETCH") == "2" and mk().arg_values(sv["args"], "--max-context") == ["262144"],
          (ph["exe"], st["exe"], sv["env"].get("STRATA_ADAPT_FETCH")))
    keep = (cfgd / "P2OFF.json").read_text()
    c = json.loads(keep)
    c["env"]["STRATA_GR_FORK"] = "1"
    (cfgd / "P2OFF.json").write_text(json.dumps(c))
    quiet(mk().cmd_check, argparse.Namespace(outdir=str(cfgd), no_sha=True, gate="c", gates=str(gf)))
    check("make_configs: a P2OFF with the fork set -> CONFIG CHECK FAILED", last().startswith("c FAIL CONFIG CHECK FAILED"), last())
    (cfgd / "P2OFF.json").write_text(keep)
    c = json.loads(S2.read_text())
    c["env"]["STRATA_POOL_DEP"] = "1"
    (root / "s2bad.json").write_text(json.dumps(c, indent=2) + "\n")
    bad = mk().s2_problems(root / "s2bad.json")
    check("make_configs: an r26 P2 with STRATA_POOL_DEP=1 -> not its recipe, STRATA_POOL_DEP named", any("not its recipe" in b for b in bad)
          and any("STRATA_POOL_DEP=1 (want 0)" in b for b in bad), bad)
    c = json.loads(S2.read_text())
    c["env"]["STRATA_HC_UPMIX"] = "0"
    (root / "s2bad2.json").write_text(json.dumps(c, indent=2) + "\n")
    bad = mk().s2_problems(root / "s2bad2.json")
    check("make_configs: an r26 P2 that also changes a 2A env key (HC_UPMIX) -> named as beyond the v0.2.17 pins",
          any("beyond" in b and "STRATA_HC_UPMIX" in b for b in bad), bad)
    check("make_configs: the real r26 P2 has no problem", mk().s2_problems(S2) == [], mk().s2_problems(S2))
    # 3. v2log on 2A's stored v2 outputs (both cards PASS on 11-19); rc 77; a moved H code
    l5, l4 = O2A / "ut/direct-v2_5080.log", O2A / "ut/direct-v2_4060ti.log"
    if l5.exists() and l4.exists():
        quiet(cmd_v2log, argparse.Namespace(log=str(l5), rc=0, card="5080", other=None, gate="v", gates=str(gf)))
        r5 = last()
        quiet(cmd_v2log, argparse.Namespace(log=str(l4), rc=0, card="4060ti", other=str(l5), gate="v", gates=str(gf)))
        r4 = last()
        check("v2log: 2A's stored 5080 / 4060 Ti runs -> PASS each (7 pairs, mode 3, the same pairs)", r5.startswith("v PASS 5080: rc 0; 7 v2 pair(s)")
              and r4.startswith("v PASS 4060ti: rc 0; 7 v2 pair(s)"), (r5, r4))
        t = l5.read_text(errors="replace").replace("H codes moved 0 of", "H codes moved 3 of", 1)
        (root / "v2bad.log").write_text(t)
        quiet(cmd_v2log, argparse.Namespace(log=str(root / "v2bad.log"), rc=0, card="5080", other=None, gate="v", gates=str(gf)))
        check("v2log: one pair with 3 H codes moved -> FAIL (NOT bit for bit)", last().startswith("v FAIL") and "NOT bit for bit" in last(), last())
        quiet(cmd_v2log, argparse.Namespace(log=str(l5), rc=77, card="5080", other=None, gate="v", gates=str(gf)))
        check("v2log: exit 77 -> SKIP", last().startswith("v SKIP"), last())
    else:
        check("v2log: 2A's stored v2 outputs are there", False, (l5, l4))
    # 4. exact7: 2A's stored pair - every item has its output, and its e7ref items = 2A's e7ref.json
    ref = json.loads(S2A_E7REF.read_text())
    check("exact7: 2A's reference g2a11191353-p216a and its repeat have all 7 outputs stored",
          not e7_outs(PROF, ref["label"]) and not e7_outs(PROF, ref["repeat"]), (e7_outs(PROF, ref["label"]), e7_outs(PROF, ref["repeat"])))
    rc = quiet(cmd_e7ref, argparse.Namespace(prof=str(PROF), label=ref["label"], repeat=ref["repeat"], out=str(root / "e7ref.json"),
                                             sha="f2a94d8c83a9", config=None, gate="r", gates=str(gf)))
    mine = json.loads((root / "e7ref.json").read_text()) if rc == 0 else {}
    check("e7ref: rebuilt from 2A's stored pair -> the same 7 item hashes and slots as 2A's e7ref.json",
          rc == 0 and mine.get("items") == ref["items"] and mine.get("slots") == ref["slots"], (mine.get("items"), ref["items"]))
    check("e7outs: a label with no stored outputs -> all 7 items missing", len(e7_outs(PROF, "g17id-selftest-none")) == 7)
    # 5. bytes: 2A's p216 = stock S16E (0 of 40, as 2A found); against itself 0; a changed copy names the file
    nd, nf, _b = bytes_cmp(P216, S16E)
    check("bytes: 2A's p216 vs stock S16E -> 0 of 40 differ (2A's own finding)", (nd, nf) == (0, 40), (nd, nf))
    cp = root / "p216c"
    shutil.copytree(P216, cp)
    b = bytearray((cp / "first.7").read_bytes())
    b[-1] ^= 1
    (cp / "first.7").write_bytes(bytes(b))
    quiet(cmd_bytes, argparse.Namespace(dir=str(cp), ref=str(P216), gate="b", gates=str(gf)))
    check("bytes: one flipped byte -> '1 of 40 ... first.7' (INFO)", last().startswith("b INFO 1 of 40 first-token logit files differ")
          and "first.7" in last(), last())
    # 6. the start lines on 2A's stored served start sqX (PASS 11-19); the v2 line removed; the fork on in the dump
    elg, edp = O2A / "englog/sqX.englog", O2A / "englog/sqX.env.json"
    ok_, line_ = startlines_state([elg.read_text(errors="replace")], edp)
    check("startlines: 2A's stored sqX start log + its env dump -> PASS (5/5, the fork off, v2 on)", ok_ and line_.startswith("5/5 wanted"), line_)
    ok_, line_ = startlines_state([elg.read_text(errors="replace").replace(V2_LINE, "prompt experts: vX kernels")], edp)
    check("startlines: without the v2 line -> FAIL naming it", not ok_ and "missing: prompt experts: v2 kernels" in line_, line_)
    d = json.loads(edp.read_text())
    d["procs"][0]["engine"]["STRATA_GR_FORK"] = "1"
    (root / "dump.json").write_text(json.dumps(d))
    ok_, line_ = startlines_state([elg.read_text(errors="replace")], root / "dump.json")
    check("startlines: the fork on in the engine's environment -> FAIL", not ok_ and "engine STRATA_GR_FORK=1" in line_, line_)
    # 7. armenv (mock procs): as configured -> PASS; a v0.2.17 pin missing in the engine -> FAIL; the fork on in the server -> FAIL
    svc = json.loads((cfgd / "SV.json").read_text())
    xp = cfgd / "SV.json"
    ok_proc = {"pid": 1, "env": dict(svc["env"]), "sha12": "abcdefabcdef", "parent_argv": ["python", svc["server"], "--config", str(xp)],
               "parent_env": dict(svc["env"])}
    me = root / "menv.json"
    me.write_text(json.dumps({"procs": [ok_proc]}))
    dump = root / "dump2.json"
    rc0 = quiet(cmd_armenv, argparse.Namespace(exe=svc["exe"], config=str(xp), sha="abcdefabcdef", mock_env=str(me), dump=str(dump),
                                               gate="a", gates=str(gf)))
    me.write_text(json.dumps({"procs": [dict(ok_proc, env={k: v for k, v in svc["env"].items() if k != "STRATA_POOL_DEP"})]}))
    rc1 = quiet(cmd_armenv, argparse.Namespace(exe=svc["exe"], config=str(xp), sha="abcdefabcdef", mock_env=str(me), dump=None,
                                               gate="a", gates=str(gf)))
    l1 = last()
    me.write_text(json.dumps({"procs": [dict(ok_proc, parent_env=dict(svc["env"], STRATA_GR_FORK="1"))]}))
    rc2 = quiet(cmd_armenv, argparse.Namespace(exe=svc["exe"], config=str(xp), sha="abcdefabcdef", mock_env=str(me), dump=None,
                                               gate="a", gates=str(gf)))
    check("armenv: SV as configured -> PASS (the dump holds the fork 0); STRATA_POOL_DEP missing in the engine -> FAIL; the fork on "
          "in the server -> FAIL", rc0 == 0 and json.loads(dump.read_text())["procs"][0]["engine"]["STRATA_GR_FORK"] == "0"
          and rc1 == 1 and "engine STRATA_POOL_DEP=unset (want 0)" in l1 and rc2 == 1, (rc0, rc1, rc2, l1))
    # 8. the window (2B's cases, verbatim), the frozen rules
    wst = root / "ww.json"
    wst.write_text("[]")
    cases = [("2026-11-20 09:00", 105, True), ("2026-11-20 16:20", 105, False), ("2026-11-21 10:00", 105, False),
             ("2026-11-20 06:30", 30, False), ("2026-11-20 16:15", 105, True), ("2026-11-20 16:25", 95, True)]
    res_w = [window_ok(m, dt.datetime.strptime(t_, "%Y-%m-%d %H:%M"), {"WORKWIN_NOW": t_, "WORKWIN_STATE": str(wst)})[0] for t_, m, _ in cases]
    check("window: Fri 09:00 +105 ok; Fri 16:20 +105 (ends 18:05) no; Sat no; 06:30 no; Fri 16:15 +105 ok; Fri 16:25 +95 ok",
          res_w == [x for _, _, x in cases], res_w)
    t0 = dt.datetime(2026, 11, 19, 22, 30).timestamp(); t1 = dt.datetime(2026, 11, 20, 7, 0).timestamp()
    wov = root / "ww-night.json"
    wov.write_text(json.dumps([{"day": "2026-11-19", "mode": "until", "start": t0, "end": t1,
                                "why": "Karl 11-19 22:30: open night - test"}]))
    cases2 = [("2026-11-19 22:40", 95, True), ("2026-11-20 06:00", 95, False), ("2026-11-19 22:20", 95, False)]
    res_n = [window_ok(m, dt.datetime.strptime(t_, "%Y-%m-%d %H:%M"), {"WORKWIN_NOW": t_, "WORKWIN_STATE": str(wov)}) for t_, m, _ in cases2]
    check("window (Karl's 11-19 override): Thu 22:40 +95 inside it -> ok, naming his window; Fri 06:00 +95 (past its end) no; "
          "Thu 22:20 +95 (before it began) no",
          [r[0] for r in res_n] == [x for _, _, x in cases2] and "inside a window Karl opened" in res_n[0][1], res_n)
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
    check("rules.txt: the docstring and the sha lines of the driver, the client, the configs and 2A's reference",
          "THE DECISION" in rt and "work/r26/gate-0217id/gap-gate0217id.sh " in rt and "work/r26/gate-0217id/sv_client.py " in rt
          and "results/r26/port0217/r26-port0217-s2.json " in rt and "results/r25/gate-0216s2a/e7ref.json " in rt, rt[-1500:])
    # 9. decide on synthetic gates
    allpass = {k: "PASS" for k in REQUIRED}
    allpass.update({"e7_vs_2a": ("INFO", "exact7 x: 7/7, slots MATCHED"),
                    "logits_vs_p216": ("INFO", "0 of 40 first-token logit files differ from p216 (/x) - byte-identical"),
                    "e7ref": ("INFO", "the rebased port's exact7 reference: x")})

    def mk_dir(name, gates, extra=()):
        d = root / "dec" / name
        d.mkdir(parents=True)
        lines = []
        for k, v in gates.items():
            st_, det = (v if isinstance(v, tuple) else (v, f"{k} synthetic"))
            if k in ("e7_release", "e7_repeat") and st_ in ("PASS", "FAIL") and det.endswith("synthetic"):
                det = f"exact7 {k}: {'7/7' if st_ == 'PASS' else '5/7'}, slots MATCHED"
            lines.append(f"{k} {st_} {det} [g17id 11-20 10:00]")
        (d / "gates.txt").write_text("\n".join(lines + list(extra)) + "\n")
        (d / "rules.txt").write_text(rules_text())
        return d

    def run(d):
        cmd_decide(argparse.Namespace(outdir=str(d), quiet=True))
        return ((d / "verdict.txt").read_text(), (d / "decision.txt").read_text(), json.loads((d / "decision.json").read_text()))
    v, t, j = run(mk_dir("all", allpass))
    check("decide: every REQUIRED gate PASS, 7/7 vs 2A and 0 of 40 vs p216 -> IDENTITY PASS | CARRY-OVER AS MEASURED | NEXT 2D",
          v.splitlines()[0] == "IDENTITY PASS" and v.splitlines()[1].startswith("CARRY-OVER AS MEASURED: exact7 vs 2A's v0.2.16 reference 7/7")
          and "long40 0 of 40 logit files differ from 2A's p216" in v and "2D (the pinned defaults) may run" in t
          and v.splitlines()[4] == NEXT_LINE, v + t[:1500])
    v, t, j = run(mk_dir("co", dict(allpass, e7_vs_2a=("INFO", "exact7 x: 4/7, slots MATCHED"),
                                    logits_vs_p216=("INFO", "40 of 40 first-token logit files differ from p216 (/x): first.0 first.1"))))
    check("decide: 4/7 vs 2A and 40 of 40 vs p216 (both INFO) -> still IDENTITY PASS; CARRY-OVER NOT BYTE FOR BYTE naming both",
          v.startswith("IDENTITY PASS\n") and "CARRY-OVER NOT BYTE FOR BYTE: exact7 vs 2A's v0.2.16 reference 4/7" in v
          and "long40 40 of 40 logit files differ from 2A's p216" in v and not j["reasons"], v)
    v, t, j = run(mk_dir("cond", dict(allpass, e7_vs_2a=("INFO", "exact7 x: 7/7, slots DIFFER"),
                                      logits_vs_p216=("INFO", "0 of 40 first-token logit files differ from p216 (/x)"))))
    check("decide (review SHOULD): exact7 vs 2A at slots DIFFER, long40 0 of 40 -> CARRY-OVER NOT DECIDED, never NOT BYTE FOR BYTE",
          "CARRY-OVER NOT DECIDED (a comparison could not be made)" in v and "NOT BYTE FOR BYTE" not in v, v)
    v, t, j = run(mk_dir("conn", dict(allpass, logits_vs_p216=("INFO", "not compared"))))
    check("decide (review SHOULD): long40 not compared -> CARRY-OVER NOT DECIDED", "CARRY-OVER NOT DECIDED" in v, v)
    v, t, j = run(mk_dir("rel", dict(allpass, e7_release="FAIL")))
    check("decide: e7_release 5/7 (MATCHED) -> IDENTITY FAIL (e7_release)", v.startswith("IDENTITY FAIL (e7_release)\n"), v)
    v, t, j = run(mk_dir("slots", allpass, extra=["e7_repeat FAIL exact7 x: 7/7, slots DIFFER [g17id 11-20 10:01]"]))
    check("decide: e7_repeat at unmatched slots -> NOT DECIDED, not FAIL", v.startswith("IDENTITY NOT DECIDED (e7_repeat)"), v)
    v, t, j = run(mk_dir("v2", dict(allpass, ut_v2_4060ti="FAIL", ut_v2_5080="SKIP")))
    check("decide: ut_v2_4060ti FAIL and ut_v2_5080 SKIP -> IDENTITY FAIL (ut_v2_4060ti); also not decided: ut_v2_5080",
          v.startswith("IDENTITY FAIL (ut_v2_4060ti); also not decided: ut_v2_5080\n"), v)
    g_ = dict(allpass)
    g_.pop("guards")
    v, t, j = run(mk_dir("noguards", g_))
    check("decide: guards not written -> IDENTITY NOT DECIDED (guards)", v.startswith("IDENTITY NOT DECIDED (guards)"), v)
    v, t, j = run(mk_dir("kl", dict(allpass, kl3_p217="FAIL")))
    check("decide: kl3 FAIL -> IDENTITY FAIL (kl3_p217)", v.startswith("IDENTITY FAIL (kl3_p217)") and "LONG40 kl2 PASS, kl3 FAIL" in v, v)
    v, t, j = run(mk_dir("env", dict(allpass, env_sv="FAIL")))
    check("decide: env_sv FAIL (a start gate) -> IDENTITY FAIL (env_sv)", v.startswith("IDENTITY FAIL (env_sv)"), v)
    v, t, j = run(mk_dir("void", dict(allpass, timeout_sv="FAIL", startlines_P2="NOT-DECIDED")))
    check("decide: timeout_sv FAIL (left out) and startlines NOT-DECIDED -> IDENTITY NOT DECIDED naming both, not FAIL",
          v.startswith("IDENTITY NOT DECIDED (") and "startlines_P2" in v and "timeout_sv" in v and not j["reasons"], v)
    v, t, j = run(mk_dir("startl", dict(allpass, startlines_P2="FAIL")))
    check("decide: startlines_P2 FAIL -> IDENTITY FAIL (startlines_P2)", v.startswith("IDENTITY FAIL (startlines_P2)"), v)
    g_ = dict(allpass)
    for k in ("e7_repeat", "env_pfy", "kl2_p217", "kl3_p217", "startlines_P2", "guards"):
        g_.pop(k)
    d = mk_dir("kstop", g_, extra=["kstop INFO a kernel error during e7p217a: programs killed [g17id 11-20 10:02]",
                                   "kfail FAIL after e7p217a [g17id 11-20 10:02]", "rc_e7p217a FAIL exact7 x: item x-32k wrote no output",
                                   "gapend INFO the gap's steps ended [g17id 11-20 10:03]"])
    v, t, j = run(d)
    check("decide: a kernel error during p217a -> NOT DECIDED (stopped ...), never FAIL; rc_e7p217a seen at the stop",
          v.startswith("IDENTITY NOT DECIDED (stopped") and not j["reasons"] and "STOPPED: a kernel error" in t, v + t[:600])
    d = mk_dir("rules", allpass)
    (d / "rules.txt").write_text("changed")
    v, t, j = run(d)
    check("decide: a rules.txt that differs from the rules now -> FLAG", "FLAG the rule text" in t, t)
    print(f"gate0217id selftest: {n[0]} checks, {len(fails)} failure(s)")
    return 1 if fails else 0


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    sp = ap.add_subparsers(dest="cmd", required=True)
    gs = []
    p = sp.add_parser("pins"); p.add_argument("config"); gs.append(p)
    p = sp.add_parser("armenv"); p.add_argument("exe"); p.add_argument("config"); p.add_argument("--sha", required=True)
    p.add_argument("--dump"); p.add_argument("--mock-env"); gs.append(p)
    p = sp.add_parser("startlines"); p.add_argument("startlog"); p.add_argument("serverlog", nargs="*"); p.add_argument("--env")
    gs.append(p)
    p = sp.add_parser("v2log"); p.add_argument("log"); p.add_argument("--rc", type=int, required=True); p.add_argument("--card", required=True)
    p.add_argument("--other"); gs.append(p)
    p = sp.add_parser("bytes"); p.add_argument("dir"); p.add_argument("ref"); gs.append(p)
    p = sp.add_parser("e7outs"); p.add_argument("prof"); p.add_argument("label"); gs.append(p)
    p = sp.add_parser("e7ref"); p.add_argument("prof"); p.add_argument("label"); p.add_argument("repeat"); p.add_argument("out")
    p.add_argument("--sha", required=True); p.add_argument("--config"); gs.append(p)
    p = sp.add_parser("window"); p.add_argument("minutes", type=int); gs.append(p)
    p = sp.add_parser("rules"); p.add_argument("out")
    p = sp.add_parser("decide"); p.add_argument("outdir"); p.add_argument("--quiet", action="store_true")
    p = sp.add_parser("selftest"); p.add_argument("scratch")
    for p in gs:
        p.add_argument("--gate")
        p.add_argument("--gates")
    a = ap.parse_args()
    if a.cmd == "selftest":
        return selftest(a.scratch)
    return {"pins": cmd_pins, "armenv": cmd_armenv, "startlines": cmd_startlines, "v2log": cmd_v2log, "bytes": cmd_bytes,
            "e7outs": cmd_e7outs, "e7ref": cmd_e7ref, "window": cmd_window, "rules": cmd_rules, "decide": cmd_decide}[a.cmd](a)


if __name__ == "__main__":
    sys.exit(main())
