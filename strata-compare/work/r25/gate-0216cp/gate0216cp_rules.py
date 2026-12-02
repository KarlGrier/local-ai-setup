#!/usr/bin/env python3
"""gate0216cp_rules.py - r25 (written 2026-11-20 at the desk, NOT RUN on gate data; only its selftest ran, on the stored records
and on synthetic data): THE COUPLING GAP of the v0.2.16 port. Karl 11-20 ~07:05: "Isolate the coupling source first, then pick
the rule." A DIAGNOSTIC gap on the diagnostic engine engine-r25p0216rr (branch r25-port0216-rr, 44 commits, never served): WHICH
part of v0.2.16's verify window makes a KEPT row's logits depend on the REJECTED rows' tokens - the fixtures gate's NOT DECIDED
premise (results/r25/GATE-FX-RESULT-1120.md: FX vs FXalt first differ at request 0 window 1 row 0, pos 24224, L/X) - and OF
WHICH KIND it is (Karl's question): MODEL STATE (rejected work reaches a kept row's recurrent / GDN state, KV, PLE history,
logits or sampling AS DATA: the FAIL kind) or CACHE / PLACEMENT (it only changes which cache slot, device or kernel shape serves
a kept row: rounding only, judged with the divergence rule). The driver: work/r25/gate-0216cp/gap-gate0216cp.sh (started by
gate-start.sh); the record harness: work/r25/gate-0216fx/fwfx.py (READ ONLY); the client: work/r23/confirm-0213/confirm_client.py
(r24 A1's fallback set). Written down BEFORE any run; the driver freezes this text (and the sha256 of every file the gap runs)
into the gap's rules.txt before the gap opens; `decide` flags a later change. NOTHING SWITCHES: 8080 stays the daily.

THE SUSPECTS (the desk: results/r25/GATE-CP-1120.md has the source lines), each with the EXISTING engine switch that removes
it and its class. CLASS = the mechanism: PLACEMENT = which kernel shape / device / split computes a kept row (its own inputs and
weights; only the float addition order moves: rounding-level); CACHE = which cache slot or resident copy serves it (the same
bytes: bit-neutral); MODEL STATE = a kept row's computation reads data derived from another row's tokens.
  mt   THE CPU POOL'S GROUP-SIZE RULE (#152). The pool computes each CPU expert once per window over the nt window rows routed to
       it; at nt = 1 ggml's one-token dot (or the 512-bit one-token rows), at nt >= 2 the multi-token 16-lane kernels, which
       "round differently alone than in a group". A rejected row routed to a kept row's CPU expert changes nt. Switch
       STRATA_IQ_MT_MIN=1 (the multi-token kernels for every group, gate/up and the IQ4_NL down rows: each token's rows the
       same alone and in a group). Class PLACEMENT (kernel shape) -> rounding-level. The PRIME suspect: the engine's own
       comment says greedy output "can depend on how many drafts a verify window held".
  old  THE GPU EXPERTS' MULTI-ENTRY KERNELS (CUDA0's resident set and CUDA1's 3300 helper experts: native_expert_grouped, up to
       4 entries a pass; per entry the same calls in the same order BY DESIGN). Switch STRATA_OLD_IQ_MMVQ=1 (the per-column /
       per-entry kernels, "bitwise equal to the new ones"). Class PLACEMENT (kernel shape) -> rounding-level. Not expected.
  att  THE QSA SPLIT TENSOR-CORE ATTENTION (P2: STRATA_QSA_SPLIT_ATTN=1): a row's own selected cells split over up to 20
       blocks, the count from n_q and the SM count only. Switch STRATA_QSA_SPLIT_ATTN=0 (qsa_decode_attn_batch). The block
       selection (scores, top-k) is per row and reads only the row's completed blocks and the dead key; no switch makes the
       attention dense. Class: row-independent by design; if this pair alone removes the coupling, a row reads another row's
       K/V or partials -> MODEL STATE (suspected: desk before any rule). Not expected.
  dec  THE BATCHED (MULTI-ROW) DENSE LAUNCHES (STRATA_DEC_BATCH, default on: the PLE projections, the residual writes, the QSA
       projections / norm-RoPE / K-V and indexer appends, the router, the combine - "every row's arithmetic is the single-token
       call's"). Switch STRATA_DEC_BATCH=0 (token by token). Class: row-wise by design; if this pair alone removes it, a
       batched kernel reads across rows -> MODEL STATE (suspected: desk). Not expected.
  NOT SWITCHED (no switch, or not active at the first changed window; named in the note): KV streaming (--kv-resident 32768:
  CACHE, exact copies; nothing is evicted below 32768 cells, request 0 is at 24224), the expert cache (PROFILE, no eviction,
  --adapt-swaps 0, STRATA_ADAPT_FETCH=0: no admission in a window; frozen, CACHE), the device plan (E-6: off here - it needs
  STRATA_VERIFY_DEVICE_PLAN=1, which P2 does not set), the pool's task split (bit-neutral by pool_determinism), STRATA_ROUTE_TAIL_SKIP (pinned 0; on, it would be MODEL
  STATE), the GDN recurrence and conv (token by token from the window's untouched state), the PLE history (row by row), the HC
  read, the head and the dense mmvq (per column at a fixed T).

THE FORM. Every arm = the fixtures gate's replay arm (P2's test form, results/r25/port0216/r25-port0216-s2.json, switch_rules.py
test_form; exe engine-r25p0216rr/strata; THE FROZEN FORM --expert-cache 2500 --pcie-frac 0 --adapt-swaps 0 and
STRATA_ADAPT_FETCH=0; STRATA_DEBUG=1; the lookup as served (--spec 7); STRATA_WINDOW_REPLAY = its source,
STRATA_WINDOW_RECORD = rec/TAG.wrec, STRATA_WINDOW_RECORD_LOGITS=8) + ITS SWITCH SET, nothing else; no STRATA_WINDOW_FAULT.
THE SOURCES are the fixtures gate's stored files (run 2, 11-20 02:06-02:26; sha256 pinned in SOURCES below), copied into the gap's
own folder before it opens: fw/FX.wrec, fw/FXalt.wrec, fw/FXalt.changes.json (the 7 fixture windows' 12 rejected rows), and as
references ref/rec/FX.wrec / ref/rec/FXalt.wrec (that gate's own FX / FXalt replays) and ref/req/RECL/rec.jsonl (its client's ids).
FIDELITY: a replay forces the recorded windows (rows, accepted count, bonus); the engine never compares its own picks with the
record, so a switch that changes the arithmetic still follows them (its MISMATCH line is about windows / tokens / finish only). If
a switched replay refuses or mismatches anyway (line_ / fid_ FAIL), its pair is NOT AVAILABLE, named; the fallback is a NEXT gap:
a fresh record under that switch (RECL_sw, live), fwfx.py fixtures on it (the same alt writer), then its FX / FXalt pair.

0 BEFORE THE GAP (no GPU; REQUIRED; a failure is a refusal before anything starts):
  build_rr, buildopts_rr   as the fixtures gate (engine e14b5649ca2b = its SHA256 file = strata-r25p0216rr/build-rr/strata;
             SOURCE "v0.2.16 + 44 commits (branch r25-port0216-rr HEAD)"; the tree clean; build-rr's configure log 8-row windows and
             STRATA_DIAG_FAULTS=ON; CMakeCache DIAG_FAULTS ON, OWN_CPU_QUANT OFF, no MMQ; the X / %.9g formats in the binary)
  src        `sources`: the six stored files = their pinned sha256, copied, the copies identical; the four records complete
             (fwfx validate); the changes file's first window (decode order) = request 0 window 1, kept 1 (pos 24224); and THE
             PREMISE ON THE STORED REFERENCES: this file's rule on ref FX vs ref FXalt says KEPT (the coupling to isolate)
  cfg        `configs make` + `configs check`: every arm = its recipe now; P2 = its recipe of the s1 config (gate 2B's
             make_configs0216s2b.py s2_problems, read only); every arm differs from P2's test form ONLY by the exe, the log, the
             comment, the frozen form, STRATA_DEBUG, its record / replay / logits keys and its switch set (each switch's value
             different from P2's)
  pins       PINS2 on r25-port0216-s2.json (gate 2B's gate0216s2b_rules.py pin_problems, read only)
  reqplan    confirm0213_rules.py plan (its fallback set: R1-s1, R4-s1, R4-s2 - r24 A1's)
1 THE ARMS (each a fresh test server on 127.0.0.1:8081; the required eleven in this order, then the optional one as time allows):
    FX0               replay FX, no switch: THE BASELINE IN THIS GAP - bit for bit the fixtures gate's stored FX replay means
                      this gap reproduces it, so the stored pair's KEPT (the coupling) holds here
    FXmt FXaltmt      replay FX / FXalt + STRATA_IQ_MT_MIN=1                  the pair "mt"   (the prime suspect first)
    FXall FXaltall    replay FX / FXalt + all four switches                   the pair "all"  (THE CONTROL: the premise CAN hold)
    FXold FXaltold    + STRATA_OLD_IQ_MMVQ=1                                  the pair "old"
    FXatt FXaltatt    + STRATA_QSA_SPLIT_ATTN=0                               the pair "att"
    FXdec FXaltdec    + STRATA_DEC_BATCH=0                                    the pair "dec"
    FXallrep          replay FX + all four (optional INFO: determinism under the control's switches)
  EVERY START: envchk (exactly one engine of engine-r25p0216rr's sha, the config's env exactly - its switches included - and no
  other STRATA_* key, 2 GPUs, argv = [exe, --serve, *the config's args with its user_args last], the parent server.py names the
  config); lines (exactly one "engine started" line = the config's command line, the EXACT-sampling line, no fatal line, no PCIe
  probe / share line, no fetch line and no admissions, the slot counts, the record's start line, the replay's start line naming
  its source, one "replayed recorded request" line per recorded request, no refusal / MISMATCH / STOPPED line, no
  STRATA_WINDOW_FAULT line); the driver's watch (foreign GPU users, the standing swap rule, the 12 GB floor, the time limit, a
  leftover, a kernel check). EVERY RECORD (CPU, during the gap): rec_ (fwfx validate), fault_ (no fault key), fid_ (its own
  record = its source's windows), rows_ (one L line of K = 8 ids and one X line for every row, every W line's '| g' picks), same_
  (the client's generated ids = the fixtures gate's RECL's).
2 THE RULE, per pair (CPU, after the gap; fwfx.py twin with fw/FXalt.changes.json, and the first changed window's rows read
  directly). THE FIRST CHANGED WINDOW = the changes file's first window in decode order (request 0 window 1, kept 1 at the desk).
    REMOVED  every kept row of the first changed window (row 0 there) BYTE-IDENTICAL in the two records: its '| g' pick, its L line
             (8 ids at %.9g) and its X line (the full-row hash), and nothing differs before that window -> THIS SWITCH SET REMOVES
             THE COUPLING THERE. (review 11-20 MUST 1) The pair is then judged over THE WHOLE REPLAY too (fwfx twin): identical
             everywhere = a CLEAN removal; otherwise "REMOVED AT THE FIRST CHANGED WINDOW, THE PAIR DIFFERS LATER" with its first
             later difference and fwfx's class - after / ambiguous: a leak reading (the MODEL STATE kind), in-window: another
             source at a later changed window. If the CPU rule were the only source, a removing pair must be identical
             everywhere: the committed state after each changed window is then bit-equal (and requests 2-3's KV streaming is exact
             copies)
    KEPT     a kept row of the first changed window differs (g, L or X) -> the coupling survives this switch set
    NA       an arm of the pair not ok (any start or record gate), not compared, NOT TWINS, a kept row without its L / X line, or a
             difference BEFORE the first changed window (non-determinism)
  EVIDENCE that the coupling is present IN THIS GAP (needed before a removal counts): FX0 byte-identical to the stored FX
  ("cross": then the stored pair's KEPT holds here), or any pair of this gap KEPT.
  INFO beside it, never deciding: the twin class over the whole replay of a KEPT pair; "bits": each switch arm's FX against the fixtures gate's stored FX replay (does the
  switch move any bit on this replay); FXall against FXallrep; "base": this rule on the stored FX vs FXalt (KEPT: the finding
  being isolated).
THE VERDICT (verdict.txt line 1), read in this order - the first that applies decides:
  1 COUPLING GAP NOT AVAILABLE (named): a required pre-gap check; a stop (kernel error, the priority rule); the slot counts not
    equal across the ok starts; every pair NA
  2 COUPLING NOT DECIDED (contradiction): a single switch's pair REMOVED while the ALL pair is KEPT
  3 COUPLING NOT DECIDED (no evidence in this gap): a pair REMOVED, but no pair of this gap KEPT and FX0 not byte-identical to
    the stored FX - the coupling is not shown to be present here
  4 COUPLING REMOVED AT THE FIRST CHANGED WINDOW (by <s>); THE PAIR DIFFERS LATER: <class> at <first later difference> - not
    isolated: desk (MUST 1): a single pair REMOVED there whose whole replay is not identical
  5 COUPLING ISOLATED: <the suspect(s) whose single-switch pair is REMOVED, every one identical over the whole replay> (with its
    class) - one clean removal, with the evidence, is enough; the ALL control need not have run
  6 COUPLING REMOVED AT THE FIRST CHANGED WINDOW ONLY BY ALL FOUR TOGETHER; THE PAIR DIFFERS LATER: ... - desk: no single pair
    REMOVED, all four single pairs KEPT, the ALL pair REMOVED there but not identical over the whole replay
  7 COUPLING ISOLATED TO A COMBINATION: no single pair REMOVED, all four single pairs KEPT, the ALL pair REMOVED and identical
    over the whole replay
  8 COUPLING NOT ISOLATED (the ALL control removes it; no single pair that ran does; not available: ...): some single pair NA
    (the ALL pair's later difference named beside it)
  9 COUPLING NOT ISOLATED (it survives all four switches at once: another source - desk): the ALL pair KEPT, no single REMOVED
  10 COUPLING GAP NOT AVAILABLE (no single pair removes it and the ALL control is not available: ...)
  (review LOW 4) Beside 4 / 5: more than one single pair REMOVED -> "[FLAG: more than one single switch removes it: desk]" on
  line 1 and a FLAG line in decision.txt (two sources or an overlap).
  Line 2 KARL'S QUESTION: only a CLEAN removal answers it - mt / old: PLACEMENT, rounding-level (the divergence rule); att / dec:
  MODEL STATE suspected (desk before any rule); a clean combination: each class; a removal that differs later: not answered (the
  later difference's reading named); otherwise not answered by this gap. Lines 3-6: the RULE per pair (with the whole replay for
  a removal), the rest of each pair, the bits INFO, the determinism INFO; line 7 NOTHING SWITCHES. Lines 1-4 go to Karl.

Subcommands (the driver calls them; Python: .venv/bin/python -I -B, nice 19; every gate subcommand takes --gate --gates):
  configs make OUTDIR --out O --log-dir D [--no-sha] / configs check OUTDIR [--no-sha]   pins CONFIG   window MINUTES
  sources OUT [--from DIR --pins F]   envchk EXE CONFIG --sha S [--mock-env F]   lines TAG CONFIG ENGLOG [SERVERLOG...] --facts F
  samework OUT TAG   source OUT TAG   arms [required|optional|all]   twins OUTDIR   rules OUT   decide OUTDIR [--quiet]
  selftest SCRATCH
"""
from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import importlib.util
import inspect
import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

sys.dont_write_bytecode = True
WS = Path("/home/USER/ai-speed-testing/strata-compare")
GD = WS / "work/r25/gate-0216cp"
FXD = WS / "work/r25/gate-0216fx"
FWFX = FXD / "fwfx.py"
FXR = FXD / "gate0216fx_rules.py"
FWH = WS / "work/r24/gaps/fw_harness.py"
S2B = WS / "work/r25/gate-0216s2b/gate0216s2b_rules.py"
S2BMK = WS / "work/r25/gate-0216s2b/make_configs0216s2b.py"
SWR = WS / "work/r23/switch-gap/switch_rules.py"
R24 = WS / "work/r24/gaps/r24_rules.py"
CRF = WS / "work/r23/confirm-0213/confirm0213_rules.py"
CLIENT = WS / "work/r23/confirm-0213/confirm_client.py"
WORKWIN = WS / "work/r24/schedule/workwin.py"
SRC_S1 = WS / "results/r25/port0216/r25-port0216-s1.json"
S2 = WS / "results/r25/port0216/r25-port0216-s2.json"
E_RR = WS / "engine-r25p0216rr"
W_RR = WS / "strata-r25p0216rr"
BRANCH, NCOMMITS = "r25-port0216-rr", 44
SRV2 = WS / "strata-r25p0216/terminal/serve/server.py"
FROZEN_ARGS = {"--expert-cache": "2500", "--pcie-frac": "0", "--adapt-swaps": "0"}
FROZEN_ENV = {"STRATA_ADAPT_FETCH": "0"}
HARNESS_ENV = {"STRATA_DEBUG": "1"}
K_LOGITS = "8"
STANDARD = {"temperature": 1.0, "top_p": 0.95, "top_k": 20, "min_p": 0.05}
REC_ENV, REP_ENV, LOG_ENV, FAULT_ENV = ("STRATA_WINDOW_RECORD", "STRATA_WINDOW_REPLAY", "STRATA_WINDOW_RECORD_LOGITS",
                                        "STRATA_WINDOW_FAULT")
# THE STORED SOURCES: the fixtures gate's run 2 (11-20 02:06-02:26), copied into OUT before the gap. OUT path: (stored path under
# FX_OUT, sha256). The pins were read at the desk (11-20); a changed or moved file is a refusal, never a silent other source.
FX_OUT = WS / "results/r25/gate-0216fx"
SOURCES = {
    "fw/FX.wrec": ("fw/FX.wrec", "923fa709e53d5c9785fc7db17d6fd226f224fcc834cf919096b68f4019396e8b"),
    "fw/FXalt.wrec": ("fw/FXalt.wrec", "c90676bb00f8d1e4ca80a954adff950da5e788af626da98a0faf09ed71ca42ad"),
    "fw/FXalt.changes.json": ("fw/FXalt.changes.json", "ce2b590651110ba32c4af6c2462c422556bf807733ce54ebafd0f98acef36ace"),
    "ref/rec/FX.wrec": ("rec/FX.wrec", "ccaba46a17bcdd5dbde6814d3a3fc5f28c7203d9c807cea4d6dc329a0535bdab"),
    "ref/rec/FXalt.wrec": ("rec/FXalt.wrec", "c01a3897c9c84ae6d15e133e9c601b1aebca7ccbd13cbc71dd606227479208f4"),
    "ref/req/RECL/rec.jsonl": ("req/RECL/rec.jsonl", "8b51b40ab08b95d95873369f650dde1403d85fad2c9c2c4cce94399da14fa53a"),
}
CHANGES = "fw/FXalt.changes.json"
FIRST_CHANGED = (0, 1, 1)        # (request, window, kept rows) of the changes file's first window (the desk: pos 24224)
STORED_SLOTS = [3238, 3300]      # the fixtures gate's slot counts (CUDA0, CUDA1)
# THE SUSPECTS' SWITCHES (each an existing engine switch; the desk's reading in the docstring and the note)
SINGLES = ("mt", "old", "att", "dec")
SW = {"mt": {"STRATA_IQ_MT_MIN": "1"}, "old": {"STRATA_OLD_IQ_MMVQ": "1"}, "att": {"STRATA_QSA_SPLIT_ATTN": "0"},
      "dec": {"STRATA_DEC_BATCH": "0"}}
SW["all"] = {k: v for s in SINGLES for k, v in SW[s].items()}
SW_KEYS = set(SW["all"])
SW_SET_OF = {}   # (filled below: tag -> its switch keys, for the envchk line)
TITLE = {"mt": "the CPU pool's group-size rule (#152)", "old": "the GPU experts' multi-entry kernels",
         "att": "the QSA split tensor-core attention", "dec": "the batched dense launches", "all": "all four switches"}
CLASS = {
    "mt": ("PLACEMENT", "the CPU pool picks the one-token or the multi-token kernel by how many window rows share a CPU expert: the "
                        "kept row's own inputs and weights, a different float addition order - rounding-level, judged with the "
                        "divergence rule"),
    "old": ("PLACEMENT", "the GPU experts' kernel shape (entries per pass): the kept row's own inputs and weights - rounding-level, "
                         "judged with the divergence rule"),
    "att": ("MODEL STATE (suspected)", "the split attention reads only a row's own cells by design: a coupling there means a row "
                                       "reads another row's K/V or partials - desk before any rule"),
    "dec": ("MODEL STATE (suspected)", "the batched launches are row-wise by design: a coupling there means a kernel reads across "
                                       "rows - desk before any rule"),
}
# (tag, replay source FX | FXalt, switch set or None, required = in the run's deadline chain) - the baseline, the prime suspect,
# the control
ARMS = [("FX0", "FX", None, True), ("FXmt", "FX", "mt", True), ("FXaltmt", "FXalt", "mt", True), ("FXall", "FX", "all", True), ("FXaltall", "FXalt", "all", True),
        ("FXold", "FX", "old", True), ("FXaltold", "FXalt", "old", True), ("FXatt", "FX", "att", True),
        ("FXaltatt", "FXalt", "att", True), ("FXdec", "FX", "dec", True), ("FXaltdec", "FXalt", "dec", True),
        ("FXallrep", "FX", "all", False)]
ARM = {t: (s, w, r) for t, s, w, r in ARMS}
SW_SET_OF.update({t: tuple(SW[w]) if w else () for t, _s, w, _r in ARMS})
PAIRS = [("mt", "FXmt", "FXaltmt"), ("all", "FXall", "FXaltall"), ("old", "FXold", "FXaltold"), ("att", "FXatt", "FXaltatt"),
         ("dec", "FXdec", "FXaltdec")]
# INFO comparisons (no changes file: identical or not): (name, A, B), OUT-relative records
INFOS = [("bits_" + s, f"rec/FX{s}.wrec", "ref/rec/FX.wrec") for s in ("mt", "all", "old", "att", "dec")] + \
        [("cross", "rec/FX0.wrec", "ref/rec/FX.wrec"), ("det_all", "rec/FXall.wrec", "rec/FXallrep.wrec")]
REQUIRED_PRE = ["build_rr", "buildopts_rr", "cfg", "pins", "reqplan", "src"]
START_FAIL = ("env_", "line_", "fatal_", "rec_", "fault_")
START_VOID = ("foreign_", "void_", "swap_", "rc_", "timeout_", "mem_", "skip_")
REPLAY_GATES = ("fid_", "rows_", "same_")
STOP_KEYS = ("kstop", "kfail", "priority")
NEXT_LINE = ("NOTHING SWITCHES: the coupling gap is a diagnostic on engine-r25p0216rr, which is never served; the daily stays "
             "P028x; the fixtures' rule (rule (c) in a mode without the coupling, or rule (b)) is Karl's pick after this")
GATE_TAG_RE = re.compile(r" \[gcp \d\d-\d\d \d\d:\d\d(?::\d\d)?\]$")
RULE_FILES = [GD / "gap-gate0216cp.sh", GD / "gate0216cp_rules.py", GD / "gate-start.sh", FWFX, FXR, FWH, R24, S2B, S2BMK, SWR,
              CRF, CLIENT, WS / "work/r23/switch-gap/c2_client.py", WS / "work/r23/afetch-gap/afetch_rules.py",
              WS / "bringup/lib/with_server.sh", WS / "bringup/lib/srv.sh", WS / "bringup/lib/kcheck.sh", WS / "work/r22/port_gap4.sh",
              WORKWIN, WS / "results/r25/port/build-r25p0216rr.sh", SRC_S1, S2]
R_STARTED = re.compile(r"^\[strata\] \d{4}-\d\d-\d\d \d\d:\d\d:\d\d engine started: (.*)$", re.M)
R_EXACT = re.compile(r"^strata mtp: EXACT speculative sampling on \(STRATA_SPEC_EXACT\)", re.M)
R_FATAL = re.compile(r"fatal GPU error|no progress for [0-9]+ s during a request|the engine had stopped \(exit code|became non-finite")
R_FETCH = re.compile(r"^strata serve: STRATA_ADAPT_FETCH", re.M)
R_ADM = re.compile(r"strata serve: fetch: (\d+) admissions in (\d+) windows")
R_PROBE = re.compile(r"PCIe probe")
R_SHARE = re.compile(r"PCIe share: ")
R_SLOTS = re.compile(r"expert cache (\d+) slots")
R_C1 = re.compile(r"CUDA1: (\d+) additional experts")
R_RECLINE = re.compile(r"^strata serve: STRATA_WINDOW_RECORD (\S+): every decode window is written[^\n]*$", re.M)
R_REPLINE = re.compile(r"^strata serve: STRATA_WINDOW_REPLAY (\S+): (\d+) requests, (\d+) windows, replayed in order", re.M)
R_REPLAYED = re.compile(r"STRATA_WINDOW_REPLAY: request \d+ replayed recorded request \d+: \d+ windows")
R_REPBAD = re.compile(r"ERR replay|MISMATCH - not a faithful replay|STOPPED after \d+ of its \d+ recorded windows|the decode left "
                      r"the recorded history|committed rows differ from the record|STRATA_WINDOW_REPLAY: request \d+ REFUSED")
R_ANYFAULT = re.compile(r"STRATA_WINDOW_FAULT")
_M = {}


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def mod(key):
    """the read-only modules: fwfx, the fixtures gate's rules (served_args, envchk_problems), fw_harness, gate 2B's rules
    (window_ok, pin_problems) and config maker, switch_rules (test_form), r24_rules (samework)"""
    paths = {"fwfx": FWFX, "fxr": FXR, "fwh": FWH, "s2b": S2B, "s2bmk": S2BMK, "swr": SWR, "r24": R24}
    if key not in _M:
        _M[key] = load(f"{key}_gcp", paths[key])
    return _M[key]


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


# ------------------------------------------------------------------------------------------------ the configs
def set_arg(args, k, v):
    if k in args:
        args[args.index(k) + 1] = v
    else:
        args += [k, v]


def arg_of(c, k):
    a = [str(x) for x in c.get("args", [])]
    return [a[i + 1] if i + 1 < len(a) else None for i, x in enumerate(a) if x == k]


def source_path(o, src):
    return str(Path(o) / "fw" / f"{src}.wrec")


def recipe(tag, o, log_dir, src_s2=S2):
    """an arm's config: P2's test form + the exe + the frozen form + STRATA_DEBUG=1 + the replay / record / logits keys + its
    switch set (the fixtures gate's replay arm, its fault key never set)"""
    src, sw, _req = ARM[tag]
    c = mod("swr").test_form(Path(src_s2))
    c["exe"] = str(E_RR / "strata")
    c["log"] = str(Path(log_dir) / f"engine-g0216cp-{tag}.log")
    args = [str(x) for x in c.get("args", [])]
    for k, v in FROZEN_ARGS.items():
        set_arg(args, k, v)
    c["args"] = args
    env = dict(c.get("env", {}), **FROZEN_ENV, **HARNESS_ENV)
    env[REC_ENV] = str(Path(o) / "rec" / f"{tag}.wrec")
    env[REP_ENV] = source_path(o, src)
    env[LOG_ENV] = K_LOGITS
    if sw:
        env.update(SW[sw])
    c["env"] = env
    c["_comment"] = (f"r25 v0.2.16 coupling gap (work/r25/gate-0216cp/gate0216cp_rules.py): arm {tag} = the fixtures gate's replay "
                     f"arm (P2's test form on the DIAGNOSTIC engine engine-r25p0216rr in the frozen form) replaying fw:{src}"
                     + (f" with the switch set '{sw}' ({', '.join(f'{k}={v}' for k, v in SW[sw].items())})" if sw else ", no switch")
                     + ". Never served.")
    return c


def config_problems(cf, no_sha=False):
    bad = []
    try:
        man = json.loads((Path(cf) / "manifest.json").read_text())
    except (OSError, ValueError):
        return ["manifest.json missing"]
    o, log_dir, s2 = man["out"], man["log_dir"], Path(man.get("src_s2") or S2)
    s1 = Path(man.get("src_s1") or SRC_S1)
    for nm, p in (("s1", s1), ("s2", s2)):
        if not p.exists() or sha(p) != man.get("_shas", {}).get(nm):
            bad.append(f"{p.name} changed since the configs were made")
    if bad:
        return bad
    base = mod("swr").test_form(s2)
    be = base.get("env", {})
    for s in SINGLES:   # (each switch must change P2: a P2 that already had it would make the arm a copy of the fixtures gate's)
        for k, v in SW[s].items():
            if be.get(k) == v:
                bad.append(f"the switch {k}={v} ('{s}') is already P2's value - the arm would change nothing")
    bad += [f"P2: {x}" for x in mod("s2bmk").s2_problems(s2, s1)]   # (gate 2B's / 2A's: P2 = its recipe of the s1 config)
    for tag, src, sw, _req in ARMS:
        p = Path(cf) / f"{tag}.json"
        if not p.exists():
            bad.append(f"{tag}: config missing")
            continue
        c = json.loads(p.read_text())
        want = recipe(tag, o, log_dir, s2)
        d = sorted(k for k in set(c) | set(want) if k != "_comment" and c.get(k) != want.get(k))
        if d:
            bad.append(f"{tag}: differs from its recipe now in {d}")
            continue
        top = sorted(k for k in set(c) | set(base) if k not in ("exe", "log", "env", "args", "_comment") and c.get(k) != base.get(k))
        if top:
            bad.append(f"{tag}: differs from P2's test form beyond exe / log / env / args in {top}")
        ba, ca = [str(x) for x in base.get("args", [])], c["args"]
        for k, v in FROZEN_ARGS.items():
            if arg_of(c, k) != [v]:
                bad.append(f"{tag}: {k} {arg_of(c, k)} (want [{v!r}])")
        rest_c = [x for i, x in enumerate(ca) if not (x in FROZEN_ARGS or (i > 0 and ca[i - 1] in FROZEN_ARGS))]
        rest_b = [x for i, x in enumerate(ba) if not (x in FROZEN_ARGS or (i > 0 and ba[i - 1] in FROZEN_ARGS))]
        if rest_c != rest_b:
            bad.append(f"{tag}: its args are not P2's apart from the frozen form")
        e = c["env"]
        mine = SW[sw] if sw else {}
        diff = sorted(k for k in set(e) | set(be) if e.get(k) != be.get(k))
        allowed = set(FROZEN_ENV) | set(HARNESS_ENV) | {REC_ENV, REP_ENV, LOG_ENV} | set(mine)
        if set(diff) - allowed:
            bad.append(f"{tag}: env differs from P2's beyond the frozen form, STRATA_DEBUG, its replay keys and its switches in "
                       f"{sorted(set(diff) - allowed)}")
        for k, v in dict(FROZEN_ENV, **HARNESS_ENV, **mine).items():
            if e.get(k) != v:
                bad.append(f"{tag}: {k}={e.get(k)} (want {v})")
        other = sorted(k for k in SW_KEYS - set(mine) if e.get(k) != be.get(k))
        if other:
            bad.append(f"{tag}: another suspect's switch set: {other}")
        if e.get(REC_ENV) != str(Path(o) / "rec" / f"{tag}.wrec"):
            bad.append(f"{tag}: {REC_ENV} {e.get(REC_ENV)}")
        if e.get(REP_ENV) != source_path(o, src) or e.get(LOG_ENV) != K_LOGITS:
            bad.append(f"{tag}: the replay keys {e.get(REP_ENV)} / {e.get(LOG_ENV)}")
        if FAULT_ENV in e:
            bad.append(f"{tag}: {FAULT_ENV}={e.get(FAULT_ENV)} (the coupling gap injects no fault)")
        if c.get("exe") != str(E_RR / "strata") or c.get("server") != str(SRV2):
            bad.append(f"{tag}: exe / server {c.get('exe')} / {c.get('server')}")
        if c.get("sampling") != STANDARD:
            bad.append(f"{tag}: sampling {c.get('sampling')}")
        if c.get("log") != str(Path(log_dir) / f"engine-g0216cp-{tag}.log"):
            bad.append(f"{tag}: log {c.get('log')}")
    if not no_sha:
        sf = E_RR / "SHA256"
        if not (E_RR / "strata").is_file() or not sf.is_file() or sha(E_RR / "strata", 12) != sf.read_text()[:12]:
            bad.append(f"{E_RR}/strata missing or not its SHA256 file's")
    return bad


def cmd_configs(a):
    cf = Path(a.outdir)
    if a.what == "make":
        cf.mkdir(parents=True, exist_ok=True)
        s2 = Path(a.src_s2) if a.src_s2 else S2
        for tag, *_ in ARMS:
            (cf / f"{tag}.json").write_text(json.dumps(recipe(tag, a.out, a.log_dir, s2), indent=1) + "\n")
        man = {"out": str(a.out), "log_dir": str(a.log_dir), "src_s2": str(s2), "src_s1": str(SRC_S1),
               "_shas": {"s1": sha(SRC_S1), "s2": sha(s2) if s2.exists() else None}}
        (cf / "manifest.json").write_text(json.dumps(man, indent=1) + "\n")
    bad = config_problems(cf, a.no_sha)
    line = (f"CONFIG CHECK OK: {len(ARMS)} arms = the fixtures gate's replay arm (P2's test form, r25-port0216-s2.json, its recipe "
            "of the s1 config, on engine-r25p0216rr in the frozen form + STRATA_DEBUG=1 + the replay / record / logits (8) keys) + "
            "each arm's switch set (mt STRATA_IQ_MT_MIN=1, old STRATA_OLD_IQ_MMVQ=1, att STRATA_QSA_SPLIT_ATTN=0, dec "
            "STRATA_DEC_BATCH=0, all four; FX0 none), each switch different from P2's, nothing else"
            + ("" if a.no_sha else "; the engine = its SHA256 file") if not bad else "CONFIG CHECK FAILED: " + "; ".join(bad))
    print(line)
    gate(a, "FAIL" if bad else "PASS", line[:500])
    return 1 if bad else 0


def cmd_pins(a):
    c = json.loads(Path(a.config).read_text())
    s = mod("s2b")
    kb, pb = s.pin_problems(c)
    bad = kb + pb
    npin, nkey = len(s.pins2()) + len(s.ARG_PINS), len(s.KEYS)
    line = f"{Path(a.config).name}: " + (f"all {npin} pins and all {nkey} keys (gate 2B's PINS2)" if not bad else
                                          f"{len(pb)} of {npin} pins and {len(kb)} of {nkey} keys missing or wrong: " + "; ".join(bad))
    print(line + (" -> PASS" if not bad else " -> FAIL"))
    gate(a, "FAIL" if bad else "PASS", line[:500])
    return 0


def cmd_arms(a):
    print(" ".join(t for t, _s, _w, r in ARMS if a.which == "all" or (r if a.which == "required" else not r)))
    return 0


def cmd_source(a):
    """the replay source of TAG in OUT (the driver's fid_ check)"""
    print(source_path(a.out, ARM[a.tag][0]))
    return 0


# ------------------------------------------------------------------------------------------------ the window (gate 2B's, CALLED)
def window_ok(minutes, now=None, ww_env=None):
    """gate 2B's window_ok, called through its rules file (not a copy): Karl's working window (workwin.py may-start MINUTES) AND
    the whole run inside 07:00-18:00 of a weekday - or inside Karl's 11-19 22:30 open night (KARL_NIGHT_1119, over since 07:00
    11-20). No other override stands in for the weekday clause."""
    return mod("s2b").window_ok(minutes, now, ww_env)


def cmd_window(a):
    now = None
    if os.environ.get("GCP_NOW"):          # (tests and the mock only; gate 2B's G2B_NOW under this gate's name)
        now = dt.datetime.strptime(os.environ["GCP_NOW"], "%Y-%m-%d %H:%M")
    ok, line = window_ok(a.minutes, now)
    print(line)
    gate(a, "INFO", line[:300])
    return 0 if ok else 2


# ------------------------------------------------------------------------------------------------ the stored sources
def first_changed(changes_path, rec):
    """the changes file's first window in REC's decode order: {req, seq, kept, T, src, rows} or None"""
    d = json.loads(Path(changes_path).read_text())
    keys = {(c["req"], c["seq"]): c for c in d["changed"]}
    for r in rec["reqs"]:
        for w in r["W"]:
            if (r["req"], w["seq"]) in keys:
                return keys[(r["req"], w["seq"])]
    return None


def sources(o, from_dir=None, pins=None):
    """(ok, line): the stored files = their pins, copied into O (the copies identical), the records complete, the changes file's
    first window the desk's (real pins only), and the premise on the stored references (this rule says KEPT there)"""
    F = mod("fwfx")
    src = Path(from_dir) if from_dir else FX_OUT
    want = {k: v[1] for k, v in SOURCES.items()}
    if pins:
        want = json.loads(Path(pins).read_text())
    bad = []
    for rel, (stored, _sha) in SOURCES.items():
        p = src / stored
        if not p.is_file():
            bad.append(f"{stored} missing in {src}")
            continue
        h = sha(p)
        if h != want.get(rel):
            bad.append(f"{stored}: sha256 {h[:12]} (pinned {str(want.get(rel))[:12]})")
            continue
        dst = Path(o) / rel
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(p, dst)
        if sha(dst) != h:
            bad.append(f"{rel}: the copy differs from {stored}")
    if bad:
        return False, "SOURCES NOT AVAILABLE: " + "; ".join(bad[:4])
    recs = {}
    for rel in ("fw/FX.wrec", "fw/FXalt.wrec", "ref/rec/FX.wrec", "ref/rec/FXalt.wrec"):
        try:
            recs[rel] = F.read_record(Path(o) / rel)
            pb = F.problems(recs[rel])
        except (OSError, ValueError) as e:
            pb = [f"{type(e).__name__}: {e}"]
        if pb:
            bad.append(f"{rel} is not a complete record: {pb[0]}")
    if bad:
        return False, "SOURCES NOT AVAILABLE: " + "; ".join(bad[:4])
    fc = first_changed(Path(o) / CHANGES, recs["fw/FX.wrec"])
    if fc is None:
        return False, "SOURCES NOT AVAILABLE: the changes file names no window of fw/FX.wrec"
    if pins is None and (fc["req"], fc["seq"], fc["kept"]) != FIRST_CHANGED:
        return False, f"SOURCES NOT AVAILABLE: the first changed window is {fc} (the desk's: request 0 window 1, kept 1)"
    base = rule_pair(recs["ref/rec/FX.wrec"], recs["ref/rec/FXalt.wrec"], Path(o) / CHANGES)
    if base["rule"] != "KEPT":
        return False, (f"SOURCES NOT AVAILABLE: the premise is not on the stored references - the rule on the fixtures gate's FX vs "
                       f"FXalt says {base['rule']} ({base['why']}), not KEPT")
    nch = len(json.loads((Path(o) / CHANGES).read_text())["changed"])
    return True, (f"SOURCES OK: the {len(SOURCES)} stored files of the fixtures gate (fw/FX, fw/FXalt + {nch} changed windows, "
                  f"ref/rec/FX, ref/rec/FXalt, ref/req/RECL) = their pinned sha256, copied; the records complete; the first changed "
                  f"window request {fc['req']} window {fc['seq']} (kept {fc['kept']}); the premise on the stored references: "
                  f"{base['why']}")


def cmd_sources(a):
    try:
        ok, line = sources(a.out, a.from_dir, a.pins)
    except (OSError, ValueError, KeyError, StopIteration) as e:
        ok, line = False, f"SOURCES NOT AVAILABLE: {type(e).__name__}: {e}"
    print(line)
    gate(a, "PASS" if ok else "FAIL", line[:500])
    return 0 if ok else 1


# ------------------------------------------------------------------------------------------------ every start
def proc_env(pid):
    d = Path("/proc") / str(pid)
    env = dict(x.split("=", 1) for x in (d / "environ").read_bytes().decode("utf-8", "replace").split("\0") if "=" in x)
    argv = [x for x in (d / "cmdline").read_bytes().decode("utf-8", "replace").split("\0") if x != ""]
    ppid = int((d / "stat").read_text().rsplit(")", 1)[1].split()[1])
    return env, argv, ppid


def served_args(cfg):
    """the fixtures gate's served_args (read only): the engine's args as the server passes them - user_args last"""
    return mod("fxr").served_args(cfg)


def envchk_problems(procs, cfg_path, cfg, sha_pin):
    """the fixtures gate's envchk_problems (read only): exactly one engine, the pinned sha, the config's env exactly and no other
    STRATA_* key (the switches are part of the config's env: a missing or an extra one fails), 2 GPUs, the served argv, the parent"""
    return mod("fxr").envchk_problems(procs, cfg_path, cfg, sha_pin)


def cmd_envchk(a):
    cfg_path = os.path.abspath(a.config)
    cfg = json.loads(Path(cfg_path).read_text())
    exe = os.path.realpath(a.exe)
    procs = []
    if a.mock_env:
        for p in json.loads(Path(a.mock_env).read_text())["procs"]:
            procs.append((p.get("pid", "mock"), p.get("env", {}), p.get("argv", []), p.get("sha12"), p.get("parent_argv", []),
                          p.get("parent_env", {})))
    else:
        for d in Path("/proc").iterdir():
            if not d.name.isdigit():
                continue
            try:
                if os.readlink(d / "exe") != exe:
                    continue
                env, argv, ppid = proc_env(d.name)
                penv, pargv, _ = proc_env(ppid)
                procs.append((d.name, env, argv, sha(d / "exe", 12), pargv, penv))
            except (OSError, ValueError, IndexError):
                continue
    for pid, env, argv, sha12, _pa, _pe in procs:
        print(f"engine pid {pid}: binary {sha12}, {len([k for k in env if k.startswith('STRATA_')])} STRATA_* keys, {len(argv) - 1} args")
    bad = envchk_problems(procs, cfg_path, cfg, a.sha)
    e = cfg.get("env", {})
    sws = ", ".join(f"{k}={e[k]}" for k in sorted(SW_KEYS) if k in e and k in SW_SET_OF.get(Path(cfg_path).stem, ())) or "none"
    line = (f"ENGINE OK ({Path(cfg_path).stem}): 1 engine, binary {a.sha}, the config's env exactly (no other STRATA_*; switches: "
            f"{sws}; FAULT unset), 2 GPUs, argv = [exe, --serve, *args], the parent server.py names the config" if not bad else
            f"ENGINE CHECK FAILED ({Path(cfg_path).stem}) - the start is not the arm: " + "; ".join(bad))
    print(line)
    gate(a, "PASS" if not bad else "FAIL", line[:500])
    return 0 if not bad else 1


def line_problems(text, server, cfg, tag):
    """[problem], facts of one start's engine-log slice (TEXT) and server log (SERVER) - the fixtures gate's replay-arm lines"""
    bad, facts = [], {}
    both = text + "\n" + (server or "")
    st = R_STARTED.findall(text)
    if len(st) != 1:
        bad.append(f"{len(st)} 'engine started' line(s) (want 1)")
    elif st[0].split() != [cfg["exe"], "--serve"] + served_args(cfg):   # (the server puts user_args last)
        bad.append("the engine's command line is not the config's (with its user_args last)")
    if not R_EXACT.search(text):
        bad.append("no EXACT-sampling start line")
    nf = len(R_FATAL.findall(both))
    if nf:
        bad.append(f"{nf} fatal line(s)")
    if R_PROBE.search(text):
        bad.append("a 'PCIe probe' line (the share was not pinned)")
    if R_SHARE.search(text):
        bad.append("a 'PCIe share:' line (the share moved)")
    if R_FETCH.search(text) or R_ADM.search(text):
        bad.append("a fetch start or admissions line (STRATA_ADAPT_FETCH=0: no fetch at all)")
    sl, c1 = R_SLOTS.findall(text), R_C1.findall(text)
    facts["slots"] = [int(sl[-1]) if sl else 0, int(c1[-1]) if c1 else 0]
    if not sl:
        bad.append("no 'expert cache N slots' line")
    rl = R_RECLINE.findall(text)
    if len(rl) != 1 or rl[0] != cfg["env"].get(REC_ENV):
        bad.append(f"the record's start line {rl} (want one naming {cfg['env'].get(REC_ENV)})")
    reps = R_REPLINE.findall(text)
    nrep = len(R_REPLAYED.findall(both))
    facts["replayed"] = nrep
    if len(reps) != 1 or reps[0][0] != cfg["env"].get(REP_ENV):
        bad.append(f"the replay's start line {[r[0] for r in reps]} (want one naming {cfg['env'].get(REP_ENV)})")
    else:
        facts["requests"], facts["windows"] = int(reps[0][1]), int(reps[0][2])
        if nrep != int(reps[0][1]):
            bad.append(f"{nrep} 'replayed recorded request' line(s) for the replay's {reps[0][1]} recorded requests")
    rb = R_REPBAD.findall(both)
    if rb:
        bad.append(f"{len(rb)} replay refusal / stop / MISMATCH line(s) ({rb[0]})")
    if R_ANYFAULT.search(both):
        bad.append("a STRATA_WINDOW_FAULT line (the coupling gap injects no fault)")
    return bad, facts


def cmd_lines(a):
    cfg = json.loads(Path(a.config).read_text())
    t = Path(a.englog).read_text(errors="replace") if Path(a.englog).exists() else ""
    sv = "".join(Path(f).read_text(errors="replace") + "\n" for f in (a.serverlog or []) if f and Path(f).exists())
    bad, facts = line_problems(t, sv, cfg, a.tag) if t else (["no engine-log slice"], {})
    if a.facts:
        Path(a.facts).parent.mkdir(parents=True, exist_ok=True)
        Path(a.facts).write_text(json.dumps(facts, indent=1) + "\n")
    line = (f"{a.tag}: the start lines as configured (slots {facts.get('slots')}, {facts.get('replayed', 0)} replayed)" if not bad
            else f"{a.tag}: " + "; ".join(bad))
    print(f"{line} -> {'PASS' if not bad else 'FAIL'}")
    gate(a, "PASS" if not bad else "FAIL", line[:500])
    return 0


def cmd_samework(a):
    """the client's generated ids = the fixtures gate's RECL's (its stored client records, copied to OUT/ref/req/RECL)"""
    ok, t = mod("r24").samework(a.out, "RECL", a.tag, str(Path(a.out) / "ref"))
    print(t)
    gate(a, "PASS" if ok else "FAIL", t[:400])
    return 0 if ok else 1


# ------------------------------------------------------------------------------------------------ the rule, the pairs, the verdict
def rule_pair(ra, rb, changes_path):
    """THE RULE on two replays' own records whose sources differ only in the changes file's rejected rows: {rule: REMOVED | KEPT |
    NA, why, rows (the first changed window's kept rows: g / L / X in A and B), twin (fwfx.py's whole-replay comparison)}"""
    F = mod("fwfx")
    tw = F.twin(ra, rb, F.load_changes(str(changes_path)))
    out = {"twin": tw}
    if tw["class"] == "structure":
        return dict(out, rule="NA", why=f"NOT TWINS: {tw['first']}")
    if tw["class"] == "before":
        return dict(out, rule="NA", why=f"non-determinism: a difference before the first changed window ({tw['first']})")
    fc = first_changed(changes_path, ra)
    if fc is None:
        return dict(out, rule="NA", why="no window of the changes file in the records")
    req, seq, kept = fc["req"], fc["seq"], fc["kept"]
    xa = next(r for r in ra["reqs"] if r["req"] == req)
    xb = next(r for r in rb["reqs"] if r["req"] == req)
    wa = next(w for w in xa["W"] if w["seq"] == seq)
    wb = next(w for w in xb["W"] if w["seq"] == seq)
    where = f"request {req} window {seq} (pos {wa['pos0']}, T {wa['T']}, kept {kept})"
    rows, diff = [], []
    for t in range(kept):
        ga, gb = (wa["g"] or [None] * wa["T"])[t], (wb["g"] or [None] * wb["T"])[t]
        la, lb = xa["Lraw"].get((seq, t)), xb["Lraw"].get((seq, t))
        Xa, Xb = xa["X"].get((seq, t)), xb["X"].get((seq, t))
        rows.append({"t": t, "g": [ga, gb], "L": [la, lb], "X": [Xa, Xb]})
        if None in (ga, gb, la, lb, Xa, Xb):
            return dict(out, rule="NA", rows=rows, why=f"{where}: kept row {t} without its '| g' pick, L line or X line")
        fd = [n for n, p, q in (("g", ga, gb), ("L", la, lb), ("X", Xa, Xb)) if p != q]
        if fd:
            diff.append(f"row {t} ({'/'.join(fd)})")
    if diff:
        return dict(out, rule="KEPT", rows=rows, why=f"{where}: kept {', '.join(diff)} differ - the coupling is still there")
    # (review 11-20 MUST 1) the whole replay: a removal is CLEAN only when the pair is identical everywhere (later None)
    later = None if tw["identical"] else {"class": tw["class"], "first": tw["first"], "diff_rows": tw.get("diff_rows")}
    return dict(out, rule="REMOVED", rows=rows, later=later,
                why=f"{where}: kept row(s) 0..{kept - 1} byte-identical (g, L at %.9g, X) - the coupling is gone there"
                    + ("; identical over the whole replay" if later is None else
                       f"; THE PAIR DIFFERS LATER: {later['class']} at {later['first']}"))


def rest_line(r):
    """the rest of a pair: fwfx's twin class over the whole replay"""
    tw = r.get("twin") or {}
    if not tw:
        return "not compared"
    if tw.get("identical"):
        return f"identical everywhere ({tw['rows'] - tw['masked']} rows compared, {tw['masked']} masked)"
    return (f"first difference {tw['class']} at {tw['first']}; {tw['diff_rows']} of {tw['rows'] - tw['masked']} compared rows "
            "differ")


def twins(o, gates_path=None):
    """every pair: THE RULE -> o/twin/NAME.json and the gate twin_NAME (REMOVED / KEPT / NOTAVAIL); base (the stored references)
    and every INFO comparison -> twin/NAME.json, gate info_NAME INFO; {name: result or None}"""
    F = mod("fwfx")
    o = Path(o)
    (o / "twin").mkdir(parents=True, exist_ok=True)
    ch = o / CHANGES
    res = {}
    gl = []
    for name, x, y in PAIRS + [("base", "ref:FX", "ref:FXalt")]:
        pa = o / "ref" / "rec" / f"{x[4:]}.wrec" if x.startswith("ref:") else o / "rec" / f"{x}.wrec"
        pb = o / "ref" / "rec" / f"{y[4:]}.wrec" if y.startswith("ref:") else o / "rec" / f"{y}.wrec"
        if not pa.exists() or not pb.exists() or not ch.exists():
            r = {"rule": "NA", "why": f"{x} vs {y}: not compared (a record or the changes file missing)"}
        else:
            try:
                r = rule_pair(F.read_record(pa), F.read_record(pb), ch)
            except (OSError, ValueError, KeyError, StopIteration) as e:
                r = {"rule": "NA", "why": f"{x} vs {y}: not compared ({type(e).__name__}: {e})"}
        r["a"], r["b"], r["rest"] = x, y, rest_line(r)
        res[name] = r
        (o / "twin" / f"{name}.json").write_text(json.dumps(r, indent=1) + "\n")
        st = ("INFO" if name == "base" else "REMOVED-FIRST" if r["rule"] == "REMOVED" and r.get("later") else
              {"REMOVED": "REMOVED", "KEPT": "KEPT"}.get(r["rule"], "NOTAVAIL"))   # (MUST 1: REMOVED-FIRST = differs later)
        gl.append(f"{'info_' if name == 'base' else 'twin_'}{name} {st} {x} vs {y}: {r['rule']} - {r['why']}; the rest: {r['rest']}"[:600])
    for name, x, y in INFOS:
        pa, pb = o / x, o / y
        if not pa.exists() or not pb.exists():
            r = {"identical": None, "line": f"{x} vs {y}: not compared (a record missing)"}
        else:
            try:
                tw = F.twin(F.read_record(pa), F.read_record(pb), {})
                nm = lambda q: ("stored " if q.startswith("ref/") else "") + Path(q).stem   # noqa: E731
                r = dict(tw, line=F.twin_line(tw, nm(x), nm(y)))
            except (OSError, ValueError, KeyError) as e:
                r = {"identical": None, "line": f"{x} vs {y}: not compared ({type(e).__name__}: {e})"}
        res[name] = r
        (o / "twin" / f"{name}.json").write_text(json.dumps(r, indent=1) + "\n")
        gl.append(f"info_{name} INFO {r['line']}"[:600])
    if gates_path:
        with open(gates_path, "a") as f:
            f.write("".join(x + "\n" for x in gl))
    return res


def cmd_twins(a):
    res = twins(a.outdir, Path(a.outdir) / "gates.txt")
    print("; ".join(f"{k}: {v.get('rule', 'identical' if v.get('identical') else '-' if v.get('identical') is None else 'differ')}"
                    for k, v in res.items()))
    return 0


def tw(o, name):
    p = Path(o) / "twin" / f"{name}.json"
    try:
        return json.loads(p.read_text())
    except (OSError, ValueError):
        return None


def arm_state(g, tag):
    """(ok, why): a start counts when none of its gates FAILed and its env / line / rec / fault / fid / rows / same gates PASSed"""
    st = lambda k: (g.get(k) or ("", ""))[0]   # noqa: E731
    bad = [f"{p}{tag}" for p in START_FAIL + START_VOID + REPLAY_GATES if st(f"{p}{tag}") == "FAIL"]
    if st(f"skip_{tag}") == "INFO":
        return False, "skipped"
    if bad:
        return False, ", ".join(bad) + " FAIL"
    need = ["env_", "line_", "rec_", "fault_"] + list(REPLAY_GATES)
    miss = [f"{p}{tag}" for p in need if st(f"{p}{tag}") != "PASS"]
    if miss:
        return False, ", ".join(f"{m} {st(m) or 'not written'}" for m in miss)
    return True, "ok"


def info_word(r):
    if r is None or r.get("identical") is None:
        return "not compared"
    return "identical" if r["identical"] else f"differ (first at {r.get('first')})"


def decide(o):
    o = Path(o)
    g = read_gates(o)
    st = lambda k: (g.get(k) or ("", ""))[0]   # noqa: E731
    det = lambda k: (g.get(k) or ("", ""))[1]   # noqa: E731
    na = []
    for k in REQUIRED_PRE:
        if st(k) != "PASS":
            na.append(f"{k} {st(k) or 'not run'}{(': ' + det(k)[:140]) if st(k) == 'FAIL' and det(k) else ''}")
    stops = [f"{k}: {det(k)[:120]}" for k in STOP_KEYS if st(k) in ("FAIL", "INFO") and k in g and (k != "priority" or st(k) == "FAIL")]
    if stops:
        na.append("stopped (" + "; ".join(stops) + ")")
    arms = {tag: arm_state(g, tag) for tag, *_ in ARMS}
    slots, flags = {}, []
    for tag, *_ in ARMS:
        try:
            f = json.loads((o / "lines" / f"{tag}.json").read_text())
            if arms[tag][0]:
                slots[tag] = tuple(f.get("slots") or ())
        except (OSError, ValueError):
            pass
    if len(set(slots.values())) > 1:
        na.append("the slot counts differ between the starts: " + ", ".join(f"{t} {s}" for t, s in slots.items()))
    elif slots and list(next(iter(slots.values()))) != STORED_SLOTS:
        flags.append(f"FLAG slots: this gap's slot counts {list(next(iter(slots.values())))} are not the fixtures gate's {STORED_SLOTS}: "
                     "the bits INFO against its stored FX is not like for like")
    T = {name: tw(o, name) for name, *_ in PAIRS + [("base",)]}
    I = {name: tw(o, name) for name, *_ in INFOS}
    R = {}
    for name, x, y in PAIRS:
        r = T[name]
        bad = [f"{t}: {arms[t][1]}" for t in (x, y) if not arms[t][0]]
        if bad:
            R[name] = ("NA", "; ".join(bad))
        elif r is None:
            R[name] = ("NA", f"{x} vs {y} not compared")
        else:
            R[name] = (r["rule"], r["why"])
    S = [s for s in SINGLES if R[s][0] == "REMOVED"]
    U = [s for s in SINGLES if R[s][0] == "NA"]
    ra = R["all"][0]
    cross = I.get("cross") or {}
    ev = [f"{n} KEPT" for n in R if R[n][0] == "KEPT"] + (["FX0 = the stored FX bit for bit"] if cross.get("identical") and arms["FX0"][0] else [])
    sw_txt = lambda s: ", ".join(f"{k}={v}" for k, v in SW[s].items())   # noqa: E731
    # (review 11-20 MUST 1) a REMOVED pair's whole replay: LATE = the removing pairs that are not identical everywhere
    LATE = {n: (T.get(n) or {}).get("later") for n in R if R[n][0] == "REMOVED" and (T.get(n) or {}).get("later")}
    LEAKW = {"after": "a rollback-leak reading (the MODEL STATE kind)",
             "ambiguous": "a leak reading (the MODEL STATE kind) or a second coupling",
             "in-window": "another source (a coupling at a later changed window)"}
    late_txt = lambda n: f"{n}: {LATE[n]['class']} at {LATE[n]['first']} ({LEAKW.get(LATE[n]['class'], 'a later difference')})"   # noqa: E731
    if na:
        v1 = "COUPLING GAP NOT AVAILABLE (" + "; ".join(na)[:700] + ")"
    elif all(R[n][0] == "NA" for n in R):
        v1 = "COUPLING GAP NOT AVAILABLE (every pair not available: " + "; ".join(f"{n}: {R[n][1][:80]}" for n in R)[:600] + ")"
    elif S and ra == "KEPT":
        v1 = (f"COUPLING NOT DECIDED (contradiction: {', '.join(S)} alone remove(s) it, all four switches together do not - see the "
              "determinism INFO)")
    elif S and not ev:
        v1 = (f"COUPLING NOT DECIDED (no evidence in this gap: {', '.join(S)} remove(s) it, but no pair of this gap is KEPT and FX0 "
              f"is not the stored FX bit for bit ({info_word(cross) if arms['FX0'][0] else 'FX0: ' + arms['FX0'][1]}) - the coupling "
              "is not shown to be present here)")
    elif S and any(s in LATE for s in S):
        v1 = (f"COUPLING REMOVED AT THE FIRST CHANGED WINDOW (by {', '.join(S)}); THE PAIR DIFFERS LATER: "
              + "; ".join(late_txt(s) for s in S if s in LATE) + " - not isolated: desk")
    elif S:
        v1 = ("COUPLING ISOLATED: " + " + ".join(f"{s} = {TITLE[s]} ({sw_txt(s)} removes it alone; class {CLASS[s][0]})" for s in S)
              + f" - {R[S[0]][1]}" + ("" if ra == "REMOVED" else f"; the ALL control {ra}" + (f" ({R['all'][1][:100]})" if ra == "NA" else ""))
              + f"; the evidence here: {', '.join(ev)}"
              # (re-review SHOULD 1) the ALL control removes it at the first changed window but differs later: say so on line 1
              + (f"; the ALL control removes it at the first changed window but DIFFERS LATER: {late_txt('all')} - desk"
                 if ra == "REMOVED" and "all" in LATE else ""))
        if ra == "REMOVED" and "all" in LATE:
            flags.append(f"FLAG all-later: the ALL control differs later ({late_txt('all')}) under an ISOLATED single: desk")
    elif ra == "REMOVED" and not U and "all" in LATE:
        v1 = ("COUPLING REMOVED AT THE FIRST CHANGED WINDOW ONLY BY ALL FOUR TOGETHER; THE PAIR DIFFERS LATER: " + late_txt("all")
              + " - desk")
    elif ra == "REMOVED" and not U:
        v1 = ("COUPLING ISOLATED TO A COMBINATION: no single switch removes it (mt, old, att, dec all KEPT), all four together do - "
              f"{R['all'][1]}")
    elif ra == "REMOVED":
        v1 = (f"COUPLING NOT ISOLATED (the ALL control removes it; no single pair that ran does; not available: "
              + "; ".join(f"{s}: {R[s][1][:100]}" for s in U) + ")"
              + (f"; the ALL pair differs later: {late_txt('all')}" if "all" in LATE else ""))
    elif ra == "KEPT":
        dl = info_word(I.get("det_all"))
        v1 = (f"COUPLING NOT ISOLATED (it survives all four switches at once: another source - desk; {R['all'][1]}; FXall vs "
              f"FXallrep {dl})")
    else:
        v1 = f"COUPLING GAP NOT AVAILABLE (no single pair removes it and the ALL control is not available: {R['all'][1][:200]})"
    if len(S) > 1 and not na and (v1.startswith("COUPLING ISOLATED: ") or v1.startswith("COUPLING REMOVED AT THE FIRST")):
        # (review 11-20 LOW 4) two single removals: two sources or an overlap (dec, for one, does not touch the MoE grouping)
        flags.append(f"FLAG singles: more than one single switch removes it ({', '.join(S)}): desk")
        v1 += " [FLAG: more than one single switch removes it: desk]"
    if v1.startswith("COUPLING REMOVED AT THE FIRST CHANGED WINDOW"):
        kq = ("KARL'S QUESTION: not answered - a later difference under the removing switch set ("
              + "; ".join(f"{n}: {LEAKW.get(LATE[n]['class'], 'a later difference')}" for n in LATE if n in S or not S)
              + ") - desk before any rule; the first changed window alone does not show that rejected work stops at rounding")
    elif v1.startswith("COUPLING ISOLATED: "):
        cls = sorted({CLASS[s][0] for s in S})
        if all(c == "PLACEMENT" for c in cls):
            kq = ("KARL'S QUESTION: PLACEMENT - " + "; ".join(f"{s}: {CLASS[s][1]}" for s in S) + ". Rejected work changes no kept "
                  "row's inputs; it moves which kernel shape computes it, so the kept rows' state bits move at the rounding level only "
                  "(rounding-level: the divergence rule)")
        else:
            kq = ("KARL'S QUESTION: " + " / ".join(cls) + " - " + "; ".join(f"{s}: {CLASS[s][1]}" for s in S))
    elif v1.startswith("COUPLING ISOLATED TO A COMBINATION"):
        kq = ("KARL'S QUESTION: a combination - " + "; ".join(f"{s} {CLASS[s][0]}" for s in SINGLES) + " (each alone leaves it: "
              "the desk names the mechanism before a class is final)")
    else:
        kq = "KARL'S QUESTION: not answered by this gap (" + v1.split(" (", 1)[0].lower() + ")"
    lines = [v1, kq]
    lines.append("RULE row 0 of the first changed window: " + " | ".join(
        f"{n} {R[n][0]}" + (f" ({R[n][1][:110]})" if R[n][0] != "REMOVED" else
                            f" AT THE FIRST CHANGED WINDOW, DIFFERS LATER ({LATE[n]['class']} at {LATE[n]['first']})" if n in LATE else
                            " (identical over the whole replay)")
        for n, *_ in PAIRS))
    lines.append("THE REST (fwfx twin over each pair): " + " | ".join(f"{n}: {(T[n] or {}).get('rest', 'not compared')}" for n, *_ in PAIRS))
    lines.append("INFO bits (each switch's FX against the fixtures gate's stored FX): " + " | ".join(
        f"{s}: {'moves no bit' if (I.get('bits_' + s) or {}).get('identical') else 'not compared' if (I.get('bits_' + s) or {}).get('identical') is None else 'moves bits (first at ' + str(I['bits_' + s].get('first')) + ')'}"
        for s in ("mt", "all", "old", "att", "dec")))
    lines.append(f"INFO determinism: FX0 (the baseline) vs the fixtures gate's FX {info_word(I.get('cross'))}; FXall vs FXallrep "
                 f"{info_word(I.get('det_all'))}; the rule on the fixtures gate's own FX vs FXalt (base): "
                 f"{(T.get('base') or {}).get('rule', 'not compared')} ({(T.get('base') or {}).get('why', '-')[:120]})")
    lines.append(NEXT_LINE)
    (o / "verdict.txt").write_text("\n".join(lines) + "\n")
    detail = ["THE COUPLING GAP (Karl 11-20: isolate the coupling source first, then pick the rule): " + v1, kq, ""]
    detail.append("ARMS: " + "; ".join(f"{t} {'ok' if ok else why}" for t, (ok, why) in arms.items()))
    detail.append("SLOTS: " + (", ".join(f"{t} {s}" for t, s in slots.items()) or "none read"))
    for name, x, y in PAIRS + [("base", "ref:FX", "ref:FXalt")]:
        r = T.get(name) or {}
        sw = SW.get(name, {})
        detail.append(f"PAIR {name} ({x} vs {y}{'; ' + ', '.join(f'{k}={v}' for k, v in sw.items()) if sw else ''}): "
                      + (f"{R[name][0]} - {R[name][1]}" if name in R else f"{r.get('rule', 'not compared')} - {r.get('why', '')}")
                      + f"; the rest: {r.get('rest', 'not compared')}"
                      + (("; differing rows: " + ", ".join(r["twin"]["where"][:6])) if r.get("twin", {}).get("where") else ""))
    for name, x, y in INFOS:
        detail.append(f"INFO {name} ({x} vs {y}): {(I.get(name) or {}).get('line', 'not compared')}")
    for k in [f"{p}{t}" for t, *_ in ARMS for p in ("rec_", "fid_", "rows_", "same_", "fault_")] + ["src"]:
        if k in g:
            detail.append(f"GATE {k} {st(k)} {det(k)[:220]}")
    detail += flags
    rs = rules_state(o)
    if rs:
        detail.append(f"FLAG rules: {rs}")
    detail.append(NEXT_LINE)
    (o / "decision.txt").write_text("\n".join(detail) + "\n")
    (o / "decision.json").write_text(json.dumps({"verdict": v1, "karl": kq, "lines": lines, "rule": {n: list(v) for n, v in R.items()},
                                                 "isolated": S, "arms": {t: list(v) for t, v in arms.items()},
                                                 "slots": {t: list(s) for t, s in slots.items()}, "pairs": T, "info": I,
                                                 "flags": flags}, indent=1) + "\n")
    (o / "result-line.txt").write_text(v1 + "\n")
    return v1


def cmd_decide(a):
    v1 = decide(a.outdir)
    if not a.quiet:
        print(Path(a.outdir, "decision.txt").read_text())
    print(v1)
    return 0


def rules_text():
    shas = "\n".join(f"  {sha(p, 12) if Path(p).exists() else 'MISSING     '}  {p}" for p in RULE_FILES)
    return __doc__ + "\nTHE FILES (sha256, first 12):\n" + shas + "\n"


def cmd_rules(a):
    Path(a.out).write_text(rules_text())
    print(f"rules frozen into {a.out}: {len(RULE_FILES)} files' sha256")
    return 0


def rules_state(o):
    """'' when every frozen file is unchanged since rules.txt, else the changed ones"""
    p = Path(o) / "rules.txt"
    if not p.exists():
        return "rules.txt missing"
    frozen = dict(reversed(x.split()) for x in p.read_text().split("THE FILES (sha256, first 12):\n", 1)[-1].splitlines() if x.strip())
    ch = [f for f, s in frozen.items() if not Path(f).exists() or sha(f, 12) != s]
    return ("changed since the freeze: " + ", ".join(Path(f).name for f in ch)) if ch else ""


# ------------------------------------------------------------------------------------------------ selftest
def coupled(tag, srcs):
    """the toy engine's rule for a synthetic gap: an arm's rows are coupled while one of the true sources SRCS is not removed by
    its switch set ('other' never is)"""
    sw = ARM[tag][1]
    have = set(SW[sw]) if sw else set()
    return any(s == "other" or not set(SW[s]) <= have for s in srcs)


def synth_stored(d):
    """a synthetic stored set (fwfx.py's toy engine; the stored references coupled, as the real ones are) + its pins file"""
    F = mod("fwfx")
    d = Path(d)
    shutil.rmtree(d, ignore_errors=True)
    (d / "rec").mkdir(parents=True)
    F.synth_recl(d / "RECL.wrec")
    ok, line = F.build_fixtures(d / "RECL.wrec", d / "fw")
    if not ok:
        raise ValueError(line)
    F.synth_replay(d / "fw" / "FX.wrec", d / "rec" / "FX.wrec", coupling=True)
    F.synth_replay(d / "fw" / "FXalt.wrec", d / "rec" / "FXalt.wrec", coupling=True)
    rec = F.read_record(d / "RECL.wrec")
    (d / "req" / "RECL").mkdir(parents=True)
    with open(d / "req" / "RECL" / "rec.jsonl", "w") as f:
        for n, r in zip(["R1-s1", "R4-s1", "R4-s2"], rec["reqs"]):
            f.write(json.dumps({"name": n, "ids": [t for w in r["W"] for t in w["commit"]], "prompt_tokens": r["n"]}) + "\n")
    pins = {rel: sha(d / stored) for rel, (stored, _s) in SOURCES.items()}
    (d / "pins.json").write_text(json.dumps(pins, indent=1) + "\n")
    return d / "pins.json"


def fake_gap(o, stored, srcs=("mt",), drop=(), knobs=None):
    """a gate folder from the toy engine: the stored set copied (sources), every arm's own record (coupled per SRCS), the gates the
    driver writes, the twins. KNOBS: {arm: dict(drop_x / k / nondet / leak)}; DROP: arms not run"""
    F = mod("fwfx")
    o = Path(o)
    shutil.rmtree(o, ignore_errors=True)
    (o / "rec").mkdir(parents=True)
    (o / "lines").mkdir()
    G = o / "gates.txt"
    ok, sl = sources(o, stored, Path(stored) / "pins.json")
    gl = [f"{k} PASS (selftest)" for k in REQUIRED_PRE if k != "src"] + [f"src {'PASS' if ok else 'FAIL'} {sl}"]
    knobs = knobs or {}
    for tag, src, _sw, _req in ARMS:
        if tag in drop:
            gl.append(f"skip_{tag} INFO (selftest: not run)")
            continue
        gl += [f"env_{tag} PASS (selftest)", f"line_{tag} PASS (selftest)", f"rec_{tag} PASS (selftest)",
               f"fault_{tag} PASS (selftest)", f"fid_{tag} PASS (selftest)", f"same_{tag} PASS (selftest)"]
        (o / "lines" / f"{tag}.json").write_text(json.dumps({"slots": STORED_SLOTS}))
        kw = dict(knobs.get(tag, {}))
        kw.setdefault("coupling", coupled(tag, srcs))
        F.synth_replay(source_path(o, src), o / "rec" / f"{tag}.wrec", **kw)
        b, nr, nl, nx = F.rows_problems(F.read_record(o / "rec" / f"{tag}.wrec"), int(K_LOGITS))
        gl.append(f"rows_{tag} {'FAIL' if b else 'PASS'} {nr} rows {nl} L {nx} X {'; '.join(b[:1])}")
    G.write_text("\n".join(gl) + "\n")
    twins(o, G)
    return o


def selftest(scratch):
    d = Path(scratch)
    if not str(d.resolve()).startswith(str((GD / "scratch").resolve())):
        print(f"selftest: SCRATCH must be under {GD}/scratch")
        return 2
    d.mkdir(parents=True, exist_ok=True)
    F = mod("fwfx")
    fails, n = [], 0

    def check(name, cond, got=""):
        nonlocal n
        n += 1
        if not cond:
            fails.append(name)
            print(f"  FAIL {name}: {str(got)[:300]}")
    # the read-only files are the reviewed ones (the fixtures gate's .ready, 11-20 02:04)
    check("read-only: fwfx.py and the fixtures gate's rules are the reviewed files (b80a85fe3387, 916d62d5af71)",
          sha(FWFX, 12) == "b80a85fe3387" and sha(FXR, 12) == "916d62d5af71", (sha(FWFX, 12), sha(FXR, 12)))
    # the window rule: gate 2B's, called through its rules file
    check("window: window_ok calls gate 2B's window_ok (its rules file, not a copy)", "mod(\"s2b\").window_ok(" in
          inspect.getsource(window_ok) and callable(mod("s2b").window_ok))
    wk = window_ok(30, dt.datetime(2026, 11, 21, 10, 0), {"WORKWIN_STATE": str(d / "ww-none.json")})
    check("window: a Saturday is refused", not wk[0] and "not inside 07:00-18:00 of a weekday" in wk[1], wk)
    wl = window_ok(60, dt.datetime(2026, 11, 20, 17, 30), {"WORKWIN_STATE": str(d / "ww-none.json")})
    check("window: Friday 17:30 + 60 min (past 18:00) is refused", not wl[0], wl)
    # THE STORED SOURCES (the real files, read and copied into scratch; nothing else is touched)
    ok, line = sources(d / "real")
    check("sources: the fixtures gate's six stored files = their pins, copied, complete; first changed window request 0 window 1",
          ok and "request 0 window 1 (kept 1)" in line, line)
    rb = rule_pair(F.read_record(d / "real" / "ref/rec/FX.wrec"), F.read_record(d / "real" / "ref/rec/FXalt.wrec"), d / "real" / CHANGES)
    check("rule on the REAL stored FX vs FXalt: KEPT at request 0 window 1 (pos 24224) row 0, L/X (the fixtures gate's finding)",
          rb["rule"] == "KEPT" and "request 0 window 1 (pos 24224, T 4, kept 1)" in rb["why"] and "row 0 (L/X)" in rb["why"]
          and rb["twin"]["class"] == "in-window", rb.get("why"))
    st = synth_stored(d / "stored")
    ok2, l2 = sources(d / "syn", d / "stored", st)
    check("sources: a synthetic stored set with its own pins passes", ok2, l2)
    (d / "stored" / "fw" / "FXalt.wrec").write_text((d / "stored" / "fw" / "FXalt.wrec").read_text() + "\n")
    ok3, l3 = sources(d / "syn2", d / "stored", st)
    check("sources: a stored file changed after its pin is refused (sha256)", not ok3 and "fw/FXalt.wrec: sha256" in l3, l3)
    st = synth_stored(d / "stored")
    (d / "stored" / "req" / "RECL" / "rec.jsonl").unlink()
    ok4, l4 = sources(d / "syn3", d / "stored", st)
    check("sources: a missing stored file is refused", not ok4 and "missing" in l4, l4)
    st = synth_stored(d / "stored")
    # the configs on the real s2 file

    class A:
        pass
    a = A()
    a.what, a.outdir, a.out, a.log_dir, a.no_sha, a.src_s2, a.gate, a.gates = "make", str(d / "cfg"), str(d / "out"), str(d / "logs"), True, None, "cfg", str(d / "g.txt")
    rc = cmd_configs(a)
    check("configs: make + check on the real r25-port0216-s2.json PASS (12 arms)", rc == 0, Path(a.gates).read_text()[-300:])
    cf = {t: json.loads((d / "cfg" / f"{t}.json").read_text()) for t, *_ in ARMS}
    base_env = mod("swr").test_form(S2).get("env", {})
    c = cf["FXaltatt"]
    check("configs: FXaltatt = the frozen form + replay of FXalt + LOGITS 8 + STRATA_QSA_SPLIT_ATTN=0 (P2: 1), no fault key",
          arg_of(c, "--pcie-frac") == ["0"] and arg_of(c, "--adapt-swaps") == ["0"] and arg_of(c, "--expert-cache") == ["2500"]
          and c["env"]["STRATA_ADAPT_FETCH"] == "0" and c["env"][REP_ENV].endswith("/fw/FXalt.wrec") and c["env"][LOG_ENV] == "8"
          and c["env"]["STRATA_QSA_SPLIT_ATTN"] == "0" and base_env.get("STRATA_QSA_SPLIT_ATTN") == "1" and FAULT_ENV not in c["env"]
          and c["env"]["STRATA_DEBUG"] == "1" and c["exe"].endswith("engine-r25p0216rr/strata"), c["env"].get("STRATA_QSA_SPLIT_ATTN"))
    check("configs: FXall / FXaltall / FXallrep carry all four switches, FX0 none, FXmt only STRATA_IQ_MT_MIN=1",
          all(all(cf[t]["env"].get(k) == v for k, v in SW["all"].items()) for t in ("FXall", "FXaltall", "FXallrep"))
          and all(cf["FX0"]["env"].get(k) == base_env.get(k) for k in SW_KEYS) and cf["FXmt"]["env"].get("STRATA_IQ_MT_MIN") == "1"
          and all(cf["FXmt"]["env"].get(k) == base_env.get(k) for k in SW_KEYS - {"STRATA_IQ_MT_MIN"}))
    check("configs: every arm's env = FX0's apart from its own switches (the same form everywhere)",
          all({k: v for k, v in cf[t]["env"].items() if k not in SW_KEYS | {REC_ENV, REP_ENV}} ==
              {k: v for k, v in cf["FX0"]["env"].items() if k not in SW_KEYS | {REC_ENV, REP_ENV}} for t in cf))
    c2 = dict(cf["FXold"], env=dict(cf["FXold"]["env"], STRATA_IQ_MT_MIN="1"))
    (d / "cfg" / "FXold.json").write_text(json.dumps(c2))
    b = config_problems(d / "cfg", True)
    check("configs: another suspect's switch in an arm fails the check", any("FXold: differs from its recipe" in x for x in b), b)
    (d / "cfg" / "FXold.json").write_text(json.dumps(cf["FXold"]))
    c3 = dict(cf["FXdec"], env=dict(cf["FXdec"]["env"], STRATA_ADAPT_FETCH="2"))
    (d / "cfg" / "FXdec.json").write_text(json.dumps(c3))
    b = config_problems(d / "cfg", True)
    check("configs: an arm with STRATA_ADAPT_FETCH=2 (not frozen) fails the check", any("FXdec: differs from its recipe" in x for x in b), b)
    (d / "cfg" / "FXdec.json").write_text(json.dumps(cf["FXdec"]))
    s2x = json.loads(S2.read_text())
    s2x.setdefault("env", {})["STRATA_IQ_MT_MIN"] = "1"
    (d / "s2-mt1.json").write_text(json.dumps(s2x))
    a.outdir, a.src_s2 = str(d / "cfg2"), str(d / "s2-mt1.json")
    rc2 = cmd_configs(a)
    b2 = config_problems(d / "cfg2", True)
    check("configs: a P2 that already has a switch's value is refused (the arm would change nothing)",
          rc2 == 1 and any("STRATA_IQ_MT_MIN=1 ('mt') is already P2's value" in x for x in b2), b2[:2])
    check("arms: 11 required (the baseline FX0, the mt pair, then the ALL control, old, att, dec), 1 optional INFO (FXallrep)",
          [t for t, _s, _w, r in ARMS if r] == ["FX0", "FXmt", "FXaltmt", "FXall", "FXaltall", "FXold", "FXaltold", "FXatt",
                                               "FXaltatt", "FXdec", "FXaltdec"] and [t for t, _s, _w, r in ARMS if not r] == ["FXallrep"])
    # the pins on the real s2 file (gate 2B's PINS2)
    a.config, a.gate = str(S2), "pins"
    cmd_pins(a)
    check("pins: PINS2 on the real r25-port0216-s2.json", Path(a.gates).read_text().splitlines()[-1].startswith("pins PASS"))
    # envchk (the fixtures gate's, read only)
    cfg = cf["FXmt"]
    good = [(1, dict(cfg["env"]), [cfg["exe"], "--serve"] + served_args(cfg), "abc", ["python", cfg["server"], "--config", "/c/FXmt.json"], dict(cfg["env"]))]
    check("envchk: the arm as configured (its switch included) passes", envchk_problems(good, "/c/FXmt.json", cfg, "abc") == [],
          envchk_problems(good, "/c/FXmt.json", cfg, "abc"))
    check("served_args: P2's user_args --kv-resident 32768 move to the end, once", served_args(cfg)[-2:] == ["--kv-resident", "32768"]
          and served_args(cfg).count("--kv-resident") == 1, served_args(cfg)[-4:])
    e1 = dict(good[0][1])
    del e1["STRATA_IQ_MT_MIN"]
    check("envchk: the switch missing in the engine fails", any("STRATA_IQ_MT_MIN=unset (want 1)" in x for x in
          envchk_problems([(1, e1, *good[0][2:])], "/c/FXmt.json", cfg, "abc")))
    e2 = dict(good[0][1], STRATA_DEC_BATCH="0")
    check("envchk: another suspect's switch behind the config fails", any("STRATA_DEC_BATCH=0 set behind the config" in x for x in
          envchk_problems([(1, e2, *good[0][2:])], "/c/FXmt.json", cfg, "abc")))
    e3 = dict(good[0][1], STRATA_WINDOW_FAULT="norollback")
    check("envchk: a fault key behind the config fails", any("STRATA_WINDOW_FAULT=norollback set behind" in x for x in
          envchk_problems([(1, e3, *good[0][2:])], "/c/FXmt.json", cfg, "abc")))
    # lines

    def log(c, extra=""):
        t = (f"[strata] 2026-11-20 09:00:00 engine started: {' '.join([c['exe'], '--serve'] + served_args(c))}\n"
             "strata mtp: EXACT speculative sampling on (STRATA_SPEC_EXACT): mock\nstrata generate: expert cache 3238 slots, 6.2 GiB\n"
             "strata generate: CUDA1: 3300 additional experts, 6.21 GiB\n"
             f"strata serve: STRATA_WINDOW_RECORD {c['env'][REC_ENV]}: every decode window is written (rows, accepted count, bonus)\n"
             f"strata serve: STRATA_WINDOW_REPLAY {c['env'][REP_ENV]}: 4 requests, 90 windows, replayed in order (each GEN ...)\n")
        t += "".join(f"strata serve: STRATA_WINDOW_REPLAY: request {i} replayed recorded request {i}: 20 windows, 80 tokens (stop)\n" for i in range(4))
        return t + extra
    bl, fl = line_problems(log(cfg), "", cfg, "FXmt")
    check("lines: a replay arm's log as configured passes; slots read", bl == [] and fl["slots"] == [3238, 3300] and fl["replayed"] == 4, bl)
    for frag, why in (("strata generate: PCIe probe: 57.8 GB/s\n", "PCIe probe"), ("strata serve: STRATA_ADAPT_FETCH=2: the PCIe share takes\n", "fetch"),
                      ("strata serve: STRATA_WINDOW_REPLAY: request 1 (recorded 1) MISMATCH - not a faithful replay: 3 of 20\n", "MISMATCH"),
                      ("strata serve: STRATA_WINDOW_FAULT=norollback: DIAGNOSTIC FAULT INJECTION\n", "fault line")):
        check(f"lines: {why} in a replay arm's log fails", line_problems(log(cfg, frag), "", cfg, "FXmt")[0] != [], why)
    t3 = log(cfg).replace("request 3 replayed recorded request 3", "request 3 replayed recrded request 3")
    check("lines: 3 'replayed' lines for 4 recorded requests fails", any("3 'replayed recorded request'" in x for x in line_problems(t3, "", cfg, "FXmt")[0]))
    check("lines: a fatal line in the server log fails", line_problems(log(cfg), "[strata] the engine had stopped (exit code 139)", cfg, "FXmt")[0] != [])
    # THE RULE on synthetic twins (the toy engine)
    sy = d / "syn"
    ok5, _ = sources(sy, d / "stored", st)
    sf = lambda name, src, **kw: (F.synth_replay(sy / "fw" / f"{src}.wrec", sy / f"{name}.wrec", **kw), F.read_record(sy / f"{name}.wrec"))[1]   # noqa: E731
    ch = sy / CHANGES
    r1 = rule_pair(sf("A", "FX"), sf("B", "FXalt"), ch)
    check("rule: a clean toy pair is REMOVED (identical everywhere)", r1["rule"] == "REMOVED" and r1["twin"]["identical"], r1.get("why"))
    r2 = rule_pair(sf("C", "FX", coupling=True), sf("D", "FXalt", coupling=True), ch)
    check("rule: coupling is KEPT at the first changed window's row 0", r2["rule"] == "KEPT" and "row 0" in r2["why"], r2.get("why"))
    r3 = rule_pair(sf("E", "FX", leak=True), sf("F", "FXalt", leak=True), ch)
    check("rule (MUST 1): a rollback leak (after) is REMOVED only AT THE FIRST CHANGED WINDOW - the whole replay differs later "
          "('after' named in `later` and the why), never a clean removal; a clean pair has no `later`",
          r3["rule"] == "REMOVED" and (r3.get("later") or {}).get("class") == "after" and "THE PAIR DIFFERS LATER: after at" in r3["why"]
          and r1.get("later") is None and "identical over the whole replay" in r1["why"], (r3.get("why"), r3.get("later")))
    tb = (sy / "B.wrec").read_text().splitlines()
    k = next(i for i, x in enumerate(tb) if x.startswith("L 0 0 0 "))
    tb[k] = tb[k] + "1"
    (sy / "Bb.wrec").write_text("\n".join(tb) + "\n")
    r4 = rule_pair(F.read_record(sy / "A.wrec"), F.read_record(sy / "Bb.wrec"), ch)
    check("rule: a difference before the first changed window (non-determinism) is NA", r4["rule"] == "NA" and "non-determinism" in r4["why"], r4.get("why"))
    r5 = rule_pair(F.read_record(sy / "A.wrec"), F.read_record(sy / "A.wrec"), ch)
    check("rule: two records that do not differ in the masked rows are NOT TWINS (NA)", r5["rule"] == "NA" and "NOT TWINS" in r5["why"], r5.get("why"))
    F.synth_replay(sy / "fw" / "FXalt.wrec", sy / "Bx.wrec", drop_x=True)
    r6 = rule_pair(F.read_record(sy / "A.wrec"), F.read_record(sy / "Bx.wrec"), ch)
    check("rule: a kept row without its X line is NA (or a twin difference), never REMOVED", r6["rule"] != "REMOVED", r6.get("why"))
    # THE VERDICT on synthetic gaps
    cases = [
        ("the CPU rule is the source", ("mt",), (), {}, "COUPLING ISOLATED: mt = the CPU pool's group-size rule (#152) (STRATA_IQ_MT_MIN=1 removes it alone; class PLACEMENT)"),
        ("the split attention is the source", ("att",), (), {}, "COUPLING ISOLATED: att = the QSA split tensor-core attention"),
        ("a combination (mt + att)", ("mt", "att"), (), {}, "COUPLING ISOLATED TO A COMBINATION"),
        ("another source (survives every switch)", ("other",), (), {}, "COUPLING NOT ISOLATED (it survives all four switches at once"),
        ("mt the source, FXaltmt not run", ("mt",), ("FXaltmt",), {}, "COUPLING NOT ISOLATED (the ALL control removes it; no single pair that ran does; not available: mt"),
        ("mt the source, the ALL pair not run: still isolated", ("mt",), ("FXall", "FXaltall", "FXallrep"), {}, "COUPLING ISOLATED: mt ="),
        ("no single removes it and ALL not run", ("other",), ("FXaltall",), {}, "COUPLING GAP NOT AVAILABLE (no single pair removes it and the ALL control is not available"),
        ("rows_ FAIL in FXaltmt (X lines missing)", ("mt",), (), {"FXaltmt": {"drop_x": True}}, "COUPLING NOT ISOLATED (the ALL control removes it; no single pair that ran does; not available: mt: FXaltmt: rows_FXaltmt FAIL"),
        ("no coupling in this gap at all (no evidence)", (), (), {}, "COUPLING NOT DECIDED (no evidence in this gap: mt, old, att, dec remove(s) it"),
        ("mt the source, only FX0 + the mt pair ran: isolated on FX0's evidence", ("mt",), tuple(t for t, *_ in ARMS if t not in ("FX0", "FXmt", "FXaltmt")), {}, "COUPLING ISOLATED: mt ="),
        ("mt the source, only the mt pair ran: no evidence", ("mt",), tuple(t for t, *_ in ARMS if t not in ("FXmt", "FXaltmt")), {}, "COUPLING NOT DECIDED (no evidence in this gap: mt"),
    ]
    for name, srcs, drop, kn, want in cases:
        og = fake_gap(d / "gap", d / "stored", srcs, drop, kn)
        v = decide(og)
        check(f"decide: {name}", v.startswith(want), v)
    og = fake_gap(d / "gap", d / "stored", ("mt",))
    v = decide(og)
    vt = (og / "verdict.txt").read_text().splitlines()
    check("decide: mt isolated -> KARL'S QUESTION PLACEMENT (rounding-level: the divergence rule); the RULE line names every pair",
          vt[1].startswith("KARL'S QUESTION: PLACEMENT - mt:") and "rounding-level: the divergence rule" in vt[1]
          and vt[2].startswith("RULE row 0 of the first changed window: mt REMOVED (identical over the whole replay) | all REMOVED "
                               "(identical over the whole replay) | old KEPT") and vt[6] == NEXT_LINE, vt[:3])
    check("decide: the base INFO (the stored references) says KEPT", "(base): KEPT" in vt[5], vt[5])
    # (review 11-20 MUST 1) mt the source, a rollback leak under its switch: removed at the first changed window, NOT isolated
    og = fake_gap(d / "gap", d / "stored", ("mt",), (), {"FXmt": {"leak": True}, "FXaltmt": {"leak": True}})
    v = decide(og)
    vt = (og / "verdict.txt").read_text().splitlines()
    check("decide (MUST 1): mt the source with a leak under its switch -> REMOVED AT THE FIRST CHANGED WINDOW, THE PAIR DIFFERS "
          "LATER: mt: after at ... (a rollback-leak reading), not isolated; KARL'S QUESTION not answered; the RULE line names it; "
          "the gate twin_mt REMOVED-FIRST",
          v.startswith("COUPLING REMOVED AT THE FIRST CHANGED WINDOW (by mt); THE PAIR DIFFERS LATER: mt: after at request ")
          and "(a rollback-leak reading (the MODEL STATE kind)) - not isolated: desk" in v and "ISOLATED:" not in v
          and vt[1].startswith("KARL'S QUESTION: not answered - a later difference under the removing switch set (mt: a rollback-leak")
          and "mt REMOVED AT THE FIRST CHANGED WINDOW, DIFFERS LATER (after at " in vt[2]
          and "twin_mt REMOVED-FIRST " in (og / "gates.txt").read_text(), vt[:3])
    og = fake_gap(d / "gap", d / "stored", ("mt", "att"), (), {"FXall": {"leak": True}, "FXaltall": {"leak": True}})
    check("decide (MUST 1): a combination whose ALL pair differs later is not a combination verdict",
          decide(og).startswith("COUPLING REMOVED AT THE FIRST CHANGED WINDOW ONLY BY ALL FOUR TOGETHER; THE PAIR DIFFERS LATER: all: after"))
    og = fake_gap(d / "gap", d / "stored", ("mt",), (), {"FXall": {"leak": True}, "FXaltall": {"leak": True}})
    v = decide(og)
    check("decide (re-review SHOULD 1): mt clean, the ALL control differs later -> ISOLATED with the ALL-later flag on line 1 and a FLAG",
          v.startswith("COUPLING ISOLATED: mt") and "the ALL control removes it at the first changed window but DIFFERS LATER: all: after"
          in v.splitlines()[0] and "FLAG all-later" in (og / "decision.txt").read_text(), v[:600])
    og = fake_gap(d / "gap", d / "stored", ("mt",), (), {"FXdec": {"coupling": False}, "FXaltdec": {"coupling": False}})
    v = decide(og)
    check("decide (LOW 4): two single switches remove it (mt + dec) -> the FLAG on line 1 and in decision.txt",
          v.startswith("COUPLING ISOLATED: mt = ") and " + dec = " in v and v.endswith("[FLAG: more than one single switch removes it: desk]")
          and "FLAG singles: more than one single switch removes it (mt, dec): desk" in (og / "decision.txt").read_text(), v[-120:])
    og = fake_gap(d / "gap", d / "stored", ("att",))
    decide(og)
    check("decide: att isolated -> KARL'S QUESTION MODEL STATE (suspected), desk before any rule",
          (og / "verdict.txt").read_text().splitlines()[1].startswith("KARL'S QUESTION: MODEL STATE (suspected) - att:"))
    og = fake_gap(d / "gap", d / "stored", ("mt",), (), {"FXall": {"coupling": True}, "FXaltall": {"coupling": True}})
    check("decide: mt alone removes it but ALL does not -> NOT DECIDED (contradiction)", decide(og).startswith("COUPLING NOT DECIDED (contradiction: mt"))
    og = fake_gap(d / "gap", d / "stored", ("mt",))
    tb = (og / "rec" / "FXaltmt.wrec").read_text().splitlines()
    k = next(i for i, x in enumerate(tb) if x.startswith("L 0 0 0 "))
    tb[k] = tb[k] + "1"   # (a difference in request 0's first window: before the first changed window)
    (og / "rec" / "FXaltmt.wrec").write_text("\n".join(tb) + "\n")
    twins(og, og / "gates.txt")
    v = decide(og)
    check("decide: a difference before the first changed window in the mt pair (non-determinism) is NA, never REMOVED",
          v.startswith("COUPLING NOT ISOLATED (the ALL control removes it; no single pair that ran does; not available: mt: "
                       "non-determinism"), v)
    og = fake_gap(d / "gap", d / "stored", ("mt",))
    with open(og / "gates.txt", "a") as f:
        f.write("kstop INFO a kernel-error marker seen during FXold\n")
    check("decide: a kernel stop is NOT AVAILABLE (stopped)", decide(og).startswith("COUPLING GAP NOT AVAILABLE (stopped"))
    og = fake_gap(d / "gap", d / "stored", ("mt",))
    (og / "lines" / "FXatt.json").write_text(json.dumps({"slots": [3237, 3300]}))
    check("decide: unequal slot counts are NOT AVAILABLE", "slot counts differ" in decide(og))
    og = fake_gap(d / "gap", d / "stored", ("mt",))
    (og / "gates.txt").write_text((og / "gates.txt").read_text().replace("src PASS", "src FAIL"))
    check("decide: the sources gate not PASS is NOT AVAILABLE", decide(og).startswith("COUPLING GAP NOT AVAILABLE (src FAIL"))
    og = fake_gap(d / "gap", d / "stored", ("mt",), ("FX0", "FXallrep"))
    v = decide(og)
    check("decide: FX0 and FXallrep not run: the KEPT pairs are the evidence, still isolated; INFO says not compared",
          v.startswith("COUPLING ISOLATED: mt =") and "the evidence here: old KEPT, att KEPT, dec KEPT" in v
          and "FX0 (the baseline) vs the fixtures gate's FX not compared" in (og / "verdict.txt").read_text(), v)
    print(f"gate0216cp selftest: {n} checks, {len(fails)} failure(s)")
    return 0 if not fails else 1


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    sp = ap.add_subparsers(dest="cmd", required=True)
    c = sp.add_parser("configs")
    c.add_argument("what", choices=("make", "check"))
    c.add_argument("outdir")
    c.add_argument("--out")
    c.add_argument("--log-dir")
    c.add_argument("--src-s2")
    c.add_argument("--no-sha", action="store_true")
    p = sp.add_parser("pins")
    p.add_argument("config")
    w = sp.add_parser("window")
    w.add_argument("minutes", type=int)
    so = sp.add_parser("sources")
    so.add_argument("out")
    so.add_argument("--from", dest="from_dir")
    so.add_argument("--pins")
    e = sp.add_parser("envchk")
    e.add_argument("exe")
    e.add_argument("config")
    e.add_argument("--sha", required=True)
    e.add_argument("--mock-env")
    li = sp.add_parser("lines")
    li.add_argument("tag")
    li.add_argument("config")
    li.add_argument("englog")
    li.add_argument("serverlog", nargs="*")
    li.add_argument("--facts")
    sw = sp.add_parser("samework")
    sw.add_argument("out")
    sw.add_argument("tag")
    sr = sp.add_parser("source")
    sr.add_argument("out")
    sr.add_argument("tag")
    ar = sp.add_parser("arms")
    ar.add_argument("which", nargs="?", default="all", choices=("all", "required", "optional"))
    t = sp.add_parser("twins")
    t.add_argument("outdir")
    r = sp.add_parser("rules")
    r.add_argument("out")
    dc = sp.add_parser("decide")
    dc.add_argument("outdir")
    dc.add_argument("--quiet", action="store_true")
    s = sp.add_parser("selftest")
    s.add_argument("scratch")
    for x in (c, p, w, so, e, li, sw):
        x.add_argument("--gate")
        x.add_argument("--gates")
    a = ap.parse_args()
    if a.cmd == "selftest":
        return selftest(a.scratch)
    if a.cmd == "configs" and a.what == "make" and (not a.out or not a.log_dir):
        ap.error("configs make needs --out and --log-dir")
    return {"configs": cmd_configs, "pins": cmd_pins, "window": cmd_window, "sources": cmd_sources, "envchk": cmd_envchk,
            "lines": cmd_lines, "samework": cmd_samework, "source": cmd_source, "arms": cmd_arms, "twins": cmd_twins,
            "rules": cmd_rules, "decide": cmd_decide}[a.cmd](a)


if __name__ == "__main__":
    sys.exit(main())
