#!/usr/bin/env python3
"""repro_rules.py - r23 (written 2026-11-11 at the desk, NOT RUN on gap data; only its selftest ran, on stored and synthetic
data): THE REPRO GAP - DESIGN B (results/r23/port-0213/REPRO-1111.txt section 7). Karl 11-11, verbatim: "Gap: design B,
low priority, when convenient (it confirms the explanation, including the lookup-drafter suspect). Not A." And: "Don't pin
anything on the daily; keep it adaptive." His rule: "the test form must repeat exactly (exact7, long40), and served-mode
differences must stay rounding-level / distribution-preserving ... Identical outputs on the live 8080 are NOT required."
So this gap ONLY CONFIRMS (or not) the desk explanation of why seeded outputs did not repeat across fresh starts of the
served form - cause 1 the per-start PCIe share (PcieAuto, from wall-clock pool timing), cause 3 the prompt-lookup drafter's
timing-based window policy (DraftPolicy). It changes nothing: no pin, no served config; 8080 stays the daily (adaptive);
the verdict is a report to Karl. The driver: work/r23/repro-gap/gap-repro1111.sh (started by repro-start.sh); the configs:
make_configs_repro.py; the client: work/r23/confirm-0213/confirm_client.py, run unchanged (the confirmation's, reviewed
11-10). Written down BEFORE any run; the driver freezes this text (and the sha256 of every file the gap runs or reads) into
the gap's rules.txt before the gap opens; `decide` flags a file that changed after the freeze.

THE STEPS (fresh test servers - bringup/lib/with_server.sh, 127.0.0.1:8081, PAID_SEARCH_KIND=test - on the daily's engine
engine-r23afetch 153ce47d3ef0; configs by make_configs_repro.py = the baseline gate's B.json (the daily's test form) +
STRATA_DEBUG=1 (server-side raw ids) + exactly the step's keys; STRATA_DECODE_TIMING is set nowhere):
  B1  D    the daily as served (= the switch gap's C2 arm B-dbg.json): the start-up PCIe probe and PcieAuto, the lookup
           drafter, the adaptive tier, STRATA_ADAPT_FETCH=2
  B2  DP   D + --pcie-frac 0.40 (the share fixed at what 75 of 95 daily starts settle on: no probe, no PcieAuto) - cause 1 out
  B3  DPS  DP + --suffix-draft 0 (no prompt-lookup windows) - the cause-3 candidate out
  B4  DPX  DPS + --adapt-swaps 0 + STRATA_IQ_MT_MIN=1 (upstream's repeatable set, served: the adaptive tier off, which also
           turns STRATA_ADAPT_FETCH off; the CPU's one-token experts on the multi-token kernel)
  ORDER (Design B, REPRO-1111 section 7: "D -> DP -> DPS -> (only if DPS does not repeat) DPX"): B1, B2 and B3 run
  whatever B1 / B2 read - a B1 that REPEATS is "repeated on this draw" (REPRO-1111 lines 319-321: "still run DP"), and DPS
  runs after a DP that repeats too; B4 runs ONLY when a B3 like pair differed (some B3 request reads DOES NOT REPEAT); a B3
  that REPEATS, reads NOT DECIDED, differs only between unlike starts, or did not run -> B4 NOT RUN (named). Each step = 3
  fresh starts, back to back (tags D1 D2 D3, DP1 DP2 DP3, DPS1 DPS2 DPS3, DPX1 DPX2 DPX3); B1 adds ONE 4th start D4 when its
  3 clean starts drew 3 different schedules (no two that could be like starts; the design's "if the 3 starts split three
  ways, add a 4th start"). No replacement start for a left-out one. The gap also stops (no further step; an addition to the
  design) when 2 or more starts of one step FAILED their evidence checks (env / fenv / args / line / fatal): the next
  steps' starts would fail alike.

THE REQUESTS (plan.json, made before the gap from the confirmation's stored plan results/r23/port-0213/confirm/plan.json):
  think-s1, code-s1, R1-s1, R4-s1, in this order on every start - the confirmation's bodies byte for byte: each body is
  rebuilt now by confirm0213_rules.build_bodies (C2's c2_client.py / abrun.py's own code, no nonce, the stored seed) and
  must have the stored sha256 and byte count and pass confirm0213_rules.body_problems (the standard sampling T 1.0 / 0.95 /
  20 / min-p 0.05, the seed, streamed, no nonce, no logprobs / strata_web), else the plan fails and the gap does not open.
  confirm_client.py rebuilds them at every start and sends a request only when its sha256 is the plan's:
    think-s1  C2's think-s1 (seed 7100001, 1536, thinking on, its continuation) - first on the fresh server
    code-s1   C2's code-s1 (7100001, 512, thinking off)
    R1-s1     abrun's R1-verify20k (~24K, effort xhigh, 4096, its continuation, 7400001) - the first long request
    R4-s1     abrun's R4-agent33k (~33K, the 2 LDR tools, medium, 2048, 7400001) - read where R1-s1 repeated
  (the confirmation's W3-s1 and R4-s2 are dropped, as designed.)

EVERY START'S GATES (TAG = the start): env_TAG (port0211_rules.py envcheck --ngpu 2 --pins: the engine's env = the config's,
  no pin behind it, two GPUs, its parent the config's server.py), fenv_TAG (switch_rules.py armenv --arm B: one engine of
  153ce47d3ef0, STRATA_ADAPT_FETCH / STRATA_DEBUG as configured in the engine and its server.py, the parent names the
  config), args_TAG (`argcheck`: exactly one engine of the config's exe, its argv = [exe, "--serve", *the config's args],
  and the flags --pcie-frac / --suffix-draft / --adapt-swaps / --lookup-chain / --pipeline-windows in it exactly the
  step's: D none; DP --pcie-frac 0.40; DPS + --suffix-draft 0; DPX + --adapt-swaps 0), line_TAG (`startline` on the
  start's engine-log slice, plus its engine.out for the request lines: one "engine started:" line whose command line is the
  config's; D / DP / DPS: the "STRATA_ADAPT_FETCH=2:" start line and no "is off" line; DPX: "STRATA_ADAPT_FETCH is off (the
  adaptive tier is off)", no "=2:" line and no "fetch: N admissions" line; DP / DPS / DPX: no "PCIe probe" line and no
  "PCIe share:" line (the share fixed); DPS / DPX: no "suffix drafts: N windows" line with N > 0), fatal_TAG (a fatal GPU
  error / stall / engine restart / non-finite line), foreign_TAG (another GPU user before or during the start), void_TAG
  (the run left its server or an engine behind), swap_TAG (THE SWAP RULE: an engine of this gap with VmSwap > 0), rc_TAG
  (the client chain did not end rc 0: a request failed, had no raw ids or no engine stats line, or a body was refused),
  timeout_TAG (past the start's limit). A FAIL of any of them LEAVES THE START OUT (not clean), named in the decision; env /
  fenv / args / line / fatal FAILs are also FLAGs. A request on a clean start is USABLE when it answered (finish stop /
  length / tool_calls, no error) with its raw ids and its slice holds >= 1 engine run, none cancelled.

THE SHARE SCHEDULE of a start (from its engine.out = the engine log from the start's offset; each share line placed by its
  byte offset into the request whose engine-log range holds it, and into that request's engine run = the stats lines before
  it there): the expert-cache slot count ("expert cache N slots"), the start-up probe's share ("PCIe probe: ... -> pcie_frac
  F"; none on DP / DPS / DPX) and the share changes in order ("PCIe share: the CPU pool takes T us per missed expert ... ->
  pcie_frac F (was W"), each as (request, engine run, W -> F). Two starts are ON ONE SCHEDULE when these are equal. A
  schedule with a share line this parser does not read, or one outside every request, is UNTIMED: two starts on it are
  never compared as like starts. THE CHANGE WINDOW: the engine prints neither the window of a change nor an update that
  keeps the share. PcieAuto (generate.cpp:2374-2407 at f381bfdf5) updates after 48 decode windows of the start, then after
  each further 96 (at most 3 updates; an update needs >= 300 missed experts, else it comes later), counting every decode
  window of every engine run since the start; so the i-th printed change (i = 0, 1, 2) cannot come before decode window
  48 + 96 i. Each window emits >= 1 token, so in the request q that holds the start's first change in q (in engine run L,
  after W0 decode windows of the earlier requests and Wl of q's earlier runs, Gl tokens generated in them) every token of
  q's ids below THE CHANGE BOUND = Gl + max(0, 48 + 96 i - W0 - Wl) came before that change on every start, whichever update
  it was. This holds for 1, 2 or 3 changes alike (the first change in q bounds the later ones).

THE READING OF ONE REQUEST q on a step (U = its usable starts; LIKE STARTS = two starts of U on one schedule, not untimed,
  whose earlier requests in the order above all have identical ids; ids = (prompt tokens, the generated ids - the
  continuation's included - from server.py's raw-ids line); work = per engine run (generated, windows, drafts, accepted,
  fetch admissions, hits / lookups, suffix windows / accepted / drafts)). Two like starts whose ids differ in q count as a
  like pair that DIFFERED when q holds no share change of their schedule, or when the first differing position is below
  the change bound (the smaller of the two starts'); at or above it the pair is NOT DECIDED ("the window of the change is
  not printed"). Pairs that are not like and differ are of a kind: SHARE (two share schedules at one slot count), SLOT
  COUNT (two slot counts), HISTORY (one schedule, an earlier request differed), UNTIMED.
    REPEATS                   >= 3 usable starts, all ids identical AND all work identical (as designed)
    IDS REPEAT, WORK DIFFERS  >= 3 usable starts, all ids identical, the work differs (the pair and the fields named)
    DOES NOT REPEAT           a like pair differed (the pair, its schedule and the first differing position named)
    REPEATS WITHIN THE SHARE / THE SLOT COUNT / THE HISTORY (or two or three of them, "... AND ...")
                              not all identical, no like pair differed or is undecided, >= 1 like pair is identical, and every
                              differing pair is of those kinds
    NOT DECIDED               otherwise: fewer than 2 usable starts; 2 identical (3 needed); a like pair differing at or above
                              its change bound; an untimed schedule; no like pair (different schedules, an earlier request
                              differed) - named

THE STEP VERDICT (verdict.txt, one line a step):
    REPEATS           3 or more starts of the step ran, all clean, none skipped, and every request REPEATS on them (ids and
                      work)
    DOES NOT REPEAT   some request has >= 2 usable starts whose ids differ: the form did not repeat across fresh starts.
                      Its pattern: SHORT ALSO (think-s1 or code-s1 reads DOES NOT REPEAT); SHORT ONLY (R1-s1 or R4-s1 reads
                      DOES NOT REPEAT and think-s1 and code-s1 both repeat their ids - REPEATS, REPEATS WITHIN ..., or IDS
                      REPEAT, WORK DIFFERS - none NOT DECIDED); LONG, THE SHORT ONES NOT DECIDED (a long one DOES NOT REPEAT,
                      a short one NOT DECIDED); when no request reads DOES NOT REPEAT: SHARE-DEPENDENT (a SHARE-kind
                      difference), SLOT COUNT ONLY, CHANGE WINDOW NOT PRINTED, or NO LIKE PAIR DIFFERS
    NOT DECIDED       otherwise (what is missing named: left-out / skipped starts, too few usable ones); pattern IDS
                      REPEAT, WORK DIFFERS when the step is complete and every request's ids repeat but some work differs;
                      ALWAYS when a kernel error stopped the gap (the readings then INFO)
    NOT RUN           no start of the step ran (why: B4's rule, a stop, the deadline)
  (`step`'s exit for the driver: 13 -> no further step (>= 2 evidence FAILs in the step); 12 (B1 only) -> the 4th start D4,
  then read again; 14 a like pair differed (some request DOES NOT REPEAT); 0 REPEATS; 10 DOES NOT REPEAT without a like
  pair that differed; 11 NOT DECIDED. After B1 and B2 the next step runs on every exit but 13; after B3, B4 runs only on 14.)
  A FLAG names any step whose clean starts got different expert-cache slot counts (outputs differ by design between them),
  in decision.txt and as an extra line of verdict.txt.

THE PREDICTIONS (REPRO-1111 section 7, written before the gap; each HOLDS / FAILS / NOT TESTED; information):
  P1 (B1)  think-s1 and code-s1 REPEAT WITHIN THE SHARE (REPEATS and the other REPEATS WITHIN readings also hold; FAILS
           when one reads DOES NOT REPEAT)
  P2 (B1)  on a D start on a stored schedule its think-s1 / code-s1 ids equal the stored ones of that schedule:
           0.55 -> 0.40 = class 1 (think-s1: C2 B1 and B2 and the confirmation's B4; code-s1: the confirmation's B4 - C2's
           code-s1 ran after think-s2), 0.55 -> 0.45 = class 2 (the confirmation's B5) - the stored starts of the daily's
           binary, read with this file's own parser; a pair that differs at or above its change bound is "not compared";
           NOT TESTED when no comparison is left
  P3 (B1)  R1-s1 DOES NOT REPEAT (FAILS when it REPEATS, outright or within the share / slot count / history)
  P4 (B2)  think-s1 and code-s1 REPEAT (FAILS when one reads DOES NOT REPEAT)
  P5 (B2)  ... as a class of their own: DP's think-s1 is not the stored class-1 think-s1 (the 0.55 opening windows are gone)
  P6 (B2)  R1-s1 most likely still DOES NOT REPEAT
  P7 (B3)  all 4 REPEAT (FAILS when a B3 request reads DOES NOT REPEAT)
THE EXPLANATION (verdict.txt's fifth line):
  cause 1 (the per-start PCIe share):
    NOT CONFIRMED - B1 REPEATS though its starts drew two share schedules at one slot count; or one of B2's short requests
      DOES NOT REPEAT
    CONFIRMED - B2's think-s1 and code-s1 REPEAT, on B1 one of them REPEATS WITHIN THE SHARE with a SHARE-kind split (two
      share schedules at one slot count) and neither reads DOES NOT REPEAT
    NOT EXERCISED - B1 REPEATS on one share schedule ("repeated on this draw"; B2's short readings named)
    SUPPORTED - B2's short requests REPEAT (or their ids do, the work differing), B1 did not split them by share schedule
    NOT TESTED otherwise
  cause 3 (the lookup drafter):
    NOT SEEN - B2 REPEATS (its long requests too, against the stored 0 of 5; B3's reading named)
    CONFIRMED - B3 REPEATS (ids and work) and R1-s1 or R4-s1 DOES NOT REPEAT on B2: the lookup drafter is involved
      (--suffix-draft 0 removes it entirely, so this does not single out its timing-based window policy)
    SUPPORTED - B3 REPEATS, B2's long ones not decided; or B3's ids repeat on all 4 and its work differs (named)
    NOT CONFIRMED - R1-s1 or R4-s1 DOES NOT REPEAT on B3
    NOT TESTED otherwise
  step B4 (only when it ran): REPEATS and some B3 request read DOES NOT REPEAT -> "REPEATS where B3 did not: the adaptive
    tier / the CPU one-token kernel choice is involved - narrow at the desk"; REPEATS otherwise -> "REPEATS (B3 <verdict>:
    not comparable)"; some B4 request DOES NOT REPEAT -> "an unknown timing source in the served path (the CLI exact7 form
    repeats): a desk hunt"; otherwise its verdict "without a like pair that differed: not a timing finding"
  always: "nothing changes on the daily (Karl 11-11: keep it adaptive; identical outputs on the live 8080 are not required)"
SPEED (INFO, 3 starts, not a verdict): decode tok/s per request and start (the engine's "N generated in X ms").
STOPS: a kernel error (kfail / kstop in gates.txt, or kcheck_after FAIL) -> every step that ran NOT DECIDED (stopped: a
  kernel error), its readings INFO; the priority rule -> decided on what ran, the stop a FLAG, the later steps NOT RUN.

Subcommands (the driver calls them; Python: .venv/bin/python -I -B, nice 19):
  plan OUT                                  the request plan (the stored bodies rebuilt and checked by sha256)
  argcheck EXE CONFIG --arm A [--mock-env F] [--gate --gates]    the engine's argv
  startline ENGLOG --arm A --config C [--engine-out F] [--gate --gates]   the step's start lines
  sched STARTDIR                            one start's share schedule (INFO)
  step OUTDIR --step B1|B2|B3|B4            the step verdict now (exit 0 / 10 / 11 / 12 / 13 / 14; a step_ line in gates.txt)
  rules OUT                                 the frozen rules (this text + the files' sha256)
  decide OUTDIR [--quiet]                   verdict.txt, decision.txt / .json, result-line.txt
  synth OUTDIR --tag T                      (the mock's stub client) a synthetic start in the real formats
  selftest SCRATCH                          stored and synthetic data (no GPU, no engine, no port)
"""
from __future__ import annotations

import argparse
import hashlib
import importlib.util
import json
import os
import random
import re
import shutil
import sys
import time
from pathlib import Path

sys.dont_write_bytecode = True

WS = Path("/home/USER/ai-speed-testing/strata-compare")
RD = WS / "work/r23/repro-gap"
SCRATCH = RD / "scratch"
CD = WS / "work/r23/confirm-0213"
CRP = CD / "confirm0213_rules.py"
CONF = WS / "results/r23/port-0213/confirm"
CPLAN = CONF / "plan.json"
SWO = WS / "results/r23/port-0213/switch-gap"
GATE = WS / "results/r23/port-0213/gate"
MKP = RD / "make_configs_repro.py"
SWR = WS / "work/r23/switch-gap/switch_rules.py"
B_SHA = "153ce47d3ef0"
ORDER = ("think-s1", "code-s1", "R1-s1", "R4-s1")
SHORT, LONGQ = ("think-s1", "code-s1"), ("R1-s1", "R4-s1")
STEPS = (("B1", "D"), ("B2", "DP"), ("B3", "DPS"), ("B4", "DPX"))
ARM_OF = dict(STEPS)
STEP_OF = {a: s for s, a in STEPS}
DESC = {"D": "the daily as served", "DP": "D + --pcie-frac 0.40", "DPS": "D + --pcie-frac 0.40 --suffix-draft 0",
        "DPX": "D + --pcie-frac 0.40 --suffix-draft 0 --adapt-swaps 0 + STRATA_IQ_MT_MIN=1"}
N_START = 3
EXTRA = {"D": 1}
TAG_RE = re.compile(r"^(DPX|DPS|DP|D)([1-9])$")
TAGS = tuple(f"{a}{i}" for _, a in STEPS for i in range(1, N_START + 1 + EXTRA.get(a, 0)))
START_FAIL = ("env", "fenv", "args", "line", "fatal")
START_VOID = ("foreign", "void", "swap", "rc", "timeout")
STOP_KEYS = ("kstop", "kfail")
OK_FINISH = ("stop", "length", "tool_calls")
STEP_FLAGS = ("--pcie-frac", "--suffix-draft", "--adapt-swaps", "--lookup-chain", "--pipeline-windows")
UPDATE0, UPDATE_STEP = 48, 96   # PcieAuto (generate.cpp:2374-2407 at f381bfdf5): updates after 48, then each further 96 windows
NOCHANGE = "nothing changes on the daily (Karl 11-11: keep it adaptive; identical outputs on the live 8080 are not required)"
# engine-log lines (bytes: the client's offsets are byte offsets)
RB_STATS = re.compile(rb"strata serve: prompt \d+ tokens = ")
RB_SHARE = re.compile(rb"strata serve: PCIe share: the CPU pool takes (\d+) us per missed expert \(([\d.]+) GB/s of expert "
                      rb"bytes\), the link ([\d.]+) GB/s -> pcie_frac ([\d.]+) \(was ([\d.]+);")
RB_SHARE_ANY = re.compile(rb"PCIe share: (?:the CPU pool takes|stage \d+)")
RB_PROBE = re.compile(rb"strata generate: PCIe probe: ([\d.]+) GB/s host->device \(best of [^)\n]*\) -> pcie_frac ([\d.]+)")
RB_PROBE_ANY = re.compile(rb"PCIe probe")
RB_SLOTS = re.compile(rb"strata generate: expert cache (\d+) slots")
R_SFX = re.compile(r"strata serve: suffix drafts: (\d+) windows, (\d+) of (\d+) drafts accepted")
R_FETCH_ON = re.compile(r"^strata serve: STRATA_ADAPT_FETCH=2: the PCIe share takes", re.M)
R_FETCH_OFF = re.compile(r"^strata serve: STRATA_ADAPT_FETCH is off \(([^)\n]*)\)", re.M)
R_ADM = re.compile(r"strata serve: fetch: \d+ admissions in \d+ windows")
R_STARTED = re.compile(r"^\[strata\] \d{4}-\d\d-\d\d \d\d:\d\d:\d\d engine started: (.*)$", re.M)
# the stored starts the predictions compare with (the daily's binary 153ce47d3ef0; read with this file's parser)
REFS = (("conf-B1", CONF / "req/B1", "rec.jsonl", SHORT), ("conf-B4", CONF / "req/B4", "rec.jsonl", SHORT),
        ("conf-B5", CONF / "req/B5", "rec.jsonl", SHORT), ("C2-B1", SWO / "c2/B1", "c2.jsonl", ("think-s1",)),
        ("C2-B2", SWO / "c2/B2", "c2.jsonl", ("think-s1",)))
CLASS1_REF = "conf-B4"            # its schedule = class 1 (0.55 -> 0.40)
_AB = Path("/home/USER/ai-speed-testing/basalt-ab/scripts")
RULE_FILES = [RD / "gap-repro1111.sh", RD / "repro_rules.py", RD / "make_configs_repro.py", RD / "repro-start.sh",
              CD / "confirm_client.py", CRP, WS / "work/r23/switch-gap/c2_client.py", SWR, WS / "work/r23/port0211_rules.py",
              WS / "work/r22/g17_rules.py", WS / "work/r23/afetch-gap/afetch_rules.py", WS / "work/r23/sampled-qwen/sq.py",
              _AB / "abrun.py", _AB / "workloads.json", WS / "prompts/agentturn.json", SWO / "c2/plan.json", CPLAN,
              WS / "bringup/lib/with_server.sh", WS / "bringup/lib/srv.sh", WS / "bringup/lib/kcheck.sh",
              WS / "bringup/lib/env.sh", WS / "bringup/lib/guard.py", WS / "work/r22/port_gap4.sh", WS / "scripts/stopmon.sh",
              WS / "scripts/monitor.py", WS / "scripts/evict.py", GATE / "configs/B.json", WS / "configs/P028x.json",
              SWO / "configs/B-dbg.json", CONF / "configs/B.json", WS / "strata-r22p028x/serve/server.py",
              WS / "engine-r23afetch/SOURCE"] + [d / f for _, d, rf, _ in REFS for f in (rf, "engine.out")]
_M = {}


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def cr():
    if "cr" not in _M:
        _M["cr"] = load("confirm0213_rules_rp", CRP)
    return _M["cr"]


def mk():
    if "mk" not in _M:
        _M["mk"] = load("make_configs_repro_rp", MKP)
    return _M["mk"]


def sha(p, n=None):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 22), b""):
            h.update(b)
    return h.hexdigest()[:n] if n else h.hexdigest()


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
            g[k] = (s, re.sub(r" \[rp \d\d-\d\d \d\d:\d\d\]$", "", det))   # the last line of a gate counts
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


def step_tags(st):
    a = ARM_OF[st]
    return tuple(t for t in TAGS if arm_of(t) == a)


# ================================================================================================ the plan
def make_plan(work):
    """(plan, [problem]): the confirmation's stored think-s1 / code-s1 / R1-s1 / R4-s1, the bodies rebuilt now"""
    c = cr()
    stored = json.loads(CPLAN.read_text())
    by = {r["name"]: r for r in stored.get("requests", [])}
    bad = []
    if stored.get("fields") != c.STANDARD:
        bad.append(f"the stored plan's fields {stored.get('fields')} are not the standard sampling")
    bodies = c.build_bodies(work, ORDER)
    reqs = []
    for n in ORDER:
        r, b = by.get(n), bodies.get(n)
        if r is None or b is None:
            bad.append(f"{n}: not in the stored plan / not built")
            continue
        if c.body_sha(b) != r.get("body_sha"):
            bad.append(f"{n}: the rebuilt body's sha256 is not the stored one")
        if len(json.dumps(b)) != r.get("body_bytes"):
            bad.append(f"{n}: the rebuilt body has {len(json.dumps(b))} bytes, the stored one {r.get('body_bytes')}")
        bad += c.body_problems(n, b, r.get("seed"))
        reqs.append(dict(r))
    plan = {"plan": "repro1111", "date": time.strftime("%Y-%m-%d"), "fields": dict(c.STANDARD), "main": list(ORDER),
            "fallback": [], "requests": reqs, "from": str(CPLAN), "from_sha256": sha(CPLAN)}
    return plan, bad


def cmd_plan(a):
    work = Path(a.out).parent / "plan-work"
    try:
        p, bad = make_plan(work)
    except Exception as e:  # noqa: BLE001
        p, bad = None, [f"the bodies could not be built: {type(e).__name__}: {e}"[:300]]
    shutil.rmtree(work, ignore_errors=True)
    if p is not None and not bad:
        Path(a.out).write_text(json.dumps(p, indent=1) + "\n")
        line = (f"PLAN OK: {len(ORDER)} seeded requests ({', '.join(f'{r['name']} {r['max_tokens']} seed {r['seed']}' for r in p['requests'])}), "
                f"the confirmation's bodies byte for byte (sha256 and bytes), the standard sampling, no nonce; plan sha {sha(a.out, 12)}")
    else:
        line = "PLAN FAILED: " + "; ".join(bad)
    print(line)
    gate(a, "FAIL" if bad else "PASS", line[:300])
    return 1 if bad else 0


# ================================================================================================ the engine log
def parse_runs(text):
    """confirm0213_rules.parse_runs (one run per stats line, its fetch / hit / CUDA1 lines) + its suffix-drafter line"""
    runs = cr().parse_runs(text)
    k = -1
    for line in text.splitlines():
        if cr().R_PROMPT.search(line):
            k += 1
            continue
        m = R_SFX.search(line)
        if m and 0 <= k < len(runs):
            runs[k]["sfx"] = tuple(int(x) for x in m.groups())
    return runs


def schedule(eng, recs):
    """the start's share schedule (see THE SHARE SCHEDULE): {key, timed, changes, probe, slots, desc}"""
    pr, sl = RB_PROBE.search(eng), RB_SLOTS.search(eng)
    n_any = len(RB_SHARE_ANY.findall(eng))
    ch, outside = [], 0
    for m in RB_SHARE.finditer(eng):
        o = m.start()
        r = next((r for r in recs if r.get("eng_off") and r["eng_off"][0] <= o < r["eng_off"][1]), None)
        if r is None:
            outside += 1
            ch.append({"req": None, "leg": None, "was": m.group(5).decode(), "new": m.group(4).decode(), "us": int(m.group(1))})
            continue
        leg = len(RB_STATS.findall(eng[r["eng_off"][0]:o]))
        ch.append({"req": r.get("name"), "leg": leg, "was": m.group(5).decode(), "new": m.group(4).decode(), "us": int(m.group(1)),
                   "gbps": float(m.group(2)), "link": float(m.group(3))})
    slots = int(sl.group(1)) if sl else None
    probe = pr.group(2).decode() if pr else None
    key = (slots, probe, tuple((c["req"], c["leg"], c["was"], c["new"]) for c in ch))
    timed = n_any == len(ch) and outside == 0
    why = "" if timed else "a share line outside every request" if outside else f"{n_any - len(ch)} share line(s) of another form"
    parts = [f"slots {slots}", f"probe {pr.group(1).decode()} GB/s -> {probe}" if pr else "no probe"]
    parts += [f"{c['req']}#{c['leg']}: {c['was']} -> {c['new']} ({c['us']} us)" for c in ch] or ["no share change"]
    return {"key": key, "timed": timed, "untimed_why": why, "changes": ch, "probe": probe, "slots": slots,
            "desc": ", ".join(parts) + ("" if timed else f" [UNTIMED: {why}]")}


def short_sched(s):
    if s is None:
        return "?"
    ch = " ".join(f"{c['was']}->{c['new']}" for c in s["changes"])
    return (f"{s['probe'] or 'fixed'}{' ' + ch if ch else ''}" if s["probe"] or ch else "fixed") + ("" if s["timed"] else " (untimed)") \
        + ("" if s["slots"] == 4585 else f" [{s['slots']} slots]")


def load_dir(d, recfile="rec.jsonl"):
    """{"recs", "runs", "why", "sched"} of one start's folder (its records, engine.out, the slices by eng_off)"""
    d = Path(d)
    recs_l = read_jsonl(d / recfile)
    recs = {r.get("name"): r for r in recs_l}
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
    return {"recs": recs, "runs": runs, "why": why, "sched": schedule(eng, recs_l)}


class Gap:
    """everything the readings need from OUTDIR: gates, the starts that ran and are clean, their usable requests"""
    def __init__(self, o, tags=TAGS):
        self.o = Path(o)
        self.g = read_gates(o)
        self.ran = [t for t in tags if (self.o / "req" / t).is_dir() or gs(self.g, f"start_{t}")]
        self.st = {t: load_dir(self.o / "req" / t) for t in self.ran}
        self.fails, self.voids, self.clean = {}, {}, []
        for t in self.ran:
            f = [f"{k}_{t}" for k in START_FAIL if gs(self.g, f"{k}_{t}") == "FAIL"]
            v = [f"{k}_{t}" for k in START_VOID if gs(self.g, f"{k}_{t}") == "FAIL"]
            if not gs(self.g, f"env_{t}"):
                v.append(f"env_{t} (not written: the chain never checked the engine)")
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
        return tuple((x["gen"], x["win"], x["dr"], x["acc"], x.get("adm"), x.get("hits"), x.get("look"), x.get("sfx"))
                     for x in self.st[t]["runs"][q])

    def sched(self, t):
        return self.st[t]["sched"] if t in self.st else None


def first_diff(a, b):
    if a[0] != b[0]:
        return f"prompt tokens {a[0]} vs {b[0]}"
    k = next((i for i, (x, y) in enumerate(zip(a[1], b[1])) if x != y), min(len(a[1]), len(b[1])))
    return f"ids differ from position {k} ({len(a[1])} vs {len(b[1])} ids)"


def first_pos(a, b):
    """the first differing id position (-1: the prompt tokens differ - no share change can explain that)"""
    if a[0] != b[0]:
        return -1
    return next((i for i, (x, y) in enumerate(zip(a[1], b[1])) if x != y), min(len(a[1]), len(b[1])))


def change_bound_of(s, runs, q, order=ORDER):
    """THE CHANGE BOUND (see THE SHARE SCHEDULE) of request q on a start with schedule S and engine runs RUNS ({request:
    [run]}): the token position of q's ids below which they came before the start's first share change in q, whichever
    update it was; None when no change of S falls in q"""
    ch = s["changes"] if s else []
    i = next((j for j, c in enumerate(ch) if c["req"] == q), None)
    if i is None:
        return None
    w0 = sum(x["win"] for p in order[:order.index(q)] for x in runs.get(p, [])) if q in order else 0
    rq = runs.get(q, [])
    leg = ch[i]["leg"] or 0
    w_l, g_l = sum(x["win"] for x in rq[:leg]), sum(x["gen"] for x in rq[:leg])
    return g_l + max(0, UPDATE0 + UPDATE_STEP * i - (w0 + w_l))


KIND_WORD = (("share", "SHARE"), ("slots", "SLOT COUNT"), ("history", "HISTORY"))
WORK_NAMES = ("generated", "windows", "drafts", "accepted", "admissions", "hits", "lookups", "suffix")


def work_diff(wa, wb):
    return sorted({WORK_NAMES[i] for x, y in zip(wa, wb) for i in range(len(WORK_NAMES)) if x[i] != y[i]}
                  | ({"engine runs"} if len(wa) != len(wb) else set()))


# ================================================================================================ the readings
def req_reading(gp, tags, q, order=ORDER):
    """THE READING OF ONE REQUEST q on the starts TAGS"""
    use = [t for t in tags if gp.usable(t, q)]
    prev = order[:order.index(q)]
    res = {"q": q, "use": use, "n": len(use), "kinds": set()}
    if len(use) < 2:
        res.update(status="NOT DECIDED", why=f"{len(use)} usable start(s)")
        return res
    ids = {t: gp.ids(t, q) for t in use}
    sc = {t: gp.sched(t) for t in use}

    def hist_same(a, b):
        return all(gp.usable(a, p) and gp.usable(b, p) and gp.ids(a, p) == gp.ids(b, p) for p in prev)
    kinds, like_eq, bad, late = set(), [], [], []
    for i, a in enumerate(use):
        for b in use[i + 1:]:
            ka, kb = sc[a]["key"], sc[b]["key"]
            if ka == kb and sc[a]["timed"] and hist_same(a, b):
                if ids[a] == ids[b]:
                    like_eq.append((a, b))
                    continue
                pos = first_pos(ids[a], ids[b])
                bs = [x for x in (change_bound_of(sc[a], gp.st[a]["runs"], q, order),
                                  change_bound_of(sc[b], gp.st[b]["runs"], q, order)) if x is not None]
                bound = min(bs) if bs else None
                if bound is None or pos < bound:
                    bad.append((a, b, bound))
                else:
                    late.append((a, b, pos, bound))
                    kinds.add("window")
            elif ids[a] != ids[b]:
                kinds.add("slots" if ka[0] != kb[0] else "share" if ka[1:] != kb[1:] else "untimed" if not sc[a]["timed"]
                          else "history")
    res["kinds"] = kinds
    groups = []
    for t in use:
        g_ = next((g_ for g_ in groups if ids[g_[0]] == ids[t]), None)
        (g_.append(t) if g_ else groups.append([t]))
    res["groups"] = groups
    gtxt = " | ".join(" ".join(g_) for g_ in groups)
    if bad:
        a, b, bound = bad[0]
        res.update(status="DOES NOT REPEAT", pair=(a, b),
                   why=f"{a} vs {b} (one schedule: {short_sched(sc[a])}; the same earlier outputs): {first_diff(ids[a], ids[b])}"
                       + (f", below its share change's bound (token {bound})" if bound is not None else "")
                       + (f"; {len(bad)} like pairs differ" if len(bad) > 1 else ""))
        res["first"] = first_diff(ids[a], ids[b])
        return res
    if len(groups) == 1:
        if len(use) < N_START:
            res.update(status="NOT DECIDED", why=f"{len(use)} usable starts, identical ({N_START} needed)")
            return res
        w = {t: gp.work(t, q) for t in use}
        if len(set(w.values())) == 1:
            res.update(status="REPEATS", why=f"identical ids and work on {len(use)} starts ({' '.join(use)}), "
                                             f"{len({sc[t]['key'] for t in use})} schedule(s)")
        else:
            a = use[0]
            b = next(t for t in use if w[t] != w[a])
            res.update(status="IDS REPEAT, WORK DIFFERS", work=work_diff(w[a], w[b]),
                       why=f"identical ids on {len(use)} starts ({' '.join(use)}), but {a} vs {b} differ in their work: "
                           + ", ".join(work_diff(w[a], w[b])))
        return res
    if like_eq and kinds <= {"share", "slots", "history"}:
        words = [w_ for k, w_ in KIND_WORD if k in kinds]
        res.update(status="REPEATS WITHIN THE " + " AND ".join(words),
                   why=f"groups {gtxt}; like pairs identical: {', '.join(f'{a}={b}' for a, b in like_eq)}; the others differ "
                       + " or ".join({"share": "across share schedules", "slots": "at another slot count",
                                      "history": "after an earlier request differed"}[k] for k, _ in KIND_WORD if k in kinds))
        return res
    r_ = []
    for a, b, pos, bound in late[:2]:
        r_.append(f"{a} vs {b} on one schedule differ from position {pos}, at or above its share change's bound (token "
                  f"{bound}): the window of the change is not printed")
    if "untimed" in kinds or any(not sc[t]["timed"] for t in use):
        r_.append("an untimed schedule (" + ", ".join(f"{t}: {sc[t]['untimed_why']}" for t in use if not sc[t]["timed"]) + ")")
    if not like_eq and not late:
        keys = {sc[t]["key"] for t in use}
        r_.append("no like pair (" + ("the starts drew different schedules" if len(keys) == len(use) else
                                      "an earlier request differs between the starts on one schedule") + ")")
    res.update(status="NOT DECIDED", why="; ".join(r_) + f"; groups {gtxt}")
    return res


def work_info(gp, rd):
    """INFO: where starts with identical ids differ in their work"""
    out = []
    for g_ in rd.get("groups", []):
        if len(g_) < 2:
            continue
        w = {t: gp.work(t, rd["q"]) for t in g_}
        if len(set(w.values())) > 1:
            a, b = g_[0], next(t for t in g_ if w[t] != w[g_[0]])
            out.append(f"{a} vs {b} (identical ids): work differs in {', '.join(work_diff(w[a], w[b]))}")
        else:
            out.append(f"{' '.join(g_)}: work identical")
    return "; ".join(out) or "no two starts with identical ids"


def speed_info(gp, tags, q):
    v = []
    for t in tags:
        if gp.usable(t, q):
            rr = gp.st[t]["runs"][q]
            ms = sum(x["gen_ms"] for x in rr)
            v.append(f"{t} {1000.0 * sum(x['gen'] for x in rr) / ms:.1f}" if ms > 0 else f"{t} -")
    return ", ".join(v) or "-"


def stopped_of(g):
    return any(gs(g, k) for k in STOP_KEYS) or gs(g, "kcheck_after") == "FAIL"


def step_reading(gp, st):
    """{"st", "arm", "tags", "clean", "reqs", "verdict", "pattern", "why", "ran", "rc"}"""
    g = gp.g
    arm = ARM_OF[st]
    all_t = step_tags(st)
    tags = [t for t in all_t if t in gp.ran]
    skipped = [t for t in all_t if gs(g, f"skip_{t}") and t not in gp.ran]
    clean = [t for t in tags if t in gp.clean]
    fails = [t for t in tags if gp.fails[t]]
    res = {"st": st, "arm": arm, "tags": tags, "clean": clean, "fails": fails, "skipped": skipped, "ran": bool(tags)}
    if not tags:
        why = g.get(f"notrun_{st}", ("", ""))[1] or "no start of it ran"
        res.update(verdict="NOT RUN", pattern="", why=why, reqs={}, rc=11)
        return res
    reqs = {q: req_reading(gp, tags, q) for q in ORDER}
    res["reqs"] = reqs
    differ = [q for q in ORDER if reqs[q]["n"] >= 2 and len(reqs[q].get("groups", [])) > 1]
    stat = {q: reqs[q]["status"] for q in ORDER}
    complete = len(clean) >= N_START and len(clean) == len(tags) and not skipped
    short_bad = any(stat[q] == "DOES NOT REPEAT" for q in SHORT)
    long_bad = any(stat[q] == "DOES NOT REPEAT" for q in LONGQ)
    short_rep = all(stat[q].startswith("REPEATS") or stat[q] == "IDS REPEAT, WORK DIFFERS" for q in SHORT)
    any_bad = any(stat[q] == "DOES NOT REPEAT" for q in ORDER)
    kinds = set().union(*(reqs[q]["kinds"] for q in ORDER))
    pattern = ""
    if stopped_of(g):
        verdict, why = "NOT DECIDED", "stopped: a kernel error"
    elif differ:
        verdict = "DOES NOT REPEAT"
        pattern = ("SHORT ALSO" if short_bad else ("SHORT ONLY" if short_rep else "LONG, THE SHORT ONES NOT DECIDED") if long_bad
                   else "SHARE-DEPENDENT" if "share" in kinds else "SLOT COUNT ONLY" if "slots" in kinds
                   else "CHANGE WINDOW NOT PRINTED" if kinds & {"window", "untimed"} else "NO LIKE PAIR DIFFERS")
        why = f"ids differ across fresh starts on {', '.join(differ)}"
    elif complete and all(stat[q] == "REPEATS" for q in ORDER):
        verdict, why = "REPEATS", f"all 4 requests identical (ids and work) on {len(clean)} starts ({' '.join(clean)})"
    elif complete and all(stat[q] in ("REPEATS", "IDS REPEAT, WORK DIFFERS") for q in ORDER):
        verdict, pattern = "NOT DECIDED", "IDS REPEAT, WORK DIFFERS"
        why = (f"every request's ids identical on {len(clean)} starts ({' '.join(clean)}), but the work differs on "
               + "; ".join(f"{q} ({', '.join(reqs[q]['work'])})" for q in ORDER if stat[q] != "REPEATS"))
    else:
        miss = []
        if len(clean) < N_START:
            miss.append(f"{arm} {len(clean)} of {N_START} clean starts")
        if skipped:
            miss.append(f"skipped {' '.join(skipped)}")
        lo = [t for t in tags if t not in gp.clean]
        if lo:
            miss.append(f"left out {' '.join(lo)}")
        nd = [q for q in ORDER if stat[q] == "NOT DECIDED"]
        if nd:
            miss.append(f"not decided: {', '.join(nd)}")
        verdict, why = "NOT DECIDED", "; ".join(miss) or "not decided"
    res.update(verdict=verdict, pattern=pattern, why=why, keys=[gp.sched(t)["key"] for t in clean],
               scheds=[(t, gp.sched(t)) for t in clean])
    sc3 = [gp.sched(t) for t in clean]
    can_like = any(a["key"] == b["key"] and a["timed"] for i, a in enumerate(sc3) for b in sc3[i + 1:])
    if stopped_of(g):
        rc = 11
    elif len(fails) >= 2:
        rc = 13
    elif st == "B1" and "D4" not in gp.ran and not gs(g, "skip_D4") and len(clean) == N_START and len(tags) == N_START \
            and reqs["think-s1"]["n"] == N_START and len(reqs["think-s1"].get("groups", [])) > 1 and not can_like:
        rc = 12
    elif any_bad:
        rc = 14
    else:
        rc = {"REPEATS": 0, "DOES NOT REPEAT": 10}.get(verdict, 11)
    res["rc"] = rc
    return res


def step_line(sr, date):
    head = f"STEP {sr['st']} {sr['arm']} ({DESC[sr['arm']]}) (repro gap, {date}): "
    if sr["verdict"] == "NOT RUN":
        return head + f"NOT RUN ({sr['why']})"
    v = sr["verdict"] + (f" ({sr['pattern']})" if sr["pattern"] else "")
    per = "; ".join(f"{q} {sr['reqs'][q]['status']} ({sr['reqs'][q]['why']})" for q in ORDER)
    return head + f"{v} - {sr['why']}; per request: {per}"


def cmd_step(a):
    gp = Gap(a.outdir)
    sr = step_reading(gp, a.step)
    line = step_line(sr, "now")
    print(line)
    with open(Path(a.outdir) / "gates.txt", "a") as f:
        f.write(f"step_{a.step} INFO rc {sr['rc']}: {line[:600]}\n")
    return sr["rc"]


def cmd_sched(a):
    s = load_dir(a.startdir)["sched"]
    print(f"{Path(a.startdir).name}: {s['desc']}")
    return 0


# ================================================================================================ the per-start checks
def argcheck_problems(procs, cfg, arm):
    """procs: [(pid, argv)]"""
    bad = []
    if len(procs) != 1:
        bad.append(f"{len(procs)} running engine(s) of {cfg['exe']} (want exactly 1: this start's)")
    want = ["--serve"] + list(cfg.get("args", []))
    exp = mk().ADD_ARGS[arm]
    exp_pairs = {exp[i]: exp[i + 1] for i in range(0, len(exp), 2)}
    for pid, argv in procs:
        if not argv or os.path.realpath(argv[0]) != os.path.realpath(cfg["exe"]):
            bad.append(f"pid {pid}: argv[0] {argv[:1]} is not {cfg['exe']}")
        if argv[1:] != want:
            bad.append(f"pid {pid}: its argv is not [exe, --serve, *the config's args] ({len(argv) - 1} vs {len(want)} args)")
        for f in STEP_FLAGS:
            vals = [argv[i + 1] for i in range(1, len(argv) - 1) if argv[i] == f]
            if vals != ([exp_pairs[f]] if f in exp_pairs else []):
                bad.append(f"pid {pid}: {f} {vals or 'absent'} (step {STEP_OF[arm]} {arm} wants {exp_pairs.get(f, 'absent')})")
    return bad


def cmd_argcheck(a):
    cfg = json.loads(Path(a.config).read_text())
    exe = os.path.realpath(a.exe)
    procs = []
    if a.mock_env:
        for p in json.loads(Path(a.mock_env).read_text())["procs"]:
            procs.append((p.get("pid", "mock"), list(p.get("argv", []))))
    else:
        for d in Path("/proc").iterdir():
            if not d.name.isdigit():
                continue
            try:
                if os.readlink(d / "exe") != exe:
                    continue
                argv = [x for x in (d / "cmdline").read_bytes().decode("utf-8", "replace").split("\0") if x != ""]
                procs.append((d.name, argv))
            except (OSError, ValueError):
                continue
    bad = argcheck_problems(procs, cfg, a.arm)
    for pid, argv in procs:
        print(f"engine pid {pid}: {len(argv) - 1} args; step flags: "
              + (", ".join(f"{argv[i]} {argv[i + 1]}" for i in range(1, len(argv) - 1) if argv[i] in STEP_FLAGS) or "none"))
    line = (f"ARGS OK ({a.arm}): 1 engine, argv = [exe, --serve, *{Path(a.config).name}'s args], step flags "
            f"{' '.join(mk().ADD_ARGS[a.arm]) or 'none'}" if not bad else f"ARGS FAILED ({a.arm}) - this start is not the step: " + "; ".join(bad))
    print(line)
    gate(a, "PASS" if not bad else "FAIL", line[:300])
    return 0 if not bad else 1


def startline_problems(slice_text, extra_text, arm, cfg):
    """[problem] of a start's engine-log slice (SLICE_TEXT) and its engine.out (EXTRA_TEXT: the request lines)"""
    bad = []
    st = R_STARTED.findall(slice_text)
    want = [cfg["exe"], "--serve"] + list(cfg.get("args", []))
    if len(st) != 1:
        bad.append(f"{len(st)} 'engine started' line(s) (want 1)")
    elif st[0].split() != want:
        bad.append("the engine's command line is not the config's")
    on, off = R_FETCH_ON.findall(slice_text), R_FETCH_OFF.findall(slice_text)
    both = (slice_text + "\n" + extra_text).encode("utf-8", "replace")
    tb = both.decode("utf-8", "replace")
    if arm == "DPX":
        if on or off != ["the adaptive tier is off"]:
            bad.append(f"fetch start lines: {len(on)} '=2:', 'is off' {off} (want only 'is off (the adaptive tier is off)')")
        if R_ADM.search(tb):
            bad.append("a 'fetch: N admissions' line (fetch ran)")
    elif not on or off:
        bad.append(f"fetch start lines: {len(on)} '=2:', 'is off' {off} (want '=2:' and no 'is off')")
    if arm != "D":
        if RB_PROBE_ANY.search(both):
            bad.append("a 'PCIe probe' line (the share was not fixed)")
        if RB_SHARE_ANY.search(both):
            bad.append(f"{len(RB_SHARE_ANY.findall(both))} 'PCIe share:' line(s) (the share moved)")
    if arm in ("DPS", "DPX"):
        n = [int(m.group(1)) for m in R_SFX.finditer(tb) if int(m.group(1)) > 0]
        if n:
            bad.append(f"{len(n)} 'suffix drafts' line(s) with lookup windows ({sum(n)} windows: the lookup drafter ran)")
    return bad


def cmd_startline(a):
    t = Path(a.englog).read_text(errors="replace") if Path(a.englog).exists() else ""
    x = Path(a.engine_out).read_text(errors="replace") if a.engine_out and Path(a.engine_out).exists() else ""
    cfg = json.loads(Path(a.config).read_text())
    bad = startline_problems(t, x, a.arm, cfg) if t else ["no engine-log slice"]
    line = f"{Path(a.englog).name} ({a.arm}): " + ("the step's start lines as configured" if not bad else "; ".join(bad))
    print(f"{line} -> {'PASS' if not bad else 'FAIL'}")
    gate(a, "PASS" if not bad else "FAIL", line[:300])
    return 0


# ================================================================================================ predictions, explanation
def stored_refs():
    """[(name, reqs, sched, {q: ids}, runs)] of the stored starts (REFS), read with this file's own parser"""
    out = []
    for name, d, rf, reqs in REFS:
        s = load_dir(d, rf)
        ids = {q: (s["recs"][q].get("prompt_tokens"), tuple(s["recs"][q]["ids"])) for q in reqs
               if q in s["recs"] and s["recs"][q].get("ids") is not None}
        out.append((name, reqs, s["sched"], ids, s["runs"]))
    return out


def pred_stored(gp, tags, refs):
    """P2: [(tag, q, ref, state)] for every D start on a stored timed schedule; state "=" (identical), "!=" (differs below
    the change bound, or no change in q), "late" (differs at or above the change bound: not compared), "history" (an
    earlier short request differs from the ref's: not compared)"""
    res = []
    for t in tags:
        s = gp.sched(t)
        if s is None or not s["timed"]:
            continue
        for q in SHORT:
            if not gp.usable(t, q):
                continue
            mine = gp.ids(t, q)
            for name, reqs, rs, ids, runs in refs:
                if not (rs["timed"] and rs["key"] == s["key"] and q in ids):
                    continue
                if any(p_ not in ids or not gp.usable(t, p_) or gp.ids(t, p_) != ids[p_] for p_ in SHORT[:SHORT.index(q)]):
                    res.append((t, q, name, "history"))
                    continue
                if mine == ids[q]:
                    res.append((t, q, name, "="))
                    continue
                bs = [x for x in (change_bound_of(s, gp.st[t]["runs"], q), change_bound_of(rs, runs, q)) if x is not None]
                res.append((t, q, name, "!=" if not bs or first_pos(mine, ids[q]) < min(bs) else "late"))
    return res


def hold(ok, fail, why):
    return ("HOLDS" if ok else "FAILS" if fail else "NOT TESTED") + f" ({why})"


def predictions(gp, srs, refs):
    out = []
    d, dp, dps = srs["B1"], srs["B2"], srs["B3"]
    if d["ran"]:
        stt = [d["reqs"][q]["status"] for q in SHORT]
        out.append("P1 (B1) think-s1 and code-s1 REPEAT WITHIN THE SHARE: " + hold(
            all(s.startswith("REPEATS") for s in stt), any(s == "DOES NOT REPEAT" for s in stt), f"{stt[0]}, {stt[1]}"))
        ps = pred_stored(gp, [t for t in d["tags"] if t in gp.clean], refs)
        sch = "; ".join(sorted({f"{short_sched(rs)} ({', '.join(x[0] for x in refs if x[2]['key'] == rs['key'])})"
                                for _, _, rs, _, _ in refs if rs["timed"]}))
        word = {"=": "=", "!=": "!=", "late": "differs only at or above its change bound (not compared):",
                "history": "after another earlier output (not compared):"}
        out.append("P2 (B1) a D start on a stored schedule gives that schedule's stored think-s1 / code-s1 ids: " + hold(
            any(x[3] == "=" for x in ps) and not any(x[3] == "!=" for x in ps), any(x[3] == "!=" for x in ps),
            (", ".join(f"{t} {q} {word[s_]} {r}" for t, q, r, s_ in ps) if ps else
             f"no D start drew a stored schedule; D: {', '.join(f'{t} {short_sched(gp.sched(t))}' for t in d['tags'])}; stored: {sch}")))
        r1 = d["reqs"]["R1-s1"]["status"]
        out.append("P3 (B1) R1-s1 DOES NOT REPEAT: " + hold(r1 == "DOES NOT REPEAT", r1.startswith("REPEATS"), r1))
    else:
        out.append(f"P1-P3 (B1): NOT TESTED (B1 {d['why']})")
    if dp["ran"]:
        stt = [dp["reqs"][q]["status"] for q in SHORT]
        out.append("P4 (B2) think-s1 and code-s1 REPEAT: " + hold(all(s == "REPEATS" for s in stt),
                                                                     any(s == "DOES NOT REPEAT" for s in stt), f"{stt[0]}, {stt[1]}"))
        c1 = next((ids["think-s1"] for n, _, _, ids, _ in refs if n == CLASS1_REF and "think-s1" in ids), None)
        th = [t for t in dp["tags"] if gp.usable(t, "think-s1")]
        if c1 is None or not th:
            out.append("P5 (B2) DP's think-s1 is a class of its own (not the stored class 1): NOT TESTED (no usable DP start "
                       "or no stored class-1 ids)")
        else:
            same = [t for t in th if gp.ids(t, "think-s1") == c1]
            out.append("P5 (B2) DP's think-s1 is a class of its own (not the stored class 1): " + hold(
                not same, bool(same), f"{len(th) - len(same)} of {len(th)} DP starts differ from {CLASS1_REF}'s"
                + (f"; equal: {' '.join(same)}" if same else "")))
        r1 = dp["reqs"]["R1-s1"]["status"]
        out.append("P6 (B2, 'most likely') R1-s1 still DOES NOT REPEAT: " + hold(r1 == "DOES NOT REPEAT", r1.startswith("REPEATS"), r1))
    else:
        out.append(f"P4-P6 (B2): NOT TESTED (B2 {dp['why']})")
    if dps["ran"]:
        out.append("P7 (B3) all 4 REPEAT: " + hold(dps["verdict"] == "REPEATS",
                                                     any(dps["reqs"][q]["status"] == "DOES NOT REPEAT" for q in ORDER),
                                                     dps["verdict"] + (f" ({dps['pattern']})" if dps["pattern"] else "")))
    else:
        out.append(f"P7 (B3): NOT TESTED (B3 {dps['why']})")
    return out


def share_multi(sr):
    """B1 REPEATS check: the step's clean starts drew two share schedules at one slot count -> [(slots, n share schedules)]"""
    by = {}
    for k in sr.get("keys", []):
        by.setdefault(k[0], set()).add(k[1:])
    return [(s, len(v)) for s, v in by.items() if len(v) > 1]


def explanation(srs, date, stopped=False):
    d, dp, dps, dpx = (srs[s] for s in ("B1", "B2", "B3", "B4"))
    dst = {q: d["reqs"][q]["status"] for q in SHORT} if d["ran"] else {}
    split = d["ran"] and any(dst[q].startswith("REPEATS WITHIN") and "share" in d["reqs"][q]["kinds"] for q in SHORT)
    d_bad = any(s == "DOES NOT REPEAT" for s in dst.values())
    s2 = [dp["reqs"][q]["status"] for q in SHORT] if dp["ran"] else []
    s2txt = ", ".join(f"{q} {s}" for q, s in zip(SHORT, s2)) if s2 else f"B2 {dp['verdict'].lower()}: {dp['why']}"
    if stopped:
        c1 = c3 = "NOT TESTED (stopped: a kernel error)"
    elif d["verdict"] == "REPEATS" and share_multi(d):
        c1 = (f"NOT CONFIRMED (B1 repeated all 4 though its starts drew different share schedules at one slot count: "
              f"{', '.join(f'{t} {short_sched(s_)}' for t, s_ in d['scheds'])})")
    elif s2 and any(s == "DOES NOT REPEAT" for s in s2):
        c1 = "NOT CONFIRMED (with the share fixed (B2) a short request still differs on like starts: " + ", ".join(
            f"{q} {dp['reqs'][q]['why']}" for q in SHORT if dp['reqs'][q]['status'] == 'DOES NOT REPEAT') + ")"
    elif s2 and all(s == "REPEATS" for s in s2):
        if split and not d_bad:
            c1 = ("CONFIRMED (on B1 a short request splits between two share schedules at one slot count and repeats within "
                  "one; with the share fixed (B2) both short requests repeat, ids and work)")
        elif d["verdict"] == "REPEATS":
            c1 = (f"NOT EXERCISED (B1 repeated on this draw: its starts on one share schedule - "
                  f"{', '.join(f'{t} {short_sched(s_)}' for t, s_ in d['scheds'])}; B2's short requests repeat too)")
        else:
            c1 = ("SUPPORTED (B2's short requests repeat; B1 did not split them between share schedules on like starts: "
                  + ", ".join(f"{q} {s}" for q, s in dst.items()) + ")")
    elif s2 and all(s in ("REPEATS", "IDS REPEAT, WORK DIFFERS") for s in s2):
        c1 = "SUPPORTED (B2's short requests repeat their ids, the work differs: " + "; ".join(
            f"{q} {dp['reqs'][q]['why']}" for q in SHORT if dp['reqs'][q]['status'] != 'REPEATS') + ")"
    elif d["verdict"] == "REPEATS":
        c1 = f"NOT EXERCISED (B1 repeated on this draw; {s2txt})"
    else:
        c1 = f"NOT TESTED ({s2txt})"
    if stopped:
        pass
    elif dp["verdict"] == "REPEATS":
        c3 = (f"NOT SEEN (B2 repeated all 4, its long requests too - against the stored 0 of 5; B3 {dps['verdict']}"
              + (f" ({dps['pattern']})" if dps["pattern"] else "") + ")")
    elif dps["ran"] and dps["verdict"] == "REPEATS":
        lb = dp["ran"] and any(dp["reqs"][q]["status"] == "DOES NOT REPEAT" for q in LONGQ)
        c3 = ("CONFIRMED (the lookup drafter is involved: B2's long requests differ on like starts, and with --suffix-draft 0 "
              "(B3) all 4 repeat, ids and work; --suffix-draft 0 removes the drafter entirely, so this does not single out "
              "its timing-based window policy)" if lb else "SUPPORTED (B3 repeats all 4; B2's long requests not decided)")
    elif dps["ran"] and dps["pattern"] == "IDS REPEAT, WORK DIFFERS":
        c3 = f"SUPPORTED (B3's ids repeat on all 4 requests but its work differs: {dps['why']})"
    elif dps["ran"] and any(dps["reqs"][q]["status"] == "DOES NOT REPEAT" for q in LONGQ):
        c3 = "NOT CONFIRMED (with the lookup drafter off (B3) a long request still differs on like starts: " + ", ".join(
            f"{q} {dps['reqs'][q]['why']}" for q in LONGQ if dps['reqs'][q]['status'] == 'DOES NOT REPEAT') + ")"
    elif dps["ran"]:
        c3 = f"NOT TESTED (B3 {dps['verdict'].lower()}" + (f" ({dps['pattern']})" if dps["pattern"] else "") + f": {dps['why']})"
    else:
        c3 = f"NOT TESTED (B3 not run: {dps['why']})"
    b3_bad = dps["ran"] and any(dps["reqs"][q]["status"] == "DOES NOT REPEAT" for q in ORDER)
    if stopped and dpx["ran"]:
        c4 = "NOT DECIDED (stopped: a kernel error)"
    elif not dpx["ran"]:
        c4 = f"not run ({dpx['why']})"
    elif dpx["verdict"] == "REPEATS":
        c4 = ("REPEATS where B3 did not (a B3 like pair differed): the adaptive tier / the CPU one-token kernel choice is "
              "involved - narrow at the desk" if b3_bad else
              f"REPEATS (B3 {dps['verdict'].lower()}" + (f" ({dps['pattern']})" if dps["pattern"] else "") + ": not comparable)")
    elif any(dpx["reqs"][q]["status"] == "DOES NOT REPEAT" for q in ORDER):
        c4 = ("DOES NOT REPEAT on like starts: an unknown timing source in the served path (the CLI exact7 form repeats; "
              "upstream's repeatable set served does not) - a desk hunt")
    else:
        c4 = (f"{dpx['verdict']}" + (f" ({dpx['pattern']})" if dpx["pattern"] else "")
              + f" without a like pair that differed ({dpx['why']}): not a timing finding")
    return (f"EXPLANATION (repro gap, {date}): cause 1 (the per-start PCIe share) {c1}; cause 3 (the lookup drafter) {c3}; "
            f"step B4 {c4}. {NOCHANGE[0].upper() + NOCHANGE[1:]}")


# ================================================================================================ rules, the decision
def rules_text():
    shas = "\n".join(f"  {p.relative_to(WS) if str(p).startswith(str(WS) + '/') else p} {sha(p, 16) if p.exists() else 'MISSING'}"
                     for p in RULE_FILES)
    return (__doc__.strip() + "\n\nThe files this gap runs, imports or reads (sha256, first 16 hex, at the freeze; this file's "
            "own sha covers its code, not only this text):\n" + shas + "\n")


def cmd_rules(a):
    t = rules_text()
    Path(a.out).write_text(t)
    print(f"rules frozen: {a.out} sha {hashlib.sha256(t.encode()).hexdigest()[:12]}")
    return 0


def changed_files(o):
    p = Path(o) / "rules.txt"
    if not p.exists():
        return ["rules.txt missing"]
    out = []
    for line in p.read_text(errors="replace").split("own sha covers its code, not only this text):", 1)[-1].splitlines():
        m = re.match(r"^  (\S+) ([0-9a-f]{16}|MISSING)$", line)
        if not m:
            continue
        f = Path(m.group(1)) if m.group(1).startswith("/") else WS / m.group(1)
        now = sha(f, 16) if f.exists() else "MISSING"
        if now != m.group(2):
            out.append(f"{m.group(1)} ({m.group(2)} at the freeze, {now} now)")
    return out


def gap_date(o):
    p = Path(o) / "t0.txt"
    m = re.search(r" (\d{4}-\d\d-\d\d)T", p.read_text()) if p.exists() else None
    return m.group(1) if m else time.strftime("%Y-%m-%d")


def decide(o, refs=None):
    gp = Gap(o)
    g = gp.g
    o = Path(o)
    date = gap_date(o)
    refs = stored_refs() if refs is None else refs
    flags, info = [], []
    for t in gp.ran:
        if gp.fails[t]:
            flags.append(f"start {t} left out (its evidence FAILED: {', '.join(gp.fails[t])} - {g[gp.fails[t][0]][1][:160]})")
        if gp.voids[t]:
            info.append(f"start {t} left out ({', '.join(gp.voids[t])})")
        if t in gp.clean:
            for q, w in gp.st[t]["why"].items():
                info.append(f"{t} {q} not usable: {w}")
    ch = changed_files(o)
    if ch:
        flags.append("files changed after the freeze: " + "; ".join(ch)[:400])
    if gs(g, "priority") == "FAIL":
        flags.append(f"the priority rule stopped the gap: {g['priority'][1][:200]} (decided on what ran)")
    if stopped_of(g):
        flags.append("a kernel error stopped the gap: every step that ran is NOT DECIDED (its readings INFO)")
    srs = {st: step_reading(gp, st) for st, _ in STEPS}
    slot_flags = []
    for st, _ in STEPS:
        sl = {t: (gp.sched(t) or {}).get("slots") for t in srs[st]["clean"]}
        if len(set(sl.values())) > 1:
            slot_flags.append(f"{st}: the expert-cache slot counts differ between its starts ({', '.join(f'{t} {v}' for t, v in sl.items())}): "
                              "their outputs differ by design (the schedule key includes the slot count, so they are never like starts)")
    flags += slot_flags
    lines = [step_line(srs[st], date) for st, _ in STEPS]
    expl = explanation(srs, date, stopped_of(g))
    preds = predictions(gp, srs, refs)
    for t in gp.ran:
        s = gp.sched(t)
        info.append(f"schedule {t}: {s['desc'] if s else '?'}")
    for st, _ in STEPS:
        sr = srs[st]
        if not sr["ran"]:
            continue
        for q in ORDER:
            info.append(f"{st} {q}: work - {work_info(gp, sr['reqs'][q])}")
        info.append(f"{st} speed (INFO, decode tok/s per start; not a verdict): "
                    + "; ".join(f"{q} {speed_info(gp, sr['tags'], q)}" for q in ORDER))
    for name, reqs, rs, ids, _ in refs:
        info.append(f"stored {name}: {rs['desc']}; {', '.join(f'{q} {len(ids[q][1])} ids' for q in reqs if q in ids)}")
    for k, (s, det) in sorted(g.items()):
        if k.startswith(("skip_", "notrun_", "step_", "priority_override", "lock_sweep", "gapend", "stop_steps")):
            info.append(f"{k}: {s} {det[:300]}")
    res_line = " | ".join(f"{st} {srs[st]['verdict']}" + (f" ({srs[st]['pattern']})" if srs[st]["pattern"] else "")
                          for st, _ in STEPS)
    text = ["THE REPRO GAP, DESIGN B (work/r23/repro-gap/gap-repro1111.sh; rules repro_rules.py; Karl 11-11 'design B ... "
            "Not A'): seeded think-s1 / code-s1 / R1-s1 / R4-s1 on fresh starts of the daily's engine "
            f"(engine-r23afetch {B_SHA}): B1 D (as served) -> B2 DP (--pcie-frac 0.40) -> B3 DPS (+ --suffix-draft 0) -> B4 "
            "DPX (+ --adapt-swaps 0 + STRATA_IQ_MT_MIN=1); B1-B3 always, B4 only when a B3 like pair differed (Design B); "
            "measurements only",
            *lines, expl, ""]
    for st, _ in STEPS:
        sr = srs[st]
        text.append(f"{st} {sr['arm']} ({DESC[sr['arm']]}): {sr['verdict']}" + (f" ({sr['pattern']})" if sr["pattern"] else "")
                    + f" - {sr['why']}")
        if not sr["ran"]:
            continue
        text.append("  starts: " + ", ".join(f"{t} {'clean' if t in gp.clean else 'LEFT OUT'} [{short_sched(gp.sched(t))}]"
                                             for t in sr["tags"]))
        for q in ORDER:
            r = sr["reqs"][q]
            text.append(f"  {q:9s} {r['status']} - {r['why']}")
    text += ["", "PREDICTIONS (REPRO-1111 section 7, information):"] + [f"  {x}" for x in preds] + [""]
    text += [f"FLAG {x}" for x in flags] + [f"(info) {x}" for x in info]
    text.append(f"Measurements only: {NOCHANGE}.")
    (o / "decision.txt").write_text("\n".join(text) + "\n")
    (o / "verdict.txt").write_text("\n".join(lines + [expl] + [f"FLAG {x}" for x in slot_flags]) + "\n")
    (o / "result-line.txt").write_text(res_line + "\n")
    js = {"steps": {st: {k: v for k, v in srs[st].items()} for st, _ in STEPS}, "lines": lines, "explanation": expl,
          "predictions": preds, "flags": flags, "info": info, "clean": gp.clean, "ran": gp.ran,
          "schedules": {t: gp.sched(t) for t in gp.ran}}
    (o / "decision.json").write_text(json.dumps(js, indent=1, default=str) + "\n")
    return js


def cmd_decide(a):
    js = decide(a.outdir)
    if not a.quiet:
        print((Path(a.outdir) / "decision.txt").read_text())
    print(" | ".join(js["lines"])[:400])
    return 0


# ================================================================================================ synthetic starts (tests)
SY = {"think-s1": ([(364, 1024), (125, 512)], 137, "length"), "code-s1": ([(129, 512)], 111, "length"),
      "R1-s1": ([(1060, 3072), (155, 724)], 24224, "stop"), "R4-s1": ([(106, 356)], 33401, "tool_calls")}
DEF_SCHED = {"D": [["0.55", "0.40"]]}


def synth(out, tag, opt, refs=None):
    """a synthetic start (rec.jsonl / engine.out / server.out in the real formats). opt: {"sched": {tag: [[was, new], ...]},
    "sched_req": {tag: name} (the share lines in that request's first engine run; default think-s1),
    "diff": [[tag-or-arm, name]] (that start's / every start of the arm's ids salted by its tag - later requests follow,
    as history does; the salt starts at token 0, or at token 160 in a request that holds the start's share change - after
    the change's earliest window, as a later update shows), "diff_from": [[tag-or-arm, name, position]] (the salt from that
    token), "work": [[tag-or-arm, name]] (one more fetch admission, the ids unchanged), "missing": [[tag, name]], "slots":
    {tag: n}, "suffix_at": [tag] (a lookup line on a DPS / DPX start), "outside_at": [tag] (a share line outside every
    request), "same_ids": true (the ids do not depend on the schedule), "stored": true (think-s1 / code-s1 take the stored ids of the start's schedule when it is a stored one)}"""
    arm = arm_of(tag)
    d = Path(out)
    d.mkdir(parents=True, exist_ok=True)
    sched = [tuple(x) for x in opt.get("sched", {}).get(tag, DEF_SCHED.get(arm, []))]
    sreq = opt.get("sched_req", {}).get(tag, "think-s1")
    dfrom = {(x[0], x[1]): int(x[2]) for x in opt.get("diff_from", [])}
    wk = {tuple(x) for x in opt.get("work", [])}
    slots = opt.get("slots", {}).get(tag, 4585)
    diff = {tuple(x) for x in opt.get("diff", [])}
    miss = {tuple(x) for x in opt.get("missing", [])}
    fixed = arm != "D"
    head = []
    if not fixed:
        head.append("strata generate: PCIe probe: 55.7 GB/s host->device (best of 49.5 55.7) -> pcie_frac 0.55 (default 0.55)")
    head.append(f"strata generate: expert cache {slots} slots, 8.75 GiB of VRAM; policy is")
    if tag in opt.get("outside_at", []):
        head.append("strata serve: PCIe share: the CPU pool takes 47 us per missed expert (43.3 GB/s of expert bytes), the link "
                    "55.7 GB/s -> pcie_frac 0.40 (was 0.55; --pcie-frac N fixes it, STRATA_PCIE_FRAC_DEFAULT=old keeps the "
                    "start-up rule)")
    blob = "\n".join(head) + "\n"
    eng, pos = [blob], len(blob.encode())
    key = repr((slots, None if fixed else "0.55", sched))
    stored_ids = {}
    if opt.get("stored") and sreq == "think-s1":
        for name, reqs, rs, ids, _ in (refs if refs is not None else stored_refs()):
            if rs["timed"] and repr((rs["slots"], rs["probe"], [(c["was"], c["new"]) for c in rs["changes"]])) == \
                    repr((slots, None if fixed else "0.55", [tuple(x) for x in sched])):
                for q, v in ids.items():
                    stored_ids.setdefault(q, v)
    recs, hist = [], ""
    for n in ORDER:
        if (tag, n) in miss:
            continue
        at = None
        if (tag, n) in diff or (arm, n) in diff:
            at = 160 if sched and sreq == n else 0
        at = dfrom.get((tag, n), dfrom.get((arm, n), at))
        legs, ptok, fin = SY[n]
        if n in stored_ids and not hist.endswith("*"):
            ptok, ids = stored_ids[n][0], list(stored_ids[n][1])
        else:
            rnd = random.Random(f"{n}|{arm}|{'' if opt.get('same_ids') else key}|{hist}")
            ids = [rnd.randrange(1 << 17) for _ in range(sum(x[1] for x in legs))]
        if at is not None:   # (from token AT on, other ids - a sure difference at AT)
            rs_ = random.Random(f"{n}|{tag}|salt")
            ids = ids[:at] + [(x + 1 + rs_.randrange((1 << 17) - 1)) % (1 << 17) for x in ids[at:]]
        salted = at is not None
        hist = hashlib.sha256(f"{hist}|{ids}".encode()).hexdigest()[:16] + ("*" if salted or hist.endswith("*") else "")
        worked = (tag, n) in wk or (arm, n) in wk
        lines = []
        gen_left = len(ids)
        for k, (w, gen) in enumerate(legs):
            gen = gen if k < len(legs) - 1 else gen_left
            gen_left -= gen
            if n == sreq and k == 0:
                for was, new in sched:
                    lines.append(f"strata serve: PCIe share: the CPU pool takes 47 us per missed expert (43.3 GB/s of expert "
                                 f"bytes), the link 55.7 GB/s -> pcie_frac {new} (was {was}; --pcie-frac N fixes it, "
                                 "STRATA_PCIE_FRAC_DEFAULT=old keeps the start-up rule)")
            dr, acc = int(w * 2.6), max(0, gen - w)
            lines.append(f"strata serve: prompt {ptok if k == 0 else ptok + 1000} tokens = {0 if k == 0 else ptok} reused + "
                         f"{ptok if k == 0 else 19} read in 500 ms (274.0 tok/s), {gen} generated in {w * 17} ms (170.0 tok/s), "
                         f"drafts accepted {acc} of {dr}, 1 checkpoints, {w} windows, {dr / w:.2f} drafts per window")
            if arm != "DPX":
                lines.append(f"strata serve: fetch: {40 * w + (1 if worked and k == 0 else 0)} admissions in {w} windows (40.00 per window)")
            lines.append(f"strata serve: decode expert cache hit rate: 86.0% ({1000 * w - 140 * w} hits / {1000 * w} lookups); "
                         "1000 more read by the GPU over PCIe or from another GPU (20.0% of all 2000 routed)")
            if k == 0 and (arm in ("D", "DP") or tag in opt.get("suffix_at", [])):
                lines.append("strata serve: suffix drafts: 5 windows, 6 of 15 drafts accepted")
            lines.append(f"strata serve: CUDA1: {300 * w} expert entries, {40 * w} active layer launches, 100.0 MiB returned "
                         "(500.0 MiB with full rows) in this request; host 50 ms staging+launching, 70 ms waiting for it in this request")
        blob = "\n".join(lines) + "\n"
        e0 = pos
        eng.append(blob)
        pos += len(blob.encode())
        recs.append({"name": n, "seed": 7100001 if n in SHORT else 7400001, "prompt_tokens": ptok, "completion_tokens": len(ids),
                     "finish": fin, "error": None, "ids": ids, "continuation": len(legs) > 1, "eng_off": [e0, pos],
                     "srv_off": [0, 0], "eng_runs_seen": len(legs)})
    (d / "engine.out").write_text("".join(eng))
    (d / "server.out").write_text("# synthetic\n")
    with open(d / "rec.jsonl", "w") as f:
        for r in recs:
            f.write(json.dumps(r) + "\n")
    return len(recs)


def cmd_synth(a):
    opt = json.loads(os.environ.get("RP_SYNTH", "{}") or "{}")
    n = synth(a.outdir, a.tag, opt)
    print(f"synthetic start {a.tag}: {n} requests")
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
        print(f"{'ok  ' if cond else 'FAIL'} {what}" + ("" if cond else f"  [{str(detail)[:700]}]"), flush=True)
        if not cond:
            fails.append(what)

    # 1. the stored starts with this file's parser: the schedules and the classes REPRO-1111 section 4 names
    refs = stored_refs()
    rk = {x[0]: x[2] for x in refs}
    rid = {x[0]: x[3] for x in refs}
    c1k = (4585, "0.55", (("think-s1", 0, "0.55", "0.40"),))
    check("stored schedules: conf-B4, C2-B1, C2-B2 = (4585 slots, probe 0.55, think-s1 run 0: 0.55 -> 0.40) timed; conf-B5 = "
          "0.55 -> 0.45 timed; conf-B1 = 0.55 -> 0.45 -> 0.40, both changes in think-s1's run 0 (timed: the change bound "
          "covers 2 changes)",
          rk["conf-B4"]["key"] == c1k == rk["C2-B1"]["key"] == rk["C2-B2"]["key"] and rk["conf-B4"]["timed"]
          and rk["conf-B5"]["key"] == (4585, "0.55", (("think-s1", 0, "0.55", "0.45"),)) and rk["conf-B5"]["timed"]
          and len(rk["conf-B1"]["changes"]) == 2 and rk["conf-B1"]["timed"], {k: v["key"] for k, v in rk.items()})
    check("stored ids: think-s1 class 1 = C2-B1 = C2-B2 = conf-B4 (1536 ids); conf-B5 and conf-B1 differ from it and from "
          "each other; code-s1 conf-B4 != conf-B5", rid["C2-B1"]["think-s1"] == rid["C2-B2"]["think-s1"] == rid["conf-B4"]["think-s1"]
          and len(rid["conf-B4"]["think-s1"][1]) == 1536 and len({rid[x]["think-s1"] for x in ("conf-B4", "conf-B5", "conf-B1")}) == 3
          and rid["conf-B4"]["code-s1"] != rid["conf-B5"]["code-s1"], "")
    fx = load_dir(CONF / "req/FX1")["sched"]
    check("stored FX1 (fallback, R1-s1 first): its change placed in R1-s1's run 0", fx["key"][2] == (("R1-s1", 0, "0.55", "0.45"),), fx["key"])
    rr = parse_runs((CONF / "req/B4/engine.out").read_bytes()[slice(*load_dir(CONF / "req/B4")["recs"]["think-s1"]["eng_off"])].decode())
    check("parser: the stored conf-B4 think-s1 slice = 2 engine runs (364 + 125 windows), the first with 5 suffix windows "
          "(6 of 15) and 17762 admissions", [r["win"] for r in rr] == [364, 125] and rr[0].get("sfx") == (5, 6, 15)
          and rr[0].get("adm") == 17762, [(r["win"], r.get("sfx"), r.get("adm")) for r in rr])

    def pseudo(name, pairs, gates_extra=()):
        """OUTDIR with stored starts copied under this gap's tags: pairs [(tag, src_dir, recfile)]"""
        o = base / name
        (o / "req").mkdir(parents=True)
        (o / "rules.txt").write_text(rules_text())
        with open(o / "gates.txt", "w") as f:
            for t, src, rf in pairs:
                (o / "req" / t).mkdir()
                shutil.copy(Path(src) / "engine.out", o / "req" / t / "engine.out")
                recs = read_jsonl(Path(src) / rf)
                with open(o / "req" / t / "rec.jsonl", "w") as g_:
                    for r in recs:
                        g_.write(json.dumps(r) + "\n")
                for k in ("env", "fenv", "args", "line"):
                    f.write(f"{k}_{t} PASS stored\n")
                f.write(f"start_{t} INFO {t} chain rc 0\n")
            for x in gates_extra:
                f.write(x + "\n")
        return o
    order6 = ("think-s1", "code-s1", "W3-s1", "R1-s1", "R4-s1", "R4-s2")
    o = pseudo("stored-P", [("DP1", CONF / "req/P2", "rec.jsonl"), ("DP2", CONF / "req/P3", "rec.jsonl"),
                            ("DP3", CONF / "req/P8", "rec.jsonl")])
    gp = Gap(o)
    rd = {q: req_reading(gp, gp.ran, q, order6) for q in order6}
    check("stored P2 P3 P8 (one build, one schedule) read in the confirmation's order: think-s1 REPEATS, code-s1 REPEATS, "
          "W3-s1 DOES NOT REPEAT (P2 vs P3 from position 287, REPRO-1111 section 4), R1-s1 NOT DECIDED (an earlier request "
          "differs)", rd["think-s1"]["status"] == "REPEATS" and rd["code-s1"]["status"] == "REPEATS"
          and rd["W3-s1"]["status"] == "DOES NOT REPEAT" and "from position 287" in rd["W3-s1"]["why"]
          and rd["R1-s1"]["status"] == "NOT DECIDED" and "earlier request differs" in rd["R1-s1"]["why"],
          {q: (r["status"], r["why"][:120]) for q, r in rd.items()})
    o = pseudo("stored-B", [("D1", CONF / "req/B1", "rec.jsonl"), ("D2", CONF / "req/B4", "rec.jsonl"),
                            ("D3", CONF / "req/B5", "rec.jsonl")])
    gp = Gap(o)
    sr = step_reading(gp, "B1")
    check("stored B1 B4 B5 as step B1 (three schedules): think-s1 NOT DECIDED (no like pair), the step DOES NOT "
          "REPEAT, `step` exit 12 (the 4th start)", sr["reqs"]["think-s1"]["status"] == "NOT DECIDED"
          and "no like pair" in sr["reqs"]["think-s1"]["why"] and sr["verdict"] == "DOES NOT REPEAT" and sr["rc"] == 12,
          (sr["verdict"], sr["rc"], sr["reqs"]["think-s1"]))
    o = pseudo("stored-B2", [("D1", CONF / "req/B4", "rec.jsonl"), ("D2", CONF / "req/B5", "rec.jsonl"),
                             ("D3", CONF / "req/B4", "rec.jsonl")])
    gp = Gap(o)
    sr = step_reading(gp, "B1")
    ps = pred_stored(gp, ["D1", "D2", "D3"], refs)
    check("stored B4 B5 B4 as step B1: think-s1 and code-s1 REPEAT WITHIN THE SHARE (D1 = D3 on 0.55 -> 0.40, D2 on 0.55 -> "
          "0.45); P2's comparisons all equal (D1 / D3 = class 1: conf-B4 and C2-B1 / B2 for think-s1, conf-B4 for code-s1; "
          "D2 = conf-B5); P3 FAILS (the copied R1-s1 repeats); no 4th start (exit 10)",
          sr["reqs"]["think-s1"]["status"] == "REPEATS WITHIN THE SHARE" and sr["reqs"]["code-s1"]["status"] == "REPEATS WITHIN THE SHARE"
          and ps and all(x[3] for x in ps) and {(t, q, r) for t, q, r, _ in ps} >= {("D1", "think-s1", "C2-B1"), ("D1", "code-s1", "conf-B4"),
                                                                                    ("D2", "think-s1", "conf-B5"), ("D3", "think-s1", "conf-B4")}
          and not any(r.startswith("C2") and q == "code-s1" for _, q, r, _ in ps) and sr["rc"] == 10
          and "P3 (B1) R1-s1 DOES NOT REPEAT: FAILS" in "\n".join(predictions(gp, {s: step_reading(gp, s) for s, _ in STEPS}, refs)),
          (sr["reqs"]["think-s1"], ps, sr["rc"]))
    o = pseudo("stored-C2", [("D1", SWO / "c2/B1", "c2.jsonl"), ("D2", SWO / "c2/B2", "c2.jsonl"),
                             ("D3", CONF / "req/B4", "rec.jsonl")])
    gp = Gap(o)
    r = req_reading(gp, gp.ran, "think-s1")
    check("stored C2-B1 C2-B2 conf-B4 (timing switch off / on, one schedule): think-s1 REPEATS on 3 starts",
          r["status"] == "REPEATS", r)

    # 2. the plan: the stored bodies rebuilt
    p, bad = make_plan(base / "plan-work")
    shutil.rmtree(base / "plan-work", ignore_errors=True)
    st_ = {r["name"]: r for r in json.loads(CPLAN.read_text())["requests"]}
    check("plan: think-s1 code-s1 R1-s1 R4-s1, no problem, each the confirmation's sha256 and byte count, its seed",
          not bad and p["main"] == list(ORDER) and [r["body_sha"] for r in p["requests"]] == [st_[q]["body_sha"] for q in ORDER]
          and [r["seed"] for r in p["requests"]] == [7100001, 7100001, 7400001, 7400001] and p["fields"] == cr().STANDARD, bad)

    # 3. argcheck and startline
    mc = mk()
    cd = base / "cfg"
    ns = argparse.Namespace(outdir=str(cd), log_dir=str(base / "cfg-logs"), gate_dir=str(GATE / "configs"), no_sha=True,
                            gate=None, gates=None)
    rc = mc.cmd_make(ns)
    cfgs = {a_: json.loads((cd / f"{a_}.json").read_text()) for a_ in mc.NAMES}
    res = {}
    for a_ in mc.NAMES:
        c = cfgs[a_]
        res[a_] = argcheck_problems([(7, [c["exe"], "--serve", *c["args"]])], c, a_)
    c = cfgs["DP"]
    b1 = argcheck_problems([(7, [c["exe"], "--serve", *cfgs["D"]["args"]])], c, "DP")
    b2 = argcheck_problems([(7, [c["exe"], "--serve", *c["args"], "--suffix-draft", "0"])], c, "DP")
    b3 = argcheck_problems([(7, [c["exe"], "--serve", *c["args"]]), (8, [c["exe"], "--serve", *c["args"]])], c, "DP")
    b4 = argcheck_problems([(7, [c["exe"], "--serve", *cfgs["DPS"]["args"]])], cfgs["DPS"], "DP")
    check("argcheck: each step's engine argv = its config's PASS; DP's engine without --pcie-frac, with an extra "
          "--suffix-draft 0, two engines, or DPS's config at step DP: named",
          all(not v for v in res.values()) and b1 and b2 and b3 and any("--suffix-draft" in x for x in b4), (res, b1, b2, b3, b4))
    sl = (CONF / "englog/B4.englog").read_text(errors="replace")
    ok_d = startline_problems(sl, "", "D", cfgs["D"])
    bad_dp = startline_problems(sl, "", "DP", cfgs["DP"])
    check("startline on the stored conf-B4 englog (B.json's command line, its probe and share lines): D PASS; as DP it FAILS "
          "(the command line, the probe line, the share line)", not ok_d and any("command line" in x for x in bad_dp)
          and any("PCIe probe" in x for x in bad_dp) and any("PCIe share" in x for x in bad_dp), (ok_d, bad_dp))

    def fake_log(arm, extra=(), drop=()):
        c = cfgs[arm]
        ls = [f"[strata] 2026-11-12 10:00:00 engine started: {c['exe']} --serve {' '.join(c['args'])}"]
        ls.append("strata serve: STRATA_ADAPT_FETCH is off (the adaptive tier is off)" if arm == "DPX" else
                  "strata serve: STRATA_ADAPT_FETCH=2: the PCIe share takes each layer's most-routed misses and admits ...")
        ls += list(extra)
        return "\n".join(x for x in ls if not any(d_ in x for d_ in drop)) + "\n"
    share = "strata serve: PCIe share: the CPU pool takes 47 us per missed expert (43.3 GB/s of expert bytes), the link 55.7 GB/s -> pcie_frac 0.40 (was 0.55;"
    sfx = "strata serve: suffix drafts: 3 windows, 9 of 13 drafts accepted"
    r_ = {"dp": startline_problems(fake_log("DP"), sfx, "DP", cfgs["DP"]),
          "dps": startline_problems(fake_log("DPS"), "strata serve: suffix drafts: 0 windows, 0 of 0 drafts accepted", "DPS", cfgs["DPS"]),
          "dpx": startline_problems(fake_log("DPX"), "", "DPX", cfgs["DPX"]),
          "dp_share": startline_problems(fake_log("DP"), share, "DP", cfgs["DP"]),
          "dps_sfx": startline_problems(fake_log("DPS"), sfx, "DPS", cfgs["DPS"]),
          "dpx_on": startline_problems(fake_log("DPX", extra=["strata serve: STRATA_ADAPT_FETCH=2: the PCIe share takes x"]), "", "DPX", cfgs["DPX"]),
          "dpx_adm": startline_problems(fake_log("DPX"), "strata serve: fetch: 12 admissions in 3 windows (4.00 per window)", "DPX", cfgs["DPX"]),
          "dpx_why": startline_problems(fake_log("DPX").replace("the adaptive tier is off", "no PCIe share"), "", "DPX", cfgs["DPX"]),
          "dps_two": startline_problems(fake_log("DPS") + fake_log("DPS"), "", "DPS", cfgs["DPS"]),
          "d_off": startline_problems(fake_log("D", extra=["strata serve: STRATA_ADAPT_FETCH is off (no GPU plan)"]), "", "D", cfgs["D"])}
    check("startline: DP with lookup lines PASS, DPS with a 0-window suffix line PASS, DPX with 'is off (the adaptive tier is "
          "off)' PASS; a share line on DP, lookup windows on DPS, a '=2:' line / an admissions line / another off reason on "
          "DPX, two engine starts, an 'is off' line on D: each FAILS",
          not r_["dp"] and not r_["dps"] and not r_["dpx"] and all(r_[k] for k in ("dp_share", "dps_sfx", "dpx_on", "dpx_adm",
                                                                                  "dpx_why", "dps_two", "d_off")), r_)

    # 4. the configs maker and the engine source
    dps = json.loads((cd / "DPS.json").read_text())
    dps["args"] = dps["args"][:-2]
    (cd / "DPS.json").write_text(json.dumps(dps))
    t1 = mc.problems(cd, GATE / "configs", True)
    mc.cmd_make(ns)
    dp = json.loads((cd / "DP.json").read_text())
    dp["env"]["STRATA_DECODE_TIMING"] = "1"
    (cd / "DP.json").write_text(json.dumps(dp))
    t2 = mc.problems(cd, GATE / "configs", True)
    mc.cmd_make(ns)
    dx = json.loads((cd / "DPX.json").read_text())
    dx["env"].pop("STRATA_IQ_MT_MIN")
    (cd / "DPX.json").write_text(json.dumps(dx))
    t3 = mc.problems(cd, GATE / "configs", True)
    check("make_configs_repro.py: make + check OK (--no-sha; D = C2's B-dbg arm = the confirmation's B minus the timing "
          "switch, B.json = the daily's test form now, the engine source); a DPS without --suffix-draft 0, a DP with "
          "STRATA_DECODE_TIMING, a DPX without STRATA_IQ_MT_MIN: named", rc == 0 and any("DPS: args" in x for x in t1)
          and any("DP: STRATA_DECODE_TIMING" in x for x in t2) and any("DPX: STRATA_IQ_MT_MIN" in x for x in t3), (rc, t1, t2, t3))
    tx = mc.source_texts()
    ok_src = isinstance(tx, dict) and not mc.source_problems(tx)
    tam = {}
    if isinstance(tx, dict):
        gtxt = tx["gen"]
        tam["probe out"] = dict(tx, gen=gtxt.replace("    if (o.pcie_frac < 0.0) {\n", "    {\n", 1))
        tam["extra frac"] = dict(tx, gen=gtxt.replace("        PcieAuto pcie_auto;\n", "        PcieAuto pcie_auto;\n        o.pcie_frac = 0.5;\n", 1))
        tam["sfx guard"] = dict(tx, gen=gtxt.replace("            if (sfx_windows > 0)\n", "", 1))
        tam["usage"] = dict(tx, gen=gtxt.replace("if (o.adapt_every > 0 && o.adapt_swaps > 0 && !all_experts_resident)\n"
                                                 "            drive.d.usage.assign", "if (o.adapt_every > 0)\n            drive.d.usage.assign", 1))
        tam["iq"] = dict(tx, ne=tx["ne"].replace('getenv("STRATA_IQ_MT_MIN")', 'getenv("STRATA_IQ_MT_MAX")'))
        tam["debug"] = dict(tx, debug_reads=1)
        tam["argv"] = dict(tx, srv=tx["srv"].replace('[exe, "--serve", *args]', '[exe, "--serve", "--x", *args]'))
        tam["parse"] = dict(tx, gen=gtxt.replace('else if (a == "--suffix-draft")', 'else if (a == "--suffix-drafts")', 1))
    tp = {k: mc.source_problems(v) for k, v in tam.items()}
    check("the engine source at engine-r23afetch's build commit (read-only git): the three flags parsed once, the probe and "
          "PcieAuto only without --pcie-frac, a fixed share never reassigned, the lookup lines only with lookup windows, the "
          "tier's usage only with --adapt-swaps > 0 (fetch 'is off (the adaptive tier is off)'), STRATA_IQ_MT_MIN read, "
          "STRATA_DEBUG not read, the server's argv; and each of 8 tampered copies is named",
          ok_src and len(tp) == 8 and all(tp.values()), (mc.source_problems(tx) if isinstance(tx, dict) else tx,
                                                          {k: bool(v) for k, v in tp.items()}))

    # 5. synthetic gaps (decide end to end)
    def mkgap(name, opt, steps=("B1", "B2", "B3"), gates_extra=(), drop_gates=(), tags=None, t0=True):
        o = base / name
        o.mkdir()
        (o / "rules.txt").write_text(rules_text())
        if t0:
            (o / "t0.txt").write_text("1 2026-11-12T10:00:00+01:00\n")
        tl = tags or [t for s in steps for t in step_tags(s)[:N_START]]
        with open(o / "gates.txt", "w") as f:
            for t in tl:
                synth(o / "req" / t, t, opt, refs)
                for k in ("env", "fenv", "args", "line"):
                    if f"{k}_{t}" not in drop_gates:
                        f.write(f"{k}_{t} PASS synthetic\n")
                f.write(f"start_{t} INFO {t} chain rc 0\n")
            for s, _ in STEPS:
                if s not in steps:
                    f.write(f"notrun_{s} INFO an earlier step repeated (mock)\n")
            for x in gates_extra:
                f.write(x + "\n")
        return o

    def run(name, opt, **kw):
        o = mkgap(name, opt, **kw)
        js = decide(o, refs)
        return js, (o / "verdict.txt").read_text().splitlines()
    A3 = {"D1": [["0.55", "0.40"]], "D2": [["0.55", "0.40"]], "D3": [["0.55", "0.40"]]}
    PT = "\n".join
    pred = {"sched": {"D1": [["0.55", "0.40"]], "D2": [["0.55", "0.45"]], "D3": [["0.55", "0.40"]]},
            "diff": [["D", "R1-s1"], ["DP", "R1-s1"]], "stored": True}
    js, v = run("predicted", pred)
    S = js["steps"]
    check("synthetic, the desk's prediction (D: A A B schedules, R1-s1 differs on every start of D and DP; DPS all identical): "
          "B1 DOES NOT REPEAT (SHORT ONLY), B2 DOES NOT REPEAT (SHORT ONLY), B3 REPEATS, B4 NOT RUN; 5 verdict lines; step "
          "exits 14 / 14 / 0 (a like pair differed on B1 and B2)",
          len(v) == 5 and v[0].startswith("STEP B1 D (the daily as served) (repro gap, 2026-11-12): DOES NOT REPEAT (SHORT ONLY)")
          and v[1].startswith("STEP B2 DP") and "DOES NOT REPEAT (SHORT ONLY)" in v[1]
          and "): REPEATS - all 4 requests identical (ids and work)" in v[2] and "NOT RUN (an earlier step repeated" in v[3]
          and [S[s]["rc"] for s in ("B1", "B2", "B3")] == [14, 14, 0], (v, [S[s]["rc"] for s in ("B1", "B2", "B3")]))
    check("synthetic, prediction: think-s1 / code-s1 REPEAT WITHIN THE SHARE on B1 (a SHARE-kind split) and REPEAT on B2; "
          "R1-s1 DOES NOT REPEAT on both (D1 vs D3 one schedule); cause 1 CONFIRMED, cause 3 CONFIRMED with the review's "
          "wording ('the lookup drafter is involved ... --suffix-draft 0 removes the drafter entirely'), B4 not run",
          S["B1"]["reqs"]["think-s1"]["status"] == "REPEATS WITHIN THE SHARE" and "share" in S["B1"]["reqs"]["think-s1"]["kinds"]
          and S["B2"]["reqs"]["code-s1"]["status"] == "REPEATS" and S["B1"]["reqs"]["R1-s1"]["status"] == "DOES NOT REPEAT"
          and "D1 vs D3" in S["B1"]["reqs"]["R1-s1"]["why"]
          and v[4].startswith("EXPLANATION (repro gap, 2026-11-12): cause 1 (the per-start PCIe share) CONFIRMED")
          and "cause 3 (the lookup drafter) CONFIRMED (the lookup drafter is involved" in v[4]
          and "--suffix-draft 0 removes the drafter entirely" in v[4] and "step B4 not run" in v[4]
          and "Nothing changes on the daily" in v[4], (S["B1"]["reqs"], v[4]))
    pt = PT(js["predictions"])
    check("synthetic, prediction lines: P1-P7 all HOLD (P2: D1 / D3 on class 1 and D2 on class 2 carry the stored ids)",
          all(f"P{i} " in pt for i in range(1, 8)) and pt.count(": HOLDS") == 7, js["predictions"])
    js, v = run("drepeats", {"sched": A3}, steps=("B1",))
    check("synthetic, D identical on 3 starts of one schedule (B2 / B3 not in this synthetic gap): B1 REPEATS; P3 FAILS; "
          "cause 1 NOT EXERCISED ('repeated on this draw')", "): REPEATS - all 4 requests identical (ids and work) on 3 starts "
          "(D1 D2 D3)" in v[0] and "P3 (B1) R1-s1 DOES NOT REPEAT: FAILS" in PT(js["predictions"])
          and "cause 1 (the per-start PCIe share) NOT EXERCISED (B1 repeated on this draw" in v[4], v)
    js, v = run("drepeats2", {"sched": A3}, steps=("B1", "B2", "B3"))
    check("synthetic, review 2: B1 REPEATS and B2 / B3 still ran (Design B) and repeat: cause 1 NOT EXERCISED (B1 repeated "
          "on this draw ...; B2's short requests repeat too), cause 3 NOT SEEN naming B3's reading",
          "NOT EXERCISED (B1 repeated on this draw: its starts on one share schedule" in v[4]
          and "B2's short requests repeat too" in v[4] and "cause 3 (the lookup drafter) NOT SEEN (B2 repeated all 4" in v[4]
          and "B3 REPEATS)" in v[4], v[4])
    js, v = run("drepmulti", {"sched": {"D1": [["0.55", "0.40"]], "D2": [["0.55", "0.45"]], "D3": [["0.55", "0.40"]]},
                              "same_ids": True}, steps=("B1", "B2", "B3"))
    check("synthetic, review 2: B1 REPEATS though D2 drew another share schedule at the same slot count: cause 1 NOT "
          "CONFIRMED", "): REPEATS" in v[0] and "cause 1 (the per-start PCIe share) NOT CONFIRMED (B1 repeated all 4 though its "
                                                "starts drew different share schedules at one slot count" in v[4], v[4])
    js, v = run("dpx", {"diff": [["D", "R1-s1"], ["DP", "R1-s1"], ["DPS", "R4-s1"]]}, steps=("B1", "B2", "B3", "B4"))
    check("synthetic, R4-s1 still differs on DPS (a like pair), DPX all identical: B3 DOES NOT REPEAT (SHORT ONLY), exit 14; "
          "B4 REPEATS; cause 3 NOT CONFIRMED; B4 'REPEATS where B3 did not ... narrow at the desk'",
          "DOES NOT REPEAT (SHORT ONLY)" in v[2] and js["steps"]["B3"]["rc"] == 14 and "): REPEATS" in v[3]
          and "cause 3 (the lookup drafter) NOT CONFIRMED" in v[4] and "step B4 REPEATS where B3 did not (a B3 like pair "
                                                                        "differed)" in v[4] and "narrow at the desk" in v[4], v)
    js, v = run("dpxfail", {"diff": [["D", "R1-s1"], ["DP", "R1-s1"], ["DPS", "R4-s1"], ["DPX", "R1-s1"]]}, steps=("B1", "B2", "B3", "B4"))
    check("synthetic, DPX's like pairs differ too: B4 DOES NOT REPEAT; 'an unknown timing source in the served path ... a "
          "desk hunt'", "DOES NOT REPEAT" in v[3] and "step B4 DOES NOT REPEAT on like starts: an unknown timing source" in v[4], v[3:])
    js, v = run("c4-after-nd", {"diff": [["D", "R1-s1"], ["DP", "R1-s1"]]}, steps=("B1", "B2", "B3", "B4"),
                gates_extra=("foreign_DPS2 FAIL seen during DPS2 - left out",))
    check("synthetic (review probe c4-after-nd, MUST 1): B3 NOT DECIDED (DPS2 left out), B4 REPEATS: B4 'REPEATS (B3 not "
          "decided: not comparable)', never 'where B3 did not'; B3's exit 11 (the driver would not run B4)",
          "step B4 REPEATS (B3 not decided: not comparable)" in v[4] and "where B3 did not" not in v[4]
          and js["steps"]["B3"]["rc"] == 11, (v[4], js["steps"]["B3"]["rc"]))
    js, v = run("c4-after-slots", {"diff": [["D", "R1-s1"], ["DP", "R1-s1"]], "slots": {"DPS2": 4580}}, steps=("B1", "B2", "B3", "B4"))
    S3 = js["steps"]["B3"]
    check("synthetic (review probe c4-after-slots, MUST 1 / SHOULD 4): B3 differs only by DPS2's slot count: its requests "
          "REPEATS WITHIN THE SLOT COUNT, B3 DOES NOT REPEAT (SLOT COUNT ONLY), exit 10; B4 'REPEATS (B3 does not repeat (SLOT "
          "COUNT ONLY): not comparable)'; P7 NOT TESTED; the slot FLAG is verdict.txt's 6th line",
          all(S3["reqs"][q]["status"] == "REPEATS WITHIN THE SLOT COUNT" for q in ORDER) and S3["pattern"] == "SLOT COUNT ONLY"
          and S3["rc"] == 10 and "step B4 REPEATS (B3 does not repeat (SLOT COUNT ONLY): not comparable)" in v[4]
          and "P7 (B3) all 4 REPEAT: NOT TESTED" in PT(js["predictions"]) and len(v) == 6
          and v[5].startswith("FLAG B3: the expert-cache slot counts differ between its starts (DPS1 4585, DPS2 4580"), (v[4:], S3["pattern"]))
    js, v = run("c4-slots-dpx", {"diff": [["D", "R1-s1"], ["DP", "R1-s1"], ["DPS", "R4-s1"]], "slots": {"DPX2": 4580}},
                steps=("B1", "B2", "B3", "B4"))
    check("synthetic (review probe c4-slots-dpx, MUST 1): B4 differs only by DPX2's slot count: no 'unknown timing source'; "
          "B4 'DOES NOT REPEAT (SLOT COUNT ONLY) without a like pair that differed ...: not a timing finding'",
          "unknown timing source" not in v[4] and "step B4 DOES NOT REPEAT (SLOT COUNT ONLY) without a like pair that differed" in v[4]
          and "not a timing finding" in v[4], v[4])
    js, v = run("c1-slots", {"slots": {"D2": 4580}, "diff": [["D", "R1-s1"], ["DP", "R1-s1"]], "sched": A3}, steps=("B1", "B2", "B3"))
    check("synthetic (review probe c1-slots, SHOULD 4): one share schedule, D2 on another slot count: B1's short requests "
          "REPEATS WITHIN THE SLOT COUNT; cause 1 SUPPORTED, not CONFIRMED; the slot FLAG in verdict.txt",
          js["steps"]["B1"]["reqs"]["think-s1"]["status"] == "REPEATS WITHIN THE SLOT COUNT"
          and "cause 1 (the per-start PCIe share) SUPPORTED" in v[4] and "CONFIRMED (on B1" not in v[4]
          and any(x.startswith("FLAG B1: the expert-cache slot counts differ") for x in v[5:]), (v[4], v[5:]))
    js, v = run("first-update", {"diff": [["D2", "think-s1"], ["D", "R1-s1"], ["DP", "R1-s1"]], "sched": A3, "stored": True},
                steps=("B1", "B2", "B3"))
    S1 = js["steps"]["B1"]["reqs"]
    pt = PT(js["predictions"])
    check("synthetic (review probe first-update, SHOULD 3 / LOW 7): one printed 0.55 -> 0.40 change on D1 D2 D3, D2's think-s1 "
          "differs from token 160 (its change at a later update): think-s1 NOT DECIDED ('the window of the change is not "
          "printed', bound token 48), code-s1 REPEATS WITHIN THE HISTORY, R1-s1 DOES NOT REPEAT (D1 vs D3); B1's pattern 'LONG, "
          "THE SHORT ONES NOT DECIDED' (not SHORT ONLY); P1 NOT TESTED; P2 HOLDS (D2's think-s1 differs only above its bound, "
          "its code-s1 after another think-s1: not compared); cause 1 SUPPORTED",
          S1["think-s1"]["status"] == "NOT DECIDED" and "the window of the change is not printed" in S1["think-s1"]["why"]
          and "(token 48)" in S1["think-s1"]["why"] and S1["code-s1"]["status"] == "REPEATS WITHIN THE HISTORY"
          and S1["R1-s1"]["status"] == "DOES NOT REPEAT" and js["steps"]["B1"]["pattern"] == "LONG, THE SHORT ONES NOT DECIDED"
          and "P1 (B1) think-s1 and code-s1 REPEAT WITHIN THE SHARE: NOT TESTED" in pt
          and "P2 (B1) a D start on a stored schedule gives that schedule's stored think-s1 / code-s1 ids: HOLDS" in pt
          and "D2 think-s1 differs only at or above its change bound" in pt and "D2 code-s1 after another earlier output" in pt
          and "cause 1 (the per-start PCIe share) SUPPORTED" in v[4], ({q: (r["status"], r["why"][:160]) for q, r in S1.items()}, pt))
    o = mkgap("window-early", {"sched": A3, "diff_from": [["D3", "think-s1", 10]]}, steps=("B1",))
    r = step_reading(Gap(o), "B1")["reqs"]["think-s1"]
    check("synthetic, SHOULD 3: D3's think-s1 differs from token 10 on one printed change (bound 48): DOES NOT REPEAT ('below "
          "its share change's bound (token 48)')", r["status"] == "DOES NOT REPEAT" and "from position 10" in r["why"]
          and "below its share change's bound (token 48)" in r["why"], r)
    T3 = {t_: [["0.55", "0.45"], ["0.45", "0.40"], ["0.40", "0.45"]] for t_ in ("D1", "D2", "D3")}
    o = mkgap("three-late", {"sched": T3, "diff_from": [["D2", "think-s1", 100]]}, steps=("B1",))
    r1_ = step_reading(Gap(o), "B1")["reqs"]["think-s1"]
    o = mkgap("three-early", {"sched": T3, "diff_from": [["D3", "think-s1", 20]]}, steps=("B1",))
    r2_ = step_reading(Gap(o), "B1")["reqs"]["think-s1"]
    check("synthetic, SHOULD 3 with three changes in think-s1 (the first bounds the rest: token 48): a difference from token "
          "100 NOT DECIDED (window not printed), one from token 20 DOES NOT REPEAT", r1_["status"] == "NOT DECIDED"
          and "the window of the change is not printed" in r1_["why"] and r2_["status"] == "DOES NOT REPEAT", (r1_, r2_))
    o = mkgap("late-req", {"sched": A3, "sched_req": {t_: "R1-s1" for t_ in ("D1", "D2", "D3")},
                           "diff_from": [["D3", "R1-s1", 30]]}, steps=("B1",))
    gp_ = Gap(o)
    r = step_reading(gp_, "B1")["reqs"]["R1-s1"]
    b_ = change_bound_of(gp_.sched("D1"), gp_.st["D1"]["runs"], "R1-s1")
    check("synthetic, SHOULD 3: the change in R1-s1 after 618 decode windows of think-s1 / code-s1: its bound is token 0, so "
          "a difference from token 30 is NOT DECIDED (window not printed); think-s1 / code-s1 REPEATS (no change in them)",
          b_ == 0 and r["status"] == "NOT DECIDED" and "the window of the change is not printed" in r["why"]
          and step_reading(gp_, "B1")["reqs"]["think-s1"]["status"] == "REPEATS", (b_, r))
    js, v = run("dps-work", {"diff": [["D", "R1-s1"], ["DP", "R1-s1"]], "work": [["DPS2", "R1-s1"]]}, steps=("B1", "B2", "B3"))
    S3 = js["steps"]["B3"]
    check("synthetic, SHOULD 5: DPS's ids identical on all 4, DPS2's R1-s1 work differs (admissions): R1-s1 IDS REPEAT, WORK "
          "DIFFERS; B3 NOT DECIDED (IDS REPEAT, WORK DIFFERS) named in its line, exit 11; cause 3 SUPPORTED; P7 NOT TESTED",
          S3["reqs"]["R1-s1"]["status"] == "IDS REPEAT, WORK DIFFERS" and "admissions" in S3["reqs"]["R1-s1"]["why"]
          and "NOT DECIDED (IDS REPEAT, WORK DIFFERS) - every request's ids identical on 3 starts" in v[2] and S3["rc"] == 11
          and "cause 3 (the lookup drafter) SUPPORTED (B3's ids repeat on all 4 requests but its work differs" in v[4]
          and "P7 (B3) all 4 REPEAT: NOT TESTED" in PT(js["predictions"]), (v[2], v[4]))
    js, v = run("dpshort", {"sched": {"D2": [["0.55", "0.45"]]}, "diff": [["DP", "think-s1"]]}, steps=("B1", "B2"))
    check("synthetic, think-s1 differs on every DP start (the share fixed): B2 DOES NOT REPEAT (SHORT ALSO); code-s1 NOT "
          "DECIDED (history); cause 1 NOT CONFIRMED; P4 FAILS", "DOES NOT REPEAT (SHORT ALSO)" in v[1]
          and js["steps"]["B2"]["reqs"]["code-s1"]["status"] == "NOT DECIDED" and "cause 1 (the per-start PCIe share) NOT CONFIRMED" in v[4]
          and "P4 (B2) think-s1 and code-s1 REPEAT: FAILS" in PT(js["predictions"]), (v[1], v[4]))
    js, v = run("hist", {"diff": [["DP3", "code-s1"]]}, steps=("B1", "B2"))
    S = js["steps"]["B2"]["reqs"]
    check("synthetic, DP3's code-s1 differs: code-s1 DOES NOT REPEAT (DP1 = DP2 like), R1-s1 / R4-s1 REPEATS WITHIN THE "
          "HISTORY (DP1 = DP2, DP3 after an earlier difference)", S["code-s1"]["status"] == "DOES NOT REPEAT"
          and S["R1-s1"]["status"] == "REPEATS WITHIN THE HISTORY" and S["R4-s1"]["status"] == "REPEATS WITHIN THE HISTORY",
          {q: (r["status"], r["why"][:100]) for q, r in S.items()})
    o = mkgap("split3", {"sched": {"D1": [["0.55", "0.40"]], "D2": [["0.55", "0.45"]], "D3": [["0.55", "0.35"]]}}, steps=("B1",))
    sr = step_reading(Gap(o), "B1")
    rc12 = sr["rc"]
    synth(o / "req" / "D4", "D4", {"sched": {"D4": [["0.55", "0.40"]]}}, refs)
    with open(o / "gates.txt", "a") as f:
        f.write("env_D4 PASS s\nfenv_D4 PASS s\nargs_D4 PASS s\nline_D4 PASS s\nstart_D4 INFO D4 chain rc 0\n")
    sr = step_reading(Gap(o), "B1")
    check("synthetic, D's 3 starts on 3 schedules: step exit 12 (add D4); with D4 on D1's schedule: think-s1 REPEATS WITHIN "
          "THE SHARE (D1 = D4), exit 10 (no second 4th start)", rc12 == 12 and sr["reqs"]["think-s1"]["status"] == "REPEATS WITHIN THE SHARE"
          and sr["rc"] == 10 and "D4" in sr["tags"], (rc12, sr["rc"], sr["reqs"]["think-s1"]))
    o = mkgap("twochanges", {"sched": {t_: [["0.55", "0.45"], ["0.45", "0.40"]] for t_ in ("D1", "D2", "D3")},
                             "diff": [["D", "think-s1"]]}, steps=("B1",))
    sr = step_reading(Gap(o), "B1")
    check("synthetic, D1 D2 D3 on one two-change schedule, all differing from token 160 (after the bound 48): think-s1 NOT "
          "DECIDED ('the window of the change is not printed'), never DOES NOT REPEAT; the step DOES NOT REPEAT (CHANGE WINDOW "
          "NOT PRINTED)", sr["reqs"]["think-s1"]["status"] == "NOT DECIDED"
          and "the window of the change is not printed" in sr["reqs"]["think-s1"]["why"]
          and sr["verdict"] == "DOES NOT REPEAT" and sr["pattern"] == "CHANGE WINDOW NOT PRINTED", (sr["reqs"]["think-s1"], sr["pattern"]))
    o = mkgap("outside", {"outside_at": ["D2"]}, steps=("B1",))
    s2 = Gap(o).sched("D2")
    check("synthetic, a share line outside every request: that start's schedule UNTIMED", not s2["timed"] and "outside" in s2["untimed_why"], s2)
    js, v = run("foreign", {"diff": [["D", "R1-s1"], ["DP", "R1-s1"]]}, steps=("B1", "B2", "B3"), gates_extra=("foreign_DPS2 FAIL seen during DPS2 - left out",))
    check("synthetic, a foreign GPU user during DPS2 (DPS otherwise identical): B3 NOT DECIDED ('DPS 2 of 3 clean starts', "
          "'left out DPS2'), cause 3 NOT TESTED", "NOT DECIDED - DPS 2 of 3 clean starts" in v[2] and "left out DPS2" in v[2]
          and "cause 3 (the lookup drafter) NOT TESTED" in v[4], v[2:])
    js, v = run("foreign-diff", {"diff": [["DP", "R1-s1"]]}, steps=("B1", "B2"), gates_extra=("swap_DP3 FAIL VmSwap > 0",))
    check("synthetic, DP3 left out (swap) and DP1 / DP2 differ on R1-s1: B2 still DOES NOT REPEAT (two clean starts differ), "
          "exit 14; LOW 7: its short requests are NOT DECIDED (2 of 3), so the pattern is 'LONG, THE SHORT ONES NOT DECIDED', "
          "not SHORT ONLY", "DOES NOT REPEAT (LONG, THE SHORT ONES NOT DECIDED)" in v[1] and js["steps"]["B2"]["rc"] == 14, v[1])
    o = mkgap("twofail", {}, steps=("B1",), gates_extra=("line_D1 FAIL x", "args_D3 FAIL y"))
    sr = step_reading(Gap(o), "B1")
    js = decide(o, refs)
    check("synthetic, two of D's starts FAILED their evidence (line, args): step exit 13 (no further step); FLAGs name both",
          sr["rc"] == 13 and sum(1 for f in js["flags"] if f.startswith("start D")) == 2, (sr["rc"], js["flags"]))
    js, v = run("kstop", {}, gates_extra=("kstop INFO a kernel-error marker seen during DP2", "kfail FAIL a kernel error"))
    check("synthetic, a kernel error recorded: every step that ran NOT DECIDED (stopped: a kernel error), a FLAG",
          all("NOT DECIDED - stopped: a kernel error" in x for x in v[:3]) and any("kernel error stopped" in f for f in js["flags"]), v)
    js, v = run("prio", {"diff": [["D", "R1-s1"]]}, steps=("B1",), gates_extra=("priority FAIL before the start DP1: open Flash weights",))
    check("synthetic, the priority rule stopped the gap before DP1: B1 decided on what ran, the stop a FLAG",
          "DOES NOT REPEAT" in v[0] and any("the priority rule stopped the gap" in f for f in js["flags"]), (v[0], js["flags"]))
    js, v = run("skip", {}, steps=("B1",), tags=["D1", "D2"], gates_extra=("skip_D3 INFO the deadline",))
    check("synthetic, D3 skipped (the deadline), D1 = D2: B1 NOT DECIDED ('D 2 of 3 clean starts', 'skipped D3')",
          "NOT DECIDED - D 2 of 3 clean starts; skipped D3" in v[0], v[0])
    js, v = run("missing", {"missing": [["DPS3", "R4-s1"]]}, steps=("B1", "B2", "B3"))
    check("synthetic, DPS3 lacks R4-s1: R4-s1 NOT DECIDED (2 identical, 3 needed), B3 NOT DECIDED", "NOT DECIDED" in v[2]
          and js["steps"]["B3"]["reqs"]["R4-s1"]["status"] == "NOT DECIDED", v[2])
    js, v = run("slots", {"slots": {"D2": 4580}}, steps=("B1",))
    check("synthetic, D2 got 4580 expert-cache slots (the others 4585): a FLAG naming the slot counts (decision and verdict.txt); "
          "think-s1 REPEATS WITHIN THE SLOT COUNT (D2 never a like start of D1 / D3)",
          any(f.startswith("B1: the expert-cache slot counts differ") and "D2 4580" in f for f in js["flags"])
          and any(x.startswith("FLAG B1: the expert-cache slot counts differ") for x in v)
          and js["steps"]["B1"]["reqs"]["think-s1"]["status"] == "REPEATS WITHIN THE SLOT COUNT", (js["flags"], js["steps"]["B1"]["reqs"]["think-s1"]))
    js, v = run("noenv", {}, steps=("B1",), drop_gates=("env_D2",))
    check("synthetic, D2 has no env gate (its chain never checked the engine): left out", "D2" not in js["clean"], js["clean"])
    o = mkgap("changed", {}, steps=("B1",))
    rt = (o / "rules.txt").read_text()
    (o / "rules.txt").write_text(re.sub(r"(work/r23/repro-gap/repro_rules.py )[0-9a-f]{16}", r"\g<1>0000000000000000", rt))
    js = decide(o, refs)
    check("synthetic, a frozen file's sha differs from rules.txt: a FLAG naming it",
          any("files changed after the freeze: work/r23/repro-gap/repro_rules.py" in f for f in js["flags"]), js["flags"])
    o = mkgap("work", {}, steps=("B1",))
    eng = (o / "req/D2/engine.out").read_text().replace("fetch: 14560 admissions in 364 windows",
                                                         "fetch: 14561 admissions in 364 windows", 1)   # (same length)
    (o / "req/D2/engine.out").write_text(eng)
    js = decide(o, refs)
    check("synthetic, SHOULD 5: D2 identical ids but other fetch admissions in think-s1: think-s1 IDS REPEAT, WORK DIFFERS; "
          "B1 NOT DECIDED (IDS REPEAT, WORK DIFFERS), not REPEATS; the work INFO names 'admissions'",
          js["steps"]["B1"]["reqs"]["think-s1"]["status"] == "IDS REPEAT, WORK DIFFERS"
          and js["steps"]["B1"]["verdict"] == "NOT DECIDED" and js["steps"]["B1"]["pattern"] == "IDS REPEAT, WORK DIFFERS"
          and any("think-s1: work - D1 vs D2 (identical ids): work differs in admissions" in x for x in js["info"]),
          (js["steps"]["B1"]["reqs"]["think-s1"], [x for x in js["info"] if "work" in x][:2]))
    print(f"repro selftest: {n[0]} checks, {len(fails)} failure(s)" + (": " + "; ".join(fails) if fails else ""))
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
    sub("plan", "out")
    p = sub("argcheck", "exe", "config")
    p.add_argument("--arm", required=True, choices=[a for _, a in STEPS])
    p.add_argument("--mock-env")
    p = sub("startline", "englog")
    p.add_argument("--arm", required=True, choices=[a for _, a in STEPS])
    p.add_argument("--config", required=True)
    p.add_argument("--engine-out")
    sp.add_parser("sched").add_argument("startdir")
    p = sp.add_parser("step")
    p.add_argument("outdir")
    p.add_argument("--step", required=True, choices=[s for s, _ in STEPS])
    sp.add_parser("rules").add_argument("out")
    p = sp.add_parser("decide")
    p.add_argument("outdir")
    p.add_argument("--quiet", action="store_true")
    p = sp.add_parser("synth")
    p.add_argument("outdir")
    p.add_argument("--tag", required=True)
    sp.add_parser("selftest").add_argument("scratch")
    a = ap.parse_args()
    if a.cmd == "selftest":
        return selftest(a.scratch)
    return {"plan": cmd_plan, "argcheck": cmd_argcheck, "startline": cmd_startline, "sched": cmd_sched, "step": cmd_step,
            "rules": cmd_rules, "decide": cmd_decide, "synth": cmd_synth}[a.cmd](a)


if __name__ == "__main__":
    sys.exit(main())
