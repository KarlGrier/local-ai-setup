#!/usr/bin/env python3
"""shape_rules0217.py - the rules and helper of GATE 2C-SHAPES ON v0.2.17: THE QWEN4 SHAPE CHECKS (the last correctness item
before the switch; the port replaces r23-port0213 as the Qwen4 base). Written 2026-11-23 at the desk by
work/r26/gate-0217sh/scratch/make_gate0217sh.py from the reviewed work/r25/gate-0216s2s/shape_rules0216.py (v0.2.16's 2C-shapes, run
11-20: FAIL at q4_mid / q4_big on prefill_fused_iq_test_q2n, which stock v0.2.16 fails alike, and q4_deep NOT DECIDED by a
deadline cut - results/r25/GATE-2C-SHAPES-RESULT-1120.md), every change counted there, NOT RUN on gate data (only its selftest
and the prep's CPU steps). Retargeted to r26-port0217 (strata-r26p0217, 39 commits on v0.2.17, engine-r26p0217s2's HEAD); the
smoke config derived from P3 (results/r26/port0217/r26-port0217-p3.json, the port's served config: STRATA_GR_FORK=1,
STRATA_POOL_DEP=1, STRATA_PREFILL_V2=1, the GDN pins 0 / 0); ADDED: THE q2n RULE (Karl 11-20: "confirm it on stock v0.2.16
(and on v0.2.17 once rebased)") - a FAIL of prefill_fused_iq_test_q2n at a q4 row counts as upstream's ONLY if stock v0.2.17
fails it identically in the same gap; each parity row's own minimum (the deadline cut fixed); qsa_rows_bench never selected.
The window rule is gate 2B's, VERBATIM (window_ok: Karl's workwin.py may-start AND the whole run inside 07:00-18:00 of a
weekday; its two named overrides, KARL_NIGHT_1119 / KARL_EVENING_1120, are expired). NOTHING SWITCHES: 8080 stays the daily.

Used by work/r26/gate-0217sh/shape_prep0217.sh (the desk prep, under work/r23/nogap-run.sh), gap-shape0217.sh (the gap).
Run as `.venv/bin/python -I -B shape_rules0217.py CMD ...`. Reads the port tree (strata-r26p0217) read-only: terminal/tools/
q4geo_synth.py's own plan functions (sizes), terminal/strata_control/setup_config.py's neutral expert profile writer, `ctest
--show-only=json-v1` (a listing; nothing runs). It never starts an engine, a server or a GPU program.

THE ROWS: flash_next (the reference row: build-flash_next, the default shape) and q4_mid / q4_big / q4_deep (upstream's synthetic
shapes, engine/include/strata/core/geometries/): per q4 row a FULL-SHAPE build (build-<shape>: strata + GEO_TESTS) and a 4-LAYER
build from the prep's header (build-<shape>-4l: strata + patch_guard_test; its engine copy engine-r26p0217-<shape>-4l runs the
smoke on the 4-layer synthetic file models/q4geo/<shape>-4l.gguf). Seven builds, made one at a time by the prep.

THE RULE per row (every part REQUIRED; a step left out by a start gate or the deadline makes the row NOT DECIDED, never PASS):
  builds     the row's build record(s) say "build rc 0" at HEAD (geo-<row>.txt; q4 rows also geofile-<row>-4l.txt)
  parity     every registered ctest entry whose program is in GEO_TESTS, plus prefill_fused_iq_test --edge --no-timing,
             qsa_prompt_attn_parity and patch_guard_test (GPUs hidden) run directly: PASS or SKIP (rc 77) each. A FAIL or a
             NOT RUN fails the row - EXCEPT the known upstream test failure at the q4 rows only: gguf_geometry_test (its fixture
             is Flash-Next's: it refuses for the wrong key at another shape; r23 11-09, ISSUE-DRAFT-geometry-tests-1109.md, and
             unchanged in v0.2.17). At flash_next it must pass. A known failure that passes now is INFO (take it off the list).
             THE q2n RULE (Karl 11-20; the coordinator 11-23): at a q4 row, a FAIL of prefill_fused_iq_test_q2n counts as UPSTREAM'S
             (excused, named) ONLY if stock v0.2.17 fails it IDENTICALLY IN THE SAME GAP: right after the row's parity programs
             the gap runs the q2n entry again on the port's build and on stock's (strata-v0217stock/build-<shape>, stock v0.2.17
             at the shape, prefill_fused_iq_test only), each `ctest -R '^prefill_fused_iq_test_q2n$' --output-on-failure`;
             IDENTICAL = both FAIL and THREE outputs - the gate run's (its junit.xml system-out), the port's re-run and stock's -
             are the same line for line, ONLY the timings masked (a number before "ms", after "min", a "(N.NNx)" speed ratio;
             blank lines and runs of spaces aside): the failure line, the accuracy lines (rel RMS / worst), the rows per expert and
             the output bits hash all equal (on v0.2.16 the port's q4_mid output and stock's were, results/r25/gate-0216fk/q2n).
             Stock PASSES, fails DIFFERENTLY (any other line), the port's re-run passes or differs from the gate run -> the FAIL
             stays the port's; the stock run or the port's re-run did not run / was cut (q2n-cut.txt), or the gate run's output is
             not in its junit -> the row is NOT DECIDED (named). The pair only judges a gate-run FAIL: when the gate run passes
             q2n the pair is information. At flash_next q2n is an entry like the others (it must pass; no stock build there).
             qsa_rows_bench is NEVER run (Karl 11-18: no run without a bounds fix): it is no GEO program, the ctest listing
             drops any entry naming it, the build script refuses it as a target and every ctest call adds -E qsa_rows_bench.
  smoke      (q4 rows) the CLI probe's patch guard lines AS EXPECTED for the shape (gr_fork OFF with "built for Flash-Next's
             2560 / 4 / 320 only" at q4_mid / q4_big, on at q4_deep; prefill_v2 on where kV2Shape holds and the experts have
             IQ4_NL down; the other five on); one served start whose engine env = the config's (ENV CHECK OK); ONE chat request
             answered (completion tokens, finish stop / length); no fatal / stall / restart / non-finite line; STRATA_MANIFEST's
             gdn_tc / gdn_convl2 = P3's pins 0 / 0. (--no-ple start: INFO only, when the PLE-on start did not come up.)
  row        PASS = all of the above; FAIL = any of them failed (named); NOT DECIDED = a part not run (deadline, a foreign GPU
             user, the swap rule, the 12 GB floor, a time limit, a kernel stop, the priority rule) - and (review 11-20, SHOULD 1) a
             run CUT BY THE DEADLINE: a ctest run, a direct program, the probe or the served start whose cap the deadline
             shortened (cap()) and that ended rc 124 / 137. The probe or the served start: cut_STEP FAIL, the step left out.
             A PARITY cut (re-review 11-20) does NOT drop the step: every entry that FINISHED is judged, and only the NOT RUN
             entries and the cut program (a direct program named in cut.txt; for a ctest cut the entry that had started
             without a result line) are excused - another FAIL makes the row FAIL; with none, the row is NOT DECIDED. At its
             full cap a timeout stays a FAIL (r23's rule). (v0.2.17, the deadline cut fixed) A parity row starts only when ITS
             OWN minimum fits before the deadline (flash_next 12, q4_mid 19, q4_big 26, q4_deep 19 min: its v0.2.16 run - ctest,
             the direct programs - + the q2n pair, + ~15 %; q4_deep's direct prefill_fused_iq_test --edge was cut at 60 s on
             v0.2.16, so its full 600-s cap is counted), so a row is not begun only to be cut; the deadline is 80 min.
THE RESULT (verdict.txt: line 1 + one line a row + NOTHING SWITCHES): "2C-SHAPES FAIL (rows)" if a row failed, else "2C-SHAPES
NOT DECIDED (rows / stopped)" if a row is not decided or the gap was stopped, else "2C-SHAPES PASS: flash_next, q4_mid, q4_big,
q4_deep". A measurement reported to Karl; it switches nothing.

  plan       the synthetic files' sizes from q4geo_synth.py's own layout + recipe + alignment (no file is written)
  disk       free space check: refuses (exit 1) when free - NEED would drop under the floor (150 GB)
  profile    a neutral expert profile for a synthetic file (setup's neutral_profile_if_other_shape, unchanged)
  cfg        the smoke config of one shape, derived from P3 (exe, model, pack, profile, no drafter, no picture reader, no
             fallback, no guard key, STRATA_MANIFEST); checked
  ctestlist  the registered ctest entries whose program is one of GEO_TESTS (r23's build-port0213.sh list) in a build, never
             qsa_rows_bench; --require NAME: that entry must be among the build's (the stock builds' q2n)
  q2n        a q4 row's q2n pair (the port's re-run and stock's, q2n-port.log / q2n-stock.log) -> q2n.json: IDENTICAL or not
  parity     a build's ctest results (junit + log) and the direct runs -> PASS / SKIP (77) / FAIL per test, counts
  envcheck   the running engine (by its exe) has the config's env exactly
  chat       one chat request (T 1.0 / top-p 0.95 / top-k 20 / min-p 0.05, presence 0): completion tokens and a normal finish
  guards     the patch guard lines of a CLI probe, against what the shape should give
  manifest   STRATA_MANIFEST's gdn_tc / gdn_convl2 and its prefill paths
  record     the prep's READY.json: what the prep made (files, sizes, sha256, heads)
  verify     the gap's preflight: READY.json against the disk now (exit 1 + why on any difference)
  verdict    decision rows (per shape: builds, parity N pass / M skip / K fail, loads and answers yes/no) - r23's text
  decide     THE GATE'S DECISION (above) -> decision.txt / decision.json / verdict.txt / result-line.txt
  window     gate 2B's working-window rule (verbatim)
  rules      the rules text + the sha256 of every file the gap runs, frozen into rules.txt before the gap opens
  sizes      cleanup: the engine copies' and build directories' sizes and the keep/delete rule
  selftest   the parsers, the config derivation, the window rule and the decision on fixtures (writes only under the given folder)
"""
from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import json
import os
import re
import shutil
import struct
import subprocess
import sys
import time
import urllib.request
from pathlib import Path

WS = Path("/home/USER/ai-speed-testing/strata-compare")
TREE = WS / "strata-r26p0217"
BRANCH = "r26-port0217"
NCOMMITS = 39
TOOLS = TREE / "terminal/tools"          # (v0.2.17 layout: the tools and strata_control under terminal/)
CONTROL = TREE / "terminal"
GEOM_DIR = TREE / "engine/include/strata/core/geometries"
SG = WS / "work/r26/gate-0217sh"
PREP = WS / "results/r26/gate-0217sh-prep"
E2 = WS / "engine-r26p0217s2"
MODELS = WS / "models/q4geo"
ISTA1 = WS / "models/ISTA-GSQ-RCO/IQ3_S/Qwen3.8-Flash-Next-GSQ-RCO-IQ3_S-00001-of-00002.gguf"
BASE_CFG = WS / "results/r26/port0217/r26-port0217-p3.json"   # P3 (the port's served config, Karl 11-21)
STOCK = WS / "strata-v0217stock"     # (the q2n confirmation: stock v0.2.17, a detached worktree)
STOCK_TAG = "v0.2.17"
Q2N = "prefill_fused_iq_test_q2n"
NEVER_RUN = ("qsa_rows_bench",)      # (Karl 11-18: no run without a bounds fix) never a GEO program, never selected
SHIPPED_PROFILE = WS / "strata-cstar18/data/expert-profile.bin"
SHAPES = ("q4_mid", "q4_big", "q4_deep")
LAYERS = 4
# see shape_prep.sh: IQ3_S gate/up (IQ4_XS in layer 0) + IQ4_NL down, two of the served file's pairs; SG_RECIPE=ud-q4k = upstream's mix
RECIPE = os.environ.get("SG_RECIPE", "fused-iq")
if RECIPE not in ("fused-iq", "ud-q4k"):
    raise SystemExit(f"SG_RECIPE={RECIPE}: fused-iq or ud-q4k only")
FLOOR_GB = 150
# build-port0213.sh's GEO_TESTS (the shape-following parity programs)
GEO_TESTS = ("gguf_geometry_test patch_guard_test prefill_fused_iq_test prefill_fused_moe_test native_dense_parity "
             "native_expert_parity native_grouped_parity gdn_parity gr_parity gr_multi_parity qsa_parity "
             "qsa_prompt_attn_parity router_top10_parity shared_expert_parity verify_parity spec_verify_parity").split()
UNREGISTERED = ("patch_guard_test", "qsa_prompt_attn_parity")   # built, no ctest entry: run directly by the gap
GUARDS = ("spec_exact", "side_mixer", "router_q8k", "qsa_split_attn", "gr_fork", "draft_cum", "prefill_v2")
FORK_TEXT = "the fork read is built for Flash-Next's 2560 / 4 / 320 only"
ROWS = ("flash_next",) + SHAPES
# (designed here, 11-20) upstream's known shape-test failure: allowed at the q4 rows only, never at the reference row
KNOWN_SHAPE_FAILS = {"gguf_geometry_test": "its fixture is Flash-Next's (embedding_length 2560, ...): at another compiled shape it "
                                           "refuses for the wrong key - upstream's test, unchanged in v0.2.17 (r23 11-09, "
                                           "results/r23/port-0213/ISSUE-DRAFT-geometry-tests-1109.md)"}
WORKWIN = WS / "work/r24/schedule/workwin.py"
GATE_TAG_RE = re.compile(r" \[g(?:7s|2s|2b|15) \d\d-\d\d \d\d:\d\d(?::\d\d)?\]$")
STOP_KEYS = ("kstop", "kfail")
LEFT_OUT = ("foreign_", "swap_", "mem_", "timeout_", "void_", "skip_", "cut_")   # (cut_: review 11-20, SHOULD 1 - the probe or the
# served start cut at a cap the deadline shortened (a FAIL gate: the step left out); a PARITY cut writes cut_parity_ROW INFO and is
# judged inside row_parity: the finished entries count, only the NOT RUN ones and the cut program are excused (re-review 11-20)
START_RE = re.compile(r"^\s*Start\s+\d+:\s+(\S+)\s*$")
FAIL_RE = re.compile(r"^(\S+) \((PASS|SKIP|FAIL|NOTRUN): ")


def say(*a):
    print(*a, flush=True)


def sha256(path: Path, full: bool = True) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 22), b""):
            h.update(chunk)
    return h.hexdigest()


def git(*a) -> str:
    return subprocess.run(["git", "-C", str(TREE), *a], capture_output=True, text=True, check=True).stdout.strip()


# ================================================================================================ the synthetic files
def synth_module():
    """q4geo_synth.py of the port tree, imported read-only (python -B: no bytecode is written there)."""
    sys.path.insert(0, str(TOOLS))
    import q4geo_synth as m      # noqa: E402
    return m


def small_ple_primes() -> list[int]:
    """--small-ple's 16 head sizes, as q4geo_synth.main() computes them."""
    primes, n = [], 100003
    while len(primes) < 16:
        if all(n % d for d in range(2, int(n ** 0.5) + 1)):
            primes.append(n)
        n += 2
    return primes


def plan_shape(m, shape: str, layers: int, recipe: str, vocab: int, small_ple: bool, overrides: dict | None = None) -> dict:
    """The byte count write_gguf() will produce for this shape: the same header (metadata + tensor infos, padded) and the
    same data layout (each tensor padded to DEFAULT_ALIGNMENT). The PLE table is written as a hole (seek + 1 byte), so
    its bytes are apparent, not allocated."""
    if small_ple:
        p = small_ple_primes()
        m.PLE_VOCAB[:] = p
        m.PLE_ROWS = sum(p)
    s = m.shape(shape, layers, **(overrides or {}))
    label = f"{shape}_{layers}l"
    w = m.metadata(s, vocab, f"synthetic {label} ({recipe})")
    plan = []
    for n, sh, role in m.all_tensors(s, vocab):
        layer = int(n.split(".")[1]) if n.startswith("blk.") else -1
        ty = m.recipe_type(recipe, role, layer, s)
        if not m.row_ok(ty, sh[0]):
            raise SystemExit(f"{shape}: {n} {sh}: row length not a multiple of {m.QTYPES[ty][1]} ({ty}) - the tool would refuse")
        plan.append((n, sh, role, ty))
    plan.sort(key=lambda x: 0 if "_exps.weight" in x[0] else 1)
    A = m.DEFAULT_ALIGNMENT
    body = 4 + 4 + 8 + 8
    for k, (t, v) in w.metadata.items():
        body += len(w._kv_bytes(k, t, v))
    for n, sh, role, ty in plan:
        body += 8 + len(n.encode()) + 4 + 8 * len(sh) + 4 + 8
    body += (-body) % A
    data = hole = experts = 0
    types: dict[str, int] = {}
    pairs = set()
    for n, sh, role, ty in plan:
        nb = m.tensor_bytes(ty, sh)
        data += nb + ((-nb) % A)
        types[ty] = types.get(ty, 0) + 1
        if role == "ple_table":
            hole += nb
        if "_exps.weight" in n:
            experts += nb
    for l in range(s["n_layers"]):
        gu = m.recipe_type(recipe, "gate", l, s)
        d = m.recipe_type(recipe, "down", l, s)
        pairs.add(f"{gu}/{d}")
    total = body + data
    return {"shape": shape, "layers": s["n_layers"], "label": label, "recipe": recipe, "vocab": vocab, "small_ple": small_ple,
            "tensors": len(plan), "bytes": total, "header_bytes": body, "ple_hole_bytes": hole, "allocated_bytes": total - hole,
            "expert_bytes": experts, "types": types, "expert_pairs": sorted(pairs),
            "n_embd": s["n_embd"], "hc": s["hc"], "hc_lr": s["hc_lr"], "n_ff": s["n_ff"], "n_expert": s["n_expert"],
            "n_head": s["n_head"], "n_head_kv": s["n_head_kv"]}


def vocab_from(tok: str | None, default: int) -> tuple[int, object]:
    if not tok:
        return default, None
    sys.path.insert(0, str(TOOLS))
    from gguf_reader import GGUFFile   # noqa: E402
    g = GGUFFile(Path(tok))
    return len(g.metadata["tokenizer.ggml.tokens"]), g


def cmd_plan(a):
    m = synth_module()
    vocab, tok = vocab_from(a.tokenizer_from, a.vocab)
    m.TOKENIZER_FROM = tok          # the tokenizer.* keys of the real file go into the header (its size)
    rows = [plan_shape(m, s, a.layers, a.recipe, vocab, a.small_ple) for s in a.shapes.split(",")]
    for r in rows:
        say(f"plan {r['label']}: {r['tensors']} tensors, {r['bytes'] / 1e9:.2f} GB ({r['bytes']} bytes; PLE hole "
            f"{r['ple_hole_bytes'] / 1e9:.2f} GB, allocated ~{r['allocated_bytes'] / 1e9:.2f} GB, experts {r['expert_bytes'] / 1e9:.2f} GB); "
            f"vocab {r['vocab']}, recipe {r['recipe']}, pairs {' '.join(r['expert_pairs'])}; types {r['types']}")
    tot = sum(r["allocated_bytes"] for r in rows)
    say(f"plan total: {tot / 1e9:.2f} GB allocated ({sum(r['bytes'] for r in rows) / 1e9:.2f} GB apparent)")
    if a.json:
        Path(a.json).write_text(json.dumps(rows, indent=1) + "\n")
    return 0


def free_gb(path: Path) -> float:
    st = os.statvfs(path)
    return st.f_bavail * st.f_frsize / 1e9


def cmd_disk(a):
    free = free_gb(Path(a.path))
    after = free - a.need_gb
    ok = after >= a.floor
    say(f"disk {a.path}: {free:.1f} GB free, {a.need_gb:.1f} GB to write -> {after:.1f} GB after "
        f"({'OK' if ok else 'REFUSED'}: floor {a.floor} GB)")
    return 0 if ok else 1


def cmd_profile(a):
    """setup's own rule (strata_control/setup_config.py neutral_profile_if_other_shape): a profile of another shape is
    refused by the engine, so a file of another shape gets every (layer, expert) pair once, interleaved, in its pack."""
    sys.path.insert(0, str(TOOLS))
    sys.path.insert(0, str(CONTROL))
    from gguf_reader import GGUFFile                    # noqa: E402
    from strata_control.setup_config import neutral_profile_if_other_shape   # noqa: E402
    out = neutral_profile_if_other_shape(Path(a.shipped), Path(a.gguf), Path(a.pack), GGUFFile, say=lambda s: say(s.strip()))
    out = Path(out)
    if out.resolve() == Path(a.shipped).resolve():
        say(f"PROFILE FAIL: the shipped profile fits {a.gguf}'s shape?! (expected another shape)")
        return 1
    b = out.read_bytes()[:24]
    ver, nl, ne, slots, n = struct.unpack_from("<5I", b, 4)
    say(f"profile {out}: {b[:4].decode()} v{ver}, {nl} layers x {ne} experts, {n} pairs")
    return 0


# ================================================================================================ the smoke config
def _val(args: list, flag: str):
    return args[args.index(flag) + 1] if flag in args else None


def derive_cfg(base: dict, shape: str, exe: str, gguf: str, pack: str, profile: str, log: str, cwd: str, manifest: str,
               no_ple: bool = False) -> dict:
    c = json.loads(json.dumps(base))
    args = [str(x) for x in c["args"]]

    def setv(flag, val):
        if flag not in args:
            raise SystemExit(f"cfg: {flag} not in the base config's args")
        args[args.index(flag) + 1] = val

    def drop(flag, nval):
        while flag in args:
            i = args.index(flag)
            del args[i:i + 1 + nval]
    setv("--pack", pack)
    setv("--native", gguf)
    setv("--expert-profile", profile)
    if no_ple:
        drop("--ple-gguf", 1)
        drop("--ple-inflight", 1)
        args.append("--no-ple")
    else:
        setv("--ple-gguf", gguf)              # one file: its own (small) PLE table, as setup writes it for one shard
    # (11-09 smoke fix: a native (IQ) pack needs --spec T with T >= 2 - the engine refused the derived config at every shape;
    # no MTP head at another shape, so the windows draft by lookup only: 2 rows, the smallest verify window)
    setv("--spec", "2")
    # (11-09 smoke fix 2: with 4 layers the 5080's cache took every expert and the helper GPU exited "CUDA1 experts: no
    # unclaimed experts remain"; half of the shape's expert pairs go to the 5080, the rest to the 4060 Ti's helper cache,
    # so the helper's kernels run at the new shape too - the parity programs run on device 0 only)
    sh = synth_module().shape(shape, LAYERS)
    setv("--expert-cache", str(sh["n_layers"] * sh["n_expert"] // 2))
    drop("--spec-min-p", 1)
    drop("--mtp", 1)
    drop("--vision", 0)                       # no picture reader for a synthetic model
    c["args"] = args
    c["exe"] = exe
    c["cwd"] = cwd
    c["tokenizer"] = str(Path(pack) / "tokenizer")
    c["model_name"] = f"q4geo-{shape}-{LAYERS}l"
    c["log"] = log
    c["port"] = 8081
    c["host"] = "127.0.0.1"
    c["drafting"] = "off"
    c["mtp"] = False
    c["fallback"] = None                      # never a Flash-Next fallback start inside the gap
    for k in ("vision", "model_not_running"):
        c.pop(k, None)
    c["env"] = dict(c["env"], STRATA_MANIFEST=manifest)
    for k in [k for k in c if k.startswith("_comment")]:
        c.pop(k)
    c["_comment"] = (f"r26 gate 2C-shapes on v0.2.17 (work/r26/gate-0217sh): {shape}, {LAYERS} layers, synthetic random weights - derived from "
                     f"P3 (results/r26/port0217/r26-port0217-p3.json) by shape_rules0217.py cfg{' (--no-ple)' if no_ple else ''}; "
                     "a test config, never served")
    return c


def cfg_problems(c: dict, base: dict, shape: str) -> list[str]:
    bad = []
    text = " ".join(str(x) for x in c["args"])
    for p in (str(ISTA1), str(ISTA1).replace("00001-of", "00002-of"), "/mtp/", "bringup/out/r20a/pack", str(SHIPPED_PROFILE)):
        if p in text:
            bad.append(f"a Flash-Next path is left in the args: {p}")
    if f"-{shape}-{LAYERS}l" not in c["exe"]:
        bad.append(f"exe {c['exe']} is not the {shape}-{LAYERS}l engine")
    if c.get("fallback") is not None or "vision" in c or "--vision" in c["args"]:
        bad.append("fallback / vision left in")
    if c.get("port") != 8081:
        bad.append("not the test port 8081")
    want_env = dict(base["env"], STRATA_MANIFEST=c["env"].get("STRATA_MANIFEST"))
    if c["env"] != want_env:
        bad.append("env differs from P3's beyond STRATA_MANIFEST")
    if c["env"].get("STRATA_GR_FORK") != "1" or c["env"].get("STRATA_PREFILL_V2") != "1" or c["env"].get("STRATA_POOL_DEP") != "1":
        bad.append("not P3's fork ON / v2 on / STRATA_POOL_DEP=1")
    for f in ("--mtp", "--spec-min-p"):
        if f in c["args"]:
            bad.append(f"{f} left in")
    if c["args"].count("--spec") != 1 or c["args"][c["args"].index("--spec") + 1] != "2":
        bad.append("--spec is not exactly 2 (a native pack needs T >= 2; no MTP head here)")
    return bad


def cmd_cfg(a):
    base = json.loads(Path(a.base).read_text())
    c = derive_cfg(base, a.shape, a.exe, a.gguf, a.pack, a.profile, a.log, a.cwd, a.manifest, a.no_ple)
    bad = cfg_problems(c, base, a.shape)
    Path(a.out).write_text(json.dumps(c, indent=1) + "\n")
    changed = [k for k in sorted(set(base) | set(c)) if base.get(k) != c.get(k)]
    say(f"cfg {a.shape}{' --no-ple' if a.no_ple else ''} -> {a.out}: changed {', '.join(changed)}; args "
        f"{len(base['args'])} -> {len(c['args'])}")
    if bad:
        say("CFG FAIL: " + "; ".join(bad))
        return 1
    say("CFG OK")
    return 0


# ================================================================================================ ctest
def ctest_json(build: str) -> dict:
    r = subprocess.run(["ctest", "--test-dir", build, "--show-only=json-v1"], capture_output=True, text=True, timeout=180)
    if r.returncode != 0:
        raise SystemExit(f"ctest --show-only failed in {build}: {r.stderr[-300:]}")
    return json.loads(r.stdout)


def geo_tests(j: dict) -> list[dict]:
    out = []
    for t in j.get("tests", []):
        cmd = t.get("command") or []
        prog = os.path.basename(cmd[0]) if cmd else ""
        if prog in GEO_TESTS and prog not in NEVER_RUN and not any(x in t["name"] for x in NEVER_RUN):
            props = {p["name"]: p["value"] for p in t.get("properties", [])}
            out.append({"name": t["name"], "program": prog, "args": cmd[1:], "env": props.get("ENVIRONMENT", []),
                        "timeout": props.get("TIMEOUT"), "skip_rc": props.get("SKIP_RETURN_CODE")})
    return out


def cmd_ctestlist(a):
    j = json.loads(Path(a.json_in).read_text()) if a.json_in else ctest_json(a.build)
    ts = geo_tests(j)
    names = [t["name"] for t in ts]
    if len(set(names)) != len(names):
        say("CTESTLIST FAIL: duplicate test names")
        return 1
    if any(x in n for n in names for x in NEVER_RUN):
        say("CTESTLIST FAIL: a never-run entry (qsa_rows_bench) is in the list")
        return 1
    if getattr(a, "require", None):   # (the stock builds of the q2n confirmation) only that entry is used there
        have = a.require in names
        if a.out and have:
            Path(a.out).write_text(a.require + "\n")
        say(f"ctestlist {a.build}: --require {a.require}: {'registered' if have else 'NOT REGISTERED'} ({len(names)} GEO entries)")
        return 0 if have else 1
    if a.out:
        Path(a.out).write_text("".join(n + "\n" for n in names))
    per: dict[str, int] = {}
    for t in ts:
        per[t["program"]] = per.get(t["program"], 0) + 1
    missing = [p for p in GEO_TESTS if p not in per and p not in UNREGISTERED]
    say(f"ctestlist {a.build}: {len(names)} registered entries of {len(per)} GEO programs "
        f"({', '.join(f'{k} {v}' for k, v in sorted(per.items()))}); direct (no entry): {', '.join(UNREGISTERED)}"
        + (f"; NO ENTRY for {', '.join(missing)}" if missing else ""))
    return 1 if (missing or not names) else 0


LOG_RE = re.compile(r"^\s*\d+/\d+\s+Test\s+#\d+:\s+(\S+)\s+\.*\s*(?:\*{3})?(.*?)\s+([\d.]+)\s+sec\s*$")


def parse_ctest_log(text: str) -> dict:
    res = {}
    for line in text.splitlines():
        mm = LOG_RE.match(line)
        if not mm:
            continue
        name, st, secs = mm.group(1), mm.group(2).strip(), mm.group(3)
        if st.startswith("Passed"):
            s = "PASS"
        elif st.startswith("Skipped"):
            s = "SKIP"
        elif st.startswith("Not Run") or st.startswith("Disabled"):
            s = "NOTRUN"
        else:
            s = "FAIL"
        res[name] = (s, f"{st} {secs} s")
    return res


def parse_junit(text: str) -> dict:
    import xml.etree.ElementTree as ET
    res = {}
    root = ET.fromstring(text)
    for tc in root.iter("testcase"):
        name, st, t = tc.get("name"), tc.get("status", ""), tc.get("time", "?")
        sk, fl = tc.find("skipped"), tc.find("failure")
        if st == "run" and fl is None:
            res[name] = ("PASS", f"{t} s")
        elif sk is not None or st in ("notrun", "disabled"):
            msg = (sk.get("message") if sk is not None else st) or st
            res[name] = ("SKIP" if ("SKIP_RETURN_CODE" in msg or "SKIP_REGULAR" in msg or "Skipped" in msg) else "NOTRUN",
                         f"{msg} {t} s")
        else:
            res[name] = ("FAIL", f"{(fl.get('message') if fl is not None else st) or st} {t} s")
    return res


def cmd_parity(a):
    d = Path(a.dir)
    names = [n for n in (Path(a.names).read_text().split() if a.names and Path(a.names).exists() else [])]
    log = (d / "ctest.log").read_text(errors="replace") if (d / "ctest.log").exists() else ""
    jr = {}
    if (d / "junit.xml").exists():
        try:
            jr = parse_junit((d / "junit.xml").read_text(errors="replace"))
        except Exception as e:                      # noqa: BLE001 - a half-written file: the log decides
            say(f"(junit.xml unreadable: {e}; the log decides)")
    lr = parse_ctest_log(log)
    rows, notes = [], []
    for n in names or sorted(set(jr) | set(lr)):
        if n in jr:
            s, det = jr[n]
            if n in lr and lr[n][0] != s:
                notes.append(f"{n}: junit {s}, log {lr[n][0]}")
        elif n in lr:
            s, det = lr[n]
        else:
            s, det = "NOTRUN", "not reached (ctest stopped, or the deadline)"
        rows.append((n, s, det))
    if (d / "direct.txt").exists():
        for line in (d / "direct.txt").read_text().splitlines():
            p = line.split(None, 2)
            if len(p) >= 2:
                rows.append((p[0], p[1], p[2] if len(p) > 2 else ""))
    cnt = {k: sum(1 for r in rows if r[1] == k) for k in ("PASS", "SKIP", "FAIL", "NOTRUN")}
    k_fail = cnt["FAIL"] + cnt["NOTRUN"]
    with open(d / "results.txt", "w") as f:
        for n, s, det in rows:
            f.write(f"{n} {s} {det}\n")
        for x in notes:
            f.write(f"# note: {x}\n")
        f.write(f"# {a.label}: {cnt['PASS']} pass / {cnt['SKIP']} skip / {k_fail} fail"
                + (f" ({cnt['NOTRUN']} of them not run)" if cnt["NOTRUN"] else "") + f" of {len(rows)}\n")
    say(f"parity {a.label}: {cnt['PASS']} pass / {cnt['SKIP']} skip / {k_fail} fail of {len(rows)}"
        + (f" ({cnt['NOTRUN']} not run)" if cnt["NOTRUN"] else ""))
    for n, s, det in rows:
        if s in ("FAIL", "NOTRUN"):
            say(f"  {s} {n}: {det}")
    for x in notes:
        say(f"  (note) {x}")
    json.dump({"label": a.label, "pass": cnt["PASS"], "skip": cnt["SKIP"], "fail": k_fail, "notrun": cnt["NOTRUN"],
               "total": len(rows), "fails": [f"{n} ({s}: {det})" for n, s, det in rows if s in ("FAIL", "NOTRUN")]},
              open(d / "counts.json", "w"))
    return 0


# ================================================================================================ the q2n rule (v0.2.17)
Q2N_RES_RE = re.compile(r"Test\s+#\d+:\s+prefill_fused_iq_test_q2n\s+\.*\s*(?:\*{3})?(\S+)")


def q2n_mask(lines) -> list:
    """the comparable form of the q2n program's output lines: blank lines dropped, whitespace runs one space, and ONLY the
    timings masked (a number before "ms", a number after "min", a "(N.NNx)" speed ratio); every other character compared"""
    out = []
    for l in lines:
        s = l.strip()
        if not s:
            continue
        s = re.sub(r"\d+(\.\d+)?\s*ms\b", "# ms", s)
        s = re.sub(r"\bmin\s+\d+(\.\d+)?", "min #", s)
        s = re.sub(r"\(\d+(\.\d+)?x\)", "(#x)", s)
        out.append(re.sub(r"\s+", " ", s))
    return out


def q2n_run(text: str) -> tuple[str, list]:
    """(PASS / FAIL / NOTRUN, the comparable output lines) of one `ctest -R '^prefill_fused_iq_test_q2n$' --output-on-failure`
    log: the result word of its line and the test's own output after it (up to ctest's summary line)"""
    lines = text.splitlines()
    st, at = "NOTRUN", None
    for i, l in enumerate(lines):
        m = Q2N_RES_RE.search(l)
        if m:
            w = m.group(1)
            st = "PASS" if w.startswith("Passed") else "NOTRUN" if w.startswith(("Not", "Disabled", "Skipped")) else "FAIL"
            at = i
    body = []
    for l in (lines[at + 1:] if at is not None else []):
        if re.match(r"^\s*\d+% tests passed", l):
            break
        body.append(l)
    return st, q2n_mask(body)


def q2n_junit(d: Path):
    """the comparable output lines of the gate run's own q2n entry (the row's junit.xml system-out), or None"""
    import xml.etree.ElementTree as ET   # (as parse_junit)
    j = Path(d) / "junit.xml"
    if not j.exists():
        return None
    try:
        root = ET.parse(j).getroot()
    except ET.ParseError:
        return None
    for tc in root.iter("testcase"):
        if tc.get("name") == Q2N:
            so = tc.find("system-out")
            return q2n_mask((so.text or "").splitlines()) if so is not None and (so.text or "").strip() else None
    return None


def q2n_verdict(d: Path) -> tuple[str, str]:
    """(UPSTREAM / OURS / NOT-DECIDED, why) of a q4 row whose gate run FAILED prefill_fused_iq_test_q2n: UPSTREAM only if the
    port's re-run and stock v0.2.17's run in the same gap both FAIL and the three outputs (the gate run's junit, the re-run,
    stock's) are the same line for line, timings masked"""
    d = Path(d)
    pl, sl = d / "q2n-port.log", d / "q2n-stock.log"
    cut = [x for x in ((d / "q2n-cut.txt").read_text().splitlines() if (d / "q2n-cut.txt").exists() else []) if x.strip()]
    if cut:
        return "NOT-DECIDED", f"the q2n confirmation was cut by the deadline ({cut[0][:100]})"
    if not pl.exists() or not sl.exists():
        return "NOT-DECIDED", "the q2n confirmation did not run in this gap (no port re-run or no stock run)"
    ps, po = q2n_run(pl.read_text(errors="replace"))
    ss, so = q2n_run(sl.read_text(errors="replace"))
    if ps == "NOTRUN" or ss == "NOTRUN":
        return "NOT-DECIDED", f"the q2n confirmation did not run through (the port's re-run {ps}, stock {ss})"
    if ss == "PASS":
        return "OURS", "stock v0.2.17 PASSES prefill_fused_iq_test_q2n at this shape in this gap"
    if ps == "PASS":
        return "OURS", "the port's re-run PASSED (the gate run failed): not a stable failure to compare"
    jo = q2n_junit(d)
    if jo is None:
        return "NOT-DECIDED", "the gate run's q2n output is not in the row's junit.xml (nothing to compare)"
    if not po or po != so or jo != po:
        a, b = (jo, po) if jo != po else (po, so)
        la, lb = ("the gate run", "the re-run") if jo != po else ("port", "stock")
        i = next((k for k in range(max(len(a), len(b))) if k >= len(a) or k >= len(b) or a[k] != b[k]), 0)
        dif = (f"output line {i + 1} of {len(a)} / {len(b)}: {la}: {a[i] if i < len(a) else '(none)'} | "
               f"{lb}: {b[i] if i < len(b) else '(none)'}") if (a or b) else "no output to compare"
        return "OURS", (f"stock v0.2.17 fails it DIFFERENTLY at " if jo == po else "the gate run and the port's re-run differ at ") + dif[:400]
    first = next((x for x in po if "failed" in x), po[0])
    return "UPSTREAM", f"stock v0.2.17 fails it IDENTICALLY in this gap ({len(po)} output lines equal, timings masked): {first[:140]}"


def cmd_q2n(a):
    d = Path(a.dir)
    st, why = q2n_verdict(d)
    ps, po = q2n_run((d / "q2n-port.log").read_text(errors="replace")) if (d / "q2n-port.log").exists() else ("NOTRUN", [])
    ss, so = q2n_run((d / "q2n-stock.log").read_text(errors="replace")) if (d / "q2n-stock.log").exists() else ("NOTRUN", [])
    json.dump({"label": a.label, "verdict": st, "why": why, "port": ps, "stock": ss, "port_lines": po, "stock_lines": so,
               "gate_run_lines": q2n_junit(d)}, open(d / "q2n.json", "w"), indent=1)
    say(f"q2n {a.label}: the port's re-run {ps}, stock v0.2.17 {ss} -> {st} ({why[:200]})")
    return 0


# ================================================================================================ the smoke start
def proc_env(pid: str) -> tuple[dict, list]:
    env = {}
    raw = Path(f"/proc/{pid}/environ").read_bytes().split(b"\0")
    for kv in raw:
        if b"=" in kv:
            k, v = kv.split(b"=", 1)
            env[k.decode(errors="replace")] = v.decode(errors="replace")
    argv = [x.decode(errors="replace") for x in Path(f"/proc/{pid}/cmdline").read_bytes().split(b"\0") if x]
    return env, argv


def cmd_envcheck(a):
    cfg = json.loads(Path(a.config).read_text())
    want = cfg.get("env", {})
    exe = os.path.realpath(a.exe)
    procs = []
    for d in Path("/proc").iterdir():
        if d.name.isdigit():
            try:
                if os.readlink(d / "exe") == exe:
                    procs.append((d.name, *proc_env(d.name)))
            except OSError:
                continue
    lines, bad_all = [], []
    if not procs:
        lines.append(f"ENV CHECK FAILED: no running engine {exe}")
        bad_all.append("no engine")
    for pid, env, argv in procs:
        bad = [f"{k}={env.get(k, 'unset')} (want {v})" for k, v in want.items() if env.get(k) != v]
        extra = sorted(k for k in env if k.startswith("STRATA_") and k not in want)
        n = len([x for x in env.get("CUDA_VISIBLE_DEVICES", "").split(",") if x])
        if n != 2:
            bad.append(f"{n} GPU(s) in CUDA_VISIBLE_DEVICES (want 2)")
        for flag in ("--native", "--pack", "--ple-gguf", "--expert-profile"):
            if _val(cfg["args"], flag) != _val(argv, flag):
                bad.append(f"{flag} {_val(argv, flag)} (want {_val(cfg['args'], flag)})")
        lines.append(f"engine pid {pid}: {len(want)} config env keys checked, {n} GPU(s), --native {_val(argv, '--native')}"
                     + (f"; STRATA_ keys beside the config (INFO): {' '.join(extra)}" if extra else "")
                     + (f"; MISMATCH {', '.join(bad)}" if bad else ""))
        bad_all += bad
    lines.append("ENV CHECK OK" if not bad_all else "ENV CHECK FAILED")
    text = "\n".join(lines)
    say(text)
    if a.out:
        Path(a.out).write_text(text + "\n")
    return 0 if not bad_all else 1


def http_json(url: str, body: dict | None = None, timeout: float = 60):
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))   # 127.0.0.1 never through a proxy
    data = json.dumps(body).encode() if body is not None else None
    req = urllib.request.Request(url, data, {"Content-Type": "application/json"} if data else {})
    with opener.open(req, timeout=timeout) as r:
        return json.loads(r.read())


def judge_reply(reply: dict) -> list[str]:
    bad = []
    ch = (reply.get("choices") or [{}])[0]
    usage = reply.get("usage") or {}
    if not usage.get("completion_tokens"):
        bad.append("no completion tokens")
    if ch.get("finish_reason") not in ("length", "stop"):
        bad.append(f"finish_reason {ch.get('finish_reason')!r} (want length or stop)")
    if not isinstance(ch.get("message"), dict):
        bad.append("no message in the reply")
    return bad


def cmd_chat(a):
    t0 = time.time()
    rec = {"url": a.url}
    try:
        models = http_json(a.url + "/v1/models", timeout=30)
        mid = models["data"][0]["id"]
        body = {"model": mid, "messages": [{"role": "user", "content": "What is the capital of France?"}],
                "max_tokens": a.max_tokens, "temperature": 1.0, "top_p": 0.95, "top_k": 20, "min_p": 0.05,
                "presence_penalty": 0.0, "stream": False}
        rec["request"] = body
        reply = http_json(a.url + "/v1/chat/completions", body, timeout=a.timeout)
        rec["reply"] = reply
        bad = judge_reply(reply)
    except Exception as e:                           # noqa: BLE001
        bad = [f"the request failed: {type(e).__name__}: {e}"]
    rec["seconds"] = round(time.time() - t0, 2)
    rec["problems"] = bad
    Path(a.out).write_text(json.dumps(rec, indent=1) + "\n")
    r = rec.get("reply") or {}
    ch = (r.get("choices") or [{}])[0]
    say(f"chat: finish {ch.get('finish_reason')}, usage {r.get('usage')}, {rec['seconds']} s"
        + (f"; CHAT FAIL: {'; '.join(bad)}" if bad else "; CHAT OK"))
    return 0 if not bad else 1


def expected_guards(shape: str) -> dict:
    """What the guards should say for this shape's build (v0.2.13 port fixes A-C): gr_fork off, with the 'not built' reason,
    unless the compiled shape is Flash-Next's 2560 / 4 / 320; prefill_v2 on where kV2Shape holds and the experts have IQ4_NL down."""
    m = synth_module()
    s = m.shape(shape, LAYERS)
    fork = (s["n_embd"], s["hc"], s["hc_lr"]) == (2560, 4, 320)
    v2shape = (2 * s["n_ff"]) % 256 == 0 and s["n_embd"] % 256 == 0 and s["n_ff"] % 128 == 0
    v2types = any(m.recipe_type(RECIPE, "down", l, s) == "IQ4_NL" or m.recipe_type(RECIPE, "gate", l, s) == "IQ3_XXS"
                  for l in range(s["n_layers"]))
    return {"gr_fork_on": fork, "prefill_v2_on": v2shape and v2types, "kV2Shape": v2shape, "v2_types": v2types}


def judge_guards(text: str, exp: dict) -> tuple[list[str], list[str]]:
    """(record lines, unexpected lines)."""
    lines = [l.strip() for l in text.splitlines() if l.startswith("strata patch guard")]
    rec, bad = list(lines), []
    summ = next((l for l in lines if l.startswith("strata patch guards:")), None)
    if summ is None:
        return rec, ["no 'strata patch guards:' summary line (the probe did not reach the guards)"]
    mm = re.search(r"\[([^\]]*)\]", summ)
    state = {}
    for tok in (mm.group(1).split() if mm else []):
        state[tok.replace("(off)", "")] = "off" if tok.endswith("(off)") else "on"
    off_lines = {l.split()[3]: l for l in lines if " OFF (" in l}
    fork = state.get("gr_fork")
    if exp["gr_fork_on"]:
        if fork != "on":
            bad.append(f"gr_fork {fork} (want on: the fork is built for this shape): {off_lines.get('gr_fork', '')}")
    else:
        if fork != "off" or FORK_TEXT not in off_lines.get("gr_fork", ""):
            bad.append(f"gr_fork {fork} without the reason '{FORK_TEXT}' (want OFF with it)")
    v2 = state.get("prefill_v2")
    if exp["prefill_v2_on"] and v2 != "on":
        bad.append(f"prefill_v2 {v2} (want on: kV2Shape and IQ4_NL down): {off_lines.get('prefill_v2', '')}")
    if not exp["prefill_v2_on"] and v2 != "off":
        bad.append(f"prefill_v2 {v2} (want off: kV2Shape {exp['kV2Shape']}, v2 types {exp['v2_types']})")
    for g in GUARDS:
        if g in ("gr_fork", "prefill_v2"):
            continue
        if state.get(g) != "on":
            bad.append(f"{g} {state.get(g)} (want on): {off_lines.get(g, '')}")
    return rec, bad


def cmd_guards(a):
    text = Path(a.file).read_text(errors="replace") if Path(a.file).exists() else ""
    exp = expected_guards(a.shape)
    rec, bad = judge_guards(text, exp)
    out = [f"guards {a.shape}: expected gr_fork {'on' if exp['gr_fork_on'] else 'OFF (not built for this shape)'}, "
           f"prefill_v2 {'on' if exp['prefill_v2_on'] else 'off'} (kV2Shape {exp['kV2Shape']})"]
    out += [f"  {l}" for l in rec]
    out.append(f"GUARDS {'AS EXPECTED' if not bad else 'UNEXPECTED: ' + '; '.join(bad)}")
    say("\n".join(out))
    if a.out:
        Path(a.out).write_text("\n".join(out) + "\n")
    return 0 if not bad else 1


def cmd_manifest(a):
    p = Path(a.file)
    if not p.exists():
        say(f"MANIFEST MISSING: {p}")
        return 1
    d = json.loads(p.read_text())
    e = d.get("engine", {})
    tc, cv = e.get("gdn_tc"), e.get("gdn_convl2")
    out = [f"manifest {p.name}: stage {d.get('stage')}, gdn_tc {tc}, gdn_convl2 {cv} (P3 pins 0 / 0), engine "
           f"{e.get('engine')}, drafter {e.get('drafter')}, kv {e.get('kv_format')}"]
    for x in d.get("paths", []):
        if x.get("area") in ("prefill", "dense", "experts") or "v2" in x.get("name", "") or "gdn" in x.get("name", ""):
            out.append(f"  path {x.get('area')}/{x.get('name')}: {'selected' if x.get('selected') else 'declined'}"
                       + (f" - {x.get('reason')}" if x.get("reason") else "") + (f" ({x.get('detail')})" if x.get("detail") else ""))
    ok = tc == "0" and cv == "0"
    out.append("MANIFEST GDN PINS " + ("AS CONFIGURED (0 / 0)" if ok else f"NOT 0 / 0 ({tc} / {cv})"))
    say("\n".join(out))
    if a.out:
        Path(a.out).write_text("\n".join(out) + "\n")
    return 0 if ok else 1


# ================================================================================================ the prep record
def stock_head() -> str:
    return subprocess.run(["git", "-C", str(STOCK), "rev-parse", "HEAD"], capture_output=True, text=True).stdout.strip()


def engine_dir(shape: str) -> Path:
    return WS / f"engine-r26p0217-{shape}-{LAYERS}l"


def prep_paths(shape: str) -> dict:
    name = f"{shape}-{LAYERS}l"
    pack = MODELS / f"pack0217-{name}"   # (this tree's packer: iq_pack.py changed since r25)
    return {"gguf": MODELS / f"{name}.gguf", "pack": pack, "header": SG / "geo" / f"{shape}_{LAYERS}l.hpp",
            "engine": engine_dir(shape) / "strata", "build4l": TREE / f"build-{name}", "buildfull": TREE / f"build-{shape}",
            "profile": next(iter(sorted(pack.glob("expert-profile-*.bin"))), pack / "expert-profile-missing.bin")}


PACK_FILES = ("native_experts.txt", "index.txt", "dense.bin", "conversions.json", "tokenizer/vocab.json")


def cmd_record(a):
    head = git("rev-parse", "HEAD")
    rec = {"written": time.strftime("%F %T"), "branch": git("rev-parse", "--abbrev-ref", "HEAD"), "head": head,
           "tree": git("rev-parse", "HEAD^{tree}"), "recipe": RECIPE, "layers": LAYERS, "shapes": {},
           "stock": {"tree": str(STOCK), "tag": STOCK_TAG, "head": stock_head()}}
    bad = []
    for s in SHAPES:
        p = prep_paths(s)
        r = {}
        for k in ("gguf", "header", "engine", "profile"):
            f = p[k]
            if not f.exists():
                bad.append(f"{s}: {k} {f} missing")
                continue
            r[k] = {"path": str(f), "size": f.stat().st_size, "sha256": sha256(f)}
        r["pack"] = {}
        for pf in PACK_FILES:
            f = p["pack"] / pf
            if not f.exists():
                bad.append(f"{s}: pack file {f} missing")
                continue
            r["pack"][pf] = {"size": f.stat().st_size, "sha256": sha256(f)}
        src = engine_dir(s) / "SOURCE"
        r["engine_source"] = src.read_text().strip() if src.exists() else ""
        if head not in r["engine_source"]:
            bad.append(f"{s}: {src} does not name HEAD {head[:12]}")
        r["build4l"] = str(p["build4l"])
        r["buildfull"] = str(p["buildfull"])
        sp = STOCK / f"build-{s}" / "prefill_fused_iq_test"   # (the q2n confirmation)
        if sp.exists():
            r["stock_prog"] = {"path": str(sp), "size": sp.stat().st_size, "sha256": sha256(sp)}
        else:
            bad.append(f"{s}: the stock build's {sp} missing")
        rec["shapes"][s] = r
    Path(a.out).write_text(json.dumps(rec, indent=1) + "\n")
    say(f"record -> {a.out}: head {head[:12]}, {len(SHAPES)} shapes" + (f"; PROBLEMS: {'; '.join(bad)}" if bad else ""))
    return 1 if bad else 0


def cmd_verify(a):
    """The gap's preflight: the prep record against the disk now - every file there with its size and sha256, the tree on
    the branch at the recorded HEAD and clean, each engine's SOURCE naming HEAD and its SHA256 file matching."""
    rec = json.loads(Path(a.ready).read_text())
    bad = []
    try:
        head = git("rev-parse", "HEAD")
        br = git("rev-parse", "--abbrev-ref", "HEAD")
        dirty = git("status", "--porcelain", "--untracked-files=no")
    except subprocess.CalledProcessError as e:
        say(f"VERIFY FAIL: git: {e}")
        return 1
    if br != BRANCH:
        bad.append(f"the tree is on {br}, not {BRANCH}")
    if head != rec["head"]:
        bad.append(f"HEAD {head[:12]} is not the prep's {rec['head'][:12]}")
    if dirty:
        bad.append("the tree is dirty")
    if "stock" not in rec or stock_head() != rec["stock"].get("head") or stock_head() != git("rev-parse", f"{STOCK_TAG}^{{commit}}"):
        bad.append(f"the stock tree {STOCK} is not at the prep's {STOCK_TAG} commit")
    elif subprocess.run(["git", "-C", str(STOCK), "status", "--porcelain", "--untracked-files=no"], capture_output=True, text=True).stdout.strip():
        bad.append(f"the stock tree {STOCK} is dirty")
    for s, r in rec["shapes"].items():
        sp = r.get("stock_prog") or {}
        f_ = Path(sp.get("path", str(STOCK / f"build-{s}" / "prefill_fused_iq_test")))
        if not sp or not f_.exists() or f_.stat().st_size != sp["size"] or (not a.quick and sha256(f_) != sp["sha256"]):
            bad.append(f"{s}: the stock build's {f_} missing or changed")
        for k in ("gguf", "header", "engine", "profile"):
            f = Path(r[k]["path"])
            if not f.exists():
                bad.append(f"{s}: {f} missing")
            elif f.stat().st_size != r[k]["size"]:
                bad.append(f"{s}: {f} size changed")
            elif not a.quick and sha256(f) != r[k]["sha256"]:
                bad.append(f"{s}: {f} sha256 changed")
        for pf, v in r["pack"].items():
            f = Path(prep_paths(s)["pack"]) / pf
            if not f.exists() or f.stat().st_size != v["size"] or (not a.quick and sha256(f) != v["sha256"]):
                bad.append(f"{s}: pack file {f} missing or changed")
        e = engine_dir(s)
        shaf = e / "SHA256"
        if not shaf.exists() or shaf.read_text().split()[0] != r["engine"]["sha256"]:
            bad.append(f"{s}: {shaf} does not match the engine")
        src_text = (e / "SOURCE").read_text() if (e / "SOURCE").exists() else ""
        if head not in src_text:
            bad.append(f"{s}: {e}/SOURCE missing or does not name HEAD")
    for line in bad:
        say(f"  VERIFY: {line}")
    say("VERIFY " + ("OK" if not bad else f"FAIL ({len(bad)})") + f": prep record {a.ready} ({'size only' if a.quick else 'sha256'})")
    return 0 if not bad else 1


# ================================================================================================ the verdict
def kv_file(p: Path) -> dict:
    d = {}
    if p.exists():
        for line in p.read_text().splitlines():
            if "=" in line:
                k, v = line.split("=", 1)
                d[k.strip()] = v.strip()
    return d


def cmd_verdict(a):
    o = Path(a.outdir)
    rows, fails, info = [], [], []
    builds = kv_file(o / "builds.txt")
    for row in ("flash_next",) + SHAPES:
        c = o / "parity" / row / "counts.json"
        if c.exists():
            cj = json.loads(c.read_text())
            par = f"parity programs {cj['pass']} pass / {cj['skip']} skip / {cj['fail']} fail"
            fails += [f"{row}: {x}" for x in cj["fails"]]
        else:
            par = "parity programs NOT RUN"
        b = builds.get(row, "?")
        if row == "flash_next":
            rows.append(f"flash_next (reference): builds {b}, {par}")
            continue
        sm = kv_file(o / "smoke" / row / "smoke.txt")
        loads = sm.get("answers", "not run")
        why = sm.get("why", "")
        rows.append(f"{row}: builds {b}, {par}, loads and answers {loads}" + (f" ({why})" if why and loads != "yes" else ""))
        for k in ("guards", "manifest", "env", "nople"):
            if sm.get(k):
                info.append(f"{row} {k}: {sm[k]}")
        if loads != "yes":
            fails.append(f"{row}: smoke - {why or loads}")
    text = ["SHAPE GAP 11-09 (v0.2.13 port, information only: nothing switches, P028x stays served)", ""] + rows + [""]
    text += ["FAILS (each with its program):"] + ([f"  {x}" for x in fails] or ["  none"]) + [""]
    text += ["guards / manifest / env (from the smoke records):"] + ([f"  {x}" for x in info] or ["  -"])
    (o / "decision.txt").write_text("\n".join(text) + "\n")
    say("\n".join(rows))
    short = "; ".join(r.replace(" (reference)", " (ref)") for r in rows)
    Path(o / "verdict-line.txt").write_text(short + "\n")
    return 0


# ================================================================================================ the working window
# (copied VERBATIM from work/r25/gate-0216s2b/gate0216s2b_rules.py as it is now: the comment block, KARL_NIGHT_1119,
# KARL_EVENING_1120, window_ok, cmd_window - both named overrides expired)
# (Karl 11-19 22:30, "Open night tonight ... This overrides the 18:00 pause tonight, desk work included"): the one override
# that may stand in for the weekday clause - recorded by `workwin.py set until 07:00 "Karl 11-19 22:30: open night ..."`.
# Any other override (a scoped window, an open-ended one, the night icon) keeps the weekday clause (re-review SHOULD, 11-19).
KARL_NIGHT_1119 = "ok: work window (Karl 11-19 22:30: open night"
# (Karl 11-20 18:35, "Usage has reset. Karl is away until about 1 AM, so this message opens an evening window: now until 00:45
# tonight ... GPU work is allowed for the whole window"): the second such override, recorded by `workwin.py set until 00:45
# "Karl 11-20 18:35: evening window ..."`; the run must still end inside it (may-start). Nothing else is accepted.
KARL_EVENING_1120 = "ok: work window (Karl 11-20 18:35: evening window"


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
    karl_window = wr == 0 and (wout[0].startswith(KARL_NIGHT_1119) or wout[0].startswith(KARL_EVENING_1120))   # (Karl 11-19 22:30) ONLY that night's window (re-review SHOULD)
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
    if os.environ.get("G2B_NOW"):          # (tests and the mock only)
        now = dt.datetime.strptime(os.environ["G2B_NOW"], "%Y-%m-%d %H:%M")
    ok, line = window_ok(a.minutes, now)
    print(line)
    gate(a, "INFO", line[:300])
    return 0 if ok else 2


# ================================================================================================ the gate's decision
def gate(a, status, detail):
    if getattr(a, "gates", None) and getattr(a, "gate", None):
        with open(a.gates, "a") as f:
            f.write(f"{a.gate} {status} {detail}\n")


def read_gates(o) -> dict:
    g = {}
    p = Path(o) / "gates.txt"
    for line in p.read_text(errors="replace").splitlines() if p.exists() else []:
        k, _, rest = line.partition(" ")
        st, _, det = rest.partition(" ")
        if k:
            g[k] = (st, GATE_TAG_RE.sub("", det))   # the last line of a gate counts
    return g


RULE_FILES = [SG / "gap-shape0217.sh", SG / "shape_rules0217.py", SG / "shape_prep0217.sh", SG / "build-shapes0217.sh",
              SG / "gate-start.sh", TOOLS / "q4geo_synth.py", TOOLS / "iq_pack.py", CONTROL / "strata_control/setup_config.py",
              WS / "bringup/lib/with_server.sh", WS / "bringup/lib/srv.sh", WS / "bringup/lib/run.sh", WS / "bringup/lib/kcheck.sh",
              WS / "work/r22/port_gap4.sh", WS / "work/r23/afetch-gap/afetch_rules.py", WORKWIN, BASE_CFG,
              WS / "configs/P028x.json", TREE / "engine/tests/cuda/prefill_fused_iq_test.cpp",
              STOCK / "engine/tests/cuda/prefill_fused_iq_test.cpp"]


def rules_text() -> str:
    shas = "\n".join(f"  {p.relative_to(WS)} {sha256(p)[:16] if p.exists() else 'MISSING'}" for p in RULE_FILES)
    return (__doc__.strip() + "\n\nThe files this gate runs, imports or reads as configs (sha256, first 16 hex, at the freeze):\n"
            + shas + "\n")


def cmd_rules(a):
    t = rules_text()
    Path(a.out).write_text(t)
    say(f"rules frozen: {a.out} sha {hashlib.sha256(t.encode()).hexdigest()[:12]}")
    return 0


def stop_tags(o: Path) -> set:
    """the steps a kernel stop names (kstop "during STEP", kfail "after STEP"; kc writes parity-ROW, the watch parity_ROW)"""
    p = Path(o) / "gates.txt"
    tags = set()
    for line in p.read_text(errors="replace").splitlines() if p.exists() else []:
        k = line.split(" ", 1)[0]
        m = re.search(r"during (\S+)", line) if k == "kstop" else re.search(r"after (\S+)", line) if k == "kfail" else None
        if m:
            tags.add(m.group(1).rstrip(".,;)").replace("-", "_"))
    return tags


def row_parity(o: Path, row: str) -> tuple[str, str, list, list]:
    """(state PASS / FAIL / NOT-DECIDED, text, failures, info) of a row's parity programs under the known-failure rule"""
    c = o / "parity" / row / "counts.json"
    if not c.exists():
        return "NOT-DECIDED", "parity programs NOT RUN", [], []
    cj = json.loads(c.read_text())
    fails, info, excused, q2n_nd = [], [], [], []
    cut, cut_names = parity_cut(o, row)
    for f in cj.get("fails", []):
        name = f.split(" (", 1)[0]
        m = FAIL_RE.match(f)
        st = m.group(2) if m else ("NOTRUN" if "(NOTRUN" in f else "FAIL")
        if cut and (st == "NOTRUN" or name in cut_names):
            excused.append(name)                 # (re-review 11-20) the cut: not run, or the program the cut stopped
        elif row != "flash_next" and name in KNOWN_SHAPE_FAILS and "(FAIL" in f:
            info.append(f"{row}: {name} fails as known ({KNOWN_SHAPE_FAILS[name][:90]})")
        elif row != "flash_next" and name == Q2N and "(FAIL" in f:   # (v0.2.17) the q2n rule: stock fails it identically, or not
            qs, qw = q2n_verdict(o / "parity" / row)
            if qs == "UPSTREAM":
                info.append(f"{row}: {name} fails as UPSTREAM'S - {qw}")
            elif qs == "NOT-DECIDED":
                q2n_nd.append(f"{row}: {name}: {qw}")
            else:
                fails.append(f"{row}: {f} - not upstream's: {qw}")
        else:
            fails.append(f"{row}: {f}")
    if row != "flash_next":
        res = (o / "parity" / row / "results.txt")
        txt = res.read_text(errors="replace") if res.exists() else ""
        for k in KNOWN_SHAPE_FAILS:
            if re.search(rf"^{re.escape(k)} PASS", txt, re.M):
                info.append(f"{row}: the known failure {k} PASSES now (take it off KNOWN_SHAPE_FAILS)")
    if cj.get("total", 0) == 0:
        return "NOT-DECIDED", "parity programs: none ran", fails, info
    text = f"parity programs {cj['pass']} pass / {cj['skip']} skip / {cj['fail']} fail" + (
        f" ({len(info)} known)" if any("fails as known" in x for x in info) else "")
    if q2n_nd and not fails:
        info += q2n_nd
        return "NOT-DECIDED", text + f"; the q2n confirmation did not decide: {q2n_nd[0][:160]}", fails, info
    info += q2n_nd
    if cut:
        info.append(f"{row}: cut by the deadline ({cut[0][:140]}): {len(excused)} entr{'y' if len(excused) == 1 else 'ies'} excused "
                    f"(not run / the cut program: {', '.join(excused[:6])}{' ...' if len(excused) > 6 else ''}); every finished entry judged")
        if fails:
            return "FAIL", text + f"; cut by the deadline, {len(excused)} excused", fails, info
        return "NOT-DECIDED", text + f"; cut by the deadline: {len(excused)} not run / cut, none of the finished ones failed", fails, info
    return ("FAIL" if fails else "PASS"), text, fails, info


def parity_cut(o: Path, row: str) -> tuple[list, set]:
    """(the cut lines, the cut programs' names) of a row's parity step: cut.txt (the driver's) - direct programs by name,
    and for a ctest cut the entry that had started (its "Start N: NAME" line) without a result line in ctest.log"""
    d = Path(o) / "parity" / row
    lines = [x for x in ((d / "cut.txt").read_text(errors="replace").splitlines() if (d / "cut.txt").exists() else []) if x.strip()]
    names = set()
    for x in lines:
        if x.startswith("ctest cut"):
            log = (d / "ctest.log").read_text(errors="replace") if (d / "ctest.log").exists() else ""
            started = [m.group(1) for m in (START_RE.match(l) for l in log.splitlines()) if m]
            done = set(parse_ctest_log(log))
            names |= {n for n in started if n not in done}
        else:
            names.add(x.split(" ", 1)[0])
    return lines, names


def decide(o: Path) -> tuple[list, str, dict, list]:
    """-> (decision lines, the result line, json, verdict lines)"""
    o = Path(o)
    g = read_gates(o)
    builds = kv_file(o / "builds.txt")
    flags, stopped, rows, rowstate, fails_all, info_all = [], [], [], {}, [], []
    rp = o / "rules.txt"
    rsha = hashlib.sha256(rp.read_bytes()).hexdigest()[:12] if rp.exists() else "missing"
    if not rp.exists() or rp.read_text() != rules_text():
        flags.append(f"the rule text (or a file it names) differs from the one frozen at the gap's start (rules.txt {rsha})")
    if g.get("kfail", ("",))[0] == "FAIL":
        stopped.append(f"a kernel error / kernel check failure stopped the gap ({g['kfail'][1][:160]}"
                       + (f"; {g['kstop'][1][:100]}" if "kstop" in g else "") + ")")
    if g.get("priority", ("",))[0] == "FAIL":
        stopped.append(f"the priority rule stopped the gap ({g['priority'][1][:160]})")
    if g.get("kcheck_after", ("",))[0] == "FAIL":
        stopped.append(f"the kernel check after the gap failed ({g['kcheck_after'][1][:160]}); kwatch not cleared")
    stags = stop_tags(o)
    for row in ROWS:
        why_f, why_n = [], []
        b = builds.get(row, "")
        if "build rc 0" not in b or ("4-layer" in b and b.count("build rc 0") < 2):
            (why_f if "build rc" in b else why_n).append(f"builds: {b or 'no record'}")
        steps = [f"parity_{row}"] + ([] if row == "flash_next" else [f"probe_{row}", f"serve_{row}"])
        # (2B's semantics) a step a start gate left out, or one a kernel stop names, is NOT DECIDED - its failures are not the port's
        cut = {x: [f"{k} (left out: {det[:100]})" for k, (st, det) in sorted(g.items())
                   if st == "FAIL" and k.startswith(LEFT_OUT) and k.endswith("_" + x)] + ([f"{x} (seen at the kernel stop)"] if x in stags else [])
               for x in steps}
        pst, ptxt, pf, pinfo = row_parity(o, row)
        info_all += pinfo
        if cut[f"parity_{row}"]:
            why_n += cut[f"parity_{row}"]
        elif pst == "FAIL":
            fails_all += pf
            why_f.append(f"parity: {len(pf)} failure(s)")
        elif pst != "PASS":
            why_n.append(ptxt)
        smoke_cut = [x for st_ in steps[1:] for x in cut[st_]]
        smoke_txt = ""
        if row != "flash_next":
            sm = kv_file(o / "smoke" / row / "smoke.txt")
            ans = sm.get("answers", "not run")
            smoke_txt = f", loads and answers {ans}" + (f" ({sm.get('why')})" if sm.get("why") and ans != "yes" else "")
            if smoke_cut:
                why_n += smoke_cut
            elif ans == "yes":
                pass
            elif ans == "no":
                why_f.append(f"smoke: {sm.get('why') or 'no answer'}")
                fails_all.append(f"{row}: smoke - {sm.get('why') or ans}")
            else:
                why_n.append(f"smoke {ans}")
            for k, want in (("guards", "GUARDS AS EXPECTED"), ("manifest", "MANIFEST GDN PINS AS CONFIGURED"), ("env", "ENV CHECK OK")):
                v = sm.get(k, "")
                if ans == "yes" and not smoke_cut and not v.startswith(want):
                    why_f.append(f"{k}: {v or 'no record'}")
                    fails_all.append(f"{row}: {k} - {v or 'no record'}")
                if v:
                    info_all.append(f"{row} {k}: {v}")
            if sm.get("nople"):
                info_all.append(f"{row} nople: {sm['nople']}")
        state = "FAIL" if why_f else ("NOT DECIDED" if why_n else "PASS")   # (a stop: line 1 says so, 2B's form)
        rowstate[row] = state
        label = "flash_next (reference)" if row == "flash_next" else row
        rows.append(f"{label}: {state} - builds {b or '?'}, {ptxt}{smoke_txt}"
                    + (f"; failed: {'; '.join(why_f)}" if why_f else "") + (f"; not decided: {'; '.join(why_n)}" if why_n else ""))
    bad = [r for r in ROWS if rowstate[r] == "FAIL"]
    nd = [r for r in ROWS if rowstate[r] == "NOT DECIDED"]
    if bad:
        line1 = f"2C-SHAPES FAIL ({', '.join(bad)})" + (f"; also not decided: {', '.join(nd)}" if nd else "") + (
            " - and the gap was STOPPED" if stopped else "")
    elif nd or stopped:
        line1 = f"2C-SHAPES NOT DECIDED ({', '.join((['stopped'] if stopped else []) + nd)})"
    else:
        line1 = "2C-SHAPES PASS: " + ", ".join(ROWS)
    nxt = ("NOTHING SWITCHES: 2C-shapes is a measurement; the port becomes the Qwen4 day-one base only on Karl's word; "
           "the daily stays P028x")
    verdict = [line1] + rows + [nxt]
    lines = [f"v0.2.17 PORT GATE 2C-SHAPES (work/r26/gate-0217sh/gap-shape0217.sh; rules shape_rules0217.py, frozen {rsha}): "
             "upstream's geometry parity programs at flash_next / q4_mid / q4_big / q4_deep and a load + answer smoke per q4 shape, "
             "on r26-port0217 with P3's settings (the q2n rule: stock v0.2.17 in the same gap) - a measurement, nothing switches",
             f"VERDICT: {line1}", ""] + rows + [""]
    lines += [f"STOPPED: {x}; the daily was brought back (see result.txt)" for x in stopped]
    lines += ["FAILS (each with its program):"] + ([f"  {x}" for x in fails_all] or ["  none"]) + [""]
    lines += ["INFO (guards / manifest / env from the smoke records; known failures):"] + ([f"  {x}" for x in info_all] or ["  -"])
    for k, (st, det) in sorted(g.items()):
        if k.startswith(("info_swap_", "list_", "skip_", "lock_sweep", "priority_override", "window")):
            lines.append(f"  (info) {k}: {st} {det[:200]}")
    lines += [f"FLAG {f}" for f in flags]
    lines.append(nxt)
    rl = " | ".join([line1] + [r.split(" - ")[0] for r in rows])
    res = {"rules_sha": rsha, "result": line1, "rows": rowstate, "fails": fails_all, "info": info_all, "stopped": stopped,
           "flags": flags, "result_line": rl}
    return lines, rl, res, verdict


def cmd_decide(a):
    o = Path(a.outdir)
    lines, rl, res, verdict = decide(o)
    (o / "decision.txt").write_text("\n".join(lines) + "\n")
    (o / "decision.json").write_text(json.dumps(res, indent=1) + "\n")
    (o / "verdict.txt").write_text("\n".join(verdict) + "\n")
    (o / "result-line.txt").write_text(rl + "\n")
    if not a.quiet:
        say("\n".join(lines))
    return 0


# ================================================================================================ cleanup sizes
def du_bytes(p: Path) -> int:
    if not p.exists():
        return 0
    r = subprocess.run(["du", "-sb", str(p)], capture_output=True, text=True)
    try:
        return int(r.stdout.split()[0])
    except (IndexError, ValueError):
        return 0


def cmd_sizes(a):
    keep_max = int(a.keep_max_gb * 1e9)
    rows = []
    for name in ("q4_mid", "q4_big", "q4_deep"):   # (the stock builds of the q2n confirmation: deleted after the gate)
        b = STOCK / f"build-{name}"
        rows.append({"name": f"stock {name}", "engine": "", "engine_bytes": 0, "keep_engine": False, "build": str(b), "build_bytes": du_bytes(b)})
    for name in ("q4_mid", "q4_big", "q4_deep", "q4_mid-4l", "q4_big-4l", "q4_deep-4l"):
        e = WS / f"engine-r26p0217-{name}"
        b = TREE / f"build-{name}"
        es, bs = du_bytes(e), du_bytes(b)
        rows.append({"name": name, "engine": str(e), "engine_bytes": es, "keep_engine": 0 < es < keep_max,
                     "build": str(b), "build_bytes": bs})
    b = TREE / "build-flash_next"
    rows.append({"name": "flash_next", "engine": "", "engine_bytes": 0, "keep_engine": False, "build": str(b),
                 "build_bytes": du_bytes(b)})
    for r in rows:
        say(f"{r['name']:12s} engine {r['engine_bytes'] / 1e9:6.2f} GB -> {'KEEP' if r['keep_engine'] else ('delete' if r['engine_bytes'] else '-')}"
            f"   build {r['build_bytes'] / 1e9:6.2f} GB -> {'delete' if r['build_bytes'] else '-'}   ({r['build']})")
    se = sum(r["engine_bytes"] for r in rows if r["keep_engine"])
    sb = sum(r["build_bytes"] for r in rows)
    say(f"rule: an engine copy is kept when under {a.keep_max_gb:g} GB (kept {se / 1e9:.2f} GB); every build directory above "
        f"is deleted ({sb / 1e9:.2f} GB)")
    if a.json:
        Path(a.json).write_text(json.dumps(rows, indent=1) + "\n")
    return 0


# ================================================================================================ selftest
JUNIT = """<?xml version="1.0" encoding="UTF-8"?>
<testsuite name="Linux" tests="4" failures="1" disabled="0" skipped="1" hostname="" time="3" timestamp="2026-11-09T14:00:00">
\t<testcase name="gr_parity" classname="gr_parity" time="0.36" status="run"><system-out>gr_parity OK</system-out></testcase>
\t<testcase name="prefill_fused_iq_test_ws" classname="prefill_fused_iq_test_ws" time="0.02" status="notrun">
\t\t<skipped message="SKIP_RETURN_CODE=77"/><system-out>skipped</system-out></testcase>
\t<testcase name="qsa_parity" classname="qsa_parity" time="0.40" status="fail"><failure message="Failed"/></testcase>
\t<testcase name="gdn_parity" classname="gdn_parity" time="0.00" status="notrun"><skipped message="Unable to find executable"/></testcase>
</testsuite>
"""
CTLOG = """Test project /x/build-q4_mid
      Start  54: gr_parity
 1/5 Test  #54: gr_parity ........................   Passed    0.36 sec
 2/5 Test #126: prefill_fused_iq_test_ws .........***Skipped   0.02 sec
 3/5 Test  #79: qsa_parity .......................***Failed    0.40 sec
 4/5 Test  #55: gdn_parity .......................***Not Run   0.00 sec
 5/5 Test  #60: native_dense_parity ..............***Timeout 300.01 sec
"""
GUARD_MID = """strata patch guard: gr_fork OFF (STRATA_GR_FORK=0; upstream's path): this build is compiled for n_embd 3072, 4 streams, low rank 384; the fork read is built for Flash-Next's 2560 / 4 / 320 only
strata patch guard: spec_exact on - x
strata patch guards: 7 checked, 1 off [spec_exact side_mixer router_q8k qsa_split_attn gr_fork(off) draft_cum prefill_v2]; model qwen4exp 3072 x 4 layers (+0 nextn), 256 experts of 1024, vocab 248320, draft vocab -1; experts IQ3_S/IQ4_NL IQ4_XS/IQ4_NL
"""
GUARD_DEEP_BAD = """strata patch guard: gr_fork OFF (STRATA_GR_FORK=0; upstream's path): n_embd 2560, 4 streams, low rank 320; compiled for 1 / 1 / 1
strata patch guards: 7 checked, 2 off [spec_exact side_mixer router_q8k qsa_split_attn gr_fork(off) draft_cum prefill_v2(off)]; model qwen4exp 2560 x 4 layers
"""


def selftest(d: Path) -> int:
    d.mkdir(parents=True, exist_ok=True)
    fails, n = [], [0]

    def ok(cond, what):
        n[0] += 1
        if not cond:
            fails.append(what)
    # ctest parsers
    j = parse_junit(JUNIT)
    ok(j["gr_parity"][0] == "PASS" and j["prefill_fused_iq_test_ws"][0] == "SKIP" and j["qsa_parity"][0] == "FAIL"
       and j["gdn_parity"][0] == "NOTRUN", f"junit {j}")
    lg = parse_ctest_log(CTLOG)
    ok(lg["gr_parity"][0] == "PASS" and lg["prefill_fused_iq_test_ws"][0] == "SKIP" and lg["qsa_parity"][0] == "FAIL"
       and lg["gdn_parity"][0] == "NOTRUN" and lg["native_dense_parity"][0] == "FAIL", f"log {lg}")
    pd = d / "parity"
    pd.mkdir(exist_ok=True)
    (pd / "junit.xml").write_text(JUNIT)
    (pd / "ctest.log").write_text(CTLOG)
    (pd / "direct.txt").write_text("patch_guard_test PASS rc=0 0.3 s\nqsa_prompt_attn_parity SKIP rc=77 1 s\n")
    (pd / "names.txt").write_text("gr_parity\nprefill_fused_iq_test_ws\nqsa_parity\ngdn_parity\nnative_dense_parity\nverify_parity\n")
    cmd_parity(argparse.Namespace(dir=str(pd), names=str(pd / "names.txt"), label="selftest"))
    cj = json.loads((pd / "counts.json").read_text())
    # gr_parity + patch_guard_test pass; ws + qsa_prompt_attn skip; qsa_parity, native_dense (timeout) fail; gdn + verify not run
    ok((cj["pass"], cj["skip"], cj["fail"], cj["notrun"]) == (2, 2, 4, 2), f"parity counts {cj}")
    # ctest json selection
    fake = {"tests": [{"name": "gr_parity", "command": ["/b/gr_parity", "--selftest"], "properties": []},
                      {"name": "prefill_fused_v2_test", "command": ["/b/prefill_fused_iq_test", "--v2", "--no-timing"],
                       "properties": [{"name": "TIMEOUT", "value": 600.0}, {"name": "SKIP_RETURN_CODE", "value": 77}]},
                      {"name": "other_test", "command": ["/b/other_test"], "properties": []},
                      {"name": "unbuilt", "properties": []}]}
    g = geo_tests(fake)
    ok([t["name"] for t in g] == ["gr_parity", "prefill_fused_v2_test"] and g[1]["skip_rc"] == 77, f"geo_tests {g}")
    fake_q = {"tests": fake["tests"] + [{"name": "qsa_rows_bench", "command": ["/b/qsa_rows_bench"], "properties": []},
                                        {"name": "qsa_parity_rows", "command": ["/b/qsa_parity", "--rows"], "properties": []},
                                        {"name": "qsa_rows_bench_32k", "command": ["/b/qsa_parity", "--x"], "properties": []}]}
    gq = [t["name"] for t in geo_tests(fake_q)]
    ok("qsa_rows_bench" not in gq and "qsa_rows_bench_32k" not in gq and "qsa_parity_rows" in gq, f"geo_tests never selects qsa_rows_bench {gq}")
    ok("qsa_rows_bench" not in GEO_TESTS, "qsa_rows_bench is no GEO program")
    # guards
    exp_mid = {"gr_fork_on": False, "prefill_v2_on": True, "kV2Shape": True, "v2_types": True}
    rec, bad = judge_guards(GUARD_MID, exp_mid)
    ok(not bad and len(rec) == 3, f"guards mid {bad}")
    exp_deep = {"gr_fork_on": True, "prefill_v2_on": True, "kV2Shape": True, "v2_types": True}
    rec, bad = judge_guards(GUARD_DEEP_BAD, exp_deep)
    ok(len(bad) == 2, f"guards deep bad {bad}")
    rec, bad = judge_guards("nothing here\n", exp_deep)
    ok(len(bad) == 1 and "summary" in bad[0], "guards empty")
    for s in SHAPES:          # the real shapes' expectations (from q4geo_synth's own shape table)
        e = expected_guards(s)
        ok(e["gr_fork_on"] == (s == "q4_deep") and e["prefill_v2_on"] == (RECIPE == "fused-iq"), f"expected_guards {s} {e}")
    # chat judge
    ok(not judge_reply({"choices": [{"finish_reason": "length", "message": {"content": "x"}}], "usage": {"completion_tokens": 24}}),
       "reply ok")
    ok(len(judge_reply({"choices": [{"finish_reason": "error"}], "usage": {}})) == 3, "reply bad")
    # the config derivation on the real P3 (r26-port0217-p3.json, read only), into the selftest folder
    base = json.loads(BASE_CFG.read_text())
    for s in SHAPES:
        p = prep_paths(s)
        for nople in (False, True):
            c = derive_cfg(base, s, str(p["engine"]), str(p["gguf"]), str(p["pack"]), str(p["pack"] / "expert-profile-4x256.bin"),
                           str(d / f"engine-{s}.log"), str(d / f"run-{s}"), str(d / f"manifest-{s}.json"), nople)
            b = cfg_problems(c, base, s)
            ok(not b, f"cfg {s} nople={nople}: {b}")
            ok(("--no-ple" in c["args"]) == nople and (_val(c["args"], "--ple-gguf") == (None if nople else str(p["gguf"]))),
               f"cfg ple {s} {nople}")
            ok(_val(c["args"], "--kv-resident") == "32768" and _val(c["args"], "--prefill") == "auto:16384"
               and _val(c["args"], "--conversation-spill-mib") == "0", f"cfg kept args {s}")
            ok(c["env"]["STRATA_GR_FORK"] == "1" and c["env"]["STRATA_PREFILL_V2"] == "1" and c["env"]["STRATA_POOL_DEP"] == "1"
               and "model_not_running" not in c and c["drafting"] == "off" and c["fallback"] is None and "--vision" not in c["args"]
               and "vision" not in c, f"cfg P3 settings {s}")
            (d / f"cfg-{s}{'-nople' if nople else ''}.json").write_text(json.dumps(c, indent=1))
    bad_c = dict(derive_cfg(base, "q4_mid", "/x/engine-r26p0217-q4_mid-4l/strata", "/g", "/p", "/pr", "/l", "/c", "/m"), fallback="x")
    ok(cfg_problems(bad_c, base, "q4_mid"), "cfg_problems sees a fallback")
    # the plan arithmetic (a tiny shape, no tokenizer; nothing is written)
    m = synth_module()
    r = plan_shape(m, "q4_lite", 1, "ud-q4k", 2048, True, {"n_expert": 8, "n_expert_used": 2, "n_ff": 64})
    ok(r["bytes"] > r["allocated_bytes"] > r["expert_bytes"] > 0 and r["bytes"] % m.DEFAULT_ALIGNMENT == 0, f"plan tiny {r}")
    r2 = plan_shape(m, "q4_mid", LAYERS, "fused-iq", 248320, True)
    ok(r2["expert_pairs"] == ["IQ3_S/IQ4_NL", "IQ4_XS/IQ4_NL"], f"plan pairs {r2['expert_pairs']}")
    # verdict on a fake out dir
    o = d / "verdict"
    for row in ("flash_next",) + SHAPES:
        (o / "parity" / row).mkdir(parents=True, exist_ok=True)
        json.dump({"pass": 80, "skip": 3, "fail": 1 if row == "q4_big" else 0, "notrun": 0, "total": 84,
                   "fails": ["qsa_parity (FAIL: Failed)"] if row == "q4_big" else []}, open(o / "parity" / row / "counts.json", "w"))
    for s in SHAPES:
        (o / "smoke" / s).mkdir(parents=True, exist_ok=True)
        (o / "smoke" / s / "smoke.txt").write_text("answers=yes\n" if s != "q4_deep" else "answers=no\nwhy=the server did not start\n")
    (o / "builds.txt").write_text("flash_next=rc 0\nq4_mid=full rc 0, 4-layer rc 0\nq4_big=full rc 0, 4-layer rc 0\nq4_deep=full rc 0, 4-layer rc 0\n")
    cmd_verdict(argparse.Namespace(outdir=str(o)))
    dec = (o / "decision.txt").read_text()
    ok("q4_big: builds full rc 0, 4-layer rc 0, parity programs 80 pass / 3 skip / 1 fail, loads and answers yes" in dec
       and "q4_deep: smoke - the server did not start" in dec and "q4_big: qsa_parity" in dec, "verdict text")
    fork_off = dict(derive_cfg(base, "q4_mid", "/x/engine-r26p0217-q4_mid-4l/strata", "/g", "/p", "/pr", "/l", "/c", "/m"))
    fork_off["env"] = dict(fork_off["env"], STRATA_GR_FORK="0")
    ok(any("fork ON" in x or "beyond STRATA_MANIFEST" in x for x in cfg_problems(fork_off, base, "q4_mid")), "cfg_problems sees the fork off")
    # the window rule (gate 2B's cases, verbatim rule)
    wst = d / "ww.json"
    wst.write_text("[]")
    cases = [("2026-11-20 09:00", 105, True), ("2026-11-20 16:20", 105, False), ("2026-11-21 10:00", 105, False),
             ("2026-11-20 06:30", 30, False), ("2026-11-20 16:15", 105, True)]
    res_w = [window_ok(m_, dt.datetime.strptime(t_, "%Y-%m-%d %H:%M"), {"WORKWIN_NOW": t_, "WORKWIN_STATE": str(wst)})[0] for t_, m_, _ in cases]
    ok(res_w == [x for _, _, x in cases], f"window weekday cases {res_w}")
    t0 = dt.datetime(2026, 11, 19, 22, 30).timestamp(); t1 = dt.datetime(2026, 11, 20, 7, 0).timestamp()
    wov = d / "ww-night.json"
    wov.write_text(json.dumps([{"day": "2026-11-19", "mode": "until", "start": t0, "end": t1, "why": "Karl 11-19 22:30: open night - test"}]))
    rn = window_ok(95, dt.datetime(2026, 11, 19, 22, 40), {"WORKWIN_NOW": "2026-11-19 22:40", "WORKWIN_STATE": str(wov)})
    rn2 = window_ok(95, dt.datetime(2026, 11, 20, 6, 0), {"WORKWIN_NOW": "2026-11-20 06:00", "WORKWIN_STATE": str(wov)})
    ok(rn[0] and "inside a window Karl opened" in rn[1] and not rn2[0], f"window Karl's 11-19 night {rn} {rn2}")
    t5, t6 = dt.datetime(2026, 11, 20, 20, 0).timestamp(), dt.datetime(2026, 11, 21, 7, 0).timestamp()
    wni = d / "ww-icon.json"
    wni.write_text(json.dumps([{"day": "2026-11-20", "mode": "night", "start": t5, "end": t6, "why": "Run GPU work tonight (icon)"}]))
    ri = window_ok(60, dt.datetime(2026, 11, 20, 21, 0), {"WORKWIN_NOW": "2026-11-20 21:00", "WORKWIN_STATE": str(wni)})
    ok(not ri[0], f"window: the night icon keeps the weekday clause {ri}")
    # the decision
    def mkout(name, counts=None, smoke=None, gates="", builds=None, cuts=None):
        o = d / name
        shutil.rmtree(o, ignore_errors=True)
        for row in ROWS:
            (o / "parity" / row).mkdir(parents=True, exist_ok=True)
            c = (counts or {}).get(row, {"pass": 84, "skip": 1, "fail": 0, "fails": []})
            if c is None:
                continue
            json.dump({"pass": c["pass"], "skip": c["skip"], "fail": c["fail"], "notrun": 0, "total": c["pass"] + c["skip"] + c["fail"],
                       "fails": c["fails"]}, open(o / "parity" / row / "counts.json", "w"))
            (o / "parity" / row / "results.txt").write_text("gr_parity PASS 0.3 s\n" + "".join(f"{x.split(' (')[0]} FAIL Failed\n" for x in c["fails"]))
        for sh in SHAPES:
            (o / "smoke" / sh).mkdir(parents=True, exist_ok=True)
            (o / "smoke" / sh / "smoke.txt").write_text((smoke or {}).get(sh, "answers=yes\nguards=GUARDS AS EXPECTED\n"
                                                         "manifest=MANIFEST GDN PINS AS CONFIGURED (0 / 0)\nenv=ENV CHECK OK\n"))
        for row, (cut_lines, log) in (cuts or {}).items():
            (o / "parity" / row / "cut.txt").write_text("".join(x + "\n" for x in cut_lines))
            (o / "parity" / row / "ctest.log").write_text(log)
        (o / "builds.txt").write_text(builds or ("flash_next=build rc 0\n" + "".join(f"{sh}=full shape build rc 0, 4-layer build rc 0\n" for sh in SHAPES)))
        (o / "gates.txt").write_text(gates)
        (o / "rules.txt").write_text(rules_text())
        return o
    known = {"pass": 83, "skip": 1, "fail": 1, "fails": ["gguf_geometry_test (FAIL: Failed 0.01 s)"]}
    o = mkout("d-all", {"q4_mid": known, "q4_big": known, "q4_deep": known})
    lines, rl, res, v = decide(o)
    ok(v[0] == "2C-SHAPES PASS: flash_next, q4_mid, q4_big, q4_deep" and "fails as known" in "\n".join(lines), f"decide all {v[:2]}")
    o = mkout("d-known-ref", {"flash_next": known})
    lines, rl, res, v = decide(o)
    ok(v[0] == "2C-SHAPES FAIL (flash_next)", f"decide: the known failure at the reference row fails it {v[0]}")
    o = mkout("d-par", {"q4_big": {"pass": 82, "skip": 1, "fail": 2, "fails": ["gguf_geometry_test (FAIL: x)", "qsa_parity (FAIL: Failed)"]}})
    lines, rl, res, v = decide(o)
    ok(v[0] == "2C-SHAPES FAIL (q4_big)" and "q4_big: qsa_parity (FAIL: Failed)" in "\n".join(lines), f"decide parity fail {v[0]}")
    o = mkout("d-smoke", smoke={"q4_mid": "answers=no\nwhy=the server did not start (server exited)\n"})
    lines, rl, res, v = decide(o)
    ok(v[0] == "2C-SHAPES FAIL (q4_mid)", f"decide smoke fail {v[0]}")
    o = mkout("d-guard", smoke={"q4_deep": "answers=yes\nguards=GUARDS UNEXPECTED: gr_fork off\nmanifest=MANIFEST GDN PINS AS CONFIGURED (0 / 0)\nenv=ENV CHECK OK\n"})
    ok(decide(o)[3][0] == "2C-SHAPES FAIL (q4_deep)", "decide guards unexpected -> FAIL")
    o = mkout("d-nr", {"q4_big": None}, smoke={"q4_big": "answers=not run (deadline)\n"})
    ok(decide(o)[3][0] == "2C-SHAPES NOT DECIDED (q4_big)", f"decide not run -> NOT DECIDED {decide(o)[3][0]}")
    o = mkout("d-swap", gates="swap_serve_q4_mid FAIL VmSwap > 0 [g7s 11-20 10:00]\n")
    ok(decide(o)[3][0] == "2C-SHAPES NOT DECIDED (q4_mid)", f"decide swap -> NOT DECIDED {decide(o)[3][0]}")
    o = mkout("d-k", {"q4_big": {"pass": 2, "skip": 0, "fail": 6, "fails": ["gr_parity (NOTRUN: not reached)"] * 6}, "q4_deep": None},
              smoke={"q4_big": "answers=not run (deadline)\n", "q4_deep": "answers=not run (deadline)\n"},
              gates="kstop INFO a kernel-error marker seen during parity_q4_big [g7s 11-20 10:30:02]\nkfail FAIL a kernel error is recorded [g7s 11-20 10:30]\n"
                    "kfail FAIL after parity-q4_big [g7s 11-20 10:30]\n")
    vk = decide(o)[3]
    ok(vk[0] == "2C-SHAPES NOT DECIDED (stopped, q4_big, q4_deep)" and vk[1].startswith("flash_next (reference): PASS") and vk[2].startswith("q4_mid: PASS"),
       f"decide kernel stop during q4_big's parity: the rows before it keep their PASS, q4_big seen at the stop {vk[:4]}")
    o = mkout("d-t", {"q4_big": {"pass": 1, "skip": 0, "fail": 7, "fails": ["gr_parity (NOTRUN: not reached)"] * 7}},
              gates="timeout_parity_q4_big FAIL parity_q4_big ran past its limit [g7s 11-20 10:30]\n")
    ok(decide(o)[3][0] == "2C-SHAPES NOT DECIDED (q4_big)", f"decide a parity step past its limit -> NOT DECIDED, not FAIL {decide(o)[3][0]}")
    cutlog = ("Test project /x/build-q4_mid\n      Start  1: gr_parity\n 1/9 Test  #1: gr_parity ....   Passed    0.30 sec\n"
              "      Start  2: gdn_parity\n")      # (gdn_parity started, no result: the program the cut stopped)
    o = mkout("d-cut", {"q4_mid": {"pass": 40, "skip": 1, "fail": 44, "fails": ["gdn_parity (FAIL: Interrupted)"] + ["qsa_parity (NOTRUN: not reached)"] * 42
                                    + ["qsa_prompt_attn_parity (NOTRUN: cut)"]}},
              gates="cut_parity_q4_mid INFO ctest cut at 312 s (its 25-min cap shortened by the deadline; rc 124) [g7s 11-20 10:30]\n",
              cuts={"q4_mid": (["ctest cut at 312 s (its 25-min cap shortened by the deadline; rc 124): the entries after it NOT RUN",
                                "qsa_prompt_attn_parity cut at 40 s (its 300-s cap shortened by the deadline; rc 124)"], cutlog)})
    vc = decide(o)[3]
    ok(vc[0] == "2C-SHAPES NOT DECIDED (q4_mid)" and "cut by the deadline" in vc[2],
       f"decide (SHOULD 1) a cut with only NOT RUN entries and the cut programs (gdn_parity, qsa_prompt_attn_parity) failing -> NOT DECIDED {vc[:3]}")
    o = mkout("d-cutf", {"q4_mid": {"pass": 3, "skip": 0, "fail": 42, "fails": ["gr_parity (FAIL: Failed 0.40 s)", "gdn_parity (FAIL: Interrupted)"]
                                     + ["qsa_parity (NOTRUN: not reached)"] * 40}},
              gates="cut_parity_q4_mid INFO ctest cut at 312 s [g7s 11-20 10:30]\n",
              cuts={"q4_mid": (["ctest cut at 312 s (its 25-min cap shortened by the deadline; rc 124): the entries after it NOT RUN"],
                               "      Start  1: gr_parity\n 1/9 Test  #1: gr_parity ....***Failed    0.40 sec\n      Start  2: gdn_parity\n")})
    vf = decide(o)
    ok(vf[3][0] == "2C-SHAPES FAIL (q4_mid)" and "q4_mid: gr_parity (FAIL: Failed 0.40 s)" in "\n".join(vf[0])
       and "gdn_parity (FAIL" not in "\n".join(x for x in vf[0] if x.startswith("  q4_mid: ")),
       f"decide (re-review) a real early FAIL followed by a cut -> FAIL (gr_parity), the cut program and the NOT RUN ones excused {vf[3][:3]}")
    o = mkout("d-cutp", smoke={"q4_big": "answers=yes\nguards=GUARDS UNEXPECTED: no 'strata patch guards:' summary line\nmanifest=MANIFEST GDN PINS AS CONFIGURED (0 / 0)\nenv=ENV CHECK OK\n"},
              gates="cut_probe_q4_big FAIL the CLI probe cut at 75 s (its 5-min cap shortened by the deadline; rc 124) - left out [g7s 11-20 10:30]\n")
    ok(decide(o)[3][0] == "2C-SHAPES NOT DECIDED (q4_big)", f"decide (SHOULD 1) the probe cut by the deadline: its missing guard lines are not judged -> NOT DECIDED {decide(o)[3][0]}")
    o = mkout("d-full", {"q4_mid": {"pass": 84, "skip": 0, "fail": 1, "fails": ["qsa_prompt_attn_parity (FAIL: rc=124(timeout 300 s))"]}})
    ok(decide(o)[3][0] == "2C-SHAPES FAIL (q4_mid)", f"decide: a timeout at its full cap (no cut gate) stays a FAIL {decide(o)[3][0]}")
    o = mkout("d-b", builds="flash_next=build rc 0\nq4_mid=full shape build rc 2, 4-layer build rc 0\nq4_big=full shape build rc 0, 4-layer build rc 0\nq4_deep=full shape build rc 0, 4-layer build rc 0\n")
    ok(decide(o)[3][0] == "2C-SHAPES FAIL (q4_mid)", f"decide a build failure {decide(o)[3][0]}")
    o = mkout("d-r")
    (o / "rules.txt").write_text("edited\n")
    ok(any(x.startswith("FLAG the rule text") for x in decide(o)[0]), "decide: an edited rules.txt -> FLAG")
    rt = rules_text()
    ok("work/r26/gate-0217sh/gap-shape0217.sh " in rt and "THE RULE per row" in rt and "THE q2n RULE" in rt
       and "strata-v0217stock/engine/tests/cuda/prefill_fused_iq_test.cpp " in rt and "KARL_NIGHT_1119" not in rt.split("THE RULE")[0][:0] + "x",
       "rules text")
    # (v0.2.17) the q2n rule, on fixtures copied from the real v0.2.17 outputs (the port's junit at q4_mid, stock's timings)
    qd = d / "q2n"
    OUTP = "prefill fused MoE (native formats) parity failed: Q2_0 / Q2_0: the int8-rounded model is further from FP32 than the ceiling of its class (no-MMQ rule) (timing)\nno MMQ in this build: the fused path against the references alone\nQ2_0 / Q2_0 - reference part: 256 tokens, 64 experts, rows per expert: max 227, experts without rows 4\n  fused vs the int8-rounded model (same activation / H rounding, double sums): rel RMS 4.648e-05  worst 4.226e-03\n  fused vs FP32 reference: rel RMS 9.485e-03  worst row max rel 3.819e-02\n  int8-rounded model vs FP32 reference: rel RMS 9.485e-03  worst row max rel 3.819e-02\n  (fused back to back: median 3.732 ms, min 3.720; alternating min 3.722; MMQ min 1.000)\n  fused output bits hash 0e60050d82bb95d9\nQ2_0 / Q2_0 - timing part: 2048 tokens x top 8 over 256 experts, one layer: MMQ path 1.000 ms, fused 3.726 ms (0.27x); fused vs MMQ rel RMS 0.000e+00 worst row 0.000e+00\n  sample of 96 pairs vs FP32 reference: MMQ rel RMS 0.000e+00 worst 0.000e+00, fused rel RMS 1.947e-02 worst 5.813e-01\n  sample of 96 pairs, fused vs the int8-rounded model: rel RMS 5.284e-07 worst 3.941e-06; the model vs FP32: rel RMS 1.947e-02 worst 5.813e-01\n"
    OUTS = OUTP.replace("median 3.732 ms, min 3.720; alternating min 3.722", "median 3.731 ms, min 3.722; alternating min 3.720").replace(
        "fused 3.726 ms (0.27x)", "fused 3.729 ms (0.26x)")

    def clog(out, passed=False, num=242):
        return (f"Test project /x/build\n    Start {num}: prefill_fused_iq_test_q2n\n"
                + (f"1/1 Test #{num}: prefill_fused_iq_test_q2n ................   Passed    5.10 sec\n\n100% tests passed, 0 tests failed out of 1\n" if passed else
                   f"1/1 Test #{num}: prefill_fused_iq_test_q2n ................***Failed    5.38 sec\n" + out
                   + "\n0% tests passed, 1 tests failed out of 1\n\nTotal Test time (real) =   5.38 sec\n\nThe following tests FAILED:\n"
                   f"\t{num} - prefill_fused_iq_test_q2n (Failed)\nErrors while running CTest\n"))
    FAILP, FAILS, PASSL = clog(OUTP), clog(OUTS, num=240), clog("", passed=True)

    def junit(x, out):
        (x / "junit.xml").write_text('<?xml version="1.0" encoding="UTF-8"?>\n<testsuite name="t">\n<testcase name="gr_parity" status="run"/>\n'
                                     + ('<testcase name="prefill_fused_iq_test_q2n" status="fail"><failure message="Failed"/><system-out>'
                                        + out + "</system-out></testcase>\n" if out is not None else "") + "</testsuite>\n")

    def q2(name, port, stock, cut=None, gate_out=OUTP):
        x = qd / name
        shutil.rmtree(x, ignore_errors=True)
        x.mkdir(parents=True)
        for f_, v_ in (("q2n-port.log", port), ("q2n-stock.log", stock)):
            if v_ is not None:
                (x / f_).write_text(v_)
        if cut:
            (x / "q2n-cut.txt").write_text(cut + "\n")
        junit(x, gate_out)
        return q2n_verdict(x)
    st_ = q2n_run(FAILP)
    ok(st_[0] == "FAIL" and any("bits hash 0e60050d82bb95d9" in x for x in st_[1]) and any("(#x)" in x and "# ms" in x for x in st_[1])
       and len(st_[1]) == 11 and q2n_run(PASSL)[0] == "PASS" and q2n_run("Test project /x\n")[0] == "NOTRUN"
       and q2n_run(FAILS)[1] == st_[1], f"q2n_run: the result word, 11 output lines, timings masked, the test number ignored {st_[0]} {len(st_[1])}")
    r_ = [q2("same", FAILP, FAILS), q2("stockpass", FAILP, PASSL), q2("differ", FAILP, FAILS.replace("worst 5.813e-01", "worst 6.001e-01")),
          q2("hash", FAILP, FAILS.replace("0e60050d82bb95d9", "0e60050d82bb95da")), q2("portpass", PASSL, FAILS),
          q2("gatediff", FAILP, FAILS, gate_out=OUTP.replace("max 227", "max 228")), q2("nostock", FAILP, None),
          q2("cut", FAILP, FAILS, "q2n stock cut at 60 s (its 180-s cap shortened by the deadline; rc 124)"), q2("nojunit", FAILP, FAILS, gate_out=None),
          q2("extra", FAILP, FAILS.replace("no MMQ in this build", "strata: an info line\nno MMQ in this build"))]
    ok([x[0] for x in r_] == ["UPSTREAM", "OURS", "OURS", "OURS", "OURS", "OURS", "NOT-DECIDED", "NOT-DECIDED", "NOT-DECIDED", "OURS"]
       and "IDENTICALLY" in r_[0][1] and "PASSES" in r_[1][1] and "DIFFERENTLY" in r_[2][1] and "6.001e-01" in r_[2][1]
       and "0e60050d82bb95da" in r_[3][1] and "the gate run and the port's re-run differ" in r_[5][1],
       f"q2n_verdict: identical (timings only differ) -> UPSTREAM; stock passes / another worst / another bits hash / the re-run passes / "
       f"the gate run's output differs / an extra line -> OURS; no stock run / cut / no junit output -> NOT-DECIDED {[x[0] for x in r_]}")
    q2f = {"pass": 83, "skip": 1, "fail": 2, "fails": ["gguf_geometry_test (FAIL: Failed 0.01 s)", "prefill_fused_iq_test_q2n (FAIL: Failed 5.53886 s)"]}

    def withq2(o_, row, port, stock, cut=None):
        x = o_ / "parity" / row
        for f_, v_ in (("q2n-port.log", port), ("q2n-stock.log", stock)):
            if v_ is not None:
                (x / f_).write_text(v_)
        if cut:
            (x / "q2n-cut.txt").write_text(cut + "\n")
        junit(x, OUTP)
        return o_
    o_ = withq2(withq2(mkout("d-q2up", {"q4_mid": q2f, "q4_big": q2f, "q4_deep": known}), "q4_mid", FAILP, FAILS), "q4_big", FAILP, FAILS)
    dq = decide(o_)
    ok(dq[3][0] == "2C-SHAPES PASS: flash_next, q4_mid, q4_big, q4_deep" and "\n".join(dq[0]).count("fails as UPSTREAM'S") == 2,
       f"decide (q2n): q4_mid / q4_big fail q2n and stock fails it identically -> PASS, named upstream's {dq[3][:3]}")
    o_ = withq2(withq2(mkout("d-q2ours", {"q4_mid": q2f, "q4_big": q2f}), "q4_mid", FAILP, PASSL), "q4_big", FAILP, FAILS)
    dq = decide(o_)
    ok(dq[3][0] == "2C-SHAPES FAIL (q4_mid)" and "not upstream's: stock v0.2.17 PASSES" in "\n".join(dq[0]),
       f"decide (q2n): stock passes at q4_mid -> FAIL (q4_mid), q4_big still upstream's {dq[3][:3]}")
    o_ = withq2(withq2(mkout("d-q2nd", {"q4_mid": q2f, "q4_big": q2f}), "q4_mid", FAILP, None), "q4_big", FAILP, FAILS)
    dq = decide(o_)
    ok(dq[3][0] == "2C-SHAPES NOT DECIDED (q4_mid)" and "the q2n confirmation did not" in "\n".join(dq[0]),
       f"decide (q2n): no stock run at q4_mid -> NOT DECIDED (q4_mid), never PASS {dq[3][:2]}")
    o_ = withq2(withq2(mkout("d-q2cut", {"q4_mid": q2f, "q4_big": q2f}), "q4_mid", FAILP, FAILS, "q2n stock cut at 60 s (rc 124)"), "q4_big", FAILP, FAILS)
    dq = decide(o_)
    ok(dq[3][0] == "2C-SHAPES NOT DECIDED (q4_mid)", f"decide (q2n): the stock run cut by the deadline at q4_mid -> NOT DECIDED (q4_mid) {dq[3][:2]}")
    o_ = withq2(mkout("d-q2cutpass", {"q4_deep": known}), "q4_deep", PASSL, FAILS, "q2n stock cut at 60 s (rc 124)")
    ok(decide(o_)[3][0] == "2C-SHAPES PASS: flash_next, q4_mid, q4_big, q4_deep",
       "decide (q2n): a cut q2n pair where the gate run PASSED q2n does not matter (the pair only judges a failure)")
    o_ = withq2(mkout("d-q2fn", {"flash_next": {"pass": 84, "skip": 1, "fail": 1, "fails": ["prefill_fused_iq_test_q2n (FAIL: Failed 3 s)"]}}),
                "flash_next", FAILP, FAILS)
    ok(decide(o_)[3][0] == "2C-SHAPES FAIL (flash_next)", "decide (q2n): at the reference row q2n must pass (no excuse there)")
    o_ = withq2(mkout("d-q2two", {"q4_mid": {"pass": 82, "skip": 1, "fail": 3, "fails": q2f["fails"] + ["qsa_parity (FAIL: Failed)"]}}),
                "q4_mid", FAILP, FAILS)
    ok(decide(o_)[3][0] == "2C-SHAPES FAIL (q4_mid)", "decide (q2n): an upstream q2n beside another failure: still FAIL")
    for f in fails:
        say(f"SELFTEST FAIL: {f}")
    say(f"shape_rules0217 selftest: {n[0]} checks, {len(fails)} failure(s)")
    return 0 if not fails else 1


# ================================================================================================ main
def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sp = ap.add_subparsers(dest="cmd", required=True)
    p = sp.add_parser("plan")
    p.add_argument("--shapes", default=",".join(SHAPES))
    p.add_argument("--layers", type=int, default=LAYERS)
    p.add_argument("--recipe", default=RECIPE)
    p.add_argument("--vocab", type=int, default=8192)
    p.add_argument("--tokenizer-from")
    p.add_argument("--small-ple", action="store_true")
    p.add_argument("--json")
    p = sp.add_parser("disk")
    p.add_argument("--path", default=str(WS / "models"))
    p.add_argument("--need-gb", type=float, required=True)
    p.add_argument("--floor", type=float, default=FLOOR_GB)
    p = sp.add_parser("profile")
    p.add_argument("gguf")
    p.add_argument("pack")
    p.add_argument("--shipped", default=str(SHIPPED_PROFILE))
    p = sp.add_parser("cfg")
    p.add_argument("shape", choices=SHAPES)
    for x in ("--exe", "--gguf", "--pack", "--profile", "--log", "--cwd", "--manifest", "--out"):
        p.add_argument(x, required=True)
    p.add_argument("--base", default=str(BASE_CFG))
    p.add_argument("--no-ple", action="store_true")
    p = sp.add_parser("ctestlist")
    p.add_argument("build")
    p.add_argument("--out")
    p.add_argument("--json-in", help="a saved `ctest --show-only=json-v1` output instead of running it")
    p.add_argument("--require", help="(the stock builds) this entry must be registered; the GEO list is not judged")
    p = sp.add_parser("q2n")
    p.add_argument("dir")
    p.add_argument("--label", required=True)
    p = sp.add_parser("parity")
    p.add_argument("dir")
    p.add_argument("--names")
    p.add_argument("--label", required=True)
    p = sp.add_parser("envcheck")
    p.add_argument("exe")
    p.add_argument("config")
    p.add_argument("--out")
    p = sp.add_parser("chat")
    p.add_argument("url")
    p.add_argument("--out", required=True)
    p.add_argument("--max-tokens", type=int, default=32)
    p.add_argument("--timeout", type=float, default=300)
    p = sp.add_parser("guards")
    p.add_argument("file")
    p.add_argument("--shape", required=True, choices=SHAPES)
    p.add_argument("--out")
    p = sp.add_parser("manifest")
    p.add_argument("file")
    p.add_argument("--out")
    p = sp.add_parser("record")
    p.add_argument("--out", required=True)
    p = sp.add_parser("verify")
    p.add_argument("ready")
    p.add_argument("--quick", action="store_true", help="sizes only, no sha256")
    p = sp.add_parser("verdict")
    p.add_argument("outdir")
    p = sp.add_parser("decide")
    p.add_argument("outdir")
    p.add_argument("--quiet", action="store_true")
    p = sp.add_parser("window")
    p.add_argument("minutes", type=int)
    p.add_argument("--gate")
    p.add_argument("--gates")
    p = sp.add_parser("rules")
    p.add_argument("out")
    p = sp.add_parser("sizes")
    p.add_argument("--keep-max-gb", type=float, default=1.0)
    p.add_argument("--json")
    p = sp.add_parser("selftest")
    p.add_argument("dir")
    a = ap.parse_args()
    if a.cmd == "selftest":
        return selftest(Path(a.dir))
    return {"plan": cmd_plan, "disk": cmd_disk, "profile": cmd_profile, "cfg": cmd_cfg, "ctestlist": cmd_ctestlist,
            "parity": cmd_parity, "envcheck": cmd_envcheck, "chat": cmd_chat, "guards": cmd_guards, "manifest": cmd_manifest,
            "record": cmd_record, "verify": cmd_verify, "verdict": cmd_verdict, "sizes": cmd_sizes,
            "decide": cmd_decide, "window": cmd_window, "rules": cmd_rules, "q2n": cmd_q2n}[a.cmd](a)


if __name__ == "__main__":
    sys.exit(main())
