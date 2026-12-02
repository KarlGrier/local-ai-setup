#!/usr/bin/env python3
"""make_configs0217id.py - the configs of THE v0.2.17 REBASE'S IDENTITY GATE (Karl 11-20: "re-run the cheap identity checks
(exact7 vs stock v0.2.17, self-repeat) so the stage-2 results carry over"; results/r26/REBASE-0217.md; the driver
work/r26/gate-0217id/gap-gate0217id.sh, the rules gate0217id_rules.py). Written 2026-11-20 at the desk, NOT RUN on a gap: only
`s2 --write` (once, to write the r26 stage-2 config), `make` / `check` into scratch/ and the rules' selftest ran. A copy of
work/r25/gate-0216s2a/make_configs0216s2a.py (gate 2A's, reviewed), changed for the rebase: P2 is now the RECIPE OF 2A's P2 FILE
(results/r25/port0216/r25-port0216-s2.json) on the rebased engine with v0.2.17's new defaults pinned off, and an SV arm (P2 as
served) replaces the sampled arms. The gate's configs are written AT RUN TIME into the gate's own folder
(results/r26/gate-0217id/configs/; the dry run and the mock: their scratch), never into configs/. Every source config is only
read; nothing is written outside OUTDIR and --log-dir, except by `s2 --write` (the r26 stage-2 config file below, never served).

  s2 [--write] [--src-s2 PATH]                         print (or write) results/r26/port0217/r26-port0217-s2.json = P2
  make OUTDIR --log-dir DIR [--src-s2 P] [--src-p2 P] [--no-sha] [--gate G --gates F]   the configs + manifest.json, then check
  check OUTDIR [--no-sha] [--gate G --gates F]          every config = its recipe recomputed now

P2 = THE REBASED PORT'S STAGE-2 CONFIG (results/r26/port0217/r26-port0217-s2.json): 2A's P2 (r25-port0216-s2.json: the stage-1
config + STRATA_PREFILL_V2=1 + STRATA_GR_FORK=0 + "undeclared_tool_calls": "call", every v0.2.9-v0.2.16 default pinned off) with
  - exe engine-r26p0217s2/strata (v0.2.17 + the same 39 commits, branch r26-port0217), server strata-r26p0217's
    terminal/serve/server.py, its own engine log (logs/engine-r26p0217-s2.log);
  - V0217_ENV: v0.2.17's new engine defaults pinned off - STRATA_L2_PF=0, STRATA_Q80_ROWS1=0, STRATA_EXP_MODE=0 (the three of
    the sm_120 table, nv_defaults.cpp), STRATA_POOL_DEP=0 (pool.cpp, on unless 0), STRATA_PREFILL_CPU_SHARE_AUTO=0 (the
    link-aware share rule, prefill.cpp), STRATA_SPLIT_CPU_SHARE=0 (a two-card layer split's default share, share_rules.hpp),
    STRATA_NO_KQ512=1 (the AVX-512 VNNI K-quant rows, native_expert.cpp);
  - V0217_ARGS: --short-read 64 (the value v0.2.16 resolved on this class; v0.2.17's sm_120 class default is 16:
    staged_fo_rule.hpp kSm120ShortRead, generate.cpp's short_read_default call);
  - STRATA_ADAPT_FETCH (2) and STRATA_HC_UPMIX (1) as 2A's P2 has them (Karl 11-20: our ADAPT_FETCH stays; HC_UPMIX is ours since
    11-09 and v0.2.17's sm_120 default only names the same value);
  - a comment `_comment_r26`. Nothing else changes (s2_problems: the whole dict against the recipe AND key by key against
    2A's file). `s2 --write` writes it ONCE at the desk; `make` / `check` require the file to be EXACTLY that recipe of 2A's file
    now (any edit of either afterwards is a CONFIG CHECK FAILED -> a hard refusal before the gap).

THE GATE'S ARMS (each its own engine log in --log-dir, engine-g0217id-NAME.log: never a served or shared config's log):
  P2H   P2's CLI FORM: P2's test form (switch_rules.py test_form: no --vision, no vision / fallback / model_not_running key)
        without STRATA_ADAPT_FETCH, at --max-context 131072 (as 2A's P2H). exact7 p217a / p217b (the repeat, the guards, the
        comparison with 2A's reference), pf_yardstick long40.
  P2OFF P2H with OUR FIVE SWITCHES unset (STRATA_SPEC_EXACT, STRATA_GR_FORK, STRATA_ROUTER_Q8K, STRATA_COST_GATE,
        STRATA_DRAFT_CUM) and no --chat-cache / --chat-cache-mib; STRATA_PREFILL_V2=1 STAYS (as 2A: OFF_DROPS_V2 False).
  ST    P2OFF on the STOCK release: exe engine-v0217stock/strata, server strata-v0217stock/terminal/serve/server.py; the same
        args and env (the r26 pins are upstream switches stock reads alike; STRATA_PREFILL_V2 is inert in stock's binary).
  SV    P2'S SERVED FORM (its test form, STRATA_ADAPT_FETCH=2 kept, --max-context 262144): one served start with one request,
        for the start lines and the engine's environment as it serves (2A read them on its sampled arm X).

CHECKS (`check`; every one must hold, else CONFIG CHECK FAILED and the gate does not open):
  - the s2 file = its recipe from 2A's file now (the whole dict); the source configs' sha256 at `make` = now (manifest.json);
  - P2 vs 2A's P2: only exe, server, log, `_comment_r26`, the V0217_ENV keys and the V0217_ARGS (implied by the recipe; checked
    again on the written file);
  - every config = its recipe recomputed now (key by key);
  - P2H's / SV's exe engine-r26p0217s2/strata, their server strata-r26p0217/terminal/serve/server.py; ST's the stock pair;
  - P2H = P2's test form minus STRATA_ADAPT_FETCH at 131072; P2OFF = P2H minus exactly OURS and the two chat-cache flags; ST =
    P2OFF with exe / server swapped; SV = P2's test form; nothing else;
  - every gate config: the standard sampling (T 1.0 / 0.95 / 20 / min-p 0.05); STRATA_HC_UPMIX=1; no instrumentation key
    (STRATA_DEBUG / DECODE_TIMING / SPEC_DEPTH); NEW_PINS, V0217_ENV and ARG_PINS (+ V0217_ARGS) on each; STRATA_PREFILL_V2=1
    on each; STRATA_GR_FORK=0 on P2H / SV, absent on P2OFF / ST; fetch / read-back keys only on SV (STRATA_ADAPT_FETCH=2,
    nothing else); its log in --log-dir;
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
SRC_S2 = WS / "results/r25/port0216/r25-port0216-s2.json"     # 2A's P2 (read only)
S2 = WS / "results/r26/port0217/r26-port0217-s2.json"         # the rebased port's P2 (written once by `s2 --write`)
E2 = WS / "engine-r26p0217s2/strata"
EST = WS / "engine-v0217stock/strata"
SRV2 = WS / "strata-r26p0217/terminal/serve/server.py"
SRVST = WS / "strata-v0217stock/terminal/serve/server.py"
S2_LOG = WS / "logs/engine-r26p0217-s2.log"
OURS = ("STRATA_SPEC_EXACT", "STRATA_GR_FORK", "STRATA_ROUTER_Q8K", "STRATA_COST_GATE", "STRATA_DRAFT_CUM")   # our five switches
V2 = "STRATA_PREFILL_V2"
OFF_DROPS_V2 = False           # (2A's choice: P2OFF keeps v2 on, so "off = the release" also checks v2's bit identity end to end)
S2_ENV = {"STRATA_PREFILL_V2": "1", "STRATA_GR_FORK": "0"}    # (2A's stage-2 settings: carried in 2A's file, checked again)
S2_KEYS = {"undeclared_tool_calls": "call", "tool_markup_retry": False}
# v0.2.17's new engine defaults, pinned off (results/r26/REBASE-0217.md "the pins": each with its source line)
V0217_ENV = {"STRATA_L2_PF": "0", "STRATA_Q80_ROWS1": "0", "STRATA_EXP_MODE": "0", "STRATA_POOL_DEP": "0",
             "STRATA_PREFILL_CPU_SHARE_AUTO": "0", "STRATA_SPLIT_CPU_SHARE": "0", "STRATA_NO_KQ512": "1"}
V0217_ARGS = {"--short-read": "64"}
CHAT = ("--chat-cache", "--chat-cache-mib")    # our serve flags (stock has none)
INSTR = ("STRATA_DEBUG", "STRATA_DECODE_TIMING", "STRATA_SPEC_DEPTH")
NEW_PINS = {"STRATA_KV_HOST_DMA": "0", "STRATA_MTP_BATCH_F16": "0", "STRATA_WINDOW_WARM": "0",
            "STRATA_TOOL_MARKUP_RETRY": "0", "STRATA_OOMD_PACER": "0"}   # (stage 1's: v0.2.14-v0.2.16 defaults off)
ARG_PINS = {"--conversation-spill-mib": "0", **V0217_ARGS}   # (stage 1's SSD-tier pin + v0.2.17's short-read pin)
FETCH_PREFIX = "STRATA_ADAPT_FETCH"
VERIFY = ("STRATA_ADAPT_FETCH_VERIFY", "STRATA_ADAPT_CHECKRES")
CLI_CTX = "131072"
NAMES = ("P2H", "P2OFF", "ST", "SV")
STANDARD = {"temperature": 1.0, "top_p": 0.95, "top_k": 20, "min_p": 0.05}
S2_TOP_ALLOWED = {"exe", "server", "log", "_comment_r26", "env", "args"}
_M = {}


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def swr():
    """switch_rules.py (test_form, port_pins): read-only, loaded once"""
    if "swr" not in _M:
        _M["swr"] = load("switch_rules_g17", SWR)
    return _M["swr"]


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


def arg_values(args, k):
    av = [str(x) for x in args]
    return [av[i + 1] if i + 1 < len(av) else None for i, x in enumerate(av) if x == k]


def logname(log_dir, n):
    return str(Path(log_dir) / f"engine-g0217id-{n}.log")


# ------------------------------------------------------------------------------------------------ P2: the r26 stage-2 config
S2_COMMENT = ("r26 (Karl 11-20, results/r26/REBASE-0217.md): 2A's P2 (results/r25/port0216/r25-port0216-s2.json: the stage-1 "
              "config + STRATA_PREFILL_V2=1 + STRATA_GR_FORK=0 + \"undeclared_tool_calls\": \"call\", every v0.2.9-v0.2.16 default "
              "pinned off) on engine-r26p0217s2 (branch r26-port0217 = v0.2.17 + the same 39 commits) and strata-r26p0217's "
              "server, with v0.2.17's new defaults pinned off: STRATA_L2_PF=0, STRATA_Q80_ROWS1=0, STRATA_EXP_MODE=0 (the sm_120 "
              "table, engine/src/core/nv_defaults.cpp; not applied on the 5080 + 4060 Ti anyway: two compute capabilities, and "
              "STRATA_DEFAULTS=026), STRATA_POOL_DEP=0 (engine/src/kernels/cpu/pool.cpp), STRATA_PREFILL_CPU_SHARE_AUTO=0 "
              "(engine/src/prefill/prefill.cpp link_rule_env; inert beside the explicit STRATA_PREFILL_CPU_SHARE=0.4), "
              "STRATA_SPLIT_CPU_SHARE=0 (share_rules.hpp default_share_layout; a two-card layer split only), STRATA_NO_KQ512=1 "
              "(engine/src/kernels/cpu/native_expert.cpp; Q4_K / Q5_1 / Q8_0 experts only, none in this pack) and the engine "
              "argument --short-read 64 (v0.2.16's value here; v0.2.17's sm_120 class default is 16, "
              "engine/include/strata/prefill/staged_fo_rule.hpp). STRATA_ADAPT_FETCH=2 and STRATA_HC_UPMIX=1 stay as 2A's P2 "
              "has them. Written by work/r26/gate-0217id/make_configs0217id.py s2 --write; the gates check it against that "
              "recipe. NOT SERVED: the daily stays P028x; a switch needs Karl's OK.")


def s2_recipe(src_s2=SRC_S2):
    c = json.loads(Path(src_s2).read_text())
    c["exe"] = str(E2)
    c["server"] = str(SRV2)
    c["log"] = str(S2_LOG)
    c["env"] = dict(c.get("env", {}), **V0217_ENV)
    for k, v in V0217_ARGS.items():
        c["args"] = set_arg(c.get("args", []), k, v)
    c["_comment_r26"] = S2_COMMENT
    return c


def s2_problems(s2_path, src_s2=SRC_S2):
    """the r26 file = its recipe from 2A's file now, and P2 differs from 2A's only where the plan says"""
    bad = []
    try:
        got = json.loads(Path(s2_path).read_text())
    except (OSError, ValueError) as e:
        return [f"{Path(s2_path).name} cannot be read ({type(e).__name__}): run make_configs0217id.py s2 --write"]
    want = s2_recipe(src_s2)
    d = sorted(k for k in set(got) | set(want) if got.get(k) != want.get(k))
    if d:
        bad.append(f"{Path(s2_path).name} is not its recipe from {Path(src_s2).name} now (differs in {d})")
    old = json.loads(Path(src_s2).read_text())
    dtop = sorted(k for k in set(got) | set(old) if k not in S2_TOP_ALLOWED and got.get(k) != old.get(k))
    if dtop:
        bad.append(f"P2 differs from 2A's P2 beyond exe / server / log / the comment / env / args in {dtop}")
    de = sorted(k for k in set(got.get("env", {})) | set(old.get("env", {}))
                if k not in V0217_ENV and got.get("env", {}).get(k) != old.get("env", {}).get(k))
    if de:
        bad.append(f"P2's env differs from 2A's beyond {sorted(V0217_ENV)} in {de}")
    if drop_args(got.get("args", []), tuple(V0217_ARGS)) != drop_args(old.get("args", []), tuple(V0217_ARGS)):
        bad.append(f"P2's args differ from 2A's beyond {sorted(V0217_ARGS)}")
    for k, v in {**S2_ENV, **V0217_ENV}.items():
        if got.get("env", {}).get(k) != v:
            bad.append(f"P2 {k}={got.get('env', {}).get(k)} (want {v})")
    for k, v in V0217_ARGS.items():
        if arg_values(got.get("args", []), k) != [v]:
            bad.append(f"P2 {k} {arg_values(got.get('args', []), k)} (want [{v!r}])")
    for k, v in S2_KEYS.items():
        if got.get(k) != v:
            bad.append(f"P2 {k}={got.get(k)!r} (want {v!r})")
    if got.get("env", {}).get("STRATA_ADAPT_FETCH") != "2":
        bad.append(f"P2 STRATA_ADAPT_FETCH={got.get('env', {}).get('STRATA_ADAPT_FETCH')} (want 2: ours, as 2A's P2)")
    if got.get("exe") != str(E2) or got.get("server") != str(SRV2):
        bad.append(f"P2's exe / server {got.get('exe')} / {got.get('server')} are not {E2} / {SRV2}")
    return bad


def cmd_s2(a):
    src = Path(a.src_s2) if getattr(a, "src_s2", None) else SRC_S2
    c = s2_recipe(src)
    txt = json.dumps(c, indent=2) + "\n"
    if a.write:
        if S2.exists() and S2.read_text() == txt:
            print(f"{S2} is already the recipe (sha {sha(S2, 12)}): unchanged")
            return 0
        if S2.exists():
            print(f"{S2} exists and is not the recipe (sha {sha(S2, 12)}): not overwritten - move it aside by hand")
            return 1
        S2.parent.mkdir(parents=True, exist_ok=True)
        S2.write_text(txt)
        print(f"wrote {S2} (sha {sha(S2, 12)}) from {src.name} (sha {sha(src, 12)})")
    else:
        sys.stdout.write(txt)
    return 0


# ------------------------------------------------------------------------------------------------ the gate's arms
COMMENTS = {
    "P2H": "P2's CLI form: r26-port0217-s2.json's test form, no STRATA_ADAPT_FETCH, --max-context 131072 (exact7 p217a / "
           "p217b, the patch guards, the comparison with 2A's reference, pf_yardstick long40)",
    "P2OFF": "P2H with our five switches unset (SPEC_EXACT, GR_FORK, ROUTER_Q8K, COST_GATE, DRAFT_CUM) and no --chat-cache "
             "flags; STRATA_PREFILL_V2=1 kept: 'the port with our switches off = the release' (exact7 against ST)",
    "ST": "STOCK v0.2.17 (engine-v0217stock, none of our commits) with P2OFF's args and env (the r26 pins are upstream's own "
          "switches; STRATA_PREFILL_V2 is inert in stock's binary): exact7's reference for 'off = the release'",
    "SV": "P2's served form (its test form: STRATA_ADAPT_FETCH=2, --max-context 262144): one served start with one request, "
          "for the start lines and the engine's environment as it serves",
}


def recipe(n, log_dir, src_p2=S2):
    c = swr().test_form(Path(src_p2))
    if n != "SV":
        c["env"].pop("STRATA_ADAPT_FETCH", None)
        c["args"] = set_arg(c["args"], "--max-context", CLI_CTX)
    if n in ("P2OFF", "ST"):
        for k in OURS + ((V2,) if OFF_DROPS_V2 else ()):
            c["env"].pop(k, None)
        c["args"] = drop_args(c["args"], CHAT)
    if n == "ST":
        c["exe"], c["server"] = str(EST), str(SRVST)
    c["log"] = logname(log_dir, n)
    c["_comment"] = (f"r26 v0.2.17 identity gate (work/r26/gate-0217id/make_configs0217id.py): arm {n} = {COMMENTS[n]}. "
                     "Measurement only, never served.")
    return c


def cmd_make(a):
    out = Path(a.outdir)
    out.mkdir(parents=True, exist_ok=True)
    s2a = Path(a.src_s2) if getattr(a, "src_s2", None) else SRC_S2
    p2 = Path(a.src_p2) if getattr(a, "src_p2", None) else S2
    for n in NAMES:
        (out / f"{n}.json").write_text(json.dumps(recipe(n, a.log_dir, p2), indent=1) + "\n")
    man = {"log_dir": str(a.log_dir), "made": list(NAMES), "src_s2": str(s2a), "src_p2": str(p2), "off_drops_v2": OFF_DROPS_V2,
           "_shas": {"P028x.json": sha(CFG_B), "s2_0216": sha(s2a) if s2a.exists() else None, "p2": sha(p2) if p2.exists() else None}}
    (out / "manifest.json").write_text(json.dumps(man, indent=1) + "\n")
    print(f"gate configs in {out}: {', '.join(NAMES)} (P2 {p2}, from {s2a.name})")
    return cmd_check(a)


def problems(out, no_sha=False):
    bad = []
    try:
        man = json.loads((out / "manifest.json").read_text())
    except (OSError, ValueError):
        return ["manifest.json missing"]
    log_dir = man.get("log_dir")
    s2a, p2 = Path(man.get("src_s2") or SRC_S2), Path(man.get("src_p2") or S2)
    if sha(CFG_B) != man.get("_shas", {}).get("P028x.json"):
        bad.append("configs/P028x.json changed since the configs were made")
    for nm, p in (("s2_0216", s2a), ("p2", p2)):
        if not p.exists() or sha(p) != man.get("_shas", {}).get(nm):
            bad.append(f"{p.name} changed since the configs were made")
    if man.get("off_drops_v2") != OFF_DROPS_V2:
        bad.append("OFF_DROPS_V2 changed since the configs were made")
    if bad:
        return bad
    bad += s2_problems(p2, s2a)
    cfgs = {}
    for n in NAMES:
        p = out / f"{n}.json"
        if not p.exists():
            bad.append(f"{n}: config missing")
            continue
        cfgs[n] = json.loads(p.read_text())
        want = recipe(n, log_dir, p2)
        d = sorted(k for k in set(cfgs[n]) | set(want) if k != "_comment" and cfgs[n].get(k) != want.get(k))
        if d:
            bad.append(f"{n}: differs from its recipe now in {d}")
    if bad:
        return bad
    ph, off, st, sv = (cfgs[n] for n in NAMES)
    for n, c in (("P2H", ph), ("SV", sv)):
        if c.get("exe") != str(E2) or c.get("server") != str(SRV2):
            bad.append(f"{n} is not engine-r26p0217s2 / strata-r26p0217's server ({c.get('exe')}, {c.get('server')})")
    ok_top = {"_comment", "log"}
    w = swr().test_form(p2)
    if sorted(k for k in set(sv) | set(w) if k not in ok_top and sv.get(k) != w.get(k)):
        bad.append("SV is not P2's test form")
    w["env"].pop("STRATA_ADAPT_FETCH", None)
    w["args"] = set_arg(w["args"], "--max-context", CLI_CTX)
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
        if (n != "SV" and fk) or (n == "SV" and fk != {"STRATA_ADAPT_FETCH": "2"}):
            bad.append(f"{n}: fetch / read-back keys {fk} (the CLI forms carry none, SV only STRATA_ADAPT_FETCH=2)")
        ik = {k: e[k] for k in INSTR if k in e}
        if ik:
            bad.append(f"{n}: instrumentation keys {ik}")
        if any(e.get(k) != v for k, v in {**NEW_PINS, **V0217_ENV}.items()):
            bad.append(f"{n}: {', '.join(f'{k}={e.get(k)}' for k in {**NEW_PINS, **V0217_ENV})} (want the pins)")
        for k, v in ARG_PINS.items():
            if arg_values(c.get("args", []), k) != [v]:
                bad.append(f"{n}: {k} {arg_values(c.get('args', []), k)} (want [{v!r}])")
        want_v2 = "1" if (n in ("P2H", "SV") or not OFF_DROPS_V2) else None
        if e.get(V2) != want_v2:
            bad.append(f"{n}: {V2}={e.get(V2)} (want {want_v2})")
        want_fork = "0" if n in ("P2H", "SV") else None
        if e.get("STRATA_GR_FORK") != want_fork:
            bad.append(f"{n}: STRATA_GR_FORK={e.get('STRATA_GR_FORK')} (want {want_fork or 'unset'})")
        if c.get("log") != logname(log_dir, n):
            bad.append(f"{n}: log {c.get('log')}")
    if arg_values(ph.get("args", []), "--max-context") != [CLI_CTX]:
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
    line = ("CONFIG CHECK OK: P2 (r26-port0217-s2.json) = 2A's P2 + v0.2.17's defaults pinned off (7 env + --short-read 64) on "
            "engine-r26p0217s2; P2H = P2's test form minus fetch at 131072; P2OFF = P2H minus our five switches and the "
            f"chat-cache flags (STRATA_PREFILL_V2 {'dropped' if OFF_DROPS_V2 else 'kept'}); ST = P2OFF on stock v0.2.17; SV = "
            "P2's test form" + ("" if getattr(a, "no_sha", False) else "; both engines = their SHA256 files")
            if not bad else "CONFIG CHECK FAILED: " + "; ".join(bad))
    print(line)
    gate(a, "FAIL" if bad else "PASS", line[:400])
    return 1 if bad else 0


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    sp = ap.add_subparsers(dest="cmd", required=True)
    s = sp.add_parser("s2")
    s.add_argument("--write", action="store_true")
    s.add_argument("--src-s2")
    p = sp.add_parser("make")
    p.add_argument("outdir")
    p.add_argument("--log-dir", required=True)
    p.add_argument("--src-s2")
    p.add_argument("--src-p2")
    q = sp.add_parser("check")
    q.add_argument("outdir")
    for x in (p, q):
        x.add_argument("--no-sha", action="store_true")
        x.add_argument("--gate")
        x.add_argument("--gates")
    a = ap.parse_args()
    return {"s2": cmd_s2, "make": cmd_make, "check": cmd_check}[a.cmd](a)


if __name__ == "__main__":
    sys.exit(main())
