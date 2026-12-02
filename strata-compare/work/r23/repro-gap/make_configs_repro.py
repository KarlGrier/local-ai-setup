#!/usr/bin/env python3
"""make_configs_repro.py - the step configs of THE REPRO GAP (Design B of results/r23/port-0213/REPRO-1111.txt section 7;
Karl 11-11: "Gap: design B, low priority, when convenient ... Not A."; work/r23/repro-gap/gap-repro1111.sh, the rules
repro_rules.py's THE STEPS). Written 2026-11-11 at the desk. The configs are written AT RUN TIME into the gap's own folder
(results/r23/port-0213/repro/configs/; the dry run and the mock: their scratch), never into configs/. Every source is only
read: the baseline gate's B.json (results/r23/port-0213/gate/configs/B.json = the daily's test form, made 11-10 18:04 and
run by the gate; its + STRATA_DEBUG=1 is the switch gap's C2 arm, the arm the stored seeded ids came from).

  make OUTDIR --log-dir DIR [--gate-dir D] [--no-sha] [--gate G --gates F]   the configs + manifest.json, then `check`
  check OUTDIR [--gate-dir D] [--no-sha] [--gate G --gates F]                every config = its recipe recomputed now
  source                                                                      the engine-source check alone (read-only git)

RECIPES (each its own engine log in --log-dir, engine-rp-NAME.log; every config = B.json + STRATA_DEBUG=1 (server-side raw
ids; no engine reads it) + exactly the step's keys; the step's args are APPENDED after B.json's own args, none of which is
one of them; STRATA_DECODE_TIMING is set nowhere):
  D    B.json + STRATA_DEBUG=1                                                      step B1: the daily as served
  DP   D + --pcie-frac 0.40                                                         step B2: the PCIe share fixed
  DPS  D + --pcie-frac 0.40 --suffix-draft 0                                        step B3: + no prompt-lookup windows
  DPX  D + --pcie-frac 0.40 --suffix-draft 0 --adapt-swaps 0 + STRATA_IQ_MT_MIN=1   step B4: + upstream's repeatable set
  (STRATA_ADAPT_FETCH=2 stays in every env as served; on DPX the engine itself turns it off: --adapt-swaps 0 leaves the
  adaptive tier's counts empty, and its start line then says "STRATA_ADAPT_FETCH is off (the adaptive tier is off)".)

CHECKS (`check`; every one must hold, else CONFIG CHECK FAILED and the gap does not open):
  - B.json is the daily's test form NOW: B.json = switch_rules.py arm_config("B") (configs/P028x.json without the picture
    reader, recomputed now), log / _comment aside; and B.json's sha256 = the one recorded at `make` (manifest.json);
  - D = the switch gap's stored C2 arm (results/r23/port-0213/switch-gap/configs/B-dbg.json) and = the confirmation's
    results/r23/port-0213/confirm/configs/B.json minus STRATA_DECODE_TIMING, both log / _comment aside (the arms whose
    stored ids the predictions use);
  - each config = its recipe now (every key but _comment); = B.json + exactly its env keys (none dropped, no other value)
    + exactly its args appended, nothing else differing beyond log / _comment;
  - no STRATA_DECODE_TIMING; STRATA_DEBUG=1; STRATA_ADAPT_FETCH=2 and no other STRATA_ADAPT_FETCH* key; STRATA_IQ_MT_MIN=1
    on DPX only; the standard sampling (T 1.0 / 0.95 / 20 / min-p 0.05), 127.0.0.1:8081, exe engine-r23afetch/strata,
    server strata-r22p028x's server.py, two GPUs + STRATA_ROUTE_TAIL_SKIP=0, no strata_tune; the log in --log-dir under
    this gap's name, never a served or shared config's log;
  - B.json's args hold none of --pcie-frac / --suffix-draft / --adapt-swaps / --lookup-chain / --pipeline-windows;
  - THE ENGINE SOURCE (`source`, read-only `git show` of engine-r23afetch's build commit, named in engine-r23afetch/SOURCE,
    in strata-r23afetch; the config's server.py read from disk):
      generate.cpp parses `--pcie-frac` (atof), `--suffix-draft` (max(0, atoi)), `--adapt-swaps` (atoi), each once;
      the start-up PCIe probe, its "PCIe probe: ... -> pcie_frac" line and every `o.pcie_frac_auto =` assignment lie inside
      `if (o.pcie_frac < 0.0) {` (so --pcie-frac N: no probe line, PcieAuto off); `pcie_auto.on = true` once, under
      `if (o.pcie_frac_auto && ...`; every `o.pcie_frac =` assignment is the parse, inside that block, or PcieAuto's
      `o.pcie_frac = nf;` (so a fixed share never moves); the refinement line "PCIe share: the CPU pool takes" only there;
      the lookup windows need `o.suffix_draft > 0` and "suffix drafts:" prints only `if (sfx_windows > 0)`;
      `drive.d.usage.assign` only under `o.adapt_swaps > 0`, and serve's fetch says "is off (the adaptive tier is off)"
      when the usage is empty;
      native_expert.cpp reads STRATA_IQ_MT_MIN (getenv); no engine source reads STRATA_DEBUG;
      server.py starts the engine as [exe, "--serve", *args] and logs "engine started: {exe} --serve {args}";
  - unless --no-sha: engine-r23afetch/strata = 153ce47d3ef0 (= its SHA256 file) and holds "--pcie-frac", "--suffix-draft",
    "--adapt-swaps", "STRATA_IQ_MT_MIN", "STRATA_ADAPT_FETCH" (NUL-terminated); not "STRATA_DEBUG".
"""
import argparse
import hashlib
import importlib.util
import json
import os
import re
import subprocess
import sys
from pathlib import Path

sys.dont_write_bytecode = True

WS = Path("/home/USER/ai-speed-testing/strata-compare")
GATE_CFG = WS / "results/r23/port-0213/gate/configs"
C2_ARM = WS / "results/r23/port-0213/switch-gap/configs/B-dbg.json"
CONF_B = WS / "results/r23/port-0213/confirm/configs/B.json"
SWR = WS / "work/r23/switch-gap/switch_rules.py"
EXE = WS / "engine-r23afetch/strata"
TREE = WS / "strata-r23afetch"
SRV = WS / "strata-r22p028x/serve/server.py"
B_SHA = "153ce47d3ef0"
NAMES = ("D", "DP", "DPS", "DPX")
DEBUG = {"STRATA_DEBUG": "1"}
ADD_ENV = {"D": DEBUG, "DP": DEBUG, "DPS": DEBUG, "DPX": dict(DEBUG, STRATA_IQ_MT_MIN="1")}
ADD_ARGS = {"D": [], "DP": ["--pcie-frac", "0.40"], "DPS": ["--pcie-frac", "0.40", "--suffix-draft", "0"],
            "DPX": ["--pcie-frac", "0.40", "--suffix-draft", "0", "--adapt-swaps", "0"]}
STEP_FLAGS = ("--pcie-frac", "--suffix-draft", "--adapt-swaps", "--lookup-chain", "--pipeline-windows")
STANDARD = {"temperature": 1.0, "top_p": 0.95, "top_k": 20, "min_p": 0.05}
SERVED_LOGS = ("engine-P028x.log", "engine-P0213x.log", "engine-P0213x-af2.log")
COMMENTS = {"D": "step B1: the daily as served (the gate's B.json + STRATA_DEBUG=1 = C2's B-dbg arm)",
            "DP": "step B2: D + --pcie-frac 0.40 (the PCIe share fixed)",
            "DPS": "step B3: D + --pcie-frac 0.40 --suffix-draft 0 (and no prompt-lookup windows)",
            "DPX": "step B4: D + --pcie-frac 0.40 --suffix-draft 0 --adapt-swaps 0 + STRATA_IQ_MT_MIN=1 (upstream's repeatable set)"}
BIN_WANT = (b"--pcie-frac\0", b"--suffix-draft\0", b"--adapt-swaps\0", b"STRATA_IQ_MT_MIN\0", b"STRATA_ADAPT_FETCH\0")
_M = {}


def swr():
    if "swr" not in _M:
        spec = importlib.util.spec_from_file_location("switch_rules_rp", SWR)
        m = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(m)
        _M["swr"] = m
    return _M["swr"]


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


def logname(log_dir, n):
    return str(Path(log_dir) / f"engine-rp-{n}.log")


def strip(c):
    return {k: v for k, v in c.items() if k not in ("log", "_comment")}


def recipe(n, log_dir, gate_dir):
    c = json.loads((Path(gate_dir) / "B.json").read_text())
    c["env"] = dict(c.get("env", {}), **ADD_ENV[n])
    c["args"] = list(c.get("args", [])) + ADD_ARGS[n]
    c["log"] = logname(log_dir, n)
    c["_comment"] = (f"r23 repro gap, Design B (work/r23/repro-gap/make_configs_repro.py): arm {n} = {COMMENTS[n]}. "
                     "Measurement only, never served.")
    return c


# ------------------------------------------------------------------------------------------------ the engine source
def build_commit():
    m = re.search(r"\(branch (\S+) ([0-9a-f]{40})\)", (EXE.parent / "SOURCE").read_text())
    return (m.group(1), m.group(2)) if m else (None, None)


def git_show(commit, path):
    r = subprocess.run(["git", "-C", str(TREE), "show", f"{commit}:{path}"], capture_output=True, text=True,
                       env=dict(os.environ, GIT_OPTIONAL_LOCKS="0"), stdin=subprocess.DEVNULL)
    return r.stdout if r.returncode == 0 else None


def git_grep_count(commit, needle):
    r = subprocess.run(["git", "-C", str(TREE), "grep", "-c", "-F", needle, commit, "--", "src", "include"],
                       capture_output=True, text=True, env=dict(os.environ, GIT_OPTIONAL_LOCKS="0"), stdin=subprocess.DEVNULL)
    return sum(int(x.rsplit(":", 1)[1]) for x in r.stdout.split() if ":" in x)


def source_texts():
    """{gen, ne, srv, debug_reads, commit} at engine-r23afetch's build commit (read-only git), or a [problem]"""
    try:
        branch, c = build_commit()
    except OSError as e:
        return [f"engine-r23afetch/SOURCE: {e}"]
    if not c:
        return ["engine-r23afetch/SOURCE names no branch commit"]
    g = git_show(c, "src/program/generate.cpp")
    ne = git_show(c, "src/kernels/cpu/native_expert.cpp")
    if g is None or ne is None:
        return [f"git show {c[:12]} failed in {TREE}"]
    try:
        sv = SRV.read_text()
    except OSError as e:
        return [f"{SRV}: {e}"]
    return {"gen": g, "ne": ne, "srv": sv, "debug_reads": git_grep_count(c, 'getenv("STRATA_DEBUG")'), "commit": c}


def source_problems(tx=None):
    """[problem] of the engine source at engine-r23afetch's build commit (see CHECKS: THE ENGINE SOURCE); TX = source_texts()
    (the selftest passes tampered copies)"""
    tx = source_texts() if tx is None else tx
    if isinstance(tx, list):
        return tx
    bad = []
    g, ne = tx["gen"], tx["ne"]
    L = g.splitlines()
    S = [x.strip() for x in L]
    for want in ('else if (a == "--pcie-frac") o.pcie_frac = std::atof(next("--pcie-frac"));',
                 'else if (a == "--suffix-draft") o.suffix_draft = std::max(0, std::atoi(next("--suffix-draft")));',
                 'else if (a == "--adapt-swaps") o.adapt_swaps = std::atoi(next("--adapt-swaps"));'):
        if S.count(want) != 1:
            bad.append(f"generate.cpp: '{want}' found {S.count(want)} times (want 1)")
    for flag in ('"--pcie-frac"', '"--suffix-draft"', '"--adapt-swaps"'):
        if sum(1 for x in S if x.startswith(f"else if (a == {flag})")) != 1:
            bad.append(f"generate.cpp: {flag} parsed more than once")
    try:
        b0 = S.index("if (o.pcie_frac < 0.0) {")
        b1 = next(i for i in range(b0, len(S)) if "STRATA_PCIE_BALANCE=1 (opt-in)" in S[i])
    except (ValueError, StopIteration):
        return bad + ["generate.cpp: the probe block `if (o.pcie_frac < 0.0) {` ... STRATA_PCIE_BALANCE not found"]
    if S.count("if (o.pcie_frac < 0.0) {") != 1:
        bad.append("generate.cpp: more than one `if (o.pcie_frac < 0.0) {`")
    probe = [i for i, x in enumerate(L) if '"strata generate: PCIe probe: %.1f GB/s host->device (best of %s) -> pcie_frac' in x]
    if not probe or any(not (b0 < i < b1) for i in probe):
        bad.append(f"generate.cpp: the probe's '-> pcie_frac' line is not only inside the `pcie_frac < 0` block ({probe})")
    auto = [i for i, x in enumerate(S) if re.match(r"o\.pcie_frac_auto = ", x)]
    if not auto or any(not (b0 < i < b1) for i in auto):
        bad.append(f"generate.cpp: an `o.pcie_frac_auto =` assignment outside the `pcie_frac < 0` block ({auto})")
    if sum(1 for x in S if x.startswith("bool pcie_frac_auto = false;")) != 1:
        bad.append("generate.cpp: the option pcie_frac_auto does not default to false (once)")
    on = [i for i, x in enumerate(S) if x == "pcie_auto.on = true;"]
    if len(on) != 1 or not any(S[j].startswith("if (o.pcie_frac_auto && ") for j in range(max(0, on[0] - 6), on[0])):
        bad.append(f"generate.cpp: `pcie_auto.on = true;` is not once under `if (o.pcie_frac_auto && ...` ({on})")
    asg = [(i, x) for i, x in enumerate(S) if re.search(r"(^|[^.\w])o\.pcie_frac = ", x)]
    for i, x in asg:
        if x.startswith('else if (a == "--pcie-frac")') or b0 < i < b1 or x == "o.pcie_frac = nf;":
            continue
        bad.append(f"generate.cpp:{i + 1}: another `o.pcie_frac =` assignment: {x[:100]}")
    ref = [i for i, x in enumerate(L) if '"strata serve: PCIe share: the CPU pool takes' in x]
    nf = [i for i, x in enumerate(S) if x == "o.pcie_frac = nf;"]
    if len(ref) != 1 or len(nf) != 1 or not (0 < nf[0] - ref[0] < 8) or not any(
            S[j].startswith("auto pcie_auto_step = [&]") and S[j + 1] == "if (!pcie_auto.on) return;" for j in range(max(0, ref[0] - 12), ref[0])):
        bad.append(f"generate.cpp: the refinement line is not only in pcie_auto_step behind `if (!pcie_auto.on) return;` ({ref}, {nf})")
    if S.count("if (o.suffix_draft > 0 && o.spec >= 2 && o.mtp_max_t == 0) {") != 1:
        bad.append("generate.cpp: the lookup windows' `if (o.suffix_draft > 0 && o.spec >= 2 ...` not found once")
    sfx = [i for i, x in enumerate(L) if '"strata serve: suffix drafts: %lld windows' in x]
    if len(sfx) != 1 or S[sfx[0] - 1] != "if (sfx_windows > 0)":
        bad.append("generate.cpp: serve's 'suffix drafts:' line is not printed only `if (sfx_windows > 0)`")
    ua = [i for i, x in enumerate(S) if x == "drive.d.usage.assign((size_t) (g.n_layers * g.n_expert), 0.0f);"]
    if not ua or any("o.adapt_swaps > 0" not in S[i - 1] for i in ua):
        bad.append(f"generate.cpp: `drive.d.usage.assign` not always under `o.adapt_swaps > 0` ({ua})")
    if not any(x.startswith('const char* off = drive.d.usage.empty() ? "the adaptive tier is off"') for x in S):
        bad.append("generate.cpp: serve's fetch-off reason 'the adaptive tier is off' (usage empty) not found")
    if sum('"strata serve: STRATA_ADAPT_FETCH is off (%s)\\n"' in x for x in L) != 1:
        bad.append("generate.cpp: serve's 'STRATA_ADAPT_FETCH is off (%s)' line not found once")
    if 'std::getenv("STRATA_IQ_MT_MIN")' not in ne:
        bad.append("native_expert.cpp: no getenv(\"STRATA_IQ_MT_MIN\")")
    if tx["debug_reads"] != 0:
        bad.append("an engine source reads STRATA_DEBUG (it must stay server-side)")
    sv = tx["srv"]
    if '[exe, "--serve", *args]' not in sv or 'engine started: {exe} --serve "' not in sv:
        bad.append(f"{SRV}: the engine is not started as [exe, \"--serve\", *args] with its 'engine started' line")
    return bad


# ------------------------------------------------------------------------------------------------ make / check
def cmd_make(a):
    out = Path(a.outdir)
    out.mkdir(parents=True, exist_ok=True)
    for n in NAMES:
        (out / f"{n}.json").write_text(json.dumps(recipe(n, a.log_dir, a.gate_dir), indent=1) + "\n")
    gd = Path(a.gate_dir)
    man = {"log_dir": str(a.log_dir), "gate_dir": str(gd), "made": list(NAMES),
           "_shas": {"B.json": sha(gd / "B.json"), "P028x.json": sha(WS / "configs/P028x.json")}}
    (out / "manifest.json").write_text(json.dumps(man, indent=1) + "\n")
    print(f"repro configs in {out}: {', '.join(NAMES)}")
    return cmd_check(a)


def problems(out, gate_dir, no_sha=False):
    bad = []
    out, gd = Path(out), Path(gate_dir)
    try:
        man = json.loads((out / "manifest.json").read_text())
    except (OSError, ValueError):
        return ["manifest.json missing"]
    if man.get("gate_dir") != str(gd):
        bad.append(f"made from {man.get('gate_dir')}, checked against {gd}")
    try:
        bj = json.loads((gd / "B.json").read_text())
    except (OSError, ValueError) as e:
        return bad + [f"the gate's B.json: {e}"]
    if sha(gd / "B.json") != man.get("_shas", {}).get("B.json"):
        bad.append("the gate's B.json changed since the configs were made")
    try:
        daily = swr().arm_config("B")
        d = sorted(k for k in set(strip(bj)) | set(strip(daily)) if bj.get(k) != daily.get(k))
        if d:
            bad.append(f"the gate's B.json is not the daily's test form now (switch_rules.py arm_config(\"B\") from "
                       f"configs/P028x.json differs in {d})")
    except Exception as e:  # noqa: BLE001
        bad.append(f"the daily's test form could not be recomputed: {type(e).__name__}: {e}"[:200])
    if any(f in bj.get("args", []) for f in STEP_FLAGS):
        bad.append(f"the gate's B.json already has one of {STEP_FLAGS}")
    log_dir = man.get("log_dir")
    cfgs = {}
    for n in NAMES:
        p = out / f"{n}.json"
        if not p.exists():
            bad.append(f"{n}: config missing")
            continue
        c = cfgs[n] = json.loads(p.read_text())
        want = recipe(n, log_dir, gd)
        d = sorted(k for k in set(c) | set(want) if k != "_comment" and c.get(k) != want.get(k))
        if d:
            bad.append(f"{n}: differs from its recipe now in {d}")
        dtop = sorted(k for k in set(c) | set(bj) if k not in ("env", "args", "log", "_comment") and c.get(k) != bj.get(k))
        if dtop:
            bad.append(f"{n}: differs from the gate's B.json beyond env / args / log in {dtop}")
        e, se = c.get("env", {}), bj.get("env", {})
        extra = {k: v for k, v in e.items() if se.get(k) != v}
        gone = sorted(k for k in se if k not in e)
        if extra != ADD_ENV[n] or gone:
            bad.append(f"{n}: env beyond the gate's B.json is {extra} (want {ADD_ENV[n]}), dropped {gone}")
        ba = bj.get("args", [])
        if c.get("args", [])[:len(ba)] != ba or c.get("args", [])[len(ba):] != ADD_ARGS[n]:
            bad.append(f"{n}: args are not B.json's + {ADD_ARGS[n]}")
        if "STRATA_DECODE_TIMING" in e:
            bad.append(f"{n}: STRATA_DECODE_TIMING is set (the design: the timing switch off)")
        if e.get("STRATA_DEBUG") != "1":
            bad.append(f"{n}: STRATA_DEBUG is not 1 (no raw ids)")
        fk = {k: v for k, v in e.items() if k.startswith("STRATA_ADAPT_FETCH")}
        if fk != {"STRATA_ADAPT_FETCH": "2"}:
            bad.append(f"{n}: fetch keys {fk} (want STRATA_ADAPT_FETCH=2 alone, as served)")
        if ("STRATA_IQ_MT_MIN" in e) != (n == "DPX") or (n == "DPX" and e.get("STRATA_IQ_MT_MIN") != "1"):
            bad.append(f"{n}: STRATA_IQ_MT_MIN={e.get('STRATA_IQ_MT_MIN', 'unset')}")
        if c.get("sampling") != STANDARD:
            bad.append(f"{n}: sampling {c.get('sampling')}")
        if "strata_tune" in (c.get("sampling") or {}):
            bad.append(f"{n}: a strata_tune in the sampling")
        if c.get("port") != 8081 or c.get("host") != "127.0.0.1":
            bad.append(f"{n}: {c.get('host')}:{c.get('port')} (want 127.0.0.1:8081)")
        if c.get("exe") != str(EXE):
            bad.append(f"{n}: exe {c.get('exe')} (want {EXE})")
        if c.get("server") != str(SRV):
            bad.append(f"{n}: server {c.get('server')} (want {SRV})")
        if c.get("log") != logname(log_dir, n) or Path(c.get("log", "")).name in SERVED_LOGS:
            bad.append(f"{n}: log {c.get('log')}")
        if e.get("STRATA_ROUTE_TAIL_SKIP") != "0" or len([x for x in e.get("CUDA_VISIBLE_DEVICES", "").split(",") if x]) != 2:
            bad.append(f"{n}: not the two-GPU form with STRATA_ROUTE_TAIL_SKIP=0")
    if "D" in cfgs:
        for what, p, drop in (("the switch gap's C2 arm B-dbg.json", C2_ARM, ()),
                              ("the confirmation's B.json minus STRATA_DECODE_TIMING", CONF_B, ("STRATA_DECODE_TIMING",))):
            try:
                ref = json.loads(p.read_text())
            except (OSError, ValueError) as e:
                bad.append(f"{what}: {e}")
                continue
            ref["env"] = {k: v for k, v in ref.get("env", {}).items() if k not in drop}
            d = sorted(k for k in set(strip(cfgs["D"])) | set(strip(ref)) if cfgs["D"].get(k) != ref.get(k))
            if d:
                bad.append(f"D is not {what} (differs in {d})")
    bad += [f"source: {x}" for x in source_problems()]
    if not no_sha:
        if not EXE.is_file() or sha(EXE, 12) != B_SHA:
            bad.append(f"{EXE} is not {B_SHA}")
        elif (EXE.parent / "SHA256").read_text()[:12] != B_SHA:
            bad.append(f"{EXE.parent}/SHA256 does not name {B_SHA}")
        else:
            data = EXE.read_bytes()
            miss = [w.decode().rstrip("\0") for w in BIN_WANT if w not in data]
            if miss:
                bad.append(f"{EXE} does not hold {miss}")
            if b"STRATA_DEBUG" in data:
                bad.append(f"{EXE} holds STRATA_DEBUG (it must stay server-side)")
    return bad


def cmd_check(a):
    bad = problems(a.outdir, a.gate_dir, getattr(a, "no_sha", False))
    br, c = build_commit()
    line = ("CONFIG CHECK OK: D = the gate's B.json (= the daily's test form now = C2's B-dbg arm) + STRATA_DEBUG=1; DP / DPS / "
            "DPX = D + --pcie-frac 0.40 [--suffix-draft 0 [--adapt-swaps 0 + STRATA_IQ_MT_MIN=1]]; no STRATA_DECODE_TIMING; "
            f"the names and their effects checked in the engine source ({br} {c[:12] if c else '?'})"
            + ("" if getattr(a, "no_sha", False) else f"; engine {B_SHA} holds the names")
            if not bad else "CONFIG CHECK FAILED: " + "; ".join(bad))
    print(line)
    gate(a, "FAIL" if bad else "PASS", line[:300])
    return 1 if bad else 0


def cmd_source(a):
    bad = source_problems()
    br, c = build_commit()
    print(f"SOURCE CHECK {'OK' if not bad else 'FAILED'} ({br} {c[:12] if c else '?'})" + ("" if not bad else ": " + "; ".join(bad)))
    return 1 if bad else 0


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    sp = ap.add_subparsers(dest="cmd", required=True)
    for name in ("make", "check"):
        p = sp.add_parser(name)
        p.add_argument("outdir")
        if name == "make":
            p.add_argument("--log-dir", required=True)
        p.add_argument("--gate-dir", default=str(GATE_CFG))
        p.add_argument("--no-sha", action="store_true")
        p.add_argument("--gate")
        p.add_argument("--gates")
    sp.add_parser("source")
    a = ap.parse_args()
    return {"make": cmd_make, "check": cmd_check, "source": cmd_source}[a.cmd](a)


if __name__ == "__main__":
    sys.exit(main())
