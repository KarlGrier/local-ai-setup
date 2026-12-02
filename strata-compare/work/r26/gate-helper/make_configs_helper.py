#!/usr/bin/env python3
"""make_configs_helper.py - the arm configs of THE HELPER GATE (Karl 11-20: "one short gap on the daily ... today's daily (full
helper), the helper limited to about half its slots, and no helper at all (main card and CPU only)"; the driver
work/r26/gate-helper/gap-gatehelper.sh, the rules gatehelper_rules.py). Written 2026-11-20 at the desk, NOT RUN on a gap (only
`make` / `check` into scratch/ and the rules' selftest ran). The base recipe is gate 2B's arm B, copied (work/r25/gate-0216s2b/
make_configs0216s2b.py recipe("B"): configs/P028x.json's TEST FORM - switch_rules.py test_form: no --vision, no vision /
fallback / model_not_running key - plus the decode instrumentation INSTR). The configs are written AT RUN TIME into the gate's
own folder (results/r26/gate-helper/configs/), never into configs/; configs/P028x.json is only read.

  make OUTDIR --log-dir DIR [--no-sha] [--gate G --gates F]   the three configs + manifest.json, then check
  check OUTDIR [--no-sha] [--gate G --gates F]                every config = its recipe recomputed now, THE ONLY CHANGES

THE ARMS (all on engine-r23afetch 153ce47d3ef0 with strata-r22p028x's server, measurement only, nothing switches):
  H    the daily exactly as served (2B's B): --expert-cache auto --vram-reserve-mib 713 --expert-cache-device1 3300, both cards
  HH   H with --expert-cache-device1 1650 (about half the helper's slots) - the one change
  H0   H with CUDA_VISIBLE_DEVICES = the RTX 5080's UUID only and --expert-cache-device1 (with its value) removed - the two
       changes. Nothing else assumes the second card in the daily's source (r23-adaptfetch f381bfdf, read 11-20):
       the helper exists only through --expert-cache-device1 (generate.cpp: remote_dev / expert_cache_remote; no --layer-split,
       --peer-device or --pipeline-windows in the config, so no other second-card path is armed); STRATA_ADAPT_FETCH=2 and
       STRATA_DISJOINT_ADAPT=1 ask the helper through RemoteExperts::holds (expert_source.cpp helper_holds,
       generate.cpp:7683), which with no helper is always false - they then act exactly as on one card, so they STAY (removing
       them would change the main card's own fetch admissions and tier, not the helper); STRATA_SIDE_MIXER, STRATA_GR_FORK,
       STRATA_QSA_SPLIT_ATTN, STRATA_HC_UPMIX, STRATA_MMVQ_IL_ROWS act on the main card (verify.cpp / fused_gr.cu / per-class
       rows) and STAY; the PCIe share is the engine's own probe (no --pcie-frac in P028x: "PCIe probe ... -> pcie_frac 0.55")
       and STAYS; --expert-cache auto and --vram-reserve-mib 713 STAY (the main card's cache budget: the driver reports the
       resolved slots of every start).

CHECKS (`check`; every one must hold, else CONFIG CHECK FAILED and the gate does not open):
  - configs/P028x.json's sha256 at `make` = now (manifest.json); every config = its recipe recomputed now (key by key);
  - H = 2B's B recipe: P028x's test form + INSTR, its own log in --log-dir; exe engine-r23afetch/strata, server
    strata-r22p028x/serve/server.py; the standard sampling; STRATA_ADAPT_FETCH=2 (no other fetch key); INSTR exactly;
  - HH = H apart from the log, the comment and --expert-cache-device1 1650 (one occurrence);
  - H0 = H apart from the log, the comment, CUDA_VISIBLE_DEVICES = the 5080's UUID alone and no --expert-cache-device1;
  - every arm: --expert-cache auto and --vram-reserve-mib 713 (one occurrence each, as the daily's);
  - unless --no-sha: engine-r23afetch/strata = 153ce47d3ef0 = its SHA256 file.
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
CFG_B = WS / "configs/P028x.json"
SWR = WS / "work/r23/switch-gap/switch_rules.py"
EAF = WS / "engine-r23afetch/strata"
SRV28 = WS / "strata-r22p028x/serve/server.py"
B_SHA = "153ce47d3ef0"
GPU_5080 = "GPU-UUID-RTX5080"
GPU_4060TI = "GPU-UUID-RTX4060TI"
INSTR = {"STRATA_DEBUG": "1", "STRATA_DECODE_TIMING": "1", "STRATA_SPEC_DEPTH": "1"}   # (2B's)
STANDARD = {"temperature": 1.0, "top_p": 0.95, "top_k": 20, "min_p": 0.05}
HALF = "1650"
FULL = "3300"
NAMES = ("H", "HH", "H0")
DEV1 = "--expert-cache-device1"
COMMENTS = {
    "H": "the daily as served (configs/P028x.json's test form on engine-r23afetch, gate 2B's arm B) + the decode instrumentation",
    "HH": "H with --expert-cache-device1 1650 (the helper limited to about half its slots)",
    "H0": "H with no helper: CUDA_VISIBLE_DEVICES = the RTX 5080 alone, --expert-cache-device1 removed (main card and CPU only)",
}
_M = {}


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def swr():
    if "swr" not in _M:
        _M["swr"] = load("switch_rules_ghelp", SWR)
    return _M["swr"]


def sha(p, n=None):
    h = hashlib.sha256(Path(p).read_bytes()).hexdigest()
    return h[:n] if n else h


def gate(a, status, detail):
    if getattr(a, "gates", None) and getattr(a, "gate", None):
        with open(a.gates, "a") as f:
            f.write(f"{a.gate} {status} {detail}\n")


def logname(log_dir, n):
    return str(Path(log_dir) / f"engine-ghelper-{n}.log")


def arg_of(c, k):
    a = [str(x) for x in c.get("args", [])]
    return [a[i + 1] if i + 1 < len(a) else None for i, x in enumerate(a) if x == k]


def drop_arg(args, k):
    out, i = [], 0
    while i < len(args):
        if args[i] == k:
            i += 2
            continue
        out.append(args[i])
        i += 1
    return out


def set_arg(args, k, v):
    out = list(args)
    for i, x in enumerate(out[:-1]):
        if x == k:
            out[i + 1] = v
    return out


def recipe(n, log_dir, src=CFG_B):
    c = swr().test_form(Path(src))   # (2B's B recipe, copied)
    c["env"] = dict(c["env"], **INSTR)
    if n == "HH":
        c["args"] = set_arg([str(x) for x in c["args"]], DEV1, HALF)
    elif n == "H0":
        c["args"] = drop_arg([str(x) for x in c["args"]], DEV1)
        c["env"] = dict(c["env"], CUDA_VISIBLE_DEVICES=GPU_5080)
    c["log"] = logname(log_dir, n)
    c["_comment"] = (f"r26 helper gate (work/r26/gate-helper/make_configs_helper.py): arm {n} = {COMMENTS[n]}. "
                     "Measurement only, never served.")
    return c


def cmd_make(a):
    out = Path(a.outdir)
    out.mkdir(parents=True, exist_ok=True)
    for n in NAMES:
        (out / f"{n}.json").write_text(json.dumps(recipe(n, a.log_dir), indent=1) + "\n")
    man = {"log_dir": str(a.log_dir), "made": list(NAMES), "_shas": {"P028x.json": sha(CFG_B)}}
    (out / "manifest.json").write_text(json.dumps(man, indent=1) + "\n")
    print(f"gate configs in {out}: {', '.join(NAMES)} (from {CFG_B})")
    return cmd_check(a)


def diff_keys(x, y, allowed):
    return sorted(k for k in set(x) | set(y) if k not in allowed and x.get(k) != y.get(k))


def problems(out, no_sha=False):
    bad = []
    try:
        man = json.loads((Path(out) / "manifest.json").read_text())
    except (OSError, ValueError):
        return ["manifest.json missing"]
    log_dir = man.get("log_dir")
    if sha(CFG_B) != man.get("_shas", {}).get("P028x.json"):
        return ["configs/P028x.json changed since the configs were made"]
    cfgs = {}
    for n in NAMES:
        p = Path(out) / f"{n}.json"
        if not p.exists():
            bad.append(f"{n}: config missing")
            continue
        cfgs[n] = json.loads(p.read_text())
        want = recipe(n, log_dir)
        d = sorted(k for k in set(cfgs[n]) | set(want) if k != "_comment" and cfgs[n].get(k) != want.get(k))
        if d:
            bad.append(f"{n}: differs from its recipe now in {d}")
    if bad:
        return bad
    h, hh, h0 = cfgs["H"], cfgs["HH"], cfgs["H0"]
    daily = json.loads(CFG_B.read_text())
    if h.get("exe") != str(EAF) or h.get("server") != str(SRV28):
        bad.append(f"H is not the daily's engine / server ({h.get('exe')}, {h.get('server')})")
    if h.get("exe") != daily.get("exe") or h.get("server") != daily.get("server"):
        bad.append("H's exe / server are not configs/P028x.json's")
    if [str(x) for x in h["args"]] != [x for x in (str(y) for y in daily["args"]) if x != "--vision"]:
        bad.append("H's args are not the daily's (without --vision)")
    if {k: v for k, v in h["env"].items() if k not in INSTR} != daily["env"]:
        bad.append("H's env is not the daily's (apart from INSTR)")
    if h["env"].get("CUDA_VISIBLE_DEVICES") != f"{GPU_5080},{GPU_4060TI}":
        bad.append(f"H: CUDA_VISIBLE_DEVICES {h['env'].get('CUDA_VISIBLE_DEVICES')} (want the 5080 and the 4060 Ti)")
    if arg_of(h, DEV1) != [FULL]:
        bad.append(f"H: {DEV1} {arg_of(h, DEV1)} (want ['{FULL}'])")
    # HH: the one change
    if diff_keys(hh, h, {"log", "_comment", "args"}):
        bad.append(f"HH differs from H beyond the log / comment / args in {diff_keys(hh, h, {'log', '_comment', 'args'})}")
    if [str(x) for x in hh["args"]] != set_arg([str(x) for x in h["args"]], DEV1, HALF) or arg_of(hh, DEV1) != [HALF]:
        bad.append(f"HH's args are not H's with {DEV1} {HALF}")
    # H0: the two changes
    if diff_keys(h0, h, {"log", "_comment", "args", "env"}):
        bad.append(f"H0 differs from H beyond the log / comment / args / env in {diff_keys(h0, h, {'log', '_comment', 'args', 'env'})}")
    if [str(x) for x in h0["args"]] != drop_arg([str(x) for x in h["args"]], DEV1) or arg_of(h0, DEV1):
        bad.append(f"H0's args are not H's without {DEV1}")
    de = diff_keys(h0["env"], h["env"], {"CUDA_VISIBLE_DEVICES"})
    if de:
        bad.append(f"H0's env differs from H's beyond CUDA_VISIBLE_DEVICES in {de}")
    if h0["env"].get("CUDA_VISIBLE_DEVICES") != GPU_5080:
        bad.append(f"H0: CUDA_VISIBLE_DEVICES {h0['env'].get('CUDA_VISIBLE_DEVICES')} (want the 5080's UUID alone)")
    for n, c in cfgs.items():
        e = c.get("env", {})
        if c.get("sampling") != STANDARD:
            bad.append(f"{n}: sampling {c.get('sampling')}")
        fk = {k: v for k, v in e.items() if k.startswith("STRATA_ADAPT_FETCH") or k == "STRATA_ADAPT_CHECKRES"}
        if fk != {"STRATA_ADAPT_FETCH": "2"}:
            bad.append(f"{n}: fetch keys {fk} (want STRATA_ADAPT_FETCH=2 only)")
        if {k: e.get(k) for k in INSTR} != INSTR:
            bad.append(f"{n}: instrumentation keys {({k: e.get(k) for k in INSTR})}")
        if arg_of(c, "--expert-cache") != ["auto"] or arg_of(c, "--vram-reserve-mib") != ["713"]:
            bad.append(f"{n}: --expert-cache {arg_of(c, '--expert-cache')} / --vram-reserve-mib {arg_of(c, '--vram-reserve-mib')} "
                       "(want auto / 713, the daily's)")
        if "--vision" in [str(x) for x in c.get("args", [])] or "vision" in c or "fallback" in c:
            bad.append(f"{n}: not the test form (vision / fallback)")
        if c.get("log") != logname(log_dir, n):
            bad.append(f"{n}: log {c.get('log')}")
    if not no_sha:
        sf = EAF.parent / "SHA256"
        if not EAF.is_file() or sha(EAF, 12) != B_SHA or not sf.is_file() or sf.read_text()[:12] != B_SHA:
            bad.append(f"{EAF} missing or not the daily's binary {B_SHA} (its SHA256 file)")
    return bad


def cmd_check(a):
    bad = problems(Path(a.outdir), getattr(a, "no_sha", False))
    line = ("CONFIG CHECK OK: H = P028x's test form + INSTR (the daily, gate 2B's B); HH = H with --expert-cache-device1 1650; "
            "H0 = H with CUDA_VISIBLE_DEVICES = the 5080 alone and no --expert-cache-device1; all on engine-r23afetch with "
            "--expert-cache auto, --vram-reserve-mib 713, STRATA_ADAPT_FETCH=2"
            + ("" if getattr(a, "no_sha", False) else "; the engine = 153ce47d3ef0 = its SHA256 file")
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
    q = sp.add_parser("check")
    q.add_argument("outdir")
    for x in (p, q):
        x.add_argument("--no-sha", action="store_true")
        x.add_argument("--gate")
        x.add_argument("--gates")
    a = ap.parse_args()
    return cmd_make(a) if a.cmd == "make" else cmd_check(a)


if __name__ == "__main__":
    sys.exit(main())
