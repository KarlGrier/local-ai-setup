#!/usr/bin/env python3
"""c256_client.py URL OUTDIR --kind normal|long --label L --elog-base N [--server-log P] - the client of gap C256 (Karl
2026-11-14: the daily at --max-context 262144 vs 131072; written 2026-11-14 at the desk, NOT RUN against a server - only
`selftest` and the driver's mock ran). 127.0.0.1 only; the standard sampling (T 1.0 / top-p 0.95 / top-k 20 / min-p 0.05)
and a fixed seed in every body; thinking off (chat_template_kwargs enable_thinking false) so the answers are short and the
decode is the answer itself. NO PRIVATE DATA: every prompt is generated here by code (numbered filler lines from a fixed
word list and a fixed seed, with "needles" = access codes at known depths).
  --kind normal  short1 p4k1 short2 p4k2: a short prompt with a ~700-token answer (DECODE tok/s) and a fresh ~4K-token
                 prompt (each its own text, so no prefix is reused) with a 1-needle question (PROMPT READ tok/s); per class
                 the engine's own stats lines (generated / generated ms, read / read ms) -> stats.json
  --kind long    one ~200K-token haystack with needles at 10 / 30 / 50 / 70 / 90 % read once ("warm": reply READY), then the
                 5 needle questions as FOLLOW-UPS of the same conversation (the chat cache must reuse the context: the
                 stats line's "R reused + M read" - the 200K prompt is never read again), each answer checked against its
                 code, then one ~400-token description (DECODE tok/s at that depth) -> long.json
Per request rec.jsonl (name, prompt / completion tokens, finish, wall s, the stats line's fields); engine.out = the engine
log from --elog-base (the driver's line checks); MemAvailable (MB) at the client's start = after the load. Exit 0 every
request answered, 1 a request failed (an error / no stats line), 2 refused (nothing sent).
`c256_client.py selftest DIR` (no server; DIR under work/r24/gaps/scratch/)."""
import hashlib
import json
import os
import random
import re
import sys
import time
import urllib.request

STANDARD = {"temperature": 1.0, "top_p": 0.95, "top_k": 20, "min_p": 0.05}
R_PROMPT = re.compile(r"strata serve: prompt (\d+) tokens = (\d+) reused \+ (\d+)(?: of \d+)? read in (\d+) ms \([\d.]+ tok/s\), "
                      r"(\d+) generated in (\d+) ms")
WORDS = ("the river town kept old maps near a stone bridge where every clerk wrote down the weather the harvest and the "
         "names of ships that came in from the north with salt wool timber and letters for the families who lived along "
         "the quiet harbor road beside the market hall and the long gray wall").split()
COLORS = ("amber", "cobalt", "crimson", "ivory", "jade", "silver", "umber")
THINGS = ("lighthouse", "granary", "ferry", "bell tower", "orchard", "mill", "archive")
DEPTHS = (0.10, 0.30, 0.50, 0.70, 0.90)
LONG_LINES = 6500        # ~31 tokens a line (Line + space + 6 digits + ., 18-22 one-token words, ., the newline): ~200K tokens
P4K_LINES = 130          # ~4K tokens
SEED = 7600001


def est_tokens(text):
    """a rough count of the Qwen tokenizer's pieces: single digits, a space before a digit, each word (one token with its
    space: the list words are common), each punctuation mark, each newline"""
    return len(re.findall(r"\d| (?=\d)|[A-Za-z]+|[^\sA-Za-z\d]|\n", text))


def code_of(rng):
    return f"{rng.choice('BCDFGHJKLMNPQRSTVWXZ')}{rng.randrange(10)}{rng.choice('BCDFGHJKLMNPQRSTVWXZ')}-{rng.randrange(1000, 10000)}"


def haystack(n_lines, seed, depths):
    """(text, needles): numbered filler lines; needle k at line round(depth k x n_lines)"""
    rng = random.Random(seed)
    at = {max(1, min(n_lines - 2, round(d * n_lines))): d for d in depths}
    needles, lines = [], []
    used = set()
    for i in range(n_lines):
        if i in at:
            while True:
                c, t = rng.choice(COLORS), rng.choice(THINGS)
                if (c, t) not in used:
                    used.add((c, t))
                    break
            code = code_of(rng)
            needles.append({"depth": at[i], "line": i, "what": f"the {c} {t}", "code": code})
            lines.append(f"Line {i:06d}. Note for the auditor: the access code of the {c} {t} is {code}.")
        else:
            k = rng.randrange(18, 23)
            lines.append(f"Line {i:06d}. " + " ".join(rng.choice(WORDS) for _ in range(k)).capitalize() + ".")
    return "\n".join(lines), needles


def question(nd):
    return f"In the document above, what is the access code of {nd['what']}? Reply with the code only."


CODE_RE = re.compile(r"[A-Z]\d[A-Z]-\d{4}")


def answer_ok(text, code):
    """(the review) exactly ONE code-shaped token in the answer, and it is the expected code (a list of codes fails)"""
    found = CODE_RE.findall((text or "").upper())
    return len(found) == 1 and found[0] == code.upper()


def body(model, messages, max_tokens, seed):
    b = {"model": model, "messages": messages, "stream": True, "stream_options": {"include_usage": True},
         "max_tokens": max_tokens, "seed": seed, "chat_template_kwargs": {"enable_thinking": False}}
    b.update(STANDARD)
    return b


def plan(kind, model):
    """[(name, kind, builder)]: builder(history) -> (body, needle or None); the long plan's bodies grow with the answers"""
    if kind == "normal":
        out = []
        for k in (1, 2):
            sp = ("Write a numbered list of 60 distinct short facts about the history of mathematics, one fact per line, "
                  "no introduction.")
            out.append((f"short{k}", "short", lambda h, k=k, sp=sp: (body(model, [{"role": "user", "content": sp}], 768, SEED + k), None)))
            txt, nds = haystack(P4K_LINES, SEED + 100 + k, (0.5,))
            out.append((f"p4k{k}", "p4k", lambda h, txt=txt, nd=nds[0], k=k: (body(model, [{"role": "user", "content": txt + "\n\n" + question(nd)}], 32,
                                                                                  SEED + 10 + k), nd)))
        return out
    txt, nds = haystack(LONG_LINES, SEED + 200, DEPTHS)
    msgs0 = [{"role": "user", "content": txt + "\n\nRead the document above carefully. Reply with the single word READY."}]
    out = [("warm", "warm", lambda h: (body(model, list(msgs0), 8, SEED + 20), None))]
    for k, nd in enumerate(nds, 1):
        out.append((f"q{k}", "needle", lambda h, nd=nd, k=k: (body(model, h + [{"role": "user", "content": question(nd)}], 32, SEED + 20 + k), nd)))
    out.append(("dec", "decode", lambda h: (body(model, h + [{"role": "user", "content": "Now describe in about 300 words what kind "
                                                            "of text the document contains and how it is laid out."}], 400, SEED + 30), None)))
    return out


def post_stream(url, b, timeout):
    req = urllib.request.Request(url.rstrip("/") + "/v1/chat/completions", data=json.dumps(b).encode(),
                                 headers={"Content-Type": "application/json"})
    content, usage, finish, err = [], None, None, None
    t0 = time.monotonic()
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        for raw in resp:
            line = raw.decode("utf-8", "replace").strip()
            if not line.startswith("data:"):
                continue
            data = line[5:].strip()
            if data == "[DONE]":
                break
            try:
                ev = json.loads(data)
            except ValueError:
                continue
            if ev.get("error"):
                err = str(ev["error"])[:300]
            if ev.get("usage"):
                usage = ev["usage"]
            for ch in ev.get("choices") or []:
                d = ch.get("delta") or {}
                if d.get("content"):
                    content.append(d["content"])
                if ch.get("finish_reason"):
                    finish = ch["finish_reason"]
    return {"content": "".join(content), "usage": usage, "finish": finish if not err else "error", "error": err,
            "wall_s": round(time.monotonic() - t0, 2)}


def log_runs(elog, base):
    try:
        with open(elog, "rb") as f:
            f.seek(base)
            t = f.read().decode("utf-8", "replace")
    except OSError:
        return [], ""
    runs = [dict(zip(("prompt", "reused", "read", "read_ms", "gen", "gen_ms"), map(int, m.groups()))) for m in R_PROMPT.finditer(t)]
    return runs, t


def memavail_mb():
    try:
        for line in open("/proc/meminfo"):
            if line.startswith("MemAvailable:"):
                return int(line.split()[1]) // 1024
    except OSError:
        pass
    return None


def summarize(kind, recs):
    """stats.json / long.json from the request records (each with its stats line's fields under "eng")"""
    if kind == "normal":
        sh = [r["eng"] for r in recs if r["class"] == "short" and r.get("eng")]
        pk = [r["eng"] for r in recs if r["class"] == "p4k" and r.get("eng")]
        g, gm = sum(e["gen"] for e in sh), sum(e["gen_ms"] for e in sh)
        rd, rm = sum(e["read"] for e in pk), sum(e["read_ms"] for e in pk)
        return {"short": {"n": len(sh), "gen": g, "gen_ms": gm, "tok_s": 1000.0 * g / gm if gm else None},
                "p4k": {"n": len(pk), "read": rd, "read_ms": rm, "prompt_tok_s": 1000.0 * rd / rm if rm else None,
                        "reused": sum(e["reused"] for e in pk), "prompt": [e["prompt"] for e in pk],
                        "needles_right": sum(1 for r in recs if r["class"] == "p4k" and r.get("answer_ok"))}}
    w = next((r for r in recs if r["class"] == "warm"), None)
    we = (w or {}).get("eng") or {}
    nds = [r for r in recs if r["class"] == "needle"]
    prev = we.get("prompt")
    out_n = []
    reuse_ok = bool(nds) and bool(we)
    for r in nds:
        e = r.get("eng") or {}
        # the context before this question was read already: reused must cover >= 98 % of the haystack read by "warm"
        ok = bool(e) and prev is not None and e.get("reused", 0) >= 0.98 * (we.get("prompt") or 0)
        reuse_ok = reuse_ok and ok
        out_n.append({"name": r["name"], "depth": r["needle"]["depth"], "what": r["needle"]["what"], "code": r["needle"]["code"],
                      "answer": (r.get("content") or "")[:80], "answer_ok": bool(r.get("answer_ok")), "prompt": e.get("prompt"),
                      "reused": e.get("reused"), "read": e.get("read"), "reuse_ok": ok})
        prev = e.get("prompt")
    d = next((r for r in recs if r["class"] == "decode"), None)
    de = (d or {}).get("eng") or {}
    return {"read": {"prompt": we.get("prompt"), "read": we.get("read"), "read_ms": we.get("read_ms"),
                     "prompt_tok_s": 1000.0 * we["read"] / we["read_ms"] if we.get("read_ms") else None},
            "needles": out_n, "all_right": bool(out_n) and len(out_n) == len(DEPTHS) and all(x["answer_ok"] for x in out_n),
            "cache_reused": reuse_ok and len(out_n) == len(DEPTHS),
            "decode": {"depth": de.get("prompt"), "reused": de.get("reused"), "gen": de.get("gen"), "gen_ms": de.get("gen_ms"),
                       "tok_s": 1000.0 * de["gen"] / de["gen_ms"] if de.get("gen_ms") else None}}


def run(url, out, kind, model, elog, base, post=post_stream, wait_s=120.0):
    os.makedirs(out, exist_ok=True)
    if not re.match(r"^http://127\.0\.0\.1:\d+/?$", url):
        print("refused (nothing sent): 127.0.0.1 only", flush=True)
        return 2
    ma = memavail_mb()
    recs, hist, bad = [], None, []
    for name, cls, build in plan(kind, model):
        b, nd = build(hist or [])
        if hist is None:
            hist = list(b["messages"])
        n0 = len(log_runs(elog, base)[0])
        try:
            res = post(url, b, 3000 if kind == "long" else 900)
        except Exception as e:  # noqa: BLE001
            res = {"content": "", "usage": None, "finish": "error", "error": f"{type(e).__name__}", "wall_s": None}
        t0 = time.monotonic()
        runs = []
        while time.monotonic() - t0 < wait_s:
            runs = log_runs(elog, base)[0]
            if len(runs) > n0:
                break
            time.sleep(0.5)
        eng = runs[n0] if len(runs) > n0 else None
        r = {"name": name, "class": cls, "prompt_tokens": (res.get("usage") or {}).get("prompt_tokens"),
             "completion_tokens": (res.get("usage") or {}).get("completion_tokens"), "finish": res["finish"], "error": res.get("error"),
             "wall_s": res.get("wall_s"), "eng": eng, "content": res["content"][:2000],
             "content_sha": hashlib.sha256(res["content"].encode()).hexdigest()[:16]}
        if nd:
            r["needle"] = nd
            r["answer_ok"] = answer_ok(res["content"], nd["code"])
        recs.append(r)
        if res["finish"] == "error" or eng is None:
            bad.append(name)
        if kind == "long":   # (the conversation grows: every follow-up reuses the context read before it)
            hist = list(b["messages"]) + [{"role": "assistant", "content": res["content"]}]
        print(f"  {name}: {r['prompt_tokens']} prompt / {r['completion_tokens']} generated, finish {r['finish']}"
              + (f", stats: {eng['reused']} reused + {eng['read']} read in {eng['read_ms']} ms, {eng['gen']} in {eng['gen_ms']} ms" if eng else ", NO stats line")
              + (f", answer {'right' if r.get('answer_ok') else 'WRONG'}" if nd else ""), flush=True)
    with open(f"{out}/rec.jsonl", "w") as f:
        f.write("".join(json.dumps(r) + "\n" for r in recs))
    s = summarize(kind, recs)
    s["memavail_mb_after_load"] = ma
    with open(f"{out}/{'stats' if kind == 'normal' else 'long'}.json", "w") as f:
        json.dump(s, f, indent=1)
    _, t = log_runs(elog, base)
    with open(f"{out}/engine.out", "w") as f:
        f.write(t)
    open(f"{out}/server.out", "a").close()
    print(f"c256 client ({kind}): {len(recs)} requests, failed: {len(bad)} ({', '.join(bad) or 'none'})", flush=True)
    return 1 if bad else 0


def selftest(d):
    os.makedirs(d, exist_ok=True)
    fails = []

    def check(name, ok, info=""):
        print(f"  {'ok  ' if ok else 'FAIL'} {name}" + (f"  [{str(info)[:200]}]" if not ok and info else ""))
        if not ok:
            fails.append(name)
    txt, nds = haystack(LONG_LINES, SEED + 200, DEPTHS)
    tk = est_tokens(txt)
    check("the long haystack: ~200K tokens (est. 180K-225K), 5 needles at 10/30/50/70/90 %, codes distinct, each once",
          180000 <= tk <= 225000 and [n["depth"] for n in nds] == list(DEPTHS) and len({n["code"] for n in nds}) == 5
          and all(txt.count(n["code"]) == 1 for n in nds), tk)
    check("the haystack is deterministic (the same seed, the same text)", haystack(LONG_LINES, SEED + 200, DEPTHS)[0] == txt)
    p, pn = haystack(P4K_LINES, SEED + 101, (0.5,))
    check("a 4K prompt: est. 3.5K-4.8K tokens, one needle; the two 4K prompts differ (no shared prefix past the template)",
          3500 <= est_tokens(p) <= 4800 and haystack(P4K_LINES, SEED + 102, (0.5,))[0][:200] != p[:200], est_tokens(p))
    check("answer_ok: exactly one code-shaped token, the expected one (quotes / case ignored); another code or a LIST of codes is wrong",
          answer_ok(" `k7q-4821` ", "K7Q-4821") and answer_ok("The code is K7Q-4821.", "K7Q-4821") and not answer_ok("K7Q-4812", "K7Q-4821")
          and not answer_ok("K7Q-4821, N6M-9986, W7B-6681", "K7Q-4821") and not answer_ok("", "K7Q-4821"))
    b = plan("normal", "m")[0][2]([])[0]
    check("every body: the standard sampling, a seed, streamed, thinking off", all(b[k] == v for k, v in STANDARD.items())
          and isinstance(b["seed"], int) and b["stream"] and b["chat_template_kwargs"] == {"enable_thinking": False})
    # a fake server: answers each request with the needle's code (or READY / text), writes the stats lines a real engine
    # would (the long follow-ups reuse all but the new question)
    elog = os.path.join(d, "engine.log")
    open(elog, "w").close()
    state = {"prev": 0}

    def fake(url, b, timeout, wrong=False, noreuse=False):
        m = b["messages"]
        n = sum(est_tokens(x["content"]) for x in m)
        last = m[-1]["content"]
        mm = re.search(r"access code of (the [a-z]+ [a-z ]+)\?", last)
        cm = re.search(r"the access code of " + re.escape(mm.group(1)) + r" is ([A-Z0-9-]+)\.", m[0]["content"]) if mm else None
        code = cm.group(1) if cm else None   # (the fake reads the answer from the document, as the model should)
        ans = (("X0X-0000" if wrong else code) if code else ("READY" if "READY" in last else "word " * 300))
        reused = 0 if (noreuse or len(m) == 1) else state["prev"]
        state["prev"] = n + est_tokens(ans)
        with open(elog, "a") as f:
            f.write(f"strata serve: prompt {n} tokens = {reused} reused + {n - reused} read in {max(1, (n - reused) // 3)} ms (1.0 tok/s), "
                    f"{est_tokens(ans)} generated in {max(1, est_tokens(ans) * 20)} ms (50.0 tok/s), drafts accepted 1 of 2, 0 checkpoints, 3 windows, 1.00 drafts per window\n")
        return {"content": ans, "usage": {"prompt_tokens": n, "completion_tokens": est_tokens(ans)}, "finish": "stop", "error": None, "wall_s": 0.1}
    rc = run("http://127.0.0.1:1", os.path.join(d, "long"), "long", "m", elog, 0, post=fake, wait_s=2)
    lj = json.load(open(os.path.join(d, "long", "long.json")))
    check("long: 7 requests, every needle right, the context reused by every follow-up, the read and the decode measured",
          rc == 0 and lj["all_right"] and lj["cache_reused"] and lj["read"]["prompt"] > 180000 and lj["decode"]["tok_s"], lj.get("needles", [])[:1])
    state["prev"] = 0
    open(elog, "w").close()
    run("http://127.0.0.1:1", os.path.join(d, "longw"), "long", "m", elog, 0, post=lambda u, b, t: fake(u, b, t, wrong=True), wait_s=2)
    check("long: a wrong code -> all_right false", not json.load(open(os.path.join(d, "longw", "long.json")))["all_right"])
    state["prev"] = 0
    open(elog, "w").close()
    run("http://127.0.0.1:1", os.path.join(d, "longn"), "long", "m", elog, 0, post=lambda u, b, t: fake(u, b, t, noreuse=True), wait_s=2)
    check("long: the context read again (0 reused) -> cache_reused false", not json.load(open(os.path.join(d, "longn", "long.json")))["cache_reused"])
    open(elog, "w").close()
    rc = run("http://127.0.0.1:1", os.path.join(d, "norm"), "normal", "m", elog, 0, post=fake, wait_s=2)
    sj = json.load(open(os.path.join(d, "norm", "stats.json")))
    check("normal: short decode tok/s and the 4K prompts' read tok/s from the stats lines (2 each), both needles right",
          rc == 0 and sj["short"]["n"] == 2 and sj["p4k"]["n"] == 2 and sj["short"]["tok_s"] and sj["p4k"]["prompt_tok_s"]
          and sj["p4k"]["needles_right"] == 2, sj)
    check("a URL that is not 127.0.0.1 -> refused (exit 2)", run("http://IP-10-REDACTED:8081", os.path.join(d, "x"), "normal", "m", elog, 0, post=fake) == 2)
    print(f"C256 CLIENT SELFTEST {'OK' if not fails else 'FAILED'}: {len(fails)} failure(s)")
    return 1 if fails else 0


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    if argv[:1] == ["selftest"]:
        return selftest(argv[1] if len(argv) > 1 else os.path.join(os.path.dirname(os.path.abspath(__file__)), "scratch", "c256-selftest"))
    import argparse
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("url")
    ap.add_argument("out")
    ap.add_argument("--kind", choices=("normal", "long"), required=True)
    ap.add_argument("--label")
    ap.add_argument("--elog-base", type=int, default=0)
    ap.add_argument("--server-log")
    ap.add_argument("--model", default=os.environ.get("C256_MODEL", "strata-qwen3.8-flash-next-iq3s"))
    a = ap.parse_args(argv)
    elog = os.environ.get("ELOG")
    if not elog:
        print("refused (nothing sent): no ELOG (the engine log) in the environment", flush=True)
        return 2
    return run(a.url, a.out, a.kind, a.model, elog, a.elog_base)


if __name__ == "__main__":
    sys.exit(main())
