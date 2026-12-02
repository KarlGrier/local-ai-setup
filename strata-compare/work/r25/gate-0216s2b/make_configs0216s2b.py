#!/usr/bin/env python3
"""make_configs0216s2b.py - the arm configs of THE v0.2.16 PORT'S GATE 2B (speed; results/r25/STAGE2-PLAN-1119.md "2B"; the
driver work/r25/gate-0216s2b/gap-gate0216s2b.sh, the rules gate0216s2b_rules.py). Written 2026-11-19 at the desk, NOT RUN on a
gap (only `make` / `check` into scratch/ and the rules' selftest ran). Copied, then changed: stage 1's
work/r25/gate-0216s1/make_configs0216s1.py (its B and P recipes and their checks; the CLI / read-back arms dropped - 2B has no
exact7, long40 or read-back start) and gate 2A's work/r25/gate-0216s2a/make_configs0216s2a.py (P2's recipe from the s1 config
and its check, verbatim). The gate's configs are written AT RUN TIME into the gate's own folder (results/r25/gate-0216s2b/
configs/; the dry run and the mock: their scratch), never into configs/. Every source config is only read; nothing is written
outside OUTDIR and --log-dir.

  make OUTDIR --log-dir DIR [--src-s1 P] [--src-s2 P] [--no-sha] [--gate G --gates F]   the configs + manifest.json, then check
  check OUTDIR [--no-sha] [--gate G --gates F]          every config = its recipe recomputed now

SOURCES (read only): configs/P028x.json (the daily: engine-r23afetch 153ce47d3ef0, server strata-r22p028x),
results/r25/port0216/r25-port0216-s1.json (stage 1's config) and results/r25/port0216/r25-port0216-s2.json (P2, written by
gate 2A's maker `s2 --write`; never served). --src-s1 / --src-s2 replace them ONLY for the mock test and the selftest.

P2 (unchanged from gate 2A): the s1 config with exe engine-r25p0216s2/strata, STRATA_PREFILL_V2=1, STRATA_GR_FORK=0,
"undeclared_tool_calls": "call", "tool_markup_retry": false, its own log and comments. `check` requires the s2 file to be
EXACTLY that recipe of the s1 file now (gate 2A's s2_problems, copied verbatim).

RECIPES (each its own engine log in --log-dir, engine-g0216s2b-NAME.log: never a served or shared config's log):
  B    configs/P028x.json's TEST FORM (switch_rules.py test_form: no --vision, no vision / fallback / model_not_running key) +
       the decode instrumentation INSTR (STRATA_DEBUG=1, STRATA_DECODE_TIMING=1, STRATA_SPEC_DEPTH=1) - the daily as served;
       stage 1's B, unchanged. Every 2B start of arm B (cold / warm, short, decode).
  P2   r25-port0216-s2.json's test form + INSTR - the port in the daily's served form (STRATA_ADAPT_FETCH=2, the share free,
       --max-context 262144); stage 1's P recipe on the stage-2 config. Every 2B start of arm P2.

CHECKS (`check`; every one must hold, else CONFIG CHECK FAILED and the gate does not open):
  - the s2 file = its recipe from the s1 file now (gate 2A's check); the source configs' sha256 at `make` = now (manifest.json);
  - every config = its recipe recomputed now (key by key);
  - B's exe is the daily's engine-r23afetch/strata and its server strata-r22p028x's; P2's exe engine-r25p0216s2/strata and its
    server strata-r25p0216/terminal/serve/server.py;
  - P2 = B apart from the paths, the logs, the comments and the port's keys (drafting, user_args, tool_markup_retry,
    undeclared_tool_calls): the same args + the argument pins (--conversation-spill-mib 0); every env value of B carried
    except STRATA_GR_FORK (B 1, P2 0: the fork off by the plan); P2's env beyond B's only PINS2 pins at their pin values;
  - both: the standard sampling (T 1.0 / 0.95 / 20 / min-p 0.05); STRATA_HC_UPMIX=1; STRATA_PREFILL_V2=1; STRATA_ADAPT_FETCH=2
    and no other fetch / read-back key; INSTR exactly; --max-context 262144 (the 200K prompts fit); P2: NEW_PINS and
    ARG_PINS, STRATA_GR_FORK=0; B: STRATA_GR_FORK as the daily's (1); its log in --log-dir under the gate's name;
  - unless --no-sha: P2's exe exists and = its SHA256 file; B's exe = 153ce47d3ef0 (the daily's binary).
"""
import argparse
import copy
import hashlib
import importlib.util
import json
import sys
from pathlib import Path

sys.dont_write_bytecode = True

WS = Path("/home/USER/ai-speed-testing/strata-compare")
C = WS / "configs"
SWR = WS / "work/r23/switch-gap/switch_rules.py"
CFG_B = C / "P028x.json"
SRC_S1 = WS / "results/r25/port0216/r25-port0216-s1.json"
S2 = WS / "results/r25/port0216/r25-port0216-s2.json"
E2 = WS / "engine-r25p0216s2/strata"
EAF = WS / "engine-r23afetch/strata"
B_SHA = "153ce47d3ef0"
SRV2 = WS / "strata-r25p0216/terminal/serve/server.py"     # (v0.2.16 layout)
SRV28 = WS / "strata-r22p028x/serve/server.py"
S2_LOG = WS / "logs/engine-r25p0216-s2.log"
V2 = "STRATA_PREFILL_V2"
FORK = "STRATA_GR_FORK"
S2_ENV = {"STRATA_PREFILL_V2": "1", "STRATA_GR_FORK": "0"}    # (gate 2A's: the stage-2 settings on top of the s1 config)
S2_KEYS = {"undeclared_tool_calls": "call", "tool_markup_retry": False}
INSTR = {"STRATA_DEBUG": "1", "STRATA_DECODE_TIMING": "1", "STRATA_SPEC_DEPTH": "1"}
NEW_PINS = {"STRATA_KV_HOST_DMA": "0", "STRATA_MTP_BATCH_F16": "0", "STRATA_WINDOW_WARM": "0",
            "STRATA_TOOL_MARKUP_RETRY": "0", "STRATA_OOMD_PACER": "0"}   # (stage 1's / 2A's, unchanged)
ARG_PINS = {"--conversation-spill-mib": "0"}
FETCH_PREFIX = "STRATA_ADAPT_FETCH"
VERIFY = ("STRATA_ADAPT_FETCH_VERIFY", "STRATA_ADAPT_CHECKRES")
SERVED_CTX = "262144"
NAMES = ("B", "P2")
STANDARD = {"temperature": 1.0, "top_p": 0.95, "top_k": 20, "min_p": 0.05}
S2_TOP_ALLOWED = {"exe", "log", "_comment_undeclared", "_comment_s2", "undeclared_tool_calls", "tool_markup_retry", "env"}
TOP_P_VS_B = {"exe", "server", "log", "_comment", "_comment_r25", "_comment_s2", "_comment_undeclared", "drafting", "user_args",
              "tool_markup_retry", "undeclared_tool_calls"}
_M = {}


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def swr():
    """switch_rules.py (test_form, port_pins): read-only, loaded once"""
    if "swr" not in _M:
        _M["swr"] = load("switch_rules_g2b", SWR)
    return _M["swr"]


def pins2():
    """PINS2 (gate 2A's): the v0.2.13 port's 19 (switch_rules.py port_pins) + stage 1's five new defaults pinned off + the
    stage-2 settings STRATA_PREFILL_V2=1, STRATA_GR_FORK=0"""
    return dict(swr().port_pins(), **NEW_PINS, **S2_ENV)


def sha(p, n=None):
    h = hashlib.sha256(Path(p).read_bytes()).hexdigest()
    return h[:n] if n else h


def gate(a, status, detail):
    if getattr(a, "gates", None) and getattr(a, "gate", None):
        with open(a.gates, "a") as f:
            f.write(f"{a.gate} {status} {detail}\n")


def logname(log_dir, n):
    return str(Path(log_dir) / f"engine-g0216s2b-{n}.log")


# ------------------------------------------------------------------------------------------------ P2 (gate 2A's, verbatim)
S2_COMMENT = ("r25 STAGE 2 (Claude's plan 11-19, results/r25/STAGE2-PLAN-1119.md): the stage-1 config "
              "(r25-port0216-s1.json: P028x's args and env on the port, the 25 pins of v0.2.9-v0.2.16's new defaults, the "
              "drafting / user_args / tool_markup_retry keys) on engine-r25p0216s2 (v0.2.16 + 39 commits: + PREFILL_V2 and the "
              "strict undeclared-call rule), with STRATA_PREFILL_V2=1 (our v2 prompt kernels, bit-identical to the current "
              "kernels by prefill_fused_v2_test's part 3), STRATA_GR_FORK=0 (the fork is not lossless on v0.2.16: "
              "results/r25/KLSTOCK-RESULT-1119.md) and \"undeclared_tool_calls\": \"call\" (981f2ab47). Written by "
              "work/r25/gate-0216s2a/make_configs0216s2a.py s2 --write; the gates check it against that recipe. NOT SERVED: "
              "the daily stays P028x; a switch needs Karl's OK.")
S2_UNDECL = ("r25 stage 2: \"call\" = our strict rule (bdf2795c9 ported as 981f2ab47, Karl 11-14): a call in the template's "
             "exact form for a tool the request did not declare goes out as a call, its name as the model wrote it; "
             "\"tool_markup_retry\": false keeps v0.2.16's markup retry off beside it (decided in 2D).")


def s2_recipe(src_s1=SRC_S1):
    c = json.loads(Path(src_s1).read_text())
    c["exe"] = str(E2)
    c["log"] = str(S2_LOG)
    c["env"] = dict(c.get("env", {}), **S2_ENV)
    c.update(copy.deepcopy(S2_KEYS))
    c["_comment_undeclared"] = S2_UNDECL
    c["_comment_s2"] = S2_COMMENT
    return c


def s2_problems(s2_path, src_s1=SRC_S1):
    """the s2 file = its recipe from the s1 file now, and P2 differs from s1 only where the plan says (gate 2A's)"""
    bad = []
    try:
        got = json.loads(Path(s2_path).read_text())
    except (OSError, ValueError) as e:
        return [f"{Path(s2_path).name} cannot be read ({type(e).__name__}): run make_configs0216s2a.py s2 --write"]
    want = s2_recipe(src_s1)
    d = sorted(k for k in set(got) | set(want) if got.get(k) != want.get(k))
    if d:
        bad.append(f"{Path(s2_path).name} is not its recipe from {Path(src_s1).name} now (differs in {d})")
    s1 = json.loads(Path(src_s1).read_text())
    dtop = sorted(k for k in set(got) | set(s1) if k not in S2_TOP_ALLOWED and got.get(k) != s1.get(k))
    if dtop:
        bad.append(f"P2 differs from the s1 config beyond exe / log / comments / the stage-2 keys in {dtop}")
    de = sorted(k for k in set(got.get("env", {})) | set(s1.get("env", {}))
                if k not in S2_ENV and got.get("env", {}).get(k) != s1.get("env", {}).get(k))
    if de:
        bad.append(f"P2's env differs from s1's beyond {sorted(S2_ENV)} in {de}")
    for k, v in S2_ENV.items():
        if got.get("env", {}).get(k) != v:
            bad.append(f"P2 {k}={got.get('env', {}).get(k)} (want {v})")
    for k, v in S2_KEYS.items():
        if got.get(k) != v:
            bad.append(f"P2 {k}={got.get(k)!r} (want {v!r})")
    if got.get("exe") != str(E2):
        bad.append(f"P2's exe {got.get('exe')} is not {E2}")
    return bad


# ------------------------------------------------------------------------------------------------ the gate's arms
COMMENTS = {
    "B": "the daily as served (configs/P028x.json's test form on engine-r23afetch) + the decode instrumentation",
    "P2": "the port's stage-2 config as served (r25-port0216-s2.json's test form on engine-r25p0216s2: v2 on, the fork off) + "
          "the decode instrumentation",
}


def recipe(n, log_dir, src_s2=S2):
    c = swr().test_form(CFG_B if n == "B" else Path(src_s2))
    c["env"] = dict(c["env"], **INSTR)
    c["log"] = logname(log_dir, n)
    c["_comment"] = (f"r25 v0.2.16 gate 2B (work/r25/gate-0216s2b/make_configs0216s2b.py): arm {n} = {COMMENTS[n]}. "
                     "Measurement only, never served.")
    return c


def cmd_make(a):
    out = Path(a.outdir)
    out.mkdir(parents=True, exist_ok=True)
    s1 = Path(a.src_s1) if getattr(a, "src_s1", None) else SRC_S1
    s2 = Path(a.src_s2) if getattr(a, "src_s2", None) else S2
    for n in NAMES:
        (out / f"{n}.json").write_text(json.dumps(recipe(n, a.log_dir, s2), indent=1) + "\n")
    man = {"log_dir": str(a.log_dir), "made": list(NAMES), "src_s1": str(s1), "src_s2": str(s2),
           "_shas": {"P028x.json": sha(CFG_B), "s1": sha(s1) if s1.exists() else None, "s2": sha(s2) if s2.exists() else None}}
    (out / "manifest.json").write_text(json.dumps(man, indent=1) + "\n")
    print(f"gate configs in {out}: {', '.join(NAMES)} (stage-2 source {s2}, from {s1.name})")
    return cmd_check(a)


def arg_of(c, k):
    a = [str(x) for x in c.get("args", [])]
    return [a[i + 1] if i + 1 < len(a) else None for i, x in enumerate(a) if x == k]


def problems(out, no_sha=False):
    bad = []
    try:
        man = json.loads((out / "manifest.json").read_text())
    except (OSError, ValueError):
        return ["manifest.json missing"]
    log_dir = man.get("log_dir")
    s1, s2 = Path(man.get("src_s1") or SRC_S1), Path(man.get("src_s2") or S2)
    if sha(CFG_B) != man.get("_shas", {}).get("P028x.json"):
        bad.append("configs/P028x.json changed since the configs were made")
    for nm, p in (("s1", s1), ("s2", s2)):
        if not p.exists() or sha(p) != man.get("_shas", {}).get(nm):
            bad.append(f"{p.name} changed since the configs were made")
    if bad:
        return bad
    bad += s2_problems(s2, s1)
    cfgs = {}
    for n in NAMES:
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
    b, p = cfgs["B"], cfgs["P2"]
    pins = pins2()
    if b.get("exe") != str(EAF) or b.get("server") != str(SRV28):
        bad.append(f"B is not the daily's engine / server ({b.get('exe')}, {b.get('server')})")
    if p.get("exe") != str(E2) or p.get("server") != str(SRV2):
        bad.append(f"P2 is not engine-r25p0216s2 / strata-r25p0216's server ({p.get('exe')}, {p.get('server')})")
    # P2 = B apart from the allowed keys (stage 1's P vs B check, the fork the one env value not carried)
    dtop = sorted(k for k in set(p) | set(b) if k not in TOP_P_VS_B | {"env", "args"} and not k.startswith("_comment")
                  and p.get(k) != b.get(k))
    if dtop:
        bad.append(f"P2 and B differ beyond the paths, logs, comments and the port's keys in {dtop}")
    _argpin = [x for k, v in ARG_PINS.items() for x in (k, v)]
    if p.get("args") != list(b.get("args") or []) + _argpin:
        bad.append(f"P2's args are not B's + {' '.join(_argpin)}")
    lost = sorted(k for k in b["env"] if k != FORK and p["env"].get(k) != b["env"][k])
    if lost:
        bad.append(f"P2 does not carry B's env value for {lost}")
    extra = {k: v for k, v in p["env"].items() if k not in b["env"]}
    nonpin = sorted(k for k in extra if k not in pins or extra[k] != pins[k])
    if nonpin:
        bad.append(f"P2's env beyond B's holds keys that are not PINS2 at their pin values: {nonpin}")
    for n, c in cfgs.items():
        e = c.get("env", {})
        if c.get("sampling") != STANDARD:
            bad.append(f"{n}: sampling {c.get('sampling')}")
        if e.get("STRATA_HC_UPMIX") != "1":
            bad.append(f"{n}: STRATA_HC_UPMIX is not 1")
        if e.get(V2) != "1":
            bad.append(f"{n}: {V2}={e.get(V2)} (want 1)")
        fk = {k: v for k, v in e.items() if k.startswith(FETCH_PREFIX) or k in VERIFY}
        if fk != {"STRATA_ADAPT_FETCH": "2"}:
            bad.append(f"{n}: fetch keys {fk} (want STRATA_ADAPT_FETCH=2 only)")
        ik = {k: e[k] for k in INSTR if k in e}
        if ik != INSTR:
            bad.append(f"{n}: instrumentation keys {ik}")
        if arg_of(c, "--max-context") != [SERVED_CTX]:
            bad.append(f"{n}: --max-context {arg_of(c, '--max-context')} (want [{SERVED_CTX!r}]: the served form, the 200K prompts fit)")
        if c.get("log") != logname(log_dir, n):
            bad.append(f"{n}: log {c.get('log')}")
    e = p.get("env", {})
    if any(e.get(k) != v for k, v in NEW_PINS.items()):
        bad.append(f"P2: {', '.join(f'{k}={e.get(k)}' for k in NEW_PINS)} (want each 0)")
    for k, v in ARG_PINS.items():
        if arg_of(p, k) != [v]:
            bad.append(f"P2: {k} {arg_of(p, k)} (want [{v!r}])")
    if e.get(FORK) != "0":
        bad.append(f"P2: {FORK}={e.get(FORK)} (want 0: the fork off)")
    if b["env"].get(FORK) != json.loads(CFG_B.read_text()).get("env", {}).get(FORK):
        bad.append(f"B: {FORK} is not the daily's")
    if not no_sha:
        sf = E2.parent / "SHA256"
        if not E2.is_file() or not sf.is_file() or sha(E2, 12) != sf.read_text()[:12]:
            bad.append(f"{E2} missing or not its SHA256 file's")
        if not EAF.is_file() or sha(EAF, 12) != B_SHA:
            bad.append(f"{EAF} missing or not the daily's binary {B_SHA}")
    return bad


def cmd_check(a):
    out = Path(a.outdir)
    bad = problems(out, getattr(a, "no_sha", False))
    line = ("CONFIG CHECK OK: P2 (r25-port0216-s2.json) = the s1 config + STRATA_PREFILL_V2=1 + STRATA_GR_FORK=0 + undeclared_tool_calls "
            "call on engine-r25p0216s2 (its recipe); B = P028x's test form + INSTR (the daily); P2 = its test form + INSTR = B apart "
            "from the paths, the port's keys, the fork off and pins only; both at --max-context 262144 with STRATA_ADAPT_FETCH=2 "
            "and v2 on" + ("" if getattr(a, "no_sha", False) else "; P2's engine = its SHA256 file, B's = 153ce47d3ef0")
            if not bad else "CONFIG CHECK FAILED: " + "; ".join(bad))
    print(line)
    gate(a, "FAIL" if bad else "PASS", line[:400])
    return 1 if bad else 0


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    sp = ap.add_subparsers(dest="cmd", required=True)
    p = sp.add_parser("make")
    p.add_argument("outdir")
    p.add_argument("--log-dir", required=True)
    p.add_argument("--src-s1")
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
