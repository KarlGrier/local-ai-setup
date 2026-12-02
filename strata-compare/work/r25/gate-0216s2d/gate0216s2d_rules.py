#!/usr/bin/env python3
"""gate0216s2d_rules.py - r25 (written 2026-11-20 at the desk, NOT RUN on gate data; only its selftest ran, on stored and
synthetic data): THE v0.2.16 PORT'S GATE 2D, THE PINNED DEFAULTS ONE AT A TIME (results/r25/STAGE2-PLAN-1119.md "2D", Karl's
order 11-19: 1. KV host DMA first, 2. STRATA_KV_PREFETCH right after it). Two gaps, PD first, each ONE ARM judged ON ITS OWN
against P2 (the port's stage-2 config, results/r25/port0216/r25-port0216-s2.json on engine-r25p0216s2 f2a94d8c83a9):
  2D-1 (part d1)  PD = P2 + STRATA_KV_HOST_DMA=1 (P2 pins it 0)            tag letter D
  2D-2 (part d2)  PK = P2 + STRATA_KV_PREFETCH=1 (P2 leaves it unset = off) tag letter K
The driver: work/r25/gate-0216s2d/gap-gate0216s2d.sh PART (started by gate-start.sh PART); the configs:
make_configs0216s2d.py; the prompt client: prompt_client.py (gate 2B's reviewed client, byte for byte). Built from gate 2A
(work/r25/gate-0216s2a/: exact7 at pin 2500 against a reference, long40 KL and the byte compare, its machinery) and gate 2B
(work/r25/gate-0216s2b/: the cold prompts with needles, the start lines on every start, its machinery). Written down BEFORE any
run; the driver freezes this text (and the sha256 of every file the gap runs) into the gate's rules.txt before the gap opens;
`decide` flags a later change. NOTHING SWITCHES: 8080 stays the daily (P028x); adoption is Karl's call.

WHAT EACH SWITCH DOES (read 11-20 in the port's source, strata-r25p0216 at 981f2ab47: engine/src/prefill/prefill.cpp,
engine/include/strata/core/kv_host_dma.hpp, docs/KV_PREFETCH.md; the variables are read nowhere else in engine/src):
  STRATA_KV_HOST_DMA  values "1..." on, "0..." off, anything else / unset = the backend's default (CUDA: ON since v0.2.14 -
    that is why P2 pins it 0; HIP: off). Read once per process, in the prompt path only (Prefill::run_impl and the
    layer-major Prefill::lm_run, which STRATA_PREFILL_LAYER_MAJOR=0 keeps off). It acts on a streamed QSA layer (kv_mode 1:
    --kv-resident 32768 below --max-context, i.e. EVERY prompt of the served and the CLI forms) with its staging pool:
    off (P2) = the append kernel writes each new K/V cell to the pinned host copy itself (stores over PCIe) AND to the staging
    pool; on (PD) = the append writes the staging pool and the VRAM slots only, then kv_unstage_to_host copies the chunk's
    blocks [p0 / page, (p0 + T) / page rounded up) from the staging pool to the host copy by DMA ON THE SAME STREAM. No
    arithmetic changes: the same quantized bytes are moved by another engine, ordered as before. Every cell a reader can see
    is the same (the staged first block is complete; past the chunk's last cell the host copy may hold the staging pool's
    stale bytes, which nothing reads before a later append writes them - the header's claim, and the GPU test
    kv_host_dma_parity "both ways byte-equal" on fp16 / int8 / q4_0, PASS in gate 2A 11-19). The decode and verify windows
    write the host copy with their own kernels (core/layer.cpp, core/verify.cpp) and never read the variable.
  STRATA_KV_PREFETCH  values atoi != 0 on, unset / 0 off (default off; an upstream opt-in, never priced here). Read once per
    process, in Prefill::run_impl only. On: a copy stream and two events; for every chunk after the first (p0 > 0), after
    a streamed layer's last attention reader the NEXT streamed layer's immutable [0, p0) prefix is staged from the host copy
    into the one staging pool on the copy stream (kv_released orders it after the reader, kv_ready orders the consumer
    after it), instead of on the compute stream when that layer starts. The same kv_stage_from_host copy of the same bytes;
    no arithmetic changes. Each prompt run prints "strata KV prefetch: N layer prefixes, single existing staging pool".
    Upstream's own note (docs/KV_PREFETCH.md) claims no bitwise parity yet: this gate measures it.
  So BOTH CAN ONLY MOVE BYTES, NOT ROUND THEM: THE PASS RULE IS THE BYTES RULE (exact7 7/7 at matched slots, 0 of 40 long40
  logit files differ). The kernel_rule3 band does not apply - the code gives no reason for a rounding difference - and a
  byte difference is NOT EXACT (a copy that should be exact is not), never "within the band". kl2 / kl3 are reported.
  WHERE THE CHECKS SEE THE SWITCH: exact7's prompt items run at --max-context 131072 with --kv-resident 32768 (2A's logs:
  "KV streaming: 32768 of 131072 cells per QSA layer"): x-p2000 (one chunk: PD's DMA runs, but nothing reads that host copy
  - every block is resident), x-32k (3 chunks: chunks 2-3 stage [0, p0) from the host copy - PD's bytes are read, PK
  prefetches), x-112k (114,687 tokens in 9 chunks, past 32,768 resident cells: both act on every later chunk and the decode
  reads streamed blocks from RAM). LONG40 DOES NOT SEE EITHER SWITCH: pf_yardstick drops --kv-resident (quant_quality's
  engine_args) - 2A's long40 log has no "KV streaming" line - so the staged path never runs there; it stays as the check
  that the variable changes nothing off that path (both arms; pfy_stream INFO reads the arm's long40 log for it). The cold
  128K / 200K starts stream heavily (both act), and their needle answers are generated by decode reading that K/V.
  DECODE IS NOT MEASURED: neither variable is read on the decode or verify path; decode tok/s comes from the generated ms
  of the stats lines, which exclude the prompt. The warm follow-ups (27-31 new tokens) read through the decode windows
  (--short-read 64), not the prompt path: INFO only (the needles, the re-read check).

THE BUILDS AND THE REFERENCES (before the gap; a failure is a hard refusal unless noted):
  build_p2 / build8 / buildopts  as gate 2B (engine-r25p0216s2 = its SHA256 file = strata-r25p0216/build-r25/strata, SOURCE
             "v0.2.16 + 39 commits (branch r25-port0216 HEAD)", 39 commits, the tree clean, 8-row windows, no STRATA_MMQ,
             STRATA_OWN_CPU_QUANT=OFF); AND the binary's sha = 2A's reference's engine_sha (f2a94d8c83a9), or the references
             below are of another binary
  cfg        make_configs0216s2d.py make + check (P2 = 2B's P2, P2H = 2A's P2H, THE ONLY CHANGE per arm)
  pins / pins_p2 / pins_p2h   PINS2 (2A's 27 pins and 4 keys) on r25-port0216-s2.json, P2.json and P2H.json
  pins_arm / pins_armh        PINS2 on the arm's served and CLI configs with the part's one exception: d1 STRATA_KV_HOST_DMA
             "1" (not its pin 0); d2 every pin plus STRATA_KV_PREFETCH "1"
  client_ok  prompt_client.py = gate 2B's reviewed client (sha256 0df9e38709ce, its .ready) byte for byte
  e7ref_ok   2A's exact7 reference results/r25/gate-0216s2a/e7ref.json: its engine_sha = this binary; its config_sha = the
             sha256 of 2A's stored configs/P2H.json; this gate's P2H = that stored config (the log and the comment apart);
             each of its 7 stored outputs (bringup/out/logs/prof/LABEL-ITEM.out) hashes to its recorded value now
  p216_ok    2A's long40 run results/r25/gate-0216s2a/pfy/p216: 40 first-token logit files, byte-equal to stock S16E's
             (results/r25/klstock-1119/pfy/s16e: 2A's 0 of 40)
  promptplan the cold texts = stage 1's stored plan (2B's check); reqplan / warm_render not here (no decode; P2 and the arm
             run the same server tree, so the rendered ids cannot differ between them)
  d1_first   (d2 only) gate 2D-1 wrote its verdict (results/r25/gate-0216s2d-d1/verdict.txt): PD first, Karl's order
STEP 1 EXACT7 at pin 2500 on the arm's CLI form (PDH / PKH; bringup/lib/exact7.sh REF=<2A's label>, port0211_rules.py
  e7gate), every item's engine checked as it starts (envcli --mode e7 --kill: env_LABEL_e7) - gate 2A's machinery:
  e7_arm     the arm vs 2A's reference g2a11191353-p216a: PASS = 7/7 identical with slots MATCHED; FAIL = fewer at MATCHED
             slots; slots not MATCHED = NOT DECIDED (the 10-22 slot-pin rule); a run whose items did not all write an output
             (rc_e7LABEL) or that was left out = NOT DECIDED
  e7_ctl     ONLY WHEN e7_arm FAILED at matched slots after a clean run: P2H again vs the same reference in this gap. PASS =
             the reference reproduces today, so the difference is the switch's -> NOT EXACT; FAIL = it does not -> the
             arm's exact7 NOT DECIDED (and a FLAG); not run (the deadline) -> NOT DECIDED
  guards     "strata patch guards: 7 checked, 0 off" in the arm's x-math (REQUIRED, 2A's)
  acted_e7   (REQUIRED) the switch's path ran in the arm's exact7 prompt items: d1 - "KV streaming: 32768 of 131072 cells"
             in x-p2000, x-32k and x-112k (the staged path in use; PD writes no line of its own); d2 - that line AND
             "strata KV prefetch: N layer prefixes" with N > 0 in x-32k and in x-112k
STEP 2 LONG40 on the arm's CLI form (pf_yardstick long40, envcli --mode pfy --kill: env_pfy REQUIRED):
  bytes_arm  the 40 first-token logit files vs 2A's p216: PASS = 40 files, 0 differ; FAIL = any differs (named)
  bytes_ctl  ONLY WHEN bytes_arm FAILED: long40 on P2H in this gap vs p216. PASS = p216 reproduces -> NOT EXACT; FAIL -> NOT
             DECIDED (and a FLAG); not run -> NOT DECIDED
  kl2_arm / kl3_arm   work/r22/kernel_rule2.py / kernel_rule3.py against gap 8's references (ref; unfused, cpushare), as 2A
             - reported; under the bytes rule they decide nothing alone: bytes PASS with a kl FAIL is a contradiction (NOT
             DECIDED, a FLAG); bytes FAIL is NOT EXACT whatever kl says
  pfy_stream INFO: "KV streaming" lines in the arm's long40 log (expected 0: long40 does not see either switch)
THE EXACTNESS VERDICT: EXACT = e7_arm PASS, bytes_arm PASS, kl2_arm PASS and kl3_arm PASS. NOT EXACT = e7_arm FAIL with
  e7_ctl PASS, or bytes_arm FAIL with bytes_ctl PASS (named). Otherwise NOT DECIDED (named). THE BASIS, named in the result
  text (EXACT_BASIS): long40 cannot see either switch, so the exactness of the switch itself rests on exact7's x-32k / x-112k
  items and the cold prompts' needles; long40 shows the variable changes nothing off the staged path.
STEP 3 COLD PROMPTS 128K / 200K, P2 vs the arm - GATE 2B'S COLD METHOD (prompt_client.py --size, its records, 2B's
  counting) WITH 4 V 4 STARTS A SIZE (the coordinator 11-20: 2B ran 3 v 3, whose noise sat on the 1 % floor - one more pass to
  resolve gains near 1-1.5 %): 16 fresh test servers, 4 passes in turned order (per pass, per size: P2 then the arm on odd
  passes, the arm then P2 on even), each the cold prompt as its first request (stage 1's text, its needle) then 2B's 4
  follow-up turns.
  Per start: the engine's prompt tok/s (read / read ms of the stats line) and the client's TTFT. A start counts when its
  start gates are clean, the request answered with its stats line and the read was cold (<= 64 tokens reused). Per size:
  change = mean(arm) / mean(P2) - 1; noise = the largest of the two arms' half-ranges relative to P2's mean, 2 standard
  errors of the difference (the pooled per-start sd) and the 1.0 % floor (2B's rel_noise); the two arms' mean prompt token
  counts within 2 %.
    FASTER        prompt tok/s ABOVE P2's beyond noise AND TTFT BELOW P2's beyond noise (Karl 11-19: "faster beyond the 1 %
                  noise"; both measures, so a faster engine read the client does not see is not FASTER)
    SLOWER        prompt tok/s below beyond noise, or TTFT above beyond noise (2B's rule, named which)
    WITHIN NOISE  neither
    NOT DECIDED   fewer than 2 counted starts on a side, or the token counts differ
  THE ARM ACTED (every counted start's sl_TAG, REQUIRED via startlines_all): 2B's start-line rule (all five wanted lines,
  the v2 line among them, none of the unwanted, the fork 0 and v2 1 in the engine's and the server's environment as it
  served) AND "KV streaming: 32768 of 262144 cells per QSA layer" in its engine-log slice AND the switches in its dumped
  environment (engine and server): P2 - STRATA_KV_HOST_DMA=0, STRATA_KV_PREFETCH unset; PD - 1 / unset; PK - 0 / 1 AND, on a
  PK start, "strata KV prefetch: N layer prefixes" lines adding up to N > 0 (the prefetch ran); on a P2 / PD start no such
  line. startlines_all = every counted start's sl_ PASS; one FAIL -> FAIL; a counted start not checked -> NOT DECIDED.
  WARM (INFO): the 3 counted follow-ups' mean TTFT per arm and size, and 2B's read-count rule on every answered follow-up
  (read <= its new part + 64): a follow-up read above it is a FLAG naming the start ("follow-up re-read defect").
  NEEDLES (INFO, as 2B): every answer checked (the cold code, the follow-ups' code / line / colour / place); the arm wrong
  more often than P2 -> a FLAG.
AFTER THE GAP (CPU): lost_answers (#3961's line in no counted start's server log), lossless_P / lossless_X (patchtest.sh
  lossless on each arm's config and its counted starts' engine-log slices) - REQUIRED.

START GATES (every server start, every CLI job; 2A / 2B's rule): env_TAG (port0211_rules.py envcheck --ngpu 2 --pins on a
served start; envcli on a CLI job), fenv_TAG (this file's armenv: one engine of the binary's sha, the fetch / instrumentation /
fork / v2 keys AND both switches as configured in the engine and its server, the parent's --config), line_TAG (the fetch=2 start
line; only when the start served), fatal_TAG: a FAIL = FAIL (named). foreign_ / void_ / swap_ (THE STANDING SWAP RULE, Karl
10-26 / 10-27, as work/ds41/tune/tunearm.sh applies it: an engine of this gate with VmSwap > 0, or swap-ins in 5 samples in a row
(2 s apart) while swap use is not falling adding up to >= 4 MB, or swap-outs in 5 samples in a row adding up to >= 4 MB after the
step's first swap-out episode (a new episode after >= 30 s without swap-outs; the first one is logged only, info_swap_TAG) /
rc_ / timeout_ / mem_ (MemAvailable < 12 GB on 2 polls in a row): the start or run is LEFT OUT -> NOT DECIDED where it was
needed (named). THE KERNEL-ERROR STOP as 2A / 2B: every gate inside the stop's window or of the step it names is "seen at the
stop" (NOT DECIDED, stopped first), never a FAIL reason.

THE RESULT (verdict.txt, six lines; decision.txt / .json; result-line.txt). Line 1, in this order:
  2D-N FAIL (named)                          a REQUIRED check or a start gate failed (the measurement may not be the arm's)
  2D-N ARM: NOT ADOPTABLE - NOT EXACT (...)  the exactness was decided NOT EXACT (also when other parts are not decided)
  2D-N ARM: NOT ADOPTABLE - SLOWER AT ...    a cold size SLOWER
  2D-N NOT DECIDED (named)                   a REQUIRED check, the exactness or a cold size not decided, a start left out, a
                                             stop (kernel error, the priority rule)
  2D-N ARM: ADOPTABLE - EXACT, FASTER AT 128K AND 200K   every REQUIRED check passed, EXACT, FASTER at both sizes, and no
                                             needle / re-read FLAG on the arm (a PROPOSAL: Karl decides, nothing switches)
  2D-N ARM: NOT ADOPTABLE - WITHIN NOISE AT ... / - FLAG ...   otherwise
  Lines 2-6: EXACTNESS (the verdict, exact7, the bytes, kl2 / kl3, and its basis) / COLD 128K, 200K / NEEDLES (INFO) / DECODE
  NOT MEASURED / NOTHING SWITCHES. Before any switch the final port-vs-daily comparison runs on exactly the config that would
  be served (Karl 11-19); the two switches together and the 16K / warm / short prompts are left to it.

Subcommands (the driver calls them; Python: .venv/bin/python -I -B, nice 19):
  pins CONFIG [--part P] / armenv EXE CONFIG --sha S [--dump F] [--mock-env F] / client FILE / refs P2H --sha S
  promptplan OUT / window MINUTES / acted PROF LABEL --part P / e7outs PROF LABEL / bytes DIR REFDIR / pfystream DIR
  startlines STARTLOG [SERVERLOG...] --env F --letter L / cold OUTDIR --part P / rules OUT / decide OUTDIR --part P / selftest
  (every gate subcommand also takes --gate --gates)
"""
from __future__ import annotations

import argparse
import contextlib
import datetime as dt
import hashlib
import importlib.util
import inspect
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
GD = WS / "work/r25/gate-0216s2d"
RU = WS / "work/r23/port0211_rules.py"
SWR = WS / "work/r23/switch-gap/switch_rules.py"
R24 = WS / "work/r24/gaps/r24_rules.py"
MK = GD / "make_configs0216s2d.py"
PC = GD / "prompt_client.py"
PC_2B = WS / "work/r25/gate-0216s2b/prompt_client.py"
PC_2B_SHA12 = "0df9e38709ce"      # (gate 2B's .ready: "client 0df9e38709ce" - the reviewed client)
RULES_2B = WS / "work/r25/gate-0216s2b/gate0216s2b_rules.py"
WORKWIN = WS / "work/r24/schedule/workwin.py"
SRC_S1 = WS / "results/r25/port0216/r25-port0216-s1.json"
S2 = WS / "results/r25/port0216/r25-port0216-s2.json"
S1_COLDPLAN = WS / "results/r25/gate-0216s1/coldplan.json"
G2A = WS / "results/r25/gate-0216s2a"
E7REF = G2A / "e7ref.json"
P2H_2A = G2A / "configs/P2H.json"
P216 = G2A / "pfy/p216"
S16E = WS / "results/r25/klstock-1119/pfy/s16e"
PROF = WS / "bringup/out/logs/prof"
SRC_PREFILL = WS / "strata-r25p0216/engine/src/prefill/prefill.cpp"
SRC_DMA_H = WS / "strata-r25p0216/engine/include/strata/core/kv_host_dma.hpp"
B_SHA = "153ce47d3ef0"
ENGINE_SHA = "f2a94d8c83a9"       # engine-r25p0216s2 (the binary 2A's references were taken on)
PARTS = ("d1", "d2")
GATE_NAME = {"d1": "2D-1", "d2": "2D-2"}
LETTER = {"d1": "D", "d2": "K"}
ARMNAME = {"d1": "PD", "d2": "PK"}
XLABEL = {"d1": "pd216", "d2": "pk216"}   # the arm's exact7 label suffix and its long40 dir
CTL_LABEL = "p216c"                       # the P2 control's exact7 label suffix and long40 dir (only when needed)
SWITCH = {"d1": ("STRATA_KV_HOST_DMA", "1"), "d2": ("STRATA_KV_PREFETCH", "1")}
DMA, PF = "STRATA_KV_HOST_DMA", "STRATA_KV_PREFETCH"
WANT_SW = {"P": {DMA: "0", PF: None}, "D": {DMA: "1", PF: None}, "K": {DMA: "0", PF: "1"}}
NEW_PINS = {"STRATA_KV_HOST_DMA": "0", "STRATA_MTP_BATCH_F16": "0", "STRATA_WINDOW_WARM": "0",
            "STRATA_TOOL_MARKUP_RETRY": "0", "STRATA_OOMD_PACER": "0"}   # (stage 1's / 2A's / 2B's, unchanged)
S2_PINS = {"STRATA_PREFILL_V2": "1", "STRATA_GR_FORK": "0"}           # (gate 2A's: v2 on, the fork off)
ARG_PINS = {"--conversation-spill-mib": "0"}
KEYS = {"drafting": "mtp", "user_args": ["--kv-resident", "32768"], "tool_markup_retry": False,
        "undeclared_tool_calls": "call"}
FETCH_KEYS = ("STRATA_ADAPT_FETCH", "STRATA_ADAPT_FETCH_VERIFY", "STRATA_ADAPT_CHECKRES", "STRATA_ADAPT_FETCH_MIN",
              "STRATA_ADAPT_FETCH_MARGIN")
INSTR = ("STRATA_DEBUG", "STRATA_DECODE_TIMING", "STRATA_SPEC_DEPTH")
ARMENV_KEYS = FETCH_KEYS + INSTR + tuple(S2_PINS) + (DMA, PF)   # as configured in the engine and its server ("set behind" else)
E7_ITEMS = ("x-math", "s-math", "x-code", "s-code", "x-p2000", "x-32k", "x-112k")
E7_PROMPT_ITEMS = ("x-p2000", "x-32k", "x-112k")
OUTPUT_RE = re.compile(r"^output\s*:", re.M)
STREAM_CLI = "KV streaming: 32768 of 131072 cells per QSA layer"
STREAM_SRV = "KV streaming: 32768 of 262144 cells per QSA layer"
PF_RE = re.compile(r"strata KV prefetch: (\d+) layer prefixes")
SIZES = ("128k", "200k")
CP_PASSES = 4            # (the coordinator 11-20: 4 v 4 starts a size; 2B ran 3)
MIN_COLD = 2
COLD_FLOOR = 0.010
TOK_MATCH = 0.02
WARM_READ_MARGIN = 64
REQUIRED = ["build_p2", "build8", "buildopts", "cfg", "pins", "pins_p2", "pins_p2h", "pins_arm", "pins_armh", "client_ok",
            "e7ref_ok", "p216_ok", "promptplan", "guards", "acted_e7", "env_pfy", "lost_answers", "lossless_P", "lossless_X"]
REQUIRED_D2 = ["d1_first"]
EXACT_KEYS = ("e7_arm", "e7_ctl", "bytes_arm", "bytes_ctl", "kl2_arm", "kl3_arm")   # judged by exactness(), not as checks
START_FAIL = ("env_", "fenv_", "line_", "fatal_")
START_VOID = ("foreign_", "void_", "swap_", "rc_", "timeout_", "mem_")
NO_ENGINE_RE = re.compile(r"no engine \S+ started in job")
STOP_KEYS = ("kstop", "kfail")
INFO_KEYS = ["kstop", "gapend", "window", "priority_override", "lock_sweep", "pfy_stream", "pfy_stream_ctl", "e7_arm_info"]
NEXT_LINE = ("NOTHING SWITCHES: 2D measures one switch against P2; adoption is Karl's call, and before any switch the final "
             "port-vs-daily comparison runs on exactly the config that would be served (Karl 11-19)")
EXACT_BASIS = ("exactness rests on exact7's x-32k / x-112k items + the cold needles (long40 cannot see either switch: "
               "pf_yardstick runs without --kv-resident)")
DECODE_LINE = ("DECODE NOT MEASURED: neither switch is read on the decode or verify path (prefill.cpp only); the warm "
               "follow-ups (read through the decode windows) are INFO")
GATE_TAG_RE = re.compile(r" \[g2d[12] \d\d-\d\d \d\d:\d\d(?::\d\d)?\]$")
RULE_FILES = [GD / "gap-gate0216s2d.sh", GD / "gate0216s2d_rules.py", MK, PC, GD / "gate-start.sh", PC_2B, RULES_2B,
              WS / "work/r25/gate-0216s2a/make_configs0216s2a.py", WS / "work/r25/gate-0216s2b/make_configs0216s2b.py",
              SWR, RU, WS / "work/r22/g17_rules.py", R24, WS / "work/r23/afetch-gap/afetch_rules.py",
              WS / "work/r23/basalt_rules.py", WS / "work/r23/basalt_fix_rules.py", WS / "work/r23/sampled-qwen/sq.py",
              WS / "bringup/lib/exact7.sh", WS / "bringup/lib/run.sh", WS / "bringup/lib/with_server.sh",
              WS / "bringup/lib/srv.sh", WS / "bringup/lib/guard.py", WS / "bringup/lib/kcheck.sh", WS / "bringup/lib/p0_table.py",
              WS / "bringup/patchtest.sh", WS / "work/r22/pf_yardstick.py", WS / "work/r22/kernel_rule2.py",
              WS / "work/r22/kernel_rule3.py", WS / "work/r22/port_gap4.sh", WORKWIN, WS / "results/r25/port/build-r25p0216.sh",
              SRC_S1, S2, S1_COLDPLAN, E7REF, P2H_2A, P216 / "index.json", SRC_PREFILL, SRC_DMA_H]
_M = {}


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def ru():
    """port0211_rules.py (it imports g17_rules.py): lost / BASE_PRESENT / BASE_ABSENT"""
    if "ru" not in _M:
        _M["ru"] = load("port0211_rules_g2d", RU)
    return _M["ru"]


def swr():
    if "swr" not in _M:
        _M["swr"] = load("switch_rules_g2d", SWR)
    return _M["swr"]


def r24():
    """work/r24/gaps/r24_rules.py: guard (the 2 SE of the cold rule's noise; 2B's use) - read-only"""
    if "r24" not in _M:
        _M["r24"] = load("r24_rules_g2d", R24)
    return _M["r24"]


def mk():
    if "mk" not in _M:
        _M["mk"] = load("make_configs0216s2d_g2d", MK)
    return _M["mk"]


def pc():
    if "pc" not in _M:
        _M["pc"] = load("prompt_client_g2d", PC)
    return _M["pc"]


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
    return k in INFO_KEYS or k.startswith(("skip_", "start_", "pcie_", "info", "priority_")) or k.endswith("_info")


def tup(g):
    return {k: (v if isinstance(v, tuple) else (v, "")) for k, v in g.items()}


def start_counts(g, tag):
    """(counts, why): a start counts when its env check PASSED and none of its start gates FAILed (2B's)"""
    st = lambda k: (g.get(k) or ("", ""))[0]   # noqa: E731
    bad = [f"{p}{tag}" for p in START_FAIL + START_VOID if st(f"{p}{tag}") == "FAIL"]
    if bad:
        return False, ", ".join(bad) + " FAIL"
    if st(f"env_{tag}") != "PASS":
        return False, f"env_{tag} {st(f'env_{tag}') or 'not written'}"
    return True, "ok"


mean = lambda v: sum(v) / len(v)   # noqa: E731


# ------------------------------------------------------------------------------------------------ before the gap
def pin_problems(c, part=None):
    """([key problems], [pin problems]) of a config against KEYS and PINS2; PART: the arm's one exception (d1: the DMA pin
    at 1; d2: every pin + STRATA_KV_PREFETCH=1)"""
    e = c.get("env", {})
    want = pins2()
    if part:
        k, v = SWITCH[part]
        want[k] = v
    kb = [f"{k}={c.get(k)!r} (want {v!r})" for k, v in KEYS.items() if c.get(k) != v]   # (the keys first: the line is cut)
    pb = [f"{k}={e.get(k, 'unset')} (want {v})" for k, v in want.items() if e.get(k) != v]
    if not part and PF in e:
        pb.append(f"{PF}={e[PF]} (want unset: not P2's)")
    args = [str(x) for x in c.get("args", [])]
    for k, v in ARG_PINS.items():
        got = [args[i + 1] if i + 1 < len(args) else None for i, x in enumerate(args) if x == k]
        if got != [v]:
            pb.append(f"{k} {got[0] if len(got) == 1 else ('unset' if not got else got)} (want {v})")
    return kb, pb, len(want) + len(ARG_PINS)


def cmd_pins(a):
    c = json.loads(Path(a.config).read_text())
    kb, pb, npin = pin_problems(c, getattr(a, "part", None))
    bad = kb + pb
    nkey = len(KEYS)
    ex = (f" ({SWITCH[a.part][0]}={SWITCH[a.part][1]}: the arm's one change)" if getattr(a, "part", None) else "")
    line = f"{Path(a.config).name}: " + (f"all {npin} pins and all {nkey} keys{ex}" if not bad else
                                          f"{len(pb)} of {npin} pins and {len(kb)} of {nkey} keys missing or wrong{ex}: " + "; ".join(bad))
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
    """procs: [(pid, env, sha12, parent_argv, parent_env)] - gate 2B's armenv, both switches among the keys"""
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
    if getattr(a, "dump", None):   # (the engine's environment as it serves - the start-line check reads the switches from it)
        keep = lambda e: {k: v for k, v in e.items() if k.startswith("STRATA_") or k == "CUDA_VISIBLE_DEVICES"}   # noqa: E731
        Path(a.dump).write_text(json.dumps({"config": cfg_path, "exe": exe, "procs": [
            {"pid": p, "sha12": s, "engine": keep(e), "server": keep(pe)} for p, e, s, _pa, pe in procs]}, indent=1) + "\n")
    bad = armenv_problems(procs, cfg_path, cfg, a.sha)
    e = cfg.get("env", {})
    line = (f"ARM ENV OK: 1 engine, binary {a.sha}, the fetch / instrumentation / fork / v2 keys and both switches as configured "
            f"in the engine and its server ({DMA}={e.get(DMA, 'unset')}, {PF}={e.get(PF, 'unset')}, STRATA_GR_FORK="
            f"{e.get('STRATA_GR_FORK', 'unset')}, STRATA_PREFILL_V2={e.get('STRATA_PREFILL_V2', 'unset')}), the parent server.py "
            "names the config" if not bad else "ARM ENV FAILED - this start is not the arm: " + "; ".join(bad))
    print(line)
    gate(a, "PASS" if not bad else "FAIL", line[:300])
    return 0 if not bad else 1


def client_state(path):
    """(ok, line): this gate's prompt client = gate 2B's reviewed client, byte for byte"""
    try:
        mine, theirs = Path(path).read_bytes(), PC_2B.read_bytes()
    except OSError as e:
        return False, f"CLIENT FAILED: {type(e).__name__}"
    s = hashlib.sha256(mine).hexdigest()[:12]
    bad = []
    if s != PC_2B_SHA12:
        bad.append(f"its sha256 {s} is not 2B's reviewed {PC_2B_SHA12}")
    if mine != theirs:
        bad.append("it differs from work/r25/gate-0216s2b/prompt_client.py now")
    return not bad, (f"CLIENT OK: prompt_client.py = gate 2B's reviewed client byte for byte (sha256 {s})" if not bad else
                     "CLIENT FAILED: " + "; ".join(bad))


def cmd_client(a):
    ok, line = client_state(a.file)
    print(line)
    gate(a, "PASS" if ok else "FAIL", line[:300])
    return 0 if ok else 1


def e7_hash(prof, label, item):
    """(2A's) the sha256 (16 hex) of an exact7 item's output line"""
    t = (Path(prof) / f"{label}-{item}.out").read_text(errors="replace")
    m = re.search(r"^output\s*:\s*(.*)$", t, re.M)
    return hashlib.sha256((m.group(1) if m else "").encode()).hexdigest()[:16]


def bytes_cmp(d, ref):
    """(2A's) (differ, total, [names]) over D's first.* files against REF's of the same name (a missing one differs)"""
    names = sorted(p.name for p in Path(d).glob("first.*"))
    bad = [n for n in names if not (Path(ref) / n).exists() or (Path(d) / n).read_bytes() != (Path(ref) / n).read_bytes()]
    return len(bad), len(names), bad


def refs_state(p2h, want_sha, e7ref=E7REF, p2h_2a=P2H_2A, prof=PROF, p216=P216, s16e=S16E):
    """((e7_ok, e7_line), (p_ok, p_line)): 2A's two references, intact and of this binary and this config"""
    bad = []
    try:
        r = json.loads(Path(e7ref).read_text())
    except (OSError, ValueError) as e:
        r = {}
        bad.append(f"{e7ref} cannot be read ({type(e).__name__})")
    lab = r.get("label")
    if r:
        if r.get("engine_sha") != want_sha:
            bad.append(f"its engine_sha {r.get('engine_sha')} is not this binary's {want_sha}")
        try:
            if r.get("config_sha") != sha(p2h_2a, 16):
                bad.append(f"its config_sha {r.get('config_sha')} is not 2A's stored P2H.json's ({sha(p2h_2a, 16)})")
            mine, theirs = json.loads(Path(p2h).read_text()), json.loads(Path(p2h_2a).read_text())
            d = sorted(k for k in set(mine) | set(theirs) if k not in ("log", "_comment") and mine.get(k) != theirs.get(k))
            if d:
                bad.append(f"this gate's P2H differs from the config 2A's reference ran ({Path(p2h_2a).name}) in {d}")
        except (OSError, ValueError) as e:
            bad.append(f"the P2H configs cannot be read ({type(e).__name__})")
        items = r.get("items") or {}
        if sorted(items) != sorted(E7_ITEMS):
            bad.append(f"its items are {sorted(items)}")
        for it in E7_ITEMS:
            try:
                h = e7_hash(prof, lab, it)
            except OSError:
                bad.append(f"{lab}-{it}.out is not stored")
                continue
            if h != items.get(it):
                bad.append(f"{lab}-{it}.out hashes to {h}, not the recorded {items.get(it)}")
    e7 = (not bad, f"E7REF OK: 2A's exact7 reference {lab} (engine {r.get('engine_sha')}, config {r.get('config_sha')} = 2A's stored "
          "P2H.json = this gate's P2H apart from the log and the comment); its 7 stored outputs hash as recorded"
          if not bad else "E7REF FAILED: " + "; ".join(bad))
    pb = []
    nd, nf, bl = bytes_cmp(p216, s16e) if Path(p216).is_dir() and Path(s16e).is_dir() else (None, 0, [])
    if nf != 40:
        pb.append(f"{p216} holds {nf} first-token logit files (want 40)")
    elif nd != 0:
        pb.append(f"{nd} of 40 differ from stock S16E's ({' '.join(bl)[:120]}) - 2A recorded 0")
    pr = (not pb, f"P216 OK: 2A's long40 run p216 ({p216}): 40 first-token logit files, byte-equal to stock S16E's (2A's 0 of 40)"
          if not pb else "P216 FAILED: " + "; ".join(pb))
    return e7, pr, lab


def cmd_refs(a):
    (e_ok, e_line), (p_ok, p_line), lab = refs_state(a.p2h, a.sha, *([Path(x) for x in a.paths.split(":")] if a.paths else []))
    for ok, line, gname in ((e_ok, e_line, a.gate_e7), (p_ok, p_line, a.gate_p216)):
        print(line)
        if a.gates and gname:
            with open(a.gates, "a") as f:
                f.write(f"{gname} {'PASS' if ok else 'FAIL'} {line[:500]}\n")
    if a.label_out and lab:
        Path(a.label_out).write_text(lab + "\n")
    return 0 if (e_ok and p_ok) else 1


def promptplan_state(out=None):
    """(ok, line): gate 2B's prompt-plan check, for the two sizes measured here (the cold texts = stage 1's stored plan; the
    follow-ups 4, 3 counted). The short set is not used here"""
    p = pc().plan()
    if out:
        Path(out).write_text(json.dumps(p, indent=1) + "\n")
    bad = []
    try:
        s1 = json.loads(S1_COLDPLAN.read_text())
        diff = [s for s in SIZES if any(s1["sizes"][s].get(k) != p["sizes"][s].get(k) for k in ("text_sha256", "lines", "seed", "needle"))]
        if diff:
            bad.append(f"the cold texts differ from stage 1's stored plan at {', '.join(diff)}")
    except (OSError, ValueError, KeyError) as e:
        bad.append(f"stage 1's stored plan {S1_COLDPLAN} cannot be read ({type(e).__name__})")
    if len(p["warm"]) != 4 or sum(x["counted"] for x in p["warm"]) != 3:
        bad.append("the follow-ups are not 4 with 3 counted")
    line = (f"PROMPT PLAN OK: the cold texts are stage 1's (128k / 200k: sha256 {', '.join(p['sizes'][s]['text_sha256'][:12] for s in SIZES)} "
            f"= results/r25/gate-0216s1/coldplan.json); {len(p['warm'])} follow-ups (3 counted)"
            if not bad else "PROMPT PLAN FAILED: " + "; ".join(bad))
    return not bad, line


def cmd_promptplan(a):
    ok, line = promptplan_state(a.out)
    print(line)
    gate(a, "PASS" if ok else "FAIL", line[:400])
    return 0 if ok else 1


# ------------------------------------------------------------------------------------------------ the window (2B's, VERBATIM)
# (Karl 11-19 22:30, "Open night tonight ... This overrides the 18:00 pause tonight, desk work included"): the one override
# that may stand in for the weekday clause - recorded by `workwin.py set until 07:00 "Karl 11-19 22:30: open night ..."`.
# Any other override (a scoped window, an open-ended one, the night icon) keeps the weekday clause (re-review SHOULD, 11-19).
KARL_NIGHT_1119 = "ok: work window (Karl 11-19 22:30: open night"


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
    if os.environ.get("G2D_NOW"):          # (tests and the mock only)
        now = dt.datetime.strptime(os.environ["G2D_NOW"], "%Y-%m-%d %H:%M")
    ok, line = window_ok(a.minutes, now)
    print(line)
    gate(a, "INFO", line[:300])
    return 0 if ok else 2


# ------------------------------------------------------------------------------------------------ steps 1-2 (exact7, long40)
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


def acted_state(prof, label, part):
    """(ok, line): acted_e7 - the switch's path ran in the arm's exact7 prompt items (the docstring's step 1)"""
    bad, info = [], []
    for it in E7_PROMPT_ITEMS:
        p = Path(prof) / f"{label}-{it}.err"
        t = p.read_text(errors="replace") if p.exists() else ""
        if STREAM_CLI not in t:
            bad.append(f"{it}: no '{STREAM_CLI}' line")
        if part == "d2":
            n = [int(x) for x in PF_RE.findall(t)]
            info.append(f"{it} {sum(n)} prefixes")
            if it != "x-p2000" and not (n and sum(n) > 0):
                bad.append(f"{it}: no 'strata KV prefetch: N layer prefixes' line with N > 0 ({n or 'no line'})")
    what = ("the staged path in x-p2000 / x-32k / x-112k (KV streaming at 131072)" if part == "d1" else
            f"the staged path and the prefetch in x-32k / x-112k ({', '.join(info)})")
    return not bad, (f"ACTED: {what}" if not bad else "NOT ACTED: " + "; ".join(bad))


def cmd_acted(a):
    ok, line = acted_state(a.prof, a.label, a.part)
    print(line)
    gate(a, "PASS" if ok else "FAIL", line[:400])
    return 0


def cmd_bytes(a):
    nd, nf, bad = bytes_cmp(a.dir, a.ref)
    ok = nf == 40 and nd == 0
    line = (f"{nd} of {nf} first-token logit files differ from {Path(a.ref).name} ({a.ref})"
            + (f": {' '.join(bad)[:300]}" if bad else (" - byte-identical" if nf else " - no logit files"))
            + ("" if nf == 40 else f" (want 40 files)"))
    print(line + (" -> PASS" if ok else " -> FAIL"))
    gate(a, "PASS" if ok else "FAIL", line[:500])
    return 0


def cmd_pfystream(a):
    p = Path(a.dir) / "stderr.txt"
    t = p.read_text(errors="replace") if p.exists() else ""
    ns = t.count("KV streaming:")
    pf = [int(x) for x in PF_RE.findall(t)]
    line = (f"the long40 engine's log: {ns} 'KV streaming' line(s) (expected 0: pf_yardstick runs without --kv-resident, so "
            f"neither switch acts there); {len(pf)} 'KV prefetch' line(s), {sum(pf)} prefixes")
    print(line)
    gate(a, "INFO", line[:300])
    return 0


# ------------------------------------------------------------------------------------------------ start lines (2B's + the arm)
def startlines_state(texts, env_dump):
    """(ok, line): (gate 2B's, verbatim) all five wanted lines (v2's among them), none of the unwanted, the fork off in the
    engine's environment"""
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


def arm_lines_state(texts, env_dump, letter):
    """(ok, line): 2D's part of sl_TAG - the staged path in use, both switches as the arm's in the dumped environment, the
    prefetch line only (and then with N > 0) on a PK start"""
    txt = "".join(texts)
    bad = []
    if STREAM_SRV not in txt:
        bad.append(f"no '{STREAM_SRV}' start line (the staged path, where both switches act)")
    try:
        d = json.loads(Path(env_dump).read_text()) if env_dump else None
    except (OSError, ValueError):
        d = None
    if d and len(d.get("procs") or []) == 1:
        p = d["procs"][0]
        for where in ("engine", "server"):
            e = p.get(where) or {}
            for k, v in WANT_SW[letter].items():
                if e.get(k) != v:
                    bad.append(f"{where} {k}={e.get(k, 'unset')} (want {v if v is not None else 'unset'})")
    else:
        bad.append("no environment record of exactly one engine (armenv --dump)")
    pf = [int(x) for x in PF_RE.findall(txt)]
    if letter == "K" and not (pf and sum(pf) > 0):
        bad.append(f"no 'strata KV prefetch: N layer prefixes' line with N > 0 ({pf or 'no line'}): the prefetch did not run")
    if letter != "K" and pf:
        bad.append(f"{len(pf)} 'strata KV prefetch' line(s) on a start that does not set it")
    ok_ = (f"the staged path in use; {DMA}={WANT_SW[letter][DMA]}, {PF}={WANT_SW[letter][PF] or 'unset'} in the engine and the "
           f"server" + (f"; the prefetch ran ({sum(pf)} layer prefixes in {len(pf)} prompt run(s))" if letter == "K" else "; no prefetch line"))
    return not bad, (ok_ if not bad else "; ".join(bad))


def cmd_startlines(a):
    texts = []
    for f in [a.startlog] + list(a.serverlog or []):
        try:
            texts.append(Path(f).read_text(errors="replace"))
        except OSError:
            pass
    ok1, line1 = startlines_state(texts, a.env)
    ok2, line2 = arm_lines_state(texts, a.env, a.letter)
    ok = ok1 and ok2
    line = f"{line1}; {line2}"
    print(line + (" -> PASS" if ok else " -> FAIL"))
    gate(a, "PASS" if ok else "FAIL", line[:600])
    return 0


def cold_order(part):
    """the starts in gap order: per pass, per size, P2 then the arm (odd passes) / the arm then P2 (even) - 2B's form"""
    x = LETTER[part]
    out = []
    for k in range(1, CP_PASSES + 1):
        for s in SIZES:
            for arm in (("P", x) if k % 2 else (x, "P")):
                out.append((f"c{s[:-1]}{arm}{k}", s, arm))
    return out


def cold_tags(size, arm):
    return [f"c{size[:-1]}{arm}{k}" for k in range(1, CP_PASSES + 1)]


def all_tags(part):
    return [t for t, _, _ in cold_order(part)]


def counted(o, g, part, stop_tags=()):
    """the starts that served (an engine-log slice) and count (start gates clean), not named by a kernel stop"""
    return [t for t in all_tags(part) if (Path(o) / "englog" / f"{t}.englog").exists() and start_counts(g, t)[0] and t not in stop_tags]


def startlines_all(o, g, part, stop_tags=()):
    """(PASS / FAIL / NOT-DECIDED, line): every counted start's sl_TAG (both arms)"""
    gs = tup(g)
    cp = counted(o, gs, part, stop_tags)
    if not cp:
        return "NOT-DECIDED", "startlines_all: no counted start"
    miss = [t for t in cp if f"sl_{t}" not in gs]
    bad = [t for t in cp if f"sl_{t}" in gs and gs[f"sl_{t}"][0] != "PASS"]
    if bad:
        return "FAIL", f"startlines_all: {len(bad)} of {len(cp)} counted starts fail ({', '.join(bad)}) - first: {gs['sl_' + bad[0]][1][:260]}"
    if miss:
        return "NOT-DECIDED", f"startlines_all: {len(miss)} of {len(cp)} counted starts were not checked ({', '.join(miss)})"
    return "PASS", (f"startlines_all: {len(cp)} of {len(cp)} counted starts - 5/5 wanted lines, none unwanted, the fork off and v2 "
                    f"on, the staged path in use and the switches as each arm's (the prefetch ran on every {ARMNAME['d2']} start; "
                    "no prefetch line elsewhere)")


# ------------------------------------------------------------------------------------------------ step 3 (cold, 2B's method)
def rel_noise(b, x, floor):
    """(2B's) max(the larger half-range relative to mean(B), 2 SE of the difference from the pooled per-start sd, FLOOR)"""
    R = r24()
    mb = sum(b) / len(b)
    half = max((max(b) - min(b)) / 2 / mb, (max(x) - min(x)) / 2 / mb)
    _g, _c, se = R.guard(b, x, 0.0)
    return max(half, se, floor)


def cold_rec(recs):
    """(2B's) the cold record: the first one of class cold"""
    for r in recs:
        if r.get("class", "cold") == "cold":
            return r
    return None


def cold_size(o, g, size, part, base="P"):
    """the docstring's step 3 at one size: (FASTER / WITHIN NOISE / SLOWER / NOT DECIDED, line, data). BASE / the arm: the
    tag letters (the selftest reads 2B's stored gate with base B, arm P)"""
    x = LETTER[part] if part in LETTER else part
    rows, left = {}, []
    for arm in (base, x):
        rows[arm] = []
        for t in cold_tags(size, arm):
            ok, why = start_counts(g, t)
            rec = cold_rec(read_jsonl(Path(o) / "cold" / t / "rec.jsonl")) if ok else None
            if not ok:
                left.append(f"{t} ({why})")
            elif not rec or rec.get("finish") == "error" or not rec.get("prompt_tok_s") or rec.get("ttft_s") is None:
                left.append(f"{t} (no answer / stats line / TTFT)")
            elif not rec.get("cold"):
                left.append(f"{t} (not cold: {(rec.get('eng') or {}).get('reused')} tokens reused)")
            else:
                rows[arm].append(rec)
    B, X = rows[base], rows[x]
    an = ARMNAME.get(part, x)
    head = f"COLD {size} (a fresh server's first prompt, P2 vs {an}; 2B's method)"
    if len(B) < MIN_COLD or len(X) < MIN_COLD:
        return "NOT DECIDED", f"{head}: NOT DECIDED - {len(B)} P2 / {len(X)} {an} counted starts (want {MIN_COLD} a side); left out: {', '.join(left) or 'none'}", {}
    tb, tx = [r["eng"]["prompt"] for r in B], [r["eng"]["prompt"] for r in X]
    if abs(mean(tx) / mean(tb) - 1) > TOK_MATCH:
        return "NOT DECIDED", f"{head}: NOT DECIDED - not the same work: prompt tokens P2 {mean(tb):.0f} vs {an} {mean(tx):.0f}", {}
    rb, rx = [r["prompt_tok_s"] for r in B], [r["prompt_tok_s"] for r in X]
    fb, fx = [r["ttft_s"] for r in B], [r["ttft_s"] for r in X]
    rc, rn = mean(rx) / mean(rb) - 1, rel_noise(rb, rx, COLD_FLOOR)
    fc, fn = mean(fx) / mean(fb) - 1, rel_noise(fb, fx, COLD_FLOOR)
    slow = [w for w, d in (("prompt tok/s", rc < -rn), ("TTFT", fc > fn)) if d]
    fast = rc > rn and fc < -fn
    v = "SLOWER" if slow else "FASTER" if fast else "WITHIN NOISE"
    why = (f" ({', '.join(slow)} beyond noise)" if slow else " (prompt tok/s and TTFT both beyond noise)" if fast else
           (f" (faster beyond noise in {'prompt tok/s' if rc > rn else 'TTFT'} only: FASTER needs both)" if (rc > rn or fc < -fn) else ""))
    wrong = [r for r in B + X if not r.get("answer_ok")]
    line = (f"{head}: {v}{why} - prompt tok/s (engine) P2 {mean(rb):,.0f} -> {an} {mean(rx):,.0f} ({100 * rc:+.2f} %, noise "
            f"{100 * rn:.2f} %); TTFT P2 {mean(fb):.2f} -> {an} {mean(fx):.2f} s ({100 * fc:+.2f} %, noise {100 * fn:.2f} %); "
            f"{len(B)} v {len(X)} starts, {mean(tb):,.0f} prompt tokens" + (f"; left out: {', '.join(left)}" if left else "")
            + (f"; (info) the needle answer wrong in {len(wrong)} start(s)" if wrong else "; (info) every needle answer right"))
    return v, line, {"rate": rc, "rate_noise": rn, "ttft": fc, "ttft_noise": fn, "n": (len(B), len(X)), "left": left}


def cold_lines(o, part, g=None, base="P"):
    g = read_gates(o) if g is None else g
    return {s: cold_size(o, tup(g), s, part, base) for s in SIZES}


def cmd_cold(a):
    for s, (v, line, _) in cold_lines(a.outdir, a.part).items():
        print(line)
    return 0


def warm_read(r):
    """(2B's) (read, bound): a follow-up's engine read count and the read-count rule's bound = (its prompt tokens - the previous
    request's prompt tokens) + 64; bound None: no previous prompt (then the client's own flag decides)"""
    e = r.get("eng") or {}
    if r.get("prev_prompt") is None or e.get("prompt") is None:
        return e.get("read"), None
    return e.get("read"), e["prompt"] - r["prev_prompt"] + WARM_READ_MARGIN


def warm_info(o, g, part):
    """(INFO lines, flags): the follow-ups per size and arm - their mean TTFT (3 counted) and 2B's read-count rule on every
    answered one; a re-read is a FLAG naming the start (on either arm)"""
    gs = tup(g)
    x = LETTER[part]
    lines, flags = [], []
    for s in SIZES:
        tt, rr = {"P": [], x: []}, {"P": [], x: []}
        for arm in ("P", x):
            for t in cold_tags(s, arm):
                if not start_counts(gs, t)[0]:
                    continue
                ws = [r for r in read_jsonl(Path(o) / "cold" / t / "rec.jsonl") if r.get("class") == "warm"]
                ans = [r for r in ws if r.get("finish") != "error" and r.get("eng") and r.get("ttft_s") is not None]
                for r in ans:
                    rd, bd = warm_read(r)
                    if (bd is None and not r.get("warm")) or (bd is not None and rd is not None and rd > bd):
                        rr[arm].append(f"{t} {str(r.get('name', '?')).rsplit('-', 1)[-1]} read {rd} > {bd}")
                good = [r["ttft_s"] for r in ans if r.get("counted")]
                if len(good) == 3:
                    tt[arm].append(mean(good))
        an = ARMNAME[part]
        lines.append(f"WARM {s} (INFO: neither switch is on a follow-up's read): TTFT of the 3 counted follow-ups P2 "
                     + (f"{mean(tt['P']):.3f}" if tt["P"] else "-") + f" v {an} " + (f"{mean(tt[x]):.3f}" if tt[x] else "-")
                     + f" s over {len(tt['P'])} / {len(tt[x])} starts; re-reads: " + ("; ".join(rr["P"] + rr[x]) or "none"))
        for arm, nm in (("P", "P2"), (x, an)):
            if rr[arm]:
                flags.append(f"warm {s}: follow-up re-read defect on {nm}: a follow-up must read only the last answer + the new "
                             f"message - {'; '.join(rr[arm])[:240]}")
    return lines, flags


def needles(o, g, part):
    """(2B's form) (line, short line, counts, flag): every answer checked, per arm, over the counted starts"""
    gs = tup(g)
    x = LETTER[part]
    an = ARMNAME[part]
    cnt = {a: {"cold": [0, 0], "warm": [0, 0]} for a in ("P", x)}
    wrong = []
    for t, s, arm in cold_order(part):
        if not start_counts(gs, t)[0]:
            continue
        for r in read_jsonl(Path(o) / "cold" / t / "rec.jsonl"):
            k = r.get("class", "cold")
            if k not in ("cold", "warm") or r.get("finish") == "error" or not r.get("eng"):
                continue
            cnt[arm][k][1] += 1
            cnt[arm][k][0] += bool(r.get("answer_ok"))
            if not r.get("answer_ok"):
                wrong.append(f"{t} {r.get('name')} ({str(r.get('content', ''))[:24]!r})")
    f = lambda a, k: f"{cnt[a][k][0]}/{cnt[a][k][1]}"   # noqa: E731
    short = f"NEEDLES cold P2 {f('P', 'cold')}, {an} {f(x, 'cold')}; warm P2 {f('P', 'warm')}, {an} {f(x, 'warm')} (INFO)"
    line = (f"NEEDLES (INFO, as 2B: the cold codes, the follow-ups' code / line / colour / place): cold P2 {f('P', 'cold')} v {an} "
            f"{f(x, 'cold')}; warm follow-ups P2 {f('P', 'warm')} v {an} {f(x, 'warm')} right"
            + (f"; wrong: {'; '.join(wrong[:8])}" + (f" (+{len(wrong) - 8} more)" if len(wrong) > 8 else "") if wrong else ""))
    wb = sum(c[1] - c[0] for c in cnt["P"].values())
    wx = sum(c[1] - c[0] for c in cnt[x].values())
    flag = f"{an} answered {wx} check(s) wrong, P2 {wb} (the needle answers are INFO; see the NEEDLES line)" if wx > wb else ""
    return line, short, cnt, flag


# ------------------------------------------------------------------------------------------------ the exactness verdict
def exactness(g):
    """(EXACT / NOT EXACT / NOT DECIDED, line, [not exact], [not decided], [flags]) - the docstring's rule"""
    st = lambda k: g.get(k, ("MISSING", ""))[0]   # noqa: E731
    de = lambda k: g.get(k, ("", ""))[1]          # noqa: E731
    ne, nd, fl, parts = [], [], [], []
    e7 = st("e7_arm")
    if e7 == "PASS":
        parts.append(f"exact7 7/7 vs 2A's reference ({de('e7_arm')[:80]})")
    elif e7 == "FAIL" and "slots MATCHED" in de("e7_arm"):
        c = st("e7_ctl")
        if c == "PASS":
            ne.append(f"exact7: {de('e7_arm')[:100]}; P2 reproduced 2A's reference 7/7 in this gap (e7_ctl PASS)")
        elif c == "FAIL":
            nd.append(f"exact7 (the arm {de('e7_arm')[:80]}, but P2 did not reproduce 2A's reference either: {de('e7_ctl')[:80]})")
            fl.append(f"exact7: P2 did not reproduce 2A's reference in this gap ({de('e7_ctl')[:120]})")
        else:
            nd.append(f"exact7 (the arm {de('e7_arm')[:80]}; the P2 control did not run: {c})")
    elif e7 == "FAIL":
        nd.append(f"exact7 (slots not MATCHED: {de('e7_arm')[:100]} - exact7 compares only at MATCHED slots)")
    else:
        nd.append(f"exact7 ({e7}: the arm's run not done or left out)")
    b = st("bytes_arm")
    if b == "PASS":
        parts.append("long40 0 of 40 logit files differ from 2A's p216")
    elif b == "FAIL":
        c = st("bytes_ctl")
        if c == "PASS":
            ne.append(f"long40 bytes: {de('bytes_arm')[:120]}; P2 reproduced p216 in this gap (bytes_ctl PASS)")
        elif c == "FAIL":
            nd.append(f"long40 bytes (the arm {de('bytes_arm')[:60]}, but P2 did not reproduce p216 either)")
            fl.append(f"long40: P2 did not reproduce 2A's p216 in this gap ({de('bytes_ctl')[:120]})")
        else:
            nd.append(f"long40 bytes (the arm {de('bytes_arm')[:60]}; the P2 control did not run: {c})")
    else:
        nd.append(f"long40 bytes ({b}: the arm's long40 not done or left out)")
    k2, k3 = st("kl2_arm"), st("kl3_arm")
    kls = f"kl2 {k2}, kl3 {k3}"
    if b == "PASS" and (k2, k3) != ("PASS", "PASS"):
        if "MISSING" in (k2, k3):
            nd.append(f"kl2 / kl3 ({kls})")
        else:
            nd.append(f"kl2 / kl3 ({kls} with the bytes identical to p216: a contradiction)")
            fl.append(f"long40: {kls} although the 40 files equal p216's, which passed both in 2A (did a reference change?)")
    v = "NOT EXACT" if ne else "NOT DECIDED" if nd else "EXACT"
    line = (f"{v}" + (f" - {'; '.join(ne)}" if ne else "") + (f"{' - ' if not ne else '; '}not decided: {'; '.join(nd)}" if nd else "")
            + (f" - {'; '.join(parts)}; {kls} (the bytes rule)" if v == "EXACT" else f" [{kls}]"))
    return v, line, ne, nd, fl


# ------------------------------------------------------------------------------------------------ the rules text
def rules_text():
    shas = "\n".join(f"  {p.relative_to(WS)} {sha(p, 16) if p.exists() else 'MISSING'}" for p in RULE_FILES)
    return (__doc__.strip() + "\n\nThe files this gate runs, imports or reads as configs and references (sha256, first 16 hex, at "
            "the freeze):\n" + shas + "\n")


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
    """the step a gate belongs to: fatal_c128P1 -> c128P1, env_pd216_e7 -> e7pd216, env_pfy -> pfy"""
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


def decide(o, part):
    """-> (checks, names, lines, result line, json, verdict lines)"""
    o = Path(o)
    g = read_gates(o)
    s = lambda k: g.get(k, ("MISSING", ""))[0]   # noqa: E731
    reasons, missing, flags = [], [], []
    gn, an, x = GATE_NAME[part], ARMNAME[part], LETTER[part]
    rp = o / "rules.txt"
    rsha = hashlib.sha256(rp.read_bytes()).hexdigest()[:12] if rp.exists() else "missing"
    if not rp.exists() or rp.read_text() != rules_text():
        flags.append(f"the rule text (or a file it names) differs from the one frozen at the gap's start (rules.txt {rsha})")
    pp = o / "part.txt"
    if pp.exists() and pp.read_text().strip() != part:
        flags.append(f"part.txt says {pp.read_text().strip()!r}, decide was asked for {part!r}")
    sc = stop_scope(o, g)
    seen_stop = []

    def at_stop(k):
        if not sc:
            return False
        i = sc[2].get(k, -1)
        return ((sc[0] is not None and sc[0] <= i < sc[3])
                or (k.startswith(START_FAIL + START_VOID) and gate_tag(k) in sc[1] and i < sc[3]))
    req = REQUIRED + (REQUIRED_D2 if part == "d2" else [])
    for k in req:
        if s(k) == "MISSING":
            missing.append(k)
        elif s(k) != "PASS" and at_stop(k):
            seen_stop.append(f"{k} {s(k)}")
        elif s(k) != "PASS" and NO_ENGINE_RE.search(g[k][1]):
            missing.append(f"{k} (left out: {g[k][1][:100]})")
        elif s(k) in ("NOT-DECIDED", "SKIP", "NOTRUN"):
            missing.append(f"{k} ({s(k)}: {g[k][1][:140]})")
        elif s(k) != "PASS":
            reasons.append((k, f"{k}: {s(k)} {g[k][1]}".strip()[:300]))
    for k in sorted(g):
        if is_info(k) or k in req or k in EXACT_KEYS or k.startswith("sl_"):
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
                       + (f"; seen at the stop (not judged as the arm's): {', '.join(seen_stop)}" if seen_stop else ""))
    if s("priority") == "FAIL":
        stopped.append(f"the priority rule stopped the gap ({g['priority'][1][:160]})")
    if s("kcheck_after") == "FAIL":
        stopped.append(f"the kernel check after the gap failed ({g['kcheck_after'][1][:160]}); kwatch not cleared")
    for k, (s_, d_) in sorted(g.items()):
        if k.startswith("priority_") and k != "priority_override" and s_ == "INFO":
            flags.append(f"the priority check could not read the watch state ({k}): {d_[:120]}")
    stags = tuple(sc[1]) if sc else ()
    slv, sll = startlines_all(o, g, part, stags)
    if slv == "FAIL":
        reasons.append(("startlines_all", sll[:300]))
    elif slv != "PASS":
        missing.append(f"startlines_all ({sll[:140]})")
    # the exactness: a stop inside a step makes that step's gates "seen at the stop" (not decided)
    gx = dict(g)
    for k in EXACT_KEYS:
        if k in gx and at_stop(k):
            seen_stop.append(f"{k} {s(k)}")
            gx.pop(k)
    ex, exl, ex_ne, ex_nd, ex_fl = exactness(gx)
    flags += ex_fl
    cold = cold_lines(o, part, g)
    wl, wfl = warm_info(o, g, part)
    nl, nshort, ncnt, nflag = needles(o, g, part)
    flags += wfl
    if nflag:
        flags.append(f"needles: {nflag}")
    arm_flags = [f for f in wfl if f" on {an}:" in f] + ([nflag] if nflag else [])
    slow = [z for z in SIZES if cold[z][0] == "SLOWER"]
    und = [f"cold {z}" for z in SIZES if cold[z][0] == "NOT DECIDED"]
    fast_all = all(cold[z][0] == "FASTER" for z in SIZES)
    checks = "FAIL" if reasons else "INCOMPLETE" if (missing or stopped) else "PASS"
    names = ([k for k, _ in reasons] if checks == "FAIL" else
             (["stopped"] if stopped else []) + [m.split(" (")[0] for m in missing] if checks == "INCOMPLETE" else [])
    nd_all = list(dict.fromkeys(names + (["exactness"] if ex == "NOT DECIDED" else []) + und)) if checks != "FAIL" else []
    up = lambda v: [z.upper() for z in v]   # noqa: E731
    if checks == "FAIL":
        nd_ = [m_.split(" (")[0] for m_ in missing] + (["exactness"] if ex == "NOT DECIDED" else []) + und
        stage = (f"{gn} FAIL ({', '.join(dict.fromkeys(names))})" + (" - and the gap was STOPPED" if stopped else "")
                 + (f"; also not decided: {', '.join(dict.fromkeys(nd_))}" if nd_ else ""))
        adopt = "NO (a check failed)"
    elif ex == "NOT EXACT":
        stage = f"{gn} {an}: NOT ADOPTABLE - NOT EXACT" + (f" - and not decided: {', '.join(n_ for n_ in nd_all if n_ != 'exactness')}"
                                                           if [n_ for n_ in nd_all if n_ != "exactness"] else "")
        adopt = "NO (not exact)"
    elif slow:
        stage = f"{gn} {an}: NOT ADOPTABLE - SLOWER AT {', '.join(up(slow))}" + (f" - and not decided: {', '.join(nd_all)}" if nd_all else "")
        adopt = "NO (slower)"
    elif nd_all:
        stage = f"{gn} NOT DECIDED ({', '.join(nd_all)})"
        adopt = "NOT DECIDED"
    elif fast_all and not arm_flags:
        stage = f"{gn} {an}: ADOPTABLE - EXACT, FASTER AT 128K AND 200K (a proposal: Karl decides; nothing switches)"
        adopt = "YES (a proposal)"
    elif fast_all:
        stage = f"{gn} {an}: NOT ADOPTABLE AS MEASURED - EXACT and FASTER, but a FLAG on {an}: {arm_flags[0][:120]}"
        adopt = "NO (a FLAG on the arm: for review)"
    else:
        wn = [z for z in SIZES if cold[z][0] == "WITHIN NOISE"]
        stage = f"{gn} {an}: NOT ADOPTABLE - WITHIN NOISE AT {', '.join(up(wn))} (EXACT; Karl 11-19 wants faster beyond the 1 % noise)"
        adopt = "NO (within noise)"
    k_, v_ = SWITCH[part]
    v_ex = f"EXACTNESS {exl}"[:600] + f" | {EXACT_BASIS}"
    v_cold = "COLD " + ", ".join(f"{z.upper()} {cold[z][0]}" for z in SIZES)
    head = [f"v0.2.16 PORT GATE {gn} (work/r25/gate-0216s2d/gap-gate0216s2d.sh {part}; rules gate0216s2d_rules.py, frozen {rsha}): "
            f"{an} = P2 + {k_}={v_} (the only change) vs P2 (r25-port0216-s2.json on engine-r25p0216s2); one arm on its own - "
            "nothing switches",
            f"VERDICT: {stage}",
            f"ADOPTABLE: {adopt}",
            v_ex] + [cold[z][1] for z in SIZES] + wl + [nl, DECODE_LINE,
            f"START LINES, THE STAGED PATH AND THE SWITCHES ON EVERY COUNTED START: {slv} - {sll[:400]}"]
    head += [f"STOPPED: {z}; the daily was brought back (see result.txt)" for z in stopped]
    body = [f"{gn} CHECKS (the build / config / pin / reference checks, the start gates, the start lines, lossless, lost answers): "
            f"{checks}"]
    body += [f"  - {r}" for _, r in reasons] + [f"  - not run / not decided / left out: {m_}" for m_ in missing]
    for k in INFO_KEYS:
        if k in g:
            body.append(f"  (info) {k}: {g[k][0]} {g[k][1]}"[:700])
    for k in ("e7_arm", "e7_ctl", "bytes_arm", "bytes_ctl", "kl2_arm", "kl3_arm", "guards", "acted_e7"):
        if k in g:
            body.append(f"  (exactness) {k}: {g[k][0]} {g[k][1]}"[:600])
    for k in sorted(g):
        if k.startswith(("pcie_", "skip_", "info_swap_")):
            body.append(f"  (info) {k}: {g[k][1][:160]}")
    body += [f"FLAG {f}" for f in flags]
    body.append("NOT COVERED here: decode (not on either switch's path); the two switches together (each is judged alone "
                "against P2) and the 16K / warm / short prompts as judged parts - both go to the final port-vs-daily "
                "comparison on exactly the served config (Karl 11-19); the other pinned defaults (MTP batch F16, window warm, "
                "the oomd pacer, the SSD tier, conversation spill, OWN_CPU_QUANT), the tool-markup retry.")
    nxt = ("Karl decides whether to adopt it; then the final port-vs-daily comparison on exactly the served config (Karl 11-19)"
           if adopt.startswith("YES") else ("2D-2 (KV prefetch) is next on its own review and .ready" if part == "d1" else
                                            "the rest of 2D (STAGE2-PLAN item 3) comes later") + "; Karl decides")
    body.append(f"NEXT: {nxt}. Nothing switches (8080 stays the daily); every line here is a measurement reported to Karl.")
    rl = f"{stage} | EXACTNESS {ex} ({EXACT_BASIS}) | {v_cold} | {nshort}"
    res = {"rules_sha": rsha, "part": part, "gate": gn, "arm": an, "switch": {k_: v_}, "verdict": stage, "adoptable": adopt,
           "checks": checks, "names": names, "reasons": [r for _, r in reasons], "missing": missing, "stopped": stopped,
           "seen_at_the_stop": seen_stop, "exactness": {"verdict": ex, "line": exl, "not_exact": ex_ne, "not_decided": ex_nd},
           "cold": {z: {"verdict": v[0], **v[2]} for z, v in cold.items()}, "needles": ncnt,
           "startlines": {"verdict": slv, "why": sll}, "flags": flags, "result_line": rl}
    verdict = [stage, f"EXACTNESS {exl}"[:330] + f" | {EXACT_BASIS}", v_cold, nshort, DECODE_LINE, NEXT_LINE]
    return checks, names, head + body, rl, res, verdict


def cmd_decide(a):
    o = Path(a.outdir)
    checks, names, lines, rl, res, verdict = decide(o, a.part)
    txt = "\n".join(lines) + "\n"
    (o / "decision.txt").write_text(txt)
    (o / "decision.json").write_text(json.dumps(res, indent=1, default=str) + "\n")
    (o / "verdict.txt").write_text("\n".join(verdict) + "\n")
    (o / "result-line.txt").write_text(rl + "\n")
    if not a.quiet:
        print(txt, end="")
    return 0


# ------------------------------------------------------------------------------------------------ selftest
def client_start(o, tag, size, **fs):
    """(2B's) a cold start's records made by THE REAL CLIENT (prompt_client.run) against its fake server: OUTDIR/cold/TAG"""
    C = pc()
    d = Path(o, "cold", tag)
    d.mkdir(parents=True, exist_ok=True)
    el = d.parent / f"{tag}.elog"
    el.write_text("")
    with contextlib.redirect_stdout(io.StringIO()):
        rc = C.run("http://127.0.0.1:1", str(d), size, "m", str(el), 0, post=C.FakeServer(str(el), **fs), wait_s=1, settle_s=0)
    return rc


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
    # 1. the window rule is gate 2B's, verbatim (the function's source and its constant)
    r2b = load("gate0216s2b_rules_g2d", RULES_2B)
    check("window_ok and KARL_NIGHT_1119 are gate 2B's, verbatim (inspect.getsource equal; the constant equal)",
          inspect.getsource(window_ok) == inspect.getsource(r2b.window_ok) and KARL_NIGHT_1119 == r2b.KARL_NIGHT_1119)
    wst = root / "ww.json"
    wst.write_text("[]")
    cases = [("2026-11-20 09:00", 90, True), ("2026-11-20 16:35", 90, False), ("2026-11-21 10:00", 90, False),
             ("2026-11-20 06:30", 30, False), ("2026-11-20 16:30", 90, True), ("2026-11-20 16:40", 80, True)]
    res_w = [window_ok(m, dt.datetime.strptime(t_, "%Y-%m-%d %H:%M"), {"WORKWIN_NOW": t_, "WORKWIN_STATE": str(wst)})[0] for t_, m, _ in cases]
    check("window: Fri 09:00 +90 ok; Fri 16:35 +90 (ends 18:05) no; Sat no; 06:30 no; Fri 16:30 +90 ok; Fri 16:40 +80 (begin) ok",
          res_w == [x for _, _, x in cases], res_w)
    t5, t6 = dt.datetime(2026, 11, 20, 20, 0).timestamp(), dt.datetime(2026, 11, 21, 7, 0).timestamp()
    wni = root / "ww-icon.json"
    wni.write_text(json.dumps([{"day": "2026-11-20", "mode": "night", "start": t5, "end": t6, "why": "Run GPU work tonight (icon)"}]))
    ri_ = window_ok(60, dt.datetime(2026, 11, 20, 21, 0), {"WORKWIN_NOW": "2026-11-20 21:00", "WORKWIN_STATE": str(wni)})
    check("window: the night icon (any override but Karl's 11-19 open night) keeps the weekday clause -> no", not ri_[0], ri_)
    # 2. the cold rule = 2B's cold numbers on 2B's stored gate (base B = the daily, arm letter P = P2), its own words
    g2b = tup(read_gates(WS / "results/r25/gate-0216s2b"))
    cl = cold_lines(WS / "results/r25/gate-0216s2b", "P", g2b, base="B")
    check("2B's stored cold starts through this rule (B as the base, P2 as the arm; 2B's 3 passes, the 4th tag absent): 4,578 -> "
          "4,614 (+0.79 %, noise 1.00 %) and 4,375 -> 4,397 (+0.50 %) as 2B printed - WITHIN NOISE at both (2B said 'at least "
          "as fast'; neither is FASTER)",
          cl["128k"][0] == "WITHIN NOISE" and cl["200k"][0] == "WITHIN NOISE" and "P2 4,578 -> P 4,614 (+0.79 %, noise 1.00 %)" in cl["128k"][1]
          and "3 v 3 starts" in cl["128k"][1]
          and "P2 4,375 -> P 4,397 (+0.50 %" in cl["200k"][1] and "TTFT P2 28.07 -> P 27.85 s" in cl["128k"][1],
          [v[1][:240] for v in cl.values()])
    # 3. the cold rule on records made by THE REAL CLIENT (2B's FakeServer): equal / faster / slower / one measure only
    jit = lambda k: 1.0 + 0.002 * (k - 2)   # noqa: E731   (2B's mock jitter)

    def cdir(name, part, rate=lambda s_, a, k: 1.0, extra=None, **fs):
        o = root / name
        g = {}
        for t, s_, arm in cold_order(part):
            k = int(t[-1])
            kw = dict(fs)
            kw.update((extra or (lambda s__, a_, k_: {}))(s_, arm, k))
            client_start(o, t, s_, rate=4400 * jit(k) * rate(s_, arm, k), warm_ms=round(40 * jit(k)), **kw)
            g[f"env_{t}"] = ("PASS", "")
        return o, g
    o, g = cdir("c-same", "d1")
    cl = cold_lines(o, "d1", g)
    check("cold (the real client's records): PD = P2 -> WITHIN NOISE at 128k and 200k, 4 v 4, the needles right",
          all(v[0] == "WITHIN NOISE" for v in cl.values()) and "4 v 4 starts" in cl["128k"][1] and "every needle answer right" in cl["200k"][1],
          [v[1][:220] for v in cl.values()])
    o, g = cdir("c-fast", "d1", rate=lambda s_, a, k: 1.03 if a == "D" else 1.0)
    cl = cold_lines(o, "d1", g)
    check("cold: PD's read 3 % faster -> FASTER at both sizes (prompt tok/s and TTFT both beyond noise)",
          all(v[0] == "FASTER" for v in cl.values()) and "(prompt tok/s and TTFT both beyond noise)" in cl["128k"][1], [v[1][:220] for v in cl.values()])
    o, g = cdir("c-slow", "d2", rate=lambda s_, a, k: 0.95 if (a == "K" and s_ == "200k") else 1.0)
    cl = cold_lines(o, "d2", g)
    check("cold (d2): PK 5 % slower at 200k -> SLOWER at 200k (named), WITHIN NOISE at 128k",
          cl["200k"][0] == "SLOWER" and "(prompt tok/s, TTFT beyond noise)" in cl["200k"][1] and cl["128k"][0] == "WITHIN NOISE", [v[1][:220] for v in cl.values()])
    o, g = cdir("c-small", "d1", rate=lambda s_, a, k: 1.006 if a == "D" else 1.0)
    cl = cold_lines(o, "d1", g)
    check("cold: PD 0.6 % faster (inside the 1 % floor) -> WITHIN NOISE, not FASTER", all(v[0] == "WITHIN NOISE" for v in cl.values()),
          [v[1][:220] for v in cl.values()])
    o, g = cdir("c-ttft", "d1", rate=lambda s_, a, k: 1.03 if a == "D" else 1.0, extra=lambda s_, a, k: {"ttft_add": 1.5} if a == "D" else {})
    cl = cold_lines(o, "d1", g)
    check("cold: PD's engine read 3 % faster but its TTFT 1.5 s longer -> SLOWER (TTFT), never FASTER", cl["128k"][0] == "SLOWER"
          and "(TTFT beyond noise)" in cl["128k"][1], cl["128k"][1][:260])
    o, g = cdir("c-left", "d1")
    g["swap_c128D2"] = ("FAIL", "synthetic")
    g["rc_c128D3"] = ("FAIL", "synthetic")
    g["timeout_c128D4"] = ("FAIL", "synthetic")
    cl = cold_lines(o, "d1", g)
    check("cold: three PD starts left out at 128k (swap_, rc_, timeout_) -> NOT DECIDED (4 v 1, want 2 a side), named; 200k decided",
          cl["128k"][0] == "NOT DECIDED" and "c128D2 (swap_c128D2 FAIL)" in cl["128k"][1] and cl["200k"][0] == "WITHIN NOISE", cl["128k"][1])
    wl, wfl = warm_info(root / "c-same", cdir("c-same2", "d1")[1], "d1")
    check("warm INFO on the real client's records: per size, the 3 counted follow-ups' TTFT, no re-read, no FLAG",
          len(wl) == 2 and "over 4 / 4 starts; re-reads: none" in wl[0] and not wfl, wl)
    o, g = cdir("c-reread", "d2", extra=lambda s_, a, k: {"reread": (200, None)} if (a == "K" and k == 1) else {})
    wl, wfl = warm_info(o, g, "d2")
    check("warm INFO: PK's follow-ups re-read 200 tokens in c128K1 / c200K1 -> named, a FLAG 'follow-up re-read defect on PK'",
          any("c128K1 f0 read" in x for x in wl) and any(f.startswith("warm 128k: follow-up re-read defect on PK") for f in wfl), (wl, wfl))
    o, g = cdir("c-wrong", "d1", extra=lambda s_, a, k: {"wrong": a == "D" and k == 2})
    nl, nsh, ncnt, nfl = needles(o, g, "d1")
    check("needles: PD's c128D2 / c200D2 answer wrong -> cold PD 6/8, named, a FLAG; P2 8/8",
          "cold P2 8/8 v PD 6/8" in nl and "c128D2 cold-128k" in nl and nfl.startswith("PD answered") and nsh.startswith("NEEDLES cold P2 8/8, PD 6/8"), (nl, nfl))
    # 4. the start lines: 2B's part + the arm's part
    five = ("strata verify: the doorbell writes the CPU pool's Q8_K rows (STRATA_ROUTER_Q8K)\nstrata mtp: EXACT speculative "
            "sampling on (STRATA_SPEC_EXACT)\nstrata: cumulative draft length ON (STRATA_DRAFT_CUM)\nstrata: the cost gate prices "
            "draft steps 1-7\nstrata: prompt experts: v2 kernels for IQ3_XXS gate/up (17 of 48 layers), IQ4_NL down (39 of 48 "
            "layers) (STRATA_PREFILL_V2=1, adapted from Basalt)\n")
    stream = "strata generate: KV streaming: 32768 of 262144 cells per QSA layer in VRAM, the K/V in 3.09 GiB of pinned RAM\n"
    pfl = "strata KV prefetch: 108 layer prefixes, single existing staging pool\n"
    cfgd = {pt: root / f"configs-{pt}" for pt in PARTS}
    for pt in PARTS:
        quiet(mk().cmd_make, argparse.Namespace(outdir=str(cfgd[pt]), part=pt, log_dir=str(root / "logs"), src_s1=None, src_s2=None,
                                                no_sha=True, gate="c", gates=str(gf)))
        check(f"make_configs ({pt}): make + check on the real s1 / s2 files -> CONFIG CHECK OK, the only change named",
              last().startswith(f"c PASS CONFIG CHECK OK: part {pt}") and f"only {SWITCH[pt][0]}=1 changed" in last(), last())

    def dump(name, env):
        p = root / f"dump-{name}.json"
        p.write_text(json.dumps({"procs": [{"pid": 1, "engine": dict(env), "server": dict(env)}]}))
        return p
    envs = {L_: json.loads((cfgd["d1" if L_ != "K" else "d2"] / f"{n_}.json").read_text())["env"]
            for L_, n_ in (("P", "P2"), ("D", "PD"), ("K", "PK"))}
    sl = lambda txt, d, L_: (startlines_state([txt], str(d)), arm_lines_state([txt], str(d), L_))   # noqa: E731
    (o1, _), (o2, l2) = sl(five + stream, dump("P", envs["P"]), "P")
    check("startlines: a P2 start (five lines, KV streaming, DMA 0, prefetch unset, no prefetch line) -> PASS", o1 and o2, l2)
    (o1, _), (o2, l2) = sl(five + stream, dump("D", envs["D"]), "D")
    check("startlines: a PD start (DMA 1) -> PASS", o1 and o2, l2)
    (o1, _), (o2, l2) = sl(five + stream + pfl, dump("K", envs["K"]), "K")
    check("startlines: a PK start with its prefetch line (108 prefixes) -> PASS", o1 and o2 and "the prefetch ran (108" in l2, l2)
    (_, _), (o2, l2) = sl(five + stream, dump("K2", envs["K"]), "K")
    check("startlines: a PK start without a prefetch line -> FAIL (the prefetch did not run)", not o2 and "did not run" in l2, l2)
    (_, _), (o2, l2) = sl(five + stream + pfl, dump("P2", envs["P"]), "P")
    check("startlines: a prefetch line on a P2 start -> FAIL", not o2 and "on a start that does not set it" in l2, l2)
    (_, _), (o2, l2) = sl(five, dump("D2", envs["D"]), "D")
    check("startlines: no 'KV streaming' line -> FAIL (the staged path)", not o2 and "no 'KV streaming: 32768 of 262144" in l2, l2)
    (_, _), (o2, l2) = sl(five + stream, dump("D3", dict(envs["D"], STRATA_KV_HOST_DMA="0")), "D")
    check("startlines: PD's engine with DMA 0 behind the config -> FAIL naming it", not o2 and "engine STRATA_KV_HOST_DMA=0 (want 1)" in l2, l2)
    (_, _), (o2, l2) = sl(five + stream, dump("P3", dict(envs["P"], STRATA_KV_PREFETCH="1")), "P")
    check("startlines: P2's engine with the prefetch set behind the config -> FAIL", not o2 and "STRATA_KV_PREFETCH=1 (want unset)" in l2, l2)
    (o1, l1), _ = sl(five.replace("prompt experts: v2 kernels", "prompt experts: native kernels") + stream, dump("P4", envs["P"]), "P")
    check("startlines (2B's part): no v2 kernels' line -> FAIL naming it", not o1 and "missing: prompt experts: v2 kernels" in l1, l1)
    # 5. armenv on fake /proc readings (both switches among its keys)
    pd = json.loads((cfgd["d1"] / "PD.json").read_text())
    me = root / "menv.json"
    okp = {"pid": 1, "env": dict(pd["env"]), "sha12": ENGINE_SHA, "parent_env": dict(pd["env"]),
           "parent_argv": ["python", pd["server"], "--config", str(cfgd["d1"] / "PD.json")]}
    rcs = []
    for proc in (okp, dict(okp, parent_env=dict(pd["env"], STRATA_KV_HOST_DMA="0")), dict(okp, env=dict(pd["env"], STRATA_KV_PREFETCH="1"))):
        me.write_text(json.dumps({"procs": [proc]}))
        rcs.append(quiet(cmd_armenv, argparse.Namespace(exe=pd["exe"], config=str(cfgd["d1"] / "PD.json"), sha=ENGINE_SHA,
                                                         mock_env=str(me), dump=None, gate="a", gates=str(gf))))
    check("armenv: PD as configured -> PASS; DMA 0 in its server -> FAIL; the prefetch set behind the config -> FAIL", rcs == [0, 1, 1], rcs)
    # 6. the pins on the real files and the gate's configs
    quiet(cmd_pins, argparse.Namespace(config=str(S2), part=None, gate="p", gates=str(gf)))
    check("pins: the real r25-port0216-s2.json -> PASS (all 27 pins and all 4 keys)", last().startswith("p PASS r25-port0216-s2.json: all 27 pins and all 4 keys"), last())
    quiet(cmd_pins, argparse.Namespace(config=str(cfgd["d1"] / "PD.json"), part=None, gate="p", gates=str(gf)))
    check("pins: PD.json without --part (PINS2 as P2's) -> FAIL naming STRATA_KV_HOST_DMA=1 (want 0)",
          last().startswith("p FAIL PD.json: 1 of 27 pins") and "STRATA_KV_HOST_DMA=1 (want 0)" in last(), last())
    quiet(cmd_pins, argparse.Namespace(config=str(cfgd["d1"] / "PD.json"), part="d1", gate="p", gates=str(gf)))
    ok_pd = last()
    quiet(cmd_pins, argparse.Namespace(config=str(cfgd["d2"] / "PKH.json"), part="d2", gate="p", gates=str(gf)))
    ok_pk = last()
    quiet(cmd_pins, argparse.Namespace(config=str(cfgd["d2"] / "P2.json"), part="d2", gate="p", gates=str(gf)))
    check("pins --part: PD.json (d1) and PKH.json (d2) -> PASS with the arm's one change; P2.json as the d2 arm -> FAIL (no prefetch)",
          ok_pd.startswith("p PASS PD.json: all 27 pins") and ok_pk.startswith("p PASS PKH.json: all 28 pins") and last().startswith("p FAIL P2.json")
          and "STRATA_KV_PREFETCH=unset (want 1)" in last(), (ok_pd, ok_pk, last()))
    quiet(cmd_pins, argparse.Namespace(config=str(cfgd["d2"] / "PK.json"), part=None, gate="p", gates=str(gf)))
    check("pins: PK.json without --part -> FAIL (STRATA_KV_PREFETCH set: not P2's)", last().startswith("p FAIL PK.json") and "want unset: not P2's" in last(), last())
    keep = (cfgd["d1"] / "PD.json").read_text()
    c = json.loads(keep)
    c["env"]["STRATA_ADAPT_LAG"] = "3"
    (cfgd["d1"] / "PD.json").write_text(json.dumps(c))
    quiet(mk().cmd_check, argparse.Namespace(outdir=str(cfgd["d1"]), no_sha=True, gate="c", gates=str(gf)))
    check("make_configs: PD.json with a second env change -> CONFIG CHECK FAILED (its recipe)", last().startswith("c FAIL")
          and "PD: differs from its recipe now in ['env']" in last(), last())
    (cfgd["d1"] / "PD.json").write_text(keep)
    p2_ = json.loads((cfgd["d1"] / "P2.json").read_text())
    oc1 = mk().only_change(c, p2_, DMA, "1", "0")
    oc2 = mk().only_change(json.loads(keep), p2_, DMA, "1", "0")
    oc3 = mk().only_change(dict(json.loads(keep), sampling={"temperature": 0.6}), p2_, DMA, "1", "0")
    check("make_configs only_change: a second env key -> named (STRATA_ADAPT_LAG); the real PD -> none; another sampling -> named",
          any("STRATA_ADAPT_LAG" in x for x in oc1) and oc2 == [] and any("sampling" in x for x in oc3), (oc1, oc2, oc3))
    keep = (cfgd["d2"] / "PKH.json").read_text()
    c = json.loads(keep)
    c["args"] = [("65536" if a_ == "131072" else a_) for a_ in c["args"]]
    (cfgd["d2"] / "PKH.json").write_text(json.dumps(c))
    quiet(mk().cmd_check, argparse.Namespace(outdir=str(cfgd["d2"]), no_sha=True, gate="c", gates=str(gf)))
    check("make_configs: PKH.json at another --max-context -> CONFIG CHECK FAILED", last().startswith("c FAIL") and "PKH" in last(), last())
    (cfgd["d2"] / "PKH.json").write_text(keep)
    # 7. the references (2A's real e7ref.json, its stored outputs, p216 vs S16E) and the client
    (e_ok, e_l), (p_ok, p_l), lab = refs_state(cfgd["d1"] / "P2H.json", ENGINE_SHA)
    check("refs: 2A's real e7ref.json (g2a11191353-p216a, f2a94d8c83a9) - its 7 stored outputs hash as recorded, this gate's P2H = "
          "2A's stored P2H.json; p216's 40 files = S16E's -> both OK", e_ok and p_ok and lab == "g2a11191353-p216a", (e_l, p_l))
    (e_ok, e_l), _, _ = refs_state(cfgd["d1"] / "P2H.json", "abcdefabcdef")
    check("refs: another binary's sha -> E7REF FAILED (the references are of f2a94d8c83a9)", not e_ok and "is not this binary's" in e_l, e_l)
    (e_ok, e_l), _, _ = refs_state(cfgd["d1"] / "PDH.json", ENGINE_SHA)
    check("refs: PDH given as P2H -> E7REF FAILED (differs from the config the reference ran)", not e_ok and "differs from the config" in e_l, e_l)
    fake = root / "p216-fake"
    fake.mkdir()
    for f in sorted(P216.glob("first.*")):
        (fake / f.name).write_bytes(f.read_bytes())
    (fake / "first.7").write_bytes(b"changed")
    _, (p_ok, p_l), _ = refs_state(cfgd["d1"] / "P2H.json", ENGINE_SHA, p216=fake)
    check("refs: a p216 with one file changed -> P216 FAILED naming it", not p_ok and "first.7" in p_l, p_l)
    ok_, l_ = client_state(PC)
    check("client: this gate's prompt_client.py = 2B's reviewed client (0df9e38709ce) byte for byte", ok_, l_)
    bad_c = root / "client-bad.py"
    bad_c.write_text(PC.read_text() + "\n# edited\n")
    ok_, l_ = client_state(bad_c)
    check("client: an edited copy -> CLIENT FAILED", not ok_ and "is not 2B's reviewed" in l_, l_)
    ok_, l_ = promptplan_state(root / "promptplan.json")
    check("promptplan: the 128k / 200k cold texts = stage 1's stored plan; 4 follow-ups (3 counted)", ok_, l_)
    # 8. acted_e7 on 2A's REAL stored exact7 items (P2H: streaming yes, prefetch no) and synthetic PK items
    ok_, l_ = acted_state(PROF, "g2a11191353-p216a", "d1")
    check("acted (d1) on 2A's real P2H items: 'KV streaming: 32768 of 131072' in x-p2000 / x-32k / x-112k -> ACTED", ok_, l_)
    ok_, l_ = acted_state(PROF, "g2a11191353-p216a", "d2")
    check("acted (d2) on 2A's real P2H items (no prefetch ran) -> NOT ACTED naming x-32k and x-112k", not ok_ and "x-32k: no 'strata KV prefetch" in l_
          and "x-112k" in l_, l_)
    pk = root / "prof"
    pk.mkdir()
    for it in E7_PROMPT_ITEMS:
        (pk / f"L-{it}.err").write_text(f"strata generate: {STREAM_CLI} in VRAM\nstrata KV prefetch: {0 if it == 'x-p2000' else 24} layer prefixes, single existing staging pool\n")
    ok_, l_ = acted_state(pk, "L", "d2")
    check("acted (d2): the prefetch line with N > 0 in x-32k and x-112k (0 in x-p2000: one chunk) -> ACTED", ok_ and "x-112k 24 prefixes" in l_, l_)
    # 9. the exactness verdict
    E = lambda **kw: {k: (v[0], v[1]) for k, v in kw.items()}   # noqa: E731
    P7 = ("PASS", "exact7 L: 7/7, slots MATCHED")
    F6 = ("FAIL", "exact7 L: 6/7, slots MATCHED")
    BP, BF = ("PASS", "0 of 40 first-token logit files differ"), ("FAIL", "3 of 40 first-token logit files differ: first.1 first.2 first.3")
    K = ("PASS", "x")
    cases = [("all exact", E(e7_arm=P7, bytes_arm=BP, kl2_arm=K, kl3_arm=K), "EXACT"),
             ("exact7 6/7, the control 7/7", E(e7_arm=F6, e7_ctl=("PASS", "7/7"), bytes_arm=BP, kl2_arm=K, kl3_arm=K), "NOT EXACT"),
             ("exact7 6/7, the control 6/7", E(e7_arm=F6, e7_ctl=("FAIL", "6/7"), bytes_arm=BP, kl2_arm=K, kl3_arm=K), "NOT DECIDED"),
             ("exact7 6/7, no control", E(e7_arm=F6, bytes_arm=BP, kl2_arm=K, kl3_arm=K), "NOT DECIDED"),
             ("exact7 slots DIFFER", E(e7_arm=("FAIL", "exact7 L: 7/7, slots DIFFER"), bytes_arm=BP, kl2_arm=K, kl3_arm=K), "NOT DECIDED"),
             ("bytes 3 differ, the control reproduces", E(e7_arm=P7, bytes_arm=BF, bytes_ctl=("PASS", "0 of 40"), kl2_arm=K, kl3_arm=K), "NOT EXACT"),
             ("bytes 3 differ, the control too", E(e7_arm=P7, bytes_arm=BF, bytes_ctl=("FAIL", "2 of 40"), kl2_arm=K, kl3_arm=K), "NOT DECIDED"),
             ("bytes differ and kl3 FAIL, the control reproduces", E(e7_arm=P7, bytes_arm=BF, bytes_ctl=("PASS", "0"), kl2_arm=K, kl3_arm=("FAIL", "x")), "NOT EXACT"),
             ("bytes equal but kl3 FAIL (a contradiction)", E(e7_arm=P7, bytes_arm=BP, kl2_arm=K, kl3_arm=("FAIL", "x")), "NOT DECIDED"),
             ("the long40 not run", E(e7_arm=P7, kl2_arm=K, kl3_arm=K), "NOT DECIDED"),
             ("exact7 NOT EXACT, long40 not run", E(e7_arm=F6, e7_ctl=("PASS", "7/7")), "NOT EXACT")]
    got = [(nm, exactness(gx)[0]) for nm, gx, _ in cases]
    check("exactness: " + "; ".join(f"{nm} -> {w}" for nm, _, w in cases), [w for _, w in got] == [w for _, _, w in cases], got)
    v_, l_, *_ = exactness(cases[2][1])
    check("exactness: the control not reproducing 2A's reference is a FLAG", any("did not reproduce" in f for f in exactness(cases[2][1])[4]), l_)
    # 10. decide on synthetic gates + the real client's records
    allpass = {k: ("PASS", "synthetic") for k in REQUIRED + REQUIRED_D2}
    allpass.update(e7_arm=P7, bytes_arm=BP, kl2_arm=K, kl3_arm=K)

    def mk_dir(name, part, gates=None, cold_from=None, extra=(), drop=(), pf=True):
        d = root / name
        src = root / (cold_from or ("c-same" if part == "d1" else "c-same-d2"))
        if not src.exists():
            cdir(src.name, part)
        shutil.copytree(src / "cold", d / "cold")
        (d / "englog").mkdir()
        gg_ = dict(allpass)
        for t, s_, arm in cold_order(part):
            L_ = arm
            env_ = envs[L_]
            dump_ = d / "englog" / f"{t}.env.json"
            dump_.write_text(json.dumps({"procs": [{"pid": 1, "engine": dict(env_), "server": dict(env_)}]}))
            (d / "englog" / f"{t}.englog").write_text(five + stream + (pfl if (L_ == "K" and pf) else ""))
            gg_[f"env_{t}"] = ("PASS", "")
            ok1, l1 = startlines_state([(d / "englog" / f"{t}.englog").read_text()], str(dump_))
            ok2, l2 = arm_lines_state([(d / "englog" / f"{t}.englog").read_text()], str(dump_), L_)
            gg_[f"sl_{t}"] = ("PASS" if ok1 and ok2 else "FAIL", f"{l1}; {l2}")
        gg_.update(gates or {})
        for k in drop:
            gg_.pop(k, None)
        (d / "gates.txt").write_text("".join(f"{k} {v[0]} {v[1]} [g2d1 11-20 10:00]\n" for k, v in gg_.items()) + "".join(x + "\n" for x in extra))
        (d / "rules.txt").write_text(rules_text())
        (d / "part.txt").write_text(part + "\n")
        return d

    def run(d, part):
        cmd_decide(argparse.Namespace(outdir=str(d), part=part, quiet=True))
        return ((d / "verdict.txt").read_text(), (d / "decision.txt").read_text(), json.loads((d / "decision.json").read_text()))
    cdir("c-same-d2", "d2")
    cdir("c-fast-d2", "d2", rate=lambda s_, a, k: 1.03 if a == "K" else 1.0)
    v, t, j = run(mk_dir("dec-wn", "d1"), "d1")
    vl = v.splitlines()
    check("decide (d1): every check PASS, EXACT, both sizes within noise -> '2D-1 PD: NOT ADOPTABLE - WITHIN NOISE AT 128K, 200K'; "
          "lines EXACTNESS EXACT (with its basis: exact7's x-32k / x-112k + the cold needles) / COLD / NEEDLES / DECODE NOT "
          "MEASURED / NOTHING SWITCHES; the basis in the result line and decision.txt too; the not-covered line names the final comparison",
          vl[0].startswith("2D-1 PD: NOT ADOPTABLE - WITHIN NOISE AT 128K, 200K") and vl[1].startswith("EXACTNESS EXACT - exact7 7/7")
          and vl[1].endswith(" | " + EXACT_BASIS) and EXACT_BASIS in j["result_line"] and f"| {EXACT_BASIS}" in t
          and "both go to the final port-vs-daily comparison" in t
          and vl[2] == "COLD 128K WITHIN NOISE, 200K WITHIN NOISE" and vl[3].startswith("NEEDLES cold P2 8/8, PD 8/8; warm P2 32/32, PD 32/32")
          and vl[4] == DECODE_LINE and vl[5] == NEXT_LINE and j["adoptable"] == "NO (within noise)", v + t[:1500])
    v, t, j = run(mk_dir("dec-fast", "d1", cold_from="c-fast"), "d1")
    check("decide (d1): EXACT and FASTER at both -> '2D-1 PD: ADOPTABLE - EXACT, FASTER AT 128K AND 200K (a proposal ...)'",
          v.startswith("2D-1 PD: ADOPTABLE - EXACT, FASTER AT 128K AND 200K (a proposal: Karl decides; nothing switches)")
          and j["adoptable"] == "YES (a proposal)" and "final port-vs-daily comparison" in t, v + t[:1200])
    v, t, j = run(mk_dir("dec-fast2", "d2", cold_from="c-fast-d2"), "d2")
    check("decide (d2): PK EXACT and FASTER at both, every PK start's prefetch line -> '2D-2 PK: ADOPTABLE ...'",
          v.startswith("2D-2 PK: ADOPTABLE - EXACT, FASTER") and j["startlines"]["verdict"] == "PASS", v + t[:1500])
    v, t, j = run(mk_dir("dec-nopf", "d2", cold_from="c-fast-d2", pf=False), "d2")
    check("decide (d2): the prefetch line missing on every PK start -> '2D-2 FAIL (startlines_all)' naming the 8 PK starts",
          v.startswith("2D-2 FAIL (startlines_all)") and "8 of 16 counted starts fail" in t, v + t[:1500])
    v, t, j = run(mk_dir("dec-ne", "d1", cold_from="c-fast", gates={"e7_arm": F6, "e7_ctl": ("PASS", "exact7 p216c: 7/7, slots MATCHED")}), "d1")
    check("decide: exact7 6/7 with the control 7/7 (and FASTER) -> '2D-1 PD: NOT ADOPTABLE - NOT EXACT'; EXACTNESS NOT EXACT",
          v.startswith("2D-1 PD: NOT ADOPTABLE - NOT EXACT\n") and v.splitlines()[1].startswith("EXACTNESS NOT EXACT - exact7") and j["adoptable"] == "NO (not exact)", v)
    v, t, j = run(mk_dir("dec-nd", "d1", cold_from="c-fast", gates={"e7_arm": F6, "e7_ctl": ("FAIL", "exact7 p216c: 6/7, slots MATCHED")}), "d1")
    check("decide: exact7 6/7 and the control 6/7 -> '2D-1 NOT DECIDED (exactness)' and a FLAG", v.startswith("2D-1 NOT DECIDED (exactness)")
          and "FLAG exact7: P2 did not reproduce" in t, v + t[-800:])
    v, t, j = run(mk_dir("dec-bytes", "d2", cold_from="c-fast-d2", gates={"bytes_arm": BF, "bytes_ctl": ("PASS", "0 of 40")}), "d2")
    check("decide (d2): long40 bytes differ with p216 reproduced -> NOT ADOPTABLE - NOT EXACT (long40 bytes named)",
          v.startswith("2D-2 PK: NOT ADOPTABLE - NOT EXACT") and "long40 bytes: 3 of 40" in v.splitlines()[1], v)
    v, t, j = run(mk_dir("dec-slow", "d2", cold_from="c-slow"), "d2")
    check("decide (d2): PK slower at 200k -> '2D-2 PK: NOT ADOPTABLE - SLOWER AT 200K'", v.startswith("2D-2 PK: NOT ADOPTABLE - SLOWER AT 200K"), v)
    v, t, j = run(mk_dir("dec-env", "d1", gates={"env_c128D2": ("FAIL", "synthetic"), "fenv_c200P3": ("FAIL", "synthetic")}), "d1")
    check("decide: env_c128D2 / fenv_c200P3 FAIL -> '2D-1 FAIL (env_c128D2, fenv_c200P3)'", v.startswith("2D-1 FAIL (env_c128D2, fenv_c200P3)"), v)
    v, t, j = run(mk_dir("dec-void", "d1", cold_from="c-fast", gates={"swap_c128D1": ("FAIL", "x"), "timeout_c128D3": ("FAIL", "x")}), "d1")
    check("decide: two PD 128k starts left out (swap_, timeout_) -> '2D-1 NOT DECIDED (swap_c128D1, timeout_c128D3)', not FAIL; "
          "128k still decided on 4 v 2 (FASTER)",
          v.startswith("2D-1 NOT DECIDED (swap_c128D1, timeout_c128D3)\n") and not j["reasons"] and "4 v 2 starts" in t
          and j["cold"]["128k"]["verdict"] == "FASTER", v + t[:600])
    v, t, j = run(mk_dir("dec-guards", "d1", cold_from="c-fast", gates={"guards": ("FAIL", "strata patch guards: 6 checked")}), "d1")
    check("decide: the patch guards FAIL -> '2D-1 FAIL (guards)'", v.startswith("2D-1 FAIL (guards)"), v)
    v, t, j = run(mk_dir("dec-acted", "d2", cold_from="c-fast-d2", gates={"acted_e7": ("FAIL", "NOT ACTED: x-32k")}), "d2")
    check("decide (d2): acted_e7 FAIL (the prefetch did not run in exact7) -> '2D-2 FAIL (acted_e7)'", v.startswith("2D-2 FAIL (acted_e7)"), v)
    v, t, j = run(mk_dir("dec-d1first", "d2", cold_from="c-fast-d2", drop=("d1_first",)), "d2")
    check("decide (d2): d1_first not written -> NOT DECIDED (d1_first)", v.startswith("2D-2 NOT DECIDED (d1_first)"), v)
    v, t, j = run(mk_dir("dec-wrong", "d1", cold_from="c-fast", gates={}), "d1")
    d_w = root / "dec-wrong2"
    shutil.copytree(root / "dec-wrong", d_w)
    shutil.rmtree(d_w / "cold")
    o_w, _ = cdir("c-fast-wrong", "d1", rate=lambda s_, a, k: 1.03 if a == "D" else 1.0, extra=lambda s_, a, k: {"wrong": a == "D" and k == 3})
    shutil.copytree(o_w / "cold", d_w / "cold")
    v, t, j = run(d_w, "d1")
    check("decide: EXACT and FASTER, but PD answers needles wrong -> 'NOT ADOPTABLE AS MEASURED - ... a FLAG on PD' and FLAG needles",
          v.startswith("2D-1 PD: NOT ADOPTABLE AS MEASURED - EXACT and FASTER, but a FLAG on PD") and "FLAG needles: PD answered" in t, v + t[-600:])
    v, t, j = run(mk_dir("dec-kstop", "d1", extra=["kstop INFO a kernel-error marker seen during c128D2 [g2d1 11-20 10:30:02]",
                                                  "kfail FAIL a kernel error is recorded (kwatch not cleared) [g2d1 11-20 10:30]",
                                                  "fatal_c128D2 FAIL 1 line(s): the engine had stopped [g2d1 11-20 10:30]",
                                                  "kfail FAIL after c128D2 [g2d1 11-20 10:30]"]), "d1")
    check("decide: a kernel error during c128D2 whose kill leaves fatal_c128D2 -> NOT DECIDED (stopped first), seen at the stop",
          v.startswith("2D-1 NOT DECIDED (stopped") and "fatal_c128D2 FAIL" in str(j["seen_at_the_stop"]) and not j["reasons"], v + t[:600])
    d = mk_dir("dec-rules", "d1")
    (d / "rules.txt").write_text("edited\n")
    v, t, j = run(d, "d1")
    check("decide: a rules.txt that differs from the rules now -> FLAG", "FLAG the rule text" in t, t[-500:])
    rt = rules_text()
    check("rules.txt: the switches' code read, the bytes rule, long40 not seeing the switches, 4 v 4, the exactness basis, decode not measured, the window "
          "verbatim, and the sha lines of the driver, the client, 2A's references and the port's source",
          "WHAT EACH SWITCH DOES" in rt and "THE PASS RULE IS THE BYTES RULE" in rt and "LONG40 DOES NOT SEE EITHER SWITCH" in rt
          and "WITH 4 V 4 STARTS A SIZE" in rt and "THE BASIS, named in the result" in rt and "DECODE IS NOT MEASURED" in rt and "work/r25/gate-0216s2d/gap-gate0216s2d.sh " in rt and "results/r25/gate-0216s2a/e7ref.json " in rt
          and "strata-r25p0216/engine/src/prefill/prefill.cpp " in rt and "work/r25/gate-0216s2d/prompt_client.py " in rt, rt[-1500:])
    print(f"gate0216s2d selftest: {n[0]} checks, {len(fails)} failure(s)")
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
    p = sub("pins", "config")
    p.add_argument("--part", choices=PARTS)
    p = sub("armenv", "exe", "config")
    p.add_argument("--sha", required=True)
    p.add_argument("--dump")
    p.add_argument("--mock-env")
    sub("client", "file")
    p = sp.add_parser("refs")
    p.add_argument("p2h")
    p.add_argument("--sha", required=True)
    p.add_argument("--paths", help="(the mock only) E7REF:P2H_2A:PROF:P216:S16E")
    p.add_argument("--label-out")
    p.add_argument("--gate-e7")
    p.add_argument("--gate-p216")
    p.add_argument("--gates")
    sub("promptplan", "out")
    p = sub("window")
    p.add_argument("minutes", type=int)
    p = sub("acted", "prof", "label")
    p.add_argument("--part", required=True, choices=PARTS)
    sub("e7outs", "prof", "label")
    sub("bytes", "dir", "ref")
    sub("pfystream", "dir")
    p = sub("startlines", "startlog")
    p.add_argument("serverlog", nargs="*")
    p.add_argument("--env")
    p.add_argument("--letter", required=True, choices=("P", "D", "K"))
    p = sp.add_parser("cold")
    p.add_argument("outdir")
    p.add_argument("--part", required=True, choices=PARTS)
    sp.add_parser("rules").add_argument("out")
    p = sp.add_parser("decide")
    p.add_argument("outdir")
    p.add_argument("--part", required=True, choices=PARTS)
    p.add_argument("--quiet", action="store_true")
    sp.add_parser("selftest").add_argument("scratch")
    a = ap.parse_args()
    if a.cmd == "selftest":
        return selftest(a.scratch)
    return {"pins": cmd_pins, "armenv": cmd_armenv, "client": cmd_client, "refs": cmd_refs, "promptplan": cmd_promptplan,
            "window": cmd_window, "acted": cmd_acted, "e7outs": cmd_e7outs, "bytes": cmd_bytes, "pfystream": cmd_pfystream,
            "startlines": cmd_startlines, "cold": cmd_cold, "rules": cmd_rules, "decide": cmd_decide}[a.cmd](a)


if __name__ == "__main__":
    sys.exit(main())
