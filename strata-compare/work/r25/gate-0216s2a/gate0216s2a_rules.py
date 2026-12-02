#!/usr/bin/env python3
"""gate0216s2a_rules.py - r25 (written 2026-11-19 at the desk by a helper, NOT RUN on gate data; only its selftest ran, on stored
and synthetic data): THE v0.2.16 PORT'S GATE 2A, CORRECTNESS ON THE GPU (results/r25/STAGE2-PLAN-1119.md, "2A"). The port's
stage-2 config P2 (results/r25/port0216/r25-port0216-s2.json: the stage-1 config on engine-r25p0216s2 = v0.2.16 + 39 commits,
STRATA_PREFILL_V2=1, STRATA_GR_FORK=0 - the fork is not lossless on v0.2.16, results/r25/KLSTOCK-RESULT-1119.md -,
"undeclared_tool_calls": "call", "tool_markup_retry": false, every v0.2.16 default still pinned off). The driver:
work/r25/gate-0216s2a/gap-gate0216s2a.sh (started by gate-start.sh); the configs: make_configs0216s2a.py; the sampled test's
spec: spec-s2a.json. The model: the stage-1 gate (work/r25/gate-0216s1/: its machinery, its decision form; decode, cold
prompts, the read-back start and the serve suites removed - they are 2B / 2C) with the sampled part of the v0.2.13 switch gap
(work/r23/switch-gap/gap-switch0213.sh C3: R1 / X / R2, ids, one scorer, sq.py decide). Written down BEFORE any run; the
driver freezes this text (and the sha256 of every file the gap runs) into the gate's rules.txt before the gap opens; `decide`
flags a later change. NOTHING SWITCHES: 8080 stays the daily (P028x on the fetch build); every verdict is a PROPOSAL to Karl.

THE BUILDS: engine-r25p0216s2 (results/r25/port/build-r25p0216.sh engine with PORT_COMMITS=39 PORT_ENGINE=engine-r25p0216s2
PORT_LOGS=logs-s2: branch r25-port0216 = v0.2.16 64524fb9f + 39 commits, v0.2.16's default no-MMQ build,
-DSTRATA_OWN_CPU_QUANT=OFF), its tests tree strata-r25p0216/build-r25-tests (the same recipe's tests mode, unit
build-r25p0216s2t, 11-19), the release reference engine-v0216stock (stage 1's, built alike), the daily engine-r23afetch
(153ce47d3ef0, configs/P028x.json), the sampled test's scorer engine-r22p028x (f4c4f654fb24: configs/x28h.json's exe).

ARMS (make_configs0216s2a.py; written at run time into OUTDIR/configs): P2H = P2's CLI form (test form, no STRATA_ADAPT_FETCH,
--max-context 131072); P2OFF = P2H with our five switches unset (STRATA_SPEC_EXACT, STRATA_GR_FORK, STRATA_ROUTER_Q8K,
STRATA_COST_GATE, STRATA_DRAFT_CUM) and no --chat-cache flags, STRATA_PREFILL_V2=1 KEPT (make_configs0216s2a.py OFF_DROPS_V2);
ST = P2OFF on stock v0.2.16. The sampled arms (sq.py derive of spec-s2a.json): R1 = R2 = configs/P028x.json's test form (the
daily as served), X = P2's test form, each + STRATA_DEBUG=1.

PINS2 (`pins`, REQUIRED on P2 = r25-port0216-s2.json AND on P2H, before the gap; 27 pins and 4 keys, the counts always derived
from the lists): stage 1's 25 (the v0.2.13 port's 19 env pins, STRATA_KV_HOST_DMA / MTP_BATCH_F16 / WINDOW_WARM /
TOOL_MARKUP_RETRY / OOMD_PACER = 0, the engine argument --conversation-spill-mib 0) + the stage-2 settings STRATA_PREFILL_V2=1
and STRATA_GR_FORK=0; the keys "drafting": "mtp", "user_args": ["--kv-resident", "32768"], "tool_markup_retry": false and
"undeclared_tool_calls": "call". Not there: a hard refusal before the gap.

0 BEFORE THE GAP (no GPU; REQUIRED unless INFO):
  build_p2   engine-r25p0216s2/strata = its SHA256 file = strata-r25p0216/build-r25/strata; SOURCE names "v0.2.16 + 39 commits
             (branch r25-port0216 HEAD)" at the worktree's HEAD now; 39 commits on v0.2.16; the worktree clean
  build_st   engine-v0216stock as stage 1 (its SHA256 file, SOURCE = v0.2.16, the worktree at v0.2.16 and clean)
  build8 / buildopts / testbins   as stage 1 (the stage-2 configure log results/r25/port0216/logs-s2/build-r25-configure.log;
             no STRATA_MMQ line and STRATA_OWN_CPU_QUANT:BOOL=OFF in both trees; the tests tree's programs newer than HEAD)
  cfg        make_configs0216s2a.py make + check (P2 = its recipe from the s1 config; P2H / P2OFF / ST their recipes); pins /
             pins_h (PINS2); cfg_sampled (sq.py derive's R1 / R2 / X = the daily's / P2's test forms + STRATA_DEBUG=1);
             render (the plan's prompts rendered by the daily's server tree and by the port's - strata-r25p0216/terminal - to
             the same ids, else sq.py ids would void X)
  cpu_tests  the tests tree's CPU ctest entries (pr_rules.py ctestsplit + parity -> cpu_raw), then cpuknown (Karl 11-19,
             UNCHANGED from stage 1): PASS when every failure is in KNOWN_CPU_FAILS and fails exactly as recorded; any other
             failure, or a listed one failing differently -> FAIL; a not-run entry -> NOT-DECIDED
  fixtures   THE SPECULATIVE-PATH STATE FIXTURES (work/r24/gaps/fw_harness.py's forced paths; r24 gap A1's form: a window
             record REC -> fixtures FX / FR -> replays FX, FR, FO -> fw_harness compare). They need the engine's window record /
             replay (STRATA_WINDOW_RECORD / STRATA_WINDOW_REPLAY, the r24 P1 / P2 commits of branch r24-diag2 - c23e7884b,
             8dc402a3b), which r25-port0216 does not carry: the gate reads the P2 binary for both strings. Absent -> NOT-DECIDED
             ("NOT RUNNABLE on P2"); present -> NOT-DECIDED too ("this gate implements no fixture steps"). Either way 2A
             cannot PASS until Karl decides (a record / replay build of the port with the fixture steps ported, or 2A
             without them). Nothing is invented for it.
  The CPU test FAILs (and fixtures' NOT-DECIDED) do not stop the gap: they are named.
2 GPU UNIT TESTS (in the gap, before any server; each program run directly from the tests tree, its own cap):
  stage 1's six with both GPUs visible: ut_spec_verify_parity, ut_spec_proposal_parity, ut_patch_guard_test (its GGUF + MTP
  args), ut_gr_parity (--selftest), ut_prefill_fused_iq_test (--edge --no-timing); ut_kv_host_dma_parity INFO only - exit 0
  PASS, 77 SKIP (-> INCOMPLETE), else FAIL (a cap = FAIL).
  PREFILL_V2's bits ON EACH CARD (the plan's step 1; ctest's prefill_fused_v2_test = prefill_fused_iq_test --v2 --no-timing,
  SKIP_RETURN_CODE 77): run twice, CUDA_VISIBLE_DEVICES = the RTX 5080 alone (ut_v2_5080), then the RTX 4060 Ti alone
  (ut_v2_4060ti) - the test uses device 0. PASS = exit 0 AND its output: >= 1 "v2 part:" line, each "H codes moved 0 of",
  "scales max rel 0.00e+00" and "down v2 vs current rel RMS 0.000e+00 worst row 0.000e+00"; >= 1 "mode 3" line, each
  "0.000e+00 worst row 0.000e+00" (part 3: H and the down rows bit for bit against experts_native's current kernels, v2
  off, in modes 1, 2 and 3); no "v2 part: ... (skipped)" line; the "parity passed" line. Exit 77 -> SKIP (NOT DECIDED:
  v2 does not run on that card); any other exit, a cap, or a line that is not bit for bit -> FAIL.
3 EXACT7 at pin 2500, slots MATCHED (bringup/lib/exact7.sh; port0211_rules.py e7gate), the stage-1 machinery:
  e7_release  P2OFF vs ST 7/7 ("the port with our switches off = the release"; FIRST)
  guards      "strata patch guards: 7 checked, 0 off" in P2H's x-math (stage 1's six + prefill_v2) - judged only when no
              kernel stop came and the item finished
  e7_repeat   P2H vs P2H 7/7: stored as THE PORT'S STAGE-2 EXACT7 REFERENCE (e7ref.json) only when it PASSES
  e7_vs_s1    INFO only: P2H vs stage 1's new reference (results/r25/gate-0216s1/e7ref.json, label g1511190823-p215a: PH on
              the 34-commit engine with the fork ON - where stage 1 used the daily's stored x28h): the fork's decode change
              makes a difference expected
  v2line_e7   INFO: the v2 kernels' start line in P2H's exact7 prompt items (x-p2000 / x-32k / x-112k .err files)
  A pair whose slots are not MATCHED is NOT DECIDED (INCOMPLETE), never a FAIL (the 10-22 slot-pin rule); a run whose 7
  items do not all have an "output :" line is left out (rc_e7NAME); a pair runs only against a clean reference run.
4 LONG40 KL on P2H: pf_yardstick long40 (env_pfy); kl2_p216 = work/r22/kernel_rule2.py and kl3_p216 = kernel_rule3.py (KL
  mean, p90, KL > 1, top-1 AND the text NLL) against gap 8's references (ref; unfused, cpushare), as stage 1 - REQUIRED.
  logits_vs_s16e INFO: P2H's 40 first-token logit files byte-compared with stock S16E's (results/r25/klstock-1119/pfy/s16e);
  expected 0 of 40 (v2 bit-identical, the fork off: KLSTOCK-RESULT-1119.md found PF0 = S16E); every differing file is named.
5 THE SAMPLED-DISTRIBUTION TEST, ITS SERVED FORM (work/r23/sampled-qwen/sq.py, unchanged math; spec-s2a.json = the switch
  gap's C3 with GBAL's R1 check): R1 = the daily as served (K 8 = 32 requests), X = P2 as served (K 8), R2 = the daily again
  (K 4, the noise twin); W1-think, W2-code, C-conv, C-prose, thinking off, 512 tokens; the x28h scorer (one CLI engine,
  checked as it starts: sq.py envwatch --kill -> envwatch_score). sq.py's own rule (sq.py rule -> sampled/rule.txt before any
  engine start; sq.py decide refuses a changed rule.txt). `sampled` = sq.py decide's candidate verdict for X
  (sampled/decision.json candidates.X): PASS = D2(X, R1) <= band = max(11.345, D2(R2, R1)) (with the harness's validity and
  power rules), FAIL = above the band; NOT DECIDED otherwise. A start gate of sqR1 / sqX / sqR2 not clean, or envwatch_score
  not PASS, or the scorer's step left out: a PASS or FAIL becomes NOT DECIDED (the start gates' own FAILs count as below).
  THE BASELINE: sq.py has no stored-baseline mode (every earlier use - 11-09 adaptfetch, 11-10 switch gap, 11-16 GBAL - ran its
  reference arms live in the same gap, with one scorer over every arm); the daily's arms R1 / R2 run live here the same way.
6 AFTER THE GAP (CPU, on P2's served start sqX): startlines_P2 = ALL FIVE of port0211's wanted start lines - the Q8_K doorbell,
  EXACT sampling, the cumulative draft length, the cost gate AND the v2 kernels' line (stage 1's present_s1 excluded it) - none
  of the unwanted lines, AND THE FORK OFF: the engine's environment read from /proc as it served (armenv --dump) holds
  STRATA_GR_FORK=0 and STRATA_PREFILL_V2=1, in the engine and its server (v0.2.16 prints no line for the fork: fused_gr.cu
  reads the variable silently); lost_answers (#3961's line not in sqX's server log); lossless (patchtest.sh lossless on X's
  config and sqX's engine-log slice) - all REQUIRED.

START GATES (every server start; the stage-1 rule): env_TAG (port0211_rules.py envcheck --ngpu 2 --pins), fenv_TAG (this
file's armenv: one engine of the arm's binary sha, the fetch / instrumentation / fork / v2 keys as configured in the engine and
its server, the parent server.py's --config), envsq_TAG (sq.py envcheck), line_TAG (switch_rules.py startline: the fetch=2
start line; only when the start served), fatal_TAG (no fatal GPU error / stall / engine restart / non-finite line): a FAIL =
FAIL (named). foreign_ / void_ / swap_ (THE STANDING SWAP RULE, Karl 10-26 / 10-27, as work/ds41/tune/tunearm.sh applies it:
an engine of this gate with VmSwap > 0, or swap-ins in 5 samples in a row (2 s apart) while swap use is not falling adding up
to >= 4 MB, or swap-outs in 5 samples in a row adding up to >= 4 MB after the step's first swap-out episode (a new episode
after >= 30 s without swap-outs; the first one - a one-off push-out of other programs' idle pages - is logged only,
info_swap_TAG) / rc_ / timeout_ / mem_ (MemAvailable < 12 GB on 2 polls in a row): the start is LEFT OUT -> INCOMPLETE
(named) when it was needed. THE KERNEL-ERROR STOP as stage 1: every gate inside the stop's window or of the step it names is
"seen at the stop" (INCOMPLETE, stopped first), never a FAIL reason.

THE DECISION (verdict.txt: five lines; decision.txt / .json; result-line.txt). Line 1, in this order:
  2A FAIL (named)          a REQUIRED check failed, or the sampled test FAILED, or a start gate failed
  2A NOT DECIDED (named)   a REQUIRED check not run / not decided / left out (the fixtures among them while they cannot run),
                           the sampled test NOT DECIDED, or a stop (kernel error, the priority rule)
  2A PASS                  every REQUIRED check passed and the sampled test PASSED
  Line 2 SAMPLED PASS / FAIL / NOT DECIDED; line 3 LONG40 kl2 / kl3 and the S16E byte comparison (INFO); line 4 the fixtures;
  line 5 NOTHING SWITCHES (2B speed and 2C serve gates next, each on its own review). All are proposals to Karl.

Subcommands (the driver calls them; Python: .venv/bin/python -I -B, nice 19):
  pins CONFIG / armenv EXE CONFIG --sha S [--dump F] [--mock-env F] / startlines STARTLOG [SERVERLOG...] --env F
  v2log LOG --rc N --card C / bytes DIR REFDIR / fixtures EXE / render SPEC / sampled OUTDIR / cpuknown OUTDIR --dir D
  e7outs PROF LABEL / e7ref PROF LABEL REPEAT OUT --sha S / window MINUTES / rules OUT / decide OUTDIR / selftest SCRATCH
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
GD = WS / "work/r25/gate-0216s2a"
RU = WS / "work/r23/port0211_rules.py"
SWR = WS / "work/r23/switch-gap/switch_rules.py"
SQ = WS / "work/r23/sampled-qwen/sq.py"
MK = GD / "make_configs0216s2a.py"
SPEC = GD / "spec-s2a.json"
WORKWIN = WS / "work/r24/schedule/workwin.py"
SRC_S1 = WS / "results/r25/port0216/r25-port0216-s1.json"
S2 = WS / "results/r25/port0216/r25-port0216-s2.json"
S1_E7REF = WS / "results/r25/gate-0216s1/e7ref.json"
S16E = WS / "results/r25/klstock-1119/pfy/s16e"
B_SHA = "153ce47d3ef0"
E7_ITEMS = ("x-math", "s-math", "x-code", "s-code", "x-p2000", "x-32k", "x-112k")
E7_PROMPT_ITEMS = ("x-p2000", "x-32k", "x-112k")
OUTPUT_RE = re.compile(r"^output\s*:", re.M)
GUARDS_RE = re.compile(r"strata patch guards: 7 checked, 0 off")
NEW_PINS = {"STRATA_KV_HOST_DMA": "0", "STRATA_MTP_BATCH_F16": "0", "STRATA_WINDOW_WARM": "0",
            "STRATA_TOOL_MARKUP_RETRY": "0", "STRATA_OOMD_PACER": "0"}   # (stage 1's, unchanged)
S2_PINS = {"STRATA_PREFILL_V2": "1", "STRATA_GR_FORK": "0"}           # (stage 2: v2 on, the fork off)
ARG_PINS = {"--conversation-spill-mib": "0"}
KEYS = {"drafting": "mtp", "user_args": ["--kv-resident", "32768"], "tool_markup_retry": False,
        "undeclared_tool_calls": "call"}
FETCH_KEYS = ("STRATA_ADAPT_FETCH", "STRATA_ADAPT_FETCH_VERIFY", "STRATA_ADAPT_CHECKRES", "STRATA_ADAPT_FETCH_MIN",
              "STRATA_ADAPT_FETCH_MARGIN")
INSTR = ("STRATA_DEBUG", "STRATA_DECODE_TIMING", "STRATA_SPEC_DEPTH")
ARMENV_KEYS = FETCH_KEYS + INSTR + tuple(S2_PINS)     # as configured in the engine and its server ("set behind" otherwise)
UT_REQ = ("spec_verify_parity", "spec_proposal_parity", "patch_guard_test", "gr_parity", "prefill_fused_iq_test")
CARDS = ("5080", "4060ti")
UT_V2 = tuple(f"ut_v2_{c}" for c in CARDS)
SQ_TAGS = ("sqR1", "sqX", "sqR2")
V2_LINE = "prompt experts: v2 kernels"
FIX_STRINGS = (b"STRATA_WINDOW_RECORD", b"STRATA_WINDOW_REPLAY")
REQUIRED = (["build_p2", "build_st", "build8", "buildopts", "testbins", "cfg", "pins", "pins_h", "cfg_sampled", "render",
             "cpu_tests", "fixtures"] + [f"ut_{x}" for x in UT_REQ] + list(UT_V2)
            + ["e7_release", "guards", "e7_repeat", "env_pfy", "kl2_p216", "kl3_p216", "startlines_P2", "lost_answers",
               "lossless"])
START_FAIL = ("env_", "fenv_", "envsq_", "line_", "fatal_")
START_VOID = ("foreign_", "void_", "swap_", "rc_", "timeout_", "mem_")
NO_ENGINE_RE = re.compile(r"no engine \S+ started in job")
STOP_KEYS = ("kstop", "kfail")
INFO_KEYS = ["kstop", "gapend", "e7_vs_s1", "v2line_e7", "logits_vs_s16e", "e7ref", "window", "ctestsplit", "ids", "score",
             "sampled_decide", "priority_override", "lock_sweep", "ut_kv_host_dma_parity", "s1ref"]
INFO_NOTES = {"e7_vs_s1": " [INFO: stage 1's reference ran with the fork ON; P2 has it off - a difference is expected]",
              "logits_vs_s16e": " [INFO: expected 0 of 40 - v2 bit-identical and the fork off, as KLSTOCK-RESULT-1119.md's PF0]",
              "ut_kv_host_dma_parity": " [INFO: KV host DMA stays pinned off until 2D]"}
NEXT_LINE = ("NOTHING SWITCHES: 2B (speed) and 2C (the serve gates, pictures, the q4 shapes) come next, each with its own "
             "review and .ready; the daily stays P028x")
GATE_TAG_RE = re.compile(r" \[g2a \d\d-\d\d \d\d:\d\d(?::\d\d)?\]$")
RULE_FILES = [GD / "gap-gate0216s2a.sh", GD / "gate0216s2a_rules.py", MK, SPEC, GD / "gate-start.sh", SWR, RU,
              WS / "work/r22/g17_rules.py", WS / "work/r23/afetch-gap/afetch_rules.py", WS / "work/r23/basalt_rules.py",
              WS / "work/r23/basalt_fix_rules.py", WS / "work/r23/pr-afetch-gap/pr_rules.py", SQ,
              WS / "work/r23/sampled-qwen/sq_stat.py", WS / "work/r23/sampled-qwen/sq_client.py", WS / "bringup/lib/exact7.sh",
              WS / "bringup/lib/run.sh", WS / "bringup/lib/with_server.sh", WS / "bringup/lib/srv.sh",
              WS / "bringup/lib/guard.py", WS / "bringup/lib/kcheck.sh", WS / "bringup/lib/p0_table.py",
              WS / "bringup/patchtest.sh", WS / "work/r22/pf_yardstick.py", WS / "work/r22/kernel_rule2.py",
              WS / "work/r22/kernel_rule3.py", WS / "work/r22/port_gap4.sh", WORKWIN, WS / "work/r24/gaps/fw_harness.py",
              WS / "results/r25/port/build-r25p0216.sh", WS / "results/r25/port/build-v0216stock.sh",
              WS / "configs/P028x.json", WS / "configs/x28h.json", SRC_S1, S2, S1_E7REF,
              GD / "fixtures/lasttest-1119-known.log"]
_M = {}


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def ru():
    """port0211_rules.py (it imports g17_rules.py): e7cmp / envcheck / lost / BASE_PRESENT / BASE_ABSENT"""
    if "ru" not in _M:
        _M["ru"] = load("port0211_rules_g2a", RU)
    return _M["ru"]


def swr():
    if "swr" not in _M:
        _M["swr"] = load("switch_rules_g2a", SWR)
    return _M["swr"]


def mk():
    if "mk" not in _M:
        _M["mk"] = load("make_configs0216s2a_g2a", MK)
    return _M["mk"]


def sqm():
    """sq.py (resolve_prompts / resolve_arm / build_config / Renderer): read-only, its own folder on sys.path"""
    if "sq" not in _M:
        if str(SQ.parent) not in sys.path:
            sys.path.insert(0, str(SQ.parent))
        _M["sq"] = load("sq_g2a", SQ)
    return _M["sq"]


def pins2():
    return dict(swr().port_pins(), **NEW_PINS, **S2_PINS)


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
    """([key problems], [pin problems]) of a config against KEYS and PINS2"""
    e = c.get("env", {})
    kb = [f"{k}={c.get(k)!r} (want {v!r})" for k, v in KEYS.items() if c.get(k) != v]   # (the keys first: the line is cut)
    pb = [f"{k}={e.get(k, 'unset')} (want {v})" for k, v in pins2().items() if e.get(k) != v]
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
    npin, nkey = len(pins2()) + len(ARG_PINS), len(KEYS)   # (the counts derived from the lists, pins and keys apart)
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
    """procs: [(pid, env, sha12, parent_argv, parent_env)] - stage 1's armenv with the fork / v2 keys added"""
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
    line = (f"ARM ENV OK: 1 engine, binary {a.sha}, the fetch / instrumentation / fork / v2 keys as configured in the engine and "
            f"its server (STRATA_GR_FORK={cfg.get('env', {}).get('STRATA_GR_FORK', 'unset')}, STRATA_PREFILL_V2="
            f"{cfg.get('env', {}).get('STRATA_PREFILL_V2', 'unset')}), the parent server.py names the config" if not bad else
            "ARM ENV FAILED - this start is not the arm: " + "; ".join(bad))
    print(line)
    gate(a, "PASS" if not bad else "FAIL", line[:300])
    return 0 if not bad else 1


# (Karl 11-19) the CPU ctest's KNOWN upstream failures - by exact test name, with the reason and the exact way each fails.
# Anything else failing, or one of these failing in any other way, still fails cpu_tests. Remove an entry once upstream fixes it.
# (2A: copied UNCHANGED from work/r25/gate-0216s1/gate0216s1_rules.py)
KNOWN_CPU_FAILS = {
    "cuda_spill_guard": {
        "reason": ("upstream kernels' stack use, built with our CUDA 13.3, is over upstream's spill baseline "
                   "(tools/cuda_spill_baseline.json): 7 VIOLATION lines, all in upstream files (qsa_select.cu, DF2's gemm4_rows, "
                   "expdec_down, the Qwen3.6 fused prompt kernels); our commits touch none of them (stage 1, 11-19)"),
        "violations": ['void strata::kernels::<unnamed>::block_topk_reg_kernel<(int)33>(const float *, const int *, long, long, int *) sm_120: STACK 96 LOCAL 0 (over its allowance STACK 88 LOCAL 0) [qsa_select.cu.o]', 'void strata::kernels::<unnamed>::gemm4_rows_kernel<(int)8, (int)1, (int)8>(strata::kernels::<unnamed>::Df2Segs, const signed char *, const float *, int, int) sm_120: STACK 24 LOCAL 0 (not in ALLOWED) [dflash2.cu.o]', 'void strata::kernels::<unnamed>::gemm4_rows_kernel<(int)8, (int)1, (int)4>(strata::kernels::<unnamed>::Df2Segs, const signed char *, const float *, int, int) sm_120: STACK 16 LOCAL 0 (not in ALLOWED) [dflash2.cu.o]', 'void strata::kernels::<unnamed>::expdec_down_kernel<(int)20, (int)4>(const unsigned long long *, const int *, const int *, const int *, const block_q8_1 *, stra sm_120: STACK 152 LOCAL 0 (over its allowance STACK 136 LOCAL 0) [iq_kernels.cu.o]', 'void strata::prefill::fused_q36::<unnamed>::native_kernel<(int)40, (bool)1, (int)4, (int)512, (bool)0>(std::conditional<T4==(int)512, strata::prefill::fused_q36 sm_120: STACK 32 LOCAL 0 (over its allowance STACK 16 LOCAL 0) [moe_fused_iq_q36.cu.o]', 'void strata::prefill::fused_q36::<unnamed>::native_kernel<(int)22, (bool)1, (int)4, (int)512, (bool)0>(std::conditional<T4==(int)512, strata::prefill::fused_q36 sm_120: STACK 24 LOCAL 0 (over its allowance STACK 16 LOCAL 0) [moe_fused_iq_q36.cu.o]', 'void strata::prefill::fused_q36::<unnamed>::native_kernel<(int)17, (bool)1, (int)4, (int)512, (bool)0>(std::conditional<T4==(int)512, strata::prefill::fused_q36 sm_120: STACK 24 LOCAL 0 (over its allowance STACK 16 LOCAL 0) [moe_fused_iq_q36.cu.o]'],
    },
    "check_cuda_spills_unit": {
        "reason": ("v0.2.16's layout move: the test runs `python3 -m unittest tools.test_check_cuda_spills` in engine/, where "
                   "there is no tools package (tools/ is top level) (stage 1, 11-19)"),
        "must": ["ModuleNotFoundError: No module named 'tools'", "Ran 1 test", "FAILED (errors=1)"],
    },
}


def ctest_section(text, name):
    """the lines of ctest's LastTest.log for test NAME (from its 'N/M Test: NAME' line to its end line), or None"""
    m = re.search(r"^\d+/\d+ Test: " + re.escape(name) + r"\n(.*?)^\"" + re.escape(name) + r"\" end time", text, re.M | re.S)
    return m.group(1) if m else None


def known_cpu_problems(fails, lastlog_text):
    """([unknown failures], [known ones failing differently]) - Karl 11-19's rule"""
    unknown = [f for f in fails if f not in KNOWN_CPU_FAILS]
    differ = []
    for f in fails:
        k = KNOWN_CPU_FAILS.get(f)
        if k is None:
            continue
        sec = ctest_section(lastlog_text or "", f)
        if sec is None:
            differ.append(f"{f}: its output is not in the LastTest.log")
            continue
        if "violations" in k:
            got = sorted(l[len("  VIOLATION "):] for l in sec.splitlines() if l.startswith("  VIOLATION "))
            if got != sorted(k["violations"]):
                differ.append(f"{f}: {len(got)} VIOLATION lines, not the {len(k['violations'])} recorded "
                              f"(new: {len(set(got) - set(k['violations']))}, gone: {len(set(k['violations']) - set(got))})")
        for w in k.get("must", []):
            if w not in sec:
                differ.append(f"{f}: its output lacks {w!r}")
    return unknown, differ


def cmd_cpuknown(a):
    """cpu_tests from the raw parity (gate cpu_raw) and the known failures (Karl 11-19; stage 1's, unchanged)"""
    g = read_gates(a.outdir)
    st, det = g.get("cpu_raw", (None, ""))
    if st is None:
        gate(a, "NOT-DECIDED", "no cpu_raw line (the CPU ctest did not run)"); print("cpuknown: no cpu_raw -> NOT-DECIDED"); return 0
    cj = Path(a.dir) / "counts.json"
    fails = json.loads(cj.read_text()).get("fails", []) if cj.exists() else []
    if not cj.exists():
        m = re.search(r"failed: ([^;]+)", det)
        fails = [x.strip() for x in m.group(1).split(",")] if m else []
    if st == "NOT-DECIDED":
        gate(a, "NOT-DECIDED", det[:400]); print(f"cpuknown: {det[:200]} -> NOT-DECIDED"); return 0
    lt = Path(a.lastlog).read_text(errors="replace") if a.lastlog and Path(a.lastlog).exists() else ""
    unknown, differ = known_cpu_problems(fails, lt)
    cnt = json.loads(cj.read_text()) if cj.exists() else {}
    m = re.search(r"(\d+) pass / \d+ skip / \d+ fail / (\d+) not run", det)
    npass = cnt.get("pass", int(m.group(1)) if m else 0)
    nnot = cnt.get("notrun", int(m.group(2)) if m else 0)
    known_seen = [f for f in fails if f in KNOWN_CPU_FAILS]
    passing_now = [k for k in KNOWN_CPU_FAILS if k not in fails]
    note = (f"; the known upstream failures as recorded: {', '.join(known_seen)}" if known_seen else "")
    note += (f"; listed but not failing now (remove from KNOWN_CPU_FAILS if upstream fixed it): {', '.join(passing_now)}" if passing_now else "")
    if unknown or differ:
        v, line = "FAIL", f"{det}; " + "; ".join([f"not a known failure: {x}" for x in unknown] + [f"fails differently: {x}" for x in differ])
    elif nnot > 0 or npass == 0:
        v, line = "NOT-DECIDED", f"{det}; the known failures as recorded, but {nnot} entr{'y' if nnot == 1 else 'ies'} not run / {npass} passed (review 11-19)"
    else:
        v, line = "PASS", det + note
    gate(a, v, line[:600]); print(f"cpuknown: {line[:300]} -> {v}")
    return 0


def fixtures_state(exe):
    """(NOT-DECIDED, line): the speculative-path state fixtures need the engine's window record / replay"""
    try:
        data = Path(exe).read_bytes()
    except OSError as e:
        return "NOT-DECIDED", f"the fixtures: {exe} cannot be read ({type(e).__name__})"
    have = [s.decode() for s in FIX_STRINGS if s in data]
    if not have:
        return "NOT-DECIDED", (f"NOT RUNNABLE ON P2: work/r24/gaps/fw_harness.py's forced-path fixtures replay window records "
                               f"(STRATA_WINDOW_RECORD / STRATA_WINDOW_REPLAY, the r24 P1 / P2 lines of branch r24-diag2: "
                               f"c23e7884b + 8dc402a3b), and {Path(exe).parent.name}/{Path(exe).name} carries neither (0 of 2 "
                               f"strings); a record / replay build of the port is needed - Karl's call")
    return "NOT-DECIDED", (f"{Path(exe).parent.name} carries {' and '.join(have)}, but gate 2A implements no fixture steps (r24 "
                           f"gap A1's record -> fixtures -> FX / FR / FO replays -> compare would have to be ported and "
                           f"reviewed first)")


def cmd_fixtures(a):
    v, line = fixtures_state(a.exe)
    print(f"{line} -> {v}")
    gate(a, v, line[:500])
    return 0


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


# ------------------------------------------------------------------------------------------------ in the gap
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
    if v == "PASS" and getattr(a, "other", None):   # (review LOW 2, 11-19) the same v2 pairs as the other card's run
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
    """THE PORT'S STAGE-2 EXACT7 REFERENCE (written only after e7_repeat PASSED): both labels, each item's output hash (equal
    in the two runs), the slot counts (exact7.sh's .err lines), the engine sha and the config's sha"""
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
    ref = {"what": "the v0.2.16 port's stage-2 exact7 reference (gate 2A, P2H = P2's CLI form: v2 on, the fork off, pin 2500)",
           "label": a.label, "repeat": a.repeat, "engine_sha": a.sha, "config_sha": sha(a.config, 16) if a.config else None,
           "items": items, "slots": sorted(slots), "use": f"exact7.sh REF={a.label}"}
    Path(a.out).write_text(json.dumps(ref, indent=1) + "\n")
    line = f"the port's stage-2 exact7 reference: {a.label} (= {a.repeat}, 7/7), slots {sorted(slots)} -> {a.out}"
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


def window_ok(minutes, now=None, ww_env=None):
    """(ok, line): Karl's working window (workwin.py may-start MINUTES) AND the whole run inside 07:00-18:00 of a weekday"""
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
    why = []
    if wr != 0:
        why.append(f"workwin.py: {wout[0][:160]}")
    if not day_ok:
        why.append(f"{t:%a %H:%M} + {int(minutes)} min ends {end:%a %H:%M}: not inside 07:00-18:00 of a weekday")
    line = (f"the working window: a {int(minutes)}-min run from {t:%a %H:%M} ends {end:%H:%M}, inside 07:00-18:00 of a weekday "
            f"and Karl's window ({wout[0][:120]})" if not why else "outside the working window: " + "; ".join(why))
    return not why, line


def cmd_window(a):
    now = None
    if os.environ.get("G2A_NOW"):          # (tests and the mock only)
        now = dt.datetime.strptime(os.environ["G2A_NOW"], "%Y-%m-%d %H:%M")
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
               "engine and server; v0.2.16 prints no line for the fork)" if not fork else "; " + "; ".join(fork)))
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
    print(f"the sampled test (X = P2 vs R1 = the daily): {line}")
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
    stage = (f"2A FAIL{nm}{also}" if checks == "FAIL" else f"2A NOT DECIDED{nm}" if checks == "INCOMPLETE" else "2A PASS")
    kl = f"kl2 {s('kl2_p216')}, kl3 {s('kl3_p216')}"
    lb = g.get("logits_vs_s16e", ("", "not compared"))[1]
    m = re.match(r"(\d+) of (\d+) first-token logit files differ", lb)
    lbs = f"{m.group(1)} of {m.group(2)} logit files differ from stock S16E" if m else "no S16E comparison"
    fx = s("fixtures")
    fxs = ("NOT RUNNABLE ON P2 (no window record / replay in the port's engine)" if fx == "NOT-DECIDED"
           and "NOT RUNNABLE" in g.get("fixtures", ("", ""))[1] else
           ("NOT DECIDED (no fixture steps in this gate)" if fx == "NOT-DECIDED" else fx))
    v2s = ", ".join(f"{c} {s(f'ut_v2_{c}')}" for c in CARDS)
    head = [f"v0.2.16 PORT GATE 2A (work/r25/gate-0216s2a/gap-gate0216s2a.sh; rules gate0216s2a_rules.py, frozen {rsha}): P2 "
            "(r25-port0216-s2.json on engine-r25p0216s2: STRATA_PREFILL_V2=1, STRATA_GR_FORK=0, undeclared_tool_calls call) - "
            "correctness on the GPU; measurements only, nothing switches",
            f"VERDICT: {stage}",
            f"SAMPLED (X = P2 vs R1 = the daily as served, the noise twin R2): {sline}",
            f"V2 BITS (prefill_fused_iq_test --v2 --no-timing, part 3, each card alone): {v2s}",
            f"EXACT7 (pin 2500): P2OFF = the release {s('e7_release')}; P2 repeats itself {s('e7_repeat')}"
            + ("; the repeat is THE PORT'S STAGE-2 REFERENCE (e7ref.json)" if s("e7_repeat") == "PASS" and "e7ref" in g else "")
            + f"; the patch guards {s('guards')} (7 checked, 0 off); vs stage 1's reference (INFO): "
            + (g.get("e7_vs_s1", ("", "not run"))[1][:120] or s("e7_vs_s1")),
            f"LONG40 KL (P2H): {kl}; first-token logits vs stock S16E (INFO): {lb[:300]}",
            f"FIXTURES (the speculative-path state fixtures): {fx} - {g.get('fixtures', ('', 'not checked'))[1][:300]}",
            f"START LINES (P2's served start sqX): {s('startlines_P2')} - {g.get('startlines_P2', ('', 'not checked'))[1][:300]}"]
    head += [f"STOPPED: {x}; the daily was brought back (see result.txt)" for x in stopped]
    body = [f"2A CHECKS: {checks}"]
    body += [f"  - {r}" for _, r in reasons] + [f"  - not run / not decided / left out: {m_}" for m_ in missing]
    for k in INFO_KEYS:
        if k in g:
            body.append((f"  (info) {k}: {g[k][0]} {g[k][1]}"[:560] + INFO_NOTES.get(k, ""))[:700])
    for k in sorted(g):
        if k.startswith(("pcie_", "skip_", "info_swap_")):
            body.append(f"  (info) {k}: {g[k][1][:160]}")
    body += [f"FLAG {f}" for f in flags]
    body.append("NOT COVERED here (2B / 2C / 2D): decode and prompt speed, the serve suite and fence4, the live tool-call test, "
                "the mismatch guard, the server-process pins, keep=1 live, pictures, the q4 shape parity, the pinned defaults.")
    nxt = ("a proposal: 2B (speed) may start on Karl's OK" if stage == "2A PASS" else
           "every other 2A step passed; the fixtures cannot run on P2 - planned as their own gate on a record / replay "
           "diagnostic build of the port (dropping them would be Karl's call)" if names == ["fixtures"]
           else "Karl decides (see the lines above)")
    body.append(f"NEXT: {nxt}. Nothing switches (8080 stays the daily); every line here is a proposal to Karl.")
    rl = (f"{stage} | SAMPLED {sv} | LONG40 {kl}, {lbs} | V2 {v2s} | EXACT7 release {s('e7_release')}, repeat "
          f"{s('e7_repeat')} | FIXTURES {fxs}")
    res = {"rules_sha": rsha, "gate2a": stage, "checks": checks, "names": names, "reasons": [r for _, r in reasons],
           "missing": missing, "stopped": stopped, "seen_at_the_stop": seen_stop,
           "sampled": {"verdict": sv, "why": sline, **sinfo}, "v2_bits": {c: s(f"ut_v2_{c}") for c in CARDS},
           "exact7": {k: s(k) for k in ("e7_release", "e7_repeat", "guards", "e7_vs_s1")},
           "long40": {"kl2": s("kl2_p216"), "kl3": s("kl3_p216"), "vs_s16e": lb}, "fixtures": {"state": fx, "why": g.get("fixtures", ("", ""))[1]},
           "flags": flags, "result_line": rl}
    verdict = [stage, f"SAMPLED {sv}", f"LONG40 {kl}; {lbs} (INFO)", f"FIXTURES {fxs}", NEXT_LINE]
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
    U = ru()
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
    # 1. the pins (27 pins, 4 keys, derived from the lists): the real r25-port0216-s2.json PASS; the s1 config FAIL (v2 / fork /
    # undeclared); the stage-1 draft .before-pins FAIL
    npin, nkey = len(pins2()) + len(ARG_PINS), len(KEYS)
    quiet(cmd_pins, argparse.Namespace(config=str(S2), gate="p", gates=str(gf)))
    check(f"pins: the real r25-port0216-s2.json -> PASS (all {npin} pins - stage 1's 25 + STRATA_PREFILL_V2=1 + STRATA_GR_FORK=0 "
          f"- and all {nkey} keys, undeclared_tool_calls call among them)", npin == 27 and nkey == 4
          and last().startswith(f"p PASS r25-port0216-s2.json: all {npin} pins and all {nkey} keys"), last())
    quiet(cmd_pins, argparse.Namespace(config=str(SRC_S1), gate="p", gates=str(gf)))
    check("pins: the stage-1 config -> FAIL '2 of 27 pins and 1 of 4 keys' (no PREFILL_V2, the fork 1, undeclared text)",
          last().startswith("p FAIL r25-port0216-s1.json: 2 of 27 pins and 1 of 4 keys missing or wrong")
          and "undeclared_tool_calls='text'" in last() and "STRATA_GR_FORK=1 (want 0)" in last(), last())
    S1OLD = WS / "results/r25/port0216/r25-port0216-s1.json.before-pins"
    quiet(cmd_pins, argparse.Namespace(config=str(S1OLD), gate="p", gates=str(gf)))
    check("pins: stage 1's old draft (.before-pins) -> FAIL, drafting=None named", last().startswith("p FAIL") and "drafting=None" in last(), last())
    # 2. the configs: make / check on the real files (--no-sha); the s2 file = its recipe; tampered P2OFF / s2 / s1 copies
    cfgd = root / "configs"
    quiet(mk().cmd_make, argparse.Namespace(outdir=str(cfgd), log_dir=str(root / "logs"), src_s1=None, src_s2=None, no_sha=True,
                                            gate="c", gates=str(gf)))
    check("make_configs: make + check on the real s1 / s2 files -> PASS (P2H, P2OFF, ST)", last().startswith("c PASS CONFIG CHECK OK")
          and all((cfgd / f"{x}.json").exists() for x in ("P2H", "P2OFF", "ST")), last())
    ph = json.loads((cfgd / "P2H.json").read_text())
    off = json.loads((cfgd / "P2OFF.json").read_text())
    st = json.loads((cfgd / "ST.json").read_text())
    check("P2H: engine-r25p0216s2, STRATA_PREFILL_V2=1, STRATA_GR_FORK=0, no STRATA_ADAPT_FETCH, --max-context 131072, the chat cache "
          "flags kept; P2OFF: none of the five switches, no chat-cache flag, STRATA_PREFILL_V2=1 kept; ST = P2OFF on stock",
          ph["exe"].endswith("engine-r25p0216s2/strata") and ph["env"].get("STRATA_PREFILL_V2") == "1"
          and ph["env"].get("STRATA_GR_FORK") == "0" and "STRATA_ADAPT_FETCH" not in ph["env"]
          and ph["args"][ph["args"].index("--max-context") + 1] == "131072" and "--chat-cache" in ph["args"]
          and not any(k in off["env"] for k in mk().OURS) and "--chat-cache" not in off["args"]
          and off["env"].get("STRATA_PREFILL_V2") == "1" and st["exe"].endswith("engine-v0216stock/strata")
          and st["env"] == off["env"] and st["args"] == off["args"], (ph["exe"], off["env"].get("STRATA_PREFILL_V2")))
    keep = (cfgd / "P2OFF.json").read_text()
    c = json.loads(keep)
    c["env"]["STRATA_GR_FORK"] = "1"
    (cfgd / "P2OFF.json").write_text(json.dumps(c))
    quiet(mk().cmd_check, argparse.Namespace(outdir=str(cfgd), no_sha=True, gate="c", gates=str(gf)))
    check("make_configs: a tampered P2OFF.json (STRATA_GR_FORK=1) -> CONFIG CHECK FAILED", last().startswith("c FAIL"), last())
    (cfgd / "P2OFF.json").write_text(keep)
    s2bad = root / "s2-bad.json"
    c = json.loads(S2.read_text())
    c["env"]["STRATA_GR_FORK"] = "1"
    s2bad.write_text(json.dumps(c, indent=2) + "\n")
    quiet(mk().cmd_make, argparse.Namespace(outdir=str(root / "configs-bad"), log_dir=str(root / "logs"), src_s1=None,
                                            src_s2=str(s2bad), no_sha=True, gate="c", gates=str(gf)))
    check("make_configs: an s2 file that is not its recipe (the fork back on) -> CONFIG CHECK FAILED naming the env and the fork",
          last().startswith("c FAIL") and "is not its recipe" in last() and "STRATA_GR_FORK=1 (want 0)" in last(), last())
    check("make_configs: the s2 file = its recipe from the s1 file now (no problem)", mk().s2_problems(S2, SRC_S1) == [],
          mk().s2_problems(S2, SRC_S1))
    # 3. armenv on fake /proc readings (+ the dump the start-line check reads)
    me, dump = root / "menv.json", root / "dump.json"
    xc = mk().s2_recipe()
    xc["server"] = str(mk().SRV2)
    xp = root / "X.json"
    xp.write_text(json.dumps(xc))
    ok_proc = {"pid": 1, "env": dict(xc["env"]), "sha12": "f2a94d8c83a9", "parent_env": dict(xc["env"]),
               "parent_argv": ["python", xc["server"], "--config", str(xp)]}
    me.write_text(json.dumps({"procs": [ok_proc]}))
    rc = quiet(cmd_armenv, argparse.Namespace(exe=xc["exe"], config=str(xp), sha="f2a94d8c83a9", mock_env=str(me), dump=str(dump),
                                              gate="a", gates=str(gf)))
    dj = json.loads(dump.read_text())
    check("armenv: the arm's sha, the fetch / fork / v2 keys in engine and server, the parent's --config -> PASS; the dump holds "
          "STRATA_GR_FORK=0", rc == 0 and dj["procs"][0]["engine"].get("STRATA_GR_FORK") == "0", last())
    me.write_text(json.dumps({"procs": [dict(ok_proc, env=dict(xc["env"], STRATA_GR_FORK="1"))]}))
    rc1 = quiet(cmd_armenv, argparse.Namespace(exe=xc["exe"], config=str(xp), sha="f2a94d8c83a9", mock_env=str(me), dump=None,
                                               gate="a", gates=str(gf)))
    me.write_text(json.dumps({"procs": [dict(ok_proc, env={k: v for k, v in xc["env"].items() if k != "STRATA_PREFILL_V2"})]}))
    rc2 = quiet(cmd_armenv, argparse.Namespace(exe=xc["exe"], config=str(xp), sha="f2a94d8c83a9", mock_env=str(me), dump=None,
                                               gate="a", gates=str(gf)))
    me.write_text(json.dumps({"procs": [ok_proc]}))
    rc3 = quiet(cmd_armenv, argparse.Namespace(exe=xc["exe"], config=str(xp), sha="9e4ace6cd6d3", mock_env=str(me), dump=None,
                                               gate="a", gates=str(gf)))
    check("armenv: the fork on in the engine -> FAIL; STRATA_PREFILL_V2 missing in the engine -> FAIL; stage 1's binary sha -> FAIL",
          rc1 == 1 and rc2 == 1 and rc3 == 1)
    # 4. the start lines: all five (v2's required), the fork off from the dump
    five = ("strata verify: the doorbell writes the CPU pool's Q8_K rows (STRATA_ROUTER_Q8K)\nstrata mtp: EXACT speculative "
            "sampling on (STRATA_SPEC_EXACT)\nstrata: cumulative draft length ON (STRATA_DRAFT_CUM)\nstrata: the cost gate prices "
            "draft steps 1-7\nstrata: prompt experts: v2 kernels for IQ3_XXS gate/up (17 of 48 layers), IQ4_NL down (39 of 48 "
            "layers) (STRATA_PREFILL_V2=1, adapted from Basalt)\n")
    me.write_text(json.dumps({"procs": [ok_proc]}))
    quiet(cmd_armenv, argparse.Namespace(exe=xc["exe"], config=str(xp), sha="f2a94d8c83a9", mock_env=str(me), dump=str(dump),
                                         gate=None, gates=None))
    ok_, line_ = startlines_state([five], str(dump))
    check("startlines: the five lines (the v2 kernels' among them) + the fork off in the dump -> PASS", ok_ and "5/5 wanted" in line_
          and "the fork OFF" in line_, line_)
    ok_, line_ = startlines_state([five.replace("prompt experts: v2 kernels", "prompt experts: native kernels")], str(dump))
    check("startlines: no v2 kernels' line (stage 1's exclusion is gone) -> FAIL naming it", not ok_ and "missing: prompt experts: v2 kernels" in line_, line_)
    ok_, line_ = startlines_state([five + "NVIDIA: --prefill auto may take chunks up to 32768\n"], str(dump))
    check("startlines: an unwanted line -> FAIL", not ok_ and "UNWANTED" in line_, line_)
    fork_on = root / "dump-fork.json"
    fork_on.write_text(json.dumps({"procs": [{"pid": 1, "engine": dict(xc["env"], STRATA_GR_FORK="1"), "server": dict(xc["env"])}]}))
    ok_, line_ = startlines_state([five], str(fork_on))
    ok2, line2 = startlines_state([five], str(root / "none.json"))
    check("startlines: the fork on in the engine's environment -> FAIL; no environment record -> FAIL",
          not ok_ and "STRATA_GR_FORK=1 (want 0" in line_ and not ok2 and "no environment record" in line2, (line_, line2))
    # 5. the v2 test's output (part 3): the stored gap-16 run (v0.2.8, rc 0) PASS; not bit for bit / skipped / failed / 77
    v2t = (WS / "results/r22/gap16/prefill_fused_v2_test.txt").read_text(errors="replace")
    st_, l_ = v2log_state(v2t, 0)
    check("v2log: the stored gap-16 run (6 v2 pairs, 1 mode-3 line, all 0) with rc 0 -> PASS", st_ == "PASS" and "6 v2 pair(s), 1 mode-3" in l_, l_)
    bad_t = v2t.replace("down v2 vs current rel RMS 0.000e+00 worst row 0.000e+00", "down v2 vs current rel RMS 1.250e-07 worst row 3.0e-07", 1)
    _pm, _pl = v2_pairs(v2t), v2_pairs(v2t)[:-1]
    check("v2log --other: the pair list of v2t is read (review LOW 2)", len(_pm) >= 1, _pm)
    check("v2log --other: a pair missing on one card -> the lists differ", len(_pm) < 2 or sorted(_pl) != sorted(_pm), (_pm, _pl))
    check("v2log: one pair's down rows not bit for bit (rc 0) -> FAIL naming it", v2log_state(bad_t, 0)[0] == "FAIL"
          and "NOT bit for bit" in v2log_state(bad_t, 0)[1], v2log_state(bad_t, 0))
    check("v2log: exit 77 -> SKIP; exit 1 -> FAIL; no 'parity passed' -> FAIL; a pair skipped on the card -> FAIL",
          v2log_state("the v2 kernels (STRATA_PREFILL_V2) do not run on this device: skipped\n", 77)[0] == "SKIP"
          and v2log_state(v2t, 1)[0] == "FAIL" and v2log_state(v2t.replace("parity passed", "parity ended"), 0)[0] == "FAIL"
          and v2log_state(v2t + "IQ3_XXS / Q2_0 - v2 part: the v2 kernels do not run on this device (skipped)\n", 0)[0] == "FAIL")
    # 6. exact7: stage 1's stored pair (the reference this gate compares with); e7outs; e7ref
    quiet(U.e7cmp, argparse.Namespace(label="g1511190823-p215b", ref="g1511190823-p215a", info=False, gate="e", gates=str(gf)))
    check("e7cmp on stage 1's stored g1511190823-p215b vs p215a (its new reference) -> PASS 7/7, slots MATCHED",
          last().startswith("e PASS exact7 g1511190823-p215b vs g1511190823-p215a: 7/7, slots MATCHED"), last())
    s1r = json.loads(S1_E7REF.read_text())
    check("stage 1's e7ref.json names g1511190823-p215a and its 7 items", s1r.get("label") == "g1511190823-p215a"
          and len(s1r.get("items", {})) == 7, s1r)
    pf = root / "e7prof"
    pf.mkdir()
    for it in E7_ITEMS:
        (pf / f"A-{it}.out").write_text(("" if it == "x-112k" else f"output : 1 2 3 {it}\n"))
        (pf / f"B-{it}.out").write_text(f"output : 1 2 3 {it}\n")
        (pf / f"C-{it}.out").write_text(f"output : 1 2 3 {it}\n")
        (pf / f"B-{it}.err").write_text("expert cache 2500 slots\nCUDA1: 3300 additional experts\n")
    gfe = root / "e7o.txt"
    rc_a = quiet(cmd_e7outs, argparse.Namespace(prof=str(pf), label="A", gate="rc_e7A", gates=str(gfe)))
    rc_b = quiet(cmd_e7outs, argparse.Namespace(prof=str(pf), label="B", gate="rc_e7B", gates=str(gfe)))
    check("e7outs: x-112k without output -> rc_e7A FAIL; a whole run -> no gate", rc_a == 1 and rc_b == 0 and len(gfe.read_text().splitlines()) == 1)
    rc = quiet(cmd_e7ref, argparse.Namespace(prof=str(pf), label="B", repeat="C", out=str(root / "e7ref.json"), sha="f2a94d8c83a9",
                                             config=str(cfgd / "P2H.json"), gate="e7ref", gates=str(gf)))
    er = json.loads((root / "e7ref.json").read_text())
    check("e7ref: the repeat's 7 hashes, slots and engine sha written as the stage-2 reference", rc == 0 and len(er["items"]) == 7
          and er["slots"] == [[2500, 3300]] and er["use"] == "exact7.sh REF=B" and "stage-2" in er["what"], er)
    # 7. the logit files: stock S16E against kldiag's PF0 (the port with the fork off: 0 of 40 per KLSTOCK) and stage 1's p215
    pf0, p215 = WS / "results/r25/kldiag-1119/pfy/pf0", WS / "results/r25/gate-0216s1/pfy/p215"
    nd0, nf0, _ = bytes_cmp(pf0, S16E)
    nd1, nf1, bad1 = bytes_cmp(p215, S16E)
    check(f"bytes: kldiag's stored PF0 vs S16E -> 0 of 40 (KLSTOCK-RESULT-1119.md); stage 1's p215 (the fork on) vs S16E -> "
          f"{nd1} of {nf1} differ, named", nf0 == 40 and nd0 == 0 and nf1 == 40 and nd1 > 0 and len(bad1) == nd1, (nd0, nf0, nd1, nf1))
    # 8. the fixtures: the real P2 binary (no record / replay) and the r24 FE build (it has both strings)
    v_, l_ = fixtures_state(WS / "engine-r25p0216s2/strata")
    v2_, l2_ = fixtures_state(WS / "engine-r24fe/strata")
    check("fixtures: engine-r25p0216s2 -> NOT-DECIDED 'NOT RUNNABLE ON P2' (0 of 2 strings); engine-r24fe (record / replay "
          "built) -> NOT-DECIDED 'no fixture steps' - never PASS", v_ == "NOT-DECIDED" and "NOT RUNNABLE ON P2" in l_ and "0 of 2" in l_
          and v2_ == "NOT-DECIDED" and "implements no fixture steps" in l2_, (l_, l2_))
    # 9. the sampled verdict: the switch gap's stored real decision.json (X PASS) under clean start gates; FAIL; a void start;
    # the scorer's env check; no decision
    def sqdir(name, verdict="PASS", gates=None, real=False):
        d = root / name
        (d / "sampled").mkdir(parents=True)
        if real:
            shutil.copy(WS / "results/r23/port-0213/switch-gap/sampled/decision.json", d / "sampled" / "decision.json")
        elif verdict:
            (d / "sampled" / "decision.json").write_text(json.dumps({"verdict": f"ALL {verdict}", "band": 11.3449, "candidates": {
                "X": {"verdict": verdict, "why": f"D2(X, R1) {1.3 if verdict == 'PASS' else 22.0} vs the noise bound 11.345",
                      "d2_x_ref": 1.3}}}))
        gg = {f"env_{t}": ("PASS", "") for t in SQ_TAGS}
        gg["envwatch_score"] = ("PASS", "")
        gg.update(gates or {})
        return d, gg
    d, gg = sqdir("sq-real", real=True)
    check("sampled: the switch gap's stored decision.json (X PASS, D2 1.328) with clean start gates -> PASS",
          sampled_state(d, gg)[0] == "PASS" and "1.328" in sampled_state(d, gg)[1], sampled_state(d, gg))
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
    # 10. the render: the real spec's R1 (the daily's server tree) and X (the port's, terminal/) to the same ids
    try:
        ok_, line_ = render_check(SPEC)
    except Exception as e:   # noqa: BLE001
        ok_, line_ = False, f"{type(e).__name__}: {e}"
    check("render: spec-s2a.json's prompts through strata-r22p028x's and strata-r25p0216/terminal's server code -> identical ids "
          "(C-conv 38, C-prose 19)", ok_ and "'conv': 38" in line_ and "'prose': 19" in line_, line_)
    # 11. decide on synthetic gates (+ a sampled decision, the S16E line)
    allpass = {k: "PASS" for k in REQUIRED}
    allpass.update({f"env_{t}": "PASS" for t in SQ_TAGS})
    allpass["envwatch_score"] = "PASS"

    def mk_dir(name, gates, sq="PASS", extra=()):
        d = root / name
        (d / "sampled").mkdir(parents=True)
        if sq:
            (d / "sampled" / "decision.json").write_text(json.dumps({"verdict": f"ALL {sq}", "candidates": {"X": {
                "verdict": sq, "why": "D2(X, R1) 1.3 <= the noise bound 11.345"}}}))
        det = lambda k, v: (f"exact7 synthetic: {7 if v == 'PASS' else 5}/7, slots MATCHED" if k.startswith("e7_") else   # noqa: E731
                            "NOT RUNNABLE ON P2: synthetic" if k == "fixtures" else "synthetic")
        (d / "gates.txt").write_text("".join(f"{k} {v} {det(k, v)} [g2a 11-20 10:00]\n" for k, v in gates.items())
                                     + "logits_vs_s16e INFO 0 of 40 first-token logit files differ from s16e (x) - byte-identical [g2a 11-20 10:00]\n"
                                     + "".join(x + "\n" for x in extra))
        (d / "rules.txt").write_text(rules_text())
        return d

    def run(d):
        cmd_decide(argparse.Namespace(outdir=str(d), quiet=True))
        return ((d / "verdict.txt").read_text(), (d / "decision.txt").read_text(), json.loads((d / "decision.json").read_text()))
    v, t, j = run(mk_dir("all", allpass))
    check("decide: every REQUIRED gate PASS (the fixtures too, synthetic) and the sampled test PASS -> 2A PASS | SAMPLED PASS | "
          "LONG40 ... 0 of 40 ... | NEXT 2B on Karl's OK", v.splitlines()[:2] == ["2A PASS", "SAMPLED PASS"]
          and "0 of 40 logit files differ from stock S16E" in v and "2B (speed) may start on Karl's OK" in t
          and v.splitlines()[4] == NEXT_LINE, v + t[:1500])
    v, t, j = run(mk_dir("fx", dict(allpass, fixtures="NOT-DECIDED")))
    check("decide: everything PASS but the fixtures (NOT RUNNABLE) -> 2A NOT DECIDED (fixtures); FIXTURES NOT RUNNABLE ON P2; NEXT names "
          "Karl's choice", v.startswith("2A NOT DECIDED (fixtures)\n") and "FIXTURES NOT RUNNABLE ON P2" in v
          and "planned as their own gate on a record / replay diagnostic build of the port" in t, v + t[-600:])
    v, t, j = run(mk_dir("rel", dict(allpass, e7_release="FAIL")))
    check("decide: e7_release 5/7 (MATCHED) -> 2A FAIL (e7_release)", v.startswith("2A FAIL (e7_release)\n"), v)
    v, t, j = run(mk_dir("sqf", allpass, sq="FAIL"))
    check("decide: the sampled test FAIL -> 2A FAIL (sampled), SAMPLED FAIL", v.startswith("2A FAIL (sampled)\n")
          and v.splitlines()[1] == "SAMPLED FAIL", v)
    v, t, j = run(mk_dir("v2", dict(allpass, ut_v2_4060ti="FAIL", ut_v2_5080="SKIP")))
    check("decide: ut_v2_4060ti FAIL (not bit for bit) and ut_v2_5080 SKIP -> 2A FAIL (ut_v2_4060ti); the V2 BITS line names both",
          v.startswith("2A FAIL (ut_v2_4060ti); also not decided: ut_v2_5080\n") and "V2 BITS (prefill_fused_iq_test --v2 --no-timing, part 3, each card alone): "
          "5080 SKIP, 4060ti FAIL" in t, v + t[:900])
    v, t, j = run(mk_dir("v2s", dict(allpass, ut_v2_4060ti="SKIP")))
    check("decide: ut_v2_4060ti SKIP (v2 does not run on the card) -> 2A NOT DECIDED (ut_v2_4060ti), not FAIL",
          v.startswith("2A NOT DECIDED (ut_v2_4060ti)\n") and not j["reasons"], v)
    g_ = dict(allpass)
    g_.pop("guards")
    v, t, j = run(mk_dir("noguards", g_))
    check("decide: guards not written -> 2A NOT DECIDED (guards)", v.startswith("2A NOT DECIDED (guards)"), v)
    v, t, j = run(mk_dir("slots", allpass, extra=["e7_repeat FAIL exact7 x: 7/7, slots DIFFER [g2a 11-20 10:01]"]))
    check("decide: e7_repeat at unmatched slots -> NOT DECIDED, not FAIL", v.startswith("2A NOT DECIDED (e7_repeat)"), v)
    v, t, j = run(mk_dir("kl", dict(allpass, kl3_p216="FAIL")))
    check("decide: kl3 FAIL -> 2A FAIL (kl3_p216)", v.startswith("2A FAIL (kl3_p216)") and "LONG40 kl2 PASS, kl3 FAIL" in v, v)
    v, t, j = run(mk_dir("env", dict(allpass, env_sqX="FAIL")))
    check("decide: env_sqX FAIL -> 2A FAIL (env_sqX), and the sampled test NOT DECIDED (sqX does not count)",
          v.startswith("2A FAIL (env_sqX)") and v.splitlines()[1] == "SAMPLED NOT DECIDED", v)
    v, t, j = run(mk_dir("void", dict(allpass, timeout_sqR2="FAIL", mem_score="FAIL")))
    check("decide: timeout_sqR2 / mem_score FAIL -> 2A NOT DECIDED naming them and the sampled test, not FAIL",
          v.startswith("2A NOT DECIDED") and all(x in v for x in ("timeout_sqR2", "mem_score", "sampled")) and not j["reasons"], v)
    v, t, j = run(mk_dir("startl", dict(allpass, startlines_P2="FAIL")))
    check("decide: startlines_P2 FAIL (the v2 line or the fork) -> 2A FAIL (startlines_P2)", v.startswith("2A FAIL (startlines_P2)"), v)
    v, t, j = run(mk_dir("kstop", allpass, extra=["kstop INFO a kernel-error marker seen during sqX [g2a 11-20 10:30:02]",
                                                  "kfail FAIL a kernel error is recorded (kwatch not cleared) [g2a 11-20 10:30]",
                                                  "fatal_sqX FAIL 1 line(s): the engine had stopped [g2a 11-20 10:30]",
                                                  "kfail FAIL after sqX [g2a 11-20 10:30]"]))
    check("decide: a kernel error during sqX whose kill leaves fatal_sqX -> NOT DECIDED (stopped first), fatal_sqX seen at the stop",
          v.startswith("2A NOT DECIDED (stopped") and "fatal_sqX FAIL" in str(j["seen_at_the_stop"]) and not j["reasons"], v + t)
    v, t, j = run(mk_dir("info", dict(allpass, ut_kv_host_dma_parity="FAIL", e7_vs_s1="INFO")))
    check("decide: kv_host_dma_parity FAIL and e7_vs_s1 (INFO) -> still 2A PASS, each listed as INFO", v.startswith("2A PASS\n")
          and "(info) ut_kv_host_dma_parity: FAIL" in t and "(info) e7_vs_s1" in t, v + t)
    d = mk_dir("rules", allpass)
    (d / "rules.txt").write_text("edited\n")
    v, t, j = run(d)
    check("decide: a rules.txt that differs from the rules now -> FLAG", "FLAG the rule text" in t, t)
    # 12. cpuknown: stage 1's rule and fixture, unchanged
    fx = GD / "fixtures" / "lasttest-1119-known.log"
    fxt = fx.read_text()
    raw2 = "cpu: 150 pass / 7 skip / 2 fail / 0 not run of 159; failed: cuda_spill_guard, check_cuda_spills_unit"

    def cpuk(case, raw_st, raw_det, log_text):
        od = root / "cpuk" / case
        od.mkdir(parents=True, exist_ok=True)
        (od / "gates.txt").write_text(f"cpu_raw {raw_st} {raw_det}\n")
        lg = od / "LastTest.log"
        lg.write_text(log_text)
        quiet(cmd_cpuknown, argparse.Namespace(outdir=str(od), dir=str(od), lastlog=str(lg), gate="cpu_tests", gates=str(od / "gates.txt")))
        return [l for l in (od / "gates.txt").read_text().splitlines() if l.startswith("cpu_tests ")][-1]
    l1 = cpuk("asrec", "FAIL", raw2, fxt)
    check("cpuknown: the two listed failures, failing exactly as recorded -> PASS (named)", l1.startswith("cpu_tests PASS")
          and "the known upstream failures as recorded: cuda_spill_guard, check_cuda_spills_unit" in l1, l1)
    extra = fxt.replace("  VIOLATION ", "  VIOLATION void strata::prefill::fused::v2_kernel<1>() sm_120: STACK 8 LOCAL 0 (new)\n  VIOLATION ", 1)
    l2 = cpuk("newviol", "FAIL", raw2, extra)
    check("cpuknown: cuda_spill_guard with one more VIOLATION (e.g. a v2 kernel of ours) -> FAIL (fails differently)",
          l2.startswith("cpu_tests FAIL") and "fails differently: cuda_spill_guard" in l2 and "new: 1" in l2, l2)
    l4 = cpuk("unknown", "FAIL", "cpu: 149 pass / 7 skip / 3 fail / 0 not run of 159; failed: cuda_spill_guard, check_cuda_spills_unit, cost_gate_test", fxt)
    l7 = cpuk("notrun", "FAIL", "cpu: 149 pass / 7 skip / 2 fail / 1 not run of 159; failed: cuda_spill_guard, check_cuda_spills_unit", fxt)
    check("cpuknown: another failing test -> FAIL naming it; an entry that never ran -> NOT-DECIDED",
          l4.startswith("cpu_tests FAIL") and "not a known failure: cost_gate_test" in l4 and l7.startswith("cpu_tests NOT-DECIDED"), (l4, l7))
    # 13. the working window and the frozen rules
    wst = root / "ww.json"
    wst.write_text("[]")
    cases = [("2026-11-18 09:00", 105, True), ("2026-11-18 16:30", 105, False), ("2026-11-21 10:00", 105, False),
             ("2026-11-18 06:30", 30, False), ("2026-11-20 16:10", 105, True)]
    res_w = [window_ok(m, dt.datetime.strptime(t_, "%Y-%m-%d %H:%M"), {"WORKWIN_NOW": t_, "WORKWIN_STATE": str(wst)})[0] for t_, m, _ in cases]
    check("window: Wed 09:00 +105 ok; Wed 16:30 +105 (ends 18:15) no; Sat 10:00 no; Wed 06:30 no; Fri 16:10 +105 (ends 17:55) ok",
          res_w == [x for _, _, x in cases], res_w)
    rt = rules_text()
    check("rules.txt: the fixtures' and the fork's rule words, the driver's / sq.py's / the s2 config's sha lines",
          "NOT RUNNABLE on P2" in rt and "THE FORK OFF" in rt and "work/r25/gate-0216s2a/gap-gate0216s2a.sh " in rt
          and "work/r23/sampled-qwen/sq.py " in rt and "results/r25/port0216/r25-port0216-s2.json " in rt, rt[-900:])
    print(f"gate0216s2a selftest: {n[0]} checks, {len(fails)} failure(s)")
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
    p = sub("cpuknown", "outdir")
    p.add_argument("--dir", required=True)
    p.add_argument("--lastlog")
    p = sub("startlines", "startlog")
    p.add_argument("serverlog", nargs="*")
    p.add_argument("--env")
    p = sub("v2log", "log")
    p.add_argument("--rc", type=int, required=True)
    p.add_argument("--card", required=True)
    p.add_argument("--other", default=None)   # (review LOW 2) the other card's log: the same v2 pairs
    sub("bytes", "dir", "ref")
    sub("fixtures", "exe")
    sub("render", "spec")
    sub("e7outs", "prof", "label")
    p = sub("e7ref", "prof", "label", "repeat", "out")
    p.add_argument("--sha", required=True)
    p.add_argument("--config")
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
    return {"pins": cmd_pins, "armenv": cmd_armenv, "cpuknown": cmd_cpuknown, "startlines": cmd_startlines, "v2log": cmd_v2log,
            "bytes": cmd_bytes, "fixtures": cmd_fixtures, "render": cmd_render, "e7outs": cmd_e7outs, "e7ref": cmd_e7ref,
            "window": cmd_window, "sampled": cmd_sampled, "rules": cmd_rules, "decide": cmd_decide}[a.cmd](a)


if __name__ == "__main__":
    sys.exit(main())
