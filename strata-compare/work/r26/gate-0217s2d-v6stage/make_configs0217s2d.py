#!/usr/bin/env python3
"""make_configs0217s2d.py - r26 (written 2026-11-20 at the desk, NOT RUN on a gap: only `make` / `check` into scratch/ and the rules'
selftest ran; v6 added 11-20 afternoon by scratch/v6/edit_mkcfg.py, every edit counted): the arm configs of GATE 2D-v17, v0.2.17'S NEW DEFAULTS ONE AT A TIME against P2 (results/r25/STAGE2-PLAN-1119.md 2D
item 3, Karl 11-20; results/r26/GATE-0217-2C-2D.md; the driver work/r26/gate-0217s2d-v6stage/gap-gate0217s2d.sh, the rules
gate0217s2d_rules.py). Copied from the reviewed work/r25/gate-0216s2d/make_configs0216s2d.py (its form: one arm a part, THE ONLY
CHANGE checked key by key), then changed: five parts; P2 = the r26 stage-2 config; the CLI form P2H = the identity gate's
(the form its exact7 reference results/r26/gate-0217id/e7ref.json ran). The gate's configs are written AT RUN TIME into the
gate's own folder (results/r26/gate-0217s2d-PART/configs/; the dry run and the mock: their scratch), never into configs/.
Every source config is only read; nothing is written outside OUTDIR and --log-dir.

  make OUTDIR --part v1..v6 --log-dir DIR [--src-s2a P] [--src-s2 P] [--no-sha] [--gate G --gates F]   configs + manifest, check
  check OUTDIR [--no-sha] [--gate G --gates F]          every config = its recipe recomputed now

THE SIX PARTS (one arm each, judged on its own against P2; the values are v0.2.17's own defaults):
  v1 (2D-v17-1) PL = P2 with STRATA_L2_PF "0" -> "1"     (engine/src/core/nv_defaults.cpp:68, the sm_120 table)
  v2 (2D-v17-2) PQ = P2 with STRATA_Q80_ROWS1 "0" -> "1" (nv_defaults.cpp:70)
  v3 (2D-v17-3) PE = P2 with STRATA_EXP_MODE "0" -> "8"  (nv_defaults.cpp:72)
  v4 (2D-v17-4) PD = P2 with STRATA_POOL_DEP "0" -> "1"  (engine/src/kernels/cpu/pool.cpp:854: on unless "0"; "1" is on)
  v5 (2D-v17-5) PS = P2 WITHOUT STRATA_PREFILL_CPU_SHARE (0.4), STRATA_PREFILL_CPU_SHARE_MAX (1792) and
                STRATA_PREFILL_CPU_SHARE_AUTO (0): v0.2.17's default-armed, link-aware CPU prompt share. The link rule
                (engine/src/prefill/prefill.cpp:489 link_rule_env / link_rule_on, :3794 arm_cpu_share) arms ONLY the
                default share (cpu_share_explicit() == -2: STRATA_PREFILL_CPU_SHARE unset), and an explicit
                STRATA_PREFILL_CPU_SHARE_MAX / _NT keeps its meaning (cpu_share_max(), cpu_share_nt()); unset _AUTO = on for a
                discrete cc 12.0 card with the link probed. So removing the three keys is how it engages: ONE RULE CHANGED, three
                keys (the only-change check below names exactly them).
  v6 (2D-v17-6) PR = P2 with the engine argument --short-read "64" -> "16" (v0.2.17's default on a CUDA 12.0 card when every
                layer is fused-only and the staged entry is on: engine/include/strata/prefill/staged_fo_rule.hpp:47
                kSm120ShortRead, prefill.cpp Prefill::short_read_default, generate.cpp: `if (!o.short_read_set) o.short_read =
                short_read_default(...)`). SET EXPLICITLY, not left to the default: the engine resolves it silently (no line
                prints o.short_read), so the start log cannot show it resolved to 16 here; the code's inputs do (the start line
                "shorter chunks run 48 on the staged fused entry" = every layer fused-only with the entry on; the 5080, device 0,
                is cc 12.0; STRATA_SM120_PERF unset), and an explicit 16 is that value whichever card is current when it resolves.
                No env key changes: THE ONLY CHANGE is that one argument (the only-change check names it). The CLI form PRH
                carries it too (the CLI never reads it: --serve only).
SOURCES (read only): results/r26/port0217/r26-port0217-s2.json (P2, written once by the identity gate's maker `s2 --write`;
never served), results/r25/port0216/r25-port0216-s2.json (2A's P2: P2's recipe source), and the reviewed makers whose recipes
are reused UNCHANGED (imported, never copied): work/r25/gate-0216s2b/make_configs0216s2b.py (2B's served P2: the s2 file's test
form + INSTR) and work/r26/gate-0217id/make_configs0217id.py (the identity gate's P2H and its s2_problems). --src-s2a / --src-s2
replace the two files ONLY for the mock test and the selftest.

RECIPES (each its own engine log in --log-dir, engine-g0217s2d-NAME.log: never a served or shared config's log):
  P2    gate 2B's P2 recipe on r26's file (make_configs0216s2b.recipe("P2", ..., r26-port0217-s2.json)): its test form + the
        decode instrumentation INSTR, --max-context 262144, STRATA_ADAPT_FETCH=2 - the port as served on the test port. Every
        served start of the base arm (tag letter P).
  P2H   the identity gate's P2H (make_configs0217id.recipe("P2H")): P2's test form without STRATA_ADAPT_FETCH at --max-context
        131072 - the CLI form results/r26/gate-0217id/e7ref.json ran (its stored configs/P2H.json: the rules check them equal).
  X / XH  the part's arm: P2 / P2H with the part's change only (served tag letters L Q E D S R).
CHECKS (`check`; every one must hold, else CONFIG CHECK FAILED and the gate does not open):
  - the s2 file = its recipe from 2A's file now (the identity gate's s2_problems, imported); the sources' sha256 at `make` = now;
  - every config = its recipe recomputed now (key by key, the comment apart); P2 / P2H = the imported recipes (log, comment apart);
  - THE ONLY CHANGE: the arm = P2 and its CLI form = P2H in every key - args, server, exe, sampling, every other env value -
    apart from the log, the comment and exactly the part's env keys (v1-v4: one key, P2's pin "0" -> the default's value;
    v5: the three share keys gone) - v6: no env key, and the args equal but for the one --short-read value (64 -> 16);
  - the served pair: engine-r26p0217s2/strata, strata-r26p0217's server; --max-context 262144; STRATA_ADAPT_FETCH=2 and no
    other fetch / read-back key; INSTR exactly; the CLI pair: no fetch / read-back key, no INSTR key, --max-context 131072;
  - all: the standard sampling (T 1.0 / 0.95 / 20 / min-p 0.05); STRATA_HC_UPMIX=1; STRATA_PREFILL_V2=1; STRATA_GR_FORK=0;
    --kv-resident 32768 (args and user_args); --short-read 64 (v6's arm: 16) and --conversation-spill-mib 0; v0.2.17's other pins as P2 has
    them (each part changes only its own); its log in --log-dir under the gate's name;
  - unless --no-sha: the engine exists and = its SHA256 file.
"""
import argparse
import hashlib
import importlib.util
import json
import sys
from pathlib import Path

sys.dont_write_bytecode = True

WS = Path("/home/USER/ai-speed-testing/strata-compare")
SRC_S2A = WS / "results/r25/port0216/r25-port0216-s2.json"   # 2A's P2 (r26's P2 is its recipe)
S2 = WS / "results/r26/port0217/r26-port0217-s2.json"
MKID = WS / "work/r26/gate-0217id/make_configs0217id.py"
MK2B = WS / "work/r25/gate-0216s2b/make_configs0216s2b.py"
E2 = WS / "engine-r26p0217s2/strata"
SRV2 = WS / "strata-r26p0217/terminal/serve/server.py"
SHARE_KEYS = ("STRATA_PREFILL_CPU_SHARE", "STRATA_PREFILL_CPU_SHARE_MAX", "STRATA_PREFILL_CPU_SHARE_AUTO")
CHANGE = {   # part -> {env key: the arm's value (None: removed)}
    "v1": {"STRATA_L2_PF": "1"},
    "v2": {"STRATA_Q80_ROWS1": "1"},
    "v3": {"STRATA_EXP_MODE": "8"},
    "v4": {"STRATA_POOL_DEP": "1"},
    "v5": {k: None for k in SHARE_KEYS},
    "v6": {},                       # (v6 changes an engine argument, not an env key: ARG_CHANGE)
}
ARG_CHANGE = {"v6": {"--short-read": "16"}}   # part -> {engine argument: the arm's value} (v0.2.17's sm_120 class default)
BASE_ARG = {"v6": {"--short-read": "64"}}     # (P2's pin, checked)
BASE_VAL = {   # the same keys in P2 / P2H (the r26 file's values; checked)
    "v1": {"STRATA_L2_PF": "0"}, "v2": {"STRATA_Q80_ROWS1": "0"}, "v3": {"STRATA_EXP_MODE": "0"}, "v4": {"STRATA_POOL_DEP": "0"},
    "v5": {"STRATA_PREFILL_CPU_SHARE": "0.4", "STRATA_PREFILL_CPU_SHARE_MAX": "1792", "STRATA_PREFILL_CPU_SHARE_AUTO": "0"},
    "v6": {},
}
ARM = {"v1": "PL", "v2": "PQ", "v3": "PE", "v4": "PD", "v5": "PS", "v6": "PR"}
PARTS = tuple(ARM)
NAMES = {p: ("P2", ARM[p], "P2H", ARM[p] + "H") for p in PARTS}
# (S1, review 11-20) v6's FROZEN exactness-only set: P2 in the fixtures gate's FX freeze (results/r26/gate-0217fx/configs/FX.json:
# --expert-cache 2500, --pcie-frac 0, --adapt-swaps 0, STRATA_ADAPT_FETCH=0 - NOT its test settings: no STRATA_IQ_MT_MIN, no
# window record / replay; INSTR stays P2's) at --short-read 64 (P2F), 16 (PRF) and 0 (PNF: the negative control, every part
# batched). Served form, 16k only. Each F config: P2 + the freeze + its --short-read, THE ONLY CHANGES (checked).
FROZEN = {"P2F": "64", "PRF": "16", "PNF": "0"}
FREEZE_SET = {"--expert-cache": "2500"}                       # (P2's "auto" -> 2500)
FREEZE_ADD = ["--pcie-frac", "0", "--adapt-swaps", "0"]       # (appended; P2 has neither)
FREEZE_ENV = {"STRATA_ADAPT_FETCH": "0"}                      # (P2's 2 -> 0: the pins' named exception)
NAMES["v6"] = NAMES["v6"] + tuple(FROZEN)
SERVED = ("P2",) + tuple(ARM.values())
INSTR = {"STRATA_DEBUG": "1", "STRATA_DECODE_TIMING": "1", "STRATA_SPEC_DEPTH": "1"}
OTHER_PINS = {"STRATA_MTP_BATCH_F16": "0", "STRATA_WINDOW_WARM": "0", "STRATA_TOOL_MARKUP_RETRY": "0", "STRATA_OOMD_PACER": "0",
              "STRATA_KV_HOST_DMA": "0", "STRATA_SPLIT_CPU_SHARE": "0", "STRATA_NO_KQ512": "1"}
V17_KEYS = ("STRATA_L2_PF", "STRATA_Q80_ROWS1", "STRATA_EXP_MODE", "STRATA_POOL_DEP") + SHARE_KEYS
ARG_PINS = {"--conversation-spill-mib": "0", "--short-read": "64"}
FETCH_PREFIX = "STRATA_ADAPT_FETCH"
VERIFY = ("STRATA_ADAPT_FETCH_VERIFY", "STRATA_ADAPT_CHECKRES")
CTX = {"served": "262144", "cli": "131072"}
STANDARD = {"temperature": 1.0, "top_p": 0.95, "top_k": 20, "min_p": 0.05}
WHAT = {"v1": "STRATA_L2_PF=1 (the next layer's dense weights prefetched into L2 while a decode window waits for the CPU experts)",
        "v2": "STRATA_Q80_ROWS1=1 (the one-row-per-block Q8_0 dense matvec on the 12.0 card)",
        "v3": "STRATA_EXP_MODE=8 (the grouped native experts' mode-8 layout, both cards)",
        "v4": "STRATA_POOL_DEP=1 (the CPU pool's per-expert dependency queue)",
        "v5": "no STRATA_PREFILL_CPU_SHARE / _MAX / _AUTO (v0.2.17's default-armed, link-aware CPU prompt share)",
        "v6": "--short-read 16 (v0.2.17's default on a 12.0 card: fresh parts of 17-64 tokens read batched, not through the windows)"}
_M = {}


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def mkid():
    if "id" not in _M:
        _M["id"] = load("make_configs0217id_g17d", MKID)
    return _M["id"]


def mk2b():
    if "b" not in _M:
        _M["b"] = load("make_configs0216s2b_g17d", MK2B)
    return _M["b"]


def sha(p, n=None):
    h = hashlib.sha256(Path(p).read_bytes()).hexdigest()
    return h[:n] if n else h


def gate(a, status, detail):
    if getattr(a, "gates", None) and getattr(a, "gate", None):
        with open(a.gates, "a") as f:
            f.write(f"{a.gate} {status} {detail}\n")


def logname(log_dir, n):
    return str(Path(log_dir) / f"engine-g0217s2d-{n}.log")


def part_of(n):
    for p, a in ARM.items():
        if n in (a, a + "H"):
            return p
    return None


def comment(n):
    if n == "P2":
        return "gate 2B's P2 recipe on r26-port0217-s2.json (its test form + INSTR: the rebased port as served, every v0.2.17 default pinned off)"
    if n in FROZEN:
        return (f"P2 in the fixtures gate's FX freeze (--expert-cache 2500 --pcie-frac 0 --adapt-swaps 0, STRATA_ADAPT_FETCH=0) at "
                f"--short-read {FROZEN[n]} - v6's frozen exactness-only set")
    if n == "P2H":
        return "the identity gate's P2H (P2's CLI form, no STRATA_ADAPT_FETCH, --max-context 131072: results/r26/gate-0217id/e7ref.json's form)"
    p = part_of(n)
    return f"{'P2H' if n.endswith('H') else 'P2'} + {WHAT[p]} - the only change"


def recipe(n, log_dir, src_s2=S2):
    """the config NAME: P2 = 2B's recipe on r26's file, P2H = the identity gate's recipe (their own functions), an arm = its base
    with the part's change"""
    p = part_of(n)
    if p:
        c = recipe("P2H" if n.endswith("H") else "P2", log_dir, src_s2)
        env = dict(c["env"])
        for k, v in CHANGE[p].items():
            if v is None:
                env.pop(k, None)
            else:
                env[k] = v
        c["env"] = env
        for k, v in ARG_CHANGE.get(p, {}).items():   # (v6: the one engine argument's value)
            c["args"] = set_arg(c["args"], k, v)
    elif n in FROZEN:   # (S1) P2 + the FX freeze + its --short-read
        c = recipe("P2", log_dir, src_s2)
        args = [str(x) for x in c["args"]]
        for k, v in FREEZE_SET.items():
            args = set_arg(args, k, v)
        c["args"] = set_arg(args, "--short-read", FROZEN[n]) + list(FREEZE_ADD)
        c["env"] = dict(c["env"], **FREEZE_ENV)
    elif n == "P2":
        c = mk2b().recipe("P2", log_dir, src_s2)
    elif n == "P2H":
        c = mkid().recipe("P2H", log_dir, src_s2)
    else:
        raise ValueError(n)
    c["log"] = logname(log_dir, n)
    c["_comment"] = (f"r26 gate 2D-v17 (work/r26/gate-0217s2d-v6stage/make_configs0217s2d.py): arm {n} = {comment(n)}. Measurement only, "
                     "never served.")
    return c


def cmd_make(a):
    out = Path(a.outdir)
    out.mkdir(parents=True, exist_ok=True)
    s2a = Path(a.src_s2a) if getattr(a, "src_s2a", None) else SRC_S2A
    s2 = Path(a.src_s2) if getattr(a, "src_s2", None) else S2
    for n in NAMES[a.part]:
        (out / f"{n}.json").write_text(json.dumps(recipe(n, a.log_dir, s2), indent=1) + "\n")
    man = {"part": a.part, "log_dir": str(a.log_dir), "made": list(NAMES[a.part]), "src_s2a": str(s2a), "src_s2": str(s2),
           "_shas": {"s2a": sha(s2a) if s2a.exists() else None, "s2": sha(s2) if s2.exists() else None,
                     "mkid": sha(MKID), "mk2b": sha(MK2B)}}
    (out / "manifest.json").write_text(json.dumps(man, indent=1) + "\n")
    print(f"gate configs in {out}: {', '.join(NAMES[a.part])} (part {a.part}; P2 {s2}, its recipe from {s2a.name})")
    return cmd_check(a)


def set_arg(args, k, v):
    """ARGS with the value after the one flag K replaced by V (the flag must be there exactly once)"""
    x = [str(a) for a in args]
    at = [i for i, a in enumerate(x) if a == k]
    if len(at) != 1 or at[0] + 1 >= len(x):
        raise ValueError(f"{k} is not in the args exactly once with a value")
    x[at[0] + 1] = v
    return x


def arg_of(c, k):
    x = [str(v) for v in c.get("args", [])]
    return [x[i + 1] if i + 1 < len(x) else None for i, v in enumerate(x) if v == k]


def frozen_change(c, p2, n):
    """(S1) [problems]: C = P2 with exactly the FX freeze (--expert-cache 2500, + --pcie-frac 0 --adapt-swaps 0, STRATA_ADAPT_FETCH
    0) and --short-read FROZEN[n]; nothing else differs but the log and the comment"""
    if c is None:
        return ["config missing"]
    bad = []
    top = sorted(k for k in set(c) | set(p2) if k not in ("log", "_comment", "env", "args") and c.get(k) != p2.get(k))
    if top:
        bad.append(f"differs from P2 beyond the log / comment / env / args in {top}")
    ec, ep = c.get("env", {}), p2.get("env", {})
    de = sorted(k for k in set(ec) | set(ep) if ec.get(k) != ep.get(k))
    if de != sorted(FREEZE_ENV) or any(ec.get(k) != v for k, v in FREEZE_ENV.items()):
        bad.append(f"its env differs from P2's in {de} (want exactly {FREEZE_ENV}: the freeze)")
    a = [str(x) for x in c.get("args", [])]
    if a[-len(FREEZE_ADD):] != FREEZE_ADD:
        bad.append(f"its args do not end with {FREEZE_ADD}")
    else:
        try:
            back = set_arg(set_arg(a[:-len(FREEZE_ADD)], "--short-read", "64"), "--expert-cache", arg_of(p2, "--expert-cache")[0])
            if back != [str(x) for x in p2.get("args", [])]:
                bad.append("its args differ from P2's beyond the freeze and --short-read")
        except (ValueError, IndexError) as e:
            bad.append(f"its args: {e}")
    if arg_of(c, "--expert-cache") != ["2500"] or arg_of(c, "--short-read") != [FROZEN[n]]:
        bad.append(f"--expert-cache {arg_of(c, '--expert-cache')} / --short-read {arg_of(c, '--short-read')} (want 2500 / {FROZEN[n]})")
    return bad


def only_change(arm, base, part):
    """the arm differs from its base only in the log, the comment and the part's env keys (to the arm's values / removed)"""
    bad = []
    ac = ARG_CHANGE.get(part, {})
    skip = ("log", "_comment", "env") + (("args",) if ac else ())
    top = sorted(k for k in set(arm) | set(base) if k not in skip and arm.get(k) != base.get(k))
    if top:
        bad.append(f"differs from its base beyond the log / comment / env{' / the args' if ac else ''} in {top}")
    if ac:   # (v6) the args: equal to the base's once the part's argument values are put back, and each at the arm's value
        try:
            back = list(arm.get("args", []))
            for k in ac:
                back = set_arg(back, k, BASE_ARG[part][k])
            if back != [str(a) for a in base.get("args", [])]:
                bad.append(f"its args differ from its base's beyond {sorted(ac)}")
        except ValueError as e:
            bad.append(f"its args: {e}")
        for k, v in ac.items():
            if arg_of(arm, k) != [v]:
                bad.append(f"{k} {arg_of(arm, k)} (want [{v!r}])")
            if arg_of(base, k) != [BASE_ARG[part][k]]:
                bad.append(f"the base's {k} {arg_of(base, k)} (want [{BASE_ARG[part][k]!r}])")
    ea, eb = arm.get("env", {}), base.get("env", {})
    de = sorted(k for k in set(ea) | set(eb) if ea.get(k) != eb.get(k))
    if de != sorted(CHANGE[part]):
        bad.append(f"its env differs from its base's in {de} (want exactly {sorted(CHANGE[part])})")
    for k, v in CHANGE[part].items():
        if ea.get(k) != v:
            bad.append(f"{k}={ea.get(k, 'unset')} (want {v if v is not None else 'unset'})")
        if eb.get(k) != BASE_VAL[part][k]:
            bad.append(f"the base's {k}={eb.get(k, 'unset')} (want {BASE_VAL[part][k]})")
    return bad


def problems(out, no_sha=False):
    bad = []
    try:
        man = json.loads((out / "manifest.json").read_text())
    except (OSError, ValueError):
        return ["manifest.json missing"]
    part, log_dir = man.get("part"), man.get("log_dir")
    if part not in NAMES:
        return [f"manifest part {part!r} (want one of {', '.join(PARTS)})"]
    s2a, s2 = Path(man.get("src_s2a") or SRC_S2A), Path(man.get("src_s2") or S2)
    for nm, p in (("s2a", s2a), ("s2", s2), ("mkid", MKID), ("mk2b", MK2B)):
        if not p.exists() or sha(p) != man.get("_shas", {}).get(nm):
            bad.append(f"{p.name} changed since the configs were made")
    if bad:
        return bad
    bad += mkid().s2_problems(s2, s2a)
    cfgs = {}
    for n in NAMES[part]:
        p = out / f"{n}.json"
        if not p.exists():
            bad.append(f"{n}: config missing")
            continue
        cfgs[n] = json.loads(p.read_text())
        want = recipe(n, log_dir, s2)
        d = sorted(k for k in set(cfgs[n]) | set(want) if k != "_comment" and cfgs[n].get(k) != want.get(k))
        if d:
            bad.append(f"{n}: differs from its recipe now in {d}")
    if bad:
        return bad
    noskip = lambda c: {k: v for k, v in c.items() if k not in ("log", "_comment")}   # noqa: E731
    if noskip(cfgs["P2"]) != noskip(mk2b().recipe("P2", log_dir, s2)):
        bad.append("P2 is not gate 2B's P2 recipe on r26's file (the log and the comment apart)")
    if noskip(cfgs["P2H"]) != noskip(mkid().recipe("P2H", log_dir, s2)):
        bad.append("P2H is not the identity gate's P2H recipe (the log and the comment apart)")
    arm = ARM[part]
    for a_, b_ in ((arm, "P2"), (arm + "H", "P2H")):
        bad += [f"{a_}: {x}" for x in only_change(cfgs[a_], cfgs[b_], part)]
    if part == "v6":   # (S1) THE ONLY CHANGES of the frozen set: P2F = P2 + the freeze; PRF / PNF = P2F + their --short-read
        bad += [f"{n}: {x}" for n in FROZEN for x in frozen_change(cfgs.get(n), cfgs["P2"], n)]
    for n, c in cfgs.items():
        e = c.get("env", {})
        served = n in SERVED or n in FROZEN
        if c.get("exe") != str(E2) or c.get("server") != str(SRV2):
            bad.append(f"{n}: not engine-r26p0217s2 / strata-r26p0217's server ({c.get('exe')}, {c.get('server')})")
        if c.get("sampling") != STANDARD:
            bad.append(f"{n}: sampling {c.get('sampling')}")
        for k, v in (("STRATA_HC_UPMIX", "1"), ("STRATA_PREFILL_V2", "1"), ("STRATA_GR_FORK", "0")):
            if e.get(k) != v:
                bad.append(f"{n}: {k}={e.get(k, 'unset')} (want {v})")
        fk = {k: v for k, v in e.items() if k.startswith(FETCH_PREFIX) or k in VERIFY}
        if fk != (FREEZE_ENV if n in FROZEN else {"STRATA_ADAPT_FETCH": "2"} if served else {}):
            bad.append(f"{n}: fetch / read-back keys {fk} (want {'STRATA_ADAPT_FETCH=0 only: the freeze' if n in FROZEN else 'STRATA_ADAPT_FETCH=2 only' if served else 'none: the CLI form'})")
        ik = {k: e[k] for k in INSTR if k in e}
        if ik != (INSTR if served else {}):
            bad.append(f"{n}: instrumentation keys {ik} (want {'INSTR exactly' if served else 'none: the CLI form'})")
        ctx = CTX["served" if served else "cli"]
        if arg_of(c, "--max-context") != [ctx]:
            bad.append(f"{n}: --max-context {arg_of(c, '--max-context')} (want [{ctx!r}])")
        if arg_of(c, "--kv-resident") != ["32768"] or c.get("user_args") != ["--kv-resident", "32768"]:
            bad.append(f"{n}: --kv-resident {arg_of(c, '--kv-resident')} / user_args {c.get('user_args')} (want 32768)")
        for k, v in OTHER_PINS.items():
            if e.get(k) != v:
                bad.append(f"{n}: {k}={e.get(k, 'unset')} (want {v})")
        mine = part_of(n) == part
        for k, v in ARG_PINS.items():   # (v6's arm: its own --short-read value; every other config P2's pin)
            v = ARG_CHANGE[part][k] if mine and k in ARG_CHANGE.get(part, {}) else v
            v = FROZEN[n] if n in FROZEN and k == "--short-read" else v   # (S1: each F config's own value)
            if arg_of(c, k) != [v]:
                bad.append(f"{n}: {k} {arg_of(c, k)} (want [{v!r}])")
        for p_ in PARTS:   # every v0.2.17 key: the arm's own change on the arm, P2's value everywhere else
            for k in CHANGE[p_]:
                want_v = CHANGE[p_][k] if (mine and p_ == part) else BASE_VAL[p_][k]
                if e.get(k) != want_v:
                    bad.append(f"{n}: {k}={e.get(k, 'unset')} (want {want_v if want_v is not None else 'unset'})")
        if c.get("log") != logname(log_dir, n):
            bad.append(f"{n}: log {c.get('log')}")
    if not no_sha:
        sf = E2.parent / "SHA256"
        if not E2.is_file() or not sf.is_file() or sha(E2, 12) != sf.read_text()[:12]:
            bad.append(f"{E2} missing or not its SHA256 file's")
    return bad


def cmd_check(a):
    out = Path(a.outdir)
    bad = problems(out, getattr(a, "no_sha", False))
    try:
        part = json.loads((out / "manifest.json").read_text()).get("part")
    except (OSError, ValueError):
        part = None
    line = (f"CONFIG CHECK OK: part {part}: P2 = gate 2B's P2 recipe on r26-port0217-s2.json (its recipe from 2A's P2 holds), P2H = "
            f"the identity gate's P2H; {ARM.get(part)} = P2 and {ARM.get(part)}H = P2H with only {WHAT.get(part, '?')}; served at "
            "262144 with STRATA_ADAPT_FETCH=2 and INSTR, the CLI forms at 131072; --kv-resident 32768 everywhere"
            + ("; v6's frozen set P2F / PRF / PNF = P2 + the FX freeze (--expert-cache 2500 --pcie-frac 0 --adapt-swaps 0, "
               "STRATA_ADAPT_FETCH=0) at --short-read 64 / 16 / 0, the only changes" if part == "v6" else "")
            + ("" if getattr(a, "no_sha", False) else "; the engine = its SHA256 file")
            if not bad else "CONFIG CHECK FAILED: " + "; ".join(bad))
    print(line)
    gate(a, "FAIL" if bad else "PASS", line[:400])
    return 1 if bad else 0


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    sp = ap.add_subparsers(dest="cmd", required=True)
    p = sp.add_parser("make")
    p.add_argument("outdir")
    p.add_argument("--part", required=True, choices=PARTS)
    p.add_argument("--log-dir", required=True)
    p.add_argument("--src-s2a")
    p.add_argument("--src-s2")
    q = sp.add_parser("check")
    q.add_argument("outdir")
    for x in (p, q):
        x.add_argument("--no-sha", action="store_true")
        x.add_argument("--gate")
        x.add_argument("--gates")
    a = ap.parse_args()
    return {"make": cmd_make, "check": cmd_check}[a.cmd](a)


if __name__ == "__main__":
    sys.exit(main())
