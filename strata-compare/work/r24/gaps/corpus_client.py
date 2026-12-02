#!/usr/bin/env python3
"""corpus_client.py URL OUTDIR --plan REQPLAN --corpus-plan CPLAN --label L --elog-base N [--seeded-limit-s S] - B1's client
(r24, written 2026-11-13 at the desk; NOT RUN against a server - only `selftest`, on synthetic data with a stub stream).
Karl 11-13: B1 = the 6 seeded confirmation requests (R1-s1 = R1-verify20k is the long-research request) and then the
private corpus's requests in their recorded order (DS Harness + Jan only): the full corpus in the capture, a slice in the
overhead pair (the corpus plan of r24_rules.py corpusplan says which requests, with their sha256 and time limits).
PRIVATE (Karl 11-13): it reads the corpus (tmp/r24-b1-private/corpus/) and writes only under OUTDIR (B1's private folder);
it prints no corpus text - per request only its name, token counts, finish and timings.
It is work/r23/confirm-0213/confirm_client.py's run() (imported by path, unchanged: every body is sent only when its
sha256 is the plan's and its sampling the standard T 1.0 / 0.95 / 20 / min-p 0.05 with the plan's seed; the raw-ids line
and the engine's stats lines are awaited per request) with two additions:
  - the corpus file's sha256 must be the corpus plan's (else nothing is sent, exit 2); the seeded bodies come from
    confirm0213_rules.build_bodies, the corpus bodies from the corpus file, unchanged;
  - the corpus plan's EXTRA requests (coordinator 11-13: R2-s1 = abrun's research4 R2-report54k, the long-research request,
    a seventh beside the seeded six, in CAP only) are built by confirm0213_rules.abrun_bodies itself (its PLAN extended
    for the call only), checked by its body_problems (the standard sampling, the seed, streamed, no nonce) and sent right
    after the seeded six, each with its own limit;
  - a PER-REQUEST TIME LIMIT (the plan's limit_s; the seeded ones --seeded-limit-s): past it the stream is closed (the
    server cancels the request) and the record says finish "timeout" - such a request does not fail the start (its
    name is in the done line); any other failure does (exit 1).
Exit 0 every request answered or cut at its limit, 1 a request failed, 2 refused (nothing sent).
`corpus_client.py selftest DIR` (DIR under work/r24/gaps/scratch/; no server, no network)."""
import hashlib
import importlib.util
import json
import os
import shutil
import sys
import time
import urllib.request

sys.dont_write_bytecode = True
WS = "/home/USER/ai-speed-testing/strata-compare"
CC = f"{WS}/work/r23/confirm-0213/confirm_client.py"
HERE = os.path.dirname(os.path.abspath(__file__))


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def sha256_file(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 22), b""):
            h.update(b)
    return h.hexdigest()


def limited_post_stream(c2, limits, rules, default_s):
    """c2_client.post_stream with a total deadline per request (by the body's sha256)"""
    def post(url, body, timeout=900):
        lim = limits.get(rules.body_sha(body), default_s)
        req = urllib.request.Request(url.rstrip("/") + "/v1/chat/completions", data=json.dumps(body).encode(),
                                     headers={"Content-Type": "application/json"})
        content, reasoning, usage, finish, err, done, cut = [], [], None, None, None, False, False
        t0 = time.monotonic()
        with urllib.request.urlopen(req, timeout=min(timeout, lim + 60)) as resp:
            for raw in resp:
                if time.monotonic() - t0 > lim:
                    cut = True
                    break
                line = raw.decode("utf-8", "replace").strip()
                if not line.startswith("data:"):
                    continue
                data = line[5:].strip()
                if data == "[DONE]":
                    done = True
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
                    if d.get("reasoning_content"):
                        reasoning.append(d["reasoning_content"])
                    if ch.get("finish_reason"):
                        finish = ch["finish_reason"]
        c, r = "".join(content), "".join(reasoning)
        out = {"prompt_tokens": (usage or {}).get("prompt_tokens"), "completion_tokens": (usage or {}).get("completion_tokens"),
               "finish": "timeout" if cut else (finish if not err else "error"), "done": done, "error": err,
               "wall_s": round(time.monotonic() - t0, 2), "limit_s": lim,
               "content_sha": hashlib.sha256(c.encode()).hexdigest()[:16], "content_chars": len(c),
               "reasoning_sha": hashlib.sha256(r.encode()).hexdigest()[:16], "reasoning_chars": len(r)}
        return out
    return post


def build(reqplan, cplan, rules, work):
    """(plan, bodies, limits, refusal or None)"""
    if sha256_file(cplan["corpus"]) != cplan["corpus_sha256"]:
        return None, None, None, "the corpus file is not the corpus plan's sha256"
    bodies = rules.build_bodies(work, reqplan.get("main") or [])
    want = {r["req_idx"]: r for r in cplan["requests"]}
    with open(cplan["corpus"], encoding="utf-8") as f:
        for line in f:
            if not line.strip():
                continue
            x = json.loads(line)
            if x["req_idx"] in want:
                bodies[want[x["req_idx"]]["name"]] = x["body"]
    missing = [r["name"] for r in cplan["requests"] if r["name"] not in bodies]
    if missing:
        return None, None, None, f"{len(missing)} planned corpus request(s) not in the corpus file"
    ex = cplan.get("extra") or []
    xreqs = []
    if ex:
        keep = rules.PLAN
        try:
            rules.PLAN = tuple(keep) + tuple((e["name"], e["source"], e["of"], int(e["seed"])) for e in ex)
            eb = rules.abrun_bodies([e["name"] for e in ex], work)
        finally:
            rules.PLAN = keep
        for e in ex:
            b = eb.get(e["name"])
            if b is None:
                return None, None, None, f"the extra request {e['name']} ({e['of']}) could not be built"
            bad = rules.body_problems(e["name"], b, int(e["seed"]))
            if bad:
                return None, None, None, f"the extra request {e['name']}: {bad[0]}"
            bodies[e["name"]] = b
            xreqs.append({"name": e["name"], "src": e["source"], "of": e["of"], "workload": e["of"], "seed": int(e["seed"]),
                          "body_sha": rules.body_sha(b), "max_tokens": b.get("max_tokens"), "limit_s": int(e["limit_s"])})
    reqs = list(reqplan["requests"]) + xreqs + [{"name": r["name"], "src": "corpus", "of": f"req {r['req_idx']}",
                                         "workload": f"corpus-s{r['session_idx']}", "seed": r["seed"], "body_sha": r["body_sha"],
                                         "max_tokens": bodies[r["name"]].get("max_tokens")} for r in cplan["requests"]]
    plan = {"plan": "b1", "fields": dict(reqplan["fields"]),
            "b1": list(reqplan["main"]) + [x["name"] for x in xreqs] + [r["name"] for r in cplan["requests"]], "requests": reqs}
    limits = {r["body_sha"]: r["limit_s"] for r in cplan["requests"]}
    limits.update({x["body_sha"]: x["limit_s"] for x in xreqs})
    return plan, bodies, limits, None


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    if argv[:1] == ["selftest"]:
        return selftest(argv[1] if len(argv) > 1 else f"{HERE}/scratch/corpus-client-selftest")
    import argparse
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("url")
    ap.add_argument("out")
    ap.add_argument("--plan", required=True)
    ap.add_argument("--corpus-plan", required=True)
    ap.add_argument("--label")
    ap.add_argument("--elog-base", type=int, default=0)
    ap.add_argument("--seeded-limit-s", type=int, default=600)
    ap.add_argument("--server-log")   # (B1: the server log in the private folder - srv.sh's SRV_LOG_DIR)
    a = ap.parse_args(argv)
    cc = load("confirm_client_b1", CC)
    c2, rules = load("c2_client_b1", cc.C2C), load("confirm0213_rules_b1", cc.RULES)
    work = os.path.join(a.out, "plan-work")
    try:
        plan, bodies, limits, why = build(json.load(open(a.plan)), json.load(open(a.corpus_plan)), rules, work)
    except Exception as e:  # noqa: BLE001
        plan, why = None, f"the bodies could not be built: {type(e).__name__}"
    finally:
        shutil.rmtree(work, ignore_errors=True)
    if plan is None:
        print(f"refused (nothing sent): {why}", flush=True)
        return 2
    for n in plan["b1"][:len(plan["b1"]) - len(limits)]:
        limits.setdefault(rules.body_sha(bodies[n]), a.seeded_limit_s)
    c2.post_stream = limited_post_stream(c2, limits, rules, a.seeded_limit_s)
    slog = c2.server_log(a.label, a.server_log or None)
    rc = cc.run(a.url, a.out, plan, "b1", bodies, slog, os.environ.get("ELOG"), a.elog_base, c2, rules)
    if rc == 2:
        return 2
    recs = [json.loads(x) for x in open(f"{a.out}/rec.jsonl") if x.strip()]
    cut = [r["name"] for r in recs if r.get("finish") == "timeout"]
    bad = [r["name"] for r in recs if r.get("finish") != "timeout" and (r.get("finish") == "error" or r.get("ids") is None
                                                                       or r.get("eng_why") or r.get("eng_off") is None)]
    if len(recs) != len(plan["b1"]):
        bad.append(f"{len(plan['b1']) - len(recs)} request(s) not sent")
    print(f"corpus client: {len(recs)} of {len(plan['b1'])} requests; cut at their limit: {len(cut)} ({', '.join(cut) or 'none'}); "
          f"failed: {len(bad)} ({', '.join(bad) or 'none'})", flush=True)
    return 1 if bad else 0


# ================================================================ the selftest (no server, no network)
def selftest(d):
    os.makedirs(d, exist_ok=True)
    fails = []

    def check(name, ok, info=""):
        print(f"  {'ok  ' if ok else 'FAIL'} {name}" + (f"  [{str(info)[:200]}]" if not ok and info else ""))
        if not ok:
            fails.append(name)
    cc = load("confirm_client_b1", CC)
    rules = load("confirm0213_rules_b1", cc.RULES)
    std = dict(rules.STANDARD)
    rows = []
    for i in range(4):
        b = {"model": "m", "messages": [{"role": "user", "content": f"synthetic {i}"}], "stream": True, "seed": 7600000 + i,
             "max_tokens": 64, **std}
        rows.append({"req_idx": i, "session_idx": 0 if i < 3 else 1, "seed": b["seed"], "body_sha256": rules.body_sha(b), "body": b,
                     "recorded": {"engine_s": 10.0}})
    cf = os.path.join(d, "corpus.jsonl")
    with open(cf, "w") as f:
        f.write("".join(json.dumps(r) + "\n" for r in rows))
    cplan = {"corpus": cf, "corpus_sha256": sha256_file(cf), "requests": [{"name": f"c{r['req_idx']:03d}", "req_idx": r["req_idx"],
             "session_idx": r["session_idx"], "seed": r["seed"], "body_sha": r["body_sha256"], "limit_s": 2} for r in rows[:3]]}
    rp = {"fields": std, "main": [], "requests": []}
    plan, bodies, limits, why = build(rp, cplan, rules, os.path.join(d, "w"))
    check("build: the planned corpus requests in recorded order, bodies unchanged, limits by sha", why is None and plan["b1"] == ["c000", "c001", "c002"]
          and bodies["c001"] == rows[1]["body"] and limits[rows[2]["body_sha256"]] == 2, why)
    check("build: refusals() of the confirmation client accept the corpus plan (sha, seed, sampling)", not cc.refusals(plan, "b1", bodies, rules),
          cc.refusals(plan, "b1", bodies, rules))
    bad = dict(cplan, corpus_sha256="0" * 64)
    check("build: a corpus file that is not the plan's sha256 -> refused", build(rp, bad, rules, os.path.join(d, "w"))[3] is not None)
    # the extra request (R2-s1): built through confirm0213_rules.abrun_bodies with its PLAN extended for the call only
    # (stubbed here: no workload file is read by the selftest)
    seen = {}
    real_ab, real_plan = rules.abrun_bodies, rules.PLAN

    def stub_ab(names, work, _s=seen):
        _s["plan"] = [p[0] for p in rules.PLAN]
        _s["names"] = list(names)
        return {n: {"model": "m", "messages": [{"role": "user", "content": "synthetic report"}], "stream": True, "seed": 7400001,
                    "max_tokens": 4096, **std} for n in names}
    rules.abrun_bodies = stub_ab
    try:
        cx = dict(cplan, extra=[{"name": "R2-s1", "source": "abrun:research4", "of": "R2-report54k", "seed": 7400001, "limit_s": 600}])
        planx, bodx, limx, whyx = build(rp, cx, rules, os.path.join(d, "w"))
        check("build: the extra request R2-s1 after the seeded six, before the corpus, its own limit; the PLAN restored",
              whyx is None and planx["b1"] == ["R2-s1", "c000", "c001", "c002"] and limx[rules.body_sha(bodx["R2-s1"])] == 600
              and "R2-s1" in seen.get("plan", []) and rules.PLAN is real_plan and seen.get("names") == ["R2-s1"], whyx)
        check("build: confirm_client's refusals() accept the extra request (sha, seed, sampling)", not cc.refusals(planx, "b1", bodx, rules),
              cc.refusals(planx, "b1", bodx, rules))
        cbad = dict(cplan, extra=[dict(cx["extra"][0], seed=1)])
        check("build: an extra request whose body has another seed -> refused (body_problems)", build(rp, cbad, rules, os.path.join(d, "w"))[3] is not None)
    finally:
        rules.abrun_bodies = real_ab
    b2 = dict(rows[1]["body"], temperature=0.7)
    check("refusals: a corpus body off the standard sampling is refused by confirm_client's own check",
          bool(cc.refusals(plan, "b1", dict(bodies, c001=b2), rules)))

    class Slow:
        def __init__(self, n, dt):
            self.n, self.dt = n, dt

        def __enter__(self):
            return self

        def __exit__(self, *a):
            return False

        def __iter__(self):
            for k in range(self.n):
                time.sleep(self.dt)
                yield ("data: " + json.dumps({"choices": [{"delta": {"content": "x"}}]}) + "\n").encode()
            yield b"data: [DONE]\n"
    real = urllib.request.urlopen
    try:
        urllib.request.urlopen = lambda req, timeout=None: Slow(30, 0.1)
        post = limited_post_stream(None, {rows[0]["body_sha256"]: 1}, rules, 600)
        r1 = post("http://127.0.0.1:1", rows[0]["body"])
        check("the per-request limit closes a stream past it: finish timeout", r1["finish"] == "timeout" and r1["wall_s"] < 2.5, r1)
        urllib.request.urlopen = lambda req, timeout=None: Slow(3, 0.01)
        r2 = post("http://127.0.0.1:1", rows[0]["body"])
        check("a stream inside its limit ends normally (done)", r2["done"] and r2["finish"] != "timeout", r2)
    finally:
        urllib.request.urlopen = real
    print(f"CORPUS CLIENT SELFTEST {'OK' if not fails else 'FAILED'}: {len(fails)} failure(s)")
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())
