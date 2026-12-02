#!/usr/bin/env python3
"""prompt_client.py - the prompt client of THE FINAL SPEED COMPARISON P3 V THE DAILY (work/r26/gate-0217p3f/: the driver
gap-gate0217p3f.sh, the rules gate0217p3f_rules.py). gate 2B's work/r25/gate-0216s2b/prompt_client.py (11-19, reviewed), copied by
work/r26/gate-0217p3f/scratch/make_gate0217p3f.py, its cold / warm / short parts unchanged; ADDED 11-23: the MID-SIZE COLD PROMPT
with the first token's logprobs (--mid, below). NOT RUN against a server - only `selftest` (a fake server) and `plan` ran.
2B's own words: A copy of stage 1's work/r25/gate-0216s1/cold_client.py (itself a copy
of work/r24/gaps/c256_client.py, gap C256), changed: the WARM FOLLOW-UPS (C256's --kind long form: follow-up turns of the same
conversation that must reuse the cached context) after stage 1's cold prompt, and a SHORT-PROMPT set (C256's --kind normal p4k
form: fresh prompts, each its own text, at 300 / 500 / 700 / 900 tokens).

NO PRIVATE DATA: every prompt is generated here by code (C256's numbered filler lines from its fixed word list and a fixed seed,
one "needle" = an access code at 50 % depth, the question after the text). Nothing is read from disk. The same texts for both
arms and every pass (identical work); thinking off, max_tokens 32, a fixed seed per request, the standard sampling (T 1.0 /
top-p 0.95 / top-k 20 / min-p 0.05) in every body. 127.0.0.1 only.

  prompt_client.py URL OUTDIR --size 16k|128k|200k --label L --elog-base N   (a cold start: one fresh test server)
    1. THE COLD PROMPT - stage 1's request, unchanged (the same text, body, seed and record fields; the plan's text sha256 equals
       stage 1's stored results/r25/gate-0216s1/coldplan.json, checked by the rules before the gap);
    2. THE WARM FOLLOW-UPS - four short user turns appended to that conversation (the history = the cold prompt + the model's
       own answer, then each follow-up and its answer, C256's form): f0 "repeat the code" (UNCOUNTED: the first small chunk of
       the process; its first-use cost is reported as INFO), then f1 the note's line number, f2 its colour, f3 its place (the
       three COUNTED follow-ups). Each: TTFT (client clock), its stats line (reused + read = the new tokens, read ms), the
       chat-cache save logged before it (none expected: the same conversation continues), the answer checked, and (review
       11-19, SHOULD 3) THE READ-COUNT RULE: warm = its engine read count <= (its prompt tokens - the previous request's prompt
       tokens) + 64 - the new part (the previous answer + the new message) plus 64 tokens for template / checkpoint
       boundaries (the margin is the coordinator's call); f0 is judged by it too (SHOULD 2), only its time is uncounted.
    Exit 0 = THE COLD REQUEST answered with its stats line and a TTFT (stage 1's rule; the follow-ups are judged by the rules
    from their own records, so a follow-up's failure never voids the cold measurement), 1 = it failed, 2 = refused.
  prompt_client.py URL OUTDIR --mid 24k|32k|45k --label L --elog-base N   (a mid-size cold start: one fresh test server; NEW 11-23)
    Karl's insurance after the v0.2.20 desk check (results/r26/UPSTREAM-0220-DESK-1123.md: upstream's #879 / #6576, non-finite
    logits on 24K-45K prompts): ONE cold prompt of ~24,000 / 32,000 / 45,000 tokens (the cold prompt's form - the same
    generator, its own seed and needle - so every one is past the configs' own 16,384-token prefill chunk), its body = the cold
    body + "logprobs": true, "top_logprobs": 20. THE DETECTOR IS THE ENGINE'S OWN #879 CHECK (review S1, 11-23): the engine
    checks every window's logits, the prompt's last row included, prints "non-finite logits (#879)" and ends the request DONE
    nonfinite, which both servers raise as "the engine's logits became non-finite (#879)" - here the request's error (finite
    false; the driver's nf_TAG reads the engine's line). The LP entries cannot show a NaN: both servers DROP every LP line with a
    non-finite value (LogprobEntries.take). So the entries are checked for what they can show: present, the first entry the
    reply's first token, the entries spelling the reply (a dropped entry - the server's way with a NaN line - is NOT DECIDED,
    named), the first token with its 20 top logprobs, every value a finite number. Its record: the stats line, TTFT, the
    needle, the entries, THE FINITE STATE: true = all of that holds; false = the engine's #879 error, or a value that is not a
    finite number; none = nothing to judge (named). Exit 0 = answered with its stats line, a TTFT and finite true; 1 = not; 2 =
    refused.
  prompt_client.py URL OUTDIR --short --label L --elog-base N                 (a short-prompt start: one fresh test server)
    THE SHORT PROMPTS (chunks under 1,024 tokens: v2's new staged path on P2, MMQ on the daily) - 12 fresh conversations, each
    its own text (no prefix but the chat template's is reused): round 0 (300 / 500 / 700 / 900 tokens: UNCOUNTED warm-up, the
    first use of each size in the process, INFO) then rounds 1 and 2 (the same four sizes, new texts: the 8 COUNTED prompts).
    Each: TTFT, the stats line, THE CHAT-CACHE SAVE logged just before it (the 11-07 amendment, Karl: prompt numbers exclude the
    save - it is recorded here, the rules subtract it), cold = reused <= 64 tokens, the needle answer. Exit 0 = all 12 answered
    with their stats lines and TTFTs, 1 = one failed, 2 = refused.
  Between requests: the request's stats line awaited (up to WAIT_S), then SETTLE_S (0.5 s: confirm_client.py's ENG_SETTLE_S).
  -> OUTDIR/rec.jsonl (one record a request, "class" cold / warm / short / mid), OUTDIR/engine.out (the engine log from --elog-base,
  $ELOG), OUTDIR/server.out (empty: the server log stays with_server's).
  prompt_client.py plan OUT            the plan (the cold texts' sha256 as stage 1's plan, the follow-ups, the short set, the
                                       mid-size set) - CPU
  prompt_client.py selftest DIR        no server (DIR under work/r26/gate-0217p3f/scratch/)
"""
import hashlib
import json
import math
import os
import random
import re
import sys
import time
import urllib.request

STANDARD = {"temperature": 1.0, "top_p": 0.95, "top_k": 20, "min_p": 0.05}
R_PROMPT = re.compile(r"strata serve: prompt (\d+) tokens = (\d+) reused \+ (\d+)(?: of \d+)? read in (\d+) ms \([\d.]+ tok/s\), "
                      r"(\d+) generated in (\d+) ms")
# (work/r22/g17_rules.py PARK_RE, the 11-07 amendment's save line - copied: the engine prints it just before the request's read)
PARK_RE = re.compile(r"chat cache: parked a conversation of (\d+) tokens \((\d+) checkpoints?, (\d+) MiB\) in (\d+) ms")
WORDS = ("the river town kept old maps near a stone bridge where every clerk wrote down the weather the harvest and the "
         "names of ships that came in from the north with salt wool timber and letters for the families who lived along "
         "the quiet harbor road beside the market hall and the long gray wall").split()
COLORS = ("amber", "cobalt", "crimson", "ivory", "jade", "silver", "umber")
THINGS = ("lighthouse", "granary", "ferry", "bell tower", "orchard", "mill", "archive")
# size -> (target tokens, filler lines, seed); stage 1's (C256's haystack ran ~31.05 tokens a line)
SIZES = {"16k": (16000, 515, 7700016), "128k": (128000, 4122, 7700128), "200k": (200000, 6441, 7700200)}
MAX_TOKENS = 32
COLD_MAX_REUSED = 64
SEED = 7700001
# the warm follow-ups (new): (name, question, what the answer is checked against, counted)
WARM_Q = (("f0", "Repeat that access code once more. Reply with the code only.", "code", False),
          ("f1", "On which line of the document is that note? Reply with the line number only.", "line", True),
          ("f2", "Which colour is named in that note? Reply with one word.", "colour", True),
          ("f3", "Which place is named in that note? Reply with the place only.", "place", True))
WARM_SEED = 7700101
WARM_READ_MARGIN = 64     # (review 11-19, SHOULD 3: a follow-up reads at most its new part + 64 tokens; replaces C256's 98 % rule)
# the short prompts (new): target tokens, the rounds (0 = the uncounted warm-up), one seed per prompt, ~31 tokens a line + ~45
SHORT_TARGETS = (300, 500, 700, 900)
SHORT_ROUNDS = (0, 1, 2)
SHORT_SEED = 7700300
SHORT_OVERHEAD = 45       # (the chat template, the question and the "Line NNNNNN." heads, roughly)
WAIT_S = 60.0
SETTLE_S = 0.5            # (work/r23/confirm-0213/confirm_client.py ENG_SETTLE_S)
# (11-23) the mid-size cold prompts: size -> (target tokens, filler lines at ~31.05 tokens a line, seed); every one past the
# configs' 16,384-token prefill chunk; the first token's logprobs (top 20) asked for
MID_SIZES = {"24k": (24000, 773, 7700024), "32k": (32000, 1031, 7700032), "45k": (45000, 1449, 7700045)}
MID_TOP_LOGPROBS = 20
PREFILL_CHUNK = 16384     # (P028x / P3: --prefill auto:16384 - INFO: the chunks a prompt reads in)
NONFINITE_RE = re.compile(r"#879|non-finite|nonfinite", re.I)


def est_tokens(text):
    """C256's rough count of the Qwen tokenizer's pieces (a check of the plan; the engine's stats line is the count)"""
    return len(re.findall(r"\d| (?=\d)|[A-Za-z]+|[^\sA-Za-z\d]|\n", text))


def code_of(rng):
    return f"{rng.choice('BCDFGHJKLMNPQRSTVWXZ')}{rng.randrange(10)}{rng.choice('BCDFGHJKLMNPQRSTVWXZ')}-{rng.randrange(1000, 10000)}"


def haystack(n_lines, seed, depth=0.5):
    """(text, needle): C256's numbered filler lines; the needle at line round(depth x n_lines) (stage 1's, unchanged)"""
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


def colour_thing(nd):
    """the needle's colour and place from its 'the <colour> <place>'"""
    w = nd["what"].split(" ", 2)
    return w[1], w[2]


def warm_ok(kind, text, nd):
    """a follow-up's answer: the code (exactly one, the right one), the line number (exactly one number, = the line), the
    colour (that colour and no other), the place (that place and no other)"""
    t = (text or "").lower()
    if kind == "code":
        return answer_ok(text, nd["code"])
    if kind == "line":
        nums = re.findall(r"\d+", t)
        return len(nums) == 1 and int(nums[0]) == nd["line"]
    c, th = colour_thing(nd)
    if kind == "colour":
        words = re.findall(r"[a-z]+", t)
        return c in words and not any(x in words for x in COLORS if x != c)
    if kind == "place":
        return th in t and not any(x in t for x in THINGS if x != th and x not in th)
    return False


def prompt_of(size):
    _, n, seed = SIZES[size]
    txt, nd = haystack(n, seed)
    q = f"In the document above, what is the access code of {nd['what']}? Reply with the code only."
    return txt + "\n\n" + q, nd


def mid_prompt_of(size):
    """(11-23) the mid-size cold prompt: prompt_of's form on MID_SIZES"""
    _, n, seed = MID_SIZES[size]
    txt, nd = haystack(n, seed)
    q = f"In the document above, what is the access code of {nd['what']}? Reply with the code only."
    return txt + "\n\n" + q, nd


def mid_body(model, size):
    """(11-23) the cold body (stage 1's form) on the mid-size prompt, + the first token's logprobs (top 20)"""
    content, nd = mid_prompt_of(size)
    b = {"model": model, "messages": [{"role": "user", "content": content}], "stream": True,
         "stream_options": {"include_usage": True}, "max_tokens": MAX_TOKENS, "seed": SEED,
         "chat_template_kwargs": {"enable_thinking": False}, "logprobs": True, "top_logprobs": MID_TOP_LOGPROBS}
    b.update(STANDARD)
    return b, nd


def body(model, size):
    """stage 1's cold body, unchanged"""
    content, nd = prompt_of(size)
    b = {"model": model, "messages": [{"role": "user", "content": content}], "stream": True,
         "stream_options": {"include_usage": True}, "max_tokens": MAX_TOKENS, "seed": SEED,
         "chat_template_kwargs": {"enable_thinking": False}}
    b.update(STANDARD)
    return b, nd


def chat_body(model, messages, seed):
    b = {"model": model, "messages": messages, "stream": True, "stream_options": {"include_usage": True},
         "max_tokens": MAX_TOKENS, "seed": seed, "chat_template_kwargs": {"enable_thinking": False}}
    b.update(STANDARD)
    return b


def short_lines(target):
    return max(4, round((target - SHORT_OVERHEAD) / 31.05))


def short_set():
    """[(name, round, target, lines, seed, counted)] in the order sent: round 0 (the warm-up) first, then rounds 1 and 2"""
    out = []
    for r in SHORT_ROUNDS:
        for i, tg in enumerate(SHORT_TARGETS):
            out.append((f"short-{tg}-r{r}", r, tg, short_lines(tg), SHORT_SEED + 10 * r + i, r > 0))
    return out


def short_prompt(lines, seed):
    txt, nd = haystack(lines, seed)
    return txt + f"\n\nIn the document above, what is the access code of {nd['what']}? Reply with the code only.", nd


def plan():
    sizes = {}
    for s, (tgt, n, seed) in SIZES.items():
        content, nd = prompt_of(s)
        sizes[s] = {"target_tokens": tgt, "lines": n, "seed": seed, "est_tokens": est_tokens(content),
                    "text_sha256": hashlib.sha256(content.encode()).hexdigest(), "needle": nd, "max_tokens": MAX_TOKENS}
    short = []
    for name, r, tg, n, seed, counted in short_set():
        content, nd = short_prompt(n, seed)
        short.append({"name": name, "round": r, "target_tokens": tg, "lines": n, "seed": seed, "counted": counted,
                      "est_tokens": est_tokens(content), "text_sha256": hashlib.sha256(content.encode()).hexdigest(),
                      "needle": nd})
    mid = {}
    for s, (tgt, n, seed) in MID_SIZES.items():
        content, nd = mid_prompt_of(s)
        mid[s] = {"target_tokens": tgt, "lines": n, "seed": seed, "est_tokens": est_tokens(content),
                  "text_sha256": hashlib.sha256(content.encode()).hexdigest(), "needle": nd, "max_tokens": MAX_TOKENS,
                  "top_logprobs": MID_TOP_LOGPROBS}
    return {"plan": "r26 P3 speed gate prompts (synthetic haystacks, C256's generator): stage 1's cold prompts, the warm follow-ups, "
                    "the short prompts (gate 2B's) and the mid-size cold prompts with logprobs (11-23)", "fields": dict(STANDARD),
            "thinking": False, "sizes": sizes, "mid": mid, "prefill_chunk": PREFILL_CHUNK,
            "warm": [{"name": n, "question": q, "check": k, "counted": c, "seed": WARM_SEED + i} for i, (n, q, k, c) in enumerate(WARM_Q)],
            "warm_read_margin": WARM_READ_MARGIN, "short": short, "cold_max_reused": COLD_MAX_REUSED, "settle_s": SETTLE_S}


def post_stream(url, b, timeout):
    """stage 1's (the TTFT = the first streamed content)"""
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


def post_stream_lp(url, b, timeout):
    """(11-23) post_stream's form, the logprob entries of every chunk kept (choices[0].logprobs.content) and the data lines that
    could not be read counted (a non-finite number the JSON could not carry would hide there)"""
    req = urllib.request.Request(url.rstrip("/") + "/v1/chat/completions", data=json.dumps(b).encode(),
                                 headers={"Content-Type": "application/json"})
    content, usage, finish, err, t_first, t_event, lps, bad = [], None, None, None, None, None, [], 0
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
                bad += 1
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
                lp = ch.get("logprobs") or {}
                for key in ("content", "reasoning_content"):
                    lps += list(lp.get(key) or [])
                if ch.get("finish_reason"):
                    finish = ch["finish_reason"]
    return {"content": "".join(content), "usage": usage, "finish": finish if not err else "error", "error": err,
            "wall_s": round(time.monotonic() - t0, 3), "ttft_s": round(t_first, 3) if t_first is not None else None,
            "first_event_s": round(t_event, 3) if t_event is not None else None, "logprobs": lps, "bad_lines": bad}


def lp_state(res):
    """(11-23) (finite True / False / None, the first entry, why): True = the first token's entry came with MID_TOP_LOGPROBS
    top logprobs and every logprob of the answer (each token's own and its top K) is a finite number; False = a value that is
    not a finite number, or the request ended with the engine's non-finite error (#879); None = no logprobs came, fewer than K
    top logprobs, or a data line could not be read - nothing to judge (NOT DECIDED by the rules)"""
    err = str(res.get("error") or "")
    if NONFINITE_RE.search(err):
        return False, None, f"the request ended with the engine's non-finite error: {err[:140]}"
    ents = list(res.get("logprobs") or [])
    vals = [x for e in ents for x in [e.get("logprob")] + [a.get("logprob") for a in (e.get("top_logprobs") or [])]]
    bad = [v for v in vals if isinstance(v, bool) or not isinstance(v, (int, float)) or not math.isfinite(v)]
    first = ents[0] if ents else None
    if bad:
        return False, first, f"{len(bad)} logprob value(s) not finite in {len(ents)} entries (the first: {bad[0]!r})"
    if res.get("bad_lines"):
        return None, first, f"{res['bad_lines']} data line(s) could not be read (not judged)"
    if not ents:
        return None, None, "no logprobs in the answer (not judged)"
    content = str(res.get("content") or "")
    spelt = "".join(str(e.get("token") or "") for e in ents)
    if not content or not first.get("token") or spelt != content or not content.startswith(str(first.get("token"))):   # (review S1 b)
        return None, first, (f"the logprob entries do not spell the reply ({len(ents)} entries spell {spelt[:24]!r}, the reply "
                             f"{content[:24]!r}): an entry is missing - the servers drop a non-finite LP line - not judged")
    nt = len(first.get("top_logprobs") or [])
    if nt < MID_TOP_LOGPROBS:
        return None, first, f"the first token's top_logprobs has {nt} entries (want {MID_TOP_LOGPROBS}; not judged)"
    return True, first, (f"the first token {first.get('token')!r}: logprob {first['logprob']:.4f} and its {nt} top logprobs finite; "
                         f"{len(ents)} entries, every value finite")


def eng_requests(elog, base):
    """([requests in order: prompt, reused, read, read_ms, gen, gen_ms, park_ms, park_mib], text): every stats line from
    BASE, each with the chat-cache save logged since the stats line before it (g17's engine_requests form; 0 when none)"""
    try:
        with open(elog, "rb") as f:
            f.seek(base)
            t = f.read().decode("utf-8", "replace")
    except OSError:
        return [], ""
    out, park = [], None
    for line in t.splitlines():
        m = PARK_RE.search(line)
        if m:
            park = (int(m.group(4)), int(m.group(3)))
            continue
        m = R_PROMPT.search(line)
        if m:
            r = dict(zip(("prompt", "reused", "read", "read_ms", "gen", "gen_ms"), map(int, m.groups())))
            r["park_ms"], r["park_mib"] = (park or (0, None))
            out.append(r)
            park = None
    return out, t


def one(url, b, elog, base, post, wait_s, timeout):
    """send one request; wait for its stats line: (res, eng or None)"""
    n0 = len(eng_requests(elog, base)[0])
    try:
        res = post(url, b, timeout)
    except Exception as e:  # noqa: BLE001
        res = {"content": "", "usage": None, "finish": "error", "error": f"{type(e).__name__}", "wall_s": None, "ttft_s": None,
               "first_event_s": None}
    t0 = time.monotonic()
    runs = []
    while time.monotonic() - t0 < wait_s:
        runs = eng_requests(elog, base)[0]
        if len(runs) > n0:
            break
        time.sleep(0.2)
    return res, (runs[n0] if len(runs) > n0 else None)


def stage1_eng(e):
    return {k: e[k] for k in ("prompt", "reused", "read", "read_ms", "gen", "gen_ms")} if e else None


def run_mid(url, out, size, model, elog, base, post, wait_s):
    """(11-23) one mid-size cold prompt with the first token's logprobs: its record (class mid) and rc (0 answered with its stats
    line, a TTFT and finite logprobs; 1 not)"""
    b, nd = mid_body(model, size)
    if any(b.get(k) != v for k, v in STANDARD.items()) or b["chat_template_kwargs"] != {"enable_thinking": False} \
            or b.get("logprobs") is not True or b.get("top_logprobs") != MID_TOP_LOGPROBS:
        print("refused (nothing sent): the body is not the standard sampling with thinking off and the logprobs", flush=True)
        return 2
    res, eng = one(url, b, elog, base, post, wait_s, 1800)
    fin, first, why = lp_state(res)
    rec = {"name": f"mid-{size}", "class": "mid", "size": size, "target_tokens": MID_SIZES[size][0],
           "prompt_tokens": (res.get("usage") or {}).get("prompt_tokens"),
           "completion_tokens": (res.get("usage") or {}).get("completion_tokens"), "finish": res["finish"], "error": res.get("error"),
           "ttft_s": res.get("ttft_s"), "first_event_s": res.get("first_event_s"), "wall_s": res.get("wall_s"), "eng": stage1_eng(eng),
           "prompt_tok_s": round(1000.0 * eng["read"] / eng["read_ms"], 2) if eng and eng.get("read_ms") else None,
           "cold": bool(eng) and eng["reused"] <= COLD_MAX_REUSED,
           "chunks": (-(-eng["read"] // PREFILL_CHUNK)) if eng else None, "needle": nd,
           "answer_ok": answer_ok(res["content"], nd["code"]), "content": res["content"][:80],
           "content_sha": hashlib.sha256(res["content"].encode()).hexdigest()[:16], "park_ms": eng["park_ms"] if eng else None,
           "finite": fin, "finite_why": why, "lp_n": len(res.get("logprobs") or []), "bad_lines": res.get("bad_lines", 0),
           "lp_first": ({"token": first.get("token"), "logprob": first.get("logprob"),
                         "top": [a.get("logprob") for a in (first.get("top_logprobs") or [])]} if first else None)}
    ok = res["finish"] != "error" and eng is not None and rec["ttft_s"] is not None and fin is True
    with open(f"{out}/rec.jsonl", "w") as f:
        f.write(json.dumps(rec) + "\n")
    _, t = eng_requests(elog, base)
    with open(f"{out}/engine.out", "w") as f:
        f.write(t)
    open(f"{out}/server.out", "a").close()
    print(f"  mid-{size}: {rec['prompt_tokens']} prompt / {rec['completion_tokens']} generated, finish {rec['finish']}, TTFT "
          f"{rec['ttft_s']} s" + (f", stats: {eng['reused']} reused + {eng['read']} read in {eng['read_ms']} ms "
          f"({rec['prompt_tok_s']} tok/s, {rec['chunks']} chunk(s) of {PREFILL_CHUNK})" if eng else ", NO stats line")
          + f", answer {'right' if rec['answer_ok'] else 'WRONG'}, logprobs: {'FINITE' if fin else 'NON-FINITE' if fin is False else 'none'} "
          f"({why[:120]})", flush=True)
    print(f"mid client ({size}): {'ok' if ok else 'FAILED'}", flush=True)
    return 0 if ok else 1


def run(url, out, size, model, elog, base, post=post_stream, wait_s=WAIT_S, settle_s=SETTLE_S, short=False, mid=False):
    os.makedirs(out, exist_ok=True)
    if not re.match(r"^http://127\.0\.0\.1:\d+/?$", url):
        print("refused (nothing sent): 127.0.0.1 only", flush=True)
        return 2
    if mid:
        if size not in MID_SIZES:
            print(f"refused (nothing sent): mid size {size} (want one of {', '.join(MID_SIZES)})", flush=True)
            return 2
        return run_mid(url, out, size, model, elog, base, post if post is not post_stream else post_stream_lp, wait_s)
    if not short and size not in SIZES:
        print(f"refused (nothing sent): size {size} (want one of {', '.join(SIZES)}, or --short)", flush=True)
        return 2
    recs = []
    if short:
        rc = 0
        for name, r, tg, n, seed, counted in short_set():
            content, nd = short_prompt(n, seed)
            b = chat_body(model, [{"role": "user", "content": content}], seed)
            if any(b.get(k) != v for k, v in STANDARD.items()) or b["chat_template_kwargs"] != {"enable_thinking": False}:
                print("refused (nothing sent): the body is not the standard sampling with thinking off", flush=True)
                return 2
            res, eng = one(url, b, elog, base, post, wait_s, 600)
            pk = eng["park_ms"] if eng else 0
            rec = {"name": name, "class": "short", "round": r, "target_tokens": tg, "counted": counted,
                   "prompt_tokens": (res.get("usage") or {}).get("prompt_tokens"),
                   "completion_tokens": (res.get("usage") or {}).get("completion_tokens"), "finish": res["finish"],
                   "error": res.get("error"), "ttft_s": res.get("ttft_s"), "first_event_s": res.get("first_event_s"),
                   "wall_s": res.get("wall_s"), "eng": stage1_eng(eng), "park_ms": pk, "park_mib": eng["park_mib"] if eng else None,
                   "ttft_net_s": round(res["ttft_s"] - pk / 1000.0, 4) if res.get("ttft_s") is not None and eng else None,
                   "prompt_tok_s": (round(1000.0 * eng["read"] / (eng["read_ms"] - pk), 2) if eng and eng["read_ms"] > pk else None),
                   "cold": bool(eng) and eng["reused"] <= COLD_MAX_REUSED, "needle": nd,
                   "answer_ok": answer_ok(res["content"], nd["code"]), "content": res["content"][:80],
                   "content_sha": hashlib.sha256(res["content"].encode()).hexdigest()[:16]}
            recs.append(rec)
            ok = res["finish"] != "error" and eng is not None and rec["ttft_s"] is not None
            rc = rc if ok else 1
            print(f"  {name}{'' if counted else ' (warm-up, uncounted)'}: {rec['prompt_tokens']} prompt, finish {rec['finish']}, "
                  f"TTFT {rec['ttft_s']} s" + (f", stats: {eng['reused']} reused + {eng['read']} read in {eng['read_ms']} ms"
                  f" (save before it {pk} ms)" if eng else ", NO stats line")
                  + f", answer {'right' if rec['answer_ok'] else 'WRONG'}", flush=True)
            time.sleep(settle_s)
        with open(f"{out}/rec.jsonl", "w") as f:
            f.write("".join(json.dumps(x) + "\n" for x in recs))
        _, t = eng_requests(elog, base)
        with open(f"{out}/engine.out", "w") as f:
            f.write(t)
        open(f"{out}/server.out", "a").close()
        print(f"short client: {sum(1 for x in recs if x['counted'])} counted + {sum(1 for x in recs if not x['counted'])} warm-up "
              f"prompts, {'ok' if rc == 0 else 'FAILED'}", flush=True)
        return rc
    # 1. the cold prompt: stage 1's request and record
    b, nd = body(model, size)
    if any(b.get(k) != v for k, v in STANDARD.items()) or b["chat_template_kwargs"] != {"enable_thinking": False}:
        print("refused (nothing sent): the body is not the standard sampling with thinking off", flush=True)
        return 2
    res, eng = one(url, b, elog, base, post, wait_s, 1800)
    rec = {"name": f"cold-{size}", "size": size, "target_tokens": SIZES[size][0],
           "prompt_tokens": (res.get("usage") or {}).get("prompt_tokens"),
           "completion_tokens": (res.get("usage") or {}).get("completion_tokens"), "finish": res["finish"], "error": res.get("error"),
           "ttft_s": res.get("ttft_s"), "first_event_s": res.get("first_event_s"), "wall_s": res.get("wall_s"), "eng": stage1_eng(eng),
           "prompt_tok_s": round(1000.0 * eng["read"] / eng["read_ms"], 2) if eng and eng.get("read_ms") else None,
           "cold": bool(eng) and eng["reused"] <= COLD_MAX_REUSED, "needle": nd, "answer_ok": answer_ok(res["content"], nd["code"]),
           "content_sha": hashlib.sha256(res["content"].encode()).hexdigest()[:16],
           "class": "cold", "park_ms": eng["park_ms"] if eng else None}
    recs.append(rec)
    ok = res["finish"] != "error" and eng is not None and rec["ttft_s"] is not None
    print(f"  cold-{size}: {rec['prompt_tokens']} prompt / {rec['completion_tokens']} generated, finish {rec['finish']}, "
          f"TTFT {rec['ttft_s']} s" + (f", stats: {eng['reused']} reused + {eng['read']} read in {eng['read_ms']} ms "
          f"({rec['prompt_tok_s']} tok/s)" if eng else ", NO stats line") + f", answer {'right' if rec['answer_ok'] else 'WRONG'}",
          flush=True)
    # 2. the warm follow-ups (only after an answered cold prompt: otherwise nothing is cached)
    nw = nre = 0
    if ok:
        time.sleep(settle_s)
        hist = list(b["messages"]) + [{"role": "assistant", "content": res["content"]}]
        prev = eng["prompt"]                     # (the previous request's prompt tokens: the read-count rule's base)
        for k, (name, q, kind, counted) in enumerate(WARM_Q):
            msgs = hist + [{"role": "user", "content": q}]
            wb = chat_body(model, msgs, WARM_SEED + k)
            wres, we = one(url, wb, elog, base, post, wait_s, 600)
            pk = we["park_ms"] if we else 0
            bound = we["prompt"] - prev + WARM_READ_MARGIN if we else None   # the new part + 64
            warm = bool(we) and we["read"] <= bound
            w = {"name": f"warm-{size}-{name}", "class": "warm", "size": size, "k": k, "counted": counted, "check": kind,
                 "prompt_tokens": (wres.get("usage") or {}).get("prompt_tokens"),
                 "completion_tokens": (wres.get("usage") or {}).get("completion_tokens"), "finish": wres["finish"],
                 "error": wres.get("error"), "ttft_s": wres.get("ttft_s"), "first_event_s": wres.get("first_event_s"),
                 "wall_s": wres.get("wall_s"), "eng": stage1_eng(we), "park_ms": pk, "prev_prompt": prev, "read_bound": bound,
                 "warm": warm,
                 "new_tokens": we["read"] if we else None,
                 "ttft_net_s": round(wres["ttft_s"] - pk / 1000.0, 4) if wres.get("ttft_s") is not None and we else None,
                 "prompt_tok_s": (round(1000.0 * we["read"] / (we["read_ms"] - pk), 2) if we and we["read_ms"] > pk else None),
                 "answer_ok": warm_ok(kind, wres["content"], nd), "content": wres["content"][:80],
                 "content_sha": hashlib.sha256(wres["content"].encode()).hexdigest()[:16]}
            recs.append(w)
            wok = wres["finish"] != "error" and we is not None and w["ttft_s"] is not None
            nw += wok
            nre += wok and warm
            print(f"  warm-{size}-{name}{'' if counted else ' (uncounted)'}: finish {w['finish']}, TTFT {w['ttft_s']} s"
                  + (f", stats: {we['reused']} reused + {we['read']} read in {we['read_ms']} ms (bound {bound}), "
                     f"{'warm' if warm else 'NOT REUSED'}"
                     if we else ", NO stats line") + f", answer {'right' if w['answer_ok'] else 'WRONG'}", flush=True)
            if not wok:
                break   # (the conversation cannot go on without the answer)
            hist = msgs + [{"role": "assistant", "content": wres["content"]}]
            prev = we["prompt"]
            time.sleep(settle_s)
    with open(f"{out}/rec.jsonl", "w") as f:
        f.write("".join(json.dumps(x) + "\n" for x in recs))
    _, t = eng_requests(elog, base)
    with open(f"{out}/engine.out", "w") as f:
        f.write(t)
    open(f"{out}/server.out", "a").close()
    print(f"cold client ({size}): {'ok' if ok else 'FAILED'}; warm follow-ups: {nw} of {len(WARM_Q)} answered, {nre} on the "
          "cached conversation (judged by the rules, not by this exit code)", flush=True)
    return 0 if ok else 1


# ------------------------------------------------------------------------------------------------ selftest / a fake server
class FakeServer:
    """a fake server for the selftests (this file's and the rules'): answers from the document as the model should, writes
    the stats lines (and a chat-cache save before a new conversation) a real engine would. rate: cold prompt tok/s; warm_ms:
    a follow-up's read ms; short_rate: short prompt tok/s; park_ms: the save before each new conversation after the first;
    ttft_add: seconds added to every TTFT; noreuse: follow-ups read everything again; reread: (extra, which) - the follow-ups
    in WHICH (their numbers 0-3 = f0-f3; None = all) read EXTRA more tokens of the conversation again (a partial re-read;
    10**9 = all of it); wrong: wrong answers; fail_at: the request number (1-based) that errors"""

    def __init__(self, elog, rate=4400.0, warm_ms=40, short_rate=2500.0, park_ms=0, ttft_add=0.0, noreuse=False, wrong=False,
                 fail_at=None, nostats=False, reread=None, lp="ok"):
        self.elog, self.rate, self.warm_ms, self.short_rate, self.park_ms = elog, rate, warm_ms, short_rate, park_ms
        self.ttft_add, self.noreuse, self.wrong, self.fail_at, self.nostats = ttft_add, noreuse, wrong, fail_at, nostats
        self.reread = reread
        self.lp = lp              # (11-23) a body asking for logprobs: ok / nan / inf (a non-finite value: the real servers never send
        # one) / drop (the first token's entry dropped, as the real servers drop a NaN line) / none / short (5 top) / e879
        self.n, self.prev, self.conv = 0, 0, None

    def __call__(self, url, b, timeout):
        self.n += 1
        if self.fail_at == self.n:
            raise ConnectionError("fake: the server went away")
        m = b["messages"]
        doc = m[0]["content"]
        n = sum(est_tokens(x["content"]) for x in m) + 4 * len(m)
        first = doc[:120]
        follow = len(m) > 1
        park = self.park_ms if (not follow and self.conv is not None and first != self.conv) else 0
        self.conv = first
        reused = 0 if (not follow or self.noreuse) else min(self.prev, n - 1)
        fk = (len(m) - 1) // 2 - 1                  # (the follow-up's number: f0 = 0)
        if follow and self.reread and (self.reread[1] is None or fk in self.reread[1]):
            reused = max(0, reused - self.reread[0])
        read = n - reused
        if follow:
            ms = self.warm_ms if read < 1024 else round(1000 * read / self.rate)
        else:
            ms = round(1000 * read / (self.short_rate if read < 1024 else self.rate))
        last = m[-1]["content"]
        nd = None
        mm = re.search(r"access code of (the [a-z]+ [a-z ]+)\? Reply", m[0]["content"])
        if mm:
            cm = re.search(r"Line (\d{6})\. Note for the auditor: the access code of " + re.escape(mm.group(1)) + r" is ([A-Z0-9-]+)\.", doc)
            nd = {"line": int(cm.group(1)), "code": cm.group(2), "what": mm.group(1)}
        if self.wrong:
            ans = "X0X-0000 and 7 and jade lighthouse"
        elif "line number" in last:
            ans = f"{nd['line']:06d}"
        elif "colour" in last:
            ans = nd["what"].split(" ", 2)[1].capitalize()
        elif "place" in last:
            ans = nd["what"].split(" ", 2)[2]
        else:
            ans = nd["code"]
        gen = est_tokens(ans) + 1
        if b.get("logprobs") and self.lp == "e879":   # (the engine's #879: its line, no tokens, the request ends with an error)
            with open(self.elog, "a") as f:
                f.write("strata serve: non-finite logits (#879) in a prompt window at position 24576 (row 3): its tokens are not "
                        "emitted, the request ends (DONE nonfinite) and the next request reads its prompt from token 0\n")
            return {"content": "", "usage": None, "finish": "error", "error": "the engine's logits became non-finite (#879)",
                    "wall_s": 1.0, "ttft_s": None, "first_event_s": 1.0, "logprobs": [], "bad_lines": 0}
        if not self.nostats:
            with open(self.elog, "a") as f:
                if park:
                    f.write(f"strata serve: chat cache: parked a conversation of {self.prev} tokens (1 checkpoints, 43 MiB) in {park} ms\n")
                f.write(f"strata serve: prompt {n} tokens = {reused} reused + {read} read in {ms + park} ms ({1000 * read / max(1, ms + park):.1f} tok/s), "
                        f"{gen} generated in 80 ms (100.0 tok/s), drafts accepted 1 of 2, 0 checkpoints, 3 windows, 1.00 drafts per window\n")
        self.prev = n + gen
        ttft = round((ms + park) / 1000.0 + 0.012 + self.ttft_add, 4)
        res = {"content": ans, "usage": {"prompt_tokens": n, "completion_tokens": gen}, "finish": "stop", "error": None,
               "wall_s": ttft + 0.08, "ttft_s": ttft, "first_event_s": ttft}
        if b.get("logprobs"):
            k = 5 if self.lp == "short" else b.get("top_logprobs", 0)
            v0 = float("nan") if self.lp == "nan" else float("-inf") if self.lp == "inf" else -0.0123
            ents = [{"token": ans[:2], "logprob": v0, "top_logprobs": [{"token": f"t{i}", "logprob": -0.0123 - i} for i in range(k)]},
                    {"token": ans[2:], "logprob": -0.5, "top_logprobs": [{"token": f"u{i}", "logprob": -0.5 - i} for i in range(k)]}]
            res.update(logprobs=[] if self.lp == "none" else ents[1:] if self.lp == "drop" else ents, bad_lines=0)   # (drop: the first
            # token's LP line dropped, as both real servers drop a line holding a NaN - review S1 c)
        return res


def selftest(d):
    os.makedirs(d, exist_ok=True)
    fails = []

    def check(name, ok, info=""):
        print(f"  {'ok  ' if ok else 'FAIL'} {name}" + (f"  [{str(info)[:240]}]" if not ok and info else ""))
        if not ok:
            fails.append(name)
    pl = plan()
    for s, (tgt, _, _) in SIZES.items():
        e = pl["sizes"][s]["est_tokens"]
        check(f"the {s} cold prompt: est. tokens within 10 % of {tgt} ({e})", abs(e / tgt - 1) <= 0.10, e)
    s1p = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", "results", "r25", "gate-0216s1", "coldplan.json")
    if os.path.exists(s1p):
        s1 = json.load(open(s1p))
        check("the cold prompts are stage 1's: each size's text sha256, lines, seed and needle = results/r25/gate-0216s1/coldplan.json",
              all(s1["sizes"][s][k] == pl["sizes"][s][k] for s in SIZES for k in ("text_sha256", "lines", "seed", "needle")))
    for x in pl["short"]:
        check(f"the short prompt {x['name']}: est. tokens within 15 % of {x['target_tokens']} ({x['est_tokens']}), under 1,024",
              abs(x["est_tokens"] / x["target_tokens"] - 1) <= 0.15 and x["est_tokens"] < 1024, x["est_tokens"])
    check("12 short prompts (4 warm-up + 8 counted), every text different, the counted ones rounds 1-2",
          len(pl["short"]) == 12 and len({x["text_sha256"] for x in pl["short"]}) == 12
          and sum(x["counted"] for x in pl["short"]) == 8 and all(x["counted"] == (x["round"] > 0) for x in pl["short"]))
    check("the plans are deterministic", plan() == pl)
    b, nd = body("m", "16k")
    check("every cold body: the standard sampling, a seed, streamed, thinking off, 32 tokens (stage 1's)",
          all(b[k] == v for k, v in STANDARD.items()) and b["seed"] == SEED and b["stream"]
          and b["chat_template_kwargs"] == {"enable_thinking": False} and b["max_tokens"] == 32)
    check("answer checks: the line (000258 / 258 right, two numbers wrong), the colour (one word, no other colour), the place",
          warm_ok("line", "000258", {"line": 258}) and warm_ok("line", "Line 258.", {"line": 258})
          and not warm_ok("line", "258 or 259", {"line": 258})
          and warm_ok("colour", "Amber", {"what": "the amber bell tower"}) and not warm_ok("colour", "amber or jade", {"what": "the amber bell tower"})
          and warm_ok("place", "The bell tower.", {"what": "the amber bell tower"}) and not warm_ok("place", "the mill", {"what": "the amber bell tower"}))
    # the cold start: the cold prompt + the follow-ups on a fake server
    def fresh(name):
        p = os.path.join(d, name + ".log")
        open(p, "w").close()
        return p
    el = fresh("e1")
    rc = run("http://127.0.0.1:1", os.path.join(d, "c16"), "16k", "m", el, 0, post=FakeServer(el), wait_s=2, settle_s=0)
    recs = [json.loads(x) for x in open(os.path.join(d, "c16", "rec.jsonl"))]
    c, w = recs[0], [r for r in recs if r.get("class") == "warm"]
    check("16k: the cold record first (stage 1's fields: prompt tok/s on the engine clock, TTFT, cold, the needle right)",
          rc == 0 and c["class"] == "cold" and c["prompt_tok_s"] and c["ttft_s"] and c["cold"] and c["answer_ok"]
          and set(c["eng"]) == {"prompt", "reused", "read", "read_ms", "gen", "gen_ms"}, c)
    check("16k: 4 follow-ups (f0 uncounted, f1-f3 counted), every one warm (its read <= its new part + 64, the read-count rule), "
          "the bound recorded, the new tokens read, its TTFT, every answer right", len(w) == 4 and [x["counted"] for x in w] == [False, True, True, True]
          and all(x["warm"] and x["new_tokens"] and x["new_tokens"] <= x["read_bound"] < 200 and x["ttft_net_s"] and x["answer_ok"]
                  for x in w), w)
    el = fresh("e2p")
    run("http://127.0.0.1:1", os.path.join(d, "c16p"), "16k", "m", el, 0, post=FakeServer(el, reread=(200, None)), wait_s=2, settle_s=0)
    w = [json.loads(x) for x in open(os.path.join(d, "c16p", "rec.jsonl"))][1:]
    check("16k: a partial re-read of 200 tokens (under the old 98 % rule's 2 % = 320) -> warm false on each (read > bound)",
          len(w) == 4 and not any(x["warm"] for x in w) and all(x["new_tokens"] > x["read_bound"] for x in w)
          and all(x["eng"]["reused"] >= 0.98 * x["prev_prompt"] for x in w), w[:1])
    el = fresh("e2f")
    run("http://127.0.0.1:1", os.path.join(d, "c16f0"), "16k", "m", el, 0, post=FakeServer(el, reread=(10 ** 9, {0})), wait_s=2, settle_s=0)
    w = [json.loads(x) for x in open(os.path.join(d, "c16f0", "rec.jsonl"))][1:]
    check("16k: only f0 reads its conversation again -> f0 warm false, f1-f3 warm", [x["warm"] for x in w] == [False, True, True, True], w)
    el = fresh("e2")
    run("http://127.0.0.1:1", os.path.join(d, "c16n"), "16k", "m", el, 0, post=FakeServer(el, noreuse=True), wait_s=2, settle_s=0)
    w = [json.loads(x) for x in open(os.path.join(d, "c16n", "rec.jsonl"))][1:]
    check("16k: the follow-ups reading everything again -> warm false on each", len(w) == 4 and not any(x["warm"] for x in w), w[:1])
    el = fresh("e3")
    rc = run("http://127.0.0.1:1", os.path.join(d, "c16f"), "16k", "m", el, 0, post=FakeServer(el, fail_at=3), wait_s=1, settle_s=0)
    w = [json.loads(x) for x in open(os.path.join(d, "c16f", "rec.jsonl"))][1:]
    check("16k: the second follow-up fails -> rc 0 (the cold answered: stage 1's rule), the failed follow-up recorded, the rest not sent",
          rc == 0 and len(w) == 2 and w[1]["finish"] == "error", w)
    el = fresh("e4")
    rc = run("http://127.0.0.1:1", os.path.join(d, "c16x"), "16k", "m", el, 0, post=FakeServer(el, nostats=True), wait_s=1, settle_s=0)
    check("no stats line for the cold prompt -> rc 1, no follow-up sent", rc == 1
          and len(open(os.path.join(d, "c16x", "rec.jsonl")).read().splitlines()) == 1)
    # the short start
    el = fresh("e5")
    rc = run("http://127.0.0.1:1", os.path.join(d, "sh"), None, "m", el, 0, post=FakeServer(el, park_ms=7), wait_s=2, settle_s=0, short=True)
    sr = [json.loads(x) for x in open(os.path.join(d, "sh", "rec.jsonl"))]
    check("short: 12 prompts (the 4 warm-up first), each cold, its needle right; the save before each new conversation recorded "
          "(7 ms, none before the first) and taken out of the TTFT and the engine rate", rc == 0 and len(sr) == 12
          and [x["counted"] for x in sr[:4]] == [False] * 4 and all(x["counted"] for x in sr[4:]) and all(x["cold"] and x["answer_ok"] for x in sr)
          and sr[0]["park_ms"] == 0 and all(x["park_ms"] == 7 for x in sr[1:])
          and abs(sr[5]["ttft_net_s"] - (sr[5]["ttft_s"] - 0.007)) < 1e-6
          and abs(sr[5]["prompt_tok_s"] - 1000.0 * sr[5]["eng"]["read"] / (sr[5]["eng"]["read_ms"] - 7)) < 0.01, sr[:2])
    el = fresh("e6")
    rc = run("http://127.0.0.1:1", os.path.join(d, "shf"), None, "m", el, 0, post=FakeServer(el, fail_at=6), wait_s=1, settle_s=0, short=True)
    check("short: one prompt fails -> rc 1 (the start is left out by its rc gate)", rc == 1)
    check("a URL that is not 127.0.0.1 -> refused (exit 2)", run("http://IP-10-REDACTED:8081", os.path.join(d, "x"), "16k", "m", el, 0, post=FakeServer(el)) == 2)
    check("an unknown size -> refused (exit 2)", run("http://127.0.0.1:1", os.path.join(d, "x"), "64k", "m", el, 0, post=FakeServer(el)) == 2)
    # (11-23) the mid-size prompts: the plan, the body, the record and its finite state
    for s, (tgt, _, _) in MID_SIZES.items():
        e = pl["mid"][s]["est_tokens"]
        check(f"the {s} mid-size prompt: est. tokens within 10 % of {tgt} ({e}), past the {PREFILL_CHUNK}-token prefill chunk",
              abs(e / tgt - 1) <= 0.10 and e > PREFILL_CHUNK, e)
    check("the mid-size texts: 3, each its own text, none a cold prompt's",
          len({x["text_sha256"] for x in pl["mid"].values()}) == 3
          and not {x["text_sha256"] for x in pl["mid"].values()} & {x["text_sha256"] for x in pl["sizes"].values()})
    mb, _ = mid_body("m", "32k")
    check("the mid body: the cold body's fields + logprobs true, top_logprobs 20", all(mb[k] == v for k, v in STANDARD.items())
          and mb["seed"] == SEED and mb["stream"] and mb["max_tokens"] == 32 and mb["logprobs"] is True and mb["top_logprobs"] == 20)

    def midrun(name, size="24k", **fs):
        el_ = fresh(name)
        rc_ = run("http://127.0.0.1:1", os.path.join(d, name), size, "m", el_, 0, post=FakeServer(el_, **fs), wait_s=1, settle_s=0, mid=True)
        return rc_, [json.loads(x) for x in open(os.path.join(d, name, "rec.jsonl"))][0]
    rc, r = midrun("m24")
    check("mid 24k: rc 0, one record (class mid), cold, its chunks of 16384 counted, the needle right, finite True with the "
          "first token's 20 top logprobs", rc == 0 and r["class"] == "mid" and r["cold"] and r["chunks"] == 2 and r["answer_ok"]
          and r["finite"] is True and len(r["lp_first"]["top"]) == 20 and r["lp_n"] == 2, r)
    rc, r = midrun("m45", "45k")
    check("mid 45k: 3 chunks of 16384, finite True", rc == 0 and r["chunks"] == 3 and r["finite"] is True, r)
    rcn, rn = midrun("mnan", lp="nan")
    rci, ri = midrun("minf", lp="inf")
    check("mid: a NaN first-token logprob -> finite False, rc 1; -inf -> finite False", rcn == 1 and rn["finite"] is False
          and "not finite" in rn["finite_why"] and rci == 1 and ri["finite"] is False, (rn["finite_why"], ri["finite_why"]))
    rce, re_ = midrun("m879", lp="e879")
    check("mid: the engine's #879 error (no tokens) -> finite False naming it, rc 1", rce == 1 and re_["finite"] is False
          and "#879" in re_["finite_why"], re_)
    rc0, r0 = midrun("mnone", lp="none")
    rcs, rs = midrun("mshort", lp="short")
    check("mid: no logprobs -> finite None (not judged), rc 1; 5 top logprobs instead of 20 -> finite None", rc0 == 1
          and r0["finite"] is None and rcs == 1 and rs["finite"] is None and "want 20" in rs["finite_why"], (r0, rs["finite_why"]))
    rcd, rd = midrun("mdrop", lp="drop")
    check("mid: the first token's entry dropped (the real servers' way with a NaN LP line) -> finite None (NOT DECIDED, named: "
          "the entries do not spell the reply), rc 1 - never finite", rcd == 1 and rd["finite"] is None
          and "do not spell the reply" in rd["finite_why"], rd)
    rcw, rw = midrun("mwrong", wrong=True)
    check("mid: a wrong needle answer -> answer_ok False (the rules judge it), finite still True", rw["answer_ok"] is False
          and rw["finite"] is True, rw)
    check("lp_state: a bad data line -> None; a null logprob -> False; entries that spell another text -> None",
          lp_state({"logprobs": [{"logprob": -1, "top_logprobs": []}], "bad_lines": 1})[0] is None
          and lp_state({"logprobs": [{"logprob": None, "top_logprobs": []}]})[0] is False
          and lp_state({"content": "A1B-2345", "logprobs": [{"token": "1B-2345", "logprob": -0.1,
                        "top_logprobs": [{"logprob": -0.1}] * 20}]})[0] is None)
    check("mid: an unknown mid size -> refused (exit 2)", run("http://127.0.0.1:1", os.path.join(d, "x"), "64k", "m", el, 0,
          post=FakeServer(el), mid=True) == 2)
    print(f"PROMPT CLIENT SELFTEST {'OK' if not fails else 'FAILED'}: {len(fails)} failure(s)")
    return 1 if fails else 0


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    if argv[:1] == ["selftest"]:
        return selftest(argv[1] if len(argv) > 1 else os.path.join(os.path.dirname(os.path.abspath(__file__)), "scratch", "client-selftest"))
    if argv[:1] == ["plan"]:
        p = plan()
        with open(argv[1], "w") as f:
            json.dump(p, f, indent=1)
        print("PROMPT PLAN OK: " + "; ".join(f"{s} {x['lines']} lines, est. {x['est_tokens']} tokens, text {x['text_sha256'][:12]}"
                                            for s, x in p["sizes"].items())
              + f"; {len(p['warm'])} follow-ups ({sum(x['counted'] for x in p['warm'])} counted); {len(p['short'])} short prompts "
              f"({sum(x['counted'] for x in p['short'])} counted) est. {min(x['est_tokens'] for x in p['short'])}-"
              f"{max(x['est_tokens'] for x in p['short'])} tokens; mid-size " + ", ".join(
                  f"{s} {x['lines']} lines, est. {x['est_tokens']} tokens" for s, x in p["mid"].items()))
        return 0
    import argparse
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("url")
    ap.add_argument("out")
    g = ap.add_mutually_exclusive_group(required=True)
    g.add_argument("--size")
    g.add_argument("--short", action="store_true")
    g.add_argument("--mid")
    ap.add_argument("--label")
    ap.add_argument("--elog-base", type=int, default=0)
    ap.add_argument("--model", default=os.environ.get("COLD_MODEL", "strata-qwen3.8-flash-next-iq3s"))
    a = ap.parse_args(argv)
    elog = os.environ.get("ELOG")
    if not elog:
        print("refused (nothing sent): no ELOG (the engine log) in the environment", flush=True)
        return 2
    if a.mid:
        return run(a.url, a.out, a.mid, a.model, elog, a.elog_base, mid=True)
    return run(a.url, a.out, a.size, a.model, elog, a.elog_base, short=a.short)


if __name__ == "__main__":
    sys.exit(main())
