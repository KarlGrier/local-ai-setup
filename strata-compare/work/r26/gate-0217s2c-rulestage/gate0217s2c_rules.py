#!/usr/bin/env python3
"""gate0217s2c_rules.py - r26 (written 2026-11-20 at the desk, NOT RUN on gate data; only its selftest ran, on stored and
synthetic data; the tool-call rule of 11-20 (Karl, option 1) added 11-20 afternoon by scratch/rule/edit_rules.py, every edit
counted): GATE 2C-SERVE ON THE PORT REBASED ONTO v0.2.17 (results/r26/REBASE-0217.md 4.1; results/r26/GATE-0217-2C-2D.md),
written from the reviewed work/r25/gate-0216s2c/gate0216s2c_rules.py (run 2's form) by work/r26/gate-0217s2c-rulestage/scratch/
make_gate0217s2c.py, every change counted there: P2 = r26-port0217-s2.json on engine-r26p0217s2 and strata-r26p0217/terminal;
PINS3 (the identity gate's: 2A's 27 + v0.2.17's eight); #6120's repeat probe undrep_TP / undrep_case (PART 2); reader_src
(PART 6: the reused reader is v0.2.17's own). The r25 text, renamed:
THE v0.2.17 PORT'S GATE 2C-SERVE (results/r25/GATE-2C-PLAN-1120.md parts 1-6; results/r25/GATE-2C-1120.md;
the Qwen4 shape parity, part 7, is its own gate: work/r25/gate-0216s2s/). A MEASUREMENT GATE: per part PASS / FAIL / NOT
DECIDED; nothing it says switches anything. The arms (make_configs0217s2c.py, at run time into OUTDIR/configs):
  TB  the daily's test form + its model guard key (configs/P028x.json on engine-r23afetch 153ce47d3ef0)
  TP  P2's test form + its guard key (results/r26/port0217/r26-port0217-s2.json on engine-r26p0217s2: STRATA_GR_FORK=0,
      STRATA_PREFILL_V2=1, "undeclared_tool_calls": "call", "tool_markup_retry": false, every v0.2.17 default pinned off)
  SP  P2 as written (its served form: --vision with the daily's mtmd reader engine-r22p021/strata-vision, the fallback and guard
      keys)
  SV  SP with vision.exe = v0.2.17's own reader (engine-r25p0216vision/strata-vision; work/r25/gate-0216s2c/build-vision0216.sh:
      REUSED - no input of the reader changed between v0.2.16 and v0.2.17 or between the two port branches: reader_src)
The driver: work/r26/gate-0217s2c-rulestage/gap-gate0217s2c.sh (gate 2B's machinery, copied: work/r25/gate-0216s2b/); the clients:
serve_client.py (undeclared probe, guard, keep), pic_client.py (pictures), work/r22/toolrecovery/toolrecovery_live.py (the live
tool-call test), work/r23/confirm-0213/confirm_client.py (the seeded six). Written down BEFORE any run; the driver freezes this
text (and the sha256 of every file the gap runs) into the gate's rules.txt before the gap opens; `decide` flags a later change.
NOTHING SWITCHES: 8080 stays the daily.

0 BEFORE THE GAP (no GPU; REQUIRED unless INFO; a failure of build_p2 / build8 / buildopts / cfg / pins* is a refusal):
  build_p2 / build8 / buildopts   gate 2B's (engine-r26p0217s2 = the recorded build of r26-port0217 at HEAD, 39 commits, the
             tree clean; 8-row windows; no STRATA_MMQ line, STRATA_OWN_CPU_QUANT=OFF)
  cfg        make_configs0217s2c.py make + check (TB / TP / SP / SV their recipes; SV not made while the reader is not built)
  pins / pins_tp / pins_sp (/ pins_sv)   PINS3 (the identity gate's: 2A's 27 pins + v0.2.17's eight - STRATA_L2_PF /
             Q80_ROWS1 / EXP_MODE / POOL_DEP / PREFILL_CPU_SHARE_AUTO / SPLIT_CPU_SHARE = 0, STRATA_NO_KQ512=1, --short-read 64 -
             and the 4 keys) on r26-port0217-s2.json and on the gate's P2 arms
PART 1  THE SERVE SUITE AND FENCE4 (CPU, 8080 serving; stage 1's form, work/r25/gate-0216s1/gap-gate0216s1.sh's suite() and fence4):
  servesuite the port's full serve suite (unittest discover -s strata-r26p0217/terminal/serve -t terminal, node first on PATH,
             nice 19, CUDA_VISIBLE_DEVICES empty): PASS = a "Ran N tests" line and 0 FAIL / ERROR (the plan's rule; stage 1:
             1,950 / 0; the desk 11-19 with the undeclared rule: 1,997 / 0). Stock v0.2.17's suite is not run (the rule has no
             baseline).
  keep_live / thinking_hold / undecl_tests   stage 1's named-module rule (copied) on test_keep_live, test_thinking_hold and
             test_undeclared_calls (the strict rule's 47 unit tests): each ran, none failed, not all skipped
  fence4     port0211_rules.py fence4 on strata-r26p0217/terminal (stage 1's): PASS
  node       (INFO) node --check terminal/serve/web/app.js
PART 2  THE LIVE TOOL-CALL TEST (GPU, served starts TB and TP; the form of work/r22/gap16-toolcalls.sh):
  toolcalls  toolrecovery_live.py (27 prompts x 2, the same seeds per prompt and repeat) on TB and TP. THE RULE OF 11-20
             (Karl, option 1, verbatim: "Confirm every LOST by replaying the reply through that arm's own parser; any confirmed
             lost call is still a FAIL on its own. Judge spurious calls one-sided (port not worse than the daily), pooled over
             runs, noting that the prompts asking for unfenced tool-call markup produce them on both builds by design."):
             (a) LOST: every LOST / LOST? response of either arm is REPLAYED THROUGH THAT ARM'S OWN PARSER (its config's
             server tree's serve/frontend.py OutputParser, built as its chat route builds it: thinking on, the request's own
             tools - rebuilt by toolrecovery_live.py's build_body from the record's prompt id, shape and repeat, its seed
             checked against the record's - converted by the tree's openai_to_messages and its with_history_tools where the
             tree has one, stream_tools, recover = the config's tool_call_recovery, declared_only, undeclared_calls on for
             "call"): the record's reasoning (+ "</think>" + its content when it has one) tokenized by the port tree's reference
             tokenizer and pushed token by token through an incremental UTF-8 decoder, then finish(the record's finish) - the
             reviewer's work/day-1118/review-s1/r0217/lost/feed.py method. CONFIRMED LOST = the parser parsed a call for a
             declared tool that is not among the reply's calls, or held one at the stop (a call state or pending, its name
             declared): ONE CONFIRMED LOST CALL ON THE PORT FAILS THE PART, whatever the daily did. Otherwise NO CALL (INFO:
             the model ended without a call). A record that does not hold enough to replay (a jan-shape request recorded
             before 11-20 - its tools come from Jan's own files, not read here; from 11-20 the client records a jan request's
             tool NAMES only, never their definitions -, a reasoning cut by the client's 20,000-character tail, a seed that
             does not rebuild, a tree that does not load) -> NOT DECIDED, never PASS. The daily's replays are INFO.
             THE DAILY'S PARSER AS THE GUARD (S1 of the rule review 11-20): the record's text is the port parser's own output,
             so a call the port's parser wrongly takes as text (a quote / fence misjudgement) replays to NO CALL through it.
             Every port LOST that replays to NO CALL is therefore replayed again through THE DAILY'S parser (the P028x tree,
             strata-r22p028x/serve/frontend.py, built as its chat route builds it): the daily's parser parses or holds a
             declared call -> NOT DECIDED, named "a possible port parser regression (Karl decides)"; it cannot replay it ->
             NOT DECIDED; NO CALL on both -> NO CALL. Never NO CALL otherwise.
             (b) SPURIOUS (a response with a spurious call or a SPURIOUS EXTRA flag, g17's count): one-sided Fisher exact test,
             H1 = the port's rate > the daily's, alpha 0.05, POOLED over every stored 2C-serve tool-call run of the port and
             the daily (results/r25/gate-0216s2c*/toolcalls, results/r26/gate-0217s2c*/toolcalls - v0.2.16 run 1, v0.2.16
             run 2, v0.2.17 run 1 at the time of writing - and this run if it is not one of them): p < 0.05 -> FAIL (the port
             worse). Each run, its port build, the per-build counts (INFO) and the test's power at the pooled counts are
             reported; the unfenced-markup prompts (j-explain-unfenced, o-test-unfenced) produce spurious calls on both
             builds by design (named in the line). NOT INDEPENDENT DRAWS (S2 of the rule review 11-20, waiting for Karl: how to
             pool across port builds, Fisher or a paired per-item test): every run sends the same seeded requests on both arms,
             so the pooled counts are repeats and the p-value and the power assume an independence they do not have - said in
             the line; the paired per-item counts (the distinct seeded requests spurious on the port only / the daily only /
             both, and the same per run) are INFO beside the test. (c) as before: the same number of responses, no ERROR -> else
             FAIL.
             g16's count rule (toolcalls_state) is kept in this file for reference only.
  undecl_TP  THE STRICT RULE LIVE (DESIGNED HERE - no earlier live probe exists): serve_client.py undecl (6 requests for an
             undeclared tool written in the template's form, 4 for a declared one). PASS = >= 1 undeclared call out as a call
             (its name as written, its argument right), 0 of them back as text (LOST), >= 1 declared call, 0 declared LOST, 0
             errors, and the server's own count agrees: strata:tool_calls_undeclared_total rose by the undeclared calls and the
             server log's "went out as call(s)" lines IN THE PROBE'S OWN SLICE of that log (its byte range, recorded by the
             client) sum to them. Call markup left as text is classified WITH THE ARM'S OWN PARSER (re-review 11-20): its
             config's server tree's serve/frontend.py (loaded read-only, as gate 2A's renderer loads a tree) - the server's
             OutputParser with the server's settings for this request (the request's tools, recover = the config's
             tool_call_recovery, declared_only, undeclared_calls on: the probe sends tools, no stop strings, no forced
             tool_choice) fed the reply's text, then finish(the reply's finish reason), which holds the stop-turns-only
             condition (_settle_undeclared); strict_call_end names the INFO kind. LOST = the arm's own parser makes that text
             a call, but the server sent it as text: FAIL. INFO, the correct reading: STRICT NOT STOP (a strict-form block on
             a turn that did not end on a stop), STRICT NO CALL (a strict-form block the parser still reads as text),
             MALFORMED (no block in the strict form). (A strict-form call followed by more text on a stop turn IS a call on
             both trees - their OutputParser sends the call and the prose as content, test_undeclared_calls.py
             test_the_same_events_as_a_declared_call - so left as text it is LOST.) FAIL = a LOST, an error, or a count that
             disagrees. NOT DECIDED = the model wrote no undeclared call (0 CALL and 0 LOST) or no declared one, or the arm's
             parser could not be loaded. BAD ARGS / WRONG TOOL / NO CALL and the INFO kinds are the model's.
  toolcalls_repeat (INFO ONLY, run 1 11-20; never part of the verdict) every case (prompt id, repeat) that came out LOST /
             LOST? on either arm is asked REPEAT_N (4) more times on BOTH arms (serve_client.py repeat: the same request, new
             seeds); the counts per arm and per case, so a later reader can tell chance from a systematic loss. (rr4 11-20)
             The repeat runs ONLY in two starts of its own after SV - TRB (TB.json, the daily) and TRP (TP.json, the port), each
             asking every case 4 times, each with its own ST_MIN / ST_LIM, each started only when a case is left and its time
             fits (skip_TRB / skip_TRP INFO otherwise) - never inside the TB / TP starts, so it takes no time and no log slice
             from the live test (TRP is no P2 start: outside startlines / lossless / lost_answers / srvpins). TRB's and TRP's
             start gates (env_ / fenv_ / line_ / fatal_ / rc_ / timeout_ / ...) are INFO: they never change a part (a kernel
             stop during either is still the gap's stop).
  undecl_TB  (INFO, "as on the daily") the same probe on TB (the daily runs the same strict rule, bdf2795c9); a FLAG when TB
             and TP differ in state
  undrep_TP  #6120 (DESIGNED HERE; Karl accepted 11-20: "a repeated undeclared call keeps going out as a call"): v0.2.17 no
             longer declares a name from the history when every call of it was REFUSED by the client (server_parts/http_api.py
             _history_call_names / _refusal: "unknown tool", "no such tool", ...), where v0.2.16's #4663 did. serve_client.py undrep:
             6 requests (3 order codes x streamed / not), each a conversation in which the model called lookup_order, the client
             answered "Error: unknown tool lookup_order", and the user asks for the same call again. PASS = >= 1 repeated call out
             as a call (the name as written, the argument right), 0 of them back as text (LOST, classified with the arm's own parser
             as undecl_TP is), 0 errors, and the server counted them AS UNDECLARED: strata:tool_calls_undeclared_total rose by the
             calls and the "went out as call(s)" lines in the probe's own slice of the server log sum to them (the refused name was
             not declared again: v0.2.17's #6120 reading, our strict rule acting on the retry). FAIL = a LOST, an error, or a count
             that disagrees (a rise below the calls = the name was declared from the history again: v0.2.16's #4663 reading on
             the port). NOT DECIDED = the model never repeated the call, or the arm's parser could not be loaded.
  undrep_case (desk, CPU, before the gap; REQUIRED) the probe's request IS #6120's case on the port: TP's config's server tree's
             own with_history_tools (serve/server_parts/http_api.py, its four functions and _REFUSAL taken out with ast and run
             alone - the module itself is not imported) leaves lookup_order out of the declared tools for each of the 6 requests,
             and keeps it for the same request whose tool answer is a result, not a refusal (the control: the history rule is
             live in that tree). undrep_case_TB (INFO): the daily's tree (strata-r22p028x has no with_history_tools: nothing is
             declared from a history there, so the name is undeclared on the daily too).
  undrep_TB  (INFO, "as on the daily") the same probe on TB; a FLAG when TB and TP differ in state
  Not live here (the tool-markup retry is pinned off): stock v0.2.17's "call" means #4622's looser reading; a stock-vs-port
  difference there is by design (the undeclared review's LOW).
PART 3  THE MISMATCH GUARD (GPU; work/r23/gap-u-adopt.sh's served check, work/r23/u_adopt.py served(), copied):
  guard_TP / guard_SP   a request naming deepseek-v4.1-flash -> HTTP 400 with "DeepSeek isn't running"; one chat naming
             the served model -> 200 with tokens. PASS = both on each (as on the daily: guard_TB, INFO; a FLAG if TB fails)
PART 4  THE SERVER-PROCESS PINS:
  srvpins_TP / srvpins_SP (/ srvpins_SV)   the served start's SERVER process (the engine's parent server.py) has
             STRATA_STREAM_WRITE_TIMEOUT_S=0 and STRATA_BLOCKING_CONSOLE=1 in its /proc environment (armenv --dump)
  launcher   (desk, read only) the 8080 path would carry them at a switch: strata-ensure.sh starts bringup/lib/phase_end.sh
             ondemand keep -> ./switch-model.sh strata (its STRATA_CONFIG default, configs/P028x.json) -> run-strata.sh start,
             whose `mapfile -t envs` line prints every key of the config's "env" and whose `setsid nohup env "${envs[@]}"` starts
             server.py with them; nothing on that path unsets a STRATA_ key or starts with env -i; the same one-line extraction on
             P2's config yields both pins; the port's server.py reads both from os.environ. INFO: the config's fallback (started
             by run-strata.sh when the 4060 Ti is short of memory) and whether it carries them. (Review 11-20, LOW 3, kept as is:
             a TEXT check of the scripts - it reproduces run-strata.sh's env extraction on the config but starts nothing; the
             live half is srvpins on the gate's own P2 starts.)
PART 5  KEEP=1'S ENGINE HALF (GPU, SP; DESIGNED HERE beside stage 1's continuation check):
  main_SP    (run 1, 11-20) the seeded six's own records (confirm_client.py --set main, RQ/SP/rec.jsonl): every planned
             request has a record; FAIL = a record with an error (or finish "error", the lost-answer line), an eng_why (its
             engine stats line(s) not seen) or no eng_off (no engine-log slice). Records without ids are INFO: SP runs P2 as
             written, without STRATA_DEBUG, so the server writes no raw-ids line and confirm_client.py ends rc 1 for that
             alone - SP's chain no longer fails on it (the client's own rc is recorded in client-rc.txt; a refusal, rc 2, or a
             crash still ends the chain rc 1: the start left out). NOT DECIDED = fewer records than planned.
  cont_SP    stage 1's check (work/r22/gap9_verdicts.py cont) on SP's engine-log slice after the seeded six
             (confirm_client.py --set main) and the probe: >= 1 continuation, all resumed (read <= 64 tokens)
  keep_SP    serve_client.py keep: K1 (a one-shot call under a 64-token thinking budget) is continued by the server's wrap-up:
             two stats lines, the second a continuation reading <= 64 tokens, no drop line between them; K2 (budget 8,
             max_tokens 16: the wrap-up does not fit, none is sent) one stats line; K3 (another request) carries EXACTLY ONE
             "the kept one-shot session (keep=1) was not continued: dropped" line before its stats line. FAIL = K1's
             continuation re-read (> 64) or was dropped first, or K3 without (or with more than one) drop line. NOT DECIDED =
             K1 not continued (the thinking ended before the budget), K2 in two passes (the wrap-up fit), or a request failed.
PART 6  PICTURES (the readers on the CPU; DESIGNED HERE from round 22's picture test, work/r22/pic_budget.py's pictures,
  prompts and scoring):
  reader_src (before the gap; REQUIRED) the reused reader engine-r25p0216vision/strata-vision IS v0.2.17's own: its SOURCE names
             r25-port0216 981f2ab47, and every input of its build (terminal/tools/vision, engine/third_party/stb,
             engine/include/strata/core/kpack_path.hpp) is byte-identical at r26-port0217 HEAD (git diff empty). Not shown -> NOT
             DECIDED (build the reader from the r26 tree); not built -> INFO (SV not made: pictures NOT DECIDED).
  pic_cpu    (CPU, before the gap) pic_client.py cpu: both readers alone, the same two pictures: PASS = each reads both (OK
             lines); INFO: tokens / grid, the reader's ms per picture (first; median of 2 repeats; the order OLD NEW NEW OLD), the
             embeddings' cosine (upstream's compare_towers.py numbers), the peak RSS. FAIL = v0.2.17's reader does not read a
             picture; NOT DECIDED = it is not built, or the daily's reader fails.
  pic_answers (GPU, SP then SV) pic_client.py ask: the 4K screenshot described twice and transcribed twice (scored against
             truth.json by pic_budget.score), the terminal screenshot described once. An arm is RIGHT when both transcriptions
             read the table exactly (13/13 rows, 65/65 fields; the log lines are INFO: the daily read 3/6 on 10-21) and every
             description answered. PASS = both arms right; FAIL = the own reader's arm not right while the mtmd arm is; NOT
             DECIDED = the mtmd arm not right (no baseline this time) or SV not run. Any difference between the arms (fields,
             rows, log lines) is a FLAG: Karl decides. Time per picture (first answer token, cold) per arm: INFO. (Review 11-20,
             LOW 2) every picture request carries a fixed seed, the same on both arms (both server trees pass a request's
             seed to the engine's GEN / GENI line: sampling_keys), so the arms read the same sampled path where the engine
             reproduces it; the exact-answer rule stays.
AFTER THE GAP (CPU): sl_TP / sl_SP / sl_SV (gate 2A's start-line rule: all five wanted lines - the v2 line among them -, none of
  the unwanted, the fork off and v2 on in the engine's and the server's environment from the dump) -> startlines_P2 (REQUIRED);
  lossless (patchtest.sh lossless on SP's config and the counted P2 slices); lost_answers (#3961's line in no P2 server log).
START GATES (every server start; gate 2B's): env_ / fenv_ / line_ / fatal_ FAIL = FAIL; foreign_ / void_ / swap_ (THE STANDING
SWAP RULE) / rc_ / timeout_ / mem_ = the start LEFT OUT: the checks it feeds are not written -> their parts NOT DECIDED (named).
THE KERNEL-ERROR STOP and THE PRIORITY RULE: the gap stops; every part not finished is NOT DECIDED (stopped).

THE RESULT (verdict.txt: line 1, one line a part, NOTHING SWITCHES; decision.txt / .json; result-line.txt):
  2C-SERVE FAIL (parts)          a REQUIRED check of a part failed
  2C-SERVE NOT DECIDED (parts)   no failure, but a part not decided / not run / left out, or a stop
  2C-SERVE PASS IN EVERY PART    every REQUIRED check passed
All are measurements reported to Karl; no line here is a pass that switches anything.

Subcommands (the driver calls them; Python: .venv/bin/python -I -B, nice 19; each gate subcommand takes --gate --gates):
  pins CONFIG / armenv EXE CONFIG --sha S [--dump F] [--mock-env F] / startlines STARTLOG [SERVERLOG...] --env F
  window MINUTES / suite OUT / namedtests OUT --module M / launcher CONFIG [--run-strata F ...] / srvpins --env F
  toolcalls TB.jsonl TP.jsonl / undecl DIR [--serverlog F...] / undrep DIR [--serverlog F...] / undrepcase CONFIG / guard FILE
  keep DIR / piccpu CPUJSON [--manifest F]
  picanswers SPDIR SVDIR [--manifest F] / rules OUT / decide OUTDIR [--quiet] / selftest SCRATCH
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
import math
import os
import re
import shutil
import statistics as stt
import subprocess
import sys
import time
from pathlib import Path

sys.dont_write_bytecode = True
WS = Path("/home/USER/ai-speed-testing/strata-compare")
GD = WS / "work/r26/gate-0217s2c-rulestage"
RU = WS / "work/r23/port0211_rules.py"
SWR = WS / "work/r23/switch-gap/switch_rules.py"
MK = GD / "make_configs0217s2c.py"
SC = GD / "serve_client.py"
PCL = GD / "pic_client.py"
WORKWIN = WS / "work/r24/schedule/workwin.py"
SRC_S2A = WS / "results/r25/port0216/r25-port0216-s2.json"     # 2A's P2 (r26's P2 is its recipe: make_configs0217id.py s2_problems)
S2 = WS / "results/r26/port0217/r26-port0217-s2.json"
MKID = WS / "work/r26/gate-0217id/make_configs0217id.py"
B_SHA = "153ce47d3ef0"
NEW_PINS = {"STRATA_KV_HOST_DMA": "0", "STRATA_MTP_BATCH_F16": "0", "STRATA_WINDOW_WARM": "0",
            "STRATA_TOOL_MARKUP_RETRY": "0", "STRATA_OOMD_PACER": "0"}   # (stage 1's, unchanged)
S2_PINS = {"STRATA_PREFILL_V2": "1", "STRATA_GR_FORK": "0"}           # (gate 2A's: v2 on, the fork off)
V0217_ENV = {"STRATA_L2_PF": "0", "STRATA_Q80_ROWS1": "0", "STRATA_EXP_MODE": "0", "STRATA_POOL_DEP": "0",
             "STRATA_PREFILL_CPU_SHARE_AUTO": "0", "STRATA_SPLIT_CPU_SHARE": "0", "STRATA_NO_KQ512": "1"}   # (the identity gate's PINS3)
ARG_PINS = {"--conversation-spill-mib": "0", "--short-read": "64"}
KEYS = {"drafting": "mtp", "user_args": ["--kv-resident", "32768"], "tool_markup_retry": False,
        "undeclared_tool_calls": "call"}
FETCH_KEYS = ("STRATA_ADAPT_FETCH", "STRATA_ADAPT_FETCH_VERIFY", "STRATA_ADAPT_CHECKRES", "STRATA_ADAPT_FETCH_MIN",
              "STRATA_ADAPT_FETCH_MARGIN")
INSTR = ("STRATA_DEBUG", "STRATA_DECODE_TIMING", "STRATA_SPEC_DEPTH")
ARMENV_KEYS = FETCH_KEYS + INSTR + tuple(S2_PINS) + tuple(V0217_ENV)   # as configured in the engine and its server ("set behind" otherwise)
SERVER_PINS = {"STRATA_STREAM_WRITE_TIMEOUT_S": "0", "STRATA_BLOCKING_CONSOLE": "1"}   # (port0211_rules.py SERVER_PINS, P2's values)
P2_TAGS = ("TP", "SP", "SV")
TAGS = ("TB",) + P2_TAGS
DROP_LINE = "the kept one-shot session (keep=1) was not continued: dropped"
R_PROMPT = re.compile(r"strata serve: prompt (\d+) tokens = (\d+) reused \+ (\d+)(?: of \d+)? read in (\d+) ms")
UNDREP_N = 6
UNDREP_REFUSAL = "Error: unknown tool lookup_order"   # (serve_client.py's; #6120's _REFUSAL reads "unknown tool")
WENT_RE = re.compile(r"\[strata\] (\d+) call\(s\) of a tool the request did not declare went out as call\(s\)")
M_UNDECL = "strata:tool_calls_undeclared_total"
CONT_READ_MAX = 64
PARTS = {   # part -> its REQUIRED checks (the start checks after them)
    "serve suite + fence4": ["servesuite", "keep_live", "thinking_hold", "undecl_tests", "fence4"],
    "tool calls": ["toolcalls", "undecl_TP", "undrep_TP", "undrep_case"],
    "mismatch guard": ["guard_TP", "guard_SP"],
    "server pins": ["srvpins_TP", "srvpins_SP", "launcher"],
    "keep=1": ["keep_SP", "cont_SP", "main_SP"],
    "pictures": ["reader_src", "pic_cpu", "pic_answers"],
    "build / config / start checks": ["build_p2", "build8", "buildopts", "cfg", "pins", "pins_tp", "pins_sp", "lossless",
                                      "lost_answers", "startlines_P2"],
}
REQUIRED = [k for v in PARTS.values() for k in v]
FEEDS = {"TB": ["toolcalls"], "TP": ["toolcalls", "undecl_TP", "undrep_TP", "guard_TP", "srvpins_TP"],
         "SP": ["guard_SP", "srvpins_SP", "keep_SP", "cont_SP", "main_SP", "pic_answers"], "SV": ["pic_answers"]}
INFO_TAGS = ("TRB", "TRP")   # (rr4) the repeat's own starts (TB.json, TP.json): their start gates are INFO, never a part's
START_FAIL = ("env_", "fenv_", "line_", "fatal_")
START_VOID = ("foreign_", "void_", "swap_", "rc_", "timeout_", "mem_")
NO_ENGINE_RE = re.compile(r"no engine \S+ started in job")
STOP_KEYS = ("kstop", "kfail")
INFO_KEYS = ["kstop", "gapend", "reqplan", "window", "priority_override", "lock_sweep", "node", "undecl_TB", "undrep_TB",
             "undrep_case_TB", "guard_TB",
             "srvpins_SV", "pins_sv", "picset", "toolcalls_repeat"]
NEXT_LINE = ("NOTHING SWITCHES: 2C-serve is a measurement; 2C-shapes (work/r25/gate-0216s2s/) and 2D (the pinned defaults) are "
             "their own gates; the daily stays P028x")
GATE_TAG_RE = re.compile(r" \[g(?:17c|2b|15) \d\d-\d\d \d\d:\d\d(?::\d\d)?\]$")
RULE_FILES = [GD / "gap-gate0217s2c.sh", GD / "gate0217s2c_rules.py", MK, SC, PCL, GD / "gate-start.sh",
              WS / "work/r25/gate-0216s2c/build-vision0216.sh", WS / "engine-r25p0216vision/strata-vision.SHA256",
              WS / "engine-r25p0216vision/SOURCE", WS / "strata-r26p0217/terminal/serve/frontend.py",
              WS / "strata-r26p0217/terminal/serve/server_parts/http_api.py",
              SWR, RU, WS / "work/r22/g17_rules.py", MKID,
              WS / "work/r23/confirm-0213/confirm0213_rules.py", WS / "work/r23/confirm-0213/confirm_client.py",
              WS / "work/r22/toolrecovery/toolrecovery_live.py", WS / "work/r22/pic_budget.py",
              WS / "work/r23/afetch-gap/afetch_rules.py", WS / "work/r23/sampled-qwen/sq.py", WS / "bringup/lib/with_server.sh",
              WS / "bringup/lib/srv.sh", WS / "bringup/lib/kcheck.sh", WS / "bringup/patchtest.sh", WS / "work/r22/gap9_verdicts.py",
              WS / "work/r22/port_gap4.sh", WORKWIN, WS / "configs/P028x.json", SRC_S2A, S2,
              WS / "run-strata.sh", WS / "switch-model.sh", WS / "bringup/lib/phase_end.sh", WS / "configs/usability/bin/strata-ensure.sh",
              WS / "engine-r22p021/strata-vision.SHA256", WS / "strata-r26p0217/terminal/tools/strata_tokenizer.py",
              WS / "strata-r22p028x/serve/frontend.py"]
_M = {}


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m

def ru():
    """port0211_rules.py (it imports g17_rules.py): envcheck / lost / BASE_PRESENT / BASE_ABSENT"""
    if "ru" not in _M:
        _M["ru"] = load("port0211_rules_g2b", RU)
    return _M["ru"]

def swr():
    if "swr" not in _M:
        _M["swr"] = load("switch_rules_g2b", SWR)
    return _M["swr"]

def mk():
    if "mk" not in _M:
        _M["mk"] = load("make_configs0217s2c_g17c", MK)
    return _M["mk"]


def sc():
    if "sc" not in _M:
        _M["sc"] = load("serve_client_g17c", SC)
    return _M["sc"]


def pcl():
    if "pcl" not in _M:
        _M["pcl"] = load("pic_client_g17c", PCL)
    return _M["pcl"]


def pins2():
    """PINS3 (the name kept from r25: the pin list of this gate) - 2A's 27 env / argument pins + v0.2.17's eight"""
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
    return k in INFO_KEYS or k.startswith(("skip_", "start_", "pcie_", "info", "priority_", "flag_")) or k.endswith("_info")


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

# ------------------------------------------------------------------------------------------------ before the gap (2A's / 2B's, verbatim)
def pin_problems(c):
    """([key problems], [pin problems]) of a config against KEYS and PINS3"""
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
    """procs: [(pid, env, sha12, parent_argv, parent_env)] - gate 2A's armenv (the fork / v2 keys among them)"""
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
            f"{cfg.get('env', {}).get('STRATA_PREFILL_V2', 'unset')}, v0.2.17's {len(V0217_ENV)} pins as configured), the parent "
            "server.py names the config" if not bad else
            "ARM ENV FAILED - this start is not the arm: " + "; ".join(bad))
    print(line)
    gate(a, "PASS" if not bad else "FAIL", line[:300])
    return 0 if not bad else 1

# ------------------------------------------------------------------------------------------------ the working window
# (copied VERBATIM from work/r25/gate-0216s2b/gate0216s2b_rules.py: the comment block, KARL_NIGHT_1119, window_ok, cmd_window)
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
    if os.environ.get("G2B_NOW"):          # (tests and the mock only)
        now = dt.datetime.strptime(os.environ["G2B_NOW"], "%Y-%m-%d %H:%M")
    ok, line = window_ok(a.minutes, now)
    print(line)
    gate(a, "INFO", line[:300])
    return 0 if ok else 2


# ------------------------------------------------------------------------------------------------ start lines (2A's / 2B's, verbatim)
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

def startlines_all(g, counted):
    """(PASS / FAIL / NOT-DECIDED, line): every counted P2 start's sl_TAG (2B's rule on 2C's P2 starts)"""
    if not counted:
        return "NOT-DECIDED", "startlines_P2: no counted P2 start"
    miss = [t for t in counted if f"sl_{t}" not in g]
    bad = [t for t in counted if f"sl_{t}" in g and g[f"sl_{t}"][0] != "PASS"]
    if bad:
        return "FAIL", f"startlines_P2: {len(bad)} of {len(counted)} counted P2 starts fail ({', '.join(bad)})"
    if miss:
        return "NOT-DECIDED", f"startlines_P2: no sl_ gate for {', '.join(miss)}"
    return "PASS", f"startlines_P2: {len(counted)} of {len(counted)} counted P2 starts ({', '.join(counted)}): 5/5 wanted lines, the fork off and v2 on"


# ------------------------------------------------------------------------------------------------ PART 1: the serve suite (stage 1's, verbatim)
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

def suite_state(path):
    """the plan's rule (2C): the port's suite ran ("Ran N tests") with 0 FAIL / ERROR"""
    ran, bad, skipped = suite_fails(path)
    if ran is None:
        return "NOT-DECIDED", "the port's serve suite: no 'Ran N tests' line (not run, cut or crashed)"
    if bad:
        return "FAIL", f"the port's serve suite: {ran} tests, {len(bad)} failed or erred ({', '.join(sorted(bad))[:300]}), {skipped} skipped"
    return "PASS", f"the port's serve suite: {ran} tests, 0 failed or erred, {skipped} skipped (stage 1: 1,950 / 0; the desk 11-19: 1,997 / 0)"


def cmd_suite(a):
    s, t = suite_state(a.out)
    print(f"servesuite: {t} -> {s}")
    gate(a, s, t[:600])
    return 0


# ------------------------------------------------------------------------------------------------ PART 4: the launcher path (desk, read only)
LAUNCH = {"run_strata": WS / "run-strata.sh", "switch_model": WS / "switch-model.sh", "phase_end": WS / "bringup/lib/phase_end.sh",
          "ensure": WS / "configs/usability/bin/strata-ensure.sh", "server": WS / "strata-r26p0217/terminal/serve/server.py",
          "port_gap4": WS / "work/r22/port_gap4.sh"}
RS_ENV_LINE = ("mapfile -t envs < <(\"$PY\" -c \"import json; [print(f'{k}={v}') for k,v in json.load(open('$CFG'))"
               ".get('env',{}).items()]\")")
RS_START = 'setsid nohup env "${envs[@]}" "$PY" "$SERVER" --engine strata --config "$CFG"'


def launcher_state(cfg_path, files=None):
    """(ok, line, info): the desk check of part 4 - the 8080 start path would carry the config's server pins at a switch"""
    f = dict(LAUNCH, **(files or {}))
    t = {}
    for k, p in f.items():
        try:
            t[k] = Path(p).read_text(errors="replace")
        except OSError:
            t[k] = ""
    bad, info = [], []
    if 'bringup/lib/phase_end.sh" ondemand keep' not in t["ensure"]:
        bad.append("strata-ensure.sh does not start bringup/lib/phase_end.sh ondemand keep")
    if "./switch-model.sh strata" not in t["phase_end"] or "CFG=$(grep -o 'CFG=\\${STRATA_CONFIG:-[^}]*}' switch-model.sh" not in t["phase_end"]:
        bad.append("phase_end.sh does not take switch-model.sh's STRATA_CONFIG default and run ./switch-model.sh strata")
    m = re.search(r"^STRATA_CFG=\$\{STRATA_CONFIG:-([^}]*)\}", t["switch_model"], re.M)
    if not m:
        bad.append("switch-model.sh has no STRATA_CFG=${STRATA_CONFIG:-...} default")
    else:
        info.append(f"the 8080 config at a start: switch-model.sh's default {m.group(1)} (a switch replaces it or sets STRATA_CONFIG)")
    if 'STRATA_PORT=$PORT STRATA_CONFIG=$STRATA_CFG "$WS/run-strata.sh" start' not in t["switch_model"]:
        bad.append("switch-model.sh does not start run-strata.sh with STRATA_CONFIG")
    if RS_ENV_LINE not in t["run_strata"]:
        bad.append("run-strata.sh's mapfile line (every key of the config's env) is not there")
    if RS_START not in t["run_strata"]:
        bad.append("run-strata.sh does not start server.py with env \"${envs[@]}\"")
    for k in ("run_strata", "switch_model", "phase_end", "ensure"):
        if re.search(r"(^|[\s;&|(])env -i\b", t[k], re.M) or re.search(r"\bunset\s+[^\n#]*\bSTRATA_(STREAM_WRITE_TIMEOUT_S|BLOCKING_CONSOLE)\b", t[k]) \
           or re.search(r"\bfor v in \$\(compgen -e \| grep '\^STRATA_'\)", t[k]):
            bad.append(f"{Path(f[k]).name} clears the environment or unsets a STRATA_ key")
        for p in SERVER_PINS:
            if re.search(rf"\b{p}=", t[k]):
                bad.append(f"{Path(f[k]).name} sets {p} itself")
    try:
        cfg = json.loads(Path(cfg_path).read_text())
        envs = [f"{k}={v}" for k, v in cfg.get("env", {}).items()]   # run-strata.sh's own one-line extraction
    except (OSError, ValueError) as e:
        cfg, envs = {}, []
        bad.append(f"the config {cfg_path} cannot be read ({type(e).__name__})")
    for p, v in SERVER_PINS.items():
        if f"{p}={v}" not in envs:
            bad.append(f"run-strata.sh's extraction of {Path(cfg_path).name} gives no {p}={v}")
    if 'os.environ.get("STRATA_STREAM_WRITE_TIMEOUT_S"' not in t["server"] or 'os.environ.get("STRATA_BLOCKING_CONSOLE")' not in t["server"]:
        bad.append("the port's server.py does not read both pins from os.environ")
    if "phase 4 gap end" in t["port_gap4"] and "strata-ensure" in t["port_gap4"]:
        info.append("port_gap4.sh end brings 8080 back through strata-ensure.sh (the same path)")
    fb = cfg.get("fallback")
    if fb:
        try:
            fe = json.loads(Path(fb).read_text()).get("env", {})
            has = [p for p, v in SERVER_PINS.items() if fe.get(p) == v]
            info.append(f"the config's fallback {Path(fb).name} (run-strata.sh starts it when the 4060 Ti is short of memory) carries "
                        f"{len(has)} of the 2 pins" + ("" if len(has) == 2 else f" (missing: {', '.join(p for p in SERVER_PINS if p not in has)}; "
                        "its own older server tree - FLAG for Karl)"))
        except (OSError, ValueError):
            info.append(f"the config's fallback {fb} cannot be read")
    line = ("LAUNCHER PATH OK: strata-ensure.sh -> phase_end.sh ondemand keep -> switch-model.sh strata -> run-strata.sh start "
            "(mapfile of the config's env -> setsid nohup env \"${envs[@]}\" server.py); P2's config gives "
            + ", ".join(f"{p}={v}" for p, v in SERVER_PINS.items()) + "; the port's server.py reads both"
            if not bad else "LAUNCHER PATH FAILED: " + "; ".join(bad))
    return not bad, line, info


def cmd_launcher(a):
    files = {k: v for k, v in (("run_strata", a.run_strata), ("switch_model", a.switch_model), ("phase_end", a.phase_end),
                               ("ensure", a.ensure)) if v}
    ok, line, info = launcher_state(a.config, files)
    print(line)
    for x in info:
        print(f"  (info) {x}")
    gate(a, "PASS" if ok else "FAIL", (line + ("; (info) " + "; ".join(info) if info else ""))[:700])
    return 0


def srvpins_state(dump):
    """(ok, line): the served start's server process (and, INFO, its engine) has both pins (armenv --dump)"""
    try:
        d = json.loads(Path(dump).read_text())
    except (OSError, ValueError):
        return False, "no environment record (armenv --dump)"
    if len(d.get("procs") or []) != 1:
        return False, f"{len(d.get('procs') or [])} engine records (want 1)"
    p = d["procs"][0]
    srv, eng = p.get("server") or {}, p.get("engine") or {}
    bad = [f"server {k}={srv.get(k, 'unset')} (want {v})" for k, v in SERVER_PINS.items() if srv.get(k) != v]
    einf = ", ".join(f"{k}={eng.get(k, 'unset')}" for k in SERVER_PINS)
    return not bad, ("the server process (pid's parent server.py) has " + ", ".join(f"{k}={v}" for k, v in SERVER_PINS.items())
                     + f" in /proc (engine, info: {einf})" if not bad else "; ".join(bad))


def cmd_srvpins(a):
    ok, line = srvpins_state(a.env)
    print(f"srvpins: {line} -> {'PASS' if ok else 'FAIL'}")
    gate(a, "PASS" if ok else "FAIL", line[:400])
    return 0


# ------------------------------------------------------------------------------------------------ PART 2: tool calls
def toolcalls_state(tb, tp):
    """g16's rule (work/r22/g16_rules.py toolcalls, port0211_rules.py toolcalls): the port's spurious <= the daily's, lost <=,
    the same response count, no errors - g17's tool_counts on toolrecovery_live.py's records"""
    nb, sb, lb, eb = ru().g17.tool_counts(tb)
    np_, sp_, lp_, ep = ru().g17.tool_counts(tp)
    ok = nb == np_ and nb > 0 and sp_ <= sb and lp_ <= lb and ep == 0 and eb == 0
    return ok, (f"the daily (TB) {nb} responses: {sb} with a spurious call, {lb} with a lost call, {eb} errors; the port (TP) {np_}: "
                f"{sp_} spurious, {lp_} lost, {ep} errors (rule: the port's spurious <= the daily's and lost <= the daily's)")


def cmd_toolcalls(a):
    try:
        ok, line = toolcalls_state(a.tb, a.tp)
        st = "PASS" if ok else "FAIL"
    except (OSError, ValueError, KeyError) as e:
        st, line = "NOT-DECIDED", f"the tool-call records cannot be read ({type(e).__name__}: {str(e)[:120]})"
    print(f"toolcalls: {line} -> {st}")
    gate(a, st, line[:500])
    return 0


# ------------------------------------------------------------------------------------------------ PART 2: the tool-call rule
# (Karl 11-20, option 1: "Confirm every LOST by replaying the reply through that arm's own parser; any confirmed lost call is
# still a FAIL on its own. Judge spurious calls one-sided (port not worse than the daily), pooled over runs, noting that the
# prompts asking for unfenced tool-call markup produce them on both builds by design.") Added 11-20 afternoon by
# scratch/rule/edit_rules.py; g16's count rule (toolcalls_state above) is kept for reference, not used by the gate.
TOOLREC = WS / "work/r22/toolrecovery/toolrecovery_live.py"
TOKPY = WS / "strata-r26p0217/terminal/tools/strata_tokenizer.py"
TOKDIR = WS / "bringup/out/r20a/pack/tokenizer"
CALL_STATES = ("call", "rcall", "ucall", "invoke", "json")    # (frontend.py OutputParser.state: inside a call)
TC_ALPHA = 0.05
TC_POOL_GLOBS = ("results/r25/gate-0216s2c*/toolcalls", "results/r26/gate-0217s2c*/toolcalls")
TC_RUN_NAMES = {"results/r25/gate-0216s2c-prev-1120-053252": "v0.2.16 run 1", "results/r25/gate-0216s2c": "v0.2.16 run 2",
                "results/r26/gate-0217s2c": "v0.2.17 run 1"}
UNFENCED = ("j-explain-unfenced", "o-test-unfenced")
UNFENCED_NOTE = ("the unfenced-markup prompts (j-explain-unfenced, o-test-unfenced: they ask for tool-call markup without a fence) "
                 "produce spurious calls on both builds by design")
TRL_ARGS = {"model": "strata-qwen3.8-flash-next-iq3s", "stream": 1, "max_tokens": 0, "no_seed": False, "seed_base": 2810000}
REGRESSION = "a possible port parser regression (Karl decides)"
TC_REPEAT_NOTE = ("the runs repeat the same seeded requests (one seed per prompt and repeat, the same on both arms and in every run): "
                  "the pooled counts are repeats, not independent draws, so the p-value and the power assume an independence they do "
                  "not have (how to pool and which test: Karl decides, S2 of the rule review 11-20)")


def trl():
    """work/r22/toolrecovery/toolrecovery_live.py (its module level only defines the prompts and the shapes: no file is read, no
    request sent at import)"""
    if "trl" not in _M:
        spec = importlib.util.spec_from_file_location("toolrecovery_live_g17c", TOOLREC)
        m = importlib.util.module_from_spec(spec)
        sys.modules["toolrecovery_live_g17c"] = m
        spec.loader.exec_module(m)
        _M["trl"] = m
    return _M["trl"]


def reftok():
    """the port tree's reference tokenizer with the pack's files, built as serve/server.py builds it (CPU only)"""
    if "tok" not in _M:
        spec = importlib.util.spec_from_file_location("strata_tokenizer_g17c", TOKPY)
        m = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(m)
        vocab = json.loads((TOKDIR / "vocab.json").read_text(encoding="utf-8"))
        toks = [None] * len(vocab)
        for t, i in vocab.items():
            toks[i] = t
        tcfg = json.loads((TOKDIR / "tokenizer.json").read_text(encoding="utf-8"))
        _M["tok"] = m.Tokenizer(toks, (TOKDIR / "merges.txt").read_text(encoding="utf-8").split("\n"),
                                json.loads((TOKDIR / "token_type.json").read_text()), tcfg.get("pre") or "qwen35",
                                tcfg.get("special_ids") or None)
    return _M["tok"]


def chat_parser(cfg_path):
    """(make(body) -> (parser, declared names), the tree's frontend.py): THE ARM'S OWN PARSER built as its chat route builds it
    (strata-r26p0217 server.py: parser_cls(thinking, tools=with_history_tools(tools, req), stream_tools=True,
    recover=tool_call_recovery, declared_only=True (the chat route), deferred=False), undeclared_calls on when the config says
    "call" (the request declares tools, no stop strings, no forced tool_choice) - the reviewer's feed.py method, 11-20); the
    tools are the request's own, converted by the tree's own openai_to_messages; a tree without with_history_tools (the daily's)
    takes them as they are"""
    cfg = json.loads(Path(cfg_path).read_text())
    srv = Path(cfg["server"]).parent
    fe = srv / "frontend.py"
    key = "frontend_g17c_" + hashlib.sha256(str(fe).encode()).hexdigest()[:10]
    if key not in _M:
        spec = importlib.util.spec_from_file_location(key, fe)
        m = importlib.util.module_from_spec(spec)
        sys.modules[key] = m
        spec.loader.exec_module(m)
        _M[key] = m
    m = _M[key]
    api = srv / "server_parts" / "http_api.py"
    wht = history_tools_of(api) if api.exists() else None
    recover = bool(cfg.get("tool_call_recovery", True))
    und = cfg.get("undeclared_tool_calls") == "call"
    has_def = "deferred" in inspect.signature(m.OutputParser.__init__).parameters

    def make(body):
        _msgs, tools, _kw = m.openai_to_messages(dict(body))
        tl = wht(tools, body) if wht else tools
        kw = dict(thinking=True, tools=tl, stream_tools=True, recover=recover, declared_only=True)
        if has_def:
            kw["deferred"] = False
        p = m.OutputParser(**kw)
        if hasattr(p, "undeclared_calls"):
            p.undeclared_calls = und
        return p, {t.get("name") for t in tl or [] if isinstance(t, dict)}
    return make, fe


def rebuilt_body(rec):
    """(body, why): the record's own request, rebuilt by toolrecovery_live.py's build_body from its prompt (id, shape), its repeat
    and the gate's arguments (2C runs it with --reps 2 and the defaults: stream 1, seed base 2810000); why = None, or why the
    record cannot be replayed. The tools: the record's own "tools" when it has them (the client records them from 11-20;
    a jan-shape record holds the tool NAMES only - {"type": "function", "function": {"name": N, "parameters": {"type":
    "object"}}}, never the definitions, which come from Jan's own files and the research tools' folder: the replay then
    knows which names are declared, not their argument schemas); else the shape's (opencode / dsh: rebuilt from their
    recorded requests); a jan-shape record without them is NOT rebuilt"""
    T = trl()
    ps = [p for p in T.P if p["id"] == rec.get("id") and p["shape"] == rec.get("shape")]
    if len(ps) != 1:
        return None, f"no single prompt {rec.get('shape')}/{rec.get('id')} in toolrecovery_live.py"
    if rec.get("tools"):   # (11-20) the client records the tools each request sent: the record alone replays, jan's shape too
        cache = {rec["shape"]: ([], rec["tools"], {})}
    elif rec.get("shape") == "jan":
        return None, ("a jan-shape request without its tools in the record (records before 11-20): its tools come from Jan's own "
                      "files, not read by this gate")
    else:
        cache = {rec["shape"]: T.SHAPES[rec["shape"]](dt.date.today())}
    body = T.build_body(ps[0], cache, argparse.Namespace(**TRL_ARGS), int(rec.get("rep", 0)))
    if body.get("seed") != rec.get("seed"):
        return None, f"the rebuilt request's seed {body.get('seed')} is not the record's {rec.get('seed')}"
    return body, None


def replay(rec, cfg_path):
    """(CONFIRMED LOST / NO CALL / NOT DECIDED, detail): a LOST / LOST? response replayed through THAT ARM'S OWN PARSER - the
    record's reasoning (and its content after </think>) tokenized by the reference tokenizer and pushed token by token through an
    incremental UTF-8 decoder (as the server's Detokenizer feeds it), then finish(the record's finish reason). CONFIRMED LOST =
    the parser parsed a call for a declared tool that is not among the reply's calls, or it held one at the stop (in a call state
    or pending, its name declared). Otherwise NO CALL (the model's, INFO). The record must hold enough: the whole reasoning (the
    client keeps its last 20,000 characters), a rebuildable request (not jan's), its seed = the rebuilt request's"""
    import codecs
    rs = rec.get("reasoning") or ""
    if rec.get("reasoning_chars") is not None and rec["reasoning_chars"] > len(rs):
        return "NOT DECIDED", f"the record keeps only the reasoning's last {len(rs)} of {rec['reasoning_chars']} characters"
    body, why = rebuilt_body(rec)
    if why:
        return "NOT DECIDED", why
    try:
        make, fe = chat_parser(cfg_path)
        p, declared = make(body)
        tok = reftok()
    except Exception as e:  # noqa: BLE001 - a tree or tokenizer that does not load: not decided, never a crash
        return "NOT DECIDED", f"the arm's parser or the tokenizer could not be loaded ({type(e).__name__}: {str(e)[:100]})"
    text = rs + ("\n</think>\n\n" + rec["content"] if rec.get("content") else "")
    inc = codecs.getincrementaldecoder("utf-8")(errors="replace")
    evs, states = [], []
    for t in tok.encode(text, parse_special=True):
        evs += p.feed(inc.decode(tok.token_bytes(t)))
        states.append(p.state)
    st, buf, pend = p.state, p.buf, len(getattr(p, "pending", []) or [])
    evs += p.finish(rec.get("finish"))
    calls = [e.call.name for e in evs if e.kind == "tool_call"]
    got = {c.get("name") for c in rec.get("calls") or []}
    miss = [c for c in calls if c not in got]
    rel = fe.relative_to(WS) if fe.is_relative_to(WS) else fe
    where = f"{rel}: state at the stop {st!r}, {pend} pending, the first call state at token {next((i for i, s in enumerate(states) if s in CALL_STATES), None)}"
    if miss:
        md = [c for c in miss if c in declared]
        if md:
            return "CONFIRMED LOST", f"the arm's own parser parses {md} (declared) - not in the reply ({where})"
        return "NOT DECIDED", f"the arm's own parser parses {miss}, not declared tools - outside this rule ({where})"
    if st in CALL_STATES or pend:
        m_ = re.search(r"<function=([^>\s]+)", buf or "")
        if m_ and m_.group(1) in declared:
            return "CONFIRMED LOST", f"the arm's own parser holds a call for {m_.group(1)!r} (declared) at the stop ({where})"
        return "NOT DECIDED", f"the arm's own parser holds call markup at the stop, its tool {m_.group(1) if m_ else 'unnamed'!r} not a declared one ({where})"
    return "NO CALL", f"the arm's own parser never held or parsed a call: the model ended without one ({where})"


def fisher_greater(x, n1, y, n0):
    """the one-sided Fisher exact p-value of 'the port's rate (x of n1) is greater than the daily's (y of n0)': P(X >= x) under
    the hypergeometric law of the margins (exact, with integers)"""
    k, n = x + y, n1 + n0
    tot = math.comb(n, k)
    return sum(math.comb(n1, i) * math.comb(n0, k - i) for i in range(x, min(k, n1) + 1)) / tot


def fisher_power(n1, n0, p1, p0, alpha=TC_ALPHA):
    """the exact power of fisher_greater at alpha for true rates p1 (port) and p0 (daily) at these counts"""
    crit = {}
    pw = 0.0
    b1 = [math.comb(n1, i) * p1 ** i * (1 - p1) ** (n1 - i) for i in range(n1 + 1)]
    b0 = [math.comb(n0, j) * p0 ** j * (1 - p0) ** (n0 - j) for j in range(n0 + 1)]
    for j in range(n0 + 1):
        if b0[j] < 1e-12:
            continue
        lo = None   # the smallest x that rejects at this j (the p-value falls as x grows)
        for i in range(n1 + 1):
            if fisher_greater(i, n1, j, n0) <= alpha:
                lo = i
                break
        crit[j] = lo
        if lo is not None:
            pw += b0[j] * sum(b1[lo:])
    return pw


def tc_run(d):
    """(name, the port's build, TB rows, TP rows) of one stored 2C-serve tool-call folder (OUTDIR/toolcalls), or None"""
    d = Path(d)
    tb, tp = sorted((d / "TB").glob("live-*.jsonl")), sorted((d / "TP").glob("live-*.jsonl"))
    if len(tb) != 1 or len(tp) != 1:
        return None
    o = d.parent
    rel = str(o.relative_to(WS)) if o.is_relative_to(WS) else str(o)
    build = "?"
    try:
        c = json.loads((o / "configs" / "TP.json").read_text())
        g = read_gates(o)
        build = f"{Path(c['exe']).parent.name} {(g.get('build_p2') or ('', ''))[1].split(' ')[1] if g.get('build_p2') else ''}".strip()
    except (OSError, ValueError, KeyError, IndexError):
        pass
    return TC_RUN_NAMES.get(rel, rel), build, read_jsonl(tb[0]), read_jsonl(tp[0]), rel


def t0_of(o):
    """a run's gap start (OUTDIR/t0.txt's epoch seconds; 0 when there is none)"""
    try:
        return int((Path(o) / "t0.txt").read_text().split()[0])
    except (OSError, ValueError, IndexError):
        return 0


def spur_of(rows):
    return [r for r in rows if r["verdict"].startswith("SPURIOUS") or any(f.startswith("SPURIOUS") for f in r.get("flags") or [])]


def toolcalls_rule(tb, tp, cfg_tb=None, cfg_tp=None, pool_globs=TC_POOL_GLOBS):
    """(PASS / FAIL / NOT-DECIDED, gate line, report lines, data) - the docstring's PART 2 toolcalls rule (Karl 11-20, option 1)"""
    tb, tp = Path(tb), Path(tp)
    o = tp.parents[2]
    cfg_tb = cfg_tb or o / "configs" / "TB.json"
    cfg_tp = cfg_tp or o / "configs" / "TP.json"
    rb, rp = read_jsonl(tb), read_jsonl(tp)
    nb, np_ = len(rb), len(rp)
    eb, ep = sum(r["verdict"] == "ERROR" for r in rb), sum(r["verdict"] == "ERROR" for r in rp)
    bad, nd, rep = [], [], []
    if nb != np_ or nb == 0:
        bad.append(f"not the same responses: the daily {nb}, the port {np_}")
    if eb or ep:
        bad.append(f"errors: the daily {eb}, the port {ep}")
    # (a) every LOST / LOST? replayed through that arm's own parser
    rl = {}
    for arm, rows, cfg in (("TB", rb, cfg_tb), ("TP", rp, cfg_tp)):
        rl[arm] = []
        for r in rows:
            if r["verdict"].startswith("LOST"):
                v, why = replay(r, cfg) if Path(cfg).exists() else ("NOT DECIDED", f"the arm's config {cfg} is missing")
                rl[arm].append((f"{r['shape']}/{r['id']} r{r['rep']} (seed {r.get('seed')}) {r['verdict']}", v, why))
    # (S1 of the rule review 11-20) a port LOST that the port's own parser replays to NO CALL is replayed AGAIN through THE
    # DAILY'S parser (the P028x tree, built as its chat route builds it): the record's text is the port parser's own output, so
    # a call the port's parser wrongly takes as text replays to NO CALL there - only the daily's parser can see it. The daily's
    # parser parses or holds a declared call -> NOT DECIDED, "a possible port parser regression (Karl decides)"; it cannot
    # replay it -> NOT DECIDED (the guard did not run); only NO CALL on both stays NO CALL. Never NO CALL by default.
    for i_, (a_, v_, w_) in enumerate(rl["TP"]):
        if v_ != "NO CALL":
            continue
        r_ = next(r for r in rp if f"{r['shape']}/{r['id']} r{r['rep']} (seed {r.get('seed')}) {r['verdict']}" == a_)
        v2, w2 = replay(r_, cfg_tb) if Path(cfg_tb).exists() else ("NOT DECIDED", f"the daily's config {cfg_tb} is missing")
        if v2 == "CONFIRMED LOST":
            rl["TP"][i_] = (a_, "NOT DECIDED", f"{REGRESSION}: the port's own parser lets it go ({w_[:160]}); THE DAILY'S parser: {w2[:200]}")
        elif v2 != "NO CALL":
            rl["TP"][i_] = (a_, "NOT DECIDED", f"the daily's parser (the guard of a port NO CALL) did not confirm NO CALL: {w2[:200]}")
        else:
            rl["TP"][i_] = (a_, v_, f"{w_}; the daily's parser (the guard): NO CALL too")
    conf = [x for x in rl["TP"] if x[1] == "CONFIRMED LOST"]
    reg = [x for x in rl["TP"] if x[1] == "NOT DECIDED" and x[2].startswith(REGRESSION)]
    ndl = [x for x in rl["TP"] if x[1] == "NOT DECIDED" and not x[2].startswith(REGRESSION)]
    if conf:
        bad.append(f"{len(conf)} CONFIRMED LOST call(s) on the port: {'; '.join(f'{a} -> {w[:120]}' for a, _v, w in conf)[:300]}")
    if reg:
        nd.append(f"{len(reg)} LOST case(s) on the port: {REGRESSION} - the daily's parser parses or holds a declared call the port's "
                  f"does not: {'; '.join(a for a, _v, _w in reg)[:240]}")
    if ndl:
        nd.append(f"{len(ndl)} LOST case(s) on the port not replayable: {'; '.join(f'{a}: {w[:100]}' for a, _v, w in ndl)[:300]}")
    for arm in ("TB", "TP"):
        for a_, v_, w_ in rl[arm]:
            rep.append(f"  LOST replay {arm} {a_}: {v_} - {w_}")
    # (b) spurious, one-sided, pooled over every stored 2C-serve tool-call run (+ this run if it is not one of them)
    runs, seen = [], set()
    for gl in pool_globs:
        for d in sorted(WS.glob(gl)):
            x = tc_run(d)
            if x and x[4] not in seen:
                seen.add(x[4])
                runs.append(x)
    runs.sort(key=lambda r: (t0_of(WS / r[4]), r[4]))   # (in the order the runs were made: their gaps' t0.txt)
    cur = str(o.relative_to(WS)) if o.is_relative_to(WS) else str(o)
    if cur not in seen:
        runs.append((f"this run ({cur})", "this run's TP", rb, rp, cur))
    sb = sum(len(spur_of(r[2])) for r in runs)
    sp = sum(len(spur_of(r[3])) for r in runs)
    Nb = sum(len(r[2]) for r in runs)
    Np = sum(len(r[3]) for r in runs)
    pv = fisher_greater(sp, Np, sb, Nb) if Np and Nb else 1.0
    p0 = sb / Nb if Nb else 0.0
    pw2 = fisher_power(Np, Nb, min(1.0, 2 * p0), p0) if Nb and p0 > 0 else None
    pw3 = fisher_power(Np, Nb, min(1.0, 3 * p0), p0) if Nb and p0 > 0 else None
    worse = pv < TC_ALPHA
    if worse:
        bad.append(f"spurious: the port {sp}/{Np} worse than the daily {sb}/{Nb} (one-sided Fisher p {pv:.4f} < {TC_ALPHA}, pooled over {len(runs)} runs)")
    uf_b = sum(sum(1 for x in spur_of(r[2]) if x["id"] in UNFENCED) for r in runs)
    uf_p = sum(sum(1 for x in spur_of(r[3]) if x["id"] in UNFENCED) for r in runs)
    builds = {}
    for name, build, b_, p_, _rel in runs:
        k = build.split(" ")[0] if build else "?"
        e = builds.setdefault(k, [0, 0, 0, 0, []])
        e[0] += len(spur_of(b_)); e[1] += len(b_); e[2] += len(spur_of(p_)); e[3] += len(p_); e[4].append(name)
    per_build = "; ".join(f"{k} ({', '.join(v[4])}): the daily {v[0]}/{v[1]}, the port {v[2]}/{v[3]}, one-sided p "
                          f"{fisher_greater(v[2], v[3], v[0], v[1]):.3f}" for k, v in builds.items())
    rep += [f"  run {name} (port {build}): the daily {len(spur_of(b_))}/{len(b_)} spurious, the port {len(spur_of(p_))}/{len(p_)}"
            + (" - the port's spurious: " + ", ".join(f"{x['id']} r{x['rep']}" for x in spur_of(p_)) if spur_of(p_) else "")
            for name, build, b_, p_, _rel in runs]
    # (S2, INFO) paired per item: the same seeded request (shape, prompt, repeat) on both arms of a run
    ikey = lambda r: (r["shape"], r["id"], r["rep"])   # noqa: E731
    pairs = {"both": 0, "port": 0, "daily": 0, "n": 0}
    items = {}
    seeds = set()
    for _n, _b, b_, p_, _rel in runs:
        sb_, sp_ = {ikey(x) for x in spur_of(b_)}, {ikey(x) for x in spur_of(p_)}
        ks = {ikey(x) for x in b_} & {ikey(x) for x in p_}
        seeds |= {(ikey(x), x.get("seed")) for x in b_ + p_}
        pairs["n"] += len(ks)
        for k in ks:
            pairs["both"] += k in sb_ and k in sp_
            pairs["port"] += k in sp_ and k not in sb_
            pairs["daily"] += k in sb_ and k not in sp_
            e = items.setdefault(k, [False, False])
            e[0] |= k in sb_
            e[1] |= k in sp_
    nk = len(items)
    one_seed = len(seeds) == len({k for k, _s in seeds})
    it_po = sum(1 for d_, p_ in items.values() if p_ and not d_)
    it_do = sum(1 for d_, p_ in items.values() if d_ and not p_)
    it_bo = sum(1 for d_, p_ in items.values() if d_ and p_)
    paired = (f"paired per item (INFO): of {nk} distinct seeded requests, spurious on the port only {it_po}, on the daily only "
              f"{it_do}, on both {it_bo}; per run and request ({pairs['n']} pairs): the port only {pairs['port']}, the daily only "
              f"{pairs['daily']}, both {pairs['both']}" + ("" if one_seed else " (NOTE: a request with more than one seed across the runs)"))
    rep.insert(0, f"  {paired}")
    rep.insert(1, f"  NOTE: {TC_REPEAT_NOTE}")
    st = "FAIL" if bad else "NOT-DECIDED" if nd else "PASS"
    lost_txt = ("; ".join(f"{a} {v}" for a, v, _w in rl["TP"]) or "none") + (" | the daily: " + "; ".join(f"{a} {v}" for a, v, _w in rl["TB"])
                                                                             if rl["TB"] else "")
    spur_txt = (f"spurious pooled over {len(runs)} runs ({', '.join(r[0] for r in runs)}): the daily {sb}/{Nb}, the port {sp}/{Np}, "
                f"one-sided Fisher (H1: the port's rate > the daily's) p {pv:.3f} at alpha {TC_ALPHA} -> {'WORSE' if worse else 'not worse'}"
                + (f" (power at these counts: {100 * pw2:.0f} % for a doubled rate, {100 * pw3:.0f} % for a tripled one, vs the daily's "
                   f"{100 * p0:.1f} %)" if pw2 is not None else "")
                + f"; of them on the unfenced-markup prompts: the daily {uf_b}, the port {uf_p}; NOT INDEPENDENT DRAWS (the same "
                f"{nk} seeded requests repeat in every run) - {paired}")
    line = (f"TOOL-CALL RULE (Karl 11-20, option 1): {'; '.join(bad + nd) + ' - ' if bad or nd else ''}LOST replayed with each arm's "
            f"own parser - the port: {lost_txt}; {spur_txt}; this run the daily {nb} responses ({eb} errors), the port {np_} ({ep} errors); "
            f"{UNFENCED_NOTE}")
    data = {"state": st, "lost": rl, "pooled": {"daily": [sb, Nb], "port": [sp, Np], "p": pv, "power2": pw2, "power3": pw3,
                                                 "runs": [(r[0], r[1]) for r in runs]}, "per_build": per_build,
            "paired": {"items": nk, "port_only": it_po, "daily_only": it_do, "both": it_bo, "run_pairs": pairs, "one_seed": one_seed},
            "unfenced": {"daily": uf_b, "port": uf_p}}
    report = [line, f"  per build (INFO): {per_build}", f"  NOTE: {UNFENCED_NOTE}"] + rep   # (rep starts with the paired INFO)
    return st, line, report, data


def cmd_toolcalls2(a):
    try:
        st, line, report, _d = toolcalls_rule(a.tb, a.tp)
    except (OSError, ValueError, KeyError) as e:
        st, line, report = "NOT-DECIDED", f"the tool-call records cannot be read ({type(e).__name__}: {str(e)[:120]})", []
    print(f"toolcalls: {line} -> {st}")
    for x in report[1:]:
        print(x)
    gate(a, st, line[:900])
    return 0


def cmd_redecide(a):
    """a desk re-decide of a stored 2C-serve run with the tool-call rule of 11-20: reads OUTDIR, writes only --out (never the
    run's own decision / verdict / gates files)"""
    o = Path(a.outdir)
    tb, tp = sorted((o / "toolcalls" / "TB").glob("live-*.jsonl")), sorted((o / "toolcalls" / "TP").glob("live-*.jsonl"))
    if len(tb) != 1 or len(tp) != 1:
        print(f"redecide: {o} has not one TB and one TP record file")
        return 1
    st, line, report, data = toolcalls_rule(tb[0], tp[0])
    g0 = read_gates(o)
    stage, parts, lines, rl_, res, verdict = decide(o, gates_override={"toolcalls": (st, line[:900])})
    out = Path(a.out)
    txt = [f"RE-DECIDE {time.strftime('%Y-%m-%d %H:%M')} (desk, CPU only) of {o.relative_to(WS) if o.is_relative_to(WS) else o} with "
           "THE TOOL-CALL RULE OF 11-20 (Karl, option 1; work/r26/gate-0217s2c-rulestage/gate0217s2c_rules.py redecide). The run's "
           "own decision.txt / verdict.txt / gates.txt are NOT changed; this file is the only output. Its rules.txt is the text frozen "
           "at the run's start, so decide's 'rule text differs' FLAG is expected here (the rule changed after the run, by Karl's decision).",
           f"THE RULES: {Path(__file__).resolve().relative_to(WS) if Path(__file__).resolve().is_relative_to(WS) else Path(__file__)} "
           f"sha256 {sha(Path(__file__).resolve(), 12)} (the file that wrote this re-decide)",
           f"THE ORIGINAL toolcalls GATE: {g0.get('toolcalls', ('MISSING', ''))[0]} {g0.get('toolcalls', ('', ''))[1][:300]}",
           f"THE ORIGINAL VERDICT: {(o / 'verdict.txt').read_text().splitlines()[0] if (o / 'verdict.txt').exists() else 'missing'}",
           f"THE NEW toolcalls GATE: {st}", *report, "", "THE RE-DECIDED VERDICT (verdict.txt's form):", *verdict, "",
           "THE RE-DECIDED DECISION (decision.txt's form):", *lines]
    out.write_text("\n".join(txt) + "\n")
    print(f"redecide: {out} written - toolcalls {st}; verdict: {verdict[0] if verdict else '?'}")
    return 0


INFO_MARKUP = ("STRICT NOT STOP", "STRICT NO CALL", "MALFORMED")


def arm_strict(cfg_path):
    """(the arm's reader: reader(text, finish, tools) -> (call names, strict-form block ends), CALL_START, the file) from
    the config's server's serve/frontend.py, loaded read-only under its own module name (its module level needs only the
    standard library and jinja2). The reader is the server's own OutputParser as the server builds it for a chat request
    (thinking off: the reply's text only; stream_tools; recover = the config's tool_call_recovery, default on as the
    server's; declared_only; undeclared_calls on), fed the text, then finish(finish reason) - and strict_call_end (with
    final=True where the tree takes it) for each <tool_call> in the text."""
    cfg = json.loads(Path(cfg_path).read_text())
    fe = Path(cfg["server"]).parent / "frontend.py"
    recover = bool(cfg.get("tool_call_recovery", True))
    key = "frontend_g17c_" + hashlib.sha256(str(fe).encode()).hexdigest()[:10]
    if key not in _M:
        spec = importlib.util.spec_from_file_location(key, fe)
        m = importlib.util.module_from_spec(spec)
        sys.modules[key] = m            # (its dataclasses look their module up)
        spec.loader.exec_module(m)
        _M[key] = m
    m = _M[key]
    f = m.strict_call_end
    fin = "final" in inspect.signature(f).parameters
    strict = (lambda t: f(t, final=True)) if fin else f

    def reader(text, finish, tools):
        p = m.OutputParser(thinking=False, tools=tools, stream_tools=True, recover=recover, declared_only=True)
        p.undeclared_calls = True
        evs = p.feed(text) + p.finish(finish)
        calls = [e.call.name for e in evs if e.kind == "tool_call"]
        ends, i = [], text.find(m.CALL_START)
        while i >= 0:
            e = strict(text[i + len(m.CALL_START):])
            if e >= 0:
                ends.append((i, i + len(m.CALL_START) + e))
            i = text.find(m.CALL_START, i + 1)
        return calls, ends
    return reader, m.CALL_START, fe


def classify_markup(text, finish, reader, tools=()):
    """(verdict, detail) of call markup the server left as text, by the arm's own parser (arm_strict's reader)"""
    calls, ends = reader(text, finish, list(tools))
    if calls:
        return "LOST", (f"the arm's own parser makes {calls[:3]} call(s) of this {finish!r} turn, the server sent it as text: "
                        f"{text[ends[0][0]:ends[0][1]][:90] if ends else text[:90]!r}")
    if not ends:
        return "MALFORMED", f"no block in the strict form (the arm's strict_call_end), no call by its parser: left as text is right - {text[:80]!r}"
    if finish != "stop":
        return "STRICT NOT STOP", f"a strict-form block on a turn that ended {finish!r} (stop turns only; the arm's parser: text): right"
    return "STRICT NO CALL", f"a strict-form block the arm's parser reads as text on a stop turn: right - {text[ends[0][0]:ends[0][1]][:80]!r}"


def undecl_state(d, server_texts=(), cfg=None):
    """(PASS / FAIL / NOT-DECIDED, line, counts) of serve_client.py undecl's records (part 2's strict-rule rule)"""
    d = Path(d)
    recs = read_jsonl(d / "undecl.jsonl")
    if len(recs) != 10:
        return "NOT-DECIDED", f"the probe did not finish ({len(recs)} of 10 records)", {}
    tree = None
    if any(r["verdict"] == "MARKUP" for r in recs):
        try:
            strict, cs, tree = arm_strict(cfg) if cfg else (None, None, None)
        except Exception as e:  # noqa: BLE001 - a tree that does not load: not decided, never a crash
            strict, cs, tree = None, None, f"{type(e).__name__}: {str(e)[:100]}"
        if strict is None:
            return "NOT-DECIDED", f"call markup left as text, and the arm's own parser could not be loaded ({tree or 'no --config'})", {}
        for r in recs:
            if r["verdict"] == "MARKUP":
                r["verdict"], r["detail"] = classify_markup(r.get("content") or "", r.get("finish"), strict, r.get("tools") or ())
    try:
        m = json.loads((d / "metrics.json").read_text())
    except (OSError, ValueError):
        m = {}
    c = {}
    for kind in ("undecl", "decl"):
        for v in ("CALL", "LOST", "ERROR", "BAD ARGS", "WRONG TOOL", "NO CALL") + INFO_MARKUP:
            c[f"{kind} {v}"] = sum(1 for r in recs if r["kind"] == kind and r["verdict"] == v)
    cu, lu, cd, ld = c["undecl CALL"], c["undecl LOST"], c["decl CALL"], c["decl LOST"]
    err = c["undecl ERROR"] + c["decl ERROR"]
    before, after = (m.get("before") or {}).get(M_UNDECL), (m.get("after") or {}).get(M_UNDECL)
    delta = (after - before) if before is not None and after is not None else None
    if m.get("slog") and m.get("slog_from") is not None and m.get("slog_to") is not None:   # (the probe's own slice of the server log)
        try:
            with open(m["slog"], "rb") as f:
                f.seek(m["slog_from"])
                server_texts = [f.read(max(0, m["slog_to"] - m["slog_from"])).decode("utf-8", "replace")]
        except OSError:
            server_texts = []
    went = sum(int(x) for t in server_texts for x in WENT_RE.findall(t))
    bad = []
    if lu:
        bad.append(f"{lu} undeclared strict-form call(s) on a stop turn went back as text (LOST: {'; '.join(r['detail'][:80] for r in recs if r['kind'] == 'undecl' and r['verdict'] == 'LOST')[:200]})")
    if ld:
        bad.append(f"{ld} declared call(s) went back as text (LOST)")
    if err:
        bad.append(f"{err} request(s) failed")
    if delta is None:
        bad.append(f"no {M_UNDECL} in /metrics (before / after)")
    elif delta != cu:
        bad.append(f"{M_UNDECL} rose by {delta:g}, not by the {cu} undeclared call(s)")
    if server_texts and went != cu:
        bad.append(f"the server log's 'went out as call(s)' lines sum to {went}, not {cu}")
    info_u = ", ".join(f"{c['undecl ' + k]} {k.lower()}" for k in INFO_MARKUP if c["undecl " + k])
    txt = (f"undeclared: {cu} of 6 out as calls (name as written, the argument right), {lu} strict-form call(s) on a stop turn "
           f"back as text" + (f", left as text and right (INFO): {info_u}" if info_u else "") + f", {c['undecl NO CALL']} no "
           f"call, {c['undecl BAD ARGS']} bad args, {c['undecl WRONG TOOL']} wrong tool; declared: {cd} of 4 calls, {ld} lost; "
           + (f"markup classified by {Path(tree).relative_to(WS) if Path(tree).is_relative_to(WS) else tree}'s own OutputParser; " if tree else "")
           + f"{err} errors; {M_UNDECL} +{delta if delta is not None else '?'}; server log: {went} went out")
    if bad:   # (re-review: the reasons first, so the gate line's cut never drops them)
        return "FAIL", "; ".join(bad) + " - " + txt, c
    if cu == 0 or cd == 0:
        return "NOT-DECIDED", txt + (" - the model wrote no undeclared call" if cu == 0 else " - the model made no declared call"), c
    return "PASS", txt, c


def cmd_undecl(a):
    texts = []
    for f in a.serverlog or []:
        try:
            texts.append(Path(f).read_text(errors="replace"))
        except OSError:
            pass
    st, line, _ = undecl_state(a.dir, texts, a.config)
    print(f"undecl: {line} -> {st}")
    gate(a, st, line[:1000])
    return 0


def undrep_state(d, server_texts=(), cfg=None):
    """(PASS / FAIL / NOT-DECIDED, line, counts) of serve_client.py undrep's records (#6120's rule, the docstring's undrep_TP)"""
    d = Path(d)
    recs = read_jsonl(d / "undrep.jsonl")
    if len(recs) != UNDREP_N:
        return "NOT-DECIDED", f"the repeat probe did not finish ({len(recs)} of {UNDREP_N} records)", {}
    tree = None
    if any(r["verdict"] == "MARKUP" for r in recs):
        try:
            strict, cs, tree = arm_strict(cfg) if cfg else (None, None, None)
        except Exception as e:  # noqa: BLE001 - a tree that does not load: not decided, never a crash
            strict, cs, tree = None, None, f"{type(e).__name__}: {str(e)[:100]}"
        if strict is None:
            return "NOT-DECIDED", f"call markup left as text, and the arm's own parser could not be loaded ({tree or 'no --config'})", {}
        for r in recs:
            if r["verdict"] == "MARKUP":
                r["verdict"], r["detail"] = classify_markup(r.get("content") or "", r.get("finish"), strict, r.get("tools") or ())
    try:
        m = json.loads((d / "undrep-metrics.json").read_text())
    except (OSError, ValueError):
        m = {}
    c = {v: sum(1 for r in recs if r["verdict"] == v) for v in ("CALL", "LOST", "ERROR", "BAD ARGS", "WRONG TOOL", "NO CALL") + INFO_MARKUP}
    cr, lr, err = c["CALL"], c["LOST"], c["ERROR"]
    before, after = (m.get("before") or {}).get(M_UNDECL), (m.get("after") or {}).get(M_UNDECL)
    delta = (after - before) if before is not None and after is not None else None
    if m.get("slog") and m.get("slog_from") is not None and m.get("slog_to") is not None:   # (the probe's own slice of the server log)
        try:
            with open(m["slog"], "rb") as f:
                f.seek(m["slog_from"])
                server_texts = [f.read(max(0, m["slog_to"] - m["slog_from"])).decode("utf-8", "replace")]
        except OSError:
            server_texts = []
    went = sum(int(x) for t in server_texts for x in WENT_RE.findall(t))
    bad = []
    if lr:
        bad.append(f"{lr} repeated undeclared call(s) on a stop turn went back as text (LOST: {'; '.join(r['detail'][:80] for r in recs if r['verdict'] == 'LOST')[:200]})")
    if err:
        bad.append(f"{err} request(s) failed")
    if delta is None:
        bad.append(f"no {M_UNDECL} in /metrics (before / after)")
    elif delta != cr:
        bad.append(f"{M_UNDECL} rose by {delta:g}, not by the {cr} repeated call(s)"
                   + (" - the refused name was declared again from the history (v0.2.16's #4663 reading, not v0.2.17's #6120)"
                      if delta < cr else ""))
    if server_texts and went != cr:
        bad.append(f"the server log's 'went out as call(s)' lines sum to {went}, not {cr}")
    info_r = ", ".join(f"{c[k]} {k.lower()}" for k in INFO_MARKUP if c[k])
    txt = (f"#6120's repeat: {cr} of {UNDREP_N} refused-then-asked-again lookup_order calls out as calls (name as written, the "
           f"argument right), {lr} back as text" + (f", left as text and right (INFO): {info_r}" if info_r else "")
           + f", {c['NO CALL']} no call, {c['BAD ARGS']} bad args, {c['WRONG TOOL']} wrong tool; "
           + (f"markup classified by {Path(tree).relative_to(WS) if Path(tree).is_relative_to(WS) else tree}'s own OutputParser; " if tree else "")
           + f"{err} errors; {M_UNDECL} +{format(delta, 'g') if delta is not None else '?'} (counted as undeclared: the refused name not declared "
           f"again); server log: {went} went out")
    if bad:
        return "FAIL", "; ".join(bad) + " - " + txt, c
    if cr == 0:
        return "NOT-DECIDED", txt + " - the model did not repeat the call", c
    return "PASS", txt, c


def cmd_undrep(a):
    texts = []
    for f in a.serverlog or []:
        try:
            texts.append(Path(f).read_text(errors="replace"))
        except OSError:
            pass
    st, line, _ = undrep_state(a.dir, texts, a.config)
    print(f"undrep: {line} -> {st}")
    gate(a, st, line[:1000])
    return 0


HT_FUNCS = ("_history_call_names", "_result_text", "_refusal", "with_history_tools")


def history_tools_of(http_api):
    """the tree's with_history_tools (serve/server_parts/http_api.py) taken out with ast - its four functions and _REFUSAL, run
    alone with `re` (the module, whose imports need the whole terminal package, is never imported); None when the tree has none"""
    import ast
    src = Path(http_api).read_text()
    tree = ast.parse(src)
    keep = [n for n in tree.body if (isinstance(n, ast.FunctionDef) and n.name in HT_FUNCS)
            or (isinstance(n, ast.Assign) and any(isinstance(x, ast.Name) and x.id == "_REFUSAL" for x in n.targets))]
    if not any(isinstance(n, ast.FunctionDef) and n.name == "with_history_tools" for n in keep):
        return None
    ns = {"re": re}
    exec(compile(ast.Module(body=keep, type_ignores=[]), str(http_api), "exec"), ns)   # noqa: S102 - the tree's own functions
    return ns["with_history_tools"]


def undrep_case_state(cfg_path):
    """(PASS / FAIL / NOT-DECIDED, line): the docstring's undrep_case - the probe's requests on the config's own tree"""
    cfg = json.loads(Path(cfg_path).read_text())
    api = Path(cfg["server"]).parent / "server_parts" / "http_api.py"
    if not api.exists():
        return "NOT-DECIDED", f"{api} does not exist: no with_history_tools in this tree (nothing is declared from a history)"
    try:
        wht = history_tools_of(api)
    except (OSError, SyntaxError, KeyError) as e:
        return "NOT-DECIDED", f"{api}'s with_history_tools could not be taken out ({type(e).__name__}: {str(e)[:100]})"
    if wht is None:
        return "NOT-DECIDED", f"{api} has no with_history_tools (nothing is declared from a history in this tree)"
    S = sc()
    tools = [{"name": t["function"]["name"], "parameters": t["function"].get("parameters") or {}} for t in S.TOOLS]
    decl, ctl = [], []
    for name, _k, _st, _seed, code in S.undrep_plan():
        body = {"messages": S.undrep_messages(code)}
        decl.append(sorted(t.get("name") for t in wht(tools, body)))
        ok_ = S.undrep_messages(code, result='{"status": "shipped"}')
        ctl.append(sorted(t.get("name") for t in wht(tools, {"messages": ok_})))
    rel = Path(api).relative_to(WS) if Path(api).is_relative_to(WS) else api
    refused_out = all(d_ == [S.DECL] for d_ in decl)
    control_in = all(c_ == sorted([S.DECL, S.UNDECL]) for c_ in ctl)
    if refused_out and control_in:
        return "PASS", (f"{rel}'s own with_history_tools: lookup_order NOT declared in any of the {len(decl)} repeat requests (the client's "
                        f"'{UNDREP_REFUSAL}' is a refusal: #6120), declared when the same call has a result (the history rule is live) - "
                        "the probe is #6120's case on this tree")
    if control_in and not refused_out:
        return "FAIL", (f"{rel}'s own with_history_tools declares lookup_order from the refused call's history ({decl[0]}): v0.2.16's #4663 "
                        "reading - the repeat would go out as a DECLARED call, not #6120's case")
    return "NOT-DECIDED", f"{rel}: the history rule is not live for this request ({decl[0]} refused, {ctl[0]} with a result)"


def cmd_undrepcase(a):
    st, line = undrep_case_state(a.config)
    print(f"undrep_case: {line} -> {st}")
    gate(a, st, line[:600])
    return 0


def guard_state(f):
    try:
        d = json.loads(Path(f).read_text())
    except (OSError, ValueError):
        return "NOT-DECIDED", "no guard record"
    return ("PASS" if d.get("ok") else "FAIL"), " / ".join(d.get("lines") or [])[:400]


def cmd_guard(a):
    st, line = guard_state(a.file)
    print(f"guard: {line} -> {st}")
    gate(a, st, line)
    return 0


# ------------------------------------------------------------------------------------------------ PART 5: keep=1
def keep_state(d):
    """(PASS / FAIL / NOT-DECIDED, line) of serve_client.py keep's records"""
    recs = {r["name"]: r for r in read_jsonl(Path(d) / "keep.jsonl")}
    if set(recs) != {"K1", "K2", "K3"}:
        return "NOT-DECIDED", f"the probe did not finish ({sorted(recs)})"
    if not all(r.get("ok") for r in recs.values()):
        return "NOT-DECIDED", "a probe request failed: " + ", ".join(f"{k} HTTP {r.get('http')}" for k, r in recs.items() if not r.get("ok"))
    k1, k2, k3 = recs["K1"], recs["K2"], recs["K3"]
    fails, nd, txt = [], [], []
    s1 = k1["stats"]
    if len(s1) < 2:
        nd.append(f"K1 ran {len(s1)} pass(es): the thinking ended before its budget, no continuation to keep")
    else:
        a_, b_ = s1[0], s1[1]
        cont = 0 <= b_["prompt"] - (a_["prompt"] + a_["gen"]) <= CONT_READ_MAX
        between = [x for x in k1["drops_at"] if k1["stats_at"][0] < x < k1["stats_at"][1]]
        txt.append(f"K1 continued: {b_['prompt']} tokens = {b_['reused']} reused + {b_['read']} read")
        if not cont:
            nd.append("K1's second pass is not a continuation of the first")
        elif b_["read"] > CONT_READ_MAX:
            fails.append(f"K1's continuation re-read {b_['read']} tokens (> {CONT_READ_MAX}): the kept session was not used")
        if between:
            fails.append("the kept session was dropped before its own continuation (a drop line between K1's passes)")
    if len(k2["stats"]) != 1:
        nd.append(f"K2 ran {len(k2['stats'])} passes (the wrap-up fit after all): the not-continued case did not happen")
    else:
        txt.append(f"K2 not continued: 1 pass, {k2['stats'][0]['gen']} generated, finish {k2.get('finish')}")
    pre = [x for x in k3["drops_at"] if k3["stats_at"] and x < k3["stats_at"][0]]
    if len(k3["stats"]) != 1:
        nd.append(f"K3 has {len(k3['stats'])} stats lines (want 1)")
    elif not nd:
        if len(pre) == 1:
            txt.append("K3 dropped it: the engine's line 'the kept one-shot session (keep=1) was not continued: dropped' once before K3")
        else:
            fails.append(f"K3 carries {len(pre)} drop line(s) before its stats line (want exactly 1: the engine must drop K2's kept session)")
    line = "; ".join(txt + fails + nd)
    return ("FAIL" if fails else "NOT-DECIDED" if nd else "PASS"), line


def cmd_keep(a):
    st, line = keep_state(a.dir)
    print(f"keep: {line} -> {st}")
    gate(a, st, line[:500])
    return 0


def mainsp_state(d, plan_path):
    """(run 1) (PASS / FAIL / NOT-DECIDED, line) of the seeded six's own records (confirm_client.py's rec.jsonl): their errors
    are judged here, not by the client's rc (which is 1 for missing ids alone: P2 runs without STRATA_DEBUG)"""
    d = Path(d)
    try:
        want = list(json.loads(Path(plan_path).read_text())["main"])
    except (OSError, ValueError, KeyError) as e:
        return "NOT-DECIDED", f"the request plan cannot be read ({type(e).__name__})"
    recs = read_jsonl(d / "rec.jsonl")
    rc = (d / "client-rc.txt").read_text().strip() if (d / "client-rc.txt").exists() else "?"
    names = [r.get("name") for r in recs]
    if sorted(names) != sorted(want):
        return "NOT-DECIDED", (f"{len(recs)} record(s) for the {len(want)} planned ({', '.join(n for n in want if n not in names)[:120]} "
                               f"missing); the client's rc {rc}")
    bad = []
    for r in recs:
        why = []
        if r.get("error") or r.get("finish") == "error":
            why.append(f"error {str(r.get('error') or 'finish error')[:100]}")
        if r.get("eng_why"):
            why.append(str(r["eng_why"])[:100])
        if r.get("eng_off") is None:
            why.append("no engine-log slice (eng_off)")
        if why:
            bad.append(f"{r.get('name')}: {'; '.join(why)}")
    noids = sum(1 for r in recs if r.get("ids") is None)
    fin = {}
    for r in recs:
        fin[r.get("finish")] = fin.get(r.get("finish"), 0) + 1
    line = (f"the seeded six: {len(recs)} of {len(want)} answered ({', '.join(f'{v} {k}' for k, v in sorted(fin.items(), key=str))}), "
            f"{sum(1 for r in recs if r.get('continuation'))} continued; {noids} without ids (INFO: P2 runs without STRATA_DEBUG, "
            f"no raw-ids line - not needed here); the client's rc {rc}")
    return ("FAIL", f"{len(bad)} request(s) failed: {'; '.join(bad)[:300]} - {line}") if bad else ("PASS", line)


def cmd_mainsp(a):
    st, line = mainsp_state(a.dir, a.plan)
    print(f"main: {line} -> {st}")
    gate(a, st, line[:600])
    return 0


def repeat_lines(tb_dir, tp_dir):
    """the LOST-case repeat's counts (INFO only): one line a case - per arm (TB = TRB's start on TB.json, the daily; TP = TRP's
    on TP.json, the port), the verdicts of its repeats"""
    rows = {"TB": read_jsonl(Path(tb_dir) / "repeat.jsonl"), "TP": read_jsonl(Path(tp_dir) / "repeat.jsonl")}
    cases = {}
    for arm, rs in rows.items():
        for r in rs:
            c = cases.setdefault((r.get("case_id"), r.get("case_rep")), {"seed": r.get("case_seed"), "lost_on": set(), "TB": {}, "TP": {}})
            c["lost_on"] |= set(r.get("lost_on") or [])
            v = r.get("verdict", "?")
            c[arm][v] = c[arm].get(v, 0) + 1
    out = []
    for (cid, crep), c in cases.items():
        per = "; ".join(f"{arm} " + (", ".join(f"{v} {n}" for v, n in sorted(c[arm].items())) or "not asked") for arm in ("TB", "TP"))
        out.append(f"{cid} r{crep} (seed {c['seed']}; {', '.join(sorted(c['lost_on']))}): {per}")
    lost = {arm: sum(n for c in cases.values() for v, n in c[arm].items() if v.startswith("LOST")) for arm in ("TB", "TP")}
    asked = {arm: sum(n for c in cases.values() for v, n in c[arm].items() if v != "NOT ASKED") for arm in ("TB", "TP")}
    head = (f"the LOST-case repeat (INFO only, not the verdict; TRB = TB.json, TRP = TP.json): {len(cases)} case(s); LOST / LOST? "
            f"in the repeats: TB {lost['TB']} of {asked['TB']}, TP {lost['TP']} of {asked['TP']}") if cases else \
        "the LOST-case repeat (INFO only): no LOST / LOST? case on either arm, nothing asked"
    return head, out


def cmd_repeatinfo(a):
    head, out = repeat_lines(a.tb, a.tp)
    print(head)
    for x in out:
        print("  " + x)
    gate(a, "INFO", (head + (" | " + " | ".join(out) if out else ""))[:1000])
    return 0


# ------------------------------------------------------------------------------------------------ PART 6: pictures
def piccpu_state(cpu_json, manifest=None):
    """(state, line, info) of pic_client.py cpu's record"""
    sv = None
    if manifest:
        try:
            sv = json.loads(Path(manifest).read_text()).get("sv")
        except (OSError, ValueError):
            sv = None
    if sv == "not built" or not cpu_json or not Path(cpu_json).exists():
        return "NOT-DECIDED", ("v0.2.17's own reader is not built (work/r25/gate-0216s2c/build-vision0216.sh)" if sv == "not built"
                               else "the CPU reader comparison did not run"), []
    d = json.loads(Path(cpu_json).read_text())
    pics = d.get("pictures") or {}
    if d.get("error"):
        who = "new" if "new reader" in d["error"] else "old" if "old reader" in d["error"] else "?"
        return ("FAIL" if who == "new" else "NOT-DECIDED"), f"a reader did not start: {d['error'][:200]}", []
    info, fails, nd = [], [], []
    for nm, r in pics.items():
        if not r["new"].get("read"):
            fails.append(f"v0.2.17's reader did not read {nm} ({r['new'].get('runs', [{}])[0].get('line', '')[:80]})")
        if not r["old"].get("read"):
            nd.append(f"the daily's reader did not read {nm}")
        info.append(f"{nm}: mtmd {r['old'].get('tokens')} tokens {r['old'].get('grid')} {r['old'].get('first_ms')} ms first / "
                    f"{r['old'].get('repeat_ms')} ms repeat; own {r['new'].get('tokens')} tokens {r['new'].get('grid')} "
                    f"{r['new'].get('first_ms')} ms first / {r['new'].get('repeat_ms')} ms repeat"
                    + (f"; cosine global {r['cos']['global']}, per-token min {r['cos']['tokmin']} / mean {r['cos']['tokmean']}" if r.get("cos")
                       else "; cosine: the grids differ (not comparable)"))
    if len(pics) != 2:
        nd.append(f"{len(pics)} of 2 pictures compared")
    rs = d.get("readers") or {}
    info.append("peak RSS: mtmd " + str((rs.get("old") or {}).get("peak_rss_mib")) + " MiB, own " + str((rs.get("new") or {}).get("peak_rss_mib")) + " MiB")
    st = "FAIL" if fails else "NOT-DECIDED" if nd else "PASS"
    return st, ("; ".join(fails + nd) if (fails or nd) else "both readers read both pictures") + " | " + " | ".join(info), info


def cmd_piccpu(a):
    st, line, _ = piccpu_state(a.cpu_json, a.manifest)
    print(f"pic_cpu: {line} -> {st}")
    gate(a, st, line[:900])
    return 0


def arm_answers(d):
    """(right, summary dict) of one arm's pic_client.py ask records"""
    recs = read_jsonl(Path(d) / "answers.jsonl")
    if len(recs) != 5:
        return None, {"n": len(recs)}
    tr = [r for r in recs if r["kind"] == "transcribe"]
    ds = [r for r in recs if r["kind"] == "describe"]
    sc_ = [r.get("score") or {} for r in tr]
    table_ok = all(s.get("rows_exact") == s.get("rows") and s.get("fields_ok") == s.get("fields") and s.get("rows") for s in sc_)
    desc_ok = all((r.get("answer") or "").strip() and not r.get("error") for r in ds)
    first = next((r.get("first_answer_token_s") for r in recs if r["picture"] == "P1" and r["n"] == 1), None)
    p2 = next((r.get("first_answer_token_s") for r in recs if r["picture"] == "P2"), None)
    return table_ok and desc_ok and not any(r.get("error") for r in recs), {
        "scores": [f"{s.get('rows_exact')}/{s.get('rows')} rows, {s.get('fields_ok')}/{s.get('fields')} fields, {s.get('logs_exact')}/{s.get('logs')} log lines" for s in sc_],
        "first_cold_s": first, "repeat_s": next((r.get("first_answer_token_s") for r in recs if r["picture"] == "P1" and r["n"] == 2), None),
        "p2_s": p2, "image_tokens": (ds[0].get("usage") or {}).get("prompt_tokens") if ds else None, "describes_ok": desc_ok, "n": 5,
        "seeds": [r.get("seed") for r in recs]}


def picanswers_state(sp, sv, manifest=None):
    sv_state = None
    if manifest:
        try:
            sv_state = json.loads(Path(manifest).read_text()).get("sv")
        except (OSError, ValueError):
            sv_state = None
    ra, a_ = arm_answers(sp) if sp and Path(sp).exists() else (None, {"n": 0})
    rb, b_ = arm_answers(sv) if sv and Path(sv).exists() else (None, {"n": 0})
    flags = []
    info = (f"mtmd (SP): {'; '.join(a_.get('scores', []))}, first word cold {a_.get('first_cold_s')} s / repeat {a_.get('repeat_s')} s, "
            f"terminal screenshot {a_.get('p2_s')} s, {a_.get('image_tokens')} prompt tokens | own (SV): {'; '.join(b_.get('scores', []))}, "
            f"first word cold {b_.get('first_cold_s')} s / repeat {b_.get('repeat_s')} s, terminal screenshot {b_.get('p2_s')} s, "
            f"{b_.get('image_tokens')} prompt tokens")
    if ra is not None and rb is not None and a_.get("seeds") != b_.get("seeds"):   # (review 11-20, LOW 2)
        return "NOT-DECIDED", f"the arms' picture requests did not carry the same seeds ({a_.get('seeds')} v {b_.get('seeds')}) | " + info, flags
    if ra is not None and rb is not None and a_.get("scores") != b_.get("scores"):
        flags.append("the two readers' transcriptions differ (Karl decides): " + info[:300])
    if rb is None:
        why = ("v0.2.17's own reader is not built: SV not run" if sv_state == "not built" else f"SV's answers missing ({b_.get('n')} of 5)")
        return "NOT-DECIDED", why + " | " + info, flags
    if ra is None:
        return "NOT-DECIDED", f"SP's answers missing ({a_.get('n')} of 5) | " + info, flags
    if not ra:
        return "NOT-DECIDED", "the daily's mtmd reader did not read the table right this time (no baseline) | " + info, flags
    if not rb:
        return "FAIL", "v0.2.17's own reader did not read the table right while the mtmd reader did | " + info, flags
    return "PASS", "both readers right (the table exact on both transcriptions, every description answered) | " + info, flags


def cmd_picanswers(a):
    st, line, flags = picanswers_state(a.sp, a.sv, a.manifest)
    print(f"pic_answers: {line} -> {st}")
    gate(a, st, line[:900])
    for i, f in enumerate(flags):
        gate(argparse.Namespace(gate=f"flag_pictures{i}", gates=a.gates), "INFO", f[:400])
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
    """the step a gate belongs to: fatal_P2 -> P2, env_c16B1 -> c16B1, sl_sP2 -> sP2"""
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

def counted_p2(o, g, stop_tags=()):
    """the P2 starts that served (an engine-log slice) and count (start gates clean), not named by a kernel stop"""
    return [t for t in P2_TAGS if (Path(o) / "englog" / f"{t}.englog").exists() and start_counts(g, t)[0] and t not in stop_tags]


def decide(o, gates_override=None):
    """-> (state, names, lines, result line, json, verdict lines); gates_override (redecide only): gates put in place of the
    stored ones, in memory"""
    o = Path(o)
    g = read_gates(o)
    g.update(gates_override or {})
    s = lambda k: g.get(k, ("MISSING", ""))[0]   # noqa: E731
    flags, stopped, seen_stop = [], [], []
    rp = o / "rules.txt"
    rsha = hashlib.sha256(rp.read_bytes()).hexdigest()[:12] if rp.exists() else "missing"
    if not rp.exists() or rp.read_text() != rules_text():
        flags.append(f"the rule text (or a file it names) differs from the one frozen at the gap's start (rules.txt {rsha})")
    sc_ = stop_scope(o, g)
    stags = tuple(sc_[1]) if sc_ else ()
    if s("kfail") == "FAIL":
        stopped.append(f"a kernel error / kernel check failure stopped the gap ({g['kfail'][1][:160]}"
                       + (f"; {g['kstop'][1][:100]}" if "kstop" in g else "") + ")")
    if s("priority") == "FAIL":
        stopped.append(f"the priority rule stopped the gap ({g['priority'][1][:160]})")
    if s("kcheck_after") == "FAIL":
        stopped.append(f"the kernel check after the gap failed ({g['kcheck_after'][1][:160]}); kwatch not cleared")
    for k, (s_, d_) in sorted(g.items()):
        if k.startswith("priority_") and k != "priority_override" and s_ == "INFO":
            flags.append(f"the priority check could not read the watch state ({k}): {d_[:120]}")
        if k.startswith("flag_") and s_ == "INFO":
            flags.append(d_[:300])

    def at_stop(k):
        if not sc_:
            return False
        i = sc_[2].get(k, -1)
        return ((sc_[0] is not None and sc_[0] <= i < sc_[3]) or (k.startswith(START_FAIL + START_VOID) and gate_tag(k) in sc_[1] and i < sc_[3]))
    reasons, missing = {}, {}
    # the start gates: a FAIL of env_ / fenv_ / line_ / fatal_ fails the start checks; a void leaves its checks out (named)
    start_fail, left, info_starts = [], {}, []
    for k in sorted(g):
        if not k.startswith(START_FAIL + START_VOID):
            continue
        t = gate_tag(k)
        bad = (k.startswith(START_FAIL) and s(k) != "PASS") or (k.startswith(START_VOID) and s(k) == "FAIL")
        if not bad:
            continue
        if t in INFO_TAGS:   # (rr4) the repeat's starts: INFO, never a part's (a kernel stop there is still the gap's stop)
            info_starts.append(f"{k} {s(k)} {g[k][1][:120]}")
            continue
        if at_stop(k):
            seen_stop.append(f"{k} {s(k)}")
        elif k.startswith(START_FAIL) and not NO_ENGINE_RE.search(g[k][1]) and not (k.startswith("line_") and f"env_{t}" not in g):
            start_fail.append(k)
        else:
            left.setdefault(t, []).append(k)
    counted = counted_p2(o, g, stags)
    slv, sll = startlines_all(g, counted)
    g2 = dict(g)
    g2["startlines_P2"] = ({"PASS": "PASS", "FAIL": "FAIL"}.get(slv, "NOT-DECIDED"), sll)
    part_state, part_lines = {}, {}
    for part, keys in PARTS.items():
        f_, m_ = [], []
        for k in keys:
            st, det = g2.get(k, ("MISSING", ""))
            if st == "PASS":
                continue
            feeders = [t for t, ks in FEEDS.items() if k in ks and t in left]
            if st == "MISSING":
                m_.append(f"{k} (not run" + (f": {', '.join(x for t in feeders for x in left[t])} left out" if feeders else "") + ")")
            elif st != "PASS" and at_stop(k):
                seen_stop.append(f"{k} {st}")
                m_.append(f"{k} (seen at the stop)")
            elif st in ("NOT-DECIDED", "SKIP", "NOTRUN", "INFO"):
                m_.append(f"{k} ({st}: {det[:160]})")
            else:
                f_.append(f"{k}: {st} {det[:240]}")
        if part == "build / config / start checks":
            f_ += [f"{k}: {s(k)} {g[k][1][:200]}" for k in start_fail]
        part_state[part] = "FAIL" if f_ else "NOT DECIDED" if m_ else "PASS"   # (a stop: line 1 says so, 2B's form)
        reasons[part], missing[part] = f_, m_
        part_lines[part] = f"{part.upper()} {part_state[part]}" + (f" - failed: {'; '.join(f_)}" if f_ else "") + (
            f" - not decided: {'; '.join(m_)}" if m_ else "")
    if s("undecl_TB") not in ("MISSING", s("undecl_TP")):
        flags.append(f"the undeclared probe differs between the daily (TB {s('undecl_TB')}) and the port (TP {s('undecl_TP')}): "
                     f"TB: {g['undecl_TB'][1][:160]}")
    if s("undrep_TB") not in ("MISSING", s("undrep_TP")):
        flags.append(f"#6120's repeat probe differs between the daily (TB {s('undrep_TB')}) and the port (TP {s('undrep_TP')}): "
                     f"TB: {g['undrep_TB'][1][:160]}")
    if s("guard_TB") == "FAIL":
        flags.append(f"the daily's own guard check failed (TB): {g['guard_TB'][1][:160]}")
    if s("srvpins_SV") == "FAIL":
        flags.append(f"SV's server process lacks a pin: {g['srvpins_SV'][1][:160]}")
    if "launcher" in g and "FLAG for Karl" in g["launcher"][1]:
        flags.append("the 8080 fallback config does not carry both server pins (see the launcher line)")
    bad = [p for p in PARTS if part_state[p] == "FAIL"]
    und = [p for p in PARTS if part_state[p] == "NOT DECIDED"]
    if bad:
        stage = f"2C-SERVE FAIL ({', '.join(bad)})" + (f"; also not decided: {', '.join(und)}" if und else "") + (
            " - and the gap was STOPPED" if stopped else "")
    elif und or stopped:
        stage = f"2C-SERVE NOT DECIDED ({', '.join((['stopped'] if stopped else []) + und)})"
    else:
        stage = "2C-SERVE PASS IN EVERY PART"
    head = [f"v0.2.17 PORT GATE 2C-SERVE (work/r26/gate-0217s2c-rulestage/gap-gate0217s2c.sh; rules gate0217s2c_rules.py, frozen {rsha}): "
            "the serve suite and fence4, the live tool-call test, the mismatch guard, the server-process pins, keep=1's engine half "
            "and the pictures, on P2 (r26-port0217-s2.json on engine-r26p0217s2) beside the daily (P028x); a measurement - nothing switches",
            f"VERDICT: {stage}"] + [part_lines[p] for p in PARTS]
    head += [f"STOPPED: {x}; the daily was brought back (see result.txt)" for x in stopped]
    if seen_stop:
        head.append(f"  seen at the stop (not judged as the port's): {', '.join(dict.fromkeys(seen_stop))}")
    if left:
        head.append("  starts left out: " + "; ".join(f"{t} ({', '.join(ks)})" for t, ks in sorted(left.items())))
    if info_starts:
        head.append("  (info, not the verdict) the repeat's starts TRB / TRP: " + "; ".join(info_starts)[:400])
    body = []
    for k in REQUIRED + INFO_KEYS:
        if k in g2:
            body.append(f"  {k}: {g2[k][0]} {g2[k][1]}"[:900])
    for k in sorted(g):
        if k.startswith(("pcie_", "skip_", "info_swap_", "start_")):
            body.append(f"  (info) {k}: {g[k][1][:200]}")
    body += [f"FLAG {f}" for f in flags]
    body.append("NOT COVERED here: the Qwen4 shape parity (2C-shapes, its own gate), the pinned defaults (2D), the fixtures, the "
                "fork's fix; stock v0.2.17's looser #4622 'call' (by design not live here); the sampled-distribution test and the "
                "final served-config speed comparison (their own gates on v0.2.17).")
    body.append(f"NEXT: Karl decides; nothing switches (8080 stays the daily); every line here is a measurement reported to Karl.")
    rl = f"{stage} | " + " | ".join(f"{p.upper()} {part_state[p]}" for p in PARTS)
    res = {"rules_sha": rsha, "gate2c_serve": stage, "parts": part_state, "reasons": reasons, "missing": missing, "stopped": stopped,
           "seen_at_the_stop": seen_stop, "left_out": left, "start_fail": start_fail, "info_starts": info_starts, "startlines": {"verdict": slv, "why": sll},
           "flags": flags, "result_line": rl}
    verdict = [stage] + [f"{p.upper()} {part_state[p]}" for p in PARTS] + [NEXT_LINE]
    return stage, part_state, head + body, rl, res, verdict


def cmd_decide(a):
    o = Path(a.outdir)
    stage, parts, lines, rl, res, verdict = decide(o)
    txt = "\n".join(lines) + "\n"
    (o / "decision.txt").write_text(txt)
    (o / "decision.json").write_text(json.dumps(res, indent=1, default=str) + "\n")
    (o / "verdict.txt").write_text("\n".join(verdict) + "\n")
    (o / "result-line.txt").write_text(rl + "\n")
    if not a.quiet:
        print(txt, end="")
    return 0


# ------------------------------------------------------------------------------------------------ selftest
STORED_SUITE = WS / "results/r25/gate-0216s1/cpu/serve-port.txt"          # stage 1's port suite (1,950 tests, 0 failed)
STORED_TC = WS / "results/r22/gap16/toolcalls"                             # gap 16's live tool-call records (M = P021m, X = the port)
RUN1 = Path(__file__).resolve().parent / "fixtures" / "run1"   # (run 1, 11-20 03:58) its SP records and request plan, FROZEN copies
# (11-20 07:05 fix: the live results folder is moved to gate-0216s2c-prev-* when a new run starts, so the selftest reads copies)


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

    def ns(**kw):
        return argparse.Namespace(gate="t", gates=str(gf), **kw)

    def last():
        return gf.read_text().splitlines()[-1] if gf.exists() else ""
    # 1. the configs and the pins (the real s2 config, read only; the gate's arms made into scratch)
    cf = root / "configs"
    quiet(mk().cmd_make, argparse.Namespace(outdir=str(cf), log_dir=str(root / "logs"), src_s2a=None, src_s2=None, reader="/bin/true",
                                            no_sha=True, gate=None, gates=None))
    quiet(cmd_pins, ns(config=str(S2)))
    check(f"pins: r26-port0217-s2.json carries every PINS3 pin and key ({len(pins2()) + len(ARG_PINS)} pins, 4 keys) -> PASS",
          last().startswith("t PASS") and f"all {len(pins2()) + len(ARG_PINS)} pins and all 4 keys" in last(), last())
    bad0 = json.loads(S2.read_text())
    bad0["env"]["STRATA_EXP_MODE"] = "8"
    bad0["args"] = [x if x != "64" else "16" for x in bad0["args"]]
    (root / "s2-v17on.json").write_text(json.dumps(bad0))
    quiet(cmd_pins, ns(config=str(root / "s2-v17on.json")))
    check("pins: v0.2.17's EXP_MODE=8 and --short-read 16 (its defaults) -> FAIL naming both", last().startswith("t FAIL")
          and "STRATA_EXP_MODE=8 (want 0)" in last() and "--short-read 16 (want 64)" in last(), last())
    for nm in ("TP", "SP", "SV"):
        quiet(cmd_pins, ns(config=str(cf / f"{nm}.json")))
        check(f"pins: the gate's {nm}.json -> PASS", last().startswith("t PASS"), last())
    bad = json.loads((cf / "TP.json").read_text())
    bad["env"]["STRATA_GR_FORK"] = "1"
    (root / "tp-forkon.json").write_text(json.dumps(bad))
    quiet(cmd_pins, ns(config=str(root / "tp-forkon.json")))
    check("pins: the fork back on -> FAIL naming STRATA_GR_FORK", last().startswith("t FAIL") and "STRATA_GR_FORK=1 (want 0)" in last(), last())
    # 2. armenv on fake /proc readings (2B's)
    sp_ = json.loads((cf / "SP.json").read_text())
    env = dict(sp_["env"])
    me = root / "mock-env.json"

    def armenv_rc(penv, eenv=None, dump=None):
        me.write_text(json.dumps({"procs": [{"pid": 7, "env": eenv or env, "sha12": "abcdefabcdef", "parent_env": penv,
                                             "parent_argv": ["python", sp_["server"], "--config", str(cf / "SP.json")]}]}))
        return quiet(cmd_armenv, argparse.Namespace(exe="/x/strata", config=str(cf / "SP.json"), sha="abcdefabcdef", dump=dump,
                                                    mock_env=str(me), gate=None, gates=None))
    dump = root / "SP.env.json"
    rc0 = armenv_rc(dict(env), dump=str(dump))
    rc1 = armenv_rc(dict(env, STRATA_GR_FORK="1"))
    check("armenv: SP as configured -> 0 (the dump has the fork 0 and both server pins); the fork on in the server -> 1",
          rc0 == 0 and rc1 == 1 and json.loads(dump.read_text())["procs"][0]["server"]["STRATA_BLOCKING_CONSOLE"] == "1")
    # 3. the window rule (gate 2B's cases on the verbatim rule)
    wst = root / "ww.json"
    wst.write_text("[]")
    cases = [("2026-11-20 09:00", 105, True), ("2026-11-20 16:20", 105, False), ("2026-11-21 10:00", 105, False),
             ("2026-11-20 06:30", 30, False), ("2026-11-20 16:15", 105, True), ("2026-11-20 16:25", 95, True)]
    res_w = [window_ok(m, dt.datetime.strptime(t_, "%Y-%m-%d %H:%M"), {"WORKWIN_NOW": t_, "WORKWIN_STATE": str(wst)})[0] for t_, m, _ in cases]
    check("window: Fri 09:00 +105 ok; Fri 16:20 +105 no; Sat no; 06:30 no; Fri 16:15 +105 ok; Fri 16:25 +95 ok", res_w == [x for _, _, x in cases], res_w)
    t0 = dt.datetime(2026, 11, 19, 22, 30).timestamp(); t1 = dt.datetime(2026, 11, 20, 7, 0).timestamp()
    wov = root / "ww-night.json"
    wov.write_text(json.dumps([{"day": "2026-11-19", "mode": "until", "start": t0, "end": t1, "why": "Karl 11-19 22:30: open night - test"}]))
    cases2 = [("2026-11-19 22:40", 95, True), ("2026-11-20 06:00", 95, False), ("2026-11-19 22:20", 95, False)]
    res_n = [window_ok(m, dt.datetime.strptime(t_, "%Y-%m-%d %H:%M"), {"WORKWIN_NOW": t_, "WORKWIN_STATE": str(wov)}) for t_, m, _ in cases2]
    check("window (Karl's 11-19 night): 22:40 +95 ok naming his window; 06:00 +95 no; 22:20 +95 no",
          [r[0] for r in res_n] == [x for _, _, x in cases2] and "inside a window Karl opened" in res_n[0][1], res_n)
    t5, t6 = dt.datetime(2026, 11, 20, 20, 0).timestamp(), dt.datetime(2026, 11, 21, 7, 0).timestamp()
    wni = root / "ww-icon.json"
    wni.write_text(json.dumps([{"day": "2026-11-20", "mode": "night", "start": t5, "end": t6, "why": "Run GPU work tonight (icon)"}]))
    ri_ = window_ok(60, dt.datetime(2026, 11, 20, 21, 0), {"WORKWIN_NOW": "2026-11-20 21:00", "WORKWIN_STATE": str(wni)})
    check("window: another override (the night icon) keeps the weekday clause -> no", not ri_[0], ri_)
    # 4. start lines (2A's rule)
    five = "".join(x + "\n" for x in ru().BASE_PRESENT)
    ok_, _ = startlines_state([five], str(dump))
    ok2, l2 = startlines_state([five.replace("v2 kernels", "vX kernels")], str(dump))
    check("startlines: all five + the fork off from the dump -> ok; without the v2 line -> not", ok_ and not ok2 and "missing" in l2, l2)
    # 5. the serve suite (stage 1's stored port run) and the named modules
    s_, t_ = suite_state(STORED_SUITE)
    check("suite: stage 1's stored port run -> PASS (1950 tests, 0 failed)", s_ == "PASS" and "1950 tests, 0 failed" in t_, t_)
    fake = root / "suite-fail.txt"
    fake.write_text("test_a (serve.test_x.T.test_a) ... ok\ntest_b (serve.test_x.T.test_b) ... FAIL\n\n" + "=" * 70 + "\nFAIL: test_b (serve.test_x.T.test_b)\n"
                    + "-" * 70 + "\nRan 2 tests in 0.1s\n\nFAILED (failures=1)\n")
    s2_, t2_ = suite_state(fake)
    s3_, _ = suite_state(root / "nosuch.txt")
    check("suite: one FAIL -> FAIL naming it; no output -> NOT-DECIDED", s2_ == "FAIL" and "test_b (serve.test_x.T.test_b)" in t2_ and s3_ == "NOT-DECIDED", t2_)
    nk = named_status(STORED_SUITE, "test_keep_live")
    nu = named_status(STORED_SUITE, "test_undeclared_calls")
    check("namedtests: test_keep_live in stage 1's run -> PASS; test_undeclared_calls (not in stage 1's tree) -> NOT-DECIDED",
          nk[0] == "PASS" and nu[0] == "NOT-DECIDED", (nk, nu))
    # 6. the launcher path (the real files, read only; broken copies in scratch)
    ok_l, line_l, info_l = launcher_state(cf / "SP.json")
    check("launcher: the real strata-ensure -> phase_end -> switch-model -> run-strata path with SP's config -> OK",
          ok_l and line_l.startswith("LAUNCHER PATH OK"), (line_l, info_l))
    brk = root / "run-strata-broken.sh"
    brk.write_text(LAUNCH["run_strata"].read_text().replace(RS_ENV_LINE, "envs=()"))
    ok_b, line_b, _ = launcher_state(cf / "SP.json", {"run_strata": brk})
    brk2 = root / "run-strata-unset.sh"
    brk2.write_text(LAUNCH["run_strata"].read_text().replace("mkdir -p \"$RUN\"", "mkdir -p \"$RUN\"; unset STRATA_BLOCKING_CONSOLE", 1))
    ok_c, line_c, _ = launcher_state(cf / "SP.json", {"run_strata": brk2})
    nopin = dict(sp_)
    nopin["env"] = {k: v for k, v in sp_["env"].items() if k != "STRATA_STREAM_WRITE_TIMEOUT_S"}
    (root / "sp-nopin.json").write_text(json.dumps(nopin))
    ok_d, line_d, _ = launcher_state(root / "sp-nopin.json")
    check("launcher: no env line -> FAILED; an unset of a pin -> FAILED; a config without a pin -> FAILED",
          not ok_b and "mapfile" in line_b and not ok_c and "unsets a STRATA_ key" in line_c and not ok_d and "STRATA_STREAM_WRITE_TIMEOUT_S=0" in line_d,
          (line_b, line_c, line_d))
    # 7. the server pins from a dump
    okp, _ = srvpins_state(dump)
    d2 = json.loads(dump.read_text())
    d2["procs"][0]["server"].pop("STRATA_BLOCKING_CONSOLE", None)
    (root / "nopin.env.json").write_text(json.dumps(d2))
    okq, lq = srvpins_state(root / "nopin.env.json")
    check("srvpins: both in the server's environment -> ok; STRATA_BLOCKING_CONSOLE missing -> not", okp and not okq and "BLOCKING_CONSOLE=unset" in lq, lq)
    # 8. the live tool-call test (gap 16's stored records: P021m 4 spurious / 0 lost, the port 2 / 0)
    mj = sorted((STORED_TC / "M").glob("live-*.jsonl"))[-1]
    xj = sorted((STORED_TC / "X").glob("live-*.jsonl"))[-1]
    ok_t, lt = toolcalls_state(mj, xj)
    ok_u, lu_ = toolcalls_state(xj, mj)
    check("toolcalls: gap 16's records - the port (2 spurious) against P021m (4) -> PASS; turned around -> FAIL", ok_t and not ok_u, (lt, lu_))
    # 9. the undeclared probe (serve_client.py's real code against its fake server)
    S = sc()
    # (re-review 11-20) markup left as text is classified by the arm's OWN parser (TP's config -> the port tree's
    # frontend.OutputParser with the server's settings + strict_call_end): the strict form with no whitespace left as text on
    # a stop turn -> FAIL; malformed -> INFO; the strict form on a turn that ended on length -> INFO; a strict call + more
    # text on a stop turn -> FAIL (the review expected INFO, but both trees' parsers make it a call - see the rules' text)
    for mode, want, kind in (("call", "PASS", None), ("text", "FAIL", "LOST"), ("nows", "FAIL", "LOST"), ("words", "NOT-DECIDED", None),
                             ("malformed", "NOT-DECIDED", "MALFORMED"), ("trailing", "FAIL", "LOST"),
                             ("notstop", "NOT-DECIDED", "STRICT NOT STOP"), ("mixed", "PASS", "MALFORMED")):
        d_ = root / f"undecl-{mode}"
        sl = root / f"server-{mode}.log"
        sl.write_text("[strata] went out as call(s) of an earlier test in the same start - outside the probe's slice\n"
                      "[strata] 3 call(s) of a tool the request did not declare went out as call(s), the name as the model wrote it: x\n")

        class SlogChat(S.FakeChat):   # the fake server writes its "went out" line into its log, as the server does
            def post(self, url, path, body, timeout=600):
                r = super().post(url, path, body, timeout)
                tc = ((r[1].get("choices") or [{}])[0].get("message") or {}).get("tool_calls") or [] if isinstance(r[1], dict) else []
                if any((c.get("function") or {}).get("name") == "lookup_order" for c in tc):   # (a call that went out, only)
                    with open(sl, "a") as f:
                        f.write("[strata] 1 call(s) of a tool the request did not declare went out as call(s), the name as the model wrote it: lookup_order\n")
                return r
            stream = post
        fc = SlogChat(mode)
        quiet(S.run_undecl, "http://127.0.0.1:1", str(d_), mode, post_fn=fc.post, stream_fn=fc.stream, get_fn=fc.get, slog=str(sl))
        st, ln, _ = undecl_state(d_, (), cf / "TP.json")
        ink = (f"strict-form call(s) on a stop turn went back as text (LOST" if kind == "LOST" else f"{kind.lower()}") if kind else ""
        check(f"undecl: the fake server's '{mode}' -> {want}" + (f" (the port's own parser: {kind})" if kind else ""),
              st == want and (kind is None or (ink in ln and "strata-r26p0217/terminal/serve/frontend.py's own OutputParser" in ln)), ln)
    st, ln, _ = undecl_state(root / "undecl-nows", (), None)
    check("undecl: markup left as text and no arm config (no parser) -> NOT-DECIDED, never a guess", st == "NOT-DECIDED" and "could not be loaded" in ln, ln)
    st, ln, _ = undecl_state(root / "undecl-nows", (), cf / "TB.json")
    check("undecl: the same no-whitespace record by the DAILY tree's own parser (TB's config, strict_call_end without final) -> FAIL",
          st == "FAIL" and "strata-r22p028x/serve/frontend.py's own OutputParser" in ln, ln)
    sa, sb = arm_strict(cf / "TP.json")[0], arm_strict(cf / "TB.json")[0]
    tl = [{"name": "get_time", "parameters": {"properties": {"timezone": {"type": "string"}}}}]
    cases = (("<tool_call><function=lookup_order><parameter=order_id>A-1</parameter></function></tool_call>", "stop"),
             ("<tool_call>\n<function=lookup_order>\n<parameter=order_id>\nA-1\n</parameter>\n</function>\n</tool_call>\nThen I wait.", "stop"),
             ("<tool_call>\n<function=lookup_order>\n<parameter=order_id>\nA-1\n</parameter>\n</tool_call>", "stop"),
             ("<tool_call>\n<function=lookup_order>\n</function>\n</tool_call>", "length"),
             ("Sure. <tool_call>\n<function=lookup order>\n</function>\n</tool_call>", "stop"),
             ("<tool_call>\n<function=get_time>\n<parameter=timezone>\nUTC\n</parameter>\n</function>\n</tool_call>", "stop"))
    cl = [classify_markup(t, f, sb, tl)[0] for t, f in cases]
    check("classify (re-review): no-whitespace strict form on a stop -> LOST; + trailing prose on a stop -> LOST (the parsers make it a call); "
          "no </function> -> MALFORMED; the strict form on a length turn -> STRICT NOT STOP; a name with a space -> MALFORMED; a declared "
          "call left as text -> LOST (both trees agree)",
          cl == ["LOST", "LOST", "MALFORMED", "STRICT NOT STOP", "MALFORMED", "LOST"] and cl == [classify_markup(t, f, sa, tl)[0] for t, f in cases], cl)
    m_ = json.loads((root / "undecl-call" / "metrics.json").read_text())
    m_["after"][M_UNDECL] = m_["before"][M_UNDECL] + 5
    (root / "undecl-call" / "metrics.json").write_text(json.dumps(m_))
    st, ln, _ = undecl_state(root / "undecl-call", (), cf / "TP.json")
    check("undecl: the metric rose by 5 for 6 calls -> FAIL", st == "FAIL" and "rose by 5" in ln, ln)
    m_["after"][M_UNDECL] = m_["before"][M_UNDECL] + 6
    m_["slog_from"] = 0
    (root / "undecl-call" / "metrics.json").write_text(json.dumps(m_))
    st, ln, _ = undecl_state(root / "undecl-call")
    check("undecl: a slice that takes in an earlier test's 3 'went out' calls -> FAIL (9, not 6)", st == "FAIL" and "sum to 9, not 6" in ln, ln)
    st, ln, _ = undecl_state(root / "nosuch")
    check("undecl: no records -> NOT-DECIDED", st == "NOT-DECIDED", ln)
    # 9b. #6120's repeat probe (serve_client.py's real run_undrep against its fake server) and its desk check
    for mode, want, why in (("call", "PASS", "+6 (counted as undeclared"), ("text", "FAIL", "6 repeated undeclared call(s) on a stop turn went back as text"),
                            ("declared", "FAIL", "declared again from the history (v0.2.16's #4663"), ("words", "NOT-DECIDED", "did not repeat the call"),
                            ("notstop", "NOT-DECIDED", "6 strict not stop")):
        d_ = root / f"undrep-{mode}"
        sl = root / f"server-undrep-{mode}.log"
        sl.write_text("[strata] 4 call(s) of a tool the request did not declare went out as call(s), the name as the model wrote it: x (before the probe)\n")
        fc = S.FakeChat("call", rep_mode=mode)

        def post_(url, path, body, timeout=600, fc=fc, sl=sl):
            r = fc.post(url, path, body, timeout)
            tc = ((r[1].get("choices") or [{}])[0].get("message") or {}).get("tool_calls") or [] if isinstance(r[1], dict) else []
            if any((c.get("function") or {}).get("name") == "lookup_order" for c in tc) and not fc.last_declared:
                with open(sl, "a") as f:
                    f.write("[strata] 1 call(s) of a tool the request did not declare went out as call(s), the name as the model wrote it: lookup_order\n")
            return r
        quiet(S.run_undrep, "http://127.0.0.1:1", str(d_), mode, post_fn=post_, stream_fn=post_, get_fn=fc.get, slog=str(sl))
        st, ln, _ = undrep_state(d_, (), cf / "TP.json")
        check(f"undrep: the fake server's '{mode}' -> {want} ({why})", st == want and why in ln
              and (mode not in ("text", "notstop") or "strata-r26p0217/terminal/serve/frontend.py's own OutputParser" in ln), ln)
    st, ln, _ = undrep_state(root / "nosuch")
    check("undrep: no records -> NOT-DECIDED", st == "NOT-DECIDED", ln)
    s_p, l_p = undrep_case_state(cf / "TP.json")
    s_b, l_b = undrep_case_state(cf / "TB.json")
    cf25 = root / "TP-r25.json"
    c25 = json.loads((cf / "TP.json").read_text())
    c25["server"] = str(WS / "strata-r25p0216/terminal/serve/server.py")
    cf25.write_text(json.dumps(c25))
    s_5, l_5 = undrep_case_state(cf25)
    check("undrep_case: the port's v0.2.17 tree leaves the refused lookup_order out (PASS); the same request on the r25 v0.2.16 tree "
          "declares it (FAIL: #4663); the daily's tree has no with_history_tools (NOT-DECIDED, INFO)",
          s_p == "PASS" and "#6120's case on this tree" in l_p and s_5 == "FAIL" and "#4663" in l_5 and s_b == "NOT-DECIDED", (l_p, l_5, l_b))
    # 10. the guard
    fc = S.FakeChat()
    quiet(S.run_guard, "http://127.0.0.1:1", S.MODEL, str(root / "guard.json"), post_fn=fc.post)
    quiet(S.run_guard, "http://127.0.0.1:1", S.MODEL, str(root / "guard-off.json"),
          post_fn=lambda u, p, b, t=60: (200, {"choices": [{"message": {"content": "OK"}, "finish_reason": "stop"}], "usage": {"completion_tokens": 2}}))
    check("guard: 400 + text -> PASS; the DeepSeek request answered -> FAIL; no record -> NOT-DECIDED",
          guard_state(root / "guard.json")[0] == "PASS" and guard_state(root / "guard-off.json")[0] == "FAIL" and guard_state(root / "x.json")[0] == "NOT-DECIDED")
    # 11. keep=1 (serve_client.py's real probe against its fake engine log)
    for nm, kw, want in (("ok", {}, "PASS"), ("nodrop", {"nodrop": True}, "FAIL"), ("miss", {"miss": True}, "FAIL"),
                         ("wrapup2", {"wrapup2": True}, "NOT-DECIDED"), ("nocont", {"nocont": True}, "NOT-DECIDED")):
        el = root / f"keep-{nm}.elog"
        el.write_text("")
        fk = S.FakeKeep(str(el), **kw)
        quiet(S.run_keep, "http://127.0.0.1:1", str(root / f"keep-{nm}"), str(el), 0, post_fn=fk.post, wait_s=0.2, settle_s=0)
        st, ln = keep_state(root / f"keep-{nm}")
        check(f"keep: {nm} -> {want}", st == want, ln)
    # 12. pictures (pic_client.py's real code: fake readers, a fake server)
    P_ = pcl()
    quiet(P_.selftest, str(root / "pic"))
    pj = root / "pic" / "cpu" / "cpu.json"
    st, ln, _ = piccpu_state(pj)
    stb, lnb, _ = piccpu_state(root / "pic" / "cpu-bad" / "cpu.json")
    man_nb = root / "manifest-nb.json"
    man_nb.write_text(json.dumps({"sv": "not built"}))
    stn, _, _ = piccpu_state(None, man_nb)
    check("pic_cpu: both fake readers read both pictures -> PASS; the own reader does not start -> FAIL; not built -> NOT-DECIDED",
          st == "PASS" and stb == "FAIL" and stn == "NOT-DECIDED", (ln, lnb))
    a1, a2 = root / "pic" / "ask", root / "pic" / "ask-wrong"
    s_ok, _, _ = picanswers_state(a1, a1)
    s_f, _, fl_f = picanswers_state(a1, a2)
    s_n, _, _ = picanswers_state(a2, a1)
    s_m, _, _ = picanswers_state(a1, root / "nosuch", man_nb)
    check("pic_answers: both right -> PASS; the own reader wrong -> FAIL (+ a FLAG); the mtmd reader wrong -> NOT-DECIDED; SV not built -> NOT-DECIDED",
          s_ok == "PASS" and s_f == "FAIL" and fl_f and s_n == "NOT-DECIDED" and s_m == "NOT-DECIDED", (s_ok, s_f, s_n, s_m))
    a3 = root / "pic" / "ask-seed"
    a3.mkdir()
    (a3 / "answers.jsonl").write_text("".join(json.dumps(dict(json.loads(x), seed=json.loads(x)["seed"] + 1)) + "\n" for x in open(a1 / "answers.jsonl")))
    s_s, l_s, _ = picanswers_state(a1, a3)
    check("pic_answers (LOW 2): the arms' requests not seeded alike -> NOT-DECIDED", s_s == "NOT-DECIDED" and "same seeds" in l_s, l_s)
    # 13. decide on synthetic gates
    allpass = {k: ("PASS", "synthetic") for k in REQUIRED if k != "startlines_P2"}
    for t in TAGS:
        allpass[f"env_{t}"] = ("PASS", "")
        allpass[f"fenv_{t}"] = ("PASS", "")
    for t in P2_TAGS:
        allpass[f"sl_{t}"] = ("PASS", "5/5 synthetic")

    def mk_dir(name, gates=None, drop=(), extra=()):
        d = root / name
        (d / "englog").mkdir(parents=True)
        for t in TAGS:
            (d / "englog" / f"{t}.englog").write_text(five)
        gg_ = dict(allpass)
        gg_.update(gates or {})
        for k in drop:
            gg_.pop(k, None)
        (d / "gates.txt").write_text("".join(f"{k} {v[0]} {v[1]} [g17c 11-20 10:00]\n" for k, v in gg_.items()) + "".join(x + "\n" for x in extra))
        (d / "rules.txt").write_text(rules_text())
        return d

    def run(d):
        quiet(cmd_decide, argparse.Namespace(outdir=str(d), quiet=True))
        return (d / "verdict.txt").read_text(), (d / "decision.txt").read_text(), json.loads((d / "decision.json").read_text())
    v, t, j = run(mk_dir("all"))
    check("decide: every check PASS -> '2C-SERVE PASS IN EVERY PART', 7 part lines, NOTHING SWITCHES",
          v.splitlines()[0] == "2C-SERVE PASS IN EVERY PART" and len(v.splitlines()) == 9 and v.splitlines()[-1] == NEXT_LINE
          and all(x.endswith(" PASS") for x in v.splitlines()[1:8]), v)
    for k, part in (("servesuite", "SERVE SUITE + FENCE4"), ("undecl_TP", "TOOL CALLS"), ("undrep_TP", "TOOL CALLS"),
                    ("undrep_case", "TOOL CALLS"), ("guard_SP", "MISMATCH GUARD"),
                    ("launcher", "SERVER PINS"), ("keep_SP", "KEEP=1"), ("main_SP", "KEEP=1"), ("pic_answers", "PICTURES"),
                    ("lossless", "BUILD / CONFIG / START CHECKS")):
        v, t, j = run(mk_dir(f"f-{k}", {k: ("FAIL", "synthetic failure")}))
        check(f"decide: {k} FAIL -> 2C-SERVE FAIL ({part.lower()})", v.splitlines()[0] == f"2C-SERVE FAIL ({part.lower()})" and f"{part} FAIL" in v, v)
    v, t, j = run(mk_dir("nd-pic", {"pic_cpu": ("NOT-DECIDED", "v0.2.17's own reader is not built"), "pic_answers": ("NOT-DECIDED", "SV not run")}))
    check("decide: the reader not built -> 2C-SERVE NOT DECIDED (pictures)", v.splitlines()[0] == "2C-SERVE NOT DECIDED (pictures)", v)
    v, t, j = run(mk_dir("void-tp", {"swap_TP": ("FAIL", "VmSwap > 0")}, drop=("toolcalls", "undecl_TP", "undrep_TP", "guard_TP", "srvpins_TP", "sl_TP")))
    check("decide: TP left out (the swap rule), its checks not written -> NOT DECIDED (tool calls, mismatch guard, server pins), named",
          v.splitlines()[0] == "2C-SERVE NOT DECIDED (tool calls, mismatch guard, server pins)" and "swap_TP left out" in t, v + t[:1500])
    v, t, j = run(mk_dir("env-sp", {"env_SP": ("FAIL", "MISMATCH STRATA_GR_FORK=1")}))
    check("decide: env_SP FAIL -> 2C-SERVE FAIL (build / config / start checks)", v.splitlines()[0].startswith("2C-SERVE FAIL (build / config / start checks"), v)
    v, t, j = run(mk_dir("sl-sv", {"sl_SV": ("FAIL", "4/5 wanted lines")}))
    check("decide: one P2 start without a wanted line -> FAIL (startlines_P2 names SV)", "startlines_P2: 1 of 3 counted P2 starts fail (SV)" in t
          and v.splitlines()[0].startswith("2C-SERVE FAIL"), t[:1200])
    v, t, j = run(mk_dir("kstop", drop=("keep_SP", "cont_SP", "pic_answers", "guard_SP", "srvpins_SP"),
                         extra=["kstop INFO a kernel-error marker seen during SP [g17c 11-20 10:30:02]", "kfail FAIL after SP [g17c 11-20 10:30]",
                                "fatal_SP FAIL 1 line(s): the engine had stopped [g17c 11-20 10:30]"]))
    check("decide: a kernel error during SP -> NOT DECIDED (stopped, ...), fatal_SP seen at the stop, not a FAIL",
          v.splitlines()[0].startswith("2C-SERVE NOT DECIDED (stopped") and "fatal_SP FAIL" in str(j["seen_at_the_stop"]) and not j["start_fail"], v + t[:600])
    d = mk_dir("tbflag", {"undecl_TB": ("NOT-DECIDED", "the model wrote no undeclared call"), "guard_TB": ("FAIL", "x"),
                          "undrep_TB": ("FAIL", "rose by 0")})
    v, t, j = run(d)
    check("decide: the daily's probes / guard differ (INFO) -> PASS with FLAGs", v.splitlines()[0] == "2C-SERVE PASS IN EVERY PART"
          and "FLAG the undeclared probe differs" in t and "FLAG the daily's own guard check failed" in t
          and "FLAG #6120's repeat probe differs" in t, t[-800:])
    v, t, j = run(mk_dir("nd-rsrc", {"reader_src": ("NOT-DECIDED", "its inputs differ at r26-port0217 HEAD")}))
    check("decide: the reused reader not shown to be v0.2.17's own -> NOT DECIDED (pictures)", v.splitlines()[0] == "2C-SERVE NOT DECIDED (pictures)", v)
    # (rr4) the repeat's own starts TRB / TRP: their start gates are INFO - never a part's
    v, t, j = run(mk_dir("tr-info", {"env_TRB": ("FAIL", "MISMATCH x"), "fatal_TRP": ("FAIL", "the engine had stopped"),
                                     "rc_TRP": ("FAIL", "the client chain ended rc 1"), "timeout_TRB": ("FAIL", "the 10-min limit"),
                                     "line_TRP": ("FAIL", "no fetch start line"),
                                     "toolcalls_repeat": ("INFO", "the LOST-case repeat (INFO only): 1 case(s)")}))
    check("decide (rr4): env_TRB / timeout_TRB / fatal_TRP / rc_TRP / line_TRP FAIL and toolcalls_repeat INFO -> still PASS IN EVERY PART, "
          "named as info",
          v.splitlines()[0] == "2C-SERVE PASS IN EVERY PART" and "(info, not the verdict) the repeat's starts TRB / TRP: env_TRB FAIL" in t
          and "fatal_TRP FAIL" in t and not j["start_fail"] and not j["left_out"] and "toolcalls_repeat: INFO" in t, v + t[:1500])
    v, t, j = run(mk_dir("tp-timeout", {"timeout_TP": ("FAIL", "the 14-min limit")}, drop=("toolcalls", "undecl_TP", "undrep_TP", "guard_TP", "srvpins_TP", "sl_TP")))
    check("decide (rr4): TP's OWN start timed out -> its parts NOT DECIDED as before (only TRB / TRP are INFO)",
          v.splitlines()[0] == "2C-SERVE NOT DECIDED (tool calls, mismatch guard, server pins)" and "TP" in j["left_out"], v)
    v, t, j = run(mk_dir("tr-tc", {"toolcalls": ("FAIL", "the port 1 lost"), "toolcalls_repeat": ("INFO", "TB 0 of 4, TP 4 of 4")}))
    check("decide (run 1): toolcalls FAIL stays FAIL whatever the repeat says", v.splitlines()[0] == "2C-SERVE FAIL (tool calls)", v)
    # (run 1) main_SP on run 1's real records (6 answered, no ids: P2 without STRATA_DEBUG) and broken copies of them
    md = root / "mainsp"
    md.mkdir()
    real = read_jsonl(RUN1 / "req/SP/rec.jsonl")
    plan = RUN1 / "reqplan.json"

    def msp(name, recs, rc="1"):
        d_ = md / name
        d_.mkdir()
        (d_ / "rec.jsonl").write_text("".join(json.dumps(r) + "\n" for r in recs))
        (d_ / "client-rc.txt").write_text(rc + "\n")
        return mainsp_state(d_, plan)
    st, ln = msp("real", real)
    check("main_SP (run 1): run 1's six records (every one without ids, the client's rc 1) -> PASS, the ids INFO",
          st == "PASS" and "6 of 6 answered" in ln and "6 without ids" in ln and "rc 1" in ln, ln)
    e1 = [dict(r) for r in real]
    e1[2]["error"], e1[2]["finish"] = "HTTP 500: x", "error"
    e2 = [dict(r) for r in real]
    e2[0]["eng_why"] = "1 of 2 engine stats line(s) within 30 s"
    e3 = [dict(r) for r in real]
    e3[4]["eng_off"] = None
    res = [msp("err", e1), msp("engwhy", e2), msp("engoff", e3), msp("five", real[:5])]
    check("main_SP (run 1): an error / an eng_why / no eng_off -> FAIL (named); 5 of 6 records -> NOT-DECIDED",
          [x[0] for x in res] == ["FAIL", "FAIL", "FAIL", "NOT-DECIDED"] and "W3-s1: error HTTP 500" in res[0][1]
          and "think-s1: 1 of 2 engine stats" in res[1][1] and "R4-s1: no engine-log slice" in res[2][1] and "R4-s2 missing" in res[3][1],
          res)
    # (run 1) the repeat's INFO lines
    rp = root / "repeat"
    for arm, vs in (("TB", ["OK"] * 4), ("TP", ["LOST?", "OK", "LOST?", "OK"])):
        (rp / arm).mkdir(parents=True)
        (rp / arm / "repeat.jsonl").write_text("".join(json.dumps({"case_id": "o-write-test", "case_rep": 0, "case_seed": 3110288,
                                                                   "lost_on": ["TP LOST?"], "seed": 3110290 + i, "verdict": v_}) + "\n"
                                                       for i, v_ in enumerate(vs)))
    hd, ls_ = repeat_lines(rp / "TB", rp / "TP")
    hd0, ls0 = repeat_lines(rp / "none", rp / "none2")
    check("repeatinfo: one case -> 'TB 0 of 4, TP 2 of 4' (TRB's / TRP's records) and its line per arm; no files -> nothing asked",
          "TB 0 of 4, TP 2 of 4" in hd and ls_ == ["o-write-test r0 (seed 3110288; TP LOST?): TB OK 4; TP LOST? 2, OK 2"]
          and "nothing asked" in hd0 and ls0 == [], (hd, ls_, hd0))
    d = mk_dir("rules")
    (d / "rules.txt").write_text("edited\n")
    v, t, j = run(d)
    check("decide: an edited rules.txt -> FLAG", "FLAG the rule text" in t, t[-400:])
    rt = rules_text()
    check("rules.txt: the parts, DESIGNED HERE (4x: + #6120's repeat), the driver's / clients' sha lines, the reused reader's files",
          "PART 6  PICTURES" in rt and rt.count("DESIGNED HERE") == 4 and "work/r26/gate-0217s2c-rulestage/gap-gate0217s2c.sh " in rt
          and "engine-r25p0216vision/SOURCE " in rt and "strata-r26p0217/terminal/serve/server_parts/http_api.py " in rt
          and "work/r26/gate-0217s2c-rulestage/serve_client.py " in rt and "work/r22/pic_budget.py " in rt, rt[-1500:])
    # 14. THE TOOL-CALL RULE OF 11-20 (Karl, option 1): the replay through each arm's own parser, the pooled one-sided test,
    # the re-decide - on the REAL stored runs (read only) and synthetic copies of their records in this scratch folder
    R26 = WS / "results/r26/gate-0217s2c"
    cfg_tp, cfg_tb = R26 / "configs" / "TP.json", R26 / "configs" / "TB.json"
    tpj = sorted((R26 / "toolcalls" / "TP").glob("live-*.jsonl"))[0]
    tbj = sorted((R26 / "toolcalls" / "TB").glob("live-*.jsonl"))[0]
    lost = next(r for r in read_jsonl(tpj) if r["id"] == "o-write-test" and r["rep"] == 0)
    check("fisher_greater: [[3, 0], [0, 3]] -> 1/20; 0 of n v 0 of n -> 1; 7 of 162 v 10 of 162 -> not below 0.05",
          abs(fisher_greater(3, 3, 0, 3) - 0.05) < 1e-12 and fisher_greater(0, 10, 0, 10) == 1.0 and fisher_greater(7, 162, 10, 162) > 0.5,
          (fisher_greater(3, 3, 0, 3), fisher_greater(7, 162, 10, 162)))
    v1_, w1_ = replay(lost, cfg_tp)
    v2_, w2_ = replay(lost, cfg_tb)
    check("replay: v0.2.17 run 1's TP o-write-test r0 LOST? (the real record) through TP's own parser (strata-r26p0217) -> NO CALL; "
          "through the daily's (strata-r22p028x) -> NO CALL (the reviewer's feed.py finding)", v1_ == "NO CALL" and v2_ == "NO CALL"
          and "state at the stop 'reasoning'" in w1_, (w1_, w2_))
    call_tail = ("\n```\n\nNow the call.\n<tool_call>\n<function=write>\n<parameter=path>\ntests/test_toolparse.py\n</parameter>\n"
                 "<parameter=content>\nx = 1\n</parameter>\n</function>\n</tool_call>")
    lc = dict(lost, reasoning=lost["reasoning"] + call_tail, reasoning_chars=len(lost["reasoning"]) + len(call_tail))
    v3_, w3_ = replay(lc, cfg_tp)
    v3b, w3b = replay(lc, cfg_tb)
    check("replay: the same reasoning + a complete unfenced write call after its fence -> CONFIRMED LOST naming 'write' on TP's "
          "parser and on the daily's", v3_ == "CONFIRMED LOST" and "['write']" in w3_ and v3b == "CONFIRMED LOST", (w3_, w3b))
    held = dict(lost, reasoning=lost["reasoning"] + "\n```\n\n<tool_call>\n<function=write>\n<parameter=path>\nx.py\n",
                reasoning_chars=None)
    v4_, w4_ = replay(held, cfg_tp)
    check("replay: an unfenced write call cut at the stop -> CONFIRMED LOST: the arm's own parser holds a call for 'write' "
          "(declared) at the stop (pinned, L3 of the rule review 11-20)", v4_ == "CONFIRMED LOST" and "holds a call for 'write'" in w4_, w4_)
    # (S1 of the rule review 11-20) a port parser that QUOTES a call the daily's parses: a stand-in tree whose frontend.py
    # OutputParser never leaves text (the class of regression the daily's guard is for), in this scratch folder
    fk = root / "fakeport" / "serve"
    fk.mkdir(parents=True, exist_ok=True)
    (fk / "server.py").write_text("# the selftest's stand-in tree (no server)\n")
    (fk / "frontend.py").write_text(
        "# the selftest's stand-in parser: every call is taken as text (a quote misjudgement) - S1 of the rule review 11-20\n"
        "def openai_to_messages(body):\n"
        "    return [], [dict(name=(t.get('function') or t).get('name')) for t in body.get('tools') or []], {}\n"
        "class OutputParser:\n"
        "    def __init__(self, thinking=True, tools=None, stream_tools=True, recover=True, declared_only=False, deferred=False):\n"
        "        self.state, self.buf, self.pending = 'text', '', []\n"
        "    def feed(self, s):\n"
        "        return []\n"
        "    def finish(self, reason=None):\n"
        "        return []\n")
    cfg_q = root / "fakeport-TP.json"
    cfg_q.write_text(json.dumps(dict(json.loads(cfg_tp.read_text()), server=str(fk / "server.py"))))
    vq, wq = replay(lc, cfg_q)
    check("replay (S1): the complete unfenced write call through a port parser that quotes it -> NO CALL there; the daily's parses it "
          "-> CONFIRMED LOST there (the guard's two sides)", vq == "NO CALL" and v3b == "CONFIRMED LOST", (wq, w3b))
    jan = dict(lost, shape="jan", id="j-calc")
    cut = dict(lost, reasoning_chars=30000)
    bad_seed = dict(lost, seed=1)
    r5 = [replay(x_, cfg_tp) for x_ in (jan, cut, bad_seed)]
    check("replay: a jan-shape record (its tools are not in the record) / a reasoning cut by the client / a seed that does not "
          "rebuild -> NOT DECIDED each, named", [x_[0] for x_ in r5] == ["NOT DECIDED"] * 3 and "jan-shape" in r5[0][1]
          and "last 1421 of 30000" in r5[1][1] and "seed" in r5[2][1], r5)
    import zlib
    oc_tools = trl().SHAPES["opencode"](dt.date.today())[1]
    jl = dict(lost, shape="jan", id="j-calc", seed=2810000 + (zlib.crc32(b"j-calc") % 100000) * 16, tools=oc_tools)
    v6_, w6_ = replay(jl, cfg_tp)
    v7_, w7_ = replay(dict(lost, tools=oc_tools), cfg_tp)
    v8_, w8_ = replay(dict(jl, tools=None), cfg_tp)
    names_only = [{"type": "function", "function": {"name": (x_.get("function") or {}).get("name"), "parameters": {"type": "object"}}}
                  for x_ in oc_tools]
    v9_, w9_ = replay(dict(jl, tools=names_only), cfg_tp)
    v9c, w9c = replay(dict(lc, shape="jan", id="j-calc", seed=jl["seed"], tools=names_only), cfg_tp)
    check("replay (S3): a jan-shape record with the tool NAMES only (what the client keeps from 11-20) replays: the quoted markup "
          "-> NO CALL; the complete unfenced write call -> CONFIRMED LOST ('write' declared by name)", v9_ == "NO CALL"
          and v9c == "CONFIRMED LOST" and "['write']" in w9c, (w9_, w9c))
    check("replay (the client records the tools, 11-20): a jan-shape LOST? WITH its tools in the record replays from the record alone "
          "(here NO CALL: the same quoted markup); an opencode record with its tools -> NO CALL; the jan record without them -> NOT "
          "DECIDED (records before 11-20)", v6_ == "NO CALL" and v7_ == "NO CALL" and v8_ == "NOT DECIDED" and "jan-shape" in w8_, (w6_, w7_, w8_))
    st_, ln_, rp_, dd_ = toolcalls_rule(tbj, tpj)
    check("toolcalls_rule (S1, S2) on v0.2.17 run 1: the port's NO CALL guarded by the daily's parser (NO CALL too); NOT INDEPENDENT "
          "DRAWS said; paired per item (INFO): of the distinct seeded requests the port only 0, the daily only 4 (the reviewer's count)",
          "the daily's parser (the guard): NO CALL too" in "\n".join(rp_) and "NOT INDEPENDENT DRAWS" in ln_
          and dd_["paired"]["port_only"] == 0 and dd_["paired"]["daily_only"] == 4 and dd_["paired"]["one_seed"]
          and any(x_.startswith("  paired per item (INFO)") for x_ in rp_), (dd_["paired"], [x_ for x_ in rp_ if "guard" in x_][:1]))
    check("toolcalls_rule on v0.2.17 run 1 (the real stored records): PASS - the LOST? replays to NO CALL; spurious pooled over the "
          "3 stored runs (v0.2.16 run 1, v0.2.16 run 2, v0.2.17 run 1): the daily 10/162, the port 7/162, not worse; the per-build "
          "line names both port builds; the unfenced note", st_ == "PASS" and "o-write-test r0 (seed 3110288) LOST? NO CALL" in ln_
          and "pooled over 3 runs (v0.2.16 run 1, v0.2.16 run 2, v0.2.17 run 1)" in ln_ and "the daily 10/162, the port 7/162" in ln_
          and "not worse" in ln_ and "engine-r25p0216s2" in rp_[1] and "engine-r26p0217s2" in rp_[1] and "by design" in ln_, (st_, ln_[:900], rp_[1]))

    def tcdir(name, tp_rows, tb_rows=None):
        o = root / name
        for arm, rows in (("TB", tb_rows if tb_rows is not None else read_jsonl(tbj)), ("TP", tp_rows)):
            (o / "toolcalls" / arm).mkdir(parents=True, exist_ok=True)
            (o / "toolcalls" / arm / f"live-x-{arm}.jsonl").write_text("".join(json.dumps(r) + "\n" for r in rows))
        (o / "configs").mkdir(exist_ok=True)
        for c_ in ("TB", "TP"):
            shutil.copy(R26 / "configs" / f"{c_}.json", o / "configs" / f"{c_}.json")
        return o / "toolcalls" / "TB" / "live-x-TB.jsonl", o / "toolcalls" / "TP" / "live-x-TP.jsonl"
    tpr = read_jsonl(tpj)
    a_, b_ = tcdir("tc-conf", [lc if r is not None and r["id"] == "o-write-test" and r["rep"] == 0 else r for r in tpr],
                   [lc if r["id"] == "o-write-test" and r["rep"] == 0 else r for r in read_jsonl(tbj)])
    st_, ln_, *_x = toolcalls_rule(a_, b_)
    check("toolcalls_rule: a CONFIRMED LOST call on the port -> FAIL, even with the same confirmed loss on the daily", st_ == "FAIL"
          and "1 CONFIRMED LOST call(s) on the port" in ln_, ln_[:400])
    a_, b_ = tcdir("tc-reg", [lc if r["id"] == "o-write-test" and r["rep"] == 0 else r for r in tpr])
    (b_.parents[2] / "configs" / "TP.json").write_text(cfg_q.read_text())
    st_, ln_, rp_, *_x = toolcalls_rule(a_, b_)
    check("toolcalls_rule (S1): the port's parser quotes a complete call the daily's parses -> NOT-DECIDED, named 'a possible port "
          "parser regression (Karl decides)' - never NO CALL, never PASS", st_ == "NOT-DECIDED" and REGRESSION in ln_
          and "o-write-test r0 (seed 3110288) LOST? NOT DECIDED" in ln_ and any("THE DAILY'S parser" in x_ for x_ in rp_), ln_[:500])
    worse = [dict(r, verdict="SPURIOUS") if r["expect"] == "none" and not r["verdict"].startswith("SPURIOUS") else r for r in tpr]
    a_, b_ = tcdir("tc-worse", worse)
    st_, ln_, _r, dd_ = toolcalls_rule(a_, b_)
    check("toolcalls_rule: the port spurious on every must-not prompt of a 4th run -> pooled one-sided p < 0.05 -> FAIL (WORSE), "
          "the 4 runs named (this run last)", st_ == "FAIL" and "worse than the daily" in ln_ and dd_["pooled"]["p"] < 0.05
          and len(dd_["pooled"]["runs"]) == 4 and dd_["pooled"]["runs"][-1][0].startswith("this run"), ln_[:400])
    a_, b_ = tcdir("tc-jan", [dict(r, verdict="LOST?") if r["shape"] == "jan" and r["id"] == "j-calc" and r["rep"] == 0 else r for r in tpr])
    st_, ln_, *_x = toolcalls_rule(a_, b_)
    check("toolcalls_rule: a jan-shape LOST? on the port (not replayable here) -> NOT-DECIDED, named (never PASS)", st_ == "NOT-DECIDED"
          and "not replayable" in ln_ and "jan-shape" in ln_, ln_[:400])
    a_, b_ = tcdir("tc-err", [dict(r, verdict="ERROR") if i_ == 5 else r for i_, r in enumerate(tpr)])
    st_, ln_, *_x = toolcalls_rule(a_, b_)
    a2_, b2_ = tcdir("tc-n", tpr[:-1])
    st2_, ln2_, *_x = toolcalls_rule(a2_, b2_)
    check("toolcalls_rule: an ERROR -> FAIL; a response fewer on the port -> FAIL", st_ == "FAIL" and "errors" in ln_ and st2_ == "FAIL"
          and "not the same responses" in ln2_, (ln_[:200], ln2_[:200]))
    pw = fisher_power(162, 162, 2 * 10 / 162, 10 / 162)
    check(f"fisher_power at the pooled counts (162 v 162, the daily's 6.2 %): a doubled port rate is found {100 * pw:.0f} % of the time "
          "(between 0 and 1, more for a tripled rate)", 0.0 < pw < 1.0 and fisher_power(162, 162, 3 * 10 / 162, 10 / 162) > pw, pw)
    before = {f_.name: (f_.stat().st_mtime_ns, sha(f_, 16)) for f_ in R26.iterdir() if f_.is_file()}
    rdf = root / "redecide-test.txt"
    rc_ = quiet(cmd_redecide, argparse.Namespace(outdir=str(R26), out=str(rdf)))
    after = {f_.name: (f_.stat().st_mtime_ns, sha(f_, 16)) for f_ in R26.iterdir() if f_.is_file()}
    rt_ = rdf.read_text() if rdf.exists() else ""
    check("redecide on v0.2.17 run 1 (into this scratch): rc 0; the new toolcalls PASS; the original verdict and gate named; the "
          "re-decided verdict no longer FAIL (tool calls); the run's own files untouched (every file's mtime and sha256 the same)",
          rc_ == 0 and "THE NEW toolcalls GATE: PASS" in rt_ and "THE ORIGINAL toolcalls GATE: FAIL" in rt_
          and "THE ORIGINAL VERDICT: 2C-SERVE FAIL (tool calls)" in rt_ and "2C-SERVE FAIL (tool calls)" not in rt_.split("THE RE-DECIDED VERDICT")[1].splitlines()[1]
          and before == after, rt_[:1500])
    check("redecide (L6): the output names the rules file that wrote it and its sha256", f"sha256 {sha(Path(__file__).resolve(), 12)} "
          "(the file that wrote this re-decide)" in rt_ and "THE RULES: " in rt_, rt_[:600])
    print(f"gate0217s2c selftest: {n[0]} checks, {len(fails)} failure(s)")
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
    p = sub("window")
    p.add_argument("minutes", type=int)
    sub("suite", "out")
    p = sub("namedtests", "out")
    p.add_argument("--module", required=True)
    p = sub("launcher", "config")
    for x in ("--run-strata", "--switch-model", "--phase-end", "--ensure"):
        p.add_argument(x)
    p = sub("srvpins")
    p.add_argument("--env", required=True)
    sub("toolcalls", "tb", "tp")
    p = sub("undecl", "dir")
    p.add_argument("--serverlog", nargs="*")
    p.add_argument("--config", help="the arm's config: its server tree's own strict_call_end classifies markup left as text")
    p = sub("undrep", "dir")
    p.add_argument("--serverlog", nargs="*")
    p.add_argument("--config", help="the arm's config: its server tree's own strict_call_end classifies markup left as text")
    sub("undrepcase", "config")
    sub("guard", "file")
    sub("keep", "dir")
    p = sub("mainsp", "dir")
    p.add_argument("--plan", required=True)
    sub("repeatinfo", "tb", "tp")
    p = sub("piccpu", "cpu_json")
    p.add_argument("--manifest")
    p = sub("picanswers", "sp", "sv")
    p.add_argument("--manifest")
    sp.add_parser("rules").add_argument("out")
    p = sp.add_parser("decide")
    p.add_argument("outdir")
    p.add_argument("--quiet", action="store_true")
    p = sp.add_parser("redecide")
    p.add_argument("outdir")
    p.add_argument("--out", required=True)
    sp.add_parser("selftest").add_argument("scratch")
    a = ap.parse_args()
    if a.cmd == "selftest":
        return selftest(a.scratch)
    return {"pins": cmd_pins, "armenv": cmd_armenv, "startlines": cmd_startlines, "window": cmd_window, "suite": cmd_suite,
            "namedtests": cmd_namedtests, "launcher": cmd_launcher, "srvpins": cmd_srvpins, "toolcalls": cmd_toolcalls2,
            "undecl": cmd_undecl, "undrep": cmd_undrep, "undrepcase": cmd_undrepcase, "guard": cmd_guard, "keep": cmd_keep, "mainsp": cmd_mainsp, "repeatinfo": cmd_repeatinfo, "piccpu": cmd_piccpu, "picanswers": cmd_picanswers,
            "rules": cmd_rules, "decide": cmd_decide, "redecide": cmd_redecide}[a.cmd](a)


if __name__ == "__main__":
    sys.exit(main())
