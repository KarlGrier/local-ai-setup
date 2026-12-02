#!/usr/bin/env python3
"""gateocqs_rules.py - the OCQ SPEED GATE (2026-11-30, Karl 11-30 item 2: OWN_CPU_QUANT=ON, exactness then speed; the exactness: OCQ EXACT,
results/r26/GATE-OCQ-RESULT-1130.md), written by work/r26/gate-ocqs/scratch/make_gateocqs.py from the reviewed final speed
comparison (work/r26/gate-0217p3f, run 11-23). THE ARMS NOW: B = the daily as served = P3 (results/r26/port0217/r26-port0217-p3.json
on engine-r26p0217s2 f078f2684360, its own reader at 2,000); P3 = THE CANDIDATE, the same served file with one difference - the engine
engine-r26p0217s2-ocq 02bb6c6da19f (-DSTRATA_OWN_CPU_QUANT=ON; the arm keeps its letter P). Every verdict word says ON. The rest is the
reviewed gate's: decode 4 v 4 on the seeded six (the adjusted metric at 2.3 / 3.03 / 4.2), cold 16K / 128K / 200K with the warm
follow-ups, the mid-size 24K / 32K / 45K (finite), the short prompts, the needles; INSTR the one deviation on both arms.
The original's text follows, renamed (old daily -> P3, P3's engine -> the ON engine):
gateocqs_rules.py - r26 (written 2026-11-23 at the desk by work/r26/gate-ocqs/scratch/make_gateocqs.py from gate 2B's
reviewed rules, NOT RUN on gate data; only its selftest ran, on stored and synthetic data): THE FINAL SPEED COMPARISON P3 V THE
DAILY (Karl 11-19: "Before any switch, the final port-vs-daily speed comparison uses exactly the config that would be served";
Karl 11-21: P3 is that config). A MEASUREMENT GATE: it reports, per part, "P3 at least as fast" or "P3 slower" (2B's words) and,
beside them, the plain words faster / within noise / slower; nothing it says switches anything - the switch proposal is Karl's.
The arms: B = the daily as served (results/r26/port0217/r26-port0217-p3.json on engine-r26p0217s2 f078f2684360) and P3 = the port's served config as
served (results/r26/port0217/r26-port0217-p3.json on engine-r26p0217s2-ocq 02bb6c6da19f = v0.2.17 + 39 commits: STRATA_GR_FORK=1,
STRATA_POOL_DEP=1, STRATA_PREFILL_V2=1, "undeclared_tool_calls": "call", v0.2.17's other defaults pinned off). Both as served
starts on the test port 8081, as 2B. The driver: work/r26/gate-ocqs/gap-gateocqs.sh (started by gate-start.sh); the
configs: make_configsocqs.py; the prompt client: prompt_client.py; the decode client: work/r23/confirm-0213/confirm_client.py
(the seeded six). The model: gate 2B (work/r25/gate-0216s2b/; results/r25/GATE-2B-RESULT-1120.md), its machinery, rules and words with the
arm P2 -> P3 (the start tags keep 2B's letters: B = the daily, P = P3 - so the decode starts are still B1 P2 P3 B4 B5 P6 P7 B8,
the letter the arm, the digit the place), PLUS the mid-size part (7 below), the plain words (8) and the two parts A / B (9).
Written down BEFORE any run; the driver freezes this text (and the sha256 of every file the gap runs) into the gate's rules.txt
before the gap opens; `decide` flags a later change. NOTHING SWITCHES: 8080 stays the daily.

ARMS (make_configsocqs.py, at run time into OUTDIR/configs) - EXACTLY AS SERVED (review S3, Karl 11-19): B = results/r26/port0217/r26-port0217-p3.json
as written (its --vision flag and vision block - P3's own reader at 2,000, on the CPU -, every key, arg and env value)
and P3 = r26-port0217-p3.json as written (its --vision and its own reader at 2,000, on the CPU), each + INSTR (STRATA_DEBUG=1,
STRATA_DECODE_TIMING=1, STRATA_SPEC_DEPTH=1: the stats lines the decode metric needs, 2B's) and its own log. INSTR is THE ONE
DEVIATION from the served files (2B's arms also stripped the picture reader; these keep it). No picture is ever sent. Both at
--max-context 262144, --prefill auto:16384, STRATA_ADAPT_FETCH=2, STRATA_PREFILL_V2=1; the fork 1 on both. THE PICTURE READER'S
START (INFO, a FLAG when the arms differ): rdr_TAG = the reader processes running as each start served, after its env checks
and before its client (none are sent pictures) - both arms must look alike (the reader at server start on both, or on neither).

0 BEFORE THE GAP (no GPU; REQUIRED unless INFO; a failure is a refusal before anything starts):
  build_p3   engine-r26p0217s2-ocq/strata = 02bb6c6da19f = its SHA256 file = strata-r26p0217/build-r26-ocq/strata; SOURCE names "v0.2.17 +
             39 commits (branch r26-port0217 HEAD)" at the worktree's HEAD now; 39 commits on v0.2.17; the worktree clean
  build8 / buildopts   the port's configure log says "windows hold up to 8 rows"; strata-r26p0217/build-r26-ocq/CMakeCache.txt has
             no STRATA_MMQ line and STRATA_OWN_CPU_QUANT:BOOL=ON; the SOURCE file names STRATA_OWN_CPU_QUANT=ON (2B's, the port's
             tree only)
  cfg        make_configsocqs.py make + check (P3 = make_p3.py's output from P2 - its check and its build -, P2 = its recipe
             from 2A's P2; B / P3 their recipes)
  pins / pins_p3   PINS3 at P3's values (the identity gate's list: 2A's 27 pins + v0.2.17's eight, with STRATA_GR_FORK=1 - the
             fork ON, Karl 11-21 - and STRATA_POOL_DEP=1 - Karl's 11-21 adoption -; 35 pins and 4 keys, the counts derived from
             the lists) on r26-port0217-p3.json AND on the gate's P3.json
  promptplan the prompt plan (prompt_client.py plan): the three cold texts' sha256, lines, seeds and needles = stage 1's stored
             plan (results/r25/gate-0216s1/coldplan.json: the same work as stage 1 and 2B); the short set 12 prompts (8 counted),
             each under 1,024 tokens and each its own text; the follow-ups 4 (3 counted); THE MID-SIZE SET 3 prompts (24k / 32k /
             45k: each est. within 10 % of its size, each past the 16,384-token prefill chunk, each its own text, none a cold
             prompt's, the first token's top 20 logprobs asked for)
  warm_render the warm conversation (2B's LOW 2) rendered to the same ids by the daily's server tree and by the port's
             (strata-r26p0217/terminal); a mismatch is a hard refusal
  reqplan    (INFO; a refusal if not made) confirm0213_rules.py plan: the seeded six
1 COLD PROMPTS 16K / 128K / 200K, B vs P3 - STAGE 1'S PART, UNCHANGED IN METHOD: 18 fresh test servers (3 passes in turned
  order, per pass per size B P3 (odd passes) / P3 B (even)), ONE cold prompt each as its first request (stage 1's text, body and
  record: prompt_client.py's cold step = stage 1's cold_client.py). Per start: the engine's prompt tok/s (read / read ms of the
  stats line) and the client's TTFT. A start counts when its start gates are clean, the request answered with its stats line
  and the read was cold (<= 64 tokens reused). Per size: change = mean(P3) / mean(B) - 1 (TTFT: positive = P3 slower), noise =
  the largest of the two arms' half-ranges relative to B's mean, 2 standard errors of the difference (the pooled per-start
  sd) and a 1.0 % floor; the two arms' mean prompt token counts within 2 %.
    ON AT LEAST AS FAST  prompt tok/s not below B's beyond noise AND TTFT not above B's beyond noise
    ON SLOWER            prompt tok/s below beyond noise, or TTFT above beyond noise (named which)
    NOT DECIDED          fewer than 2 counted starts on a side, or the token counts differ
2 WARM FOLLOW-UPS 16K / 128K / 200K, B vs P3 (DESIGNED HERE - no earlier gate compared warm turns between arms; the form is
  gap C256's --kind long, work/r24/gaps/c256_client.py: follow-up turns of one conversation that must reuse its cached
  context): in the same 18 cold starts, after the cold prompt, four short user turns appended to that conversation (the history =
  the prompt + the model's own answers): f0 (repeat the code) UNCOUNTED - the process's first small chunk (its first-use cost
  is INFO), then f1 / f2 / f3 (the note's line number, colour, place) COUNTED. THE READ-COUNT RULE (review 11-19, SHOULD 3;
  it replaced a 98 %-of-the-context rule that let partial re-reads through): a follow-up is REUSED when its engine read count
  <= (its prompt tokens - the previous request's prompt tokens) + 64 - the new part (the previous answer + the new message)
  plus 64 tokens for template / checkpoint boundaries (the margin is the coordinator's call). Every answered follow-up is
  judged by it, f0 INCLUDED (SHOULD 2; only f0's time is uncounted); on P3 also: its read <= B's median read of the same
  follow-up at the same size + 64. Per start: the mean TTFT of its 3 counted follow-ups
  minus any chat-cache save logged before them (none expected: the conversation continues) and the new-token prompt tok/s
  (their read tokens / their read ms minus the save). A start counts when its start gates are clean and its 3 counted
  follow-ups answered with their stats lines and TTFTs, every follow-up reused. Per size, the cold rule's form with a 3 % floor (sub-second
  times, 1-ms engine-log resolution); the two arms' mean new tokens within max(3 tokens, 5 %, the 64-token read margin) and their mean context within 2 %.
    ON AT LEAST AS FAST  as the cold rule
    ON SLOWER            as the cold rule, OR any P3 follow-up (f0 included) NOT REUSED - its read above its bound or above B's
                         read + 64 (named) - with the FLAG "follow-up re-read defect: a follow-up must read only the last answer
                         + the new message" (SHOULD 1)
    NOT DECIDED          fewer than 2 counted starts a side, the work differs, or a P3 follow-up failed (named; a FLAG). A B
                         start whose follow-up failed is left out (named); a B start whose follow-up was NOT REUSED is left out
                         AND FLAGged: "the daily re-read a follow-up: a reuse bug on the daily" (LOW 1)
3 SHORT PROMPTS (chunks under 1,024 tokens: v2's new staged path on P3, MMQ on the daily; DESIGNED HERE - C256's --kind normal
  p4k form, fresh prompts each its own text): 6 fresh test servers (3 passes, B P3 / P3 B / B P3), each 12 cold prompts of
  ~300 / 500 / 700 / 900 tokens: round 0 UNCOUNTED (the first use of each size in the process: INFO), rounds 1-2 COUNTED (8).
  THE 11-07 AMENDMENT (Karl, work/r22/g17_rules.py): prompt numbers exclude the chat-cache save logged just before the request
  (each new conversation parks the one before it) - TTFT minus the save (the client clock) and the engine's read tok/s on
  (read ms minus the save). Per start: the mean net TTFT of its 8 counted prompts and its engine prompt tok/s (their read tokens
  / their read ms minus the saves). A start counts when its start gates are clean and all 8 counted prompts answered with stats
  lines and TTFTs, each cold (<= 64 tokens reused). The cold rule's form with a 2 % floor; the arms' summed prompt tokens within
  2 %. The save itself: its median per arm (INFO; the sizes here are below g17's 20-ms judging floor - one of 20 ms or more is
  a FLAG for review, never judged here).
4 DECODE, B vs P3 - STAGE 1'S PART, UNCHANGED IN METHOD: 4 v 4 free-running starts (B1 P2 P3 B4 B5 P6 P7 B8; the letter is the
  arm, the digit the start's place) on the seeded six (confirm0213_rules.py's plan: think-s1, code-s1, W3-s1, R1-s1, R4-s1,
  R4-s2), THE ACCEPTANCE-ADJUSTED METRIC as work/r24/gaps/r24_rules.py defines it (ADJ, imported; results/r24/BASE-DRIFT-1117.md):
  per start t = generated / windows and m = generated ms / windows over its engine runs (the stats lines); adjusted time = m -
  SLOPE x (t - the base's mean t); adjusted tok/s = 1000 x the base's mean t / the mean adjusted time; the speed rule on the
  adjusted times with noise = max(the larger half-range, 2 standard errors of the difference from the per-start sd - the
  comparison's pooled sd, at least the fit's 0.29 % residual -, the 0.3 % floor). THE TWO GUARDS (r24's): (1) acceptance -
  mean tokens per window beyond 2 SE with the per-start sd at least 3.15 % -> NOT DECIDED; (2) the window-width mix (1 + drafts /
  windows, at equal acceptance: width - 0.832 x (t - the base's mean t)) beyond 2 SE with sd at least 0.33 % -> JUDGED ON RAW
  tok/s (the speed rule with a 1.6 % floor). THE SLOPES (Karl 11-18): the verdict is computed at 2.3, 3.03 and 4.2; each slope's
  word is BETTER / WITHIN NOISE / SLOWER (r24's WORSE); the decision at each is SLOWER or NOT SLOWER; the three agree -> that
  decision; they disagree -> NOT DECIDED. Raw tok/s beside it, with the comparison's own pooled slope (a read-out). Fewer than 4
  counted starts a side -> NOT DECIDED.
    ON AT LEAST AS FAST  NOT SLOWER at every slope (or, the width guard tripped, raw not slower)
    ON SLOWER            SLOWER at every slope (or, judged raw, raw slower)
    NOT DECIDED          the slopes disagree, the acceptance guard tripped, or too few starts
  P3 has the fork ON (Karl 11-21; it was off in 2B's P2) and STRATA_POOL_DEP=1: this is the decode verdict on exactly the
  config that would be served.
  r24's net FLAG (adjusted BETTER at 3.03 with the implied net at P3's own acceptance not positive, both guards ok) as stage 1.
  admits_P3 (REQUIRED, stage 1's admits_P): each counted P3 decode start's "fetch: N admissions in W windows" lines sum to N > 0;
  0 -> NOT DECIDED. WORK PER REQUEST (INFO, stage 1's).
5 START LINES AND THE ENVIRONMENT ON EVERY P3 START (gate 2A's rule, now on every counted P3 start - the 4 decode, 9 cold, 3
  short and 3 mid-size ones): sl_TAG = all five of port0211's wanted start lines - the Q8_K doorbell, EXACT sampling, the cumulative draft
  length, the cost gate AND the v2 kernels' line - none of the unwanted lines, AND THE FORK ON: the engine's environment read
  from /proc as it served (armenv --dump -> englog/TAG.env.json) holds STRATA_GR_FORK=1 and STRATA_PREFILL_V2=1 in the engine
  and its server (v0.2.17 prints no line for the fork). startlines_P3 (REQUIRED) = every counted P3 start's sl_ PASS; one FAIL
  -> FAIL (named); a counted P3 start without its sl_ -> NOT DECIDED.
6 AFTER THE GAP (CPU; stage 1's): lost_answers (#3961's line in no counted P3 start's server log), lossless (patchtest.sh lossless
  on P3's config and the counted P3 starts' engine-log slices), cont_P (the answer_room continuations in P3's decode starts:
  >= 1, all resumed; work/r22/gap9_verdicts.py cont) - all REQUIRED.
7 MID-SIZE COLD PROMPTS 24K / 32K / 45K - THE FINITE-LOGITS CHECK (DESIGNED HERE - Karl's insurance after the v0.2.20 desk
  check, results/r26/UPSTREAM-0220-DESK-1123.md: upstream's #879 / #6576, non-finite logits on 24K-45K prompts): 6 fresh test
  servers (per size B then P3, one start each), each ONE cold prompt of ~24,000 / 32,000 / 45,000 tokens (prompt_client.py
  --mid: the cold prompt's form and generator, its own seed and needle, 32 tokens, thinking off, the standard sampling) at THE
  CONFIGS' OWN PREFILL CHUNKING (--prefill auto:16384 as configured - long40 read in 8K chunks; these read in 2 / 2 / 3 chunks of
  16,384), with "logprobs": true, "top_logprobs": 20. THE DETECTOR IS THE ENGINE'S OWN #879 CHECK (review S1): the engine checks
  every window's logits, the prompt's last row included, prints "non-finite logits (#879) ..." and ends the request DONE nonfinite,
  which both servers raise as "the engine's logits became non-finite (#879)". So a non-finite logit shows as nf_TAG (the driver: a
  "#879" / "non-finite" / "nonfinite" line in the start's engine-log slice or server log - none in any of 2B's 32 server logs)
  and as the request's error (the record's finite false). The LP entries CANNOT show a NaN: both servers drop every LP line with
  a non-finite value; the record checks what they can show (prompt_client.py lp_state): present, the first entry the reply's
  first token, the entries spelling the reply (one missing - the servers' way with a NaN line - is NOT DECIDED, named), the
  first token with its 20 top logprobs, every value finite. Per start also: the needle (the access code), TTFT and the engine's
  prompt tok/s (INFO: one start a side, not judged). Karl's negative-control rule (11-19): the engine's detector is not
  exercised here by a broken variant (that needs a diagnostic build) - noted for Karl.
    finite_mid (REQUIRED)  FAIL = ANY non-finite value or #879 line on EITHER arm (named; Karl: "Any non-finite logit = FAIL");
                           NOT DECIDED = a start left out, unanswered, with no logprobs to judge or without its #879 check;
                           PASS = all six finite, no #879 line
    needle_mid (REQUIRED)  FAIL = a P3 needle wrong (named); NOT DECIDED = a P3 start not judged; PASS = P3's three right. A
                           wrong B needle is a FLAG (the daily's answer), never P3's failure.
  nf_ is a start gate (a FAIL = FAIL, named); every counted P3 mid start is one of step 5's starts (its start lines, lossless).
8 THE PLAIN WORDS (verdict line PLAIN; INFO beside the rule's words, from each part's own numbers): faster = the part is ON AT
  LEAST AS FAST and a measure is better beyond its noise (cold / warm / short: TTFT below or prompt tok/s above beyond noise;
  decode: BETTER at every slope, or the raw word when judged on raw) - named; within noise = ON AT LEAST AS FAST otherwise
  (decode: a slope BETTER is named); slower = ON SLOWER; not decided = NOT DECIDED or not in this part.
9 THE TWO PARTS (Karl's weekday window: either part begun by ~17:00 ends by 18:00; the whole gate in one gap begins by 16:15):
  `--part-a` = 1 cold + 2 warm + 7 mid-size (24 starts); `--part-b` = 3 short + 4 decode (14 starts); no part argument = all
  (38 starts). Each part is its own gap with its own outputs (results/r26/gate-ocqs-a / -b; all: results/r26/gate-ocqs)
  and the same rules, judged only on its own parts: the parts it does not run say "in part A" / "in part B" (never NOT
  DECIDED), the REQUIRED list is the part's (cont_P and admits_P3 with the decode; finite_mid and needle_mid with the
  mid-size prompts; the rest in both). A decision needs both parts' verdicts (or the whole gate's).
NEEDLES (INFO, as stage 1): every answer checked - the cold needle (the code), the follow-ups (the code, the line, the colour,
  the place), the short and the mid-size prompts' codes - per arm; a wrong one is named; P3 wrong more often than B -> a FLAG.

START GATES (every server start; stage 1's rule): env_TAG (port0211_rules.py envcheck --ngpu 2 --pins), fenv_TAG (this file's
armenv: one engine of the arm's binary sha, the fetch / instrumentation / fork / v2 / v0.2.17-pin keys -
STRATA_POOL_DEP among them - as configured in the engine and its server, the parent server.py's --config; --dump: the environment for step 5), line_TAG (switch_rules.py startline: the fetch=2
start line; only when the start served), fatal_TAG (no fatal GPU error / stall / engine restart / non-finite line), nf_TAG (the mid-size starts: no #879 /
non-finite line, 7): a FAIL =
FAIL (named). foreign_ / void_ / swap_ (THE STANDING SWAP RULE, Karl 10-26 / 10-27, as work/ds41/tune/tunearm.sh applies it: an
engine of this gate with VmSwap > 0, or swap-ins in 5 samples in a row (2 s apart) while swap use is not falling adding up to
>= 4 MB, or swap-outs in 5 samples in a row adding up to >= 4 MB after the step's first swap-out episode (a new episode after
>= 30 s without swap-outs; the first one is logged only, info_swap_TAG) / rc_ / timeout_ / mem_ (MemAvailable < 12 GB on 2
polls in a row): the start is LEFT OUT -> its part counts without it, and the gate line names it (INCOMPLETE). THE
KERNEL-ERROR STOP as 2B: every gate inside the stop's window or of the step it names is "seen at the stop" (INCOMPLETE,
stopped first), never a FAIL reason.

THE RESULT (verdict.txt: nine lines; decision.txt / .json; result-line.txt). Line 1, in this order (PFX = "SPEED", or "SPEED
(part A: cold, warm, mid)" / "SPEED (part B: short, decode)"):
  PFX FAIL (named) [- and ON SLOWER AT ...]    a REQUIRED check or a start gate failed (the measurement may not be P3's), the
                                              finite check or a P3 needle at mid size among them
  PFX: ON SLOWER AT <parts> [- and not decided: ...]   a part is ON SLOWER (decode, cold 16k / 128k / 200k, warm 16k / 128k /
                                              200k, short)
  PFX NOT DECIDED (named)                     a part NOT DECIDED, a REQUIRED check not run / not decided, a start left out, or a
                                              stop (kernel error, the priority rule)
  PFX: ON AT LEAST AS FAST IN EVERY PART      every REQUIRED check passed and every part (of this run) is ON AT LEAST AS FAST
  Lines 2-8: DECODE (its decision and the word at each slope) / COLD 16K, 128K, 200K / WARM 16K, 128K, 200K / SHORT / MID (the
  finite check and the needles) / PLAIN (faster / within noise / slower / not decided, each part named) / NEEDLES; line 9:
  NOTHING SWITCHES. All are measurements reported to Karl; no line here is a pass that switches anything.

Subcommands (the driver calls them; Python: .venv/bin/python -I -B, nice 19):
  pins CONFIG / armenv EXE CONFIG --sha S [--dump F] [--mock-env F] / startlines STARTLOG [SERVERLOG...] --env F
  promptplan OUT / warmrender CFG_B CFG_P3 / window MINUTES / decode OUTDIR / prompts OUTDIR / rules OUT / decide OUTDIR [--quiet]
  selftest SCRATCH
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
import statistics as stt
import subprocess
import sys
from pathlib import Path

sys.dont_write_bytecode = True
WS = Path("/home/USER/ai-speed-testing/strata-compare")
GD = WS / "work/r26/gate-ocqs"
RU = WS / "work/r23/port0211_rules.py"
SWR = WS / "work/r23/switch-gap/switch_rules.py"
R24 = WS / "work/r24/gaps/r24_rules.py"
CRF = WS / "work/r23/confirm-0213/confirm0213_rules.py"
MK = GD / "make_configsocqs.py"
PC = GD / "prompt_client.py"
SQ = WS / "work/r23/sampled-qwen/sq.py"
WORKWIN = WS / "work/r24/schedule/workwin.py"
S2A = WS / "results/r25/port0216/r25-port0216-s2.json"     # 2A's P2 (P2's recipe source)
S2 = WS / "results/r26/port0217/r26-port0217-s2.json"      # P2 (P3's recipe source; the pins' negative control)
P3 = WS / "results/r26/port0217/r26-port0217-p3.json"      # P3 (Karl 11-21: the port's served config)
MKP3 = WS / "work/r26/p3/make_p3.py"
MKID = WS / "work/r26/gate-0217id/make_configs0217id.py"
S1_OUT = WS / "results/r25/gate-0216s1"
S1_COLDPLAN = S1_OUT / "coldplan.json"
B_SHA = "f078f2684360"
P_SHA = "02bb6c6da19f"                                     # engine-r26p0217s2-ocq (the build P3 names)
NEW_PINS = {"STRATA_KV_HOST_DMA": "0", "STRATA_MTP_BATCH_F16": "0", "STRATA_WINDOW_WARM": "0",
            "STRATA_TOOL_MARKUP_RETRY": "0", "STRATA_OOMD_PACER": "0"}   # (stage 1's, unchanged)
S2_PINS = {"STRATA_PREFILL_V2": "1", "STRATA_GR_FORK": "1"}           # (P3: v2 on, THE FORK ON - Karl 11-21; gate 2B's P2 had it off)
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
V2_LINE = "prompt experts: v2 kernels"
R_ADM = re.compile(r"strata serve: fetch: (\d+) admissions in (\d+) windows")                         # (r24_rules.py's)
B_DEC, P_DEC = ("B1", "B4", "B5", "B8"), ("P2", "P3", "P6", "P7")
DEC_ORDER = ("B1", "P2", "P3", "B4", "B5", "P6", "P7", "B8")
SIZES = ("16k", "128k", "200k")
CP_PASSES = 3
SH_PASSES = 3
SLOPES = (2.3, 3.03, 4.2)
WORD = {"BETTER": "BETTER", "WITHIN NOISE": "WITHIN NOISE", "WORSE": "SLOWER"}   # (r24's words -> 2B's: WORSE = P3 slower)
MIN_DEC = 4
MIN_COLD = 2
MIN_WARM = 2
MIN_SHORT = 2
COLD_FLOOR = 0.010
WARM_FLOOR = 0.030       # (designed here: sub-second TTFTs, 1-ms engine-log resolution on ~40-token reads)
SHORT_FLOOR = 0.020      # (designed here: TTFTs of ~0.1-0.4 s)
TOK_MATCH = 0.02
WARM_TOK_ABS, WARM_TOK_REL = 3, 0.05
WARM_N = 3               # counted follow-ups a start (f1-f3; f0 is the uncounted first small chunk)
WARM_READ_MARGIN = 64    # (review 11-19, SHOULD 3: a follow-up reads at most its new part + 64 tokens; the margin is the coordinator's)
SHORT_N = 8              # counted short prompts a start (rounds 1-2)
COLD_MAX_REUSED = 64
PARK_JUDGE_MS = 20.0     # (work/r22/g17_rules.py's: saves shorter than this are INFO only)
REQUIRED_BASE = ["build_p3", "build8", "buildopts", "cfg", "pins", "pins_p3", "promptplan", "warm_render", "lost_answers",
                 "lossless"]
MID_SIZES = ("24k", "32k", "45k")
PARTS = {"all": ("cold", "warm", "mid", "short", "decode"), "A": ("cold", "warm", "mid"), "B": ("short", "decode")}


def required(part="all"):
    """the REQUIRED gate list of a run of PART (9): cont_P only with the decode (the computed checks - startlines_P3, admits_P3,
    finite_mid, needle_mid - are judged in decide)"""
    return REQUIRED_BASE + (["cont_P"] if "decode" in PARTS[part] else [])


REQUIRED = required("all")
START_FAIL = ("env_", "fenv_", "line_", "fatal_", "nf_")
START_VOID = ("foreign_", "void_", "swap_", "rc_", "timeout_", "mem_")
NO_ENGINE_RE = re.compile(r"no engine \S+ started in job")
STOP_KEYS = ("kstop", "kfail")
INFO_KEYS = ["kstop", "gapend", "reqplan", "window", "priority_override", "lock_sweep", "part"]
NEXT_LINE = ("NOTHING SWITCHES: the OCQ speed gate measures P3 on the OWN_CPU_QUANT=ON engine against the "
             "daily (P3 as served); adopting the ON engine is Karl's call")
GATE_TAG_RE = re.compile(r" \[g(?:os|15) \d\d-\d\d \d\d:\d\d(?::\d\d)?\]$")   # (stage 1's stored gates carry g15)
RULE_FILES = [GD / "gap-gateocqs.sh", GD / "gateocqs_rules.py", MK, PC, GD / "gate-start.sh", SWR, RU,
              WS / "work/r22/g17_rules.py", R24, CRF, WS / "work/r23/confirm-0213/confirm_client.py",
              WS / "work/r23/switch-gap/c2_client.py", WS / "work/r23/afetch-gap/afetch_rules.py",
              WS / "work/r23/sampled-qwen/sq.py", WS / "bringup/lib/with_server.sh", WS / "bringup/lib/srv.sh",
              WS / "bringup/lib/kcheck.sh", WS / "bringup/patchtest.sh", WS / "work/r22/gap9_verdicts.py",
              WS / "work/r22/port_gap4.sh", WORKWIN, WS / "results/r26/port/build-r26p0217.sh", MKP3, MKID,
              WS / "results/r26/port0217/r26-port0217-p3.json", S2A, S2, P3, S1_COLDPLAN, WS / "results/r26/port/build-r26p0217ocq.sh", WS / "strata-r26p0217/terminal/serve/server.py",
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
        _M["ru"] = load("port0211_rules_gos", RU)
    return _M["ru"]


def swr():
    if "swr" not in _M:
        _M["swr"] = load("switch_rules_gos", SWR)
    return _M["swr"]


def r24():
    """work/r24/gaps/r24_rules.py: ADJ, guard, beyond, own_slope, start_stats, compare_adjusted (read-only)"""
    if "r24" not in _M:
        _M["r24"] = load("r24_rules_gos", R24)
    return _M["r24"]


def mk():
    if "mk" not in _M:
        _M["mk"] = load("make_configsocqs_gos", MK)
    return _M["mk"]


def pc():
    if "pc" not in _M:
        _M["pc"] = load("prompt_client_gos", PC)
    return _M["pc"]


def sqm():
    """sq.py (its Renderer: the prompt ids as an arm's own server tree builds them): read-only, its folder on sys.path (2A's)"""
    if "sq" not in _M:
        if str(SQ.parent) not in sys.path:
            sys.path.insert(0, str(SQ.parent))
        _M["sq"] = load("sq_gos", SQ)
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
    """(counts, why): a start counts when its env check PASSED and none of its start gates FAILed (stage 1's left_out)"""
    st = lambda k: (g.get(k) or ("", ""))[0]   # noqa: E731
    bad = [f"{p}{tag}" for p in START_FAIL + START_VOID if st(f"{p}{tag}") == "FAIL"]
    if bad:
        return False, ", ".join(bad) + " FAIL"
    if st(f"env_{tag}") != "PASS":
        return False, f"env_{tag} {st(f'env_{tag}') or 'not written'}"
    return True, "ok"


mean = lambda v: sum(v) / len(v)   # noqa: E731


# ------------------------------------------------------------------------------------------------ before the gap (2A's)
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
    """procs: [(pid, env, sha12, parent_argv, parent_env)] - gate 2A's armenv with the v0.2.17 pins added to the keys (the
    identity gate's; STRATA_POOL_DEP among them)"""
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


def promptplan_state(out=None):
    """(ok, line): the prompt plan - the cold texts are stage 1's (its stored coldplan.json), the short set and the follow-ups"""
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
    sh = p["short"]
    if len(sh) != 12 or sum(x["counted"] for x in sh) != SHORT_N or len({x["text_sha256"] for x in sh}) != 12:
        bad.append(f"the short set is not 12 distinct prompts with {SHORT_N} counted")
    big = [x["name"] for x in sh if x["est_tokens"] >= 1024 or abs(x["est_tokens"] / x["target_tokens"] - 1) > 0.15]
    if big:
        bad.append(f"short prompts off their size or not under 1,024 tokens: {big}")
    if len(p["warm"]) != 4 or sum(x["counted"] for x in p["warm"]) != WARM_N:
        bad.append(f"the follow-ups are not 4 with {WARM_N} counted")
    mid = p.get("mid") or {}
    chunk = p.get("prefill_chunk") or 16384
    if sorted(mid) != sorted(MID_SIZES) or len({x["text_sha256"] for x in mid.values()}) != len(MID_SIZES):
        bad.append(f"the mid-size set is not {', '.join(MID_SIZES)}, each its own text")
    off = [s for s, x in mid.items() if abs(x["est_tokens"] / x["target_tokens"] - 1) > 0.10 or x["est_tokens"] <= chunk
           or x.get("top_logprobs") != 20]
    if off:
        bad.append(f"mid-size prompts off their size, not past the {chunk}-token chunk, or without the top 20 logprobs: {off}")
    if {x["text_sha256"] for x in mid.values()} & {x["text_sha256"] for x in p["sizes"].values()}:
        bad.append("a mid-size text is a cold prompt's")
    line = (f"PROMPT PLAN OK: the cold texts are stage 1's (16k / 128k / 200k: sha256 {', '.join(p['sizes'][s]['text_sha256'][:12] for s in SIZES)} "
            f"= results/r25/gate-0216s1/coldplan.json); {len(p['warm'])} follow-ups ({WARM_N} counted); 12 short prompts "
            f"({SHORT_N} counted), est. {min(x['est_tokens'] for x in sh)}-{max(x['est_tokens'] for x in sh)} tokens; the mid-size set "
            + ", ".join(f"{s} est. {x['est_tokens']} tokens" for s, x in mid.items()) + " (top 20 logprobs)"
            if not bad else "PROMPT PLAN FAILED: " + "; ".join(bad))
    return not bad, line


WARM_SYSTEM = "You are a careful assistant."


def warm_forms():
    """the warm conversation in the gate's own form (the 16k cold prompt + its answer + the first follow-up, as the client
    sends it: no system message) and with a system message in front (review 11-19, LOW 2's form)"""
    C = pc()
    cold, nd = C.prompt_of("16k")
    base = [{"role": "user", "content": cold}, {"role": "assistant", "content": nd["code"]}, {"role": "user", "content": C.WARM_Q[0][1]}]
    return {"the client's form": base, "with a system message": [{"role": "system", "content": WARM_SYSTEM}] + base}


def warm_render_state(cfg_b, cfg_p, _mutate=None):
    """(ok, line): LOW 2 (review 11-19) - the warm conversation rendered to ids by the daily's server tree (B's config) and by
    the port's (P3's), sq.py's Renderer (2A's render check, extended to a 3-turn conversation): identical ids in both forms.
    INFO beside it: how many of the cold request's own ids each tree's follow-up render shares as its prefix. _mutate: the
    selftest's way to make P3's side differ"""
    sq = sqm()
    out, trees, pre = {}, {}, {}
    forms = warm_forms()
    for nm, cp in (("B", cfg_b), ("P3", cfg_p)):
        c = json.loads(Path(cp).read_text())
        trees[nm] = Path(c["server"]).resolve().parent.parent
        R = sq.Renderer(c)
        out[nm] = {k: R(_mutate(m) if (_mutate and nm == "P3") else m) for k, m in forms.items()}
        cold_ids, f_ids = R(forms["the client's form"][:1]), out[nm]["the client's form"]
        n = 0
        while n < min(len(cold_ids), len(f_ids)) and cold_ids[n] == f_ids[n]:
            n += 1
        pre[nm] = (n, len(cold_ids))
    diff = [k for k in forms if out["B"][k] != out["P3"][k]]
    rel = lambda p: p.relative_to(WS) if p.is_relative_to(WS) else p   # noqa: E731
    line = (f"WARM RENDER {'OK' if not diff else 'FAILED'}: the 16k cold prompt + its answer + the first follow-up through the "
            f"daily's server code ({rel(trees['B'])}) and the port's ({rel(trees['P3'])}): "
            + ", ".join(f"{k} {len(out['B'][k])} v {len(out['P3'][k])} ids" for k in forms)
            + (f"; DIFFER: {diff}" if diff else "; identical ids")
            + f"; (info) the follow-up's ids share {pre['B'][0]} / {pre['P3'][0]} of the cold request's {pre['B'][1]} / "
            f"{pre['P3'][1]} ids as their prefix (B / P3)")
    return not diff, line


def cmd_warmrender(a):
    try:
        ok, line = warm_render_state(a.cfg_b, a.cfg_p)
    except Exception as e:   # (a tree's import failing is a FAIL with its reason, never a crash of the driver)
        ok, line = False, f"WARM RENDER FAILED: {type(e).__name__}: {str(e)[:200]}"
    print(line)
    gate(a, "PASS" if ok else "FAIL", line[:400])
    return 0 if ok else 1


def cmd_promptplan(a):
    ok, line = promptplan_state(a.out)
    print(line)
    gate(a, "PASS" if ok else "FAIL", line[:400])
    return 0 if ok else 1


# (Karl 11-19 22:30, "Open night tonight ... This overrides the 18:00 pause tonight, desk work included"): the one override
# that may stand in for the weekday clause - recorded by `workwin.py set until 07:00 "Karl 11-19 22:30: open night ..."`.
# Any other override (a scoped window, an open-ended one, the night icon) keeps the weekday clause (re-review SHOULD, 11-19).
KARL_NIGHT_1119 = "ok: work window (Karl 11-19 22:30: open night"
# (Karl 11-20 18:35, "Usage has reset. Karl is away until about 1 AM, so this message opens an evening window: now until 00:45
# tonight ... GPU work is allowed for the whole window"): the second such override, recorded by `workwin.py set until 00:45
# "Karl 11-20 18:35: evening window ..."`; the run must still end inside it (may-start). Nothing else is accepted.
KARL_EVENING_1120 = "ok: work window (Karl 11-20 18:35: evening window"
# (Karl 11-23 ~20:00, "Open night tonight (Karl's OK): GPU work allowed until 06:30 Tue Nov 24"): the third such override, recorded by
# `workwin.py set until 06:30 "Karl 11-23 20:00: open night ..."`; the run must still end inside it (may-start).
KARL_NIGHT_1123 = "ok: work window (Karl 11-23 20:00: open night"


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
    karl_window = wr == 0 and (wout[0].startswith(KARL_NIGHT_1119) or wout[0].startswith(KARL_EVENING_1120) or wout[0].startswith(KARL_NIGHT_1123))   # (Karl 11-19 22:30) ONLY that night's window (re-review SHOULD)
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
    if os.environ.get("GOS_NOW"):          # (tests and the mock only)
        now = dt.datetime.strptime(os.environ["GOS_NOW"], "%Y-%m-%d %H:%M")
    ok, line = window_ok(a.minutes, now)
    print(line)
    gate(a, "INFO", line[:300])
    return 0 if ok else 2


# ------------------------------------------------------------------------------------------------ start lines (2A's)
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


def cold_tags(size, arm):
    return [f"c{size[:-1]}{arm}{k}" for k in range(1, CP_PASSES + 1)]


def short_tags(arm):
    return [f"s{arm}{k}" for k in range(1, SH_PASSES + 1)]


def p3_tags():
    return list(P_DEC) + [t for s in SIZES for t in cold_tags(s, "P")] + short_tags("P") + [t for t, _, a in mid_order() if a == "P"]


def counted_p3(o, g, stop_tags=()):
    """the P3 starts that served (an engine-log slice) and count (start gates clean), not named by a kernel stop"""
    return [t for t in p3_tags() if (Path(o) / "englog" / f"{t}.englog").exists() and start_counts(g, t)[0] and t not in stop_tags]


def startlines_all(o, g, stop_tags=()):
    """(PASS / FAIL / NOT-DECIDED, line): step 5 - every counted P3 start's sl_TAG"""
    gs = tup(g)
    cp = counted_p3(o, gs, stop_tags)
    if not cp:
        return "NOT-DECIDED", "startlines_P3: no counted P3 start"
    miss = [t for t in cp if f"sl_{t}" not in gs]
    bad = [t for t in cp if f"sl_{t}" in gs and gs[f"sl_{t}"][0] != "PASS"]
    if bad:
        return "FAIL", (f"startlines_P3: {len(bad)} of {len(cp)} counted P3 starts fail ({', '.join(bad)}) - first: "
                        f"{gs['sl_' + bad[0]][1][:220]}")
    if miss:
        return "NOT-DECIDED", f"startlines_P3: {len(miss)} of {len(cp)} counted P3 starts were not checked ({', '.join(miss)})"
    return "PASS", (f"startlines_P3: {len(cp)} of {len(cp)} counted P3 starts - 5/5 wanted lines (the v2 kernels' line among them), "
                    "none unwanted, the fork ON and v2 on in the engine's and the server's environment as each served")


# ------------------------------------------------------------------------------------------------ 4 decode (stage 1's)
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
    t0 = mean([r["tpw"] for r in B])
    ab = [r["msw"] - slope * (r["tpw"] - t0) for r in B]
    ax = [r["msw"] - slope * (r["tpw"] - t0) for r in X]
    _d, ch_ms, half = R.beyond(ab, ax, A["floor_adj"])
    _g, _c, se = R.guard(ab, ax, A["sd_adj"])
    noise = max(half, se)
    v = ("BETTER" if ch_ms < 0 else "WORSE") if abs(ch_ms) > noise else "WITHIN NOISE"
    tb, tx = 1000 * t0 / mean(ab), 1000 * t0 / mean(ax)
    return {"slope": slope, "verdict": v, "word": WORD[v], "change": tx / tb - 1.0, "change_ms": ch_ms, "noise": noise,
            "base": tb, "arm": tx, "ref_tpw": t0}


def decode_line(o, g=None):
    """(decision, [lines], data) - the docstring's step 4 (stage 1's decode_line; the words for P3)"""
    R = r24()
    A = R.ADJ
    g = read_gates(o) if g is None else g
    gs = tup(g)
    B, lb = dec_rows(o, gs, B_DEC)
    X, lx = dec_rows(o, gs, P_DEC)
    lo = lb + lx
    head = ("DECODE (stage 1's method: the adjusted metric, 4 v 4, the verdict required at slopes 2.3 / 3.03 / 4.2; P3 = the fork "
            "ON, STRATA_POOL_DEP=1: the served config)")
    if len(B) < MIN_DEC or len(X) < MIN_DEC:
        return "NOT DECIDED", [f"{head}: NOT DECIDED - {len(B)} B / {len(X)} P3 counted starts (want {MIN_DEC} a side); left out: "
                               f"{', '.join(lo) or 'none'}"], {"n": (len(B), len(X)), "left": lo, "per_slope": []}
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
                           f"{100 * p['noise']:.2f} %) {p['word']}" for p in per)
    raw_txt = f"raw tok/s {mean(rb):.2f} -> {mean(rx):.2f} ({100 * r_ch:+.2f} %, noise {100 * r_noise:.2f} %) {WORD[r_v]}"
    flag = ("FLAG: adjusted BETTER but the net is not positive (an acceptance loss the guard did not catch would cancel it)"
            if at[3.03]["verdict"] == "BETTER" and net <= 0 and not (a_d or w_d) else "")
    cls = {p["slope"]: ("SLOWER" if p["verdict"] == "WORSE" else "NOT SLOWER") for p in per}
    if a_d:
        dv, judged = "NOT DECIDED", ("the acceptance guard tripped - these starts' acceptance differs beyond its noise; raw "
                                     "tok/s from them carries that luck and decides nothing. Next: a raw-time comparison with "
                                     "more and longer requests per start (r24's rule)")
    elif w_d:
        dv = "ON SLOWER" if r_v == "WORSE" else "ON AT LEAST AS FAST"
        judged = "JUDGED ON RAW tok/s: the window-width guard tripped (the 4 v 4 raw method resolves about 3.7 %)"
    elif len(set(cls.values())) == 1:
        dv = "ON SLOWER" if cls[3.03] == "SLOWER" else "ON AT LEAST AS FAST"
        judged = (f"judged on the acceptance-adjusted time (both guards ok); {cls[3.03]} at every slope 2.3 / 3.03 / 4.2"
                  + ("" if len({p['verdict'] for p in per}) == 1 else
                     f" (the words differ: {', '.join(p['word'] for p in per)} - the decision is the same at each)"))
    else:
        dv, judged = "NOT DECIDED", ("the verdict depends on the slope: " + ", ".join(f"{s:.2f} {c}" for s, c in cls.items())
                                     + " - Karl 11-18: it must hold for every slope in 2.3-4.2")
    lines = [f"{head}: {dv} - {judged}",
             f"  adjusted (at the base's {t0:.3f} tokens/window): {slopes_txt}; this comparison's own pooled slope "
             + (f"{own:.2f}" if own is not None else "not computable") + " (a read-out)",
             f"  {raw_txt}; guards: {g1}; {g2}; implied net at P3's own acceptance (slope 3.03) {100 * net:+.2f} %"
             + (f" - {flag}" if flag else ""),
             "  starts: " + ", ".join(f"{r['tag']} {r['tok_s']:.2f} tok/s, {r['tpw']:.3f} tok/window, {r['msw']:.3f} ms/window, "
                                      f"width {r['width']:.3f}" for r in B + X) + (f"; left out: {', '.join(lo)}" if lo else "")]
    return dv, lines, {"per_slope": per, "raw": {"verdict": r_v, "word": WORD[r_v], "change": r_ch, "noise": r_noise}, "guards":
                       {"acceptance": g1, "width": g2, "tripped": [n for n, d in (("acceptance", a_d), ("width", w_d)) if d]},
                       "own_slope": own, "net": net, "flag": flag, "n": (len(B), len(X)), "left": lo,
                       "starts": {r["tag"]: r for r in B + X}}


def slope_words(dd):
    return ", ".join(f"{p['slope']:.2f} {p['word'].lower()}" for p in dd.get("per_slope") or []) or "no slopes"


def cmd_decode(a):
    _, lines, _ = decode_line(a.outdir)
    print("\n".join(lines))
    return 0


def englog_text(o, tag):
    p = Path(o) / "englog" / f"{tag}.englog"
    return p.read_text(errors="replace") if p.exists() else ""


def admissions(o, g):
    """(PASS / NOT-DECIDED, line): stage 1's admits_P - every counted P3 decode start's 'fetch: N admissions in W windows'
    lines sum to N > 0; B's and P3's admissions per window and their ratio as INFO"""
    gs = tup(g)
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
    info = (f"admissions per window B {rb:.3f} v P3 {rp:.3f}" + (f" (P3 / B {rp / rb:.2f}, INFO)" if rb else " (INFO)")
            if rb is not None and rp is not None else "admissions per window: not both arms counted")
    txt = "; ".join(f"{t} {a} in {w} windows" for t, (a, w) in per.items())
    if not bp:
        return "NOT-DECIDED", f"admits_P3: no counted P3 decode start; {info}"
    if zero:
        return "NOT-DECIDED", f"admits_P3: {', '.join(zero)} admitted nothing (the fetch tier unexercised); {info}; {txt}"
    return "PASS", f"admits_P3: every counted P3 decode start admitted (the fetch tier exercised); {info}; {txt}"


def work_line(o, g):
    """INFO (stage 1's): per seeded request, B's and P3's mean completion tokens, engine passes, continuation share and
    thinking limit, over the counted decode starts"""
    gs = tup(g)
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
        return "WORK PER REQUEST (INFO, B v P3): no counted decode start's records"
    m = lambda v: f"{sum(v) / len(v):.0f}" if v else "-"   # noqa: E731
    f = lambda v: f"{sum(v) / len(v):.2f}" if v else "-"   # noqa: E731
    j = lambda s: "/".join(str(v) for v in sorted(s, key=str)) or "-"   # noqa: E731
    parts = []
    for n, d in agg.items():
        b, x = d.get("B", {}), d.get("P", {})
        parts.append(f"{n}: tokens {m(b.get('tok', []))} v {m(x.get('tok', []))}, passes {f(b.get('runs', []))} v "
                     f"{f(x.get('runs', []))}, continued {f(b.get('cont', []))} v {f(x.get('cont', []))}, think limit "
                     f"{j(b.get('lim', set()))} v {j(x.get('lim', set()))}")
    return "WORK PER REQUEST (INFO, B v P3, means over the counted starts): " + "; ".join(parts)


# ------------------------------------------------------------------------------------------------ 1 cold prompts (stage 1's)
def cold_order():
    """the starts in gap order: per pass, per size, B P3 (pass odd) / P3 B (pass even) - stage 1's"""
    out = []
    for k in range(1, CP_PASSES + 1):
        for s in SIZES:
            for arm in (("B", "P") if k % 2 else ("P", "B")):
                out.append((f"c{s[:-1]}{arm}{k}", s, arm))
    return out


def short_order():
    """the short starts in gap order: pass 1 B P3, pass 2 P3 B, pass 3 B P3"""
    return [(f"s{arm}{k}", arm) for k in range(1, SH_PASSES + 1) for arm in (("B", "P") if k % 2 else ("P", "B"))]


def rel_noise(b, x, floor):
    """max(the larger half-range relative to mean(B), 2 SE of the difference from the pooled per-start sd, FLOOR)"""
    R = r24()
    mb = sum(b) / len(b)
    half = max((max(b) - min(b)) / 2 / mb, (max(x) - min(x)) / 2 / mb)
    _g, _c, se = R.guard(b, x, 0.0)
    return max(half, se, floor)


def cold_rec(recs):
    """the cold record: the first one of class cold (stage 1's records have no class: the first)"""
    for r in recs:
        if r.get("class", "cold") == "cold":
            return r
    return None


def cold_size(o, g, size):
    """stage 1's cold rule (P = P3)"""
    rows = {}
    left = []
    for arm in ("B", "P"):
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
    B, X = rows["B"], rows["P"]
    head = f"COLD {size} (a fresh server's first prompt, B vs P3; stage 1's rule)"
    if len(B) < MIN_COLD or len(X) < MIN_COLD:
        return "NOT DECIDED", f"{head}: NOT DECIDED - {len(B)} B / {len(X)} P3 counted starts (want {MIN_COLD} a side); left out: {', '.join(left) or 'none'}", {}
    tb, tx = [r["eng"]["prompt"] for r in B], [r["eng"]["prompt"] for r in X]
    if abs(mean(tx) / mean(tb) - 1) > TOK_MATCH:
        return "NOT DECIDED", f"{head}: NOT DECIDED - not the same work: prompt tokens B {mean(tb):.0f} vs P3 {mean(tx):.0f}", {}
    rb, rx = [r["prompt_tok_s"] for r in B], [r["prompt_tok_s"] for r in X]
    fb, fx = [r["ttft_s"] for r in B], [r["ttft_s"] for r in X]
    rc, rn = mean(rx) / mean(rb) - 1, rel_noise(rb, rx, COLD_FLOOR)
    fc, fn = mean(fx) / mean(fb) - 1, rel_noise(fb, fx, COLD_FLOOR)
    slow = [w for w, d in (("prompt tok/s", rc < -rn), ("TTFT", fc > fn)) if d]
    v = "ON SLOWER" if slow else "ON AT LEAST AS FAST"
    wrong = [r for r in B + X if not r.get("answer_ok")]
    line = (f"{head}: {v}{' (' + ', '.join(slow) + ' beyond noise)' if slow else ''} - prompt tok/s (engine) B {mean(rb):,.0f} -> P3 "
            f"{mean(rx):,.0f} ({100 * rc:+.2f} %, noise {100 * rn:.2f} %); TTFT B {mean(fb):.2f} -> P3 {mean(fx):.2f} s "
            f"({100 * fc:+.2f} %, noise {100 * fn:.2f} %); {len(B)} v {len(X)} starts, {mean(tb):,.0f} prompt tokens"
            + (f"; left out: {', '.join(left)}" if left else "")
            + (f"; (info) the needle answer wrong in {len(wrong)} start(s)" if wrong else "; (info) every needle answer right"))
    return v, line, {"rate": rc, "rate_noise": rn, "ttft": fc, "ttft_noise": fn, "n": (len(B), len(X)), "left": left}


def cold_lines(o, g=None):
    g = read_gates(o) if g is None else g
    return {s: cold_size(o, tup(g), s) for s in SIZES}


# ------------------------------------------------------------------------------------------------ 2 warm follow-ups (new)
def warm_read(r):
    """(read, bound): a follow-up's engine read count and the read-count rule's bound (review 11-19, SHOULD 3) = (its prompt
    tokens - the previous request's prompt tokens) + 64: the new part (the previous answer + the new message) plus 64 for
    template / checkpoint boundaries. bound None: the record has no previous prompt (then the client's own flag decides)"""
    e = r.get("eng") or {}
    if r.get("prev_prompt") is None or e.get("prompt") is None:
        return e.get("read"), None
    return e.get("read"), e["prompt"] - r["prev_prompt"] + WARM_READ_MARGIN


def fname(r):
    return str(r.get("name", "?")).rsplit("-", 1)[-1]


def warm_size(o, g, size):
    """(verdict, line, data) - the docstring's step 2. Reuse is judged on EVERY answered follow-up, f0 included (review SHOULD
    2; f0's time stays uncounted): read <= its bound, and on P3 also read <= B's median read of the same follow-up + 64. B's
    starts come first, so their reads are P3's reference"""
    rows, first = {"B": [], "P": []}, {"B": [], "P": []}
    left, p3_noreuse, b_noreuse, p3_fail = [], [], [], []
    b_reads = {}   # follow-up name -> the reads of B's starts whose every follow-up passed its bound
    for arm in ("B", "P"):
        for t in cold_tags(size, arm):
            ok, why = start_counts(g, t)
            if not ok:
                left.append(f"{t} ({why})")
                continue
            recs = read_jsonl(Path(o) / "cold" / t / "rec.jsonl")
            c = cold_rec(recs)
            ws = [r for r in recs if r.get("class") == "warm"]
            if not ws:
                left.append(f"{t} (no follow-up records" + (": the cold prompt was not answered" if not c or c.get("finish") == "error"
                                                          else "") + ")")
                continue
            ans = [r for r in ws if r.get("finish") != "error" and r.get("eng") and r.get("ttft_s") is not None]
            over = []
            for r in ans:
                rd, bd = warm_read(r)
                why_ = []
                if bd is None:
                    if not r.get("warm"):
                        why_.append("not warm (the client's flag)")
                elif rd > bd:
                    why_.append(f"read {rd} > its bound {bd}")
                bref = b_reads.get(fname(r)) if arm == "P" else None
                if bref and rd > stt.median(bref) + WARM_READ_MARGIN:
                    why_.append(f"read {rd} > B's {stt.median(bref):.0f} + {WARM_READ_MARGIN}")
                if why_:
                    over.append(f"{fname(r)} {', '.join(why_)}")
            if over:
                w = f"{t} ({'; '.join(over)})"
                if arm == "P":
                    p3_noreuse.append(w)
                else:
                    b_noreuse.append(w)
                    left.append(f"{t} (the cached conversation not reused: {'; '.join(over)})")
                continue
            f0 = [r for r in ws if not r.get("counted")]
            if f0 and f0[0].get("ttft_net_s") is not None:
                first[arm].append(f0[0]["ttft_net_s"])
            good = [r for r in ans if r.get("counted")]
            if len(good) < WARM_N:
                w = f"{t} ({len(good)} of {WARM_N} counted follow-ups answered with a stats line and a TTFT)"
                (p3_fail if arm == "P" else left).append(w)
                continue
            if arm == "B":
                for r in ans:
                    b_reads.setdefault(fname(r), []).append(r["eng"]["read"])
            pk = [(r.get("park_ms") or 0) for r in good]
            ms = sum(r["eng"]["read_ms"] for r in good) - sum(pk)
            rows[arm].append({"tag": t, "ttft": mean([r["ttft_s"] - p / 1000.0 for r, p in zip(good, pk)]),
                              "rate": 1000.0 * sum(r["eng"]["read"] for r in good) / ms if ms > 0 else None,
                              "new": mean([r["eng"]["read"] for r in good]), "ctx": mean([r["eng"]["reused"] for r in good])})
    B, X = rows["B"], rows["P"]
    head = f"WARM {size} (3 follow-up turns on the cached conversation, B vs P3)"
    fu = (f"; (info) the first follow-up (uncounted, the first small chunk) TTFT B {mean(first['B']):.3f} v P3 {mean(first['P']):.3f} s"
          if first["B"] and first["P"] else "")
    data = {"n": (len(B), len(X)), "left": left, "p3_not_reused": p3_noreuse, "b_not_reused": b_noreuse, "p3_failed": p3_fail}
    if p3_noreuse:
        return "ON SLOWER", (f"{head}: ON SLOWER (the cached conversation NOT REUSED: a P3 follow-up read more than its new part + "
                             f"{WARM_READ_MARGIN} tokens, or more than B's read + {WARM_READ_MARGIN}) - {'; '.join(p3_noreuse)}"
                             + (f"; left out: {', '.join(left)}" if left else "") + fu), data
    if p3_fail:
        return "NOT DECIDED", (f"{head}: NOT DECIDED - P3's follow-ups failed: {'; '.join(p3_fail)}"
                               + (f"; left out: {', '.join(left)}" if left else "") + fu), data
    if len(B) < MIN_WARM or len(X) < MIN_WARM:
        return "NOT DECIDED", (f"{head}: NOT DECIDED - {len(B)} B / {len(X)} P3 counted starts (want {MIN_WARM} a side); left out: "
                               f"{', '.join(left) or 'none'}" + fu), data
    nb, nx = mean([r["new"] for r in B]), mean([r["new"] for r in X])
    cb, cx = mean([r["ctx"] for r in B]), mean([r["ctx"] for r in X])
    if abs(nx - nb) > max(WARM_TOK_ABS, WARM_TOK_REL * nb, WARM_READ_MARGIN) or abs(cx / cb - 1) > TOK_MATCH:   # (re-review LOW 11-19: the read margin)
        return "NOT DECIDED", (f"{head}: NOT DECIDED - not the same work: new tokens B {nb:.1f} vs P3 {nx:.1f}, context B {cb:,.0f} "
                               f"vs P3 {cx:,.0f}" + fu), data
    fb, fx = [r["ttft"] for r in B], [r["ttft"] for r in X]
    fc, fn = mean(fx) / mean(fb) - 1, rel_noise(fb, fx, WARM_FLOOR)
    have_rate = all(r["rate"] for r in B + X)
    rc = rn = None
    if have_rate:
        rb, rx = [r["rate"] for r in B], [r["rate"] for r in X]
        rc, rn = mean(rx) / mean(rb) - 1, rel_noise(rb, rx, WARM_FLOOR)
    slow = [w for w, d in (("TTFT", fc > fn), ("new-token prompt tok/s", have_rate and rc < -rn)) if d]
    v = "ON SLOWER" if slow else "ON AT LEAST AS FAST"
    line = (f"{head}: {v}{' (' + ', '.join(slow) + ' beyond noise)' if slow else ''} - TTFT B {mean(fb):.3f} -> P3 {mean(fx):.3f} s "
            f"({100 * fc:+.2f} %, noise {100 * fn:.2f} %); "
            + (f"new-token prompt tok/s (engine) B {mean(rb):,.0f} -> P3 {mean(rx):,.0f} ({100 * rc:+.2f} %, noise {100 * rn:.2f} %); "
               if have_rate else "new-token prompt tok/s: a read of 0 ms (not judged); ")
            + f"{len(B)} v {len(X)} starts x {WARM_N} follow-ups, {nb:.0f} new tokens on a {cb:,.0f}-token context"
            + (f"; left out: {', '.join(left)}" if left else "") + fu)
    data.update({"ttft": fc, "ttft_noise": fn, "rate": rc, "rate_noise": rn})
    return v, line, data


def warm_lines(o, g=None):
    g = read_gates(o) if g is None else g
    return {s: warm_size(o, tup(g), s) for s in SIZES}


# ------------------------------------------------------------------------------------------------ 3 short prompts (new)
def short_part(o, g=None):
    """(verdict, line, data, save line, save flag) - the docstring's step 3"""
    g = tup(read_gates(o) if g is None else g)
    rows, left, parks, first, persize = {"B": [], "P": []}, [], {"B": [], "P": []}, {"B": [], "P": []}, {"B": {}, "P": {}}
    for t, arm in short_order():
        ok, why = start_counts(g, t)
        if not ok:
            left.append(f"{t} ({why})")
            continue
        recs = [r for r in read_jsonl(Path(o) / "short" / t / "rec.jsonl") if r.get("class") == "short"]
        cnt = [r for r in recs if r.get("counted")]
        good = [r for r in cnt if r.get("finish") != "error" and r.get("eng") and r.get("ttft_s") is not None]
        if len(good) < SHORT_N:
            left.append(f"{t} ({len(good)} of {SHORT_N} counted short prompts answered with a stats line and a TTFT)")
            continue
        notcold = [r["name"] for r in good if not r.get("cold")]
        if notcold:
            left.append(f"{t} (not cold: {', '.join(notcold)})")
            continue
        pk = [(r.get("park_ms") or 0) for r in good]
        ms = sum(r["eng"]["read_ms"] for r in good) - sum(pk)
        net = [r["ttft_s"] - p / 1000.0 for r, p in zip(good, pk)]
        if ms <= 0 or min(net) <= 0:
            left.append(f"{t} (a save longer than its prompt's time)")
            continue
        rows[arm].append({"tag": t, "ttft": mean(net), "rate": 1000.0 * sum(r["eng"]["read"] for r in good) / ms,
                          "tokens": sum(r["eng"]["prompt"] for r in good)})
        parks[arm] += pk
        for r, n_ in zip(good, net):
            persize[arm].setdefault(r.get("target_tokens"), []).append(n_)
        first[arm] += [r["ttft_s"] - (r.get("park_ms") or 0) / 1000.0 for r in recs if not r.get("counted") and r.get("ttft_s") is not None]
    B, X = rows["B"], rows["P"]
    head = "SHORT (cold prompts of ~300-900 tokens: v2's staged path on P3, MMQ on the daily; B vs P3; the save excluded)"
    med = lambda v: stt.median(v) if v else None   # noqa: E731
    sv = (f"THE SAVE BEFORE A SHORT PROMPT (11-07 amendment: excluded from both short numbers; INFO here): median B "
          + (f"{med(parks['B']):.0f}" if parks["B"] else "-") + " ms v P3 " + (f"{med(parks['P']):.0f}" if parks["P"] else "-")
          + f" ms over {len(parks['B'])} / {len(parks['P'])} counted prompts")
    sflag = ""
    big = [a for a in ("B", "P") if parks[a] and med(parks[a]) >= PARK_JUDGE_MS]
    if big:
        sflag = (f"the short prompts' save is {PARK_JUDGE_MS:.0f} ms or more on {', '.join('P3' if a == 'P' else a for a in big)} "
                 "(g17's save rule would judge it against its stored band - not done here: for review)")
        sv += " - at or above g17's 20-ms judging floor: for review (FLAG)"
    else:
        sv += f" - below g17's {PARK_JUDGE_MS:.0f}-ms judging floor (INFO only)"
    data = {"n": (len(B), len(X)), "left": left}
    if len(B) < MIN_SHORT or len(X) < MIN_SHORT:
        return "NOT DECIDED", (f"{head}: NOT DECIDED - {len(B)} B / {len(X)} P3 counted starts (want {MIN_SHORT} a side); left out: "
                               f"{', '.join(left) or 'none'}"), data, sv, sflag
    tb, tx = [r["tokens"] for r in B], [r["tokens"] for r in X]
    if abs(mean(tx) / mean(tb) - 1) > TOK_MATCH:
        return "NOT DECIDED", f"{head}: NOT DECIDED - not the same work: prompt tokens B {mean(tb):.0f} vs P3 {mean(tx):.0f}", data, sv, sflag
    fb, fx = [r["ttft"] for r in B], [r["ttft"] for r in X]
    rb, rx = [r["rate"] for r in B], [r["rate"] for r in X]
    fc, fn = mean(fx) / mean(fb) - 1, rel_noise(fb, fx, SHORT_FLOOR)
    rc, rn = mean(rx) / mean(rb) - 1, rel_noise(rb, rx, SHORT_FLOOR)
    slow = [w for w, d in (("TTFT", fc > fn), ("prompt tok/s", rc < -rn)) if d]
    v = "ON SLOWER" if slow else "ON AT LEAST AS FAST"
    sizes = sorted(set(persize["B"]) & set(persize["P"]))
    ps = "; ".join(f"{s}: {1000 * mean(persize['B'][s]):.0f} v {1000 * mean(persize['P'][s]):.0f} ms" for s in sizes)
    fu = (f"; (info) the warm-up round (uncounted: each size's first use) TTFT B {1000 * mean(first['B']):.0f} v P3 "
          f"{1000 * mean(first['P']):.0f} ms" if first["B"] and first["P"] else "")
    line = (f"{head}: {v}{' (' + ', '.join(slow) + ' beyond noise)' if slow else ''} - TTFT (net of the save) B {1000 * mean(fb):.1f} "
            f"-> P3 {1000 * mean(fx):.1f} ms ({100 * fc:+.2f} %, noise {100 * fn:.2f} %); prompt tok/s (engine, net of the save) B "
            f"{mean(rb):,.0f} -> P3 {mean(rx):,.0f} ({100 * rc:+.2f} %, noise {100 * rn:.2f} %); {len(B)} v {len(X)} starts x "
            f"{SHORT_N} prompts ({mean(tb):,.0f} prompt tokens a start); (info) per size, mean TTFT B v P3: {ps}"
            + (f"; left out: {', '.join(left)}" if left else "") + fu)
    data.update({"ttft": fc, "ttft_noise": fn, "rate": rc, "rate_noise": rn})
    return v, line, data, sv, sflag


def cmd_prompts(a):
    g = read_gates(a.outdir)
    for s, (v, line, _) in cold_lines(a.outdir, g).items():
        print(line)
    for s, (v, line, _) in warm_lines(a.outdir, g).items():
        print(line)
    v, line, _, sv, _ = short_part(a.outdir, g)
    print(line)
    print(sv)
    print(mid_part(a.outdir, g)[4])
    return 0


# ------------------------------------------------------------------------------------------------ needles (INFO)
def needles(o, g):
    """(line, data, flag): every answer checked, per arm, over the counted starts"""
    gs = tup(g)
    cnt = {a: {"cold": [0, 0], "warm": [0, 0], "short": [0, 0], "mid": [0, 0]} for a in ("B", "P")}
    wrong = []
    for t, s, arm in cold_order():
        if not start_counts(gs, t)[0]:
            continue
        for r in read_jsonl(Path(o) / "cold" / t / "rec.jsonl"):
            k = r.get("class", "cold")
            if r.get("finish") == "error" or not r.get("eng"):
                continue
            cnt[arm][k][1] += 1
            cnt[arm][k][0] += bool(r.get("answer_ok"))
            if not r.get("answer_ok"):
                wrong.append(f"{t} {r.get('name')} ({str(r.get('content', ''))[:24]!r})")
    for t, arm in short_order():
        if not start_counts(gs, t)[0]:
            continue
        for r in read_jsonl(Path(o) / "short" / t / "rec.jsonl"):
            if r.get("finish") == "error" or not r.get("eng"):
                continue
            cnt[arm]["short"][1] += 1
            cnt[arm]["short"][0] += bool(r.get("answer_ok"))
            if not r.get("answer_ok"):
                wrong.append(f"{t} {r.get('name')} ({str(r.get('content', ''))[:24]!r})")
    for t, s, arm in mid_order():   # (11-23) the mid-size prompts' codes
        if not start_counts(gs, t)[0]:
            continue
        for r in read_jsonl(Path(o) / "mid" / t / "rec.jsonl"):
            if r.get("finish") == "error" or not r.get("eng"):
                continue
            cnt[arm]["mid"][1] += 1
            cnt[arm]["mid"][0] += bool(r.get("answer_ok"))
            if not r.get("answer_ok"):
                wrong.append(f"{t} {r.get('name')} ({str(r.get('content', ''))[:24]!r})")
    f = lambda a, k: f"{cnt[a][k][0]}/{cnt[a][k][1]}"   # noqa: E731
    short_txt = (f"NEEDLES cold B {f('B', 'cold')}, P3 {f('P', 'cold')}; warm B {f('B', 'warm')}, P3 {f('P', 'warm')}; short B "
                 f"{f('B', 'short')}, P3 {f('P', 'short')}; mid B {f('B', 'mid')}, P3 {f('P', 'mid')}")
    line = (f"NEEDLES (INFO, as stage 1: every answer checked - the cold codes, the follow-ups' code / line / colour / place, the "
            f"short and mid-size prompts' codes; the mid-size P3 needles are also judged in MID): cold B {f('B', 'cold')} v P3 {f('P', 'cold')}; warm follow-ups B {f('B', 'warm')} v P3 "
            f"{f('P', 'warm')}; short B {f('B', 'short')} v P3 {f('P', 'short')}; mid-size B {f('B', 'mid')} v P3 {f('P', 'mid')} right"
            + (f"; wrong: {'; '.join(wrong[:8])}" + (f" (+{len(wrong) - 8} more)" if len(wrong) > 8 else "") if wrong else ""))
    wb = sum(c[1] - c[0] for c in cnt["B"].values())
    wp = sum(c[1] - c[0] for c in cnt["P"].values())
    flag = f"P3 answered {wp} check(s) wrong, B {wb} (the needle answers are INFO; see the NEEDLES line)" if wp > wb else ""
    return line, short_txt, cnt, flag



# ------------------------------------------------------------------------------------------------ 7 the mid-size prompts (new)
def mid_order():
    """the mid-size starts in gap order: per size B then P3 (one cold prompt a size on each arm)"""
    return [(f"m{s[:-1]}{arm}1", s, arm) for s in MID_SIZES for arm in ("B", "P")]


def lpf(r):
    lp = (r or {}).get("lp_first") or {}
    return f"{lp['logprob']:.4f}" if isinstance(lp.get("logprob"), (int, float)) else "-"


def mid_part(o, g):
    """(finite verdict, its line, needle verdict, its line, the MID line, the verdict line's MID, data) - the docstring's step 7"""
    gs = tup(g)
    nonfin, undecided, wrong_p, wrong_b, rows = [], [], [], [], {}
    for t, s, arm in mid_order():
        an = "P3" if arm == "P" else "B"
        recs = [r for r in read_jsonl(Path(o) / "mid" / t / "rec.jsonl") if r.get("class") == "mid"]
        r = recs[0] if recs else None
        nf = gs.get(f"nf_{t}")
        hit = ([f"#879 line: {nf[1][:120]}"] if nf and nf[0] == "FAIL" else []) + (
            [str(r.get("finite_why", ""))[:140]] if r and r.get("finite") is False else [])
        if hit:   # (any non-finite value or #879 line, on either arm, whatever else the start did)
            nonfin.append(f"{t} ({an} {s}: {'; '.join(hit)})")
            continue
        ok, why = start_counts(gs, t)
        if not ok:
            undecided.append(f"{t} ({why})")
        elif not r or r.get("finish") == "error" or not r.get("eng"):
            undecided.append(f"{t} (no answer / stats line)")
        elif r.get("finite") is not True:
            undecided.append(f"{t} ({str(r.get('finite_why') or 'no logprobs')[:100]})")
        elif not nf:
            undecided.append(f"{t} (no #879 line check)")
        else:
            rows[t] = r
            if not r.get("answer_ok"):
                (wrong_p if arm == "P" else wrong_b).append(f"{t} ({s}: {str(r.get('content', ''))[:24]!r})")
    fv = "FAIL" if nonfin else "NOT-DECIDED" if undecided else "PASS"
    fl = ("FINITE FAIL - NON-FINITE: " + "; ".join(nonfin) if nonfin else
          "FINITE NOT DECIDED - " + "; ".join(undecided) if undecided else
          "FINITE PASS - the engine's own #879 check (every window, the prompt's last row included) reported nothing on the 6 "
          "starts: no #879 line, no #879 error; every answer's LP entries present, the first the reply's first token with its 20 "
          "top logprobs, the entries spelling the reply, every value finite (the servers drop non-finite LP lines, so the "
          "entries alone cannot show a NaN)")
    p_miss = [t for t, _, a in mid_order() if a == "P" and t not in rows]
    nv = "FAIL" if wrong_p else "NOT-DECIDED" if p_miss else "PASS"
    nr = lambda a: (f"{sum(1 for t, _, x in mid_order() if x == a and t in rows and rows[t].get('answer_ok'))}/"   # noqa: E731
                    f"{sum(1 for t, _, x in mid_order() if x == a and t in rows)}")
    nl = (f"NEEDLES B {nr('B')}, P3 {nr('P')} right" + (f"; P3 WRONG: {'; '.join(wrong_p)}" if wrong_p else "")
          + (f"; B wrong: {'; '.join(wrong_b)}" if wrong_b else "")
          + (f"; P3 not judged: {', '.join(p_miss)}" if p_miss and not wrong_p else ""))
    info = []
    for s in MID_SIZES:
        b, x = rows.get(f"m{s[:-1]}B1"), rows.get(f"m{s[:-1]}P1")
        f_ = lambda r, k, fmt: fmt.format(r[k]) if r and r.get(k) is not None else "-"   # noqa: E731
        info.append(f"{s}: {f_(b, 'prompt_tokens', '{:,}')} / {f_(x, 'prompt_tokens', '{:,}')} prompt tokens in {f_(b, 'chunks', '{}')} / "
                    f"{f_(x, 'chunks', '{}')} chunk(s), TTFT B {f_(b, 'ttft_s', '{:.2f}')} v P3 {f_(x, 'ttft_s', '{:.2f}')} s, prompt "
                    f"tok/s B {f_(b, 'prompt_tok_s', '{:,.0f}')} v P3 {f_(x, 'prompt_tok_s', '{:,.0f}')}, the first token's logprob B "
                    f"{lpf(b)} v P3 {lpf(x)}")
    line = (f"MID 24K / 32K / 45K (one cold prompt a size on each arm at the configs' own --prefill auto:16384; Karl's insurance): "
            f"{fl}; {nl}; (info, one start a side - not judged) " + " | ".join(info))
    short = (f"MID 24K / 32K / 45K {'FINITE PASS' if fv == 'PASS' else 'FINITE FAIL' if fv == 'FAIL' else 'FINITE NOT DECIDED'}"
             f" (6 starts, the engine's #879 check), NEEDLES B {nr('B')}, P3 {nr('P')}")
    return fv, fl, nv, nl, line, short, {"nonfinite": nonfin, "undecided": undecided, "wrong_p3": wrong_p, "wrong_b": wrong_b,
                                         "n": len(rows)}


def cmd_readers(a):
    """rdr_TAG (review S3): the picture reader processes (the exes given) running now, as the start serves, before its client"""
    want = {os.path.realpath(x) for x in a.exes}
    n = []
    for d in Path("/proc").iterdir():
        if d.name.isdigit():
            try:
                ex = os.readlink(d / "exe")
            except OSError:
                continue
            if ex in want:
                n.append(f"{d.name} ({Path(ex).parent.name}/{Path(ex).name})")
    line = f"{len(n)} picture reader process(es) running as the server served" + (f": {', '.join(n)}" if n else "")
    print(line)
    gate(a, "INFO", line[:300])
    return 0


def readers_line(g):
    """(line, flag): the readers' start on each arm's starts (rdr_TAG) - both arms alike, or a FLAG"""
    gs = tup(g)
    seen = {"B": [], "P": []}
    for k, (s_, d_) in gs.items():
        if k.startswith("rdr_"):
            t_ = k[4:]
            arm = "B" if (t_.startswith("B") or t_[1:].lstrip("0123456789").startswith("B")) else "P"
            seen[arm].append(not d_.startswith("0 "))
    f_ = lambda a: f"{sum(seen[a])} of {len(seen[a])}"   # noqa: E731
    alike = (set(seen["B"]) == set(seen["P"]) and len(set(seen["B"])) <= 1) if seen["B"] and seen["P"] else None
    line = (f"PICTURE READER (both arms served with --vision and their vision blocks; no picture sent): a reader process running "
            f"as the start served in B {f_('B')} starts, P3 {f_('P')} - " + ("alike" if alike else "NOT ALIKE (FLAG)" if alike is False
            else "not both arms checked"))
    return line, ("" if alike is not False else f"the picture reader's start differs between the arms (B {f_('B')}, P3 {f_('P')} starts with a reader)")


# ------------------------------------------------------------------------------------------------ 8 the plain words (new)
def plain_of(v, d, kind):
    """the plain word of one part, from its own numbers (the decision words stay the rule's)"""
    if v == "ON SLOWER":
        return "slower"
    if v != "ON AT LEAST AS FAST":
        return "not decided"
    if kind == "decode":
        if "width" in ((d.get("guards") or {}).get("tripped") or []):
            return "faster (raw tok/s, the width guard tripped)" if (d.get("raw") or {}).get("word") == "BETTER" else "within noise (raw)"
        per = d.get("per_slope") or []
        if per and all(p["word"] == "BETTER" for p in per):
            return "faster (BETTER at every slope)"
        bt = [f"{p['slope']:.2f}" for p in per if p["word"] == "BETTER"]
        return "within noise" + (f" (better at {', '.join(bt)})" if bt else "")
    better = [n for n, c in (("TTFT", d.get("ttft") is not None and d.get("ttft_noise") is not None and d["ttft"] < -d["ttft_noise"]),
                             ("prompt tok/s", d.get("rate") is not None and d.get("rate_noise") is not None and d["rate"] > d["rate_noise"]))
              if c]
    return f"faster ({', '.join(better)})" if better else "within noise"


def plain_line(words):
    """PLAIN: the parts grouped by their plain word, in PART_NAMES order"""
    out = []
    for w in ("faster", "within noise", "slower", "not decided", "in part A", "in part B"):
        ps = [f"{p}" + (f" {x[len(w):].strip()}" if x[len(w):].strip() else "") for p, x in words.items() if x.startswith(w)]
        if ps:
            out.append(f"{w}: {', '.join(ps)}")
    return "PLAIN (beside the rule's words: faster / within noise / slower beyond noise) " + "; ".join(out)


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
    """the step a gate belongs to: fatal_P2 -> P3, env_c16B1 -> c16B1, sl_sP2 -> sP2"""
    return k.split("_", 1)[1] if "_" in k else k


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


PART_NAMES = ["decode"] + [f"cold {s}" for s in SIZES] + [f"warm {s}" for s in SIZES] + ["short"]
PART_OF = {"decode": "decode", "short": "short", **{f"cold {s}": "cold" for s in SIZES}, **{f"warm {s}": "warm" for s in SIZES}}


def run_part(o):
    """the part this run measured (the driver's part.txt: all / A / B; a stored run without it: all)"""
    p = Path(o) / "part.txt"
    x = p.read_text().strip() if p.exists() else "all"
    return x if x in PARTS else "all"


def decide(o):
    """-> (checks, names, lines, result line, json, verdict lines) - 2B's decide with the mid-size part, the plain words and the
    two parts"""
    o = Path(o)
    g = read_gates(o)
    part = run_part(o)
    inp = PARTS[part]
    elsewhere = lambda k: "part B" if k in PARTS["B"] else "part A"   # noqa: E731
    req = required(part)
    s = lambda k: g.get(k, ("MISSING", ""))[0]   # noqa: E731
    reasons, missing, flags = [], [], []
    rp = o / "rules.txt"
    rsha = hashlib.sha256(rp.read_bytes()).hexdigest()[:12] if rp.exists() else "missing"
    if not rp.exists() or rp.read_text() != rules_text():
        flags.append(f"the rule text (or a file it names) differs from the one frozen at the gap's start (rules.txt {rsha})")
    sc = stop_scope(o, g)
    seen_stop = []

    def at_stop(k):
        if not sc:
            return False
        i = sc[2].get(k, -1)
        return ((sc[0] is not None and sc[0] <= i < sc[3])
                or (k.startswith(START_FAIL + START_VOID) and gate_tag(k) in sc[1] and i < sc[3]))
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
        if is_info(k) or k in req or k.startswith("sl_"):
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
    stags = tuple(sc[1]) if sc else ()
    slv, sll = startlines_all(o, g, stags)
    if slv == "FAIL":
        reasons.append(("startlines_P3", sll[:300]))
    elif slv != "PASS":
        missing.append(f"startlines_P3 ({sll[:140]})")
    if "decode" in inp:
        adv, adl = admissions(o, g)
        if adv != "PASS":
            missing.append(f"admits_P3 ({adl[:140]})")
    else:
        adv, adl = "IN " + elsewhere("decode").upper(), "admits_P3: the decode runs in part B"
    dv, dl, dd = decode_line(o, g)
    cold, warm = cold_lines(o, g), warm_lines(o, g)
    shv, shl, shd, shsave, shflag = short_part(o, g)
    nl, nshort, ncnt, nflag = needles(o, g)
    if "mid" in inp:
        fv, fl, nv, nvl, mline, mshort, md = mid_part(o, g)
        if fv == "FAIL":
            reasons.append(("finite_mid", f"finite_mid: {fl}"[:300]))
        elif fv != "PASS":
            missing.append(f"finite_mid ({fl[:140]})")
        if nv == "FAIL":
            reasons.append(("needle_mid", f"needle_mid: {nvl}"[:300]))
        elif nv != "PASS":
            missing.append(f"needle_mid ({nvl[:140]})")
        if md["wrong_b"]:
            flags.append(f"mid: the daily answered a mid-size needle wrong ({'; '.join(md['wrong_b'])[:200]}) - the daily's answer, not P3's")
    else:
        fv = nv = "IN PART A"
        mline = mshort = "MID 24K / 32K / 45K: in part A"
        md = {}
    if "decode" in inp and dd.get("flag"):
        flags.append(f"decode: {dd['flag']}")
    if "warm" in inp:
        for x, (v, _, d_) in warm.items():
            if d_.get("p3_not_reused"):   # (review 11-19, SHOULD 1)
                flags.append(f"warm {x}: follow-up re-read defect: a follow-up must read only the last answer + the new message - P3: "
                             f"{'; '.join(d_['p3_not_reused'])[:260]}")
            if d_.get("b_not_reused"):    # (review 11-19, LOW 1: the start is left out, and named here)
                flags.append(f"warm {x}: the daily re-read a follow-up: a reuse bug on the daily - {'; '.join(d_['b_not_reused'])[:260]}")
            if d_.get("p3_failed"):
                flags.append(f"warm {x}: P3's follow-ups failed ({'; '.join(d_['p3_failed'])[:200]})")
    if shflag and "short" in inp:
        flags.append(f"short: {shflag}")
    if nflag:
        flags.append(f"needles: {nflag}")
    rdl, rdf = readers_line(g)
    if rdf:
        flags.append(f"readers: {rdf}")
    parts = {"decode": dv, **{f"cold {x}": v[0] for x, v in cold.items()}, **{f"warm {x}": v[0] for x, v in warm.items()},
             "short": shv}
    run_p = [p for p in PART_NAMES if PART_OF[p] in inp]
    for p in PART_NAMES:
        if p not in run_p:
            parts[p] = f"IN {elsewhere(PART_OF[p]).upper()}"
    slow = [p for p in run_p if parts[p] == "ON SLOWER"]
    und = [p for p in run_p if parts[p] == "NOT DECIDED"]
    checks = "FAIL" if reasons else "INCOMPLETE" if (missing or stopped) else "PASS"
    names = ([k for k, _ in reasons] if checks == "FAIL" else
             (["stopped"] if stopped else []) + [m.split(" (")[0] for m in missing] if checks == "INCOMPLETE" else [])
    up = lambda v: [x.upper() for x in v]   # noqa: E731
    pfx = "SPEED" if part == "all" else f"SPEED (part {part}: {', '.join(inp)})"
    if checks == "FAIL":
        also = (" - and the gap was STOPPED (see the STOPPED line)" if stopped else "")
        nd_ = [m_.split(" (")[0] for m_ in missing] + und
        stage = (f"{pfx} FAIL ({', '.join(dict.fromkeys(names))})" + (f" - and ON SLOWER AT {', '.join(up(slow))}" if slow else "") + also
                 + (f"; also not decided: {', '.join(dict.fromkeys(nd_))}" if nd_ else ""))
    elif slow:
        nd_ = names + und
        stage = f"{pfx}: ON SLOWER AT {', '.join(up(slow))}" + (f" - and not decided: {', '.join(dict.fromkeys(nd_))}" if nd_ else "")
    elif checks == "INCOMPLETE" or und:
        stage = f"{pfx} NOT DECIDED ({', '.join(dict.fromkeys(names + und))})"
    else:
        stage = f"{pfx}: ON AT LEAST AS FAST IN EVERY PART"
    v_dec = f"DECODE {dv} ({slope_words(dd)})" if "decode" in inp else "DECODE: in part B"
    v_cold = ("COLD " + ", ".join(f"{x.upper()} {cold[x][0]}" for x in SIZES)) if "cold" in inp else "COLD: in part A"
    v_warm = ("WARM " + ", ".join(f"{x.upper()} {warm[x][0]}" for x in SIZES)) if "warm" in inp else "WARM: in part A"
    v_short = f"SHORT {shv}" if "short" in inp else "SHORT: in part B"
    words = {}
    for p in PART_NAMES:
        if p not in run_p:
            words[p] = f"in {elsewhere(PART_OF[p])}"
        elif p == "decode":
            words[p] = plain_of(dv, dd, "decode")
        elif p.startswith("cold"):
            words[p] = plain_of(cold[p[5:]][0], cold[p[5:]][2], "cold")
        elif p.startswith("warm"):
            words[p] = plain_of(warm[p[5:]][0], warm[p[5:]][2], "warm")
        else:
            words[p] = plain_of(shv, shd, "short")
    v_plain = plain_line(words) + (f"; MID FINITE {fv}, MID NEEDLES {nv}" if "mid" in inp else "; MID: in part A")
    head = [f"OCQ SPEED GATE, OWN_CPU_QUANT=ON V P3 (work/r26/gate-ocqs/gap-gateocqs.sh; rules gateocqs_rules.py, frozen "
            f"{rsha}; this run: {'the whole gate' if part == 'all' else 'part ' + part + ' - ' + ', '.join(inp)}): B = the daily as "
            "served (P3, engine-r26p0217s2) vs P3 = the port's served config as served (r26-port0217-p3.json on engine-r26p0217s2-ocq "
            "02bb6c6da19f: STRATA_GR_FORK=1, STRATA_POOL_DEP=1, STRATA_PREFILL_V2=1); a measurement - nothing switches",
            f"VERDICT: {stage}", v_plain,
            "ARMS: both exactly as served (r26-port0217-p3.json, r26-port0217-p3.json: --vision and the vision blocks kept) + INSTR "
            "(STRATA_DEBUG / DECODE_TIMING / SPEC_DEPTH = 1: the decode metric's stats lines) - INSTR the one deviation", rdl]
    if "decode" in inp:
        head += [dl[0]] + dl[1:]
    head += [v[1] for v in cold.values()] if "cold" in inp else []
    head += [v[1] for v in warm.values()] if "warm" in inp else []
    head += [shl, f"  {shsave}"] if "short" in inp else []
    head += [mline, nl,
             f"START LINES AND THE ENVIRONMENT ON EVERY COUNTED P3 START: {slv} - {sll[:400]}",
             f"FETCH ADMISSIONS (each counted P3 decode start must admit): {adv} - {adl}"]
    head += [f"STOPPED: {x}; the daily was brought back (see result.txt)" for x in stopped]
    body = ([f"  (info) {work_line(o, g)}"[:1600]] if "decode" in inp else []) + [
        f"P3 SPEED CHECKS (the build / config / pin checks, the start gates, the start lines, lossless, lost answers, the "
        f"continuations, the finite check and the mid-size needles): {checks}"]
    body += [f"  - {r}" for _, r in reasons] + [f"  - not run / not decided / left out: {m_}" for m_ in missing]
    for k in INFO_KEYS:
        if k in g:
            body.append(f"  (info) {k}: {g[k][0]} {g[k][1]}"[:700])
    for k in sorted(g):
        if k.startswith(("pcie_", "skip_", "info_swap_")):
            body.append(f"  (info) {k}: {g[k][1][:160]}")
    body += [f"FLAG {f}" for f in flags]
    body.append("NOT COVERED here: exactness - done before this gate (results/r26/GATE-OCQ-RESULT-1130.md: OCQ EXACT, bit-exact "
                "against the current pool); pictures.")
    if part != "all":
        nxt = f"the other part ({'B' if part == 'A' else 'A'}) completes the comparison; then adopting the ON engine is Karl's call"
    elif dv == "ON SLOWER":
        nxt = "the decode is slower on exactly the config that would be served - Karl decides"
    elif stage.startswith("SPEED: ON AT LEAST AS FAST"):
        nxt = "every part at least as fast on exactly the config that would be served; with the exactness gate (OCQ EXACT), adopting the ON engine is Karl's call"
    else:
        nxt = "Karl decides (see the lines above)"
    body.append(f"NEXT: {nxt}. Nothing switches (8080 stays the daily); every line here is a measurement reported to Karl.")
    rl = f"{stage} | {v_dec} | {v_cold} | {v_warm} | {v_short} | {mshort} | {nshort}"
    res = {"rules_sha": rsha, "part": part, "speed": stage, "checks": checks, "names": names, "reasons": [r for _, r in reasons],
           "missing": missing, "stopped": stopped, "seen_at_the_stop": seen_stop, "parts": parts, "slower_at": slow,
           "not_decided": und, "plain": words, "decode": {"verdict": dv, **{k: v for k, v in dd.items() if k != "starts"}},
           "cold": {x: {"verdict": v[0], **v[2]} for x, v in cold.items()}, "warm": {x: {"verdict": v[0], **v[2]} for x, v in warm.items()},
           "short": {"verdict": shv, **shd, "save": shsave}, "mid": {"finite": fv, "needles": nv, **md}, "needles": ncnt,
           "startlines": {"verdict": slv, "why": sll}, "admissions": {"verdict": adv, "why": adl}, "flags": flags, "result_line": rl}
    verdict = [stage, v_dec, v_cold, v_warm, v_short, mshort, v_plain, nshort, NEXT_LINE]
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
def fake_start(o, tag, tpw, f=1.0, wd=0.0, runs=6, slope_true=3.03, delta=0.0):
    """stage 1's synthetic decode start in the real stats-line form (OUTDIR/req/TAG/engine.out)"""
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


def client_start(o, sub, tag, size=None, short=False, mid=False, **fs):
    """a start's records made by THE REAL CLIENT (prompt_client.run) against its fake server: OUTDIR/SUB/TAG"""
    C = pc()
    d = Path(o, sub, tag)
    d.mkdir(parents=True, exist_ok=True)
    el = d.parent / f"{tag}.elog"
    el.write_text("")
    with contextlib.redirect_stdout(io.StringIO()):
        rc = C.run("http://127.0.0.1:1", str(d), size, "m", str(el), 0, post=C.FakeServer(str(el), **fs), wait_s=1, settle_s=0,
                   short=short, mid=mid)
    return rc


def selftest(scratch):
    root = Path(scratch)
    shutil.rmtree(root, ignore_errors=True)
    root.mkdir(parents=True)
    R = r24()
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
    # 1. STAGE 1'S REAL STORED GATE through this file's copies of its rules: the same numbers and verdicts
    g1 = read_gates(S1_OUT)
    dv, dl, dd = decode_line(S1_OUT, g1)
    ps = {round(p["slope"], 2): p for p in dd.get("per_slope", [])}
    check("stage 1's stored decode (results/r25/gate-0216s1) -> ON AT LEAST AS FAST; slopes 2.30 / 3.03 / 4.20: 165.29 -> 165.75 / "
          "166.09 / 166.63, WITHIN NOISE / WITHIN NOISE / BETTER; raw 165.28 -> 167.46 (stage 1's numbers)",
          dv == "ON AT LEAST AS FAST" and f"{ps[2.3]['base']:.2f}" == "165.29" and f"{ps[2.3]['arm']:.2f}" == "165.75"
          and f"{ps[3.03]['arm']:.2f}" == "166.09" and f"{ps[4.2]['arm']:.2f}" == "166.63"
          and [ps[x]["word"] for x in (2.3, 3.03, 4.2)] == ["WITHIN NOISE", "WITHIN NOISE", "BETTER"]
          and "raw tok/s 165.28 -> 167.46" in dl[2], dl[:3])
    cl = cold_lines(S1_OUT, g1)
    check("stage 1's stored cold prompts -> ON SLOWER at 16k / 128k / 200k: 4,485 -> 4,369 (-2.59 %, noise 1.00 %), 4,598 -> 4,497 "
          "(-2.21 %), 4,382 -> 4,289 (-2.12 %); TTFT 3.61 -> 3.71 s (stage 1's lines)",
          all(cl[x][0] == "ON SLOWER" for x in SIZES) and "B 4,485 -> P3 4,369 (-2.59 %, noise 1.00 %)" in cl["16k"][1]
          and "B 4,598 -> P3 4,497 (-2.21 %" in cl["128k"][1] and "B 4,382 -> P3 4,289 (-2.12 %" in cl["200k"][1]
          and "TTFT B 3.61 -> P3 3.71 s" in cl["16k"][1], [v[1][:200] for v in cl.values()])
    wl = warm_lines(S1_OUT, g1)
    check("stage 1's stored starts have no follow-ups -> WARM NOT DECIDED at each size (no follow-up records), never a P3 failure",
          all(v[0] == "NOT DECIDED" and "no follow-up records" in v[1] and not v[2].get("p3_failed") for v in wl.values()), wl["16k"][1])
    adv, adl = admissions(S1_OUT, g1)
    check("stage 1's stored admissions -> PASS (P3 / B 0.99)", adv == "PASS" and "(P3 / B 0.99, INFO)" in adl, adl[:200])
    # 2. r24: this comparison at slope 3.03 = r24_rules.compare_adjusted on GBAL's stored starts (stage 1's check)
    gb = WS / "results/r24/gaps/GBAL"
    tb, tx = ["FB1", "FB2", "FB3", "FB4"], ["FL1", "FL2", "FL3", "FL4"]
    gg = {f"env_{t}": "PASS" for t in tb + tx}
    ref = R.compare_adjusted(str(gb), gg, {"metric": "adj_tok_s", "base_tags": tb, "arm_tags": tx}, 4)
    B, _ = dec_rows(gb, tup(gg), tb)
    X, _ = dec_rows(gb, tup(gg), tx)
    mine = adj_at(B, X, 3.03)
    check(f"GBAL FB vs FL (stored): adjusted {mine['base']:.3f} -> {mine['arm']:.3f} = r24's compare_adjusted",
          abs(mine["base"] - ref["adjusted"]["base"]) < 1e-9 and abs(mine["arm"] - ref["adjusted"]["arm"]) < 1e-9
          and abs(mine["noise"] - ref["adjusted"]["noise"]) < 1e-12 and mine["verdict"] == ref["adjusted"]["verdict"], (mine, ref.get("adjusted")))
    # 3. the decode line on synthetic starts (stage 1's cases, the 2B words)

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
    check("decode: P3 = B -> ON AT LEAST AS FAST, WITHIN NOISE at 2.3 / 3.03 / 4.2", dv == "ON AT LEAST AS FAST"
          and [p["word"] for p in dd["per_slope"]] == ["WITHIN NOISE"] * 3 and slope_words(dd) == "2.30 within noise, 3.03 within noise, 4.20 within noise", dl)
    o, g = dec_dir("d-slow", eq, [dict(x, f=1.02) for x in eq])
    dv, dl, dd = decode_line(o, g)
    check("decode: P3 2 % slower per window -> ON SLOWER, the word SLOWER at every slope", dv == "ON SLOWER"
          and all(p["word"] == "SLOWER" for p in dd["per_slope"]) and "slope 4.20: " in dl[1] and ") SLOWER" in dl[1], dl)
    o, g = dec_dir("d-fast", eq, [dict(x, f=0.98) for x in eq])
    dv, dl, dd = decode_line(o, g)
    check("decode: P3 2 % faster -> ON AT LEAST AS FAST (BETTER at every slope)", dv == "ON AT LEAST AS FAST"
          and all(p["word"] == "BETTER" for p in dd["per_slope"]), dl)
    bb = [dict(tpw=3.50)] * 4
    o, g = dec_dir("d-slope", bb, [dict(tpw=3.55, delta=0.07)] * 4)
    dv, dl, dd = decode_line(o, g)
    check("decode: SLOWER at 2.3, within noise at 3.03 / 4.2 -> NOT DECIDED (the verdict depends on the slope)",
          dv == "NOT DECIDED" and "depends on the slope" in dl[0] and dd["per_slope"][0]["word"] == "SLOWER", dl)
    o, g = dec_dir("d-acc", eq, [dict(tpw=x * 1.06) for x in (3.50, 3.52, 3.48, 3.51)])
    dv, dl, dd = decode_line(o, g)
    check("decode: P3's acceptance +6 % -> NOT DECIDED (the acceptance guard)", dv == "NOT DECIDED" and "acceptance guard tripped" in dl[0], dl)
    o, g = dec_dir("d-width", eq, [dict(x, wd=0.05, f=1.03) for x in eq])
    dv, dl, dd = decode_line(o, g)
    check("decode: the width mix beyond its guard -> JUDGED ON RAW tok/s (3 % slower: ON SLOWER)", "JUDGED ON RAW" in dl[0] and dv == "ON SLOWER", dl)
    o, g = dec_dir("d-left", eq, eq, left=("P6",))
    dv, dl, dd = decode_line(o, g)
    check("decode: one P3 start left out (swap_P6) -> NOT DECIDED (3 of 4), named", dv == "NOT DECIDED" and "P6 (swap_P6 FAIL)" in dl[0], dl)
    # 4. the prompt parts on records made by THE REAL CLIENT (prompt_client.run against its fake server)

    def pdir(name, cold_fs=None, short_fs=None, sizes=SIZES, extra_gates=None):
        o = root / name
        g = {}
        for t, s_, arm in cold_order():
            if s_ not in sizes:
                continue
            fs = dict((cold_fs or (lambda s__, a_, k_: {}))(s_, arm, int(t[-1])))
            client_start(o, "cold", t, size=s_, **fs)
            g[f"env_{t}"] = ("PASS", "")
        for t, arm in short_order():
            fs = dict((short_fs or (lambda a_, k_: {}))(arm, int(t[-1])))
            client_start(o, "short", t, short=True, **fs)
            g[f"env_{t}"] = ("PASS", "")
        g.update(extra_gates or {})
        return o, g
    jit = lambda k: 1.0 + 0.002 * (k - 2)   # noqa: E731   (the pass-to-pass jitter of stage 1's mock)
    o, g = pdir("p-same", cold_fs=lambda s_, a, k: {"rate": 4400 * jit(k), "warm_ms": round(40 * jit(k))},
                short_fs=lambda a, k: {"short_rate": 2500 * jit(k), "park_ms": 5})
    cl, wl = cold_lines(o, g), warm_lines(o, g)
    sv_, sl_, sd_, ss_, sf_ = short_part(o, g)
    check("prompts (the real client's records): P3 = B -> COLD, WARM (16k / 128k / 200k) and SHORT all ON AT LEAST AS FAST",
          all(v[0] == "ON AT LEAST AS FAST" for v in list(cl.values()) + list(wl.values())) and sv_ == "ON AT LEAST AS FAST",
          [v[1][:160] for v in list(cl.values()) + list(wl.values())] + [sl_[:300]])
    check("warm line: 3 v 3 starts x 3 follow-ups, the new tokens and the context named, the uncounted first follow-up INFO",
          "3 v 3 starts x 3 follow-ups" in wl["16k"][1] and "new tokens on a" in wl["16k"][1] and "the first follow-up (uncounted" in wl["16k"][1], wl["16k"][1])
    check("short line: 3 v 3 starts x 8 prompts, per-size TTFTs, the warm-up round INFO; the save line (5 ms) INFO, below 20 ms, no flag",
          "3 v 3 starts x 8 prompts" in sl_ and "per size, mean TTFT B v P3: 300:" in sl_ and "the warm-up round (uncounted" in sl_
          and "median B 5 ms v P3 5 ms" in ss_ and "INFO only" in ss_ and not sf_, (sl_, ss_))
    o, g = pdir("p-wslow", sizes=("200k",), cold_fs=lambda s_, a, k: {"warm_ms": round(40 * jit(k) * (1.15 if a == "P" else 1))})
    wl = warm_lines(o, g)
    check("warm: P3's follow-ups 15 % slower to read at 200k -> WARM 200k ON SLOWER (TTFT, new-token prompt tok/s beyond noise)",
          wl["200k"][0] == "ON SLOWER" and "(TTFT, new-token prompt tok/s beyond noise)" in wl["200k"][1], wl["200k"][1])
    o, g = pdir("p-wnore", sizes=("16k",), cold_fs=lambda s_, a, k: {"noreuse": a == "P"})
    wl = warm_lines(o, g)
    check("warm: P3's follow-ups read the whole conversation again -> WARM 16k ON SLOWER (the cached conversation NOT REUSED), named",
          wl["16k"][0] == "ON SLOWER" and "NOT REUSED" in wl["16k"][1] and "c16P1 (f0 read " in wl["16k"][1]
          and "> its bound" in wl["16k"][1] and len(wl["16k"][2]["p3_not_reused"]) == 3, wl["16k"][1])
    o, g = pdir("p-wnoreb", sizes=("16k",), cold_fs=lambda s_, a, k: {"noreuse": a == "B" and k != 3})
    wl = warm_lines(o, g)
    check("warm: two of B's starts not reused -> they are left out (named) and listed for the FLAG (b_not_reused), 1 B start "
          "left -> WARM 16k NOT DECIDED", wl["16k"][0] == "NOT DECIDED" and "c16B1 (the cached conversation not reused" in wl["16k"][1]
          and len(wl["16k"][2]["b_not_reused"]) == 2, wl["16k"][1])
    # (review 11-19) the read-count rule: a partial re-read, f0 alone, and a read within its own bound but above B's + 64
    o, g = pdir("p-wpart", sizes=("128k",), cold_fs=lambda s_, a, k: {"reread": (200, None)} if a == "P" else {})
    wl = warm_lines(o, g)
    check("warm (SHOULD 3): P3's follow-ups re-read 200 tokens of a 128k context (0.16 %: the old 98 % rule let it through) -> "
          "WARM 128k ON SLOWER, each over its bound", wl["128k"][0] == "ON SLOWER" and "> its bound" in wl["128k"][1]
          and len(wl["128k"][2]["p3_not_reused"]) == 3, wl["128k"][1])
    o, g = pdir("p-wf0", sizes=("200k",), cold_fs=lambda s_, a, k: {"reread": (10 ** 9, {0})} if (a == "P" and k == 1) else {})
    wl = warm_lines(o, g)
    check("warm (SHOULD 2): only P3's uncounted f0 re-reads its conversation (c200P1) -> WARM 200k ON SLOWER naming f0 alone",
          wl["200k"][0] == "ON SLOWER" and "c200P1 (f0 read " in wl["200k"][1] and "f1 read" not in wl["200k"][1]
          and wl["200k"][2]["p3_not_reused"] == [x for x in wl["200k"][2]["p3_not_reused"] if x.startswith("c200P1")], wl["200k"][1])
    o, g = pdir("p-wbref", sizes=("16k",))
    rp = o / "cold" / "c16P2" / "rec.jsonl"
    rr = [json.loads(x) for x in rp.read_text().splitlines()]
    for r in rr:
        if r.get("name") == "warm-16k-f2":   # (its prompt and its read 70 tokens larger: inside its own bound, above B's + 64)
            r["eng"]["prompt"] += 70
            r["eng"]["read"] += 70
    rp.write_text("".join(json.dumps(r) + "\n" for r in rr))
    wl = warm_lines(o, g)
    check("warm (SHOULD 3): a P3 follow-up inside its own bound but reading more than B's read + 64 -> WARM 16k ON SLOWER naming it",
          wl["16k"][0] == "ON SLOWER" and "c16P2 (f2 read " in wl["16k"][1] and "> B's " in wl["16k"][1] and "> its bound" not in wl["16k"][1],
          wl["16k"][1])
    o, g = pdir("p-wfail", sizes=("128k",), cold_fs=lambda s_, a, k: {"fail_at": 3} if (a == "P" and k == 2) else {})
    wl = warm_lines(o, g)
    check("warm: a P3 follow-up fails (c128P2) -> WARM 128k NOT DECIDED naming it (P3's follow-ups failed); the cold row unaffected",
          wl["128k"][0] == "NOT DECIDED" and "P3's follow-ups failed: c128P2" in wl["128k"][1]
          and cold_lines(o, g)["128k"][0] == "ON AT LEAST AS FAST", (wl["128k"][1], cold_lines(o, g)["128k"][1][:200]))
    o, g = pdir("p-sslow", sizes=(), short_fs=lambda a, k: {"short_rate": 2500 * jit(k) * (0.9 if a == "P" else 1)})
    sv_, sl_, *_ = short_part(o, g)
    check("short: P3's short prompts 10 % slower -> SHORT ON SLOWER (TTFT, prompt tok/s beyond noise)", sv_ == "ON SLOWER"
          and "(TTFT, prompt tok/s beyond noise)" in sl_, sl_)
    o, g = pdir("p-spark", sizes=(), short_fs=lambda a, k: {"short_rate": 2500 * jit(k), "park_ms": 60 if a == "P" else 2})
    sv_, sl_, sd_, ss_, sf_ = short_part(o, g)
    check("short: P3 pays a 60-ms save before each prompt (B 2 ms), its prompts otherwise equal -> the 11-07 amendment takes it out: "
          "SHORT ON AT LEAST AS FAST; the save line names it and FLAGs it (>= 20 ms)", sv_ == "ON AT LEAST AS FAST"
          and "median B 2 ms v P3 60 ms" in ss_ and "FLAG" in ss_ and sf_, (sl_[:300], ss_, sf_))
    o, g = pdir("p-sfail", sizes=(), short_fs=lambda a, k: {"fail_at": 7} if (a == "B" and k == 2) else {})
    g["rc_sB2"] = ("FAIL", "synthetic: the client ended rc 1")
    sv_, sl_, *_ = short_part(o, g)
    check("short: a B start whose prompt failed (rc_sB2) -> left out, 2 v 3 still decided, named", sv_ == "ON AT LEAST AS FAST"
          and "sB2 (rc_sB2 FAIL)" in sl_ and "2 v 3 starts" in sl_, sl_)
    o, g = pdir("p-cslow", sizes=("128k",), cold_fs=lambda s_, a, k: {"rate": 4400 * jit(k) * (0.95 if a == "P" else 1)})
    check("cold: P3 5 % slower at 128k (the real client's cold records) -> COLD 128k ON SLOWER", cold_lines(o, g)["128k"][0] == "ON SLOWER")
    o, g = pdir("p-wrong", sizes=("16k",), cold_fs=lambda s_, a, k: {"wrong": a == "P" and k == 1})
    nl, nsh, ncnt, nfl = needles(o, g)
    check("needles: P3's c16P1 answers wrong (the cold code and the follow-ups) -> named in the NEEDLES line, P3 3/3 cold -> 2/3, a FLAG",
          "cold B 3/3 v P3 2/3" in nl and "c16P1 cold-16k" in nl and nfl.startswith("P3 answered") and "NEEDLES cold B 3/3, P3 2/3" in nsh, (nl, nfl))
    # 4b. (11-23) the mid-size part (7) on records made by THE REAL CLIENT (prompt_client.run --mid against its fake server)
    def mdir(name, fs=None, extra_gates=None):
        o = root / name
        g = {}
        for t, s_, arm in mid_order():
            client_start(o, "mid", t, size=s_, mid=True, **dict((fs or (lambda a_, s__: {}))(arm, s_)))
            g[f"env_{t}"] = ("PASS", "")
            g[f"nf_{t}"] = ("PASS", "no #879 / non-finite line")
        g.update(extra_gates or {})
        return o, g
    o, g = mdir("m-ok")
    fv, fl, nv, nvl, ml, ms, md = mid_part(o, g)
    check("mid: six finite answers, the needles right -> FINITE PASS, NEEDLES PASS (B 3/3, P3 3/3); the MID line names the chunks "
          "of 16384 (2 / 2 / 3)", fv == "PASS" and nv == "PASS" and "NEEDLES B 3/3, P3 3/3" in nvl and ml.count("in 2 / 2 chunk(s)") == 2
          and "in 3 / 3 chunk(s)" in ml and ms == "MID 24K / 32K / 45K FINITE PASS (6 starts, the engine's #879 check), NEEDLES B 3/3, P3 3/3", (ml, ms))
    o, g = mdir("m-nanp", lambda a, s_: {"lp": "nan"} if (a == "P" and s_ == "32k") else {})
    fv, fl, *_ = mid_part(o, g)
    check("mid: a NaN first-token logprob on P3 at 32k -> FINITE FAIL naming m32P1", fv == "FAIL" and "m32P1 (P3 32k" in fl, fl)
    o, g = mdir("m-nanb", lambda a, s_: {"lp": "inf"} if (a == "B" and s_ == "45k") else {})
    fv, fl, *_ = mid_part(o, g)
    check("mid: -inf on the DAILY at 45k -> FINITE FAIL too (any non-finite logit), naming m45B1", fv == "FAIL" and "m45B1 (B 45k" in fl, fl)
    o, g = mdir("m-879", lambda a, s_: {"lp": "e879"} if (a == "P" and s_ == "24k") else {})
    fv, fl, *_ = mid_part(o, g)
    check("mid: the engine's #879 error on P3 at 24k (no tokens) -> FINITE FAIL naming it", fv == "FAIL" and "m24P1" in fl
          and "#879" in fl, fl)
    o, g = mdir("m-nf", extra_gates={"nf_m45P1": ("FAIL", "1 #879 / non-finite line(s): strata serve: non-finite logits (#879) ...")})
    fv, fl, *_ = mid_part(o, g)
    check("mid: an nf_ gate FAIL (a #879 line in a log) beside finite logprobs -> FINITE FAIL", fv == "FAIL" and "m45P1" in fl
          and "#879 line" in fl, fl)
    o, g = mdir("m-none", lambda a, s_: {"lp": "none"} if (a == "P" and s_ == "24k") else {})
    fv, fl, nv, *_ = mid_part(o, g)
    check("mid: no logprobs on P3 at 24k -> FINITE NOT DECIDED (nothing to judge) and that P3 needle not judged", fv == "NOT-DECIDED"
          and nv == "NOT-DECIDED" and "m24P1" in fl, fl)
    o, g = mdir("m-drop", lambda a, s_: {"lp": "drop"} if (a == "P" and s_ == "32k") else {})
    fv, fl, nv, *_ = mid_part(o, g)
    check("mid (review S1 c): P3's first LP entry at 32k dropped, the real servers' way with a NaN line -> FINITE NOT DECIDED naming "
          "m32P1 (the entries do not spell the reply), never PASS", fv == "NOT-DECIDED" and "m32P1" in fl and "do not spell" in fl, fl)
    o, g = mdir("m-wrong", lambda a, s_: {"wrong": True} if (a == "P" and s_ == "45k") else {})
    fv, fl, nv, nvl, *_ = mid_part(o, g)
    check("mid: P3's 45k needle wrong -> NEEDLES FAIL naming m45P1, FINITE still PASS", nv == "FAIL" and "P3 WRONG: m45P1" in nvl
          and fv == "PASS", nvl)
    o, g = mdir("m-wrongb", lambda a, s_: {"wrong": True} if (a == "B" and s_ == "24k") else {})
    fv, fl, nv, nvl, ml, ms, md = mid_part(o, g)
    check("mid: the daily's 24k needle wrong -> NEEDLES PASS (P3 3/3), the B miss named (decide FLAGs it)", nv == "PASS"
          and md["wrong_b"] and "B wrong: m24B1" in nvl, nvl)
    o, g = mdir("m-left", extra_gates={"swap_m32B1": ("FAIL", "x")})
    fv, fl, *_ = mid_part(o, g)
    check("mid: a B start left out (swap_m32B1) -> FINITE NOT DECIDED naming it", fv == "NOT-DECIDED" and "m32B1 (swap_m32B1 FAIL)" in fl, fl)
    o, g = mdir("m-nonf", extra_gates={"nf_m24B1": None})
    g.pop("nf_m24B1")
    fv, fl, *_ = mid_part(o, g)
    check("mid: a start without its #879 line check -> FINITE NOT DECIDED", fv == "NOT-DECIDED" and "m24B1 (no #879 line check)" in fl, fl)
    # 4b2. (review S3) the picture reader's start, both arms alike
    one = "1 picture reader process(es) running as the server served: 11 (engine-r25p0216vision/strata-vision)"
    zero = "0 picture reader process(es) running as the server served"
    rl_, rf_ = readers_line({"rdr_B1": ("INFO", one), "rdr_P2": ("INFO", one), "rdr_c16B1": ("INFO", one), "rdr_m24P1": ("INFO", one)})
    rl2, rf2 = readers_line({"rdr_B1": ("INFO", zero), "rdr_sP2": ("INFO", zero), "rdr_c200B3": ("INFO", zero)})
    rl3, rf3 = readers_line({"rdr_B1": ("INFO", one), "rdr_P2": ("INFO", zero)})
    check("readers: a reader on every start of both arms -> alike; on none -> alike; B with, P3 without -> NOT ALIKE and a FLAG",
          rl_.endswith("B 2 of 2 starts, P3 2 of 2 - alike") and not rf_ and rl2.endswith("B 0 of 2 starts, P3 0 of 1 - alike")
          and not rf2 and "NOT ALIKE" in rl3 and rf3.startswith("the picture reader's start differs"), (rl_, rl2, rl3))
    # 4c. the plain words (8)
    check("plain words: ON SLOWER -> slower; NOT DECIDED -> not decided; a cold part with TTFT and prompt tok/s better beyond "
          "noise -> faster naming both; equal -> within noise",
          plain_of("ON SLOWER", {}, "cold") == "slower" and plain_of("NOT DECIDED", {}, "cold") == "not decided"
          and plain_of("ON AT LEAST AS FAST", {"ttft": -0.05, "ttft_noise": 0.01, "rate": 0.05, "rate_noise": 0.01}, "cold") == "faster (TTFT, prompt tok/s)"
          and plain_of("ON AT LEAST AS FAST", {"ttft": -0.005, "ttft_noise": 0.01, "rate": 0.005, "rate_noise": 0.01}, "cold") == "within noise")
    per = lambda *w: {"per_slope": [{"slope": s_, "word": x} for s_, x in zip(SLOPES, w)], "guards": {"tripped": []}}   # noqa: E731
    check("plain words (decode): BETTER at every slope -> faster; BETTER at 4.20 only -> within noise (better at 4.20); the width "
          "guard tripped -> the raw word", plain_of("ON AT LEAST AS FAST", per("BETTER", "BETTER", "BETTER"), "decode") == "faster (BETTER at every slope)"
          and plain_of("ON AT LEAST AS FAST", per("WITHIN NOISE", "WITHIN NOISE", "BETTER"), "decode") == "within noise (better at 4.20)"
          and plain_of("ON AT LEAST AS FAST", {"guards": {"tripped": ["width"]}, "raw": {"word": "BETTER"}}, "decode").startswith("faster (raw"))
    # 5. the start lines (2A's) on one start, then over every counted P3 start
    five = ("strata verify: the doorbell writes the CPU pool's Q8_K rows (STRATA_ROUTER_Q8K)\nstrata mtp: EXACT speculative "
            "sampling on (STRATA_SPEC_EXACT)\nstrata: cumulative draft length ON (STRATA_DRAFT_CUM)\nstrata: the cost gate prices "
            "draft steps 1-7\nstrata: prompt experts: v2 kernels for IQ3_XXS gate/up (17 of 48 layers), IQ4_NL down (39 of 48 "
            "layers) (STRATA_PREFILL_V2=1, adapted from Basalt)\n")
    xc = mk().recipe("P3", str(root / "logs"))
    dump = root / "dump.json"
    dump.write_text(json.dumps({"procs": [{"pid": 1, "engine": dict(xc["env"]), "server": dict(xc["env"])}]}))
    ok_, line_ = startlines_state([five], str(dump))
    check("startlines: the five lines (the v2 kernels' among them) + the fork ON in P3's dump -> PASS", ok_ and "5/5 wanted" in line_
          and "the fork ON" in line_, line_)
    ok_, line_ = startlines_state([five.replace("prompt experts: v2 kernels", "prompt experts: native kernels")], str(dump))
    check("startlines: no v2 kernels' line -> FAIL naming it", not ok_ and "missing: prompt experts: v2 kernels" in line_, line_)
    fk = root / "dump-fork.json"
    fk.write_text(json.dumps({"procs": [{"pid": 1, "engine": dict(xc["env"], STRATA_GR_FORK="0"), "server": dict(xc["env"])}]}))
    ok_, line_ = startlines_state([five], str(fk))
    check("startlines: the fork OFF in the engine's environment -> FAIL", not ok_ and "STRATA_GR_FORK=0 (want 1" in line_, line_)
    sd = root / "sl"
    (sd / "englog").mkdir(parents=True)
    gs = {}
    for t in p3_tags():
        (sd / "englog" / f"{t}.englog").write_text(five)
        gs[f"env_{t}"] = ("PASS", "")
        gs[f"sl_{t}"] = ("PASS", "5/5")
    v_, l_ = startlines_all(sd, gs)
    check("startlines_all: 19 of 19 counted P3 starts (4 decode, 9 cold, 3 short, 3 mid-size) PASS -> PASS", v_ == "PASS" and "19 of 19" in l_, l_)
    v_, l_ = startlines_all(sd, dict(gs, sl_sP2=("FAIL", "4/5 wanted lines (missing: prompt experts: v2 kernels)")))
    check("startlines_all: one short start without the v2 line -> FAIL naming sP2", v_ == "FAIL" and "(sP2)" in l_ and "v2 kernels" in l_, l_)
    g2 = dict(gs)
    g2.pop("sl_c128P3")
    v_, l_ = startlines_all(sd, g2)
    g3 = dict(gs, swap_c128P3=("FAIL", "x"))
    g3.pop("sl_c128P3")
    v3, l3 = startlines_all(sd, g3)
    check("startlines_all: a counted P3 start never checked -> NOT-DECIDED naming it; a left-out start needs no check -> PASS (18 of 18)",
          v_ == "NOT-DECIDED" and "c128P3" in l_ and v3 == "PASS" and "18 of 18" in l3, (l_, l3))
    # 6. the pins (PINS3 at P3's values) and the configs
    npin, nkey = len(pins3()) + len(ARG_PINS), len(KEYS)
    quiet(cmd_pins, argparse.Namespace(config=str(P3), gate="p", gates=str(gf)))
    check(f"pins: the real r26-port0217-p3.json -> PASS (all {npin} pins - PINS3 with the fork ON and STRATA_POOL_DEP=1 - and all "
          f"{nkey} keys)", npin == 35 and nkey == 4 and last().startswith(f"p PASS r26-port0217-p3.json: all {npin} pins and all {nkey} keys"), last())
    quiet(cmd_pins, argparse.Namespace(config=str(S2), gate="p", gates=str(gf)))
    check("pins (the negative control): P2 itself (the fork off, POOL_DEP 0) -> FAIL '2 of 35 pins', both named",
          last().startswith(f"p FAIL r26-port0217-s2.json: 2 of {npin} pins and 0 of {nkey} keys")
          and "STRATA_GR_FORK=0 (want 1: the fork ON, Karl 11-21)" in last() and "STRATA_POOL_DEP=0 (want 1: Karl's 11-21 adoption)" in last(), last())
    cfgd = root / "configs"

    def mkns(**kw):
        return argparse.Namespace(**dict(dict(outdir=str(cfgd), log_dir=str(root / "logs"), src_s2a=None, src_s2=None, src_p3=None,
                                              reader=None, no_sha=True, gate="c", gates=str(gf)), **kw))
    quiet(mk().cmd_make, mkns())
    check("make_configs: make + check on the real 2A P2 / P2 / P3 / P3 files -> PASS (B, P3)", last().startswith("c PASS CONFIG CHECK OK")
          and all((cfgd / f"{x}.json").exists() for x in ("B", "P3")), last())
    quiet(cmd_pins, argparse.Namespace(config=str(cfgd / "P3.json"), gate="p", gates=str(gf)))
    check("pins on the gate's P3.json (made from the real P3) -> PASS", last().startswith("p PASS P3.json"), last())
    p3c_, bc = json.loads((cfgd / "P3.json").read_text()), json.loads((cfgd / "B.json").read_text())
    av = lambda c, k: c["args"][c["args"].index(k) + 1]   # noqa: E731
    check("P3: engine-r26p0217s2-ocq, v2 1, the fork 1, POOL_DEP 1, fetch 2, INSTR, 262144, --prefill auto:16384; B: engine-r26p0217s2, "
          "the fork 1 (the daily's), v2 1, INSTR, auto:16384", p3c_["exe"].endswith("engine-r26p0217s2-ocq/strata")
          and p3c_["env"]["STRATA_PREFILL_V2"] == "1" and p3c_["env"]["STRATA_GR_FORK"] == "1" and p3c_["env"]["STRATA_POOL_DEP"] == "1"
          and p3c_["env"]["STRATA_ADAPT_FETCH"] == "2" and p3c_["env"]["STRATA_DECODE_TIMING"] == "1" and av(p3c_, "--max-context") == "262144"
          and av(p3c_, "--prefill") == "auto:16384" and av(bc, "--prefill") == "auto:16384" and bc["exe"].endswith("engine-r26p0217s2/strata")
          and bc["env"]["STRATA_GR_FORK"] == "1" and bc["env"]["STRATA_PREFILL_V2"] == "1", (p3c_["exe"], bc["exe"]))
    keep = (cfgd / "P3.json").read_text()
    c = json.loads(keep)
    c["env"]["STRATA_POOL_DEP"] = "0"
    (cfgd / "P3.json").write_text(json.dumps(c))
    quiet(mk().cmd_check, argparse.Namespace(outdir=str(cfgd), no_sha=True, gate="c", gates=str(gf)))
    check("make_configs: a tampered P3.json (STRATA_POOL_DEP 0) -> CONFIG CHECK FAILED", last().startswith("c FAIL"), last())
    (cfgd / "P3.json").write_text(keep)
    p3bad = root / "p3-pooldep0.json"
    c = json.loads(P3.read_text())
    c["env"]["STRATA_POOL_DEP"] = "0"
    p3bad.write_text(json.dumps(c, indent=2) + "\n")
    quiet(mk().cmd_make, mkns(outdir=str(root / "configs-bad"), src_p3=str(p3bad)))
    check("make_configs: a P3 that is not make_p3.py's output (STRATA_POOL_DEP back to 0) -> CONFIG CHECK FAILED naming make_p3.py",
          last().startswith("c FAIL") and "make_p3.py" in last(), last())
    # 6b. (review 11-19, LOW 2) the warm conversation rendered on both real server trees, through the gate's real B / P3 configs
    try:
        ok_, line_ = warm_render_state(cfgd / "B.json", cfgd / "P3.json")
    except Exception as e:   # noqa: BLE001
        ok_, line_ = False, f"{type(e).__name__}: {e}"
    check("warm render: the 16k cold prompt + its answer + f0, in the client's form and with a system message, through "
          "strata-r26p0217/terminal's and strata-r26p0217/terminal's server code -> identical ids", ok_ and "identical ids" in line_
          and "the client's form" in line_, line_)
    def _mut(m):
        m = json.loads(json.dumps(m))
        m[-1]["content"] += " Thanks."   # (a trailing space alone is trimmed by the template)
        return m
    try:
        ok2, line2 = warm_render_state(cfgd / "B.json", cfgd / "P3.json", _mutate=_mut)
    except Exception as e:   # noqa: BLE001
        ok2, line2 = True, f"{type(e).__name__}: {e}"
    check("warm render: P3's side rendering a different follow-up -> WARM RENDER FAILED, DIFFER named", not ok2
          and line2.startswith("WARM RENDER FAILED") and "DIFFER" in line2, line2)
    # 7. armenv (2A's) on fake /proc readings
    me = root / "menv.json"
    xp = cfgd / "P3.json"
    ok_proc = {"pid": 1, "env": dict(p3c_["env"]), "sha12": P_SHA, "parent_env": dict(p3c_["env"]),
               "parent_argv": ["python", p3c_["server"], "--config", str(xp)]}
    me.write_text(json.dumps({"procs": [ok_proc]}))
    rc0 = quiet(cmd_armenv, argparse.Namespace(exe=p3c_["exe"], config=str(xp), sha=P_SHA, mock_env=str(me), dump=str(dump),
                                               gate="a", gates=str(gf)))
    me.write_text(json.dumps({"procs": [dict(ok_proc, parent_env=dict(p3c_["env"], STRATA_GR_FORK="0"))]}))
    rc1 = quiet(cmd_armenv, argparse.Namespace(exe=p3c_["exe"], config=str(xp), sha=P_SHA, mock_env=str(me), dump=None,
                                               gate="a", gates=str(gf)))
    me.write_text(json.dumps({"procs": [dict(ok_proc, env={k: v for k, v in p3c_["env"].items() if k != "STRATA_DECODE_TIMING"})]}))
    rc2 = quiet(cmd_armenv, argparse.Namespace(exe=p3c_["exe"], config=str(xp), sha=P_SHA, mock_env=str(me), dump=None,
                                               gate="a", gates=str(gf)))
    check("armenv: P3's start as configured -> PASS (the dump holds the fork 1); the fork OFF in the server -> FAIL; an INSTR key "
          "missing in the engine -> FAIL", rc0 == 0 and json.loads(dump.read_text())["procs"][0]["engine"]["STRATA_GR_FORK"] == "1"
          and rc1 == 1 and rc2 == 1)
    # 8. the prompt plan, the window, the frozen rules
    ok_, line_ = promptplan_state(root / "promptplan.json")
    check("promptplan: the cold texts = stage 1's stored plan; 12 short prompts (8 counted) under 1,024; 4 follow-ups (3 counted); "
          "the mid-size set (24k / 32k / 45k, past the chunk, top 20 logprobs) -> OK",
          ok_ and line_.startswith("PROMPT PLAN OK: the cold texts are stage 1's"), line_)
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
    check("rules.txt: the slope rule's words, DESIGNED HERE three times (warm, short, mid-size), the 11-07 amendment, the "
          "finite rule's words, the driver's / client's / stage 1's plan / P3's sha lines",
          "must hold for every slope" not in rt and "THE SLOPES (Karl 11-18)" in rt and rt.count("DESIGNED HERE") == 3
          and "Any non-finite logit = FAIL" in rt and "results/r26/port0217/r26-port0217-p3.json " in rt
          and "THE 11-07 AMENDMENT" in rt and "work/r26/gate-ocqs/gap-gateocqs.sh " in rt
          and "work/r26/gate-ocqs/prompt_client.py " in rt and "results/r25/gate-0216s1/coldplan.json " in rt, rt[-1200:])
    # 9. decide on synthetic gates + records (the real client's for the prompts and the mid-size starts, stage 1's synthetic
    # decode starts); the two parts (9)
    def mk_dir(name, gates=None, dec="d-same", prompts="p-same", mid="m-ok", extra=(), drop=(), part=None):
        d = root / name
        inc = PARTS[part or "all"]
        if "decode" in inc:
            shutil.copytree(root / dec / "req", d / "req")
        for sub, k in (("cold", "cold"), ("short", "short")):
            if k in inc:
                shutil.copytree(root / prompts / sub, d / sub)
        if "mid" in inc:
            shutil.copytree(root / mid / "mid", d / "mid")
        (d / "englog").mkdir(parents=True)
        tags = ((DEC_ORDER if "decode" in inc else ()) + (tuple(x for x, _, _ in cold_order()) if "cold" in inc else ())
                + (tuple(x for x, _ in short_order()) if "short" in inc else ()) + (tuple(x for x, _, _ in mid_order()) if "mid" in inc else ()))
        for t in tags:
            (d / "englog" / f"{t}.englog").write_text(five + "strata serve: fetch: 200 admissions in 2400 windows (0.08 per window)\n")
        gg_ = {k: ("PASS", "synthetic") for k in required(part or "all")}
        for t in tags:
            gg_[f"env_{t}"] = ("PASS", "")
            if t[1:2] == "P" or (t[:1] == "P" and t[1:].isdigit()) or re.match(r"^[cms]\d*P\d$", t):
                gg_[f"sl_{t}"] = ("PASS", "5/5 synthetic")
            if t.startswith("m"):
                gg_[f"nf_{t}"] = ("PASS", "no #879 / non-finite line")
        gg_.update(gates or {})
        for k in drop:
            gg_.pop(k, None)
        (d / "gates.txt").write_text("".join(f"{k} {v[0]} {v[1]} [gos 11-24 10:00]\n" for k, v in gg_.items()) + "".join(x + "\n" for x in extra))
        (d / "rules.txt").write_text(rules_text())
        if part:
            (d / "part.txt").write_text(part + "\n")
        return d

    def run(d):
        cmd_decide(argparse.Namespace(outdir=str(d), quiet=True))
        return ((d / "verdict.txt").read_text(), (d / "decision.txt").read_text(), json.loads((d / "decision.json").read_text()))
    EQ = "ON AT LEAST AS FAST"
    v, t, j = run(mk_dir("all"))
    vl = v.splitlines()
    check("decide: every check PASS, every part equal -> 'SPEED: ON AT LEAST AS FAST IN EVERY PART' | DECODE ... | COLD | WARM | "
          "SHORT | MID FINITE PASS | PLAIN within noise: every part | NEEDLES (+ mid) | NOTHING SWITCHES; NEXT names Karl's proposal",
          vl[0] == "SPEED: ON AT LEAST AS FAST IN EVERY PART" and vl[1] == f"DECODE {EQ} (2.30 within noise, 3.03 within noise, 4.20 within noise)"
          and vl[2] == f"COLD 16K {EQ}, 128K {EQ}, 200K {EQ}" and vl[3] == f"WARM 16K {EQ}, 128K {EQ}, 200K {EQ}" and vl[4] == f"SHORT {EQ}"
          and vl[5] == "MID 24K / 32K / 45K FINITE PASS (6 starts, the engine's #879 check), NEEDLES B 3/3, P3 3/3"
          and vl[6].startswith("PLAIN (beside the rule's words: faster / within noise / slower beyond noise) within noise: decode, cold 16k, "
                               "cold 128k, cold 200k, warm 16k, warm 128k, warm 200k, short; MID FINITE PASS, MID NEEDLES PASS")
          and vl[7].startswith("NEEDLES cold B 9/9, P3 9/9; warm B 36/36, P3 36/36; short B 36/36, P3 36/36; mid B 3/3, P3 3/3")
          and vl[8] == NEXT_LINE and "adopting the ON engine is Karl's call" in t and len(vl) == 9, v + t[:2500])
    v, t, j = run(mk_dir("slowdec", dec="d-slow"))
    check("decide: decode 2 % slower -> 'SPEED: ON SLOWER AT DECODE'; DECODE ON SLOWER (2.30 slower, ...); PLAIN slower: decode",
          v.splitlines()[0] == "SPEED: ON SLOWER AT DECODE" and v.splitlines()[1].startswith("DECODE ON SLOWER (2.30 slower")
          and "; slower: decode;" in v.splitlines()[6], v + t[-600:])
    v, t, j = run(mk_dir("fastdec", dec="d-fast"))
    check("decide: decode 2 % faster -> SPEED at least as fast; PLAIN faster: decode (BETTER at every slope)",
          v.splitlines()[0] == "SPEED: ON AT LEAST AS FAST IN EVERY PART" and "faster: decode (BETTER at every slope)" in v.splitlines()[6], v)
    v, t, j = run(mk_dir("slowmix", prompts="p-cslow"))
    check("decide: cold 128k slower (that record set has only the 128k prompt starts and the short ones) -> 'SPEED: ON SLOWER AT COLD "
          "128K - and not decided: cold 16k, cold 200k, warm 16k, warm 200k'", v.splitlines()[0] == "SPEED: ON SLOWER AT COLD 128K - and not "
          "decided: cold 16k, cold 200k, warm 16k, warm 200k", v.splitlines()[0])
    v, t, j = run(mk_dir("env", {"env_P3": ("FAIL", "synthetic"), "line_c128B2": ("FAIL", "synthetic")}))
    check("decide: env_P3 / line_c128B2 FAIL -> SPEED FAIL naming both, and the decode not decided (the start P3 does not count)",
          v.startswith("SPEED FAIL (env_P3, line_c128B2)") and "also not decided:" in v.splitlines()[0] and "decode" in v.splitlines()[0]
          and v.splitlines()[1].startswith("DECODE NOT DECIDED"), v)
    v, t, j = run(mk_dir("d-sl", {"sl_sP2": ("FAIL", "4/5 wanted lines (missing: prompt experts: v2 kernels)")}))
    check("decide: one P3 short start without the v2 line -> SPEED FAIL (startlines_P3), the line names sP2",
          v.startswith("SPEED FAIL (startlines_P3)\n") and "(sP2)" in t, v + t[:1500])
    v, t, j = run(mk_dir("void", {"swap_P2": ("FAIL", "x"), "mem_c16P1": ("FAIL", "x"), "rc_sB1": ("FAIL", "x")}))
    check("decide: swap_P2 / mem_c16P1 / rc_sB1 FAIL -> SPEED NOT DECIDED naming each and the decode (3 of 4), not FAIL; the cold and "
          "short parts still decided on the rest", v.startswith("SPEED NOT DECIDED")
          and all(x in v.splitlines()[0] for x in ("swap_P2", "mem_c16P1", "rc_sB1", "decode")) and not j["reasons"]
          and f"COLD 16K {EQ}" in v and f"SHORT {EQ}" in v, v)
    v, t, j = run(mk_dir("kstop", extra=["kstop INFO a kernel-error marker seen during P6 [gos 11-24 10:30:02]",
                                        "kfail FAIL a kernel error is recorded (kwatch not cleared) [gos 11-24 10:30]",
                                        "fatal_P6 FAIL 1 line(s): the engine had stopped [gos 11-24 10:30]", "kfail FAIL after P6 [gos 11-24 10:30]"]))
    check("decide: a kernel error during P6 whose kill leaves fatal_P6 -> NOT DECIDED (stopped first), fatal_P6 seen at the stop",
          v.startswith("SPEED NOT DECIDED (stopped") and "fatal_P6 FAIL" in str(j["seen_at_the_stop"]) and not j["reasons"], v + t[:800])
    v, t, j = run(mk_dir("nolost", drop=("lost_answers",)))
    check("decide: lost_answers not written -> SPEED NOT DECIDED (lost_answers)", v.startswith("SPEED NOT DECIDED (lost_answers)"), v)
    v, t, j = run(mk_dir("cont", {"cont_P": ("FAIL", "continuations: 3 hits, 1 misses")}, dec="d-slow"))
    check("decide: cont_P FAIL and the decode slower -> 'SPEED FAIL (cont_P) - and ON SLOWER AT DECODE'",
          v.splitlines()[0] == "SPEED FAIL (cont_P) - and ON SLOWER AT DECODE", v)
    v, t, j = run(mk_dir("flagp", prompts="p-wnore"))
    check("decide (SHOULD 1): P3's follow-ups re-read at 16k -> 'SPEED: ON SLOWER AT WARM 16K ...' and the FLAG 'follow-up re-read "
          "defect: a follow-up must read only the last answer + the new message'", v.startswith("SPEED: ON SLOWER AT WARM 16K")
          and "FLAG warm 16k: follow-up re-read defect: a follow-up must read only the last answer + the new message - P3: c16P1" in t,
          v + t[-900:])
    v, t, j = run(mk_dir("flagb", prompts="p-wnoreb"))
    check("decide (LOW 1): two of B's starts re-read -> left out and the FLAG 'the daily re-read a follow-up: a reuse bug on the daily'",
          "FLAG warm 16k: the daily re-read a follow-up: a reuse bug on the daily - c16B1" in t, t[-900:])
    v, t, j = run(mk_dir("midnan", mid="m-nanp"))
    check("decide (7): a NaN on P3 at 32k -> 'SPEED FAIL (finite_mid); also not decided: needle_mid' (that P3 needle cannot be "
          "judged), MID FINITE FAIL", v.splitlines()[0] == "SPEED FAIL (finite_mid); also not decided: needle_mid"
          and v.splitlines()[5].startswith("MID 24K / 32K / 45K FINITE FAIL") and "NON-FINITE: m32P1" in t, v + t[:1200])
    v, t, j = run(mk_dir("midnanb", mid="m-nanb"))
    check("decide (7): -inf on the daily at 45k -> 'SPEED FAIL (finite_mid)' too (any non-finite logit)",
          v.splitlines()[0] == "SPEED FAIL (finite_mid)" and "m45B1 (B 45k" in t, v)
    v, t, j = run(mk_dir("midnf", {"nf_m45P1": ("FAIL", "1 #879 / non-finite line(s): strata serve: non-finite logits (#879)")}))
    check("decide (7): a #879 line on m45P1 -> 'SPEED FAIL (nf_m45P1, finite_mid); also not decided: needle_mid'",
          v.splitlines()[0] == "SPEED FAIL (nf_m45P1, finite_mid); also not decided: needle_mid", v)
    v, t, j = run(mk_dir("midwrong", mid="m-wrong"))
    check("decide (7): P3's 45k needle wrong -> 'SPEED FAIL (needle_mid)'", v.splitlines()[0] == "SPEED FAIL (needle_mid)", v)
    v, t, j = run(mk_dir("midnone", mid="m-none"))
    check("decide (7): no logprobs on P3 at 24k -> 'SPEED NOT DECIDED (finite_mid, needle_mid)'",
          v.splitlines()[0] == "SPEED NOT DECIDED (finite_mid, needle_mid)", v)
    v, t, j = run(mk_dir("midwb", mid="m-wrongb"))
    check("decide (7): the daily's 24k needle wrong -> still at least as fast, and the FLAG naming m24B1",
          v.splitlines()[0] == "SPEED: ON AT LEAST AS FAST IN EVERY PART" and "FLAG mid: the daily answered a mid-size needle wrong (m24B1" in t, v + t[-600:])
    v, t, j = run(mk_dir("partA", part="A"))
    vl = v.splitlines()
    check("decide (9): part A (cold, warm, mid) -> 'SPEED (part A: cold, warm, mid): ON AT LEAST AS FAST IN EVERY PART'; DECODE / SHORT "
          "'in part B'; PLAIN in part B: decode, short; cont_P / admits_P3 not required", vl[0] == "SPEED (part A: cold, warm, mid): ON AT "
          "LEAST AS FAST IN EVERY PART" and vl[1] == "DECODE: in part B" and vl[4] == "SHORT: in part B" and vl[5].startswith("MID 24K / 32K / 45K FINITE PASS")
          and "in part B: decode, short" in vl[6] and "the other part (B) completes the comparison" in t and j["part"] == "A", v + t[:900])
    v, t, j = run(mk_dir("partB", part="B"))
    vl = v.splitlines()
    check("decide (9): part B (short, decode) -> 'SPEED (part B: short, decode): ON AT LEAST AS FAST IN EVERY PART'; COLD / WARM / MID "
          "'in part A'; finite_mid / needle_mid not required", vl[0] == "SPEED (part B: short, decode): ON AT LEAST AS FAST IN EVERY PART"
          and vl[2] == "COLD: in part A" and vl[3] == "WARM: in part A" and vl[5] == "MID 24K / 32K / 45K: in part A"
          and "in part A: cold 16k, cold 128k, cold 200k, warm 16k, warm 128k, warm 200k" in vl[6] and "MID: in part A" in vl[6], v + t[:900])
    v, t, j = run(mk_dir("partBslow", part="B", dec="d-slow"))
    check("decide (9): part B with the decode slower -> 'SPEED (part B: short, decode): ON SLOWER AT DECODE'",
          v.splitlines()[0] == "SPEED (part B: short, decode): ON SLOWER AT DECODE", v)
    d = mk_dir("rules")
    (d / "rules.txt").write_text("edited\n")
    v, t, j = run(d)
    check("decide: a rules.txt that differs from the rules now -> FLAG", "FLAG the rule text" in t, t[-500:])
    print(f"gateocqs selftest: {n[0]} checks, {len(fails)} failure(s)")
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
    sub("promptplan", "out")
    sub("warmrender", "cfg_b", "cfg_p")
    p = sub("readers")
    p.add_argument("exes", nargs="+")
    p = sub("window")
    p.add_argument("minutes", type=int)
    sp.add_parser("decode").add_argument("outdir")
    sp.add_parser("prompts").add_argument("outdir")
    sp.add_parser("rules").add_argument("out")
    p = sp.add_parser("decide")
    p.add_argument("outdir")
    p.add_argument("--quiet", action="store_true")
    sp.add_parser("selftest").add_argument("scratch")
    a = ap.parse_args()
    if a.cmd == "selftest":
        return selftest(a.scratch)
    if a.cmd == "readers":
        return cmd_readers(a)
    return {"pins": cmd_pins, "armenv": cmd_armenv, "startlines": cmd_startlines, "promptplan": cmd_promptplan, "warmrender": cmd_warmrender,
            "window": cmd_window, "decode": cmd_decode, "prompts": cmd_prompts, "rules": cmd_rules, "decide": cmd_decide}[a.cmd](a)


if __name__ == "__main__":
    sys.exit(main())
