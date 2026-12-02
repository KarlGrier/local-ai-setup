#!/usr/bin/env python3
"""make_configsp3cu.py - r26 (written 2026-11-23 evening at the desk, NOT RUN on a gap: only `make` / `check` into scratch/ and the
rules' selftest ran): the arm configs of the CATCH-UP STEP 1 GATE on P3 (Karl 11-23: "Catch-up step 1 on P3, one switch at a time
under the 2D rule: the v0.2.17 defaults still pinned off ..., plus any v0.2.19/v0.2.20 sm_120 switch that already exists in P3's
code. Exact ones get a served A/B; others go through NLL + KL first. Results only; adopt nothing."). Written by hand on the form of
the reviewed work/r26/gate-0217s2d/make_configs0217s2d.py (one arm a part, THE ONLY CHANGE checked key by key); the base is P3
(results/r26/port0217/r26-port0217-p3.json, Karl 11-21: the port's served config), not P2. The gate's configs are written AT RUN
TIME into the gate's own folder (results/r26/gate-p3cu-PART/configs/; the dry run and the mock: their scratch), never into
configs/. Every source config is only read; nothing is written outside OUTDIR and --log-dir.

  make OUTDIR --part c1..c9 --log-dir DIR [--src-p3 P] [--no-sha] [--gate G --gates F]   configs + manifest, check
  check OUTDIR [--no-sha] [--gate G --gates F]          every config = its recipe recomputed now

THE NINE PARTS (one arm each, judged on its own against P3; in the order of the desk notes' expected value, see RUN-ORDER.txt):
  c1 PF  = P3 with STRATA_LFUSE "1"                   (engine/src/core/verify.cpp:121; acts at verify.cpp:1502: decode batches of
                                                       2-8 rows; v0.2.19's sm_120 table, nv_defaults.cpp v0.2.19:106)   decode
  c2 PC  = P3 with STRATA_PLE_COMPACT "1" and STRATA_PLE_COPY_STREAM "1"   (engine/src/prefill/prefill.cpp:288 / :294: the PLE
                                                       rows up raw, dequantized on the GPU, "the same floats as the host
                                                       dequant"; the upload on its own stream "with PLE_COMPACT" - one feature,
                                                       priced as the pair: Karl 11-23 14:55, the desk note's item 3)    prompt
  c3 PS  = P3 with STRATA_DEQUANT_SIDE "1"            (engine/src/prefill/gemm.cu:665, gemm.hpp:70-72: the dense dequant on a side
                                                       stream, "the products are the serial form's, bit for bit")      prompt
  c4 PQ  = P3 with STRATA_Q80_ROWS1 "0" -> "1"        (engine/src/kernels/cuda/native_mmvq.cu:1384; v0.2.17 pin)       decode
  c5 PU  = P3 with STRATA_QFUSE "1"                   (engine/src/core/verify.cpp:316; expected negative: v0.2.20 #6583) decode
  c6 PK  = P3 WITHOUT STRATA_NO_KQ512 (v0.2.17's default: the AVX-512 VNNI rows, engine/src/kernels/cpu/native_expert.cpp:661 /
                                                       :781; inert by the pack: no Q4_K / Q5_1 / Q8_0 expert)          prompt
  c7 PT  = P3 WITHOUT STRATA_SPLIT_CPU_SHARE (v0.2.17's default, engine/src/program/generate.cpp:11867; inert: the helper card is
                                                       no layer split)                                                  prompt
  c8 PJ  = P3 with STRATA_PF_FUSED_KQ "1"             (engine/src/prefill/moe_fused_iq.cu:2881 / :2924; inert: no K-quant expert) prompt
  c9 PL  = P3 with STRATA_L2_PF "0" -> "1"            (engine/src/core/verify.cpp:1531; v0.2.17 pin; 2D-v17-1 on P2: -4.1 %)    decode
SOURCES (read only): results/r26/port0217/r26-port0217-p3.json (P3) and results/r26/port0217/r26-port0217-s2.json (P2: P3's
recipe source), and the reviewed makers whose recipes are reused UNCHANGED (imported, never copied):
work/r25/gate-0216s2b/make_configs0216s2b.py (2B's served form: a config's test form + INSTR), work/r26/gate-0217id/
make_configs0217id.py (the identity gate's CLI form: the test form without STRATA_ADAPT_FETCH at --max-context 131072) and
work/r26/gate-0217p3f/make_configs0217p3f.py (p3_problems: P3 = work/r26/p3/make_p3.py's output from P2, its own check and
build). --src-p3 replaces P3's file ONLY for the mock test and the selftest.
RECIPES (each its own engine log in --log-dir, engine-gp3cu-NAME.log: never a served or shared config's log):
  P3    gate 2B's served recipe on P3's file (make_configs0216s2b.recipe("P2", ..., r26-port0217-p3.json)): P3's test form (no
        picture reader, no fallback / guard key) + the decode instrumentation INSTR, --max-context 262144, STRATA_ADAPT_FETCH=2,
        the fork ON, STRATA_POOL_DEP=1 - P3 as served on the test port. Every served start of the base arm (tag letter P).
  P3H   the identity gate's CLI recipe on P3's file (make_configs0217id.recipe("P2H", ..., r26-port0217-p3.json)): P3's test
        form without STRATA_ADAPT_FETCH at --max-context 131072, the fork ON (as stage 1's PH: "exact7: the port repeats
        itself" PASS with the fork on, results/r25/STAGE1-RESULT-1119.md). exact7's reference in every gap and its control.
  X / XH  the part's arm: P3 / P3H with the part's change only (served tag letters F C S Q U K T J L).
CHECKS (`check`; every one must hold, else CONFIG CHECK FAILED and the gate does not open):
  - P3's file = make_p3.py's output from P2 (p3_problems, imported); the sources' sha256 at `make` = now;
  - every config = its recipe recomputed now (key by key, the comment apart); P3 / P3H = the imported recipes (log, comment apart);
  - THE ONLY CHANGE: the arm = P3 and its CLI form = P3H in every key - args, server, exe, sampling, every other env value -
    apart from the log, the comment and exactly the part's env keys (to the arm's value, or removed);
  - the served pair: engine-r26p0217s2/strata, strata-r26p0217's server; --max-context 262144; STRATA_ADAPT_FETCH=2 and no
    other fetch / read-back key; INSTR exactly; the CLI pair: no fetch / read-back key, no INSTR key, --max-context 131072;
  - all: the standard sampling (T 1.0 / 0.95 / 20 / min-p 0.05); STRATA_HC_UPMIX=1; STRATA_PREFILL_V2=1; STRATA_GR_FORK=1;
    STRATA_POOL_DEP=1; --kv-resident 32768 (args and user_args); --short-read 64 and --conversation-spill-mib 0; v0.2.17's other
    pins and every part's key as P3 has them (each part changes only its own); its log in --log-dir under the gate's name;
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
S2 = WS / "results/r26/port0217/r26-port0217-s2.json"        # P2 (P3's recipe source)
P3 = WS / "results/r26/port0217/r26-port0217-p3.json"        # P3 (Karl 11-21: the port's served config)
NEW_READER = WS / "engine-r25p0216vision/strata-vision"      # P3's own picture reader (make_p3.py's READER; p3_problems)
MKID = WS / "work/r26/gate-0217id/make_configs0217id.py"
MK2B = WS / "work/r25/gate-0216s2b/make_configs0216s2b.py"
MKP3F = WS / "work/r26/gate-0217p3f/make_configs0217p3f.py"   # (p3_problems: P3 = make_p3.py's output from P2)
E2 = WS / "engine-r26p0217s2/strata"
SRV2 = WS / "strata-r26p0217/terminal/serve/server.py"
CHANGE = {   # part -> {env key: the arm's value (None: removed)}
    "c1": {"STRATA_LFUSE": "1"},
    "c2": {"STRATA_PLE_COMPACT": "1", "STRATA_PLE_COPY_STREAM": "1"},
    "c3": {"STRATA_DEQUANT_SIDE": "1"},
    "c4": {"STRATA_Q80_ROWS1": "1"},
    "c5": {"STRATA_QFUSE": "1"},
    "c6": {"STRATA_NO_KQ512": None},
    "c7": {"STRATA_SPLIT_CPU_SHARE": None},
    "c8": {"STRATA_PF_FUSED_KQ": "1"},
    "c9": {"STRATA_L2_PF": "1"},
}
BASE_VAL = {   # the same keys in P3 / P3H (P3's values: None = unset; checked)
    "c1": {"STRATA_LFUSE": None},
    "c2": {"STRATA_PLE_COMPACT": None, "STRATA_PLE_COPY_STREAM": None},
    "c3": {"STRATA_DEQUANT_SIDE": None},
    "c4": {"STRATA_Q80_ROWS1": "0"},
    "c5": {"STRATA_QFUSE": None},
    "c6": {"STRATA_NO_KQ512": "1"},
    "c7": {"STRATA_SPLIT_CPU_SHARE": "0"},
    "c8": {"STRATA_PF_FUSED_KQ": None},
    "c9": {"STRATA_L2_PF": "0"},
}
ARM = {"c1": "PF", "c2": "PC", "c3": "PS", "c4": "PQ", "c5": "PU", "c6": "PK", "c7": "PT", "c8": "PJ", "c9": "PL"}
PARTS = tuple(ARM)
NAMES = {p: ("P3", ARM[p], "P3H", ARM[p] + "H") for p in PARTS}
SERVED = ("P3",) + tuple(ARM.values())
INSTR = {"STRATA_DEBUG": "1", "STRATA_DECODE_TIMING": "1", "STRATA_SPEC_DEPTH": "1"}
BASE_PINS = {"STRATA_HC_UPMIX": "1", "STRATA_PREFILL_V2": "1", "STRATA_GR_FORK": "1", "STRATA_POOL_DEP": "1"}   # (P3's)
OTHER_PINS = {"STRATA_MTP_BATCH_F16": "0", "STRATA_WINDOW_WARM": "0", "STRATA_TOOL_MARKUP_RETRY": "0", "STRATA_OOMD_PACER": "0",
              "STRATA_KV_HOST_DMA": "0", "STRATA_SPLIT_CPU_SHARE": "0", "STRATA_NO_KQ512": "1", "STRATA_EXP_MODE": "0",
              "STRATA_PREFILL_CPU_SHARE": "0.4", "STRATA_PREFILL_CPU_SHARE_MAX": "1792", "STRATA_PREFILL_CPU_SHARE_AUTO": "0"}
ARG_PINS = {"--conversation-spill-mib": "0", "--short-read": "64"}
FETCH_PREFIX = "STRATA_ADAPT_FETCH"
VERIFY = ("STRATA_ADAPT_FETCH_VERIFY", "STRATA_ADAPT_CHECKRES")
CTX = {"served": "262144", "cli": "131072"}
STANDARD = {"temperature": 1.0, "top_p": 0.95, "top_k": 20, "min_p": 0.05}
WHAT = {"c1": "STRATA_LFUSE=1 (the shared expert's gate and up in one launch, the KV q8 append fused: decode batches of 2-8 rows)",
        "c2": "STRATA_PLE_COMPACT=1 + STRATA_PLE_COPY_STREAM=1 (the prompt's PLE rows up raw and dequantized on the GPU, on a stream of their own)",
        "c3": "STRATA_DEQUANT_SIDE=1 (the prompt's dense-weight dequant on a side stream, a second scratch)",
        "c4": "STRATA_Q80_ROWS1=1 (the one-row-per-block Q8_0 dense matvec on the 12.0 card)",
        "c5": "STRATA_QFUSE=1 (the HC read also writes the mixer's q8_1 image)",
        "c6": "no STRATA_NO_KQ512 (v0.2.17's default: the AVX-512 VNNI rows for Q4_K gate/up and Q5_1 / Q8_0 down experts)",
        "c7": "no STRATA_SPLIT_CPU_SHARE (v0.2.17's default: a two-card layer split arms the CPU prompt share)",
        "c8": "STRATA_PF_FUSED_KQ=1 (the fused prompt kernels for K-quant experts)",
        "c9": "STRATA_L2_PF=1 (the next layer's dense weights prefetched into L2 while a decode window waits for the CPU experts)"}
CU_KEYS = tuple(sorted({k for p in PARTS for k in CHANGE[p]}))
_M = {}


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def mkid():
    if "id" not in _M:
        _M["id"] = load("make_configs0217id_gcu", MKID)
    return _M["id"]


def mk2b():
    if "b" not in _M:
        _M["b"] = load("make_configs0216s2b_gcu", MK2B)
    return _M["b"]


def mkp3f():
    if "p" not in _M:
        _M["p"] = load("make_configs0217p3f_gcu", MKP3F)
    return _M["p"]


def sha(p, n=None):
    h = hashlib.sha256(Path(p).read_bytes()).hexdigest()
    return h[:n] if n else h


def gate(a, status, detail):
    if getattr(a, "gates", None) and getattr(a, "gate", None):
        with open(a.gates, "a") as f:
            f.write(f"{a.gate} {status} {detail}\n")


def logname(log_dir, n):
    return str(Path(log_dir) / f"engine-gp3cu-{n}.log")


def part_of(n):
    for p, a in ARM.items():
        if n in (a, a + "H"):
            return p
    return None


def comment(n):
    if n == "P3":
        return ("gate 2B's served recipe on r26-port0217-p3.json (P3's test form + INSTR: P3 as served, the fork ON, POOL_DEP 1, "
                "every other v0.2.17 default pinned off)")
    if n == "P3H":
        return ("the identity gate's CLI recipe on r26-port0217-p3.json (P3's CLI form: no STRATA_ADAPT_FETCH, --max-context "
                "131072, the fork ON) - exact7's reference in every gap")
    p = part_of(n)
    return f"{'P3H' if n.endswith('H') else 'P3'} + {WHAT[p]} - the only change"


def recipe(n, log_dir, src_p3=P3):
    """the config NAME: P3 = 2B's served recipe on P3's file, P3H = the identity gate's CLI recipe on it (their own functions), an
    arm = its base with the part's change"""
    p = part_of(n)
    if p:
        c = recipe("P3H" if n.endswith("H") else "P3", log_dir, src_p3)
        env = dict(c["env"])
        for k, v in CHANGE[p].items():
            if v is None:
                env.pop(k, None)
            else:
                env[k] = v
        c["env"] = env
    elif n == "P3":
        c = mk2b().recipe("P2", log_dir, src_p3)
    elif n == "P3H":
        c = mkid().recipe("P2H", log_dir, src_p3)
    else:
        raise ValueError(n)
    c["log"] = logname(log_dir, n)
    c["_comment"] = (f"r26 catch-up step 1 gate (work/r26/gate-p3cu/make_configsp3cu.py): arm {n} = {comment(n)}. Measurement only, "
                     "never served.")
    return c


def cmd_make(a):
    out = Path(a.outdir)
    out.mkdir(parents=True, exist_ok=True)
    p3 = Path(a.src_p3) if getattr(a, "src_p3", None) else P3
    for n in NAMES[a.part]:
        (out / f"{n}.json").write_text(json.dumps(recipe(n, a.log_dir, p3), indent=1) + "\n")
    man = {"part": a.part, "log_dir": str(a.log_dir), "made": list(NAMES[a.part]), "src_p3": str(p3), "src_s2": str(S2),
           "_shas": {"p3": sha(p3) if p3.exists() else None, "s2": sha(S2) if S2.exists() else None,
                     "mkid": sha(MKID), "mk2b": sha(MK2B), "mkp3f": sha(MKP3F)}}
    (out / "manifest.json").write_text(json.dumps(man, indent=1) + "\n")
    print(f"gate configs in {out}: {', '.join(NAMES[a.part])} (part {a.part}; P3 {p3})")
    return cmd_check(a)


def arg_of(c, k):
    x = [str(v) for v in c.get("args", [])]
    return [x[i + 1] if i + 1 < len(x) else None for i, v in enumerate(x) if v == k]


def only_change(arm, base, part):
    """the arm differs from its base only in the log, the comment and the part's env keys (to the arm's values / removed)"""
    bad = []
    top = sorted(k for k in set(arm) | set(base) if k not in ("log", "_comment", "env") and arm.get(k) != base.get(k))
    if top:
        bad.append(f"differs from its base beyond the log / comment / env in {top}")
    ea, eb = arm.get("env", {}), base.get("env", {})
    de = sorted(k for k in set(ea) | set(eb) if ea.get(k) != eb.get(k))
    if de != sorted(CHANGE[part]):
        bad.append(f"its env differs from its base's in {de} (want exactly {sorted(CHANGE[part])})")
    for k, v in CHANGE[part].items():
        if ea.get(k) != v:
            bad.append(f"{k}={ea.get(k, 'unset')} (want {v if v is not None else 'unset'})")
        if eb.get(k) != BASE_VAL[part][k]:
            bad.append(f"the base's {k}={eb.get(k, 'unset')} (want {BASE_VAL[part][k] if BASE_VAL[part][k] is not None else 'unset'})")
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
    p3 = Path(man.get("src_p3") or P3)
    for nm, p in (("p3", p3), ("s2", S2), ("mkid", MKID), ("mk2b", MK2B), ("mkp3f", MKP3F)):
        if not p.exists() or sha(p) != man.get("_shas", {}).get(nm):
            bad.append(f"{p.name} changed since the configs were made")
    if bad:
        return bad
    pb, _pline = mkp3f().p3_problems(S2, p3, NEW_READER)
    bad += [f"P3's file: {x}" for x in pb]
    cfgs = {}
    for n in NAMES[part]:
        p = out / f"{n}.json"
        if not p.exists():
            bad.append(f"{n}: config missing")
            continue
        cfgs[n] = json.loads(p.read_text())
        want = recipe(n, log_dir, p3)
        d = sorted(k for k in set(cfgs[n]) | set(want) if k != "_comment" and cfgs[n].get(k) != want.get(k))
        if d:
            bad.append(f"{n}: differs from its recipe now in {d}")
    if bad:
        return bad
    noskip = lambda c: {k: v for k, v in c.items() if k not in ("log", "_comment")}   # noqa: E731
    if noskip(cfgs["P3"]) != noskip(mk2b().recipe("P2", log_dir, p3)):
        bad.append("P3 is not gate 2B's served recipe on P3's file (the log and the comment apart)")
    if noskip(cfgs["P3H"]) != noskip(mkid().recipe("P2H", log_dir, p3)):
        bad.append("P3H is not the identity gate's CLI recipe on P3's file (the log and the comment apart)")
    arm = ARM[part]
    for a_, b_ in ((arm, "P3"), (arm + "H", "P3H")):
        bad += [f"{a_}: {x}" for x in only_change(cfgs[a_], cfgs[b_], part)]
    for n, c in cfgs.items():
        e = c.get("env", {})
        served = n in SERVED
        mine = part_of(n) == part
        if c.get("exe") != str(E2) or c.get("server") != str(SRV2):
            bad.append(f"{n}: not engine-r26p0217s2 / strata-r26p0217's server ({c.get('exe')}, {c.get('server')})")
        if c.get("sampling") != STANDARD:
            bad.append(f"{n}: sampling {c.get('sampling')}")
        for k, v in BASE_PINS.items():
            if e.get(k) != v:
                bad.append(f"{n}: {k}={e.get(k, 'unset')} (want {v})")
        fk = {k: v for k, v in e.items() if k.startswith(FETCH_PREFIX) or k in VERIFY}
        if fk != ({"STRATA_ADAPT_FETCH": "2"} if served else {}):
            bad.append(f"{n}: fetch / read-back keys {fk} (want {'STRATA_ADAPT_FETCH=2 only' if served else 'none: the CLI form'})")
        ik = {k: e[k] for k in INSTR if k in e}
        if ik != (INSTR if served else {}):
            bad.append(f"{n}: instrumentation keys {ik} (want {'INSTR exactly' if served else 'none: the CLI form'})")
        ctx = CTX["served" if served else "cli"]
        if arg_of(c, "--max-context") != [ctx]:
            bad.append(f"{n}: --max-context {arg_of(c, '--max-context')} (want [{ctx!r}])")
        if arg_of(c, "--kv-resident") != ["32768"] or c.get("user_args") != ["--kv-resident", "32768"]:
            bad.append(f"{n}: --kv-resident {arg_of(c, '--kv-resident')} / user_args {c.get('user_args')} (want 32768)")
        for k, v in OTHER_PINS.items():
            if mine and k in CHANGE[part]:
                continue   # (the part's own key: checked below)
            if e.get(k) != v:
                bad.append(f"{n}: {k}={e.get(k, 'unset')} (want {v})")
        for k, v in ARG_PINS.items():
            if arg_of(c, k) != [v]:
                bad.append(f"{n}: {k} {arg_of(c, k)} (want [{v!r}])")
        for p_ in PARTS:   # every catch-up key: the arm's own change on the arm, P3's value everywhere else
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
    line = (f"CONFIG CHECK OK: part {part}: P3's file = make_p3.py's output from P2; P3 = gate 2B's served recipe on it, P3H = the "
            f"identity gate's CLI recipe on it; {ARM.get(part)} = P3 and {ARM.get(part)}H = P3H with only {WHAT.get(part, '?')}; served "
            "at 262144 with STRATA_ADAPT_FETCH=2 and INSTR, the CLI forms at 131072; the fork ON and POOL_DEP 1 everywhere; "
            "--kv-resident 32768 everywhere" + ("" if getattr(a, "no_sha", False) else "; the engine = its SHA256 file")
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
    p.add_argument("--src-p3")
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
