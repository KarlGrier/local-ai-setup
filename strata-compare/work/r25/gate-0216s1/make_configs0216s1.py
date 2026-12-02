#!/usr/bin/env python3
"""make_configs0216s1.py - the arm configs of THE v0.2.16 PORT'S STAGE-1 GATE (Karl 11-18; results/PORT-V0215-DESK-1118.md,
"Karl 11-18 decisions" and "The plan as it stands"; the driver work/r25/gate-0216s1/gap-gate0216s1.sh, the rules
work/r25/gate-0216s1/gate0216s1_rules.py). Written 2026-11-18 at the desk, NOT RUN on a gap (only `make` / `check` into
scratch/ and the rules' selftest ran). The form of work/r23/gate-0213/make_configs0213.py (copied, then changed for
stage 1). The gate's configs are written AT RUN TIME into the gate's own folder (results/r25/gate-0216s1/configs/; the dry
run and the mock: their scratch), never into configs/. Every source config is only read; nothing is written outside
OUTDIR and --log-dir.

  make OUTDIR --log-dir DIR [--src-s1 PATH] [--no-sha] [--gate G --gates F]   the configs + manifest.json, then `check`
  check OUTDIR [--no-sha] [--gate G --gates F]                                 every config = its recipe recomputed now

SOURCES (read only): configs/P028x.json (the daily: engine-r23afetch 153ce47d3ef0, server strata-r22p028x) and
results/r25/port0216/r25-port0216-s1.json (the port's stage-1 config draft: P028x's config on engine-r25p0216). --src-s1
replaces the second ONLY for the mock test and the selftest (a copy with the pins in it); the real driver never passes it.

RECIPES (each its own engine log in --log-dir, engine-g0216-NAME.log: never a served or shared config's log):
  B    configs/P028x.json's TEST FORM (switch_rules.py test_form: no --vision, no vision / fallback / model_not_running
       key) + the decode instrumentation INSTR (STRATA_DEBUG=1: server.py's raw-ids line for the confirm client;
       STRATA_DECODE_TIMING=1 + STRATA_SPEC_DEPTH=1: the P1 groups A-C the 11-17 fit's 17 base starts ran with, so the
       adjusted metric's priors apply to the same instrumented starts). The daily as served: the decode starts, the cold
       prompt starts (B).
  P    the stage-1 config's test form + INSTR: the port in the daily's served form (STRATA_ADAPT_FETCH=2, the share free).
       The decode starts, the cold prompt starts (P).
  PV   P + STRATA_ADAPT_FETCH_VERIFY=1 + STRATA_ADAPT_CHECKRES=1 (review 11-18: the ADAPT_FETCH-beside-the-helper commit
       ff896ffa9 checked live): ONE uncounted start whose admitted slots and residency tables are read back (r24's policy
       read-back); never timed.
  PH   THE PORT'S CLI FORM: the stage-1 config's test form without STRATA_ADAPT_FETCH and without INSTR, at
       --max-context 131072 (the stored x28h run g1311101804-x28h and gap 8's long40 references ran at 131072; the r24
       OFF = UNCHANGED steps set the same). exact7 p215a / p215b, pf_yardstick long40, the patch guards.
  OFF  PH with every switch of ours off: STRATA_SPEC_EXACT, STRATA_GR_FORK, STRATA_ROUTER_Q8K, STRATA_COST_GATE,
       STRATA_DRAFT_CUM unset (STRATA_PREFILL_V2 is not in the stage-1 port at all) and no --chat-cache / --chat-cache-mib:
       "the port with every switch of ours off = the release" (exact7 against ST).
  ST   OFF on the STOCK release: exe engine-v0216stock/strata (results/r25/port/build-v0216stock.sh), server
       strata-v0216stock/terminal/serve/server.py; the same args and env (the pins and U, upstream switches, stay).

CHECKS (`check`; every one must hold, else CONFIG CHECK FAILED and the gate does not open):
  - every config = its recipe recomputed now (key by key); the source configs' sha256 at `make` = now (manifest.json);
  - B's exe is the daily's engine-r23afetch/strata and its server strata-r22p028x's; P's exe engine-r25p0216/strata and
    its server strata-r25p0216/terminal/serve/server.py;
  - P = B apart from the paths, the logs, the comments, the port's keys (drafting, user_args) and undeclared_tool_calls
    (stage 1: "text" - the strict rule is not ported yet; the daily has "call"): the same args; every env value of B
    carried except STRATA_PREFILL_V2 (not in stage 1); P's env beyond B's only pins of PINS15 (the rules' pin list) with
    their pin values. (Whether ALL of PINS15 are there is the rules' separate `pins` gate.)
  - PH = P minus STRATA_ADAPT_FETCH minus INSTR, with --max-context 131072, nothing else; OFF = PH minus exactly OURS and
    the two chat-cache flags; ST = OFF with exe / server swapped, nothing else;
  - every gate config: the standard sampling (T 1.0 / 0.95 / 20 / min-p 0.05); STRATA_HC_UPMIX=1 (like for like with the
    stored x28h run, which has U); no STRATA_PREFILL_V2 but B's; STRATA_ADAPT_FETCH=2 exactly on B and P and on no other;
    INSTR exactly on B, P and PV; NEW_PINS (STRATA_KV_HOST_DMA=0, STRATA_MTP_BATCH_F16=0, STRATA_WINDOW_WARM=0) on P / PV /
    PH / OFF / ST; PV = P + exactly the two read-back switches; its log in --log-dir
    under the gate's name;
  - unless --no-sha: P's exe exists and = its SHA256 file; ST's exe exists and = its SHA256 file.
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
EAF = WS / "engine-r23afetch/strata"
E15 = WS / "engine-r25p0216/strata"
EST = WS / "engine-v0216stock/strata"
SRV28 = WS / "strata-r22p028x/serve/server.py"
SRV15 = WS / "strata-r25p0216/terminal/serve/server.py"   # (v0.2.16 layout)
SRVST = WS / "strata-v0216stock/terminal/serve/server.py"
OURS = ("STRATA_SPEC_EXACT", "STRATA_GR_FORK", "STRATA_ROUTER_Q8K", "STRATA_COST_GATE", "STRATA_DRAFT_CUM")   # our engine switches in stage 1
V2 = "STRATA_PREFILL_V2"                       # ours too, but not ported in stage 1 (the PREFILL_V2 decision)
CHAT = ("--chat-cache", "--chat-cache-mib")    # our serve flags (stock has none)
INSTR = {"STRATA_DEBUG": "1", "STRATA_DECODE_TIMING": "1", "STRATA_SPEC_DEPTH": "1"}
NEW_PINS = {"STRATA_KV_HOST_DMA": "0", "STRATA_MTP_BATCH_F16": "0",   # Karl 11-18: each priced on its own later
            "STRATA_WINDOW_WARM": "0",
            "STRATA_TOOL_MARKUP_RETRY": "0",
            "STRATA_OOMD_PACER": "0"}   # (v0.2.16: TOOL_MARKUP_RETRY - the tool-markup retry vs our strict undeclared rule, stage 2; review 11-19: OOMD_PACER - the systemd-oomd pacer)
ARG_PINS = {"--conversation-spill-mib": "0"}   # (v0.2.16: the conversation cache's SSD tier, on by default)   # (review 11-18: v0.2.14's start-up warm of every window width, on by default)
VERIFY = {"STRATA_ADAPT_FETCH_VERIFY": "1", "STRATA_ADAPT_CHECKRES": "1"}   # PV only (r24's policy read-back)
CLI_CTX = "131072"
NAMES = ("B", "P", "PH", "OFF", "ST", "PV")
STANDARD = {"temperature": 1.0, "top_p": 0.95, "top_k": 20, "min_p": 0.05}
FETCH_PREFIX = "STRATA_ADAPT_FETCH"
TOP_P_VS_B = {"exe", "server", "log", "_comment", "_comment_r25", "_comment_undeclared", "drafting", "user_args", "tool_markup_retry",
              "undeclared_tool_calls"}
_M = {}


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def swr():
    """switch_rules.py (test_form, port_pins): read-only, loaded once"""
    if "swr" not in _M:
        _M["swr"] = load("switch_rules_g15", SWR)
    return _M["swr"]


def pins15():
    """PINS15: the v0.2.13 port's 19 pins (switch_rules.py port_pins) + v0.2.14 / v0.2.16's two new defaults pinned off"""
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
    return str(Path(log_dir) / f"engine-g0216-{n}.log")


COMMENTS = {
    "B": "the daily as served (configs/P028x.json's test form on engine-r23afetch) + the decode instrumentation",
    "P": "the port in the daily's served form (the stage-1 config's test form on engine-r25p0216) + the decode instrumentation",
    "PV": "P + STRATA_ADAPT_FETCH_VERIFY=1 + STRATA_ADAPT_CHECKRES=1: the uncounted read-back start (admitted slots and residency "
          "tables read back; never timed)",
    "PH": "the port's CLI form: the stage-1 config's test form, no STRATA_ADAPT_FETCH, no instrumentation, --max-context 131072",
    "OFF": "PH with every switch of ours off (no SPEC_EXACT, GR_FORK, ROUTER_Q8K, COST_GATE, DRAFT_CUM, no --chat-cache "
           "flags): 'the port with our switches off = the release' (exact7 against ST)",
    "ST": "STOCK v0.2.16 (engine-v0216stock, none of our commits) with OFF's args and env: exact7's reference for 'off = the "
          "release'",
}


def recipe(n, log_dir, src_s1=SRC_S1):
    s = swr()
    if n == "B":
        c = s.test_form(CFG_B)
        c["env"] = dict(c["env"], **INSTR)
    else:
        c = s.test_form(Path(src_s1))
        if n in ("P", "PV"):
            c["env"] = dict(c["env"], **INSTR, **(VERIFY if n == "PV" else {}))
        else:
            c["env"].pop("STRATA_ADAPT_FETCH", None)
            c["args"] = set_arg(c["args"], "--max-context", CLI_CTX)
            if n in ("OFF", "ST"):
                for k in OURS + (V2,):
                    c["env"].pop(k, None)
                c["args"] = drop_args(c["args"], CHAT)
            if n == "ST":
                c["exe"], c["server"] = str(EST), str(SRVST)
    c["log"] = logname(log_dir, n)
    c["_comment"] = (f"r25 v0.2.16 stage-1 gate (work/r25/gate-0216s1/make_configs0216s1.py): arm {n} = {COMMENTS[n]}. "
                     "Measurement only, never served.")
    return c


def cmd_make(a):
    out = Path(a.outdir)
    out.mkdir(parents=True, exist_ok=True)
    src = Path(a.src_s1) if getattr(a, "src_s1", None) else SRC_S1
    for n in NAMES:
        (out / f"{n}.json").write_text(json.dumps(recipe(n, a.log_dir, src), indent=1) + "\n")
    man = {"log_dir": str(a.log_dir), "made": list(NAMES), "src_s1": str(src),
           "_shas": {"P028x.json": sha(CFG_B), "s1": sha(src) if src.exists() else None}}
    (out / "manifest.json").write_text(json.dumps(man, indent=1) + "\n")
    print(f"gate configs in {out}: {', '.join(NAMES)} (stage-1 source {src})")
    return cmd_check(a)


def problems(out, no_sha=False):
    bad = []
    try:
        man = json.loads((out / "manifest.json").read_text())
    except (OSError, ValueError):
        return ["manifest.json missing"]
    log_dir, src = man.get("log_dir"), Path(man.get("src_s1") or SRC_S1)
    if sha(CFG_B) != man.get("_shas", {}).get("P028x.json"):
        bad.append("configs/P028x.json changed since the configs were made")
    if not src.exists() or sha(src) != man.get("_shas", {}).get("s1"):
        bad.append(f"{src.name} changed since the configs were made")
    if bad:
        return bad
    cfgs = {}
    for n in NAMES:
        p = out / f"{n}.json"
        if not p.exists():
            bad.append(f"{n}: config missing")
            continue
        cfgs[n] = json.loads(p.read_text())
        want = recipe(n, log_dir, src)
        d = sorted(k for k in set(cfgs[n]) | set(want) if k != "_comment" and cfgs[n].get(k) != want.get(k))
        if d:
            bad.append(f"{n}: differs from its recipe now in {d}")
    if bad:
        return bad
    b, p, ph, off, st, pv = (cfgs[n] for n in NAMES)
    pins = pins15()
    # the paths
    if b.get("exe") != str(EAF) or b.get("server") != str(SRV28):
        bad.append(f"B is not the daily's engine / server ({b.get('exe')}, {b.get('server')})")
    if p.get("exe") != str(E15) or p.get("server") != str(SRV15):
        bad.append(f"P is not engine-r25p0216 / strata-r25p0216's server ({p.get('exe')}, {p.get('server')})")
    # P = B apart from the allowed keys; env: B's carried (but v2), P's extra only pins
    dtop = sorted(k for k in set(p) | set(b) if k not in TOP_P_VS_B | {"env", "args"} and not k.startswith("_comment")
                  and p.get(k) != b.get(k))   # (comment keys say nothing to the engine or the server)
    if dtop:
        bad.append(f"P and B differ beyond the paths, logs, comments and the port's keys in {dtop}")
    _argpin = [x for k, v in ARG_PINS.items() for x in (k, v)]   # (v0.2.16) P = B's args + the argument pins, nothing else
    if p.get("args") != list(b.get("args") or []) + _argpin:
        bad.append(f"P's args are not B's + {' '.join(_argpin)}")
    lost = sorted(k for k in b["env"] if k != V2 and p["env"].get(k) != b["env"][k])
    if lost:
        bad.append(f"P does not carry B's env value for {lost}")
    extra = {k: v for k, v in p["env"].items() if k not in b["env"]}
    nonpin = sorted(k for k in extra if k not in pins or extra[k] != pins[k])
    if nonpin:
        bad.append(f"P's env beyond B's holds keys that are not PINS15 at their pin values: {nonpin}")
    # PH, OFF, ST
    w = copy.deepcopy(p)
    for k in ("STRATA_ADAPT_FETCH",) + tuple(INSTR):
        w["env"].pop(k, None)
    w["args"] = set_arg(w["args"], "--max-context", CLI_CTX)
    ok_top = {"_comment", "log"}
    if sorted(k for k in set(ph) | set(w) if k not in ok_top and ph.get(k) != w.get(k)):
        bad.append("PH is not P minus STRATA_ADAPT_FETCH and the instrumentation at --max-context 131072")
    w = copy.deepcopy(ph)
    for k in OURS + (V2,):
        w["env"].pop(k, None)
    w["args"] = drop_args(w["args"], CHAT)
    if sorted(k for k in set(off) | set(w) if k not in ok_top and off.get(k) != w.get(k)):
        bad.append("OFF is not PH minus our switches and the chat-cache flags")
    if any(k in off["env"] for k in OURS + (V2,)) or any(f in off["args"] for f in CHAT):
        bad.append("OFF still has one of our switches")
    w = dict(copy.deepcopy(off), exe=str(EST), server=str(SRVST))
    if sorted(k for k in set(st) | set(w) if k not in ok_top and st.get(k) != w.get(k)):
        bad.append("ST is not OFF on the stock engine")
    # every config
    for n, c in cfgs.items():
        e = c.get("env", {})
        if c.get("sampling") != STANDARD:
            bad.append(f"{n}: sampling {c.get('sampling')}")
        if e.get("STRATA_HC_UPMIX") != "1":
            bad.append(f"{n}: STRATA_HC_UPMIX is not 1")
        if n != "B" and V2 in e:
            bad.append(f"{n}: {V2} set (stage 1 has no PREFILL_V2)")
        fk = {k: v for k, v in e.items() if k.startswith(FETCH_PREFIX) or k in VERIFY}
        if fk != ({"STRATA_ADAPT_FETCH": "2"} if n in ("B", "P") else dict(VERIFY, STRATA_ADAPT_FETCH="2") if n == "PV" else {}):
            bad.append(f"{n}: fetch keys {fk}")
        ik = {k: e[k] for k in INSTR if k in e}
        if ik != (INSTR if n in ("B", "P", "PV") else {}):
            bad.append(f"{n}: instrumentation keys {ik}")
        if n != "B" and any(e.get(k) != v for k, v in NEW_PINS.items()):
            bad.append(f"{n}: {', '.join(f'{k}={e.get(k)}' for k in NEW_PINS)} (want each 0)")
        if n != "B":   # (v0.2.16) the argument pins: the flag once, with its value, on every port / stock arm
            av = [str(x) for x in c.get("args", [])]
            for k, v in ARG_PINS.items():
                got = [av[i + 1] if i + 1 < len(av) else None for i, x in enumerate(av) if x == k]
                if got != [v]:
                    bad.append(f"{n}: {k} {got} (want [{v!r}])")
        if c.get("log") != logname(log_dir, n):
            bad.append(f"{n}: log {c.get('log')}")
    w = copy.deepcopy(p)
    w["env"].update(VERIFY)
    if sorted(k for k in set(pv) | set(w) if k not in ok_top and pv.get(k) != w.get(k)):
        bad.append("PV is not P + exactly STRATA_ADAPT_FETCH_VERIFY=1 and STRATA_ADAPT_CHECKRES=1")
    if ph.get("args", [])[ph["args"].index("--max-context") + 1:][:1] != [CLI_CTX]:
        bad.append("PH is not at --max-context 131072")
    if not no_sha:
        for e in (E15, EST):
            sf = e.parent / "SHA256"
            if not e.is_file() or not sf.is_file() or sha(e, 12) != sf.read_text()[:12]:
                bad.append(f"{e} missing or not its SHA256 file's")
    return bad


def cmd_check(a):
    out = Path(a.outdir)
    bad = problems(out, getattr(a, "no_sha", False))
    line = ("CONFIG CHECK OK: B = P028x's test form + INSTR (the daily); P = the stage-1 config's test form + INSTR = B apart "
            "from the paths, the port's keys, undeclared_tool_calls, no PREFILL_V2 and pins only; PH = P minus fetch and INSTR "
            "at 131072; OFF = PH minus our five switches and the chat-cache flags; ST = OFF on stock v0.2.16; PV = P + the two "
            "read-back switches"
            + ("" if getattr(a, "no_sha", False) else "; both new engines = their SHA256 files")
            if not bad else "CONFIG CHECK FAILED: " + "; ".join(bad))
    print(line)
    gate(a, "FAIL" if bad else "PASS", line[:300])
    return 1 if bad else 0


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    sp = ap.add_subparsers(dest="cmd", required=True)
    p = sp.add_parser("make")
    p.add_argument("outdir")
    p.add_argument("--log-dir", required=True)
    p.add_argument("--src-s1")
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
