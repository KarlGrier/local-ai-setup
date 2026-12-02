#!/usr/bin/env python3
"""gate0217pic_rules.py - r26 (written 2026-11-20 at the desk, NOT RUN on gate data; only its selftest ran, on stored and synthetic
data): THE PICTURE A/B ON THE PORT (results/r25/STAGE2-PLAN-1119.md, "The picture A/B"; Karl 11-20, verbatim: "drop the GPU arm
for now; no VRAM given up. Instead, in the picture A/B, run the own CPU reader at about 1,000 and about 2,000 picture tokens and
judge small-text accuracy (log-pane digits and other small UI text) against time to first word. Use generated screenshots, not my
screen."). A MEASUREMENT FOR KARL: it gives a table (accuracy against time per arm) and NO ADOPTION RULE; nothing it says switches
anything. Built from gate 2C-serve's picture part (work/r26/gate-0217s2c/: its arms SP / SV, its reader_src, its picture client
pic_client.py byte for byte, its machinery) and round 22's picture test (work/r22/pic_budget.py: its 26-px table screenshot, its
TRANSCRIBE and score). The driver: work/r26/gate-0217pic/gap-gate0217pic.sh (2C-serve's driver, its machinery verbatim, its steps
replaced: scratch/make_gate0217pic.py, every edit counted). Written down BEFORE any run; the driver freezes this text (and the
sha256 of every file the gap runs) into rules.txt before the gap opens; `decide` flags a later change. NOTHING SWITCHES.

THE ARMS (make_configs0217pic.py; all THE PORT'S SERVER P2 = results/r26/port0217/r26-port0217-s2.json on engine-r26p0217s2, its
SERVED form, a CPU picture reader "gpu": false; they differ only in the vision section):
  PM   gate 2C-serve's SP: the daily's mtmd reader (engine-r22p021/strata-vision) at the daily's budget vision.max_tokens 1000 - THE
       REFERENCE (tag letter M)
  P1K  gate 2C-serve's SV: the own reader (engine-r25p0216vision/strata-vision, v0.2.17's own: reader_src) at 1000 (letter K)
  P2K  P1K at vision.max_tokens 2000, the only change (letter T). The server starts the reader with --max-tokens <vision.max_tokens>
       (server.py token_limit; --min-tokens only when vision.min_tokens is set, which no arm sets), and the reader scales a picture to
       at most that many tokens; every picture of the set has far more native tokens, so the limit is the budget.
THE PICTURES (pic_ab.py make; NO SCREEN IS CAPTURED: drawn by code with fixed seeds, everything made up; the control is round 22's
generated 26-px table screenshot, its stored copy): S1-S4 log panes at 18 / 16 / 14 / 12 px (12 lines each: times with ms,
levels, request ids, ms, GB, pids, exit codes, addresses), S5 an editor's menu labels (15 px), tabs (14 px) and status bar (13 px),
S6 a file list (15 px: name | size | modified), S7 a job table (14 px: hex job id | pid | port | state | uptime), S8 THE CONTROL
(the 26-px table, 13 rows + 6 log lines at 18 px, pic_budget's TRANSCRIBE). truth.json holds every line; set.json every sha256.
THE STARTS (each a fresh test server on 8081): pass 1 M1 K1 T1, pass 2 T2 K2 M2 (the order turned: drift falls on both sides);
  each pic_ab.py ask: per picture its TRANSCRIBE "cold" (the picture's first encode in this fresh test server - the reader is
  resident from the server's start, so cold is not a fresh reader process) then "repeat" (the same picture, a fresh conversation:
  the server's encode cache, keyed by the picture's hash, may give the encoded picture back) - 16 requests, 2C-serve's request form (pic_client.py ask_body: Jan's - reasoning effort medium, the standard
  sampling, a fixed seed per request, the same on every arm).
THE MEASURES (per arm over its counted starts; the table, INFO for Karl):
  FIRST WORD (s): the first streamed token of any kind (reasoning or answer: the model starts to speak) - cold (the median over
  the 8 pictures of each start, then the mean of the starts) and repeat; the first ANSWER token and the end (INFO).
  SMALL-TEXT ACCURACY on S1-S7 and S8's 6 log lines (pic_ab.py score, the review 11-20's LOWs 1-3): truth and answer NORMALIZED
  (fence-only and Markdown-rule lines dropped, bullets stripped, each line split on "|" and whitespace runs); the truth lines
  ALIGNED IN ORDER to the answer lines (the least total edit cost keeping the order; an answer line aligned to no truth line is
  an INSERTION and costs its length - S8's table rows excepted); the character error rate = the alignment's cost / the summed
  truth lengths; INSERTED LINES per arm (n); EXACT DIGITS PER FIELD (every field of a truth line found as such in its aligned
  answer line: n / N; a hex job id is ONE field); lines exact (n / N); per picture and per text size. THE CONTROL S8: table rows
  exact (n / 13) and fields (n / 65) by pic_budget.score. Cold and repeat answers are both scored (two samples a picture a start).
  THE SPREAD (L4): first word cold / repeat, CER and inserted lines also per counted start (the arm's two starts side by side).
  PICTURE TOKENS: each answer's prompt tokens (the picture's tokens + the ask's text).
REQUIRED CHECKS (FAIL = a check failed; NOT DECIDED = not run / left out, named):
  before the gap: build_p2 / build8 / buildopts (gate 2B's / 2C-serve's), cfg (make_configs0217pic.py make + check), pins_s2 /
  pins_pm / pins_p1k / pins_p2k (PINS3 via 2C-serve's pins on the s2 file and the three arms), client_ok (pic_client.py = 2C-serve's
  e2add73e6d62 byte for byte), picset (the set made now = set.json's shas; the control = the stored copy's sha), reader_src (2C-serve's:
  the own reader is v0.2.17's own);
  every server start (2C-serve's start gates): env_ / fenv_ / line_ / fatal_ (a FAIL fails) and foreign_ / void_ / swap_ (the
  standing swap rule) / rc_ / timeout_ / mem_ (the start left out); after the gap on every counted start: sl_ (5/5 wanted lines, the
  fork off and v2 on), srvpins_ (the server-process pins), lossless (patchtest.sh on PM.json and the counted slices), lost_answers
  (#3961's line in no counted start's server log);
  budget_ok: EVERY answer's prompt tokens in its arm's band - PM and P1K 700-1,150, P2K 1,600-2,150 (the budget + the ask's text,
  <= 150 tokens) - and P2K's minus P1K's on the same picture >= 500: the budget is what the arm says;
  answers: each arm at least 1 counted start with all 16 requests answered (else that arm NOT DECIDED, named).
THE RESULT (verdict.txt): line 1 "PIC-AB DONE - the table for Karl (no adoption rule)" when every REQUIRED check passed, else
"PIC-AB FAIL (named)" / "PIC-AB NOT DECIDED (named)"; then the table, one line an arm: picture tokens, first word cold / repeat,
CER, inserted lines, digit fields, lines, the control, each start's values beside the arm's; then NOTHING SWITCHES. table.md:
the same as a Markdown table (a value with its two starts' values: "mean (start a / start b)") + per picture.
THE KERNEL-ERROR STOP, THE PRIORITY RULE, THE WINDOW (weekday 07:00-18:00, gate 2B's rule verbatim via 2C-serve's), THE SWAP RULE,
MemAvailable, foreign GPU users, the lock rules: 2C-serve's machinery, verbatim in the driver; a gate inside a stop's window is
"seen at the stop" (NOT DECIDED), never a FAIL.

Subcommands: pins CONFIG / armenv EXE CONFIG --sha S [--dump F] [--mock-env F] / startlines LOG [SLOG...] --env F / srvpins --env F
/ window MINUTES (all 2C-serve's, imported) / client FILE / picset SETDIR / budget OUTDIR / table OUTDIR / rules OUT / decide OUTDIR
/ selftest DIR (every gate subcommand also takes --gate --gates)
"""
from __future__ import annotations

import argparse
import contextlib
import hashlib
import importlib.util
import io
import json
import re
import shutil
import statistics as stt
import sys
from pathlib import Path

sys.dont_write_bytecode = True

WS = Path("/home/USER/ai-speed-testing/strata-compare")
GD = WS / "work/r26/gate-0217pic"
R2C = WS / "work/r26/gate-0217s2c/gate0217s2c_rules.py"
MK = GD / "make_configs0217pic.py"
PAB = GD / "pic_ab.py"
PCL = GD / "pic_client.py"
PCL_2C = WS / "work/r26/gate-0217s2c/pic_client.py"
PCL_SHA12 = "e2add73e6d62"
ARMS = ("PM", "P1K", "P2K")
LETTER = {"M": "PM", "K": "P1K", "T": "P2K"}
ORDER = ("M1", "K1", "T1", "T2", "K2", "M2")
BAND = {"PM": (700, 1150), "P1K": (700, 1150), "P2K": (1600, 2150)}
STEP_MIN = 500
N_REQ = 16
SMALL = ("S1", "S2", "S3", "S4", "S5", "S6", "S7", "S8")
REQUIRED = ["build_p2", "build8", "buildopts", "cfg", "pins_s2", "pins_pm", "pins_p1k", "pins_p2k", "client_ok", "picset",
            "reader_src", "lossless", "lost_answers", "startlines_all", "budget_ok", "answers"]
START_FAIL = ("env_", "fenv_", "line_", "fatal_")
START_VOID = ("foreign_", "void_", "swap_", "rc_", "timeout_", "mem_")
STOP_KEYS = ("kstop", "kfail")
NO_ENGINE_RE = re.compile(r"no engine \S+ started in job")
GATE_TAG_RE = re.compile(r" \[g17p \d\d-\d\d \d\d:\d\d(?::\d\d)?\]$")
NEXT_LINE = ("NOTHING SWITCHES: the picture A/B is a measurement for Karl (accuracy against time per arm, no adoption rule); the "
             "daily stays P028x")
RULE_FILES = [GD / "gap-gate0217pic.sh", GD / "gate0217pic_rules.py", MK, PAB, PCL, GD / "gate-start.sh", R2C,
              WS / "work/r26/gate-0217s2c/make_configs0217s2c.py", WS / "work/r26/gate-0217id/make_configs0217id.py",
              WS / "work/r22/pic_budget.py", WS / "work/r23/port0211_rules.py", WS / "work/r23/switch-gap/switch_rules.py",
              WS / "work/r23/afetch-gap/afetch_rules.py", WS / "bringup/lib/with_server.sh", WS / "bringup/lib/srv.sh",
              WS / "bringup/lib/kcheck.sh", WS / "bringup/patchtest.sh", WS / "work/r22/port_gap4.sh", WS / "work/r24/schedule/workwin.py",
              WS / "results/r26/port0217/r26-port0217-s2.json", WS / "results/r25/port0216/r25-port0216-s2.json",
              WS / "engine-r25p0216vision/strata-vision.SHA256", WS / "engine-r25p0216vision/SOURCE",
              WS / "engine-r22p021/strata-vision.SHA256", Path("/home/USER/ai-speed-testing/basalt-ab/results/pictures/budget/truth.json"),
              Path("/home/USER/ai-speed-testing/basalt-ab/results/pictures/budget/screenshot-text-3840x2160.png")]
_M = {}


def load(name, path):
    if name not in _M:
        spec = importlib.util.spec_from_file_location(name, path)
        m = importlib.util.module_from_spec(spec)
        sys.modules[name] = m
        spec.loader.exec_module(m)
        _M[name] = m
    return _M[name]


def r2c():
    return load("gate0217s2c_rules_pic", R2C)


def pab():
    return load("pic_ab_rules", PAB)


def mk():
    return load("make_configs0217pic_rules", MK)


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
    for line in (p.read_text(errors="replace").splitlines() if p.exists() else []):
        k, _, rest = line.partition(" ")
        s, _, det = rest.partition(" ")
        if k:
            g[k] = (s, GATE_TAG_RE.sub("", det))
    return g


def gate_lines(o):
    p = Path(o) / "gates.txt"
    out = []
    for i, line in enumerate(p.read_text(errors="replace").splitlines() if p.exists() else []):
        k, _, rest = line.partition(" ")
        st, _, det = rest.partition(" ")
        out.append((i, k, st, det))
    return out


def read_jsonl(p):
    try:
        return [json.loads(x) for x in Path(p).read_text().splitlines() if x.strip()]
    except (OSError, ValueError):
        return []


def start_counts(g, t):
    st = lambda k: (g.get(k) or ("", ""))[0]   # noqa: E731
    bad = [f"{p}{t}" for p in START_FAIL + START_VOID if st(f"{p}{t}") == "FAIL"]
    if bad:
        return False, ", ".join(bad) + " FAIL"
    if st(f"env_{t}") != "PASS":
        return False, f"env_{t} {st(f'env_{t}') or 'not written'}"
    return True, "ok"


def arm_of(t):
    return LETTER[t[0]]


# ------------------------------------------------------------------------------------------------ before the gap
def client_state(path):
    try:
        mine, theirs = Path(path).read_bytes(), PCL_2C.read_bytes()
    except OSError as e:
        return False, f"CLIENT FAILED: {type(e).__name__}"
    s = hashlib.sha256(mine).hexdigest()[:12]
    bad = ([f"its sha256 {s} is not 2C-serve's reviewed {PCL_SHA12}"] if s != PCL_SHA12 else []) + (
        ["it differs from work/r26/gate-0217s2c/pic_client.py now"] if mine != theirs else [])
    return not bad, (f"CLIENT OK: pic_client.py = 2C-serve's picture client byte for byte (sha256 {s})" if not bad else
                     "CLIENT FAILED: " + "; ".join(bad))


def cmd_client(a):
    ok, line = client_state(a.file)
    print(line)
    gate(a, "PASS" if ok else "FAIL", line[:300])
    return 0 if ok else 1


def picset_state(setdir, scratch=None):
    """(ok, line): the set in SETDIR = set.json's shas; made again into SCRATCH it is the same bytes (deterministic); the control
    = the stored copy"""
    sd = Path(setdir)
    bad = []
    try:
        sj = json.loads((sd / "set.json").read_text())
        truth = json.loads((sd / "truth.json").read_text())
    except (OSError, ValueError) as e:
        return False, f"PIC SET FAILED: set.json / truth.json not readable ({type(e).__name__})"
    for f, h in sj["files"].items():
        if not (sd / f).exists() or sha(sd / f) != h:
            bad.append(f"{f} is not its recorded sha256")
    if sha(sd / "truth.json") != sj.get("truth_sha256"):
        bad.append("truth.json is not its recorded sha256")
    ctl = Path(pab().BUDGET_DIR) / pab().CONTROL
    if not ctl.exists() or sha(ctl) != sj.get("control_src_sha256") or sj["files"].get(truth["S8"]["file"]) != sha(ctl):
        bad.append("the control is not the stored round-22 screenshot")
    if len(sj["files"]) != 8 or sorted(truth) != list(SMALL):
        bad.append(f"not the 8 pictures S1-S8 ({len(sj['files'])} files)")
    if scratch:
        with contextlib.redirect_stdout(io.StringIO()):
            pab().cmd_make(str(scratch))
        if json.loads((Path(scratch) / "set.json").read_text()) != sj:
            bad.append("made again, the set is not the same bytes (not deterministic)")
        shutil.rmtree(scratch, ignore_errors=True)
    line = (f"PIC SET OK: 8 pictures (S1-S7 drawn by pic_ab.py, S8 the stored control {sj.get('control_src_sha256', '')[:12]}), every "
            "sha256 as recorded" + (", made again the same bytes" if scratch else "") if not bad else "PIC SET FAILED: " + "; ".join(bad))
    return not bad, line


def cmd_picset(a):
    ok, line = picset_state(a.setdir, getattr(a, "scratch", None))
    print(line)
    gate(a, "PASS" if ok else "FAIL", line[:400])
    return 0 if ok else 1


# ------------------------------------------------------------------------------------------------ after the gap
def counted(o, g, stop_tags=()):
    gs = g
    return [t for t in ORDER if (Path(o) / "englog" / f"{t}.englog").exists() and start_counts(gs, t)[0] and t not in stop_tags]


def records(o, t):
    return read_jsonl(Path(o) / "pictures" / t / "answers.jsonl")


def budget_state(o, g, stop_tags=()):
    """(PASS / FAIL / NOT-DECIDED, line, per arm tokens): every answered request's prompt tokens in its arm's band, and P2K's minus
    P1K's on the same picture >= STEP_MIN"""
    cp = counted(o, g, stop_tags)
    tok = {a: {} for a in ARMS}
    bad = []
    for t in cp:
        a = arm_of(t)
        for r in records(o, t):
            pt = (r.get("usage") or {}).get("prompt_tokens")
            if pt is None:
                continue
            tok[a].setdefault(r["picture"], []).append(pt)
            lo, hi = BAND[a]
            if not lo <= pt <= hi:
                bad.append(f"{t} {r['picture']} {r['kind']}: {pt} prompt tokens (the {a} band {lo}-{hi})")
    if not all(tok[a] for a in ("P1K", "P2K")):
        return "NOT-DECIDED", "budget_ok: no answered request on P1K or P2K", tok
    for p in SMALL:
        if tok["P1K"].get(p) and tok["P2K"].get(p) and min(tok["P2K"][p]) - max(tok["P1K"][p]) < STEP_MIN:
            bad.append(f"{p}: P2K {min(tok['P2K'][p])} - P1K {max(tok['P1K'][p])} < {STEP_MIN}")
    med = {a: (int(stt.median([x for v in tok[a].values() for x in v])) if tok[a] else None) for a in ARMS}
    line = (f"budget_ok: prompt tokens (median) PM {med['PM']}, P1K {med['P1K']}, P2K {med['P2K']} - every answer in its arm's band "
            "(PM / P1K 700-1,150, P2K 1,600-2,150) and P2K above P1K by >= 500 on every picture: the budget is as configured"
            if not bad else "budget_ok: NOT AS CONFIGURED - " + "; ".join(bad[:6]) + (f" (+{len(bad) - 6} more)" if len(bad) > 6 else ""))
    return ("FAIL" if bad else "PASS"), line, tok


def cmd_budget(a):
    st, line, _t = budget_state(a.outdir, read_gates(a.outdir))
    print(line)
    gate(a, st, line[:600])
    return 0


def arm_table(o, g, stop_tags=()):
    """{arm: row} - the docstring's measures over the arm's counted starts"""
    cp = counted(o, g, stop_tags)
    rows = {}
    for a in ARMS:
        ts = [t for t in cp if arm_of(t) == a]
        recs = {t: records(o, t) for t in ts}
        full = [t for t in ts if len([r for r in recs[t] if "score" in r]) == N_REQ]
        rs = [r for t in full for r in recs[t]]
        if not rs:
            rows[a] = {"starts": ts, "full": full}
            continue
        cold = [stt.median([r["first_token_s"] for r in recs[t] if r["kind"] == "cold" and r.get("first_token_s") is not None]) for t in full]
        rep = [stt.median([r["first_token_s"] for r in recs[t] if r["kind"] == "repeat" and r.get("first_token_s") is not None]) for t in full]
        coldA = [stt.median([r["first_answer_token_s"] for r in recs[t] if r["kind"] == "cold" and r.get("first_answer_token_s") is not None]) for t in full]
        small = [r["score"] for r in rs]
        ch = sum(s["chars"] for s in small)
        ed = sum(s["edits"] for s in small)
        per_pic = {}
        for p in SMALL:
            ss = [r["score"] for r in rs if r["picture"] == p]
            per_pic[p] = {"cer": round(sum(s["edits"] for s in ss) / max(1, sum(s["chars"] for s in ss)), 4),
                          "fields": f"{sum(s['fields_exact'] for s in ss)}/{sum(s['fields'] for s in ss)}",
                          "lines": f"{sum(s['lines_exact'] for s in ss)}/{sum(s['lines'] for s in ss)}",
                          "first_cold": round(stt.median([r["first_token_s"] for r in rs if r["picture"] == p and r["kind"] == "cold"]), 2),
                          "tokens": int(stt.median([(r.get("usage") or {}).get("prompt_tokens") or 0 for r in rs if r["picture"] == p]))}
        for p in SMALL:
            per_pic[p]["insertions"] = sum(r["score"].get("insertions", 0) for r in rs if r["picture"] == p)
        per_start = {}   # (L4) each counted start's own values: the spread across the arm's starts
        for t, c_, r_ in zip(full, cold, rep):
            ss = [r["score"] for r in recs[t]]
            per_start[t] = {"first_cold": round(c_, 2), "first_repeat": round(r_, 2),
                            "cer": round(sum(s["edits"] for s in ss) / max(1, sum(s["chars"] for s in ss)), 4),
                            "insertions": sum(s.get("insertions", 0) for s in ss),
                            "fields": f"{sum(s['fields_exact'] for s in ss)}/{sum(s['fields'] for s in ss)}"}
        tb = [r["score"]["table"] for r in rs if r["picture"] == "S8" and r["score"].get("table")]
        rows[a] = {"starts": ts, "full": full, "tokens": int(stt.median([(r.get("usage") or {}).get("prompt_tokens") or 0 for r in rs])),
                   "first_cold": round(sum(cold) / len(cold), 2), "first_repeat": round(sum(rep) / len(rep), 2),
                   "answer_cold": round(sum(coldA) / len(coldA), 2) if coldA else None,
                   "cer": round(ed / ch, 4) if ch else None, "insertions": sum(s.get("insertions", 0) for s in small), "per_start": per_start,
                   "fields": f"{sum(s['fields_exact'] for s in small)}/{sum(s['fields'] for s in small)}",
                   "lines": f"{sum(s['lines_exact'] for s in small)}/{sum(s['lines'] for s in small)}",
                   "table_rows": f"{sum(x['rows_exact'] for x in tb)}/{sum(x['rows'] for x in tb)}",
                   "table_fields": f"{sum(x['fields_ok'] for x in tb)}/{sum(x['fields'] for x in tb)}", "per_pic": per_pic}
    return rows


NAMES = {"PM": "PM (mtmd, 1,000)", "P1K": "P1K (own, 1,000)", "P2K": "P2K (own, 2,000)"}


def spread(r, k, fmt=str):
    """(L4) "start a / start b" of one measure over the arm's counted starts"""
    return " / ".join(fmt(v[k]) for v in (r.get("per_start") or {}).values())


def table_lines(rows):
    out = []
    for a in ARMS:
        r = rows.get(a) or {}
        if "cer" not in r:
            out.append(f"{NAMES[a]}: NOT DECIDED - no counted start with all {N_REQ} answers ({', '.join(r.get('starts', [])) or 'none counted'})")
            continue
        pc = lambda x: f"{100 * x:.1f} %"   # noqa: E731
        out.append(f"{NAMES[a]}: picture tokens {r['tokens']}; first word cold {r['first_cold']} s ({spread(r, 'first_cold')}), repeat "
                   f"{r['first_repeat']} s ({spread(r, 'first_repeat')}) (first answer token cold {r['answer_cold']} s); small text CER "
                   f"{100 * r['cer']:.1f} % ({spread(r, 'cer', pc)}), inserted lines {r['insertions']} ({spread(r, 'insertions')}), "
                   f"digit fields {r['fields']}, lines {r['lines']}; the control's table rows {r['table_rows']}, fields "
                   f"{r['table_fields']}; starts {', '.join(r['full'])}")
    return out


def table_md(rows):
    h = ["| arm | picture tokens | first word cold (s) | first word repeat (s) | small-text CER | inserted lines | digit fields exact | "
         "lines exact | control rows | control fields |", "|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|"]
    pc = lambda x: f"{100 * x:.1f} %"   # noqa: E731
    for a in ARMS:
        r = rows.get(a) or {}
        h.append(f"| {NAMES[a]} | " + (" | ".join(str(x) for x in (
            r["tokens"], f"{r['first_cold']} ({spread(r, 'first_cold')})", f"{r['first_repeat']} ({spread(r, 'first_repeat')})",
            f"{pc(r['cer'])} ({spread(r, 'cer', pc)})", f"{r['insertions']} ({spread(r, 'insertions')})",
            r["fields"], r["lines"], r["table_rows"], r["table_fields"])) if "cer" in r else "NOT DECIDED | | | | | | | | ") + " |")
    h.append("")
    h.append("(each value: the arm's, then in brackets each counted start's - the spread across its two starts; "
             + "; ".join(f"{NAMES[a]}: {' / '.join((rows.get(a) or {}).get('per_start', {}).keys()) or '-'}" for a in ARMS) + ")")
    h += ["", "| picture | " + " | ".join(f"{NAMES[a]} CER / fields / inserted lines / first word cold" for a in ARMS) + " |",
          "|---|" + "---|" * len(ARMS)]
    for p in SMALL:
        cells = []
        for a in ARMS:
            pp = ((rows.get(a) or {}).get("per_pic") or {}).get(p)
            cells.append(f"{100 * pp['cer']:.1f} % / {pp['fields']} / {pp.get('insertions', 0)} / {pp['first_cold']} s" if pp else "-")
        h.append(f"| {p} | " + " | ".join(cells) + " |")
    return h


def cmd_table(a):
    rows = arm_table(a.outdir, read_gates(a.outdir))
    print("\n".join(table_md(rows)))
    return 0


# ------------------------------------------------------------------------------------------------ the rules text, the decision
def rules_text():
    shas = "\n".join(f"  {p.relative_to(WS) if p.is_relative_to(WS) else p} {sha(p, 16) if p.exists() else 'MISSING'}" for p in RULE_FILES)
    return __doc__.strip() + "\n\nThe files this gate runs, imports or reads (sha256, first 16 hex, at the freeze):\n" + shas + "\n"


def cmd_rules(a):
    t = rules_text()
    Path(a.out).write_text(t)
    print(f"rules frozen: {a.out} sha {hashlib.sha256(t.encode()).hexdigest()[:12]}")
    return 0


def stop_scope(o, g):
    if g.get("kfail", ("", ""))[0] != "FAIL":
        return None
    gl = gate_lines(o)
    first = min((i for i, k, _, _ in gl if k in STOP_KEYS), default=None)
    gapend = min((i for i, k, _, _ in gl if k == "gapend" and (first is None or i > first)), default=len(gl))
    tags = set()
    for _, k, _, det in gl:
        m = re.search(r"during (\S+)", det) if k == "kstop" else re.search(r"after (\S+)", det) if k == "kfail" else None
        if m:
            tags.add(m.group(1).rstrip(".,;)"))
    return first, tags, {k: i for i, k, _, _ in gl}, gapend


def decide(o):
    o = Path(o)
    g = read_gates(o)
    s = lambda k: g.get(k, ("MISSING", ""))[0]   # noqa: E731
    flags, stopped, seen = [], [], []
    rp = o / "rules.txt"
    rsha = hashlib.sha256(rp.read_bytes()).hexdigest()[:12] if rp.exists() else "missing"
    if not rp.exists() or rp.read_text() != rules_text():
        flags.append(f"the rule text (or a file it names) differs from the one frozen at the gap's start (rules.txt {rsha})")
    sc = stop_scope(o, g)
    stags = tuple(sc[1]) if sc else ()
    if s("kfail") == "FAIL":
        stopped.append(f"a kernel error / kernel check failure stopped the gap ({g['kfail'][1][:160]})")
    if s("priority") == "FAIL":
        stopped.append(f"the priority rule stopped the gap ({g['priority'][1][:160]})")
    if s("kcheck_after") == "FAIL":
        stopped.append(f"the kernel check after the gap failed ({g['kcheck_after'][1][:160]}); kwatch not cleared")

    def at_stop(k):
        if not sc:
            return False
        i = sc[2].get(k, -1)
        return (sc[0] is not None and sc[0] <= i < sc[3]) or (k.startswith(START_FAIL + START_VOID) and k.split("_", 1)[-1] in sc[1] and i < sc[3])
    start_fail, left = [], {}
    for k in sorted(g):
        if not k.startswith(START_FAIL + START_VOID):
            continue
        t = k.split("_", 1)[1]
        badk = (k.startswith(START_FAIL) and s(k) != "PASS") or (k.startswith(START_VOID) and s(k) == "FAIL")
        if not badk:
            continue
        if at_stop(k):
            seen.append(f"{k} {s(k)}")
        elif k.startswith(START_FAIL) and not NO_ENGINE_RE.search(g[k][1]) and not (k.startswith("line_") and f"env_{t}" not in g):
            start_fail.append(k)
        else:
            left.setdefault(t, []).append(k)
    cp = counted(o, g, stags)
    g2 = dict(g)
    miss_sl = [t for t in cp if f"sl_{t}" not in g or f"srvpins_{t}" not in g]
    bad_sl = [t for t in cp if (g.get(f"sl_{t}") or ("",))[0] == "FAIL" or (g.get(f"srvpins_{t}") or ("",))[0] == "FAIL"]
    g2["startlines_all"] = (("FAIL", f"{', '.join(bad_sl)} fail sl_ / srvpins_") if bad_sl else ("NOT-DECIDED", f"not checked: {', '.join(miss_sl)}")
                            if miss_sl else ("NOT-DECIDED", "no counted start") if not cp else ("PASS", f"{len(cp)} counted starts: sl_ and srvpins_ PASS"))
    bst, bline, _tok = budget_state(o, g, stags)
    g2["budget_ok"] = (bst, bline)
    rows = arm_table(o, g, stags)
    nd_arms = [a for a in ARMS if "cer" not in rows.get(a, {})]
    g2["answers"] = (("NOT-DECIDED", f"no counted start with all {N_REQ} answers on {', '.join(nd_arms)}") if nd_arms else
                     ("PASS", "every arm has a counted start with all its answers"))
    fails, missing = [], []
    for k in REQUIRED:
        st, det = g2.get(k, ("MISSING", ""))
        if st == "PASS":
            continue
        if st != "MISSING" and at_stop(k):
            seen.append(f"{k} {st}")
            missing.append(f"{k} (seen at the stop)")
        elif st in ("MISSING", "NOT-DECIDED", "SKIP", "INFO"):
            missing.append(f"{k} ({st}: {det[:140]})" if st != "MISSING" else f"{k} (not run)")
        else:
            fails.append(f"{k}: {st} {det[:200]}")
    fails += [f"{k}: {s(k)} {g[k][1][:160]}" for k in start_fail]
    names = [x.split(":")[0] for x in fails]
    if fails:
        stage = f"PIC-AB FAIL ({', '.join(dict.fromkeys(names))})" + (" - and the gap was STOPPED" if stopped else "")
    elif missing or stopped:
        stage = f"PIC-AB NOT DECIDED ({', '.join((['stopped'] if stopped else []) + [m.split(' (')[0] for m in missing])})"
    else:
        stage = "PIC-AB DONE - the table for Karl (no adoption rule)"
    tl = table_lines(rows)
    head = [f"v0.2.17 PICTURE A/B (work/r26/gate-0217pic/gap-gate0217pic.sh; rules gate0217pic_rules.py, frozen {rsha}): the daily's "
            "mtmd reader at 1,000 picture tokens (PM, the reference) v the own CPU reader at 1,000 (P1K) and 2,000 (P2K), all on P2's "
            "served form; 8 generated screenshots, cold and repeat; a measurement - nothing switches", f"VERDICT: {stage}"] + tl
    head += [f"STOPPED: {x}; the daily was brought back (see result.txt)" for x in stopped]
    if seen:
        head.append(f"  seen at the stop: {', '.join(dict.fromkeys(seen))}")
    if left:
        head.append("  starts left out: " + "; ".join(f"{t} ({', '.join(ks)})" for t, ks in sorted(left.items())))
    body = [f"  - {x}" for x in fails] + [f"  - not decided: {x}" for x in missing]
    body += [f"  {k}: {g2[k][0]} {g2[k][1]}"[:700] for k in REQUIRED if k in g2]
    body += [f"  (info) {k}: {g[k][1][:200]}" for k in sorted(g) if k.startswith(("pcie_", "skip_", "info_swap_", "start_"))]
    body += [f"FLAG {f}" for f in flags]
    body += ["THE TABLE (also table.md):"] + table_md(rows)
    body.append("NOT COVERED: the GPU reader (dropped for now, Karl 11-20: no VRAM given up); the picture answers' wording; the "
                "decode speed with pictures in the context.")
    rl = f"{stage} | " + " | ".join(tl)
    res = {"rules_sha": rsha, "verdict": stage, "fails": fails, "missing": missing, "stopped": stopped, "seen_at_the_stop": seen,
           "left_out": left, "rows": rows, "budget": bline, "flags": flags, "result_line": rl}
    verdict = [stage] + tl + [NEXT_LINE]
    return stage, head + body, rl, res, verdict, table_md(rows)


def cmd_decide(a):
    o = Path(a.outdir)
    stage, lines, rl, res, verdict, md = decide(o)
    (o / "decision.txt").write_text("\n".join(lines) + "\n")
    (o / "decision.json").write_text(json.dumps(res, indent=1, default=str) + "\n")
    (o / "verdict.txt").write_text("\n".join(verdict) + "\n")
    (o / "result-line.txt").write_text(rl + "\n")
    (o / "table.md").write_text("\n".join(md) + "\n")
    if not a.quiet:
        print("\n".join(lines))
    return 0


# ------------------------------------------------------------------------------------------------ selftest
def selftest(scratch):
    root = Path(scratch)
    shutil.rmtree(root, ignore_errors=True)
    root.mkdir(parents=True)
    fails, n = [], [0]

    def check(name, cond, txt=""):
        n[0] += 1
        print(f"{'ok  ' if cond else 'FAIL'} {name}")
        if not cond:
            fails.append(name)
            print("     " + str(txt).replace("\n", "\n     ")[:1500])

    def quiet(fn, *x, **kw):
        with contextlib.redirect_stdout(io.StringIO()):
            return fn(*x, **kw)
    # 1. the configs (the real s2 files, read only), their pins (2C-serve's PINS3), the only change
    cf = root / "configs"
    rc = quiet(mk().cmd_make, argparse.Namespace(outdir=str(cf), log_dir=str(root / "logs"), src_s2a=None, src_s2=None, no_sha=False,
                                                gate=None, gates=None))
    c = {a: json.loads((cf / f"{a}.json").read_text()) for a in ARMS}
    check("configs: make + check OK (with the shas); PM's reader the mtmd one at 1000, P1K the own at 1000, P2K the own at 2000",
          rc == 0 and c["PM"]["vision"]["exe"].endswith("engine-r22p021/strata-vision") and c["PM"]["vision"]["max_tokens"] == 1000
          and c["P1K"]["vision"]["exe"].endswith("engine-r25p0216vision/strata-vision") and c["P1K"]["vision"]["max_tokens"] == 1000
          and c["P2K"]["vision"]["max_tokens"] == 2000 and all(c[a]["vision"]["gpu"] is False for a in ARMS), [c[a]["vision"] for a in ARMS])
    gf = root / "g.txt"
    pins = []
    for a in ARMS:
        quiet(r2c().cmd_pins, argparse.Namespace(config=str(cf / f"{a}.json"), gate="t", gates=str(gf)))
        pins.append(gf.read_text().splitlines()[-1].split(" ")[1])
    check("pins: PINS3 on every arm (2C-serve's pins) -> PASS", pins == ["PASS"] * 3, pins)
    bad = dict(c["P2K"], vision=dict(c["P2K"]["vision"], threads=8))
    (cf / "P2K.json").write_text(json.dumps(bad, indent=1) + "\n")
    rcx = quiet(mk().cmd_check, argparse.Namespace(outdir=str(cf), no_sha=True, gate=None, gates=None))
    (cf / "P2K.json").write_text(json.dumps(c["P2K"], indent=1) + "\n")
    check("configs: P2K with a second change (threads) -> CONFIG CHECK FAILED", rcx == 1)
    okc, lc = client_state(PCL)
    check("client: pic_client.py = 2C-serve's e2add73e6d62 byte for byte", okc, lc)
    # 2. the picture set
    sd = root / "set"
    quiet(pab().cmd_make, str(sd))
    okp, lp = picset_state(sd, root / "set-again")
    sj = json.loads((sd / "set.json").read_text())
    (sd / sorted(sj["files"])[0]).write_bytes(b"x")
    okq, lq = picset_state(sd)
    check("picset: the set made, every sha as recorded, made again the same bytes, the control the stored copy -> OK; a changed "
          "picture -> FAILED naming it", okp and not okq and "is not its recorded sha256" in lq, (lp, lq))
    quiet(pab().cmd_make, str(sd))
    # 3. budget, table and decide on records made by THE REAL pic_ab.py against its fake server
    def mkout(name, budgets=None, acc=None, drop=(), gates=None, tags=ORDER):
        o = root / name
        (o / "englog").mkdir(parents=True)
        gg = {k: ("PASS", "synthetic") for k in REQUIRED if k not in ("startlines_all", "budget_ok", "answers")}
        for t in tags:
            a = arm_of(t)
            fs = pab().FakeServer(str(sd), (budgets or {}).get(a, {"PM": 975, "P1K": 975, "P2K": 1960}[a]),
                                  (acc or {}).get(a, {"PM": 0.95, "P1K": 0.93, "P2K": 0.99}[a]), {"PM": 6.0, "P1K": 1.8, "P2K": 3.2}[a])
            quiet(pab().cmd_ask, "http://127.0.0.1:1", str(o / "pictures" / t), t, str(sd), ask_fn=fs)
            (o / "englog" / f"{t}.englog").write_text("x\n")
            for p in ("env_", "fenv_", "line_", "sl_", "srvpins_"):
                gg[f"{p}{t}"] = ("PASS", "")
        gg.update(gates or {})
        for k in drop:
            gg.pop(k, None)
        (o / "gates.txt").write_text("".join(f"{k} {v[0]} {v[1]} [g17p 11-20 15:00]\n" for k, v in gg.items()))
        (o / "rules.txt").write_text(rules_text())
        return o

    def run(o):
        quiet(cmd_decide, argparse.Namespace(outdir=str(o), quiet=True))
        return (o / "verdict.txt").read_text(), (o / "decision.txt").read_text(), json.loads((o / "decision.json").read_text())
    v, t, j = run(mkout("d-ok"))
    vl = v.splitlines()
    check("decide: every check PASS, 6 starts answered -> 'PIC-AB DONE - the table for Karl (no adoption rule)', one line an arm "
          "(PM's first word cold ~6 s, P2K's CER lowest), NOTHING SWITCHES last; budget_ok PASS; table.md written",
          vl[0] == "PIC-AB DONE - the table for Karl (no adoption rule)" and vl[1].startswith("PM (mtmd, 1,000): picture tokens 1025")
          and vl[3].startswith("P2K (own, 2,000): picture tokens 2010") and vl[-1] == NEXT_LINE and "budget_ok: PASS" in t
          and j["rows"]["P2K"]["cer"] < j["rows"]["P1K"]["cer"] and j["rows"]["PM"]["first_cold"] > j["rows"]["P1K"]["first_cold"]
          and (root / "d-ok" / "table.md").exists(), v + t[:1200])
    md_ = (root / "d-ok" / "table.md").read_text()
    r_ = j["rows"]["PM"]
    check("table.md (L4): each arm's first word cold / repeat, CER and inserted lines with its two starts' values beside it "
          "('mean (start a / start b)'), the starts named; the inserted-lines column (L1); per_start in the json",
          "| inserted lines |" in md_ and f"{r_['first_cold']} ({spread(r_, 'first_cold')})" in md_ and len(r_["per_start"]) == 2
          and " / " in spread(r_, "first_cold") and "PM (mtmd, 1,000): M1 / M2" in md_ and "insertions" in r_, md_[:900])
    v, t, j = run(mkout("d-budget", budgets={"P2K": 975}))
    check("decide: P2K's answers at ~1,000 tokens (the budget not as configured) -> PIC-AB FAIL (budget_ok), named", v.startswith("PIC-AB FAIL (budget_ok")
          and "NOT AS CONFIGURED" in t and "the P2K band" in t, v)
    v, t, j = run(mkout("d-left", gates={"swap_T1": ("FAIL", "VmSwap > 0"), "swap_T2": ("FAIL", "VmSwap > 0")}))
    check("decide: both P2K starts left out (the swap rule) -> PIC-AB NOT DECIDED (answers ...), P2K's row NOT DECIDED", v.startswith("PIC-AB NOT DECIDED (")
          and "answers" in v.splitlines()[0] and v.splitlines()[3].startswith("P2K (own, 2,000): NOT DECIDED"), v)
    v, t, j = run(mkout("d-one", tags=("M1", "K1", "T1"), gates={"rc_T2": ("FAIL", "no rc"), "rc_K2": ("FAIL", "x"), "rc_M2": ("FAIL", "x")}))
    check("decide: one pass only (pass 2 never served) -> still DONE on 1 start an arm", v.startswith("PIC-AB DONE"), v)
    v, t, j = run(mkout("d-env", gates={"env_K1": ("FAIL", "ENV CHECK FAILED")}))
    check("decide: an env check FAIL -> PIC-AB FAIL (env_K1)", v.startswith("PIC-AB FAIL (env_K1"), v)
    v, t, j = run(mkout("d-sl", gates={"sl_M2": ("FAIL", "2/5 wanted lines")}))
    check("decide: a start-line FAIL -> PIC-AB FAIL (startlines_all)", v.startswith("PIC-AB FAIL (startlines_all"), v)
    v, t, j = run(mkout("d-set", gates={"picset": ("FAIL", "PIC SET FAILED: x")}))
    check("decide: picset FAIL -> PIC-AB FAIL (picset)", v.startswith("PIC-AB FAIL (picset"), v)
    o = mkout("d-kstop", drop=("lossless",), gates={"kstop": ("INFO", "a kernel-error marker seen during T2"), "kfail": ("FAIL", "after T2")})
    v, t, j = run(o)
    check("decide: a kernel stop during T2 -> NOT DECIDED (stopped ...), never a FAIL", v.startswith("PIC-AB NOT DECIDED (stopped"), v)
    o = mkout("d-rules")
    (o / "rules.txt").write_text("edited\n")
    v, t, j = run(o)
    check("decide: an edited rules.txt -> FLAG", "FLAG the rule text" in t, t[-400:])
    rt = rules_text()
    check("rules.txt: Karl's words, the arms, the set, the measures, the files' sha lines (none missing)", "drop the GPU arm" in rt
          and "Use generated screenshots, not my" in rt
          and "P2K  P1K at vision.max_tokens 2000" in rt and "NO SCREEN IS CAPTURED" in rt and "MISSING" not in rt.split("at the freeze):")[1]
          .replace("work/r26/gate-0217pic/gap-gate0217pic.sh MISSING", "").replace("work/r26/gate-0217pic/gate-start.sh MISSING", ""), rt[-1500:])
    print(f"gate0217pic selftest: {n[0]} checks, {len(fails)} failure(s)")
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
    sub("pins", "config")
    p = sub("armenv", "exe", "config")
    p.add_argument("--sha", required=True)
    p.add_argument("--dump")
    p.add_argument("--mock-env")
    p = sub("startlines", "startlog")
    p.add_argument("serverlog", nargs="*")
    p.add_argument("--env")
    p = sub("srvpins")
    p.add_argument("--env", required=True)
    p = sub("window")
    p.add_argument("minutes", type=int)
    sub("client", "file")
    p = sub("picset", "setdir")
    p.add_argument("--scratch")
    sub("budget", "outdir")
    sp.add_parser("table").add_argument("outdir")
    sp.add_parser("rules").add_argument("out")
    p = sp.add_parser("decide")
    p.add_argument("outdir")
    p.add_argument("--quiet", action="store_true")
    sp.add_parser("selftest").add_argument("scratch")
    a = ap.parse_args()
    if a.cmd == "selftest":
        return selftest(a.scratch)
    R = r2c()
    return {"pins": R.cmd_pins, "armenv": R.cmd_armenv, "startlines": R.cmd_startlines, "srvpins": R.cmd_srvpins,
            "window": R.cmd_window, "client": cmd_client, "picset": cmd_picset, "budget": cmd_budget, "table": cmd_table,
            "rules": cmd_rules, "decide": cmd_decide}[a.cmd](a)


if __name__ == "__main__":
    sys.exit(main())
