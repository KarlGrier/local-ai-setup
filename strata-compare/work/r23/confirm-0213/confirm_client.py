#!/usr/bin/env python3
"""confirm_client.py URL OUTDIR --plan PLAN --set main|fallback [--label L | --server-log F] [--elog-base N] - the client of
the v0.2.13 port's decode confirmation gap (work/r23/confirm-0213/confirm0213_rules.py, THE REQUESTS). Written 2026-11-10
at the desk; NOT RUN against a server (only `selftest`, on a fake one).

It sends the plan's seeded requests of one start to ONE fresh test server (bringup/lib/with_server.sh: 127.0.0.1:8081,
$ELOG = its engine log) whose config carries STRATA_DEBUG=1 (server.py's raw-ids line) and STRATA_DECODE_TIMING=1:
  - the bodies are rebuilt at the start by confirm0213_rules.build_bodies (abrun.py's and c2_client.py's own code, no
    nonce, the plan's seed) and each must have the plan's sha256 and the standard sampling (T 1.0 / 0.95 / 20 / min-p 0.05),
    else NOTHING is sent (exit 2);
  - the streaming, the raw-ids wait and the log helpers are work/r23/switch-gap/c2_client.py's (imported, not copied);
  - per request: the generated ids (exactly one "[strata] raw ids: [...]" line in the request's server-log slice), the
    finish, the continuation ("thinking budget reached"), and the request's engine-log byte range - the client waits until
    the engine has written the request's stats ("strata serve: prompt N tokens = ..." lines - only that stats form counts,
    one per engine run = 1 + the continuation; the engine prints them right after its DONE line, so they can trail the
    server's raw-ids line), then ENG_SETTLE_S more, before the next request starts;
  - a raw-ids line that does not parse leaves the request without ids (ids_why names it): the record is incomplete, the
    client ends rc 1 and the rules leave the start out.
-> OUTDIR/rec.jsonl (one record a request: name, seed, src, workload, body_sha, prompt / completion tokens, finish, ids,
continuation, think_limit, srv_off, eng_off (relative to --elog-base), eng_runs_seen, error), OUTDIR/server.out,
OUTDIR/engine.out (the engine log from --elog-base).
Exit 0 every request answered with its ids and its engine lines, 1 a request failed / had no raw-ids line / its engine
lines did not come within ENG_WAIT_S, 2 refused (a bad plan, a body that is not the planned one).
`confirm_client.py selftest DIR` (DIR under work/r23/confirm-0213/scratch/; no server, no network: urlopen is a stub).
"""
import importlib.util
import json
import os
import re
import shutil
import sys
import threading
import time
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
WS = "/home/USER/ai-speed-testing/strata-compare"
C2C = f"{WS}/work/r23/switch-gap/c2_client.py"
RULES = os.path.join(HERE, "confirm0213_rules.py")
SCRATCH = os.path.join(HERE, "scratch")
RUN_RE = re.compile(rb"strata serve: prompt \d+ tokens = ")    # an engine run's stats line (its other "prompt" lines do not count)
ENG_WAIT_S = 20.0
ENG_SETTLE_S = 0.5


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def nruns(blob):
    """the engine runs in a byte slice: its 'strata serve: prompt N tokens = ...' stats lines"""
    return len(RUN_RE.findall(blob))


def wait_engine(elog, e0, legs, wait_s=None, settle_s=None):
    """(size, runs seen): wait until the engine log after E0 holds LEGS 'strata serve: prompt N tokens = ...' lines, then
    SETTLE_S more (its stats lines follow that line at once), or until WAIT_S passed"""
    wait_s = ENG_WAIT_S if wait_s is None else wait_s
    settle_s = ENG_SETTLE_S if settle_s is None else settle_s
    if not elog or e0 is None:
        return None, 0
    t = time.monotonic() + wait_s
    while True:
        with open(elog, "rb") as f:
            f.seek(e0)
            n = nruns(f.read())
        if n >= legs:
            time.sleep(settle_s)
            break
        if time.monotonic() > t:
            break
        time.sleep(0.2)
    with open(elog, "rb") as f:
        f.seek(e0)
        got = f.read()
    return e0 + len(got), nruns(got)


def refusals(plan, set_, bodies, rules):
    bad = []
    if plan.get("fields") != rules.STANDARD:
        bad.append(f"the plan's fields {plan.get('fields')} are not the standard sampling")
    by = {r["name"]: r for r in plan.get("requests", [])}
    names = plan.get(set_) or []
    if not names:
        bad.append(f"the plan has no '{set_}' requests")
    for n in names:
        r, b = by.get(n), bodies.get(n)
        if r is None or b is None:
            bad.append(f"{n}: not in the plan / not built")
            continue
        if rules.body_sha(b) != r.get("body_sha"):
            bad.append(f"{n}: the rebuilt body's sha256 is not the plan's")
        bad += rules.body_problems(n, b, r.get("seed"))
    return bad


def run(url, out, plan, set_, bodies, slog, elog, ebase, c2, rules):
    os.makedirs(out, exist_ok=True)
    bad = refusals(plan, set_, bodies, rules)
    if bad:
        print("refused (nothing sent): " + "; ".join(bad), flush=True)
        return 2
    by = {r["name"]: r for r in plan["requests"]}
    rc = 0
    for n in plan[set_]:
        r, b = by[n], bodies[n]
        s0, e0 = c2.size(slog), c2.size(elog)
        rec = {"name": n, "seed": r["seed"], "src": r.get("src"), "workload": r.get("workload"), "max_tokens": r.get("max_tokens"),
               "body_sha": r["body_sha"]}
        try:
            rec.update(c2.post_stream(url, b))
        except Exception as e:  # noqa: BLE001
            rec.update(finish="error", error=f"{type(e).__name__}: {e}"[:300])
        s1 = c2.wait_raw(slog, s0) if rec.get("finish") != "error" else c2.size(slog)
        sl = ""
        if slog and s0 is not None and s1 is not None:
            with open(slog, "rb") as f:
                f.seek(s0)
                sl = f.read(s1 - s0).decode("utf-8", "replace")
        raws = [x for x in sl.splitlines() if x.startswith(c2.RAW)]
        if len(raws) == 1:
            try:
                rec["ids"] = [int(x) for x in json.loads(raws[0][len(c2.RAW):].strip())]
            except (ValueError, TypeError) as e:
                rec["ids"] = None
                rec["ids_why"] = f"the raw-ids line does not parse ({type(e).__name__})"
        else:
            rec["ids"] = None
            rec["ids_why"] = f"{len(raws)} raw-ids lines in the request's server-log slice"
        rec["continuation"] = bool(c2.WRAP_RE.search(sl))
        lm = c2.LIMIT_RE.search(sl)
        rec["think_limit"] = int(lm.group(1)) if lm else None
        if c2.LOST in sl:
            rec["error"] = (rec.get("error") or "") + " [the lost-answer line]"
            rec["finish"] = "error"
        legs = 1 + (1 if rec["continuation"] else 0)
        e1, seen = wait_engine(elog, e0, legs) if rec.get("finish") != "error" else (c2.size(elog), 0)
        rec["eng_runs_seen"] = seen
        rec["srv_off"] = [s0, s1] if s0 is not None and s1 is not None else None
        rec["eng_off"] = [e0 - ebase, e1 - ebase] if e0 is not None and e1 is not None else None
        if rec.get("finish") != "error" and seen < legs:
            rec["eng_why"] = f"{seen} of {legs} engine stats line(s) within {ENG_WAIT_S:.0f} s"
        if rec.get("finish") == "error" or rec["ids"] is None or rec.get("eng_why") or rec["eng_off"] is None:
            rc = 1
        with open(f"{out}/rec.jsonl", "a") as f:
            f.write(json.dumps(rec) + "\n")
        print(f"{n}: seed {r['seed']}, {rec.get('prompt_tokens')} prompt, {rec.get('completion_tokens')} tokens "
              f"({rec.get('finish')}), {len(rec['ids']) if rec['ids'] is not None else 'NO'} ids, continuation "
              f"{rec['continuation']}, {seen} engine run(s)" + (f", ERROR {rec['error']}" if rec.get("error") else "")
              + (f", {rec['eng_why']}" if rec.get("eng_why") else ""), flush=True)
    for src, dst, off in ((slog, "server.out", 0), (elog, "engine.out", ebase)):
        if src and os.path.exists(src):
            with open(src, "rb") as f, open(f"{out}/{dst}", "wb") as g:
                f.seek(off)
                g.write(f.read())
    print(f"done: {sum(1 for _ in open(f'{out}/rec.jsonl'))} of {len(plan[set_])} requests ({set_}); server.out / engine.out "
          "copied", flush=True)
    return rc


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    if argv[:1] == ["selftest"]:
        return selftest(argv[1] if len(argv) > 1 else f"{SCRATCH}/client-selftest")
    import argparse
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("url")
    ap.add_argument("out")
    ap.add_argument("--plan", required=True)
    ap.add_argument("--set", default="main", choices=("main", "fallback"))
    ap.add_argument("--label")
    ap.add_argument("--server-log")
    ap.add_argument("--elog-base", type=int, default=0)
    a = ap.parse_args(argv)
    try:
        plan = json.load(open(a.plan))
    except (OSError, ValueError) as e:
        print(f"refused: the plan {a.plan}: {e}")
        return 2
    c2, rules = load("c2_client_cc", C2C), load("confirm0213_rules_cc", RULES)
    work = os.path.join(a.out, "plan-work")
    try:
        bodies = rules.build_bodies(work, plan.get(a.set) or [])
    except Exception as e:  # noqa: BLE001
        print(f"refused (nothing sent): the bodies could not be built: {type(e).__name__}: {e}"[:300])
        return 2
    finally:
        shutil.rmtree(work, ignore_errors=True)
    slog = c2.server_log(a.label, a.server_log)
    if slog is None:
        print("WARNING: no server log found (--label / --server-log): no ids can be read", flush=True)
    return run(a.url, a.out, plan, a.set, bodies, slog, os.environ.get("ELOG"), a.elog_base, c2, rules)


# ================================================================ the stub selftest (no server, no network)
class Fake:
    """server.py + engine: per request deterministic ids from (seed, thinking); the server's lines at once, the engine's
    stats lines LATE (a timer: they trail the raw-ids line, as the engine prints them after its DONE line)"""
    def __init__(self, slog, elog, c2, late_s=0.6, drop_engine_at=None, bad_raw_at=None):
        self.slog, self.elog, self.c2, self.late_s, self.drop, self.reqs = slog, elog, c2, late_s, drop_engine_at, []
        self.bad_raw = bad_raw_at
        self.timers = []

    def __call__(self, req, timeout=None):
        import io
        b = json.loads(req.data.decode())
        self.reqs.append(b)
        n = len(self.reqs)
        think = (b.get("chat_template_kwargs") or {}).get("enable_thinking") is True   # (the one with a continuation)
        ids = [b["seed"] % 1000 + i for i in range(9 if think else 5)]
        with open(self.slog, "a") as f:
            if think:
                f.write("[strata] thinking budget reached (1024 tokens): wrapping up the thinking\n")
            f.write(f"[strata] done: {len(ids)} tokens in 1 s (9.0 tok/s) (length, cancel=False)\n")
            f.write(f"{self.c2.RAW}{ids}\n" if n != self.bad_raw else f"{self.c2.RAW}[1, 2, 3\n")   # (a cut line)
        with open(self.elog, "a") as f:   # (at once: an engine line that starts like the stats line but is not one)
            f.write("strata serve: prompt experts: v2 kernels for the prompt's expert rows (mock)\n")
        legs = 2 if think else 1

        def eng():
            with open(self.elog, "a") as f:
                for k in range(legs):
                    f.write("strata decode timing: 40 windows, avg T 4.00, 3.00 tokens/window, 20.00 ms/window = adapt wait 0.01 + "
                            "verify 17.60 (GPU-reach wait 9.00 + per-layer host 8.59 [plan 0.10 actq 0.00 jobs 0.03 CPU 8.46] + "
                            "stage 0.01) + commit/emit 0.02 + draft 2.35 + adapt join 0.00 + other 0.02; per layer-window: CPU "
                            "experts 8.10 (10.50 entries), VRAM hits 30.00, PCIe 3.70; 24.0 swaps/window\n")
                    f.write(f"strata serve: prompt 40 tokens = 0 reused + 40 read in 10 ms (4000.0 tok/s), 120 generated in 800 ms "
                            f"(150.0 tok/s), drafts accepted 80 of 120, 1 checkpoints, 40 windows, 3.00 drafts per window\n")
        if n != self.drop:
            tm = threading.Timer(self.late_s, eng)
            tm.start()
            self.timers.append(tm)
        ev = [{"choices": [{"delta": {"content": "x"}}]},
              {"choices": [{"delta": {}, "finish_reason": "tool_calls" if b.get("tools") else "length"}],
               "usage": {"prompt_tokens": 40, "completion_tokens": len(ids)}}]

        class Resp(io.BytesIO):
            def __enter__(self):
                return self

            def __exit__(self, *a):
                return False
        return Resp(("".join(f"data: {json.dumps(e)}\n\n" for e in ev) + "data: [DONE]\n").encode())


def selftest(base):
    global ENG_WAIT_S
    root = os.path.realpath(SCRATCH)
    if not os.path.realpath(base).startswith(root + os.sep):
        print(f"selftest writes only under {root}")
        return 2
    shutil.rmtree(base, ignore_errors=True)
    os.makedirs(base)
    c2, rules = load("c2_client_cs", C2C), load("confirm0213_rules_cs", RULES)
    c2.RAW_WAIT_S = 2.0
    ok = True

    def chk(what, cond):
        nonlocal ok
        print(f"{'ok  ' if cond else 'FAIL'} {what}", flush=True)
        ok = ok and bool(cond)
    std = dict(rules.STANDARD)
    bodies = {"think-s1": {"model": "x", "messages": [{"role": "user", "content": "prove"}], "max_tokens": 64, "stream": True,
                           "stream_options": {"include_usage": True}, **std, "presence_penalty": 0.0, "seed": 7100001,
                           "chat_template_kwargs": {"enable_thinking": True}},
              "R4-s1": {"model": "x", "messages": [{"role": "user", "content": "agent"}], "max_tokens": 64, "stream": True,
                        "stream_options": {"include_usage": True}, **std, "reasoning_effort": "medium", "seed": 7400001,
                        "tools": [{"type": "function", "function": {"name": "web_search"}}]},
              "code-s1": {"model": "x", "messages": [{"role": "user", "content": "code"}], "max_tokens": 64, "stream": True,
                          "stream_options": {"include_usage": True}, **std, "seed": 7100001,
                          "chat_template_kwargs": {"enable_thinking": False}}}
    plan = {"fields": std, "main": ["think-s1", "code-s1", "R4-s1"], "fallback": ["R4-s1"],
            "requests": [{"name": n, "seed": b["seed"], "src": "test", "workload": n, "max_tokens": 64,
                          "body_sha": rules.body_sha(b)} for n, b in bodies.items()]}
    real = urllib.request.urlopen
    try:
        for name, kw, set_ in (("clean", {}, "main"), ("noeng", {"drop_engine_at": 2}, "main"), ("fb", {}, "fallback"),
                               ("badraw", {"bad_raw_at": 1}, "main")):
            d = f"{base}/{name}"
            os.makedirs(d)
            slog, elog = f"{d}/server.log", f"{d}/engine.log"
            open(slog, "w").write("[strata] sampling defaults\n")
            open(elog, "w").write("strata serve: STRATA_ADAPT_FETCH=2: the PCIe share takes (start)\n")
            base_off = os.path.getsize(elog)
            if name == "noeng":
                ENG_WAIT_S = 1.5
            fake = Fake(slog, elog, c2, **kw)
            urllib.request.urlopen = fake
            rc = run("http://127.0.0.1:1", f"{d}/out", plan, set_, bodies, slog, elog, base_off, c2, rules)
            for t in fake.timers:
                t.join()
            ENG_WAIT_S = 20.0
            recs = [json.loads(x) for x in open(f"{d}/out/rec.jsonl")]
            if name == "clean":
                eo = open(f"{d}/out/engine.out", "rb").read()
                per = [nruns(eo[r["eng_off"][0]:r["eng_off"][1]]) for r in recs]
                chk(f"clean: exit {rc}, 3 records in the plan's order with ids; the engine lines that came 0.6 s AFTER the raw-ids "
                    f"line are inside each request's own slice (runs per slice {per}: the thinking one 2, the others 1); a "
                    f"non-stats 'strata serve: prompt' line written at once did not end the wait",
                    rc == 0 and [r["name"] for r in recs] == ["think-s1", "code-s1", "R4-s1"] and all(r["ids"] for r in recs)
                    and per == [2, 1, 1] and recs[0]["continuation"] and recs[2]["finish"] == "tool_calls")
                chk("clean: the bodies sent are the planned ones byte for byte (seed, sampling, tools), in order",
                    [rules.body_sha(b) for b in fake.reqs] == [rules.body_sha(bodies[n]) for n in ("think-s1", "code-s1", "R4-s1")])
                rr = rules.parse_runs(eo[recs[0]["eng_off"][0]:recs[0]["eng_off"][1]].decode())
                chk("clean: the rules' parser reads each slice's runs with their decode-timing lines",
                    len(rr) == 2 and all(x["timing"] and x["timing"]["windows"] == 40 for x in rr))
            elif name == "noeng":
                chk(f"no engine lines for the 2nd request: exit {rc}, that record names it, the others complete",
                    rc == 1 and recs[1].get("eng_why", "").startswith("0 of 1 engine stats line") and recs[2]["eng_runs_seen"] == 1)
            elif name == "fb":
                chk(f"the fallback set: exit {rc}, only R4-s1 sent", rc == 0 and [r["name"] for r in recs] == ["R4-s1"]
                    and len(fake.reqs) == 1)
            else:
                chk(f"a raw-ids line that does not parse: exit {rc}, that request has no ids and names why, the others complete",
                    rc == 1 and recs[0]["ids"] is None and recs[0]["ids_why"].startswith("the raw-ids line does not parse")
                    and recs[1]["ids"] and recs[2]["ids"])
        d = f"{base}/refused"
        os.makedirs(d)
        fake = Fake(f"{d}/s.log", f"{d}/e.log", c2)
        open(f"{d}/s.log", "w").write("")
        open(f"{d}/e.log", "w").write("")
        urllib.request.urlopen = fake
        bad = dict(bodies, **{"code-s1": dict(bodies["code-s1"], max_tokens=65)})
        rc1 = run("http://127.0.0.1:1", f"{d}/o1", plan, "main", bad, f"{d}/s.log", f"{d}/e.log", 0, c2, rules)
        bad2 = dict(bodies, **{"R4-s1": dict(bodies["R4-s1"], temperature=0.6)})
        plan2 = json.loads(json.dumps(plan))
        next(r for r in plan2["requests"] if r["name"] == "R4-s1")["body_sha"] = rules.body_sha(bad2["R4-s1"])
        rc2 = run("http://127.0.0.1:1", f"{d}/o2", plan2, "main", bad2, f"{d}/s.log", f"{d}/e.log", 0, c2, rules)
        chk(f"a body that is not the planned one (exit {rc1}), or one off the standard sampling even with a matching sha (exit "
            f"{rc2}): refused, nothing sent", rc1 == 2 and rc2 == 2 and not fake.reqs)
    finally:
        urllib.request.urlopen = real
    print("CONFIRM CLIENT SELFTEST " + ("OK" if ok else "FAILED"))
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
