#!/usr/bin/env python3
"""cold_client.py URL OUTDIR --size 16k|128k|200k --label L --elog-base N - the cold-prompt client of THE v0.2.15 PORT'S
STAGE-1 GATE (Karl 11-18 item 4: upstream's own prompt kernels against our PREFILL_V2 path, "prompt time at 16K / 128K /
200K"). Written 2026-11-18 at the desk, NOT RUN against a server - only `selftest` (a fake server) and `plan` ran. A copy
of work/r24/gaps/c256_client.py (gap C256, Karl 11-14), changed: ONE cold prompt per start (a fresh test server each,
so nothing is cached and no earlier conversation is parked), three sizes, the time to the first token measured.

NO PRIVATE DATA: every prompt is generated here by code - C256's numbered filler lines from its fixed word list and a fixed
seed per size, with one "needle" (an access code) at 50 % depth and the question after the text. Nothing is read from
disk. The same text for both arms and every pass of a size (identical work); thinking off, max_tokens 32, a fixed seed,
the standard sampling (T 1.0 / top-p 0.95 / top-k 20 / min-p 0.05) in the body. 127.0.0.1 only.

Per request -> OUTDIR/rec.jsonl (one record): size, target tokens, prompt / completion tokens (usage), the engine's stats
line (prompt, reused, read, read ms -> prompt tok/s on the engine clock), ttft_s (the client clock: from the request to the
first streamed content), wall_s, finish, the needle answer right or not, content sha, cold (reused <= 64 tokens);
OUTDIR/engine.out = the engine log from --elog-base ($ELOG); OUTDIR/server.out (empty: the server log stays with_server's).
Exit 0 the request answered with its stats line, 1 it failed (an error / no stats line), 2 refused (nothing sent).
  cold_client.py plan OUT            the three prompts' plan (lines, estimated tokens, the text's sha256, the needle) - CPU
  cold_client.py selftest DIR        no server (DIR under work/r25/gate-0215s1/scratch/)
"""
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
# size -> (target tokens, filler lines, seed); C256's haystack ran ~31.05 tokens a line (6500 lines = 201,853 tokens)
SIZES = {"16k": (16000, 515, 7700016), "128k": (128000, 4122, 7700128), "200k": (200000, 6441, 7700200)}
MAX_TOKENS = 32
COLD_MAX_REUSED = 64
SEED = 7700001


def est_tokens(text):
    """C256's rough count of the Qwen tokenizer's pieces (a check of the plan; the engine's stats line is the count)"""
    return len(re.findall(r"\d| (?=\d)|[A-Za-z]+|[^\sA-Za-z\d]|\n", text))


def code_of(rng):
    return f"{rng.choice('BCDFGHJKLMNPQRSTVWXZ')}{rng.randrange(10)}{rng.choice('BCDFGHJKLMNPQRSTVWXZ')}-{rng.randrange(1000, 10000)}"


def haystack(n_lines, seed, depth=0.5):
    """(text, needle): C256's numbered filler lines; the needle at line round(depth x n_lines)"""
    rng = random.Random(seed)
    at = max(1, min(n_lines - 2, round(depth * n_lines)))
    lines, needle = [], None
    for i in range(n_lines):
        if i == at:
            c, t = rng.choice(COLORS), rng.choice(THINGS)
            code = code_of(rng)
            needle = {"depth": depth, "line": i, "what": f"the {c} {t}", "code": code}
            lines.append(f"Line {i:06d}. Note for the auditor: the access code of the {c} {t} is {code}.")
        else:
            k = rng.randrange(18, 23)
            lines.append(f"Line {i:06d}. " + " ".join(rng.choice(WORDS) for _ in range(k)).capitalize() + ".")
    return "\n".join(lines), needle


CODE_RE = re.compile(r"[A-Z]\d[A-Z]-\d{4}")


def answer_ok(text, code):
    found = CODE_RE.findall((text or "").upper())
    return len(found) == 1 and found[0] == code.upper()


def prompt_of(size):
    _, n, seed = SIZES[size]
    txt, nd = haystack(n, seed)
    q = f"In the document above, what is the access code of {nd['what']}? Reply with the code only."
    return txt + "\n\n" + q, nd


def body(model, size):
    content, nd = prompt_of(size)
    b = {"model": model, "messages": [{"role": "user", "content": content}], "stream": True,
         "stream_options": {"include_usage": True}, "max_tokens": MAX_TOKENS, "seed": SEED,
         "chat_template_kwargs": {"enable_thinking": False}}
    b.update(STANDARD)
    return b, nd


def plan():
    out = {}
    for s, (tgt, n, seed) in SIZES.items():
        content, nd = prompt_of(s)
        out[s] = {"target_tokens": tgt, "lines": n, "seed": seed, "est_tokens": est_tokens(content),
                  "text_sha256": hashlib.sha256(content.encode()).hexdigest(), "needle": nd, "max_tokens": MAX_TOKENS}
    return {"plan": "r25 stage-1 cold prompts (synthetic haystacks, C256's generator)", "fields": dict(STANDARD),
            "thinking": False, "sizes": out}


def post_stream(url, b, timeout):
    req = urllib.request.Request(url.rstrip("/") + "/v1/chat/completions", data=json.dumps(b).encode(),
                                 headers={"Content-Type": "application/json"})
    content, usage, finish, err, t_first, t_event = [], None, None, None, None, None
    t0 = time.monotonic()
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        for raw in resp:
            line = raw.decode("utf-8", "replace").strip()
            if not line.startswith("data:"):
                continue
            data = line[5:].strip()
            if t_event is None:
                t_event = time.monotonic() - t0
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
                if d.get("content") or d.get("reasoning_content"):
                    if t_first is None:
                        t_first = time.monotonic() - t0
                    content.append(d.get("content") or "")
                if ch.get("finish_reason"):
                    finish = ch["finish_reason"]
    return {"content": "".join(content), "usage": usage, "finish": finish if not err else "error", "error": err,
            "wall_s": round(time.monotonic() - t0, 3), "ttft_s": round(t_first, 3) if t_first is not None else None,
            "first_event_s": round(t_event, 3) if t_event is not None else None}


def log_runs(elog, base):
    try:
        with open(elog, "rb") as f:
            f.seek(base)
            t = f.read().decode("utf-8", "replace")
    except OSError:
        return [], ""
    runs = [dict(zip(("prompt", "reused", "read", "read_ms", "gen", "gen_ms"), map(int, m.groups()))) for m in R_PROMPT.finditer(t)]
    return runs, t


def run(url, out, size, model, elog, base, post=post_stream, wait_s=60.0):
    os.makedirs(out, exist_ok=True)
    if not re.match(r"^http://127\.0\.0\.1:\d+/?$", url):
        print("refused (nothing sent): 127.0.0.1 only", flush=True)
        return 2
    if size not in SIZES:
        print(f"refused (nothing sent): size {size} (want one of {', '.join(SIZES)})", flush=True)
        return 2
    b, nd = body(model, size)
    if any(b.get(k) != v for k, v in STANDARD.items()) or b["chat_template_kwargs"] != {"enable_thinking": False}:
        print("refused (nothing sent): the body is not the standard sampling with thinking off", flush=True)
        return 2
    n0 = len(log_runs(elog, base)[0])
    try:
        res = post(url, b, 1800)
    except Exception as e:  # noqa: BLE001
        res = {"content": "", "usage": None, "finish": "error", "error": f"{type(e).__name__}", "wall_s": None, "ttft_s": None,
               "first_event_s": None}
    t0 = time.monotonic()
    runs = []
    while time.monotonic() - t0 < wait_s:
        runs = log_runs(elog, base)[0]
        if len(runs) > n0:
            break
        time.sleep(0.5)
    eng = runs[n0] if len(runs) > n0 else None
    rec = {"name": f"cold-{size}", "size": size, "target_tokens": SIZES[size][0],
           "prompt_tokens": (res.get("usage") or {}).get("prompt_tokens"),
           "completion_tokens": (res.get("usage") or {}).get("completion_tokens"), "finish": res["finish"], "error": res.get("error"),
           "ttft_s": res.get("ttft_s"), "first_event_s": res.get("first_event_s"), "wall_s": res.get("wall_s"), "eng": eng,
           "prompt_tok_s": round(1000.0 * eng["read"] / eng["read_ms"], 2) if eng and eng.get("read_ms") else None,
           "cold": bool(eng) and eng["reused"] <= COLD_MAX_REUSED, "needle": nd, "answer_ok": answer_ok(res["content"], nd["code"]),
           "content_sha": hashlib.sha256(res["content"].encode()).hexdigest()[:16]}
    with open(f"{out}/rec.jsonl", "w") as f:
        f.write(json.dumps(rec) + "\n")
    _, t = log_runs(elog, base)
    with open(f"{out}/engine.out", "w") as f:
        f.write(t)
    open(f"{out}/server.out", "a").close()
    ok = res["finish"] != "error" and eng is not None and rec["ttft_s"] is not None
    print(f"  cold-{size}: {rec['prompt_tokens']} prompt / {rec['completion_tokens']} generated, finish {rec['finish']}, "
          f"TTFT {rec['ttft_s']} s" + (f", stats: {eng['reused']} reused + {eng['read']} read in {eng['read_ms']} ms "
          f"({rec['prompt_tok_s']} tok/s)" if eng else ", NO stats line") + f", answer {'right' if rec['answer_ok'] else 'WRONG'}",
          flush=True)
    print(f"cold client ({size}): {'ok' if ok else 'FAILED'}", flush=True)
    return 0 if ok else 1


def selftest(d):
    os.makedirs(d, exist_ok=True)
    fails = []

    def check(name, ok, info=""):
        print(f"  {'ok  ' if ok else 'FAIL'} {name}" + (f"  [{str(info)[:200]}]" if not ok and info else ""))
        if not ok:
            fails.append(name)
    pl = plan()
    for s, (tgt, _, _) in SIZES.items():
        e = pl["sizes"][s]["est_tokens"]
        check(f"the {s} prompt: est. tokens within 10 % of {tgt} ({e})", abs(e / tgt - 1) <= 0.10, e)
    check("the plans are deterministic and the three texts differ", plan() == pl
          and len({x["text_sha256"] for x in pl["sizes"].values()}) == 3)
    b, nd = body("m", "16k")
    check("every body: the standard sampling, a seed, streamed, thinking off, 32 tokens",
          all(b[k] == v for k, v in STANDARD.items()) and b["seed"] == SEED and b["stream"]
          and b["chat_template_kwargs"] == {"enable_thinking": False} and b["max_tokens"] == 32)
    check("the needle is in the text exactly once", prompt_of("128k")[0].count(prompt_of("128k")[1]["code"]) == 1)
    elog = os.path.join(d, "engine.log")
    open(elog, "w").close()

    def fake(url, b, timeout, wrong=False, reused=0, stats=True):
        m = b["messages"]
        n = est_tokens(m[0]["content"])
        mm = re.search(r"access code of (the [a-z]+ [a-z ]+)\?", m[-1]["content"])
        cm = re.search(r"the access code of " + re.escape(mm.group(1)) + r" is ([A-Z0-9-]+)\.", m[0]["content"])
        ans = "X0X-0000" if wrong else cm.group(1)
        if stats:
            with open(elog, "a") as f:
                f.write(f"strata serve: prompt {n} tokens = {reused} reused + {n - reused} read in {max(1, n // 4)} ms (4000.0 tok/s), "
                        f"8 generated in 80 ms (100.0 tok/s), drafts accepted 1 of 2, 0 checkpoints, 3 windows, 1.00 drafts per window\n")
        return {"content": ans, "usage": {"prompt_tokens": n, "completion_tokens": 8}, "finish": "stop", "error": None,
                "wall_s": 1.0, "ttft_s": 0.9, "first_event_s": 0.1}
    rc = run("http://127.0.0.1:1", os.path.join(d, "a"), "16k", "m", elog, 0, post=fake, wait_s=2)
    r = json.loads(open(os.path.join(d, "a", "rec.jsonl")).read())
    check("16k: answered, the stats line read (prompt tok/s on the engine clock), TTFT kept, the needle right, cold",
          rc == 0 and r["prompt_tok_s"] and r["ttft_s"] == 0.9 and r["answer_ok"] and r["cold"], r)
    open(elog, "w").close()
    rc = run("http://127.0.0.1:1", os.path.join(d, "b"), "16k", "m", elog, 0, post=lambda u, b, t: fake(u, b, t, wrong=True, reused=500), wait_s=2)
    r = json.loads(open(os.path.join(d, "b", "rec.jsonl")).read())
    check("a wrong code -> answer_ok false; 500 tokens reused -> cold false (rc 0: the request was answered)",
          rc == 0 and not r["answer_ok"] and not r["cold"], r)
    open(elog, "w").close()
    rc = run("http://127.0.0.1:1", os.path.join(d, "c"), "16k", "m", elog, 0, post=lambda u, b, t: fake(u, b, t, stats=False), wait_s=1)
    check("no stats line -> rc 1", rc == 1)
    check("a URL that is not 127.0.0.1 -> refused (exit 2)", run("http://IP-10-REDACTED:8081", os.path.join(d, "x"), "16k", "m", elog, 0, post=fake) == 2)
    check("an unknown size -> refused (exit 2)", run("http://127.0.0.1:1", os.path.join(d, "x"), "64k", "m", elog, 0, post=fake) == 2)
    print(f"COLD CLIENT SELFTEST {'OK' if not fails else 'FAILED'}: {len(fails)} failure(s)")
    return 1 if fails else 0


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    if argv[:1] == ["selftest"]:
        return selftest(argv[1] if len(argv) > 1 else os.path.join(os.path.dirname(os.path.abspath(__file__)), "scratch", "cold-selftest"))
    if argv[:1] == ["plan"]:
        p = plan()
        with open(argv[1], "w") as f:
            json.dump(p, f, indent=1)
        print("COLD PLAN OK: " + "; ".join(f"{s} {x['lines']} lines, est. {x['est_tokens']} tokens, text {x['text_sha256'][:12]}"
                                          for s, x in p["sizes"].items()))
        return 0
    import argparse
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("url")
    ap.add_argument("out")
    ap.add_argument("--size", required=True)
    ap.add_argument("--label")
    ap.add_argument("--elog-base", type=int, default=0)
    ap.add_argument("--model", default=os.environ.get("COLD_MODEL", "strata-qwen3.8-flash-next-iq3s"))
    a = ap.parse_args(argv)
    elog = os.environ.get("ELOG")
    if not elog:
        print("refused (nothing sent): no ELOG (the engine log) in the environment", flush=True)
        return 2
    return run(a.url, a.out, a.size, a.model, elog, a.elog_base)


if __name__ == "__main__":
    sys.exit(main())
