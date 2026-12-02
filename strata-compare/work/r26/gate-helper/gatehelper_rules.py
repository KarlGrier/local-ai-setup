#!/usr/bin/env python3
"""gatehelper_rules.py - r26 (written 2026-11-20 at the desk, NOT RUN on gate data; only its selftest ran, on stored and
synthetic data): THE HELPER GATE (Karl 11-20: "Bring the helper measurement forward, before the port switch: one short gap on
the daily (the result doesn't depend on the port). Arms, 4 v 4 on the adjusted metric: today's daily (full helper), the helper
limited to about half its slots, and no helper at all (main card and CPU only). Report decode for each and the cache hit split
(main / helper / PCIe / CPU)."). ONE GAP, THREE ARMS, all on engine-r23afetch (153ce47d3ef0, the daily's binary) with
configs/P028x.json as the base (make_configs_helper.py: the arms and THE ONLY CHANGES, checked key by key):
  H   (tag letter H)  the daily exactly as served (gate 2B's arm B: P028x's test form + INSTR), --expert-cache-device1 3300
  HH  (tag letter M)  H with --expert-cache-device1 1650 (about half the helper's slots)
  H0  (tag letter Z)  H with CUDA_VISIBLE_DEVICES = the RTX 5080 alone and no --expert-cache-device1 (main card and CPU only)
MEASUREMENTS ONLY: 8080 stays the daily, nothing switches, nothing is built, no served config changes. Built from the reviewed
decode machinery of work/r26/gate-0217s2d/ (its copy of gate 2B's decode part), COPIED, never edited: base_rules0217s2d.py
here is that gate's gate0217s2d_rules.py byte for byte (sha256 c64e90947aa2, checked by the selftest and named in the .ready);
this file imports it for gate 2B's decode rule (dec_rows / adj_at / decode_line: the seeded six, the acceptance-adjusted metric
with both guards, the verdict at slopes 2.3 / 3.03 / 4.2, the noise model - r24's ADJ), the start counting (start_counts),
the working window (window_ok: gate 2B's, weekday 07:00-18:00), the client check and the prompt plan. The driver freezes this
text (and the sha256 of every file the gap runs) into the gate's rules.txt before the gap opens; `decide` flags a later change.

THE ORDER (12 decode starts, an interleaved ABAB-style order across the three arms, 2B's / 2D's idea):
  H1 M2 Z3 Z4 M5 H6 H7 M8 Z9 Z10 M11 H12   (H = H, M = HH, Z = H0; every arm 4 starts, each arm's starts spread over the gap)
then THE NEEDLE STARTS (INFO): sH1 sM1 sZ1 - one fresh server of each arm with gate 2B's short prompts (prompt_client.py --short,
the reviewed client byte for byte: 12 cold prompts of ~300-900 tokens, each with a code to find; every answer checked, as 2B).
Each start a fresh test server (with_server.sh), confirm_client.py --set main (the seeded six: think-s1, code-s1, W3-s1, R1-s1,
R4-s1, R4-s2), the decode instrumentation on.

THE DECODE RULE (gate 2B's, UNCHANGED IN METHOD; base_rules0217s2d.decode_line, the strict rule's words): HH vs H and H0 vs H,
each 4 v 4. Per start t = generated / windows and m = generated ms / windows (r24 start_stats); adjusted time = m - SLOPE x
(t - H's mean t); adjusted tok/s = 1000 x H's mean t / the mean adjusted time; noise = max(the larger half-range, 2 SE of the
difference from the pooled per-start sd - at least the fit's 0.29 % -, the 0.3 % floor). THE TWO GUARDS: (1) acceptance beyond
2 SE (sd at least 3.15 %) -> NOT DECIDED; (2) the window-width mix at equal acceptance beyond 2 SE (sd at least 0.33 %) -> JUDGED
ON RAW tok/s (1.6 % floor). Each slope's word BETTER / WITHIN NOISE / SLOWER; the decision: FASTER (BETTER at every slope) /
SLOWER (SLOWER at every slope) / WITHIN NOISE (no slope SLOWER, not all BETTER) / NOT DECIDED (the words differ across the
slopes with a SLOWER among them, the acceptance guard, fewer than 4 counted starts a side). Reported per arm: raw tok/s and the
adjusted tok/s at the three slopes (all at H's tokens/window).

THE CACHE HIT SPLIT (per arm: fractions of ALL ROUTED decode entries, the mean over the counted requests - every engine run's
lines in every counted decode start; the pooled sums as INFO). From the daily's source (strata-r22p028x's object store at
r23-adaptfetch f381bfdf, the tree engine-r23afetch was built from; src/core/expert_source.cpp expert_pool_dispatch, the
window path a native pack takes; src/program/generate.cpp the per-request lines):
  every routed entry (token x expert) of a decode window gets a kind (expert_source.cpp:4986-5113): 0 = the main card's cache
  holds it (++cache_hits, :5212), 1 = the PCIe share copies its blob for the main card to read (++offload_entries, :5213),
  2 = a helper GPU computes it (RemoteExperts::begin claims a row the helper's cache holds, :5113; ++offload_entries, :5213),
  -1 = the CPU pool computes it (++cache_refused, :5222), -2 = a tail-skipped expert (off: STRATA_ROUTE_TAIL_SKIP=0).
  "decode expert cache hit rate: X% (HITS hits / LOOKUPS lookups); N more read by the GPU over PCIe or from another GPU (P% of
  all R routed)" (generate.cpp:17799-17808): HITS = cache_hits, LOOKUPS = hits + admitted + refused, N = offload_entries,
  R = LOOKUPS + N, each the decode's own (the baselines decode_hits0 / decode_look0 / offload0 at :16281-16286, after the
  prompt). So EXACTLY: main = HITS / R; CPU = (LOOKUPS - HITS) / R; offloaded (PCIe + helper) = N / R (H0: no helper, so
  PCIe = N / R exactly).
  "CUDA1: E expert entries, ..." (generate.cpp:17958-17966): E = RemoteExperts::computed() (remote_experts.cpp:297, one per
  claimed row - the same unit as a kind-2 entry) since the REQUEST began (remote_before at generate.cpp:14351, before the
  prompt): it also holds the helper's rows of the prompt's own windows (a fresh read of up to --short-read 64 tokens runs in
  windows; the chunked prompt path takes helper blobs through RemotePrefillSource, which counts no row). There is no
  decode-only helper counter, so THE HELPER / PCIe SPLIT IS DERIVED:
    helper = min(E, N - Pd) / R,   PCIe = (N - min(E, N - Pd)) / R
  with Pd = the decode timing line's "PCIe p" (per layer-window, distinct experts fetched: ++pcie_experts once per fetched blob,
  expert_source.cpp:5048) x windows x 48 layers - a lower bound on the PCIe entries. The helper share is therefore an upper
  bound (its prompt-window rows included, at most min(prompt read, 64) x 480 routed rows a request: INFO), the PCIe share a
  lower bound; main and CPU are exact. A request with no CUDA1 line has helper = 0 (H0 must print none; H / HH must).
  (Real data, 2B's stored daily starts: B1's first request R = 642240, main 75.57 %, CPU 7.39 %, offloaded 17.04 % =
  helper 13.05 % + PCIe 3.99 %.)

START LINES ON EVERY COUNTED START (REQUIRED via startlines_all; sl_TAG = armlines on the start's engine-log slice): H / HH:
"CUDA1: N additional experts" with N = 3300 / 1650 and "CUDA1 context ready"; H0: no "CUDA1" line at all; every arm: "GPU 0:
NVIDIA GeForce RTX 5080", "expert cache auto: ... -> N slots" and "expert cache N slots" (the main card's cache: the resolved
slots are reported per start; arms whose main-card slots differ -> a FLAG, as the main cache is a byte budget capped by free
VRAM), "MiB of VRAM free with everything loaded". VRAM per card (INFO): those lines and an nvidia-smi reading (uuid, used,
total) taken inside each start's chain after the server is ready.
START GATES (every server start; 2D's rule): env_TAG (port0211_rules.py envcheck --ngpu 2 | 1 --pins), fenv_TAG (this file's
armenv: exactly one engine of the daily's binary, every config env key - CUDA_VISIBLE_DEVICES among them - in the engine and
its server, no fetch / instrumentation / device key behind the config, the engine's --expert-cache-device1 as the config's
(none for H0), the parent server.py names the config), line_TAG (the fetch=2 start line), fatal_TAG: a FAIL = FAIL (named);
foreign_ / void_ / swap_ (THE STANDING SWAP RULE) / rc_ / timeout_ / mem_ (MemAvailable < 12 GB twice): the start is LEFT OUT.
THE KERNEL-ERROR STOP: the starts named by kstop / kfail are not counted; the result says "stopped" and is NOT DECIDED.
REQUIRED (decide): build_daily, cfg, client_ok, reqplan, promptplan, lost_answers, lossless_H / lossless_HH / lossless_H0,
startlines_all. INFO: admits_ARM (the fetch admissions), cont_ARM (the continuations), needles, VRAM, pcie_TAG.

THE RESULT (verdict.txt, six lines; decision.txt / .json; result-line.txt):
  1  HELPER GATE: HH vs H <FASTER | SLOWER | WITHIN NOISE | NOT DECIDED>, H0 vs H <...> (decode, 4 v 4 ...) - or
     HELPER GATE FAIL (named) / HELPER GATE NOT DECIDED (named) when a REQUIRED check failed / is missing or a stop came
  2  DECODE per arm: raw tok/s and adjusted tok/s at 2.3 / 3.03 / 4.2 (each against H: the change, the noise, the word)
  3  HIT SPLIT per arm: main / helper / PCIe / CPU (% of all routed decode entries, means over the counted requests)
  4  MAIN CACHE AND VRAM per arm (the resolved slots, the helper's experts, VRAM free / used per card)
  5  NEEDLES (INFO) and the FLAGS
  6  NOTHING SWITCHES

Subcommands (the driver calls them; Python: .venv/bin/python -I -B, nice 19):
  armenv EXE CONFIG --sha S --letter L [--dump F] [--mock-env F] / armlines ENGLOG --letter L [--vram CSV] [--out JSON] /
  split ENGLOG --letter L / window MINUTES / client FILE / promptplan OUT / order dec|short|all / rules OUT / decide OUTDIR /
  selftest SCRATCH   (every gate subcommand also takes --gate --gates)
"""
from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import importlib.util
import json
import os
import re
import shutil
import sys
from pathlib import Path

sys.dont_write_bytecode = True
WS = Path("/home/USER/ai-speed-testing/strata-compare")
GD = WS / "work/r26/gate-helper"
BASE = GD / "base_rules0217s2d.py"
BASE_SRC = WS / "work/r26/gate-0217s2d/gate0217s2d_rules.py"
BASE_SHA12 = "c64e90947aa2"            # (2D-v17's .ready: "rules c64e90947aa2")
MK = GD / "make_configs_helper.py"
PC = GD / "prompt_client.py"
S2B_OUT = WS / "results/r25/gate-0216s2b"   # (the selftest: 2B's stored gate - its B arm IS the daily as served)
B_SHA = "153ce47d3ef0"
GPU_5080 = "GPU-UUID-RTX5080"
GPU_4060TI = "GPU-UUID-RTX4060TI"
ARMS = ("H", "M", "Z")
ARMNAME = {"H": "H", "M": "HH", "Z": "H0"}
CFGNAME = {"H": "H.json", "M": "HH.json", "Z": "H0.json"}
NGPU = {"H": 2, "M": 2, "Z": 1}
DEV1 = {"H": "3300", "M": "1650", "Z": None}
DEC_ORDER = ("H1", "M2", "Z3", "Z4", "M5", "H6", "H7", "M8", "Z9", "Z10", "M11", "H12")
SHORT_ORDER = ("sH1", "sM1", "sZ1")
N_LAYERS = 48
ROUTE_K = 10
SHORT_READ = 64
SLOPES = (2.3, 3.03, 4.2)
MIN_DEC = 4
REQUIRED = ["build_daily", "cfg", "client_ok", "reqplan", "promptplan", "lost_answers", "lossless_H", "lossless_HH",
            "lossless_H0"]
START_FAIL = ("env_", "fenv_", "line_", "fatal_")
START_VOID = ("foreign_", "void_", "swap_", "rc_", "timeout_", "mem_")
BEHIND = ("STRATA_ADAPT_FETCH", "STRATA_ADAPT_FETCH_VERIFY", "STRATA_ADAPT_CHECKRES", "STRATA_ADAPT_FETCH_MIN",
          "STRATA_ADAPT_FETCH_MARGIN", "STRATA_DEBUG", "STRATA_DECODE_TIMING", "STRATA_SPEC_DEPTH", "STRATA_PRIMARY_DEVICE",
          "STRATA_ROUTE_TAIL_SKIP", "STRATA_PCIE_MIN1", "STRATA_PCIE_BALANCE", "STRATA_DEC_BATCH", "STRATA_DISJOINT_ADAPT",
          "CUDA_VISIBLE_DEVICES")
GATE_TAG_RE = re.compile(r" \[ghelp \d\d-\d\d \d\d:\d\d(?::\d\d)?\]$")
NEXT_LINE = ("NOTHING SWITCHES: the helper gate measures the daily with its helper full, half and off; what to do with the "
             "helper is Karl's call")
HIT_RE = re.compile(r"decode expert cache hit rate: [\d.]+% \((\d+) hits / (\d+) lookups\)(?:; (\d+) more read by the GPU over "
                    r"PCIe or from another GPU \([\d.]+% of all (\d+) routed\))?")
CUDA1_RE = re.compile(r"strata serve: CUDA1: (\d+) expert entries")
TIMING_RE = re.compile(r"strata decode timing: (\d+) windows, avg T ([\d.]+),.*?per layer-window: CPU experts ([\d.]+) \(([\d.]+) "
                       r"entries\), VRAM hits ([\d.]+), PCIe ([\d.]+)")
PROMPT_RE = re.compile(r"strata serve: prompt (\d+) tokens = (\d+) reused \+ (?:\d+ of )?(\d+) read")
DEV1_LINE_RE = re.compile(r"strata generate: CUDA1: (\d+) additional experts, ([\d.]+) GiB")
DEV1_CTX_RE = re.compile(r"CUDA1 context ready, ([\d.]+) GiB free")
AUTO_RE = re.compile(r"expert cache auto: ([\d.]+) GiB free, (\d+) MiB reserved.*?-> (\d+) slots")
SLOTS_RE = re.compile(r"strata generate: expert cache (\d+) slots, ([\d.]+) GiB of VRAM")
FREE_RE = re.compile(r"strata serve: (\d+) MiB of VRAM free with everything loaded")
GPU0_LINE = "GPU 0: NVIDIA GeForce RTX 5080"
RULE_FILES = [GD / "gap-gatehelper.sh", GD / "gatehelper_rules.py", BASE, MK, PC, GD / "gate-start.sh", BASE_SRC,
              WS / "configs/P028x.json", WS / "work/r25/gate-0216s2b/prompt_client.py",
              WS / "work/r23/switch-gap/switch_rules.py", WS / "work/r23/port0211_rules.py", WS / "work/r22/g17_rules.py",
              WS / "work/r24/gaps/r24_rules.py", WS / "work/r23/afetch-gap/afetch_rules.py", WS / "work/r23/basalt_fix_rules.py",
              WS / "work/r23/basalt_rules.py", WS / "work/r23/sampled-qwen/sq.py",
              WS / "work/r23/confirm-0213/confirm0213_rules.py", WS / "work/r23/confirm-0213/confirm_client.py",
              WS / "bringup/lib/run.sh", WS / "bringup/lib/with_server.sh", WS / "bringup/lib/srv.sh", WS / "bringup/lib/guard.py",
              WS / "bringup/lib/kcheck.sh", WS / "bringup/patchtest.sh", WS / "work/r22/gap9_verdicts.py",
              WS / "work/r22/port_gap4.sh", WS / "work/r24/schedule/workwin.py", WS / "results/r25/gate-0216s1/coldplan.json",
              WS / "engine-r23afetch/SHA256", WS / "strata-r22p028x/serve/server.py"]
_M = {}


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def base():
    """the 2D-v17 rules, copied byte for byte (gate 2B's decode rule, the window, the client and plan checks): read-only"""
    if "base" not in _M:
        _M["base"] = load("base_rules0217s2d_ghelp", BASE)
    return _M["base"]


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


def read_jsonl(p):
    return base().read_jsonl(p)


def letter(tag):
    return tag[1] if tag.startswith("s") else tag[0]


def start_counts(g, tag):
    """(counts, why) - the base's (2B's) rule: env_TAG PASS and no start gate FAILed"""
    return base().start_counts(g, tag)


def all_tags():
    return list(DEC_ORDER) + list(SHORT_ORDER)


def stop_tags(g):
    """the starts a kernel-error stop names (kstop / kfail details: 'during TAG' / 'after TAG')"""
    out = set()
    for k in ("kstop", "kfail"):
        if k in g:
            out |= set(re.findall(r"(?:during|after) ([A-Za-z0-9]+)", g[k][1]))
    return out


def counted(o, g, tags, stops=()):
    return [t for t in tags if (Path(o) / "englog" / f"{t}.englog").exists() and start_counts(g, t)[0] and t not in stops]


# ------------------------------------------------------------------------------------------------ armenv (every start)
def proc_env(pid):
    return base().proc_env(pid)


def armenv_problems(procs, cfg_path, cfg, want_sha, lt):
    """procs: [(pid, env, sha12, argv, parent_argv, parent_env)]"""
    bad = []
    if len(procs) != 1:
        bad.append(f"{len(procs)} running engine(s) of {cfg['exe']} (want exactly 1: this arm's)")
    want = dict(cfg.get("env", {}))
    for pid, env, sha12, argv, pargv, penv in procs:
        if sha12 != want_sha:
            bad.append(f"pid {pid}: binary sha256 {sha12} is not {want_sha}")
        for where, e in (("engine", env), ("server", penv)):
            bad += [f"{where} {k}={e.get(k, 'unset')} (want {v})" for k, v in want.items() if e.get(k) != v]
            bad += [f"{where} {k}={e[k]} set behind the config" for k in BEHIND if k not in want and k in e]
        ng = len([x for x in env.get("CUDA_VISIBLE_DEVICES", "").split(",") if x])
        if ng != NGPU[lt]:
            bad.append(f"pid {pid}: {ng} GPU(s) visible to the engine (want {NGPU[lt]} for {ARMNAME[lt]})")
        d1 = [argv[i + 1] for i, x in enumerate(argv[:-1]) if x == "--expert-cache-device1"]
        if d1 != ([DEV1[lt]] if DEV1[lt] else []):
            bad.append(f"pid {pid}: --expert-cache-device1 {d1 or 'absent'} (want {DEV1[lt] or 'absent'} for {ARMNAME[lt]})")
        if cfg.get("server") not in pargv:
            bad.append(f"pid {pid}: its parent is not {cfg.get('server')}")
        if "--config" not in pargv or pargv[pargv.index("--config") + 1:pargv.index("--config") + 2] != [str(cfg_path)]:
            bad.append(f"pid {pid}: its parent's --config is not {cfg_path}")
    return bad


def cmd_armenv(a):
    cfg_path = os.path.abspath(a.config)
    cfg = json.loads(Path(cfg_path).read_text())
    exe = os.path.realpath(a.exe)
    procs = []
    if a.mock_env:
        for p in json.loads(Path(a.mock_env).read_text())["procs"]:
            procs.append((p.get("pid", "mock"), p.get("env", {}), p.get("sha12"), p.get("argv", []), p.get("parent_argv", []),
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
                procs.append((d.name, env, sha(d / "exe", 12), argv, pargv, penv))
            except (OSError, ValueError, IndexError):
                continue
    if getattr(a, "dump", None):
        keep = lambda e: {k: v for k, v in e.items() if k.startswith("STRATA_") or k == "CUDA_VISIBLE_DEVICES"}   # noqa: E731
        Path(a.dump).write_text(json.dumps({"config": cfg_path, "exe": exe, "procs": [
            {"pid": p, "sha12": s, "engine": keep(e), "argv": av, "server": keep(pe)} for p, e, s, av, _pa, pe in procs]},
            indent=1) + "\n")
    bad = armenv_problems(procs, cfg_path, cfg, a.sha, a.letter)
    line = (f"ARM ENV OK: 1 engine, binary {a.sha}, {ARMNAME[a.letter]}: {NGPU[a.letter]} GPU(s) visible, --expert-cache-device1 "
            f"{DEV1[a.letter] or 'absent'}, every config env key in the engine and its server, the parent server.py names the "
            "config" if not bad else "ARM ENV FAILED - this start is not the arm: " + "; ".join(bad))
    print(line)
    gate(a, "PASS" if not bad else "FAIL", line[:400])
    return 0 if not bad else 1


# ------------------------------------------------------------------------------------------------ start lines, VRAM
def read_vram(p):
    """an nvidia-smi --query-gpu=uuid,name,memory.used,memory.total csv (noheader, nounits) -> {card: (used, total)}"""
    out = {}
    try:
        txt = Path(p).read_text(errors="replace")
    except OSError:
        return out
    for line in txt.splitlines():
        f = [x.strip() for x in line.split(",")]
        if len(f) >= 4 and f[2].isdigit() and f[3].isdigit():
            out["5080" if f[0] == GPU_5080 else "4060ti" if f[0] == GPU_4060TI else f[0]] = (int(f[2]), int(f[3]))
    return out


def armlines_state(text, lt, vram=None):
    """(ok, line, data): the arm's start lines in a start's engine-log slice (the docstring's START LINES)"""
    bad = []
    d1 = DEV1_LINE_RE.findall(text)
    m_auto, m_slots, m_free, m_ctx = AUTO_RE.search(text), SLOTS_RE.search(text), FREE_RE.search(text), DEV1_CTX_RE.search(text)
    data = {"auto_slots": int(m_auto.group(3)) if m_auto else None, "auto_free_gib": float(m_auto.group(1)) if m_auto else None,
            "slots": int(m_slots.group(1)) if m_slots else None, "slots_gib": float(m_slots.group(2)) if m_slots else None,
            "free_mib": int(m_free.group(1)) if m_free else None,
            "dev1_experts": int(d1[0][0]) if d1 else None, "dev1_gib": float(d1[0][1]) if d1 else None,
            "dev1_free_gib": float(m_ctx.group(1)) if m_ctx else None, "vram": vram or {}}
    if GPU0_LINE not in text:
        bad.append(f"no '{GPU0_LINE}' line")
    if not m_auto or not m_slots:
        bad.append("no main-card expert cache lines (auto / slots)")
    if not m_free:
        bad.append("no 'MiB of VRAM free with everything loaded' line")
    if DEV1[lt]:
        if [x[0] for x in d1] != [DEV1[lt]]:
            bad.append(f"CUDA1 additional experts {[x[0] for x in d1] or 'none'} (want [{DEV1[lt]}])")
        if not m_ctx:
            bad.append("no 'CUDA1 context ready' line")
    elif "CUDA1" in text:
        bad.append("a CUDA1 line on a no-helper start: " + next(x for x in text.splitlines() if "CUDA1" in x)[:120])
    line = (f"{ARMNAME[lt]}: main cache {data['slots']} slots ({data['slots_gib']} GiB; auto -> {data['auto_slots']}), "
            f"helper {data['dev1_experts'] or 'none'}" + (f" ({data['dev1_gib']} GiB)" if data["dev1_gib"] else "")
            + f", {data['free_mib']} MiB free on the 5080 after loading"
            + "".join(f"; nvidia-smi {k} {u}/{t} MiB" for k, (u, t) in sorted((vram or {}).items())))
    return not bad, (line if not bad else f"START LINES FAILED ({ARMNAME[lt]}): " + "; ".join(bad) + f" [{line}]"), data


def cmd_armlines(a):
    text = Path(a.englog).read_text(errors="replace") if Path(a.englog).exists() else ""
    vram = read_vram(a.vram) if getattr(a, "vram", None) else {}
    ok, line, data = armlines_state(text, a.letter, vram)
    if not text:
        ok, line = False, "no start log"
    if getattr(a, "out", None):
        Path(a.out).write_text(json.dumps(data, indent=1) + "\n")
    print(line + (" -> PASS" if ok else " -> FAIL"))
    gate(a, "PASS" if ok else "FAIL", line[:400])
    return 0


def startlines_all(o, g, stops=()):
    cp = counted(o, g, all_tags(), stops)
    if not cp:
        return "NOT-DECIDED", "startlines_all: no counted start"
    miss = [t for t in cp if f"sl_{t}" not in g]
    bad = [t for t in cp if f"sl_{t}" in g and g[f"sl_{t}"][0] != "PASS"]
    if bad:
        return "FAIL", f"startlines_all: {len(bad)} of {len(cp)} counted starts fail ({', '.join(bad)}) - first: {g['sl_' + bad[0]][1][:260]}"
    if miss:
        return "NOT-DECIDED", f"startlines_all: {len(miss)} of {len(cp)} counted starts were not checked ({', '.join(miss)})"
    return "PASS", (f"startlines_all: {len(cp)} of {len(cp)} counted starts - each arm's helper lines (H 3300, HH 1650, H0 no CUDA1 "
                    "line), the 5080 and its main cache lines")


# ------------------------------------------------------------------------------------------------ the cache hit split
def parse_requests(text):
    """every engine run's decode lines in an engine-log slice: [{hits, look, off, R, E, pd, w, T, read}] (the docstring)"""
    recs, pend = [], {}
    for line in text.splitlines():
        m = TIMING_RE.search(line)
        if m:
            pend["timing"] = (int(m.group(1)), float(m.group(2)), float(m.group(6)))
            continue
        m = PROMPT_RE.search(line)
        if m:
            pend["read"] = int(m.group(3))
            continue
        m = HIT_RE.search(line)
        if m:
            h, lk = int(m.group(1)), int(m.group(2))
            off = int(m.group(3)) if m.group(3) else 0
            R = int(m.group(4)) if m.group(4) else lk
            w, T, p = pend.get("timing", (None, None, None))
            recs.append({"hits": h, "look": lk, "off": off, "R": R, "E": None, "w": w, "T": T,
                         "pd": round(p * w * N_LAYERS) if w else None, "read": pend.get("read")})
            pend = {}
            continue
        m = CUDA1_RE.search(line)
        if m and recs and recs[-1]["E"] is None:
            recs[-1]["E"] = int(m.group(1))
    return recs


def split_of(r):
    """(the four fractions of R, the problems): main and CPU exact; helper = min(E, N - Pd) and PCIe = the rest (derived)"""
    R, off = r["R"], r["off"]
    bad = []
    if R <= 0 or R != r["look"] + off:
        bad.append(f"routed {R} is not lookups {r['look']} + offloaded {off}")
        R = max(1, r["look"] + off)
    E = r["E"] or 0
    pd = r["pd"] if r["pd"] is not None else 0
    helper = min(E, max(0, off - pd))
    pcie = off - helper
    return {"main": r["hits"] / R, "helper": helper / R, "pcie": pcie / R, "cpu": (r["look"] - r["hits"]) / R,
            "off": off / R, "E_req": E / R, "pd": pd / R,
            "prompt_bound": (min(r["read"], SHORT_READ) * N_LAYERS * ROUTE_K / R) if r.get("read") is not None else None}, bad


def arm_split(o, tags, lt):
    """(data, problems) over the counted decode starts of one arm: means over the requests (and the pooled sums)"""
    reqs, bad = [], []
    for t in tags:
        p = Path(o) / "englog" / f"{t}.englog"
        recs = parse_requests(p.read_text(errors="replace")) if p.exists() else []
        if not recs:
            bad.append(f"{t}: no decode hit-rate line")
        for r in recs:
            if DEV1[lt] and r["E"] is None:
                bad.append(f"{t}: a request without its CUDA1 line ({ARMNAME[lt]} has a helper)")
            if not DEV1[lt] and r["E"] is not None:
                bad.append(f"{t}: a CUDA1 line on a no-helper start")
            if r["w"] is None:
                bad.append(f"{t}: a request without its decode timing line")
            s, b = split_of(r)
            bad += [f"{t}: {x}" for x in b]
            reqs.append((r, s))
    if not reqs:
        return None, bad
    n = len(reqs)
    mean_of = lambda k: sum(s[k] for _, s in reqs) / n   # noqa: E731
    pool_R = sum(r["R"] for r, _ in reqs)
    pooled = {"main": sum(r["hits"] for r, _ in reqs) / pool_R, "cpu": sum(r["look"] - r["hits"] for r, _ in reqs) / pool_R,
              "off": sum(r["off"] for r, _ in reqs) / pool_R}
    pb = [s["prompt_bound"] for _, s in reqs if s["prompt_bound"] is not None]
    return {"n": n, "main": mean_of("main"), "helper": mean_of("helper"), "pcie": mean_of("pcie"), "cpu": mean_of("cpu"),
            "off": mean_of("off"), "E_req": mean_of("E_req"), "pd": mean_of("pd"), "pooled": pooled,
            "prompt_bound": sum(pb) / len(pb) if pb else None}, bad


def split_txt(d):
    if not d:
        return "no counted request"
    return (f"main {100 * d['main']:.2f} % / helper {100 * d['helper']:.2f} % / PCIe {100 * d['pcie']:.2f} % / CPU "
            f"{100 * d['cpu']:.2f} % ({d['n']} requests)")


def cmd_split(a):
    text = Path(a.englog).read_text(errors="replace")
    recs = parse_requests(text)
    for r in recs:
        s, b = split_of(r)
        print(f"R {r['R']}: main {100 * s['main']:.2f} %, helper {100 * s['helper']:.2f} %, PCIe {100 * s['pcie']:.2f} %, CPU "
              f"{100 * s['cpu']:.2f} %" + (f" PROBLEM {b}" if b else ""))
    return 0


# ------------------------------------------------------------------------------------------------ the base's checks
def cmd_window(a):
    return base().cmd_window(a)


def cmd_client(a):
    ok, line = base().client_state(a.file)
    print(line)
    gate(a, "PASS" if ok else "FAIL", line[:300])
    return 0 if ok else 1


def cmd_promptplan(a):
    ok, line = base().promptplan_state(a.out)
    print(line)
    gate(a, "PASS" if ok else "FAIL", line[:400])
    return 0 if ok else 1


def cmd_order(a):
    print(" ".join(DEC_ORDER if a.kind == "dec" else SHORT_ORDER if a.kind == "short" else all_tags()))
    return 0


def rules_text():
    shas = "\n".join(f"  {p.relative_to(WS)} {sha(p, 16) if p.exists() else 'MISSING'}" for p in RULE_FILES)
    return (__doc__.strip() + "\n\nThe files this gate runs, imports or reads as configs (sha256, first 16 hex, at the freeze):\n"
            + shas + "\n")


def cmd_rules(a):
    Path(a.out).write_text(rules_text())
    print(f"rules frozen into {a.out} ({len(RULE_FILES)} files' sha256)")
    return 0


# ------------------------------------------------------------------------------------------------ needles (INFO)
def needles(o, g, stops=()):
    cnt = {lt: [0, 0] for lt in ARMS}
    wrong = []
    for t in SHORT_ORDER:
        if not start_counts(g, t)[0] or t in stops:
            continue
        for r in read_jsonl(Path(o) / "short" / t / "rec.jsonl"):
            if r.get("finish") == "error" or not r.get("eng"):
                continue
            cnt[letter(t)][1] += 1
            cnt[letter(t)][0] += bool(r.get("answer_ok"))
            if not r.get("answer_ok"):
                wrong.append(f"{t} {r.get('name')} ({str(r.get('content', ''))[:24]!r})")
    line = ("NEEDLES (INFO, as 2B: the short prompts' codes, one start an arm): " + ", ".join(
        f"{ARMNAME[lt]} {cnt[lt][0]}/{cnt[lt][1]}" for lt in ARMS) + " right"
        + (f"; wrong: {'; '.join(wrong[:6])}" + (f" (+{len(wrong) - 6} more)" if len(wrong) > 6 else "") if wrong else ""))
    flag = (f"needles: an arm answered more checks wrong than H ({', '.join(f'{ARMNAME[lt]} {cnt[lt][1] - cnt[lt][0]}' for lt in ARMS)} wrong)"
            if any(cnt[lt][1] - cnt[lt][0] > cnt["H"][1] - cnt["H"][0] for lt in ("M", "Z")) else "")
    return line, cnt, flag


# ------------------------------------------------------------------------------------------------ the decision
def arm_tags(lt):
    return [t for t in DEC_ORDER if t[0] == lt]


def decide(o):
    o = Path(o)
    g = read_gates(o)
    B = base()
    stops = stop_tags(g)
    fails, nd, flags, info = [], [], [], []
    st = lambda k: g.get(k, ("MISSING", ""))[0]   # noqa: E731
    for k in REQUIRED:
        if st(k) == "FAIL":
            fails.append(f"{k} FAIL ({g[k][1][:140]})")
        elif st(k) != "PASS":
            nd.append(f"{k} {st(k)}")
    slv, sll = startlines_all(o, g, stops)
    if slv == "FAIL":
        fails.append(sll[:240])
    elif slv != "PASS":
        nd.append(sll[:200])
    for t in all_tags():
        if t in stops:
            continue
        for p in START_FAIL:
            if st(f"{p}{t}") == "FAIL":
                fails.append(f"{p}{t} FAIL ({g[f'{p}{t}'][1][:120]})")
        for p in START_VOID:
            if st(f"{p}{t}") == "FAIL":
                info.append(f"{t} left out ({p}{t})")
    if "kfail" in g or "kstop" in g:
        nd.append("a kernel-error stop (" + "; ".join(g[k][1][:120] for k in ("kstop", "kfail") if k in g) + ")")
    if "priority" in g and st("priority") == "FAIL":
        nd.append(f"stopped by the priority rule ({g['priority'][1][:120]})")
    # -- decode, each arm against H (gate 2B's method, the base's decode_line)
    cmp_ = {}
    for lt in ("M", "Z"):
        bt = [t for t in arm_tags("H") if t not in stops]
        xt = [t for t in arm_tags(lt) if t not in stops]
        dv, lines, dd = B.decode_line(o, g, btags=bt, xtags=xt, bname="H", xname=ARMNAME[lt])
        cmp_[lt] = (dv, lines, dd)
        if dd.get("flag"):
            flags.append(f"{ARMNAME[lt]}: {dd['flag']}")
    # -- per arm raw / adjusted, the split, the main cache, VRAM
    rows, _ = B.dec_rows(o, g, [t for t in arm_tags("H") if t not in stops])
    raw = {lt: (B.dec_rows(o, g, [t for t in arm_tags(lt) if t not in stops])[0]) for lt in ARMS}
    split, sbad, cache = {}, [], {}
    for lt in ARMS:
        cp = counted(o, g, arm_tags(lt), stops)
        split[lt], b = arm_split(o, cp, lt)
        sbad += b
        cache[lt] = []
        for t in counted(o, g, [x for x in all_tags() if letter(x) == lt], stops):
            p = o / "englog" / f"{t}.lines.json"
            if p.exists():
                cache[lt].append((t, json.loads(p.read_text())))
    if sbad:
        fails.append("the hit split's lines: " + "; ".join(sbad[:4]) + (f" (+{len(sbad) - 4} more)" if len(sbad) > 4 else ""))
    slots = {lt: sorted({d.get("slots") for _, d in cache[lt]} - {None}) for lt in ARMS}
    allslots = sorted(set(x for v in slots.values() for x in v))
    if len(allslots) > 1:
        flags.append("the main card's resolved cache differs across the arms (" + ", ".join(
            f"{ARMNAME[lt]} {'/'.join(map(str, slots[lt])) or '-'}" for lt in ARMS) + " slots): --expert-cache auto is a byte "
            "budget capped by free VRAM, so the helper's absence moved it; the decode differences include that")
    nl, ncnt, nflag = needles(o, g, stops)
    if nflag:
        flags.append(nflag)
    # -- the lines
    def adj_of(lt):
        if lt == "H":
            d = cmp_["M"][2] if cmp_["M"][2].get("per_slope") else cmp_["Z"][2]
            return [p["base"] for p in d.get("per_slope") or []]
        return [p["arm"] for p in cmp_[lt][2].get("per_slope") or []]
    def raw_of(lt):
        r = [x["tok_s"] for x in raw[lt]]
        return sum(r) / len(r) if r else None
    def dec_arm(lt):
        rv, av = raw_of(lt), adj_of(lt)
        s = f"{ARMNAME[lt]} raw {rv:.2f} tok/s" if rv is not None else f"{ARMNAME[lt]} raw -"
        s += (", adjusted " + " / ".join(f"{x:.2f}" for x in av) + " at 2.3 / 3.03 / 4.2") if av else ", adjusted -"
        s += f" ({len(raw[lt])} starts)"
        if lt != "H" and cmp_[lt][2].get("per_slope"):
            dd = cmp_[lt][2]
            s += (" vs H: " + ", ".join(f"{100 * p['change']:+.2f} % (noise {100 * p['noise']:.2f} %) {p['word']}" for p in dd["per_slope"])
                  + f"; raw {100 * dd['raw']['change']:+.2f} % {dd['raw']['word']} -> {cmp_[lt][0]}")
        elif lt != "H":
            s += f" vs H: {cmp_[lt][0]}"
        return s
    l2 = "DECODE (gate 2B's method, 4 v 4 on the seeded six, adjusted at H's tokens/window): " + "; ".join(dec_arm(lt) for lt in ARMS)
    l3 = ("HIT SPLIT (% of all routed decode entries, the mean over the counted requests; main and CPU exact, helper / PCIe "
          "derived - helper = min(CUDA1 entries, offloaded - PCIe experts), an upper bound): "
          + "; ".join(f"{ARMNAME[lt]} {split_txt(split[lt])}" for lt in ARMS))
    def cache_txt(lt):
        if not cache[lt]:
            return f"{ARMNAME[lt]} -"
        d0 = cache[lt][0][1]
        fr = sorted({d.get("free_mib") for _, d in cache[lt]} - {None})
        vr = {}
        for _, d in cache[lt]:
            for k, (u, tt) in (d.get("vram") or {}).items():
                vr.setdefault(k, []).append(u)
        return (f"{ARMNAME[lt]} main {'/'.join(map(str, slots[lt])) or '-'} slots (auto -> {d0.get('auto_slots')}, "
                f"{d0.get('slots_gib')} GiB), helper {d0.get('dev1_experts') or 'none'}"
                + (f" ({d0.get('dev1_gib')} GiB)" if d0.get("dev1_gib") else "")
                + f", 5080 free after loading {'/'.join(map(str, fr)) or '-'} MiB"
                + "".join(f", nvidia-smi {k} used {min(v)}-{max(v)} MiB" for k, v in sorted(vr.items())))
    l4 = "MAIN CACHE AND VRAM (each counted start's log; nvidia-smi after the server was ready): " + "; ".join(cache_txt(lt) for lt in ARMS)
    words = {lt: cmp_[lt][0] for lt in ("M", "Z")}
    head = f"HH vs H {words['M']}, H0 vs H {words['Z']} (decode, 4 v 4 on the seeded six, gate 2B's adjusted metric; measurements only)"
    if fails:
        l1 = f"HELPER GATE FAIL ({'; '.join(fails)[:300]}) - as measured: {head}"
        verdict = "FAIL"
    elif nd:
        l1 = f"HELPER GATE NOT DECIDED ({'; '.join(nd)[:300]}) - as measured: {head}"
        verdict = "NOT DECIDED"
    else:
        l1 = f"HELPER GATE: {head}"
        verdict = "DONE"
    l5 = nl + ("; FLAGS: " + " | ".join(flags) if flags else "; no flag") + (f"; INFO: {'; '.join(info)}" if info else "")
    vl = [l1, l2, l3, l4, l5, NEXT_LINE]
    (o / "verdict.txt").write_text("\n".join(x[:1400] for x in vl) + "\n")
    detail = (vl + ["", "DECODE HH vs H:"] + cmp_["M"][1] + ["", "DECODE H0 vs H:"] + cmp_["Z"][1] + ["", "HIT SPLIT per arm (pooled "
              "sums as INFO; E_req = the CUDA1 count over the whole request / R; Pd = the PCIe experts fetched / R; prompt_bound = "
              "min(read, 64) x 480 / R, the most the prompt's windows can add to E):"]
              + [f"  {ARMNAME[lt]}: " + (json.dumps({k: (round(v, 5) if isinstance(v, float) else v) for k, v in split[lt].items()
                                                      if k != "pooled"}) + " pooled " + json.dumps({k: round(v, 5) for k, v in split[lt]["pooled"].items()})
                                         if split[lt] else "none") for lt in ARMS]
              + ["", f"startlines_all {slv}: {sll}", "", "gates:"] + [f"  {k} {s} {d[:200]}" for k, (s, d) in sorted(g.items())])
    (o / "decision.txt").write_text("\n".join(detail) + "\n")
    (o / "decision.json").write_text(json.dumps({"verdict": verdict, "lines": vl, "words": {ARMNAME[k]: v for k, v in words.items()},
                                                 "fails": fails, "not_decided": nd, "flags": flags, "info": info,
                                                 "split": {ARMNAME[lt]: split[lt] for lt in ARMS}, "slots": {ARMNAME[lt]: slots[lt] for lt in ARMS},
                                                 "needles": {ARMNAME[lt]: ncnt[lt] for lt in ARMS},
                                                 "decode": {ARMNAME[lt]: {k: v for k, v in cmp_[lt][2].items() if k != "starts"} for lt in ("M", "Z")}},
                                                default=str, indent=1) + "\n")
    (o / "result-line.txt").write_text(f"{l1[:400]} | {l3[:300]}\n")
    return verdict, vl


def cmd_decide(a):
    v, vl = decide(a.outdir)
    if not a.quiet:
        print("\n".join(vl))
    rf = Path(a.outdir) / "rules.txt"
    if rf.exists() and rf.read_text() != rules_text():
        print("NOTE: a file named in rules.txt changed since the freeze (compare rules.txt with `rules` now)")
    return 0


# ------------------------------------------------------------------------------------------------ selftest
def fake_englog(o, tag, lt, reqs=6, hits_f=0.75, cpu_f=0.07, helper_f=0.13, pcie_f=0.05, slots=4467, extra=""):
    """a synthetic start's engine-log slice in the real line forms (start lines + per request timing / prompt / hit / CUDA1)"""
    L = [f"strata generate: {GPU0_LINE}, compute capability 12.0",
         f"strata generate: expert cache auto: 9.31 GiB free, 713 MiB reserved (+89 MiB for the draft head) -> {slots - 1030} slots",
         f"strata generate: expert cache {slots} slots, 8.52 GiB of VRAM; policy is",
         "strata serve: 521 MiB of VRAM free with everything loaded"]
    if DEV1[lt]:
        L.insert(0, "strata generate: CUDA1 context ready, 7.56 GiB free before expert arena registration")
        L.append(f"strata generate: CUDA1: {DEV1[lt]} additional experts, {6.21 * int(DEV1[lt]) / 3300:.2f} GiB; results return through pinned host rows")
    for k in range(reqs):
        w = 400 + 7 * k
        T = 3.5
        R = round(w * T) * N_LAYERS * ROUTE_K
        h, c = round(R * hits_f), round(R * cpu_f)
        hp = round(R * (helper_f if DEV1[lt] else 0))
        off = R - h - c
        pd = (off - hp) / (w * N_LAYERS) / 1.3
        L.append(f"strata decode timing: {w} windows, avg T {T:.2f}, 2.72 tokens/window, 16.64 ms/window = adapt wait 0.00 + verify "
                 f"14.87 (GPU-reach wait 8.07 + per-layer host 5.95 [plan 0.64 actq 0.00 jobs 0.05 CPU 5.24] + stage 0.02) + "
                 f"commit/emit 0.01 + draft 1.76 + adapt join 0.00 + other 0.00; per layer-window: CPU experts 2.54 (2.63 entries), "
                 f"VRAM hits 26.89, PCIe {pd:.2f}; 1.1 swaps/window")
        L.append(f"strata serve: prompt 1179 tokens = 1160 reused + 19 read in 50 ms (380.0 tok/s), 494 generated in 1000 ms (494.0 "
                 f"tok/s), drafts accepted 1 of 2, 1 checkpoints, {w} windows, 2.00 drafts per window")
        L.append(f"strata serve: decode expert cache hit rate: {100 * h / (h + c):.1f}% ({h} hits / {h + c} lookups); {off} more read by "
                 f"the GPU over PCIe or from another GPU ({100 * off / R:.1f}% of all {R} routed)")
        if DEV1[lt]:
            L.append(f"strata serve: CUDA1: {hp} expert entries, 92 active layer launches, 7.2 MiB returned (32.4 MiB with full rows) "
                     "in this request; host 3 ms staging+launching, 1 ms waiting for it in this request")
    p = Path(o) / "englog"
    p.mkdir(parents=True, exist_ok=True)
    (p / f"{tag}.englog").write_text("\n".join(L) + "\n" + extra)


def selftest(scratch):
    root = Path(scratch)
    shutil.rmtree(root, ignore_errors=True)
    root.mkdir(parents=True)
    B = base()
    fails, n = [], [0]

    def check(name, cond, info=""):
        n[0] += 1
        if not cond:
            fails.append(f"{name}: {str(info)[:400]}")
            print(f"  FAIL {name}: {str(info)[:400]}")

    # -- the copied machinery
    check("base_rules0217s2d.py = work/r26/gate-0217s2d/gate0217s2d_rules.py byte for byte, sha256 c64e90947aa2",
          BASE.read_bytes() == BASE_SRC.read_bytes() and sha(BASE, 12) == BASE_SHA12, sha(BASE, 12))
    ok, line = B.client_state(PC)
    check("prompt_client.py = gate 2B's reviewed client (0df9e38709ce)", ok, line)
    check("the window is the base's (gate 2B's window_ok, verbatim there)", cmd_window.__code__ is not None and B.window_ok.__name__ == "window_ok")
    for now, want in (("2026-11-20 16:50", True), ("2026-11-20 16:51", False), ("2026-11-21 09:00", False), ("2026-11-23 06:59", False)):
        _ok, ln = B.window_ok(70, dt.datetime.strptime(now, "%Y-%m-%d %H:%M"))
        check(f"window: a 70-min run from {now} {'is' if want else 'is not'} inside 07:00-18:00 of a weekday",
              ("not inside 07:00-18:00 of a weekday" not in ln) == want, ln)
    # -- the order: 12 interleaved decode starts, 4 an arm; 3 needle starts
    check("order: H HH H0 H0 HH H H HH H0 H0 HH H, 4 starts an arm, 3 needle starts",
          [letter(t) for t in DEC_ORDER] == list("HMZZMHHMZZMH") and all(len(arm_tags(x)) == 4 for x in ARMS)
          and [letter(t) for t in SHORT_ORDER] == ["H", "M", "Z"] and len(set(all_tags())) == 15, DEC_ORDER)
    # -- the real daily data (2B's stored gate: its B arm = the daily as served)
    e1 = (S2B_OUT / "englog" / "B1.englog").read_text(errors="replace")
    recs = parse_requests(e1)
    s, b = split_of(recs[0])
    check("real data: 2B's B1 (the daily) - 8 engine runs, each with its timing / prompt / hit / CUDA1 lines",
          len(recs) == 8 and all(r["E"] is not None and r["w"] is not None and r["read"] is not None for r in recs), recs[:2])
    check("real data: B1's first request: R 642240 = 532789 + 109451; main 75.57 %, CPU 7.39 %, helper 13.05 %, PCIe 3.99 %",
          recs[0]["R"] == 642240 and not b and round(100 * s["main"], 2) == 75.57 and round(100 * s["cpu"], 2) == 7.39
          and round(100 * s["helper"], 2) == 13.05 and round(100 * s["pcie"], 2) == 3.99, s)
    check("real data: B1's first request: the four shares sum to 1 and PCIe >= the fetched experts (19672 = 1.09 x 376 x 48)",
          abs(s["main"] + s["helper"] + s["pcie"] + s["cpu"] - 1) < 1e-9 and recs[0]["pd"] == 19672 and s["pcie"] >= s["pd"], s)
    check("real data: B1's 8 requests: CPU entries = the timing line's (2.63 x 376 x 48 within its rounding) on the first",
          abs((recs[0]["look"] - recs[0]["hits"]) - 2.63 * 376 * 48) < 0.006 * 376 * 48, recs[0])
    ok, line, data = armlines_state(e1, "H")
    check("real data: 2B's B1 start lines as arm H: 3300 helper experts, main 4467 slots (auto -> 3437), 521 MiB free",
          ok and data["dev1_experts"] == 3300 and data["slots"] == 4467 and data["auto_slots"] == 3437 and data["free_mib"] == 521, line)
    ok2, line2, _ = armlines_state(e1, "M")
    ok3, line3, _ = armlines_state(e1, "Z")
    check("real data: the same lines as HH (want 1650) or H0 (want no CUDA1 line) FAIL", not ok2 and "1650" in line2 and not ok3
          and "CUDA1 line on a no-helper start" in line3, (line2, line3))
    g2b = read_gates(S2B_OUT)
    g2b = {k: (s_, GATE_TAG_RE.sub("", d).split(" [g2b")[0]) for k, (s_, d) in g2b.items()}
    dv, lines, dd = B.decode_line(S2B_OUT, g2b, btags=["B1", "B4", "B5", "B8"], xtags=["P2", "P3", "P6", "P7"], bname="B", xname="P2")
    per = dd.get("per_slope") or []
    check("real data: gate 2B's stored decode through the base's decode_line: B 166.89 -> 161.46 / 161.84 / 162.45, SLOWER",
          dv == "SLOWER" and [round(p["base"], 2) for p in per] == [166.89] * 3
          and [round(p["arm"], 2) for p in per] == [161.46, 161.84, 162.45], (dv, [(p["base"], p["arm"]) for p in per]))
    # -- armenv on synthetic processes
    cdir = root / "cfg"
    import subprocess
    r = subprocess.run([sys.executable, "-I", "-B", str(MK), "make", str(cdir), "--log-dir", str(root / "logs"), "--no-sha"],
                       capture_output=True, text=True)
    check("make_configs_helper.py make + check into scratch", r.returncode == 0 and "CONFIG CHECK OK" in r.stdout, r.stdout + r.stderr)
    cfgs = {lt: json.loads((cdir / CFGNAME[lt]).read_text()) for lt in ARMS}
    def proc(lt, env=None, argv=None, sha12=B_SHA, penv=None):
        c = cfgs[lt]
        e = dict(c["env"], **(env or {}))
        av = argv if argv is not None else [c["exe"], "--serve"] + [str(x) for x in c["args"]]
        return [(4242, e, sha12, av, ["python", c["server"], "--config", str(cdir / CFGNAME[lt])], dict(e, **(penv or {})))]
    for lt in ARMS:
        check(f"armenv: a clean {ARMNAME[lt]} engine passes", not armenv_problems(proc(lt), str(cdir / CFGNAME[lt]), cfgs[lt], B_SHA, lt),
              armenv_problems(proc(lt), str(cdir / CFGNAME[lt]), cfgs[lt], B_SHA, lt))
    bad = armenv_problems(proc("Z", env={"CUDA_VISIBLE_DEVICES": f"{GPU_5080},{GPU_4060TI}"}), str(cdir / "H0.json"), cfgs["Z"], B_SHA, "Z")
    check("armenv: H0 with both cards visible FAILS", any("2 GPU(s)" in x for x in bad), bad)
    bad = armenv_problems(proc("Z", argv=[cfgs["Z"]["exe"], "--expert-cache-device1", "3300"]), str(cdir / "H0.json"), cfgs["Z"], B_SHA, "Z")
    check("armenv: H0 with --expert-cache-device1 on its command line FAILS", any("--expert-cache-device1 ['3300']" in x for x in bad), bad)
    bad = armenv_problems(proc("M", argv=[cfgs["M"]["exe"], "--expert-cache-device1", "3300"]), str(cdir / "HH.json"), cfgs["M"], B_SHA, "M")
    check("armenv: HH with 3300 slots FAILS", any("want 1650" in x for x in bad), bad)
    bad = armenv_problems(proc("H", penv={"STRATA_ADAPT_FETCH": "1"}), str(cdir / "H.json"), cfgs["H"], B_SHA, "H")
    check("armenv: the server's fetch key changed FAILS", any("server STRATA_ADAPT_FETCH=1" in x for x in bad), bad)
    bad = armenv_problems(proc("H", sha12="abcdefabcdef"), str(cdir / "H.json"), cfgs["H"], B_SHA, "H")
    check("armenv: another binary FAILS", any("is not 153ce47d3ef0" in x for x in bad), bad)
    # -- a synthetic gate: H, HH within noise; H0 8 % slower; the split; the start lines; the needles
    o = root / "gate"
    def mkgate(o, fz=1.08, fm=1.0, extra_gates=(), hp_z=0.0, slots_z=4467, mlines=True):
        shutil.rmtree(o, ignore_errors=True)
        (o / "englog").mkdir(parents=True)
        gl = [f"{k} PASS ok [ghelp 11-20 16:00]" for k in REQUIRED]
        for i, t in enumerate(DEC_ORDER):
            lt = letter(t)
            B.fake_start(o, t, 3.5 * (1 + 0.002 * ((i % 3) - 1)), f={"H": 1.0, "M": fm, "Z": fz}[lt] * (1 + 0.0007 * (i % 4)))
            fake_englog(o, t, lt, helper_f={"H": 0.13, "M": 0.08, "Z": hp_z}[lt], slots=slots_z if lt == "Z" else 4467,
                        extra=("strata serve: CUDA1: 5 expert entries\n" if (lt == "Z" and hp_z) else ""))
        for t in SHORT_ORDER:
            lt = letter(t)
            fake_englog(o, t, lt, reqs=0, slots=slots_z if lt == "Z" else 4467)
            (o / "short" / t).mkdir(parents=True)
            (o / "short" / t / "rec.jsonl").write_text("".join(json.dumps({"name": f"short-{j}", "eng": True, "answer_ok": True,
                                                                           "finish": "stop"}) + "\n" for j in range(12)))
        for t in all_tags():
            lt = letter(t)
            ok_, line_, data_ = armlines_state((o / "englog" / f"{t}.englog").read_text(), lt,
                                               {"5080": (15800, 16303)} | ({"4060ti": (7200, 8188)} if DEV1[lt] else {"4060ti": (300, 8188)}))
            (o / "englog" / f"{t}.lines.json").write_text(json.dumps(data_))
            gl += [f"env_{t} PASS ok", f"fenv_{t} PASS ok", f"line_{t} PASS ok", f"sl_{t} {'PASS' if ok_ else 'FAIL'} {line_[:200]}"]
        gl += list(extra_gates)
        (o / "gates.txt").write_text("\n".join(gl) + "\n")
    mkgate(o)
    v, vl = decide(o)
    check("synthetic: a clean gate -> 'HELPER GATE: HH vs H WITHIN NOISE, H0 vs H SLOWER'",
          v == "DONE" and vl[0].startswith("HELPER GATE: HH vs H WITHIN NOISE, H0 vs H SLOWER"), vl[0])
    check("synthetic: line 2 has raw and adjusted tok/s for each arm, the H0 change about -7 %",
          vl[1].count("raw ") >= 3 and "H0 raw" in vl[1] and re.search(r"H0 raw [\d.]+ tok/s, adjusted [\d.]+ / [\d.]+ / [\d.]+", vl[1])
          and re.search(r"vs H: -[67]\.\d\d %", vl[1].split("H0 raw")[1]) is not None, vl[1])
    check("synthetic: line 3 the split - H helper 13.00 %, HH 8.00 %, H0 0.00 % (PCIe = offloaded there); main 75 %, CPU 7 % each",
          "H main 75.00 % / helper 13.00 % / PCIe 5.00 % / CPU 7.00 %" in vl[2] and "HH main 75.00 % / helper 8.00 % / PCIe 10.00 %" in vl[2]
          and "H0 main 75.00 % / helper 0.00 % / PCIe 18.00 % / CPU 7.00 %" in vl[2], vl[2])
    check("synthetic: line 4 the main cache 4467 slots in every arm, helper 3300 / 1650 / none, nvidia-smi per card; no slot FLAG",
          "H main 4467 slots" in vl[3] and "HH main 4467 slots" in vl[3] and "helper 1650" in vl[3] and "H0 main 4467 slots (auto -> 3437, 8.52 GiB), helper none" in vl[3]
          and "nvidia-smi 4060ti used 300-300 MiB" in vl[3] and "differs across the arms" not in vl[4], (vl[3], vl[4]))
    check("synthetic: line 5 needles H 12/12, HH 12/12, H0 12/12; line 6 NOTHING SWITCHES", "H 12/12, HH 12/12, H0 12/12 right" in vl[4]
          and vl[5] == NEXT_LINE, vl[4])
    mkgate(o, slots_z=4980)
    v, vl = decide(o)
    check("synthetic: H0's main cache resolved to more slots -> a FLAG naming the slots (the verdict stays)",
          v == "DONE" and "H0 4980 slots" in vl[4] and "differs across the arms" in vl[4], vl[4])
    mkgate(o, hp_z=0.01)
    v, vl = decide(o)
    check("synthetic: a CUDA1 line on H0's starts -> FAIL (the start lines and the split)", v == "FAIL" and "startlines_all" in vl[0], vl[0])
    mkgate(o, extra_gates=["swap_Z3 FAIL VmSwap > 0", "rc_Z9 FAIL the chain"])
    v, vl = decide(o)
    check("synthetic: two H0 starts left out (swap, rc) -> H0 vs H NOT DECIDED (2 counted), HH still decided; INFO names them",
          v == "DONE" and "H0 vs H NOT DECIDED" in vl[0] and "HH vs H WITHIN NOISE" in vl[0] and "Z3 left out (swap_Z3)" in vl[4], (vl[0], vl[4]))
    mkgate(o, extra_gates=["fenv_M5 FAIL ARM ENV FAILED"])
    v, vl = decide(o)
    check("synthetic: an arm-env failure on a start -> FAIL (named)", v == "FAIL" and "fenv_M5 FAIL" in vl[0], vl[0])
    mkgate(o, extra_gates=["lossless_H0 FAIL lossy"])
    v, vl = decide(o)
    check("synthetic: a REQUIRED check failing -> FAIL", v == "FAIL" and "lossless_H0 FAIL" in vl[0], vl[0])
    mkgate(o, extra_gates=["kstop INFO a kernel-error marker seen during Z9 [ghelp 11-20 16:20:01]"])
    v, vl = decide(o)
    check("synthetic: a kernel-error stop during Z9 -> NOT DECIDED (stopped), Z9 not counted", v == "NOT DECIDED" and "kernel-error stop" in vl[0]
          and "H0 vs H NOT DECIDED" in vl[0], vl[0])
    mkgate(o, fm=1.0)
    (o / "gates.txt").write_text((o / "gates.txt").read_text().replace("reqplan PASS", "reqplan FAIL"))
    v, vl = decide(o)
    check("synthetic: the request plan not made -> FAIL", v == "FAIL" and "reqplan FAIL" in vl[0], vl[0])
    mkgate(o)
    for t in SHORT_ORDER[2:]:
        (o / "short" / t / "rec.jsonl").write_text("".join(json.dumps({"name": f"short-{j}", "eng": True, "answer_ok": j > 1, "finish": "stop"}) + "\n" for j in range(12)))
    v, vl = decide(o)
    check("synthetic: H0 answers 2 needles wrong -> NEEDLES H0 10/12 and a FLAG", "H0 10/12" in vl[4] and "needles: an arm answered" in vl[4], vl[4])
    rt = rules_text()
    check("rules: the docstring and every named file's sha", rt.startswith(__doc__.strip()[:60]) and rt.count("\n  ") >= len(RULE_FILES), rt[-300:])
    print(f"gatehelper selftest: {n[0]} checks, {len(fails)} failure(s)")
    return 1 if fails else 0


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    sp = ap.add_subparsers(dest="cmd", required=True)
    def sub(name, *pos):
        p = sp.add_parser(name)
        for x in pos:
            p.add_argument(x)
        p.add_argument("--gate")
        p.add_argument("--gates")
        return p
    p = sub("armenv", "exe", "config")
    p.add_argument("--sha", required=True)
    p.add_argument("--letter", required=True, choices=ARMS)
    p.add_argument("--dump")
    p.add_argument("--mock-env")
    p = sub("armlines", "englog")
    p.add_argument("--letter", required=True, choices=ARMS)
    p.add_argument("--vram")
    p.add_argument("--out")
    p = sub("split", "englog")
    p.add_argument("--letter", choices=ARMS)
    p = sub("window", "minutes")
    p.set_defaults(minutes=None)
    sub("client", "file")
    sub("promptplan", "out")
    p = sub("order", "kind")
    sub("rules", "out")
    p = sub("decide", "outdir")
    p.add_argument("--quiet", action="store_true")
    sub("selftest", "scratch")
    a = ap.parse_args()
    if a.cmd == "window":
        a.minutes = int(a.minutes)
    if a.cmd == "selftest":
        return selftest(a.scratch)
    return {"armenv": cmd_armenv, "armlines": cmd_armlines, "split": cmd_split, "window": cmd_window, "client": cmd_client,
            "promptplan": cmd_promptplan, "order": cmd_order, "rules": cmd_rules, "decide": cmd_decide}[a.cmd](a)


if __name__ == "__main__":
    sys.exit(main())
