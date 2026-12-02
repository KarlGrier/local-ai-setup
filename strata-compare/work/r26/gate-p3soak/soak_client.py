#!/usr/bin/env python3
"""soak_client.py - the traffic and the minute watcher of THE P3 SOAK (work/r26/gate-p3soak/gap-soak.sh; Karl 11-23, verbatim:
"P3 soak ... ~5-6 h of replayed real traffic, with P3 exactly as it will be served. Mix agent/OpenCode-shaped requests with
tool calls and pictures, prompts up to 200K, follow-ups, and research-shaped requests. Watch for errors, non-finite logits,
crashes, RAM/VRAM growth, cache aging (decode early vs late in the run), and the kernel check. Stop at the first failure and
report it; it would hold the switch."). Written 2026-11-23 at the desk; NOT RUN against a server - only its selftest and the
mock (fake servers) ran. It runs INSIDE the gap's one long P3 test server (with_server.sh on 8081; ELOG = the engine log).

THE TRAFFIC, in cycles until --minutes of traffic have passed (a step that would start after that is not started; a step
still running then is cut - its record says cut_at_end, it is not a failure, and a cut corpus cycle is no aging cycle):
  1 corpus   work/r24/gaps/corpus_client.py (r24's reviewed replayer, confirm_client.run(), UNCHANGED): the 6 seeded requests
             (R1-verify20k the long-research one), R2-report54k (the second long-research one) and the PRIVATE B1 corpus in its
             recorded order (a DS Harness agent session with tool calls + Jan runs; 265 requests): the research-shaped and the
             agent / Jan-shaped traffic. PRIVATE (Karl 11-13): its outputs only under --priv; this client never reads them.
  2 pictures lib: work/r26/gate-0217p3c/pic_client.py ask (P1 describe, P1 transcribe, P2 describe: the generated set)
  3 cold     work/r26/gate-0217p3f/prompt_client.py --size 200k / 128k / 16k (by cycle, in turn): the cold prompt + its warm
             follow-ups on the cached conversation
  4 tools    work/r22/toolrecovery/toolrecovery_live.py --shapes jan,opencode,dsh --reps 1 (the tool-call prompts)
THE WATCH, every --poll-s (60) s while traffic runs; THE FIRST FAILURE STOPS EVERYTHING (the running step's process group is
killed, failure.json written, exit 3):
  crash      the engine process (the 8081 listener's child running the config's exe) gone
  log        (review 11-23, MUST) one of the engine's / server's OWN status lines (soak_rules.py STATUS_PATTERNS: #879 /
             non-finite, fatal GPU error, engine restart - anchored at the line start in their exact forms) in the new complete
             lines of the engine log or the server log; the content lines ("[strata] raw ...", "[strata] req ...") are skipped;
             the failure names the pattern, the private file and the byte offset - never the line
  step       a step that failed: corpus / prompt client exit != 0 (the replayer's own per-request limit is not a failure),
             a picture request that raised, a tool prompt with verdict ERROR
  swap       the engine's VmSwap > 0 (the standing rule; the driver's watch also writes it)
  mem        MemAvailable < 12 GB on 2 polls in a row (the floor; the driver's watch also writes it)
  foreign / driver   the driver's watch files (--flags: TAG.foreign / .swap / .mem) non-empty
  growth     (review 11-23, LOW 1: the clock starts after the first 200K cold step - the cold sizes run 200K, 128K, 16K - and
             never before 60 min) the maxima of 30-min windows: the last four strictly increasing AND their rise >= 1.5 GiB
             (the engine's VmRSS) or >= 384 MiB (either card's memory.used) -> FAIL (the caches fill early and stop; a steady
             climb later is a leak)
Outputs: --out (results, aggregates only): samples.jsonl (per poll: time, engine RSS / swap, MemAvailable, each card's MiB, the
engine log's size), steps.jsonl (per step: cycle, kind, rc, seconds, the engine-log range), failure.json (only on a
failure), soak.json (the end); --priv: every client's own outputs.

  soak_client.py run URL OUT --priv DIR --cfg CONFIG --minutes M --label L --plan REQPLAN --corpus-plan CPLAN
                     --slog-dir DIR --flags DIR --tag TAG [--poll-s 60] [--clients DIR] [--engine-pid PID] [--nvsmi CMD]
                     [--memav-file F] [--growth-start-min 60] [--growth-win-min 30]
  soak_client.py selftest DIR
"""
import json
import os
import re
import signal
import subprocess
import sys
import threading
import time
from pathlib import Path

WS = Path("/home/USER/ai-speed-testing/strata-compare")
PY = str(WS / ".venv/bin/python")
CORPUS = WS / "work/r24/gaps/corpus_client.py"
PROMPTS = WS / "work/r26/gate-0217p3f/prompt_client.py"
TOOLREC = WS / "work/r22/toolrecovery/toolrecovery_live.py"
PICLIB = WS / "work/r26/gate-0217p3c/pic_client.py"
SIZES = ("200k", "128k", "16k")   # (review 11-23, LOW 1: the 200K conversation first, so the chat cache's biggest park is early)
RULES = Path(__file__).resolve().parent / "soak_rules.py"   # (its STATUS_PATTERNS / SKIP_PREFIXES: the one definition)


def rules_mod():
    import importlib.util
    s = importlib.util.spec_from_file_location("soak_rules_client", RULES)
    m = importlib.util.module_from_spec(s)
    s.loader.exec_module(m)
    return m


RM = rules_mod()


def scan_lines(data, base):
    """[(pattern name, byte offset)] of the status lines in complete lines of DATA (bytes, starting at BASE); content lines
    (raw replies, raw ids, request previews) skipped; no text returned"""
    out, pos = [], base
    for raw in data.splitlines(keepends=True):
        line = raw.decode("utf-8", "replace").rstrip("\n")
        if not line.startswith(RM.SKIP_PREFIXES):
            for n, rx in RM.STATUS_PATTERNS.items():
                if rx.match(line):
                    out.append((n, pos))
                    break
        pos += len(raw)
    return out
GIB, MIB = 1 << 30, 1 << 20
RSS_RISE = 1.5 * GIB
VRAM_RISE = 384 * MIB
MEM_FLOOR_GB = 12


def growth_fail(samples, key, rise, start_s, win_s):
    """(failed, why) for one series: after start_s, the maxima of win_s windows; the last four strictly increasing and their
    rise >= rise"""
    if not samples:
        return False, ""
    t0 = samples[0]["t"]
    wins = {}
    for s in samples:
        dt_ = s["t"] - t0
        v = s.get(key)
        if dt_ < start_s or v is None:
            continue
        wins.setdefault(int((dt_ - start_s) // win_s), []).append(v)
    full = [max(wins[k]) for k in sorted(wins)][:-1] if wins else []   # (the running window is not full yet)
    if len(full) < 4:
        return False, ""
    last = full[-4:]
    inc = all(b > a for a, b in zip(last, last[1:]))
    if inc and last[-1] - last[0] >= rise:
        return True, f"{key}: the last four {win_s // 60}-min window maxima rise steadily by {(last[-1] - last[0]) / MIB:.0f} MiB (>= {rise / MIB:.0f})"
    return False, ""


class Soak:
    def __init__(self, a):
        self.a = a
        self.out, self.priv = Path(a.out), Path(a.priv)
        self.out.mkdir(parents=True, exist_ok=True)
        self.priv.mkdir(parents=True, exist_ok=True)
        os.chmod(self.priv, 0o700)
        self.cfg = json.loads(Path(a.cfg).read_text())
        self.elog = os.environ.get("ELOG") or self.cfg.get("log")
        self.fail = None
        self.lock = threading.Lock()
        self.proc = None
        self.samples = []
        self.memlow = 0
        self.eoff = self.size(self.elog)
        self.soff = {"elog": self.eoff}
        self.g0 = None   # (seconds from the start: the end of the first 200K cold step - the growth clock)   # (the engine log from the soak's start; a server log from its top)
        self.epid = int(a.engine_pid) if a.engine_pid else None
        self.epid_file = a.engine_pid_file   # (the mock: its fake engine's pid, written by its with_server stub)
        self.t0 = time.time()
        self.end = self.t0 + a.minutes * 60

    @staticmethod
    def size(p):
        try:
            return os.path.getsize(p)
        except (OSError, TypeError):
            return 0

    def failed(self, check, detail):
        with self.lock:
            if self.fail is None:
                self.fail = {"time": time.strftime("%F %T"), "minute": round((time.time() - self.t0) / 60, 1), "check": check,
                             "detail": detail[:400]}
                (self.out / "failure.json").write_text(json.dumps(self.fail, indent=1) + "\n")
                print(f"SOAK FAILURE ({check}): {detail[:300]}", flush=True)
                if self.proc is not None and self.proc.poll() is None:
                    try:
                        os.killpg(self.proc.pid, signal.SIGKILL)
                    except OSError:
                        pass

    # ---- the engine
    def find_engine(self):
        if self.epid:
            return self.epid
        if self.epid_file and os.path.exists(self.epid_file):
            self.epid = int(Path(self.epid_file).read_text().split()[0])
            return self.epid
        out = subprocess.run(["ss", "-ltnpH", "sport = :8081"], capture_output=True, text=True).stdout
        m = re.search(r"pid=(\d+)", out)
        if not m:
            return None
        for c in subprocess.run(["pgrep", "-P", m.group(1)], capture_output=True, text=True).stdout.split():
            try:
                if os.readlink(f"/proc/{c}/exe") == self.cfg["exe"]:
                    self.epid = int(c)
                    return self.epid
            except OSError:
                continue
        return None

    def status(self, pid):
        d = {}
        try:
            for l in Path(f"/proc/{pid}/status").read_text().splitlines():
                k, _, v = l.partition(":")
                if k in ("VmRSS", "VmSwap"):
                    d[k] = int(v.split()[0]) * 1024
        except OSError:
            return None
        return d

    def memav_gb(self):
        if self.a.memav_file and os.path.exists(self.a.memav_file):
            return float(Path(self.a.memav_file).read_text().strip())
        for l in Path("/proc/meminfo").read_text().splitlines():
            if l.startswith("MemAvailable:"):
                return int(l.split()[1]) / 1048576
        return None

    def vram(self):
        try:
            r = subprocess.run(self.a.nvsmi.split() + ["--query-gpu=index,memory.used", "--format=csv,noheader,nounits"],
                               capture_output=True, text=True, timeout=20)
            return {f"gpu{int(x.split(',')[0])}": int(x.split(",")[1]) * MIB for x in r.stdout.strip().splitlines() if "," in x}
        except (OSError, subprocess.SubprocessError, ValueError):
            return {}

    def scan_new(self, path, key):
        """the status lines among the complete new lines of a log (review 11-23, MUST: anchored, content skipped, no text)"""
        try:
            with open(path, "rb") as f:
                base = self.soff.get(key, 0)
                f.seek(base)
                b = f.read()
        except (OSError, TypeError):
            return []
        end = b.rfind(b"\n") + 1   # (a line still being written is read at the next poll)
        self.soff[key] = base + end
        return [(n, o, path) for n, o in scan_lines(b[:end], base)]

    def server_log(self):
        d = Path(self.a.slog_dir)
        c = sorted(d.glob(f"server_{self.a.label}_*.log"), key=lambda p: p.stat().st_mtime) if d.exists() else []
        return str(c[-1]) if c else None

    def poll(self):
        pid = self.find_engine()
        s = {"t": round(time.time(), 1), "min": round((time.time() - self.t0) / 60, 2), "elog": self.size(self.elog)}
        if pid is None or not os.path.exists(f"/proc/{pid}"):
            self.failed("crash", f"the engine process ({pid or 'none found under the 8081 listener'}) is gone")
            return
        try:
            state = Path(f"/proc/{pid}/stat").read_text().rsplit(")", 1)[1].split()[0]
        except (OSError, IndexError):
            state = "X"
        if state in ("Z", "X"):   # (a dead engine its parent has not reaped yet)
            self.failed("crash", f"the engine process {pid} has exited (state {state})")
            return
        st = self.status(pid)
        if st is None:
            self.failed("crash", f"the engine process {pid} is gone")
            return
        s["rss"], s["swap"] = st.get("VmRSS"), st.get("VmSwap", 0)
        s["memav_gb"] = round(self.memav_gb() or 0, 2)
        s.update(self.vram())
        self.samples.append(s)
        with open(self.out / "samples.jsonl", "a") as f:
            f.write(json.dumps(s) + "\n")
        if (s["swap"] or 0) > 0:
            self.failed("swap", f"the engine's VmSwap {s['swap'] // 1024} kB > 0 (the standing swap rule)")
        self.memlow = self.memlow + 1 if s["memav_gb"] < MEM_FLOOR_GB else 0
        if self.memlow >= 2:
            self.failed("mem", f"MemAvailable {s['memav_gb']} GB < {MEM_FLOOR_GB} GB on 2 polls in a row")
        hits = self.scan_new(self.elog, "elog")
        sl = self.server_log()
        if sl:
            hits += self.scan_new(sl, "slog")
        if hits:   # (the pattern's name, the private file and the byte offset - never the line)
            n, o, path = hits[0]
            self.failed("log", f"{n} at byte {o} of the private {Path(path).name}")
        for ext in ("foreign", "swap", "mem", "timeout"):
            p = Path(self.a.flags) / f"{self.a.tag}.{ext}"
            if p.exists() and p.stat().st_size > 0:
                self.failed("driver-" + ext, f"the driver's watch file {p.name} (results/.../foreign)")
        if self.g0 is None:   # (review 11-23, LOW 1: the growth clock starts after the first 200K conversation, never before 60 min)
            return
        for key, rise in [("rss", RSS_RISE)] + [(k, VRAM_RISE) for k in s if k.startswith("gpu")]:
            bad, why = growth_fail(self.samples, key, rise, max(self.a.growth_start_min * 60, self.g0), self.a.growth_win_min * 60)
            if bad:
                self.failed("growth", why)

    def watch(self, stop):
        while not stop.is_set() and self.fail is None:
            self.poll()
            stop.wait(self.a.poll_s)

    # ---- the steps
    def step(self, cyc, kind, cmd, env=None):
        if self.fail is not None:
            return 1
        e0, t = self.size(self.elog), time.time()
        with open(self.priv / f"cyc{cyc}-{kind}.out", "w") as fo:
            self.proc = subprocess.Popen(cmd, stdout=fo, stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL, start_new_session=True,
                                         env={**os.environ, **(env or {})})
            cut = False
            try:   # (the traffic's end: a step still running then is cut - not a failure; a cut corpus cycle is no aging cycle)
                rc = self.proc.wait(timeout=max(1.0, self.end - time.time()))
            except subprocess.TimeoutExpired:
                try:
                    os.killpg(self.proc.pid, signal.SIGKILL)
                except OSError:
                    pass
                self.proc.wait()
                rc, cut = "cut", True
        self.proc = None
        rec = {"cycle": cyc, "kind": kind, "rc": rc, "secs": round(time.time() - t, 1), "elog": [e0, self.size(self.elog)],
               "min": round((t - self.t0) / 60, 2), "cut_at_end": cut}
        with open(self.out / "steps.jsonl", "a") as f:
            f.write(json.dumps(rec) + "\n")
        if rc != 0 and not cut and self.fail is None:
            self.failed("step", f"cycle {cyc} {kind}: exit {rc} (its own outputs in the private folder)")
        return rc

    def pictures(self, cyc):
        import importlib.util
        s = importlib.util.spec_from_file_location("pic_client_soak", self.a.piclib)
        pc = importlib.util.module_from_spec(s)
        s.loader.exec_module(pc)
        setdir = self.priv / "picset"
        if not (setdir / "truth.json").exists():
            pc.cmd_set(str(setdir))
        e0, t = self.size(self.elog), time.time()
        rc, n = 0, 0
        with open(self.priv / f"cyc{cyc}-pictures.jsonl", "w") as fo:
            for pic, kind in (("P1", "describe"), ("P1", "transcribe"), ("P2", "describe")):
                if self.fail is not None:
                    break
                img = setdir / (pc.P1_NAME if pic == "P1" else pc.P2_NAME)
                try:
                    r = pc.ask(self.a.url, str(img), pc.pb().TRANSCRIBE if kind == "transcribe" else pc.pb().DESCRIBE, n, pc.PIC_SEED0 + cyc * 10 + n)
                    fo.write(json.dumps({"picture": pic, "kind": kind, **r}) + "\n")
                    if not (r.get("answer") or "").strip():
                        rc = 1
                except Exception as ex:   # noqa: BLE001
                    fo.write(json.dumps({"picture": pic, "kind": kind, "error": type(ex).__name__}) + "\n")
                    rc = 1
                n += 1
        rec = {"cycle": cyc, "kind": "pictures", "rc": rc, "secs": round(time.time() - t, 1), "elog": [e0, self.size(self.elog)],
               "min": round((t - self.t0) / 60, 2)}
        with open(self.out / "steps.jsonl", "a") as f:
            f.write(json.dumps(rec) + "\n")
        if rc and self.fail is None:
            self.failed("step", f"cycle {cyc} pictures: a request failed or came back empty")

    def tools_ok(self, cyc):
        bad = []
        for f in (self.priv / f"cyc{cyc}-tools").glob("live-*.jsonl"):
            for l in f.read_text().splitlines():
                if l.strip() and json.loads(l).get("verdict") == "ERROR":
                    bad.append(json.loads(l).get("id"))
        if bad and self.fail is None:
            self.failed("step", f"cycle {cyc} tools: {len(bad)} request(s) answered with an error ({', '.join(map(str, bad[:5]))})")

    def run(self):
        a = self.a
        cl = Path(a.clients) if a.clients else None
        corpus = str(cl / "corpus_client.py") if cl else str(CORPUS)
        prompts = str(cl / "prompt_client.py") if cl else str(PROMPTS)
        toolrec = str(cl / "toolrecovery_live.py") if cl else str(TOOLREC)
        stop = threading.Event()
        w = threading.Thread(target=self.watch, args=(stop,), daemon=True)
        w.start()
        end = self.end = self.t0 + a.minutes * 60
        cyc = 0
        while self.fail is None and time.time() < end:
            cyc += 1
            plan = [("corpus", [PY, "-I", "-B", corpus, a.url, str(self.priv / f"cyc{cyc}-corpus"), "--plan", a.plan, "--corpus-plan",
                                a.corpus_plan, "--label", f"{a.label}-c{cyc}", "--elog-base", "@E@"] + (["--server-log", "@S@"])),
                    ("pictures", None),
                    ("cold", [PY, "-I", "-B", prompts, a.url, str(self.priv / f"cyc{cyc}-cold"), "--size", SIZES[(cyc - 1) % 3],
                              "--label", f"{a.label}-p{cyc}", "--elog-base", "@E@"]),
                    ("tools", [PY, "-I", "-B", toolrec, a.url, "--label", f"{a.label}-t{cyc}", "--shapes", "jan,opencode,dsh", "--reps", "1",
                               "--out-dir", str(self.priv / f"cyc{cyc}-tools")])]
            for kind, cmd in plan:
                if self.fail is not None or time.time() >= end:
                    break
                if kind == "pictures":
                    self.pictures(cyc)
                    continue
                cmd = [str(self.size(self.elog)) if x == "@E@" else (self.server_log() or "") if x == "@S@" else x for x in cmd]
                self.step(cyc, kind, cmd)
                if kind == "cold" and SIZES[(cyc - 1) % 3] == "200k" and self.g0 is None:
                    self.g0 = time.time() - self.t0
                if kind == "tools":
                    self.tools_ok(cyc)
        stop.set()
        w.join(timeout=a.poll_s + 30)
        if self.fail is None:
            self.poll()   # (the last look)
        res = {"cycles": cyc, "minutes": round((time.time() - self.t0) / 60, 1), "planned_minutes": a.minutes, "polls": len(self.samples),
               "failure": self.fail}
        (self.out / "soak.json").write_text(json.dumps(res, indent=1) + "\n")
        print(f"soak: {cyc} cycle(s), {res['minutes']} min, {len(self.samples)} polls, " + (f"FAILURE {self.fail['check']}" if self.fail else "no failure"),
              flush=True)
        return 3 if self.fail else 0


def selftest(d):
    d = Path(d)
    d.mkdir(parents=True, exist_ok=True)
    fails = []

    def ok(c, w):
        print(("ok   " if c else "FAIL ") + w)
        if not c:
            fails.append(w)
    t0 = 1000.0
    flat = [{"t": t0 + i * 60, "rss": 60 * GIB + (i % 3) * MIB} for i in range(300)]
    ok(not growth_fail(flat, "rss", RSS_RISE, 3600, 1800)[0], "growth: a flat RSS (jitter only) passes")
    early = [{"t": t0 + i * 60, "rss": 50 * GIB + min(i, 50) * 240 * MIB} for i in range(300)]
    ok(not growth_fail(early, "rss", RSS_RISE, 3600, 1800)[0], "growth: the caches filling in the first hour, then flat, passes")
    leak = [{"t": t0 + i * 60, "rss": 60 * GIB + i * 20 * MIB} for i in range(300)]
    ok(growth_fail(leak, "rss", RSS_RISE, 3600, 1800)[0], "growth: a steady 1.2 GiB/h climb (1.76 GiB over the last four 30-min maxima) after the first hour -> FAIL")
    slowleak = [{"t": t0 + i * 60, "rss": 60 * GIB + i * 12 * MIB} for i in range(300)]
    ok(not growth_fail(slowleak, "rss", RSS_RISE, 3600, 1800)[0], "growth: 0.7 GiB/h (1.05 GiB over the four maxima) is under the bound: passes")
    small = [{"t": t0 + i * 60, "rss": 60 * GIB + i * 2 * MIB} for i in range(300)]
    ok(not growth_fail(small, "rss", RSS_RISE, 3600, 1800)[0], "growth: a slow climb under 1.5 GiB over the four windows passes")
    vr = [{"t": t0 + i * 60, "gpu0": 14000 * MIB + i * 5 * MIB} for i in range(300)]
    ok(growth_fail(vr, "gpu0", VRAM_RISE, 3600, 1800)[0], "growth: a card's memory climbing 450 MiB over the four maxima -> FAIL")
    raw = b"[strata] raw: 'PRIVPHRASE non-finite logits (#879) in a window; fatal GPU error (x); the engine had stopped (exit code 1)'\n"
    req = b"[strata] req chat: msgs=3 tools=2 last='user':'PRIVPHRASE the engine's logits became non-finite fatal GPU error'\n"
    ok(scan_lines(raw + req + b"[strata] raw ids: [1, 2] strata serve: fatal GPU error (x)\n", 0) == [],
       "a raw-reply line, a raw-ids line and a request-preview line holding the phrases: NOT failure lines")
    real = b"strata serve: non-finite logits (#879) in a decode window at position 9 (row 1): its tokens are not emitted\n"
    ok(scan_lines(raw + req + real, 100) == [("nonfinite-engine", 100 + len(raw + req))]
       and scan_lines(b"[strata] the engine had stopped (exit code 139); starting it again\n", 0) == [("engine-restart", 0)]
       and scan_lines(b"strata serve: prompt 9 tokens = 0 reused + 9 read in 1 ms (1.0 tok/s)\n", 0) == [],
       "the engine's own #879 line and the server's restart line matched by name and offset; a timing line is not one")
    print(f"soak_client selftest: {len(fails)} failure(s)")
    return 1 if fails else 0


def main(argv):
    if argv[:1] == ["selftest"] and len(argv) == 2:
        return selftest(argv[1])
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=("run",))
    ap.add_argument("url")
    ap.add_argument("out")
    for k in ("--priv", "--cfg", "--label", "--plan", "--corpus-plan", "--slog-dir", "--flags", "--tag"):
        ap.add_argument(k, required=True)
    ap.add_argument("--minutes", type=float, required=True)
    ap.add_argument("--poll-s", type=float, default=60)
    ap.add_argument("--clients")
    ap.add_argument("--piclib", default=str(PICLIB))
    ap.add_argument("--engine-pid")
    ap.add_argument("--engine-pid-file")
    ap.add_argument("--nvsmi", default="nvidia-smi")
    ap.add_argument("--memav-file")
    ap.add_argument("--growth-start-min", type=float, default=60)
    ap.add_argument("--growth-win-min", type=float, default=30)
    a = ap.parse_args(argv)
    if not re.match(r"^http://127\.0\.0\.1:\d+/?$", a.url):
        print("refused (nothing sent): 127.0.0.1 only")
        return 2
    return Soak(a).run()


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
