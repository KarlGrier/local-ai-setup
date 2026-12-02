#!/usr/bin/env python3
"""r24_rules.py - THE RULES AND TOOLS of the r24 gap driver (work/r24/gaps/gap-r24.sh), engine-speed round 1111. Written
2026-11-13 at the desk; NOT RUN on a gap: only `selftest`, the driver's --dry-run and its --mock test ran. One driver, one
ARM FILE per gap (work/r24/gaps/arms/<GAP>.json: its arms, steps, minutes and decision text); this file checks an arm
file, writes the per-step configs, plans the steps, checks every engine as it serves, reads the logs and writes the
decision. Inputs (binding): results/r24/PLAN-MAIN-1113.md (testing rules), PLAN-EXPERIMENTAL-1113.md (ground rules, X5 X6
X7 X9 X14), GAP-SCHEDULE-1113.md (P2, P3, the gap table, Karl's answers of 11-13), A0/DESK-A0.md (switches, pool layout).
MEASUREMENTS ONLY: 8080 stays the daily (configs/P028x.json, engine-r23afetch 153ce47d3ef0), nothing switches, nothing is
built, no served config changes. A verdict here is a proposal to Karl, never an adoption.

THE CONFIGS (written at run time into the gap's configs/, one per step): configs/P028x.json's TEST FORM (the picture reader
and its keys stripped, as switch_rules / sq.py strip it), the exe = the gap's engine (ENGINES, by sha256), its own engine
log, STRATA_DEBUG=1 (server.py's raw-ids line for the client; the engine binary must not read it), then the step's FORM:
  free     as served (adaptive tier, --pcie-frac auto, the lookup drafter at its default): FREE-RUNNING
           (11-16, gap A3p: a free step's "pin_share": "0.40" adds --pcie-frac 0.40 and nothing else - the share held, the
           rest as served; its starts must show no PCIe probe / share line. Not with STRATA_PCIE_BALANCE in the arm: a given
           --pcie-frac unhooks BALANCE in the engine, gen:3588 pcie_given / gen:4277-4279 pcie_balance())
  record   --pcie-frac 0.40 (pinned) + the lookup choice (arm file "lookup": off = --spec 8 --mtp-max-t 7 --suffix-draft 0:
           verifier and drafter max_t 8, S_mtp 7, 6 drafts = the served sizes (FORMATS.md 13:36, checked against the code);
           served = unchanged) + STRATA_WINDOW_RECORD=<rec/TAG.wrec>; a fresh start, the plan's fixed order
  replay   the record form's flags + STRATA_WINDOW_REPLAY=<the record or a fixture> + STRATA_WINDOW_RECORD=<its own>
           (+ STRATA_WINDOW_REPLAY_DRAFT=1 where the arm file says the drafter's time belongs in the window)
  placement "held" (KERNEL arms): --adapt-swaps 0 + --expert-cache 2500 (exact7's pin, slots compared between starts);
           "adaptive" (CACHE-POLICY arms): the tier on - the same token rows, routing recomputed live, each policy decides
then the arm's own env (None removes a key), args and P1 instrumentation groups (P1_IFACE; a group whose switch name is
not known yet refuses the step). Every config is rebuilt and compared by `configs --check` before the gap opens.
EVERY START (one fresh test server, bringup/lib/with_server.sh, 127.0.0.1:8081, PAID_SEARCH_KIND=test, the standard
sampling T 1.0 / top-p 0.95 / top-k 20 / min-p 0.05 in every request body, checked by the client): `envchk` as it serves
(exactly one engine of the gap's binary = its sha256; the config's env exactly and no other STRATA_* key; 2 GPUs;
argv = [exe, --serve, *the config's args]; the parent server.py names this config); `lines` on its engine-log slice
(exactly one "engine started" line = the config's command line; the EXACT-sampling line; no fatal line; the form's lines:
pinned share = no PCIe probe / share line; held placement = "STRATA_ADAPT_FETCH is off (the adaptive tier is off)";
adaptive = the fetch=2 start line; lookup off = no lookup windows; the arm's require / forbid lines; the slot counts);
the driver's watch (a foreign GPU user, VmSwap > 0 of this gap's engine, MemAvailable < 12 GB on 2 polls in a row, the
time limit, the client's rc, a leftover after the run, a kernel check). Any FAIL leaves THE START out (named).
FIXED WORK = a replay start whose client ids equal its record's start's (`samework`), whose own record equals the
replayed one (fw_harness.py fidelity) and whose logs hold no "MISMATCH - not a faithful replay" / "ERR replay" / STOPPED
line (the engine's own check against the E line: windows, handed-out tokens, finish); kernel arms also need MATCHED slot
counts with their base. Its speed number = ms per decode window (the decode-timing line where both sides have it, else generated ms /
windows from the stats line - the same source on both sides). FREE-RUNNING speed = decode tok/s (generated / generated
ms, summed over the requests); acceptance and adaptation included.
THE SPEED RULE (each comparison, interleaved starts): change = mean(arm) / mean(base) - 1 (ms: lower is better; tok/s:
higher); noise = the larger of the two arms' half-ranges relative to the base mean; BETTER beyond noise / WORSE beyond
noise / WITHIN NOISE; fewer than the arm file's min_starts complete starts on a side = NOT DECIDED (the short side named).
With 2-3 starts a side this is a screen (a no-change false alarm of ~10-15 % at 3 v 3, the 11-10 simulation), not proof.
THE ACCEPTANCE-ADJUSTED METRIC (11-17, Karl: "use acceptance-adjusted time for switches that don't change drafting, with
two guards"; results/r24/BASE-DRIFT-1117.md): a comparison with metric "adj_tok_s" (free-running starts, P1 group A on)
judges decode time at equal acceptance. Per start: tokens per window t = generated / windows and ms per window m =
generated ms / windows (the stats line). Each start's adjusted time = m - 3.03 * (t - the base's mean t), the slope of the
11-17 fit (17 base starts in 5 gaps, residual 0.29 %; a 4-start fit is too unstable: 2.3-4.2 on 11-16's gaps), with the
comparison's own pooled fit printed beside it; adjusted tok/s = 1000 * the base's mean t / adjusted time. The speed rule
above applies to the adjusted times, its noise at least 2 standard errors of the difference (the per-start sd: this
comparison's own pooled sd, at least the fit's 0.29 % residual) and at least 0.3 %. Beside it: the implied net at the
arm's own acceptance (the adjusted change + 0.495 x the tokens-per-window change), a FLAG when the adjusted verdict is
BETTER and the net is not positive. The priors hold where they came from: arm_problems allows adj_tok_s only on engine
r24diag2 (11-17 night, Karl's pre-approved rule: also an engine of ADJ["off_unchanged"] when the comparison names its OFF = UNCHANGED
exact7 step - the base arm, none of the engine's new switches set, against P028x's stored run - and that step PASSES; not PASS
= NOT DECIDED), the main request set, free serve steps with the share free and P1 group A. THE TWO GUARDS, checked in every such comparison:
(1) acceptance - the arm's mean tokens per window against the base's; (2) the window-width mix - the mean window width
over every window of the start (its "strata serve: windows (src):" lines, which must cover all of its windows), at equal
acceptance (width - 0.832 * (t - the base's mean t): width follows acceptance, corr 0.988 over the 17 starts). "Beyond
noise" for a guard = more than 2 standard errors of the difference, from the per-start sd: this comparison's own pooled
sd, at least the 11-17 sd (tokens per window 3.15 %, width at equal acceptance 0.33 %) - the sampled text's luck, which
a few starts with repeated outputs understate. A guard beyond noise, or not checkable, means the switch touches
drafting. The window-width guard tripped or not checkable: the comparison is JUDGED ON RAW tok/s (the speed rule with a
1.6 % noise floor; the 4 v 4 raw method resolves about 3.7 %). The acceptance guard tripped: NOT DECIDED (review 11-17) -
the trip picks out starts whose acceptance luck differs, and raw tok/s from the same starts carries that luck (a no-effect
switch would read BETTER half the time after such a trip), so the next step is a raw-time comparison with more and
longer requests per start, as a drafting switch. Raw tok/s is reported beside the adjusted figure either way.
THE CONTRACTS (a comparison counts only when its contract holds):
  byte       exact7 (bringup/lib/exact7.sh, pin 2500) of the arm against the base in this gap: 7/7 identical with slots
             MATCHED = BYTE-IDENTICAL; fewer = DIFFERS (drop, correctness); slots DIFFER = NOT DECIDED (the slot-pin rule)
  rounding   THE DECODE-PATH CHECK (review 11-13): the arm and the base replayed in the same windows with the top-8 logits,
             plus a base repeat (fw_harness.py kernelcmp): per position the greedy picks and the top-1 logits, the arm's
             difference from the base over the larger of the repeat's and A1's width-to-width difference by THE X2 RULE
             (the whole 95 % interval <= 1.0 = PASS, wholly > 1.0 = FAIL, whatever its width; straddling 1.0 decides
             only with a half-width <= 0.10, by its point; else NOT DECIDED) = ROUNDING-LEVEL ON THE DECODE PATH; not run = NOT DECIDED. The yardstick KL rule on pf_yardstick
             long40 (THE PROMPT PATH, experts on the CPU) is a no-regression check only: its FAIL breaks the contract
  placement  the arm changes only where threads / caches run: outputs unchanged BY DESIGN, NOT TESTED here (said so)
  byte + also_policy  (11-17 night, gap FE review) a byte contract whose arm also writes admitted cache slots that exact7
             cannot see (exact7.sh runs --adapt-swaps 0: the tier off): the byte contract AND the policy read-back of the
             named check start must both HOLD; either BROKEN = BROKEN; anything else NOT DECIDED
  policy     a cache-policy arm: the admission read-back (STRATA_ADAPT_FETCH_VERIFY + STRATA_ADAPT_CHECKRES) must report
             0 differing slots and 0 mismatched windows; outputs differ by tier rounding by design (not judged here)
  distribution  the Qwen sampled-distribution test (work/r23/sampled-qwen/sq.py, its frozen rule) PASS before the speed
             result counts (A5, Karl 11-13)
  spread     (11-16, gap GBAL: a timing-fed CPU / GPU tier split, adopted as served) all of: E7DIV - the arm's exact7
             against the base's next to a rounding reference's (gap 9's rule, gap9_verdicts.py e7div: items differing <=
             the reference's + 1, median matching prefix over the 4 decode items >= half the reference's); the arm's
             engagement line in each of its exact7 decode items; the long40 KL rule (no regression, as `rounding`); the
             sampled-distribution test PASS; and the arm's own exact7 repeat judged by E7DIV against the same reference
             (Karl 11-16: the window record / replay replays rows, not per-layer PCIe counts, and every replay pins the
             share, which unhooks BALANCE - so no record-once / replay-the-rest 7/7 exists for it; a repeat FAIL = BROKEN)
READ-OUTS (11-16): "repeat" = per group of starts, how often each seeded request gave the same generated ids in every
counted start (and pairwise, with the median first differing position) - the client's rec.jsonl ids, nothing new recorded.
X8 (P4's binary): its own last line decides EQUALITY (bit equality: EQUALITY PASS / KILL THIS ROUND (correctness) / NOT
DECIDED, with its exit code, the step's watch FAILs honored); the X8 GRADE (Karl 11-13) is the full read's packed / served time ratio on the width mix
(A1's width histogram when A1's record exists - the weighted means of the per-width bounds, conservative both ways - else
the binary's equal-weight line; the decision says which): 95 % upper bound <= 1.01 = SCREEN PASS ("not slower": the freed
VRAM is worth ~150-190 more expert-cache slots - the next step is a whole-window test with them added, which decides the
win); 95 % lower bound > 1.01 = KILL THIS ROUND (slower); anything else = NOT DECIDED (resolution too poor).
OTHER TEST BINARIES (11-17 night, gap FE): a pin with "judge": "lastline" - PASS = exit 0 and its pass line; FAIL = exit 1 or
its fail line; anything else NOT DECIDED (also: the step's watch FAILed, or the binary's sha256 is not the pin's). The gate is
the driver's x8_TAG; the decision reports it through gate_lines. Its timings are desk read-outs.
PRIVATE GAPS (Karl 11-13: B1, X9): every raw corpus-bearing output (records, traces, request records, engine / server
logs, configs) lives under tmp/r24-b1-private/ (umask 077: 700 dirs, 600 files); only the decision / summary / gates /
rules / result text is copied to results/r24/gaps/GAP/. Every gap first runs work/r24/pregap-nvrm-check.sh (0 PASS, 2
not yet = busy, else refused).
VERDICT WORDS: comparisons - KEEP CANDIDATE (better beyond noise AND the contract holds: a proposal to Karl, nothing
switches) / DROP (within noise or worse) / DROP (CORRECTNESS) / NOT DECIDED; experimental items - SCREEN PASS / KILL THIS
ROUND (the reason) / NOT DECIDED; diagnostics - a READ-OUT or a documented LIMIT. Never "adopted", never "proven".
Wording per gap is the arm file's "decide" text, frozen into rules.txt with this docstring before the gap opens.
THE FORCED-PATH FIXTURES and the width-to-width rule: fw_harness.py (its docstring). Until FORMATS.md is adapted, every
step that records or replays is refused (the gap does not open); A5 and X14ref need no record.
"""
import argparse
import copy
import hashlib
import importlib.util
import json
import os
import re
import shutil
import signal
import subprocess
import sys
import time
from pathlib import Path

sys.dont_write_bytecode = True
WS = "/home/USER/ai-speed-testing/strata-compare"
GD = f"{WS}/work/r24/gaps"
MOCK = os.environ.get("R24_MOCK_DIR", "")
RES = f"{WS}/results/r24/gaps"
LOGS = f"{WS}/logs/r24/gaps"
SERVED = f"{WS}/configs/P028x.json"
DAILY_SHA = "153ce47d3ef0"
PY = f"{WS}/.venv/bin/python"
FW = f"{GD}/fw_harness.py"
NVRM = f"{WS}/work/r24/pregap-nvrm-check.sh"
CORPUS_CLIENT = f"{GD}/corpus_client.py"
C256_CLIENT = f"{GD}/c256_client.py"     # (Karl 11-14: gap C256's client - synthetic prompts only)
WORKWIN = f"{WS}/work/r24/schedule/workwin.py"
PG4 = f"{WS}/work/r22/port_gap4.sh"      # (the verify pass: its begin runs PG_MAY_START right before the lock)
SRVSH = f"{WS}/bringup/lib/srv.sh"       # (the verify pass: SRV_LOG_DIR puts a private gap's server log in its folder)   # Karl 11-13: the working window (may-start WORST before every try / begin)
PRIVATE_ROOT = f"{WS}/tmp/r24-b1-private"
GPU5080 = "GPU-UUID-RTX5080"
X8_RE = re.compile(r"^X8 RESULT: (PASS|FAIL|ERROR|REFUSED) \(exit ([0-3])\)(;.*)?$", re.M)
X8_TIMING = re.compile(r"^X8 TIMING kind=full T=(?P<T>[1-8]) .*?ratio_med=(?P<r>[\d.]+) ratio_ci95_lo=(?P<lo>[\d.]+) ratio_ci95_hi=(?P<hi>[\d.]+)", re.M)
X8_TIMING_EQ = re.compile(r"^X8 TIMING kind=full T=1-8 weights=equal .*?ratio_med=(?P<r>[\d.]+) ratio_ci95_lo=(?P<lo>[\d.]+) ratio_ci95_hi=(?P<hi>[\d.]+)", re.M)
CONFIRM = f"{WS}/work/r23/confirm-0213/confirm0213_rules.py"
STANDARD = {"temperature": 1.0, "top_p": 0.95, "top_k": 20, "min_p": 0.05}
HARNESS_ENV = {"STRATA_DEBUG": "1"}
ALLOWED_EXTRA = {"STRATA_MON_GPU"}
PIN_SLOTS = "2500"
PCIE_PIN = "0.40"
PIN_SHARE_RE = re.compile(r"0\.\d{1,2}")   # (11-16) a free step's pin_share: a share in [0, 1) with at most two decimals
PROF = f"{MOCK}/prof" if MOCK else f"{WS}/bringup/out/logs/prof"   # (11-16) exact7.sh's per-item outputs (run.sh)
E7_ITEMS = ("x-math", "s-math", "x-code", "s-code", "x-p2000", "x-32k", "x-112k")
E7_DECODE = ("x-math", "s-math", "x-code", "s-code")
STRIP_ARGS = ("--vision",)
STRIP_KEYS = ("vision", "fallback", "model_not_running")
# the gap engines, pinned by sha256 (first 12) and SOURCE; PENDING = not built / not reviewed yet (the gap refuses)
ENGINES = {
    "r24diag": {"dir": f"{WS}/engine-r24diag", "sha12": "2a7a5006b8a2",
                "source": "branch r24-diag fb31f74472ec67a89b0201000bc598e77e5ad1a6"},
    # final (11-13 13:35: rebuilt after the review - the replay MISMATCH line, the E line's produced=, both logging-off
    # switches; FORMATS.md names the same sha256 01afd704826765c537a2d37d854140e9a1b281c167c94e11a1fe184c4b05e7f9)
    # Karl 11-14 (gap C256): the served daily's own engine (configs/P028x.json's exe), at another --max-context only
    "daily": {"dir": f"{WS}/engine-r23afetch", "sha12": "153ce47d3ef0", "source": "branch r23-adaptfetch f381bfdf55098dba601fab70e0d6c756a1da586f"},   # (the served daily: configs/P028x.json's exe)
    "r24diag2": {"dir": f"{WS}/engine-r24diag2", "sha12": "01afd7048267",
                 "source": "branch r24-diag2 6fb63f03971e1fd20f731005ca675990c2dbd96c"},
    # Karl 11-17 (gap BV): engine-r24diag2 + STRATA_WINDOW_RECORD_QLIST (logging only; results/r24/BV/build-r24diag3.sh)
    "r24diag3": {"dir": f"{WS}/engine-r24diag3", "sha12": "4d6cc4bcab82",
                 "source": "branch r24-diag3 51034d4fb383baec059371728b07038b209a9830"},
    # Karl 11-17 (gap X11S, X11 stage 1): engine-r24diag3 + STRATA_X11 (shadow; results/r24/X11/build-r24x11.sh)
    "r24x11": {"dir": f"{WS}/engine-r24x11", "sha12": "fcc696893705",
               "source": "branch r24-x11 56688a70b5495f2e750d675617479dd19117263a"},
    # Karl 11-17 (gap FE, Astra #01 variant 1): engine-r24x11 + STRATA_FETCH_EARLY (results/r24/FE/build-r24fe.sh);
    # new_env = the switches this engine adds over r24diag2 (none may be set in an off_unchanged step's arm)
    "r24fe": {"dir": f"{WS}/engine-r24fe", "sha12": "a5a18a2e0b9f",
              "source": "branch r24-fe d95b5532a2c422339cf81df03379c50b7300acc4",
              "new_env": ["STRATA_FETCH_EARLY", "STRATA_FETCH_EARLY_BLOCKS", "STRATA_X11", "STRATA_X11_B", "STRATA_X11_CPU",
                          "STRATA_WINDOW_RECORD_QLIST"]},
}
# the P1 interface (A0 section 4; engine-r24diag2). Adapted to results/r24/P1/FORMATS.md = formats_sha (None: not yet).
# A group's value: {"env": {...}, "args": [...]} ("{trace}" in a value = this step's trace file); None = its switch name
# is not known yet (a step needing it is refused). "lines": regexes of P1's engagement lines (None = not known yet).
P1_IFACE = {
    "formats_sha": "515ed90b34661a5902a12a11c7689c4a9f85a4b1f707b47d7bd2a89804b162ef",   # results/r24/P1/FORMATS.md, 11-13 13:36 (the post-review engine 01afd7048267)
    "record_env": "STRATA_WINDOW_RECORD", "replay_env": "STRATA_WINDOW_REPLAY", "replay_draft_env": "STRATA_WINDOW_REPLAY_DRAFT",
    "logits_env": "STRATA_WINDOW_RECORD_LOGITS",
    "groups": {                  # FORMATS.md section 1
        "A": {"env": {"STRATA_SPEC_DEPTH": "1"}, "args": []},       # widths / acceptance per width and source, lookup depths
        "B": {"env": {"STRATA_DECODE_TIMING": "1"}, "args": []},    # decode bytes
        "C": {"env": {"STRATA_DECODE_TIMING": "1"}, "args": []},    # decode intervals per layer-step
        "E": {"env": {"STRATA_DECODE_TIMING": "1"}, "args": []},    # decode PLE
        "D": {"env": {"STRATA_POOL_WAKE": "1"}, "args": []},        # pool wake
        "F": {"env": {"STRATA_PCIE_STAMPS": "1"}, "args": []},      # PCIe copy stamps, read every window (X9's map; A1 prices it)
        "G": {"env": {}, "args": ["--dump-routing-v2", "{trace}"]},  # the v2 routing trace
        "GX6": {"env": {"STRATA_ROUTE_TRACE_CAND": "32", "STRATA_ROUTE_TRACE_NEXT": "4"}, "args": []},   # X6: top-32, router L+1
        "H": {"env": {}, "args": []},                                # the BALANCE / MIN1 lines print whenever those switches are set
        "I": {"env": {"STRATA_CLOCK_PAIR": "1"}, "args": []},       # host / GPU clock pairs
        "VT": None,              # the VERIFY_TRACE host ring per request: not in engine-r24diag2 (FORMATS.md)
        "X7": None,              # the exact-zero census: not in engine-r24diag2
        "LOOKUP_FIXED": None,    # a fixed lookup window choice: not in engine-r24diag2 (records run --suffix-draft 0 or as served)
    },
    "lines": {"balance": r"pcie model \(STRATA_PCIE_BALANCE\):", "min1": r"PCIE_MIN1: \d+ of this request's \d+ decode layer-steps",
              "pcie_mode": None, "replay_on": r"replayed recorded request \d+: \d+ windows", "record_on": None},
    "replay_bad": r"ERR replay|MISMATCH - not a faithful replay|STOPPED after \d+ of its \d+ recorded windows|the decode left the recorded history|committed rows differ from the record",
    "parse": {                   # FORMATS.md section 5 (tolerant: the free text after the fixed part is kept as `rest`)
        "depth_lookup": r"spec depth \(lookup windows\): accepted/tested(?P<pairs>(?: \d+/\d+)+)",
        "windows": r"strata serve: windows \((?P<src>[a-z]+)\): (?P<rest>.+)",
        "bytes": r"strata decode bytes: CPU experts (?P<cpu_gb>[\d.]+) GB \((?P<cpu_gbs_pool>[\d.]+) GB/s over (?P<pool_ms>[\d.]+) ms, (?P<cpu_gbs_decode>[\d.]+) GB/s over (?P<decode_ms>[\d.]+) ms\)(?P<rest>.*)",
        "intervals": r"strata decode intervals per layer-step: (?P<rest>.+)",
        "wake": r"pool wake \(STRATA_POOL_WAKE\): (?P<rest>.+)",
        "ple": r"strata decode PLE: the rows' gather (?P<gather_ms>[\d.]+) ms/window(?P<rest>.*)",
        "stamps": r"pcie stamps \(STRATA_PCIE_STAMPS=\d+\): (?P<w>\d+) windows read, (?P<s>\d+) layer-steps \((?P<p>\d+) with PCIe blobs, (?P<u>\d+) unstamped\)(?P<rest>.*)",
        "model": r"pcie model \(STRATA_PCIE_BALANCE\): (?P<rest>.+)",
        "min1": r"PCIE_MIN1: (?P<raised>\d+) of this request's (?P<steps>\d+) decode layer-steps",
        "x11": r"strata serve: x11 \(STRATA_X11=(?P<mode>\d), b=(?P<b>\d+), shadow\): (?P<layers>\d+) layer-steps predicted, (?P<picks>\d+) picks \((?P<nocand>\d+) layer-steps without a candidate\), (?P<copies>\d+) copies \((?P<mb>[\d.]+) MB\), layers in time (?P<intime>\d+) / late (?P<late>\d+), windows left early (?P<left>\d+); dispatch misses (?P<misses>\d+) \((?P<misses_pcie>\d+) PCIe-share\), staged hits (?P<hits>\d+) \((?P<hits_pcie>\d+) of PCIe-share misses",   # r24 X11 stage 1
        "clock": r"clock pair \(STRATA_CLOCK_PAIR\): (?P<n>\d+) windows this request \((?P<total>\d+) since the start\); host steady_clock - GPU globaltimer in \[(?P<lo>-?\d+), (?P<hi>-?\d+)\] ns \(width (?P<width>-?\d+) ns\)(?P<rest>.*)",
    },
}
# X8 (P4) and X14 (P5) pins (11-13: P4 and P5 done; work/r24/x8/README.md, work/r24/x14-i7bench/README.md + SHA256SUMS)
# x8: exit 0 PASS / 1 FAIL / 2 ERROR / 3 REFUSED; its last line "X8 RESULT: PASS|FAIL|ERROR|REFUSED (exit n)" (ERROR / REFUSED
#     = NOT DECIDED); PASS = bit equality only - the X8 grade also needs the timing ratio in its result file
# x14: the binary's sha256 is checked by the command itself before it runs; the result file lands in the gap's own folder
#     (a path relative to the x14 folder, which x14step copies into x14/)
PINS = {
    "x8": {"bin": f"{WS}/work/r24/x8/bin/x8_gputest", "sha12": "e2166854f436",   # rebuilt 11-13 (README 9aa0c1bdba7f)
           "args": ["--manifest", f"{WS}/work/r24/x8/pack/x8_manifest.tsv", "--out", "{out}/x8-result.txt"]},
    "x14": {"folder": f"{WS}/work/r24/x14-i7bench",
            "cmd": "echo 'da9e962cfd78397024223de701a1f8c7574a8491cb2744c80d3376f65fc4a193  ./x14bench' | sha256sum -c --quiet - "
                   "&& ./x14bench --dir . --mem-floor-gib 12 --out ../../../results/r24/gaps/X14ref/x14-result.txt",
            "bin_sha12": "da9e962cfd78", "out": "../../../results/r24/gaps/X14ref/x14-result.txt"},
    # (11-17 night, gap FE) the r24-fe tree's test binaries, copied to work/r24/fe/bin (SHA256SUMS there); judge "lastline"
    "fetest": {"bin": f"{WS}/work/r24/fe/bin/fetch_early_test", "sha12": "57557c1585c9", "args": [], "judge": "lastline",
               "pass_re": r"^fetch_early_test: 0 failure\(s\)$", "fail_re": r"^fetch_early_test: [1-9]\d* failure\(s\)$"},
    **{f"qsa{k}": {"bin": f"{WS}/work/r24/fe/bin/qsa_rows_bench", "sha12": "756d40404727",
                   "args": ["--rows", "--iters", "100", "--ctx", str(n), "--max-context", "262144"], "judge": "lastline",
                   "pass_re": r"^qsa_rows_bench: done$", "fail_re": r"^qsa_rows_bench: FAIL$|^  parity: .* -> FAIL$"}
       for k, n in (("16k", 16384), ("64k", 65536), ("131k", 131072), ("200k", 204800))},
    # B1's corpus (Karl 11-13: DS Harness + Jan only; tmp/r24-b1-private/FORMAT.txt); its content is never printed
    "b1corpus": {"file": f"{PRIVATE_ROOT}/corpus/b1-corpus-1113.jsonl",
                 "sha256": "28adb640cb481507ea0d41c5b8cd1dbcbfdb9ef25b1519e95297fe914abeb804", "requests": 265},
}
if MOCK:
    _m = Path(MOCK)
    if (_m / "engines.json").exists():
        ENGINES = json.loads((_m / "engines.json").read_text())
    if (_m / "p1iface.json").exists():
        _x = json.loads((_m / "p1iface.json").read_text())
        P1_IFACE = dict(P1_IFACE, **{k: v for k, v in _x.items() if k not in ("groups", "lines")})
        P1_IFACE["groups"] = dict(P1_IFACE["groups"], **_x.get("groups", {}))
        P1_IFACE["lines"] = dict(P1_IFACE["lines"], **_x.get("lines", {}))
    if (_m / "pins.json").exists():
        PINS = json.loads((_m / "pins.json").read_text())
    SERVED = os.environ.get("R24_SERVED", SERVED)
    RES = os.environ.get("R24_RES", f"{MOCK}/res")
KINDS = ("serve", "exact7", "long40", "cpu", "testbin", "x14", "sqserve", "sqscore")
CORPUS_SETS = ("full", "slice")
FORMS = ("free", "record", "replay")
CPU_TOOLS = ("fixtures", "resplit", "kl", "sqids", "sqdecide", "speedcheck", "fwcompare", "widthcmp", "tracecheck", "kernelcmp")
SETS = ("main", "fallback")
CONTRACTS = ("byte", "rounding", "placement", "policy", "distribution", "spread", "none")
TAG_RE = re.compile(r"^[A-Za-z][A-Za-z0-9]{0,11}$")
# ---------------------------------------------------------------- engine-log lines (engine-r23afetch / r24-diag source)
R_STARTED = re.compile(r"^\[strata\] \d{4}-\d\d-\d\d \d\d:\d\d:\d\d engine started: (.*)$", re.M)
R_EXACT = re.compile(r"^strata mtp: EXACT speculative sampling on \(STRATA_SPEC_EXACT\)", re.M)
R_FATAL = re.compile(r"fatal GPU error|no progress for [0-9]+ s during a request|the engine had stopped \(exit code|became non-finite")
R_FETCH_ON = re.compile(r"^strata serve: STRATA_ADAPT_FETCH=2: the PCIe share takes", re.M)
R_FETCH_OFF = re.compile(r"^strata serve: STRATA_ADAPT_FETCH is off \(([^)\n]*)\)", re.M)
R_ADM = re.compile(r"strata serve: fetch: (\d+) admissions in (\d+) windows")
R_PROBE = re.compile(r"PCIe probe")
R_SHARE = re.compile(r"PCIe share: (?:the CPU pool takes|stage \d+)")
R_SFX = re.compile(r"strata serve: suffix drafts: (\d+) windows")
R_SLOTS = re.compile(r"expert cache (\d+) slots")
R_C1 = re.compile(r"CUDA1: (\d+) additional experts")
R_POOL = re.compile(r"strata generate: (\d+) pool workers on logical processors ([\d,]+), the host thread on (\d+)")
R_DEPTH = re.compile(r"strata serve: spec depth: accepted/tested((?: \d+/\d+)+)")
R_FVERIFY = re.compile(r"^strata serve: fetch verify: (\d+) admitted slots read back, (\d+) differ", re.M)
R_FVBAD = re.compile(r"^strata serve: FETCH VERIFY ", re.M)
R_RESCHK = re.compile(r"strata serve: res check: (\d+) windows, (\d+) with mismatches")
R_RESBAD = re.compile(r"strata: res check: (?:the read-back failed|window \d+ layer)")
R_DRAFTCUM = re.compile(r"cumulative draft length ON \(STRATA_DRAFT_CUM")
R_SHAREVAL = re.compile(r"PCIe share: .*?-> pcie_frac ([\d.]+)")   # (11-16) PcieAuto's re-price lines (the settled share)
# (11-17) the acceptance-adjusted metric (the docstring; BASE-DRIFT-1117.md): the prior slope, the fit's limits, the floors
#   slope       ms per window per committed token per window (17 base starts, 5 gaps, sha 3cdc4d6fcc; residual 0.29 %)
#   wslope      mean window width per committed token per window (the same 17 starts; corr 0.988)
#   sd_tpw      the per-start sd of tokens per window, relative (3.15 %: the sampled text's luck)
#   sd_wres     the per-start sd of the mean window width at equal acceptance, relative (0.33 %)
#   sd_adj      the per-start sd of the adjusted time, relative (0.29 %: the fit's residual)
#   elast       d ln(tok/s) / d ln(tokens per window) of the time model at the 17 starts' mean (10.38 / 21.0 = 0.495)
#   the priors hold for what they came from (review 11-17): engine r24diag2, the "main" request set (6 seeded requests),
#   free-running serve steps with the share free and P1 group A - arm_problems refuses adj_tok_s anywhere else
ADJ = {"slope": 3.03, "wslope": 0.832, "sd_tpw": 0.0315, "sd_wres": 0.0033, "sd_adj": 0.0029, "elast": 0.495, "z": 2.0,
       "floor_adj": 0.003, "floor_raw": 0.016, "engines": ("r24diag2",), "set": "main",
       # (11-17 night, Karl pre-approved "the metric rule" for gap FE) engines whose priors carry over from r24diag2 only when
       # the comparison's off_unchanged exact7 step (the base arm, no new switch) PASSES against this stored run
       "off_unchanged": {"r24fe": "label:g1311101804-x28h"}}
R_WINLINE = re.compile(r"^strata serve: windows \(([^)]+)\): (.+)$", re.M)   # P1 group A (FORMATS.md section 5)
R_WINSEG = re.compile(r"(?:^|\| )T(\d+) (\d+) [\d.]+ms")


# ================================================================================================ small helpers
def sha256_file(p, n=12):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 22), b""):
            h.update(b)
    return h.hexdigest()[:n] if n else h.hexdigest()


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def gate(a, status, text):
    if getattr(a, "gates", None) and getattr(a, "gate", None):
        with open(a.gates, "a") as f:
            f.write(f"{a.gate} {status} {' '.join(str(text).split())[:400]} [r24 {time.strftime('%m-%d %H:%M')}]\n")


def gates_of(path):
    """{name: last status} of a gates.txt"""
    out = {}
    try:
        for line in Path(path).read_text(errors="replace").splitlines():
            p = line.split(" ", 2)
            if len(p) >= 2:
                out[p[0]] = p[1]
    except OSError:
        pass
    return out


def gate_text(path, name):
    try:
        for line in reversed(Path(path).read_text(errors="replace").splitlines()):
            if line.startswith(name + " "):
                return line
    except OSError:
        pass
    return ""


def load_arm(path):
    a = json.loads(Path(path).read_text())
    a["_path"] = os.path.abspath(path)
    return a


def engine_of(arm):
    e = ENGINES.get(arm.get("engine", ""))
    if not e:
        return None
    exe = e.get("exe") or f"{e['dir']}/strata"
    return dict(e, exe=exe, key=arm["engine"])


def steps_of(arm):
    return {s["tag"]: s for s in arm.get("steps", [])}


def out_dir(arm):
    return os.environ.get("R24_OUT") or f"{RES}/{arm['gap']}"


def gap_out(g):
    """the output folder of gap G: its private folder when its arm file has a private_dir (B1, X9), else results/r24/gaps/G"""
    try:
        a = json.loads(Path(GD, "arms", f"{g}.json").read_text())
    except (OSError, ValueError):
        a = {}
    if a.get("private_dir"):
        return f"{MOCK}/private/gaps/{g}" if MOCK else f"{a['private_dir']}/gaps/{g}"
    return f"{RES}/{g}"


def p1_group(name):
    return P1_IFACE["groups"].get(name, "unknown")


# ================================================================================================ arm-file checks
def arm_problems(arm):
    """[problem] of an arm file's shape (no file system state beyond what it names)"""
    bad = []
    for k in ("gap", "title", "engine", "kind", "schedule_min", "estimate_min", "max_min", "worst_over", "arms", "steps", "decide"):
        if k not in arm:
            bad.append(f"missing key {k!r}")
    if bad:
        return bad
    if not re.fullmatch(r"[A-Z][A-Za-z0-9]{1,9}", arm["gap"]):
        bad.append(f"gap {arm['gap']!r}")
    if arm["engine"] != "none" and arm["engine"] not in ENGINES:
        bad.append(f"engine {arm['engine']!r} not in ENGINES")
    if not (isinstance(arm["max_min"], int) and 1 <= arm["max_min"] <= 120):
        bad.append(f"max_min {arm['max_min']!r} (1-120)")
    elif isinstance(arm.get("steps"), list) and sum(float(s.get("min", 0) or 0) for s in arm["steps"] if isinstance(s, dict)) > arm["max_min"]:
        bad.append(f"the steps' minimums ({sum(float(s.get('min', 0) or 0) for s in arm['steps'] if isinstance(s, dict)):.1f} min) end after "
                   f"the deadline max_min {arm['max_min']}: the last steps would be skipped on schedule")
    if arm.get("lookup", "off") not in ("off", "fixed", "served"):
        bad.append(f"lookup {arm.get('lookup')!r}")
    tags, recs = [], set()
    for i, s in enumerate(arm["steps"]):
        t = s.get("tag", "")
        if not TAG_RE.match(t):
            bad.append(f"step {i}: tag {t!r}")
        if t in tags:
            bad.append(f"step {t}: tag used twice")
        tags.append(t)
        k = s.get("kind")
        if k not in KINDS:
            bad.append(f"step {t}: kind {k!r}")
            continue
        if not (isinstance(s.get("min"), (int, float)) and isinstance(s.get("limit"), (int, float)) and 0 < s["min"] <= s["limit"] <= 120):
            bad.append(f"step {t}: min {s.get('min')} / limit {s.get('limit')} (0 < min <= limit <= 120)")
        if s.get("client") == "c256" and s.get("c256") not in ("normal", "long"):
            bad.append(f"step {s.get('tag')}: client c256 needs c256 normal | long")
        if s.get("client", "confirm") not in ("confirm", "corpus", "c256"):
            bad.append(f"step {t}: client {s.get('client')!r}")
        if s.get("client") == "corpus" and (s.get("corpus") not in CORPUS_SETS or not arm.get("corpus")):
            bad.append(f"step {t}: a corpus step needs corpus full | slice and the arm file's corpus block")
        if k in ("serve", "exact7", "long40") and s.get("arm") not in arm["arms"]:
            bad.append(f"step {t}: arm {s.get('arm')!r} not in arms")
        if k == "serve":
            if s.get("form") not in FORMS:
                bad.append(f"step {t}: form {s.get('form')!r}")
            if s.get("set", arm.get("set", "main")) not in SETS:
                bad.append(f"step {t}: set {s.get('set')!r}")
            if s.get("form") in ("record", "replay") and s.get("placement") not in ("held", "adaptive"):
                bad.append(f"step {t}: placement {s.get('placement')!r} (held | adaptive)")
            if s.get("form") == "record":
                recs.add(t)
            if s.get("form") == "replay":
                of = s.get("of", "")
                if of.startswith("fw:"):
                    if of[3:] not in ("FX", "FR") and not of[3:].startswith("N"):
                        bad.append(f"step {t}: of {of!r} (fw:FX | fw:FR | fw:N<width>)")
                elif of.startswith("gap:"):
                    if not re.fullmatch(r"gap:[A-Z][A-Za-z0-9]+/[A-Za-z][A-Za-z0-9]*", of):
                        bad.append(f"step {t}: of {of!r} (gap:GAP/TAG)")
                elif of not in recs:
                    bad.append(f"step {t}: replays {of!r}, not an earlier record step")
            for g in list(s.get("groups", [])) + list(s.get("groups_opt", [])):
                if g not in P1_IFACE["groups"]:
                    bad.append(f"step {t}: P1 group {g!r} unknown")
        # (11-16, gap A3p) a held share on a free step; never with BALANCE (a given --pcie-frac unhooks it, gen:4277-4279)
        if "pin_share" in s:
            if k != "serve" or s.get("form") != "free":
                bad.append(f"step {t}: pin_share belongs to a free serve step (record / replay pin {PCIE_PIN} already)")
            elif not (isinstance(s["pin_share"], str) and PIN_SHARE_RE.fullmatch(s["pin_share"])):
                bad.append(f"step {t}: pin_share {s['pin_share']!r} (a string 0.NN)")
        if k == "serve" and "--pcie-frac" in (s.get("args_set") or {}):
            bad.append(f"step {t}: --pcie-frac on a serve step belongs to its form (record / replay) or its pin_share")
        if k in ("serve", "exact7", "long40") and s.get("arm") in arm["arms"]:
            ae = arm["arms"][s["arm"]].get("env") or {}
            pinned = "pin_share" in s or s.get("form") in ("record", "replay") or "--pcie-frac" in (s.get("args_set") or {})
            if ae.get("STRATA_PCIE_BALANCE") == "1" and pinned:
                bad.append(f"step {t}: arm {s['arm']} sets STRATA_PCIE_BALANCE=1 under a pinned share - a given --pcie-frac "
                           "unhooks BALANCE (gen:3588 pcie_given, gen:4277-4279): the step would measure BALANCE off")
        if k == "exact7" and s.get("ref") not in (None, *tags[:-1]) and not str(s.get("ref")).startswith("label:"):
            bad.append(f"step {t}: ref {s.get('ref')!r} is not an earlier step")
        if k == "cpu" and s.get("tool") not in CPU_TOOLS:
            bad.append(f"step {t}: tool {s.get('tool')!r}")
        if k in ("testbin", "x14") and s.get("pin") not in PINS:
            bad.append(f"step {t}: pin {s.get('pin')!r}")
        if k == "sqserve" and s.get("sqarm") not in (arm.get("sq") or {}).get("arms", []):
            bad.append(f"step {t}: sqarm {s.get('sqarm')!r} is not one of the sampled test's arms")
        if k == "cpu" and s.get("tool") in ("fixtures", "resplit") and (s.get("args") or [None])[0] not in recs:
            bad.append(f"step {t}: {s.get('tool')} of {(s.get('args') or [None])[0]!r}, not an earlier record step")
        for w in (s.get("when") or "always").split(","):
            if not re.fullmatch(r"always|fits|pinned:\w+|p1:\w+|ok:\w+|gate:[\w-]+(=|!=)[A-Z]+", w):
                bad.append(f"step {t}: when {w!r}")
    for n, x in arm["arms"].items():
        if not re.fullmatch(r"[A-Za-z][A-Za-z0-9]{0,7}", n):
            bad.append(f"arm {n!r}")
        for k in (x.get("env") or {}):
            if not k.startswith(("STRATA_", "CUDA_")):
                bad.append(f"arm {n}: env {k} is not a STRATA_ / CUDA_ key")
        for k in x.get("args_set") or {}:
            if k in ("--pcie-frac", "--adapt-swaps", "--expert-cache", "--suffix-draft"):
                bad.append(f"arm {n}: {k} belongs to the form, not the arm")
    for c in arm["decide"].get("compare", []):
        if c.get("contract") not in CONTRACTS:
            bad.append(f"compare {c.get('name')}: contract {c.get('contract')!r}")
        for k in ("arm_tags", "base_tags"):
            miss = [x for x in c.get(k, []) if x not in tags]
            if miss:
                bad.append(f"compare {c.get('name')}: {k} {miss} not steps")
        if c.get("also_policy") is not None and (c.get("contract") != "byte"
                                                 or (steps_of(arm).get(c["also_policy"]) or {}).get("kind") != "serve"):
            bad.append(f"compare {c.get('name')}: also_policy {c.get('also_policy')!r} needs the byte contract and a serve check start")
        if c.get("metric") not in ("ms_window", "tok_s", "adj_tok_s", "req_tok_s", "req_prompt_tok_s"):
            bad.append(f"compare {c.get('name')}: metric {c.get('metric')!r} (ms_window | tok_s | adj_tok_s | req_tok_s | req_prompt_tok_s)")
        if c.get("metric") == "adj_tok_s":   # (11-17) where its priors came from: see ADJ
            eng_ = arm.get("engine")
            if eng_ not in ADJ["engines"] and eng_ not in ADJ["off_unchanged"]:
                bad.append(f"compare {c.get('name')}: adj_tok_s's priors are engine {'/'.join(ADJ['engines'])}'s, not "
                           f"{eng_!r} (re-derive them at the desk first)")
            elif eng_ not in ADJ["engines"]:   # (11-17 night) the priors carry over only through OFF = UNCHANGED
                ou = steps_of(arm).get(c.get("off_unchanged") or "") or {}
                barms = {(steps_of(arm).get(x) or {}).get("arm") for x in c.get("base_tags", [])}
                newk = set(ENGINES.get(eng_, {}).get("new_env", [])) & (
                    set(((arm["arms"].get(ou.get("arm")) or {}).get("env") or {})) | set(ou.get("env") or {})
                    | {k for x in c.get("base_tags", []) for k in ((steps_of(arm).get(x) or {}).get("env") or {})})   # (review: step env too)
                if ou.get("kind") != "exact7" or ou.get("ref") != ADJ["off_unchanged"][eng_] or barms != {ou.get("arm")} or newk:
                    bad.append(f"compare {c.get('name')}: adj_tok_s on engine {eng_} needs off_unchanged = an exact7 step of the "
                               f"base arm ({'/'.join(sorted(map(str, barms)))}) against {ADJ['off_unchanged'][eng_]} with none of "
                               f"{sorted(ENGINES.get(eng_, {}).get('new_env', []))} set (Karl 11-17)")
            for x in c.get("arm_tags", []) + c.get("base_tags", []):
                s_ = steps_of(arm).get(x) or {}
                if s_ and (s_.get("kind") != "serve" or s_.get("form") != "free" or "pin_share" in s_
                           or "A" not in (s_.get("groups") or []) or s_.get("set", arm.get("set", "main")) != ADJ["set"]
                           or s_.get("client", "confirm") != "confirm"):
                    bad.append(f"compare {c.get('name')}: adj_tok_s needs free serve steps, share free, P1 group A, set "
                               f"{ADJ['set']}, the confirm client ({x} is not)")
        if c.get("metric", "").startswith("req_") and not c.get("request"):
            bad.append(f"compare {c.get('name')}: metric {c.get('metric')} needs request (the c256 client's request class)")
        if c.get("contract") == "spread":   # (11-16, gap GBAL)
            e7 = c.get("e7div") or {}
            for r_ in ("base", "arm", "repeat", "ref"):
                if e7.get(r_) not in tags or steps_of(arm)[e7[r_]].get("kind") != "exact7":
                    bad.append(f"compare {c.get('name')}: e7div {r_} {e7.get(r_)!r} is not an exact7 step")
            if not c.get("kl") or not c.get("kl_base") or not c.get("sq_arm") or not c.get("engaged_re"):
                bad.append(f"compare {c.get('name')}: the spread contract needs kl, kl_base, sq_arm and engaged_re")
    miss = [x for x in arm["decide"].get("readouts", {}).get("shares") or [] if x not in tags]
    if miss:
        bad.append(f"readouts shares: {miss} not steps")
    for n, v in (arm["decide"].get("readouts", {}).get("repeat") or {}).items():
        miss = [x for x in v if x not in tags]
        if miss or len(v) < 2:
            bad.append(f"readouts repeat {n}: {miss or v} (at least 2 steps, all of them steps)")
    if not arm["decide"].get("text"):
        bad.append("decide.text missing (the gap's decision wording)")
    return bad


def needs(arm, outdir=None):
    """(hard, soft): hard problems refuse the gap (nothing opens); soft ones skip a step or leave a line NOT DECIDED"""
    hard, soft = [], []
    e = engine_of(arm)
    if arm["engine"] != "none":
        if not e or e["sha12"] == "PENDING":
            hard.append(f"engine {arm['engine']}: not built / not pinned yet (ENGINES sha12 PENDING)")
        elif not os.path.isfile(e["exe"]):
            hard.append(f"engine {arm['engine']}: {e['exe']} missing")
        elif sha256_file(e["exe"]) != e["sha12"]:
            hard.append(f"engine {arm['engine']}: {e['exe']} sha256 {sha256_file(e['exe'])} is not the pinned {e['sha12']}")
        elif not MOCK:
            try:
                src = Path(e["dir"], "SOURCE").read_text()
                if e["source"] not in src:
                    hard.append(f"engine {arm['engine']}: SOURCE does not name {e['source']}")
                if Path(e["dir"], "SHA256").read_text()[:12] != e["sha12"]:
                    hard.append(f"engine {arm['engine']}: its SHA256 file is not {e['sha12']}")
            except OSError as x:
                hard.append(f"engine {arm['engine']}: {x}")
    st = arm["steps"]
    if not os.path.isfile(WORKWIN):
        hard.append(f"the working-window check {WORKWIN} is missing")
    try:
        if "PG_MAY_START" not in Path(PG4).read_text():
            hard.append(f"{PG4} has no PG_MAY_START hook (the working window would not be asked right before the lock)")
        if arm.get("private_dir") and "SRV_LOG_DIR" not in Path(SRVSH).read_text():
            hard.append(f"{SRVSH} has no SRV_LOG_DIR (a private gap's server log would sit under bringup/out)")
    except OSError as e:
        hard.append(f"port_gap4.sh / srv.sh unreadable: {e}")
    if not os.path.isfile(NVRM if not MOCK else f"{MOCK}/lib/pregap-nvrm-check.sh"):
        hard.append(f"the pre-gap NVRM check {NVRM} is missing")
    if arm.get("corpus"):
        c = PINS.get("b1corpus", {})
        if not os.path.isfile(c.get("file", "")):
            hard.append("B1's corpus file is missing")
        elif sha256_file(c["file"], None) != c.get("sha256"):
            hard.append("B1's corpus file is not the pinned sha256")
    if any(s.get("form") in ("record", "replay") for s in st):
        fw = load("fw_harness_r24", FW)
        c, t = fw.formats_state()
        if c:
            hard.append(t)
        if not MOCK and (not os.path.isfile(fw.FORMATS) or P1_IFACE["formats_sha"] != sha256_file(fw.FORMATS, None)):
            hard.append("r24_rules.py P1_IFACE is not adapted to the current FORMATS.md (formats_sha)")
    for s in st:
        for g in s.get("groups", []):
            if p1_group(g) is None:
                hard.append(f"step {s['tag']}: P1 group {g}'s switch is not known yet (waits on FORMATS.md)")
        for g in s.get("groups_opt", []):
            if p1_group(g) is None:
                soft.append(f"step {s['tag']}: optional P1 group {g} not known yet - the step runs without it (its read-out missing)")
        if s.get("form") == "record" and arm.get("lookup") == "fixed" and p1_group("LOOKUP_FIXED") is None:
            hard.append(f"step {s['tag']}: lookup 'fixed' needs P1's LOOKUP_FIXED switch (waits on FORMATS.md; or set lookup off)")
        of = s.get("of", "")
        if of.startswith("gap:"):
            g, t = of[4:].split("/")
            f = f"{gap_out(g)}/rec/{t}.wrec"
            gp = f"{gap_out(g)}/gates.txt"
            if not os.path.isfile(f):
                hard.append(f"step {s['tag']}: replays {of}: {f} does not exist yet (gap {g} first)")
            elif gates_of(gp).get(f"rec_{t}") != "PASS":
                hard.append(f"step {s['tag']}: replays {of}: gap {g}'s rec_{t} gate is not PASS")
        for w in (s.get("when") or "always").split(","):
            if w.startswith("pinned:") and PINS.get(w[7:], {}).get("sha12", PINS.get(w[7:], {}).get("bin_sha12")) == "PENDING":
                soft.append(f"step {s['tag']}: {w[7:]} is not pinned yet - the step is skipped (INFO)")
            if w.startswith("p1:") and P1_IFACE["lines"].get(w[3:]) is None and p1_group(w[3:]) in (None, "unknown"):
                soft.append(f"step {s['tag']}: P1 item {w[3:]} not known yet - the step is skipped, its line NOT DECIDED")
        if s.get("kind") == "x14" and PINS["x14"].get("cmd") == "PENDING":
            hard.append(f"step {s['tag']}: the X14 command is not pinned yet (P5's folder; PINS x14 cmd PENDING)")
        if s.get("kind") in ("sqserve", "sqscore") or s.get("tool") in ("sqids", "sqdecide"):
            sp = arm.get("sq", {}).get("spec")
            if not sp or not os.path.isfile(sp):
                hard.append(f"step {s['tag']}: the sampled test's spec {sp!r} missing")
    for n, x in arm["arms"].items():
        for ln in x.get("lines", {}).get("require_p1", []):
            if P1_IFACE["lines"].get(ln) is None:
                soft.append(f"arm {n}: its engagement line {ln!r} is not known yet (P1) - its starts cannot prove it ran: "
                            "the comparison is NOT DECIDED")
    return hard, soft


# ================================================================================================ configs
def test_form():
    c = json.loads(Path(SERVED).read_text())
    c["args"] = [x for x in c.get("args", []) if x not in STRIP_ARGS]
    for k in STRIP_KEYS:
        c.pop(k, None)
    return c


def set_arg(args, k, v):
    if k in args:
        i = len(args) - 1 - args[::-1].index(k)
        args[i + 1] = str(v)
    else:
        args += [k, str(v)]


def drop_arg(args, k):
    while k in args:
        i = args.index(k)
        del args[i:i + 2]


def fill(v, o, tag):
    return str(v).replace("{trace}", f"{o}/trace/{tag}.bin").replace("{tag}", tag).replace("{out}", o)


def record_path(o, tag):
    return f"{o}/rec/{tag}.wrec"


def replay_source(arm, s, o):
    of = s["of"]
    if of.startswith("fw:"):
        return f"{o}/fw/{of[3:]}.wrec"
    if of.startswith("gap:"):
        g, t = of[4:].split("/")
        return f"{gap_out(g)}/rec/{t}.wrec"
    return record_path(o, of)


def step_config(arm, s, o, logd):
    """the config of a serve / exact7 / long40 step"""
    e = engine_of(arm)
    c = test_form()
    c["exe"] = e["exe"]
    c["log"] = f"{logd}/engine-{arm['gap']}-{s['tag']}.log"
    env = dict(c.get("env", {}))
    args = list(c.get("args", []))
    form = s.get("form", "free") if s["kind"] == "serve" else "plain"
    if s["kind"] == "serve":
        env.update(HARNESS_ENV)
    if form == "free" and "pin_share" in s:   # (11-16, gap A3p) the share held, everything else as served
        set_arg(args, "--pcie-frac", s["pin_share"])
    if form in ("record", "replay"):
        set_arg(args, "--pcie-frac", PCIE_PIN)
        lk = s.get("lookup", arm.get("lookup", "off"))
        if lk == "off":   # (the verifier keeps max_t 8: the review's flags until FORMATS.md names them)
            set_arg(args, "--spec", "8")
            set_arg(args, "--mtp-max-t", "7")
            set_arg(args, "--suffix-draft", "0")
        elif lk == "fixed":
            g = p1_group("LOOKUP_FIXED") or {}
            env.update({k: fill(v, o, s["tag"]) for k, v in g.get("env", {}).items()})
            args += [fill(x, o, s["tag"]) for x in g.get("args", [])]
        if s["placement"] == "held":
            set_arg(args, "--adapt-swaps", "0")
            set_arg(args, "--expert-cache", PIN_SLOTS)
        env[P1_IFACE["record_env"]] = record_path(o, s["tag"])
        if s.get("logits"):
            env[P1_IFACE["logits_env"]] = str(int(s["logits"]))
        if form == "replay":
            env[P1_IFACE["replay_env"]] = replay_source(arm, s, o)
            if s.get("replay_draft"):
                env[P1_IFACE["replay_draft_env"]] = "1"
    for g in list(s.get("groups", [])) + [x for x in s.get("groups_opt", []) if p1_group(x)]:
        gv = p1_group(g)
        if not gv:
            raise ValueError(f"step {s['tag']}: P1 group {g} unknown")
        env.update({k: fill(v, o, s["tag"]) for k, v in gv.get("env", {}).items()})
        args += [fill(x, o, s["tag"]) for x in gv.get("args", []) if fill(x, o, s["tag"]) not in args]
    x = arm["arms"][s["arm"]]
    for k, v in (x.get("env") or {}).items():
        if v is None:
            env.pop(k, None)
        else:
            env[k] = fill(v, o, s["tag"])
    for k, v in (s.get("env") or {}).items():
        if v is None:
            env.pop(k, None)
        else:
            env[k] = fill(v, o, s["tag"])
    for k in x.get("args_drop") or []:
        drop_arg(args, k)
    for k, v in (x.get("args_set") or {}).items():
        set_arg(args, k, fill(v, o, s["tag"]))
    for k, v in (s.get("args_set") or {}).items():   # (11-14: a step's own pin, e.g. exact7 at its stored reference's context)
        set_arg(args, k, fill(v, o, s["tag"]))
    c["env"] = env
    c["args"] = args
    c["_comment"] = (f"r24 gap {arm['gap']} step {s['tag']} (work/r24/gaps/r24_rules.py configs): configs/P028x.json's test form "
                     f"on engine {arm['engine']}, form {form}{' / ' + s.get('placement', '') if form != 'free' else ''}"
                     f"{' / share pinned ' + s['pin_share'] if form == 'free' and 'pin_share' in s else ''}, arm "
                     f"{s['arm']} ({x.get('desc', '')}). Measurement only, never served.")
    return c


def cfg_steps(arm):
    return [s for s in arm["steps"] if s["kind"] in ("serve", "exact7", "long40")]


def config_problems(arm, cf, o, logd):
    bad = []
    try:
        man = json.loads(Path(cf, "manifest.json").read_text())
    except (OSError, ValueError):
        return ["manifest.json missing"]
    if man.get("served_sha") != sha256_file(SERVED, None):
        bad.append("configs/P028x.json changed since the configs were written")
    if man.get("arm_sha") != sha256_file(arm["_path"], None):
        bad.append("the arm file changed since the configs were written")
    for s in cfg_steps(arm):
        p = Path(cf, f"{s['tag']}.json")
        try:
            have = json.loads(p.read_text())
        except (OSError, ValueError):
            bad.append(f"{s['tag']}.json missing")
            continue
        want = step_config(arm, s, o, logd)
        d = sorted(k for k in set(have) | set(want) if have.get(k) != want.get(k))
        if d:
            bad.append(f"{s['tag']}.json differs from its recipe in {d}")
        e = have.get("env", {})
        if e.get("STRATA_ROUTE_TAIL_SKIP") != "0":
            bad.append(f"{s['tag']}: STRATA_ROUTE_TAIL_SKIP={e.get('STRATA_ROUTE_TAIL_SKIP', 'unset')} (one-GPU rule: 0)")
        if have.get("sampling") != STANDARD:
            bad.append(f"{s['tag']}: sampling {have.get('sampling')} is not the standard")
        if have.get("host") != "127.0.0.1":
            bad.append(f"{s['tag']}: host {have.get('host')}")
        if s["kind"] == "serve" and s.get("form") == "free" and any(k in e for k in (P1_IFACE["record_env"], P1_IFACE["replay_env"])):
            bad.append(f"{s['tag']}: a free-running config with a record / replay switch")
        if "--vision" in have.get("args", []):
            bad.append(f"{s['tag']}: --vision")
    return bad


def cmd_configs(a):
    arm = load_arm(a.arm)
    o, cf, logd = a.out, a.cf, a.log_dir
    if not a.check:
        Path(cf).mkdir(parents=True, exist_ok=True)
        try:
            for s in cfg_steps(arm):
                Path(cf, f"{s['tag']}.json").write_text(json.dumps(step_config(arm, s, o, logd), indent=1) + "\n")
        except (ValueError, KeyError) as e:
            print(f"CONFIGS FAILED: {e}")
            gate(a, "FAIL", str(e))
            return 1
        Path(cf, "manifest.json").write_text(json.dumps({"served_sha": sha256_file(SERVED, None), "arm_sha": sha256_file(arm["_path"], None),
                                                         "engine": engine_of(arm), "at": time.strftime("%F %T")}, indent=1) + "\n")
    bad = config_problems(arm, cf, o, logd)
    n = len(cfg_steps(arm))
    line = (f"CONFIGS OK: {n} step config(s) = configs/P028x.json's test form ({sha256_file(SERVED)}) + the forms and arms of "
            f"{Path(arm['_path']).name}, engine {arm['engine']}" if not bad else "CONFIGS FAILED: " + "; ".join(bad[:5]))
    print(line)
    gate(a, "PASS" if not bad else "FAIL", line)
    return 0 if not bad else 1


# ================================================================================================ plan / when / readykeys
def plan_rows(arm, o, cf):
    rows = []
    for s in arm["steps"]:
        k = s["kind"]
        cfg = f"{cf}/{s['tag']}.json" if k in ("serve", "exact7", "long40") else "-"
        c8 = c9 = c10 = "-"
        if k == "serve":
            c8 = "1" if s.get("nvsmi") or arm.get("nvsmi") else "0"
            c9 = record_path(o, s["tag"]) if s.get("form") in ("record", "replay") else "-"
            c10 = replay_source(arm, s, o) if s.get("form") == "replay" else "-"
        elif k == "exact7":
            c8 = s.get("ref") or "-"     # a step tag of this gap, or label:<a stored exact7 label>
        elif k == "long40":
            c8 = f"{o}/pfy40/{s['tag']}"
        elif k == "cpu":
            c8 = s["tool"]
            c9 = ",".join(s.get("args", [])) or "-"
        elif k in ("testbin", "x14"):
            c8 = s["pin"]
        elif k == "sqserve":
            cfg = f"{o}/sq/cfg/{s['sqarm']}.json"
            c8 = s["sqarm"]
        c11 = "-"
        if k == "serve" and s.get("form") == "replay":
            of = s["of"]
            c11 = s.get("same_as") or (of[4:] if of.startswith("gap:") else of if not of.startswith("fw:") else "-")
        elif k == "serve" and s.get("same_as"):
            c11 = "info:" + s["same_as"]
        c12 = f"corpus:{s['corpus']}" if s.get("client") == "corpus" else f"c256:{s['c256']}" if s.get("client") == "c256" else "confirm"
        rows.append([s["tag"], k, cfg, s.get("set", arm.get("set", "main")), str(s["min"]), str(s["limit"]),
                     s.get("when") or "always", c8, c9, c10, c11, c12])
    return rows


def cmd_plan(a):
    arm = load_arm(a.arm)
    bad = arm_problems(arm)
    if bad:
        print("PLAN FAILED: " + "; ".join(bad[:5]))
        gate(a, "FAIL", "; ".join(bad))
        return 1
    rows = plan_rows(arm, a.out, a.cf)
    Path(a.tsv).write_text("".join("\t".join(r) + "\n" for r in rows))
    mins = sum(float(s["min"]) for s in arm["steps"])
    line = (f"PLAN OK: gap {arm['gap']} ({arm['title']}), {len(rows)} steps ({', '.join(r[0] for r in rows)}), minimums "
            f"{mins:.0f} min, estimate {arm['estimate_min']} min (schedule {arm['schedule_min']}), deadline {arm['max_min']} min")
    print(line)
    gate(a, "PASS", line)
    return 0


def when_ok(arm, s, gates):
    """(run, why)"""
    if s.get("kind") == "serve" and s.get("form") == "replay":   # (review 11-13) a replay runs only when its record start passed
        of = s["of"]
        src = s.get("same_as") if of.startswith("fw:") else (None if of.startswith("gap:") else of)
        if src and "/" not in src:
            if gates.get(f"rec_{src}") != "PASS":
                return False, f"its record {src} did not validate (rec_{src} {gates.get(f'rec_{src}', 'not written')})"
            ok, why = start_ok(gates, src)
            if not ok:
                return False, f"its record start {src} did not pass ({why})"
    for w in (s.get("when") or "always").split(","):
        if w in ("always", "fits"):
            continue
        if w.startswith("pinned:"):
            p = PINS.get(w[7:], {})
            if p.get("sha12", p.get("bin_sha12")) in (None, "PENDING"):
                return False, f"{w[7:]} is not pinned (PINS {w[7:]} PENDING)"
            f = p.get("bin")
            if f and (not os.path.isfile(f) or sha256_file(f) != p["sha12"]):
                return False, f"{f} missing or not the pinned sha256 {p['sha12']}"
        elif w.startswith("p1:"):
            n = w[3:]
            if P1_IFACE["lines"].get(n) is None and p1_group(n) in (None, "unknown"):
                return False, f"P1 item {n} not known yet"
        elif w.startswith("ok:"):
            ok, why = start_ok(gates, w[3:])
            if not ok:
                return False, f"the start {w[3:]} did not pass ({why})"
        elif w.startswith("gate:"):
            m = re.fullmatch(r"gate:([\w-]+)(=|!=)([A-Z]+)", w)
            have = gates.get(m.group(1), "")
            if (m.group(2) == "=") != (have == m.group(3)):
                return False, f"gate {m.group(1)} is {have or 'not written'} ({w})"
    return True, "run"


def cmd_when(a):
    arm = load_arm(a.arm)
    s = steps_of(arm)[a.tag]
    ok, why = when_ok(arm, s, gates_of(a.gates) if a.gates else {})
    print(why)
    return 0 if ok else 1


def readykeys(arm):
    """[(key, path)] the .ready must name (sha256 first 12) for this gap"""
    k = [("sha256", f"{GD}/gap-r24.sh"), ("rules", f"{GD}/r24_rules.py"), ("fw", FW), ("arm", arm["_path"]),
         ("starter", f"{GD}/r24-start.sh"), ("afr", f"{WS}/work/r23/afetch-gap/afetch_rules.py"), ("nvrm", NVRM), ("ww", WORKWIN), ("pg4", PG4), ("srv", SRVSH)]
    if arm.get("corpus"):
        k.append(("cc", CORPUS_CLIENT))
    if any(s.get("client") == "c256" for s in arm["steps"]):
        k.append(("c256", C256_CLIENT))
    if any(s["kind"] in ("serve", "sqserve") for s in arm["steps"]):
        k += [("client", f"{WS}/work/r23/confirm-0213/confirm_client.py"), ("crules", CONFIRM),
              ("c2", f"{WS}/work/r23/switch-gap/c2_client.py")]
    if any(s["kind"] in ("exact7", "long40", "sqserve") or s.get("tool") == "kl" for s in arm["steps"]):
        k += [("fr", f"{WS}/work/r23/basalt_fix_rules.py"), ("br", f"{WS}/work/r23/basalt_rules.py")]
    if arm.get("sq"):
        q = f"{WS}/work/r23/sampled-qwen"
        k += [("sq", f"{q}/sq.py"), ("sqc", f"{q}/sq_client.py"), ("sqs", f"{q}/sq_stat.py"), ("spec", arm["sq"]["spec"])]
    return k


def cmd_readykeys(a):
    for k, p in readykeys(load_arm(a.arm)):
        print(f"{k} {p}")
    return 0


# ================================================================================================ the engine checks
def proc_env(pid):
    d = Path("/proc") / str(pid)
    env = dict(x.split("=", 1) for x in (d / "environ").read_bytes().decode("utf-8", "replace").split("\0") if "=" in x)
    argv = [x for x in (d / "cmdline").read_bytes().decode("utf-8", "replace").split("\0") if x != ""]
    ppid = int((d / "stat").read_text().rsplit(")", 1)[1].split()[1])
    return env, argv, ppid


def envchk_problems(procs, cfg_path, cfg, sha_pin):
    """procs: [(pid, env, argv, sha12, parent_argv, parent_env)] -> [problem]"""
    bad = []
    if len(procs) != 1:
        bad.append(f"{len(procs)} running engine(s) of {cfg['exe']} (want exactly 1: this start's)")
    want = cfg.get("env", {})
    for pid, env, argv, sha12, pargv, penv in procs:
        if sha12 != sha_pin:
            bad.append(f"pid {pid}: binary sha256 {sha12} is not the pinned {sha_pin}")
        bad += [f"{k}={env.get(k, 'unset')} (want {v})" for k, v in want.items() if env.get(k) != v]
        bad += [f"{k}={env[k]} set behind the config" for k in sorted(env) if k.startswith("STRATA_") and k not in want
                and k not in ALLOWED_EXTRA]
        n = len([x for x in env.get("CUDA_VISIBLE_DEVICES", "").split(",") if x])
        if n != 2:
            bad.append(f"{n} GPU(s) in CUDA_VISIBLE_DEVICES (want 2)")
        if argv != [cfg["exe"], "--serve"] + list(cfg.get("args", [])):
            bad.append(f"pid {pid}: its argv is not [exe, --serve, *the config's args]")
        if cfg.get("server") not in pargv:
            bad.append(f"pid {pid}: its parent is not {cfg.get('server')}")
        if "--config" not in pargv or pargv[pargv.index("--config") + 1:pargv.index("--config") + 2] != [str(cfg_path)]:
            bad.append(f"pid {pid}: its parent's --config is not {cfg_path}")
        bad += [f"server {k}={penv.get(k, 'unset')} (want {v})" for k, v in want.items() if k.startswith("STRATA_") and penv.get(k) != v]
    return bad


def cmd_envchk(a):
    cfg_path = os.path.abspath(a.config)
    cfg = json.loads(Path(cfg_path).read_text())
    exe = os.path.realpath(cfg["exe"])
    procs = []
    for d in Path("/proc").iterdir():
        if not d.name.isdigit():
            continue
        try:
            if os.readlink(d / "exe") != exe:
                continue
            env, argv, ppid = proc_env(d.name)
            _, pargv, _ = proc_env(ppid)
            penv = proc_env(ppid)[0]
            procs.append((d.name, env, argv, sha256_file(d / "exe"), pargv, penv))
        except (OSError, ValueError, IndexError):
            continue
    bad = envchk_problems(procs, cfg_path, cfg, a.sha)
    for pid, env, argv, sha12, pargv, penv in procs:
        print(f"engine pid {pid}: binary {sha12}, {len([k for k in env if k.startswith('STRATA_')])} STRATA_* keys, {len(argv) - 1} args")
    line = (f"ENGINE OK ({Path(cfg_path).stem}): 1 engine, binary {a.sha}, the config's env exactly (no other STRATA_*), 2 GPUs, "
            "argv = [exe, --serve, *args], the parent server.py names the config" if not bad else
            f"ENGINE CHECK FAILED ({Path(cfg_path).stem}) - the start is not the step: " + "; ".join(bad))
    print(line)
    gate(a, "PASS" if not bad else "FAIL", line)
    return 0 if not bad else 1


# ================================================================================================ the start lines
def slots_of(text):
    m, h = R_SLOTS.findall(text), R_C1.findall(text)
    return (int(m[-1]) if m else 0, int(h[-1]) if h else 0)


def line_problems(text, extra, arm, s, cfg, server=""):
    """[problem], facts of one serve start's engine-log slice (TEXT) + its engine.out (EXTRA) + its server logs (SERVER)"""
    bad, facts = [], {}
    ns = len(R_FATAL.findall(server or ""))
    if ns:
        bad.append(f"{ns} fatal line(s) in the server log")
    st = R_STARTED.findall(text)
    if len(st) != 1:
        bad.append(f"{len(st)} 'engine started' line(s) (want 1)")
    elif st[0].split() != [cfg["exe"], "--serve"] + list(cfg.get("args", [])):
        bad.append("the engine's command line is not the config's")
    both = text if (not extra or extra in text) else text + "\n" + extra   # (the client's engine.out is a prefix of the slice)
    if not R_EXACT.search(text):
        bad.append("no EXACT-sampling start line")
    nf = len(R_FATAL.findall(both))
    if nf:
        bad.append(f"{nf} fatal line(s)")
    form, pl = s.get("form", "free"), s.get("placement")
    on, off = R_FETCH_ON.findall(text), R_FETCH_OFF.findall(text)
    env = cfg.get("env", {})
    if form in ("record", "replay") or "pin_share" in s:   # (11-16: a free step's pin_share too)
        if R_PROBE.search(both):
            bad.append("a 'PCIe probe' line (the share was not pinned)")
        if R_SHARE.search(both):
            bad.append("a 'PCIe share:' line (the share moved)")
    if env.get("STRATA_ADAPT_FETCH") == "2":
        if pl == "held":
            if on or off != ["the adaptive tier is off"]:
                bad.append(f"fetch start lines {len(on)} '=2', off {off} (held placement: only 'is off (the adaptive tier is off)')")
            if R_ADM.search(both):
                bad.append("a 'fetch: N admissions' line (held placement admitted)")
        elif not on or off:
            bad.append(f"fetch start lines {len(on)} '=2', off {off} (want the '=2' line and no 'is off')")
    if form == "record" and "--suffix-draft" in cfg["args"] and cfg["args"][cfg["args"].index("--suffix-draft") + 1] == "0":
        n = [int(x) for x in R_SFX.findall(both) if int(x) > 0]
        if n:
            bad.append(f"{len(n)} 'suffix drafts' line(s) with lookup windows (--suffix-draft 0 did not hold)")
    if form == "replay":
        nr = len(re.findall(P1_IFACE["lines"]["replay_on"], both)) if P1_IFACE["lines"].get("replay_on") else 0
        if not nr:
            bad.append("no 'replayed recorded request' line (the replay did not run)")
        rb = re.findall(P1_IFACE.get("replay_bad") or r"(?!x)x", both + "\n" + (server or ""))   # (stderr: engine log or server log)
        if rb:
            bad.append(f"{len(rb)} replay refusal / stop line(s) ({rb[0]})")
        facts["replayed"] = nr
    x = arm["arms"][s["arm"]]
    for r in x.get("lines", {}).get("require", []):
        if not re.search(r, text, re.M):
            bad.append(f"the arm's line /{r}/ missing")
    for r in x.get("lines", {}).get("forbid", []):
        if re.search(r, both, re.M):
            bad.append(f"the arm's forbidden line /{r}/ present")
    for ln in x.get("lines", {}).get("require_p1", []):
        r = P1_IFACE["lines"].get(ln)
        if r is None:
            bad.append(f"P1 line {ln!r} unknown: the start cannot prove the arm ran")
        elif not re.search(r, both, re.M):
            bad.append(f"P1 line {ln} /{r}/ missing")
    for r in x.get("lines", {}).get("forbid_re_default", []):
        if re.search(r, both, re.M):
            bad.append(f"/{r}/ present")
    facts["slots"] = slots_of(text)
    facts["pool"] = R_POOL.findall(text)[-1:] or None
    facts["fetch_on"], facts["fetch_off"] = len(on), off
    facts["admissions"] = sum(int(m) for m, _ in R_ADM.findall(both))
    facts["fverify"] = [list(map(int, m)) for m in R_FVERIFY.findall(both)]
    facts["fverify_bad"] = len(R_FVBAD.findall(both))
    facts["reschk"] = [list(map(int, m)) for m in R_RESCHK.findall(both)]
    facts["reschk_bad"] = len(R_RESBAD.findall(both))
    facts["draftcum_on"] = bool(R_DRAFTCUM.search(text))
    facts["depth"] = [m.split() for m in R_DEPTH.findall(both)]
    facts["p1"] = {n: [m.groupdict() for m in re.finditer(r, both, re.M)] for n, r in P1_IFACE["parse"].items()}
    return bad, facts


def cmd_lines(a):
    arm = load_arm(a.arm)
    s = steps_of(arm)[a.tag]
    cfg = json.loads(Path(a.config).read_text())
    t = Path(a.englog).read_text(errors="replace") if Path(a.englog).exists() else ""
    x = Path(a.engine_out).read_text(errors="replace") if a.engine_out and Path(a.engine_out).exists() else ""
    sv = ""
    for f in a.server_log or []:
        if f and Path(f).exists():
            sv += Path(f).read_text(errors="replace") + "\n"
    bad, facts = line_problems(t, x, arm, s, cfg, sv) if t else (["no engine-log slice"], {})
    if a.facts:
        Path(a.facts).parent.mkdir(parents=True, exist_ok=True)
        Path(a.facts).write_text(json.dumps(facts, indent=1) + "\n")
    line = (f"{a.tag}: the start lines as configured (slots {facts.get('slots')})" if not bad else f"{a.tag}: " + "; ".join(bad))
    print(f"{line} -> {'PASS' if not bad else 'FAIL'}")
    gate(a, "PASS" if not bad else "FAIL", line)
    return 0


# ================================================================================================ start data
def crules():
    return load("confirm0213_rules_r24", CONFIRM)


def recs_of(o, tag):
    out = {}
    try:
        for line in Path(o, "req", tag, "rec.jsonl").read_text().splitlines():
            if line.strip():
                r = json.loads(line)
                out[r["name"]] = r
    except (OSError, ValueError):
        pass
    return out


def start_stats(o, tag):
    """per start: requests, windows, generated tokens / ms, the decode-timing ms/window (window-weighted) if every run
    has it, the stats line's generated ms per window, decode tok/s; None when the engine.out is missing"""
    p = Path(o, "req", tag, "engine.out")
    if not p.exists():
        return None
    runs = crules().parse_runs(p.read_text(errors="replace"))
    if not runs:
        return None
    win = sum(r["win"] for r in runs)
    gen = sum(r["gen"] for r in runs)
    gms = sum(r["gen_ms"] for r in runs)
    tim = [r["timing"] for r in runs if r.get("timing")]
    st = {"runs": len(runs), "windows": win, "gen": gen, "gen_ms": gms, "acc": sum(r["acc"] for r in runs),
          "drafts": sum(r["dr"] for r in runs), "ms_gen_window": gms / win if win else None,
          "tok_s": 1000.0 * gen / gms if gms else None}
    if tim and len(tim) == len(runs):
        tw = sum(t["windows"] for t in tim)
        st["ms_window"] = sum(t["ms/window"] * t["windows"] for t in tim) / tw if tw else None
        st["phases"] = {k: sum(t[k] * t["windows"] for t in tim) / tw for k in tim[0] if k not in ("windows",)} if tw else {}
    else:
        st["ms_window"] = None
    return st


def samework(o, a_tag, b_tag, ref_out=None, subset=False):
    """(same, text): two starts' client records hold the same requests with the same prompt / generated ids (A_TAG in
    REF_OUT when given: a record made in another gap)"""
    ra, rb = recs_of(ref_out or o, a_tag), recs_of(o, b_tag)
    if not ra or not rb:
        return False, f"no client records ({a_tag}: {len(ra)}, {b_tag}: {len(rb)})"
    if subset:
        ra = {n: v for n, v in ra.items() if n in rb}
    if sorted(ra) != sorted(rb):
        return False, f"different requests ({sorted(ra)} vs {sorted(rb)})"
    for n in ra:
        x, y = ra[n], rb[n]
        if x.get("ids") is None or y.get("ids") is None:
            return False, f"{n}: no ids"
        if x.get("prompt_tokens") != y.get("prompt_tokens") or x["ids"] != y["ids"]:
            k = next((i for i, (p, q) in enumerate(zip(x["ids"], y["ids"])) if p != q), min(len(x["ids"]), len(y["ids"])))
            return False, f"{n}: differs at generated position {k}"
    return True, f"SAME WORK: {len(ra)} requests, {sum(len(r['ids']) for r in ra.values())} generated ids identical"


def cmd_samework(a):
    ok, t = samework(a.out, a.ref, a.tag, a.ref_out, a.subset)
    print(t)
    gate(a, "PASS" if ok else "FAIL", t)
    return 0 if ok else 1


# ================================================================================================ speed / decide
def start_ok(g, tag, kind="serve"):
    """(ok, why): a start counts when none of its gates FAILed and its own gates were written"""
    keys = ("env", "line", "rc", "timeout", "foreign", "swap", "mem", "void", "fatal", "skip", "same", "fid", "rec", "steam")
    bad = [f"{k}_{tag}" for k in keys if g.get(f"{k}_{tag}") == "FAIL"]
    if bad:
        return False, ", ".join(bad) + " FAIL"
    if kind == "serve" and g.get(f"env_{tag}") != "PASS":
        return False, f"env_{tag} {g.get(f'env_{tag}', 'not written')}"
    if g.get(f"skip_{tag}") == "INFO":
        return False, f"skipped"
    return True, "ok"


def compare_speed(o, g, c, min_starts):
    """-> dict(verdict, change, noise, n) for one comparison spec"""
    metric = c["metric"]
    if metric == "adj_tok_s":
        return compare_adjusted(o, g, c, min_starts)
    vals = {}
    left = []
    for side in ("base_tags", "arm_tags"):
        v = []
        for t in c[side]:
            ok, why = start_ok(g, t)
            st = start_stats(o, t) if ok else None
            x = None
            if ok and metric.startswith("req_"):   # (gap C256: one request class of the c256 client's stats.json)
                try:
                    q = json.loads(Path(o, "req", t, "stats.json").read_text())[c["request"]]
                    x = q.get("tok_s" if metric == "req_tok_s" else "prompt_tok_s")
                except (OSError, ValueError, KeyError):
                    x = None
                st = None
            if st:
                if metric == "tok_s":
                    x = st["tok_s"]
                else:
                    x = st["ms_window"] if c.get("ms_source", "timing") == "timing" else st["ms_gen_window"]
            if x is None:
                left.append(f"{t} ({why if not ok else 'no ' + metric})")
            else:
                v.append(x)
        vals[side] = v
    b, x = vals["base_tags"], vals["arm_tags"]
    if len(b) < min_starts or len(x) < min_starts:
        return {"verdict": "NOT DECIDED", "why": f"{len(b)} base / {len(x)} arm start(s) complete (want {min_starts} a side); "
                f"left out: {', '.join(left) or 'none'}", "n": (len(b), len(x))}
    mb, mx = sum(b) / len(b), sum(x) / len(x)
    ch = mx / mb - 1.0
    noise = max((max(b) - min(b)) / 2, (max(x) - min(x)) / 2) / mb
    better = ch < -noise if metric == "ms_window" else ch > noise
    worse = ch > noise if metric == "ms_window" else ch < -noise
    v = "BETTER" if better else "WORSE" if worse else "WITHIN NOISE"
    unit = "ms/window" if metric == "ms_window" else "prompt tok/s" if metric == "req_prompt_tok_s" else "tok/s"
    return {"verdict": v, "change": ch, "noise": noise, "n": (len(b), len(x)), "base_mean": mb, "arm_mean": mx,
            "why": f"{unit} {mb:.3f} -> {mx:.3f} ({100 * ch:+.2f} %, noise {100 * noise:.2f} %, {len(b)} v {len(x)} starts)"
            + (f"; left out: {', '.join(left)}" if left else "")}


# ------------------------------------------------------------------ 11-17: the acceptance-adjusted metric (Karl 11-17)
def width_mix(o, tag):
    """{T: windows} summed over a start's 'strata serve: windows (src):' lines (every source, every request); None without one"""
    try:
        txt = Path(o, "req", tag, "engine.out").read_text(errors="replace")
    except OSError:
        return None
    h = {}
    for _src, rest in R_WINLINE.findall(txt):
        for T, n in R_WINSEG.findall(rest):
            h[int(T)] = h.get(int(T), 0) + int(n)
    return h or None


def beyond(b, x, floor):
    """(differs, change, noise): mean(X) / mean(B) - 1 against the larger half-range relative to mean(B), at least FLOOR"""
    mb, mx = sum(b) / len(b), sum(x) / len(x)
    noise = max((max(b) - min(b)) / 2 / mb, (max(x) - min(x)) / 2 / mb, floor)
    ch = mx / mb - 1.0
    return abs(ch) > noise, ch, noise


def guard(b, x, sd_prior):
    """(differs, change, threshold): mean(X) / mean(B) - 1 against Z standard errors of the difference; the per-start sd =
    the larger of this comparison's pooled within-side sd and SD_PRIOR (both relative to mean(B))"""
    mb, mx = sum(b) / len(b), sum(x) / len(x)
    df = len(b) + len(x) - 2
    ss = sum((v - mb) ** 2 for v in b) + sum((v - mx) ** 2 for v in x)
    sd = max((ss / df) ** 0.5 / mb if df > 0 else 0.0, sd_prior)
    thr = ADJ["z"] * sd * (1.0 / len(b) + 1.0 / len(x)) ** 0.5
    ch = mx / mb - 1.0
    return abs(ch) > thr, ch, thr


def own_slope(B, X):
    """the comparison's own pooled within-side fit of ms per window on tokens per window (a read-out; None if degenerate)"""
    sxy = sxx = 0.0
    for side in (B, X):
        mt, mm = sum(r["tpw"] for r in side) / len(side), sum(r["msw"] for r in side) / len(side)
        sxy += sum((r["tpw"] - mt) * (r["msw"] - mm) for r in side)
        sxx += sum((r["tpw"] - mt) ** 2 for r in side)
    return sxy / sxx if sxx > 1e-9 else None


def compare_adjusted(o, g, c, min_starts):
    """(11-17) metric adj_tok_s: decode speed at equal acceptance, with Karl's two guards (acceptance, the window-width
    mix: either beyond noise or not checkable -> judged on raw tok/s); raw tok/s always reported beside it"""
    ou = c.get("off_unchanged")
    if ou and g.get(f"e7_{ou}") != "PASS":   # (11-17 night, Karl) the priors carry over only through OFF = UNCHANGED
        return {"verdict": "NOT DECIDED", "why": f"the adjusted metric's priors carry over to this engine only when OFF = UNCHANGED "
                f"holds, and exact7 {ou} is {g.get(f'e7_{ou}') or 'not run'} (Karl 11-17)", "n": (0, 0)}
    rows, left = {"base_tags": [], "arm_tags": []}, []
    for side in rows:
        for t in c[side]:
            ok, why = start_ok(g, t)
            st = start_stats(o, t) if ok else None
            if not st or not st.get("windows") or not st.get("gen_ms") or not st.get("gen"):
                left.append(f"{t} ({why if not ok else 'no engine stats'})")
                continue
            h = width_mix(o, t)
            nw = sum(h.values()) if h else 0
            full = bool(h) and nw == st["windows"]
            rows[side].append({"tag": t, "tok_s": st["tok_s"], "tpw": st["gen"] / st["windows"], "msw": st["gen_ms"] / st["windows"],
                               "width": sum(k * v for k, v in h.items()) / nw if full else None,
                               "mix_why": None if full else "no 'windows (src)' line (P1 group A)" if not h
                               else f"its width lines cover {nw} of {st['windows']} windows"})
    B, X = rows["base_tags"], rows["arm_tags"]
    lo = f"; left out: {', '.join(left)}" if left else ""
    if len(B) < min_starts or len(X) < min_starts:
        return {"verdict": "NOT DECIDED", "why": f"{len(B)} base / {len(X)} arm start(s) complete (want {min_starts} a side); "
                f"left out: {', '.join(left) or 'none'}", "n": (len(B), len(X))}
    mean = lambda v: sum(v) / len(v)
    # raw tok/s (always reported; it decides when a guard trips)
    rb, rx = [r["tok_s"] for r in B], [r["tok_s"] for r in X]
    r_d, r_ch, r_noise = beyond(rb, rx, ADJ["floor_raw"])
    r_v = ("BETTER" if r_ch > 0 else "WORSE") if r_d else "WITHIN NOISE"
    t0 = mean([r["tpw"] for r in B])
    # guard 1: acceptance (tokens kept per window), against the sampled text's per-start luck
    a_d, a_ch, a_thr = guard([r["tpw"] for r in B], [r["tpw"] for r in X], ADJ["sd_tpw"])
    g1 = (f"tokens/window {t0:.3f} v {mean([r['tpw'] for r in X]):.3f} ({100 * a_ch:+.2f} %, limit {100 * a_thr:.2f} %) "
          f"{'DIFFERS' if a_d else 'ok'}")
    # guard 2: the window-width mix - the mean width over every window, at equal acceptance
    nomix = [f"{r['tag']} ({r['mix_why']})" for r in B + X if r["width"] is None]
    if nomix:
        w_d, g2 = True, f"the window-width mix NOT CHECKABLE: {', '.join(nomix)}"
    else:
        wa = lambda r: r["width"] - ADJ["wslope"] * (r["tpw"] - t0)
        w_d, w_ch, w_thr = guard([wa(r) for r in B], [wa(r) for r in X], ADJ["sd_wres"])
        g2 = (f"mean window width {mean([r['width'] for r in B]):.3f} v {mean([r['width'] for r in X]):.3f}, at equal acceptance "
              f"{100 * w_ch:+.2f} % (limit {100 * w_thr:.2f} %) {'DIFFERS' if w_d else 'ok'}")
    # the adjusted times (ms per window at the base's mean tokens per window, the 11-17 slope)
    slope = ADJ["slope"]
    ab = [r["msw"] - slope * (r["tpw"] - t0) for r in B]
    ax = [r["msw"] - slope * (r["tpw"] - t0) for r in X]
    # noise: the speed rule's half-range, at least 2 se of the difference (the 0.29 % residual, or this comparison's own
    # pooled sd if larger - the guards' rule, review 11-17) and at least the 0.3 % floor
    _d, j_ch_ms, j_half = beyond(ab, ax, ADJ["floor_adj"])
    _g, _c, j_se = guard(ab, ax, ADJ["sd_adj"])
    j_noise = max(j_half, j_se)
    j_d = abs(j_ch_ms) > j_noise
    j_v = ("BETTER" if j_ch_ms < 0 else "WORSE") if j_d else "WITHIN NOISE"
    tb, tx = 1000 * t0 / mean(ab), 1000 * t0 / mean(ax)
    j_ch = tx / tb - 1.0
    # the implied net speed at the arm's own acceptance (review 11-17): what the adjusted figure would be worth if the
    # acceptance difference were the switch's and not luck - a BETTER it contradicts is flagged
    net = j_ch + ADJ["elast"] * a_ch
    net_txt = f"implied net at the arm's own acceptance {100 * net:+.2f} %" + (
        " - FLAG: adjusted BETTER but the net is not positive (an acceptance loss the guard did not catch would cancel it)"
        if j_v == "BETTER" and net <= 0 and not (a_d or w_d) else "")
    own = own_slope(B, X)
    s_src = "the 11-17 slope; this comparison's own fit " + (f"{own:.2f}" if own is not None else "not computable")
    tripped = [n for n, d in (("acceptance", a_d), ("window-width", w_d)) if d]
    adj_txt = (f"adjusted tok/s {tb:.2f} -> {tx:.2f} ({100 * j_ch:+.2f} %, noise {100 * j_noise:.2f} %; at {t0:.3f} tokens/window, "
               f"{slope:.2f} ms per token: {s_src}) {j_v}; {net_txt}")
    raw_txt = f"raw tok/s {mean(rb):.2f} -> {mean(rx):.2f} ({100 * r_ch:+.2f} %, noise {100 * r_noise:.2f} %) {r_v}"
    if "acceptance" in tripped:
        # (review 11-17) the trip selects starts whose acceptance luck differs, and raw tok/s on the same starts carries
        # that luck: no verdict from them. Karl's rule: judge it on raw time with more and longer requests per start.
        v, ch, noise, judged = "NOT DECIDED", r_ch, r_noise, (
            "NOT DECIDED: the acceptance guard tripped - the switch touches drafting, or these starts' acceptance luck "
            "differs; raw tok/s from the same starts carries that luck, so it decides nothing here. Next: judge it on raw "
            "time with more and longer requests per start (a drafting-switch comparison, metric tok_s)")
    elif tripped:
        v, ch, noise, judged = r_v, r_ch, r_noise, (
            f"JUDGED ON RAW tok/s: the {tripped[0]} guard {'could not be checked' if nomix else 'tripped'} (the switch touches "
            "drafting, or the check could not be made; the 4 v 4 raw method resolves about 3.7 %)")
    else:
        v, ch, noise, judged = j_v, j_ch, j_noise, "judged on the acceptance-adjusted time (both guards ok)"
    adjusted = not tripped
    return {"verdict": v, "change": ch, "noise": noise, "n": (len(B), len(X)),
            "judged": "adjusted" if adjusted else "none" if "acceptance" in tripped else "raw",
            "base_mean": tb if adjusted else mean(rb), "arm_mean": tx if adjusted else mean(rx), "net": net,
            "adjusted": {"verdict": j_v, "change": j_ch, "change_ms": j_ch_ms, "noise": j_noise, "base": tb, "arm": tx,
                         "slope": slope, "slope_source": s_src, "ref_tpw": t0},
            "raw": {"verdict": r_v, "change": r_ch, "noise": r_noise, "base": mean(rb), "arm": mean(rx)},
            "guards": {"acceptance": g1, "width": g2, "tripped": tripped},
            "starts": {r["tag"]: {k: r[k] for k in ("tok_s", "tpw", "msw", "width")} for r in B + X},
            "why": f"{adj_txt}; {raw_txt}; guards: {g1}, {g2} -> {judged}; {len(B)} v {len(X)} starts{lo}"}


def slots_matched(o, tags):
    s = set()
    for t in tags:
        try:
            f = json.loads(Path(o, "lines", f"{t}.json").read_text())
            s.add(tuple(f.get("slots") or ()))
        except (OSError, ValueError):
            pass
    return len(s) == 1, sorted(s)


# ------------------------------------------------------------------ 11-16: repeatability (gap A3p) and E7DIV (gap GBAL)
def rec_key(r):
    """a request record's output: its generated ids (the client's rec.jsonl), else its content / reasoning hashes"""
    return ("ids", tuple(r["ids"])) if r.get("ids") is not None else ("sha", r.get("content_sha"), r.get("reasoning_sha"))


def first_diff(x, y):
    """None when two outputs are the same, else the first differing generated position (ids) or -1 (hashes only)"""
    if x == y:
        return None
    if x[0] == y[0] == "ids":
        a, b = x[1], y[1]
        return next((i for i, (u, v) in enumerate(zip(a, b)) if u != v), min(len(a), len(b)))
    return -1


def repeat_of(o, g, tags):
    """how often the same seeded request gave the same output across the counted starts of TAGS (pure: rec.jsonl)"""
    starts = [x for x in tags if start_ok(g, x)[0]]
    recs = {x: recs_of(o, x) for x in starts}
    starts = [x for x in starts if recs[x]]
    res = {"starts": starts, "left_out": [x for x in tags if x not in starts], "requests": {}, "all_same": 0, "n": 0,
           "pairs_same": 0, "pairs": 0, "first_diff": []}
    if len(starts) < 2:
        return res
    names = sorted(set.intersection(*(set(recs[x]) for x in starts)))
    for n in names:
        outs = [rec_key(recs[x][n]) for x in starts]
        ps, pn, fd = 0, 0, []
        for i in range(len(outs)):
            for j in range(i + 1, len(outs)):
                pn += 1
                f = first_diff(outs[i], outs[j])
                if f is None:
                    ps += 1
                elif f >= 0:
                    fd.append(f)
        same = len(set(outs)) == 1
        res["requests"][n] = {"same_in_all": same, "distinct": len(set(outs)), "pairs_same": ps, "pairs": pn,
                              "first_diff": sorted(fd), "seed": recs[starts[0]][n].get("seed"),
                              "tokens": len(outs[0][1]) if outs[0][0] == "ids" else None}
        res["all_same"] += same
        res["n"] += 1
        res["pairs_same"] += ps
        res["pairs"] += pn
        res["first_diff"] += fd
    return res


def repeat_line(gap, name, r):
    if len(r["starts"]) < 2:
        return (f"REPEAT ({gap}, {name}): NOT DECIDED - {len(r['starts'])} counted start(s) with client records"
                f"{' (left out: ' + ', '.join(r['left_out']) + ')' if r['left_out'] else ''}")
    fd = sorted(r["first_diff"])
    med = fd[len(fd) // 2] if fd else None
    per = ", ".join(f"{n} {v['distinct']} output(s)" for n, v in r["requests"].items())
    return (f"REPEAT ({gap}, {name}): {r['all_same']}/{r['n']} seeded requests gave the same output in all {len(r['starts'])} "
            f"counted starts ({', '.join(r['starts'])}); pairs of starts identical {r['pairs_same']}/{r['pairs']}"
            + (f"; where they differ, the first difference at generated token {fd[0]}-{fd[-1]} (median {med})" if fd else "")
            + f" [{per}]" + (f"; left out: {', '.join(r['left_out'])}" if r["left_out"] else ""))


def e7_info(o, tag):
    """(label, ref, n identical, slots) of an exact7 step from its summary lines in e7/TAG.out; None if it did not finish"""
    try:
        t = Path(o, "e7", f"{tag}.out").read_text(errors="replace")
    except OSError:
        return None
    m = re.findall(r"^exact7 (\S+): (\d)/7 identical to (\S+)", t, re.M)
    s = re.findall(r"^exact7-slots (\S+): .* -> (MATCHED|DIFFER)$", t, re.M)
    return (m[-1][0], m[-1][2], int(m[-1][1]), s[-1][1] if s else None) if m else None


def e7_text(label, item, ext="out"):
    try:
        return Path(PROF, f"{label}-{item}.{ext}").read_text(errors="replace")
    except OSError:
        return None


def e7_tokens(label, item):
    t = e7_text(label, item)
    m = re.search(r"^output\s*:\s*(.*)$", t or "", re.M)
    return m[1].split() if m else None


def e7_pair(la, lb):
    """{item: (tokens, None | first differing token)} of two exact7 labels (gap9_verdicts.py pair); an item without
    outputs = None"""
    out = {}
    for it in E7_ITEMS:
        x, y = e7_tokens(la, it), e7_tokens(lb, it)
        if x is None or y is None:
            out[it] = None
            continue
        n = next((i for i, (u, v) in enumerate(zip(x, y)) if u != v), None)
        out[it] = (len(x), None if n is None and len(x) == len(y) else (n if n is not None else min(len(x), len(y))))
    return out


def e7div_rule(pa, pr, who="the arm", vs="the base"):
    """(PASS | FAIL | NOTDECIDED, text): gap 9's decode-side rule (gap9_verdicts.py e7div, 10-23): the arm's items
    differing <= the reference's + 1 AND its median matching prefix over the 4 decode items >= half the reference's"""
    if any(v is None for v in list(pa.values()) + list(pr.values())):
        return "NOTDECIDED", "an exact7 item has no output (" + ", ".join(k for k, v in list(pa.items()) + list(pr.items()) if v is None) + ")"
    diff = lambda p_: sum(v[1] is not None for v in p_.values())
    pre = lambda p_: sorted(v[0] if v[1] is None else v[1] for k, v in p_.items() if k in E7_DECODE)
    med = lambda p_: (lambda s_: (s_[1] + s_[2]) / 2)(pre(p_))
    ok = diff(pa) <= diff(pr) + 1 and med(pa) >= 0.5 * med(pr)
    return ("PASS" if ok else "FAIL",
            f"E7DIV {'PASS' if ok else 'FAIL'}: {who} {7 - diff(pa)}/7 identical to {vs}, median matching prefix over the "
            f"decode items {med(pa):.0f} tokens; the rounding reference {7 - diff(pr)}/7, {med(pr):.0f} tokens (needs: items "
            f"differing <= the reference's + 1 = {diff(pr) + 1}, median prefix >= {0.5 * med(pr):.0f})")


def spread_of(o, g, c):
    """(state, text) of the spread contract (gap GBAL): E7DIV + engagement + long40 KL + the sampled test + the repeat"""
    e7 = c["e7div"]
    inf = {r: e7_info(o, e7[r]) for r in ("base", "arm", "repeat", "ref")}
    if any(v is None for v in inf.values()):
        return "NOT DECIDED", "exact7 " + ", ".join(e7[r] for r, v in inf.items() if v is None) + " did not finish (no summary line)"
    lab = {r: v[0] for r, v in inf.items()}
    sl = [e7[r] for r in ("arm", "repeat", "ref") if inf[r][3] != "MATCHED"]
    pa, pr = e7_pair(lab["arm"], lab["base"]), e7_pair(lab["ref"], lab["base"])
    dv, dt = e7div_rule(pa, pr)
    eng = [f"{e7[r]} {it}" for r in ("arm", "repeat") for it in E7_DECODE
           if not re.search(c["engaged_re"], (e7_text(lab[r], it) or "") + (e7_text(lab[r], it, "err") or ""), re.M)]
    refm = [it for it in E7_DECODE if c.get("ref_re") and not re.search(c["ref_re"], (e7_text(lab["ref"], it) or "") + (e7_text(lab["ref"], it, "err") or ""), re.M)]
    p_, q_ = c["kl"], c["kl_base"]
    s2, s3, b2, b3 = (g.get(f"kl{n_}_{x_}_long40", "") for x_ in (p_, q_) for n_ in (2, 3))
    kl = f"long40 KL (no-regression): the arm {'PASS' if s2 == s3 == 'PASS' else 'FAIL' if 'FAIL' in (s2, s3) else 'not run'}, the base {'PASS' if b2 == b3 == 'PASS' else 'FAIL' if 'FAIL' in (b2, b3) else 'not run'}"
    sq = g.get("sq_" + c["sq_arm"], "")
    rp = inf["repeat"]
    rv, rt = e7div_rule(e7_pair(lab["repeat"], lab["arm"]), pr, f"the repeat {e7['repeat']}", e7["arm"])
    rpt = f"the arm's CLI repeat by E7DIV against the same reference, slots {rp[3]}: {rt}"
    tail = f"{dt}; {kl}; the sampled test {sq or 'not run'}; {rpt}"
    if "FAIL" in (s2, s3) and b2 == b3 == "PASS":
        return "BROKEN", f"a long40 prompt-path regression, the base passes ({tail})"
    if sq == "FAIL":
        return "BROKEN", f"the sampled-distribution test FAILED ({tail})"
    # (review 11-16) E7DIV judges only comparable exact7 runs: slots matched, the arm engaged, the reference pinned
    if sl:
        return "NOT DECIDED", f"exact7 slots DIFFER in {', '.join(sl)} (the slot-pin rule) ({tail})"
    if eng:
        return "NOT DECIDED", f"the arm's engagement line /{c['engaged_re']}/ missing in {', '.join(eng[:4])} ({tail})"
    if refm:
        return "NOT DECIDED", f"the rounding reference {e7['ref']} does not show /{c['ref_re']}/ in {', '.join(refm)} ({tail})"
    if dv == "FAIL":
        return "BROKEN", f"the decode side beyond the rounding reference ({tail})"
    if rv == "FAIL":   # (Karl 11-16) the repeat by the same rule: BALANCE's own run-to-run spread beyond the reference
        return "BROKEN", f"the arm's own CLI repeat beyond the rounding reference ({tail})"
    if dv != "PASS":
        return "NOT DECIDED", f"E7DIV not decided: {dt}"
    if rv != "PASS":
        return "NOT DECIDED", f"the repeat's E7DIV not decided: {rt}"
    if sq != "PASS":
        return "NOT DECIDED", f"the sampled-distribution test {sq or 'not run'} - until it PASSes the speed result does not count ({tail})"
    if not (s2 == s3 == "PASS"):
        return "NOT DECIDED", f"long40 KL not passed by both sides ({tail})"
    return "HOLDS", f"ROUNDING-LEVEL BY THE REFERENCE SPREAD AND DISTRIBUTION-PRESERVING ({tail})"


def contract_of(o, g, c):
    """(state, text): HOLDS / BROKEN / NOT DECIDED / NOT TESTED; a byte contract with also_policy (11-17 night, gap FE
    review): the byte contract AND that check start's admission read-back"""
    st, tx = contract_core(o, g, c)
    if c.get("also_policy") and c.get("contract") == "byte":
        s2, t2 = contract_core(o, g, {"contract": "policy", "verify_tag": c["also_policy"]})
        both = f"{tx}; the admission read-back: {t2}"
        if "BROKEN" in (st, s2):
            return "BROKEN", both
        if st == s2 == "HOLDS":
            return "HOLDS", both
        return "NOT DECIDED", both
    return st, tx


def contract_core(o, g, c):
    """(state, text): HOLDS / BROKEN / NOT DECIDED / NOT TESTED"""
    k = c["contract"]
    if k == "byte":
        st = g.get(f"e7_{c['e7']}", "")
        t = gate_text(Path(o, "gates.txt"), f"e7_{c['e7']}")
        if st == "PASS":
            return "HOLDS", "BYTE-IDENTICAL (exact7 7/7, slots MATCHED)"
        if "slots DIFFER" in t or st in ("", "NOTDECIDED"):
            return "NOT DECIDED", f"exact7 {st or 'not run'} ({'slots DIFFER: the slot-pin rule' if 'slots DIFFER' in t else 'no result'})"
        return "BROKEN", "exact7 DIFFERS (" + t.split(" ", 2)[-1][:120] + ")"
    if k == "rounding":
        p, q = c["kl"], c.get("kl_base")
        s2, s3 = g.get(f"kl2_{p}_long40", ""), g.get(f"kl3_{p}_long40", "")
        b2, b3 = (g.get(f"kl2_{q}_long40", ""), g.get(f"kl3_{q}_long40", "")) if q else ("PASS", "PASS")
        kl = (f"the prompt path's KL rule on long40 (no-regression): {'PASS' if s2 == s3 == 'PASS' else 'FAIL' if 'FAIL' in (s2, s3) else 'not run'}"
              + (f" (the base {q}: {'PASS' if b2 == b3 == 'PASS' else 'FAIL' if 'FAIL' in (b2, b3) else 'not run'})" if q else ""))
        if "FAIL" in (s2, s3):   # (the verify pass: BROKEN only when the arm fails and the base passes the same rule)
            if b2 == b3 == "PASS":
                return "BROKEN", f"the KL rule on long40 (a prompt-path regression, the base {q} passes): kl2 {s2}, kl3 {s3}"
            if "FAIL" in (b2, b3):
                return "NOT DECIDED", (f"both long40 runs fail the KL rule (the arm: kl2 {s2}, kl3 {s3}; the base {q}: kl2 {b2}, kl3 {b3}) - "
                                       "build drift, not the switch")
            return "NOT DECIDED", f"the arm fails the KL rule on long40 (kl2 {s2}, kl3 {s3}) but the base {q}'s KL did not run"
        dc = g.get(c.get("decode_check", ""), "")
        if dc == "PASS":
            return "HOLDS", f"ROUNDING-LEVEL ON THE DECODE PATH ({c['decode_check']}: within max(the base repeat, A1's width-to-width)); {kl}"
        if dc == "FAIL":
            return "BROKEN", f"the decode-path check {c['decode_check']} FAILED (beyond max(the base repeat, A1's width-to-width)); {kl}"
        return "NOT DECIDED", f"the decode-path check {c.get('decode_check')} {dc or 'did not run'} - until it ran the switch is NOT DECIDED; {kl}"
    if k == "policy":
        t = c.get("verify_tag")
        if not t:
            return "NOT TESTED", "no read-back start"
        ok, why = start_ok(g, t)
        try:
            f = json.loads(Path(o, "lines", f"{t}.json").read_text())
        except (OSError, ValueError):
            return "NOT DECIDED", f"the read-back start {t}: {why}"
        rb = sum(x[0] for x in f.get("fverify", []))
        bad = sum(x[1] for x in f.get("fverify", [])) + f.get("fverify_bad", 0) + f.get("reschk_bad", 0) + sum(x[1] for x in f.get("reschk", []))
        if not ok:
            return "NOT DECIDED", f"the read-back start {t}: {why}"
        if bad:
            return "BROKEN", f"the read-back ({t}): {bad} differing slot(s) / mismatch line(s)"
        if rb == 0:
            return "NOT DECIDED", f"the read-back ({t}) read back 0 admitted slots (nothing admitted: unexercised)"
        return "HOLDS", f"the read-back ({t}): {rb} admitted slots read back, 0 differ, 0 residency mismatches"
    if k == "placement":
        return "NOT TESTED", "placement-only (threads / caches): outputs unchanged by design, not tested here"
    if k == "spread":
        return spread_of(o, g, c)
    if k == "distribution":
        st = g.get("sq_" + c.get("sq_arm", "X1"), "")
        return ({"PASS": "HOLDS", "FAIL": "BROKEN"}.get(st, "NOT DECIDED"),
                f"the sampled-distribution test: {st or 'not run'}")
    return "NOT TESTED", c.get("contract_text", "a diagnostic: no contract")


def engaged(o, g, c):
    """(ok, why): every arm start that counts passed its line gate (the arm's engagement lines)"""
    miss = [t for t in c["arm_tags"] if g.get(f"line_{t}") != "PASS" and start_ok(g, t)[0]]
    if miss:
        return False, f"the arm's start lines missing in {', '.join(miss)}"
    return True, c.get("engagement", "engaged in every counted start (its start lines present)")


def verdict_of(sp, ct, eng, c):
    if c.get("diagnostic"):
        if sp["verdict"] == "NOT DECIDED":
            return "NOT DECIDED", sp["why"]
        fl = c.get("flag_over")
        if fl is not None and abs(sp.get("change", 0.0)) > fl:
            return f"READ-OUT, FLAG (|change| > {100 * fl:g} %)", sp["verdict"].lower()
        return f"READ-OUT ({sp['verdict'].lower()})", sp["verdict"].lower()
    if not eng[0]:
        return "NOT DECIDED", eng[1]
    if ct[0] == "BROKEN":
        return "DROP (CORRECTNESS)", ct[1]
    if sp["verdict"] == "NOT DECIDED":
        return "NOT DECIDED", sp["why"]
    exp = c.get("experimental", False)
    if sp["verdict"] == "BETTER":
        if ct[0] in ("HOLDS", "NOT TESTED"):
            return ("SCREEN PASS" if exp else "KEEP CANDIDATE"), f"better beyond noise; contract {ct[0].lower()}"
        return "NOT DECIDED", f"better beyond noise, but the contract is {ct[0]}: the speed result does not count yet"
    return ("KILL THIS ROUND (below threshold)" if exp else "DROP"), sp["verdict"].lower()


def p1_readouts(o, tags):
    out = {}
    for t in tags:
        try:
            f = json.loads(Path(o, "lines", f"{t}.json").read_text())
            out[t] = {"p1": f.get("p1", {}), "depth": f.get("depth"), "pool": f.get("pool"), "slots": f.get("slots")}
        except (OSError, ValueError):
            out[t] = None
    return out


def nvsmi_summary(o, tag):
    p = Path(o, "nvsmi", f"{tag}.csv")
    if not p.exists():
        return None
    rows = {}
    for line in p.read_text(errors="replace").splitlines():
        x = [y.strip() for y in line.split(",")]
        if len(x) < 6 or not x[0].isdigit():
            continue
        try:
            rows.setdefault(x[0], []).append([float(re.sub(r"[^\d.]", "", v) or "nan") for v in x[1:6]])
        except ValueError:
            continue
    out = {}
    for gi, r in rows.items():
        cols = list(zip(*r))
        mean = lambda c: sum(c) / len(c)
        out[gi] = {"samples": len(r), "sm_mhz_mean": round(mean(cols[0])), "sm_mhz_min": min(cols[0]), "mem_mhz_mean": round(mean(cols[1])),
                   "power_w_mean": round(mean(cols[2]), 1), "power_w_max": max(cols[2]), "temp_c_max": max(cols[3]),
                   "util_mean": round(mean(cols[4]), 1)}
    return out


def decide(o, arm):
    g = gates_of(Path(o, "gates.txt"))
    d = arm["decide"]
    lines, js = [], {"gap": arm["gap"], "compare": [], "readouts": {}, "flags": []}
    stop = [k for k in ("kstop", "kfail", "priority") if g.get(k) in ("INFO", "FAIL")]
    head = f"GAP {arm['gap']} ({arm['title']}, {time.strftime('%F')})"
    if "kstop" in stop or "kfail" in stop:
        lines.append(f"KERNEL: {head}: a kernel error stopped the gap at once - every line below is NOT DECIDED (stopped)")
    if "priority" in stop:
        lines.append(f"PRIORITY: {head}: the Qwen4 priority rule ended the gap early - decided on what ran")
    if g.get("steam") == "FAIL":
        lines.append(f"STEAM: {head}: Steam started during the gap (Karl 11-13) - no GPU step ran after it; what did not run is NOT DECIDED")
    min_starts = int(d.get("min_starts", 2))
    for c in d.get("compare", []):
        sp = compare_speed(o, g, c, int(c.get("min_starts", min_starts)))
        ct = contract_of(o, g, c)
        eng = engaged(o, g, c)
        if c.get("slots_matched"):
            ok, sl = slots_matched(o, c["arm_tags"] + c["base_tags"])
            if not ok:
                eng = (False, f"slot counts DIFFER between the starts ({sl}): kernel arms need matched placement")
        v, why = verdict_of(sp, ct, eng, c)
        if "kstop" in stop or "kfail" in stop:
            v, why = "NOT DECIDED", "stopped (kernel error)"
        kind = ("fixed work, time per window at matched work" if c["metric"] == "ms_window" else
                "free-running, acceptance-adjusted decode time, raw tok/s beside it" if c["metric"] == "adj_tok_s" else "free-running, decode tok/s")
        lines.append(f"{c['name']} ({arm['gap']}, {kind}): {v} - {sp['why']}; contract ({c['contract']}): {ct[1]}; {eng[1]}"
                     + (f"; {c['note']}" if c.get("note") else ""))
        js["compare"].append({"name": c["name"], "verdict": v, "why": why, "speed": sp, "contract": ct, "engaged": eng})
    # read-outs (diagnostics): the P1 lines, depth lines, pool layout, slots and clocks per start, raw
    ro = d.get("readouts", {})
    if ro.get("tags"):
        js["readouts"]["starts"] = p1_readouts(o, ro["tags"])
        js["readouts"]["stats"] = {t: start_stats(o, t) for t in ro["tags"]}
        found = {}
        for t, v in js["readouts"]["starts"].items():
            for k, ms in ((v or {}).get("p1") or {}).items():
                if ms:
                    found.setdefault(k, []).append(t)
        lines.append(f"READ-OUT ({arm['gap']}): the P1 lines parsed per start (values in decision.json): "
                     + ("; ".join(f"{k} in {', '.join(ts)}" for k, ts in sorted(found.items())) or "none found")
                     + (f" - {ro['note']}" if ro.get("note") else ""))
    if ro.get("cpu_floor"):
        g_ = []
        for t in ro.get("tags", []):
            for m in (js["readouts"].get("starts", {}).get(t) or {}).get("p1", {}).get("bytes", []):
                try:
                    g_.append(float(m["cpu_gbs_pool"]))
                except (KeyError, TypeError, ValueError):
                    pass
        lines.append(f"CPU PHASE ({arm['gap']}): " + (f"CPU expert bytes at {min(g_):.1f}-{max(g_):.1f} GB/s over the pool's run time "
                     f"({len(g_)} request(s)) = {100 * max(g_) / ro['cpu_floor']:.0f} % of {ro['cpu_floor']:g} GB/s (DDR5-6000 x 2 "
                     "channels: a theoretical ceiling, not a measured floor)" if g_ else "no 'decode bytes' line parsed (B not on, or not printed)"))
    if ro.get("stamps_clock"):
        us, wd, nn = [], [], 0
        for t in ro["stamps_clock"]:
            p1 = (js["readouts"].get("starts", {}).get(t) or {}).get("p1", {}) if "starts" in js["readouts"] else {}
            us += [int(m["u"]) for m in p1.get("stamps", []) if m.get("u") is not None]
            wd += [int(m["width"]) for m in p1.get("clock", []) if m.get("width") is not None]
        lines.append(f"STAMPS / CLOCK PAIRS ({arm['gap']}): " + (
            f"{len(us)} pcie-stamps line(s), unstamped layer-steps {sum(us)} {'(none: the stamp words are in order)' if not sum(us) else '- FLAG: unstamped steps (FORMATS.md section 6 item 2)'}"
            if us else "no pcie-stamps line parsed") + "; " + (
            f"{len(wd)} clock-pair line(s), widths {min(wd)}..{max(wd)} ns {'(none negative)' if min(wd) >= 0 else '- FLAG: a negative width = clock drift'}"
            if wd else "no clock-pair line parsed"))
    if ro.get("nvsmi"):
        js["readouts"]["nvsmi"] = {t: nvsmi_summary(o, t) for t in ro["nvsmi"]}
        got = {t: v for t, v in js["readouts"]["nvsmi"].items() if v}
        lines.append(f"CLOCKS ({arm['gap']}): nvidia-smi during {len(got)} of {len(ro['nvsmi'])} start(s): " + "; ".join(
            f"{t} " + ", ".join(f"GPU{gi} SM {v['sm_mhz_mean']} MHz (min {v['sm_mhz_min']:.0f}) mem {v['mem_mhz_mean']} MHz "
                                f"{v['power_w_mean']} W (max {v['power_w_max']:.0f}) {v['temp_c_max']:.0f} C" for gi, v in x.items())
            for t, x in list(got.items())[:4]))
    if ro.get("shares"):   # (11-16, gap A3p) each start's settled PCIe share (A3c's desk table, now in the decision)
        sh, st_ = {}, steps_of(arm)
        for t_ in ro["shares"]:
            try:
                v_ = R_SHAREVAL.findall(Path(o, "req", t_, "engine.out").read_text(errors="replace"))
            except OSError:
                v_ = None
            sh[t_] = {"pin": st_.get(t_, {}).get("pin_share"), "lines": v_, "counted": start_ok(g, t_)[0]}
        js["readouts"]["shares"] = sh
        lines.append(f"SHARES ({arm['gap']}): " + "; ".join(
            f"{t_} " + (f"pinned {v_['pin']}" + (" (no share line)" if not v_["lines"] else f" - FLAG: {len(v_['lines'])} share line(s)")
                        if v_["pin"] else ("no engine.out" if v_["lines"] is None else
                                           f"settled {v_['lines'][-1]} ({len(v_['lines'])} line(s){': ' + ' -> '.join(v_['lines']) if len(v_['lines']) > 1 else ''})"
                                           if v_["lines"] else "no share line"))
            + ("" if v_["counted"] else " [not counted]") for t_, v_ in sh.items()))
    for name, tags in (ro.get("repeat") or {}).items():   # (11-16, gap A3p) the same seeded request across an arm's starts
        r_ = repeat_of(o, g, tags)
        js["readouts"].setdefault("repeat", {})[name] = r_
        lines.append(repeat_line(arm["gap"], name, r_))
    if ro.get("record"):
        rp = Path(o, "rec", f"{ro['record']}.json")
        if rp.exists():
            js["readouts"]["record"] = json.loads(rp.read_text()).get("counts")
            rc = js["readouts"]["record"]
            lines.append(f"WIDTHS ({arm['gap']}, the record {ro['record']}): {rc['windows']} windows by source x T {rc['by_src_T']}; "
                         f"depth accepted/tested {rc['depth']}")
    for ck in d.get("checks", []):
        st_, tx = contract_of(o, g, {"contract": "policy", "verify_tag": ck["tag"]})
        lines.append(f"{ck['name']} ({arm['gap']}): {st_} - {tx}")
        js.setdefault("checks", []).append({"name": ck["name"], "state": st_, "text": tx})
    if ro.get("rss"):
        rs = {}
        for t in ro["rss"]:
            try:
                rs[t] = Path(o, "foreign", f"{t}.rss").read_text().split()[-1]
            except (OSError, IndexError):
                rs[t] = "-"
        js["readouts"]["rss_peak_kb"] = rs
        lines.append(f"RSS ({arm['gap']}): the engine's peak VmHWM per start (kB): " + ", ".join(f"{t} {v}" for t, v in rs.items()))
    for name, t in (d.get("gate_lines") or {}).items():
        lines.append(f"{name} ({arm['gap']}): {g.get(t, 'not run')} - {gate_text(Path(o, 'gates.txt'), t).split(' ', 2)[-1][:240]}")
    if d.get("c256"):
        cl, cj = c256_lines(o, g, arm, js)
        lines += cl
        js["c256"] = cj
    if d.get("x8"):
        v, why = x8_grade(o, g, d["x8"])
        lines.append(f"X8 GRADE ({arm['gap']}): {v} - {why}")
        js["x8"] = {"verdict": v, "why": why}
    for f in d.get("flags", []):
        lines.append(f"FLAG: {f}")
    lines.append(f"LIMITS ({arm['gap']}): " + d.get("limits", "none recorded"))
    lines.append("DECISION TEXT: " + d["text"])
    lines.append("NOTHING SWITCHES: 8080 stays the daily (configs/P028x.json); every verdict above is a proposal to Karl.")
    Path(o, "decision.txt").write_text("\n".join(lines) + "\n")
    Path(o, "decision.json").write_text(json.dumps(js, indent=1, default=str) + "\n")
    short = "; ".join(f"{x['name']} {x['verdict']}" for x in js["compare"]) or "read-outs only"
    Path(o, "result-line.txt").write_text(f"{arm['gap']}: {short}\n")
    return lines


def cmd_decide(a):
    arm = load_arm(a.arm)
    for x in decide(a.out, arm):
        if not a.quiet:
            print(x)
    return 0


def cmd_speedcheck(a):
    """A5's 'would it be adopted' check before the sampled test (the speed part only)"""
    arm = load_arm(a.arm)
    g = gates_of(a.gates)
    c = next(x for x in arm["decide"]["compare"] if x["name"] == a.name)
    sp = compare_speed(a.out, g, c, int(c.get("min_starts", 2)))
    st = "PASS" if sp["verdict"] == "BETTER" else "FAIL" if sp["verdict"] in ("WORSE", "WITHIN NOISE") else "NOTDECIDED"
    line = f"{a.name} speed part: {sp['verdict']} - {sp['why']}" + (" -> the sampled test runs" if st == "PASS" else " -> no sampled test (nothing to adopt)" if st == "FAIL" else "")
    print(line)
    gate(a, st, line)
    return 0


def cmd_e7gate(a):
    """exact7.sh's own summary lines (REF = another exact7 label of this gap) -> PASS (7/7, slots MATCHED) / FAIL"""
    t = Path(a.out).read_text(errors="replace") if Path(a.out).exists() else ""
    m = re.findall(r"^exact7 (\S+): (\d)/7 identical to (\S+)", t, re.M)
    s = re.findall(r"^exact7-slots (\S+): .* -> (MATCHED|DIFFER)$", t, re.M)
    if not m or not s:
        line = "no exact7 summary lines (the run did not finish)"
        gate(a, "NOTDECIDED", line)
        print(line)
        return 0
    n, sl = int(m[-1][1]), s[-1][1]
    line = f"exact7 {m[-1][0]}: {n}/7 identical to {m[-1][2]}, slots {sl}"
    gate(a, "PASS" if n == 7 and sl == "MATCHED" else "FAIL", line)
    print(line)
    return 0


R_KVPIN = re.compile(r"KV streaming: (\d+) of (\d+) cells per QSA layer in VRAM, the K/V in ([\d.]+) GiB of pinned RAM")
R_VRAM = re.compile(r"vram after load: 0, \d+ MiB, (\d+) MiB 1, \d+ MiB, (\d+) MiB")


def c256_mem(o, tag):
    """(gap C256) one start's memory: the engine's KV start line (cells in VRAM, cells, pinned GiB), MemAvailable after the
    load (the client's first look), VRAM free on both cards after the load (with_server.sh's line)"""
    m = {"tag": tag}
    try:
        k = R_KVPIN.search(Path(o, "englog", f"{tag}.englog").read_text(errors="replace"))
        if k:
            m.update(kv_vram_cells=int(k.group(1)), kv_cells=int(k.group(2)), kv_pinned_gib=float(k.group(3)))
    except OSError:
        pass
    for f in ("stats.json", "long.json"):
        try:
            m["memavail_mb"] = json.loads(Path(o, "req", tag, f).read_text()).get("memavail_mb_after_load")
            break
        except (OSError, ValueError):
            continue
    try:
        v = R_VRAM.search(Path(o, "with_server", f"{tag}.txt").read_text(errors="replace"))
        if v:
            m.update(vram_free_5080_mib=int(v.group(1)), vram_free_4060_mib=int(v.group(2)))
    except OSError:
        pass
    return m


def c256_lines(o, g, arm, js):
    """(lines, json) of gap C256's decision (Karl 11-14): MEMORY within the floors at both sizes; NORMAL LENGTHS no cost
    only if 262K is not worse beyond noise than 131K on BOTH the short decode and the 4K prompt read; LONG CONTEXT PASS only
    if every needle answer is right AND every follow-up reused the context (the 200K prompt read once)"""
    c = arm["decide"]["c256"]
    gap = arm["gap"]
    lines, out = [], {}
    mem, okm, why = [], True, []
    for t in c["mem_tags"]:
        ok, w = start_ok(g, t)
        m = c256_mem(o, t)
        m["arm"] = next((s["arm"] for s in arm["steps"] if s["tag"] == t), "?")
        mem.append(m)
        for k, txt in (("mem", "under the 12 GB floor during the start"), ("swap", "VmSwap > 0 during the start")):
            if g.get(f"{k}_{t}") == "FAIL":   # (the review: a floor broken in a start is never dropped with that start)
                okm = False
                why.append(f"{t}: {k}_{t} FAIL ({txt})")
        if not ok:
            continue
        if m.get("memavail_mb") is None or m["memavail_mb"] < c["mem_floor_mb"]:
            okm = False
            why.append(f"{t}: MemAvailable {m.get('memavail_mb')} MB after the load (floor {c['mem_floor_mb']})")
        if m.get("vram_free_5080_mib") is None or m["vram_free_5080_mib"] < c["vram_floor_mib"]:
            okm = False
            why.append(f"{t}: 5080 free {m.get('vram_free_5080_mib')} MiB after the load (floor {c['vram_floor_mib']})")
    by = {}
    for m in mem:
        by.setdefault(m["arm"], []).append(m)

    def rng(a, k):
        v = [m[k] for m in by.get(a, []) if m.get(k) is not None]
        return f"{min(v)}-{max(v)}" if v else "n/a"
    counted = [m for m in mem if start_ok(g, m["tag"])[0]]
    arms_counted = {m["arm"] for m in counted}
    need = set(arm["arms"])   # (the review: at least one counted start at EACH size)
    mv = ("OUTSIDE A FLOOR" if not okm else "WITHIN THE FLOORS" if need <= arms_counted else "NOT DECIDED")
    if okm and not need <= arms_counted:
        why.append(f"no counted start of {', '.join(sorted(need - arms_counted))}")
    lines.append(f"MEMORY ({gap}): {mv} - " + "; ".join(
        f"{a}: pinned K/V {rng(a, 'kv_pinned_gib')} GiB for {rng(a, 'kv_cells')} cells ({rng(a, 'kv_vram_cells')} in VRAM), MemAvailable "
        f"after the load {rng(a, 'memavail_mb')} MB, VRAM free 5080 {rng(a, 'vram_free_5080_mib')} / 4060 Ti {rng(a, 'vram_free_4060_mib')} MiB"
        for a in sorted(by)) + f" (floors: MemAvailable {c['mem_floor_mb']} MB, 5080 free {c['vram_floor_mib']} MiB)"
        + (f"; {'; '.join(why)}" if why else ""))
    out["memory"] = {"verdict": mv, "starts": mem, "why": why}
    vs = {x["name"]: x["verdict"] for x in js["compare"]}
    nv = [vs.get(n, "not run") for n in c["normal"]]
    if all(v in ("READ-OUT (within noise)", "READ-OUT (better)") for v in nv):
        nl = "NO COST AT NORMAL LENGTHS"
    elif any(v == "READ-OUT (worse)" for v in nv):
        nl = "A COST AT NORMAL LENGTHS"
    else:
        nl = "NOT DECIDED"
    lines.append(f"NORMAL LENGTHS ({gap}, 262K vs 131K, interleaved free-running starts): {nl} - "
                 + "; ".join(f"{n}: {v}" for n, v in zip(c["normal"], nv)))
    out["normal"] = nl
    lt = c["long_tag"]
    try:
        lj = json.loads(Path(o, "req", lt, "long.json").read_text())
    except (OSError, ValueError):
        lj = None
    ok, w = start_ok(g, lt)
    if not ok or lj is None:
        lv, ltxt = "NOT DECIDED", f"the long start {lt}: {w if not ok else 'no long.json'}"
    else:
        rd, dc = lj.get("read") or {}, lj.get("decode") or {}
        ptok = rd.get("prompt") or 0
        size_ok = c["long_min_tokens"] <= ptok <= c["long_max_tokens"]
        if lj.get("all_right") and lj.get("cache_reused") and size_ok:
            lv = "PASS"
        elif not size_ok:
            lv = "NOT DECIDED"
        else:
            lv = "FAIL"
        nd = "; ".join(f"{x['depth']:.0%} {'right' if x['answer_ok'] else 'WRONG'} (reused {x.get('reused')}, read {x.get('read')})"
                       for x in lj.get("needles", []))
        ltxt = (f"the {ptok}-token haystack read once in {rd.get('read_ms')} ms ({rd.get('prompt_tok_s') or 0:.0f} prompt tok/s)"
                f"{'' if size_ok else ' (OUTSIDE ' + str(c['long_min_tokens']) + '-' + str(c['long_max_tokens']) + ' tokens)'}; "
                f"needles: {nd}; every answer right: {'yes' if lj.get('all_right') else 'NO'}; the context reused by every follow-up: "
                f"{'yes' if lj.get('cache_reused') else 'NO'}; decode at depth {dc.get('depth')}: {dc.get('gen')} tokens at "
                f"{dc.get('tok_s') or 0:.1f} tok/s")
    lines.append(f"LONG CONTEXT ({gap}, the 262K config): {lv} - {ltxt}")
    out["long"] = {"verdict": lv, "detail": lj}
    if mv == "WITHIN THE FLOORS" and nl == "NO COST AT NORMAL LENGTHS" and lv == "PASS":
        prop = ("262,144 COSTS NOTHING AT NORMAL LENGTHS: the proposal (Karl's rule 11-14) is 262,144 as the daily's --max-context "
                "(no button) - Karl decides; nothing switched in this gap")
    elif nl == "NOT DECIDED":
        prop = "NOT DECIDED - no proposal (the normal-length read-outs did not decide); 131,072 stays; nothing switched"
    elif mv == "WITHIN THE FLOORS" and lv == "PASS":
        prop = ("262K WORKS BUT IS NOT FREE AT NORMAL LENGTHS (or not decided): the proposal is a 'Qwen long (256K)' icon, Back to Qwen "
                "returning to 131,072 - Karl decides; nothing switched")
    else:
        prop = "NO PROPOSAL: memory, the long-context check or both did not pass (named above); 131,072 stays; nothing switched"
    lines.append(f"PROPOSAL ({gap}): {prop}")
    out["proposal"] = prop
    return lines, out


def x8_equality(text, gates, step):
    """(status, line): EQUALITY PASS / KILL (correctness) / NOTDECIDED from x8_gputest's last line, its exit code (tbstep's
    `rc N`) and the step's watch gates (foreign / timeout / mem / swap FAIL = NOT DECIDED)"""
    if not text:
        return "NOTDECIDED", "no output (the binary did not run or was stopped)"
    w = [f"{k}_{step}" for k in ("foreign", "timeout", "mem", "swap", "steam") if gates.get(f"{k}_{step}") == "FAIL"]
    if w:
        return "NOTDECIDED", f"the step's watch failed ({', '.join(w)}): the run does not count"
    res = X8_RE.findall(text)
    rc = re.findall(r"^rc (\d+)$", text, re.M)
    if not res:
        return "NOTDECIDED", "no 'X8 RESULT:' line in the output"
    what, ex, _ = res[-1]
    if not rc or rc[-1] != ex:
        return "NOTDECIDED", f"'X8 RESULT: {what} (exit {ex})' but the binary exited {rc[-1] if rc else 'without an rc line'}"
    if what == "PASS" and ex == "0":
        return "PASS", "EQUALITY PASS: bit equality at every claimed width and shape (X8 RESULT: PASS, exit 0)"
    if what == "FAIL" and ex == "1":
        return "KILL", "KILL THIS ROUND (correctness): an equality check failed (X8 RESULT: FAIL, exit 1)"
    return "NOTDECIDED", f"X8 RESULT: {what} (exit {ex}): an error or a refusal, nothing judged"


def lastline_judge(text, gates, step, pin):
    """(11-17 night, gap FE) (status, line) of a "lastline" pin: PASS = rc 0 and its pass line; FAIL = rc 1 or its fail line;
    else NOTDECIDED (no output, no rc line, the step's watch failed, the binary's sha256 is not the pin's)"""
    p = PINS.get(pin, {})
    if not text:
        return "NOTDECIDED", "no output (the binary did not run or was stopped)"
    w = [f"{k}_{step}" for k in ("foreign", "timeout", "mem", "swap", "steam") if gates.get(f"{k}_{step}") == "FAIL"]
    if w:
        return "NOTDECIDED", f"the step's watch failed ({', '.join(w)}): the run does not count"
    try:
        sha = hashlib.sha256(Path(p["bin"]).read_bytes()).hexdigest()[:12]
    except (OSError, KeyError):
        sha = None
    if sha != p.get("sha12"):
        return "NOTDECIDED", f"the binary's sha256 {sha} is not the pin's {p.get('sha12')}"
    rc = re.findall(r"^rc (\d+)$", text, re.M)
    if not rc:
        return "NOTDECIDED", "no rc line"
    tail = [x for x in text.splitlines() if x.strip() and not re.fullmatch(r"rc \d+", x)][-1:] or [""]
    if rc[-1] == "1" or re.search(p["fail_re"], text, re.M):
        return "FAIL", f"{pin}: FAIL (rc {rc[-1]}): {tail[0][:160]}"
    if rc[-1] == "0" and re.search(p["pass_re"], text, re.M):
        return "PASS", f"{pin}: PASS (rc 0): {tail[0][:160]}"
    return "NOTDECIDED", f"{pin}: rc {rc[-1]} without its pass line (77 = no GPU): {tail[0][:160]}"


def cmd_pingate(a):
    """X8's equality gate (the pin's binary output, tbstep's rc line, the step's watch gates); a "lastline" pin: its judge"""
    t = Path(a.out).read_text(errors="replace") if Path(a.out).exists() else ""
    if PINS.get(a.pin, {}).get("judge") == "lastline":
        st, line = lastline_judge(t, gates_of(a.gates) if a.gates else {}, a.step or a.pin, a.pin)
    else:
        st, line = x8_equality(t, gates_of(a.gates) if a.gates else {}, a.step or "X8")
    print(line)
    gate(a, st, line)
    return 0


def x8_grade(o, gates, spec):
    """(verdict, line) of X8's timing grade (review 11-13 item 4)"""
    eq = gates.get(f"x8_{spec['tag']}", "")
    if eq == "KILL":
        return "KILL THIS ROUND (correctness)", "an equality check failed"
    if eq != "PASS":
        return "NOT DECIDED", f"the equality gate is {eq or 'not written'}"
    try:
        t = Path(o, spec["tag"], "out.txt").read_text(errors="replace")
    except OSError:
        return "NOT DECIDED", "no output file"
    per = {int(m.group("T")): (float(m.group("r")), float(m.group("lo")), float(m.group("hi"))) for m in X8_TIMING.finditer(t)}
    w, src = None, ""
    try:
        rc = json.loads(Path(gap_out(spec.get("width_ref", "A1")), "rec", "REC.json").read_text())["counts"]["by_src_T"]
        w = {}
        for k, n in rc.items():
            T = int(k.split(":")[1])
            if 1 <= T <= 8:
                w[T] = w.get(T, 0) + n
        src = f"A1's width histogram ({sum(w.values())} windows of its record REC)"
    except (OSError, ValueError, KeyError, IndexError):
        w = None
    if w and all(T in per for T in w):
        tot = sum(w.values())
        r = sum(per[T][0] * n for T, n in w.items()) / tot
        lo = sum(per[T][1] * n for T, n in w.items()) / tot
        hi = sum(per[T][2] * n for T, n in w.items()) / tot
        how = f"{src}: ratio {r:.4f} [{lo:.4f}, {hi:.4f}] (the weighted per-width medians and 95 % bounds)"
    else:
        m = X8_TIMING_EQ.search(t)
        if not m:
            return "NOT DECIDED", "no 'X8 TIMING kind=full' lines to grade (EQUALITY PASS only)"
        r, lo, hi = float(m.group("r")), float(m.group("lo")), float(m.group("hi"))
        how = (f"the binary's equal-weight line (A1's width histogram {'not available' if not w else 'lacks a width'}): ratio "
               f"{r:.4f} [{lo:.4f}, {hi:.4f}]")
    if hi <= 1.01:
        return "SCREEN PASS", (f"EQUALITY PASS and not slower: {how}, the upper bound <= 1.01. NEXT STEP: the freed VRAM (~150-190 "
                               "more expert-cache slots) goes into a whole-window test with those slots added - that test decides the win")
    if lo > 1.01:
        return "KILL THIS ROUND (slower)", f"EQUALITY PASS but slower: {how}, the lower bound > 1.01"
    return "NOT DECIDED", f"EQUALITY PASS; the timing's resolution is too poor: {how} (neither upper <= 1.01 nor lower > 1.01)"


def cmd_pininfo(a):
    p = PINS.get(a.pin, {})
    for k, v in p.items():
        print(f"{k.upper()} {' '.join(v) if isinstance(v, list) else v}")
    return 0 if p else 1


def corpus_selection(arm, which):
    """[req_idx] of a corpus step: "full" = every request; "slice" = the arm file's slice (the first N of session 0 + the
    sessions it names); the 6 seeded requests are the client's (the confirmation plan), sent first"""
    c = arm["corpus"]
    sel = c[which]
    rows = []
    with open(PINS["b1corpus"]["file"], encoding="utf-8") as f:
        for line in f:
            if line.strip():
                x = json.loads(line)
                rows.append((x["req_idx"], x["session_idx"], x["seed"], x["body_sha256"], (x.get("recorded") or {}).get("engine_s")))
    out, n0 = [], 0
    for r in rows:
        if r[1] == 0:
            if sel.get("session0") == "all" or n0 < int(sel.get("session0", 0)):
                out.append(r)
            n0 += 1
        elif r[1] in sel.get("sessions", []):
            out.append(r)
    return out


def cmd_corpusplan(a):
    """the corpus client's plan of one corpus step kind (numbers and sha256 only - no corpus text is written or printed)"""
    arm = load_arm(a.arm)
    c = arm["corpus"]
    lim = c["req_limit"]
    try:
        sel = corpus_selection(arm, a.which)
    except (OSError, ValueError, KeyError) as e:
        print(f"CORPUS PLAN FAILED: {type(e).__name__}")
        gate(a, "FAIL", f"the corpus could not be read ({type(e).__name__})")
        return 1
    reqs = [{"name": f"c{i:03d}", "req_idx": i, "session_idx": si, "seed": seed, "body_sha": sha,
             "limit_s": int(min(lim["max_s"], max(lim["min_s"], lim["factor"] * (es or 0) + lim["add_s"]))), "recorded_s": es}
            for i, si, seed, sha, es in sel]
    ex = list(c[a.which].get("extra") or [])
    for e in ex:
        if not (re.fullmatch(r"[A-Za-z][A-Za-z0-9-]{0,15}", str(e.get("name", ""))) and str(e.get("source", "")).startswith("abrun:")
                and isinstance(e.get("seed"), int) and isinstance(e.get("limit_s"), int) and 60 <= e["limit_s"] <= 1800):
            print(f"CORPUS PLAN FAILED: the extra request {e!r} (name, source abrun:SET, seed int, limit_s 60-1800)")
            gate(a, "FAIL", "an extra request is malformed")
            return 1
    plan = {"corpus": PINS["b1corpus"]["file"], "corpus_sha256": PINS["b1corpus"]["sha256"], "which": a.which, "seeded_first": True,
            "extra": ex, "requests": reqs}
    Path(a.out).write_text(json.dumps(plan, indent=1) + "\n")
    tot = sum((r["recorded_s"] or 0) for r in reqs) / 60
    xs = "".join(f" + {e['name']} ({e['of']}, limit {e['limit_s']} s)" for e in ex)
    line = (f"CORPUS PLAN OK ({a.which}): {len(reqs)} corpus request(s) (session 0: {sum(1 for r in reqs if r['session_idx'] == 0)}, "
            f"others: {sum(1 for r in reqs if r['session_idx'] != 0)}) after the 6 seeded ones{xs}, recorded model time {tot:.1f} min, "
            f"per-request limits {min(r['limit_s'] for r in reqs)}-{max(r['limit_s'] for r in reqs)} s")
    print(line)
    gate(a, "PASS", line)
    return 0


def worst_min(arm):
    """the gap's worst case in minutes (Karl 11-13, the working window): the deadline for new steps + the worst overrun
    past it (= 8080 down at most, the end included)"""
    return int(arm["max_min"]) + int(arm["worst_over"])


def cmd_worst(a):
    print(worst_min(load_arm(a.arm)))
    return 0


def cmd_gapdir(a):
    print(gap_out(a.gap))
    return 0


def cmd_recinfo(a):
    """the record step's record: validate + counts -> rec/TAG.json (the driver gates rec_TAG on fw_harness validate)"""
    fw = load("fw_harness_r24", FW)
    try:
        w = fw.read_windows(a.rec)
        Path(a.json).write_text(json.dumps({"counts": fw.counts(w), "problems": fw.problems(w)}, indent=1) + "\n")
    except (OSError, ValueError) as e:
        Path(a.json).write_text(json.dumps({"error": str(e)}) + "\n")
    return 0


# ================================================================================================ the frozen rules
def rule_files(arm):
    f = [x for _, x in readykeys(arm)]
    lib = f"{WS}/bringup/lib"
    f += [f"{lib}/with_server.sh", f"{lib}/srv.sh", f"{lib}/guard.py", f"{lib}/kcheck.sh", f"{lib}/env.sh", f"{lib}/exact7.sh",
          f"{lib}/run.sh", f"{lib}/p0_table.py", f"{lib}/research_wait.sh", f"{WS}/work/r22/port_gap4.sh", f"{WS}/scripts/stopmon.sh",
          f"{WS}/scripts/monitor.py", f"{WS}/scripts/evict.py", f"{WS}/work/r22/pf_yardstick.py", f"{WS}/work/r22/kernel_rule2.py",
          f"{WS}/work/r22/kernel_rule3.py", f"{WS}/strata-r22p022n/tools/quant_quality.py", SERVED, f"{WS}/work/r23/nogap-run.sh",
          "/home/USER/ai-speed-testing/basalt-ab/scripts/abrun.py", "/home/USER/ai-speed-testing/basalt-ab/scripts/workloads.json",
          f"{WS}/strata-r22p028x/serve/server.py"]
    e = engine_of(arm)
    if e and os.path.isfile(e["exe"]):
        f.append(e["exe"])
    return f


def cmd_rules(a):
    arm = load_arm(a.arm)
    out = [__doc__, "", "THE ARM FILE (frozen):", json.dumps({k: v for k, v in arm.items() if k != "_path"}, indent=1), "",
           "P1_IFACE:", json.dumps(P1_IFACE, indent=1), "PINS:", json.dumps(PINS, indent=1), "", "FILES (sha256 first 12):"]
    for f in rule_files(arm):
        try:
            out.append(f"  {sha256_file(f)}  {f}")
        except OSError:
            out.append(f"  (missing)  {f}")
    Path(a.file).write_text("\n".join(out) + "\n")
    print(f"rules frozen: {a.file} ({len(rule_files(arm))} files sha-recorded)")
    return 0


def cmd_armcheck(a):
    arm = load_arm(a.arm)
    bad = arm_problems(arm)
    if bad:
        print("ARM FILE FAILED: " + "; ".join(bad))
        return 1
    hard, soft = needs(arm)
    e = engine_of(arm)
    print(f"GAP {arm['gap']}")
    print(f"ENGINEDIR {e['dir'] if e else '-'}")
    print(f"MAXMIN {arm['max_min']}")
    print(f"WORSTOVER {arm['worst_over']}")
    print(f"UNITS {' '.join(arm.get('units', [])) or '-'}")
    print(f"ESTIMATE {arm['estimate_min']}")
    print(f"TITLE {arm['title']}")
    dirs = [e["dir"]] if e else []
    for s in arm["steps"]:   # (11-17 night) every test binary's own folder (X8's before), so its GPU use is ours
        if s["kind"] == "testbin" and os.path.dirname(PINS[s["pin"]]["bin"]) not in dirs:
            dirs.append(os.path.dirname(PINS[s["pin"]]["bin"]))
    if any(s["kind"] == "x14" for s in arm["steps"]):
        dirs.append(PINS["x14"]["folder"])
    if arm.get("sq"):
        dirs.append(f"{MOCK}/engines/scorer" if MOCK else os.path.dirname(arm["sq"]["scorer_exe"]))
    print(f"OURS {' '.join(dirs) or '-'}")
    print(f"PRIV {(MOCK + '/private' if MOCK else arm['private_dir']) if arm.get('private_dir') else '-'}")
    print(f"ESHA {e['sha12'] if e else '-'}")
    if arm.get("sq"):
        try:
            spec = json.loads(Path(arm["sq"]["spec"]).read_text())
            cand = [n for n, x in spec["arms"].items() if x.get("role") == "candidate"]
        except (OSError, ValueError, KeyError):
            cand = []
        print(f"SQ {arm['sq']['spec']} {' '.join(arm['sq']['arms'])}")
        print(f"SQCAND {' '.join(cand) or '-'}")
        print(f"SQMAX {arm['sq'].get('max_min', 16)}")
    print(f"EXE {e['exe'] if e else '-'}")
    for x in hard:
        print(f"HARD {x}")
    for x in soft:
        print(f"SOFT {x}")
    return 0


def cmd_estimate(a):
    arm = load_arm(a.arm)
    mins = sum(float(s["min"]) for s in arm["steps"])
    lim = sum(float(s["limit"]) for s in arm["steps"])
    print(f"{arm['gap']}: {len(arm['steps'])} steps, minimums {mins:.0f} min, limits {lim:.0f} min, estimate {arm['estimate_min']} "
          f"min with 8080 down (schedule {arm['schedule_min']}), deadline {arm['max_min']} + worst overrun {arm['worst_over']}")
    return 0


# ================================================================================================ the sampled test (A5)
def cmd_sqgate(a):
    """sq.py decide's exit -> sq_ARM gate (0 PASS, 1 FAIL, 2 NOT DECIDED)"""
    st = {0: "PASS", 1: "FAIL"}.get(a.rc, "NOTDECIDED")
    t = Path(a.decision).read_text(errors="replace").splitlines()[:3] if Path(a.decision).exists() else ["no decision.txt"]
    gate(a, st, " | ".join(t))
    print(f"sampled test: {st}")
    return 0


# ================================================================================================ the mock's outputs
def cmd_synth(a):
    """(the mock only) the engine-log lines of one fake start, by its config's form and env"""
    cfg = json.loads(Path(a.config).read_text())
    env, args = cfg.get("env", {}), cfg.get("args", [])
    L = [f"[strata] {time.strftime('%Y-%m-%d %H:%M:%S')} engine started: {cfg['exe']} --serve {' '.join(args)}",
         "strata mtp: EXACT speculative sampling on (STRATA_SPEC_EXACT): drafts sampled from q (mock)",
         f"strata generate: expert cache {os.environ.get('MOCK_SLOTS', '2500' if '--adapt-swaps' in args else '3238')} slots",
         "strata generate: CUDA1: 3300 additional experts (mock)",
         ]
    cores = list(range(1, 16))
    if "--pool-cores" in args:
        cores = []
        for part in args[args.index("--pool-cores") + 1].split(","):
            lo, _, hi = part.partition("-")
            cores += list(range(int(lo), int(hi or lo) + 1))
    nw = int(args[args.index("--pool-workers") + 1]) if "--pool-workers" in args else len(cores)
    L.append(f"strata generate: {nw} pool workers on logical processors {','.join(map(str, cores[:nw]))}, the host thread on 0 (draining too) (--host-core first)")
    L.append("strata aux cpus: threads that are neither pool workers nor the host go to CPUs 16 " + (
        "(on; 3 threads placed so far)" if "--aux-cpus" in args else "(off at start; a request's aux_cpus=1 turns it on)"))
    if env.get("STRATA_ADAPT_FETCH_VERIFY") == "1" and not os.environ.get("MOCK_FV_NONE"):
        bad = 1 if os.environ.get("MOCK_FV_BAD") else 0
        L.append(f"strata serve: fetch verify: 512 admitted slots read back, {bad} differ, 0 also on a helper, 0 slots not unique, 0 pending-copy targets")
        L.append("strata serve: res check: 900 windows, 0 with mismatches (0 entries), 0 layer-windows with CPU experts and no activation published")
    if "--pcie-frac" not in args or Path(a.config).stem in os.environ.get("MOCK_PROBE_AT", "").split(","):   # (11-16: a test knob)
        L.append("strata generate: PCIe probe: 57.8 GB/s host->device (mock) -> pcie_frac 0.55 (default 0.55)")
    if env.get("STRATA_ADAPT_FETCH") == "2":
        if "--adapt-swaps" in args and args[args.index("--adapt-swaps") + 1] == "0":
            L.append("strata serve: STRATA_ADAPT_FETCH is off (the adaptive tier is off)")
        else:
            L.append("strata serve: STRATA_ADAPT_FETCH=2: the PCIe share takes each layer's most-routed misses (mock)")
    if env.get("STRATA_DRAFT_CUM") == "1":
        L.append("strata: cumulative draft length ON (STRATA_DRAFT_CUM, adapted from Basalt): (mock)")
    if env.get("STRATA_HC_PERSIST") == "1" and not os.environ.get("MOCK_HCP_OFF"):
        L.append("strata hc: CUDA0: STRATA_HC_PERSIST=1: the verifier's hyper-connection read runs as one persistent kernel (mock)")
    elif env.get("STRATA_HC_PERSIST") == "1":
        L.append("strata hc: CUDA0: STRATA_HC_PERSIST=1 is off here: the check failed at 3 tokens (mock)")
    for k, v in (json.loads(Path(MOCK, "p1lines.json").read_text()) if MOCK and Path(MOCK, "p1lines.json").exists() else {}).items():
        if env.get(k) and not (k == "STRATA_PCIE_BALANCE" and "--pcie-frac" in args):   # (11-16: gen:4277-4279)
            L.append(v)
    print("\n".join(L))
    return 0


# ================================================================================================ selftest
def selftest(d):
    d = Path(d)
    if d.exists():
        shutil.rmtree(d)
    d.mkdir(parents=True)
    fails, n = [], 0

    def check(name, ok, info=""):
        nonlocal n
        n += 1
        if not ok:
            fails.append(name)
        print(f"  {'ok  ' if ok else 'FAIL'} {name}" + (f"  [{str(info)[:240]}]" if not ok and info else ""))

    arms = sorted(Path(GD, "arms").glob("*.json"))
    check("fifteen arm files (A1 A2 A3 A4 A5 B1 X9 X14ref + C256, Karl 11-14; + A3c, Karl 11-16; + A3p, GBAL, Karl 11-16; + BV, X11S, Karl 11-17; + FE, Karl 11-17 night)",
          sorted(p.stem for p in arms) == sorted(["A1", "A2", "A3", "A4", "A5", "B1", "X9", "X14ref", "C256", "A3c", "A3p", "GBAL", "BV", "X11S", "FE"]),
          [p.stem for p in arms])
    for p in arms:
        arm = load_arm(p)
        b = arm_problems(arm)
        check(f"{p.stem}: the arm file's shape", not b, b)
        if arm["engine"] != "none" and not b:
            try:
                for s in cfg_steps(arm):
                    c = step_config(arm, s, str(d / p.stem), str(d / "logs"))
                    e = c["env"]
                    assert c["sampling"] == STANDARD and c["host"] == "127.0.0.1" and "--vision" not in c["args"]
                    assert e.get("STRATA_ROUTE_TAIL_SKIP") == "0"
                    if s["kind"] == "serve" and s["form"] != "free":
                        assert c["args"][c["args"].index("--pcie-frac") + 1] == PCIE_PIN
                        assert e[P1_IFACE["record_env"]].endswith(f"/rec/{s['tag']}.wrec")
                    if s["kind"] == "serve" and s.get("placement") == "held":
                        assert c["args"][c["args"].index("--adapt-swaps") + 1] == "0" and c["args"][c["args"].index("--expert-cache") + 1] == PIN_SLOTS
                    if s["kind"] == "serve" and s["form"] == "free":   # (11-16: a pin_share step holds exactly that share)
                        assert P1_IFACE["replay_env"] not in e and P1_IFACE["record_env"] not in e
                        if "pin_share" in s:
                            assert c["args"].count("--pcie-frac") == 1 and c["args"][c["args"].index("--pcie-frac") + 1] == s["pin_share"]
                        else:
                            assert "--pcie-frac" not in c["args"]
                    if s["kind"] != "serve":
                        assert "STRATA_DEBUG" not in e
                check(f"{p.stem}: every step config is the test form + its form / arm (sampling, 127.0.0.1, pins)", True)
            except ValueError as x:
                check(f"{p.stem}: step configs refuse an unknown P1 group (expected until FORMATS.md)", "P1 group" in str(x), x)
            except (AssertionError, KeyError) as x:
                check(f"{p.stem}: every step config is the test form + its form / arm", False, repr(x))
    base = test_form()
    check("the test form = configs/P028x.json without --vision / vision / fallback / model_not_running",
          "--vision" not in base["args"] and not any(k in base for k in STRIP_KEYS) and base["env"]["STRATA_ADAPT_FETCH"] == "2")
    # arm_problems catches bad shapes
    bad = {"gap": "Z1", "title": "t", "engine": "r24diag", "kind": "k", "schedule_min": "1", "estimate_min": 1, "max_min": 10,
           "worst_over": 5, "arms": {"B": {"env": {"PATH": "x"}, "args_set": {"--pcie-frac": "0.3"}}},
           "steps": [{"tag": "R1", "kind": "serve", "form": "replay", "of": "NOPE", "arm": "B", "placement": "held", "min": 2, "limit": 1},
                     {"tag": "R1", "kind": "cpu", "tool": "rm", "min": 1, "limit": 1, "when": "sometimes"}],
           "decide": {"compare": [{"name": "c", "contract": "vibes", "arm_tags": ["Q"], "base_tags": [], "metric": "x"}]}}
    b = arm_problems(bad)
    for frag in ("replays 'NOPE'", "min 2 / limit 1", "used twice", "tool 'rm'", "when 'sometimes'", "env PATH", "--pcie-frac belongs",
                 "contract 'vibes'", "['Q'] not steps", "metric 'x'", "decide.text"):
        check(f"arm_problems finds: {frag}", any(frag in x for x in b), b)
    # envchk_problems
    cfgp = str(d / "c.json")
    cfg = {"exe": "/e/strata", "args": ["--a", "1"], "env": {"STRATA_X": "1", "CUDA_VISIBLE_DEVICES": "g0,g1"}, "server": "/s/server.py"}
    good = [("1", {"STRATA_X": "1", "CUDA_VISIBLE_DEVICES": "g0,g1", "STRATA_MON_GPU": "g"}, ["/e/strata", "--serve", "--a", "1"], "abc",
             ["py", "/s/server.py", "--config", cfgp], {"STRATA_X": "1"})]
    check("envchk: the configured engine passes", envchk_problems(good, cfgp, cfg, "abc") == [], envchk_problems(good, cfgp, cfg, "abc"))
    stray = [(p, dict(e, STRATA_QIL="1"), a_, s, pa, pe) for p, e, a_, s, pa, pe in good]
    check("envchk: a STRATA_* key behind the config fails", any("STRATA_QIL=1 set behind" in x for x in envchk_problems(stray, cfgp, cfg, "abc")))
    check("envchk: another binary fails", any("is not the pinned" in x for x in envchk_problems(good, cfgp, cfg, "zzz")))
    argv2 = [(p, e, a_ + ["--x"], s, pa, pe) for p, e, a_, s, pa, pe in good]
    check("envchk: another argv fails", any("argv" in x for x in envchk_problems(argv2, cfgp, cfg, "abc")))
    check("envchk: two engines fail", any("2 running" in x for x in envchk_problems(good * 2, cfgp, cfg, "abc")))
    par = [(p, e, a_, s, ["py", "/s/server.py", "--config", "/other.json"], pe) for p, e, a_, s, pa, pe in good]
    check("envchk: a parent with another --config fails", any("--config" in x for x in envchk_problems(par, cfgp, cfg, "abc")))
    # line_problems on synthetic slices
    arm = {"gap": "Z", "arms": {"B": {}, "H": {"lines": {"require": [r"^strata hc: CUDA0: STRATA_HC_PERSIST=1: the verifier"],
                                                        "forbid": ["STRATA_HC_PERSIST=1 is off here"]}}}}
    c = {"exe": "/e/strata", "args": ["--pcie-frac", "0.40", "--adapt-swaps", "0", "--expert-cache", "2500", "--suffix-draft", "0"],
         "env": {"STRATA_ADAPT_FETCH": "2"}}
    st = f"[strata] 2026-11-13 12:00:00 engine started: /e/strata --serve {' '.join(c['args'])}\n" \
         "strata mtp: EXACT speculative sampling on (STRATA_SPEC_EXACT)\nstrata generate: expert cache 2500 slots\n" \
         "strata serve: STRATA_ADAPT_FETCH is off (the adaptive tier is off)\n"
    sB = {"tag": "B1", "kind": "serve", "form": "replay", "placement": "held", "arm": "B"}
    b0, f0 = line_problems(st, "", arm, sB, c)
    check("lines: a replay start without its 'replayed recorded request' line fails", any("replay did not run" in x for x in b0), b0)
    st += "strata serve: replayed recorded request 0: 40 windows\n"
    b0, f0 = line_problems(st, "", arm, sB, c)
    check("lines: a held-placement replay start passes; slots read", b0 == [] and f0["slots"] == (2500, 0), b0)
    bz, _ = line_problems(st, "strata serve: STOPPED after 3 of its 40 recorded windows\n", arm, sB, c)
    check("lines: a replay that STOPPED early fails", any("replay refusal / stop" in x for x in bz), bz)
    b1, _ = line_problems(st + "strata generate: PCIe probe: 57 GB/s\n", "", arm, sB, c)
    check("lines: a PCIe probe line under a pinned share fails", any("PCIe probe" in x for x in b1))
    b2, _ = line_problems(st.replace("is off (the adaptive tier is off)", "=2: x").replace("STRATA_ADAPT_FETCH=2: x", "STRATA_ADAPT_FETCH=2: the PCIe share takes x"), "", arm, sB, c)
    check("lines: a fetch=2 line under held placement fails", any("held placement" in x for x in b2), b2)
    sH = dict(sB, arm="H")
    b3, _ = line_problems(st, "", arm, sH, c)
    check("lines: HC_PERSIST's start line missing fails", any("STRATA_HC_PERSIST=1: the verifier" in x for x in b3), b3)
    b4, _ = line_problems(st + "strata hc: CUDA0: STRATA_HC_PERSIST=1: the verifier's hyper-connection read runs as one\n"
                          "strata hc: CUDA1: STRATA_HC_PERSIST=1 is off here: x\n", "", arm, sH, c)
    check("lines: a forbidden line ('is off here') fails", any("forbidden" in x for x in b4), b4)
    b5, _ = line_problems(st.replace("--serve --pcie-frac", "--serve --pcie-frac 0.5 --pcie-frac"), "", arm, sB, c)
    check("lines: another command line fails", any("command line" in x for x in b5))
    b6, _ = line_problems(st, "strata: fatal GPU error: x\n", arm, sB, c)
    check("lines: a fatal line in the requests fails", any("fatal" in x for x in b6))
    sv = st + "strata serve: fetch verify: 512 admitted slots read back, 0 differ, 0 also on a helper\n"
    _, f7 = line_problems(sv, sv[40:], arm, sB, c)
    check("lines: an engine.out that repeats the slice is not counted twice", f7["fverify"] == [[512, 0]], f7["fverify"])
    # the speed rule + decide on synthetic starts
    o = d / "gap"
    (o / "req").mkdir(parents=True)
    (o / "lines").mkdir()
    gl = []
    import random as _r
    rng = _r.Random(5)

    def fake_start(tag, msw, ids_seed=1):
        p = o / "req" / tag
        p.mkdir()
        t = ""
        for k in range(3):
            w = 200
            t += (f"strata decode timing: {w} windows, avg T 4.40, 3.10 tokens/window, {msw + rng.uniform(-0.02, 0.02):.3f} ms/window = adapt wait 0.1 + "
                  "verify 20.0 (GPU-reach wait 5.0 + per-layer host 9.0 [plan 1.0 actq 0.2 jobs 0.3 CPU 8.0] + stage 0.5) + commit/emit 0.4 + "
                  "draft 2.3 + adapt join 0.1 + other 0.2; per layer-window: CPU experts 3.0 (4.0 entries), VRAM hits 6.0, PCIe 1.0; 0.5 swaps/window\n")
            t += (f"strata serve: prompt 1000 tokens = 0 reused + 1000 read in 300 ms (3333.3 tok/s), 620 generated in {int(w * msw)} ms "
                  f"(100.0 tok/s), drafts accepted 420 of 700, 0 checkpoints, {w} windows, 3.50 drafts per window\n")
        (p / "engine.out").write_text(t)
        (p / "rec.jsonl").write_text("".join(json.dumps({"name": f"r{k}", "prompt_tokens": 1000, "ids": list(range(ids_seed, ids_seed + 20))}) + "\n" for k in range(3)))
        (o / "lines" / f"{tag}.json").write_text(json.dumps({"slots": [2500, 3300]}))
        gl.extend([f"env_{tag} PASS x", f"line_{tag} PASS x", f"rc_{tag} PASS x"])
    for t, v in (("B1", 30.0), ("Q2", 29.0), ("B3", 30.05), ("Q4", 28.95), ("B5", 29.98), ("Q6", 29.02)):
        fake_start(t, v)
    fake_start("X7", 30.0, ids_seed=9)
    gl += ["e7_E7Q PASS exact7 x: 7/7 identical to y, slots MATCHED"]
    (o / "gates.txt").write_text("\n".join(gl) + "\n")
    g = gates_of(o / "gates.txt")
    cq = {"name": "QIL", "metric": "ms_window", "base_tags": ["B1", "B3", "B5"], "arm_tags": ["Q2", "Q4", "Q6"], "contract": "byte", "e7": "E7Q"}
    sp = compare_speed(str(o), g, cq, 3)
    check("speed: a 3.3 % faster arm beyond its noise -> BETTER", sp["verdict"] == "BETTER" and abs(sp["change"] + 0.033) < 0.003, sp)
    v, why = verdict_of(sp, contract_of(str(o), g, cq), engaged(str(o), g, cq), cq)
    check("verdict: better + byte contract holds -> KEEP CANDIDATE", v == "KEEP CANDIDATE", (v, why))
    sp2 = compare_speed(str(o), g, dict(cq, arm_tags=["Q2"]), 3)
    check("speed: 1 arm start of 3 wanted -> NOT DECIDED, the short side named", sp2["verdict"] == "NOT DECIDED" and "1 arm" in sp2["why"], sp2)
    g2 = dict(g, e7_E7Q="FAIL")
    (o / "gates2.txt").write_text("e7_E7Q FAIL exact7 x: 5/7 identical to y, slots MATCHED\n")
    ct = ("BROKEN", "x")
    v, _ = verdict_of(sp, ct, (True, ""), cq)
    check("verdict: a broken contract -> DROP (CORRECTNESS) even when faster", v == "DROP (CORRECTNESS)")
    v, _ = verdict_of(sp, ("NOT DECIDED", "x"), (True, ""), cq)
    check("verdict: faster with the contract not decided -> NOT DECIDED (the speed result does not count yet)", v == "NOT DECIDED")
    v, _ = verdict_of({"verdict": "WITHIN NOISE", "why": ""}, ("HOLDS", ""), (True, ""), dict(cq, experimental=True))
    check("verdict: an experimental item within noise -> KILL THIS ROUND (below threshold)", v.startswith("KILL THIS ROUND"))
    v, _ = verdict_of(sp, ("HOLDS", ""), (False, "lines missing"), cq)
    check("verdict: the arm's engagement not shown -> NOT DECIDED", v == "NOT DECIDED")
    ok, t = samework(str(o), "B1", "Q2")
    check("samework: identical client ids -> SAME WORK", ok, t)
    ok, t = samework(str(o), "B1", "X7")
    check("samework: other ids -> differs (named)", not ok and "differs at generated position" in t, t)
    (o / "gates.txt").write_text("\n".join(gl + ["swap_Q4 FAIL VmSwap 10 kB"]) + "\n")
    g3 = gates_of(o / "gates.txt")
    sp3 = compare_speed(str(o), g3, cq, 3)
    check("speed: a start with swap_ FAIL is left out (named)", sp3["verdict"] == "NOT DECIDED" and "Q4" in sp3["why"], sp3)
    (o / "lines" / "Q6.json").write_text(json.dumps({"slots": [2499, 3300]}))
    ok, sl = slots_matched(str(o), ["B1", "Q6"])
    check("slots: a different slot count -> DIFFER", not ok and len(sl) == 2)
    # e7gate
    eo = d / "e7.out"
    eo.write_text("exact7 L: 7/7 identical to R\nexact7-slots L: 2500+3300 slots (5080 + 4060 Ti); R: 2500+3300 -> MATCHED\n")
    (d / "e7").mkdir()
    gf = d / "e7" / "gates.txt"
    cmd_e7gate(argparse.Namespace(out=str(eo), gate="e7_T", gates=str(gf)))
    eo.write_text("exact7 L: 7/7 identical to R\nexact7-slots L: 2500+3300 slots; R: 2400+3300 -> DIFFER\n")
    cmd_e7gate(argparse.Namespace(out=str(eo), gate="e7_U", gates=str(gf)))
    gg = gates_of(gf)
    check("e7gate: 7/7 MATCHED -> PASS; 7/7 slots DIFFER -> FAIL (decided NOT DECIDED by the contract)", gg.get("e7_T") == "PASS" and gg.get("e7_U") == "FAIL")
    ct = contract_of(str(d / "e7"), {"e7_U": "FAIL"}, {"contract": "byte", "e7": "U"})
    check("contract: exact7 with slots DIFFER -> NOT DECIDED (the slot-pin rule)", ct[0] == "NOT DECIDED" and "slot-pin" in ct[1], ct)
    # when
    a1 = {"steps": []}
    check("when: gate:x=PASS holds only when x PASSed", when_ok(a1, {"when": "gate:sp=PASS"}, {"sp": "PASS"})[0]
          and not when_ok(a1, {"when": "gate:sp=PASS"}, {"sp": "FAIL"})[0])
    check("when: pinned:x8 with the pin PENDING -> skipped", not when_ok(a1, {"when": "pinned:x8"}, {})[0] or PINS["x8"]["sha12"] != "PENDING")
    # nvsmi summary
    (o / "nvsmi").mkdir()
    (o / "nvsmi" / "W8.csv").write_text("0, 2805 MHz, 15001 MHz, 180.5 W, 61, 87 %\n0, 2790 MHz, 15001 MHz, 200.0 W, 63, 90 %\n"
                                        "1, 2500 MHz, 9001 MHz, 60.0 W, 50, 30 %\n")
    ns = nvsmi_summary(str(o), "W8")
    check("nvsmi: per GPU means / max", ns["0"]["samples"] == 2 and ns["0"]["power_w_max"] == 200.0 and ns["1"]["sm_mhz_mean"] == 2500, ns)
    # needs(): every gap's hard needs are named while the engines / FORMATS / P1 are pending (the state on 11-13)
    if not MOCK:
        for p in arms:
            arm = load_arm(p)
            hard, soft = needs(arm)
            if arm["engine"] == "r24diag2" and ENGINES["r24diag2"]["sha12"] == "PENDING":
                check(f"{p.stem}: refuses while engine-r24diag2 is PENDING", any("r24diag2: not built" in x for x in hard), hard)
            if any(s.get("form") in ("record", "replay") for s in arm["steps"]) and not os.path.exists(f"{WS}/results/r24/P1/FORMATS.md"):
                check(f"{p.stem}: refuses while FORMATS.md is absent", any("WAITS ON FORMATS.md" in x for x in hard), hard)
    # (review 11-13) X8's equality gate and grade, the replay's record dependency, the lookup-off flags, the server log
    t8 = "x\nX8 TIMING kind=full T=1-8 weights=equal rounds=100 served_us_mean=10 packed_us_mean=9 ratio_med=0.950 ratio_ci95_lo=0.930 ratio_ci95_hi=0.970\nX8 RESULT: PASS (exit 0); the timing is information for the X8 grade\nrc 0\n"
    check("x8 equality: PASS (exit 0) + rc 0 -> EQUALITY PASS", x8_equality(t8, {}, "X8")[0] == "PASS")
    check("x8 equality: FAIL (exit 1) + rc 1 -> KILL (correctness)", x8_equality(t8.replace("PASS (exit 0)", "FAIL (exit 1)").replace("rc 0", "rc 1"), {}, "X8")[0] == "KILL")
    check("x8 equality: the line says exit 0 but the binary exited 2 -> NOT DECIDED", x8_equality(t8.replace("rc 0", "rc 2"), {}, "X8")[0] == "NOTDECIDED")
    check("x8 equality: REFUSED (exit 3) -> NOT DECIDED", x8_equality(t8.replace("PASS (exit 0)", "REFUSED (exit 3)").replace("rc 0", "rc 3"), {}, "X8")[0] == "NOTDECIDED")
    check("x8 equality: a foreign GPU user during the step -> NOT DECIDED", x8_equality(t8, {"foreign_X8": "FAIL"}, "X8")[0] == "NOTDECIDED")
    xd = d / "x8"
    (xd / "X8").mkdir(parents=True)
    (xd / "X8" / "out.txt").write_text(t8)
    gx = {"x8_X8": "PASS"}
    v, why = x8_grade(str(xd), gx, {"tag": "X8", "width_ref": "NOSUCHGAP"})
    check("x8 grade: equal weighting, upper 0.970 <= 1.01 -> SCREEN PASS (the next step named)", v == "SCREEN PASS" and "equal-weight" in why and "whole-window" in why, (v, why))
    (xd / "X8" / "out.txt").write_text(t8.replace("ratio_med=0.950 ratio_ci95_lo=0.930 ratio_ci95_hi=0.970", "ratio_med=1.050 ratio_ci95_lo=1.030 ratio_ci95_hi=1.070"))
    check("x8 grade: lower 1.030 > 1.01 -> KILL THIS ROUND (slower)", x8_grade(str(xd), gx, {"tag": "X8", "width_ref": "NOSUCHGAP"})[0] == "KILL THIS ROUND (slower)")
    (xd / "X8" / "out.txt").write_text(t8.replace("ratio_med=0.950 ratio_ci95_lo=0.930 ratio_ci95_hi=0.970", "ratio_med=1.005 ratio_ci95_lo=0.990 ratio_ci95_hi=1.020"))
    check("x8 grade: [0.990, 1.020] -> NOT DECIDED (resolution)", x8_grade(str(xd), gx, {"tag": "X8", "width_ref": "NOSUCHGAP"})[0] == "NOT DECIDED")
    check("x8 grade: equality KILL -> KILL THIS ROUND (correctness)", x8_grade(str(xd), {"x8_X8": "KILL"}, {"tag": "X8"})[0] == "KILL THIS ROUND (correctness)")
    arm2 = {"steps": []}
    sr = {"kind": "serve", "form": "replay", "of": "REC", "tag": "B1"}
    check("when: a replay waits for its record start (rec_REC PASS and REC's start OK)", not when_ok(arm2, sr, {"rec_REC": "FAIL"})[0]
          and not when_ok(arm2, sr, {"rec_REC": "PASS"})[0] and when_ok(arm2, sr, {"rec_REC": "PASS", "env_REC": "PASS"})[0])
    check("when: ok:TAG holds only for a start that passed", when_ok(arm2, {"when": "ok:FO"}, {"env_FO": "PASS"})[0]
          and not when_ok(arm2, {"when": "ok:FO"}, {"env_FO": "PASS", "fid_FO": "FAIL"})[0])
    a1 = load_arm(Path(GD, "arms", "A1.json"))
    c_ = step_config(a1, steps_of(a1)["REC"], str(d / "A1x"), str(d / "logs"))
    ar = c_["args"]
    check("lookup off: --spec 8 --mtp-max-t 7 --suffix-draft 0 (the verifier keeps max_t 8; FORMATS.md 13:26)",
          ar[len(ar) - 1 - ar[::-1].index("--spec") + 1] == "8" and ar[ar.index("--mtp-max-t") + 1] == "7" and ar[ar.index("--suffix-draft") + 1] == "0")
    c0 = step_config(a1, steps_of(a1)["F0a"], str(d / "A1x"), str(d / "logs"))
    check("logging off: F0a has neither STRATA_DECODE_TIMING nor STRATA_SPEC_DEPTH (FORMATS.md 13:26)",
          "STRATA_DECODE_TIMING" not in c0["env"] and "STRATA_SPEC_DEPTH" not in c0["env"])
    stR = st + "strata serve: replayed recorded request 0: 40 windows, 120 tokens (length)\n"
    sR = dict(sB, form="replay", of="REC")
    b8, _ = line_problems(stR + "strata serve: MISMATCH - not a faithful replay: request 0 handed out 119 tokens, its E line 120\n", "", arm, sR, c)
    b9, _ = line_problems(stR, "", arm, sR, c, server="ERR replay: the record is truncated (no E line for request 2)\n")
    cr = {"contract": "rounding", "kl": "H", "kl_base": "B", "decode_check": "hcd_X"}
    check("contract rounding: H fails the KL rule and B passes it -> BROKEN; both fail -> NOT DECIDED (build drift); H passes -> the decode check decides",
          contract_of(str(d), {"kl2_H_long40": "FAIL", "kl3_H_long40": "PASS", "kl2_B_long40": "PASS", "kl3_B_long40": "PASS", "hcd_X": "PASS"}, cr)[0] == "BROKEN"
          and contract_of(str(d), {"kl2_H_long40": "FAIL", "kl3_H_long40": "PASS", "kl2_B_long40": "FAIL", "kl3_B_long40": "PASS", "hcd_X": "PASS"}, cr)[0] == "NOT DECIDED"
          and contract_of(str(d), {"kl2_H_long40": "PASS", "kl3_H_long40": "PASS", "kl2_B_long40": "FAIL", "kl3_B_long40": "FAIL", "hcd_X": "PASS"}, cr)[0] == "HOLDS")
    c2 = load_arm(Path(GD, "arms", "C256.json"))
    ca = step_config(c2, steps_of(c2)["N131a"], str(d / "C256x"), str(d / "logs"))
    cb = step_config(c2, steps_of(c2)["N262a"], str(d / "C256x"), str(d / "logs"))
    ia, ib = ca["args"].index("--max-context"), cb["args"].index("--max-context")
    check("C256: the two configs differ only in --max-context (131072 / 262144) on the daily's engine (153ce47d3ef0); worst case <= 60 min",
          ca["args"][ia + 1] == "131072" and cb["args"][ib + 1] == "262144" and ca["env"] == cb["env"]
          and ca["args"][:ia] + ca["args"][ia + 2:] == cb["args"][:ib] + cb["args"][ib + 2:] and (MOCK or engine_of(c2)["sha12"] == "153ce47d3ef0")
          and worst_min(c2) <= 60 and ("c256", C256_CLIENT) in readykeys(c2))
    cd = d / "c256m"
    for t_ in ("L262", "N131a", "N262a", "N131b", "N262b", "N131c", "N262c"):
        (cd / "req" / t_).mkdir(parents=True, exist_ok=True)
        (cd / "req" / t_ / "stats.json").write_text(json.dumps({"memavail_mb_after_load": 30000}))
        (cd / "with_server").mkdir(exist_ok=True)
        (cd / "with_server" / f"{t_}.txt").write_text("vram after load: 0, 15000 MiB, 480 MiB 1, 6600 MiB, 1290 MiB \n")
    gm = {f"env_{t_}": "PASS" for t_ in ("L262", "N131a", "N262a", "N131b", "N262b", "N131c", "N262c")}
    js_ = {"compare": [{"name": n_, "verdict": "READ-OUT (within noise)"} for n_ in c2["decide"]["c256"]["normal"]]}
    lm, _ = c256_lines(str(cd), dict(gm, mem_N262b="FAIL"), c2, js_)
    check("c256: a start under the 12 GB floor (mem_N262b FAIL) -> MEMORY OUTSIDE A FLOOR (never dropped with the start)",
          any(x.startswith("MEMORY (C256): OUTSIDE A FLOOR") and "mem_N262b FAIL" in x for x in lm), lm[:1])
    lm2, _ = c256_lines(str(cd), {k_: v_ for k_, v_ in gm.items() if "131" not in k_}, c2, js_)
    check("c256: no counted 131K start -> MEMORY NOT DECIDED (a counted start at each size is needed)",
          any(x.startswith("MEMORY (C256): NOT DECIDED") for x in lm2), lm2[:1])
    js_nd = {"compare": [{"name": n_, "verdict": "READ-OUT (not decided)"} for n_ in c2["decide"]["c256"]["normal"]]}
    lm3, _ = c256_lines(str(cd), gm, c2, js_nd)
    check("c256: normal lengths NOT DECIDED -> 'NOT DECIDED - no proposal', never the icon",
          any(x.startswith("PROPOSAL (C256): NOT DECIDED - no proposal") for x in lm3), lm3[-1:])
    a2_ = load_arm(Path(GD, "arms", "A2.json"))
    e7c = [step_config(a2_, steps_of(a2_)[t_], str(d / "A2x"), str(d / "logs")) for t_ in ("E7B", "E7Q")]
    b1c = step_config(a2_, steps_of(a2_)["B1"], str(d / "A2x"), str(d / "logs"))
    mc = lambda c_: c_["args"][c_["args"].index("--max-context") + 1]
    check("262K daily (11-14): A2's exact7 pinned at the stored reference's --max-context 131072; its other starts derive the daily's",
          all(mc(c_) == "131072" for c_ in e7c) and (MOCK or mc(b1c) == mc(test_form())), [mc(c_) for c_ in e7c + [b1c]])
    check("start_ok: a start stopped by Steam (steam_TAG FAIL) is left out", not start_ok({"env_Q1": "PASS", "steam_Q1": "FAIL"}, "Q1")[0])
    check("worst: A1's worst case = its deadline 41 + its overrun 13 = 54 min; B1 = 87 + 33 = 120",
          worst_min(a1) == 54 and worst_min(load_arm(Path(GD, "arms", "B1.json"))) == 120, (worst_min(a1),))
    check("readykeys: the working-window check (ww) is pinned in every .ready", any(k == "ww" for k, _ in readykeys(a1)))
    check("arm_problems: step minimums ending after the deadline (A1 with max_min 30) are a problem; the real A1 has none",
          any("end after the deadline" in x for x in arm_problems(dict(a1, max_min=30))) and not any("deadline" in x for x in arm_problems(a1)))
    check("lines: a replay's 'MISMATCH - not a faithful replay' fails the start; an 'ERR replay' refusal (in the server log) too",
          any("replay refusal" in x for x in b8) and any("replay refusal" in x for x in b9), (b8, b9))
    b7, _ = line_problems(st, "", arm, sB, c, server="[strata] the engine had stopped (exit code 139)\n")
    check("lines: 'the engine had stopped' in the server log fails the start", any("server log" in x for x in b7), b7)
    selftest_1116(d, check)
    selftest_1117(d, check)
    selftest_1117n(d, check)
    print(f"r24 selftest: {n} checks, {len(fails)} failure(s)")
    return 1 if fails else 0


def selftest_1116(d, check):
    """(11-16) gap A3p's pinned free steps and repeat read-out, gap GBAL's spread contract (E7DIV), on synthetic data"""
    global PROF
    larm = {"gap": "Z", "arms": {"B": {}}}
    a3p, gbal = load_arm(Path(GD, "arms", "A3p.json")), load_arm(Path(GD, "arms", "GBAL.json"))
    # A3p: a pinned free step = the same step unpinned + exactly --pcie-frac 0.40 (the env and every other argument equal)
    pinned = [s for s in a3p["steps"] if s.get("pin_share")]
    ok, why = bool(pinned), ""
    for s in pinned:
        cp = step_config(a3p, s, str(d / "A3p"), str(d / "logs"))
        cu = step_config(a3p, {k: v for k, v in s.items() if k != "pin_share"}, str(d / "A3p"), str(d / "logs"))
        i = cp["args"].index("--pcie-frac")
        if not (cp["args"][:i] + cp["args"][i + 2:] == cu["args"] and cp["args"][i + 1] == PCIE_PIN and cp["env"] == cu["env"]
                and "--pcie-frac" not in cu["args"]):
            ok, why = False, s["tag"]
    check("A3p: every pinned free step = the step as served + exactly --pcie-frac 0.40 (env and the other args equal)", ok, why)
    free = [s for s in a3p["steps"] if s.get("form") == "free" and "pin_share" not in s]
    check("A3p: its unpinned free steps (the base as served) carry no --pcie-frac",
          bool(free) and all("--pcie-frac" not in step_config(a3p, s, str(d / "A3p"), str(d / "logs"))["args"] for s in free))
    check("A3p: no BALANCE arm in A3p (a given --pcie-frac unhooks it); MIN1 arms carry the admission read-back check",
          not any((x.get("env") or {}).get("STRATA_PCIE_BALANCE") for x in a3p["arms"].values())
          and all(c_.get("verify_tag") for c_ in a3p["decide"]["compare"] if c_["contract"] == "policy"))
    # arm_problems: the new shapes
    base_ = {k: v for k, v in a3p.items() if k != "_path"}
    bad1 = copy.deepcopy(base_)
    bad1["steps"][0]["pin_share"] = "0.40"         # the record step
    bad1["steps"][2]["pin_share"] = "0.4x"
    bad1["arms"]["LX"] = {"desc": "BALANCE", "env": {"STRATA_PCIE_BALANCE": "1"}}
    bad1["steps"].append({"tag": "FLX", "kind": "serve", "form": "free", "set": "main", "arm": "LX", "pin_share": "0.40", "min": 0.1, "limit": 1})
    bad1["steps"].append({"tag": "FAX", "kind": "serve", "form": "free", "set": "main", "arm": "B", "args_set": {"--pcie-frac": "0.3"}, "min": 0.1, "limit": 1})
    bad1["decide"]["readouts"]["repeat"] = {"one": ["FB1"], "ghost": ["FB1", "NOPE"]}
    b = arm_problems(bad1)
    for frag in ("pin_share belongs to a free serve step", "pin_share '0.4x'", "unhooks BALANCE", "--pcie-frac on a serve step belongs",
                 "readouts repeat one", "readouts repeat ghost"):
        check(f"arm_problems (11-16) finds: {frag}", any(frag in x for x in b), b)
    check("arm_problems: A3p and GBAL have no problems", not arm_problems(a3p) and not arm_problems(gbal), (arm_problems(a3p), arm_problems(gbal)))
    bad2 = copy.deepcopy({k: v for k, v in gbal.items() if k != "_path"})
    c2_ = next(x for x in bad2["decide"]["compare"] if x["contract"] == "spread")
    c2_["e7div"]["ref"] = "FB1"
    c2_.pop("engaged_re")
    bad2["steps"].append({"tag": "E7X", "kind": "exact7", "arm": "L", "ref": "E7B", "min": 0.1, "limit": 1, "args_set": {"--pcie-frac": "0.5"}})
    b = arm_problems(bad2)
    for frag in ("e7div ref 'FB1' is not an exact7 step", "needs kl, kl_base, sq_arm and engaged_re", "step E7X: arm L sets STRATA_PCIE_BALANCE=1"):
        check(f"arm_problems (11-16, spread) finds: {frag}", any(frag in x for x in b), b)
    # lines: a pinned free start shows no PCIe probe / share line
    sP = {"tag": "FBP1", "kind": "serve", "form": "free", "arm": "B", "pin_share": "0.40"}
    cP = {"exe": "/e/strata", "args": ["--pcie-frac", "0.40"], "env": {"STRATA_ADAPT_FETCH": "2"}}
    stP = (f"[strata] 2026-11-16 12:00:00 engine started: /e/strata --serve --pcie-frac 0.40\n"
           "strata mtp: EXACT speculative sampling on (STRATA_SPEC_EXACT)\nstrata serve: STRATA_ADAPT_FETCH=2: the PCIe share takes x\n")
    b0, _ = line_problems(stP, "", larm, sP, cP)
    b1, _ = line_problems(stP + "strata generate: PCIe probe: 57.8 GB/s\n", "", larm, sP, cP)
    b2, _ = line_problems(stP, "strata serve: PCIe share: the CPU pool takes 45 us per missed expert -> pcie_frac 0.40\n", larm, sP, cP)
    b3, _ = line_problems(stP + "strata generate: PCIe probe: 57.8 GB/s\n", "", larm, {k: v for k, v in sP.items() if k != "pin_share"}, cP)
    check("lines (11-16): a pinned free start passes; a PCIe probe or a 'PCIe share:' line in it fails; unpinned the probe is fine",
          b0 == [] and any("PCIe probe" in x for x in b1) and any("PCIe share" in x for x in b2) and b3 == [], (b0, b1, b2, b3))
    # the repeat read-out on synthetic client records
    o = d / "rep"
    def recs(tag, rows):
        Path(o, "req", tag).mkdir(parents=True, exist_ok=True)
        Path(o, "req", tag, "rec.jsonl").write_text("".join(json.dumps(dict(name=n_, seed=7, ids=i_)) + "\n" for n_, i_ in rows))
    recs("P1", [("a", [1, 2, 3, 4]), ("b", [5, 6, 7]), ("c", [9, 9])])
    recs("P2", [("a", [1, 2, 3, 4]), ("b", [5, 6, 8]), ("c", [9, 9])])
    recs("P3", [("a", [1, 2, 3, 4]), ("b", [5, 0, 7]), ("c", [9, 9])])
    recs("P4", [("a", [1, 2, 3, 4])])
    g_ = {f"env_{x}": "PASS" for x in ("P1", "P2", "P3", "P4")}
    r_ = repeat_of(str(o), g_, ["P1", "P2", "P3"])
    check("repeat: 2/3 requests the same in all 3 starts, pairs 6/9, first differences at 1, 1, 2",
          (r_["all_same"], r_["n"], r_["pairs_same"], r_["pairs"], sorted(r_["first_diff"])) == (2, 3, 6, 9, [1, 1, 2]), r_)
    r2 = repeat_of(str(o), dict(g_, line_P2="FAIL"), ["P1", "P2", "P3", "P4"])
    check("repeat: a failed start is left out; only requests in every counted start compare (P4 has one)",
          r2["starts"] == ["P1", "P3", "P4"] and r2["left_out"] == ["P2"] and r2["n"] == 1 and r2["all_same"] == 1, r2)
    l_ = repeat_line("A3p", "base pinned", r_)
    check("repeat: its line", l_.startswith("REPEAT (A3p, base pinned): 2/3 seeded requests gave the same output in all 3 counted starts")
          and "pairs of starts identical 6/9" in l_ and "(median 1)" in l_, l_)
    Path(o, "req", "P1", "engine.out").write_text("strata serve: PCIe share: the CPU pool takes 47 us per missed expert -> pcie_frac 0.40 (was 0.55)\n"
                                                  "strata serve: PCIe share: the CPU pool takes 49 us per missed expert -> pcie_frac 0.45 (was 0.40)\n")
    Path(o, "req", "P2", "engine.out").write_text("strata serve: prompt 10 tokens\n")
    sa = {"gap": "Z9", "title": "t", "steps": [{"tag": "P1", "kind": "serve", "form": "free"}, {"tag": "P2", "kind": "serve", "form": "free", "pin_share": "0.40"}],
          "decide": {"text": "t", "readouts": {"shares": ["P1", "P2"], "repeat": {"r": ["P1", "P2", "P3"]}}}}
    Path(o, "gates.txt").write_text("".join(f"{k_} {v_} x\n" for k_, v_ in g_.items()))
    dl = decide(str(o), sa)
    check("decide (11-16): SHARES names the free start's settled share and its moves, the pinned start's pin; REPEAT line written",
          any(x == "SHARES (Z9): P1 settled 0.45 (2 line(s): 0.40 -> 0.45); P2 pinned 0.40 (no share line)" for x in dl)
          and any(x.startswith("REPEAT (Z9, r): 2/3 seeded requests") for x in dl), [x for x in dl if x.startswith(("SHARES", "REPEAT"))])
    check("repeat: fewer than 2 counted starts = NOT DECIDED", repeat_line("A3p", "x", repeat_of(str(o), g_, ["P1"])).startswith("REPEAT (A3p, x): NOT DECIDED"))
    # E7DIV + the spread contract on synthetic exact7 outputs
    keep = PROF
    try:
        PROF = str(d / "prof")
        Path(PROF).mkdir(parents=True, exist_ok=True)
        og = d / "gbal"
        Path(og, "e7").mkdir(parents=True, exist_ok=True)
        base_t = [str(1000 + i) for i in range(1024)]
        def e7w(tag, label, ref, n, slots, at=None, extra="", items=E7_ITEMS):
            for it in items:
                tk = list(base_t if it in E7_DECODE else base_t[:64])
                if at and it in E7_DECODE and at.get(it) is not None:
                    tk[at[it]] = "7"
                Path(PROF, f"{label}-{it}.out").write_text(f"prompt  : x\n{extra}output  : {' '.join(tk)}\n")
            Path(og, "e7", f"{tag}.out").write_text(f"exact7 {label}: {n}/7 identical to {ref}\n"
                                                    f"exact7-slots {label}: 2500+3300 slots (5080 + 4060 Ti); {ref}: 2500+3300 -> {slots}\n")
        eng = "pcie model               CPU 44 us + 24 an expert + 21 a PCIe one, GPU 69 us + 62 a PCIe expert (the PCIe count per layer from these)\n"
        refl = "pcie experts             8.45 distinct experts per layer read over PCIe (share 102/256 of the misses)\n"
        e7w("E7B", "g-E7B", "g1311101804-x28h", 7, "MATCHED")
        e7w("E7S", "g-E7S", "g-E7B", 3, "MATCHED", at={"x-math": 100, "s-math": 40, "x-code": 300, "s-code": 60}, extra=refl)
        e7w("E7L", "g-E7L", "g-E7B", 3, "MATCHED", at={"x-math": 90, "s-math": 50, "x-code": 200, "s-code": 30}, extra=eng)
        e7w("E7L2", "g-E7L2", "g-E7L", 7, "MATCHED", at={"x-math": 90, "s-math": 50, "x-code": 200, "s-code": 30}, extra=eng)
        cs = next(x for x in gbal["decide"]["compare"] if x["contract"] == "spread")
        gg = {"kl2_L_long40": "PASS", "kl3_L_long40": "PASS", "kl2_B_long40": "PASS", "kl3_B_long40": "PASS", "sq_X1": "PASS"}
        pa, pr = e7_pair("g-E7L", "g-E7B"), e7_pair("g-E7S", "g-E7B")
        dv, dt = e7div_rule(pa, pr)
        check("e7div: 3/7 + median prefix 70 against the reference's 3/7 + 80 -> PASS (gap 9's rule)", dv == "PASS" and "median matching prefix over the decode items 70 tokens" in dt, dt)
        st_, tx = spread_of(str(og), gg, cs)
        check("spread: E7DIV PASS + engaged + the reference's share line + KL PASS + sampled PASS + CLI repeat 7/7 -> HOLDS", st_ == "HOLDS", tx)
        check("spread: the sampled test FAIL -> BROKEN", spread_of(str(og), dict(gg, sq_X1="FAIL"), cs)[0] == "BROKEN")
        check("spread: the sampled test not run -> NOT DECIDED", spread_of(str(og), {k_: v_ for k_, v_ in gg.items() if k_ != "sq_X1"}, cs)[0] == "NOT DECIDED")
        check("spread: the arm fails long40's KL while the base passes -> BROKEN; both fail -> NOT DECIDED",
              spread_of(str(og), dict(gg, kl3_L_long40="FAIL"), cs)[0] == "BROKEN"
              and spread_of(str(og), dict(gg, kl3_L_long40="FAIL", kl3_B_long40="FAIL"), cs)[0] == "NOT DECIDED")
        e7w("E7L2", "g-E7L2", "g-E7L", 5, "MATCHED", at={"x-math": 91, "s-math": 50, "x-code": 200, "s-code": 31}, extra=eng)
        st_, tx = spread_of(str(og), gg, cs)
        check("spread (Karl 11-16): the arm's CLI repeat 5/7 but within the reference spread (repeat E7DIV PASS) -> HOLDS",
              st_ == "HOLDS" and "E7DIV PASS: the repeat E7L2 5/7 identical to E7L" in tx, tx)
        e7w("E7L2", "g-E7L2", "g-E7L", 3, "MATCHED", at={"x-math": 9, "s-math": 5, "x-code": 20, "s-code": 3}, extra=eng)
        st_, tx = spread_of(str(og), gg, cs)
        check("spread (Karl 11-16): the arm's CLI repeat far outside the reference spread (repeat E7DIV FAIL) -> BROKEN",
              st_ == "BROKEN" and "own CLI repeat beyond the rounding reference" in tx and "E7DIV FAIL: the repeat E7L2" in tx, tx)
        e7w("E7L2", "g-E7L2", "g-E7L", 7, "MATCHED", at={"x-math": 90, "s-math": 50, "x-code": 200, "s-code": 30}, extra="")
        st_, tx = spread_of(str(og), gg, cs)
        check("spread: the engagement line missing in the repeat's items -> NOT DECIDED", st_ == "NOT DECIDED" and "engagement line" in tx, tx)
        e7w("E7L2", "g-E7L2", "g-E7L", 7, "MATCHED", at={"x-math": 90, "s-math": 50, "x-code": 200, "s-code": 30}, extra=eng)
        e7w("E7L", "g-E7L", "g-E7B", 2, "MATCHED", at={"x-math": 9, "s-math": 5, "x-code": 20, "s-code": 3, "x-p2000": None}, extra=eng)
        st_, tx = spread_of(str(og), gg, cs)
        check("spread: the arm's prefixes far shorter than the reference's (median 7 vs 80) -> E7DIV FAIL -> BROKEN", st_ == "BROKEN" and "E7DIV FAIL" in tx, tx)
        e7w("E7L", "g-E7L", "g-E7B", 3, "DIFFER", at={"x-math": 90, "s-math": 50, "x-code": 200, "s-code": 30}, extra=eng)
        check("spread: exact7 slots DIFFER -> NOT DECIDED (the slot-pin rule)", spread_of(str(og), gg, cs)[0] == "NOT DECIDED")
        # (review 11-16) the three probes: not comparable + an E7DIV that would FAIL -> NOT DECIDED, never BROKEN
        short = {"x-math": 9, "s-math": 5, "x-code": 20, "s-code": 3}
        e7w("E7L", "g-E7L", "g-E7B", 2, "DIFFER", at=short, extra=eng)
        st_, tx = spread_of(str(og), gg, cs)
        check("spread (review): the arm's slots DIFFER with short prefixes -> NOT DECIDED (slot-pin rule), not BROKEN",
              st_ == "NOT DECIDED" and "slots DIFFER" in tx and "E7DIV FAIL" in tx, tx)
        e7w("E7L", "g-E7L", "g-E7B", 2, "MATCHED", at=short, extra="")
        st_, tx = spread_of(str(og), gg, cs)
        check("spread (review): BALANCE not engaged (no 'pcie model' line) with short prefixes -> NOT DECIDED, not BROKEN",
              st_ == "NOT DECIDED" and "engagement line" in tx and "E7DIV FAIL" in tx, tx)
        e7w("E7L", "g-E7L", "g-E7B", 2, "MATCHED", at=short, extra=eng)
        e7w("E7S", "g-E7S", "g-E7B", 7, "MATCHED", extra="")
        st_, tx = spread_of(str(og), gg, cs)
        check("spread (review): the reference not pinned (no share line, identical to the base) -> NOT DECIDED, not BROKEN",
              st_ == "NOT DECIDED" and "rounding reference E7S does not show" in tx and "E7DIV FAIL" in tx, tx)
        e7w("E7S", "g-E7S", "g-E7B", 3, "MATCHED", at={"x-math": 100, "s-math": 40, "x-code": 300, "s-code": 60}, extra=refl)
        st_, tx = spread_of(str(og), gg, cs)
        check("spread (review): all three comparable (slots MATCHED, engaged, the reference pinned) and E7DIV FAIL -> BROKEN",
              st_ == "BROKEN" and "beyond the rounding reference" in tx and "E7DIV FAIL" in tx, tx)
        e7w("E7S", "g-E7S", "g-E7B", 3, "MATCHED", at={"x-math": 100, "s-math": 40, "x-code": 300, "s-code": 60}, extra="")
        e7w("E7L", "g-E7L", "g-E7B", 3, "MATCHED", at={"x-math": 90, "s-math": 50, "x-code": 200, "s-code": 30}, extra=eng)
        check("spread: the reference without its share line -> NOT DECIDED", spread_of(str(og), gg, cs)[0] == "NOT DECIDED")
        Path(og, "e7", "E7S.out").unlink()
        check("spread: an exact7 that did not finish -> NOT DECIDED", spread_of(str(og), gg, cs)[0] == "NOT DECIDED")
    finally:
        PROF = keep


def selftest_1117n(d, check):
    """(11-17 night, gap FE) the lastline judge, adj_tok_s through OFF = UNCHANGED, every test binary's folder in OURS"""
    import contextlib
    import io
    import types
    o = d / "fe"
    o.mkdir(parents=True, exist_ok=True)
    fb = o / "fakebin"
    fb.write_bytes(b"not a real binary 1117\n")
    sha = hashlib.sha256(fb.read_bytes()).hexdigest()[:12]
    saved = dict(PINS)
    try:
        PINS["_fe"] = dict(PINS["fetest"], bin=str(fb), sha12=sha)
        PINS["_qsa"] = dict(PINS["qsa64k"], bin=str(fb), sha12=sha)
        j = lambda t, pin="_fe", g=None: lastline_judge(t, g or {}, "FT", pin)[0]
        check("lastline (11-17 night): 0 failure(s) + rc 0 -> PASS", j("  ok   a\nfetch_early_test: 0 failure(s)\nrc 0\n") == "PASS")
        check("lastline: 2 failure(s) + rc 1 -> FAIL", j("  FAIL a\nfetch_early_test: 2 failure(s)\nrc 1\n") == "FAIL")
        check("lastline: a fail line with rc 0 -> FAIL (the line wins)", j("fetch_early_test: 3 failure(s)\nrc 0\n") == "FAIL")
        check("lastline: no GPU (rc 77) -> NOTDECIDED", j("fetch_early_test: no GPU (77)\nrc 77\n") == "NOTDECIDED")
        check("lastline: no rc line / no output -> NOTDECIDED",
              j("fetch_early_test: 0 failure(s)\n") == "NOTDECIDED" and j("") == "NOTDECIDED")
        check("lastline: a foreign GPU user during the step -> NOTDECIDED",
              j("fetch_early_test: 0 failure(s)\nrc 0\n", g={"foreign_FT": "FAIL"}) == "NOTDECIDED")
        PINS["_fe"]["sha12"] = "000000000000"
        check("lastline: the binary's sha256 is not the pin's -> NOTDECIDED", j("fetch_early_test: 0 failure(s)\nrc 0\n") == "NOTDECIDED")
        check("lastline: qsa_rows_bench done + rc 0 -> PASS; a parity FAIL -> FAIL",
              j("  parity: 40 cases, 0 differ -> bit-identical\nqsa_rows_bench: done\nrc 0\n", "_qsa") == "PASS"
              and j("  parity: 40 cases, 1 differ -> FAIL\nqsa_rows_bench: FAIL\nrc 1\n", "_qsa") == "FAIL")
        check("lastline: x8 keeps its own judge (no 'judge' key)", "judge" not in PINS["x8"])
    finally:
        PINS.clear()
        PINS.update(saved)
    # adj_tok_s through OFF = UNCHANGED (the synthetic starts of selftest_1117 in d/adj)
    NB, NX = [f"NB{i}" for i in range(4)], [f"NX{i}" for i in range(4)]
    g0 = {f"env_{t}": "PASS" for t in NB + NX}
    c0 = {"metric": "adj_tok_s", "base_tags": NB, "arm_tags": NX}
    ref = compare_speed(str(d / "adj"), g0, c0, 4)
    a1 = compare_speed(str(d / "adj"), g0, dict(c0, off_unchanged="E7B"), 4)
    a2 = compare_speed(str(d / "adj"), dict(g0, e7_E7B="FAIL"), dict(c0, off_unchanged="E7B"), 4)
    a3 = compare_speed(str(d / "adj"), dict(g0, e7_E7B="PASS"), dict(c0, off_unchanged="E7B"), 4)
    check("adj via off_unchanged: exact7 not run / FAIL -> NOT DECIDED naming OFF = UNCHANGED",
          a1["verdict"] == a2["verdict"] == "NOT DECIDED" and "OFF = UNCHANGED" in a1["why"] and "FAIL" in a2["why"], (a1, a2))
    check("adj via off_unchanged: exact7 PASS -> exactly the plain comparison", a3 == ref, (a3, ref))
    # (review) the combined contract: byte AND the admission read-back
    oc = d / "fe" / "ct"
    for t, rb, bad_ in (("RBOK", [[12, 0]], 0), ("RBBAD", [[12, 1]], 0), ("RBNONE", [[0, 0]], 0)):
        Path(oc, "lines").mkdir(parents=True, exist_ok=True)
        Path(oc, "lines", f"{t}.json").write_text(json.dumps({"fverify": rb, "fverify_bad": bad_, "reschk_bad": 0, "reschk": []}))
    gs = lambda e7, t: {"e7_E7F": e7, f"env_{t}": "PASS", f"line_{t}": "PASS", f"client_{t}": "PASS", f"start_{t}": "PASS"}
    cc = lambda t: {"contract": "byte", "e7": "E7F", "also_policy": t}
    r1 = contract_of(str(oc), gs("PASS", "RBOK"), cc("RBOK"))[0]
    r2 = contract_of(str(oc), gs("PASS", "RBBAD"), cc("RBBAD"))[0]
    r3 = contract_of(str(oc), gs("FAIL", "RBOK"), cc("RBOK"))[0]
    r4 = contract_of(str(oc), gs("PASS", "RBNONE"), cc("RBNONE"))[0]
    r5 = contract_of(str(oc), gs("PASS", "RBOK"), {"contract": "byte", "e7": "E7F"})[0]
    check("byte + also_policy (review 11-17 night): byte PASS + read-back clean -> HOLDS; a differing slot -> BROKEN; exact7 "
          "FAIL -> BROKEN; nothing read back -> NOT DECIDED; without also_policy the byte contract alone",
          (r1, r2, r3, r4, r5) == ("HOLDS", "BROKEN", "BROKEN", "NOT DECIDED", "HOLDS"), (r1, r2, r3, r4, r5))
    # arm_problems on the FE arm file
    fe = Path(GD, "arms", "FE.json")
    if not fe.exists():
        check("FE arm file present for the off_unchanged shape checks", False)
        return
    arm = load_arm(fe)
    check("FE: the arm file's shape (adj_tok_s on r24fe with its off_unchanged step)", not arm_problems(arm), arm_problems(arm))
    adj = [c for c in arm["decide"]["compare"] if c.get("metric") == "adj_tok_s"]
    check("FE: every adj_tok_s comparison names off_unchanged", adj and all(c.get("off_unchanged") for c in adj))
    b1 = copy.deepcopy(arm)
    for c in b1["decide"]["compare"]:
        c.pop("off_unchanged", None)
    check("FE without off_unchanged -> refused", any("needs off_unchanged" in x for x in arm_problems(b1)))
    b2 = copy.deepcopy(arm)
    ou = adj[0]["off_unchanged"]
    b2["arms"][steps_of(b2)[ou]["arm"]].setdefault("env", {})["STRATA_FETCH_EARLY"] = "1"
    check("FE with a new switch in the off_unchanged arm -> refused", any("needs off_unchanged" in x for x in arm_problems(b2)))
    b3 = copy.deepcopy(arm)
    steps_of(b3)[ou]["ref"] = "E7X"
    check("FE with off_unchanged not against the stored run -> refused", any("needs off_unchanged" in x for x in arm_problems(b3)))
    b5 = copy.deepcopy(arm)
    steps_of(b5)[adj[0]["base_tags"][0]]["env"] = {"STRATA_FETCH_EARLY": "1"}
    check("FE with a new switch in a base step's own env -> refused (review)", any("needs off_unchanged" in x for x in arm_problems(b5)))
    b6 = copy.deepcopy(arm)
    for c in b6["decide"]["compare"]:
        if c.get("also_policy"):
            c["also_policy"] = "E7B"
    check("FE with also_policy naming a non-serve step -> refused", any("also_policy" in x for x in arm_problems(b6)))
    check("FE: every adjusted comparison also requires its admission read-back", all(c.get("also_policy") for c in adj))
    b4 = copy.deepcopy(arm)
    b4["engine"] = "r24x11"
    check("adj_tok_s on an engine with no off_unchanged entry -> refused", any("priors are engine" in x for x in arm_problems(b4)))
    # OURS: the test binaries' folder
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        cmd_armcheck(types.SimpleNamespace(arm=str(fe)))
    ours = next((x for x in buf.getvalue().splitlines() if x.startswith("OURS ")), "")
    tb = {os.path.dirname(PINS[s["pin"]]["bin"]) for s in arm["steps"] if s["kind"] == "testbin"}
    check("FE: OURS holds the engine's folder and every test binary's folder",
          tb and all(x in ours.split() for x in tb) and ENGINES[arm["engine"]]["dir"] in ours.split(), ours)


def selftest_1117(d, check):
    """(11-17) the acceptance-adjusted metric (adj_tok_s) and its two guards, on synthetic starts in the real line formats"""
    o = d / "adj"

    def start(tag, tpw, f=1.0, wd=0.0, mix="full", runs=3):
        """a start of RUNS requests at TPW tokens per window; ms per window = (10.38 + 3.03 * tpw) * F; the mean width
        = 4.3745 + 0.832 * (tpw - 3.5118) + WD; MIX: full / none (no width lines) / short (lines miss one window)"""
        p = Path(o, "req", tag)
        p.mkdir(parents=True, exist_ok=True)
        lines = []
        for k in range(runs):
            w = 400 + 7 * k
            gen = round(tpw * w)
            msw = (10.38 + 3.03 * gen / w) * f
            width = 4.3745 + 0.832 * (gen / w - 3.5118) + wd
            lo = int(width)
            n_hi = round((width - lo) * w)
            lines.append(f"strata decode timing: {w} windows, avg T {width:.2f}, {gen / w:.2f} tokens/window, {msw:.2f} ms/window = "
                         f"adapt wait 0.01 + verify {msw - 2.4:.2f} (GPU-reach wait 8.00 + per-layer host {msw - 10.4:.2f} [plan 0.10 "
                         f"actq 0.00 jobs 0.03 CPU {msw - 10.6:.2f}] + stage 0.01) + commit/emit 0.02 + draft 2.35 + adapt join 0.00 + "
                         f"other 0.02; per layer-window: CPU experts 8.10 (10.50 entries), VRAM hits 30.00, PCIe 3.70; 24.0 swaps/window")
            lines.append(f"strata serve: prompt 137 tokens = 0 reused + 137 read in 500 ms (274.0 tok/s), {gen} generated in "
                         f"{round(msw * w)} ms (160.0 tok/s), drafts accepted {gen - w} of {2 * w}, 1 checkpoints, {w} windows, 2.00 drafts per window")
            if mix != "none":
                miss = 1 if mix == "short" and k == 0 else 0
                lines.append(f"strata serve: windows (first): T1 1 19.977ms a[1]")
                lines.append(f"strata serve: windows (mtp): T{lo} {w - 1 - n_hi - miss} 15.255ms a[37,35,77] | T{lo + 1} {n_hi} 16.480ms a[7,10,9,38]")
        (p / "engine.out").write_text("\n".join(lines) + "\n")

    def cmp(base, arm, **kw):
        return compare_speed(str(o), {f"env_{t}": "PASS" for t in base + arm}, {"metric": "adj_tok_s", "base_tags": base, "arm_tags": arm}, kw.get("m", 4))

    # the line parser (width_mix) on real lines (GBAL FB1's format) + a source name with a digit
    Path(o, "req", "PARSE").mkdir(parents=True, exist_ok=True)
    Path(o, "req", "PARSE", "engine.out").write_text(
        "strata serve: windows (mtp): T1 2 10.910ms a[2] | T2 73 13.366ms a[29,44] | T3 149 15.255ms a[37,35,77]\n"
        "strata serve: windows (lookup): T8 2 30.002ms a[0,0,0,1,1,0,0,0]\nstrata serve: windows (mtp2): T4 5 18.1ms a[1,1,1,2]\n"
        "strata serve: spec depth (lookup windows): accepted/tested 6/9\n")
    h = width_mix(str(o), "PARSE")
    check("adj (11-17): width_mix sums every width class of every source, names with digits too (and nothing else)",
          h == {1: 2, 2: 73, 3: 149, 4: 5, 8: 2}, h)
    check("adj: width_mix of a start without width lines / without an engine.out -> None",
          width_mix(str(o), "NOPE") is None)
    # 1. the null with acceptance luck: the base on a lucky draw, the arm not; the time model exact
    for i, x in enumerate((3.40, 3.64, 3.64, 3.64)):
        start(f"NB{i}", x)
    for i, x in enumerate((3.49, 3.49, 3.50, 3.47)):
        start(f"NX{i}", x)
    NB, NX = [f"NB{i}" for i in range(4)], [f"NX{i}" for i in range(4)]
    sp = cmp(NB, NX)
    check("adj: acceptance luck alone (tokens/window -2.6 %, inside the 4.45 % limit; the same time model) -> judged adjusted, "
          "WITHIN NOISE, raw shows the luck", sp.get("judged") == "adjusted" and sp["verdict"] == "WITHIN NOISE"
          and abs(sp["adjusted"]["change"]) < 0.002 and sp["raw"]["change"] < -0.01 and "raw tok/s" in sp["why"], sp.get("why"))
    # 2. a real 1 % time saving on the same luck; 2b. on matched luck
    for i, x in enumerate((3.49, 3.49, 3.50, 3.47)):
        start(f"FX{i}", x, f=0.99)
    FX = [f"FX{i}" for i in range(4)]
    sp = cmp(NB, FX)
    check("adj: a 1 % time saving under the luck -> BETTER on the adjusted time (~+1.0 %), raw tok/s beside it",
          sp["verdict"] == "BETTER" and sp.get("judged") == "adjusted" and 0.008 < sp["adjusted"]["change"] < 0.012 and "raw tok/s" in sp["why"],
          sp.get("why"))
    check("adj: ... and the implied net at the arm's own acceptance (+1.0 - 0.495 x 2.6 %) is negative -> FLAG beside the BETTER",
          sp["net"] < 0 and "FLAG: adjusted BETTER but the net is not positive" in sp["why"], (sp.get("net"), sp.get("why")))
    b_ = sp["adjusted"]
    t0 = sum(sp["starts"][t]["tpw"] for t in NB) / 4
    exp = 1000 * t0 / (sum(sp["starts"][t]["msw"] - 3.03 * (sp["starts"][t]["tpw"] - t0) for t in NB) / 4)
    check("adj: adjusted tok/s = 1000 x the base's mean tokens/window / the mean adjusted ms (slope 3.03)",
          abs(b_["base"] - exp) < 1e-9 and b_["slope"] == 3.03 and abs(b_["ref_tpw"] - t0) < 1e-12, (b_, exp))
    for i, x in enumerate((3.40, 3.64, 3.64, 3.64)):
        start(f"GX{i}", x, f=0.99)
    sp = cmp(NB, [f"GX{i}" for i in range(4)])
    check("adj: a 1 % saving at matched acceptance -> BETTER, the net positive, no FLAG",
          sp["verdict"] == "BETTER" and sp["net"] > 0 and "FLAG" not in sp["why"], sp.get("why"))
    # 3. guard 1: acceptance beyond the luck limit -> NOT DECIDED (raw from the same starts carries the luck)
    for i, x in enumerate((3.80, 3.82, 3.81, 3.79)):
        start(f"AX{i}", x, f=0.99)
    sp = cmp(NB, [f"AX{i}" for i in range(4)])
    check("adj: tokens/window +6 % (beyond 2 se of the 3.15 % luck) -> the acceptance guard trips -> NOT DECIDED (not raw's "
          "BETTER, not the adjusted BETTER), raw reported, the next step named",
          sp["verdict"] == "NOT DECIDED" and sp.get("judged") == "none" and sp["guards"]["tripped"] == ["acceptance"]
          and sp["raw"]["verdict"] == "BETTER" and sp["adjusted"]["verdict"] == "BETTER" and sp["change"] == sp["raw"]["change"]
          and "more and longer requests" in sp["why"] and "raw tok/s" in sp["why"], sp.get("why"))
    # 4. guard 2: the width mix moved at equal acceptance -> raw decides (here WITHIN NOISE while adjusted reads BETTER)
    for i, x in enumerate((3.49, 3.49, 3.50, 3.47)):
        start(f"WX{i}", x, f=0.99, wd=0.09)
    sp = cmp(NB, [f"WX{i}" for i in range(4)])
    check("adj: the mean width +2 % at equal acceptance -> the window-width guard trips -> JUDGED ON RAW: verdict, change, "
          "noise and means are raw's (WITHIN NOISE), not the adjusted BETTER; no net FLAG on a raw judgment",
          sp.get("judged") == "raw" and sp["guards"]["tripped"] == ["window-width"] and sp["adjusted"]["verdict"] == "BETTER"
          and sp["verdict"] == sp["raw"]["verdict"] == "WITHIN NOISE" and sp["change"] == sp["raw"]["change"]
          and sp["noise"] == sp["raw"]["noise"] and sp["base_mean"] == sp["raw"]["base"] and sp["arm_mean"] == sp["raw"]["arm"]
          and "FLAG" not in sp["why"],
          sp.get("why"))
    for i, x in enumerate((3.49, 3.49, 3.50, 3.47)):
        start(f"WY{i}", x, f=0.99, wd=0.005)
    sp = cmp(NB, [f"WY{i}" for i in range(4)])
    check("adj: a width change inside the limit (+0.1 %) leaves the adjusted judgment", sp.get("judged") == "adjusted", sp.get("why"))
    # 5. / 6. the width mix not checkable -> raw decides
    start("MX0", 3.49, f=0.99, mix="none")
    start("MX1", 3.49, f=0.99, mix="short")
    sp = cmp(NB, ["MX0", "FX1", "FX2", "FX3"])
    check("adj: an arm start without width lines -> NOT CHECKABLE -> JUDGED ON RAW (raw's verdict and numbers)",
          sp.get("judged") == "raw" and "NOT CHECKABLE" in sp["why"] and "MX0 (no 'windows (src)' line" in sp["why"]
          and sp["verdict"] == sp["raw"]["verdict"] and sp["noise"] == sp["raw"]["noise"], sp.get("why"))
    sp = cmp(["MX1", "NB1", "NB2", "NB3"], FX)
    check("adj: width lines that miss a window -> NOT CHECKABLE -> JUDGED ON RAW", sp.get("judged") == "raw"
          and "cover 1220 of 1221 windows" in sp["why"], sp.get("why"))
    # 7. / 8. starts: too few, a failed start left out
    sp = cmp(NB[:3], FX)
    check("adj: 3 base starts with min_starts 4 -> NOT DECIDED", sp["verdict"] == "NOT DECIDED" and "3 base / 4 arm" in sp["why"], sp.get("why"))
    g_ = {f"env_{t}": "PASS" for t in NB + FX}
    g_["swap_FX0"] = "FAIL"
    sp = compare_speed(str(o), g_, {"metric": "adj_tok_s", "base_tags": NB, "arm_tags": FX}, 3)
    check("adj: a failed start is left out and named; 4 v 3 decides at min_starts 3", sp["n"] == (4, 3) and "FX0 (swap_FX0 FAIL)" in sp["why"], sp.get("why"))
    # 9. the noise rules: no luck spread, a 0.2 % saving
    for i in range(4):
        start(f"EB{i}", 3.50)
        start(f"SX{i}", 3.50, f=0.998)
    sp = cmp([f"EB{i}" for i in range(4)], [f"SX{i}" for i in range(4)])
    se2 = 2 * 0.0029 * 0.5 ** 0.5
    check("adj: no spread, a 0.2 % saving -> WITHIN NOISE: the adjusted noise = 2 se of the 0.29 % residual (0.41 % at 4 v 4), "
          "the raw noise = its 1.6 % floor", sp["verdict"] == "WITHIN NOISE" and abs(sp["adjusted"]["noise"] - se2) < 1e-6
          and sp["raw"]["noise"] == 0.016, (sp["adjusted"]["noise"], sp["raw"]["noise"], sp.get("why")))
    # 10. arm_problems: where adj_tok_s's priors hold
    gb = {k: v for k, v in load_arm(Path(GD, "arms", "GBAL.json")).items() if k != "_path"}
    ok_ = copy.deepcopy(gb)
    for c_ in ok_["decide"]["compare"]:
        c_["metric"] = "adj_tok_s"
    bad_ = copy.deepcopy(ok_)
    next(s for s in bad_["steps"] if s["tag"] == "FB1")["groups"] = ["B", "C"]
    next(s for s in bad_["steps"] if s["tag"] == "FB2")["pin_share"] = "0.40"
    next(s for s in bad_["steps"] if s["tag"] == "FB3")["set"] = "fallback"
    next(s for s in bad_["steps"] if s["tag"] == "FB4")["client"] = "corpus"
    b_ = arm_problems(bad_)
    check("arm_problems (11-17): adj_tok_s on GBAL's free steps (engine r24diag2, main, share free, group A) is fine; a base "
          "step without group A, one pinned, one on another set, one on the corpus client are problems",
          not arm_problems(ok_) and all(any(f"set main, the confirm client ({t} is not)" in x for x in b_) for t in ("FB1", "FB2", "FB3", "FB4")), (arm_problems(ok_), b_))
    check("arm_problems (11-17): adj_tok_s on another engine is a problem (the priors are r24diag2's)",
          any("priors are engine r24diag2's" in x for x in arm_problems(dict(ok_, engine="daily"))))
    check("arm_problems (11-17): the metric list names adj_tok_s", any("adj_tok_s" in x for x in arm_problems(
        dict(ok_, decide=dict(ok_["decide"], compare=[dict(ok_["decide"]["compare"][0], metric="nope")])))))


# ================================================================================================ main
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
    sub("armcheck", "arm")
    p = sub("configs", "arm", "cf")
    p.add_argument("--out", required=True)
    p.add_argument("--log-dir", required=True)
    p.add_argument("--check", action="store_true")
    p = sub("plan", "arm", "tsv")
    p.add_argument("--out", required=True)
    p.add_argument("--cf", required=True)
    sub("when", "arm", "tag")
    sub("readykeys", "arm")
    p = sub("envchk", "config")
    p.add_argument("--sha", required=True)
    p = sub("lines", "arm", "tag", "config", "englog")
    p.add_argument("--engine-out")
    p.add_argument("--server-log", action="append")
    p.add_argument("--facts")
    p = sub("samework", "out", "ref", "tag")
    p.add_argument("--ref-out")
    p.add_argument("--subset", action="store_true")
    p = sub("pingate", "pin", "out")
    p.add_argument("--step")
    sub("gapdir", "gap")
    sub("worst", "arm")
    p = sub("corpusplan", "arm", "which", "out")
    sub("pininfo", "pin")
    p = sub("decide", "arm", "out")
    p.add_argument("--quiet", action="store_true")
    p = sub("speedcheck", "arm", "out", "name")
    sub("e7gate", "out")
    p = sub("recinfo", "rec", "json")
    sub("rules", "arm", "file")
    sub("estimate", "arm")
    p = sub("sqgate", "decision")
    p.add_argument("--rc", type=int, required=True)
    sub("synth", "config")
    sp.add_parser("selftest").add_argument("dir", nargs="?", default=f"{GD}/scratch/selftest")
    a = ap.parse_args()
    if a.cmd == "selftest":
        return selftest(a.dir)
    return {"armcheck": cmd_armcheck, "configs": cmd_configs, "plan": cmd_plan, "when": cmd_when, "readykeys": cmd_readykeys,
            "envchk": cmd_envchk, "lines": cmd_lines, "samework": cmd_samework, "decide": cmd_decide,
            "speedcheck": cmd_speedcheck, "e7gate": cmd_e7gate, "recinfo": cmd_recinfo, "rules": cmd_rules,
            "estimate": cmd_estimate, "sqgate": cmd_sqgate, "synth": cmd_synth, "pingate": cmd_pingate, "pininfo": cmd_pininfo, "gapdir": cmd_gapdir, "worst": cmd_worst,
            "corpusplan": cmd_corpusplan}[a.cmd](a)


if __name__ == "__main__":
    sys.exit(main())
