#!/usr/bin/env python3
"""make_configs0216s2a.py - the configs of THE v0.2.16 PORT'S GATE 2A (correctness on the GPU; results/r25/STAGE2-PLAN-1119.md
"2A"; the driver work/r25/gate-0216s2a/gap-gate0216s2a.sh, the rules gate0216s2a_rules.py). Written 2026-11-19 at the desk
(a helper), NOT RUN on a gap: only `s2` (once, to write the stage-2 config file), `make` / `check` into scratch/ and the rules'
selftest ran. A copy of work/r25/gate-0216s1/make_configs0216s1.py, then changed for 2A (no decode / cold / read-back arms).
The gate's configs are written AT RUN TIME into the gate's own folder (results/r25/gate-0216s2a/configs/; the dry run and the
mock: their scratch), never into configs/. Every source config is only read; nothing is written outside OUTDIR and --log-dir,
except by `s2 --write` (the stage-2 config file below, never served).

  s2 [--write] [--src-s1 PATH]                         print (or write) results/r25/port0216/r25-port0216-s2.json = P2
  make OUTDIR --log-dir DIR [--src-s1 P] [--src-s2 P] [--no-sha] [--gate G --gates F]   the configs + manifest.json, then check
  check OUTDIR [--no-sha] [--gate G --gates F]          every config = its recipe recomputed now
  sampled SQO [--src-s2 P] [--gate G --gates F]         sq.py derive's arm configs = the gate's arms (cfg_sampled)

P2 = THE PORT'S STAGE-2 CONFIG (results/r25/port0216/r25-port0216-s2.json; Claude's plan 11-19): the stage-1 config
results/r25/port0216/r25-port0216-s1.json (25 pins, 3 keys) with
  - exe engine-r25p0216s2/strata (v0.2.16 + 39 commits: stage 1's 34 + PREFILL_V2's 4 + the strict undeclared-call rule);
  - STRATA_PREFILL_V2=1 (our v2 prompt kernels; bit-identical to the current kernels by its test's part 3);
  - STRATA_GR_FORK=0 (results/r25/KLSTOCK-RESULT-1119.md: the fork is not lossless on v0.2.16 - kl3 NLL +0.186);
  - "undeclared_tool_calls": "call" (our strict rule, 981f2ab47) and "tool_markup_retry": false (already false in s1);
  - every v0.2.16 default still pinned off (the s1 pins are carried unchanged);
  - its own engine log (logs/engine-r25p0216-s2.log) and the comments.
  `s2 --write` writes it ONCE at the desk; `make` / `check` require the file to be EXACTLY that recipe of the s1 file now
  (any edit of either afterwards is a CONFIG CHECK FAILED -> a hard refusal before the gap).

THE GATE'S ARMS (each its own engine log in --log-dir, engine-g0216s2a-NAME.log: never a served or shared config's log):
  P2H   P2's CLI FORM: P2's test form (switch_rules.py test_form: no --vision, no vision / fallback / model_not_running key)
        without STRATA_ADAPT_FETCH, at --max-context 131072 (gap 8's long40 references, S16E and stage 1's exact7 reference
        ran at 131072). exact7 p216a / p216b (the repeat, the guards), pf_yardstick long40.
  P2OFF P2H with OUR FIVE SWITCHES unset - STRATA_SPEC_EXACT, STRATA_GR_FORK, STRATA_ROUTER_Q8K, STRATA_COST_GATE,
        STRATA_DRAFT_CUM (the five named in KLSTOCK-RESULT-1119.md and the 2A brief) - and no --chat-cache / --chat-cache-mib
        (stage 1's OFF recipe). STRATA_PREFILL_V2=1 STAYS (OFF_DROPS_V2 = False, below): the brief names five switches, and
        v2 is claimed bit-identical to the current kernels, so "P2OFF = the release" then also checks that claim end to end
        on exact7's long prompts (stage 1's OFF dropped V2 only because the stage-1 port had none). Flip OFF_DROPS_V2 to
        True for stage 1's literal "every switch of ours off" (a reviewer's call; it changes nothing else).
  ST    P2OFF on the STOCK release: exe engine-v0216stock/strata, server strata-v0216stock/terminal/serve/server.py; the
        same args and env (stock's binary has no STRATA_PREFILL_V2 string - checked 11-19: 0 - so the variable is inert there).
  The sampled test's arms are NOT made here: sq.py derive builds them from spec-s2a.json (R1 = R2 = configs/P028x.json's
  test form = the daily as served; X = P2's test form; each + STRATA_DEBUG=1 and its own log); `sampled` checks them.

CHECKS (`check`; every one must hold, else CONFIG CHECK FAILED and the gate does not open):
  - the s2 file = its recipe from the s1 file now (the whole dict); the source configs' sha256 at `make` = now (manifest.json);
  - P2 vs s1: only exe, log, the comments, STRATA_PREFILL_V2=1, STRATA_GR_FORK=0, undeclared_tool_calls "call",
    tool_markup_retry false (implied by the recipe; checked again on the written file);
  - every config = its recipe recomputed now (key by key);
  - P2H's exe engine-r25p0216s2/strata, its server strata-r25p0216/terminal/serve/server.py; ST's the stock pair;
  - P2H = P2's test form minus STRATA_ADAPT_FETCH at 131072, nothing else; P2OFF = P2H minus exactly OURS (and V2 only if
    OFF_DROPS_V2) and the two chat-cache flags; ST = P2OFF with exe / server swapped, nothing else;
  - every gate config: the standard sampling (T 1.0 / 0.95 / 20 / min-p 0.05); STRATA_HC_UPMIX=1; no fetch / read-back key;
    no instrumentation key (STRATA_DEBUG / DECODE_TIMING / SPEC_DEPTH); NEW_PINS and ARG_PINS on each; STRATA_PREFILL_V2=1
    on each (unless OFF_DROPS_V2: then not on P2OFF / ST); STRATA_GR_FORK=0 on P2H, absent on P2OFF / ST; its log in --log-dir;
  - unless --no-sha: P2's exe exists and = its SHA256 file; ST's exe exists and = its SHA256 file.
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
SQ = WS / "work/r23/sampled-qwen/sq.py"
CFG_B = C / "P028x.json"
SRC_S1 = WS / "results/r25/port0216/r25-port0216-s1.json"
S2 = WS / "results/r25/port0216/r25-port0216-s2.json"
E2 = WS / "engine-r25p0216s2/strata"
EST = WS / "engine-v0216stock/strata"
EAF = WS / "engine-r23afetch/strata"
SRV2 = WS / "strata-r25p0216/terminal/serve/server.py"     # (v0.2.16 layout)
SRVST = WS / "strata-v0216stock/terminal/serve/server.py"
SRV28 = WS / "strata-r22p028x/serve/server.py"
S2_LOG = WS / "logs/engine-r25p0216-s2.log"
OURS = ("STRATA_SPEC_EXACT", "STRATA_GR_FORK", "STRATA_ROUTER_Q8K", "STRATA_COST_GATE", "STRATA_DRAFT_CUM")   # our five switches
V2 = "STRATA_PREFILL_V2"
OFF_DROPS_V2 = False           # (see the docstring: P2OFF keeps v2 on; True = stage 1's literal "every switch of ours off")
S2_ENV = {"STRATA_PREFILL_V2": "1", "STRATA_GR_FORK": "0"}    # the stage-2 settings on top of the s1 config
S2_KEYS = {"undeclared_tool_calls": "call", "tool_markup_retry": False}
CHAT = ("--chat-cache", "--chat-cache-mib")    # our serve flags (stock has none)
INSTR = ("STRATA_DEBUG", "STRATA_DECODE_TIMING", "STRATA_SPEC_DEPTH")
NEW_PINS = {"STRATA_KV_HOST_DMA": "0", "STRATA_MTP_BATCH_F16": "0", "STRATA_WINDOW_WARM": "0",
            "STRATA_TOOL_MARKUP_RETRY": "0", "STRATA_OOMD_PACER": "0"}   # (stage 1's, unchanged: v0.2.14-v0.2.16 defaults off)
ARG_PINS = {"--conversation-spill-mib": "0"}   # (stage 1's: the conversation cache's SSD tier off)
FETCH_PREFIX = "STRATA_ADAPT_FETCH"
VERIFY = ("STRATA_ADAPT_FETCH_VERIFY", "STRATA_ADAPT_CHECKRES")
CLI_CTX = "131072"
NAMES = ("P2H", "P2OFF", "ST")
STANDARD = {"temperature": 1.0, "top_p": 0.95, "top_k": 20, "min_p": 0.05}
S2_TOP_ALLOWED = {"exe", "log", "_comment_undeclared", "_comment_s2", "undeclared_tool_calls", "tool_markup_retry", "env"}
HARNESS_ENV = {"STRATA_DEBUG": "1"}            # (sq.py derive adds it to every sampled arm)
_M = {}


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def swr():
    """switch_rules.py (test_form, port_pins): read-only, loaded once"""
    if "swr" not in _M:
        _M["swr"] = load("switch_rules_g2a", SWR)
    return _M["swr"]


def sqm():
    """sq.py of the sampled harness (diff_keys): read-only, loaded once (its own folder on sys.path, as switch_rules does)"""
    if "sq" not in _M:
        if str(SQ.parent) not in sys.path:
            sys.path.insert(0, str(SQ.parent))
        _M["sq"] = load("sq_g2a", SQ)
    return _M["sq"]


def pins15():
    """stage 1's pins: the v0.2.13 port's 19 (switch_rules.py port_pins) + v0.2.14-v0.2.16's five new defaults pinned off"""
    return dict(swr().port_pins(), **NEW_PINS)


def sha(p, n=None):
    h = hashlib.sha256(Path(p).read_bytes()).hexdigest()
    return h[:n] if n else h


def gate(a, status, detail):
    if getattr(a, "gates", None) and getattr(a, "gate", None):
        with open(a.gates, "a") as f:
            f.write(f"{a.gate} {status} {detail}\n")


def drop_args(args, flags):
    out, i = [], 0
    while i < len(args):
        if args[i] in flags:
            i += 2
            continue
        out.append(args[i])
        i += 1
    return out


def set_arg(args, k, v):
    args = list(args)
    if k in args:
        args[args.index(k) + 1] = v
    else:
        args += [k, v]
    return args


def logname(log_dir, n):
    return str(Path(log_dir) / f"engine-g0216s2a-{n}.log")


# ------------------------------------------------------------------------------------------------ P2: the stage-2 config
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
    """the s2 file = its recipe from the s1 file now, and P2 differs from s1 only where the plan says"""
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


def cmd_s2(a):
    src = Path(a.src_s1) if getattr(a, "src_s1", None) else SRC_S1
    c = s2_recipe(src)
    txt = json.dumps(c, indent=2) + "\n"
    if a.write:
        if S2.exists() and S2.read_text() == txt:
            print(f"{S2} is already the recipe (sha {sha(S2, 12)}): unchanged")
            return 0
        S2.write_text(txt)
        print(f"wrote {S2} (sha {sha(S2, 12)}) from {src.name} (sha {sha(src, 12)})")
    else:
        sys.stdout.write(txt)
    return 0


# ------------------------------------------------------------------------------------------------ the gate's arms
COMMENTS = {
    "P2H": "P2's CLI form: r25-port0216-s2.json's test form, no STRATA_ADAPT_FETCH, --max-context 131072 (exact7 p216a / "
           "p216b, the patch guards, pf_yardstick long40)",
    "P2OFF": "P2H with our five switches unset (SPEC_EXACT, GR_FORK, ROUTER_Q8K, COST_GATE, DRAFT_CUM) and no --chat-cache "
             "flags; STRATA_PREFILL_V2=1 kept (OFF_DROPS_V2 False): 'the port with our switches off = the release' (exact7 "
             "against ST)",
    "ST": "STOCK v0.2.16 (engine-v0216stock, none of our commits) with P2OFF's args and env (STRATA_PREFILL_V2 is inert in "
          "stock's binary): exact7's reference for 'off = the release'",
}


def recipe(n, log_dir, src_s2=S2):
    c = swr().test_form(Path(src_s2))
    c["env"].pop("STRATA_ADAPT_FETCH", None)
    c["args"] = set_arg(c["args"], "--max-context", CLI_CTX)
    if n in ("P2OFF", "ST"):
        for k in OURS + ((V2,) if OFF_DROPS_V2 else ()):
            c["env"].pop(k, None)
        c["args"] = drop_args(c["args"], CHAT)
    if n == "ST":
        c["exe"], c["server"] = str(EST), str(SRVST)
    c["log"] = logname(log_dir, n)
    c["_comment"] = (f"r25 v0.2.16 gate 2A (work/r25/gate-0216s2a/make_configs0216s2a.py): arm {n} = {COMMENTS[n]}. "
                     "Measurement only, never served.")
    return c


def cmd_make(a):
    out = Path(a.outdir)
    out.mkdir(parents=True, exist_ok=True)
    s1 = Path(a.src_s1) if getattr(a, "src_s1", None) else SRC_S1
    s2 = Path(a.src_s2) if getattr(a, "src_s2", None) else S2
    for n in NAMES:
        (out / f"{n}.json").write_text(json.dumps(recipe(n, a.log_dir, s2), indent=1) + "\n")
    man = {"log_dir": str(a.log_dir), "made": list(NAMES), "src_s1": str(s1), "src_s2": str(s2), "off_drops_v2": OFF_DROPS_V2,
           "_shas": {"P028x.json": sha(CFG_B), "s1": sha(s1) if s1.exists() else None, "s2": sha(s2) if s2.exists() else None}}
    (out / "manifest.json").write_text(json.dumps(man, indent=1) + "\n")
    print(f"gate configs in {out}: {', '.join(NAMES)} (stage-2 source {s2}, from {s1.name})")
    return cmd_check(a)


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
    if man.get("off_drops_v2") != OFF_DROPS_V2:
        bad.append("OFF_DROPS_V2 changed since the configs were made")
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
    ph, off, st = (cfgs[n] for n in NAMES)
    if ph.get("exe") != str(E2) or ph.get("server") != str(SRV2):
        bad.append(f"P2H is not engine-r25p0216s2 / strata-r25p0216's server ({ph.get('exe')}, {ph.get('server')})")
    w = swr().test_form(s2)
    w["env"].pop("STRATA_ADAPT_FETCH", None)
    w["args"] = set_arg(w["args"], "--max-context", CLI_CTX)
    ok_top = {"_comment", "log"}
    if sorted(k for k in set(ph) | set(w) if k not in ok_top and ph.get(k) != w.get(k)):
        bad.append("P2H is not P2's test form minus STRATA_ADAPT_FETCH at --max-context 131072")
    w = copy.deepcopy(ph)
    for k in OURS + ((V2,) if OFF_DROPS_V2 else ()):
        w["env"].pop(k, None)
    w["args"] = drop_args(w["args"], CHAT)
    if sorted(k for k in set(off) | set(w) if k not in ok_top and off.get(k) != w.get(k)):
        bad.append("P2OFF is not P2H minus our five switches and the chat-cache flags")
    if any(k in off["env"] for k in OURS) or any(f in off["args"] for f in CHAT):
        bad.append("P2OFF still has one of our switches")
    w = dict(copy.deepcopy(off), exe=str(EST), server=str(SRVST))
    if sorted(k for k in set(st) | set(w) if k not in ok_top and st.get(k) != w.get(k)):
        bad.append("ST is not P2OFF on the stock engine")
    for n, c in cfgs.items():
        e = c.get("env", {})
        if c.get("sampling") != STANDARD:
            bad.append(f"{n}: sampling {c.get('sampling')}")
        if e.get("STRATA_HC_UPMIX") != "1":
            bad.append(f"{n}: STRATA_HC_UPMIX is not 1")
        fk = {k: v for k, v in e.items() if k.startswith(FETCH_PREFIX) or k in VERIFY}
        if fk:
            bad.append(f"{n}: fetch / read-back keys {fk} (the CLI forms carry none)")
        ik = {k: e[k] for k in INSTR if k in e}
        if ik:
            bad.append(f"{n}: instrumentation keys {ik}")
        if any(e.get(k) != v for k, v in NEW_PINS.items()):
            bad.append(f"{n}: {', '.join(f'{k}={e.get(k)}' for k in NEW_PINS)} (want each 0)")
        av = [str(x) for x in c.get("args", [])]
        for k, v in ARG_PINS.items():
            got = [av[i + 1] if i + 1 < len(av) else None for i, x in enumerate(av) if x == k]
            if got != [v]:
                bad.append(f"{n}: {k} {got} (want [{v!r}])")
        want_v2 = "1" if (n == "P2H" or not OFF_DROPS_V2) else None
        if e.get(V2) != want_v2:
            bad.append(f"{n}: {V2}={e.get(V2)} (want {want_v2})")
        want_fork = "0" if n == "P2H" else None
        if e.get("STRATA_GR_FORK") != want_fork:
            bad.append(f"{n}: STRATA_GR_FORK={e.get('STRATA_GR_FORK')} (want {want_fork or 'unset'})")
        if c.get("log") != logname(log_dir, n):
            bad.append(f"{n}: log {c.get('log')}")
    if ph.get("args", [])[ph["args"].index("--max-context") + 1:][:1] != [CLI_CTX]:
        bad.append("P2H is not at --max-context 131072")
    if not no_sha:
        for e in (E2, EST):
            sf = e.parent / "SHA256"
            if not e.is_file() or not sf.is_file() or sha(e, 12) != sf.read_text()[:12]:
                bad.append(f"{e} missing or not its SHA256 file's")
    return bad


def cmd_check(a):
    out = Path(a.outdir)
    bad = problems(out, getattr(a, "no_sha", False))
    line = ("CONFIG CHECK OK: P2 (r25-port0216-s2.json) = the s1 config + STRATA_PREFILL_V2=1 + STRATA_GR_FORK=0 + "
            "undeclared_tool_calls call on engine-r25p0216s2; P2H = P2's test form minus fetch at 131072; P2OFF = P2H minus our "
            f"five switches and the chat-cache flags (STRATA_PREFILL_V2 {'dropped' if OFF_DROPS_V2 else 'kept'}); ST = P2OFF on "
            "stock v0.2.16" + ("" if getattr(a, "no_sha", False) else "; both engines = their SHA256 files")
            if not bad else "CONFIG CHECK FAILED: " + "; ".join(bad))
    print(line)
    gate(a, "FAIL" if bad else "PASS", line[:400])
    return 1 if bad else 0


def sampled_problems(sqo, src_s2=S2):
    """sq.py derive's cfg/R1, R2, X = the gate's sampled arms: R1 = R2 = configs/P028x.json's test form (the daily as served,
    engine-r23afetch, its own server tree), X = P2's test form (engine-r25p0216s2, strata-r25p0216's server); each +
    STRATA_DEBUG=1 (sq.py's HARNESS_ENV), compared key by key (sq.py diff_keys: the comments and the log apart)"""
    sq = sqm()
    bad = []
    want = {"R1": swr().test_form(CFG_B), "R2": swr().test_form(CFG_B), "X": swr().test_form(Path(src_s2))}
    for r, w in want.items():
        try:
            sc = json.loads((Path(sqo) / "cfg" / f"{r}.json").read_text())
        except (OSError, ValueError) as e:
            bad.append(f"sampled arm {r}: {type(e).__name__}")
            continue
        w = copy.deepcopy(w)
        w["env"] = dict(w["env"], **HARNESS_ENV)
        d = sq.diff_keys(sc, w)
        if d:
            bad.append(f"sampled {r} is not its test form + STRATA_DEBUG=1 (differs in {d})")
    try:
        x = json.loads((Path(sqo) / "cfg" / "X.json").read_text())
        if x.get("exe") != str(E2) or x.get("server") != str(SRV2):
            bad.append(f"sampled X is not engine-r25p0216s2 / strata-r25p0216's server ({x.get('exe')})")
        if x.get("env", {}).get("STRATA_GR_FORK") != "0" or x.get("env", {}).get(V2) != "1":
            bad.append("sampled X does not carry STRATA_GR_FORK=0 and STRATA_PREFILL_V2=1")
        r1 = json.loads((Path(sqo) / "cfg" / "R1.json").read_text())
        if r1.get("exe") != str(EAF) or r1.get("server") != str(SRV28):
            bad.append(f"sampled R1 is not the daily's engine-r23afetch / strata-r22p028x server ({r1.get('exe')})")
    except (OSError, ValueError):
        pass
    return bad


def cmd_sampled(a):
    s2 = Path(a.src_s2) if getattr(a, "src_s2", None) else S2
    bad = sampled_problems(a.sqo, s2)
    line = ("SAMPLED ARMS OK: R1 = R2 = configs/P028x.json's test form (the daily as served) + STRATA_DEBUG=1, X = P2's test "
            "form + STRATA_DEBUG=1 (engine-r25p0216s2, the fork off, v2 on)" if not bad else
            "SAMPLED ARMS FAILED: " + "; ".join(bad))
    print(line)
    gate(a, "FAIL" if bad else "PASS", line[:400])
    return 1 if bad else 0


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    sp = ap.add_subparsers(dest="cmd", required=True)
    s = sp.add_parser("s2")
    s.add_argument("--write", action="store_true")
    s.add_argument("--src-s1")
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
    r = sp.add_parser("sampled")
    r.add_argument("sqo")
    r.add_argument("--src-s2")
    r.add_argument("--gate")
    r.add_argument("--gates")
    a = ap.parse_args()
    return {"s2": cmd_s2, "make": cmd_make, "check": cmd_check, "sampled": cmd_sampled}[a.cmd](a)


if __name__ == "__main__":
    sys.exit(main())
