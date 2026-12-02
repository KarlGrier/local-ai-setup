#!/usr/bin/env python3
"""pic_client.py - the picture part of THE v0.2.16 PORT'S GATE 2C-SERVE (results/r25/GATE-2C-PLAN-1120.md part 6:
"v0.2.16's own picture reader against the daily's mtmd reader; the answers (the same pictures and prompts) and the time per
picture"; results/r25/GATE-2C-1120.md). Written 2026-11-20 at the desk, NOT RUN on the real readers or a server - only `selftest`
(a fake reader process and a fake server) ran. 127.0.0.1 only; nothing leaves the PC.

THE PICTURES AND PROMPTS (an earlier picture test, reused): round 22's image-budget test, work/r22/pic_budget.py (10-21; its
stored results basalt-ab/results/pictures/budget/table.md - the daily's CPU reader at 1,000 tokens read the table 13/13 rows,
65/65 fields, 3/6 log lines, first word 8.9 s cold):
  P1  its 4K screenshot (screenshot-text-3840x2160.png: a synthetic build dashboard with a 30-row table at 26 px and a log pane
      at 18 px; everything in it made up) and its truth.json, read from basalt-ab/results/pictures/budget/ (sha256 recorded);
      prompts: pic_budget's DESCRIBE (cold, then repeat on a fresh conversation) and its TRANSCRIBE (13 table rows + 6 log
      lines, scored by pic_budget.score against truth.json), the transcription twice
  P2  the terminal screenshot of round 22's gap-2 picture step and the v0.2.11 gate (work/r22/vision_check.py's picture:
      docs/terminal-previews/serving-110-stages.png, here the port tree's copy); prompt: DESCRIBE once - INFO (read by hand)

  pic_client.py set OUTDIR                 the set: both pictures + truth.json copied into OUTDIR with their sha256 (set.json)
  pic_client.py cpu OLD NEW OUTDIR --mmproj F --model F [--threads N] [--max-tokens N] [--repeat K]
      THE CPU READERS ALONE (no engine, no GPU: each started without --gpu, CUDA_VISIBLE_DEVICES=-1): the daily's mtmd reader
      (OLD, engine-r22p021/strata-vision) and v0.2.16's own (NEW), resident, the server's own protocol (READY, then "ENC <image>
      <out>" -> "OK <tokens> <nx> <ny> <ms>"); per picture the first encode and K more, in the order OLD NEW NEW OLD (the time
      balanced); per picture: tokens and grid of each, the reader's ms (first; median of the repeats) and the wall ms, and the
      cosine of the two embedding files (SVE1: global, per-token min / mean; max |difference|: upstream's
      tools/vision/own/compare_towers.py form, copied). -> OUTDIR/cpu.json. Exit 0 = both readers read every picture.
  pic_client.py ask URL OUTDIR --label L --set SETDIR   THE SERVED ANSWERS (the request as Jan sends a pasted screenshot,
      pic_budget.ask's: streamed, a text part + an image_url data URI, reasoning effort medium, the standard sampling written
      out; review 11-20, LOW 2: and a FIXED SEED per request, PIC_SEED0 + its number - the same on both arms; both server trees
      pass a request's seed to the engine's GEN / GENI line, server.py sampling_keys): P1 describe x2, P1 transcribe x2 (scored),
      P2 describe x1. -> OUTDIR/answers.jsonl (each record with its seed). Exit 0 = all answered.
  pic_client.py selftest DIR
"""
import base64
import hashlib
import importlib.util
import json
import math
import os
import shutil
import statistics
import struct
import subprocess
import sys
import time
import urllib.request

WS = "/home/USER/ai-speed-testing/strata-compare"
PIC_BUDGET = os.path.join(WS, "work/r22/pic_budget.py")
BUDGET_DIR = "/home/USER/ai-speed-testing/basalt-ab/results/pictures/budget"
P1_NAME = "screenshot-text-3840x2160.png"
P2_SRC = os.path.join(WS, "strata-r25p0216/docs/terminal-previews/serving-110-stages.png")
P2_NAME = "serving-110-stages.png"
STANDARD = {"temperature": 1.0, "top_p": 0.95, "top_k": 20, "min_p": 0.05}
ENC_TIMEOUT_S = 300
PIC_SEED0 = 20261120   # (review 11-20, LOW 2) request n's seed = PIC_SEED0 + n, the same on SP and SV
_M = {}


def pb():
    """work/r22/pic_budget.py (read-only): DESCRIBE, TRANSCRIBE, score, ASK_ROWS / ASK_LOGS"""
    if "pb" not in _M:
        s = importlib.util.spec_from_file_location("pic_budget_g2c", PIC_BUDGET)
        m = importlib.util.module_from_spec(s)
        s.loader.exec_module(m)
        _M["pb"] = m
    return _M["pb"]


def sha(p):
    return hashlib.sha256(open(p, "rb").read()).hexdigest()


def cmd_set(out, src_dir=BUDGET_DIR, p2=P2_SRC):
    os.makedirs(out, exist_ok=True)
    rec = {}
    for name, src in ((P1_NAME, os.path.join(src_dir, P1_NAME)), ("truth.json", os.path.join(src_dir, "truth.json")), (P2_NAME, p2)):
        if not os.path.isfile(src):
            print(f"SET FAILED: {src} missing", flush=True)
            return 1
        shutil.copyfile(src, os.path.join(out, name))
        rec[name] = {"from": src, "sha256": sha(src)}
    with open(os.path.join(out, "set.json"), "w") as f:
        json.dump(rec, f, indent=1)
    print("PICTURE SET OK: " + ", ".join(f"{k} {v['sha256'][:12]}" for k, v in rec.items()), flush=True)
    return 0


# ------------------------------------------------------------------------------------------------ the CPU readers
class Reader:
    """compare_towers.py's Reader (upstream, tools/vision/own), copied: one resident reader process, the server's protocol"""

    def __init__(self, exe, a, label, out):
        args = [exe, "--mmproj", a["mmproj"], "--model", a["model"]]
        if a.get("threads"):
            args += ["--threads", str(a["threads"])]
        if a.get("max_tokens"):
            args += ["--max-tokens", str(a["max_tokens"])]
        env = dict(os.environ, CUDA_VISIBLE_DEVICES="-1", HIP_VISIBLE_DEVICES="-1")   # the CPU reader: no GPU context at all
        self.t0 = time.time()
        self.p = subprocess.Popen(args, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=open(os.path.join(out, label + ".stderr"), "w"),
                                  text=True, env=env)
        line = self.p.stdout.readline().strip()
        self.ready_line = line
        self.ready = line.startswith("READY")
        self.start_s = round(time.time() - self.t0, 3)
        if not self.ready:
            self.close()
            raise RuntimeError(f"{label} reader did not start: {line!r}")

    def enc(self, img, out):
        t = time.monotonic()
        self.p.stdin.write(f"ENC {img} {out}\n")
        self.p.stdin.flush()
        line = self.p.stdout.readline().strip()
        return line, round(1000 * (time.monotonic() - t), 1)

    def rss_mib(self):
        try:
            for l in open(f"/proc/{self.p.pid}/status"):
                if l.startswith("VmHWM:"):
                    return int(l.split()[1]) // 1024
        except OSError:
            pass
        return None

    def close(self):
        try:
            self.p.stdin.write("QUIT\n")
            self.p.stdin.flush()
            self.p.wait(timeout=30)
        except Exception:  # noqa: BLE001
            self.p.kill()


def read_sve(path):
    """(n_tokens, nx, ny, n_embd, floats) of an SVE1 file (strata_vision.cpp's format)"""
    b = open(path, "rb").read()
    magic, n, nx, ny, ne = struct.unpack_from("<5i", b, 0)
    if magic != 0x31455653:
        raise ValueError(f"{path}: not SVE1")
    vals = struct.unpack_from(f"<{n * ne}f", b, 20)
    return n, nx, ny, ne, vals


def cosines(a, b):
    """compare_towers.py's numbers: global cosine, per-token min / mean, max |difference| (None when the grids differ)"""
    na, _, _, ea, va = a
    nb, _, _, eb, vb = b
    if (na, ea) != (nb, eb):
        return None
    dot = sum(x * y for x, y in zip(va, vb))
    nx_ = math.sqrt(sum(x * x for x in va)) or 1.0
    ny_ = math.sqrt(sum(y * y for y in vb)) or 1.0
    per = []
    for t in range(na):
        xa, xb = va[t * ea:(t + 1) * ea], vb[t * ea:(t + 1) * ea]
        d_ = sum(x * y for x, y in zip(xa, xb))
        per.append(d_ / ((math.sqrt(sum(x * x for x in xa)) or 1.0) * (math.sqrt(sum(y * y for y in xb)) or 1.0)))
    return {"global": round(dot / (nx_ * ny_), 6), "tokmin": round(min(per), 6), "tokmean": round(sum(per) / len(per), 6),
            "maxdiff": round(max(abs(x - y) for x, y in zip(va, vb)), 6)}


def parse_ok(line):
    p = line.split()
    if len(p) >= 5 and p[0] == "OK":
        return {"tokens": int(p[1]), "nx": int(p[2]), "ny": int(p[3]), "ms": float(p[4])}
    return None


def cmd_cpu(old, new, out, a):
    os.makedirs(out, exist_ok=True)
    pics = [os.path.join(a["set"], P1_NAME), os.path.join(a["set"], P2_NAME)]
    res = {"old": old, "new": new, "args": {k: a[k] for k in ("threads", "max_tokens", "repeat")}, "pictures": {}, "readers": {}}
    readers = {}
    try:
        for lab, exe in (("old", old), ("new", new)):
            readers[lab] = Reader(exe, a, lab, out)
            res["readers"][lab] = {"ready": readers[lab].ready_line, "start_s": readers[lab].start_s}
        for pic in pics:
            nm = os.path.basename(pic)
            r = {lab: {"runs": []} for lab in ("old", "new")}
            order = ["old", "new"] + ["new", "old"] * max(1, a["repeat"])
            for i, lab in enumerate(order):
                o = os.path.join(out, f"{nm}.{lab}.{i}.sve")
                line, wall = readers[lab].enc(pic, o)
                ok = parse_ok(line)
                r[lab]["runs"].append({"line": line, "wall_ms": wall, **(ok or {})})
                if ok and "file" not in r[lab]:
                    r[lab]["file"] = o
            for lab in ("old", "new"):
                runs = [x for x in r[lab]["runs"] if "ms" in x]
                r[lab]["read"] = len(runs) == len(r[lab]["runs"]) and bool(runs)
                if runs:
                    r[lab].update(tokens=runs[0]["tokens"], grid=f"{runs[0]['nx']}x{runs[0]['ny']}", first_ms=runs[0]["ms"],
                                  repeat_ms=statistics.median([x["ms"] for x in runs[1:]]) if len(runs) > 1 else None,
                                  first_wall_ms=runs[0]["wall_ms"])
            try:
                r["cos"] = cosines(read_sve(r["old"]["file"]), read_sve(r["new"]["file"])) if r["old"].get("file") and r["new"].get("file") else None
            except (OSError, ValueError, struct.error) as e:
                r["cos"] = None
                r["cos_error"] = str(e)[:160]
            res["pictures"][nm] = r
            print(f"{nm}: old {r['old'].get('tokens')} tokens {r['old'].get('grid')} first {r['old'].get('first_ms')} ms "
                  f"repeat {r['old'].get('repeat_ms')} ms; new {r['new'].get('tokens')} tokens {r['new'].get('grid')} first "
                  f"{r['new'].get('first_ms')} ms repeat {r['new'].get('repeat_ms')} ms; cosine {r.get('cos')}", flush=True)
        for lab in ("old", "new"):
            res["readers"][lab]["peak_rss_mib"] = readers[lab].rss_mib()
    except (RuntimeError, OSError, BrokenPipeError) as e:
        res["error"] = f"{type(e).__name__}: {str(e)[:200]}"
        print(f"CPU READERS FAILED: {res['error']}", flush=True)
    finally:
        for x in readers.values():
            x.close()
    for f in os.listdir(out):
        if f.endswith(".sve") and ".0.sve" not in f and ".1.sve" not in f:
            os.unlink(os.path.join(out, f))            # (only the first file of each reader is kept)
    with open(os.path.join(out, "cpu.json"), "w") as f:
        json.dump(res, f, indent=1)
    ok = "error" not in res and all(res["pictures"][k][lab]["read"] for k in res["pictures"] for lab in ("old", "new")) and len(res["pictures"]) == 2
    print(f"cpu readers: {'BOTH READ EVERY PICTURE' if ok else 'NOT EVERY PICTURE READ'}", flush=True)
    return 0 if ok else 1


# ------------------------------------------------------------------------------------------------ the served answers
def ask_body(img_b64, text, seed):
    """pic_budget.ask's body (work/r22/pic_budget.py), copied, with the standard sampling written out and the request's seed"""
    return {"model": "x", "stream": True, "stream_options": {"include_usage": True}, "reasoning_effort": "medium", **STANDARD,
            "seed": int(seed),
            "messages": [{"role": "user", "content": [{"type": "text", "text": text},
                                                      {"type": "image_url", "image_url": {"url": "data:image/png;base64," + img_b64}}]}]}


def ask(url, img_path, text, n, seed):
    """pic_budget.ask (work/r22/pic_budget.py), copied: the body from ask_body"""
    img_b64 = base64.b64encode(open(img_path, "rb").read()).decode()
    body = ask_body(img_b64, text, seed)
    req = urllib.request.Request(url.rstrip("/") + "/v1/chat/completions", data=json.dumps(body).encode(),
                                 headers={"Content-Type": "application/json"})
    t0 = time.monotonic(); first = None; usage = None; ans = []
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
                c = (ch.get("delta") or {}).get("content")
                if c:
                    first = first or time.monotonic(); ans.append(c)
    return {"n": n, "first_answer_token_s": round(first - t0, 2) if first else None, "total_s": round(time.monotonic() - t0, 2),
            "usage": usage, "answer": "".join(ans)}


ASK_PLAN = (("P1", "describe", 1), ("P1", "describe", 2), ("P1", "transcribe", 3), ("P1", "transcribe", 4), ("P2", "describe", 5))


def cmd_ask(url, out, label, setdir, ask_fn=None):
    import re
    os.makedirs(out, exist_ok=True)
    if not re.match(r"^http://127\.0\.0\.1:\d+/?$", url):
        print("refused (nothing sent): 127.0.0.1 only", flush=True)
        return 2
    ask_fn = ask_fn or ask
    truth = json.load(open(os.path.join(setdir, "truth.json")))
    rc = 0
    with open(os.path.join(out, "answers.jsonl"), "w") as fo:
        for pic, kind, n in ASK_PLAN:
            img = os.path.join(setdir, P1_NAME if pic == "P1" else P2_NAME)
            text = pb().TRANSCRIBE if kind == "transcribe" else pb().DESCRIBE
            seed = PIC_SEED0 + n
            try:
                rec = {"label": label, "picture": pic, "kind": kind, "seed": seed, **ask_fn(url, img, text, n, seed)}
            except Exception as e:  # noqa: BLE001
                rec = {"label": label, "picture": pic, "kind": kind, "n": n, "seed": seed, "error": f"{type(e).__name__}: {str(e)[:160]}"}
                rc = 1
            if kind == "transcribe" and "answer" in rec:
                rec["score"] = pb().score(truth, rec["answer"])
            fo.write(json.dumps(rec) + "\n")
            print(json.dumps({k: rec.get(k) for k in ("picture", "kind", "n", "first_answer_token_s", "total_s", "error")}
                             | {"prompt_tokens": (rec.get("usage") or {}).get("prompt_tokens"), "answer_chars": len(rec.get("answer") or "")}
                             | ({"score": rec["score"]} if "score" in rec else {})), flush=True)
    return rc


# ------------------------------------------------------------------------------------------------ selftest
FAKE_READER = r'''import struct, sys
args = sys.argv[1:]
mt = int(args[args.index("--max-tokens") + 1]) if "--max-tokens" in args else 300
scale = float(__SCALE__)
print("READY 4096 __KIND__", flush=True)
for line in sys.stdin:
    p = line.split()
    if not p or p[0] == "QUIT":
        break
    nx, ny = 4, 3
    n = nx * ny
    with open(p[2], "wb") as f:
        f.write(struct.pack("<5i", 0x31455653, n, nx, ny, 8))
        f.write(struct.pack(f"<{n * 8}f", *[(i % 7 + 1) * scale + (0.001 if "__KIND__" == "own" else 0.0) for i in range(n * 8)]))
    print(f"OK {n} {nx} {ny} {120 if '__KIND__' == 'own' else 150}", flush=True)
'''


def selftest(d):
    import contextlib
    import io
    shutil.rmtree(d, ignore_errors=True)
    os.makedirs(d)
    fails, n = [], [0]

    def chk(name, cond):
        n[0] += 1
        print(("ok   " if cond else "FAIL ") + name)
        if not cond:
            fails.append(name)
    # a fake picture set (the real truth.json's shape; tiny PNG stand-ins)
    src = os.path.join(d, "src")
    os.makedirs(src)
    truth = {"rows": [{"num": 5318 - i, "branch": "main", "status": "passed", "duration": "11m 02s", "tests": "1240/1240"} for i in range(30)],
             "logs": [f"0{i}:00:00 INFO cache hit ratio 9{i}.0%" for i in range(10)], "cards": {}, "bars": []}
    json.dump(truth, open(os.path.join(src, "truth.json"), "w"))
    for f in (P1_NAME, P2_NAME):
        open(os.path.join(src, f), "wb").write(b"\x89PNG fake " + f.encode())
    with contextlib.redirect_stdout(io.StringIO()):
        rs = cmd_set(os.path.join(d, "set"), src, os.path.join(src, P2_NAME))
    chk("set: both pictures and truth.json copied, sha256 recorded", rs == 0 and len(json.load(open(os.path.join(d, "set", "set.json")))) == 3)
    with contextlib.redirect_stdout(io.StringIO()):
        rs2 = cmd_set(os.path.join(d, "set2"), os.path.join(d, "nosuch"), os.path.join(src, P2_NAME))
    chk("set: a missing source -> SET FAILED (1)", rs2 == 1)
    for kind, scale in (("mtmd", "1.0"), ("own", "1.0"), ("bad", "1.0")):
        p = os.path.join(d, f"reader-{kind}.py")
        body = FAKE_READER.replace("__KIND__", kind).replace("__SCALE__", scale)
        if kind == "bad":
            body = "print('ERR cannot open the projector', flush=True)\n"
        open(p, "w").write(f"#!{sys.executable} -I\n" + body)
        os.chmod(p, 0o755)
    a = {"mmproj": "/m.gguf", "model": "/t.gguf", "threads": 2, "max_tokens": 1000, "repeat": 1, "set": os.path.join(d, "set")}
    with contextlib.redirect_stdout(io.StringIO()):
        rc = cmd_cpu(os.path.join(d, "reader-mtmd.py"), os.path.join(d, "reader-own.py"), os.path.join(d, "cpu"), a)
    cj = json.load(open(os.path.join(d, "cpu", "cpu.json")))
    p1 = cj["pictures"].get(P1_NAME, {})
    chk("cpu: both readers read both pictures (OLD NEW NEW OLD), grids 4x3, the reader ms recorded, cosine near 1", rc == 0
        and p1["old"]["tokens"] == 12 and p1["new"]["grid"] == "4x3" and p1["old"]["first_ms"] == 150.0 and p1["new"]["first_ms"] == 120.0
        and len(p1["old"]["runs"]) == 2 and len(p1["new"]["runs"]) == 2 and 0.999 < p1["cos"]["global"] <= 1.0)
    with contextlib.redirect_stdout(io.StringIO()):
        rc2 = cmd_cpu(os.path.join(d, "reader-mtmd.py"), os.path.join(d, "reader-bad.py"), os.path.join(d, "cpu-bad"), a)
    chk("cpu: a reader that does not start -> exit 1, the error recorded", rc2 == 1 and "error" in json.load(open(os.path.join(d, "cpu-bad", "cpu.json"))))

    def fake_ask(right):
        def f(url, img, text, n, seed):
            if "Transcribe" in text:
                rows = truth["rows"][:13]
                if not right:
                    rows = [dict(r, duration="1m 00s") for r in rows]
                ans = "\n".join(f"{r['num']} | {r['branch']} | {r['status']} | {r['duration']} | {r['tests']}" for r in rows) + "\n" + "\n".join(truth["logs"][:3])
            else:
                ans = "A build dashboard."
            return {"n": n, "first_answer_token_s": 9.0 if n == 1 else 1.0, "total_s": 10.0, "usage": {"prompt_tokens": 1002}, "answer": ans}
        return f
    with contextlib.redirect_stdout(io.StringIO()):
        ra = cmd_ask("http://127.0.0.1:1", os.path.join(d, "ask"), "SP", os.path.join(d, "set"), ask_fn=fake_ask(True))
    recs = [json.loads(x) for x in open(os.path.join(d, "ask", "answers.jsonl"))]
    sc = [r["score"] for r in recs if r["kind"] == "transcribe"]
    chk("ask: 5 answers (P1 describe x2, transcribe x2 scored by pic_budget.score, P2 describe); table 13/13 rows, 65/65 fields, logs 3/6",
        ra == 0 and len(recs) == 5 and sc == [{"rows_exact": 13, "rows": 13, "fields_ok": 65, "fields": 65, "logs_exact": 3, "logs": 6}] * 2)
    with contextlib.redirect_stdout(io.StringIO()):
        cmd_ask("http://127.0.0.1:1", os.path.join(d, "ask-wrong"), "SV", os.path.join(d, "set"), ask_fn=fake_ask(False))
    sc = [json.loads(x)["score"] for x in open(os.path.join(d, "ask-wrong", "answers.jsonl")) if json.loads(x)["kind"] == "transcribe"]
    chk("ask: wrong durations -> 0/13 rows exact, 52/65 fields", sc[0]["rows_exact"] == 0 and sc[0]["fields_ok"] == 52)
    s1 = [json.loads(x)["seed"] for x in open(os.path.join(d, "ask", "answers.jsonl"))]
    s2 = [json.loads(x)["seed"] for x in open(os.path.join(d, "ask-wrong", "answers.jsonl"))]
    b = ask_body("QUJD", "hi", PIC_SEED0 + 3)
    chk("ask (LOW 2): every request seeded, the same seeds on both arms, the body carries the seed and the standard sampling",
        s1 == s2 == [PIC_SEED0 + n for _, _, n in ASK_PLAN] and b["seed"] == PIC_SEED0 + 3 and all(b[k] == v for k, v in STANDARD.items()))
    with contextlib.redirect_stdout(io.StringIO()):
        rr = cmd_ask("http://IP-10-REDACTED:8081", os.path.join(d, "ask-remote"), "x", os.path.join(d, "set"))
    chk("ask refuses a non-local URL (2)", rr == 2)
    print(f"pic_client selftest: {n[0]} checks, {len(fails)} failure(s)")
    return 1 if fails else 0


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    if not argv:
        print(__doc__)
        return 2
    cmd, a = argv[0], argv[1:]

    def opt(k, default=None, typ=str):
        return typ(a[a.index(k) + 1]) if k in a else default
    if cmd == "selftest":
        return selftest(a[0] if a else os.path.join(os.path.dirname(os.path.abspath(__file__)), "scratch", "pic-selftest"))
    if cmd == "set" and a:
        return cmd_set(a[0])
    if cmd == "cpu" and len(a) >= 3:
        return cmd_cpu(a[0], a[1], a[2], {"mmproj": opt("--mmproj"), "model": opt("--model"), "threads": opt("--threads", 16, int),
                                          "max_tokens": opt("--max-tokens", 1000, int), "repeat": opt("--repeat", 2, int),
                                          "set": opt("--set")})
    if cmd == "ask" and len(a) >= 2:
        return cmd_ask(a[0], a[1], opt("--label", "x"), opt("--set"))
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main())
