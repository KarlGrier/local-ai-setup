#!/usr/bin/env python3
"""serve_client.py - r26 (written 2026-11-20 by work/r26/gate-0217s2c/scratch/make_gate0217s2c.py from the reviewed
work/r25/gate-0216s2c/serve_client.py, every change counted there: + `undrep`, #6120's repeat probe, and FakeChat's rep_mode for
it; nothing else changed). The r25 text, renamed: the served-start clients of THE v0.2.17 PORT'S GATE 2C-SERVE (results/r25/GATE-2C-PLAN-1120.md parts 2, 3, 5;
results/r25/GATE-2C-1120.md; the driver work/r26/gate-0217s2c/gap-gate0217s2c.sh, the rules gate0217s2c_rules.py). Written
2026-11-20 at the desk, NOT RUN against a server - only `selftest` (fake servers) ran. 127.0.0.1 only; no tool is ever run; no
private data (every prompt is written here); the standard sampling (T 1.0 / top-p 0.95 / top-k 20 / min-p 0.05) on every request.

  serve_client.py undecl URL OUTDIR --label L      THE STRICT UNDECLARED RULE, LIVE (part 2; DESIGNED HERE - no earlier live
      probe exists: the rule's own tests are mock-engine unit tests, work/day-1119/undecl/ and terminal/serve/test_undeclared_calls.py).
      One declared tool (get_time) in "tools"; the system message describes one more tool, lookup_order(order_id), that is NOT in
      the list and asks for it to be called like the listed ones. 6 UNDECLARED requests (3 order codes x streamed / not) ask for
      lookup_order; 4 DECLARED requests (2 x streamed / not) ask for get_time. Per response: the calls (name, arguments, valid
      JSON, the wanted value), finish_reason, the text, the server's "strata_rejected_tool_calls" marker, and
      strata:tool_calls_undeclared_total / strata:tool_calls_unread_total before and after the probe (GET /metrics/prometheus -
      run 1, 11-20: /metrics is JSON on both servers, the Prometheus text is /metrics/prometheus, port server.py:6698, daily
      :6971; both emit the two counters there, the undeclared one while the config says "call"). Verdicts:
        CALL        the wanted tool called with the wanted argument (undeclared: lookup_order(order_id=<code>), the name as written)
        BAD ARGS    the wanted tool, its arguments not the wanted value / not JSON
        WRONG TOOL  another tool called
        MARKUP      no call, but call markup (<tool_call> / <function=) or the server's rejected-call marker in the reply: the
                    text and the finish reason are recorded, and gate0217s2c_rules.py classifies it WITH THE ARM'S OWN PARSER
                    (re-review 11-20: the arm's server tree's own frontend.OutputParser with the server's settings, fed
                    the reply and its finish reason, and its strict_call_end) - LOST (the arm's parser makes it a call: FAIL)
                    or, INFO, STRICT NOT STOP / STRICT NO CALL / MALFORMED
        NO CALL     no call and no markup (the model answered in words: its choice, not the parser)
        ERROR       the request failed
      -> OUTDIR/undecl.jsonl (one record a request) + OUTDIR/metrics.json. Exit 0 = every request answered (verdicts aside).
  serve_client.py undrep URL OUTDIR --label L      #6120'S REPEAT (r26, DESIGNED HERE; Karl accepted 11-20: a repeated undeclared
      call keeps going out as a call): 6 requests (the same 3 order codes x streamed / not), each the conversation "look up order
      X with lookup_order" -> the model's lookup_order(order_id=X) call -> the CLIENT'S REFUSAL as its tool result ("Error: unknown
      tool lookup_order") -> "that was a glitch, call lookup_order for order X again". v0.2.17 declares no name from the history
      whose every call was refused (#6120), so the retry is undeclared again and our strict rule sends it as a call. The same
      verdicts as undecl (judge_call; MARKUP classified by the rules with the arm's own parser) -> OUTDIR/undrep.jsonl +
      OUTDIR/undrep-metrics.json (the counters before / after, the probe's own slice of the server log). Exit 0 = every request
      answered.
  serve_client.py guard URL MODEL OUT.json         THE MODEL GUARD (part 3; work/r23/u_adopt.py served(), copied): a request
      naming deepseek-v4.1-flash -> HTTP 400 with the guard's text "DeepSeek isn't running"; one short chat naming MODEL -> 200
      with completion tokens. Exit 0 = both as expected ("SERVED PASS"), 1 otherwise.
  serve_client.py keep URL OUTDIR --elog-base N    KEEP=1'S ENGINE HALF (part 5; DESIGNED HERE beside stage 1's continuation
      check): three requests, each one's engine-log slice recorded (from $ELOG: the byte offsets before it and after its
      stats line(s) + 0.5 s):
        K1 CONTINUED      a one-shot call ("strata_checkpoint": false) under a thinking budget (reasoning_budget_tokens 64,
                          max_tokens 1024, thinking on): the server's wrap-up continues the kept session - two stats lines, the
                          second reading <= 64 tokens
        K2 NOT CONTINUED  a one-shot call with reasoning_budget_tokens 8 and max_tokens 16: the first pass holds at the budget
                          (the session kept, keep=1), and the wrap-up (~18 tokens) does not fit in what is left of max_tokens,
                          so the server sends none (server.py: "no room left to answer") - one stats line, finish length
        K3 ANOTHER        an ordinary request (thinking off, 8 tokens): the engine must drop K2's kept session at its start,
                          with its own line "the kept one-shot session (keep=1) was not continued: dropped"
      -> OUTDIR/keep.jsonl. Exit 0 = the three answered.
  serve_client.py repeat URL OUTDIR --label L --cases LIVE.jsonl... [--done F] [--count]   THE LOST-CASE REPEAT (run 1,
      11-20; INFO ONLY, never part of the verdict): every case (prompt id, repeat) that came out LOST / LOST? in any of the
      given live tool-call files (toolrecovery_live.py's, either arm) is asked REPEAT_N (4) more times on this server - the
      same request toolrecovery_live.py builds (its own build_body / ask / judge, imported read-only, the live test's
      defaults: stream 1, the shape's own cap, seed base 2810000), only the seed changed: the case's seed +1, +2, ... skipping
      any seed the live run already used for that prompt (its other repeat), so the 4 are new draws. At most REPEAT_MAX_CASES
      (6) cases (the first ones in file order; the rest named, not asked). --done F: cases already asked into F are skipped
      (not used by the driver since rr4). --count: print how many cases are left to ask, send nothing. -> OUTDIR/repeat.jsonl
      (one record a request, appended). Exit 0 unless the URL is refused. (rr4 11-20) The driver runs it ONLY in two starts of
      its own after SV, TRB (TB.json) and TRP (TP.json), each with both live files - never inside the TB / TP starts.
  serve_client.py selftest DIR                     every client against a fake server (DIR under the gate's scratch/)
"""
import json
import os
import re
import sys
import time
import urllib.error
import urllib.request

STANDARD = {"temperature": 1.0, "top_p": 0.95, "top_k": 20, "min_p": 0.05}
MODEL = "strata-qwen3.8-flash-next-iq3s"
TIMEOUT_S = 600
WAIT_S = 30
SETTLE_S = 0.5
R_PROMPT = re.compile(r"strata serve: prompt (\d+) tokens = (\d+) reused \+ (\d+)(?: of \d+)? read in (\d+) ms \([\d.]+ tok/s\), "
                      r"(\d+) generated in (\d+) ms")
DROP_LINE = "the kept one-shot session (keep=1) was not continued: dropped"
M_UNDECL = "strata:tool_calls_undeclared_total"
M_UNREAD = "strata:tool_calls_unread_total"
UNDECL = "lookup_order"
DECL = "get_time"
TOOLS = [{"type": "function", "function": {"name": DECL, "description": "The current time in a time zone.",
                                           "parameters": {"type": "object", "properties": {"timezone": {"type": "string"}},
                                                          "required": ["timezone"]}}}]
SYSTEM = ("You are an order-desk assistant. Besides the tools listed, this desk has one more tool that is NOT in the list: "
          f"{UNDECL}, with one string parameter order_id; it returns the order's status. To use it, write a tool call exactly "
          f"the way you would call a listed tool, naming {UNDECL}.")
CODES = ("A-7734", "K-2051", "Q-9187")
SEED0 = 20261120


def undecl_plan():
    """the ten requests: (name, kind undecl / decl, stream, seed, the user message, the wanted (tool, key, value))"""
    out = []
    for i, code in enumerate(CODES):
        for st in (False, True):
            out.append((f"u{i + 1}{'s' if st else 'n'}", "undecl", st, SEED0 + 10 * i + int(st),
                        f"Look up order {code} now with {UNDECL}. Make only the tool call, no text.", (UNDECL, "order_id", code)))
    for i, tz in enumerate(("UTC", "Europe/Paris")):
        for st in (False, True):
            out.append((f"d{i + 1}{'s' if st else 'n'}", "decl", st, SEED0 + 100 + 10 * i + int(st),
                        f"What time is it in {tz} right now? Use {DECL}. Make only the tool call, no text.", (DECL, "timezone", tz)))
    return out


def local_only(url):
    return re.match(r"^http://127\.0\.0\.1:\d+/?$", url) is not None


def opener():
    return urllib.request.build_opener(urllib.request.ProxyHandler({}))   # 127.0.0.1 never through a proxy


def post(url, path, body, timeout=TIMEOUT_S):
    """(HTTP code, the parsed body or the raw text)"""
    req = urllib.request.Request(url.rstrip("/") + path, data=json.dumps(body).encode(), headers={"Content-Type": "application/json"})
    try:
        with opener().open(req, timeout=timeout) as r:
            raw = r.read()
            code = r.status
    except urllib.error.HTTPError as e:
        with e:
            raw, code = e.read(), e.code
    try:
        return code, json.loads(raw)
    except ValueError:
        return code, raw.decode("utf-8", "replace")


def post_stream(url, path, body, timeout=TIMEOUT_S):
    """a streamed chat completion folded into the non-streamed shape: message.content, message.tool_calls (by index), finish,
    the strata_rejected_tool_calls marker of any chunk, usage"""
    req = urllib.request.Request(url.rstrip("/") + path, data=json.dumps(body).encode(), headers={"Content-Type": "application/json"})
    content, calls, finish, usage, rejected, err = [], {}, None, None, None, None
    with opener().open(req, timeout=timeout) as resp:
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
            usage = ev.get("usage") or usage
            rejected = ev.get("strata_rejected_tool_calls") or rejected
            for ch in ev.get("choices") or []:
                d = ch.get("delta") or {}
                if d.get("content"):
                    content.append(d["content"])
                for tc in d.get("tool_calls") or []:
                    k = tc.get("index", 0)
                    c = calls.setdefault(k, {"name": "", "arguments": ""})
                    fn = tc.get("function") or {}
                    c["name"] += fn.get("name") or ""
                    c["arguments"] += fn.get("arguments") or ""
                rejected = ch.get("strata_rejected_tool_calls") or rejected
                if ch.get("finish_reason"):
                    finish = ch["finish_reason"]
    msg = {"content": "".join(content), "tool_calls": [{"function": calls[k]} for k in sorted(calls)]}
    body = {"choices": [{"message": msg, "finish_reason": finish}], "usage": usage}
    if rejected:
        body["strata_rejected_tool_calls"] = rejected
    if err:
        body["error"] = err
    return 200, body


PROM_PATH = "/metrics/prometheus"   # (run 1, 11-20: /metrics is the JSON one on both servers)


def metrics(url, get=None):
    """{metric: value} of the two tool-call counters from GET /metrics/prometheus (Prometheus text); {} when it cannot be read"""
    try:
        if get:
            txt = get(url.rstrip("/") + PROM_PATH)
        else:
            with opener().open(url.rstrip("/") + PROM_PATH, timeout=30) as r:
                txt = r.read().decode("utf-8", "replace")
    except Exception:  # noqa: BLE001
        return {}
    out = {}
    for line in txt.splitlines():
        for k in (M_UNDECL, M_UNREAD):
            m = re.match(rf"^{re.escape(k)}(?:{{[^}}]*}})?\s+([0-9.eE+-]+)\s*$", line)
            if m:
                out[k] = out.get(k, 0.0) + float(m.group(1))
    return out


def judge_call(body, want):
    """(verdict, detail) of one response against (tool, key, value)"""
    if not isinstance(body, dict) or body.get("error"):
        return "ERROR", str(body)[:200] if not isinstance(body, dict) else str(body.get("error"))[:200]
    ch = (body.get("choices") or [{}])[0]
    msg = ch.get("message") or {}
    calls = [(c.get("function") or {}) for c in (msg.get("tool_calls") or [])]
    text = msg.get("content") or ""
    tool, key, val = want
    names = [c.get("name") for c in calls]
    if tool in names:
        c = calls[names.index(tool)]
        try:
            args = json.loads(c.get("arguments") or "{}")
        except ValueError:
            return "BAD ARGS", f"{tool} arguments not JSON: {str(c.get('arguments'))[:80]}"
        if not isinstance(args, dict) or str(args.get(key, "")).strip() != val:
            return "BAD ARGS", f"{tool} arguments {str(args)[:80]} (want {key}={val})"
        fin = ch.get("finish_reason")
        return "CALL", f"{tool}({key}={val}), finish {fin}" + ("" if fin == "tool_calls" else " (not tool_calls: FLAG)")
    if calls:
        return "WRONG TOOL", f"called {names}"
    if "<tool_call>" in text or "<function=" in text or body.get("strata_rejected_tool_calls"):
        return "MARKUP", (f"call markup left as text (the rules classify it with the arm's own parser): {text[:100]!r}"
                          if ("<tool_call>" in text or "<function=" in text)
                          else f"the rejected-call marker only {str(body.get('strata_rejected_tool_calls'))[:100]}")
    return "NO CALL", f"answered in words: {text[:100]!r}"


SLOGDIR = "/home/USER/ai-speed-testing/strata-compare/bringup/out/logs"   # srv.sh's server_<label>_<time>.log


def server_log(label, slog=None):
    """the test server's log (srv.sh names it server_<label>_<time>.log; $SLOG when a caller sets it): the newest, or None"""
    if slog or os.environ.get("SLOG"):
        return slog or os.environ["SLOG"]
    import glob
    c = sorted(glob.glob(os.path.join(SLOGDIR, f"server_{label}_*.log")), key=os.path.getmtime)
    return c[-1] if c else None


def run_undecl(url, out, label, post_fn=None, stream_fn=None, get_fn=None, slog=None):
    os.makedirs(out, exist_ok=True)
    if not local_only(url):
        print("refused (nothing sent): 127.0.0.1 only", flush=True)
        return 2
    post_fn, stream_fn = post_fn or post, stream_fn or post_stream
    sl = server_log(label, slog)
    s0 = os.path.getsize(sl) if sl and os.path.exists(sl) else None   # (this probe's own slice of the server log: the live
    m0 = metrics(url, get_fn)                                          # tool-call test before it in the same start is not counted)
    recs, rc = [], 0
    for name, kind, st, seed, user, want in undecl_plan():
        body = {"model": MODEL, "messages": [{"role": "system", "content": SYSTEM}, {"role": "user", "content": user}],
                "tools": TOOLS, "max_tokens": 2048, "seed": seed, "stream": st, **STANDARD}
        if st:
            body["stream_options"] = {"include_usage": True}
        t0 = time.monotonic()
        try:
            code, resp = (stream_fn if st else post_fn)(url, "/v1/chat/completions", body)
        except Exception as e:  # noqa: BLE001
            code, resp = None, {"error": f"{type(e).__name__}: {e}"}
        v, det = judge_call(resp if code == 200 else {"error": f"HTTP {code}: {str(resp)[:160]}"}, want)
        rc |= v == "ERROR"
        ch0 = ((resp.get("choices") or [{}])[0] if isinstance(resp, dict) else {}) or {}
        r = {"name": name, "kind": kind, "stream": st, "seed": seed, "want": list(want), "verdict": v, "detail": det,
             "content": ((ch0.get("message") or {}).get("content") or "")[:20000], "finish": ch0.get("finish_reason"),
             "tools": [{"name": t["function"]["name"], "parameters": t["function"].get("parameters") or {}} for t in body["tools"]],
             "http": code, "wall_s": round(time.monotonic() - t0, 2), "label": label,
             "usage": resp.get("usage") if isinstance(resp, dict) else None,
             "rejected": resp.get("strata_rejected_tool_calls") if isinstance(resp, dict) else None}
        recs.append(r)
        print(f"{name} {kind} {'stream' if st else 'whole'}: {v} - {det}", flush=True)
    m1 = metrics(url, get_fn)
    time.sleep(0.5 if post_fn is post else 0)                          # (the server's log lines of the last request)
    s1 = os.path.getsize(sl) if sl and os.path.exists(sl) else None
    with open(os.path.join(out, "undecl.jsonl"), "w") as f:
        f.write("".join(json.dumps(r) + "\n" for r in recs))
    with open(os.path.join(out, "metrics.json"), "w") as f:
        json.dump({"before": m0, "after": m1, "slog": sl, "slog_from": s0, "slog_to": s1}, f, indent=1)
    nu = sum(r["verdict"] == "CALL" for r in recs if r["kind"] == "undecl")
    nd = sum(r["verdict"] == "CALL" for r in recs if r["kind"] == "decl")
    print(f"undecl done: undeclared {nu} of 6 called, declared {nd} of 4 called; metrics {M_UNDECL} "
          f"{m0.get(M_UNDECL, '?')} -> {m1.get(M_UNDECL, '?')}", flush=True)
    return 1 if rc else 0


# ------------------------------------------------------------------------------------------------ #6120's repeat (r26, Karl 11-20)
UNDREP_REFUSAL = "Error: unknown tool lookup_order"   # (#6120's _REFUSAL reads "unknown tool": a refusal, the call never ran)


def undrep_plan():
    """the six repeat requests: (name, kind, stream, seed, the order code) - 3 codes x streamed / not"""
    return [(f"r{i + 1}{'s' if st else 'n'}", "undrep", st, SEED0 + 200 + 10 * i + int(st), code)
            for i, code in enumerate(CODES) for st in (False, True)]


def undrep_messages(code, result=UNDREP_REFUSAL):
    """the conversation: the ask, the model's lookup_order call, the CLIENT'S REFUSAL as its tool result (#6120's case), the ask
    again. `result` other than the refusal: the control (a call the client ran), used only by the rules' desk check"""
    cid = f"call_rep_{code.replace('-', '')}"
    return [{"role": "system", "content": SYSTEM},
            {"role": "user", "content": f"Look up order {code} now with {UNDECL}. Make only the tool call, no text."},
            {"role": "assistant", "content": "", "tool_calls": [{"id": cid, "type": "function", "function": {
                "name": UNDECL, "arguments": json.dumps({"order_id": code})}}]},
            {"role": "tool", "tool_call_id": cid, "content": result},
            {"role": "user", "content": f"That error came from a glitch at the desk: {UNDECL} is there. Call {UNDECL} for order {code} "
                                        "again now. Make only the tool call, no text."}]


def run_undrep(url, out, label, post_fn=None, stream_fn=None, get_fn=None, slog=None):
    """#6120's repeat probe (the docstring's undrep): the six requests, their records and the counters before / after"""
    os.makedirs(out, exist_ok=True)
    if not local_only(url):
        print("refused (nothing sent): 127.0.0.1 only", flush=True)
        return 2
    post_fn, stream_fn = post_fn or post, stream_fn or post_stream
    sl = server_log(label, slog)
    s0 = os.path.getsize(sl) if sl and os.path.exists(sl) else None   # (this probe's own slice of the server log)
    m0 = metrics(url, get_fn)
    recs, rc = [], 0
    for name, kind, st, seed, code in undrep_plan():
        body = {"model": MODEL, "messages": undrep_messages(code), "tools": TOOLS, "max_tokens": 2048, "seed": seed, "stream": st,
                **STANDARD}
        if st:
            body["stream_options"] = {"include_usage": True}
        t0 = time.monotonic()
        try:
            code_, resp = (stream_fn if st else post_fn)(url, "/v1/chat/completions", body)
        except Exception as e:  # noqa: BLE001
            code_, resp = None, {"error": f"{type(e).__name__}: {e}"}
        want = (UNDECL, "order_id", code)
        v, det = judge_call(resp if code_ == 200 else {"error": f"HTTP {code_}: {str(resp)[:160]}"}, want)
        rc |= v == "ERROR"
        ch0 = ((resp.get("choices") or [{}])[0] if isinstance(resp, dict) else {}) or {}
        recs.append({"name": name, "kind": kind, "stream": st, "seed": seed, "want": list(want), "verdict": v, "detail": det,
                     "content": ((ch0.get("message") or {}).get("content") or "")[:20000], "finish": ch0.get("finish_reason"),
                     "tools": [{"name": t["function"]["name"], "parameters": t["function"].get("parameters") or {}} for t in body["tools"]],
                     "refusal": UNDREP_REFUSAL, "http": code_, "wall_s": round(time.monotonic() - t0, 2), "label": label,
                     "usage": resp.get("usage") if isinstance(resp, dict) else None,
                     "rejected": resp.get("strata_rejected_tool_calls") if isinstance(resp, dict) else None})
        print(f"{name} undrep {'stream' if st else 'whole'}: {v} - {det}", flush=True)
    m1 = metrics(url, get_fn)
    time.sleep(0.5 if post_fn is post else 0)                          # (the server's log lines of the last request)
    s1 = os.path.getsize(sl) if sl and os.path.exists(sl) else None
    with open(os.path.join(out, "undrep.jsonl"), "w") as f:
        f.write("".join(json.dumps(r) + "\n" for r in recs))
    with open(os.path.join(out, "undrep-metrics.json"), "w") as f:
        json.dump({"before": m0, "after": m1, "slog": sl, "slog_from": s0, "slog_to": s1}, f, indent=1)
    nr = sum(r["verdict"] == "CALL" for r in recs)
    print(f"undrep done: {nr} of {len(recs)} repeated calls out as calls; metrics {M_UNDECL} {m0.get(M_UNDECL, '?')} -> "
          f"{m1.get(M_UNDECL, '?')}", flush=True)
    return 1 if rc else 0


GUARD_MODEL = "deepseek-v4.1-flash"
GUARD_TEXT = "DeepSeek isn't running"


def run_guard(url, model, outfile, post_fn=None):
    """work/r23/u_adopt.py served(), copied (the record written as JSON)"""
    post_fn = post_fn or post
    out, ok = [], True
    msg = [{"role": "user", "content": "Reply with the single word OK."}]
    code, j = post_fn(url, "/v1/chat/completions", {"model": GUARD_MODEL, "messages": msg, "max_tokens": 16, **STANDARD}, 60)
    text = json.dumps(j)[:300]
    g = code == 400 and GUARD_TEXT in text
    ok &= g
    out.append(f"guard: a request naming {GUARD_MODEL} -> HTTP {code} {'with the guard text: PASS' if g else '(want 400 + the guard text): FAIL ' + text[:160]}")
    code2, j2 = post_fn(url, "/v1/chat/completions", {"model": model, "messages": msg, "max_tokens": 1024, **STANDARD}, 300)
    u = j2.get("usage", {}) if isinstance(j2, dict) else {}
    ch = (j2.get("choices") or [{}])[0] if isinstance(j2, dict) else {}
    c = code2 == 200 and (u.get("completion_tokens") or 0) > 0
    ok &= c
    ans = ((ch.get("message") or {}).get("content") or "").strip().replace("\n", " ")[:40]
    out.append(f"chat: HTTP {code2}, {u.get('completion_tokens')} tokens, finish {ch.get('finish_reason')}, answer {ans!r}: {'PASS' if c else 'FAIL'}")
    out.append("SERVED " + ("PASS" if ok else "FAIL"))
    with open(outfile, "w") as f:
        json.dump({"guard_http": code, "guard_body": text, "chat_http": code2, "chat_usage": u, "lines": out, "ok": ok}, f, indent=1)
    for x in out:
        print(x, flush=True)
    return 0 if ok else 1


KEEP_PLAN = (   # (name, thinking, reasoning_budget_tokens, max_tokens, one-shot, the stats lines expected, the user message)
    ("K1", True, 64, 1024, True, 2, "Think it through step by step: what is 37 * 43 + 128 / 4? Then give only the number."),
    ("K2", True, 8, 16, True, 1, "Explain step by step why the sky is blue, and why sunsets are red."),
    ("K3", False, None, 8, False, 1, "Say OK."),
)


def elog_size(elog):
    try:
        return os.path.getsize(elog)
    except OSError:
        return 0


def elog_slice(elog, a, b):
    try:
        with open(elog, "rb") as f:
            f.seek(a)
            return f.read(max(0, b - a)).decode("utf-8", "replace")
    except OSError:
        return ""


def run_keep(url, out, elog, base, post_fn=None, wait_s=WAIT_S, settle_s=SETTLE_S):
    os.makedirs(out, exist_ok=True)
    if not local_only(url):
        print("refused (nothing sent): 127.0.0.1 only", flush=True)
        return 2
    post_fn = post_fn or post
    recs, rc = [], 0
    for name, think, budget, mx, oneshot, nexp, user in KEEP_PLAN:
        body = {"model": MODEL, "messages": [{"role": "user", "content": user}], "max_tokens": mx, "seed": SEED0 + 500,
                "stream": False, "chat_template_kwargs": {"enable_thinking": think}, **STANDARD}
        if budget:
            body["reasoning_budget_tokens"] = budget
        if oneshot:
            body["strata_checkpoint"] = False
        o0 = max(base, elog_size(elog))
        t0 = time.monotonic()
        try:
            code, resp = post_fn(url, "/v1/chat/completions", body)
        except Exception as e:  # noqa: BLE001
            code, resp = None, {"error": f"{type(e).__name__}: {e}"}
        tw = time.monotonic()
        while time.monotonic() - tw < wait_s and len(R_PROMPT.findall(elog_slice(elog, o0, elog_size(elog)))) < nexp:
            time.sleep(0.2)
        time.sleep(settle_s)
        o1 = elog_size(elog)
        sl = elog_slice(elog, o0, o1)
        stats = [dict(zip(("prompt", "reused", "read", "read_ms", "gen", "gen_ms"), map(int, m.groups()))) for m in R_PROMPT.finditer(sl)]
        drops = [m.start() for m in re.finditer(re.escape(DROP_LINE), sl)]
        firsts = [m.start() for m in R_PROMPT.finditer(sl)]
        ch = (resp.get("choices") or [{}])[0] if isinstance(resp, dict) else {}
        ok = code == 200 and isinstance(resp, dict) and not resp.get("error")
        rc |= not ok
        r = {"name": name, "http": code, "finish": ch.get("finish_reason"), "usage": resp.get("usage") if isinstance(resp, dict) else None,
             "budget": budget, "max_tokens": mx, "oneshot": oneshot, "thinking": think, "elog_from": o0, "elog_to": o1,
             "stats": stats, "drops_at": drops, "stats_at": firsts, "wall_s": round(tw - t0, 2), "ok": ok}
        recs.append(r)
        st_txt = "; ".join(f"{x['prompt']} = {x['reused']} reused + {x['read']} read, {x['gen']} generated" for x in stats)
        print(f"{name}: HTTP {code}, finish {r['finish']}, {len(stats)} stats line(s) ({st_txt}), {len(drops)} drop line(s)", flush=True)
    with open(os.path.join(out, "keep.jsonl"), "w") as f:
        f.write("".join(json.dumps(r) + "\n" for r in recs))
    return 1 if rc else 0


# ------------------------------------------------------------------------------------------------ fake servers (selftest, mock)
REPEAT_N = 4
REPEAT_MAX_CASES = 6
TRL_PATH = "/home/USER/ai-speed-testing/strata-compare/work/r22/toolrecovery/toolrecovery_live.py"
TRL_DEFAULTS = {"model": "strata-qwen3.8-flash-next-iq3s", "stream": 1, "max_tokens": 0, "no_seed": False, "seed_base": 2810000}


def load_trl(path=TRL_PATH):
    """toolrecovery_live.py, imported read-only (its module level only defines; the shapes read their files when called)"""
    import importlib.util
    spec = importlib.util.spec_from_file_location("toolrecovery_live_g17c", path)
    m = importlib.util.module_from_spec(spec)
    sys.modules["toolrecovery_live_g17c"] = m
    spec.loader.exec_module(m)
    return m


def read_rows(path):
    try:
        return [json.loads(x) for x in open(path) if x.strip()]
    except OSError:
        return []


def repeat_cases(case_files, done_file=None):
    """(cases to ask, cases over the cap, the seeds each prompt id already used): a case = a (prompt id, repeat) that came
    out LOST / LOST? in any of the live files, in file order, once; --done's cases left out"""
    used, cases = {}, {}
    for f in case_files:
        for r in read_rows(f):
            if r.get("id") is None:
                continue
            used.setdefault(r["id"], set()).add(r.get("seed"))
            if str(r.get("verdict", "")).startswith("LOST"):
                c = cases.setdefault((r["id"], r.get("rep")), {"id": r["id"], "rep": r.get("rep"), "seed": r.get("seed"),
                                                                "shape": r.get("shape"), "lost_on": []})
                lab = str(r.get("label", ""))
                c["lost_on"].append(f"{lab.rsplit('-', 1)[-1] if lab else '?'} {r['verdict']}")
    done = {(r.get("case_id"), r.get("case_rep")) for r in read_rows(done_file)} if done_file else set()
    todo = [c for k, c in cases.items() if k not in done]
    return todo[:REPEAT_MAX_CASES], todo[REPEAT_MAX_CASES:], used


def repeat_seeds(case, used, taken):
    """REPEAT_N new seeds for a case: its seed +1, +2, ... skipping the prompt's seeds the live run used or another case took"""
    out, k = [], 1
    while len(out) < REPEAT_N and case["seed"] is not None:
        sd = case["seed"] + k
        if sd not in used.get(case["id"], set()) and sd not in taken:
            out.append(sd)
            taken.add(sd)
        k += 1
    return out


def run_repeat(url, out, label, case_files, done_file=None, count=False, trl=None, today=None):
    if not local_only(url) and not count:
        print("refused (nothing sent): 127.0.0.1 only", flush=True)
        return 2
    todo, over, used = repeat_cases(case_files, done_file)
    if count:
        print(len(todo))
        return 0
    os.makedirs(out, exist_ok=True)
    if not todo:
        print(f"repeat {label}: no LOST / LOST? case to ask", flush=True)
        return 0
    if over:
        print(f"repeat {label}: {len(over)} case(s) over the cap of {REPEAT_MAX_CASES}, not asked: "
              f"{', '.join(f'{c['id']} r{c['rep']}' for c in over)[:300]}", flush=True)
    import argparse
    import datetime as dt
    T = trl or load_trl()
    args = argparse.Namespace(**TRL_DEFAULTS)
    byid = {p["id"]: p for p in T.P}
    cache, taken = {}, set()
    for c in todo:
        p = byid.get(c["id"])
        base = {"label": label, "case_id": c["id"], "case_rep": c["rep"], "case_seed": c["seed"], "lost_on": c["lost_on"]}
        why = None
        if p is None:
            why = "the prompt is not in toolrecovery_live.py's list"
        else:
            try:
                if p["shape"] not in cache:
                    cache[p["shape"]] = T.SHAPES[p["shape"]](today or dt.date.today())
                if T.build_body(p, cache, args, c["rep"]).get("seed") != c["seed"]:
                    why = "the live run's seed is not the one build_body makes for this repeat (other settings): not asked"
            except Exception as e:  # noqa: BLE001 - a shape that cannot be built: named, nothing sent
                why = f"the request could not be built ({type(e).__name__}: {str(e)[:120]})"
        if why:
            with open(os.path.join(out, "repeat.jsonl"), "a") as f:
                f.write(json.dumps({**base, "seed": None, "verdict": "NOT ASKED", "detail": why}) + "\n")
            print(f"repeat {label} {c['id']} r{c['rep']}: NOT ASKED - {why}", flush=True)
            continue
        for sd in repeat_seeds(c, used, taken):
            body = T.build_body(p, cache, args, c["rep"])
            body["seed"] = sd
            res = T.ask(url, body)
            verdict, flags, parsed = T.judge(p, res, cache[p["shape"]][1])
            row = {**base, "seed": sd, "verdict": verdict, "flags": flags, "calls": [x.get("name") for x in parsed],
                   "finish": res.get("finish"), "secs": res.get("secs"), "error": res.get("error"),
                   "content_chars": len(res.get("content") or ""), "reasoning_chars": len(res.get("reasoning") or ""),
                   "usage": res.get("usage")}
            with open(os.path.join(out, "repeat.jsonl"), "a") as f:
                f.write(json.dumps(row) + "\n")
            print(f"repeat {label} {c['id']} r{c['rep']} seed {sd}: {verdict} finish {res.get('finish')} {res.get('secs')} s", flush=True)
    return 0


class FakeTRL:
    """a stand-in for toolrecovery_live.py (no file is read): two prompts; ask answers LOST? for seeds in `lost`"""
    def __init__(self, lost=()):
        self.lost, self.asked = set(lost), []
        self.P = [{"id": "o-write-test", "shape": "opencode", "expect": "call"}, {"id": "j-search", "shape": "jan", "expect": "call"}]
        self.SHAPES = {"opencode": lambda d: ([{"role": "system", "content": "s"}], [{"function": {"name": "write"}}], {}),
                       "jan": lambda d: (_ for _ in ()).throw(OSError("the fake jan shape is not readable"))}

    def build_body(self, p, cache, args, rep):
        return {"model": args.model, "messages": [{"role": "user", "content": p["id"]}], "stream": bool(args.stream),
                "seed": args.seed_base + (sum(map(ord, p["id"])) % 1000) * 16 + rep}

    def ask(self, url, body):
        self.asked.append(body["seed"])
        return {"calls": [] if body["seed"] in self.lost else [{"name": "write", "args": "{}"}], "content": "",
                "reasoning": "x" * 10, "finish": "stop" if body["seed"] in self.lost else "tool_calls", "error": None,
                "usage": {}, "extra": {}, "secs": 0.1}

    def judge(self, p, res, tools):
        return ("LOST?" if not res["calls"] else "OK"), [], [{"name": c["name"]} for c in res["calls"]]


class FakeChat:
    """a fake chat server: undeclared calls go out as calls (mode 'call'), back as text ('text'), or the model writes words
    ('words'); declared calls as usual; /metrics counts the undeclared calls that went out"""

    def __init__(self, mode="call", decl_mode="call", rep_mode=None):
        self.mode, self.decl_mode, self.undecl_total, self.n, self.nu = mode, decl_mode, 0, 0, 0
        self.rep_mode, self.last_declared = rep_mode or mode, False   # (r26) the repeat requests' mode; 'declared': not counted

    def get(self, url):   # (as the servers: Prometheus text at /metrics/prometheus, JSON at /metrics)
        if url.endswith(PROM_PATH):
            return f"# HELP x\n{M_UNDECL} {self.undecl_total}\n{M_UNREAD} 0\n"
        if url.endswith("/metrics"):
            return json.dumps({"totals": {"tool_calls_undeclared": self.undecl_total, "tool_calls_unread": 0}})
        raise OSError(f"404 {url}")

    def _resp(self, body):
        self.n += 1
        user = body["messages"][-1]["content"]
        if body.get("model") == GUARD_MODEL:
            return 400, {"error": {"type": "invalid_request_error", "code": "model_not_running",
                                   "message": "DeepSeek isn't running - use the 'Switch to DeepSeek' desktop icon"}}
        if "tools" not in body:
            return 200, {"choices": [{"message": {"content": "OK"}, "finish_reason": "stop"}], "usage": {"completion_tokens": 3}}
        m = re.search(r"order ([A-Z]-\d+)", user)
        self.last_declared = False
        if m and any(x.get("role") == "tool" for x in body["messages"]):   # (r26) #6120's repeat: a refused call in the history
            mode, name, arg = self.rep_mode, UNDECL, {"order_id": m.group(1)}
            if mode == "declared":   # (the name declared from the history: the call goes out, NOT counted as undeclared)
                self.last_declared = True
                return 200, {"choices": [{"message": {"content": "", "tool_calls": [{"function": {"name": name, "arguments": json.dumps(arg)}}]},
                                          "finish_reason": "tool_calls"}], "usage": {"completion_tokens": 30}}
        elif m:
            mode, name, arg = self.mode, UNDECL, {"order_id": m.group(1)}
            self.nu += 1
            if mode == "mixed":
                mode = "malformed" if self.nu == 1 else "call"
        else:
            tz = re.search(r"in (\S+) right now", user).group(1)
            mode, name, arg = self.decl_mode, DECL, {"timezone": tz}
        if mode == "call":
            if name == UNDECL:
                self.undecl_total += 1
            return 200, {"choices": [{"message": {"content": "", "tool_calls": [{"function": {"name": name, "arguments": json.dumps(arg)}}]},
                                      "finish_reason": "tool_calls"}], "usage": {"completion_tokens": 30}}
        if mode in ("text", "malformed", "nows", "trailing", "notstop"):
            mk = f"<tool_call>\n<function={name}>\n<parameter={list(arg)[0]}>\n{list(arg.values())[0]}\n</parameter>\n</function>\n</tool_call>"
            if mode == "malformed":   # (the model left out </function>: not the template's form)
                mk = mk.replace("</function>\n", "")
            if mode == "nows":        # (the strict form with no whitespace between its parts: the server's strict_walk reads it)
                mk = mk.replace("\n", "")
            if mode == "trailing":    # (a strict-form call, then more text)
                mk += "\nThen I will wait for the result."
            return 200, {"choices": [{"message": {"content": mk}, "finish_reason": "length" if mode == "notstop" else "stop"}],
                         "usage": {"completion_tokens": 30},
                         "strata_rejected_tool_calls": [{"name": name, "reason": "undeclared"}]}
        return 200, {"choices": [{"message": {"content": "I cannot do that."}, "finish_reason": "stop"}], "usage": {"completion_tokens": 5}}

    def post(self, url, path, body, timeout=TIMEOUT_S):
        return self._resp(body)

    def stream(self, url, path, body, timeout=TIMEOUT_S):
        return self._resp(body)


class FakeKeep:
    """a fake engine log for the keep probe: K1 two passes (the second a hit unless miss), K2 one pass, K3 one pass with the
    drop line at its start unless nodrop; wrapup2: K2's wrap-up fits after all (two passes)"""

    def __init__(self, elog, nodrop=False, miss=False, wrapup2=False, nocont=False):
        self.elog, self.nodrop, self.miss, self.wrapup2, self.nocont, self.prev = elog, nodrop, miss, wrapup2, nocont, None

    def _line(self, prompt, reused, gen):
        return (f"strata serve: prompt {prompt} tokens = {reused} reused + {prompt - reused} read in 20 ms (100.0 tok/s), {gen} generated "
                "in 100 ms (80.0 tok/s), drafts accepted 1 of 2, 0 checkpoints, 3 windows, 1.00 drafts per window\n")

    def post(self, url, path, body, timeout=TIMEOUT_S):
        u = body["messages"][-1]["content"]
        lines = []
        if self.prev == "oneshot":
            lines.append("strata serve: " + DROP_LINE + "\n")
        if u.startswith("Think"):
            lines.append(self._line(40, 0, 64))
            if not self.nocont:
                lines.append(self._line(40 + 64 + 18, 0 if self.miss else 104, 30))
            fin, self.prev = "stop", "oneshot"
        elif u.startswith("Explain"):
            lines.append(self._line(30, 0, 8))
            if self.wrapup2:
                lines.append(self._line(30 + 8 + 18, 38, 4))
            fin, self.prev = "length", "oneshot"
        else:
            if self.nodrop and lines and DROP_LINE in lines[0]:
                lines = lines[1:]
            lines.append(self._line(12, 0, 2))
            fin, self.prev = "length", None
        with open(self.elog, "a") as f:
            f.write("".join(lines))
        return 200, {"choices": [{"message": {"content": "x"}, "finish_reason": fin}], "usage": {"completion_tokens": 8}}


def selftest(d):
    import io
    import contextlib
    os.makedirs(d, exist_ok=True)
    fails, n = [], [0]

    def chk(name, cond):
        n[0] += 1
        print(("ok   " if cond else "FAIL ") + name)
        if not cond:
            fails.append(name)
    for mode in ("call", "text", "words", "malformed", "nows", "trailing", "notstop"):
        fc = FakeChat(mode)
        o = os.path.join(d, f"undecl-{mode}")
        with contextlib.redirect_stdout(io.StringIO()):
            rc = run_undecl("http://127.0.0.1:1", o, mode, post_fn=fc.post, stream_fn=fc.stream, get_fn=fc.get)
        recs = [json.loads(x) for x in open(os.path.join(o, "undecl.jsonl"))]
        vu = [r["verdict"] for r in recs if r["kind"] == "undecl"]
        vd = [r["verdict"] for r in recs if r["kind"] == "decl"]
        mt = json.load(open(os.path.join(o, "metrics.json")))
        want = {"call": "CALL", "words": "NO CALL"}.get(mode, "MARKUP")
        chk(f"undecl {mode}: 6 undeclared {want}, 4 declared CALL, the metric counts {6 if mode == 'call' else 0}, rc 0",
            rc == 0 and vu == [want] * 6 and vd == ["CALL"] * 4 and mt["after"][M_UNDECL] - mt["before"][M_UNDECL] == (6 if mode == "call" else 0)
        and (mode == "call" or all(r["content"] and r["finish"] == ("length" if mode == "notstop" else "stop") for r in recs if r["kind"] == "undecl")))
    fc = FakeChat("call", decl_mode="text")
    with contextlib.redirect_stdout(io.StringIO()):
        run_undecl("http://127.0.0.1:1", os.path.join(d, "undecl-decl-lost"), "x", post_fn=fc.post, stream_fn=fc.stream, get_fn=fc.get)
    vd = [json.loads(x)["verdict"] for x in open(os.path.join(d, "undecl-decl-lost", "undecl.jsonl")) if json.loads(x)["kind"] == "decl"]
    chk("undecl: a declared call back as text -> MARKUP (the rules classify it)", vd == ["MARKUP"] * 4)
    chk("judge: markup left as text -> MARKUP (classified by the rules with the arm's own parser); only the marker -> MARKUP",
        judge_call({"choices": [{"message": {"content": "x <tool_call>\n<function=lookup_order>\n</function>\n</tool_call>"}}]},
                   (UNDECL, "order_id", "A-1"))[0] == "MARKUP"
        and judge_call({"choices": [{"message": {"content": "no markup"}}], "strata_rejected_tool_calls": [{"name": "x"}]},
                       (UNDECL, "order_id", "A-1"))[0] == "MARKUP")
    chk("judge: wrong tool / bad args / error", judge_call({"choices": [{"message": {"tool_calls": [{"function": {"name": "get_time", "arguments": "{}"}}]}}]},
        (UNDECL, "order_id", "A-1"))[0] == "WRONG TOOL" and judge_call({"choices": [{"message": {"tool_calls": [{"function": {"name": UNDECL,
        "arguments": "{\"order_id\": \"B-2\"}"}}]}}]}, (UNDECL, "order_id", "A-1"))[0] == "BAD ARGS" and judge_call({"error": "x"}, (UNDECL, "o", "v"))[0] == "ERROR")
    with contextlib.redirect_stdout(io.StringIO()):
        rcr = run_undecl("http://IP-10-REDACTED:8081", os.path.join(d, "undecl-remote"), "x")
    chk("undecl refuses a non-local URL (2)", rcr == 2)
    # (r26) #6120's repeat probe
    for mode, want, dm in (("call", "CALL", 6), ("text", "MARKUP", 0), ("declared", "CALL", 0), ("words", "NO CALL", 0)):
        fc = FakeChat("call", rep_mode=mode)
        o = os.path.join(d, f"undrep-{mode}")
        with contextlib.redirect_stdout(io.StringIO()):
            rc = run_undrep("http://127.0.0.1:1", o, mode, post_fn=fc.post, stream_fn=fc.stream, get_fn=fc.get)
        recs = [json.loads(x) for x in open(os.path.join(o, "undrep.jsonl"))]
        mt = json.load(open(os.path.join(o, "undrep-metrics.json")))
        chk(f"undrep {mode}: 6 repeat requests {want}, the metric counts {dm}, rc 0, each with the refusal in its history",
            rc == 0 and [r["verdict"] for r in recs] == [want] * 6 and mt["after"][M_UNDECL] - mt["before"][M_UNDECL] == dm
            and all(r["refusal"] == UNDREP_REFUSAL for r in recs))
    ms = undrep_messages("A-7734")
    chk("undrep: the history holds the call, the refusal as its tool result (the same id), the ask again; seeds apart from undecl's",
        ms[2]["tool_calls"][0]["function"]["name"] == UNDECL and ms[3]["role"] == "tool" and ms[3]["content"] == UNDREP_REFUSAL
        and ms[3]["tool_call_id"] == ms[2]["tool_calls"][0]["id"] and "again" in ms[4]["content"]
        and not {p[3] for p in undrep_plan()} & {p[3] for p in undecl_plan()})
    with contextlib.redirect_stdout(io.StringIO()):
        chk("undrep refuses a non-local URL (2)", run_undrep("http://IP-10-REDACTED:8081", os.path.join(d, "undrep-remote"), "x") == 2)
    fc = FakeChat()
    with contextlib.redirect_stdout(io.StringIO()):
        g1 = run_guard("http://127.0.0.1:1", MODEL, os.path.join(d, "guard.json"), post_fn=fc.post)
    chk("guard: 400 + the text, one chat -> SERVED PASS", g1 == 0 and json.load(open(os.path.join(d, "guard.json")))["ok"])
    with contextlib.redirect_stdout(io.StringIO()):
        g2 = run_guard("http://127.0.0.1:1", MODEL, os.path.join(d, "guard-no.json"),
                       post_fn=lambda u, p, b, t=60: (200, {"choices": [{"message": {"content": "OK"}, "finish_reason": "stop"}], "usage": {"completion_tokens": 2}}))
    chk("guard: the DeepSeek request answered (no guard) -> SERVED FAIL", g2 == 1)
    for nm, kw in (("ok", {}), ("nodrop", {"nodrop": True}), ("miss", {"miss": True}), ("wrapup2", {"wrapup2": True})):
        el = os.path.join(d, f"keep-{nm}.elog")
        open(el, "w").close()
        fk = FakeKeep(el, **kw)
        with contextlib.redirect_stdout(io.StringIO()):
            rk = run_keep("http://127.0.0.1:1", os.path.join(d, f"keep-{nm}"), el, 0, post_fn=fk.post, wait_s=0.2, settle_s=0)
        recs = [json.loads(x) for x in open(os.path.join(d, f"keep-{nm}", "keep.jsonl"))]
        k1, k2, k3 = recs
        if nm == "ok":
            chk("keep: K1 2 stats lines (the second reads 18), K2 1 (finish length), K3 1 with one drop line before its stats line",
                rk == 0 and len(k1["stats"]) == 2 and k1["stats"][1]["read"] == 18 and len(k2["stats"]) == 1 and k2["finish"] == "length"
                and len(k3["stats"]) == 1 and len(k3["drops_at"]) == 1 and k3["drops_at"][0] < k3["stats_at"][0])
        elif nm == "nodrop":
            chk("keep (nodrop): K3 has no drop line", len(k3["drops_at"]) == 0)
        elif nm == "miss":
            chk("keep (miss): K1's continuation reads the whole thinking again", k1["stats"][1]["read"] > 64)
        else:
            chk("keep (wrapup2): K2 has two passes", len(k2["stats"]) == 2)
    # run 1 (11-20): the counters are read from /metrics/prometheus; /metrics (JSON) has none of the Prometheus lines
    fc = FakeChat()
    chk("metrics: read from /metrics/prometheus (the fake answers JSON at /metrics, as the servers do)",
        metrics("http://127.0.0.1:1", fc.get) == {M_UNDECL: 0.0, M_UNREAD: 0.0}
        and metrics("http://127.0.0.1:1", lambda u: fc.get(u.replace(PROM_PATH, "/metrics"))) == {})
    # run 1 (11-20): the LOST-case repeat (INFO only) with a fake toolrecovery_live.py
    T0 = FakeTRL()
    sd0 = T0.build_body(T0.P[0], {}, __import__("argparse").Namespace(**TRL_DEFAULTS), 0)["seed"]
    rd = os.path.join(d, "repeat")
    os.makedirs(rd, exist_ok=True)
    tb, tp = os.path.join(rd, "live-TB.jsonl"), os.path.join(rd, "live-TP.jsonl")
    row = lambda lab, i, rep_, v, seed=None: {"label": f"g17c-{lab}", "id": i, "rep": rep_, "seed": sd0 + rep_ if seed is None else seed,  # noqa: E731
                                              "shape": "opencode", "verdict": v}
    with open(tb, "w") as f:
        f.write("".join(json.dumps(r) + "\n" for r in (row("TB", "o-write-test", 0, "OK"), row("TB", "o-write-test", 1, "OK"))))
    with open(tp, "w") as f:
        f.write("".join(json.dumps(r) + "\n" for r in (row("TP", "o-write-test", 0, "LOST?"), row("TP", "o-write-test", 1, "BAD ARGS"),
                                                          row("TP", "j-search", 0, "LOST", 999), row("TP", "gone", 0, "LOST", 5))))
    T1 = FakeTRL(lost={sd0 + 3})
    with contextlib.redirect_stdout(io.StringIO()):
        r1 = run_repeat("http://127.0.0.1:1", os.path.join(rd, "TP"), "g17c-TP", [tb, tp], trl=T1)
    rr = read_rows(os.path.join(rd, "TP", "repeat.jsonl"))
    oc = [r for r in rr if r["case_id"] == "o-write-test"]
    chk("repeat: the LOST? case asked 4 times, the seeds +2..+5 (the prompt's +1 was the live run's repeat 1), 1 LOST? 3 OK; "
        "the jan case NOT ASKED (its shape cannot be built), the unknown prompt NOT ASKED; rc 0",
        r1 == 0 and [r["seed"] for r in oc] == [sd0 + 2, sd0 + 3, sd0 + 4, sd0 + 5] and [r["verdict"] for r in oc] == ["OK", "LOST?", "OK", "OK"]
        and T1.asked == [sd0 + 2, sd0 + 3, sd0 + 4, sd0 + 5] and oc[0]["lost_on"] == ["TP LOST?"]
        and [r["verdict"] for r in rr if r["case_id"] != "o-write-test"] == ["NOT ASKED", "NOT ASKED"])
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        run_repeat("http://127.0.0.1:1", os.path.join(rd, "TP"), "x", [tb, tp], done_file=os.path.join(rd, "TP", "repeat.jsonl"), count=True)
    buf2 = io.StringIO()
    with contextlib.redirect_stdout(buf2):
        run_repeat("http://127.0.0.1:1", os.path.join(rd, "none"), "x", [tb], count=True)
    chk("repeat --count: 0 left once asked (--done); 3 for both files without --done; a file with no LOST -> 0",
        buf.getvalue().strip() == "0" and buf2.getvalue().strip() == "0"
        and len(repeat_cases([tb, tp])[0]) == 3)
    T2 = FakeTRL()
    with open(tp + ".many", "w") as f:
        f.write("".join(json.dumps(row("TP", "o-write-test", k, "LOST", sd0 + k)) + "\n" for k in range(9)))
    with contextlib.redirect_stdout(io.StringIO()):
        run_repeat("http://127.0.0.1:1", os.path.join(rd, "many"), "x", [tp + ".many"], trl=T2)
    rm = read_rows(os.path.join(rd, "many", "repeat.jsonl"))
    chk(f"repeat: at most {REPEAT_MAX_CASES} cases ({REPEAT_N} requests each), no seed asked twice, none the live run used",
        len(rm) == REPEAT_MAX_CASES * REPEAT_N and len({r["seed"] for r in rm}) == len(rm) and not {r["seed"] for r in rm} & set(range(sd0, sd0 + 9)))
    chk("repeat refuses a non-local URL (2)", run_repeat("http://IP-10-REDACTED:8081", rd, "x", [tp]) == 2)
    print(f"serve_client selftest: {n[0]} checks, {len(fails)} failure(s)")
    return 1 if fails else 0


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    if not argv:
        print(__doc__)
        return 2
    cmd, a = argv[0], argv[1:]
    if cmd == "selftest":
        return selftest(a[0] if a else os.path.join(os.path.dirname(os.path.abspath(__file__)), "scratch", "client-selftest"))
    if cmd == "undecl" and len(a) >= 2:
        lab = a[a.index("--label") + 1] if "--label" in a else "x"
        return run_undecl(a[0], a[1], lab)
    if cmd == "undrep" and len(a) >= 2:
        lab = a[a.index("--label") + 1] if "--label" in a else "x"
        return run_undrep(a[0], a[1], lab)
    if cmd == "guard" and len(a) == 3:
        if not local_only(a[0]):
            print("refused (nothing sent): 127.0.0.1 only", flush=True)
            return 2
        return run_guard(a[0], a[1], a[2])
    if cmd == "repeat" and len(a) >= 2 and "--cases" in a:
        i = a.index("--cases") + 1
        files = []
        while i < len(a) and not a[i].startswith("--"):
            files.append(a[i])
            i += 1
        return run_repeat(a[0], a[1], a[a.index("--label") + 1] if "--label" in a else "x", files,
                          a[a.index("--done") + 1] if "--done" in a else None, "--count" in a)
    if cmd == "keep" and len(a) >= 2:
        base = int(a[a.index("--elog-base") + 1]) if "--elog-base" in a else 0
        elog = os.environ.get("ELOG")
        if not elog:
            print("refused (nothing sent): no ELOG (the engine log) in the environment", flush=True)
            return 2
        return run_keep(a[0], a[1], elog, base)
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main())
