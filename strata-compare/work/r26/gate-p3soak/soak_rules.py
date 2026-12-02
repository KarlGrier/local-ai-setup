#!/usr/bin/env python3
"""soak_rules.py - the rules of THE P3 SOAK (work/r26/gate-p3soak/gap-soak.sh; Karl 11-23 20:00, verbatim: "P3 soak ... ~5-6 h of
replayed real traffic, with P3 exactly as it will be served. Mix agent/OpenCode-shaped requests with tool calls and pictures,
prompts up to 200K, follow-ups, and research-shaped requests. Watch for errors, non-finite logits, crashes, RAM/VRAM growth,
cache aging (decode early vs late in the run), and the kernel check. Stop at the first failure and report it; it would hold the
switch."). Written 2026-11-23 at the desk by work/r26/gate-p3soak/scratch/make_soak.py; NOT RUN on gate data (its selftest
and the mock only). gate 2B's window block (with KARL_NIGHT_1123) and the P3 speed gate's armenv are copied VERBATIM.

THE ARM: P3's served file (configs/P028x.json.p3-1123 = results/r26/port0217/r26-port0217-p3.json 70b7a1133538) with exactly
two changes, both read only by the server: its own engine log in the private folder, and STRATA_DEBUG=1 (THE ONE NAMED
DEVIATION, the coordinator 11-23: r24's reviewed corpus replayer needs the server's raw-ids line). One long test server on
8081 (with_server.sh), one gap with 8080 down. The traffic and the watch: soak_client.py (its header).
THE VERDICT (decide; verdict.txt line 1):
  SOAK FAIL (the first failure)   soak_client's failure.json (crash / log / step / swap / mem / driver / growth), or a FAIL of
             the start's gates (env_ / fenv_ / line_ / fatal_ / nf_ / foreign_ / swap_ / mem_ / timeout_ / void_ / rc_),
             a kernel error (kfail / kstop), the kernel check after (kcheck_after), or CACHE AGING: the corpus requests of the
             last full cycle against the same requests (same body, same seed) of the first: the median decode ratio < 0.92 or
             the median acceptance ratio < 0.95 -> FAIL
  SOAK NOT DECIDED   no failure, but under 90 % of the planned traffic minutes ran (the deadline, the priority rule, a stop),
             or fewer than 2 full corpus cycles (no aging pair), or fewer than 20 aging pairs
  SOAK PASS          none of the above
INFO: decode tok/s and acceptance, the first traffic hour v the last, like for like by cells (generated length x prompt size x
acceptance); RSS / VRAM / MemAvailable min / max; cycles, requests, steps. Results hold aggregates only (numbers); the private
folder holds every raw output.

  soak_rules.py armenv EXE CONFIG --sha S [--dump F] [--mock-env F] [--gate G --gates F]   (the P3 speed gate's, verbatim)
  soak_rules.py window MINUTES [--gate G --gates F]                                       (gate 2B's, verbatim)
  soak_rules.py cfgcheck CONFIG --served P3 --priv DIR [--gate G --gates F]   the arm = the served file + its log (in DIR) + STRATA_DEBUG=1 only
  soak_rules.py decide OUTDIR --priv DIR [--quiet]
  soak_rules.py logscan [--kinds fatal|nonfinite|all] FILE[:OFFSET]...   the status lines (names + offsets only)
  soak_rules.py rules OUT          the frozen rule text (this file's and the clients' sha256)
  soak_rules.py selftest DIR
"""
import argparse
import datetime as dt
import hashlib
import json
import os
import re
import statistics as st
import subprocess
import sys
from pathlib import Path

sys.dont_write_bytecode = True
WS = Path("/home/USER/ai-speed-testing/strata-compare")
GD = WS / "work/r26/gate-p3soak"
WORKWIN = WS / "work/r24/schedule/workwin.py"
P3_SRC = WS / "configs/P028x.json.p3-1123"
P3_SHA_FILE = "70b7a1133538"
P_SHA = "f078f2684360"
DEVIATION = {"STRATA_DEBUG": "1"}
S2_PINS = {"STRATA_PREFILL_V2": "1", "STRATA_GR_FORK": "1"}
V0217_ENV = {"STRATA_L2_PF": "0", "STRATA_Q80_ROWS1": "0", "STRATA_EXP_MODE": "0", "STRATA_POOL_DEP": "1",
             "STRATA_PREFILL_CPU_SHARE_AUTO": "0", "STRATA_SPLIT_CPU_SHARE": "0", "STRATA_NO_KQ512": "1"}
FETCH_KEYS = ("STRATA_ADAPT_FETCH", "STRATA_ADAPT_FETCH_VERIFY", "STRATA_ADAPT_CHECKRES", "STRATA_ADAPT_FETCH_MIN",
              "STRATA_ADAPT_FETCH_MARGIN")
INSTR = ("STRATA_DEBUG", "STRATA_DECODE_TIMING", "STRATA_SPEC_DEPTH")
ARMENV_KEYS = FETCH_KEYS + INSTR + tuple(S2_PINS) + tuple(V0217_ENV)
GATE_TAG_RE = re.compile(r" \[gsk \d\d-\d\d \d\d:\d\d(?::\d\d)?\]$")
STATS_RE = re.compile(r"^strata serve: prompt (\d+) tokens = (\d+) reused \+ (\d+) read in (\d+) ms \(([\d.]+) tok/s\), "
                      r"(\d+) generated in (\d+) ms \(([\d.]+) tok/s\), drafts accepted (\d+) of (\d+), (\d+) checkpoints, "
                      r"(\d+) windows, ([\d.]+) drafts per window$")
AGING_DEC_MIN = 0.92
AGING_ACC_MIN = 0.95
AGING_MIN_PAIRS = 20
RAN_MIN_FRAC = 0.90
MIN_GEN = 64
START_FAIL = ("env_", "fenv_", "line_", "fatal_", "nf_", "foreign_", "swap_", "mem_", "timeout_", "void_", "rc_")
# (review 11-23, MUST) THE FAILURE LINES: only the engine's and the server's OWN status lines, anchored at the line start in
# their exact forms (engine/src/program/generate.cpp 3577 / 14027 / 16620 / 17118 / 17338 / 18279 /
# 15718; terminal/serve/server.py 4402 / 4491 / 5651 / 5656 / 5661 / 7239 + EngineNonFinite's texts 2027 / 5658); lines with content - the server's "[strata] raw: ..." / "[strata] raw ids: ..." reply
# lines and its "[strata] req ...: last=..." request previews (STRATA_DEBUG=1) - are SKIPPED outright, never matched; no log
# line ever leaves the private folder: a match is named by its pattern, its file and its byte offset only.
SKIP_PREFIXES = ("[strata] raw", "[strata] req ")
STATUS_PATTERNS = {
    "nonfinite-engine": re.compile(r"^strata serve: non-finite logits \(#879\) in a "),
    "nonfinite-batch": re.compile(r"^strata batch: non-finite logits \(#879\) in slot "),
    "nonfinite-after": re.compile(r"^strata serve: after non-finite logits \(#879\)"),
    "nonfinite-server": re.compile(r"^\[strata\] the engine's logits became non-finite "),
    "fatal-gpu-engine": re.compile(r"^strata serve: fatal GPU error \("),
    "fatal-gpu-server": re.compile(r"^\[strata\] the GPU reported a fatal error \("),
    "engine-restart": re.compile(r"^\[strata\] the engine had stopped \(exit code "),
    "stall-engine": re.compile(r"^strata serve: no progress for \d+ s during a request \("),
    "nonfinite-503": re.compile(r"^\[strata\] 503: the (?:engine's logits|model's output) became non-finite "),
}
KINDS = {"nonfinite": ("nonfinite-engine", "nonfinite-batch", "nonfinite-after", "nonfinite-server", "nonfinite-503"),
         "fatal": ("fatal-gpu-engine", "fatal-gpu-server", "engine-restart", "stall-engine", "nonfinite-server", "nonfinite-503"),
         "all": tuple(STATUS_PATTERNS)}


def scan(path, offset=0, names=KINDS["all"]):
    """[(pattern name, byte offset)] of the status lines in a file from OFFSET; content lines skipped; no text returned"""
    out = []
    try:
        with open(path, "rb") as f:
            f.seek(offset)
            pos = offset
            for raw in f:
                line = raw.decode("utf-8", "replace").rstrip("\n")
                if not line.startswith(SKIP_PREFIXES):
                    for n in names:
                        if STATUS_PATTERNS[n].match(line):
                            out.append((n, pos))
                            break
                pos += len(raw)
    except (OSError, TypeError):
        pass
    return out


def cmd_logscan(a):
    """logscan --kinds K FILE[:OFFSET]...: one line "LOGSCAN N" + the matches as name@file:byte (never a line's text)"""
    hits = []
    for spec in a.files:
        path, _, off = spec.rpartition(":") if spec.rsplit(":", 1)[-1].isdigit() else (spec, "", "0")
        hits += [f"{n}@{path}:{o}" for n, o in scan(path, int(off or 0), KINDS[a.kinds])]
    print(f"LOGSCAN {len(hits)}" + (": " + "; ".join(hits[:6]) + (f" (+{len(hits) - 6} more)" if len(hits) > 6 else "") if hits else ""))
    return 0
RULE_FILES = [GD / "gap-soak.sh", GD / "soak_rules.py", GD / "soak_client.py", GD / "make_configs_soak.py", GD / "gate-start.sh",
              WS / "work/r24/gaps/corpus_client.py", WS / "work/r23/confirm-0213/confirm_client.py",
              WS / "work/r26/gate-0217p3f/prompt_client.py", WS / "work/r22/toolrecovery/toolrecovery_live.py",
              WS / "work/r26/gate-0217p3c/pic_client.py", WS / "work/r22/port_gap4.sh", P3_SRC, WORKWIN]


def sha(p, n=None):
    h = hashlib.sha256(Path(p).read_bytes()).hexdigest()
    return h[:n] if n else h


# ---- copied VERBATIM from the P3 speed gate (work/r26/gate-0217p3f/gate0217p3f_rules.py 1a4275ba4c90): gate,
# read_gates, proc_env, armenv_problems, cmd_armenv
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


def proc_env(pid):
    env = {}
    for kv in Path(f"/proc/{pid}/environ").read_bytes().split(b"\0"):
        if b"=" in kv:
            k, _, v = kv.partition(b"=")
            env[k.decode(errors="replace")] = v.decode(errors="replace")
    argv = [x.decode(errors="replace") for x in Path(f"/proc/{pid}/cmdline").read_bytes().split(b"\0") if x]
    st = Path(f"/proc/{pid}/stat").read_text()
    ppid = st.rsplit(")", 1)[1].split()[1]
    return env, argv, ppid


def armenv_problems(procs, cfg_path, cfg, want_sha):
    """procs: [(pid, env, sha12, parent_argv, parent_env)] - gate 2A's armenv with the v0.2.17 pins added to the keys (the
    identity gate's; STRATA_POOL_DEP among them)"""
    bad = []
    if len(procs) != 1:
        bad.append(f"{len(procs)} running engine(s) of {cfg['exe']} (want exactly 1: this arm's)")
    want = {k: v for k, v in cfg.get("env", {}).items() if k in ARMENV_KEYS}
    for pid, env, sha12, pargv, penv in procs:
        if sha12 != want_sha:
            bad.append(f"pid {pid}: binary sha256 {sha12} is not {want_sha}")
        for where, e in (("engine", env), ("server", penv)):
            bad += [f"{where} {k}={e.get(k, 'unset')} (want {v})" for k, v in want.items() if e.get(k) != v]
            bad += [f"{where} {k}={e[k]} set behind the config" for k in ARMENV_KEYS if k not in want and k in e]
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
            procs.append((p.get("pid", "mock"), p.get("env", {}), p.get("sha12"), p.get("parent_argv", []), p.get("parent_env", {})))
    else:
        for d in Path("/proc").iterdir():
            if not d.name.isdigit():
                continue
            try:
                if os.readlink(d / "exe") != exe:
                    continue
                env, argv, ppid = proc_env(d.name)
                penv, pargv, _ = proc_env(ppid)
                procs.append((d.name, env, sha(d / "exe", 12), pargv, penv))
            except (OSError, ValueError, IndexError):
                continue
    if getattr(a, "dump", None):   # (2A: the engine's environment as it serves - the start-line check reads the fork from it)
        keep = lambda e: {k: v for k, v in e.items() if k.startswith("STRATA_") or k == "CUDA_VISIBLE_DEVICES"}   # noqa: E731
        Path(a.dump).write_text(json.dumps({"config": cfg_path, "exe": exe, "procs": [
            {"pid": p, "sha12": s, "engine": keep(e), "server": keep(pe)} for p, e, s, _pa, pe in procs]}, indent=1) + "\n")
    bad = armenv_problems(procs, cfg_path, cfg, a.sha)
    line = (f"ARM ENV OK: 1 engine, binary {a.sha}, the fetch / instrumentation / fork / v2 / v0.2.17-pin keys as configured in "
            f"the engine and its server (STRATA_GR_FORK={cfg.get('env', {}).get('STRATA_GR_FORK', 'unset')}, STRATA_POOL_DEP="
            f"{cfg.get('env', {}).get('STRATA_POOL_DEP', 'unset')}, STRATA_PREFILL_V2="
            f"{cfg.get('env', {}).get('STRATA_PREFILL_V2', 'unset')}), the parent server.py names the config" if not bad else
            "ARM ENV FAILED - this start is not the arm: " + "; ".join(bad))
    print(line)
    gate(a, "PASS" if not bad else "FAIL", line[:300])
    return 0 if not bad else 1


# ---- copied VERBATIM from gate 2B (work/r25/gate-0216s2b/gate0216s2b_rules.py 46d57e0338cb): the window block
# (Karl 11-19 22:30, "Open night tonight ... This overrides the 18:00 pause tonight, desk work included"): the one override
# that may stand in for the weekday clause - recorded by `workwin.py set until 07:00 "Karl 11-19 22:30: open night ..."`.
# Any other override (a scoped window, an open-ended one, the night icon) keeps the weekday clause (re-review SHOULD, 11-19).
KARL_NIGHT_1119 = "ok: work window (Karl 11-19 22:30: open night"
# (Karl 11-20 18:35, "Usage has reset. Karl is away until about 1 AM, so this message opens an evening window: now until 00:45
# tonight ... GPU work is allowed for the whole window"): the second such override, recorded by `workwin.py set until 00:45
# "Karl 11-20 18:35: evening window ..."`; the run must still end inside it (may-start). Nothing else is accepted.
KARL_EVENING_1120 = "ok: work window (Karl 11-20 18:35: evening window"
# (Karl 11-23 ~20:00, "Open night tonight (Karl's OK): GPU work allowed until 06:30 Tue Nov 24"): the third such override, recorded by
# `workwin.py set until 06:30 "Karl 11-23 20:00: open night ..."`; the run must still end inside it (may-start).
KARL_NIGHT_1123 = "ok: work window (Karl 11-23 20:00: open night"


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
    karl_window = wr == 0 and (wout[0].startswith(KARL_NIGHT_1119) or wout[0].startswith(KARL_EVENING_1120) or wout[0].startswith(KARL_NIGHT_1123))   # (Karl 11-19 22:30) ONLY that night's window (re-review SHOULD)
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




# ================================================================================================ the arm
def cfg_problems(cfg, served, priv):
    bad = []
    for k in sorted(set(cfg) | set(served)):
        if k in ("log", "env"):
            continue
        if cfg.get(k) != served.get(k):
            bad.append(f"{k} differs from the served file")
    want = dict(served.get("env", {}), **DEVIATION)
    if cfg.get("env") != want:
        bad.append("env is not the served env + STRATA_DEBUG=1 (" + ", ".join(sorted(k for k in set(want) | set(cfg.get("env", {}))
                                                                                     if want.get(k) != cfg.get("env", {}).get(k)))[:200] + ")")
    if cfg.get("log") == served.get("log") or not str(cfg.get("log")).startswith(str(priv).rstrip("/") + "/"):
        bad.append(f"the log {cfg.get('log')} is not its own one in the private folder {priv}")
    return bad


def cmd_cfgcheck(a):
    cfg = json.loads(Path(a.config).read_text())
    served = json.loads(Path(a.served).read_text())
    bad = cfg_problems(cfg, served, a.priv)
    if not a.no_sha and sha(a.served, 12) != P3_SHA_FILE:
        bad.append(f"the served file {a.served} is not P3 ({sha(a.served, 12)}, want {P3_SHA_FILE})")
    line = ("CONFIG OK: the arm = P3's served file (70b7a1133538) + its own private engine log + STRATA_DEBUG=1 (the one named "
            "deviation; read only by the server)" if not bad else "CONFIG FAILED: " + "; ".join(bad))
    print(line)
    gate(a, "PASS" if not bad else "FAIL", line[:300])
    return 0 if not bad else 1


# ================================================================================================ the decision
def read_jsonl(p):
    p = Path(p)
    out = []
    for l in p.read_text(errors="replace").splitlines() if p.exists() else []:
        try:
            out.append(json.loads(l))
        except ValueError:
            pass
    return out


def stats_of(text):
    """[(prompt, gen, decode tok/s, accepted, drafted)] of the timing lines in an engine-log slice (only those lines)"""
    out = []
    for l in text.splitlines():
        m = STATS_RE.match(l)
        if m:
            g = m.groups()
            out.append((int(g[0]), int(g[5]), float(g[7]), int(g[8]), int(g[9])))
    return out


def slice_of(elog, a, b):
    try:
        with open(elog, "rb") as f:
            f.seek(a)
            return f.read(max(0, b - a)).decode("utf-8", "replace")
    except (OSError, TypeError, ValueError):
        return ""


def corpus_pairs(out, priv, elog):
    """{cycle: {request name: (decode, acceptance)}} of the FULL corpus cycles (their step ended rc 0): each record's engine
    stats line (its eng_off, relative to the step's start offset); requests under MIN_GEN generated left out"""
    steps = {s["cycle"]: s for s in read_jsonl(Path(out) / "steps.jsonl") if s.get("kind") == "corpus"}
    res = {}
    for c, s in steps.items():
        if s.get("rc") != 0:
            continue
        recs = read_jsonl(Path(priv) / f"cyc{c}-corpus" / "rec.jsonl")
        d = {}
        for r in recs:
            off = r.get("eng_off")
            if not off or r.get("finish") in ("error", "timeout"):
                continue
            st_ = stats_of(slice_of(elog, s["elog"][0] + off[0], s["elog"][0] + off[1]))
            if st_ and st_[-1][1] >= MIN_GEN and st_[-1][4] > 0:
                p, g, dec, acc, dr = st_[-1]
                d[r["name"]] = (dec, acc / dr)
        res[c] = d
    return res


def aging(out, priv, elog):
    """(state, line, numbers): the last full corpus cycle v the first, request by request"""
    cp = corpus_pairs(out, priv, elog)
    full = sorted(c for c in cp if cp[c])
    if len(full) < 2:
        return "NOT-DECIDED", f"cache aging: {len(full)} full corpus cycle(s) (want 2: the last v the first)", {}
    a_, b_ = cp[full[0]], cp[full[-1]]
    names = sorted(set(a_) & set(b_))
    if len(names) < AGING_MIN_PAIRS:
        return "NOT-DECIDED", f"cache aging: {len(names)} paired requests (want >= {AGING_MIN_PAIRS})", {}
    dr = st.median(b_[n][0] / a_[n][0] for n in names)
    ar = st.median((b_[n][1] / a_[n][1]) if a_[n][1] > 0 else 1.0 for n in names)
    bad = dr < AGING_DEC_MIN or ar < AGING_ACC_MIN
    line = (f"cache aging: cycle {full[-1]} v cycle {full[0]}, {len(names)} paired corpus requests (same body, same seed): median "
            f"decode ratio {dr:.3f} (fail under {AGING_DEC_MIN}), median acceptance ratio {ar:.3f} (fail under {AGING_ACC_MIN})")
    return ("FAIL" if bad else "PASS"), line, {"decode_ratio": round(dr, 4), "acc_ratio": round(ar, 4), "pairs": len(names),
                                               "first": full[0], "last": full[-1]}


GEN_B, CTX_B, ACC_B = (64, 256, 1024, 4096), (0, 4096, 16384, 65536), (0.0, 0.5, 0.7, 0.8)


def bucket(x, edges):
    return max(i for i, e in enumerate(edges) if x >= e)


def hours(out, elog):
    """INFO: the first traffic hour v the last, like for like by cells: the median of (a late request's decode / the first
    hour's median in its cell)"""
    sm = read_jsonl(Path(out) / "samples.jsonl")
    if len(sm) < 3:
        return "first v last hour: too few samples"
    end = sm[-1]["min"]
    reqs = []
    for x, y in zip(sm, sm[1:]):
        for p, g, dec, acc, dr in stats_of(slice_of(elog, x["elog"], y["elog"])):
            if g >= MIN_GEN and dr > 0:
                reqs.append((y["min"], (bucket(g, GEN_B), bucket(p, CTX_B), bucket(acc / dr, ACC_B)), dec, acc / dr))
    first = [r for r in reqs if r[0] <= 60]
    last = [r for r in reqs if r[0] > end - 60 and r[0] > 60]
    base = {}
    for m, c, dec, ac in first:
        base.setdefault(c, []).append(dec)
    rel = [dec / st.median(base[c]) for m, c, dec, ac in last if c in base and len(base[c]) >= 3]
    if not rel:
        return f"first v last hour: no comparable cells ({len(first)} first-hour, {len(last)} last-hour requests)"
    return (f"first v last hour (INFO): {len(last)} last-hour requests in {len(set(c for m, c, d_, a_ in last if c in base))} cells of "
            f"the first hour's: relative decode {(st.median(rel) - 1) * 100:+.1f} %; acceptance median {st.median([r[3] for r in first]):.3f} -> "
            f"{st.median([r[3] for r in last]):.3f}")


def resources(out):
    sm = read_jsonl(Path(out) / "samples.jsonl")
    if not sm:
        return "resources: no samples"
    f = lambda k: [s[k] for s in sm if s.get(k) is not None]   # noqa: E731
    gpus = sorted({k for s in sm for k in s if k.startswith("gpu")})
    return (f"resources over {len(sm)} polls ({sm[-1]['min']:.0f} min): engine RSS {min(f('rss')) / 2**30:.1f}-{max(f('rss')) / 2**30:.1f} GiB, "
            f"VmSwap max {max(f('swap') or [0]) // 1024} kB, MemAvailable min {min(f('memav_gb')):.1f} GB"
            + "".join(f", {g} {min(f(g)) / 2**20:.0f}-{max(f(g)) / 2**20:.0f} MiB" for g in gpus))


def decide(out, priv):
    out, priv = Path(out), Path(priv)
    g = read_gates(out)
    cfg = json.loads((out / "configs" / "P3.json").read_text()) if (out / "configs" / "P3.json").exists() else {}
    elog = cfg.get("log", "")
    fails, info, nd = [], [], []
    fj = out / "soak" / "failure.json"
    if fj.exists():
        f = json.loads(fj.read_text())
        fails.append(f"THE FIRST FAILURE at minute {f.get('minute')}: {f.get('check')} - {f.get('detail')}")
    for k, (s, d) in g.items():
        if s == "FAIL" and (k.startswith(START_FAIL) or k in ("kfail", "kcheck_after")):
            fails.append(f"{k}: {d[:200]}")
        if k == "kstop":
            fails.append(f"kstop: {d[:200]}")
    sj = json.loads((out / "soak" / "soak.json").read_text()) if (out / "soak" / "soak.json").exists() else None
    if sj is None:
        nd.append("the soak did not run to its end (no soak.json)")
    elif not fails and sj["minutes"] < RAN_MIN_FRAC * sj["planned_minutes"]:
        nd.append(f"only {sj['minutes']} of {sj['planned_minutes']} planned traffic minutes ran")
    ag = aging(out / "soak", priv, elog) if elog else ("NOT-DECIDED", "cache aging: no engine log", {})
    if ag[0] == "FAIL":
        fails.append(ag[1])
    elif ag[0] == "NOT-DECIDED":
        nd.append(ag[1])
    else:
        info.append(ag[1])
    info.append(hours(out / "soak", elog) if elog else "first v last hour: no engine log")
    info.append(resources(out / "soak"))
    steps = read_jsonl(out / "soak" / "steps.jsonl")
    info.append(f"traffic: {sj['cycles'] if sj else '?'} cycle(s), {len(steps)} steps ("
                + ", ".join(f"{k} {sum(1 for s in steps if s['kind'] == k)}" for k in ("corpus", "pictures", "cold", "tools")) + ")")
    line1 = ("SOAK FAIL: " + fails[0][:200] if fails else "SOAK NOT DECIDED: " + "; ".join(nd)[:220] if nd else
             "SOAK PASS: no failure in the replayed traffic, no growth, no cache aging")
    pm = sj["planned_minutes"] if sj else 270
    dev = ("the arm: P3's served file + STRATA_DEBUG=1 (the one named deviation, read by the server only) + its own private engine "
           f"log; {pm:g} min of traffic (~4.7 h with 8080 down), shortened to fit the night (Karl asked ~5-6 h)")
    lines = [line1, dev] + [f"FAIL {x}" for x in fails] + [f"NOT DECIDED {x}" for x in nd] + [f"INFO {x}" for x in info]
    (out / "decision.txt").write_text("\n".join(lines) + "\n")
    (out / "verdict.txt").write_text(line1 + "\n" + dev + "\n")
    (out / "result-line.txt").write_text(line1 + "\n")
    (out / "decision.json").write_text(json.dumps({"verdict": line1, "fails": fails, "not_decided": nd, "info": info,
                                                   "aging": ag[2]}, indent=1) + "\n")
    return lines


def cmd_decide(a):
    lines = decide(a.outdir, a.priv)
    if not a.quiet:
        print("\n".join(lines))
    return 0


def rules_text():
    return "\n".join([__doc__] + [f"{f}: {sha(f, 12) if Path(f).exists() else 'missing'}" for f in RULE_FILES]) + "\n"


def cmd_rules(a):
    t = rules_text()
    Path(a.out).write_text(t)
    print(f"rules frozen: {a.out} sha {hashlib.sha256(t.encode()).hexdigest()[:12]}")
    return 0


# ================================================================================================ selftest
def selftest(d):
    d = Path(d)
    d.mkdir(parents=True, exist_ok=True)
    fails = []

    def ok(c, w):
        print(("ok   " if c else "FAIL ") + w)
        if not c:
            fails.append(w)
    # the arm
    served = json.loads(P3_SRC.read_text())
    good = json.loads(json.dumps(served))
    good["env"]["STRATA_DEBUG"] = "1"
    good["log"] = "/home/USER/ai-speed-testing/strata-compare/tmp/r24-b1-private/soak-1123/engine-soak.log"
    PV = "/home/USER/ai-speed-testing/strata-compare/tmp/r24-b1-private/soak-1123"
    ok(not cfg_problems(good, served, PV), "the arm = the served P3 + STRATA_DEBUG=1 + a private log: OK")
    b1 = json.loads(json.dumps(good)); b1["env"]["STRATA_DECODE_TIMING"] = "1"
    b2 = json.loads(json.dumps(good)); b2["args"] = list(b2["args"]) + ["--spec", "3"]
    b3 = json.loads(json.dumps(good)); b3["log"] = served["log"]
    b4 = json.loads(json.dumps(good)); del b4["env"]["STRATA_DEBUG"]
    ok(all(cfg_problems(x, served, PV) for x in (b1, b2, b3, b4)) and cfg_problems(good, served, "/elsewhere"), "another INSTR key / another arg / the served log / no STRATA_DEBUG / a log outside the private folder -> refused")
    # the decision on fixtures
    def mk(name, fail=None, minutes=270, cycles=3, dec2=1.0, acc2=1.0, gates="", pairs=40):
        o = d / name
        p = d / (name + "-priv")
        for x in (o, p):
            if x.exists():
                import shutil
                shutil.rmtree(x)
        (o / "soak").mkdir(parents=True)
        (o / "configs").mkdir()
        p.mkdir()
        elog = p / "engine.log"
        (o / "configs" / "P3.json").write_text(json.dumps({"log": str(elog)}))
        txt, steps, samples = "", [], []
        for c in range(1, cycles + 1):
            e0 = len(txt.encode())
            recs = []
            for i in range(pairs):
                a0 = len(txt.encode()) - e0
                dec = 150.0 * (dec2 if c == cycles and cycles > 1 else 1.0)
                acc = int(70 * (acc2 if c == cycles and cycles > 1 else 1.0))
                txt += (f"strata serve: prompt 30000 tokens = 0 reused + 30000 read in 900 ms (3000.0 tok/s), 500 generated in "
                        f"{int(500 / dec * 1000)} ms ({dec:.1f} tok/s), drafts accepted {acc} of 100, 1 checkpoints, 100 windows, 1.00 drafts per window\n")
                txt += "[strata] a content line SECRET\n"
                recs.append({"name": f"c{i:03d}", "eng_off": [a0, len(txt.encode()) - e0], "finish": "stop"})
            (p / f"cyc{c}-corpus").mkdir()
            (p / f"cyc{c}-corpus" / "rec.jsonl").write_text("".join(json.dumps(r) + "\n" for r in recs))
            steps.append({"cycle": c, "kind": "corpus", "rc": 0, "elog": [e0, len(txt.encode())], "min": c * 60})
            samples.append({"t": c * 3600.0, "min": c * 60.0, "elog": len(txt.encode()), "rss": 60 * 2**30, "swap": 0, "memav_gb": 30.0})
        elog.write_text(txt)
        (o / "soak" / "steps.jsonl").write_text("".join(json.dumps(s) + "\n" for s in steps))
        (o / "soak" / "samples.jsonl").write_text("".join(json.dumps(s) + "\n" for s in samples))
        (o / "soak" / "soak.json").write_text(json.dumps({"cycles": cycles, "minutes": minutes, "planned_minutes": 270, "polls": 9, "failure": fail}))
        if fail:
            (o / "soak" / "failure.json").write_text(json.dumps(fail))
        (o / "gates.txt").write_text(gates)
        return decide(o, p)
    v = mk("pass")
    ok(v[0].startswith("SOAK PASS") and "STRATA_DEBUG=1" in v[1], f"a clean soak -> SOAK PASS, the deviation named ({v[0]})")
    v = mk("crash", fail={"minute": 133.0, "check": "crash", "detail": "the engine process 4242 is gone"})
    ok(v[0].startswith("SOAK FAIL: THE FIRST FAILURE at minute 133.0: crash"), f"a crash -> SOAK FAIL naming it ({v[0][:90]})")
    v = mk("aging", dec2=0.88)
    ok(v[0].startswith("SOAK FAIL: cache aging") and "0.880" in v[0], f"the last cycle 12 % slower on the same requests -> SOAK FAIL (aging) ({v[0][:120]})")
    v = mk("agingacc", acc2=0.9)
    ok(v[0].startswith("SOAK FAIL: cache aging"), "the last cycle's acceptance 10 % lower -> SOAK FAIL (aging)")
    v = mk("short", minutes=150)
    ok(v[0].startswith("SOAK NOT DECIDED") and "150 of 270" in v[0], "only 150 of 270 traffic minutes -> SOAK NOT DECIDED")
    v = mk("onecycle", cycles=1)
    ok(v[0].startswith("SOAK NOT DECIDED") and "1 full corpus cycle" in v[0], "one corpus cycle only -> SOAK NOT DECIDED (no aging pair)")
    v = mk("gatefail", gates="swap_SOAK FAIL VmSwap > 0 during SOAK [gsk 11-24 01:00]\n")
    ok(v[0].startswith("SOAK FAIL: swap_SOAK"), "a FAIL of the start's swap gate -> SOAK FAIL")
    v = mk("kernel", gates="kfail FAIL after SOAK [gsk 11-24 01:00]\n")
    ok(v[0].startswith("SOAK FAIL: kfail"), "a kernel error -> SOAK FAIL")
    ok(all("SECRET" not in l for l in mk("pass")), "the decision holds no content line (numbers only)")
    ok(stats_of("strata serve: prompt 9 tokens = 0 reused + 9 read in 1 ms (1.0 tok/s), 70 generated in 1 ms (1.0 tok/s), drafts accepted 1 of 2, "
                "1 checkpoints, 1 windows, 1.00 drafts per window SECRET") == [], "a timing line with text after it is not parsed")
    # (review 11-23, MUST) the status lines only; content lines never matched, never copied
    lg = d / "scan.log"
    raw = "[strata] raw: 'PRIVPHRASE non-finite logits (#879) in a window, fatal GPU error (x), the engine had stopped (exit code 1)'\n"
    req = "[strata] req chat: msgs=3 tools=2 last='user':'PRIVPHRASE the engine's logits became non-finite fatal GPU error'\n"
    rid = "[strata] raw ids: [1, 2, 3] strata serve: non-finite logits (#879) in a window\n"
    quote = "user text: strata serve: non-finite logits (#879) in a decode window\n"
    real = "strata serve: non-finite logits (#879) in a decode window at position 45001 (row 2): its tokens are not emitted\n"
    lg.write_text(raw + req + rid + quote)
    ok(scan(lg) == [], "a raw-reply line, a raw-ids line, a request-preview line and a quoted line holding the phrases: NOT matched")
    lg.write_text(raw + req + real + "[strata] the engine had stopped (exit code 139); starting it again (a minute or two) ...\n"
                  + "strata batch: non-finite logits (#879) in slot 2 at position 9: it ends\n")
    hs = scan(lg)
    ok([n for n, o in hs] == ["nonfinite-engine", "engine-restart", "nonfinite-batch"] and hs[0][1] == len((raw + req).encode()),
       f"the engine's / server's own lines matched by name with their byte offsets {hs}")
    lg2 = d / "scan2.log"
    lg2.write_text("strata serve: no progress for 60 s during a request (decode) - stopping the engine\n"
                   "[strata] 503: the engine's logits became non-finite (#879)\n"
                   "[strata] 503: the model's output became non-finite (NaN) twice in a row (#879)\n"
                   "strata serve: fatal GPU error (an illegal memory access): the engine ends\n"
                   "[strata] the GPU reported a fatal error (x); the engine ended\n"
                   "[strata] the engine's logits became non-finite after 9 tokens (#879): the reply ends\n"
                   "strata serve: after non-finite logits (#879): the restored session replaces the live one\n" + req)
    ok([n for n, o in scan(lg2)] == ["stall-engine", "nonfinite-503", "nonfinite-503", "fatal-gpu-engine", "fatal-gpu-server",
                                    "nonfinite-server", "nonfinite-after"], f"every own status line by name {[n for n, o in scan(lg2)]}")
    ok([n for n, o in scan(lg, names=KINDS["fatal"])] == ["engine-restart"] and [n for n, o in scan(lg, names=KINDS["nonfinite"])] == ["nonfinite-engine", "nonfinite-batch"],
       "the kinds: fatal / nonfinite")
    import io, contextlib
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        cmd_logscan(argparse.Namespace(kinds="all", files=[f"{lg}:0"]))
    ok(buf.getvalue().startswith("LOGSCAN 3: nonfinite-engine@") and "PRIVPHRASE" not in buf.getvalue() and "45001" not in buf.getvalue(),
       "logscan prints the pattern names and offsets only - no line text")
    v = mk("lowtwo")
    ok("270 min of traffic (~4.7 h with 8080 down), shortened to fit the night" in v[1], "the verdict names the shortened soak beside the deviation")
    print(f"soak_rules selftest: {len(fails)} failure(s)")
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
    p.add_argument("--dump")
    p.add_argument("--mock-env")
    p = sub("window")
    p.add_argument("minutes", type=int)
    p = sub("cfgcheck", "config")
    p.add_argument("--served", default=str(P3_SRC))
    p.add_argument("--no-sha", action="store_true")
    p.add_argument("--priv", required=True)
    p = sp.add_parser("logscan")
    p.add_argument("--kinds", choices=tuple(KINDS), default="all")
    p.add_argument("files", nargs="+")
    p = sp.add_parser("decide")
    p.add_argument("outdir")
    p.add_argument("--priv", required=True)
    p.add_argument("--quiet", action="store_true")
    sp.add_parser("rules").add_argument("out")
    sp.add_parser("selftest").add_argument("scratch")
    a = ap.parse_args()
    if a.cmd == "selftest":
        return selftest(a.scratch)
    return {"armenv": cmd_armenv, "window": cmd_window, "cfgcheck": cmd_cfgcheck, "decide": cmd_decide, "rules": cmd_rules,
            "logscan": cmd_logscan}[a.cmd](a)


if __name__ == "__main__":
    sys.exit(main())
