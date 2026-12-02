#!/usr/bin/env python3
"""watch.py - THE DECODE WATCH after the switch of the daily 8080 from P028x to P3 (r26, written 2026-11-23 at the desk).
Karl's post-switch item 4, verbatim: "Decode watch: for the next ~5 working days, log real-session decode tok/s (and
acceptance) from the daily monitor and compare it with P028x's recent history. If P3 is lower by more than the noise
floor, tell me; rollback is my call."  It reads logs only, changes nothing on the model side and never acts: rollback is
Karl's call (work/r26/switch-p3/served-p3.sh p028x).

THE SOURCE ("the daily monitor"): the served engine's own per-request timing line, which the engine writes into the served
config's "log" (logs/engine-P028x.log while P028x serves; logs/engine-r26p0217-p3.log for P3) after every request:
  strata serve: prompt P tokens = R reused + K read in T ms (X tok/s), G generated in T ms (D tok/s), drafts accepted a of b,
  c checkpoints, w windows, x drafts per window
PRIVACY (Karl: never read his chats): only two kinds of line are ever parsed, each by an anchored regex that admits digits
only in its fields (STATS_RE, START_RE below); every other line - anything with content - is read past and never kept,
printed or written. The server logs (logs/run/strata_<time>_8080.log) give only their file name's time, their file time and
the `config=` path of their first line.
WHICH REQUESTS COUNT (only 8080's own real sessions): an engine start ("[strata] <time> engine started: <exe> --serve")
counts when an 8080 server log of configs/P028x.json was running then (its start <= the engine start <= its last write +
60 s): test servers run on 8081 with their own logs, and gaps stop 8080 - a start in the served log with no 8080 server
around it (a test that used the served config itself, as twice on 11-06) is left out. The requests are that start's lines
up to the next start, dated by the start. Requests with fewer than 64 generated tokens (the warm-up, phase_end's "Say OK.",
one-token probes) are left out: their speed is the window overhead, not decode.
THE BUILDS: by the start line's exe: engine-r23afetch/strata (153ce47d3ef0) = P028x as served since 11-09 20:06 = THE
HISTORY; engine-r26p0217s2/strata (f078f2684360) = P3 = THE WATCH; engine-r22p028x (P028x before 11-09) is INFO only.
LIKE FOR LIKE - THREE MEASURES (review 11-23, SHOULD: a decode loss through lower acceptance must show too):
  decode-in-cells  a request's decode tok/s / the history's median in its cell of generated length (64-255 / 256-1023 /
                   1024-4095 / 4096+) x prompt size (P = reused + read: <4K / 4-16K / 16-64K / 64K+) x draft acceptance (a / b:
                   <0.5 / 0.5-0.7 / 0.7-0.8 / 0.8+): the engine's speed at a given acceptance
  decode-overall   the same over generated length x prompt size cells only (acceptance-agnostic): the real-session tok/s as
                   Karl means it - a loss that comes from lower acceptance shows here
  acceptance       a / b / the history's median a / b in its generated length x prompt size cell
(cells with fewer than 5 history requests are left out); a day's (or a pool's) value = the median of its requests'.
Requests are dated by their engine start (the timing line has no time; review LOW 1): a start that runs past midnight puts
the next day's requests on the start's day, so a day's verdict can blur; the cumulative pool is not affected.
THE NOISE FLOORS (one per measure): the history's own day-to-day spread - each history day with >= 30 counted requests
against the rest of the history (leave-that-day-out): floor = the largest |1 - that day's value|; for a pool of k P3 days,
the largest of the history's k-day windows (leave-the-window-out; never below 1 %).
VERDICTS (each measure, a P3 day with >= 30 counted requests and the cumulative pool of P3 days so far): value < 1 - floor ->
LOWER BEYOND NOISE; > 1 + floor -> HIGHER; else WITHIN NOISE; fewer requests -> TOO FEW REQUESTS (n). ONE critical alert a
run (-a "Strata gaps" -u critical, the ntfy path) when ANY of the three is LOWER BEYOND NOISE for today, yesterday or the
cumulative pool; the DAY report shows all three.

  watch.py baseline [--out FILE]   the history table (per day, per cell) and the noise floor; no alert
  watch.py run [--now "YYYY-MM-DD HH:MM"] [--no-alert]
                                   the daily summary -> results/r26/decode-watch/DAY-<date>.md (today so far + every P3 day +
                                   the cumulative pool); an alert only when LOWER BEYOND NOISE; after the 5th working day of
                                   P3 (weekdays from its first start) it writes FINAL-<date>.md and disables its own timer
                                   (decode-watch.timer) - the watch then stops itself
  watch.py selftest DIR            synthetic logs: equal / lower / higher; a gate start excluded; content lines never parsed
Test overrides (selftest only, DW_TEST=1): DW_LOGS, DW_SRVGLOB, DW_OUT, DW_NOTIFY, DW_TIMER_CMD.
Exit 0 = done (any verdict), 1 = LOWER BEYOND NOISE reported, 2 = usage / no history.
"""
import datetime as dt
import glob
import json
import os
import re
import statistics as st
import subprocess
import sys
from pathlib import Path

WS = Path("/home/USER/ai-speed-testing/strata-compare")
TEST = os.environ.get("DW_TEST") == "1"


def ov(k, d):
    return os.environ.get(k, d) if TEST else d


ENGINE_LOGS = ov("DW_LOGS", f"{WS}/logs/engine-P028x.log:{WS}/logs/engine-r26p0217-p3.log").split(":")
SRV_GLOB = ov("DW_SRVGLOB", f"{WS}/logs/run/strata_*_8080.log")
OUT = Path(ov("DW_OUT", f"{WS}/results/r26/decode-watch"))
NOTIFY = ov("DW_NOTIFY", "notify-send")
TIMER_CMD = ov("DW_TIMER_CMD", "systemctl --user disable --now decode-watch.timer")
SERVED_CFG = "configs/P028x.json"
HIST_EXE = f"{WS}/engine-r23afetch/strata"
P3_EXE = f"{WS}/engine-r26p0217s2/strata"
OLD_EXE = f"{WS}/engine-r22p028x/strata"
P3_SHA = "f078f2684360"
MIN_GEN = 64
MIN_CELL = 5
MIN_DAY = 30
WORK_DAYS = 5

# the two lines ever parsed: digits only in the fields, anchored at both ends (STATS_RE) / at the start with the exe path
STATS_RE = re.compile(r"^strata serve: prompt (\d+) tokens = (\d+) reused \+ (\d+) read in (\d+) ms \(([\d.]+) tok/s\), "
                      r"(\d+) generated in (\d+) ms \(([\d.]+) tok/s\), drafts accepted (\d+) of (\d+), (\d+) checkpoints, "
                      r"(\d+) windows, ([\d.]+) drafts per window$")
START_RE = re.compile(r"^\[strata\] (\d{4}-\d\d-\d\d \d\d:\d\d:\d\d) engine started: (/[\w./-]+) --serve( |$)")
SRVNAME_RE = re.compile(r"strata_(\d{8}T\d{6})_8080\.log$")
CONFIG_RE = re.compile(r"^# run-strata \S+ config=(/[\w./-]+)( |$)")
GEN_B = (64, 256, 1024, 4096)
CTX_B = (0, 4096, 16384, 65536)
ACC_B = (0.0, 0.5, 0.7, 0.8)


def bucket(x, edges):
    i = 0
    for k, e in enumerate(edges):
        if x >= e:
            i = k
    return i


def label(edges, i, fmt):
    lo = edges[i]
    hi = edges[i + 1] if i + 1 < len(edges) else None
    return f"{fmt(lo)}-{fmt(hi)}" if hi is not None else f"{fmt(lo)}+"


def k_(x):
    return f"{x // 1024}K" if x >= 1024 else str(x)


# ------------------------------------------------------------------------------------------------ parsing (numbers only)
def server_runs(pattern=None):
    """[(start, last write, config path)] of every 8080 server log - its name's time, its file time, its first line's config="""
    out = []
    for f in glob.glob(pattern or SRV_GLOB):
        m = SRVNAME_RE.search(f)
        if not m:
            continue
        try:
            with open(f, errors="replace") as fh:
                h = CONFIG_RE.match(fh.readline())
            out.append((dt.datetime.strptime(m.group(1), "%Y%m%dT%H%M%S"), dt.datetime.fromtimestamp(os.path.getmtime(f)),
                        h.group(1) if h else None))
        except (OSError, ValueError):
            continue
    return sorted(out)


def read_starts(paths):
    """every engine start of the logs with its requests (the STATS_RE fields only); nothing else of a log is kept"""
    starts = []
    for p in paths:
        cur = None
        try:
            fh = open(p, errors="replace")
        except OSError:
            continue
        with fh:
            for line in fh:
                m = START_RE.match(line)
                if m:
                    cur = {"t": dt.datetime.strptime(m.group(1), "%Y-%m-%d %H:%M:%S"), "exe": m.group(2), "log": p, "req": []}
                    starts.append(cur)
                    continue
                m = STATS_RE.match(line.rstrip("\n"))
                if m and cur is not None:
                    g = m.groups()
                    cur["req"].append({"prompt": int(g[0]), "reused": int(g[1]), "gen": int(g[5]), "gen_ms": int(g[6]),
                                       "dec": float(g[7]), "acc": int(g[8]), "drafts": int(g[9]), "windows": int(g[11])})
    return sorted(starts, key=lambda s: s["t"])


def own_8080(start, runs):
    for s, e, cfg in runs:
        if s <= start["t"] <= e + dt.timedelta(seconds=60):
            return bool(cfg) and cfg.endswith(SERVED_CFG)
    return False


def build_of(exe):
    return {HIST_EXE: "P028x", P3_EXE: "P3", OLD_EXE: "P028x-pre-1109"}.get(exe, "other")


def requests(paths=None, runs=None):
    """the counted requests: [(datetime of its start, build, request)] - 8080's own starts, >= MIN_GEN generated"""
    runs = server_runs() if runs is None else runs
    out, excluded = [], 0
    for s in read_starts(paths or ENGINE_LOGS):
        if not own_8080(s, runs):
            excluded += len(s["req"])
            continue
        b = build_of(s["exe"])
        for r in s["req"]:
            if r["gen"] >= MIN_GEN and r["dec"] > 0:
                out.append((s["t"], b, r))
    return out, excluded


def cell(r):
    acc = r["acc"] / r["drafts"] if r["drafts"] else 0.0
    return (bucket(r["gen"], GEN_B), bucket(r["prompt"], CTX_B), bucket(acc, ACC_B))


def acc_of(r):
    return r["acc"] / r["drafts"] if r["drafts"] else None


# ------------------------------------------------------------------------------------------------ the comparison
def medians(reqs, key, val):
    d = {}
    for r in reqs:
        v = val(r)
        if v is not None:
            d.setdefault(key(r), []).append(v)
    return {k: (st.median(v), len(v)) for k, v in d.items()}


MEASURES = ("decode-in-cells", "decode-overall", "acceptance")
MLABEL = {"decode-in-cells": "decode in cells (generated x prompt x acceptance)",
          "decode-overall": "decode overall (generated x prompt: the real-session tok/s, acceptance-agnostic)",
          "acceptance": "acceptance (generated x prompt)"}


def rel(reqs, base):
    """{measure: (relative value, n)} of a pool against a base pool: decode within generated x prompt x acceptance cells,
    decode within generated x prompt cells only (a loss through lower acceptance shows here), acceptance within
    generated x prompt cells"""
    dm = medians(base, cell, lambda r: r["dec"])
    om = medians(base, lambda r: cell(r)[:2], lambda r: r["dec"])
    am = medians(base, lambda r: cell(r)[:2], acc_of)

    def ok(m, k):
        return k in m and m[k][1] >= MIN_CELL and m[k][0] > 0
    rd = [r["dec"] / dm[cell(r)][0] for r in reqs if ok(dm, cell(r))]
    ro = [r["dec"] / om[cell(r)[:2]][0] for r in reqs if ok(om, cell(r)[:2])]
    ra = [acc_of(r) / am[cell(r)[:2]][0] for r in reqs if acc_of(r) is not None and ok(am, cell(r)[:2])]
    return {"decode-in-cells": (st.median(rd) if rd else None, len(rd)), "decode-overall": (st.median(ro) if ro else None, len(ro)),
            "acceptance": (st.median(ra) if ra else None, len(ra))}


def by_day(rows):
    d = {}
    for t, b, r in rows:
        d.setdefault(t.date(), []).append(r)
    return d


def floors(hist_days):
    """{k: {measure: (floor, [per-window relative values])}} from the history's days (>= MIN_DAY each): each k-day window
    against the rest of the history; floor = the largest |1 - x|, at least 1 %"""
    days = sorted(x for x in hist_days if len(hist_days[x]) >= MIN_DAY)
    out = {}
    for k in range(1, max(1, len(days) - 1) + 1):
        w = {m: [] for m in MEASURES}
        for i in range(len(days) - k + 1):
            win = days[i:i + k]
            pool = [r for x in win for r in hist_days[x]]
            rest = [r for x in hist_days if x not in win for r in hist_days[x]]
            for m, (x, n) in rel(pool, rest).items():
                if x is not None and n >= MIN_DAY:
                    w[m].append(x)
        if w["decode-in-cells"]:
            out[k] = {m: ((max(0.01, max(abs(1 - x) for x in w[m])), w[m]) if w[m] else (None, [])) for m in MEASURES}
    return out, days


def floor_for(fl, k, m):
    if not fl:
        return None
    return fl[min(k, max(fl))][m][0]


def verdict(x, floor, n):
    if x is None or n < MIN_DAY:
        return f"TOO FEW REQUESTS ({n})"
    if floor is None:
        return "NO NOISE FLOOR"
    if x < 1 - floor:
        return "LOWER BEYOND NOISE"
    if x > 1 + floor:
        return "HIGHER"
    return "WITHIN NOISE"


def pct(x):
    return "-" if x is None else f"{(x - 1) * 100:+.1f} %"


def fpct(f):
    return "-" if f is None else f"+/- {f * 100:.1f} %"


def gen_table(pool, base):
    """per generated-length bucket: the pool's and the base's median decode / acceptance, n"""
    lines = ["| generated | n | decode tok/s (median) | history | acceptance | history |", "|---|---|---|---|---|---|"]
    for i in range(len(GEN_B)):
        p = [r for r in pool if bucket(r["gen"], GEN_B) == i]
        h = [r for r in base if bucket(r["gen"], GEN_B) == i]
        if not p and not h:
            continue
        f = lambda xs, fn: (f"{st.median([fn(r) for r in xs if fn(r) is not None]):.3g}" if [r for r in xs if fn(r) is not None] else "-")  # noqa: E731
        lines.append(f"| {label(GEN_B, i, str)} | {len(p)} | {f(p, lambda r: r['dec'])} | {f(h, lambda r: r['dec'])} | "
                     f"{f(p, acc_of)} | {f(h, acc_of)} |")
    return lines


# ------------------------------------------------------------------------------------------------ the commands
def history(rows):
    return [r for t, b, r in rows if b == "P028x"], by_day([(t, b, r) for t, b, r in rows if b == "P028x"])


def cmd_baseline(out=None, paths=None, runs=None):
    rows, excl = requests(paths, runs)
    hist, hd = history(rows)
    if not hist:
        print("no P028x history (engine-r23afetch starts on 8080) found")
        return 2
    fl, days = floors(hd)
    L = [f"# Decode watch: P028x's history (engine-r23afetch 153ce47d3ef0, 8080's own starts, >= {MIN_GEN} generated)", "",
         f"{len(hist)} counted requests on {len(hd)} days ({len(days)} with >= {MIN_DAY}); {excl} request lines of starts "
         "with no 8080 server around them left out (tests); the pre-11-09 engine-r22p028x is not in it. Requests are dated by "
         "their engine start (a start running past midnight puts the next day's requests on the start's day).", "",
         "| day | weekday | counted | decode tok/s median | acceptance median | decode in cells (v the rest) | decode overall | acceptance |",
         "|---|---|---|---|---|---|---|---|"]
    for d in sorted(hd):
        rest = [r for x in hd if x != d for r in hd[x]]
        rr = rel(hd[d], rest) if rest else {m: (None, 0) for m in MEASURES}
        accs = [acc_of(r) for r in hd[d] if acc_of(r) is not None]
        L.append(f"| {d} | {d.strftime('%a')} | {len(hd[d])} | {st.median([r['dec'] for r in hd[d]]):.1f} | "
                 f"{(f'{st.median(accs):.3f}' if accs else '-')} | {pct(rr['decode-in-cells'][0])} (n {rr['decode-in-cells'][1]}) | "
                 f"{pct(rr['decode-overall'][0])} | {pct(rr['acceptance'][0])} |")
    L += ["", "By generated length (all history days):", ""] + gen_table(hist, hist)
    L += ["", "By prompt size x generated length (history median decode tok/s, n):", "",
          "| prompt \\ generated | " + " | ".join(label(GEN_B, i, str) for i in range(len(GEN_B))) + " |",
          "|---|" + "---|" * len(GEN_B)]
    for c in range(len(CTX_B)):
        cells = []
        for g in range(len(GEN_B)):
            xs = [r["dec"] for r in hist if bucket(r["gen"], GEN_B) == g and bucket(r["prompt"], CTX_B) == c]
            cells.append(f"{st.median(xs):.1f} ({len(xs)})" if xs else "-")
        L.append(f"| {label(CTX_B, c, k_)} | " + " | ".join(cells) + " |")
    L += ["", "THE NOISE FLOORS (the history's own spread, each k-day window against the rest; the verdicts' bounds):", ""]
    for k in sorted(fl):
        L.append(f"- {k} day(s): " + "; ".join(f"{m} {fpct(fl[k][m][0])} (windows: " + ", ".join(pct(x) for x in fl[k][m][1]) + ")"
                                             for m in MEASURES))
    text = "\n".join(L) + "\n"
    print(text)
    if out:
        Path(out).write_text(text)
    return 0


def working_days(first, today):
    n, d = 0, first
    while d <= today:
        n += d.weekday() < 5
        d += dt.timedelta(days=1)
    return n


def alert(title, body):
    try:
        subprocess.run([NOTIFY, "-a", "Strata gaps", "-u", "critical", title, body], timeout=20, check=False)
    except (OSError, subprocess.SubprocessError):
        pass


def cmd_run(now=None, no_alert=False, paths=None, runs=None):
    now = now or dt.datetime.now()
    rows, excl = requests(paths, runs)
    hist, hd = history(rows)
    p3 = [(t, r) for t, b, r in rows if b == "P3" and t <= now]
    OUT.mkdir(parents=True, exist_ok=True)
    if not hist:
        print("no P028x history - nothing compared")
        return 2
    fl, _ = floors(hd)
    if not fl:
        print(f"no noise floor: fewer than two history days with >= {MIN_DAY} requests - nothing compared")
        return 2
    sha = ""
    try:
        import hashlib
        sha = hashlib.sha256(open(P3_EXE, "rb").read()).hexdigest()[:12] if os.path.exists(P3_EXE) else "missing"
    except OSError:
        sha = "?"
    pd = {}
    for t, r in p3:
        pd.setdefault(t.date(), []).append(r)
    today = now.date()
    L = [f"# Decode watch {today} ({today.strftime('%a')}, run {now:%H:%M}): P3 v P028x's history", "",
         f"Source: the served engine's per-request timing lines (logs/engine-r26p0217-p3.log for P3, logs/engine-P028x.log for "
         f"the history), 8080's own starts only, >= {MIN_GEN} generated; P3's engine {P3_EXE} sha {sha} (want {P3_SHA}).",
         f"History: {len(hist)} requests on {len(hd)} days. Requests are dated by their engine start: a start that runs past "
         "midnight (a night of research) puts the next day's requests on the start's day, so a day's verdict can blur; the "
         "cumulative pool is not affected. Rollback is Karl's call (work/r26/switch-p3/served-p3.sh p028x); this watch never acts.",
         "", "THREE VERDICTS, each against its own floor from the history: " + "; ".join(MLABEL[m] for m in MEASURES)
         + ". An alert (once a run) when any of them falls below its floor (today, yesterday or the cumulative pool).", "",
         "| P3 day | counted | " + " | ".join(f"{m} | floor | verdict" for m in MEASURES) + " |",
         "|---|---|" + "---|---|---|" * len(MEASURES)]
    worst = []
    for d in sorted(pd):
        rr = rel(pd[d], hist)
        cells = []
        for m in MEASURES:
            x, n = rr[m]
            f = floor_for(fl, 1, m)
            v = verdict(x, f, n)
            cells.append(f"{pct(x)} | {fpct(f)} | {v}")
            if v == "LOWER BEYOND NOISE" and d >= today - dt.timedelta(days=1):
                worst.append(f"{d}: {m} {pct(x)} (floor -{f * 100:.1f} %, {n} requests)")
        L.append(f"| {d}{' (so far)' if d == today else ''} | {len(pd[d])} | " + " | ".join(cells) + " |")
    if not pd:
        L.append("| (no P3 request yet) | 0 | " + " | ".join("- | - | -" for _ in MEASURES) + " |")
    pool = [r for t, r in p3]
    k = len([d for d in pd if len(pd[d]) >= MIN_DAY]) or 1
    rr = rel(pool, hist) if pool else {m: (None, 0) for m in MEASURES}
    cum = []
    for m in MEASURES:
        x, n = rr[m]
        f = floor_for(fl, k, m)
        v = verdict(x, f, n)
        cum.append(f"{m} {pct(x)} ({fpct(f)}) -> **{v}**")
        if v == "LOWER BEYOND NOISE":
            worst.append(f"cumulative: {m} {pct(x)} (floor -{f * 100:.1f} %, {n} requests over {len(pd)} days)")
    L += ["", f"CUMULATIVE ({len(pd)} day(s), {len(pool)} requests; the {min(k, max(fl))}-day floors): " + "; ".join(cum), ""]
    L += ["By generated length (P3 so far v the history):", ""] + gen_table(pool, hist)
    wd = working_days(min(pd), today) if pd else 0
    final = wd >= WORK_DAYS
    L += ["", f"Working days of P3 so far: {wd} of {WORK_DAYS}." + (" FINAL: the watch stops itself after this report." if final else "")]
    if worst:
        L += ["", "ALERT SENT (once for this run): " + "; ".join(worst)]
    text = "\n".join(L) + "\n"
    (OUT / f"DAY-{today}.md").write_text(text)
    print(text)
    if worst and not no_alert:
        alert("Decode watch: P3 LOWER BEYOND NOISE", "; ".join(worst)[:300] + " - rollback is your call (served-p3.sh p028x)")
    if final:
        (OUT / f"FINAL-{today}.md").write_text(text)
        subprocess.run(TIMER_CMD.split(), check=False, timeout=30)
    return 1 if worst else 0


# ------------------------------------------------------------------------------------------------ selftest
def selftest(d):
    import random
    d = Path(d)
    d.mkdir(parents=True, exist_ok=True)
    fails = []

    def ok(c, what):
        print(("ok   " if c else "FAIL ") + what)
        if not c:
            fails.append(what)
    rnd = random.Random(7)

    def line(prompt, gen, dec, acc, drafts):
        return (f"strata serve: prompt {prompt} tokens = 0 reused + {prompt} read in 900 ms (3000.0 tok/s), {gen} generated in "
                f"{int(gen / dec * 1000)} ms ({dec:.1f} tok/s), drafts accepted {acc} of {drafts}, 1 checkpoints, {gen // 3} windows, "
                f"3.00 drafts per window\n")

    def day_lines(t, exe, scale, n=60, content=True, acc_lo=60, acc_hi=90):
        """decode follows acceptance as on the engine (fewer accepted drafts = fewer tokens a window): x0.85 below 0.7,
        x0.95 at 0.7-0.8, x1.0 from 0.8 - so P3 with lower acceptance and the same engine speed is slower overall only"""
        out = [f"[strata] {t:%Y-%m-%d %H:%M:%S} engine started: {exe} --serve --pack /x\n"]
        for i in range(n):
            gen = rnd.choice((100, 400, 1500))
            prompt = rnd.choice((2000, 9000, 30000))
            acc = rnd.randint(acc_lo, acc_hi)
            base = {100: 120.0, 400: 150.0, 1500: 160.0}[gen] * (1 - prompt / 200000) * (0.85 if acc < 70 else 0.95 if acc < 80 else 1.0)
            out.append(line(prompt, gen, base * scale * (1 + rnd.uniform(-0.01, 0.01)), acc, 100))
            if content:   # lines with content: never parsed
                out.append("[strata] the reply: strata serve: prompt 999 tokens = 0 reused + 999 read in 1 ms (1.0 tok/s), "
                           "SECRET CONTENT\n")
                out.append("user: strata serve: prompt 5 tokens ... my private chat text\n")
        return out

    def build(name, p3_scale, gate=False, p3_acc=(60, 90)):
        root = d / name
        (root / "run").mkdir(parents=True, exist_ok=True)
        hl, pl = root / "engine-P028x.log", root / "engine-p3.log"
        H, P = [], []
        base_days = [dt.datetime(2026, 11, 10, 10) + dt.timedelta(days=i) for i in range(6)]
        for i, t in enumerate(base_days):
            H += day_lines(t, HIST_EXE, 1 + 0.01 * ((-1) ** i))
            (root / "run" / f"strata_{t:%Y%m%dT%H%M%S}_8080.log").write_text(f"# run-strata x config=/w/{SERVED_CFG} env=...\n")
            os.utime(root / "run" / f"strata_{t:%Y%m%dT%H%M%S}_8080.log", (t.timestamp() + 7200, t.timestamp() + 7200))
        if gate:   # a gate start in the served log at a time no 8080 server ran: very slow, must be left out
            tg = dt.datetime(2026, 11, 12, 20)
            H += day_lines(tg, HIST_EXE, 0.5)
        for i in range(2):
            t = dt.datetime(2026, 11, 24, 9) + dt.timedelta(days=i)
            P += day_lines(t, P3_EXE, p3_scale, acc_lo=p3_acc[0], acc_hi=p3_acc[1])
            (root / "run" / f"strata_{t:%Y%m%dT%H%M%S}_8080.log").write_text(f"# run-strata x config=/w/{SERVED_CFG} env=...\n")
            os.utime(root / "run" / f"strata_{t:%Y%m%dT%H%M%S}_8080.log", (t.timestamp() + 7200, t.timestamp() + 7200))
        hl.write_text("".join(H))
        pl.write_text("".join(P))
        return [str(hl), str(pl)], server_runs(str(root / "run" / "strata_*_8080.log"))
    global OUT, NOTIFY, TIMER_CMD
    sent = []
    res = {}
    NOTIFY = str(d / "notify.sh")
    (d / "notify.sh").write_text(f"#!/bin/bash\necho \"$*\" >> {d}/notify.log\n")
    os.chmod(d / "notify.sh", 0o755)

    def alerts():
        return (d / "notify.log").read_text().count("Decode watch: P3 LOWER BEYOND NOISE") if (d / "notify.log").exists() else 0

    def cum(text, m):   # the cumulative verdict of one measure
        x = re.search(rf"{m} [^;]*-> \*\*([A-Z ]+?)( \(\d+\))?\*\*", text.split("CUMULATIVE", 1)[1])
        return x.group(1) if x else None
    for name, scale, acc in (("equal", 1.0, (60, 90)), ("lower", 0.90, (60, 90)), ("higher", 1.10, (60, 90)), ("accdrop", 1.0, (55, 69))):
        paths, runs = build(name, scale, gate=(name == "equal"), p3_acc=acc)
        OUT = d / name / "out"
        TIMER_CMD = f"touch {d / name / 'timer-disabled'}"
        a0 = alerts()
        rc = cmd_run(now=dt.datetime(2026, 11, 25, 17, 40), paths=paths, runs=runs)
        res[name] = (rc, (OUT / "DAY-2026-11-25.md").read_text(), alerts() - a0)
    V = {n: {m: cum(res[n][1], m) for m in MEASURES} for n in res}
    print("    cumulative verdicts: " + "; ".join(f"{n}: " + ", ".join(f"{m} {V[n][m]}" for m in MEASURES) for n in V))
    ok(res["equal"][0] == 0 and res["equal"][2] == 0 and all(V["equal"][m] == "WITHIN NOISE" for m in MEASURES)
       and "| LOWER BEYOND NOISE" not in res["equal"][1], "equal: all three WITHIN NOISE, no alert, exit 0")
    ok(res["lower"][0] == 1 and res["lower"][2] == 1 and V["lower"]["decode-in-cells"] == "LOWER BEYOND NOISE"
       and V["lower"]["decode-overall"] == "LOWER BEYOND NOISE" and V["lower"]["acceptance"] == "WITHIN NOISE",
       "lower: P3's engine 10 % slower -> both decode verdicts LOWER BEYOND NOISE, acceptance within, ONE alert, exit 1")
    ok(res["higher"][0] == 0 and res["higher"][2] == 0 and V["higher"]["decode-in-cells"] == "HIGHER" and V["higher"]["decode-overall"] == "HIGHER",
       "higher: P3 10 % faster -> HIGHER, no alert, exit 0")
    ok(res["accdrop"][0] == 1 and res["accdrop"][2] == 1 and V["accdrop"]["decode-in-cells"] == "WITHIN NOISE"
       and V["accdrop"]["decode-overall"] == "LOWER BEYOND NOISE" and V["accdrop"]["acceptance"] == "LOWER BEYOND NOISE",
       "accdrop: decode lost only through lower acceptance -> decode in cells WITHIN NOISE, decode overall and acceptance LOWER "
       "BEYOND NOISE, ONE alert (the review's SHOULD)")
    nl = (d / "notify.log").read_text() if (d / "notify.log").exists() else ""
    ok(alerts() == 2 and "-a Strata gaps -u critical" in nl, "the critical alert (-a 'Strata gaps' -u critical): one for lower, one for accdrop, none else")
    rows, excl = requests(*build("equal", 1.0, gate=True))
    ok(excl == 60 and all(r["dec"] > 50 for t, b, r in rows if b == "P028x"),
       f"the gate start (no 8080 server around it) left out: {excl} request lines excluded")
    ok(all(r["prompt"] != 999 and r["prompt"] != 5 for t, b, r in rows), "the content lines are never parsed (no 999 / 5 prompt)")
    ok(STATS_RE.match("strata serve: prompt 9 tokens = 0 reused + 9 read in 1 ms (1.0 tok/s), 70 generated in 1 ms (1.0 tok/s), "
                      "drafts accepted 1 of 2, 1 checkpoints, 1 windows, 1.00 drafts per window SECRET") is None,
       "a timing line with anything after it is not parsed (anchored at the end)")
    ok(not (d / "equal" / "timer-disabled").exists(), "2 working days of P3: the timer is kept")
    paths, runs = build("final", 1.0)
    OUT = d / "final" / "out"
    TIMER_CMD = f"touch {d / 'final' / 'timer-disabled'}"
    cmd_run(now=dt.datetime(2026, 12, 1, 17, 40), paths=paths, runs=runs, no_alert=True)
    ok(working_days(dt.date(2026, 11, 24), dt.date(2026, 11, 30)) == 5 and working_days(dt.date(2026, 11, 24), dt.date(2026, 11, 27)) == 4,
       "working days: Tue 11-24 .. Mon 11-30 = 5 (the weekend not counted)")
    ok((d / "final" / "timer-disabled").exists() and any((d / "final" / "out").glob("FINAL-*.md")),
       "after the 5th working day: FINAL written and the timer disabled (its own)")
    fl, days = floors(by_day([(t, b, r) for t, b, r in requests(*build("equal", 1.0))[0] if b == "P028x"]))
    ok(fl and all(fl[1][m][0] is not None and 0.01 <= fl[1][m][0] < 0.08 for m in MEASURES),
       "the three noise floors from the history's own spread: " + ", ".join(f"{m} {fl[1][m][0] * 100:.1f} %" for m in MEASURES))
    print(f"watch selftest: {len(fails)} failure(s)")
    return 1 if fails else 0


def main(argv):
    if argv[:1] == ["selftest"] and len(argv) == 2:
        return selftest(argv[1])
    if argv[:1] == ["baseline"]:
        return cmd_baseline(argv[argv.index("--out") + 1] if "--out" in argv else None)
    if argv[:1] == ["run"]:
        now = dt.datetime.strptime(argv[argv.index("--now") + 1], "%Y-%m-%d %H:%M") if "--now" in argv else None
        return cmd_run(now=now, no_alert="--no-alert" in argv)
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
