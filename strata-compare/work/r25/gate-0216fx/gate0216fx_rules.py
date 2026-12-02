#!/usr/bin/env python3
"""gate0216fx_rules.py - r25 (written 2026-11-20 at the desk, NOT RUN on gate data; only its selftest ran, on stored and synthetic
data): THE v0.2.16 PORT'S FIXTURES GATE (gate 2A's "speculative-path state fixtures", results/r25/STAGE2-PLAN-1119.md) UNDER
KARL'S RULE (c) (11-19) with the coordinator's decisions of 11-20 and the rr review's SHOULD 1 / SHOULD 2 / LOW 1
(work/day-1118/review-s1/r0216/rr/REVIEW-NOTES.txt). A CORRECTNESS GATE of the port's rollback - the state a verify window leaves
after a rejected draft - on the DIAGNOSTIC engine engine-r25p0216rr (branch r25-port0216-rr: the port's 39 commits + the window
record / replay + STRATA_WINDOW_FAULT (built with -DSTRATA_DIAG_FAULTS=ON) + the %.9g L lines + the X lines = 44 commits). The
driver: work/r25/gate-0216fx/gap-gate0216fx.sh (started by gate-start.sh); the record harness: fwfx.py (its docstring: the alt rule
and the twin comparison); the client: work/r23/confirm-0213/confirm_client.py (r24 A1's fallback set). Written down BEFORE any run;
the driver freezes this text (and the sha256 of every file the gap runs) into the gate's rules.txt before the gap opens; `decide`
flags a later change. NOTHING SWITCHES: 8080 stays the daily; this engine is never served.

THE IDEA (results/r25/RR-PORT-0216.md section 4). Two replays differ only in the tokens of rows the record rejects: FX (r24's
fixture file: 7 forced rejections, MTP depths 1-6 + lookup depth 7) and FXalt (FX with each fixture window's rejected rows
replaced). A kept row never reads a later row, and a clean commit leaves nothing of the rejected rows behind, so with a clean
rollback FX and FXalt are BYTE-IDENTICAL everywhere but the replaced rows: the greedy picks, the top-8 logits at %.9g (bit-exact)
and each row's full-logit hash (the X line: the whole vocabulary).

THE FIXTURES' FROZEN FORM (the coordinator, 11-20; the reason: THE PREMISE, row independence). Every arm = P2's test form
(results/r25/port0216/r25-port0216-s2.json, switch_rules.py test_form) with exe engine-r25p0216rr/strata, PLACEMENT FIXED FOR THE
WHOLE REPLAY: --expert-cache 2500 --pcie-frac 0 --adapt-swaps 0 and STRATA_ADAPT_FETCH=0, + STRATA_DEBUG=1 (server.py's raw-ids
line), the lookup as served (--spec 7), + the arm's record / replay keys. Why: with P2's PCIe share each layer's most-routed
misses (counted over the window's rows) go over PCIe, so a rejected row's routing would decide whether a kept row's expert ran on
the GPU or the CPU, which round differently (coupling inside the window); STRATA_ADAPT_FETCH=2 would let it change later windows'
residency (a cross-window effect, not a rollback leak). Frozen, every expert's place is fixed: VRAM pinned at 2500, the helper
card's static set, every miss on the CPU pool. The rollback (the commit graph) does not depend on where the experts ran.

0 BEFORE THE GAP (no GPU; REQUIRED; a failure is a refusal before anything starts):
  build_rr   engine-r25p0216rr/strata = its SHA256 file = strata-r25p0216rr/build-rr/strata; SOURCE names "v0.2.16 + 44 commits
             (branch r25-port0216-rr HEAD)" at the worktree's HEAD now; 44 commits on v0.2.16; the worktree clean
  buildopts_rr  build-rr's configure log says 8-row windows AND "STRATA_DIAG_FAULTS=ON"; its CMakeCache.txt
             STRATA_DIAG_FAULTS:BOOL=ON, STRATA_OWN_CPU_QUANT:BOOL=OFF, no STRATA_MMQ line; the binary holds the fault line and
             the X line's format
  cfg        `configs make` + `configs check`: every arm = its recipe now; P2 (r25-port0216-s2.json) = its recipe of the s1 config
             (gate 2B's make_configs0216s2b.py s2_problems, read only); every arm differs from P2's test form ONLY by the exe,
             the log, the comment, the frozen form and its own record / replay / logits / fault keys
  pins       PINS2 on r25-port0216-s2.json (gate 2B's gate0216s2b_rules.py pin_problems, read only)
  reqplan    confirm0213_rules.py plan (its fallback set: R1-s1, R4-s1, R4-s2 - r24 A1's)
1 THE ARMS (each a fresh test server on 127.0.0.1:8081; RECL first, FXrep last - the repeat at the gap's other end; FXdf / FXdb
  only after every required arm, as time allows):
    RECL      the record (live)               STRATA_WINDOW_RECORD=rec/RECL.wrec
    FIX       CPU: fwfx.py fixtures RECL fw/  FX.wrec (all 7 forced rejections REQUIRED), FXalt.wrec, CTLalt.wrec + changes
    FO        replay of RECL                  + STRATA_WINDOW_REPLAY, STRATA_WINDOW_RECORD=rec/FO.wrec, STRATA_WINDOW_RECORD_LOGITS=8
    CTL       replay of CTLalt (the premise control: every natural rejection's rejected rows replaced)
    FX        replay of FX
    FXalt     replay of FXalt
    FXf       replay of FX     + STRATA_WINDOW_FAULT=norollback   } THE NEGATIVE CONTROL (required, 11-20)
    FXbroken  replay of FXalt  + STRATA_WINDOW_FAULT=norollback   }
    FXrep     replay of FX (determinism)
    FXdf      replay of FX     + STRATA_WINDOW_FAULT=depth   } optional, INFO (review LOW 1)
    FXdb      replay of FXalt  + STRATA_WINDOW_FAULT=depth   }
  EVERY START: envchk (exactly one engine of engine-r25p0216rr's sha, the config's env exactly and no other STRATA_* key, 2 GPUs,
  argv = [exe, --serve, *the config's args], the parent server.py names the config, the same keys in the server); lines (exactly
  one "engine started" line = the config's command line, the EXACT-sampling line, no fatal line, no PCIe probe / share line, no
  fetch line and no admissions, the slot counts; the record's start line; a replay's start line, its "replayed recorded request"
  lines and no refusal / MISMATCH / STOPPED line; a fault arm's one fault start line naming its fault and none elsewhere); the
  driver's watch (foreign GPU users, the standing swap rule, the 12 GB floor, the time limit, a leftover, a kernel check).
  EVERY RECORD (CPU, during the gap): rec_TAG (fwfx validate), fault_TAG (its H line's fault= key: the arm's fault, else none);
  every replay also fid_TAG (its own record = its source's windows), rows_TAG (SHOULD 2: one L line of K = 8 ids and one X line
  for every row of every window - each count the sum of T - and no other; every W line's '| g' picks), same_TAG (the
  client's generated ids = RECL's).
2 THE TWIN PAIRS (CPU, after the gap; fwfx.py twin, the masked comparison and its first-difference class):
    det    FX vs FXrep        no window changed
    ctl    FO vs CTL          CTLalt.changes.json
    fx     FX vs FXalt        FXalt.changes.json
    blind  FXf vs FXbroken    FXalt.changes.json
    info_broken  FX vs FXbroken (INFO)       info_depth  FXdf vs FXdb (INFO, when both ran)
THE VERDICT (verdict.txt line 1), read in this order - the first that applies decides:
  1 NOT AVAILABLE (named; run again): a REQUIRED pre-gap check; a required arm missing, skipped or left out (any start gate
    FAIL - env / line / fatal / foreign / void / swap / rc / timeout / mem - or a record gate rec / fault / fid / rows / same not
    PASS); fix_FIX not PASS (a depth NOT COVERED); the slot counts not equal across the starts; a twin pair not compared or NOT
    TWINS (structure); a stop (kernel error, the priority rule)
  2 NOT DECIDED (premise: ...): det not byte-identical, or a "before" or "in-window" difference in ctl, fx or blind, or an
    "ambiguous" one in fx or blind (review 11-20 SHOULD: a kept row of a changed window right after another changed window
    moved - a leak or coupling; fwfx.py's twin calls it in-window only when the window before is unchanged)
  3 NOT DECIDED (blind fixtures: ...): blind has no "after" difference (the twin comparison did not see the fault's leak)
  4 FAIL (a rollback leak: first at ...): fx has an "after" difference
  5 NOT DECIDED (CTL: a rollback leak at a natural rejection - Karl decides): ctl has an "after" or an "ambiguous" difference
    (review SHOULD 1; never a bare PASS; whether it becomes FAIL is parked for Karl)
  6 PASS: fx byte-identical, the premise holds, the negative control differed, ctl byte-identical
  Beside it, never deciding: INFO info_broken, info_depth; a FLAG line for a ctl "after" or "ambiguous" difference.
  Lines 2-6: TWIN (fx) / PREMISE (det, the in-window checks) / NEGATIVE CONTROL (blind) / CTL / INFO; line 7 NOTHING SWITCHES.

Subcommands (the driver calls them; Python: .venv/bin/python -I -B, nice 19; every gate subcommand takes --gate --gates):
  configs make OUTDIR --out O --log-dir D [--no-sha] / configs check OUTDIR [--no-sha]   pins CONFIG   window MINUTES
  envchk EXE CONFIG --sha S [--mock-env F]   lines TAG CONFIG ENGLOG [SERVERLOG...] --facts F   samework OUT TAG
  arms [required|optional|all]   twins OUTDIR   rules OUT   decide OUTDIR [--quiet]   selftest SCRATCH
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
GD = WS / "work/r25/gate-0216fx"
FWFX = GD / "fwfx.py"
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
ARM_KEYS = (REC_ENV, REP_ENV, LOG_ENV, FAULT_ENV)
# (tag, its replay source: None = the live record, "rec:RECL" or "fw:<file stem>", its fault, required)
ARMS = [("RECL", None, None, True), ("FO", "rec:RECL", None, True), ("CTL", "fw:CTLalt", None, True), ("FX", "fw:FX", None, True),
        ("FXalt", "fw:FXalt", None, True), ("FXf", "fw:FX", "norollback", True), ("FXbroken", "fw:FXalt", "norollback", True),
        ("FXrep", "fw:FX", None, True), ("FXdf", "fw:FX", "depth", False), ("FXdb", "fw:FXalt", "depth", False)]
ARM = {t: (s, f, r) for t, s, f, r in ARMS}
PAIRS = [("det", "FX", "FXrep", None, False), ("ctl", "FO", "CTL", "CTLalt", False), ("fx", "FX", "FXalt", "FXalt", False),
         ("blind", "FXf", "FXbroken", "FXalt", False), ("info_broken", "FX", "FXbroken", "FXalt", True),
         ("info_depth", "FXdf", "FXdb", "FXalt", True)]
REQUIRED_PRE = ["build_rr", "buildopts_rr", "cfg", "pins", "reqplan"]
START_FAIL = ("env_", "line_", "fatal_", "rec_", "fault_")
START_VOID = ("foreign_", "void_", "swap_", "rc_", "timeout_", "mem_", "skip_")
REPLAY_GATES = ("fid_", "rows_", "same_")
STOP_KEYS = ("kstop", "kfail", "priority")
NEXT_LINE = ("NOTHING SWITCHES: the fixtures gate checks the port's rollback on the diagnostic engine engine-r25p0216rr, which is "
             "never served; the daily stays P028x; a switch needs every stage-2 gate and Karl's OK")
GATE_TAG_RE = re.compile(r" \[gfx \d\d-\d\d \d\d:\d\d(?::\d\d)?\]$")
RULE_FILES = [GD / "gap-gate0216fx.sh", GD / "gate0216fx_rules.py", FWFX, GD / "gate-start.sh", FWH, R24, S2B, S2BMK, SWR, CRF,
              CLIENT, WS / "work/r23/switch-gap/c2_client.py", WS / "work/r23/afetch-gap/afetch_rules.py",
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
R_FAULT = re.compile(r"^strata serve: STRATA_WINDOW_FAULT=(\S+): DIAGNOSTIC FAULT INJECTION", re.M)
R_ANYFAULT = re.compile(r"STRATA_WINDOW_FAULT")
ALLOWED_EXTRA = {"STRATA_MON_GPU"}
_M = {}


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def mod(key):
    """the read-only modules: fwfx, fw_harness, gate 2B's rules and config maker, switch_rules, r24_rules"""
    paths = {"fwfx": FWFX, "fwh": FWH, "s2b": S2B, "s2bmk": S2BMK, "swr": SWR, "r24": R24}
    if key not in _M:
        _M[key] = load(f"{key}_gfx", paths[key])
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


def source_path(o, src):
    kind, _, name = src.partition(":")
    return str(Path(o) / ("rec" if kind == "rec" else "fw") / f"{name}.wrec")


def recipe(tag, o, log_dir, src_s2=S2):
    """an arm's config: P2's test form + the exe + the frozen form + STRATA_DEBUG=1 + the arm's record / replay / fault keys"""
    src, fault, _req = ARM[tag]
    c = mod("swr").test_form(Path(src_s2))
    c["exe"] = str(E_RR / "strata")
    c["log"] = str(Path(log_dir) / f"engine-g0216fx-{tag}.log")
    args = [str(x) for x in c.get("args", [])]
    for k, v in FROZEN_ARGS.items():
        set_arg(args, k, v)
    c["args"] = args
    env = dict(c.get("env", {}), **FROZEN_ENV, **HARNESS_ENV)
    env[REC_ENV] = str(Path(o) / "rec" / f"{tag}.wrec")
    if src:
        env[REP_ENV] = source_path(o, src)
        env[LOG_ENV] = K_LOGITS
    if fault:
        env[FAULT_ENV] = fault
    c["env"] = env
    c["_comment"] = (f"r25 v0.2.16 fixtures gate (work/r25/gate-0216fx/gate0216fx_rules.py): arm {tag} = P2's test form on the "
                     "DIAGNOSTIC engine engine-r25p0216rr in the fixtures' frozen form" + (f", replaying {src}" if src else ", the record")
                     + (f", STRATA_WINDOW_FAULT={fault} (DIAGNOSTIC FAULT INJECTION)" if fault else "") + ". Never served.")
    return c


def arg_of(c, k):
    a = [str(x) for x in c.get("args", [])]
    return [a[i + 1] if i + 1 < len(a) else None for i, x in enumerate(a) if x == k]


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
    bad += [f"P2: {x}" for x in mod("s2bmk").s2_problems(s2, s1)]   # (gate 2B's / 2A's: P2 = its recipe of the s1 config)
    base = mod("swr").test_form(s2)
    for tag, src, fault, _req in ARMS:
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
        e, be = c["env"], base.get("env", {})
        want_extra = {REC_ENV} | ({REP_ENV, LOG_ENV} if src else set()) | ({FAULT_ENV} if fault else set())
        diff = sorted(k for k in set(e) | set(be) if e.get(k) != be.get(k))
        allowed = set(FROZEN_ENV) | set(HARNESS_ENV) | want_extra
        if set(diff) - allowed:
            bad.append(f"{tag}: env differs from P2's beyond the frozen form, STRATA_DEBUG and its own keys in {sorted(set(diff) - allowed)}")
        for k, v in dict(FROZEN_ENV, **HARNESS_ENV).items():
            if e.get(k) != v:
                bad.append(f"{tag}: {k}={e.get(k)} (want {v})")
        if e.get(REC_ENV) != str(Path(o) / "rec" / f"{tag}.wrec"):
            bad.append(f"{tag}: {REC_ENV} {e.get(REC_ENV)}")
        if src and (e.get(REP_ENV) != source_path(o, src) or e.get(LOG_ENV) != K_LOGITS):
            bad.append(f"{tag}: the replay keys {e.get(REP_ENV)} / {e.get(LOG_ENV)}")
        if not src and (REP_ENV in e or LOG_ENV in e):
            bad.append(f"{tag}: the record arm carries replay / logits keys")
        if e.get(FAULT_ENV) != fault:
            bad.append(f"{tag}: {FAULT_ENV}={e.get(FAULT_ENV)} (want {fault})")
        if c.get("exe") != str(E_RR / "strata") or c.get("server") != str(SRV2):
            bad.append(f"{tag}: exe / server {c.get('exe')} / {c.get('server')}")
        if c.get("sampling") != STANDARD:
            bad.append(f"{tag}: sampling {c.get('sampling')}")
        if c.get("log") != str(Path(log_dir) / f"engine-g0216fx-{tag}.log"):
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
    line = (f"CONFIG CHECK OK: {len(ARMS)} arms = P2's test form (r25-port0216-s2.json, its recipe of the s1 config) on "
            "engine-r25p0216rr in the frozen form (--expert-cache 2500 --pcie-frac 0 --adapt-swaps 0, STRATA_ADAPT_FETCH=0) + "
            "STRATA_DEBUG=1 + each arm's record / replay / logits (8) / fault keys, nothing else"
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
    print(" ".join(t for t, _s, _f, r in ARMS if a.which == "all" or (r if a.which == "required" else not r)))
    return 0


# ------------------------------------------------------------------------------------------------ the window (gate 2B's, VERBATIM)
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
    if os.environ.get("GFX_NOW"):          # (tests and the mock only; gate 2B's G2B_NOW under this gate's name)
        now = dt.datetime.strptime(os.environ["GFX_NOW"], "%Y-%m-%d %H:%M")
    ok, line = window_ok(a.minutes, now)
    print(line)
    gate(a, "INFO", line[:300])
    return 0 if ok else 2


# ------------------------------------------------------------------------------------------------ every start
def proc_env(pid):
    d = Path("/proc") / str(pid)
    env = dict(x.split("=", 1) for x in (d / "environ").read_bytes().decode("utf-8", "replace").split("\0") if "=" in x)
    argv = [x for x in (d / "cmdline").read_bytes().decode("utf-8", "replace").split("\0") if x != ""]
    ppid = int((d / "stat").read_text().rsplit(")", 1)[1].split()[1])
    return env, argv, ppid


def _arg_groups(args):
    """an option and the values after it, up to the next --option (strata_control/user_args.py groups())"""
    out = []
    for x in args:
        if x.startswith("--") or not out:
            out.append([x])
        else:
            out[-1].append(x)
    return out


def served_args(cfg):
    """the engine's args as the server passes them (11-20 run fix): strata_control/user_args.py merge() puts the config's
    "user_args" over its "args" - every args group whose option user_args sets is dropped, the user_args groups go LAST
    (P2's ["--kv-resident", "32768"] ends the engine's argv; gates 2A / 2B's envcheck: "--kv-resident last (user_args)")"""
    args = [str(x) for x in cfg.get("args", [])]
    ua = cfg.get("user_args")   # (re-review LOW) as the server's groups(): only a list counts
    ug = _arg_groups([str(x) for x in ua]) if isinstance(ua, list) else []
    if not ug:
        return args
    mine = {g[0] for g in ug if g[0].startswith("--")}
    return [t for g in [g for g in _arg_groups(args) if g[0] not in mine] + ug for t in g]


def envchk_problems(procs, cfg_path, cfg, sha_pin):
    """procs: [(pid, env, argv, sha12, parent_argv, parent_env)] -> [problem] (r24_rules.py's envchk_problems, copied)"""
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
        if argv != [cfg["exe"], "--serve"] + served_args(cfg):
            bad.append(f"pid {pid}: its argv is not [exe, --serve, *the config's args with its user_args last]")
        if cfg.get("server") not in pargv:
            bad.append(f"pid {pid}: its parent is not {cfg.get('server')}")
        if "--config" not in pargv or pargv[pargv.index("--config") + 1:pargv.index("--config") + 2] != [str(cfg_path)]:
            bad.append(f"pid {pid}: its parent's --config is not {cfg_path}")
        bad += [f"server {k}={penv.get(k, 'unset')} (want {v})" for k, v in want.items() if k.startswith("STRATA_") and penv.get(k) != v]
        bad += [f"server {k}={penv[k]} set behind the config" for k in sorted(penv) if k in ARM_KEYS and k not in want]
    return bad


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
    line = (f"ENGINE OK ({Path(cfg_path).stem}): 1 engine, binary {a.sha}, the config's env exactly (no other STRATA_*: "
            f"{REP_ENV.split('_', 1)[1]}={'set' if REP_ENV in e else 'unset'}, FAULT={e.get(FAULT_ENV, 'unset')}), 2 GPUs, argv = [exe, "
            "--serve, *args], the parent server.py names the config" if not bad else
            f"ENGINE CHECK FAILED ({Path(cfg_path).stem}) - the start is not the arm: " + "; ".join(bad))
    print(line)
    gate(a, "PASS" if not bad else "FAIL", line[:500])
    return 0 if not bad else 1


def line_problems(text, server, cfg, tag):
    """[problem], facts of one start's engine-log slice (TEXT) and server log (SERVER)"""
    bad, facts = [], {}
    src, fault, _req = ARM[tag]
    both = text + "\n" + (server or "")
    st = R_STARTED.findall(text)
    if len(st) != 1:
        bad.append(f"{len(st)} 'engine started' line(s) (want 1)")
    elif st[0].split() != [cfg["exe"], "--serve"] + served_args(cfg):   # (11-20 run fix: the server puts user_args last)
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
    if src:
        if len(reps) != 1 or reps[0][0] != cfg["env"].get(REP_ENV):
            bad.append(f"the replay's start line {[r[0] for r in reps]} (want one naming {cfg['env'].get(REP_ENV)})")
        else:
            facts["requests"], facts["windows"] = int(reps[0][1]), int(reps[0][2])
            if nrep != int(reps[0][1]):
                bad.append(f"{nrep} 'replayed recorded request' line(s) for the replay's {reps[0][1]} recorded requests")
        rb = R_REPBAD.findall(both)
        if rb:
            bad.append(f"{len(rb)} replay refusal / stop / MISMATCH line(s) ({rb[0]})")
    elif reps or nrep:
        bad.append("a replay line in the record arm")
    fl = R_FAULT.findall(text)
    if fault:
        if fl != [fault]:
            bad.append(f"the fault start line(s) {fl} (want exactly one naming {fault})")
    elif R_ANYFAULT.search(both):
        bad.append("a STRATA_WINDOW_FAULT line in an arm without a fault")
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
    ok, t = mod("r24").samework(a.out, "RECL", a.tag)
    print(t)
    gate(a, "PASS" if ok else "FAIL", t[:400])
    return 0 if ok else 1


# ------------------------------------------------------------------------------------------------ the twin pairs, the verdict
def twins(o, gates_path=None):
    """every pair whose two records exist: fwfx's twin -> o/twin/NAME.json and the gate twin_NAME; {name: result or None}"""
    F = mod("fwfx")
    o = Path(o)
    (o / "twin").mkdir(parents=True, exist_ok=True)
    res = {}
    for name, x, y, ch, info in PAIRS:
        pa, pb = o / "rec" / f"{x}.wrec", o / "rec" / f"{y}.wrec"
        chp = o / "fw" / f"{ch}.changes.json" if ch else None
        if not pa.exists() or not pb.exists() or (chp and not chp.exists()):
            res[name] = None
            line = f"{x} vs {y}: not compared (a record or the changes file missing)"
            st = "INFO" if info else "NOTAVAIL"
        else:
            try:
                r = F.twin(F.read_record(pa), F.read_record(pb), F.load_changes(str(chp) if chp else None))
                line = F.twin_line(r, x, y)
                st = "INFO" if info else ("PASS" if r["identical"] else "NOTAVAIL" if r["class"] == "structure" else "FAIL")
            except (OSError, ValueError, KeyError) as e:
                r, line, st = None, f"{x} vs {y}: not compared ({type(e).__name__}: {e})", "INFO" if info else "NOTAVAIL"
            res[name] = r
            (o / "twin" / f"{name}.json").write_text(json.dumps(dict(r or {}, line=line), indent=1) + "\n")
        if gates_path:
            with open(gates_path, "a") as f:
                f.write(f"twin_{name} {st} {line[:500]}\n")
    return res


def cmd_twins(a):
    res = twins(a.outdir, Path(a.outdir) / "gates.txt")
    print("; ".join(f"{k}: {'-' if v is None else 'identical' if v['identical'] else v['class']}" for k, v in res.items()))
    return 0


def tw(o, name):
    p = Path(o) / "twin" / f"{name}.json"
    try:
        d = json.loads(p.read_text())
        return d if "identical" in d else None
    except (OSError, ValueError):
        return None


def arm_state(g, tag):
    """(ok, why): a start counts when none of its gates FAILed, its env / line / rec / fault gates PASSed and, for a replay, its
    fid / rows / same gates PASSed (SHOULD 2's rows among them)"""
    st = lambda k: (g.get(k) or ("", ""))[0]   # noqa: E731
    bad = [f"{p}{tag}" for p in START_FAIL + START_VOID + REPLAY_GATES if st(f"{p}{tag}") == "FAIL"]
    if st(f"skip_{tag}") == "INFO":
        return False, "skipped"
    if bad:
        return False, ", ".join(bad) + " FAIL"
    need = ["env_", "line_", "rec_", "fault_"] + (list(REPLAY_GATES) if ARM[tag][0] else [])
    miss = [f"{p}{tag}" for p in need if st(f"{p}{tag}") != "PASS"]
    if miss:
        return False, ", ".join(f"{m} {st(m) or 'not written'}" for m in miss)
    return True, "ok"


def decide(o):
    o = Path(o)
    g = read_gates(o)
    st = lambda k: (g.get(k) or ("", ""))[0]   # noqa: E731
    det = lambda k: (g.get(k) or ("", ""))[1]   # noqa: E731
    na = []
    for k in REQUIRED_PRE:
        if st(k) != "PASS":
            na.append(f"{k} {st(k) or 'not run'}")
    stops = [f"{k}: {det(k)[:120]}" for k in STOP_KEYS if st(k) in ("FAIL", "INFO") and k in g and (k != "priority" or st(k) == "FAIL")]
    if stops:
        na.append("stopped (" + "; ".join(stops) + ")")
    arms = {}
    for tag, _s, _f, req in ARMS:
        ok, why = arm_state(g, tag)
        arms[tag] = (ok, why)
        if req and not ok:
            na.append(f"{tag}: {why}")
    if st("fix_FIX") != "PASS":
        na.append(f"fix_FIX {st('fix_FIX') or 'not run'}{(': ' + det('fix_FIX')[:160]) if det('fix_FIX') else ''}")
    slots = {}
    for tag, *_ in ARMS:
        try:
            f = json.loads((o / "lines" / f"{tag}.json").read_text())
            if arms[tag][0]:
                slots[tag] = tuple(f.get("slots") or ())
        except (OSError, ValueError):
            pass
    if len(set(slots.values())) > 1:
        na.append("the slot counts differ between the starts: " + ", ".join(f"{t} {s}" for t, s in slots.items()))
    T = {name: tw(o, name) for name, *_ in PAIRS}
    for name, x, y, _c, info in PAIRS:
        if info:
            continue
        r = T[name]
        if r is None:
            na.append(f"twin {name} ({x} vs {y}) not compared")
        elif r["class"] == "structure":
            na.append(f"twin {name} ({x} vs {y}): NOT TWINS - {r['first']}")
    lines, flags = [], []
    detr, ctl, fx, blind = T["det"], T["ctl"], T["fx"], T["blind"]
    cls = lambda r: None if r is None else ("identical" if r["identical"] else r["class"])   # noqa: E731
    if na:
        v1 = "FIXTURES NOT AVAILABLE (" + "; ".join(na)[:700] + ")"
    else:
        prem = []
        if not detr["identical"]:
            prem.append(f"determinism: FX vs FXrep differ ({detr['class']}, first at {detr['first']})")
        for name, r in (("ctl", ctl), ("fx", fx), ("blind", blind)):
            # (review 11-20 SHOULD) "ambiguous" (a kept row of a changed window right after another changed window) is a leak for
            # ctl (step 5) and the premise's conservative NOT DECIDED for fx / blind (it cannot occur there: a filler follows
            # every fixture window)
            if not r["identical"] and (r["class"] in ("before", "in-window") or (r["class"] == "ambiguous" and name != "ctl")):
                x, y = next((p[1], p[2]) for p in PAIRS if p[0] == name)
                word = {"before": "NON-DETERMINISM", "in-window": "COUPLING", "ambiguous": "AMBIGUOUS (after or in-window)"}[r["class"]]
                prem.append(f"{x} vs {y}: {word} at {r['first']}")
        if prem:
            v1 = "FIXTURES NOT DECIDED (premise: " + "; ".join(prem) + ")"
        elif blind["identical"]:
            v1 = ("FIXTURES NOT DECIDED (blind fixtures: FXf vs FXbroken byte-identical - the twin comparison did not see the "
                  "norollback fault's leak)")
        elif fx["class"] == "after":
            v1 = f"FIXTURES FAIL (a rollback leak: FX vs FXalt first differ at {fx['first']})"
        elif ctl["class"] in ("after", "ambiguous"):
            v1 = "FIXTURES NOT DECIDED (CTL: a rollback leak at a natural rejection - Karl decides)"
        else:
            v1 = (f"FIXTURES PASS (FX = FXalt byte-identical: {fx['rows'] - fx['masked']} rows compared (g, L at %.9g, X: the full "
                  f"row), {fx['masked']} rows masked in the 7 fixture windows; the premise holds; the negative control differed)")
    if ctl and not ctl["identical"] and ctl["class"] in ("after", "ambiguous"):
        flags.append(f"FLAG ctl: FO vs CTL differ {'AFTER' if ctl['class'] == 'after' else 'AMBIGUOUSLY (after or in-window, taken as a leak)'} "
                     f"a natural rejection's replaced rows (first at {ctl['first']}): a rollback leak at a natural rejection - whether "
                     "it counts as FAIL is parked for Karl (review SHOULD 1)")
    fmt = lambda r, x, y: (f"{x} vs {y}: not compared" if r is None else mod("fwfx").twin_line(r, x, y))   # noqa: E731
    lines.append(v1)
    lines.append("TWIN " + fmt(fx, "FX", "FXalt"))
    lines.append("PREMISE determinism " + ("identical" if cls(detr) == "identical" else str(cls(detr))) + "; row independence: "
                 + ", ".join(f"{n} {'not compared' if not r else 'IN-WINDOW' if r.get('class') == 'in-window' else 'AMBIGUOUS' if r.get('class') == 'ambiguous' else 'no in-window difference'}"
                             for n, r in (("ctl", ctl), ("fx", fx), ("blind", blind))))
    lines.append("NEGATIVE CONTROL " + fmt(blind, "FXf", "FXbroken"))
    lines.append("CTL " + fmt(ctl, "FO", "CTL") + (" (FLAG, parked for Karl)" if flags else ""))
    ib, idp = T["info_broken"], T["info_depth"]
    lines.append("INFO " + fmt(ib, "FX", "FXbroken") + " | " + (fmt(idp, "FXdf", "FXdb") if idp else
                 "FXdf vs FXdb not run (optional, as time allowed)"))
    lines.append(NEXT_LINE)
    (o / "verdict.txt").write_text("\n".join(lines) + "\n")
    detail = ["THE FIXTURES GATE (rule (c), the coordinator's 11-20 decisions): " + v1, ""]
    detail.append("ARMS: " + "; ".join(f"{t} {'ok' if ok else why}" for t, (ok, why) in arms.items()))
    detail.append("SLOTS: " + (", ".join(f"{t} {s}" for t, s in slots.items()) or "none read"))
    for name, x, y, ch, info in PAIRS:
        r = T[name]
        detail.append(f"PAIR {name} ({x} vs {y}{', masked by ' + ch + '.changes.json' if ch else ''}){' INFO' if info else ''}: "
                      + (fmt(r, x, y) if r else "not compared") + (("; differing rows: " + ", ".join(r["where"][:6])) if r and r.get("where") else ""))
    for k in ("fix_FIX",) + tuple(f"{p}{t}" for t, *_ in ARMS for p in ("rec_", "fid_", "rows_", "same_", "fault_")):
        if k in g:
            detail.append(f"GATE {k} {st(k)} {det(k)[:220]}")
    detail += flags
    rs = rules_state(o)
    if rs:
        detail.append(f"FLAG rules: {rs}")
    detail.append(NEXT_LINE)
    (o / "decision.txt").write_text("\n".join(detail) + "\n")
    (o / "decision.json").write_text(json.dumps({"verdict": v1, "lines": lines, "arms": {t: list(v) for t, v in arms.items()},
                                                 "slots": {t: list(s) for t, s in slots.items()},
                                                 "pairs": {n: T[n] for n, *_ in PAIRS}, "flags": flags}, indent=1) + "\n")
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
def fake_gap(o, knobs=None, drop=(), recl_lead=()):
    """a gate folder from the toy engine (fwfx.synth_*): RECL, the fixtures, every arm's own record, the gates the driver writes,
    the twins. KNOBS: {arm: dict(leak / coupling / drop_x / k / nondet / fault)}; DROP: arms not run"""
    F = mod("fwfx")
    o = Path(o)
    shutil.rmtree(o, ignore_errors=True)
    (o / "rec").mkdir(parents=True)
    (o / "lines").mkdir()
    G = o / "gates.txt"
    gl = [f"{k} PASS (selftest)" for k in REQUIRED_PRE]
    F.synth_recl(o / "rec" / "RECL.wrec", lead=recl_lead)
    ok, line = F.build_fixtures(o / "rec" / "RECL.wrec", o / "fw")
    gl.append(f"fix_FIX {'PASS' if ok else 'FAIL'} {line}")
    knobs = knobs or {}
    for tag, src, fault, _req in ARMS:
        if tag in drop:
            gl.append(f"skip_{tag} INFO (selftest: not run)")
            continue
        gl += [f"env_{tag} PASS (selftest)", f"line_{tag} PASS (selftest)", f"rec_{tag} PASS (selftest)"]
        (o / "lines" / f"{tag}.json").write_text(json.dumps({"slots": [3238, 3300]}))
        if not src:
            gl.append(f"fault_{tag} PASS (selftest)")
            continue
        kw = dict(knobs.get("*", {}), **knobs.get(tag, {}))
        kw.setdefault("fault", fault)
        F.synth_replay(source_path(o, src), o / "rec" / f"{tag}.wrec", **kw)
        rec = F.read_record(o / "rec" / f"{tag}.wrec")
        b, nr, nl, nx = F.rows_problems(rec, int(K_LOGITS))
        gl.append(f"rows_{tag} {'FAIL' if b else 'PASS'} {nr} rows {nl} L {nx} X {'; '.join(b[:1])}")
        gl += [f"fid_{tag} PASS (selftest)", f"same_{tag} PASS (selftest)",
               f"fault_{tag} {'PASS' if F.head_keys(rec).get('fault') == fault else 'FAIL'} (selftest)"]
    G.write_text("\n".join(gl) + "\n")
    twins(o, G)
    return o


def selftest(scratch):
    d = Path(scratch)
    if not str(d.resolve()).startswith(str((GD / "scratch").resolve())):
        print(f"selftest: SCRATCH must be under {GD}/scratch")
        return 2
    d.mkdir(parents=True, exist_ok=True)
    fails, n = [], 0

    def check(name, cond, got=""):
        nonlocal n
        n += 1
        if not cond:
            fails.append(name)
            print(f"  FAIL {name}: {str(got)[:300]}")
    # the window rule: gate 2B's, verbatim
    s2b = mod("s2b")
    check("window: window_ok is gate 2B's text verbatim (not widened)", inspect.getsource(window_ok) == inspect.getsource(s2b.window_ok),
          "differs")
    check("window: KARL_NIGHT_1119 is gate 2B's", KARL_NIGHT_1119 == s2b.KARL_NIGHT_1119)
    wk = window_ok(30, dt.datetime(2026, 11, 21, 10, 0), {"WORKWIN_STATE": str(d / "ww-none.json")})
    check("window: a Saturday is refused", not wk[0] and "not inside 07:00-18:00 of a weekday" in wk[1], wk)
    wl = window_ok(60, dt.datetime(2026, 11, 20, 17, 30), {"WORKWIN_STATE": str(d / "ww-none.json")})
    check("window: Friday 17:30 + 60 min (past 18:00) is refused", not wl[0], wl)
    # the configs on the real s2 file
    class A:
        pass
    a = A()
    a.what, a.outdir, a.out, a.log_dir, a.no_sha, a.src_s2, a.gate, a.gates = "make", str(d / "cfg"), str(d / "out"), str(d / "logs"), True, None, "cfg", str(d / "g.txt")
    rc = cmd_configs(a)
    check("configs: make + check on the real r25-port0216-s2.json PASS", rc == 0, Path(a.gates).read_text()[-300:])
    c = json.loads((d / "cfg" / "FXbroken.json").read_text())
    check("configs: FXbroken = the frozen form + replay of FXalt + LOGITS 8 + FAULT norollback", arg_of(c, "--pcie-frac") == ["0"]
          and arg_of(c, "--adapt-swaps") == ["0"] and arg_of(c, "--expert-cache") == ["2500"] and c["env"]["STRATA_ADAPT_FETCH"] == "0"
          and c["env"][REP_ENV].endswith("/fw/FXalt.wrec") and c["env"][LOG_ENV] == "8" and c["env"][FAULT_ENV] == "norollback"
          and c["env"]["STRATA_DEBUG"] == "1" and c["exe"].endswith("engine-r25p0216rr/strata"), c["env"].get(FAULT_ENV))
    r = json.loads((d / "cfg" / "RECL.json").read_text())
    check("configs: RECL records only (no replay / logits / fault key)", REC_ENV in r["env"] and not any(k in r["env"] for k in (REP_ENV, LOG_ENV, FAULT_ENV)))
    c2 = dict(c, env=dict(c["env"], STRATA_ADAPT_FETCH="2"))
    (d / "cfg" / "FXbroken.json").write_text(json.dumps(c2))
    b = config_problems(d / "cfg", True)
    check("configs: an arm with STRATA_ADAPT_FETCH=2 (not frozen) fails the check", any("FXbroken: differs from its recipe" in x for x in b), b)
    cfg = json.loads((d / "cfg" / "FX.json").read_text())
    # the pins on the real s2 file (gate 2B's PINS2)
    a.config, a.gate = str(S2), "pins"
    cmd_pins(a)
    check("pins: PINS2 on the real r25-port0216-s2.json", Path(a.gates).read_text().splitlines()[-1].startswith("pins PASS"))
    # envchk
    good = [(1, dict(cfg["env"]), [cfg["exe"], "--serve"] + served_args(cfg), "abc", ["python", cfg["server"], "--config", "/c/FX.json"], dict(cfg["env"]))]
    # (11-20 run fix) the server's order: user_args' --kv-resident LAST; the config's own order is not what the server runs
    check("served_args: P2's user_args --kv-resident 32768 move to the end, once", served_args(cfg)[-2:] == ["--kv-resident", "32768"]
          and served_args(cfg).count("--kv-resident") == 1 and len(served_args(cfg)) == len(cfg["args"]), served_args(cfg)[-4:])
    raw = [(1, dict(cfg["env"]), [cfg["exe"], "--serve"] + cfg["args"], "abc", ["python", cfg["server"], "--config", "/c/FX.json"], dict(cfg["env"]))]
    check("envchk: the config's own order (--kv-resident in place, not where the server puts it) fails",
          any("its argv is not" in x for x in envchk_problems(raw, "/c/FX.json", cfg, "abc")) or cfg["args"] == served_args(cfg))
    check("envchk: the arm as configured passes", envchk_problems(good, "/c/FX.json", cfg, "abc") == [], envchk_problems(good, "/c/FX.json", cfg, "abc"))
    bad1 = [(1, dict(good[0][1], STRATA_WINDOW_FAULT="norollback"), *good[0][2:])]
    check("envchk: a fault behind a no-fault arm's config fails", any("STRATA_WINDOW_FAULT=norollback set behind" in x for x in envchk_problems(bad1, "/c/FX.json", cfg, "abc")))
    bad2 = [(1, dict(good[0][1], STRATA_ADAPT_FETCH="2"), *good[0][2:])]
    check("envchk: STRATA_ADAPT_FETCH=2 in the engine fails", any("STRATA_ADAPT_FETCH=2" in x for x in envchk_problems(bad2, "/c/FX.json", cfg, "abc")))
    bad3 = [(1, good[0][1], good[0][2], "abc", good[0][4], dict(good[0][5], STRATA_WINDOW_FAULT="depth"))]
    check("envchk: a fault in the server only fails", any("server STRATA_WINDOW_FAULT=depth set behind" in x for x in envchk_problems(bad3, "/c/FX.json", cfg, "abc")))
    # lines
    rp = cfg["env"][REP_ENV]

    def log(tag, c, fault=None, extra=""):
        t = (f"[strata] 2026-11-20 09:00:00 engine started: {' '.join([c['exe'], '--serve'] + served_args(c))}\n"
             "strata mtp: EXACT speculative sampling on (STRATA_SPEC_EXACT): mock\nstrata generate: expert cache 3238 slots, 6.2 GiB\n"
             "strata generate: CUDA1: 3300 additional experts, 6.21 GiB\n"
             f"strata serve: STRATA_WINDOW_RECORD {c['env'][REC_ENV]}: every decode window is written (rows, accepted count, bonus)\n")
        if REP_ENV in c["env"]:
            t += f"strata serve: STRATA_WINDOW_REPLAY {c['env'][REP_ENV]}: 4 requests, 90 windows, replayed in order (each GEN ...)\n"
            if fault:
                t += f"strata serve: STRATA_WINDOW_FAULT={fault}: DIAGNOSTIC FAULT INJECTION - every commit ...\n"
            t += "".join(f"strata serve: STRATA_WINDOW_REPLAY: request {i} replayed recorded request {i}: 20 windows, 80 tokens (stop)\n" for i in range(4))
        return t + extra
    bl, fl = line_problems(log("FX", cfg), "", cfg, "FX")
    check("lines: a replay arm's log as configured passes; slots read", bl == [] and fl["slots"] == [3238, 3300] and fl["replayed"] == 4, bl)
    cb = json.loads((d / "cfg" / "FXf.json").read_text())
    check("lines: a fault arm with its fault line passes", line_problems(log("FXf", cb, "norollback"), "", cb, "FXf")[0] == [])
    check("lines: a fault arm without its fault line fails", any("fault start line" in x for x in line_problems(log("FXf", cb), "", cb, "FXf")[0]))
    check("lines: a fault line in a no-fault arm fails", any("arm without a fault" in x for x in line_problems(log("FX", cfg, "norollback"), "", cfg, "FX")[0]))
    for frag, why in (("strata generate: PCIe probe: 57.8 GB/s\n", "PCIe probe"), ("strata serve: STRATA_ADAPT_FETCH=2: the PCIe share takes\n", "fetch"),
                      ("strata serve: STRATA_WINDOW_REPLAY: request 1 (recorded 1) MISMATCH - not a faithful replay: 3 of 20\n", "MISMATCH"),
                      ("strata serve: PCIe share: the CPU pool takes 45 us\n", "PCIe share")):
        check(f"lines: {why} in a replay arm's log fails", line_problems(log("FX", cfg, extra=frag), "", cfg, "FX")[0] != [], why)
    t3 = log("FX", cfg).replace("request 3 replayed recorded request 3", "request 3 replayed recrded request 3")
    check("lines: 3 'replayed' lines for 4 recorded requests fails", any("3 'replayed recorded request'" in x for x in line_problems(t3, "", cfg, "FX")[0]))
    cr = json.loads((d / "cfg" / "RECL.json").read_text())
    check("lines: the record arm's log passes; a replay line there fails", line_problems(log("RECL", cr), "", cr, "RECL")[0] == [] and
          line_problems(log("RECL", cr, extra="strata serve: STRATA_WINDOW_REPLAY: request 0 replayed recorded request 0: 2 windows\n"), "", cr, "RECL")[0] != [])
    check("lines: a fatal line in the server log fails", line_problems(log("FX", cfg), "[strata] the engine had stopped (exit code 139)", cfg, "FX")[0] != [])
    # fwfx's own selftest
    p = subprocess.run([sys.executable, "-I", "-B", str(FWFX), "selftest", str(d / "fwfx")], capture_output=True, text=True, timeout=300)
    check("fwfx.py selftest: 0 failures", p.returncode == 0 and "0 failure(s)" in p.stdout, p.stdout[-300:])
    # THE VERDICT on synthetic gaps (the toy engine: a clean rollback unless a knob says otherwise)
    cases = [
        ("PASS", {}, (), "FIXTURES PASS (FX = FXalt byte-identical"),
        ("FAIL: a leak in every arm (an engine bug)", {"*": {"leak": True}}, (), "FIXTURES FAIL (a rollback leak: FX vs FXalt first differ at"),
        ("NOT DECIDED premise: coupling", {"*": {"coupling": True}}, (), "FIXTURES NOT DECIDED (premise:"),
        ("NOT DECIDED premise: FXrep not deterministic", {"FXrep": {"nondet": True}}, (), "FIXTURES NOT DECIDED (premise: determinism: FX vs FXrep differ"),
        ("NOT DECIDED blind: the fault does nothing", {"FXf": {"fault": None}, "FXbroken": {"fault": None}}, (), "FIXTURES NOT DECIDED (blind fixtures"),
        ("NOT DECIDED CTL: a leak only where the fixtures are not (CTL)", {"CTL": {"leak": True}, "FO": {"leak": True}}, (), "FIXTURES NOT DECIDED (CTL: a rollback leak at a natural rejection - Karl decides)"),
        ("NOT AVAILABLE: FXalt's X lines missing (SHOULD 2)", {"FXalt": {"drop_x": True}}, (), "FIXTURES NOT AVAILABLE (FXalt: rows_FXalt FAIL"),
        ("NOT AVAILABLE: CTL's L lines of 7 ids", {"CTL": {"k": 7}}, (), "FIXTURES NOT AVAILABLE (CTL: rows_CTL FAIL"),
        ("NOT AVAILABLE: a required arm not run", {}, ("FXbroken",), "FIXTURES NOT AVAILABLE (FXbroken: skipped"),
    ]
    for name, kn, drop, want in cases:
        og = fake_gap(d / "gap", kn, drop)
        if name.startswith("NOT DECIDED blind"):   # (the fault arms keep their fault keys; the toy engine ignored them)
            gt = (og / "gates.txt").read_text().replace("fault_FXf FAIL", "fault_FXf PASS").replace("fault_FXbroken FAIL", "fault_FXbroken PASS")
            (og / "gates.txt").write_text(gt)
        v = decide(og)
        check(f"decide: {name}", v.startswith(want), v)
    og = fake_gap(d / "gap", {"CTL": {"leak": True}, "FO": {"leak": True}})
    decide(og)
    check("decide: the CTL case carries the FLAG line, parked for Karl", "FLAG ctl: FO vs CTL differ AFTER" in (og / "decision.txt").read_text())
    # (review 11-20 SHOULD) a natural-rejection leak whose first visible row is in the next window, itself changed: AMBIGUOUS ->
    # NOT DECIDED (CTL) with the FLAG, never NOT DECIDED (premise: coupling)
    og = fake_gap(d / "gap", {"CTL": {"leak": True}, "FO": {"leak": True}}, (), [("mtp", 7, 2, 0), ("mtp", 7, 1, 0)])
    v = decide(og)
    check("decide (SHOULD): a leak at a natural rejection followed by a changed window is NOT DECIDED (CTL), not the premise",
          v.startswith("FIXTURES NOT DECIDED (CTL:") and "AMBIGUOUSLY" in (og / "decision.txt").read_text(), v)
    og = fake_gap(d / "gap", {"*": {"coupling": True}}, (), [("mtp", 7, 2, 0), ("mtp", 7, 1, 0)])
    check("decide: coupling with the same lead is still the premise (in-window at the first changed window)",
          decide(og).startswith("FIXTURES NOT DECIDED (premise:"))
    og = fake_gap(d / "gap", {}, ("FXdf", "FXdb"))
    v = decide(og)
    check("decide: the optional depth pair not run still PASSes; INFO says not run", v.startswith("FIXTURES PASS") and
          "FXdf vs FXdb not run" in (og / "verdict.txt").read_text(), v)
    og = fake_gap(d / "gap")
    with open(og / "gates.txt", "a") as f:
        f.write("kstop INFO a kernel-error marker seen during FXalt\n")
    check("decide: a kernel stop is NOT AVAILABLE (stopped)", decide(og).startswith("FIXTURES NOT AVAILABLE (stopped"))
    og = fake_gap(d / "gap")
    (og / "lines" / "FXrep.json").write_text(json.dumps({"slots": [3237, 3300]}))
    check("decide: unequal slot counts are NOT AVAILABLE", "slot counts differ" in decide(og))
    print(f"gate0216fx selftest: {n} checks, {len(fails)} failure(s)")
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
    for x in (c, p, w, e, li, sw):
        x.add_argument("--gate")
        x.add_argument("--gates")
    a = ap.parse_args()
    if a.cmd == "selftest":
        return selftest(a.scratch)
    if a.cmd == "configs" and a.what == "make" and (not a.out or not a.log_dir):
        ap.error("configs make needs --out and --log-dir")
    return {"configs": cmd_configs, "pins": cmd_pins, "window": cmd_window, "envchk": cmd_envchk, "lines": cmd_lines,
            "samework": cmd_samework, "arms": cmd_arms, "twins": cmd_twins, "rules": cmd_rules, "decide": cmd_decide}[a.cmd](a)


if __name__ == "__main__":
    sys.exit(main())
