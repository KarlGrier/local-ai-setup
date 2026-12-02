#!/usr/bin/env python3
"""gate0216s1_rules.py - r25 (written 2026-11-18 at the desk, NOT RUN on gate data; only its selftest ran, on stored and
synthetic data): THE v0.2.16 PORT'S STAGE-1 GATE. Karl 11-18 (results/PORT-V0215-DESK-1118.md, "Karl 11-18 decisions"
and "The plan as it stands"): stage 1 = the port with every commit but the PREFILL_V2 chain, v0.2.16's default no-MMQ
build (upstream's own prompt kernels) with -DSTRATA_OWN_CPU_QUANT=OFF (the ggml-cpu expert pool, review 11-18),
STRATA_KV_HOST_DMA=0, STRATA_MTP_BATCH_F16=0 and STRATA_WINDOW_WARM=0; its gaps: exact7 repeatability
against the port's own reference, the KL rule on long40 for the prompt path, the decode comparison against the daily
(adjusted, 4 v 4, the verdict across slopes 2.3-4.2), cold prompt time at 16K / 128K / 200K. Kill: decode slower beyond
noise -> STOP AND REPORT. PREFILL_V2: upstream's prompt path as fast or faster and passing KL -> drop it; else port it in
stage 2. The driver: work/r25/gate-0216s1/gap-gate0216s1.sh (started by gate-start.sh); the configs:
make_configs0216s1.py; the cold-prompt client: cold_client.py; the decode client: work/r23/confirm-0213/confirm_client.py
(the seeded six). The model: the v0.2.13 port's baseline gate (work/r23/gate-0213/gate0213_rules.py; its machinery and
its decision form) with the r24 acceptance-adjusted metric (work/r24/gaps/r24_rules.py ADJ, IMPORTED, not copied).
Written down BEFORE any run; the driver freezes this text (and the sha256 of every file the gap runs) into the gate's
rules.txt before the gap opens; `decide` flags a later change. NOTHING SWITCHES: 8080 stays the daily (P028x on the fetch
build); every verdict here is a PROPOSAL to Karl. 11-18 review (NOT CLEAN, no MUST): STRATA_WINDOW_WARM in the pins,
OWN_CPU_QUANT checked in both builds, the verdict renamed (stage 1 is NOT a correctness pass), the read-back start PV and
the admissions line (ADAPT_FETCH beside the helper, ff896ffa9), the standing swap rule, exact test names, the -v reading,
r24's net FLAG, the work-per-request INFO.

THE BUILDS: engine-r25p0216 (results/r25/port/build-r25p0216.sh engine: branch r25-port0216 = v0.2.16 64524fb9f + 34
commits, default build, no MMQ, -DSTRATA_OWN_CPU_QUANT=OFF), its release reference engine-v0216stock
(results/r25/port/build-v0216stock.sh: the detached worktree strata-v0216stock at v0.2.16, the same cmake flags: the default
no-MMQ build, -DSTRATA_OWN_CPU_QUANT=OFF), the daily engine-r23afetch
(153ce47d3ef0, configs/P028x.json). The tests tree strata-r25p0216/build-r25-tests (build-r25p0216.sh tests).

ARMS (make_configs0216s1.py; written at run time into OUTDIR/configs):
  B    configs/P028x.json's test form + INSTR (STRATA_DEBUG=1, STRATA_DECODE_TIMING=1, STRATA_SPEC_DEPTH=1: the 11-17
       fit's instrumentation) - the daily as served
  P    results/r25/port0216/r25-port0216-s1.json's test form + INSTR - the port in the daily's served form
  PV   P + STRATA_ADAPT_FETCH_VERIFY=1 + STRATA_ADAPT_CHECKRES=1 - the uncounted read-back start (5b)
  PH   the port's CLI form (no STRATA_ADAPT_FETCH, no INSTR, --max-context 131072); OFF = PH with our five switches
       (SPEC_EXACT, GR_FORK, ROUTER_Q8K, COST_GATE, DRAFT_CUM) and the chat-cache flags off; ST = OFF on stock v0.2.16

PINS15 (`pins`, REQUIRED on the stage-1 config AND on PH, before the gap; 22 env pins, the count always derived from the
list): the v0.2.13 port's 19 env pins (switch_rules.py port_pins: g17's 14 + STRATA_PCIE_SHARE_MAX=0.60,
STRATA_PCIE_K_RULE=0, STRATA_STREAM_WRITE_TIMEOUT_S=0, STRATA_BLOCKING_CONSOLE=1 + STRATA_ARENA_FILE_CACHE=0) +
STRATA_KV_HOST_DMA=0 + STRATA_MTP_BATCH_F16=0 + STRATA_WINDOW_WARM=0 (v0.2.14's start-up warm of every window width, on by
default: it could page in or admit experts), exact values, and the two keys ("drafting": "mtp", "user_args": ["--kv-resident", "32768"]: v0.2.10+'s server picks a drafter and may shrink the
KV window without them). Not there: a hard refusal before the gap (the port would run v0.2.9-v0.2.13's new defaults).

0 BEFORE THE GAP (no GPU; REQUIRED unless INFO):
  build_p    engine-r25p0216/strata = its SHA256 file = strata-r25p0216/build-r25/strata; its SOURCE names "v0.2.16 + 34
             commits (branch r25-port0216 HEAD)" at the worktree's HEAD now; the worktree clean
  build_st   engine-v0216stock/strata = its SHA256 file = strata-v0216stock/build-r25/strata; SOURCE names stock v0.2.16
             (64524fb9f...); the worktree at v0.2.16 and clean
  build8     both configure logs say "windows hold up to 8 rows"
  buildopts  BOTH build trees' CMakeCache.txt: no STRATA_MMQ line (v0.2.16 removed the option: upstream's own prompt kernels) AND
             STRATA_OWN_CPU_QUANT:BOOL=OFF (the ggml-cpu pool, like-built engines for "off = the release"); both SOURCE
             files name STRATA_OWN_CPU_QUANT=OFF - else a hard refusal
  testbins   the tests tree's programs (spec_verify_parity, spec_proposal_parity, patch_guard_test, gr_parity,
             prefill_fused_iq_test; kv_host_dma_parity INFO) exist and are newer than the port's HEAD commit
  cfg        make_configs0216s1.py check; pins / pins_h (PINS15 + the keys); fence4 (port0211_rules.py fence4 on
             strata-r25p0216's own parser)
  cpu_tests  the tests tree's registered ctest entries without the CUDA runtime (pr_rules.py ctestsplit), run with
             CUDA_VISIBLE_DEVICES empty: pr_rules.py parity (gate cpu_raw), then cpuknown (Karl 11-19): PASS when every
             failure is in KNOWN_CPU_FAILS (exact test names, each with its reason) AND fails exactly as recorded
             (cuda_spill_guard: the same 7 VIOLATION lines; check_cuda_spills_unit: the `tools` import error); any other
             failure, or a listed one failing differently -> FAIL (named); a not-run entry: NOT-DECIDED -> INCOMPLETE.
             An entry is removed once upstream fixes it (cpuknown names a listed test that passes again)
  servetests the port's full serve suite (unittest discover on strata-r25p0216/serve, node first on PATH) against ITS OWN
             BASELINE FAILURES: the same suite of stock v0.2.16 (strata-v0216stock/terminal/serve) run the same way before it; every
             FAIL / ERROR of the port's run, by its EXACT test id ("method (module.Class.method)"), is also one of stock's
             (or its method in g17's KNOWN_SERVE_FAILS) -> PASS; a new one -> FAIL (named); either run without its "Ran N
             tests" line -> NOT-DECIDED (INCOMPLETE)
  keep_live / thinking_hold  serve/test_keep_live.py and serve/test_thinking_hold.py inside the port's run: >= 1 test of
             the module ran, none failed / erred, not every one skipped. The -v reading counts every test: a test with a
             docstring prints its id on one line and "<docstring> ... ok" on the next; a test's own output may come between
  node       INFO: node --check serve/web/app.js and the web / node tests ran
  CPU test failures do not stop the gap (the switch gap's rule, 11-10): they are named and the class is FAIL.
2 GPU UNIT TESTS (in the gap, before any server; each program run directly from the tests tree with both GPUs and a cap):
  ut_spec_verify_parity, ut_spec_proposal_parity, ut_patch_guard_test (its GGUF + MTP args), ut_gr_parity (--selftest),
  ut_prefill_fused_iq_test (--edge --no-timing: the default form, NOT --v2) - exit 0 PASS, 77 SKIP (-> INCOMPLETE), else
  FAIL (a cap = FAIL); ut_kv_host_dma_parity INFO only (KV host DMA stays pinned off)
3 EXACT7 at pin 2500, slots MATCHED (bringup/lib/exact7.sh; port0211_rules.py e7gate):
  e7_release  OFF vs ST 7/7 ("off = the release"; FIRST)
  guards      "strata patch guards: 6 checked, 0 off" in PH's x-math (stage 1's six: spec_exact side_mixer router_q8k
              qsa_split_attn draft_cum gr_fork) - judged only when no kernel stop came and the item finished
  e7_repeat   PH vs PH 7/7: the repeat is stored as THE PORT'S NEW REFERENCE (e7ref.json: both labels, the 7 output
              hashes, the slots, the engine sha) only when it PASSES
  e7_vs_x28h  INFO only: PH vs the daily's stored run g1311101804-x28h (the prompt path differs: upstream's own kernels)
  A pair whose slots are not MATCHED is NOT DECIDED (INCOMPLETE), never a FAIL (the 10-22 slot-pin rule); a run whose 7
  items do not all have an "output :" line is left out (rc_e7NAME); a pair runs only against a clean reference run.
4 LONG40 (Karl 11-18 item 4: upstream's own prompt kernels must pass the KL gate): pf_yardstick long40 on PH, env_pfy;
  kl2_p215 = work/r22/kernel_rule2.py and kl3_p215 = kernel_rule3.py (KL mean, p90, KL>1, top-1 AND the text NLL) against
  gap 8's references (ref; rounding references unfused, cpushare), as gate-0213. INFO: logits_vs_p028x (40 first-token logit
  files against gap 16's x28h)
5 COLD PROMPT TIME, B vs P, 16K / 128K / 200K tokens (cold_client.py: synthetic haystacks, no private data; a fresh test
  server per measurement, 3 passes in turned order per size: B P / P B / B P). Per start: the engine's prompt tok/s (read /
  read ms of the stats line) and the client's TTFT. A start counts when its start gates are clean, the request answered with
  its stats line and the read was cold (<= 64 tokens reused). Per size: change = mean(P) / mean(B) - 1 (TTFT: positive =
  P slower), noise = the largest of the two arms' half-ranges relative to B's mean, 2 standard errors of the difference
  (the pooled per-start sd) and a 1.0 % floor; the two arms' mean prompt token counts within 2 %.
    P AT LEAST AS FAST  prompt tok/s not below B's beyond noise AND TTFT not above B's beyond noise
    P SLOWER            prompt tok/s below beyond noise, or TTFT above beyond noise (named which)
    NOT DECIDED         fewer than 2 counted starts on a side, or the token counts differ
  The needle answers are INFO (a wrong one is named).
5b THE READ-BACK START PV (review 11-18: the ADAPT_FETCH-beside-the-helper commit ff896ffa9 checked live; UNCOUNTED, never
  timed; before the decode, inside the decode's reserve): one fresh server of PV, the seeded six; r24's policy read-back
  (work/r24/gaps/r24_rules.py, contract "policy"): its "strata serve: fetch verify: N admitted slots read back, D differ"
  lines, its "FETCH VERIFY ..." lines (a slot that differs, is also held by a helper, is not unique or is a pending copy's
  target), its "res check: W windows, M with mismatches" lines and its "res check: window ... / the read-back failed" lines.
    HOLDS        > 0 admitted slots read back, 0 differ, 0 FETCH VERIFY lines, 0 residency mismatches -> readback_PV PASS
    BROKEN       any difference -> readback_PV FAIL: STAGE 1 FAIL (correctness)
    NOT DECIDED  nothing read back (0 admitted slots), or the start left out / not run -> INCOMPLETE
6 DECODE, B vs P, 4 v 4 free-running starts (B1 P2 P3 B4 B5 P6 P7 B8) on the seeded six (confirm0213_rules.py's plan:
  think-s1, code-s1, W3-s1, R1-s1, R4-s1, R4-s2), THE ACCEPTANCE-ADJUSTED METRIC as r24_rules.py defines it (ADJ; 11-17,
  results/r24/BASE-DRIFT-1117.md): per start t = generated / windows and m = generated ms / windows over its engine runs (the
  stats lines); adjusted time = m - SLOPE x (t - the base's mean t); adjusted tok/s = 1000 x the base's mean t / the mean
  adjusted time; the speed rule on the adjusted times with noise = max(the larger half-range, 2 standard errors of the
  difference from the per-start sd - this comparison's pooled sd, at least the fit's 0.29 % residual -, the 0.3 % floor).
  THE TWO GUARDS (r24's): (1) acceptance - mean tokens per window, beyond 2 SE with the per-start sd at least 3.15 % ->
  NOT DECIDED (the trip selects luck; next: a raw-time comparison with more and longer requests); (2) the window-width mix -
  the mean window width at equal acceptance (width - 0.832 x (t - the base's mean t)), beyond 2 SE with sd at least
  0.33 % -> JUDGED ON RAW tok/s (the speed rule with a 1.6 % floor). THE WIDTH SOURCE: our engines print no "strata serve:
  windows (src):" lines (r24-diag's P1 group A); the mean window width is 1 + drafts / windows from the same stats lines,
  which equals the width lines' mean to 4 decimals in every stored r24 start that has both (the selftest checks it on the
  stored A3 / A3c / A3p / GBAL / FE starts, and that this gate's comparison reproduces r24_rules.compare_adjusted on GBAL).
  THE SLOPE RANGE (Karl 11-18, approved): the verdict must hold for every slope in 2.3-4.2 - computed at 2.3, 3.03 and 4.2;
  the decode decision at each slope is SLOWER (WORSE beyond noise) or NOT SLOWER (WITHIN NOISE or BETTER); the three agree
  -> that decision (the three-way words are reported beside it); they disagree -> NOT DECIDED. Raw tok/s is reported beside
  it, with this comparison's own pooled slope (a read-out). Fewer than 4 counted starts on a side -> NOT DECIDED.
    P AT LEAST AS FAST           NOT SLOWER at every slope (or, the width guard tripped, raw not WORSE)
    STOP AND REPORT (decode slower)   SLOWER at every slope (or, judged raw, raw WORSE) - Karl 11-18 item 5: the staging
                                 stops here; bisect v0.2.8 -> v0.2.16 or wait for upstream (Karl decides)
    NOT DECIDED                  the slopes disagree, the acceptance guard tripped, or too few starts
  The priors carry over from r24diag2 by Karl's 11-18 rule (keep the base's slope 3.03, require the verdict over 2.3-4.2);
  the OFF = UNCHANGED condition of r24 is NOT required here (a port's exact7 differs from P028x's by design). r24's net
  FLAG: adjusted BETTER at 3.03 with the implied net at P's own acceptance not positive (both guards ok) -> a FLAG line.
  admits_P (REQUIRED): each counted P decode start's "strata serve: fetch: N admissions in W windows" lines sum to N > 0 (the
  fetch tier exercised); a P start with 0 -> NOT DECIDED (INCOMPLETE). INFO: B's and P's admissions per window and their ratio.
  WORK PER REQUEST (INFO): per seeded request, B's and P's mean completion tokens, engine passes (the hold / wrap-up legs the
  client saw), continuation share and thinking limit - so different work (e.g. upstream's hold ending a pass elsewhere) shows.
7 THE END: the lock sweep, port_gap4.sh end (the daily back), a kernel check; then (CPU) startlines_P (P's first counted
  decode start: the stage-1 wanted lines - Q8_K doorbell, EXACT sampling, cumulative draft length, the cost gate - and
  port0211's unwanted ones), lost_answers (#3961's line in no counted P start's server log), lossless (patchtest.sh
  lossless on P with this gate's P engine-log slices), cont_P (the answer_room continuations in P's decode starts: >= 1,
  all resumed; work/r22/gap9_verdicts.py cont) - all REQUIRED.

START GATES (every server start; the gate-0213 rule): env_TAG (port0211_rules.py envcheck --ngpu 2 --pins), fenv_TAG (this
file's armenv: one engine of the arm's binary sha, the fetch and INSTR keys as configured in the engine and its server, the
parent server.py's --config), line_TAG (switch_rules.py startline: the fetch=2 start line; only when the start served),
fatal_TAG (no fatal GPU error / stall / engine restart / non-finite line): a FAIL = FAIL (named). foreign_ / void_ / swap_
(THE STANDING SWAP RULE, Karl 10-26 / 10-27, as work/ds41/tune/tunearm.sh applies it: an engine of this gate with VmSwap > 0,
or swap-ins in 5 samples in a row (2 s apart) while swap use is not falling adding up to >= 4 MB, or swap-outs in 5 samples
in a row adding up to >= 4 MB after the step's first swap-out episode (a new episode after >= 30 s without swap-outs; the
first one - a one-off push-out of other programs' idle pages - is logged only, info_swap_TAG) / rc_ / timeout_ / mem_
(MemAvailable < 12 GB on 2 polls in a row):
the start is LEFT OUT -> INCOMPLETE (named) when it was needed. THE KERNEL-ERROR STOP as gate-0213: every gate inside the
stop's window or of the step it names is "seen at the stop" (INCOMPLETE, stopped first), never a FAIL reason.

THE DECISION (verdict.txt: four lines; decision.txt / .json; result-line.txt). STAGE 1 IS NOT A CORRECTNESS PASS: it does not
run the sampled-distribution test (sq.py) or the speculative-path fixtures; Karl's plan puts both in stage 2, before any
switch (verdict.txt's line 4 says so). Line 1, in this order:
  STAGE 1 FAIL (named)                    a REQUIRED check failed (correctness or a test) - and, when it also holds,
                                          "- and STOP AND REPORT (decode slower)"
  STOP AND REPORT (decode slower)         the decode is slower beyond noise (Karl 11-18 item 5), whatever else is open
  STAGE 1 NOT DECIDED (named)             a REQUIRED check not run / not decided / left out, a stop (kernel error, the
                                          priority rule), or the decode NOT DECIDED
  STAGE 1 DONE - decode at least as fast  every REQUIRED check passed and the decode is P AT LEAST AS FAST
  Line 2: DECODE  P AT LEAST AS FAST / STOP AND REPORT (decode slower) / NOT DECIDED (as 6).
  PREFILL_V2 (Karl 11-18 item 4): DROP (upstream's prompt kernels pass the KL gate - kl2_p215 AND kl3_p215 PASS - and P is
  AT LEAST AS FAST at 16K, 128K and 200K) / PORT IT IN STAGE 2 (a KL FAIL or P SLOWER at a size, named) / NOT DECIDED.
  All three are proposals to Karl; nothing switches, nothing is ported or dropped by this gate.
NOT COVERED here: STAGE 2, BEFORE ANY SWITCH (Karl's plan): the sampled-distribution test (sq.py) and the speculative-path
fixtures; stage 2 or Karl's call: the served-output comparison, the live tool-call test, warm prompts, pictures, the mismatch
guard, fence4 on a served start, the q4 shape parity programs.

Subcommands (the driver calls them; Python: .venv/bin/python -I -B, nice 19):
  pins CONFIG                          PINS15 and the two keys
  armenv EXE CONFIG --sha S [--mock-env F]   the arm's engine as it serves
  servetests PORT_OUT STOCK_OUT        the serve suite against stock's failures
  namedtests OUT --module M            one test module inside a suite run
  startlines STARTLOG [SERVERLOG...]   the stage-1 wanted / unwanted start lines
  e7outs PROF LABEL / e7ref PROF LABEL REPEAT OUT --sha S   exact7's outputs present / the new reference
  window MINUTES                       Karl's working window AND weekday 07:00-18:00 for MINUTES from now (exit 0 / 2)
  decode OUTDIR / cold OUTDIR          the decode line / the cold-prompt lines
  readback OUTDIR [TAG]                the read-back start's line (default PV; print only: decide judges it)
  rules OUT / decide OUTDIR [--quiet] / selftest SCRATCH        (every gate subcommand also takes --gate --gates)
"""
from __future__ import annotations

import argparse
import contextlib
import copy
import datetime as dt
import hashlib
import importlib.util
import io
import json
import os
import re
import shutil
import statistics as stt
import subprocess
import sys
from pathlib import Path

sys.dont_write_bytecode = True
WS = Path("/home/USER/ai-speed-testing/strata-compare")
GD = WS / "work/r25/gate-0216s1"
RU = WS / "work/r23/port0211_rules.py"
SWR = WS / "work/r23/switch-gap/switch_rules.py"
R24 = WS / "work/r24/gaps/r24_rules.py"
CRF = WS / "work/r23/confirm-0213/confirm0213_rules.py"
MK = GD / "make_configs0216s1.py"
COLDC = GD / "cold_client.py"
WORKWIN = WS / "work/r24/schedule/workwin.py"
SRC_S1 = WS / "results/r25/port0216/r25-port0216-s1.json"
B_SHA = "153ce47d3ef0"
X28_LABEL = "g1311101804-x28h"
E7_ITEMS = ("x-math", "s-math", "x-code", "s-code", "x-p2000", "x-32k", "x-112k")
OUTPUT_RE = re.compile(r"^output\s*:", re.M)
GUARDS_RE = re.compile(r"strata patch guards: 6 checked, 0 off")
NEW_PINS = {"STRATA_KV_HOST_DMA": "0", "STRATA_MTP_BATCH_F16": "0", "STRATA_WINDOW_WARM": "0",
            "STRATA_TOOL_MARKUP_RETRY": "0",
            "STRATA_OOMD_PACER": "0"}   # (v0.2.16: TOOL_MARKUP_RETRY - the tool-markup retry vs our strict undeclared rule, stage 2; review 11-19: OOMD_PACER - page-cache drops, engine pauses)
ARG_PINS = {"--conversation-spill-mib": "0"}   # (v0.2.16: the conversation cache's SSD tier, on by default; an engine argument)
OWNQ_RE = re.compile(r"^STRATA_OWN_CPU_QUANT:BOOL=OFF$", re.M)
R_ADM = re.compile(r"strata serve: fetch: (\d+) admissions in (\d+) windows")                         # (r24_rules.py's)
R_FVERIFY = re.compile(r"^strata serve: fetch verify: (\d+) admitted slots read back, (\d+) differ", re.M)
R_FVBAD = re.compile(r"^strata serve: FETCH VERIFY ", re.M)
R_RESCHK = re.compile(r"strata serve: res check: (\d+) windows, (\d+) with mismatches")
R_RESBAD = re.compile(r"strata: res check: (?:the read-back failed|window \d+ layer)")
PV_TAG = "PV"
STAGE2_LINE = ("NOT A CORRECTNESS PASS: the sampled-distribution test (sq.py) and the speculative-path fixtures are stage 2, "
               "before any switch")
KEYS = {"drafting": "mtp", "user_args": ["--kv-resident", "32768"],
        "tool_markup_retry": False}   # (review 11-19: the config key, under any launcher, beside STRATA_TOOL_MARKUP_RETRY=0)
FETCH_KEYS = ("STRATA_ADAPT_FETCH", "STRATA_ADAPT_FETCH_VERIFY", "STRATA_ADAPT_CHECKRES", "STRATA_ADAPT_FETCH_MIN",
              "STRATA_ADAPT_FETCH_MARGIN")
INSTR = {"STRATA_DEBUG": "1", "STRATA_DECODE_TIMING": "1", "STRATA_SPEC_DEPTH": "1"}
UT_REQ = ("spec_verify_parity", "spec_proposal_parity", "patch_guard_test", "gr_parity", "prefill_fused_iq_test")
UT_INFO = ("kv_host_dma_parity",)
B_DEC, P_DEC = ("B1", "B4", "B5", "B8"), ("P2", "P3", "P6", "P7")
DEC_ORDER = ("B1", "P2", "P3", "B4", "B5", "P6", "P7", "B8")
SIZES = ("16k", "128k", "200k")
CP_PASSES = 3
SLOPES = (2.3, 3.03, 4.2)
MIN_DEC = 4
MIN_COLD = 2
COLD_FLOOR = 0.010
TOK_MATCH = 0.02
REQUIRED = ["build_p", "build_st", "build8", "buildopts", "testbins", "cfg", "pins", "pins_h", "fence4", "cpu_tests", "servetests",
            "keep_live", "thinking_hold"] + [f"ut_{x}" for x in UT_REQ] + [
            "e7_release", "guards", "e7_repeat", "env_pfy", "kl2_p215", "kl3_p215", "startlines_P", "lost_answers", "lossless",
            "cont_P"]
START_FAIL = ("env_", "fenv_", "line_", "fatal_")
START_VOID = ("foreign_", "void_", "swap_", "rc_", "timeout_", "mem_")
NO_ENGINE_RE = re.compile(r"no engine \S+ started in job")
STOP_KEYS = ("kstop", "kfail")
INFO_KEYS = ["kstop", "gapend", "e7_vs_x28h", "logits_vs_p028x", "node", "e7ref", "reqplan", "coldplan", "window", "ctestsplit",
             "priority_override", "lock_sweep", "ut_kv_host_dma_parity"]
INFO_NOTES = {"e7_vs_x28h": " [INFO by Karl's 11-18 plan: the port's prompt path is upstream's own kernels, so it is not "
                            "expected to match the daily's stored run]",
              "logits_vs_p028x": " [INFO: gap 16's x28h ran without U and on our prompt kernels]",
              "ut_kv_host_dma_parity": " [INFO: KV host DMA stays pinned off in stage 1]"}
GATE_TAG_RE = re.compile(r" \[g15 \d\d-\d\d \d\d:\d\d(?::\d\d)?\]$")
RULE_FILES = [GD / "gap-gate0216s1.sh", GD / "gate0216s1_rules.py", MK, COLDC, GD / "gate-start.sh", SWR, RU,
              WS / "work/r22/g17_rules.py", R24, CRF, WS / "work/r23/confirm-0213/confirm_client.py",
              WS / "work/r23/switch-gap/c2_client.py", WS / "work/r23/afetch-gap/afetch_rules.py",
              WS / "work/r23/basalt_rules.py", WS / "work/r23/basalt_fix_rules.py", WS / "work/r23/pr-afetch-gap/pr_rules.py",
              WS / "work/r23/sampled-qwen/sq.py", WS / "bringup/lib/exact7.sh", WS / "bringup/lib/run.sh",
              WS / "bringup/lib/with_server.sh", WS / "bringup/lib/srv.sh", WS / "bringup/lib/guard.py",
              WS / "bringup/lib/kcheck.sh", WS / "bringup/lib/p0_table.py", WS / "bringup/patchtest.sh",
              WS / "work/r22/pf_yardstick.py", WS / "work/r22/kernel_rule2.py", WS / "work/r22/kernel_rule3.py",
              WS / "work/r22/gap9_verdicts.py", WS / "work/r22/port_gap4.sh", WORKWIN,
              WS / "results/r25/port/build-r25p0216.sh", WS / "results/r25/port/build-v0216stock.sh",
              WS / "configs/P028x.json", SRC_S1, WS / "configs/x28h.json"]
_M = {}


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def ru():
    """port0211_rules.py (it imports g17_rules.py): e7gate / e7cmp / envcheck / lost / BASE_PRESENT / BASE_ABSENT"""
    if "ru" not in _M:
        _M["ru"] = load("port0211_rules_g15", RU)
    return _M["ru"]


def swr():
    if "swr" not in _M:
        _M["swr"] = load("switch_rules_g15", SWR)
    return _M["swr"]


def r24():
    """work/r24/gaps/r24_rules.py: ADJ, guard, beyond, own_slope, start_stats, compare_adjusted (read-only)"""
    if "r24" not in _M:
        _M["r24"] = load("r24_rules_g15", R24)
    return _M["r24"]


def mk():
    if "mk" not in _M:
        _M["mk"] = load("make_configs0216s1_g15", MK)
    return _M["mk"]


def pins15():
    return dict(swr().port_pins(), **NEW_PINS)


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


def read_jsonl(p):
    out = []
    for x in Path(p).read_text(errors="replace").splitlines() if Path(p).exists() else []:
        x = x.strip()
        if x:
            try:
                out.append(json.loads(x))
            except ValueError:
                pass
    return out


def is_info(k):
    return k in INFO_KEYS or k.startswith(("skip_", "start_", "pcie_", "info")) or k.endswith("_info")


def start_counts(g, tag):
    """(counts, why): a start counts when its env check PASSED and none of its start gates FAILed (gate-0213's left_out)"""
    st = lambda k: (g.get(k) or ("", ""))[0]   # noqa: E731
    bad = [f"{p}{tag}" for p in START_FAIL + START_VOID if st(f"{p}{tag}") == "FAIL"]
    if bad:
        return False, ", ".join(bad) + " FAIL"
    if st(f"env_{tag}") != "PASS":
        return False, f"env_{tag} {st(f'env_{tag}') or 'not written'}"
    return True, "ok"


# ------------------------------------------------------------------------------------------------ before the gap
def pin_problems(c):
    """([key problems], [pin problems]) of a config against KEYS and PINS15"""
    e = c.get("env", {})
    kb = [f"{k}={c.get(k)!r} (want {v!r})" for k, v in KEYS.items() if c.get(k) != v]   # (the keys first: the line is cut)
    pb = [f"{k}={e.get(k, 'unset')} (want {v})" for k, v in pins15().items() if e.get(k) != v]
    args = [str(x) for x in c.get("args", [])]
    for k, v in ARG_PINS.items():   # (v0.2.16) an engine argument pin: the flag present once, with this value
        got = [args[i + 1] if i + 1 < len(args) else None for i, x in enumerate(args) if x == k]
        if got != [v]:
            pb.append(f"{k} {got[0] if len(got) == 1 else ('unset' if not got else got)} (want {v})")
    return kb, pb


def cmd_pins(a):
    c = json.loads(Path(a.config).read_text())
    kb, pb = pin_problems(c)
    bad = kb + pb
    npin, nkey = len(pins15()) + len(ARG_PINS), len(KEYS)   # (review 11-18: the counts derived from the lists, pins and keys apart)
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
    """procs: [(pid, env, sha12, parent_argv, parent_env)] - switch_rules.py armenv_problems with the sha given and INSTR"""
    bad = []
    if len(procs) != 1:
        bad.append(f"{len(procs)} running engine(s) of {cfg['exe']} (want exactly 1: this arm's)")
    keys = FETCH_KEYS + tuple(INSTR)
    want = {k: v for k, v in cfg.get("env", {}).items() if k in keys}
    for pid, env, sha12, pargv, penv in procs:
        if sha12 != want_sha:
            bad.append(f"pid {pid}: binary sha256 {sha12} is not {want_sha}")
        for where, e in (("engine", env), ("server", penv)):
            bad += [f"{where} {k}={e.get(k, 'unset')} (want {v})" for k, v in want.items() if e.get(k) != v]
            bad += [f"{where} {k}={e[k]} set behind the config" for k in keys if k not in want and k in e]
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
    bad = armenv_problems(procs, cfg_path, cfg, a.sha)
    line = (f"ARM ENV OK: 1 engine, binary {a.sha}, the fetch and instrumentation keys as configured in the engine and its "
            "server, the parent server.py names the config" if not bad else
            "ARM ENV FAILED - this start is not the arm: " + "; ".join(bad))
    print(line)
    gate(a, "PASS" if not bad else "FAIL", line[:300])
    return 0 if not bad else 1


RESULT_RE = re.compile(r" \.\.\. (ok|FAIL|ERROR|skipped.*|expected failure|unexpected success)\s*$")
TESTID_RE = re.compile(r"^(test\w*) \(([\w.]+)\)(.*)$")


def suite_results(text):
    """[(test id, result)] of a unittest -v output, every test counted (review 11-18): the id line "method (dotted)" ends with
    " ... RESULT", or - a test with a docstring - the id stands alone and "<docstring> ... RESULT" follows; a test's own
    output may come between, any number of lines (the next line that ends with a result word, or is one, is its result)"""
    lines = text.splitlines()
    out = []
    for i, ln in enumerate(lines):
        m = TESTID_RE.match(ln)
        if not m:
            continue
        tid = f"{m.group(1)} ({m.group(2)})"
        r = RESULT_RE.search(m.group(3) or "")
        j = i + 1
        while r is None and j < len(lines):      # (up to the next test's id line or the summary: a test may print 100+ lines)
            if TESTID_RE.match(lines[j]) or lines[j].startswith(("=" * 20, "-" * 20)):
                break
            r = RESULT_RE.search(lines[j]) or (re.match(r"^(ok|FAIL|ERROR)\s*$", lines[j]))
            j += 1
        out.append((tid, r.group(1) if r else "?"))
    return out


def suite_fails(path):
    """(ran, {FAIL / ERROR exact test ids}, skipped) of a unittest -v output: the "FAIL: method (module.Class.method)" and
    "ERROR: ..." headers by their exact id (review 11-18: not the bare method name, which two classes can share)"""
    t = Path(path).read_text(errors="replace") if Path(path).exists() else ""
    ran = re.search(r"^Ran (\d+) tests?", t, re.M)
    bad = set(re.findall(r"^(?:FAIL|ERROR): (\S+ \([^)]*\))", t, re.M))
    m_sk = re.search(r"^(?:OK|FAILED) \((?:[^)]*?)skipped=(\d+)", t, re.M)
    return (int(ran.group(1)) if ran else None), bad, (int(m_sk.group(1)) if m_sk else 0)


def serve_baseline(port_out, stock_out):
    known = set(ru().KNOWN_SERVE_FAILS)
    pr, pb, ps = suite_fails(port_out)
    sr, sb, _ = suite_fails(stock_out)
    if pr is None or sr is None:
        return "NOT-DECIDED", (f"no 'Ran N tests' line in the {'port' if pr is None else 'stock'} run (not run, cut or crashed): "
                               f"port {pr} / stock {sr}")
    kn = {x for x in pb if x.split(" ", 1)[0] in known}
    new = sorted(pb - sb - kn)
    txt = (f"the port: {pr} tests, {len(pb)} failed or erred, {ps} skipped; stock v0.2.16: {sr} tests, {len(sb)} failed or erred"
           + (f"; the port's failures that stock also has: {', '.join(sorted(pb & sb))[:200]}" if pb & sb else "")
           + (f"; known: {', '.join(sorted(kn))[:160]}" if kn else "")
           + (f"; NEW (not stock's): {', '.join(new)[:300]}" if new else ""))
    return ("FAIL" if new else "PASS"), txt



# (Karl 11-19) the CPU ctest's KNOWN upstream failures - by exact test name, with the reason and the exact way each fails.
# Anything else failing, or one of these failing in any other way, still fails cpu_tests. Remove an entry once upstream fixes it.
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
    """cpu_tests from the raw parity (gate cpu_raw) and the known failures (Karl 11-19)"""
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
    # (review 11-19) parity says FAIL whenever a test failed, and then ignores not-run entries: known failures plus a test
    # that never ran must not read PASS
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

def cmd_servetests(a):
    s, t = serve_baseline(a.port_out, a.stock_out)
    print(f"servetests: {t} -> {s}")
    gate(a, s, t[:600])
    return 0


def named_status(path, module):
    t = Path(path).read_text(errors="replace") if Path(path).exists() else ""
    inmod = lambda tid: re.search(r"\((?:serve\.)?" + re.escape(module) + r"\.", tid) is not None   # noqa: E731
    rows = [(tid, r) for tid, r in suite_results(t) if inmod(tid)]
    bad = sorted({tid for tid in re.findall(r"^(?:FAIL|ERROR): (\S+ \([^)]*\))", t, re.M) if inmod(tid)}
                 | {tid for tid, r in rows if r in ("FAIL", "ERROR", "unexpected success")})
    skipped = sum(1 for _, r in rows if r.startswith("skipped"))
    unread = sum(1 for _, r in rows if r == "?")
    if not re.search(r"^Ran \d+ tests?", t, re.M):
        return "NOT-DECIDED", f"{module}: the suite did not finish (no 'Ran' line)"
    if not rows:
        return "NOT-DECIDED", f"{module}: no test of the module ran"
    if bad:
        return "FAIL", f"{module}: {len(rows)} tests, failed or erred: {', '.join(bad)[:240]}"
    if skipped == len(rows):
        return "NOT-DECIDED", f"{module}: all {len(rows)} tests skipped"
    return "PASS", (f"{module}: {len(rows)} tests, {skipped} skipped, none failed"
                    + (f" ({unread} whose result line could not be read)" if unread else ""))


def cmd_namedtests(a):
    s, t = named_status(a.out, a.module)
    print(f"{t} -> {s}")
    gate(a, s, t[:300])
    return 0


def present_s1():
    """stage 1's wanted start lines: port0211's BASE_PRESENT without PREFILL_V2's (not in stage 1)"""
    return [x for x in ru().BASE_PRESENT if "v2 kernels" not in x]


def cmd_startlines(a):
    txt = ""
    for f in [a.startlog] + list(a.serverlog or []):
        try:
            txt += Path(f).read_text(errors="replace")
        except OSError:
            pass
    want, nogo = present_s1(), list(ru().BASE_ABSENT)
    miss = [x for x in want if x not in txt]
    found = [x for x in nogo if x in txt]
    line = (f"{len(want) - len(miss)}/{len(want)} wanted lines" + (f" (missing: {'; '.join(miss)})" if miss else "")
            + (f"; UNWANTED: {'; '.join(found)}" if found else "; none of the unwanted lines"))
    ok = bool(txt) and not miss and not found
    print(line + (" -> PASS" if ok else " -> FAIL"))
    gate(a, "PASS" if ok else "FAIL", line if txt else "no start log")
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
    """THE PORT'S NEW EXACT7 REFERENCE (written only after e7_repeat PASSED): both labels, each item's output hash (equal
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
    ref = {"what": "the v0.2.16 port's exact7 reference (stage-1 gate, PH = the port's CLI form, pin 2500)", "label": a.label,
           "repeat": a.repeat, "engine_sha": a.sha, "config_sha": sha(a.config, 16) if a.config else None,
           "items": items, "slots": sorted(slots), "use": f"exact7.sh REF={a.label}"}
    Path(a.out).write_text(json.dumps(ref, indent=1) + "\n")
    line = f"the port's new exact7 reference: {a.label} (= {a.repeat}, 7/7), slots {sorted(slots)} -> {a.out}"
    print(line)
    gate(a, "INFO", line[:300])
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
    if os.environ.get("G15_NOW"):          # (tests and the mock only)
        now = dt.datetime.strptime(os.environ["G15_NOW"], "%Y-%m-%d %H:%M")
    ok, line = window_ok(a.minutes, now)
    print(line)
    gate(a, "INFO", line[:300])
    return 0 if ok else 2


# ------------------------------------------------------------------------------------------------ the decode line
def dec_rows(o, g, tags):
    """[{tag, tok_s, tpw, msw, width}] of the counted decode starts (r24 start_stats on OUTDIR/req/TAG/engine.out; the
    width = 1 + drafts / windows of the same stats lines), [left out]"""
    R = r24()
    rows, left = [], []
    for t in tags:
        ok, why = start_counts(g, t)
        st = R.start_stats(str(o), t) if ok else None
        if not st or not st.get("windows") or not st.get("gen_ms") or not st.get("gen"):
            left.append(f"{t} ({why if not ok else 'no engine stats'})")
            continue
        rows.append({"tag": t, "tok_s": st["tok_s"], "tpw": st["gen"] / st["windows"], "msw": st["gen_ms"] / st["windows"],
                     "width": 1.0 + st["drafts"] / st["windows"]})
    return rows, left


def adj_at(B, X, slope):
    """r24 compare_adjusted's adjusted part at SLOPE: (verdict, change of adjusted tok/s, noise (ms-relative), base, arm)"""
    R = r24()
    A = R.ADJ
    mean = lambda v: sum(v) / len(v)   # noqa: E731
    t0 = mean([r["tpw"] for r in B])
    ab = [r["msw"] - slope * (r["tpw"] - t0) for r in B]
    ax = [r["msw"] - slope * (r["tpw"] - t0) for r in X]
    _d, ch_ms, half = R.beyond(ab, ax, A["floor_adj"])
    _g, _c, se = R.guard(ab, ax, A["sd_adj"])
    noise = max(half, se)
    v = ("BETTER" if ch_ms < 0 else "WORSE") if abs(ch_ms) > noise else "WITHIN NOISE"
    tb, tx = 1000 * t0 / mean(ab), 1000 * t0 / mean(ax)
    return {"slope": slope, "verdict": v, "change": tx / tb - 1.0, "change_ms": ch_ms, "noise": noise, "base": tb, "arm": tx,
            "ref_tpw": t0}


def decode_line(o, g=None):
    """(decision, [lines], data) - the docstring's step 6"""
    R = r24()
    A = R.ADJ
    g = read_gates(o) if g is None else {k: v for k, v in g.items()}
    gs = {k: (v if isinstance(v, tuple) else (v, "")) for k, v in g.items()}
    B, lb = dec_rows(o, gs, B_DEC)
    X, lx = dec_rows(o, gs, P_DEC)
    lo = lb + lx
    head = "DECODE (Karl 11-18: the adjusted metric, 4 v 4, the verdict across slopes 2.3-4.2; stop if slower beyond noise)"
    if len(B) < MIN_DEC or len(X) < MIN_DEC:
        return "NOT DECIDED", [f"{head}: NOT DECIDED - {len(B)} B / {len(X)} P counted starts (want {MIN_DEC} a side); left out: "
                               f"{', '.join(lo) or 'none'}"], {"n": (len(B), len(X)), "left": lo}
    mean = lambda v: sum(v) / len(v)   # noqa: E731
    rb, rx = [r["tok_s"] for r in B], [r["tok_s"] for r in X]
    r_d, r_ch, r_noise = R.beyond(rb, rx, A["floor_raw"])
    r_v = ("BETTER" if r_ch > 0 else "WORSE") if r_d else "WITHIN NOISE"
    t0 = mean([r["tpw"] for r in B])
    a_d, a_ch, a_thr = R.guard([r["tpw"] for r in B], [r["tpw"] for r in X], A["sd_tpw"])
    g1 = (f"tokens/window {t0:.3f} v {mean([r['tpw'] for r in X]):.3f} ({100 * a_ch:+.2f} %, limit {100 * a_thr:.2f} %) "
          f"{'DIFFERS' if a_d else 'ok'}")
    wa = lambda r: r["width"] - A["wslope"] * (r["tpw"] - t0)   # noqa: E731
    w_d, w_ch, w_thr = R.guard([wa(r) for r in B], [wa(r) for r in X], A["sd_wres"])
    g2 = (f"mean window width (1 + drafts / windows) {mean([r['width'] for r in B]):.3f} v {mean([r['width'] for r in X]):.3f}, "
          f"at equal acceptance {100 * w_ch:+.2f} % (limit {100 * w_thr:.2f} %) {'DIFFERS' if w_d else 'ok'}")
    per = [adj_at(B, X, s) for s in SLOPES]
    own = R.own_slope(B, X)
    at = {p["slope"]: p for p in per}
    net = at[3.03]["change"] + A["elast"] * a_ch
    slopes_txt = "; ".join(f"slope {p['slope']:.2f}: {p['base']:.2f} -> {p['arm']:.2f} ({100 * p['change']:+.2f} %, noise "
                           f"{100 * p['noise']:.2f} %) {p['verdict']}" for p in per)
    raw_txt = f"raw tok/s {mean(rb):.2f} -> {mean(rx):.2f} ({100 * r_ch:+.2f} %, noise {100 * r_noise:.2f} %) {r_v}"
    # r24's net FLAG (compare_adjusted): adjusted BETTER (at r24's slope 3.03) but the implied net at P's own acceptance not
    # positive, both guards ok - an acceptance loss the guard did not catch would cancel the gain
    flag = ("FLAG: adjusted BETTER but the net is not positive (an acceptance loss the guard did not catch would cancel it)"
            if at[3.03]["verdict"] == "BETTER" and net <= 0 and not (a_d or w_d) else "")
    cls = {p["slope"]: ("SLOWER" if p["verdict"] == "WORSE" else "NOT SLOWER") for p in per}
    if a_d:
        dv, judged = "NOT DECIDED", ("the acceptance guard tripped - these starts' acceptance differs beyond its noise; raw "
                                     "tok/s from them carries that luck and decides nothing. Next: a raw-time comparison with "
                                     "more and longer requests per start (r24's rule)")
    elif w_d:
        dv = "STOP AND REPORT (decode slower)" if r_v == "WORSE" else "P AT LEAST AS FAST"
        judged = "JUDGED ON RAW tok/s: the window-width guard tripped (the 4 v 4 raw method resolves about 3.7 %)"
    elif len(set(cls.values())) == 1:
        dv = "STOP AND REPORT (decode slower)" if cls[3.03] == "SLOWER" else "P AT LEAST AS FAST"
        judged = (f"judged on the acceptance-adjusted time (both guards ok); {cls[3.03]} at every slope 2.3 / 3.03 / 4.2"
                  + ("" if len({p['verdict'] for p in per}) == 1 else
                     f" (the words differ: {', '.join(p['verdict'] for p in per)} - the decision is the same at each)"))
    else:
        dv, judged = "NOT DECIDED", ("the verdict depends on the slope: " + ", ".join(f"{s:.2f} {c}" for s, c in cls.items())
                                     + " - Karl 11-18: it must hold for every slope in 2.3-4.2")
    lines = [f"{head}: {dv} - {judged}",
             f"  adjusted (at the base's {t0:.3f} tokens/window): {slopes_txt}; this comparison's own pooled slope "
             + (f"{own:.2f}" if own is not None else "not computable") + " (a read-out)",
             f"  {raw_txt}; guards: {g1}; {g2}; implied net at P's own acceptance (slope 3.03) {100 * net:+.2f} %"
             + (f" - {flag}" if flag else ""),
             f"  starts: " + ", ".join(f"{r['tag']} {r['tok_s']:.2f} tok/s, {r['tpw']:.3f} tok/window, {r['msw']:.3f} ms/window, "
                                       f"width {r['width']:.3f}" for r in B + X) + (f"; left out: {', '.join(lo)}" if lo else "")]
    if dv.startswith("STOP"):
        lines.append("  NEXT (Karl 11-18 item 5): STOP AND REPORT - the staging stops here; bisect v0.2.8 -> v0.2.16 or wait for "
                     "upstream (Karl decides). Nothing switches.")
    return dv, lines, {"per_slope": per, "raw": {"verdict": r_v, "change": r_ch, "noise": r_noise}, "guards":
                       {"acceptance": g1, "width": g2, "tripped": [n for n, d in (("acceptance", a_d), ("width", w_d)) if d]},
                       "own_slope": own, "net": net, "flag": flag, "n": (len(B), len(X)), "left": lo,
                       "starts": {r["tag"]: r for r in B + X}}


def cmd_decode(a):
    _, lines, _ = decode_line(a.outdir)
    print("\n".join(lines))
    return 0


def englog_text(o, tag):
    p = Path(o) / "englog" / f"{tag}.englog"
    return p.read_text(errors="replace") if p.exists() else ""


def admissions(o, g):
    """(PASS / NOT-DECIDED, line): every counted P decode start's 'fetch: N admissions in W windows' lines sum to N > 0;
    B's and P's admissions per window and their ratio as INFO"""
    gs = {k: (v if isinstance(v, tuple) else (v, "")) for k, v in g.items()}
    per = {}
    for t in B_DEC + P_DEC:
        if not start_counts(gs, t)[0]:
            continue
        m = R_ADM.findall(englog_text(o, t))
        per[t] = (sum(int(a) for a, _ in m), sum(int(w) for _, w in m))
    bp = {t: v for t, v in per.items() if t in P_DEC}
    zero = [t for t, (a, _) in bp.items() if a == 0]
    rate = lambda d: (sum(a for a, _ in d.values()) / max(1, sum(w for _, w in d.values()))) if d else None   # noqa: E731
    rb, rp = rate({t: v for t, v in per.items() if t in B_DEC}), rate(bp)
    info = (f"admissions per window B {rb:.3f} v P {rp:.3f}" + (f" (P / B {rp / rb:.2f}, INFO)" if rb else " (INFO)")
            if rb is not None and rp is not None else "admissions per window: not both arms counted")
    txt = "; ".join(f"{t} {a} in {w} windows" for t, (a, w) in per.items())
    if not bp:
        return "NOT-DECIDED", f"admits_P: no counted P decode start; {info}"
    if zero:
        return "NOT-DECIDED", f"admits_P: {', '.join(zero)} admitted nothing (the fetch tier unexercised); {info}; {txt}"
    return "PASS", f"admits_P: every counted P decode start admitted (the fetch tier exercised); {info}; {txt}"


def readback(o, g, tag=PV_TAG):
    """(HOLDS / BROKEN / NOT DECIDED, line): r24_rules.py's policy read-back on the uncounted start TAG's engine-log slice"""
    gs = {k: (v if isinstance(v, tuple) else (v, "")) for k, v in g.items()}
    ok, why = start_counts(gs, tag)
    txt = englog_text(o, tag)
    if not ok:
        return "NOT DECIDED", f"the read-back start {tag}: {why}"
    if not txt:
        return "NOT DECIDED", f"the read-back start {tag}: no engine-log slice"
    fv = [tuple(map(int, m)) for m in R_FVERIFY.findall(txt)]
    rc = [tuple(map(int, m)) for m in R_RESCHK.findall(txt)]
    nfvbad, nresbad = len(R_FVBAD.findall(txt)), len(R_RESBAD.findall(txt))
    rb = max((x[0] for x in fv), default=0)          # (the counters are cumulative: the last line holds the start's totals)
    bad = sum(x[1] for x in fv) + nfvbad + nresbad + sum(x[1] for x in rc)
    first = R_FVBAD.search(txt) or R_RESBAD.search(txt)
    if bad:
        return "BROKEN", (f"the read-back ({tag}): {bad} differing slot(s) / FETCH VERIFY / residency mismatch line(s)"
                          + (f" - first: {txt[first.start():first.start() + 140].splitlines()[0]}" if first else ""))
    if rb == 0:
        return "NOT DECIDED", f"the read-back ({tag}) read back 0 admitted slots (nothing admitted: unexercised)"
    # (re-review LOW, 11-18) the engine's counter is of admissions CHECKED: ff896ffa9 counts a slot before it skips one evicted again
    # before its check, so the number is an upper bound on the slots actually compared
    return "HOLDS", (f"the read-back ({tag}): {rb} admissions checked (an upper bound on the slots compared: one evicted again "
                     f"before its check is counted too), 0 differ, 0 FETCH VERIFY lines, 0 residency "
                     f"mismatches ({max((x[0] for x in rc), default=0)} windows checked)")


def cmd_readback(a):
    v, line = readback(a.outdir, read_gates(a.outdir), a.tag)
    print(f"{line} -> {v}")
    return 0


def work_line(o, g):
    """INFO: per seeded request, B's and P's mean completion tokens, engine passes (the legs the client saw: the hold /
    wrap-up passes), continuation share and thinking limit, over the counted decode starts"""
    gs = {k: (v if isinstance(v, tuple) else (v, "")) for k, v in g.items()}
    agg = {}
    for arm, tags in (("B", B_DEC), ("P", P_DEC)):
        for t in tags:
            if not start_counts(gs, t)[0]:
                continue
            for r in read_jsonl(Path(o) / "req" / t / "rec.jsonl"):
                d = agg.setdefault(r.get("name"), {}).setdefault(arm, {"tok": [], "runs": [], "cont": [], "lim": set()})
                if r.get("completion_tokens") is not None:
                    d["tok"].append(r["completion_tokens"])
                if r.get("eng_runs_seen") is not None:
                    d["runs"].append(r["eng_runs_seen"])
                d["cont"].append(bool(r.get("continuation")))
                d["lim"].add(r.get("think_limit"))
    if not agg:
        return "WORK PER REQUEST (INFO, B v P): no counted decode start's records"
    m = lambda v: f"{sum(v) / len(v):.0f}" if v else "-"   # noqa: E731
    f = lambda v: f"{sum(v) / len(v):.2f}" if v else "-"   # noqa: E731
    j = lambda s: "/".join(str(v) for v in sorted(s, key=str)) or "-"   # noqa: E731
    parts = []
    for n, d in agg.items():
        b, x = d.get("B", {}), d.get("P", {})
        parts.append(f"{n}: tokens {m(b.get('tok', []))} v {m(x.get('tok', []))}, passes {f(b.get('runs', []))} v "
                     f"{f(x.get('runs', []))}, continued {f(b.get('cont', []))} v {f(x.get('cont', []))}, think limit "
                     f"{j(b.get('lim', set()))} v {j(x.get('lim', set()))}")
    return "WORK PER REQUEST (INFO, B v P, means over the counted starts): " + "; ".join(parts)


# ------------------------------------------------------------------------------------------------ the cold prompts
def cold_tags(size, arm):
    return [f"c{size[:-1]}{arm}{k}" for k in range(1, CP_PASSES + 1)]


def cold_order():
    """the starts in gap order: per pass k, per size, B P (k odd) / P B (k even)"""
    out = []
    for k in range(1, CP_PASSES + 1):
        for s in SIZES:
            for arm in (("B", "P") if k % 2 else ("P", "B")):
                out.append((f"c{s[:-1]}{arm}{k}", s, arm))
    return out


def rel_noise(b, x, floor):
    """max(the larger half-range relative to mean(B), 2 SE of the difference from the pooled per-start sd, FLOOR)"""
    R = r24()
    mb = sum(b) / len(b)
    half = max((max(b) - min(b)) / 2 / mb, (max(x) - min(x)) / 2 / mb)
    _g, _c, se = R.guard(b, x, 0.0)
    return max(half, se, floor)


def cold_size(o, g, size):
    rows = {}
    left = []
    for arm in ("B", "P"):
        rows[arm] = []
        for t in cold_tags(size, arm):
            ok, why = start_counts(g, t)
            rec = (read_jsonl(Path(o) / "cold" / t / "rec.jsonl") or [None])[0] if ok else None
            if not ok:
                left.append(f"{t} ({why})")
            elif not rec or rec.get("finish") == "error" or not rec.get("prompt_tok_s") or rec.get("ttft_s") is None:
                left.append(f"{t} (no answer / stats line / TTFT)")
            elif not rec.get("cold"):
                left.append(f"{t} (not cold: {(rec.get('eng') or {}).get('reused')} tokens reused)")
            else:
                rows[arm].append(rec)
    B, X = rows["B"], rows["P"]
    head = f"PROMPT {size} (cold, B vs P)"
    if len(B) < MIN_COLD or len(X) < MIN_COLD:
        return "NOT DECIDED", f"{head}: NOT DECIDED - {len(B)} B / {len(X)} P counted starts (want {MIN_COLD} a side); left out: {', '.join(left) or 'none'}", {}
    mean = lambda v: sum(v) / len(v)   # noqa: E731
    tb, tx = [r["eng"]["prompt"] for r in B], [r["eng"]["prompt"] for r in X]
    if abs(mean(tx) / mean(tb) - 1) > TOK_MATCH:
        return "NOT DECIDED", f"{head}: NOT DECIDED - not the same work: prompt tokens B {mean(tb):.0f} vs P {mean(tx):.0f}", {}
    rb, rx = [r["prompt_tok_s"] for r in B], [r["prompt_tok_s"] for r in X]
    fb, fx = [r["ttft_s"] for r in B], [r["ttft_s"] for r in X]
    rc, rn = mean(rx) / mean(rb) - 1, rel_noise(rb, rx, COLD_FLOOR)
    fc, fn = mean(fx) / mean(fb) - 1, rel_noise(fb, fx, COLD_FLOOR)
    slow = [w for w, d in (("prompt tok/s", rc < -rn), ("TTFT", fc > fn)) if d]
    v = "P SLOWER" if slow else "P AT LEAST AS FAST"
    wrong = [r for r in B + X if not r.get("answer_ok")]
    line = (f"{head}: {v}{' (' + ', '.join(slow) + ' beyond noise)' if slow else ''} - prompt tok/s (engine) B {mean(rb):,.0f} -> P "
            f"{mean(rx):,.0f} ({100 * rc:+.2f} %, noise {100 * rn:.2f} %); TTFT B {mean(fb):.2f} -> P {mean(fx):.2f} s "
            f"({100 * fc:+.2f} %, noise {100 * fn:.2f} %); {len(B)} v {len(X)} starts, {mean(tb):,.0f} prompt tokens"
            + (f"; left out: {', '.join(left)}" if left else "")
            + (f"; (info) the needle answer wrong in {len(wrong)} start(s)" if wrong else "; (info) every needle answer right"))
    return v, line, {"rate": rc, "rate_noise": rn, "ttft": fc, "ttft_noise": fn, "n": (len(B), len(X))}


def cold_lines(o, g=None):
    g = read_gates(o) if g is None else g
    out = {s: cold_size(o, g, s) for s in SIZES}
    return out


def cmd_cold(a):
    for s, (v, line, _) in cold_lines(a.outdir).items():
        print(line)
    return 0


def prefill_v2(g, cold):
    s = lambda k: (g.get(k) or ("MISSING", ""))[0]   # noqa: E731
    kl = {k: s(k) for k in ("kl2_p215", "kl3_p215")}
    slow = [x for x, (v, _, _) in cold.items() if v == "P SLOWER"]
    und = [x for x, (v, _, _) in cold.items() if v == "NOT DECIDED"]
    if "FAIL" in kl.values() or slow:
        why = ([f"{k} FAIL" for k, v in kl.items() if v == "FAIL"] + [f"P slower at {x}" for x in slow])
        return "PORT IT IN STAGE 2", "; ".join(why)
    if all(v == "PASS" for v in kl.values()) and not und:
        return "DROP", "upstream's prompt kernels pass the KL gate (kl2 + kl3) and P is at least as fast at 16K, 128K and 200K"
    why = [f"{k} {v}" for k, v in kl.items() if v != "PASS"] + [f"{x} not decided" for x in und]
    return "NOT DECIDED", "; ".join(why)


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
    """the step a gate belongs to: fatal_P2 -> P2, env_c16B1 -> c16B1, env_p215a_e7 -> e7p215a, ut_gr_parity -> ut"""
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
    """-> (base, names, lines, decode verdict, prefill_v2, result line, json)"""
    o = Path(o)
    g = read_gates(o)
    s = lambda k: g.get(k, ("MISSING", ""))[0]   # noqa: E731
    out, reasons, missing, flags = [], [], [], []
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
            missing.append(f"{k} ({s(k)}: {g[k][1][:120]})")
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
    dv, dl, dd = decode_line(o, g)
    cold = cold_lines(o, g)
    pv, pwhy = prefill_v2(g, cold)
    rbv, rbl = readback(o, g)            # (review 11-18: ADAPT_FETCH beside the helper, ff896ffa9 - computed, like a gate)
    adv, adl = admissions(o, g)
    if rbv == "BROKEN":
        reasons.append(("readback_PV", f"readback_PV: FAIL (correctness) - {rbl}"[:300]))
    elif rbv != "HOLDS":
        missing.append(f"readback_PV ({rbl[:140]})")
    if adv != "PASS":
        missing.append(f"admits_P ({adl[:140]})")
    if dd.get("flag"):
        flags.append(f"decode: {dd['flag']}")
    checks = "FAIL" if reasons else "INCOMPLETE" if (missing or stopped) else "PASS"
    names = ([k for k, _ in reasons] if checks == "FAIL" else
             (["stopped"] if stopped else []) + [m.split(" (")[0] for m in missing] if checks == "INCOMPLETE" else [])
    also = " - and the gap was STOPPED (see the STOPPED line)" if stopped and checks == "FAIL" else ""
    nm = f" ({', '.join(dict.fromkeys(names))})" if names else ""
    slow = dv.startswith("STOP")
    if checks == "FAIL":     # (review 11-18: the line says what stage 1 is - never "PASS", which read as a correctness pass)
        stage = f"STAGE 1 FAIL{nm}" + (" - and STOP AND REPORT (decode slower)" if slow else "") + also
    elif slow:
        stage = "STOP AND REPORT (decode slower)" + (f" - and not decided:{nm}" if names else "")
    elif checks == "INCOMPLETE" or dv == "NOT DECIDED":
        stage = f"STAGE 1 NOT DECIDED ({', '.join(dict.fromkeys(names + (['decode'] if dv == 'NOT DECIDED' else [])))})"
    else:
        stage = "STAGE 1 DONE - decode at least as fast"
    head = [f"v0.2.16 PORT STAGE-1 GATE (work/r25/gate-0216s1/gap-gate0216s1.sh; rules gate0216s1_rules.py, frozen {rsha}): "
            "the stage-1 port (engine-r25p0216: upstream's own no-MMQ prompt kernels, the ggml-cpu pool (OWN_CPU_QUANT off), KV "
            "host DMA, MTP batch F16 and the window warm pinned off) against stock v0.2.16 (exact7) and the daily (decode, cold "
            "prompts); measurements only, nothing switches",
            f"VERDICT: {stage}",
            STAGE2_LINE,
            dl[0],
            f"PREFILL_V2 (Karl 11-18 item 4): {pv} - {pwhy}",
            f"ADAPT_FETCH BESIDE THE HELPER (ff896ffa9, the read-back start {PV_TAG}): {rbv} - {rbl}",
            f"FETCH ADMISSIONS (each counted P decode start must admit): {adv} - {adl}"]
    head += [f"STOPPED: {x}; the daily was brought back (see result.txt)" for x in stopped]
    body = dl[1:] + [v[1] for v in cold.values()]
    e7 = {k: s(k) for k in ("e7_release", "e7_repeat", "e7_vs_x28h")}
    body.append(f"exact7 (pin 2500): off = the release {e7['e7_release']}; the port repeats itself {e7['e7_repeat']}"
                + ("; the repeat is THE PORT'S NEW REFERENCE (e7ref.json)" if e7["e7_repeat"] == "PASS" and "e7ref" in g else "")
                + f"; vs the daily's stored x28h (INFO): {g.get('e7_vs_x28h', ('not run', ''))[1][:120] or e7['e7_vs_x28h']}")
    body.append(f"KL on long40 (PH, upstream's prompt kernels): kl2 {s('kl2_p215')}, kl3 (with NLL) {s('kl3_p215')}")
    body.append(f"  (info) {work_line(o, g)}"[:1600])
    body.append(f"STAGE-1 CHECKS (the CPU / GPU tests, exactness, KL, the start checks, the read-back - NOT the full correctness "
                f"gate): {checks}")
    body += [f"  - {r}" for _, r in reasons] + [f"  - not run / not decided / left out: {m}" for m in missing]
    for k in INFO_KEYS:
        if k in g:
            body.append((f"  (info) {k}: {g[k][0]} {g[k][1]}"[:560] + INFO_NOTES.get(k, ""))[:700])
    for k in sorted(g):
        if k.startswith(("pcie_", "skip_", "info_swap_")):
            body.append(f"  (info) {k}: {g[k][1][:160]}")
    body += [f"FLAG {f}" for f in flags]
    body.append("NOT COVERED here - STAGE 2, BEFORE ANY SWITCH: the sampled-distribution test (sq.py) and the speculative-path "
                "fixtures; stage 2 or Karl's call: the served-output comparison, the live tool-call test, warm prompts, pictures, "
                "the mismatch guard, the q4 shape parity programs.")
    nxt = ("STOP AND REPORT (decode slower): stage 2 does not start (Karl 11-18 item 5)" if slow else
           "a proposal: stage 2 may start on Karl's OK (the sampled-distribution test and the speculative-path fixtures come "
           "there, before any switch)" if stage.startswith("STAGE 1 DONE") else
           "Karl decides (see the lines above)")
    body.append(f"NEXT: {nxt}. Nothing switches (8080 stays the daily); every line here is a proposal to Karl.")
    rl = f"{stage} | DECODE {dv} | PREFILL_V2 {pv}"
    res = {"rules_sha": rsha, "stage1": stage, "checks": checks, "names": names, "reasons": [r for _, r in reasons],
           "missing": missing, "stopped": stopped, "seen_at_the_stop": seen_stop,
           "decode": {"verdict": dv, **{k: v for k, v in dd.items() if k != "starts"}},
           "cold": {x: {"verdict": v[0], **v[2]} for x, v in cold.items()}, "prefill_v2": {"verdict": pv, "why": pwhy},
           "readback": {"verdict": rbv, "why": rbl}, "admissions": {"verdict": adv, "why": adl},
           "flags": flags, "result_line": rl, "stage2": STAGE2_LINE}
    return checks, names, head + body, dv, pv, rl, res


def cmd_decide(a):
    o = Path(a.outdir)
    checks, names, lines, dv, pv, rl, res = decide(o)
    txt = "\n".join(lines) + "\n"
    (o / "decision.txt").write_text(txt)
    (o / "decision.json").write_text(json.dumps(res, indent=1, default=str) + "\n")
    (o / "verdict.txt").write_text("\n".join(rl.split(" | ") + [STAGE2_LINE]) + "\n")
    (o / "result-line.txt").write_text(rl + "\n")
    if not a.quiet:
        print(txt, end="")
    return 0


# ------------------------------------------------------------------------------------------------ selftest
def fake_start(o, tag, tpw, f=1.0, wd=0.0, runs=6, slope_true=3.03, delta=0.0):
    """a synthetic decode start in the real stats-line form (OUTDIR/req/TAG/engine.out): RUNS requests at TPW tokens per
    window; ms per window = (10.38 + SLOPE_TRUE x tpw) x F + DELTA; the mean width = 4.3745 + 0.832 x (tpw - 3.5118) + WD,
    written as drafts = (width - 1) x windows"""
    p = Path(o, "req", tag)
    p.mkdir(parents=True, exist_ok=True)
    lines = []
    for k in range(runs):
        w = 400 + 7 * k
        gen = round(tpw * w)
        msw = (10.38 + slope_true * gen / w) * f + delta
        width = 4.3745 + 0.832 * (gen / w - 3.5118) + wd
        dr = round((width - 1) * w)
        lines.append(f"strata serve: prompt 137 tokens = 0 reused + 137 read in 500 ms (274.0 tok/s), {gen} generated in "
                     f"{round(msw * w)} ms (160.0 tok/s), drafts accepted {gen - w} of {dr}, 1 checkpoints, {w} windows, "
                     f"{dr / w:.2f} drafts per window")
    (p / "engine.out").write_text("\n".join(lines) + "\n")


def fake_cold(o, tag, size, rate, ttft, tokens=None, cold=True, ok=True):
    p = Path(o, "cold", tag)
    p.mkdir(parents=True, exist_ok=True)
    n = tokens or {"16k": 16100, "128k": 128400, "200k": 200300}[size]
    rec = {"name": f"cold-{size}", "size": size, "finish": "stop" if ok else "error", "ttft_s": ttft,
           "eng": {"prompt": n, "reused": 0 if cold else 4000, "read": n, "read_ms": round(1000 * n / rate)},
           "prompt_tok_s": rate if ok else None, "cold": cold, "answer_ok": True}
    (p / "rec.jsonl").write_text(json.dumps(rec) + "\n")


def selftest(scratch):
    root = Path(scratch)
    shutil.rmtree(root, ignore_errors=True)
    root.mkdir(parents=True)
    R, U = r24(), ru()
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

    # 1. THE WIDTH SOURCE on stored r24 starts: 1 + drafts / windows = the 'windows (src)' lines' mean width
    nboth, worst = 0, 0.0
    for gname in ("A3", "A3c", "A3p", "GBAL", "FE"):
        d = WS / "results/r24/gaps" / gname
        for t in sorted(x.name for x in (d / "req").iterdir() if x.is_dir()) if (d / "req").is_dir() else []:
            st = R.start_stats(str(d), t)
            h = R.width_mix(str(d), t)
            if not st or not h or sum(h.values()) != st["windows"]:
                continue
            wl = sum(k * v for k, v in h.items()) / sum(h.values())
            worst = max(worst, abs(wl - (1 + st["drafts"] / st["windows"])))
            nboth += 1
    check(f"width: 1 + drafts / windows = the width lines' mean in all {nboth} stored r24 starts that have both "
          f"(largest difference {worst:.2e})", nboth >= 40 and worst < 1e-9, (nboth, worst))
    # 2. this gate's comparison at slope 3.03 reproduces r24_rules.compare_adjusted on GBAL's stored base vs L starts
    gb = WS / "results/r24/gaps/GBAL"
    tb, tx = ["FB1", "FB2", "FB3", "FB4"], ["FL1", "FL2", "FL3", "FL4"]
    gg = {f"env_{t}": "PASS" for t in tb + tx}
    ref = R.compare_adjusted(str(gb), gg, {"metric": "adj_tok_s", "base_tags": tb, "arm_tags": tx}, 4)
    B, _ = dec_rows(gb, {k: (v, "") for k, v in gg.items()}, tb)
    X, _ = dec_rows(gb, {k: (v, "") for k, v in gg.items()}, tx)
    mine = adj_at(B, X, 3.03)
    check(f"GBAL FB vs FL (stored): adjusted {mine['base']:.3f} -> {mine['arm']:.3f} ({100 * mine['change']:+.3f} %, "
          f"{mine['verdict']}) = r24's compare_adjusted ({ref['adjusted']['base']:.3f} -> {ref['adjusted']['arm']:.3f}, "
          f"{ref['adjusted']['verdict']})", abs(mine["base"] - ref["adjusted"]["base"]) < 1e-9
          and abs(mine["arm"] - ref["adjusted"]["arm"]) < 1e-9 and abs(mine["noise"] - ref["adjusted"]["noise"]) < 1e-12
          and mine["verdict"] == ref["adjusted"]["verdict"], (mine, ref.get("adjusted")))
    wg = {r["tag"]: r["width"] for r in B + X}
    check("... and the widths it uses equal r24's width-line widths there", all(abs(wg[t] - ref["starts"][t]["width"]) < 1e-9
                                                                              for t in tb + tx), (wg, ref.get("starts")))
    # 3. the decode line on synthetic starts (the real stats-line form)
    def dec_dir(name, b_args, p_args, left=()):
        o = root / name
        for i, t in enumerate(B_DEC):
            fake_start(o, t, **b_args[i])
        for i, t in enumerate(P_DEC):
            fake_start(o, t, **p_args[i])
        g = {f"env_{t}": ("PASS", "") for t in B_DEC + P_DEC}
        for t in left:
            g[f"swap_{t}"] = ("FAIL", "synthetic")
        return o, g
    eq = [dict(tpw=x) for x in (3.50, 3.52, 3.48, 3.51)]
    o, g = dec_dir("d-same", eq, eq)
    dv, dl, dd = decode_line(o, g)
    check("decode: P = B -> P AT LEAST AS FAST, WITHIN NOISE at 2.3 / 3.03 / 4.2, raw beside it",
          dv == "P AT LEAST AS FAST" and [p["verdict"] for p in dd["per_slope"]] == ["WITHIN NOISE"] * 3 and "raw tok/s" in dl[2], dl)
    o, g = dec_dir("d-slow", eq, [dict(x, f=1.02) for x in eq])
    dv, dl, dd = decode_line(o, g)
    check("decode: P 2 % slower per window -> STOP AND REPORT (decode slower) at every slope, the NEXT line",
          dv == "STOP AND REPORT (decode slower)" and all(p["verdict"] == "WORSE" for p in dd["per_slope"])
          and any("NEXT (Karl 11-18 item 5)" in x for x in dl), dl)
    o, g = dec_dir("d-fast", eq, [dict(x, f=0.98) for x in eq])
    dv, dl, dd = decode_line(o, g)
    check("decode: P 2 % faster -> P AT LEAST AS FAST (BETTER at every slope)", dv == "P AT LEAST AS FAST"
          and all(p["verdict"] == "BETTER" for p in dd["per_slope"]), dl)
    bb = [dict(tpw=3.50)] * 4
    o, g = dec_dir("d-slope", bb, [dict(tpw=3.55, delta=0.07)] * 4)
    dv, dl, dd = decode_line(o, g)
    check("decode: P's acceptance +1.4 % (inside the guard) with +0.07 ms a window -> WORSE at 2.3, within noise at 3.03 / "
          "4.2 -> NOT DECIDED (the verdict depends on the slope)", dv == "NOT DECIDED" and "depends on the slope" in dl[0]
          and dd["per_slope"][0]["verdict"] == "WORSE" and dd["per_slope"][2]["verdict"] == "WITHIN NOISE", dl)
    o, g = dec_dir("d-mixed", bb, [dict(tpw=3.55, delta=-0.11)] * 4)
    dv, dl, dd = decode_line(o, g)
    check("decode: BETTER at some slopes and WITHIN NOISE at others -> P AT LEAST AS FAST (NOT SLOWER at each), the words named",
          dv == "P AT LEAST AS FAST" and len({p["verdict"] for p in dd["per_slope"]}) == 2 and "the words differ" in dl[0], dl)
    o, g = dec_dir("d-acc", eq, [dict(tpw=x * 1.06) for x in (3.50, 3.52, 3.48, 3.51)])
    dv, dl, dd = decode_line(o, g)
    check("decode: P's acceptance +6 % (beyond the 4.45 % limit) -> NOT DECIDED (the acceptance guard)",
          dv == "NOT DECIDED" and "acceptance guard tripped" in dl[0], dl)
    o, g = dec_dir("d-width", eq, [dict(x, wd=0.05, f=1.03) for x in eq])
    dv, dl, dd = decode_line(o, g)
    check("decode: the width mix +1.1 % at equal acceptance -> JUDGED ON RAW tok/s (3 % slower: STOP AND REPORT)",
          "JUDGED ON RAW" in dl[0] and dv == "STOP AND REPORT (decode slower)", dl)
    o, g = dec_dir("d-left", eq, eq, left=("P6",))
    dv, dl, dd = decode_line(o, g)
    check("decode: one P start left out (swap_P6) -> NOT DECIDED (3 of 4), named", dv == "NOT DECIDED" and "P6 (swap_P6 FAIL)" in dl[0], dl)
    # 4. the cold prompts
    def cold_dir(name, spec):
        o = root / name
        g = {}
        for t, s_, arm in cold_order():
            rate, ttft = spec(s_, arm)
            if rate is None:
                continue
            fake_cold(o, t, s_, rate, ttft)
            g[f"env_{t}"] = ("PASS", "")
        return o, g
    base = {"16k": (4200.0, 4.0), "128k": (3900.0, 33.5), "200k": (3800.0, 53.0)}
    o, g = cold_dir("c-same", lambda s_, a: base[s_])
    cl = cold_lines(o, g)
    check("cold: P = B at every size -> P AT LEAST AS FAST (16K / 128K / 200K)", all(v[0] == "P AT LEAST AS FAST" for v in cl.values()), cl)
    o, g = cold_dir("c-slow", lambda s_, a: (base[s_][0] * (0.95 if a == "P" and s_ == "128k" else 1), base[s_][1] * (1.05 if a == "P" and s_ == "128k" else 1)))
    cl = cold_lines(o, g)
    check("cold: P 5 % slower at 128K -> P SLOWER there (prompt tok/s and TTFT), the others at least as fast",
          cl["128k"][0] == "P SLOWER" and "prompt tok/s, TTFT beyond noise" in cl["128k"][1] and cl["16k"][0] == "P AT LEAST AS FAST", cl)
    o, g = cold_dir("c-ttft", lambda s_, a: (base[s_][0], base[s_][1] * (1.03 if a == "P" else 1)))
    cl = cold_lines(o, g)
    check("cold: only TTFT 3 % longer (beyond the 1 % floor) -> P SLOWER (TTFT beyond noise)", all(v[0] == "P SLOWER" and "(TTFT beyond"
                                                                                                    in v[1] for v in cl.values()), cl)
    o, g = cold_dir("c-few", lambda s_, a: base[s_])
    for t in cold_tags("200k", "P")[1:]:
        g[f"timeout_{t}"] = ("FAIL", "synthetic")
    cl = cold_lines(o, g)
    check("cold: two of P's three 200K starts left out (timeout) -> 200K NOT DECIDED, named", cl["200k"][0] == "NOT DECIDED"
          and "c200P2 (timeout_c200P2 FAIL)" in cl["200k"][1], cl["200k"])
    # 5. PREFILL_V2
    gk = {"kl2_p215": ("PASS", ""), "kl3_p215": ("PASS", "")}
    o, g = cold_dir("c-same2", lambda s_, a: base[s_])
    check("PREFILL_V2: KL PASS and at least as fast at every size -> DROP", prefill_v2(gk, cold_lines(o, g))[0] == "DROP")
    check("PREFILL_V2: kl3 FAIL -> PORT IT IN STAGE 2 (kl3_p215 FAIL)", prefill_v2(dict(gk, kl3_p215=("FAIL", "")), cold_lines(o, g))
          == ("PORT IT IN STAGE 2", "kl3_p215 FAIL"))
    o2, g2 = cold_dir("c-slow2", lambda s_, a: (base[s_][0] * (0.95 if a == "P" and s_ == "200k" else 1), base[s_][1]))
    check("PREFILL_V2: P slower at 200K -> PORT IT IN STAGE 2 (P slower at 200k)", prefill_v2(gk, cold_lines(o2, g2))
          == ("PORT IT IN STAGE 2", "P slower at 200k"))
    check("PREFILL_V2: kl2 missing -> NOT DECIDED", prefill_v2({"kl3_p215": ("PASS", "")}, cold_lines(o, g))[0] == "NOT DECIDED")
    # 5b. r24's net FLAG: the base on a lucky draw, P 1 % faster per window on less acceptance (r24's own selftest case)
    o, g = dec_dir("d-flag", [dict(tpw=x) for x in (3.40, 3.64, 3.64, 3.64)], [dict(tpw=x, f=0.99) for x in (3.49, 3.49, 3.50, 3.47)])
    dv, dl, dd = decode_line(o, g)
    check("decode: adjusted BETTER at 3.03 with the implied net at P's acceptance negative -> r24's net FLAG raised (in the line "
          "and the data)", dd.get("flag", "").startswith("FLAG: adjusted BETTER but the net is not positive") and "FLAG:" in dl[2]
          and dd["per_slope"][1]["verdict"] == "BETTER", (dd.get("flag"), dl[2][-200:]))
    # 6. decide on synthetic gates (plus the synthetic decode / cold starts, the admissions and the read-back start PV)
    allpass = {k: "PASS" for k in REQUIRED}
    allpass.update({f"env_{t}": "PASS" for t in B_DEC + P_DEC + (PV_TAG,) + tuple(t for t, _, _ in cold_order())})
    RB_OK = ("strata serve: fetch verify: 120 admitted slots read back, 0 differ, 0 also on a helper, 0 slots not unique, 0 pending-copy targets\n"
             "strata serve: res check: 256 windows, 0 with mismatches (0 entries), 0 layer-windows with CPU experts and no activation published\n"
             "strata serve: fetch verify: 340 admitted slots read back, 0 differ, 0 also on a helper, 0 slots not unique, 0 pending-copy targets\n")

    def mk_dir(name, gates, dec="d-same", cold="c-same", extra=(), pv=RB_OK, adm=(("B", 210), ("P", 190))):
        d = root / name
        shutil.copytree(root / dec / "req", d / "req")
        shutil.copytree(root / cold / "cold", d / "cold")
        (d / "englog").mkdir()
        am = dict(adm)
        for t in B_DEC + P_DEC:
            n_ = am.get(t, am.get(t[0], 0))
            (d / "englog" / f"{t}.englog").write_text(f"strata serve: fetch: {n_} admissions in 2400 windows (0.09 per window)\n")
        (d / "englog" / f"{PV_TAG}.englog").write_text(pv)
        det = lambda k, v: (f"exact7 synthetic: {7 if v == 'PASS' else 5}/7, slots MATCHED" if k.startswith("e7_") else "synthetic")   # noqa: E731
        (d / "gates.txt").write_text("".join(f"{k} {v} {det(k, v)} [g15 11-20 10:00]\n" for k, v in gates.items())
                                     + "".join(x + "\n" for x in extra))
        (d / "rules.txt").write_text(rules_text())
        return d

    def run(d):
        cmd_decide(argparse.Namespace(outdir=str(d), quiet=True))
        return ((d / "verdict.txt").read_text(), (d / "decision.txt").read_text(), json.loads((d / "decision.json").read_text()))
    v, t, j = run(mk_dir("all", allpass))
    check("decide: every check PASS, decode equal, prompts equal -> STAGE 1 DONE - decode at least as fast | DECODE P AT LEAST AS "
          "FAST | PREFILL_V2 DROP | the stage-2 line; never the word PASS on line 1; NEXT stage 2 on Karl's OK",
          v.splitlines() == ["STAGE 1 DONE - decode at least as fast", "DECODE P AT LEAST AS FAST", "PREFILL_V2 DROP", STAGE2_LINE]
          and "stage 2 may start on Karl's OK" in t and "PASS" not in v.splitlines()[0], v + t)
    check("decide: the read-back HOLDS (340 slots, 0 differ) and every P start admitted, the B / P ratio INFO, the work-per-request "
          "INFO line", "ADAPT_FETCH BESIDE THE HELPER (ff896ffa9, the read-back start PV): HOLDS - the read-back (PV): 340 admissions "
          "checked (an upper bound" in t and "0 differ, 0 FETCH VERIFY lines" in t and "FETCH ADMISSIONS (each counted P decode start must admit): PASS" in t
          and "(P / B 0.90, INFO)" in t and "WORK PER REQUEST (INFO, B v P" in t, t[:3000])
    v, t, j = run(mk_dir("slowdec", allpass, dec="d-slow"))
    check("decide: decode 2 % slower -> line 1 STOP AND REPORT (decode slower); DECODE STOP AND REPORT; NEXT says stage 2 does not start",
          v.splitlines()[0] == "STOP AND REPORT (decode slower)" and v.splitlines()[1] == "DECODE STOP AND REPORT (decode slower)"
          and "stage 2 does not start" in t, v + t)
    v, t, j = run(mk_dir("rel", dict(allpass, e7_release="FAIL")))
    check("decide: e7_release 5/7 (MATCHED) -> STAGE 1 FAIL (e7_release)", v.startswith("STAGE 1 FAIL (e7_release)\n"), v)
    v, t, j = run(mk_dir("relslow", dict(allpass, e7_release="FAIL"), dec="d-slow"))
    check("decide: e7_release FAIL and decode slower -> STAGE 1 FAIL (e7_release) - and STOP AND REPORT (decode slower)",
          v.startswith("STAGE 1 FAIL (e7_release) - and STOP AND REPORT (decode slower)\n"), v)
    v, t, j = run(mk_dir("rep", dict(allpass, e7_repeat="FAIL")))
    check("decide: the port does not repeat itself -> FAIL (e7_repeat)", v.startswith("STAGE 1 FAIL (e7_repeat)"), v)
    v, t, j = run(mk_dir("x28", dict(allpass, e7_vs_x28h="INFO", ut_kv_host_dma_parity="FAIL", node="FAIL")))
    check("decide: e7_vs_x28h (INFO), kv_host_dma_parity FAIL, node FAIL -> still DONE, each listed as INFO",
          v.startswith("STAGE 1 DONE") and "(info) ut_kv_host_dma_parity: FAIL" in t and "(info) e7_vs_x28h" in t, v + t)
    g_ = dict(allpass)
    g_.pop("guards")
    v, t, j = run(mk_dir("noguards", g_))
    check("decide: guards not written -> STAGE 1 NOT DECIDED (guards)", v.startswith("STAGE 1 NOT DECIDED (guards)"), v)
    v, t, j = run(mk_dir("slots", allpass, extra=["e7_repeat FAIL exact7 x: 7/7, slots DIFFER [g15 11-20 10:01]"]))
    check("decide: e7_repeat at unmatched slots -> NOT DECIDED, not FAIL", v.startswith("STAGE 1 NOT DECIDED (e7_repeat)"), v)
    v, t, j = run(mk_dir("srv", dict(allpass, servetests="NOT-DECIDED", ut_gr_parity="SKIP")))
    check("decide: servetests NOT-DECIDED and gr_parity SKIP -> NOT DECIDED naming both, not FAIL",
          v.startswith("STAGE 1 NOT DECIDED") and "servetests" in v and "ut_gr_parity" in v and not j["reasons"], v)
    v, t, j = run(mk_dir("env", dict(allpass, env_P3="FAIL", line_c128B2="FAIL")))
    check("decide: env_P3 / line_c128B2 FAIL -> FAIL naming both (and the decode NOT DECIDED: P3 does not count)",
          v.startswith("STAGE 1 FAIL") and "env_P3" in v and "line_c128B2" in v and "DECODE NOT DECIDED" in v, v)
    v, t, j = run(mk_dir("void", dict(allpass, swap_P2="FAIL", mem_c16P1="FAIL", rc_B4="FAIL")))
    check("decide: swap_P2 / mem_c16P1 / rc_B4 FAIL -> NOT DECIDED naming each (and decode), DECODE NOT DECIDED, not FAIL",
          v.startswith("STAGE 1 NOT DECIDED") and all(x in v for x in ("swap_P2", "mem_c16P1", "rc_B4", "decode")) and not j["reasons"]
          and "DECODE NOT DECIDED" in v, v)
    v, t, j = run(mk_dir("kstop", allpass, extra=["kstop INFO a kernel-error marker seen during P6 [g15 11-20 10:30:02]",
                                                  "kfail FAIL a kernel error is recorded (kwatch not cleared) [g15 11-20 10:30]",
                                                  "fatal_P6 FAIL 1 line(s): the engine had stopped [g15 11-20 10:30]",
                                                  "kfail FAIL after P6 [g15 11-20 10:30]"]))
    check("decide: a kernel error during P6 whose kill leaves fatal_P6 -> NOT DECIDED (stopped first), fatal_P6 seen at the stop",
          v.startswith("STAGE 1 NOT DECIDED (stopped") and "fatal_P6 FAIL" in str(j["seen_at_the_stop"]) and not j["reasons"], v + t)
    v, t, j = run(mk_dir("kl", dict(allpass, kl3_p215="FAIL")))
    check("decide: kl3 FAIL -> STAGE 1 FAIL (kl3_p215) and PREFILL_V2 PORT IT IN STAGE 2", v.startswith("STAGE 1 FAIL (kl3_p215)")
          and v.splitlines()[2] == "PREFILL_V2 PORT IT IN STAGE 2", v)
    d = mk_dir("rules", allpass)
    (d / "rules.txt").write_text("edited\n")
    v, t, j = run(d)
    check("decide: a rules.txt that differs from the rules now -> FLAG", "FLAG the rule text" in t, t)
    # 6b. the read-back start PV (r24's policy read-back) and the admissions
    v, t, j = run(mk_dir("rbdiff", allpass, pv=RB_OK.replace("340 admitted slots read back, 0 differ", "340 admitted slots read back, 2 differ")
                         + "strata serve: FETCH VERIFY layer 12 expert 77 slot 1031: bytes differ at 4096\n"))
    check("read-back: 2 slots differ (+ the FETCH VERIFY line) -> BROKEN -> STAGE 1 FAIL (readback_PV), correctness",
          v.startswith("STAGE 1 FAIL (readback_PV)") and "readback_PV: FAIL (correctness)" in t, v + t[:1500])
    v, t, j = run(mk_dir("rbhelper", allpass, pv=RB_OK + "strata serve: FETCH VERIFY layer 3 expert 9: also held by helper 0\n"))
    check("read-back: an admitted expert also held by the helper (the ff896ffa9 case) -> BROKEN -> FAIL (readback_PV)",
          v.startswith("STAGE 1 FAIL (readback_PV)"), v)
    v, t, j = run(mk_dir("rbres", allpass, pv=RB_OK + "strata serve: res check: 512 windows, 1 with mismatches (3 entries), 0 layer-windows\n"))
    check("read-back: a residency mismatch -> BROKEN -> FAIL (readback_PV)", v.startswith("STAGE 1 FAIL (readback_PV)"), v)
    v, t, j = run(mk_dir("rbnone", allpass, pv="strata serve: fetch verify: 0 admitted slots read back, 0 differ, 0 also on a helper\n"))
    check("read-back: nothing read back -> NOT DECIDED (readback_PV)", v.startswith("STAGE 1 NOT DECIDED (readback_PV)"), v)
    v, t, j = run(mk_dir("rbleft", dict(allpass, timeout_PV="FAIL")))
    check("read-back: the PV start left out (timeout) -> NOT DECIDED (readback_PV, timeout_PV)", v.startswith("STAGE 1 NOT DECIDED")
          and "readback_PV" in v and "timeout_PV" in v and not j["reasons"], v)
    v, t, j = run(mk_dir("adm0", allpass, adm=(("B", 210), ("P", 190), ("P6", 0))))
    check("admissions: P6 admitted nothing -> NOT DECIDED (admits_P), named", v.startswith("STAGE 1 NOT DECIDED (admits_P)")
          and "P6 admitted nothing" in t, v + t[:1500])
    # 7. the pins (review 11-18: the counts derived from the list - 22 pins, 2 keys): the real stage-1 config carries them all
    # (Claude, 11-18 10:16: the 19 v0.2.13 pins, the two keys, the two v0.2.14 / v0.2.16 pins and STRATA_WINDOW_WARM=0); the
    # draft before that, kept as the fixture results/r25/port0216/r25-port0216-s1.json.before-pins, is the FAIL case
    gf = root / "g.txt"
    S1OLD = WS / "results/r25/port0216/r25-port0216-s1.json.before-pins"
    npin = len(pins15()) + len(ARG_PINS)   # (v0.2.16: + the engine-argument pin)
    quiet(cmd_pins, argparse.Namespace(config=str(SRC_S1), gate="p", gates=str(gf)))
    last = gf.read_text().splitlines()[-1]
    check(f"pins: the real r25-port0216-s1.json -> PASS (all {npin} pins, STRATA_WINDOW_WARM=0, STRATA_TOOL_MARKUP_RETRY=0 and --conversation-spill-mib 0 among them, and all the keys)",
          npin == 25 and "STRATA_WINDOW_WARM" in pins15() and "STRATA_TOOL_MARKUP_RETRY" in pins15() and last.startswith(f"p PASS r25-port0216-s1.json: all {npin} pins and all {len(KEYS)} keys"), last)
    quiet(cmd_pins, argparse.Namespace(config=str(S1OLD), gate="p", gates=str(gf)))
    last = gf.read_text().splitlines()[-1]
    check(f"pins: the old draft (.before-pins: only KV_HOST_DMA / MTP_BATCH_F16) -> FAIL '{npin - 2} of {npin} pins and {len(KEYS)} of {len(KEYS)} keys'",
          last.startswith(f"p FAIL r25-port0216-s1.json.before-pins: {npin - 2} of {npin} pins and {len(KEYS)} of {len(KEYS)} keys missing or wrong")
          and "drafting=None" in last, last)
    # 8. the configs: make / check on the real config (--no-sha); PV; a tampered OFF / PV; the old draft passes cfg (pins apart)
    cfgd, ga = root / "configs", argparse.Namespace(outdir=str(root / "configs"), log_dir=str(root / "logs"), src_s1=None, no_sha=True,
                                                  gate="c", gates=str(gf))
    quiet(mk().cmd_make, ga)
    check("make_configs: make + check on the real config -> PASS (B, P, PH, OFF, ST, PV)", gf.read_text().splitlines()[-1].startswith("c PASS")
          and all((cfgd / f"{n}.json").exists() for n in ("B", "P", "PH", "OFF", "ST", "PV")), gf.read_text().splitlines()[-1])
    pvc = json.loads((cfgd / "PV.json").read_text())
    check("PV = P + STRATA_ADAPT_FETCH_VERIFY=1 + STRATA_ADAPT_CHECKRES=1 (fetch=2, INSTR, the pins)", pvc["env"].get("STRATA_ADAPT_FETCH_VERIFY") == "1"
          and pvc["env"].get("STRATA_ADAPT_CHECKRES") == "1" and pvc["env"].get("STRATA_ADAPT_FETCH") == "2"
          and pvc["env"].get("STRATA_WINDOW_WARM") == "0" and pvc["env"].get("STRATA_DECODE_TIMING") == "1")
    quiet(cmd_pins, argparse.Namespace(config=str(cfgd / "PH.json"), gate="p", gates=str(gf)))
    check("pins on PH (made from the real config) -> PASS", gf.read_text().splitlines()[-1].startswith("p PASS"))
    for nm_, key_, val_ in (("OFF", "STRATA_GR_FORK", "1"), ("PV", "STRATA_ADAPT_FETCH_MIN", "4")):
        c = json.loads((cfgd / f"{nm_}.json").read_text())
        keep = json.dumps(c)
        c["env"][key_] = val_
        (cfgd / f"{nm_}.json").write_text(json.dumps(c))
        quiet(mk().cmd_check, argparse.Namespace(outdir=str(cfgd), no_sha=True, gate="c", gates=str(gf)))
        check(f"make_configs: a tampered {nm_}.json ({key_}={val_}) -> CONFIG CHECK FAILED", gf.read_text().splitlines()[-1].startswith("c FAIL"))
        (cfgd / f"{nm_}.json").write_text(keep)
    quiet(mk().cmd_make, argparse.Namespace(outdir=str(root / "configs-old"), log_dir=str(root / "logs"), src_s1=str(S1OLD), no_sha=True,
                                            gate="c", gates=str(gf)))
    check("make_configs: the old draft -> cfg FAIL too (no STRATA_WINDOW_WARM=0 on P / PH / OFF / ST / PV), besides its pins FAIL",
          gf.read_text().splitlines()[-1].startswith("c FAIL") and "STRATA_WINDOW_WARM=None" in gf.read_text().splitlines()[-1],
          gf.read_text().splitlines()[-1])
    # 9. armenv on fake /proc readings
    me = root / "menv.json"
    cfgp = cfgd / "P.json"
    pc = json.loads(cfgp.read_text())
    ok_proc = {"pid": 1, "env": dict(pc["env"]), "sha12": "abcdefabcdef", "parent_env": dict(pc["env"]),
               "parent_argv": ["python", pc["server"], "--config", str(cfgp)]}
    me.write_text(json.dumps({"procs": [ok_proc]}))
    rc = quiet(cmd_armenv, argparse.Namespace(exe=pc["exe"], config=str(cfgp), sha="abcdefabcdef", mock_env=str(me), gate="a", gates=str(gf)))
    check("armenv: the arm's sha, fetch and INSTR keys in engine and server, the parent's --config -> PASS", rc == 0)
    rc = quiet(cmd_armenv, argparse.Namespace(exe=pc["exe"], config=str(cfgp), sha="000000000000", mock_env=str(me), gate="a", gates=str(gf)))
    bad = dict(ok_proc, parent_env={k: v for k, v in pc["env"].items() if k != "STRATA_DECODE_TIMING"})
    me.write_text(json.dumps({"procs": [bad]}))
    rc2 = quiet(cmd_armenv, argparse.Namespace(exe=pc["exe"], config=str(cfgp), sha="abcdefabcdef", mock_env=str(me), gate="a", gates=str(gf)))
    me.write_text(json.dumps({"procs": [dict(ok_proc, env=dict(pc["env"], STRATA_ADAPT_FETCH_VERIFY="1"))]}))
    rc3 = quiet(cmd_armenv, argparse.Namespace(exe=pc["exe"], config=str(cfgp), sha="abcdefabcdef", mock_env=str(me), gate="a", gates=str(gf)))
    check("armenv: another binary sha -> FAIL; STRATA_DECODE_TIMING missing in the server -> FAIL; a read-back switch behind P's "
          "config -> FAIL", rc == 1 and rc2 == 1 and rc3 == 1)
    # 10. the serve suite against stock's failures (exact test ids); the named modules (the -v reading)
    po, so = root / "port.txt", root / "stock.txt"
    so.write_text("test_a (serve.test_server.T.test_a) ... ok\nFAIL: test_hip_ordinal (serve.test_server.T.test_hip_ordinal)\n"
                  "ERROR: test_x (serve.test_web_y.T.test_x)\n----\nRan 1500 tests in 600s\n\nFAILED (failures=1, errors=1, skipped=17)\n")
    po.write_text("test_k1 (serve.test_keep_live.T.test_k1) ... ok\ntest_k2 (serve.test_keep_live.T.test_k2)\nThe keep field stays "
                  "the server's own. ... ok\ntest_k3 (serve.test_keep_live.T.test_k3) ... [strata] some output\nok\n"
                  "test_h1 (serve.test_thinking_hold.T.test_h1) ... ok\nERROR: test_x (serve.test_web_y.T.test_x)\n----\nRan 1530 tests in 610s\n\n"
                  "FAILED (errors=1, skipped=17)\n")
    st_, tx_ = serve_baseline(po, so)
    check("servetests: the port's only failure is also stock's (the exact id) -> PASS", st_ == "PASS", tx_)
    po2 = root / "port2.txt"
    po2.write_text(po.read_text().replace("Ran 1530", "FAIL: test_k2 (serve.test_keep_live.T.test_k2)\nRan 1530"))
    st_, tx_ = serve_baseline(po2, so)
    check("servetests: a failure stock does not have (test_keep_live.T.test_k2) -> FAIL naming it", st_ == "FAIL" and "test_k2" in tx_, tx_)
    po3 = root / "port3.txt"
    po3.write_text(po.read_text().replace("ERROR: test_x (serve.test_web_y.T.test_x)", "ERROR: test_x (serve.test_web_z.U.test_x)"))
    st_, tx_ = serve_baseline(po3, so)
    check("servetests: the same method name in another class (test_web_z.U.test_x vs stock's test_web_y.T.test_x) -> FAIL: exact ids",
          st_ == "FAIL" and "test_web_z.U.test_x" in tx_, tx_)
    check("servetests: the stock run without its Ran line -> NOT-DECIDED", serve_baseline(po, root / "none.txt")[0] == "NOT-DECIDED")
    ns = named_status(po, "test_keep_live")
    check("namedtests (-v): test_keep_live counts all 3 (a docstring test's result on the next line, a test's own output between) "
          "-> PASS; with test_k2 failing -> FAIL; test_thinking_hold 1 ok -> PASS", ns == ("PASS", "test_keep_live: 3 tests, 0 skipped, none failed")
          and named_status(po2, "test_keep_live")[0] == "FAIL" and named_status(po, "test_thinking_hold")[0] == "PASS", ns)
    check("namedtests: a module that did not run -> NOT-DECIDED", named_status(so, "test_keep_live")[0] == "NOT-DECIDED")
    real = WS / "results/r23/port-0213/switch-gap/c1/servetests.txt"          # (the switch gap's real -v output, 11-10)
    if real.exists():
        rt_ = real.read_text(errors="replace")
        want = len(re.findall(r"^test\w* \(serve\.test_admit_order\.", rt_, re.M))
        inline = len(re.findall(r"^test\w* \(serve\.test_admit_order\.[^)]*\) \.\.\. ", rt_, re.M))
        ns = named_status(real, "test_admit_order")
        _, fl, _ = suite_fails(real)
        allr = suite_results(rt_)
        check(f"namedtests on the stored real -v output: test_admit_order counts all {want} tests ({want - inline} with a docstring), "
              f"every one of its 1524 tests gets a result; suite_fails keeps the exact id of its one failure",
              ns[0] == "PASS" and f"{want} tests" in ns[1] and want > inline and len(allr) == 1524
              and sum(1 for _, r in allr if r == "?") == 0
              and fl == {"test_hip_ordinal (serve.test_server.GpuChoice.test_hip_ordinal)"}, (ns, want, inline, len(allr), fl))
    # 11. the start lines
    sl = root / "start.log"
    sl.write_text("strata verify: the doorbell writes the CPU pool's Q8_K rows (STRATA_ROUTER_Q8K)\nstrata mtp: EXACT speculative sampling on\n"
                  "strata: cumulative draft length ON (STRATA_DRAFT_CUM)\nthe cost gate prices draft steps 1-7\n")
    quiet(cmd_startlines, argparse.Namespace(startlog=str(sl), serverlog=[], gate="s", gates=str(gf)))
    check("startlines: the four stage-1 lines (no v2 line asked) -> PASS", gf.read_text().splitlines()[-1].startswith("s PASS"), gf.read_text())
    sl.write_text(sl.read_text() + "NVIDIA: --prefill auto may take chunks up to 32768\n")
    quiet(cmd_startlines, argparse.Namespace(startlog=str(sl), serverlog=[], gate="s", gates=str(gf)))
    check("startlines: an unwanted line (the 026 switch lost) -> FAIL", gf.read_text().splitlines()[-1].startswith("s FAIL"))
    # 12. exact7: the stored v0.2.13 gate pair (7/7 MATCHED) through port0211's e7cmp; e7outs; e7ref
    quiet(U.e7cmp, argparse.Namespace(label="g1311101804-p213b", ref="g1311101804-p213a", info=False, gate="e", gates=str(gf)))
    last = gf.read_text().splitlines()[-1]
    check("e7cmp on the stored g1311101804-p213b vs p213a -> PASS 7/7, slots MATCHED (the exact7 tools read stored runs)",
          last.startswith("e PASS exact7 g1311101804-p213b vs g1311101804-p213a: 7/7, slots MATCHED"), last)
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
    rc = quiet(cmd_e7ref, argparse.Namespace(prof=str(pf), label="B", repeat="C", out=str(root / "e7ref.json"), sha="abcdefabcdef",
                                             config=str(cfgp), gate="e7ref", gates=str(gf)))
    er = json.loads((root / "e7ref.json").read_text())
    check("e7ref: the repeat's 7 hashes, slots and engine sha written as the port's new reference", rc == 0 and len(er["items"]) == 7
          and er["slots"] == [[2500, 3300]] and er["use"] == "exact7.sh REF=B", er)
    # 13. the working window (workwin.py on an empty state file + the weekday 07:00-18:00 rule)
    wst = root / "ww.json"
    wst.write_text("[]")
    cases = [("2026-11-18 09:00", 130, True), ("2026-11-18 16:00", 130, False), ("2026-11-21 10:00", 130, False),
             ("2026-11-18 06:30", 30, False), ("2026-11-20 15:45", 130, True)]
    res_w = [window_ok(m, dt.datetime.strptime(t_, "%Y-%m-%d %H:%M"), {"WORKWIN_NOW": t_, "WORKWIN_STATE": str(wst)})[0] for t_, m, _ in cases]
    check("window: Wed 09:00 +130 ok; Wed 16:00 +130 (ends 18:10) no; Sat 10:00 no; Wed 06:30 no; Fri 15:45 +130 (ends 17:55) ok",
          res_w == [x for _, _, x in cases], res_w)
    wst.write_text(json.dumps([{"day": "2026-11-18", "mode": "pause", "start": dt.datetime(2026, 11, 18, 8, 0).timestamp(),
                                "end": dt.datetime(2026, 11, 19, 0, 0).timestamp(), "why": "selftest"}]))
    check("window: Karl's pause (workwin.py) at Wed 09:00 -> no, even inside 07:00-18:00",
          not window_ok(130, dt.datetime(2026, 11, 18, 9, 0), {"WORKWIN_NOW": "2026-11-18 09:00", "WORKWIN_STATE": str(wst)})[0])
    # 14. the cold-prompt order and the frozen rules
    co = cold_order()
    check("cold order: 3 passes x 3 sizes x 2 arms = 18 starts, pass 1 B P, pass 2 P B, pass 3 B P",
          len(co) == 18 and [x[0] for x in co[:2]] == ["c16B1", "c16P1"] and [x[0] for x in co[6:8]] == ["c16P2", "c16B2"], co[:8])
    rt = rules_text()
    check("rules.txt: the slope rule's words and the driver's / r24_rules.py's sha lines", "must hold for every slope in 2.3-4.2" in rt
          and "work/r25/gate-0216s1/gap-gate0216s1.sh " in rt and "work/r24/gaps/r24_rules.py " in rt, rt[-800:])
    # (Karl 11-19) the CPU ctest's known upstream failures: exact names, the exact way each fails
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
    check("cpuknown: the two listed failures, failing exactly as recorded -> cpu_tests PASS (named)", l1.startswith("cpu_tests PASS")
          and "the known upstream failures as recorded: cuda_spill_guard, check_cuda_spills_unit" in l1, l1)
    extra = fxt.replace("  VIOLATION ", "  VIOLATION void strata::kernels::ours_kernel<1>() sm_120: STACK 8 LOCAL 0 (new)\n  VIOLATION ", 1)
    l2 = cpuk("newviol", "FAIL", raw2, extra)
    check("cpuknown: cuda_spill_guard with one more VIOLATION (e.g. a v2 kernel of ours) -> FAIL (fails differently)",
          l2.startswith("cpu_tests FAIL") and "fails differently: cuda_spill_guard" in l2 and "new: 1" in l2, l2)
    l3 = cpuk("otherr", "FAIL", raw2, fxt.replace("ModuleNotFoundError: No module named 'tools'", "AssertionError: 3 != 2"))
    check("cpuknown: check_cuda_spills_unit failing with another error -> FAIL (fails differently)",
          l3.startswith("cpu_tests FAIL") and "fails differently: check_cuda_spills_unit" in l3, l3)
    l4 = cpuk("unknown", "FAIL", "cpu: 149 pass / 7 skip / 3 fail / 0 not run of 159; failed: cuda_spill_guard, check_cuda_spills_unit, cost_gate_test", fxt)
    check("cpuknown: any other CPU test failing -> FAIL naming it", l4.startswith("cpu_tests FAIL") and "not a known failure: cost_gate_test" in l4, l4)
    l5 = cpuk("clean", "PASS", "cpu: 152 pass / 7 skip / 0 fail / 0 not run of 159", "")
    check("cpuknown: nothing failing -> PASS, the listed ones named for removal", l5.startswith("cpu_tests PASS")
          and "listed but not failing now" in l5 and "cuda_spill_guard" in l5, l5)
    l7 = cpuk("notrun", "FAIL", "cpu: 149 pass / 7 skip / 2 fail / 1 not run of 159; failed: cuda_spill_guard, check_cuda_spills_unit", fxt)
    check("cpuknown: the known failures as recorded plus an entry that never ran -> NOT-DECIDED (review 11-19), never PASS",
          l7.startswith("cpu_tests NOT-DECIDED") and "1 entry not run" in l7, l7)
    l6 = cpuk("nolog", "FAIL", raw2, "")
    check("cpuknown: a listed failure whose output cannot be read -> FAIL (cannot show it fails the recorded way)",
          l6.startswith("cpu_tests FAIL") and "not in the LastTest.log" in l6, l6)
    print(f"gate0216s1 selftest: {n[0]} checks, {len(fails)} failure(s)")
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
    p.add_argument("--mock-env")
    sub("servetests", "port_out", "stock_out")
    p = sub("cpuknown", "outdir")
    p.add_argument("--dir", required=True)
    p.add_argument("--lastlog")
    p = sub("namedtests", "out")
    p.add_argument("--module", required=True)
    p = sub("startlines", "startlog")
    p.add_argument("serverlog", nargs="*")
    sub("e7outs", "prof", "label")
    p = sub("e7ref", "prof", "label", "repeat", "out")
    p.add_argument("--sha", required=True)
    p.add_argument("--config")
    p = sub("window")
    p.add_argument("minutes", type=int)
    sp.add_parser("decode").add_argument("outdir")
    sp.add_parser("cold").add_argument("outdir")
    p = sp.add_parser("readback")
    p.add_argument("outdir")
    p.add_argument("tag", nargs="?", default=PV_TAG)
    sp.add_parser("rules").add_argument("out")
    p = sp.add_parser("decide")
    p.add_argument("outdir")
    p.add_argument("--quiet", action="store_true")
    sp.add_parser("selftest").add_argument("scratch")
    a = ap.parse_args()
    if a.cmd == "selftest":
        return selftest(a.scratch)
    return {"pins": cmd_pins, "armenv": cmd_armenv, "servetests": cmd_servetests, "namedtests": cmd_namedtests,
            "startlines": cmd_startlines, "e7outs": cmd_e7outs, "e7ref": cmd_e7ref, "window": cmd_window, "decode": cmd_decode,
            "cold": cmd_cold, "readback": cmd_readback, "rules": cmd_rules, "decide": cmd_decide, "cpuknown": cmd_cpuknown}[a.cmd](a)


if __name__ == "__main__":
    sys.exit(main())
