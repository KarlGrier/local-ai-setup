#!/usr/bin/env python3
"""confirm0213_rules.py - r23 (written 2026-11-10 at the desk, NOT RUN on gap data; only its selftest ran, on stored and
synthetic data): THE v0.2.13 PORT'S DECODE CONFIRMATION GAP. Karl 11-10, verbatim: "Run the ~20-min confirmation gap now:
seeded long-context requests on both builds with decode timing on, plus the port arm with STRATA_NO_IQ4XS512 and the
dispatch counters off. Record the decode verdict from that gap, not from the desk evidence alone." His rule for judging
(dated amendment 2026-11-10, future gates): "when the two arms give identical outputs (exact), judge on seeded requests.
When outputs may differ (rounding-level switches), judge on time per decode window at matched work. The overall geomean
rule stays."
The design: results/r23/port-0213/HUNT-1110.txt section 5 (the desk hunt). The driver: work/r23/confirm-0213/
gap-confirm0213.sh (started by confirm-start.sh); the configs: make_configs_confirm.py; the client: confirm_client.py.
Written down BEFORE any run; the driver freezes this text (and the sha256 of every file the gap runs or reads) into the
gap's rules.txt before the gap opens; `decide` flags a file that changed after the freeze. NOTHING SWITCHES: 8080 stays the
daily; the verdict is a report to Karl.

THE BUILDS (as the baseline gate measured them, results/r23/port-0213/gate, 11-10 18:05-19:19): B = the daily's engine
engine-r23afetch (153ce47d3ef0), P = the port engine-r23p0213 (639dfb1b7042, r23-port0213 6dd81ecd1), and for the
fallback only P028x's CLI reference engine-r22p028x (f4c4f654fb24). The gate must stand (`gateref`, before the gap): its
result.txt starts DONE, its verdict has the DECODE line, its decision / summary name these engines and the port's tree
head of now, engine-r23p0213 is that sha now, and make_configs0213.py's own check passes on the gate's configs folder
(every config = its recipe recomputed now, the source configs unchanged since the gate, the engine shas): the gate's
B.json / P.json / X28U.json / PH.json are what the gate ran. The switch gap the gate stood on still stands
(gate0213_rules.py switchref, as the gate checked it).

THE ARMS (make_configs_confirm.py, written at run time into OUTDIR/configs; each = a config the gate ran + exactly the keys
named, its own engine log logs/r23/confirm0213/engine-c0213-ARM.log):
  B   the gate's B.json   + STRATA_DECODE_TIMING=1 + STRATA_DEBUG=1     (the daily as served: fetch=2, engine-r23afetch)
  P   the gate's P.json   + the same two                                (the port as served: fetch=2, engine-r23p0213)
  PX  the gate's P.json   + the same two + STRATA_NO_IQ4XS512=1 + STRATA_DISPATCH_STATS=0
  FX  the gate's X28U.json + the same two  (fallback only: x28h + U, fetch off, engine-r22p028x, served)
  FP  the gate's PH.json   + the same two  (fallback only: the port's CLI form, fetch off, served)
  STRATA_DEBUG=1 is added to every arm (a change from the hunt's arm list, forced by the files): server.py prints a
  request's generated ids ("[strata] raw ids: [...]") only with it (strata-r22p028x serve/server.py:5803,
  strata-r23p0213 serve/server.py:6692; after the request's "done" line), and no engine binary reads it (none of the three
  has the string; switch_rules.py's cfg_problems checks the same) - C2's arms carried it the same way.
  STRATA_DECODE_TIMING=1 (desk-checked 11-10 in the three engines' sources at their build commits): one getenv, used only
  in two `if (dec_timing ...)` blocks that print to stderr after the request's decode (strata-r23p0213 generate.cpp
  18628 / 19293 / 19979, strata-r23afetch 16265 / 16924 / 17429, strata-r22p028x at 8f7a48aab 16216 / 16874 / 17339); the
  window timers it prints (tw0..tw3, the verifier's counters) run with or without it: it cannot change an output or the
  decode loop. STRATA_NO_IQ4XS512=1 (strata-r23p0213 src/kernels/cpu/native_expert.cpp:518) keeps ggml's IQ4_XS dot (the
  512-bit rows are ggml's bit for bit, checked once at first use); STRATA_DISPATCH_STATS=0 (include/strata/core/
  dispatch_stats.hpp:116) turns the host dispatch counters off. Both are output-neutral by construction; only the port's
  binary reads them.

THE REQUESTS (plan.json, made before the gap; it holds each body's sha256, not its text). Each body = exactly what the
screen's client (basalt-ab scripts/abrun.py, run by work/r22/abarm.sh) or C2's client (work/r23/switch-gap/c2_client.py)
sends, built by their own code - minus abrun's nonce, plus a fixed seed. The client rebuilds the bodies the same way at
every start and sends a request only when its sha256 is the plan's (so every arm gets byte-identical prompts):
  on every main start (B, P, PX), in this order:
    think-s1  C2's think-s1 (W1-think's prompt, thinking on, max_tokens 1536, seed 7100001, presence 0 / frequency 0 /
              repetition 1; the answer_room continuation) - first on the fresh server, as in C2
    code-s1   C2's code-s1 (W2-code's prompt, thinking off, 512, seed 7100001)
    W3-s1     the screen's W3-research (~27K-token prompt, thinking, effort medium, 2048), seed 7400001
    R1-s1     the screen's R1-verify20k (~24K, thinking, effort xhigh, 4096, with its continuation), seed 7400001
    R4-s1     the screen's R4-agent33k (~33K, the two LDR tools, effort medium, 2048), seed 7400001
    R4-s2     the same, seed 7400002 (its prompt comes from the chat cache R4-s1 left - on every start alike)
  on the fallback starts (FX, FP): R1-s1, R4-s1, R4-s2.
  Sampling T 1.0 / top_p 0.95 / top_k 20 / min_p 0.05 in every body; no nonce; stream with usage. Per request the client
  records the generated ids (the raw-ids line), the finish, the continuation, and the request's engine-log byte range (it
  waits until the request's engine stats are written: one "strata serve: prompt ..." line per engine run).

THE STARTS (each a fresh test server through bringup/lib/with_server.sh, 127.0.0.1:8081, PAID_SEARCH_KIND=test):
  B1 P2 P3 B4 B5 P6 (the hunt's order: "the main six"); then ONLY if B does not reproduce itself at long context ((a),
  checked after the main six by `bself`) the fallback FX1 FP2 FX3 FP4; then PX7 P8 PX9.
  - PX7 P8 PX9 instead of the hunt's "P-x P-x": each P-x start sits between two P starts (P6 PX7 P8 PX9), so (c)
    compares alternating starts (a linear drift biases it by one start's worth, not three), for one start more (~2 min).
  - the fallback before P-x: (a) needs it; P-x is information.
  - FX1 FP2 FX3 FP4: alternating, and still decidable when the deadline cuts the fourth start.
  EVERY START'S GATES (TAG = the start): env_TAG (port0211_rules.py envcheck --ngpu 2 --pins: the engine's env = the
  config's exactly, no pin behind it, 2 GPUs, its parent the config's server.py), fenv_TAG (B / P / PX / FP:
  switch_rules.py armenv --arm B|P - one engine of the arm's binary sha, the fetch / debug keys as configured in the engine
  and in its server.py, the parent names the config; FX: the same check with x28h's sha f4c4f654fb24 - `armenvx`),
  line_TAG (B / P / PX: switch_rules.py startline, the "STRATA_ADAPT_FETCH=2" start line and no "is off"; FX / FP: no
  "STRATA_ADAPT_FETCH=2" line - `fetchoff`), fatal_TAG (a fatal GPU error / stall / engine restart / non-finite line),
  foreign_TAG (another GPU user before or during the start), void_TAG (the run left its server or an engine behind),
  swap_TAG (THE SWAP RULE: an engine of this gap with VmSwap > 0), rc_TAG (the client chain did not end rc 0: a request
  failed, had no ids or no engine lines, or a body was refused), timeout_TAG (past the start's time limit). A FAIL of any of
  them LEAVES THE START OUT (not "clean"), named in the decision; env / fenv / line / fatal FAILs are also FLAGs.
  A request on a clean start is USABLE when it answered (finish stop / length / tool_calls, no error) with its ids, and
  its engine slice has >= 1 engine run and one "strata decode timing:" line per engine run that has windows.

(a) IDENTITY. For a request q: its ids = (prompt tokens, the generated ids); its work = per engine run of q, in order,
  (generated tokens, windows, drafts offered, drafts accepted).
  B REPRODUCES ITSELF on q: >= 2 clean B starts of the main six have q usable and their ids are all equal; NOT
    REPRODUCIBLE: two of them differ; UNKNOWN: fewer than 2.
  P = B on q: B reproduces itself and every clean P start of the main six with q usable (>= 1) has B's ids; P DIFFERS:
    B reproduces itself and one P start differs (the first differing position named); UNKNOWN otherwise.
  WORK IDENTICAL on q: the work is equal on every one of those B and P starts.
  PX = P on q (information): every clean PX start's ids = the ids of every clean P start (P2 P3 P6 P8); else DIFFERS
    (a FLAG: a switch that should be output-neutral changed an output) or UNKNOWN.
  LONG = R1-s1, R4-s1, R4-s2 (the gate's flagged workloads: R1-verify20k, R4-agent33k). THE IDENTITY LINE:
    ACCEPTANCE IDENTICAL AT LONG CONTEXT  B reproduces itself, P = B and the work is identical on all of LONG: on these
      three seeded long-context requests the two builds give the same tokens with the same drafts, accepts and windows,
      so the gate's R1 / R4 per-workload decode gaps are what acceptance sampling gives, not a build difference in
      acceptance (checked on these three requests, not assumed; it is not a statement about every long prompt)
    OUTPUTS IDENTICAL AT LONG CONTEXT, WORK NOT  P = B on all of LONG, but the work differs on one (named)
    P DIFFERS FROM B AT LONG CONTEXT  B reproduces itself on all of LONG and P differs on one (named) - a FLAG: the
      gate's flags are not shown to be sampling alone
    B NOT REPRODUCIBLE AT LONG CONTEXT  two clean B starts differ on one of LONG: the fallback (d) runs and completes the line
    NOT DECIDED  otherwise (named)
  Information: the same per request for W3-s1, think-s1 and code-s1; the anchors: this gap's think-s1 / code-s1 ids
  against the stored C2 (results/r23/port-0213/switch-gap/c2, its B1 and P records).

(b) DECODE - THE RECORDED VERDICT (Karl's amendment of 2026-11-10). The main six only: B = B1 B4 B5, P = P2 P3 P6.
  For each request q one of two statistics per clean start s with q usable:
    EXACT (q's ids are identical on every clean B and P start of the main six with q usable, >= 2 of each): v(q, s) = the
      request's generated tokens / its engine decode time (the sum of "generated in X ms" over its engine runs: the
      engine clock) - the same tokens timed on both arms ("judge on seeded requests").
    MATCHED (otherwise: outputs differ somewhere): m(q, s) = the hunt's matched-work index = the sum over q's engine runs
      with >= 30 windows of (predicted ms per window x windows) / the sum of their measured ms ("time per decode window at
      matched work"); the prediction is a least-squares fit of ms per window on B's runs only - this gap's clean B
      starts plus the baseline gate's 33 stored B runs (results/r23/port-0213/gate/speed/B[123][nar]) - with a fixed effect
      per (source, workload) and slopes on the columns per window (1 + drafts per window), the CPU misses per window
      ((lookups - hits) / windows / 100), the CUDA1 expert entries per window (/ 100) and the context ((prompt + generated
      / 2) / 10,000). 1.0 = B's per-window behaviour. (HUNT-1110 section 1's fit, with per-workload effects and a context
      slope in place of its per-(workload, part) effects, so a leg that one arm lacks can still be priced.)
  Per arm A: V_A(q) = the geometric mean over A's clean starts with q usable; d(q) = V_P(q) / V_B(q) - 1 (negative = P
  slower); noise(q) = the larger arm's spread over its starts (max / min - 1). THE OVERALL: per complete start (all 6
  requests usable) G(s) = the geometric mean of its 6 statistics; d_all = (the geometric mean of G over P's complete
  starts) / (the same over B's) - 1; noise_all = the larger arm's spread of G. MINIMUM STARTS (the gate's rule: fewer
  than 3 complete passes = NOT DECIDED): a request needs 3 usable starts on each arm (all of B1 B4 B5 and of P2 P3 P6),
  the overall needs 3 complete starts on each arm; below it the request / the overall is NOT DECIDED, the short arm named
  ("P 2 of 3 starts"). So one left-out main start leaves (b) NOT DECIDED (this gap runs no replacement start).
  HOW TO READ A REAL LOSS: (b) makes 7 comparisons (6 requests + the overall). With no real change the rule names a REAL
  LOSS on at least one of them in about 12-15 % of gaps at 3 v 3 (the 11-10 review's simulation, start-to-start noise
  0.05-0.10 % and request noise 0.05-0.10 %; one comparison alone ~2.4 %), and a true -0.15 % on every request is named
  about 2 times in 3. The DECODE line and the decision state the starts each arm used, the 7 comparisons and this rate, so
  a small REAL LOSS is read with its size.
    REAL LOSS     d_all < -noise_all, or d(q) < -noise(q) for any decided request (each named with its size and mode)
    WITHIN NOISE  otherwise, when every request and the overall are decided
    NOT DECIDED   otherwise (what is missing named); ALWAYS when a kernel error stopped the gap (the numbers then INFO)
  This is the per-workload no-loss rule under the amendment (the 6 requests stand for W1-think, W2-code, W3-research,
  R1-verify20k and R4-agent33k) plus an overall line of the same form over the seeded requests. The overall geomean rule
  of the screen stays as the gate ran it: its "speed screen decode" line is quoted, not re-judged.

(c) P-x vs P (INFORMATION for the Qwen4 pin note; it never changes (b)). P = the clean P starts among P6 P8, PX = PX7 PX9
  (alternating starts). Per request the statistic as in (b) (EXACT when q's ids are identical on those starts, >= 2 of
  each, else MATCHED); d_x(q) = V_PX(q) / V_P(q) - 1 (positive = P-x faster); noise_x(q) = the larger arm's spread; the
  overall the same way over the complete starts. MINIMUM STARTS: 2 on each side (information only), else NOT DECIDED.
    FASTER beyond noise  d_x_all > noise_x_all: "P-x +X % vs P beyond a 2-v-2 noise of Y % (weak evidence: at 2 v 2 the
      rule says this in ~11 % of gaps with no change) - a candidate switch arm (STRATA_NO_IQ4XS512=1 / STRATA_DISPATCH_STATS=0)
      for Qwen4's day one (HUNT-1110 section 6); Karl decides"
    SLOWER beyond noise  d_x_all < -noise_x_all: "P-x -X % vs P beyond a 2-v-2 noise of Y % (weak evidence); no pin"
    WITHIN NOISE         otherwise: "P-x X % vs P within a 2-v-2 noise of Y %; no pin follows"; NOT DECIDED with fewer than
                         2 complete starts on either side
  No causal claim either way (two starts a side). Information with it: P-x against B (the main six's B starts), and the
  timing split P-x - P.

(d) THE FALLBACK (only when (a) says B NOT REPRODUCIBLE AT LONG CONTEXT after the main six): FX1 FP2 FX3 FP4, the requests
  R1-s1, R4-s1, R4-s2. FX REPRODUCES ITSELF on q: >= 2 clean FX starts with equal ids; FP = FX: every clean FP start has
  FX's ids; the work as in (a). The identity line then reads:
    "B NOT REPRODUCIBLE AT LONG CONTEXT IN THE SERVED FORM; ACCEPTANCE IDENTICAL ON THE FETCH-OFF FORMS": FX reproduces
      itself, FP = FX and the work is identical on all of LONG - with the fetch / PCIe-share timing out of the way the
      port's outputs and acceptance on these three requests equal P028x's (the reference here is P028x's CLI reference
      engine-r22p028x with x28h + U, not the daily's engine-r23afetch); the served form's B-to-B differences are
      consistent with that timing, and the gate's R1 / R4 gaps with sampling noise
    "...; FP DIFFERS FROM FX ON THE FETCH-OFF FORMS" (a FLAG) / "...; FX NOT REPRODUCIBLE EITHER" / "...; THE FALLBACK
      NOT DECIDED" (named)
  The fallback's timing is INFO only (another pair of binaries and forms). (b) then judges the requests whose outputs
  differ between the B starts as MATCHED - the amendment's second clause.

THE DECODE TIMING SPLIT (INFO): STRATA_DECODE_TIMING's line per engine run gives ms per window = adapt wait + verify
(GPU-reach wait + per-layer host [plan, actq, jobs, CPU] + stage) + commit/emit + draft + adapt join + other. Per EXACT
request and pooled (window-weighted over the arm's clean starts): P - B per part, in ms per window. The hunt's expectation
(section 3): P's CPU part ~0.05 ms longer, its GPU-reach wait ~0.05 ms shorter. The same for P-x - P.

THE OUTPUT (verdict.txt):
  line 1  DECODE (confirmation, 2026-11-10): REAL LOSS | WITHIN NOISE | NOT DECIDED - ...  = the recorded decode verdict
          for the v0.2.13 port
  line 2  IDENTITY (confirmation, 2026-11-10): ...
  line 3  P-x (confirmation, 2026-11-10, INFO): ...
  decision.txt / .json add the per-request tables, the INFO lines (the anchors, the timing split, the settled PCIe share
  per start, the gate's flags read under the amendment) and the flags. NOTHING SWITCHES.
STOPS: a kernel error (kfail / kstop in gates.txt, or kcheck_after FAIL: the kernel check after the daily came back) ->
DECODE NOT DECIDED (stopped), the rest on what ran as INFO; the priority rule -> decided on what ran, the stop named. (Every
"<" / ">" against a noise term above is taken with a 1e-9 float tolerance: a geometric mean of equal values is not always
bit-equal to them.)

Subcommands (the driver calls them; Python: .venv/bin/python -I -B, nice 19):
  gateref GATEDIR --sha S --head H [--no-sha] [--gate --gates]   the baseline gate stands for this build
  plan OUT                         the request plan (body sha256s; the bodies built by abrun.py / c2_client.py's code)
  armenvx EXE CONFIG [--mock-env F] [--gate --gates]             FX's arm check (switch_rules.py's, with x28h's sha)
  fetchoff ENGLOG [--gate --gates]                               no "STRATA_ADAPT_FETCH=2" start line
  bself OUTDIR                     after the main six: exit 0 B reproduces itself on LONG, 10 it does not, 11 unknown
  rules OUT                        the frozen rules (this text + the files' sha256)
  decide OUTDIR [--quiet]          verdict.txt, decision.txt / .json, result-line.txt
  synth OUTDIR --tag T --set S     (tests only: the mock's stub client) a synthetic start's records and engine log
  selftest SCRATCH                 stored data + synthetic gaps (no GPU, no engine, no port)
"""
from __future__ import annotations

import argparse
import copy
import hashlib
import importlib.util
import json
import math
import os
import random
import re
import shutil
import sys
from pathlib import Path

sys.dont_write_bytecode = True

WS = Path("/home/USER/ai-speed-testing/strata-compare")
CD = WS / "work/r23/confirm-0213"
SCRATCH = CD / "scratch"
GATE = WS / "results/r23/port-0213/gate"
SWO = WS / "results/r23/port-0213/switch-gap"
C2PLAN = SWO / "c2/plan.json"
SWR = WS / "work/r23/switch-gap/switch_rules.py"
C2C = WS / "work/r23/switch-gap/c2_client.py"
GR = WS / "work/r23/gate-0213/gate0213_rules.py"
MK13 = WS / "work/r23/gate-0213/make_configs0213.py"
RU = WS / "work/r23/port0211_rules.py"
ABRUN = Path("/home/USER/ai-speed-testing/basalt-ab/scripts/abrun.py")
B_SHA, P_SHA, X28_SHA = "153ce47d3ef0", "639dfb1b7042", "f4c4f654fb24"
ARM_SHA = {"B": B_SHA, "P": P_SHA, "PX": P_SHA, "FX": X28_SHA, "FP": P_SHA}
STANDARD = {"temperature": 1.0, "top_p": 0.95, "top_k": 20, "min_p": 0.05}
DATE = "2026-11-10"
# (name, source, its name there, seed): the order every main start sends them in
PLAN = (("think-s1", "c2", "think-s1", 7100001), ("code-s1", "c2", "code-s1", 7100001),
        ("W3-s1", "abrun:normal", "W3-research", 7400001), ("R1-s1", "abrun:research4", "R1-verify20k", 7400001),
        ("R4-s1", "abrun:research4", "R4-agent33k", 7400001), ("R4-s2", "abrun:research4", "R4-agent33k", 7400002))
REQS = tuple(p[0] for p in PLAN)
WORKLOAD = {"think-s1": "W1-think", "code-s1": "W2-code", "W3-s1": "W3-research", "R1-s1": "R1-verify20k",
            "R4-s1": "R4-agent33k", "R4-s2": "R4-agent33k"}
LONG = ("R1-s1", "R4-s1", "R4-s2")
FALLBACK_REQS = LONG
MAIN = ("B1", "P2", "P3", "B4", "B5", "P6")
FBK = ("FX1", "FP2", "FX3", "FP4")
PXP = ("PX7", "P8", "PX9")
TAGS = MAIN + FBK + PXP
B_MAIN, P_MAIN = ("B1", "B4", "B5"), ("P2", "P3", "P6")
C_P, C_PX = ("P6", "P8"), ("PX7", "PX9")
TAG_RE = re.compile(r"^(PX|FX|FP|B|P)(\d)$")
START_FAIL = ("env", "fenv", "line", "fatal")
START_VOID = ("foreign", "void", "swap", "rc", "timeout")
STOP_KEYS = ("kstop", "kfail")
OK_FINISH = ("stop", "length", "tool_calls")
MIN_WIN = 30
EPS = 1e-9          # (float dust: a geometric mean of equal values is not always bit-equal to them)
NONCE_RE = re.compile(r"^\[ab [0-9a-f]{12}\]\n")      # abrun.py's nonce line
FETCH_ON2 = re.compile(r"^strata serve: STRATA_ADAPT_FETCH=2: the PCIe share takes", re.M)
R_PROMPT = re.compile(r"strata serve: prompt (\d+) tokens = (\d+) reused \+ (\d+)(?: of \d+)? read in (\d+) ms \([\d.]+ tok/s\), "
                      r"(\d+) generated in (\d+) ms \([\d.]+ tok/s\), drafts accepted (\d+) of (\d+), (\d+) checkpoints"
                      r"( \(cancelled\))?, (\d+) windows, ([\d.]+) drafts per window")
TIMING_KEYS = ("windows", "avgT", "tpw", "ms/window", "adapt wait", "verify", "GPU-reach wait", "per-layer host", "plan",
               "actq", "jobs", "CPU", "stage", "commit/emit", "draft", "adapt join", "other", "CPU experts", "entries",
               "VRAM hits", "PCIe", "swaps/window")
R_TIMING = re.compile(r"strata decode timing: (\d+) windows, avg T ([\d.]+), ([\d.]+) tokens/window, ([\d.]+) ms/window = "
                      r"adapt wait (-?[\d.]+) \+ verify (-?[\d.]+) \(GPU-reach wait (-?[\d.]+) \+ per-layer host (-?[\d.]+) "
                      r"\[plan (-?[\d.]+) actq (-?[\d.]+) jobs (-?[\d.]+) CPU (-?[\d.]+)\] \+ stage (-?[\d.]+)\) \+ "
                      r"commit/emit (-?[\d.]+) \+ draft (-?[\d.]+) \+ adapt join (-?[\d.]+) \+ other (-?[\d.]+); per "
                      r"layer-window: CPU experts ([\d.]+) \(([\d.]+) entries\), VRAM hits ([\d.]+), PCIe ([\d.]+); "
                      r"([\d.]+) swaps/window")
R_FETCH = re.compile(r"strata serve: fetch: (\d+) admissions in (\d+) windows")
R_HIT = re.compile(r"strata serve: decode expert cache hit rate: [\d.]+% \((\d+) hits / (\d+) lookups\)")
R_C1 = re.compile(r"strata serve: CUDA1: (\d+) expert entries, (\d+) active layer launches.*?host (\d+) ms staging\+launching, "
                  r"(\d+) ms waiting")
R_PCIE = re.compile(r"PCIe share: the CPU pool takes [^\n]*?-> (?:pcie_frac )?([\d.]+)")
SPLIT_PARTS = ("ms/window", "adapt wait", "GPU-reach wait", "per-layer host", "plan", "actq", "jobs", "CPU", "stage",
               "commit/emit", "draft", "adapt join", "other")
# the files the gap runs, imports or reads (rules.txt records their sha256; decide flags a change)
RULE_FILES = [CD / "gap-confirm0213.sh", CD / "confirm0213_rules.py", CD / "confirm_client.py", CD / "make_configs_confirm.py",
              CD / "confirm-start.sh", SWR, C2C, GR, MK13, RU, WS / "work/r22/g17_rules.py",
              WS / "work/r23/afetch-gap/afetch_rules.py", WS / "work/r23/sampled-qwen/sq.py", ABRUN,
              Path("/home/USER/ai-speed-testing/basalt-ab/scripts/workloads.json"), WS / "prompts/agentturn.json",
              C2PLAN, WS / "bringup/lib/with_server.sh", WS / "bringup/lib/srv.sh", WS / "bringup/lib/kcheck.sh",
              WS / "bringup/lib/env.sh", WS / "bringup/lib/guard.py", WS / "work/r22/port_gap4.sh", WS / "scripts/stopmon.sh",
              WS / "scripts/monitor.py", WS / "scripts/evict.py"] + \
             [GATE / "configs" / n for n in ("B.json", "P.json", "X28U.json", "PH.json", "manifest.json")]
_M = {}


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def swr():
    if "swr" not in _M:
        _M["swr"] = load("switch_rules_c13", SWR)
    return _M["swr"]


def gr():
    if "gr" not in _M:
        _M["gr"] = load("gate0213_rules_c13", GR)
    return _M["gr"]


def c2c():
    if "c2" not in _M:
        _M["c2"] = load("c2_client_c13", C2C)
    return _M["c2"]


def mk13():
    if "mk" not in _M:
        _M["mk"] = load("make_configs0213_c13", MK13)
    return _M["mk"]


def sha(p, n=None):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 22), b""):
            h.update(b)
    return h.hexdigest()[:n] if n else h.hexdigest()


def body_sha(b):
    return hashlib.sha256(json.dumps(b, sort_keys=True, ensure_ascii=False).encode()).hexdigest()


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
            g[k] = (s, re.sub(r" \[c13 \d\d-\d\d \d\d:\d\d\]$", "", det))   # the last line of a gate counts
    return g


def gs(g, k):
    return g.get(k, ("", ""))[0]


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


def arm_of(tag):
    m = TAG_RE.match(tag)
    return m.group(1) if m else None


def gm(xs):
    xs = list(xs)
    return math.exp(sum(math.log(x) for x in xs) / len(xs))


def spread(xs):
    xs = list(xs)
    return max(xs) / min(xs) - 1


def pct(x):
    return f"{100 * x:+.2f} %"


# ================================================================================================ the request bodies
class _Captured(Exception):
    def __init__(self, req):
        self.req = req


def abrun_bodies(names, work):
    """{name: body} for abrun-sourced plan entries: abrun.py's own workload table (its run() with one() replaced by a
    recorder) and its own one() for the body (urlopen replaced by a recorder that stops before any connection), with the
    workload's nonce off and {"seed": S} as abrun's `extra` (merged last into the body by one() itself)"""
    import argparse as ap_
    import urllib.request as ur
    ab = load("abrun_c13", ABRUN)
    want = {n: (src.split(":", 1)[1], wid, seed) for n, src, wid, seed in PLAN if n in names and src.startswith("abrun:")}
    got = {}
    real_one, real_open = ab.one, ur.urlopen
    Path(work).mkdir(parents=True, exist_ok=True)
    out = str(Path(work) / "abrun-capture.jsonl")       # (never written: one() is the recorder here)
    try:
        for set_ in sorted({s for s, _, _ in want.values()}):
            rec = []
            ab.one = lambda base, arm, wl, sampling, extra, rep, out_, keep_text=False, _r=rec: _r.append((copy.deepcopy(wl), dict(sampling)))
            ab.run(ap_.Namespace(base="http://127.0.0.1:1", arm="plan", set=set_, reps=1, only="", extra="", out=out,
                                 outdir=str(work)))
            got[set_] = {wl["id"]: (wl, s) for wl, s in rec}
        ab.one = real_one

        def stop(req, timeout=None):
            raise _Captured(req)
        ur.urlopen = stop
        bodies = {}
        for n, (set_, wid, seed) in want.items():
            wl, sampling = got[set_][wid]
            wl = dict(wl, nonce=False)
            try:
                ab.one("http://127.0.0.1:1", "plan", wl, sampling, {"seed": seed}, 0, out)
                raise RuntimeError(f"{n}: abrun.one sent nothing")
            except _Captured as c:
                bodies[n] = json.loads(c.req.data.decode())
        return bodies
    finally:
        ab.one, ur.urlopen = real_one, real_open


def c2_bodies(names, c2plan=C2PLAN):
    """{name: body} for C2-sourced entries: the stored C2 plan's request, c2_client.py's own body_of"""
    p = json.loads(Path(c2plan).read_text())
    by = {r["name"]: r for r in p["requests"]}
    return {n: c2c().body_of(by[cn], p["fields"]) for n, src, cn, _ in PLAN if n in names and src == "c2"}


def build_bodies(work, names=REQS):
    b = c2_bodies(names)
    b.update(abrun_bodies(names, work))
    return {n: b[n] for n in REQS if n in names}


def body_problems(n, b, seed):
    bad = []
    s = {k: b.get(k) for k in STANDARD}
    if s != STANDARD:
        bad.append(f"{n}: sampling {s}")
    if b.get("seed") != seed:
        bad.append(f"{n}: seed {b.get('seed')} (want {seed})")
    if b.get("stream") is not True:
        bad.append(f"{n}: not streamed")
    m0 = (b.get("messages") or [{}])[0]
    c0 = m0.get("content")
    first = c0 if isinstance(c0, str) else (c0[0].get("text", "") if isinstance(c0, list) and c0 and isinstance(c0[0], dict) else "")
    if NONCE_RE.match(first or ""):
        bad.append(f"{n}: a nonce line in the first message")
    if any(k in b for k in ("logprobs", "strata_web")):
        bad.append(f"{n}: logprobs / strata_web")
    return bad


def make_plan(work):
    bodies = build_bodies(work)
    reqs, bad = [], []
    for n, src, sname, seed in PLAN:
        b = bodies[n]
        bad += body_problems(n, b, seed)
        reqs.append({"name": n, "src": src, "of": sname, "workload": WORKLOAD[n], "seed": seed, "max_tokens": b.get("max_tokens"),
                     "thinking": (b.get("chat_template_kwargs") or {}).get("enable_thinking", "reasoning_effort" in b),
                     "effort": b.get("reasoning_effort"), "tools": len(b.get("tools") or []), "messages": len(b.get("messages") or []),
                     "body_sha": body_sha(b), "body_bytes": len(json.dumps(b))})
    if bodies["R4-s1"].get("messages") != bodies["R4-s2"].get("messages"):
        bad.append("R4-s1 and R4-s2 do not share their messages")
    return {"plan": "confirm0213", "date": DATE, "fields": dict(STANDARD), "main": list(REQS), "fallback": list(FALLBACK_REQS),
            "requests": reqs}, bad


def cmd_plan(a):
    work = Path(a.out).parent / "plan-work"
    try:
        p, bad = make_plan(work)
    except Exception as e:  # noqa: BLE001
        p, bad = None, [f"the bodies could not be built: {type(e).__name__}: {e}"[:300]]
    shutil.rmtree(work, ignore_errors=True)
    if p is not None and not bad:
        Path(a.out).write_text(json.dumps(p, indent=1) + "\n")
        line = (f"PLAN OK: {len(REQS)} seeded requests ({', '.join(f'{r['name']} {r['max_tokens']}' for r in p['requests'])}; "
                f"fallback {', '.join(FALLBACK_REQS)}), the standard sampling, no nonce, plan sha {sha(a.out, 12)}")
    else:
        line = "PLAN FAILED: " + "; ".join(bad)
    print(line)
    gate(a, "FAIL" if bad else "PASS", line[:300])
    return 1 if bad else 0


# ================================================================================================ the engine log
def parse_runs(text):
    """[run]: each 'strata serve: prompt ...' line = one engine run, with the stats lines after it (until the next run) and
    the 'strata decode timing:' line printed before it (the decode's end comes before the request's stats)"""
    runs, pend = [], None
    for line in text.splitlines():
        m = R_TIMING.search(line)
        if m:
            pend = dict(zip(TIMING_KEYS, (float(x) for x in m.groups())))
            continue
        m = R_PROMPT.search(line)
        if m:
            g = m.groups()
            runs.append({"prompt": int(g[0]), "reused": int(g[1]), "read": int(g[2]), "read_ms": int(g[3]), "gen": int(g[4]),
                         "gen_ms": int(g[5]), "acc": int(g[6]), "dr": int(g[7]), "ckpt": int(g[8]), "cancelled": bool(g[9]),
                         "win": int(g[10]), "dpw": float(g[11]), "timing": pend})
            pend = None
            continue
        if not runs:
            continue
        r = runs[-1]
        m = R_FETCH.search(line)
        if m:
            r["adm"] = int(m.group(1))
        m = R_HIT.search(line)
        if m:
            r["hits"], r["look"] = int(m.group(1)), int(m.group(2))
        m = R_C1.search(line)
        if m:
            r["c1ent"], r["c1lau"], r["c1host"], r["c1wait"] = (int(x) for x in m.groups())
    return runs


def load_start(o, tag):
    """{"recs": {name: rec}, "runs": {name: [run]}, "why": {name: reason not usable}} of OUTDIR/req/TAG"""
    d = Path(o) / "req" / tag
    recs = {r.get("name"): r for r in read_jsonl(d / "rec.jsonl")}
    eng = (d / "engine.out").read_bytes() if (d / "engine.out").exists() else b""
    runs, why = {}, {}
    for n, r in recs.items():
        off = r.get("eng_off")
        rr = parse_runs(eng[off[0]:off[1]].decode("utf-8", "replace")) if off and off[1] >= off[0] >= 0 else []
        runs[n] = rr
        if r.get("error") or r.get("finish") not in OK_FINISH:
            why[n] = f"finish {r.get('finish')}{', ' + str(r.get('error'))[:80] if r.get('error') else ''}"
        elif r.get("ids") is None:
            why[n] = "no ids"
        elif not rr:
            why[n] = "no engine run in its slice"
        elif any(x["cancelled"] for x in rr):
            why[n] = "a cancelled engine run"
        elif any(x["win"] > 0 and x["timing"] is None for x in rr):
            why[n] = "an engine run without its decode-timing line"
    return {"recs": recs, "runs": runs, "why": why}


def start_gates(g, tag):
    """(fails, voids): the start's FAIL gates of each kind"""
    f = [f"{k}_{tag}" for k in START_FAIL if gs(g, f"{k}_{tag}") == "FAIL"]
    v = [f"{k}_{tag}" for k in START_VOID if gs(g, f"{k}_{tag}") == "FAIL"]
    return f, v


class Gap:
    """everything decide needs from OUTDIR: gates, which starts ran and are clean, their usable requests"""
    def __init__(self, o):
        self.o = Path(o)
        self.g = read_gates(o)
        self.ran = [t for t in TAGS if (self.o / "req" / t).is_dir() or gs(self.g, f"start_{t}")]
        self.st = {t: load_start(o, t) for t in self.ran}
        self.fails, self.voids, self.clean = {}, {}, []
        for t in self.ran:
            f, v = start_gates(self.g, t)
            if not gs(self.g, f"env_{t}"):
                v = v + [f"env_{t} (not written: the chain never checked the engine)"]
            self.fails[t], self.voids[t] = f, v
            if not f and not v:
                self.clean.append(t)

    def usable(self, t, q):
        s = self.st.get(t)
        return t in self.clean and s is not None and q in s["recs"] and q not in s["why"]

    def ids(self, t, q):
        r = self.st[t]["recs"][q]
        return (r.get("prompt_tokens"), tuple(r["ids"]))

    def work(self, t, q):
        return tuple((x["gen"], x["win"], x["dr"], x["acc"]) for x in self.st[t]["runs"][q])

    def tab(self, tags, q):
        return {t: self.ids(t, q) for t in tags if self.usable(t, q)}


def first_diff(a, b):
    if a[0] != b[0]:
        return f"prompt tokens {a[0]} vs {b[0]}"
    k = next((i for i, (x, y) in enumerate(zip(a[1], b[1])) if x != y), min(len(a[1]), len(b[1])))
    return f"ids differ from position {k} ({len(a[1])} vs {len(b[1])} ids)"


def self_status(tab):
    if len(tab) < 2:
        return "UNKNOWN", f"{len(tab)} usable start(s)"
    vals = list(tab.items())
    for t, v in vals[1:]:
        if v != vals[0][1]:
            return "NOT REPRODUCIBLE", f"{vals[0][0]} vs {t}: {first_diff(vals[0][1], v)}"
    return "REPRODUCIBLE", f"{len(tab)} starts ({', '.join(tab)})"


def same_as(ref_status, ref, tab):
    if ref_status != "REPRODUCIBLE" or not tab:
        return "UNKNOWN", ("no usable start" if not tab else "the reference does not reproduce itself")
    v0 = next(iter(ref.values()))
    for t, v in tab.items():
        if v != v0:
            return "DIFFERS", f"{t}: {first_diff(v0, v)}"
    return "SAME", f"{len(tab)} start(s) ({', '.join(tab)})"


def identity(gp, q, ref_tags, cand_tags):
    """the (a) / (d) reading of one request: (self, same, work identical, details)"""
    rt, ct = gp.tab(ref_tags, q), gp.tab(cand_tags, q)
    s, sw = self_status(rt)
    p, pw = same_as(s, rt, ct)
    works = {gp.work(t, q) for t in list(rt) + list(ct)}
    wi = (len(works) == 1) if rt and ct else None
    return {"self": s, "self_why": sw, "same": p, "same_why": pw, "work": wi}


# ================================================================================================ the matched-work fit
def features(r):
    """[1 + drafts per window, CPU misses per window / 100, CUDA1 entries per window / 100, context / 10,000] or None"""
    if r.get("win", 0) < MIN_WIN or "hits" not in r or "c1ent" not in r:
        return None
    w = r["win"]
    return [1 + r["dpw"], (r["look"] - r["hits"]) / w / 100, r["c1ent"] / w / 100, (r["prompt"] + r["gen"] / 2) / 10000]


def gate_b_runs(gate_dir=GATE):
    """[(key, run)] of the baseline gate's stored B screen runs; key = ("g", workload). A record's engine runs are found as
    the hunt grouped them (a run whose prompt is mostly reused with <= 32 read tokens continues the request before it: the
    screen's prompts carry a nonce, so no other run reuses one); a file whose groups do not match its records is skipped"""
    out, skipped = [], []
    sp = Path(gate_dir) / "speed"
    for k in "123":
        for s in "nar":
            jl, el = sp / f"B{k}{s}.jsonl", sp / f"B{k}{s}.englog"
            if not jl.exists() or not el.exists():
                skipped.append(f"B{k}{s} missing")
                continue
            recs = read_jsonl(jl)
            groups = []
            for r in parse_runs(el.read_text(errors="replace")):
                if groups and r["reused"] > 0 and r["read"] <= 32:
                    groups[-1].append(r)
                else:
                    groups.append([r])
            if len(groups) != len(recs):
                skipped.append(f"B{k}{s} {len(groups)} groups vs {len(recs)} records")
                continue
            for rec, gr_ in zip(recs, groups):
                out += [(("g", rec["id"]), r) for r in gr_]
    return out, skipped


class Fit:
    """least squares of ms per window on B's runs: a fixed effect per key + the 4 slopes of features()"""
    def __init__(self, rows):
        import numpy as np
        rows = [(k, r) for k, r in rows if features(r) is not None]
        self.keys = sorted({k for k, _ in rows})
        self.n = len(rows)
        if not rows:
            self.coef, self.sd = None, None
            return
        X = np.array([[1.0 if k == kk else 0.0 for kk in self.keys] + features(r) for k, r in rows])
        y = np.array([r["gen_ms"] / r["win"] for _, r in rows])
        self.coef, *_ = np.linalg.lstsq(X, y, rcond=None)
        res = y - X @ self.coef
        dof = max(1, len(rows) - np.linalg.matrix_rank(X))
        self.sd = float(math.sqrt(float(res @ res) / dof))
        self.slopes = [float(x) for x in self.coef[len(self.keys):]]

    def pred(self, key, r):
        f = features(r)
        if self.coef is None or f is None or key not in self.keys:
            return None
        i = self.keys.index(key)
        return float(self.coef[i] + sum(c * x for c, x in zip(self.coef[len(self.keys):], f)))


def fit_for(gp, b_tags, gate_dir=GATE):
    rows, skipped = gate_b_runs(gate_dir)
    for t in b_tags:
        for q in REQS:
            if gp.usable(t, q):
                rows += [(("c", q), r) for r in gp.st[t]["runs"][q]]
    return Fit(rows), skipped


def matched(gp, fit, t, q):
    """the matched-work index of request q on start t: predicted ms / measured ms over its runs with >= 30 windows"""
    rr = [r for r in gp.st[t]["runs"][q] if r["win"] >= MIN_WIN]
    if not rr:
        return None
    pr = [fit.pred(("c", q), r) for r in rr]
    if any(p is None for p in pr):
        return None
    return sum(p * r["win"] for p, r in zip(pr, rr)) / sum(r["gen_ms"] for r in rr)


def rate(gp, t, q):
    rr = gp.st[t]["runs"][q]
    ms = sum(r["gen_ms"] for r in rr)
    return 1000.0 * sum(r["gen"] for r in rr) / ms if ms > 0 else None


# ================================================================================================ the comparisons
def compare(gp, fit, ref_tags, cand_tags, min_starts, labels=("B", "P")):
    """{"rows": {q: row}, "overall": row}: (b)'s / (c)'s arithmetic, d = cand / ref - 1. A request (the overall) is decided
    only with >= MIN_STARTS usable (complete) starts on each arm; else its row names the short arm(s) ("P 2 of 3")"""
    rows, stat = {}, {}
    for q in REQS:
        rt, ct = gp.tab(ref_tags, q), gp.tab(cand_tags, q)
        exact = len(rt) >= 2 and len(ct) >= 2 and len(set(rt.values()) | set(ct.values())) == 1
        mode = "exact" if exact else "matched"
        vals = {}
        for t in list(rt) + list(ct):
            v = rate(gp, t, q) if exact else matched(gp, fit, t, q)
            if v is not None and v > 0:
                vals[t] = v
                stat[(t, q)] = v
        vr = [vals[t] for t in ref_tags if t in vals]
        vc = [vals[t] for t in cand_tags if t in vals]
        row = {"mode": mode, "n_ref": len(vr), "n_cand": len(vc), "need": min_starts, "vals": vals,
               "short": [f"{lab} {n} of {min_starts} starts" for lab, n in zip(labels, (len(vr), len(vc))) if n < min_starts]}
        if not row["short"]:
            row.update(d=gm(vc) / gm(vr) - 1, noise=max(spread(vr), spread(vc)), ref=gm(vr), cand=gm(vc),
                       spread_ref=spread(vr), spread_cand=spread(vc))
        rows[q] = row
    comp = {t: gm(stat[(t, q)] for q in REQS) for t in list(ref_tags) + list(cand_tags)
            if all((t, q) in stat for q in REQS)}
        # (each request keeps one statistic - exact or matched - on every start, so the ratio of the arm means is the
        # geometric mean of the per-request ratios)
    gr_ = [comp[t] for t in ref_tags if t in comp]
    gc = [comp[t] for t in cand_tags if t in comp]
    ov = {"n_ref": len(gr_), "n_cand": len(gc), "need": min_starts, "complete": sorted(comp),
          "short": [f"{lab} {n} of {min_starts} complete starts" for lab, n in zip(labels, (len(gr_), len(gc))) if n < min_starts]}
    if not ov["short"]:
        ov.update(d=gm(gc) / gm(gr_) - 1, noise=max(spread(gr_), spread(gc)))
    return {"rows": rows, "overall": ov}


def split(gp, tags, reqs):
    """window-weighted mean ms per window of each timing part over the runs of TAGS x REQS (None without runs)"""
    acc, w = {k: 0.0 for k in SPLIT_PARTS}, 0
    for t in tags:
        for q in reqs:
            if not gp.usable(t, q):
                continue
            for r in gp.st[t]["runs"][q]:
                tm = r.get("timing")
                if not tm or r["win"] <= 0:
                    continue
                for k in SPLIT_PARTS:
                    acc[k] += tm[k] * r["win"]
                w += r["win"]
    return {k: v / w for k, v in acc.items()} if w else None


def split_line(a, b):
    if not a or not b:
        return "no runs"
    return ", ".join(f"{k} {b[k] - a[k]:+.3f}" for k in SPLIT_PARTS)


# ================================================================================================ before the gap
def gateref(gate_dir, sha_now, head_now, no_sha=False):
    """(ok, line): the baseline gate stands for this build (see the docstring)"""
    d = Path(gate_dir)
    bad = []
    rd = lambda n: (d / n).read_text(errors="replace") if (d / n).exists() else ""   # noqa: E731
    res = rd("result.txt").splitlines()
    if not res or not res[0].startswith("DONE"):
        bad.append(f"its result.txt does not start DONE ({(res[0] if res else 'missing')[:80]})")
    v = rd("verdict.txt").splitlines()
    if len(v) < 2 or not v[1].startswith("DECODE "):
        bad.append("its verdict.txt has no DECODE line")
    if f"(engine-r23p0213 {P_SHA}" not in rd("decision.txt"):
        bad.append(f"its decision.txt does not name engine-r23p0213 {P_SHA}")
    summ = rd("summary.txt")
    if f"files, engines (B {B_SHA}, P {P_SHA}, x28h {X28_SHA}" not in summ:
        bad.append("its summary.txt does not record B / P / x28h as this gap's engines")
    m = re.search(r"gate build_x PASS engine-r23p0213 ([0-9a-f]{12}) = .*?\(branch r23-port0213 ([0-9a-f]{40})\)", summ)
    if not m:
        bad.append("its summary.txt has no build_x line with the port's head")
    else:
        if m.group(1) != P_SHA or sha_now != P_SHA:
            bad.append(f"engine-r23p0213 is {sha_now} now, the gate measured {m.group(1)} (want {P_SHA})")
        if head_now != m.group(2):
            bad.append(f"strata-r23p0213 is at {(head_now or '?')[:12]} now, the gate at {m.group(2)[:12]}")
    for n in ("B.json", "P.json", "X28U.json", "PH.json", "manifest.json"):
        if not (d / "configs" / n).exists():
            bad.append(f"its configs/{n} is missing")
    if not bad:
        p = mk13().problems(d / "configs", no_sha)
        if p:
            bad.append("make_configs0213.py check on the gate's configs: " + "; ".join(p)[:300])
    rows, skipped = gate_b_runs(d)
    if skipped or len(rows) < 30:
        bad.append(f"its stored B screen runs (the matched-work fit): {len(rows)} runs; {'; '.join(skipped)}")
    dec = rd("decision.txt").splitlines()
    sd = next((x for x in dec if x.startswith("speed screen decode:")), "")
    line = (f"the baseline gate ({d.name}): {res[0][:60] if res else '?'}; {v[1] if len(v) > 1 else '?'}; engines B {B_SHA}, "
            f"P {P_SHA} at {head_now[:12] if head_now else '?'}, x28h {X28_SHA}; its configs are their recipes now and the "
            f"source configs unchanged (make_configs0213.py check){' [--no-sha]' if no_sha else ''}; {len(rows)} stored B runs "
            f"for the fit; its screen: {sd[:120]}" if not bad else "the baseline gate does not stand for this build: " + "; ".join(bad))
    return not bad, line


def cmd_gateref(a):
    ok, line = gateref(a.gatedir, a.sha, a.head, a.no_sha)
    print(("GATEREF OK: " if ok else "GATEREF FAILED: ") + line)
    gate(a, "PASS" if ok else "FAIL", line[:400])
    return 0 if ok else 1


def cmd_armenvx(a):
    """FX's arm check: switch_rules.py's armenv (arm B's rules: one engine, the fetch / debug keys as configured in the
    engine and its server.py, the parent's --config) with the binary's sha checked against x28h's f4c4f654fb24"""
    s = swr()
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
                env, argv, ppid = s.proc_env(d.name)
                penv, pargv, _ = s.proc_env(ppid)
                procs.append((d.name, env, s.sha256_file(d / "exe", 12), pargv, penv))
            except (OSError, ValueError, IndexError):
                continue
    bad = [x for x in s.armenv_problems(procs, cfg_path, cfg, "B") if "binary sha256" not in x]
    bad += [f"pid {pid}: binary sha256 {sh} is not {X28_SHA}" for pid, _, sh, _, _ in procs if sh != X28_SHA]
    for pid, env, sh, pargv, penv in procs:
        print(f"engine pid {pid}: binary {sh}, fetch keys {({k: env[k] for k in s.FETCH_KEYS if k in env}) or 'none'}")
    line = (f"ARM ENV OK (FX): 1 engine, binary {X28_SHA}, the fetch / debug keys as configured in the engine and its server, "
            "the parent server.py names the config" if not bad else "ARM ENV FAILED (FX) - this start is not the arm: " + "; ".join(bad))
    print(line)
    gate(a, "PASS" if not bad else "FAIL", line[:300])
    return 0 if not bad else 1


def cmd_fetchoff(a):
    t = Path(a.englog).read_text(errors="replace") if Path(a.englog).exists() else ""
    n = len(FETCH_ON2.findall(t))
    line = f"{Path(a.englog).name}: {n} 'STRATA_ADAPT_FETCH=2' start line(s) (fetch off as configured: 0 wanted)"
    print(f"{line} -> {'PASS' if n == 0 and t else 'FAIL'}")
    gate(a, "PASS" if n == 0 and t else "FAIL", line if t else "no engine-log slice")
    return 0


def bself(o):
    """(rc, line): after the main six - 0 B reproduces itself on every LONG request, 10 it does not on one, 11 unknown"""
    gp = Gap(o)
    st = {q: self_status(gp.tab(B_MAIN, q)) for q in LONG}
    txt = "; ".join(f"{q} {s.lower()} ({w})" for q, (s, w) in st.items())
    if any(s == "NOT REPRODUCIBLE" for s, _ in st.values()):
        return 10, "B does NOT reproduce itself at long context: " + txt
    if all(s == "REPRODUCIBLE" for s, _ in st.values()):
        return 0, "B reproduces itself at long context: " + txt
    return 11, "B's long-context reproducibility is unknown (too few usable B starts): " + txt


def cmd_bself(a):
    rc, line = bself(a.outdir)
    print(line)
    with open(Path(a.outdir) / "gates.txt", "a") as f:
        f.write(f"bself INFO {line[:400]}\n")
    return rc


def rules_text():
    shas = "\n".join(f"  {p.relative_to(WS) if str(p).startswith(str(WS)) else p} {sha(p, 16) if p.exists() else 'MISSING'}"
                     for p in RULE_FILES)
    return (__doc__.strip() + "\n\nThe files this gap runs, imports or reads (sha256, first 16 hex, at the freeze; this file's "
            "own sha covers its code, not only this text):\n" + shas + "\n")


def cmd_rules(a):
    t = rules_text()
    Path(a.out).write_text(t)
    print(f"rules frozen: {a.out} sha {hashlib.sha256(t.encode()).hexdigest()[:12]}")
    return 0


def changed_files(o):
    """[file] whose sha256 now differs from the freeze in OUTDIR/rules.txt"""
    p = Path(o) / "rules.txt"
    out = []
    if not p.exists():
        return ["rules.txt missing"]
    for line in p.read_text(errors="replace").split("own sha covers its code, not only this text):", 1)[-1].splitlines():
        m = re.match(r"^  (\S+) ([0-9a-f]{16}|MISSING)$", line)
        if not m:
            continue
        f = Path(m.group(1)) if m.group(1).startswith("/") else WS / m.group(1)
        now = sha(f, 16) if f.exists() else "MISSING"
        if now != m.group(2):
            out.append(f"{m.group(1)} ({m.group(2)} at the freeze, {now} now)")
    return out


# ================================================================================================ the decision
def fmt_row(q, r):
    if "d" not in r:
        return f"{q} NOT DECIDED ({', '.join(r['short'])}, {r['mode']})"
    return f"{q} {pct(r['d'])} (noise {100 * r['noise']:.2f} %, {r['mode']}, {r['n_ref']} v {r['n_cand']})"


MIN_B = 3           # (b): the gate's rule - fewer than 3 complete passes = NOT DECIDED
MIN_INFO = 2        # (c) and the other INFO comparisons
N_COMP = 7          # (b)'s comparisons: 6 requests + the overall
FAR_TXT = ("with no real change this rule names a REAL LOSS on one of its 7 comparisons in ~12-15 % of 3-v-3 gaps (the 11-10 "
           "review's simulation; one comparison alone ~2.4 %): read a small one with its size")


def decide(o, gate_dir=GATE, swdir=SWO):
    gp = Gap(o)
    g = gp.g
    o = Path(o)
    stopped = any(gs(g, k) for k in STOP_KEYS) or gs(g, "kcheck_after") == "FAIL"
    prio = gs(g, "priority") == "FAIL"
    flags, info = [], []
    for t in gp.ran:
        if gp.fails[t]:
            flags.append(f"start {t} left out (its evidence FAILED: {', '.join(gp.fails[t])} - {g[gp.fails[t][0]][1][:140]})")
        if gp.voids[t]:
            info.append(f"start {t} left out ({', '.join(gp.voids[t])})")
        for q, w in gp.st[t]["why"].items():
            if t in gp.clean:
                info.append(f"{t} {q} not usable: {w}")
    ch = changed_files(o)
    if ch:
        flags.append("files changed after the freeze: " + "; ".join(ch)[:400])
    fit, skipped = fit_for(gp, [t for t in B_MAIN if t in gp.clean], gate_dir)
    if skipped:
        info.append(f"the matched-work fit skipped stored gate files: {'; '.join(skipped)}")
    info.append(f"the matched-work fit (B only): {fit.n} runs, residual sd {fit.sd if fit.sd is None else round(fit.sd, 3)} ms "
                f"per window, slopes {[round(x, 3) for x in getattr(fit, 'slopes', [])]} (columns, CPU misses/100, CUDA1 "
                "entries/100, context/10K)")
    # ---- (a) identity
    P_ALL = ("P2", "P3", "P6", "P8")
    idt = {q: identity(gp, q, B_MAIN, P_MAIN) for q in REQS}
    pxi = {}
    for q in REQS:
        pt, xt = gp.tab(P_ALL, q), gp.tab(("PX7", "PX9"), q)
        if not pt:
            pxi[q] = ("UNKNOWN", "no usable P start")
        elif len(set(pt.values())) > 1:
            pxi[q] = ("UNKNOWN", "P's own starts differ")
        else:
            pxi[q] = same_as("REPRODUCIBLE", pt, xt)
        if pxi[q][0] == "DIFFERS":
            flags.append(f"P-x's outputs differ from P's on {q} ({pxi[q][1]}): STRATA_NO_IQ4XS512 / STRATA_DISPATCH_STATS is not "
                         "output-neutral here")
    lg = [idt[q] for q in LONG]
    nr = [q for q in LONG if idt[q]["self"] == "NOT REPRODUCIBLE"]
    if nr:
        icls = "B NOT REPRODUCIBLE AT LONG CONTEXT"
        iwhy = "; ".join(f"{q}: {idt[q]['self_why']}" for q in nr)
    elif all(x["self"] == "REPRODUCIBLE" and x["same"] == "SAME" and x["work"] for x in lg):
        icls = "ACCEPTANCE IDENTICAL AT LONG CONTEXT"
        iwhy = ("B reproduced itself and P = B (ids, windows, drafts, accepts) on the three seeded long-context requests "
                + ", ".join(LONG) + ": on them acceptance is identical between the builds, so the gate's R1 / R4 per-workload "
                "decode gaps are what acceptance sampling gives, not a build difference in acceptance (three requests, not "
                "every long prompt)")
    elif all(x["self"] == "REPRODUCIBLE" and x["same"] == "SAME" for x in lg):
        icls = "OUTPUTS IDENTICAL AT LONG CONTEXT, WORK NOT"
        iwhy = "the windows / drafts / accepts differ on " + ", ".join(q for q in LONG if not idt[q]["work"])
    elif all(x["self"] == "REPRODUCIBLE" for x in lg) and any(x["same"] == "DIFFERS" for x in lg):
        icls = "P DIFFERS FROM B AT LONG CONTEXT"
        iwhy = "; ".join(f"{q}: {idt[q]['same_why']}" for q in LONG if idt[q]["same"] == "DIFFERS")
        flags.append(f"{icls}: {iwhy} - the gate's R1 / R4 flags are not shown to be sampling alone")
    else:
        icls = "NOT DECIDED"
        iwhy = "; ".join(f"{q}: B {idt[q]['self'].lower()} ({idt[q]['self_why']}), P {idt[q]['same'].lower()}" for q in LONG)
    fb = None
    if any(t in gp.ran for t in FBK):
        FXT, FPT = ("FX1", "FX3"), ("FP2", "FP4")
        fb = {q: identity(gp, q, FXT, FPT) for q in FALLBACK_REQS}
        fl = list(fb.values())
        if all(x["self"] == "REPRODUCIBLE" and x["same"] == "SAME" and x["work"] for x in fl):
            fcls = "ACCEPTANCE IDENTICAL ON THE FETCH-OFF FORMS"
            fwhy = ("FX (P028x's CLI reference engine-r22p028x, x28h + U, fetch off - not the daily's engine-r23afetch) "
                    "reproduced itself and FP = FX (ids, windows, drafts, accepts) on " + ", ".join(FALLBACK_REQS)
                    + ": with the fetch / PCIe-share timing out of the way the port's outputs and acceptance on these three "
                    "requests equal P028x's; the served form's B-to-B differences are consistent with that timing, the gate's "
                    "R1 / R4 gaps with sampling noise")
        elif any(x["self"] == "NOT REPRODUCIBLE" for x in fl):
            fcls = "FX NOT REPRODUCIBLE EITHER"
            fwhy = "; ".join(f"{q}: {fb[q]['self_why']}" for q in FALLBACK_REQS if fb[q]["self"] == "NOT REPRODUCIBLE")
        elif all(x["self"] == "REPRODUCIBLE" for x in fl) and any(x["same"] == "DIFFERS" for x in fl):
            fcls = "FP DIFFERS FROM FX ON THE FETCH-OFF FORMS"
            fwhy = "; ".join(f"{q}: {fb[q]['same_why']}" for q in FALLBACK_REQS if fb[q]["same"] == "DIFFERS")
            flags.append(f"{fcls}: {fwhy}")
        elif all(x["self"] == "REPRODUCIBLE" and x["same"] == "SAME" for x in fl):
            fcls = "OUTPUTS IDENTICAL ON THE FETCH-OFF FORMS, WORK NOT"
            fwhy = "the windows / drafts / accepts differ on " + ", ".join(q for q in FALLBACK_REQS if not fb[q]["work"])
        else:
            fcls = "THE FALLBACK NOT DECIDED"
            fwhy = "; ".join(f"{q}: FX {fb[q]['self'].lower()} ({fb[q]['self_why']}), FP {fb[q]['same'].lower()}" for q in FALLBACK_REQS)
        if icls == "B NOT REPRODUCIBLE AT LONG CONTEXT":
            icls, iwhy = f"{icls} IN THE SERVED FORM; {fcls}", f"served: {iwhy}; fetch-off: {fwhy}"
        else:
            info.append(f"the fallback ran although (a) reads {icls}: {fcls} ({fwhy})")
    elif icls == "B NOT REPRODUCIBLE AT LONG CONTEXT":
        icls, iwhy = f"{icls} IN THE SERVED FORM; THE FALLBACK DID NOT RUN", iwhy + f"; {gs(g, 'skip_fallback') and g['skip_fallback'][1] or 'no fallback start ran'}"
    id_line = f"IDENTITY (confirmation, {DATE}): {icls} - {iwhy}"
    # ---- (b) decode
    cb = compare(gp, fit, B_MAIN, P_MAIN, MIN_B)
    rows, ov = cb["rows"], cb["overall"]
    losses = [q for q in REQS if "d" in rows[q] and rows[q]["d"] < -rows[q]["noise"] - EPS]
    undec = [q for q in REQS if "d" not in rows[q]]
    ov_loss = "d" in ov and ov["d"] < -ov["noise"] - EPS
    ovtxt = (f"P {pct(ov['d'])} vs B overall on the {len(REQS)} seeded requests (noise {100 * ov['noise']:.2f} % = the larger "
             f"arm's spread over its starts, {ov['n_ref']} v {ov['n_cand']} complete)" if "d" in ov else
             f"the overall NOT DECIDED ({', '.join(ov['short'])})")
    per = "; ".join(fmt_row(q, rows[q]) for q in REQS)
    if stopped:
        dcls = "NOT DECIDED (stopped: a kernel error)"
    elif ov_loss or losses:
        dcls = "REAL LOSS (" + ", ".join(([f"overall {pct(ov['d'])} beyond {100 * ov['noise']:.2f} %"] if ov_loss else [])
                                         + [f"{q} {pct(rows[q]['d'])} beyond {100 * rows[q]['noise']:.2f} % [{rows[q]['mode']}]"
                                            for q in losses]) + ")"
    elif undec or "d" not in ov:
        dcls = "NOT DECIDED (" + "; ".join([f"{q}: {', '.join(rows[q]['short'])}" for q in undec]
                                          + ([] if "d" in ov else [f"the overall: {', '.join(ov['short'])}"])) + ")"
    else:
        dcls = "WITHIN NOISE"
    modes = {q: rows[q]["mode"] for q in REQS}
    mtxt = ("every request EXACT (identical outputs on every start): judged on seeded engine decode time" if all(
        m == "exact" for m in modes.values()) else "EXACT: " + ", ".join(q for q in REQS if modes[q] == "exact") + "; MATCHED "
            "(outputs differ, judged on ms per window at matched work): " + ", ".join(q for q in REQS if modes[q] == "matched"))
    dec_line = (f"DECODE (confirmation, {DATE}): {dcls} - {ovtxt}; per request: {per}; {mtxt}; {N_COMP} comparisons, "
                f"{MIN_B} starts an arm needed - {FAR_TXT}; identity: {icls}")
    if prio:
        flags.append(f"the priority rule stopped the gap ({g['priority'][1][:160]}): judged on what ran")
    # ---- (c) P-x vs P
    cx = compare(gp, fit, C_P, C_PX, MIN_INFO, ("P", "P-x"))
    xo = cx["overall"]
    if "d" not in xo:
        xcls = f"NOT DECIDED ({', '.join(xo['short'])} among {', '.join(C_P + C_PX)})"
    else:
        vs = f"{xo['n_ref']}-v-{xo['n_cand']} noise of {100 * xo['noise']:.2f} %"
        if xo["d"] > xo["noise"] + EPS:
            xcls = (f"FASTER beyond noise: P-x {pct(xo['d'])} vs P beyond a {vs} (weak evidence: at 2 v 2 the rule says this in "
                    "~11 % of gaps with no change) - a candidate switch arm (STRATA_NO_IQ4XS512=1 / STRATA_DISPATCH_STATS=0) "
                    "for Qwen4's day one (HUNT-1110 section 6); Karl decides")
        elif xo["d"] < -xo["noise"] - EPS:
            xcls = f"SLOWER beyond noise: P-x {pct(xo['d'])} vs P beyond a {vs} (weak evidence); no pin"
        else:
            xcls = f"WITHIN NOISE: P-x {pct(xo['d'])} vs P within a {vs}; no pin follows"
    px_line = (f"P-x (confirmation, {DATE}, INFO): STRATA_NO_IQ4XS512=1 + STRATA_DISPATCH_STATS=0 vs P ({', '.join(C_PX)} vs "
               f"{', '.join(C_P)}): {xcls}; per request: " + "; ".join(fmt_row(q, cx["rows"][q]) for q in REQS))
    cxb = compare(gp, fit, B_MAIN, ("PX7", "PX9"), MIN_INFO, ("B", "P-x"))
    info.append("P-x vs B (INFO; B1 B4 B5 against PX7 PX9): " + (f"{pct(cxb['overall']['d'])} (noise "
                f"{100 * cxb['overall']['noise']:.2f} %)" if "d" in cxb["overall"] else "not decided") + "; "
                + "; ".join(fmt_row(q, cxb["rows"][q]) for q in REQS))
    # ---- INFO: the timing split, identity per request, anchors, PCIe, the gate's lines
    ex = [q for q in REQS if modes[q] == "exact"]
    sb, sp_ = split(gp, B_MAIN, ex), split(gp, P_MAIN, ex)
    info.append(f"the decode timing split, P - B, ms per window (window-weighted over the EXACT requests {', '.join(ex) or 'none'}): "
                + split_line(sb, sp_) + (f" (B {sb['ms/window']:.3f} ms per window)" if sb else ""))
    for q in ex:
        info.append(f"  split {q}: " + split_line(split(gp, B_MAIN, [q]), split(gp, P_MAIN, [q])))
    exx = [q for q in REQS if cx["rows"][q]["mode"] == "exact"]
    info.append(f"the decode timing split, P-x - P (PX7 PX9 vs P6 P8; EXACT requests {', '.join(exx) or 'none'}): "
                + split_line(split(gp, C_P, exx), split(gp, C_PX, exx)))
    for q in REQS:
        x = idt[q]
        info.append(f"identity {q}: B {x['self'].lower()} ({x['self_why']}); P vs B {x['same'].lower()} ({x['same_why']}); work "
                    f"identical {x['work']}; P-x vs P {pxi[q][0].lower()} ({pxi[q][1]})")
    if fb:
        for q, x in fb.items():
            info.append(f"fallback identity {q}: FX {x['self'].lower()} ({x['self_why']}); FP vs FX {x['same'].lower()} "
                        f"({x['same_why']}); work identical {x['work']}")
        cf = compare(gp, fit, ("FX1", "FX3"), ("FP2", "FP4"), MIN_INFO, ("FX", "FP"))
        info.append("the fallback's timing (INFO, FP vs FX): " + "; ".join(fmt_row(q, cf["rows"][q]) for q in FALLBACK_REQS))
    for q in ("think-s1", "code-s1"):
        bt = gp.tab(B_MAIN, q)
        out = []
        for arm in ("B1", "P"):
            st = {r["name"]: r for r in read_jsonl(Path(swdir) / "c2" / arm / "c2.jsonl")}.get(q)
            if not st or st.get("ids") is None or not bt:
                out.append(f"C2 {arm}: not compared")
                continue
            out.append(f"C2 {arm}: {'SAME' if (st.get('prompt_tokens'), tuple(st['ids'])) == next(iter(bt.values())) else 'DIFFERS'}")
        info.append(f"anchor {q} against the stored C2 (this gap's B ids): " + ", ".join(out))
    info.append("the settled PCIe share per start: " + ", ".join(f"{t} {g.get(f'pcie_{t}', ('', '-'))[1].split(': ')[-1][:12]}"
                                                                  for t in gp.ran))
    gd = (Path(gate_dir) / "decision.txt").read_text(errors="replace").splitlines() if (Path(gate_dir) / "decision.txt").exists() else []
    gsd = next((x for x in gd if x.startswith("speed screen decode:")), "(no line)")
    gpw = next((x for x in gd if x.startswith("per-workload no-loss")), "(no line)")
    info.append("THE GATE'S FLAGS UNDER THE AMENDMENT (INFO): the gate's per-workload decode flags (" + gpw[:200] + ") are "
                "judged here on seeded requests: R1-verify20k -> " + fmt_row("R1-s1", rows["R1-s1"]) + "; R4-agent33k -> "
                + fmt_row("R4-s1", rows["R4-s1"]) + ", " + fmt_row("R4-s2", rows["R4-s2"]) + "; the overall geomean rule "
                "stays as the gate ran it: " + gsd)
    for k, (s, det) in sorted(g.items()):
        if k.startswith(("skip_", "priority_override", "lock_sweep", "bself", "gapend")):
            info.append(f"{k}: {s} {det[:200]}")
    # ---- write
    res_line = f"{dec_line.split(' - ')[0]} | {icls}"
    text = [f"v0.2.13 DECODE CONFIRMATION GAP (work/r23/confirm-0213/gap-confirm0213.sh; rules confirm0213_rules.py): B = the "
            f"daily ({B_SHA}), P = the port ({P_SHA}), both with STRATA_DECODE_TIMING=1; P-x = P + STRATA_NO_IQ4XS512=1 + "
            "STRATA_DISPATCH_STATS=0; seeded requests, measurements only, nothing switches",
            f"AMENDMENT {DATE} (Karl): when the two arms give identical outputs (exact), judge on seeded requests; when outputs "
            "may differ, judge on time per decode window at matched work; the overall geomean rule stays",
            dec_line, id_line, px_line, "", "(b) per request (B1 B4 B5 vs P2 P3 P6):"]
    for q in REQS:
        r = rows[q]
        text.append(f"  {q:9s} {r['mode']:7s} " + (f"B {r['ref']:.4g} P {r['cand']:.4g} -> {pct(r['d'])} (noise "
                    f"{100 * r['noise']:.2f} %; spread B {100 * r['spread_ref']:.2f} %, P {100 * r['spread_cand']:.2f} %)"
                    + f" [{r['n_ref']} v {r['n_cand']} starts]" if "d" in r else f"NOT DECIDED ({', '.join(r['short'])})")
                    + "  [" + ", ".join(f"{t} {v:.4g}" for t, v in r["vals"].items()) + "]")
    text += [f"  overall: {ovtxt}",
             f"  HOW TO READ IT: {N_COMP} comparisons (6 requests + the overall), {MIN_B} starts an arm needed; {FAR_TXT}. A "
             "true -0.15 % on every request is named about 2 times in 3 (the same simulation).", ""]
    text += [f"FLAG {x}" for x in flags] + [f"(info) {x}" for x in info]
    text.append("Nothing switches (8080 stays the daily). This DECODE line is the recorded decode verdict of the v0.2.13 port "
                "(Karl 11-10: from this gap, not from the desk evidence alone).")
    (o / "decision.txt").write_text("\n".join(text) + "\n")
    (o / "verdict.txt").write_text(f"{dec_line}\n{id_line}\n{px_line}\n")
    (o / "result-line.txt").write_text(res_line + "\n")
    js = {"decode": dcls, "decode_line": dec_line, "identity": icls, "identity_line": id_line, "px": xcls, "px_line": px_line,
          "rows": {q: {k: v for k, v in r.items()} for q, r in rows.items()}, "overall": ov,
          "px_rows": cx["rows"], "px_overall": xo, "identity_rows": idt, "fallback_rows": fb, "flags": flags, "info": info,
          "clean": gp.clean, "ran": gp.ran}
    (o / "decision.json").write_text(json.dumps(js, indent=1, default=str) + "\n")
    return js


def cmd_decide(a):
    js = decide(a.outdir)
    if not a.quiet:
        print((Path(a.outdir) / "decision.txt").read_text())
    print(js["decode_line"][:300])
    return 0


# ================================================================================================ synthetic starts (tests)
SY = {  # name: (legs [(windows, generated)], ms per window, dpw)
    "think-s1": ([(364, 1024), (125, 494)], 16.5, 2.6), "code-s1": ([(140, 512)], 17.0, 2.9),
    "W3-s1": ([(560, 2048)], 21.0, 3.1), "R1-s1": ([(946, 3072), (95, 501)], 20.5, 3.0),
    "R4-s1": ([(81, 287)], 23.3, 3.8), "R4-s2": ([(95, 330)], 23.3, 3.7)}


def synth(out, tag, set_, opt):
    """a synthetic start's rec.jsonl / engine.out / server.out in the real formats. opt: {"slow": {arm: factor},
    "diff": {(tag-or-arm, name)}, "work": {(tag-or-arm, name)}, "jitter": float, "missing": {(tag, name)}}"""
    arm = arm_of(tag)
    d = Path(out)
    d.mkdir(parents=True, exist_ok=True)
    names = list(FALLBACK_REQS) if set_ == "fallback" else list(REQS)
    eng, recs = [], []
    pos = 0
    f_arm = opt.get("slow", {}).get(arm, 1.0)
    for n in names:
        if (tag, n) in opt.get("missing", set()):
            continue
        salt = (f"x{tag}" if (tag, n) in opt.get("diff", set()) else f"x{arm}" if (arm, n) in opt.get("diff", set()) else "")
        wsalt = (tag, n) in opt.get("work", set()) or (arm, n) in opt.get("work", set())
        legs, msw, dpw = SY[n]
        rnd = random.Random(f"{tag}:{n}")
        lines, ids = [], []
        for k, (w, gen) in enumerate(legs):
            if salt or wsalt:
                w = w + 3 + k
            j = 1 + opt.get("jitter", 0.0006) * (2 * rnd.random() - 1)
            ms = msw * f_arm * j
            dr = int(w * dpw)
            acc = gen - w
            lines.append(f"strata decode timing: {w} windows, avg T {1 + dpw:.2f}, {gen / w:.2f} tokens/window, {ms:.2f} ms/window = "
                         f"adapt wait 0.01 + verify {ms - 2.4:.2f} (GPU-reach wait {9.0 - (f_arm - 1) * 50:.2f} + per-layer host "
                         f"{ms - 11.4:.2f} [plan 0.10 actq 0.00 jobs 0.03 CPU {ms - 11.6 + (f_arm - 1) * 50:.2f}] + stage 0.01) + "
                         f"commit/emit 0.02 + draft 2.35 + adapt join 0.00 + other 0.02; per layer-window: CPU experts 8.10 (10.50 "
                         f"entries), VRAM hits 30.00, PCIe 3.70; 24.0 swaps/window")
            look = 1000 * w
            lines.append(f"strata serve: prompt {30000 if n.startswith('R') else 137} tokens = 0 reused + 137 read in 500 ms "
                         f"(274.0 tok/s), {gen} generated in {round(ms * w)} ms (160.0 tok/s), drafts accepted {acc} of {dr}, "
                         f"1 checkpoints, {w} windows, {dr / w:.2f} drafts per window")
            lines.append(f"strata serve: fetch: {40 * w} admissions in {w} windows (40.00 per window)")
            lines.append(f"strata serve: decode expert cache hit rate: 86.0% ({look - 140 * w} hits / {look} lookups); 1000 more read "
                         "by the GPU over PCIe or from another GPU (20.0% of all 2000 routed)")
            lines.append(f"strata serve: CUDA1: {300 * w} expert entries, {40 * w} active layer launches, 100.0 MiB returned (500.0 "
                         "MiB with full rows) in this request; host 50 ms staging+launching, 70 ms waiting for it in this request")
            seedv = 7100001 if n in ("think-s1", "code-s1") else (7400002 if n == "R4-s2" else 7400001)
            ir = random.Random(f"{n}:{seedv}:{salt}:{k}")       # (deterministic across processes: the mock's starts)
            ids += [ir.randrange(1 << 16) for _ in range(gen)]
        if tag == opt.get("pcie_tag"):
            lines.insert(0, "strata serve: PCIe share: the CPU pool takes 46 us per missed expert -> pcie_frac 0.40 (was 0.55)")
        blob = "\n".join(lines) + "\n"
        e0 = pos
        eng.append(blob)
        pos += len(blob.encode())
        recs.append({"name": n, "seed": 0, "prompt_tokens": 30000 if n.startswith("R") else 137, "completion_tokens": len(ids),
                     "finish": "tool_calls" if n.startswith("R4") else "length", "error": None, "ids": ids,
                     "continuation": len(legs) > 1, "eng_off": [e0, pos], "srv_off": [0, 0]})
    (d / "engine.out").write_text("".join(eng))
    (d / "server.out").write_text("# synthetic\n")
    with open(d / "rec.jsonl", "w") as f:
        for r in recs:
            f.write(json.dumps(r) + "\n")
    return len(recs)


def cmd_synth(a):
    opt = json.loads(os.environ.get("C13_SYNTH", "{}") or "{}")
    opt = {k: (set(tuple(x) for x in v) if k in ("diff", "work", "missing") else v) for k, v in opt.items()}
    n = synth(a.outdir, a.tag, a.set, opt)
    print(f"synthetic start {a.tag} ({a.set}): {n} requests")
    return 0


# ================================================================================================ the selftest
def selftest(scratch):
    root = SCRATCH.resolve()
    base = Path(scratch).resolve()
    if not str(base).startswith(str(root) + os.sep):
        print(f"the selftest writes only under {root}")
        return 2
    shutil.rmtree(base, ignore_errors=True)
    base.mkdir(parents=True)
    fails, n = [], [0]

    def check(what, cond, detail=""):
        n[0] += 1
        print(f"{'ok  ' if cond else 'FAIL'} {what}" + ("" if cond else f"  [{str(detail)[:600]}]"), flush=True)
        if not cond:
            fails.append(what)

    # 1. the parser on stored logs
    t = (GATE / "speed/B1r.englog").read_text(errors="replace")
    rr = parse_runs(t)
    check("parser: the gate's B1r slice has 5 engine runs (R1 + its continuation, R2, R3, R4), each with its hit / CUDA1 line",
          len(rr) == 5 and all("hits" in r and "c1ent" in r for r in rr) and rr[0]["win"] == 946 and rr[1]["reused"] == 27310, rr[:2])
    dt = WS / "results/r23/decode-timing/gap-a/timing/Ostr.englog"
    if dt.exists():
        rr = parse_runs(dt.read_text(errors="replace"))
        check("parser: a stored STRATA_DECODE_TIMING log - every engine run carries its own timing line (the one printed before "
              "its stats), the parts sum to its ms per window", rr and all(r["timing"] and r["timing"]["windows"] == r["win"] for r in rr)
              and all(abs(r["timing"]["adapt wait"] + r["timing"]["verify"] + r["timing"]["commit/emit"] + r["timing"]["draft"]
                          + r["timing"]["adapt join"] + r["timing"]["other"] - r["timing"]["ms/window"]) < 0.05 for r in rr),
              [(r["win"], r["timing"]) for r in rr][:2])
    c2b = {r["name"]: r for r in read_jsonl(SWO / "c2/B1/c2.jsonl")}
    eng = (SWO / "c2/B1/engine.out").read_bytes()
    x = c2b["think-s1"]["eng_off"]
    rr = parse_runs(eng[x[0]:x[1]].decode())
    check("parser: the stored C2 think-s1 slice (its eng_off) = 2 engine runs (364 + 125 windows: the thinking and its "
          "continuation)", [r["win"] for r in rr] == [364, 125], [r["win"] for r in rr])
    # 2. the matched-work fit on the gate's stored B runs
    rows, skipped = gate_b_runs()
    fit = Fit(rows)
    gate_idx = []
    for k, r in rows:
        p = fit.pred(k, r)
        if p is not None:
            gate_idx.append(p * r["win"] / r["gen_ms"])
    check(f"fit: the gate's stored B runs ({len(rows)}, none skipped) fit with a residual sd below 0.30 ms per window (the "
          f"hunt's 0.08 on 22 ms; here {fit.sd and round(fit.sd, 3)}), the columns slope positive, the index of B's own runs "
          f"within 1 % of 1", not skipped and len(rows) >= 30 and fit.sd is not None and fit.sd < 0.30 and fit.slopes[0] > 0
          and all(abs(math.log(v)) < 0.01 for v in gate_idx), (skipped, fit.sd, fit.slopes, [round(v, 4) for v in gate_idx][:8]))
    # 3. the plan: abrun's and C2's own code, no nonce, the seed, the standard sampling
    p, bad = make_plan(base / "plan-work")
    bodies = build_bodies(base / "plan-work2")
    shutil.rmtree(base / "plan-work", ignore_errors=True)
    shutil.rmtree(base / "plan-work2", ignore_errors=True)
    b = {r["name"]: r for r in p["requests"]}
    c2p = json.loads(C2PLAN.read_text())
    c2r = {r["name"]: r for r in c2p["requests"]}
    check("plan: 6 requests, no problem, the bodies rebuilt the same (sha), the anchors = c2_client.py's own bodies of the stored "
          "C2 plan", not bad and len(p["requests"]) == 6 and all(body_sha(bodies[n]) == b[n]["body_sha"] for n in REQS)
          and bodies["think-s1"] == c2c().body_of(c2r["think-s1"], c2p["fields"]), bad)
    check("plan: R1 xhigh 4096, R4 medium 2048 with the 2 LDR tools, W3 medium 2048, the seeds, thinking on / off as C2 had it",
          bodies["R1-s1"].get("reasoning_effort") == "xhigh" and bodies["R1-s1"]["max_tokens"] == 4096
          and bodies["R4-s1"].get("reasoning_effort") == "medium" and len(bodies["R4-s1"]["tools"]) == 2
          and bodies["W3-s1"]["max_tokens"] == 2048 and [bodies[n]["seed"] for n in REQS] == [s for _, _, _, s in PLAN]
          and bodies["code-s1"]["chat_template_kwargs"]["enable_thinking"] is False
          and bodies["think-s1"]["chat_template_kwargs"]["enable_thinking"] is True,
          {n: (bodies[n].get("reasoning_effort"), bodies[n].get("max_tokens"), bodies[n].get("seed")) for n in REQS})
    nb = copy.deepcopy(bodies["W3-s1"])
    nb["messages"][0]["content"] = "[ab 0123456789ab]\n" + str(nb["messages"][0]["content"])
    check("plan: a body with abrun's nonce, another sampling or another seed is named", body_problems("W3-s1", nb, 7400001)
          and body_problems("x", dict(bodies["R1-s1"], temperature=0.6), 7400001) and body_problems("x", bodies["R1-s1"], 1))

    # 4. synthetic gaps
    def mkgap(name, opt, tags=MAIN + PXP, gates_extra=(), drop_gates=()):
        opt = dict({"jitter": 0.0}, **opt)     # (no timing jitter unless a scenario tests the noise term itself)
        o = base / name
        o.mkdir()
        (o / "rules.txt").write_text(rules_text())
        with open(o / "gates.txt", "w") as f:
            for t in tags:
                st = "fallback" if t in FBK else "main"
                synth(o / "req" / t, t, st, opt)
                for k in ("env", "fenv", "line"):
                    if f"{k}_{t}" not in drop_gates:
                        f.write(f"{k}_{t} PASS synthetic\n")
                f.write(f"start_{t} INFO {t} chain rc 0\n")
            for x in gates_extra:
                f.write(x + "\n")
        return o

    def run(name, opt, **kw):
        o = mkgap(name, opt, **kw)
        js = decide(o)
        return js, (o / "verdict.txt").read_text().splitlines()
    js, v = run("same", {"jitter": 0.0006})
    check("synthetic, B = P (identical ids, jitter 0.06 %): DECODE WITHIN NOISE, every request EXACT; ACCEPTANCE IDENTICAL AT "
          "LONG CONTEXT; P-x WITHIN NOISE; three verdict lines", v[0].startswith(f"DECODE (confirmation, {DATE}): WITHIN NOISE - P ")
          and "every request EXACT" in v[0] and v[1].startswith(f"IDENTITY (confirmation, {DATE}): ACCEPTANCE IDENTICAL AT LONG "
                                                                  "CONTEXT") and "WITHIN NOISE: P-x " in v[2] and len(v) == 3, v)
    dt = (base / "same" / "decision.txt").read_text()
    check("the DECODE line and the decision name the starts each arm used (3 v 3 per request and overall), the 7 comparisons, "
          "the 3-start minimum and the no-change false-alarm rate (~12-15 % at 3 v 3); no 'by proof' / 'in both arms alike'",
          "(noise " in v[0] and ", exact, 3 v 3)" in v[0] and "3 v 3 complete)" in v[0] and "7 comparisons, 3 starts an arm needed"
          in v[0] and "~12-15 % of 3-v-3 gaps" in v[0] and "HOW TO READ IT: 7 comparisons" in dt and "[3 v 3 starts]" in dt
          and "by proof" not in dt and "in both arms alike" not in dt, v[0])
    js, v = run("slow", {"slow": {"P": 1.01}, "jitter": 0.0006})
    check("synthetic, P 1 % slower per window on every request: DECODE REAL LOSS naming the overall and every request (~-0.99 %)",
          v[0].startswith(f"DECODE (confirmation, {DATE}): REAL LOSS (overall -") and all(f"{q} -" in v[0].split(" - ")[0] for q in REQS)
          and "[exact]" in v[0] and abs(js["overall"]["d"] + 0.0099) < 0.0005, v[0])
    js, v = run("slowsplit", {"slow": {"P": 1.004}, "jitter": 0.0006})
    check("synthetic, P 0.4 % slower: the timing split shows P's CPU part longer and its GPU-reach wait shorter",
          any("the decode timing split, P - B" in x and "CPU +0.2" in x and "GPU-reach wait -0.2" in x for x in js["info"]),
          [x for x in js["info"] if "split, P - B" in x])
    js, v = run("pxfast", {"slow": {"PX": 0.99}, "jitter": 0.0006})
    check("synthetic, P-x 1 % faster than P: 'FASTER beyond noise: P-x +1.01 % vs P beyond a 2-v-2 noise ... (weak evidence) - a "
          "candidate switch arm ...; Karl decides' (no causal claim, no pin written); DECODE still WITHIN NOISE (P-x never "
          "enters (b))", "FASTER beyond noise: P-x +" in v[2] and "vs P beyond a 2-v-2 noise of" in v[2] and "(weak evidence"
          in v[2] and "a candidate switch arm" in v[2] and "Karl decides" in v[2] and "add them" not in v[2]
          and "carry part" not in v[2] and "WITHIN NOISE" in v[0] and abs(js["px_overall"]["d"] - 0.0101) < 0.0005, v)
    js, v = run("pxdiff", {"diff": {("PX", "W3-s1")}})
    check("synthetic, P-x's ids differ from P's on W3-s1: a FLAG (not output-neutral); (c) judges W3-s1 MATCHED",
          any("P-x's outputs differ from P's on W3-s1" in f for f in js["flags"]) and js["px_rows"]["W3-s1"]["mode"] == "matched",
          js["flags"])
    js, v = run("pdiff", {"diff": {("P", "R4-s1")}})
    check("synthetic, P differs from B on R4-s1: IDENTITY P DIFFERS FROM B AT LONG CONTEXT (a FLAG); R4-s1 judged MATCHED, the "
          "others EXACT; the decode decided", "P DIFFERS FROM B AT LONG CONTEXT - R4-s1: P2: ids differ from position 0" in v[1]
          and js["rows"]["R4-s1"]["mode"] == "matched" and js["rows"]["R1-s1"]["mode"] == "exact" and "d" in js["rows"]["R4-s1"]
          and any("P DIFFERS FROM B" in f for f in js["flags"]) and "NOT DECIDED" not in v[0].split(" - ")[0], (v, js["flags"]))
    js, v = run("work", {"work": {("P", "R1-s1")}, "diff": set()})
    check("synthetic, same ids but other windows on P's R1-s1 (work differs): OUTPUTS IDENTICAL AT LONG CONTEXT, WORK NOT; "
          "R1-s1 still EXACT (identical outputs)", "OUTPUTS IDENTICAL AT LONG CONTEXT, WORK NOT - the windows / drafts / accepts "
                                                   "differ on R1-s1" in v[1] and js["rows"]["R1-s1"]["mode"] == "exact", v[1])
    fbopt = {"diff": {("B4", "R1-s1")}}
    js, v = run("bnr-fb", fbopt, tags=MAIN + FBK + PXP)
    check("synthetic, B4's R1-s1 differs from B1's / B5's, the fallback identical: IDENTITY 'B NOT REPRODUCIBLE AT LONG CONTEXT "
          "IN THE SERVED FORM; ACCEPTANCE IDENTICAL ON THE FETCH-OFF FORMS'; R1-s1 MATCHED (decided)",
          "B NOT REPRODUCIBLE AT LONG CONTEXT IN THE SERVED FORM; ACCEPTANCE IDENTICAL ON THE FETCH-OFF FORMS" in v[1]
          and js["rows"]["R1-s1"]["mode"] == "matched" and "d" in js["rows"]["R1-s1"], (v[1], js["rows"]["R1-s1"]))
    js, v = run("bnr-fbnr", {"diff": {("B4", "R1-s1"), ("FX3", "R4-s2")}}, tags=MAIN + FBK + PXP)
    check("synthetic, the fallback's FX3 differs from FX1 on R4-s2: '...; FX NOT REPRODUCIBLE EITHER'",
          "IN THE SERVED FORM; FX NOT REPRODUCIBLE EITHER - " in v[1], v[1])
    js, v = run("bnr-fbdiff", {"diff": {("B4", "R1-s1"), ("FP", "R1-s1")}}, tags=MAIN + FBK + PXP)
    check("synthetic, the fallback's FP differs from FX on R1-s1: '...; FP DIFFERS FROM FX ON THE FETCH-OFF FORMS' and a FLAG",
          "FP DIFFERS FROM FX ON THE FETCH-OFF FORMS" in v[1] and any("FP DIFFERS FROM FX" in f for f in js["flags"]), v[1])
    js, v = run("bnr-nofb", fbopt, tags=MAIN + PXP, gates_extra=("skip_fallback INFO the deadline",))
    check("synthetic, B not reproducible and no fallback start: '... THE FALLBACK DID NOT RUN'",
          "IN THE SERVED FORM; THE FALLBACK DID NOT RUN" in v[1], v[1])
    js, v = run("foreign", {}, gates_extra=("foreign_P3 FAIL seen during P3 (1 sample(s)): pid 9 - left out",))
    check("synthetic, a foreign GPU user during P3: P3 left out (INFO); 2 P starts are below (b)'s minimum of 3 -> DECODE NOT "
          "DECIDED naming every request and the overall with 'P 2 of 3'",
          v[0].startswith(f"DECODE (confirmation, {DATE}): NOT DECIDED (think-s1: P 2 of 3 starts; ") and "P3" not in js["clean"]
          and "the overall: P 2 of 3 complete starts)" in v[0] and all("d" not in js["rows"][q] for q in REQS)
          and any("start P3 left out (foreign_P3)" in x for x in js["info"]), (v[0], js["info"][:3]))
    js, v = run("two-out", {}, gates_extra=("swap_P3 FAIL VmSwap > 0", "rc_P6 FAIL the client chain ended rc 1"))
    check("synthetic, P3 (swap) and P6 (rc) left out: one P start left -> DECODE NOT DECIDED naming the requests and the overall",
          all(f"{q}: P 1 of 3 starts" in v[0] for q in REQS) and "the overall: P 1 of 3 complete starts" in v[0], v[0])
    js, v = run("envfail", {}, gates_extra=("fenv_B4 FAIL ARM ENV FAILED (B) - mock",))
    check("synthetic, B4's arm check FAILED: a FLAG naming it, B4 left out -> DECODE NOT DECIDED ('B 2 of 3'); P-x (2 v 2) still "
          "decided", any(f.startswith("start B4 left out (its evidence FAILED: fenv_B4") for f in js["flags"])
          and v[0].startswith(f"DECODE (confirmation, {DATE}): NOT DECIDED (think-s1: B 2 of 3 starts;") and "WITHIN NOISE: P-x" in v[2],
          (js["flags"], v[0][:200]))
    js, v = run("noenv", {}, drop_gates=("env_P2",))
    check("synthetic, P2 has no env gate (its chain never checked the engine): left out", "P2" not in js["clean"], js["clean"])
    js, v = run("kstop", {}, gates_extra=("kstop INFO a kernel-error marker seen during P6", "kfail FAIL a kernel error is recorded"))
    check("synthetic, a kernel error recorded: DECODE NOT DECIDED (stopped: a kernel error)",
          f"DECODE (confirmation, {DATE}): NOT DECIDED (stopped: a kernel error)" in v[0], v[0])
    js, v = run("missing", {"missing": {("P3", "R4-s2")}})
    check("synthetic, P3 lacks R4-s2 (the record missing): R4-s2 and the overall NOT DECIDED ('P 2 of 3'), the 5 other requests "
          "decided on 3 v 3", v[0].startswith(f"DECODE (confirmation, {DATE}): NOT DECIDED (R4-s2: P 2 of 3 starts; the overall: P 2 "
                                                "of 3 complete starts)") and "P3" not in js["overall"]["complete"]
          and all("d" in js["rows"][q] for q in REQS if q != "R4-s2"), v[0][:240])
    js, v = run("prio", {}, gates_extra=("priority FAIL before the start PX7: open Flash weights",))
    check("synthetic, the priority rule stopped the gap before PX7: decided on what ran, the stop a FLAG",
          "WITHIN NOISE" in v[0] and any("the priority rule stopped the gap" in f for f in js["flags"]), js["flags"])
    o = mkgap("changed", {})
    rt = (o / "rules.txt").read_text()
    (o / "rules.txt").write_text(re.sub(r"(work/r23/confirm-0213/confirm0213_rules.py )[0-9a-f]{16}", r"\g<1>0000000000000000", rt))
    js = decide(o)
    check("synthetic, a frozen file's sha differs from rules.txt: a FLAG naming it",
          any("files changed after the freeze: work/r23/confirm-0213/confirm0213_rules.py" in f for f in js["flags"]), js["flags"])
    o = mkgap("bself-same", {}, tags=MAIN)
    rc1, l1 = bself(o)
    o = mkgap("bself-diff", fbopt, tags=MAIN)
    rc2, l2 = bself(o)
    o = mkgap("bself-unk", {}, tags=MAIN, gates_extra=("foreign_B4 FAIL x", "timeout_B5 FAIL y"))
    rc3, l3 = bself(o)
    check("bself: 0 when B reproduces itself on R1 / R4, 10 when B4 differs (the fallback), 11 with one usable B start",
          (rc1, rc2, rc3) == (0, 10, 11), (l1, l2, l3))
    # 5. the gate reference (read-only on the real gate folder) and FX's arm check on a fake /proc reading
    ok, line = gateref(GATE, P_SHA, "6dd81ecd194864d443d9568c17300fc4d4f98b9c", no_sha=True)
    check("gateref (--no-sha) on the stored baseline gate: it stands for 639dfb1b7042 at 6dd81ecd1", ok, line)
    ok2, line2 = gateref(GATE, P_SHA, "0" * 40, no_sha=True)
    check("gateref names a moved port tree", not ok2 and "strata-r23p0213 is at 000000000000 now" in line2, line2)
    cfg = base / "fx.json"
    shutil.copy(GATE / "configs/X28U.json", cfg)
    c = json.loads(cfg.read_text())
    c["env"] = dict(c["env"], STRATA_DEBUG="1", STRATA_DECODE_TIMING="1")
    cfg.write_text(json.dumps(c))
    for nm, sh, extra in (("fxok", X28_SHA, {}), ("fxbad", B_SHA, {}), ("fxfetch", X28_SHA, {"STRATA_ADAPT_FETCH": "2"})):
        env = dict(c["env"], **extra)
        (base / f"{nm}.env.json").write_text(json.dumps({"procs": [{"pid": 7, "env": env, "sha12": sh, "parent_env": env,
                                                                    "parent_argv": ["python", c["server"], "--config", str(cfg)]}]}))
    res = {}
    for nm in ("fxok", "fxbad", "fxfetch"):
        gf = base / f"{nm}.gates"
        cmd_armenvx(argparse.Namespace(exe=c["exe"], config=str(cfg), mock_env=str(base / f"{nm}.env.json"), gate="fenv_FX1", gates=str(gf)))
        res[nm] = gf.read_text().split(" ")[1]
    check("armenvx: FX's engine with x28h's sha and the configured keys PASS; B's sha FAIL; a fetch key behind the config FAIL",
          res == {"fxok": "PASS", "fxbad": "FAIL", "fxfetch": "FAIL"}, res)
    # 6. the configs maker (into scratch, --no-sha): its recipes and its check, and two tampered configs
    mc = load("make_configs_confirm_st", CD / "make_configs_confirm.py")
    cd = base / "cfg"
    ns = argparse.Namespace(outdir=str(cd), log_dir=str(base / "cfg-logs"), gate_dir=str(GATE / "configs"), no_sha=True,
                            gate=None, gates=None)
    rc = mc.cmd_make(ns)
    px = json.loads((cd / "PX.json").read_text())
    ok_px = {k: px["env"].get(k) for k in ("STRATA_DEBUG", "STRATA_DECODE_TIMING", "STRATA_NO_IQ4XS512", "STRATA_DISPATCH_STATS",
                                           "STRATA_ADAPT_FETCH")} == {"STRATA_DEBUG": "1", "STRATA_DECODE_TIMING": "1",
                                                                      "STRATA_NO_IQ4XS512": "1", "STRATA_DISPATCH_STATS": "0",
                                                                      "STRATA_ADAPT_FETCH": "2"}
    px["env"].pop("STRATA_DISPATCH_STATS")
    (cd / "PX.json").write_text(json.dumps(px))
    b1 = mc.problems(cd, GATE / "configs", True)
    mc.cmd_make(ns)
    fx = json.loads((cd / "FX.json").read_text())
    fx["env"]["STRATA_ADAPT_FETCH"] = "2"
    (cd / "FX.json").write_text(json.dumps(fx))
    b2 = mc.problems(cd, GATE / "configs", True)
    check("make_configs_confirm.py: make + check OK on the gate's own configs (B P PX FX FP, PX with both switches); a PX "
          "without STRATA_DISPATCH_STATS=0 and an FX with fetch=2 are named", rc == 0 and ok_px
          and any("PX: differs from its recipe" in x for x in b1) and any("FX: fetch keys" in x for x in b2), (rc, b1, b2))
    # 7. the switches in the engines' own sources at their build commits (read-only git: show / grep of a commit)
    import subprocess
    srcs = {"engine-r23p0213": "strata-r23p0213", "engine-r23afetch": "strata-r23afetch", "engine-r22p028x": "strata-r22p028x"}
    got = {}
    for e, tree in srcs.items():
        c = re.search(r"branch \S+ ([0-9a-f]{40})", (WS / e / "SOURCE").read_text()).group(1)

        def git(*a, _t=tree):
            return subprocess.run(["git", "-C", str(WS / _t), *a], capture_output=True, text=True,
                                  env=dict(os.environ, GIT_OPTIONAL_LOCKS="0")).stdout

        def reads(name, _c=c):
            return sum(int(x.rsplit(":", 1)[1]) for x in git("grep", "-c", f'getenv("{name}")', _c, "--", "src", "include").split()
                       if ":" in x)
        uses = [x.strip() for x in git("show", f"{c}:src/program/generate.cpp").splitlines() if "dec_timing" in x]
        got[e] = {"timing_reads": reads("STRATA_DECODE_TIMING"), "uses": len(uses),
                  "print_only": all(u.startswith(("static const bool dec_timing", "if (dec_timing")) for u in uses),
                  "iq4xs": reads("STRATA_NO_IQ4XS512"), "dstats": reads("STRATA_DISPATCH_STATS"), "debug": reads("STRATA_DEBUG")}
    check("sources at the build commits: STRATA_DECODE_TIMING read once by each engine, `dec_timing` only in its definition and "
          "two `if (dec_timing` print blocks; STRATA_NO_IQ4XS512 and STRATA_DISPATCH_STATS read by the port only; no engine "
          "reads STRATA_DEBUG", all(g["timing_reads"] == 1 and g["uses"] == 3 and g["print_only"] and g["debug"] == 0
                                    for g in got.values())
          and got["engine-r23p0213"]["iq4xs"] == 1 and got["engine-r23p0213"]["dstats"] == 1
          and got["engine-r23afetch"]["iq4xs"] == got["engine-r23afetch"]["dstats"] == 0
          and got["engine-r22p028x"]["iq4xs"] == got["engine-r22p028x"]["dstats"] == 0, got)
    print(f"confirm0213 selftest: {n[0]} checks, {len(fails)} failure(s)" + (": " + "; ".join(fails) if fails else ""))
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
    p = sub("gateref", "gatedir")
    p.add_argument("--sha", required=True)
    p.add_argument("--head", required=True)
    p.add_argument("--no-sha", action="store_true")
    sub("plan", "out")
    p = sub("armenvx", "exe", "config")
    p.add_argument("--mock-env")
    sub("fetchoff", "englog")
    sp.add_parser("bself").add_argument("outdir")
    sp.add_parser("rules").add_argument("out")
    p = sp.add_parser("decide")
    p.add_argument("outdir")
    p.add_argument("--quiet", action="store_true")
    p = sp.add_parser("synth")
    p.add_argument("outdir")
    p.add_argument("--tag", required=True)
    p.add_argument("--set", default="main", choices=("main", "fallback"))
    sp.add_parser("selftest").add_argument("scratch")
    a = ap.parse_args()
    if a.cmd == "selftest":
        return selftest(a.scratch)
    return {"gateref": cmd_gateref, "plan": cmd_plan, "armenvx": cmd_armenvx, "fetchoff": cmd_fetchoff, "bself": cmd_bself,
            "rules": cmd_rules, "decide": cmd_decide, "synth": cmd_synth}[a.cmd](a)


if __name__ == "__main__":
    sys.exit(main())
