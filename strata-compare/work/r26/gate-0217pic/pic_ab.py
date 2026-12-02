#!/usr/bin/env python3
"""pic_ab.py - the client of THE PICTURE A/B (gate work/r26/gate-0217pic/; results/r25/STAGE2-PLAN-1119.md, "The picture A/B";
Karl 11-20: "drop the GPU arm for now; no VRAM given up. Instead, in the picture A/B, run the own CPU reader at about 1,000 and
about 2,000 picture tokens and judge small-text accuracy (log-pane digits and other small UI text) against time to first word.
Use generated screenshots, not my screen."). Written 2026-11-20 at the desk, NOT RUN against a server - only `make`, `plan` and
`selftest` (a fake server) ran. 127.0.0.1 only; nothing leaves the PC. NO SCREEN IS EVER CAPTURED: every picture is drawn here
by code (PIL, a fixed seed each; everything in them made up), apart from the control, round 22's generated 26-px table
screenshot (work/r22/pic_budget.py make, its stored copy basalt-ab/results/pictures/budget/, sha256 recorded).

THE SET (`make OUTDIR`: 8 PNGs + truth.json + set.json with each file's sha256):
  S1 log18    a terminal's log pane, 12 lines at 18 px (monospace): times, levels, numbers (ms, GB, pids, codes)
  S2 log16    the same form at 16 px (other lines)
  S3 log14    at 14 px
  S4 log12    at 12 px (the smallest)
  S5 ui       an editor window: the menu bar labels (15 px), its tabs (14 px), its status bar (13 px: branch, Ln / Col, sizes,
              encoding, a clock) - asked: the menu labels, then the tabs, then the status items, one per line
  S6 files    a file list at 15 px: name | size | modified | id, 10 rows
  S7 ids      a process table at 14 px: job id (8 hex) | pid | port | state | uptime, 10 rows
  S8 table26  THE CONTROL: round 22's 3840x2160 build dashboard (a 30-row table at 26 px and a log pane at 18 px), asked with
              pic_budget's TRANSCRIBE (13 rows + 6 log lines) and scored by pic_budget.score; its 6 log lines are small text too
  S1-S7 are 2560x1440 (the native token count is far above 2,000, so the reader's --max-tokens decides the budget on every arm).
THE ASKS (`ask URL OUTDIR --label L --set SETDIR [--pass K]`), per picture in the set's order: its TRANSCRIBE twice, each a fresh
  conversation - "cold" (the picture's first encode in this fresh test server: the reader is resident from the server's start,
  so cold is not a fresh reader process) then "repeat" (the same picture again: the server's encode cache, keyed by the
  picture's hash, may give the encoded picture back). The request = 2C-serve's (pic_client.py ask_body, copied: Jan's form - streamed, a text part + an
  image_url data URI, reasoning effort medium, the standard sampling written out, a fixed seed per request: PIC_AB_SEED0 + 2 x
  picture number + repeat, the same on every arm). Per request: the first streamed token of any kind (reasoning or answer: the
  model starts to "speak"; FIRST WORD), the first answer token, the end, usage (prompt tokens = the picture's tokens + the text's:
  THE BUDGET IS CONFIRMED FROM IT), the answer, and its score. -> OUTDIR/answers.jsonl. Exit 0 = every request answered.
THE SCORE (`score`; the review 11-20's LOWs 1-3):
  - NORMALIZED first (L2), truth and answer alike: answer lines that are only a code fence (``` / ~~~) or a Markdown table rule
    (only | - : + = and spaces) dropped; leading bullets (- * + and the bullet dot) stripped; each line split on "|" and whitespace
    runs and joined by one space - so "a | b", "| a | b |" and "a    b" are the same line (separators never score);
  - ORDER-AWARE (L1): the truth lines are aligned to the answer lines by the least total edit cost KEEPING THE ORDER (a truth line
    to at most one answer line, a skipped truth line costs its length - a deletion -, an answer line aligned to no truth line costs
    its length - an INSERTION, counted per answer: "insertions"); so extra or alternative lines can only cost an arm, never help
    it. The control S8's answer carries its 13 table rows before the 6 log lines: there insertions are free (the rows are
    pic_budget's) and only the order counts;
  - lines exact (normalized, case kept); the CHARACTER ERROR RATE = the alignment's total cost (substitutions, deletions and
    insertions) / the summed truth lengths;
  - EXACT DIGITS PER FIELD: every field of a truth line must appear as such in its aligned answer line. A field = a hex word
    (a job id: 8 lowercase hex characters, or 6+ hex characters with a letter and a digit) as ONE field, so a misread hex letter
    counts (L3); else each digit run with its . : / , - joins (14:07:52, 4.7, IP-10-REDACTED:8080);
  - S8 also pic_budget.score's table rows exact / fields / log lines.
  pic_ab.py make OUTDIR | plan OUTDIR | ask ... | selftest DIR
"""
import base64
import hashlib
import importlib.util
import json
import os
import random
import re
import shutil
import sys
import time
import urllib.request

WS = "/home/USER/ai-speed-testing/strata-compare"
HERE = os.path.dirname(os.path.abspath(__file__))
PIC_BUDGET = os.path.join(WS, "work/r22/pic_budget.py")
PIC_CLIENT = os.path.join(HERE, "pic_client.py")        # (2C-serve's, byte for byte: its ask_body)
BUDGET_DIR = "/home/USER/ai-speed-testing/basalt-ab/results/pictures/budget"
CONTROL = "screenshot-text-3840x2160.png"
W, H = 2560, 1440
PIC_AB_SEED0 = 20261121
MONO = "/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf"
SANS = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
SET = (("S1", "log18", 18), ("S2", "log16", 16), ("S3", "log14", 14), ("S4", "log12", 12), ("S5", "ui", 13),
       ("S6", "files", 15), ("S7", "ids", 14), ("S8", "table26", 26))
NUM_RE = re.compile(r"\d+(?:[.:/,-]\d+)*")
HEX_RE = re.compile(r"[0-9a-f]{8}|(?=[0-9a-fA-F]*[a-fA-F])(?=[0-9a-fA-F]*\d)[0-9a-fA-F]{6,}")   # (L3: a hex word = ONE field)
FENCE_RE = re.compile(r"^\s*(?:```|~~~)")
RULE_RE = re.compile(r"^[\s|:\-+=]*$")
BULLET_RE = re.compile(r"^\s*(?:[-*+\u2022\u00b7]\s+)+")
_M = {}


def load(name, path):
    if name not in _M:
        s = importlib.util.spec_from_file_location(name, path)
        m = importlib.util.module_from_spec(s)
        s.loader.exec_module(m)
        _M[name] = m
    return _M[name]


def pb():
    return load("pic_budget_ab", PIC_BUDGET)


def pcl():
    return load("pic_client_ab", PIC_CLIENT)


def font(path, sz):
    from PIL import ImageFont
    return ImageFont.truetype(path, sz)


def sha(p):
    return hashlib.sha256(open(p, "rb").read()).hexdigest()


# ------------------------------------------------------------------------------------------------ the pictures
def log_lines(rnd, n):
    out = []
    for _ in range(n):
        t = f"{rnd.randint(0, 23):02d}:{rnd.randint(0, 59):02d}:{rnd.randint(0, 59):02d}.{rnd.randint(0, 999):03d}"
        lvl = rnd.choice(["INFO", "INFO", "INFO", "WARN", "ERROR", "DEBUG"])
        msg = rnd.choice([f"request {rnd.randint(10000, 99999)} took {rnd.randint(3, 950)} ms",
                          f"disk free {rnd.randint(1, 99)}.{rnd.randint(0, 9)} GB on /dev/nvme{rnd.randint(0, 3)}n1",
                          f"worker pid {rnd.randint(1000, 65000)} exited with code {rnd.choice([0, 1, 2, 137, 143])}",
                          f"cache hit ratio {rnd.randint(40, 99)}.{rnd.randint(0, 99):02d}% ({rnd.randint(100, 9999)} keys)",
                          f"retry {rnd.randint(1, 5)}/5 for job {rnd.randint(100, 999)}-{rnd.randint(1000, 9999)}",
                          f"queue depth {rnd.randint(0, 512)}, lag {rnd.randint(0, 90)} s",
                          f"listening on 10.{rnd.randint(0, 255)}.{rnd.randint(0, 255)}.{rnd.randint(1, 254)}:{rnd.randint(1024, 65535)}"])
        out.append(f"{t} {lvl:<5} {msg}")
    return out


def draw_log(path, size, seed, title):
    from PIL import Image, ImageDraw
    rnd = random.Random(seed)
    img = Image.new("RGB", (W, H), (24, 26, 31))
    d = ImageDraw.Draw(img)
    d.rectangle([0, 0, W, 60], fill=(44, 47, 56))
    d.text((24, 14), f"Terminal - {title}", font=font(SANS, 26), fill=(225, 225, 230))
    d.rectangle([140, 140, 1900, 1300], fill=(14, 15, 18))
    d.text((160, 150), "app.log (tail -f)", font=font(SANS, 20), fill=(160, 160, 170))
    lines = log_lines(rnd, 12)
    for i, ln in enumerate(lines):
        d.text((160, 200 + i * int(size * 1.6)), ln, font=font(MONO, size), fill=(205, 208, 212))
    d.rectangle([1960, 140, 2480, 1300], fill=(34, 36, 43))   # a side panel of big decoy text (not asked)
    d.text((1990, 170), "CPU 37%", font=font(SANS, 48), fill=(230, 230, 230))
    d.text((1990, 260), "MEM 61%", font=font(SANS, 48), fill=(230, 230, 230))
    img.save(path)
    ask = ("I pasted a screenshot. Transcribe exactly, character for character, the 12 lines of the app.log pane, one per "
           "line, exactly as shown. No commentary.")
    return {"ask": ask, "lines": lines, "px": size}


def draw_ui(path, seed):
    from PIL import Image, ImageDraw
    rnd = random.Random(seed)
    img = Image.new("RGB", (W, H), (30, 31, 36))
    d = ImageDraw.Draw(img)
    menus = ["File", "Edit", "Selection", "View", "Go", "Run", "Terminal", "Help"]
    d.rectangle([0, 0, W, 34], fill=(50, 52, 60))
    x = 16
    for m in menus:
        d.text((x, 8), m, font=font(SANS, 15), fill=(220, 220, 225))
        x += 30 + 9 * len(m)
    tabs = [f"{rnd.choice(['server', 'parser', 'cache', 'router', 'vision'])}_{rnd.randint(10, 99)}.py",
            f"README-{rnd.randint(2, 9)}.md", f"config.{rnd.choice(['yaml', 'toml', 'json'])}", f"test_{rnd.randint(100, 999)}.py"]
    d.rectangle([0, 34, W, 72], fill=(37, 38, 44))
    x = 10
    for t in tabs:
        d.rectangle([x, 38, x + 210, 70], fill=(45, 46, 54))
        d.text((x + 12, 46), t, font=font(SANS, 14), fill=(200, 200, 205))
        x += 220
    for i in range(30):   # the code area: big-ish decoy lines, not asked
        d.text((60, 100 + i * 40), f"{i + 1:>3}  " + rnd.choice(["def read(path):", "    return path.read_text()", "x = parse(y)", "# notes", ""]),
               font=font(MONO, 20), fill=(150, 160, 170))
    status = [f"{rnd.choice(['main', 'dev', 'fix/io'])}*", f"{rnd.randint(0, 9)} down {rnd.randint(0, 9)} up",
              f"Ln {rnd.randint(10, 2999)}, Col {rnd.randint(1, 120)}", f"Spaces: {rnd.choice([2, 4, 8])}", "UTF-8", "LF",
              f"{rnd.randint(1, 999)}.{rnd.randint(0, 9)} KB", f"Python 3.12.{rnd.randint(0, 9)}",
              f"{rnd.randint(0, 23):02d}:{rnd.randint(0, 59):02d}:{rnd.randint(0, 59):02d}"]
    d.rectangle([0, H - 30, W, H], fill=(0, 102, 184))
    x = 12
    for s in status:
        d.text((x, H - 25), s, font=font(SANS, 13), fill=(255, 255, 255))
        x += 40 + 8 * len(s)
    img.save(path)
    ask = ("I pasted a screenshot of an editor. Transcribe exactly, one item per line, character for character: first the 8 "
           "menu labels at the top (left to right), then the 4 tab names (left to right), then the 9 items of the blue status "
           "bar at the bottom (left to right). No commentary.")
    return {"ask": ask, "lines": menus + tabs + status, "px": 13}


def draw_table(path, size, seed, kind):
    from PIL import Image, ImageDraw
    rnd = random.Random(seed)
    img = Image.new("RGB", (W, H), (250, 250, 252))
    d = ImageDraw.Draw(img)
    d.rectangle([0, 0, W, 56], fill=(232, 234, 240))
    if kind == "files":
        d.text((20, 14), "Files - /srv/archive/2026", font=font(SANS, 24), fill=(30, 30, 40))
        head, rows = "name | size | modified", []
        for _ in range(10):
            nm = f"{rnd.choice(['report', 'invoice', 'backup', 'scan', 'export'])}-{rnd.randint(2024, 2026)}-{rnd.randint(1, 12):02d}-{rnd.randint(1, 28):02d}.{rnd.choice(['pdf', 'zip', 'csv', 'tar.gz'])}"
            sz = f"{rnd.randint(1, 999)}.{rnd.randint(0, 9)} {rnd.choice(['KB', 'MB', 'GB'])}"
            md = f"2026-{rnd.randint(1, 11):02d}-{rnd.randint(1, 28):02d} {rnd.randint(0, 23):02d}:{rnd.randint(0, 59):02d}"
            rows.append(f"{nm} | {sz} | {md}")
        ask = ("I pasted a screenshot of a file list. Transcribe exactly, character for character, its 10 rows, one per line "
               "as: name | size | modified. No commentary.")
    else:
        d.text((20, 14), "Jobs - scheduler node 4", font=font(SANS, 24), fill=(30, 30, 40))
        head, rows = "job id | pid | port | state | uptime", []
        for _ in range(10):
            jid = "".join(rnd.choice("0123456789abcdef") for _ in range(8))
            up = f"{rnd.randint(0, 9)}d {rnd.randint(0, 23):02d}:{rnd.randint(0, 59):02d}:{rnd.randint(0, 59):02d}"
            rows.append(f"{jid} | {rnd.randint(1000, 65000)} | {rnd.randint(1024, 65535)} | {rnd.choice(['running', 'sleeping', 'stopped'])} | {up}")
        ask = ("I pasted a screenshot of a job table. Transcribe exactly, character for character, its 10 rows, one per line "
               "as: job id | pid | port | state | uptime. No commentary.")
    d.text((60, 120), head.replace(" | ", "        "), font=font(SANS, size), fill=(90, 90, 100))
    for i, r in enumerate(rows):
        d.text((60, 120 + (i + 1) * int(size * 2.0)), r.replace(" | ", "        "), font=font(SANS, size), fill=(25, 25, 30))
    img.save(path)
    return {"ask": ask, "lines": rows, "px": size}


def cmd_make(out, budget_dir=BUDGET_DIR):
    os.makedirs(out, exist_ok=True)
    truth, files = {}, {}
    for i, (sid, name, px) in enumerate(SET):
        fn = f"{sid}-{name}.png"
        p = os.path.join(out, fn)
        seed = 7300 + 11 * i
        if name.startswith("log"):
            t = draw_log(p, px, seed, f"{name} ({px} px)")
        elif name == "ui":
            t = draw_ui(p, seed)
        elif name in ("files", "ids"):
            t = draw_table(p, px, seed, name)
        else:   # the control: round 22's generated screenshot and its truth, copied
            shutil.copy(os.path.join(budget_dir, CONTROL), p)
            bt = json.load(open(os.path.join(budget_dir, "truth.json")))
            t = {"ask": pb().TRANSCRIBE, "lines": bt["logs"][:pb().ASK_LOGS], "px": 18, "budget_truth": bt,
                 "control": "round 22's 26-px table (work/r22/pic_budget.py make), its stored copy"}
        truth[sid] = dict(t, name=name, file=fn, seed=seed)
        files[fn] = sha(p)
    json.dump(truth, open(os.path.join(out, "truth.json"), "w"), indent=1)
    json.dump({"files": files, "truth_sha256": sha(os.path.join(out, "truth.json")),
               "control_src_sha256": sha(os.path.join(budget_dir, CONTROL))}, open(os.path.join(out, "set.json"), "w"), indent=1)
    print(f"PIC SET OK: {len(files)} pictures in {out} ({', '.join(files)}), truth.json, set.json")
    return 0


# ------------------------------------------------------------------------------------------------ the score
def lev(a, b):
    if a == b:
        return 0
    prev = list(range(len(b) + 1))
    for i, ca in enumerate(a, 1):
        cur = [i]
        for j, cb in enumerate(b, 1):
            cur.append(min(prev[j] + 1, cur[j - 1] + 1, prev[j - 1] + (ca != cb)))
        prev = cur
    return prev[-1]


def nws(s):
    return re.sub(r"\s+", " ", (s or "").strip())


def norm(s):
    """(L2) a line as scored: leading bullets stripped, split on "|" and whitespace runs, joined by one space"""
    return " ".join(x for x in re.split(r"[|\s]+", BULLET_RE.sub("", s or "")) if x)


def answer_lines(answer):
    """(L2) the answer's lines as scored: fence-only and Markdown-rule-only lines dropped, each normalized, empty ones dropped"""
    out = []
    for x in (answer or "").splitlines():
        if FENCE_RE.match(x) or RULE_RE.match(x):
            continue
        n = norm(x)
        if n:
            out.append(n)
    return out


def fields_of(s):
    """(L3) the fields of a normalized line: a hex word is ONE field; else the digit runs with their . : / , - joins"""
    out = []
    for tok in s.split(" "):
        out += [tok] if HEX_RE.fullmatch(tok) else NUM_RE.findall(tok)
    return out


def align(T, A, ins_cost=True):
    """(L1) the order-aware alignment of the truth lines T to the answer lines A: the least total cost keeping the order - a pair
    costs its edit distance, a skipped truth line its length, an answer line left out its length (ins_cost) or 0 -> (cost,
    match[i] = j or None, [the answer lines left out])"""
    n, m = len(T), len(A)
    # D[i][j] = (the total cost, the pairs' own cost): at the same total the alignment whose pairs cost least wins - an exact
    # copy is paired before an alternative of the same line (the alternative is then the insertion)
    D = [[(0, 0)] * (m + 1) for _ in range(n + 1)]
    B = [[""] * (m + 1) for _ in range(n + 1)]
    ic = [len(a) if ins_cost else 0 for a in A]
    for i in range(1, n + 1):
        D[i][0], B[i][0] = (D[i - 1][0][0] + len(T[i - 1]), 0), "d"
    for j in range(1, m + 1):
        D[0][j], B[0][j] = (D[0][j - 1][0] + ic[j - 1], 0), "i"
    for i in range(1, n + 1):
        for j in range(1, m + 1):
            lv = lev(T[i - 1], A[j - 1])
            best, op = (D[i - 1][j - 1][0] + lv, D[i - 1][j - 1][1] + lv), "s"   # (a pair first on a full tie)
            c = (D[i - 1][j][0] + len(T[i - 1]), D[i - 1][j][1])
            if c < best:
                best, op = c, "d"
            c = (D[i][j - 1][0] + ic[j - 1], D[i][j - 1][1])
            if c < best:
                best, op = c, "i"
            D[i][j], B[i][j] = best, op
    match, left, i, j = [None] * n, [], n, m
    while i > 0 or j > 0:
        op = B[i][j]
        if op == "s":
            match[i - 1] = j - 1
            i, j = i - 1, j - 1
        elif op == "d":
            i -= 1
        else:
            left.append(j - 1)
            j -= 1
    return D[n][m][0], match, sorted(left)


def score(t, answer):
    """{lines, lines_exact, chars, edits, cer, insertions, fields, fields_exact[, table]} of one answer against its picture's
    truth t (the docstring's THE SCORE: normalized, order-aware, insertions counted, a hex word one field)"""
    T = [norm(x) for x in t["lines"]]
    A = answer_lines(answer)
    cost, match, left = align(T, A, ins_cost=not t.get("budget_truth"))
    chars, exact, fields, fexact = sum(len(x) for x in T), 0, 0, 0
    for i, tn in enumerate(T):
        got = A[match[i]] if match[i] is not None else ""
        exact += got == tn
        nums, have = fields_of(tn), fields_of(got)
        fields += len(nums)
        for x in nums:
            if x in have:
                have.remove(x)
                fexact += 1
    ins = 0 if t.get("budget_truth") else len(left)
    out = {"lines": len(T), "lines_exact": exact, "chars": chars, "edits": cost, "cer": round(cost / chars, 4) if chars else None,
           "insertions": ins, "fields": fields, "fields_exact": fexact}
    if t.get("budget_truth"):
        out["table"] = pb().score(t["budget_truth"], answer or "")
    return out


# ------------------------------------------------------------------------------------------------ the asks
def ask(url, img_path, text, n, seed):
    """2C-serve's pic_client.ask (copied; its ask_body imported), + the first streamed token of any kind (reasoning or answer)"""
    img_b64 = base64.b64encode(open(img_path, "rb").read()).decode()
    body = pcl().ask_body(img_b64, text, seed)
    req = urllib.request.Request(url.rstrip("/") + "/v1/chat/completions", data=json.dumps(body).encode(),
                                 headers={"Content-Type": "application/json"})
    t0 = time.monotonic(); first = None; anyt = None; usage = None; ans = []
    op = urllib.request.build_opener(urllib.request.ProxyHandler({}))
    with op.open(req, timeout=1800) as r:
        for raw in r:
            line = raw.decode("utf-8", "replace").strip()
            if not line.startswith("data:") or line[5:].strip() == "[DONE]":
                continue
            try:
                ev = json.loads(line[5:])
            except ValueError:
                continue
            usage = ev.get("usage") or usage
            for ch in ev.get("choices") or []:
                dl = ch.get("delta") or {}
                if (dl.get("content") or dl.get("reasoning_content")) and anyt is None:
                    anyt = time.monotonic()
                c = dl.get("content")
                if c:
                    first = first or time.monotonic(); ans.append(c)
    return {"n": n, "first_token_s": round(anyt - t0, 2) if anyt else None,
            "first_answer_token_s": round(first - t0, 2) if first else None, "total_s": round(time.monotonic() - t0, 2),
            "usage": usage, "answer": "".join(ans)}


def plan(setdir):
    truth = json.load(open(os.path.join(setdir, "truth.json")))
    out = []
    for i, (sid, _n, _px) in enumerate(SET):
        for rep, kind in ((0, "cold"), (1, "repeat")):
            out.append({"picture": sid, "kind": kind, "n": 2 * i + rep, "seed": PIC_AB_SEED0 + 2 * i + rep, "file": truth[sid]["file"]})
    return out


def cmd_ask(url, out, label, setdir, ask_fn=None, pass_no=1):
    os.makedirs(out, exist_ok=True)
    if not re.match(r"^http://127\.0\.0\.1:\d+/?$", url):
        print("refused (nothing sent): 127.0.0.1 only", flush=True)
        return 2
    ask_fn = ask_fn or ask
    truth = json.load(open(os.path.join(setdir, "truth.json")))
    rc = 0
    with open(os.path.join(out, "answers.jsonl"), "w") as fo:
        for x in plan(setdir):
            t = truth[x["picture"]]
            try:
                rec = {"label": label, "pass": pass_no, **x, **ask_fn(url, os.path.join(setdir, x["file"]), t["ask"], x["n"], x["seed"])}
                rec["score"] = score(t, rec["answer"])
            except Exception as e:  # noqa: BLE001
                rec = {"label": label, "pass": pass_no, **x, "error": f"{type(e).__name__}: {str(e)[:160]}"}
                rc = 1
            fo.write(json.dumps(rec) + "\n")
            s = rec.get("score") or {}
            print(json.dumps({"picture": x["picture"], "kind": x["kind"], "first_token_s": rec.get("first_token_s"),
                              "first_answer_token_s": rec.get("first_answer_token_s"), "total_s": rec.get("total_s"),
                              "prompt_tokens": (rec.get("usage") or {}).get("prompt_tokens"), "cer": s.get("cer"),
                              "fields": f"{s.get('fields_exact')}/{s.get('fields')}", "error": rec.get("error")}), flush=True)
    print(f"pic_ab {label}: {len(plan(setdir))} requests, {'ok' if rc == 0 else 'FAILED'}", flush=True)
    return rc


# ------------------------------------------------------------------------------------------------ selftest
class FakeServer:
    """answers as a reader at a budget would: `acc` (0..1) of each truth line's characters right (the rest a digit off), the
    first token after `ms` (the encode) + the prompt; prompt tokens = budget + 50"""

    def __init__(self, setdir, budget=1000, acc=1.0, ms=1.0, repeat_ms=0.2):
        self.truth = json.load(open(os.path.join(setdir, "truth.json")))
        self.by_ask = {}
        for sid, t in self.truth.items():
            self.by_ask.setdefault(t["ask"], []).append(sid)
        self.budget, self.acc, self.ms, self.repeat_ms, self.seen = budget, acc, ms, repeat_ms, set()

    def __call__(self, url, img_path, text, n, seed):
        sid = next(s for s in self.by_ask[text] if self.truth[s]["file"] == os.path.basename(img_path))
        t = self.truth[sid]
        lines = []
        for k, ln in enumerate(t["lines"]):
            bad = int(len(ln) * (1 - self.acc))
            lines.append("".join((str((int(c) + 1) % 10) if c.isdigit() and i < bad * 3 and (i + k) % 3 == 0 else c)
                                 for i, c in enumerate(ln)) if bad else ln)
        if t.get("budget_truth"):
            bt = t["budget_truth"]
            lines = [f"{r['num']} | {r['branch']} | {r['status']} | {r['duration']} | {r['tests']}" for r in bt["rows"][:13]] + lines
        enc = self.ms if img_path not in self.seen else self.repeat_ms
        self.seen.add(img_path)
        return {"n": n, "first_token_s": round(enc + 0.3, 2), "first_answer_token_s": round(enc + 1.0, 2), "total_s": round(enc + 3.0, 2),
                "usage": {"prompt_tokens": self.budget + 50, "completion_tokens": 300}, "answer": "\n".join(lines)}


def selftest(d):
    shutil.rmtree(d, ignore_errors=True)
    os.makedirs(d)
    fails = []

    def check(name, ok, info=""):
        print(f"  {'ok  ' if ok else 'FAIL'} {name}" + (f"  [{str(info)[:300]}]" if not ok and info else ""))
        if not ok:
            fails.append(name)
    sd = os.path.join(d, "set")
    rc = cmd_make(sd)
    truth = json.load(open(os.path.join(sd, "truth.json")))
    sj = json.load(open(os.path.join(sd, "set.json")))
    check("make: 8 pictures (S1-S7 drawn here, S8 the stored control), truth.json, set.json with every sha256", rc == 0
          and len(sj["files"]) == 8 and all(os.path.exists(os.path.join(sd, f)) for f in sj["files"]) and len(truth) == 8)
    sd2 = os.path.join(d, "set2")
    cmd_make(sd2)
    check("make is deterministic (every picture and the truth the same bytes on a second make)",
          json.load(open(os.path.join(sd2, "set.json"))) == sj, sj)
    from PIL import Image
    check("S1-S7 are 2560x1440 (far above 2,000 native tokens: the reader's --max-tokens decides), S8 is 3840x2160",
          all(Image.open(os.path.join(sd, truth[s]["file"])).size == (W, H) for s in ("S1", "S2", "S3", "S4", "S5", "S6", "S7"))
          and Image.open(os.path.join(sd, truth["S8"]["file"])).size == (3840, 2160))
    check("the truth: 12 log lines a log picture at 18 / 16 / 14 / 12 px, 21 UI items, 10 file rows, 10 job rows, the control's "
          "6 log lines (+ its table truth)", [len(truth[s]["lines"]) for s in ("S1", "S2", "S3", "S4", "S5", "S6", "S7", "S8")]
          == [12, 12, 12, 12, 21, 10, 10, 6] and [truth[s]["px"] for s in ("S1", "S2", "S3", "S4")] == [18, 16, 14, 12]
          and "budget_truth" in truth["S8"], [len(truth[s]["lines"]) for s in truth])
    t = truth["S1"]
    s1 = score(t, "\n".join(t["lines"]))
    s2 = score(t, "\n".join(t["lines"][:6]))
    wrong = t["lines"][0].replace(t["lines"][0][3], "9" if t["lines"][0][3] != "9" else "8", 1)
    s3 = score(t, "\n".join([wrong] + t["lines"][1:]))
    check("score: a perfect answer -> CER 0, every line and field exact; half the lines -> CER about 0.5; one digit changed -> 1 "
          "line and 1 field not exact, CER > 0", s1["cer"] == 0 and s1["lines_exact"] == 12 and s1["fields_exact"] == s1["fields"]
          and 0.4 < s2["cer"] < 0.6 and s3["lines_exact"] == 11 and s3["fields_exact"] == s3["fields"] - 1 and s3["cer"] > 0, (s1, s2, s3))
    s8 = score(truth["S8"], "\n".join(f"{r['num']} | {r['branch']} | {r['status']} | {r['duration']} | {r['tests']}"
                                      for r in truth["S8"]["budget_truth"]["rows"][:13]) + "\n" + "\n".join(truth["S8"]["lines"]))
    check("score (S8, the control): the table by pic_budget.score 13/13 rows, 65/65 fields; its 6 log lines exact", s8["table"]["rows_exact"] == 13
          and s8["table"]["fields_ok"] == 65 and s8["lines_exact"] == 6, s8)
    # (the review 11-20's LOWs 1-3)
    extra = score(t, "\n".join(x for ln in t["lines"] for x in (ln, "(the line above, again) " + ln)))
    junk = score(t, "\n".join(t["lines"] + ["Here is the transcription.", "Note: some digits were hard to read."]))
    rev = score(t, "\n".join(reversed(t["lines"])))
    check("score (L1): every line given twice (an alternative after each) -> 12 insertions and CER > 0.9 (alternatives cost); 2 lines "
          "of commentary -> 2 insertions, CER > 0, every truth line still exact; the lines reversed -> order-aware: 1 line exact, CER > 0.3 (nearest-line matching gave 12 and 0)",
          extra["insertions"] == 12 and extra["cer"] > 0.9 and extra["lines_exact"] == 12 and junk["insertions"] == 2 and junk["cer"] > 0
          and junk["lines_exact"] == 12 and rev["lines_exact"] == 1 and rev["cer"] > 0.3, (extra, junk, rev))
    t6 = truth["S6"]
    md = ("```text\n| name | size | modified |\n|---|---:|---|\n" + "\n".join("| " + ln + " |" for ln in t6["lines"]) + "\n```")
    bul = "\n".join("- " + ln.replace(" | ", "    ") for ln in t6["lines"])
    s6a, s6b = score(t6, md), score(t6, bul)
    check("score (L2): S6 as a fenced Markdown table (pipes, a rule line, a header row) -> every row exact, the header the only "
          "insertion; as bullets with spaces for separators -> every row exact, CER 0", s6a["lines_exact"] == 10 and s6a["insertions"] == 1
          and s6b["lines_exact"] == 10 and s6b["cer"] == 0 and s6b["insertions"] == 0, (s6a, s6b))
    t7 = truth["S7"]
    jid = t7["lines"][0].split(" | ")[0]
    k = next(i for i, c in enumerate(jid) if c in "abcdef") if any(c in "abcdef" for c in jid) else None
    bad7 = (jid[:k] + ("e" if jid[k] != "e" else "a") + jid[k + 1:]) if k is not None else jid
    s7a = score(t7, "\n".join(t7["lines"]))
    s7b = score(t7, "\n".join([t7["lines"][0].replace(jid, bad7, 1)] + t7["lines"][1:]))
    check("score (L3): S7's job ids are one field each (5 fields a row: id, pid, port and the uptime's day and clock = 50); one hex "
          "LETTER misread in a job id -> exactly 1 field not exact", s7a["fields"] == 50 and s7a["fields_exact"] == 50 and k is not None
          and s7b["fields_exact"] == 49 and fields_of(norm(t7["lines"][0]))[0] == jid, (s7a, s7b, jid, bad7))
    pl = plan(sd)
    check("the plan: 16 requests (each picture cold then repeat), seeds PIC_AB_SEED0 + n", len(pl) == 16 and [x["kind"] for x in pl[:2]] == ["cold", "repeat"]
          and pl[5]["seed"] == PIC_AB_SEED0 + 5)
    b = pcl().ask_body("AAAA", "x", 7)
    check("the body: 2C-serve's ask_body (Jan's form: reasoning effort medium, the standard sampling, its seed, an image_url part)",
          b["reasoning_effort"] == "medium" and b["temperature"] == 1.0 and b["top_k"] == 20 and b["seed"] == 7
          and b["messages"][0]["content"][1]["type"] == "image_url")
    out = os.path.join(d, "ask")
    rc = cmd_ask("http://127.0.0.1:1", out, "t", sd, ask_fn=FakeServer(sd, 2000, 0.9, 2.0))
    recs = [json.loads(x) for x in open(os.path.join(out, "answers.jsonl"))]
    check("ask on a fake reader at 2,000: 16 records, each scored, the prompt tokens recorded, the repeat faster (the encoded picture "
          "reused)", rc == 0 and len(recs) == 16 and all("score" in r for r in recs) and recs[0]["usage"]["prompt_tokens"] == 2050
          and recs[1]["first_token_s"] < recs[0]["first_token_s"], recs[:2])
    check("a URL that is not 127.0.0.1 -> refused (exit 2)", cmd_ask("http://IP-10-REDACTED:8081", out, "t", sd) == 2)
    print(f"PIC AB SELFTEST {'OK' if not fails else 'FAILED'}: {len(fails)} failure(s)")
    return 1 if fails else 0


def main(argv=None):
    a = sys.argv[1:] if argv is None else argv
    if a[:1] == ["make"]:
        return cmd_make(a[1])
    if a[:1] == ["plan"]:
        print(json.dumps(plan(a[1]), indent=1))
        return 0
    if a[:1] == ["selftest"]:
        return selftest(a[1] if len(a) > 1 else os.path.join(HERE, "scratch", "pic-ab-selftest"))
    if a[:1] == ["ask"]:
        label = a[a.index("--label") + 1]
        setdir = a[a.index("--set") + 1]
        pn = int(a[a.index("--pass") + 1]) if "--pass" in a else 1
        return cmd_ask(a[1], a[2], label, setdir, pass_no=pn)
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main())
