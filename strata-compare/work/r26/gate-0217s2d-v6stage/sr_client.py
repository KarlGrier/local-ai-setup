#!/usr/bin/env python3
"""sr_client.py - the follow-up client of GATE 2D-v17-6 (--short-read; work/r26/gate-0217s2d-v6stage/gap-gate0217s2d.sh v6, the rules
gate0217s2d_rules.py). Written 2026-11-20 at the desk, NOT RUN against a server - only `selftest` (a fake server), `plan` and
`tokcheck` (the port tree's reference tokenizer, CPU only) ran. Karl 11-20: "--short-read: yes, price it as the sixth 2D part.
If it's the '2.3x short prompts' item from the release notes, it matters for agent turns that add only a few tokens: measure
time to first token on short follow-ups (8-512 new tokens) at a long cached context, plus exactness."

WHAT --short-read DECIDES (engine/src/program/generate.cpp, read 11-20 in strata-r26p0217): a request's fresh tokens are read in
PARTS cut at the last <|im_start|> (turn_at: the conversation so far, a checkpoint there, then the new turn's header) and at the
last token (read by the first decode window); a part of at most --short-read tokens goes through the decode (verify) windows,
a longer one is read batched (windows_ok(a, b): b - a > short_read -> batched). P2 pins 64; v0.2.17's default on a 12.0 card
with every layer fused-only and the staged entry on is 16 (staged_fo_rule.hpp kSm120ShortRead).

THE FOLLOW-UP (designed here so that the part --short-read decides on is EXACTLY L tokens and the same work on both arms, and so
that no row's context holds another row's tokens): the cold prompt of gate 2B / stage 1 (the same text, body, seed and record;
16k or 128k), then follow-ups that each BRANCH FROM THAT CACHED CONTEXT: messages = [the cold user message, one new user
message]. The cold request's own turn checkpoint sits at its last <|im_start|> (its prompt - the 7-token assistant header), so
each follow-up reuses exactly that (reused = P0 - 7) and reads
    [<|im_start|> user \\n  MSG  <|im_end|> \\n]   = L tokens: the part --short-read decides on (MSG = L - 5 tokens)
    [<|im_start|> assistant \\n <think> \\n\\n </think>] = 6 tokens: through the windows on both arms (<= 16)
    [\\n\\n]                                           = the last token: the first decode window
  -> the engine's stats line: prompt P0 + L tokens = P0 - 7 reused + L + 7 read (`on_plan`, checked on every record).
  L = 8, 16 (windows on both arms), 24, 32, 48, 64 (windows on P2, batched on PR: where it acts), 128, 512 (batched on both).
  MSG: L 8 "Code again."; L 16 the code question alone; L >= 24 "Ref <digits>. <question>" (a digit is one token: the qwen35
  pre-tokenizer splits \\p{N} one by one), the question cycling code / colour / place (the needle's, 2B's answer checks).
  `tokcheck` counts every planned part with the reference tokenizer of the port's tree (terminal/tools/strata_tokenizer.py and
  the pack's tokenizer files - the server's own tokenizer, CPU only); the rules run it before the gap (srplan).
ROUNDS: round 0 (the 8 lengths ascending: UNCOUNTED, each length's first use in the process, INFO), round 1 (descending) and
round 2 (ascending): the COUNTED rows. Each a fresh message (its own digits / question), its own seed. EVERY follow-up asks
"logprobs": true, "top_logprobs": 20 (the engine's LP line after each token: the chosen token's logprob and the top 20, printed
to 6 decimals - generate.cpp emit_lp_line); the record keeps the first entry whole (lp_first), its fingerprint fp1 and the whole
reply's fpn. NO PRIVATE DATA: every text is made here by code (prompt_client.py's generator). The standard sampling (T 1.0 /
top-p 0.95 / top-k 20 / min-p 0.05) with a fixed seed per request, thinking off, max_tokens 32 (2B's). 127.0.0.1 only.

  sr_client.py URL OUTDIR --size 16k|128k --label L --elog-base N   (one start: one fresh test server)
    Exit 0 = the cold request answered with its stats line and a TTFT (stage 1's rule; the follow-ups are judged by the rules
    from their records), 1 = it failed, 2 = refused.
  -> OUTDIR/rec.jsonl (the cold record, class cold, then one record a follow-up, class sr), OUTDIR/engine.out (the engine log
  from --elog-base, $ELOG), OUTDIR/server.out (empty).
  sr_client.py plan OUT          the plan (the cold texts' sha256 = stage 1's, the follow-ups) - CPU
  sr_client.py tokcheck          the plan's parts counted by the reference tokenizer (CPU, a few seconds)
  sr_client.py selftest DIR      no server
"""
import hashlib
import importlib.util
import json
import os
import random
import re
import sys
import time
import urllib.request
from pathlib import Path

HERE = Path(os.path.dirname(os.path.abspath(__file__)))
PC_PATH = HERE / "prompt_client.py"          # (the gate's copy of 2B's reviewed client: its generator, body, stats parser)
WS = Path("/home/USER/ai-speed-testing/strata-compare")
TOK_PY = WS / "strata-r26p0217/terminal/tools/strata_tokenizer.py"
TOK_DIR = WS / "bringup/out/r20a/pack/tokenizer"   # (P2's "tokenizer": the pack's, the server's own)
SR_SIZES = ("16k", "128k")
LENGTHS = (8, 16, 24, 32, 48, 64, 128, 512)
ROUNDS = (0, 1, 2)
TURN_WRAP = 5             # <|im_start|> user \n ... <|im_end|> \n
HEADER = 7                # <|im_start|> assistant \n <think> \n\n </think> \n\n
REF_WRAP = 3              # "Ref", " ", "." around the digits
TOP_LP = 20
SR_SEED = 7700600
KINDS = ("code", "colour", "place")
Q8 = "Code again."
Q = {"code": "Repeat the access code. Reply with the code only.",
     "colour": "Which colour is named in that note? Reply with one word.",
     "place": "Which place is named in that note? Reply with the place only."}
QT_LEAD = {"code": 11, "colour": 13, "place": 14}   # " " + Q[kind] in tokens (the reference tokenizer, scratch/v6/calib.log 11-20)
QT_16 = 11                                          # Q["code"] alone (L 16: 16 - 5 = 11)
QT_8 = 3                                            # Q8 (L 8: 8 - 5 = 3)
_pc = None


def pc():
    global _pc
    if _pc is None:
        s = importlib.util.spec_from_file_location("prompt_client_for_sr", PC_PATH)
        m = importlib.util.module_from_spec(s)
        s.loader.exec_module(m)
        _pc = m
    return _pc


def sha16(s):
    return hashlib.sha256(s.encode()).hexdigest()[:16]


def follow_set():
    """[{name, L, round, counted, kind, msg, seed}] in the order sent: round 0 ascending, 1 descending, 2 ascending"""
    out = []
    for r in ROUNDS:
        order = LENGTHS if r % 2 == 0 else tuple(reversed(LENGTHS))
        for L in order:
            idx = LENGTHS.index(L)
            seed = SR_SEED + 100 * r + L
            if L == 8:
                kind, msg = "code", Q8
            elif L == 16:
                kind, msg = "code", Q["code"]
            else:
                kind = KINDS[(idx + r) % 3]
                n = L - TURN_WRAP - REF_WRAP - QT_LEAD[kind]
                rng = random.Random(seed)
                msg = f"Ref {''.join(str(rng.randrange(10)) for _ in range(n))}. {Q[kind]}"
            out.append({"name": f"L{L}-r{r}", "L": L, "round": r, "counted": r > 0, "kind": kind, "msg": msg, "seed": seed})
    return out


def plan():
    P = pc().plan()
    return {"plan": "r26 gate 2D-v17-6 follow-ups (--short-read): stage 1's cold prompts at 16k / 128k, then follow-ups that "
                    "branch from the cached context, each a user turn of L tokens", "fields": dict(pc().STANDARD),
            "thinking": False, "max_tokens": pc().MAX_TOKENS, "top_logprobs": TOP_LP, "turn_wrap": TURN_WRAP, "header": HEADER,
            "sizes": {s: P["sizes"][s] for s in SR_SIZES}, "lengths": list(LENGTHS), "rounds": list(ROUNDS),
            "follow": [dict(x, msg_sha=sha16(x["msg"]), msg_tokens=x["L"] - TURN_WRAP) for x in follow_set()]}


def load_tok():
    """the port tree's reference tokenizer with the pack's files, built as serve/server.py builds it (CPU only)"""
    s = importlib.util.spec_from_file_location("strata_tokenizer_sr", TOK_PY)
    m = importlib.util.module_from_spec(s)
    s.loader.exec_module(m)
    vocab = json.loads((TOK_DIR / "vocab.json").read_text(encoding="utf-8"))
    tokens = [None] * len(vocab)
    for t, i in vocab.items():
        tokens[i] = t
    merges = (TOK_DIR / "merges.txt").read_text(encoding="utf-8").split("\n")
    types = json.loads((TOK_DIR / "token_type.json").read_text())
    tcfg = json.loads((TOK_DIR / "tokenizer.json").read_text(encoding="utf-8"))
    return m.Tokenizer(tokens, merges, types, tcfg.get("pre") or "qwen35", tcfg.get("special_ids") or None)


def tok_problems(tok):
    """every planned part = L tokens, the header = 7, the question counts = QT_*: [problems]"""
    n = lambda s: len(tok.encode(s, parse_special=True))   # noqa: E731
    bad = []
    h = n("<|im_start|>assistant\n<think>\n\n</think>\n\n")
    if h != HEADER:
        bad.append(f"the assistant header is {h} tokens (want {HEADER})")
    if n("<|im_start|>user\n" + "<|im_end|>\n") != TURN_WRAP:
        bad.append(f"the user turn's wrapper is {n('<|im_start|>user\n<|im_end|>\n')} tokens (want {TURN_WRAP})")
    for k, v in QT_LEAD.items():
        if n(" " + Q[k]) != v:
            bad.append(f"' ' + the {k} question is {n(' ' + Q[k])} tokens (QT_LEAD {v})")
    for x in follow_set():
        got = n("<|im_start|>user\n" + x["msg"] + "<|im_end|>\n")
        if got != x["L"]:
            bad.append(f"{x['name']}: the user turn is {got} tokens (want {x['L']})")
    return bad


def post_lp(url, b, timeout):
    """prompt_client.py's post_stream (the TTFT = the first streamed content), and the reply's logprobs entries"""
    req = urllib.request.Request(url.rstrip("/") + "/v1/chat/completions", data=json.dumps(b).encode(),
                                 headers={"Content-Type": "application/json"})
    content, usage, finish, err, t_first, t_event, lps = [], None, None, None, None, None, []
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
                lp = ch.get("logprobs") or {}
                lps += [e for e in (lp.get("content") or []) if isinstance(e, dict)]
                if ch.get("finish_reason"):
                    finish = ch["finish_reason"]
    return {"content": "".join(content), "usage": usage, "finish": finish if not err else "error", "error": err,
            "wall_s": round(time.monotonic() - t0, 3), "ttft_s": round(t_first, 3) if t_first is not None else None,
            "first_event_s": round(t_event, 3) if t_event is not None else None, "logprobs": lps}


def fp(entries):
    """the fingerprint of logprobs entries: each one's token bytes, its logprob and its top list (bytes, logprob) - as the
    server returned them (the engine's 6 decimals)"""
    k = [[e.get("bytes"), e.get("logprob"), [[a.get("bytes"), a.get("logprob")] for a in (e.get("top_logprobs") or [])]]
         for e in entries]
    return hashlib.sha256(json.dumps(k, separators=(",", ":")).encode()).hexdigest()[:24]


def follow_body(model, cold_msgs, x):
    b = {"model": model, "messages": list(cold_msgs) + [{"role": "user", "content": x["msg"]}], "stream": True,
         "stream_options": {"include_usage": True}, "max_tokens": pc().MAX_TOKENS, "seed": x["seed"],
         "chat_template_kwargs": {"enable_thinking": False}, "logprobs": True, "top_logprobs": TOP_LP}
    b.update(pc().STANDARD)
    return b


def run(url, out, size, model, elog, base, post=None, wait_s=None, settle_s=None):
    C = pc()
    post = post or post_lp
    wait_s = C.WAIT_S if wait_s is None else wait_s
    settle_s = C.SETTLE_S if settle_s is None else settle_s
    os.makedirs(out, exist_ok=True)
    if not re.match(r"^http://127\.0\.0\.1:\d+/?$", url):
        print("refused (nothing sent): 127.0.0.1 only", flush=True)
        return 2
    if size not in SR_SIZES:
        print(f"refused (nothing sent): size {size} (want one of {', '.join(SR_SIZES)})", flush=True)
        return 2
    b, nd = C.body(model, size)
    fl = follow_set()
    for x in [b] + [follow_body(model, b["messages"], y) for y in fl]:
        if any(x.get(k) != v for k, v in C.STANDARD.items()) or x["chat_template_kwargs"] != {"enable_thinking": False}:
            print("refused (nothing sent): a body is not the standard sampling with thinking off", flush=True)
            return 2
    recs = []
    # 1. the cold prompt: stage 1's request and record (prompt_client.py's form)
    res, eng = C.one(url, b, elog, base, post, wait_s, 1800)
    rec = {"name": f"cold-{size}", "size": size, "target_tokens": C.SIZES[size][0],
           "prompt_tokens": (res.get("usage") or {}).get("prompt_tokens"),
           "completion_tokens": (res.get("usage") or {}).get("completion_tokens"), "finish": res["finish"], "error": res.get("error"),
           "ttft_s": res.get("ttft_s"), "first_event_s": res.get("first_event_s"), "wall_s": res.get("wall_s"), "eng": C.stage1_eng(eng),
           "prompt_tok_s": round(1000.0 * eng["read"] / eng["read_ms"], 2) if eng and eng.get("read_ms") else None,
           "cold": bool(eng) and eng["reused"] <= C.COLD_MAX_REUSED, "needle": nd, "answer_ok": C.answer_ok(res["content"], nd["code"]),
           "content_sha": hashlib.sha256(res["content"].encode()).hexdigest()[:16], "class": "cold", "park_ms": eng["park_ms"] if eng else None}
    recs.append(rec)
    ok = res["finish"] != "error" and eng is not None and rec["ttft_s"] is not None
    print(f"  cold-{size}: {rec['prompt_tokens']} prompt / {rec['completion_tokens']} generated, finish {rec['finish']}, "
          f"TTFT {rec['ttft_s']} s" + (f", stats: {eng['reused']} reused + {eng['read']} read in {eng['read_ms']} ms" if eng else
                                       ", NO stats line") + f", answer {'right' if rec['answer_ok'] else 'WRONG'}", flush=True)
    # 2. the follow-ups, each branching from the cached cold context (only after an answered cold prompt)
    n_ok = n_plan = errs = 0
    if ok:
        p0 = eng["prompt"]
        time.sleep(settle_s)
        for x in fl:
            fb = follow_body(model, b["messages"], x)
            r, e = C.one(url, fb, elog, base, post, wait_s, 600)
            pk = e["park_ms"] if e else 0
            lps = r.get("logprobs") or []
            on_plan = bool(e) and e["reused"] == p0 - HEADER and e["read"] == x["L"] + HEADER and e["prompt"] == p0 + x["L"]
            w = {"name": f"sr-{size}-{x['name']}", "class": "sr", "size": size, "L": x["L"], "round": x["round"],
                 "counted": x["counted"], "kind": x["kind"], "msg_sha": sha16(x["msg"]), "seed": x["seed"],
                 "prompt_tokens": (r.get("usage") or {}).get("prompt_tokens"),
                 "completion_tokens": (r.get("usage") or {}).get("completion_tokens"), "finish": r["finish"], "error": r.get("error"),
                 "ttft_s": r.get("ttft_s"), "first_event_s": r.get("first_event_s"), "wall_s": r.get("wall_s"), "eng": C.stage1_eng(e),
                 "park_ms": pk, "base_prompt": p0, "want_reused": p0 - HEADER, "want_read": x["L"] + HEADER, "on_plan": on_plan,
                 "ttft_net_s": round(r["ttft_s"] - pk / 1000.0, 4) if r.get("ttft_s") is not None and e else None,
                 "answer_ok": C.warm_ok(x["kind"], r["content"], nd), "content": r["content"][:80],
                 "content_sha": hashlib.sha256(r["content"].encode()).hexdigest()[:16], "lp_n": len(lps),
                 "fp1": fp(lps[:1]) if lps else None, "fpn": fp(lps) if lps else None, "lp_first": lps[0] if lps else None}
            recs.append(w)
            fok = r["finish"] != "error" and e is not None and w["ttft_s"] is not None
            n_ok += fok
            n_plan += fok and on_plan
            errs = 0 if fok else errs + 1
            print(f"  sr-{size}-{x['name']}{'' if x['counted'] else ' (uncounted)'}: finish {w['finish']}, TTFT {w['ttft_s']} s"
                  + (f", stats: {e['reused']} reused + {e['read']} read in {e['read_ms']} ms ({'on plan' if on_plan else 'OFF PLAN: want '}"
                     f"{'' if on_plan else str(p0 - HEADER) + ' + ' + str(x['L'] + HEADER)})" if e else ", NO stats line")
                  + f", {len(lps)} logprob entries, answer {'right' if w['answer_ok'] else 'WRONG'}", flush=True)
            if errs >= 3:
                print("  three follow-ups in a row failed: the rest not sent", flush=True)
                break
            time.sleep(settle_s)
    with open(f"{out}/rec.jsonl", "w") as f:
        f.write("".join(json.dumps(x) + "\n" for x in recs))
    _, t = C.eng_requests(elog, base)
    with open(f"{out}/engine.out", "w") as f:
        f.write(t)
    open(f"{out}/server.out", "a").close()
    print(f"sr client ({size}): {'ok' if ok else 'FAILED'}; follow-ups: {n_ok} of {len(fl)} answered, {n_plan} on plan "
          "(judged by the rules, not by this exit code)", flush=True)
    return 0 if ok else 1


# ------------------------------------------------------------------------------------------------ selftest / a fake server
class SrFakeServer:
    """a fake server (this file's and the rules' selftests, the mock): answers the cold prompt and the branching follow-ups as
    the engine would by its code - reused = the cold prompt - 7, read = L + 7, the part of L tokens through the windows when L
    <= short_read (win_ms a token) else batched (batch_ms + batch_tok a token), the 6 header tokens through the windows - and
    writes the stats lines; logprobs entries derived from the request (equal on equal work); perturb: a part read batched
    where P2 reads it through the windows (short_read < L <= 64) moves the first logprob by 1e-5 (the arm's bits differ);
    lp_jitter: a per-server offset (the served path not repeating); offplan: every follow-up reads one token more; wrong;
    fail_at (the request number, 1-based); nostats; nolp (no logprobs entries)"""

    def __init__(self, elog, short_read=64, rate=4400.0, win_ms=6.5, batch_ms=150.0, batch_tok=0.05, ttft_add=0.0,
                 perturb=False, lp_jitter=0.0, offplan=False, wrong=False, fail_at=None, nostats=False, nolp=False, seed=0):
        self.elog, self.short_read, self.rate, self.win_ms, self.batch_ms = elog, short_read, rate, win_ms, batch_ms
        self.batch_tok, self.ttft_add, self.perturb, self.lp_jitter, self.offplan = batch_tok, ttft_add, perturb, lp_jitter, offplan
        self.wrong, self.fail_at, self.nostats, self.nolp = wrong, fail_at, nostats, nolp
        self.n, self.p0 = 0, None
        self.jit = random.Random(seed).random() * lp_jitter
        self.lens = {x["msg"]: x["L"] for x in follow_set()}

    def __call__(self, url, b, timeout):
        C = pc()
        self.n += 1
        if self.fail_at == self.n:
            raise ConnectionError("fake: the server went away")
        m = b["messages"]
        doc = m[0]["content"]
        mm = re.search(r"access code of (the [a-z]+ [a-z ]+)\? Reply", doc)
        cm = re.search(r"Line (\d{6})\. Note for the auditor: the access code of " + re.escape(mm.group(1)) + r" is ([A-Z0-9-]+)\.", doc)
        nd = {"line": int(cm.group(1)), "code": cm.group(2), "what": mm.group(1)}
        if len(m) == 1:
            n = C.est_tokens(doc) + 11
            reused, read = 0, n
            ms = round(1000 * read / self.rate)
            self.p0 = n
            last, L = "code", None
        else:
            L = self.lens.get(m[-1]["content"], 99)
            n = self.p0 + L + (1 if self.offplan else 0)
            reused = self.p0 - HEADER
            read = n - reused
            part = L if L <= self.short_read else None
            ms = round((part * self.win_ms if part is not None else self.batch_ms + L * self.batch_tok) + 6 * self.win_ms)
            q = m[-1]["content"]
            last = "colour" if "colour" in q else "place" if "place" in q else "code"
        if self.wrong:
            ans = "X0X-0000 and jade lighthouse"
        elif last == "colour":
            ans = nd["what"].split(" ", 2)[1].capitalize()
        elif last == "place":
            ans = nd["what"].split(" ", 2)[2]
        else:
            ans = nd["code"]
        gen = C.est_tokens(ans) + 1
        if not self.nostats:
            with open(self.elog, "a") as f:
                f.write(f"strata serve: prompt {n} tokens = {reused} reused + {read} read in {ms} ms ({1000 * read / max(1, ms):.1f} tok/s), "
                        f"{gen} generated in 80 ms (100.0 tok/s), drafts accepted 1 of 2, 0 checkpoints, 3 windows, 1.00 drafts per window\n")
        h = int(hashlib.sha256((doc[:200] + "|" + m[-1]["content"]).encode()).hexdigest()[:6], 16) / 16 ** 6
        off = (1e-5 if (self.perturb and L is not None and self.short_read < L <= 64) else 0.0) + self.jit
        lps = [] if self.nolp else [{"token": ans[:1], "logprob": round(-0.01 - h / 100 - off, 6), "bytes": list(ans[:1].encode()),
                                     "top_logprobs": [{"token": c, "logprob": round(-4.0 - j / 10 - h - off, 6), "bytes": [ord(c)]}
                                                      for j, c in enumerate("xyz")]}] + \
            [{"token": c, "logprob": round(-0.001 * (i + 1), 6), "bytes": list(c.encode()), "top_logprobs": []} for i, c in enumerate(ans[1:4])]
        ttft = round(ms / 1000.0 + 0.012 + self.ttft_add, 4)
        return {"content": ans, "usage": {"prompt_tokens": n, "completion_tokens": gen}, "finish": "stop", "error": None,
                "wall_s": ttft + 0.08, "ttft_s": ttft, "first_event_s": ttft, "logprobs": lps}


def selftest(d, with_tok=False):
    os.makedirs(d, exist_ok=True)
    fails = []

    def check(name, ok, info=""):
        print(f"  {'ok  ' if ok else 'FAIL'} {name}" + (f"  [{str(info)[:240]}]" if not ok and info else ""))
        if not ok:
            fails.append(name)
    C = pc()
    pl = plan()
    fs = pl["follow"]
    check("the plan: 3 rounds x 8 lengths (8 .. 512), round 0 uncounted, rounds 1-2 counted; every message its own text; "
          "deterministic", len(fs) == 24 and [x["L"] for x in fs[:8]] == list(LENGTHS) and [x["L"] for x in fs[8:16]] == list(reversed(LENGTHS))
          and sum(x["counted"] for x in fs) == 16 and len({x["msg_sha"] for x in fs}) == 20 and plan() == pl, [x["name"] for x in fs])
    # (L 8 and 16 keep their fixed question in every round - 2 texts for those 6 rows -, the 18 others each their own: 20)
    check("the plan's cold texts are stage 1's (prompt_client.py's plan: its sha256 checked by the rules against coldplan.json)",
          all(pl["sizes"][s]["text_sha256"] == C.plan()["sizes"][s]["text_sha256"] for s in SR_SIZES))
    est = {x["name"]: C.est_tokens(x["msg"]) for x in fs}
    check("each message's rough count (prompt_client.py's est_tokens; tokcheck is the exact one) within 1 of L - 5",
          all(abs(est[x["name"]] - (x["L"] - TURN_WRAP)) <= 1 for x in fs), est)
    b, nd = C.body("m", "16k")
    fb = follow_body("m", b["messages"], fs[3])
    check("a follow-up body: the cold user message + one new user message, the standard sampling, its seed, thinking off, "
          "32 tokens, logprobs with the top 20", len(fb["messages"]) == 2 and fb["messages"][0] == b["messages"][0]
          and all(fb[k] == v for k, v in C.STANDARD.items()) and fb["seed"] == fs[3]["seed"] and fb["logprobs"] is True
          and fb["top_logprobs"] == 20 and fb["max_tokens"] == 32 and fb["chat_template_kwargs"] == {"enable_thinking": False})

    def fresh(name):
        p = os.path.join(d, name + ".log")
        open(p, "w").close()
        return p

    def recs_of(sub):
        return [json.loads(x) for x in open(os.path.join(d, sub, "rec.jsonl"))]
    el = fresh("p64")
    rc = run("http://127.0.0.1:1", os.path.join(d, "p64"), "16k", "m", el, 0, post=SrFakeServer(el, 64), wait_s=2, settle_s=0)
    rp = recs_of("p64")
    sr = [r for r in rp if r["class"] == "sr"]
    check("16k on a fake P2 (64): rc 0, the cold record first, 24 follow-ups, every one on plan (reused = P0 - 7, read = L + 7), "
          "its TTFT, 4 logprob entries, fp1 / fpn, every answer right", rc == 0 and rp[0]["class"] == "cold" and len(sr) == 24
          and all(r["on_plan"] and r["ttft_net_s"] and r["lp_n"] == 4 and r["fp1"] and r["fpn"] and r["answer_ok"] for r in sr), sr[:2])
    el = fresh("r16")
    run("http://127.0.0.1:1", os.path.join(d, "r16"), "16k", "m", el, 0, post=SrFakeServer(el, 16), wait_s=2, settle_s=0)
    rr = [r for r in recs_of("r16") if r["class"] == "sr"]
    t = lambda rs, L: [r["ttft_s"] for r in rs if r["L"] == L]   # noqa: E731
    check("16k on a fake PR (16): the same fingerprints as P2 (no perturbation), 24-64 faster (batched), 8 / 16 / 128 / 512 the same",
          [r["fp1"] for r in rr] == [r["fp1"] for r in sr] and all(max(t(rr, L)) < min(t(sr, L)) for L in (24, 32, 48, 64))
          and all(t(rr, L) == t(sr, L) for L in (8, 16, 128, 512)))
    el = fresh("r16p")
    run("http://127.0.0.1:1", os.path.join(d, "r16p"), "16k", "m", el, 0, post=SrFakeServer(el, 16, perturb=True), wait_s=2, settle_s=0)
    rq = [r for r in recs_of("r16p") if r["class"] == "sr"]
    same = {r["L"] for r, s in zip(rq, sr) if r["fp1"] == s["fp1"]}
    check("perturb on PR: fp1 differs from P2's exactly at 24 / 32 / 48 / 64", same == {8, 16, 128, 512}, same)
    el = fresh("off")
    run("http://127.0.0.1:1", os.path.join(d, "off"), "16k", "m", el, 0, post=SrFakeServer(el, 64, offplan=True), wait_s=2, settle_s=0)
    check("a follow-up reading one token more than planned -> on_plan false on each", not any(r["on_plan"] for r in recs_of("off") if r["class"] == "sr"))
    el = fresh("nost")
    rc = run("http://127.0.0.1:1", os.path.join(d, "nost"), "16k", "m", el, 0, post=SrFakeServer(el, nostats=True), wait_s=0.3, settle_s=0)
    check("no stats line for the cold prompt -> rc 1, no follow-up sent", rc == 1 and len(recs_of("nost")) == 1)
    el = fresh("fail")
    rc = run("http://127.0.0.1:1", os.path.join(d, "fail"), "16k", "m", el, 0, post=SrFakeServer(el, fail_at=4), wait_s=1, settle_s=0)
    rf = [r for r in recs_of("fail") if r["class"] == "sr"]
    check("a follow-up fails -> rc 0 (the cold answered), the failed one recorded as an error, the rest still sent (each branches "
          "from the cold context)", rc == 0 and len(rf) == 24 and rf[2]["finish"] == "error" and rf[3]["finish"] == "stop")
    check("a URL that is not 127.0.0.1 -> refused (exit 2); 200k (not a v6 size) -> refused",
          run("http://IP-10-REDACTED:8081", os.path.join(d, "x"), "16k", "m", el, 0, post=SrFakeServer(el)) == 2
          and run("http://127.0.0.1:1", os.path.join(d, "x"), "200k", "m", el, 0, post=SrFakeServer(el)) == 2)
    if with_tok:
        bad = tok_problems(load_tok())
        check("tokcheck: every planned user turn is exactly L tokens, the header 7, the wrapper 5 (the reference tokenizer)", not bad, bad)
    print(f"SR CLIENT SELFTEST {'OK' if not fails else 'FAILED'}: {len(fails)} failure(s)")
    return 1 if fails else 0


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    if argv[:1] == ["selftest"]:
        return selftest(argv[1] if len(argv) > 1 else str(HERE / "scratch" / "sr-client-selftest"), "--tok" in argv)
    if argv[:1] == ["plan"]:
        p = plan()
        with open(argv[1], "w") as f:
            json.dump(p, f, indent=1)
        print(f"SR PLAN OK: {', '.join(SR_SIZES)} cold texts {', '.join(p['sizes'][s]['text_sha256'][:12] for s in SR_SIZES)}; "
              f"{len(p['follow'])} follow-ups ({sum(x['counted'] for x in p['follow'])} counted), lengths {', '.join(map(str, LENGTHS))}")
        return 0
    if argv[:1] == ["tokcheck"]:
        bad = tok_problems(load_tok())
        print("TOKCHECK OK: every planned user turn is exactly L tokens; the header 7, the wrapper 5" if not bad else
              "TOKCHECK FAILED: " + "; ".join(bad))
        return 0 if not bad else 1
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
