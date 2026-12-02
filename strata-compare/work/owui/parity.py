#!/usr/bin/python3 -I
"""parity.py [PROMPT ...] - Karl 12-01: Jan vs Open WebUI (as Conduit sends) parity test, plus Open WebUI's built-in
web search vs Jan's web-search server.

Arms (per prompt):
  A jan    Jan's request shape: its four active MCP servers started exactly as Jan's mcp_config.json starts them (stdio),
           every tool offered under its own name, Jan's default assistant instructions as the system message, Jan's
           assistant parameters (sampling 1.0 / 0.95 / 20 / min-p 0.05, reasoning effort medium), max_tokens 4096,
           tool_choice auto, straight to Strata on 127.0.0.1:8080 (Jan's provider); the tool loop runs the calls.
  B owui   Open WebUI the way Conduit sends: a saved chat, a session id, memory on, the same four servers selected
           (tool_ids), Open WebUI's built-in web search off.
  C builtin (web prompts only) Open WebUI with its built-in web search on (SearXNG) instead of Jan's web server; the
           other three servers selected.
Per run: the tools called (name + arguments), each tool result (saved in full to sb-parity/, shown shortened), the
prompt tokens of every request to Strata, seconds, the answer. LDR test jobs are cancelled right after the progress
check. Results: work/owui/sb-parity/<prompt>-<arm>.json (raw; never exported) + a summary on stdout.
Keys: Karl's Open WebUI API key via owui-admin.py; nothing secret is printed.
"""
import importlib.machinery
import importlib.util
import itertools
import json
import os
import re
import subprocess
import sys
import time
import urllib.request
from pathlib import Path

sys.dont_write_bytecode = True
W = Path("/home/USER/ai-speed-testing/strata-compare/work/owui")
OUT = W / "sb-parity"
JAN = Path.home() / ".local/share/Jan/data"
STRATA = "http://127.0.0.1:8080"
_direct = urllib.request.build_opener(urllib.request.ProxyHandler({}))


def load(name, path):
    ld = importlib.machinery.SourceFileLoader(name, str(path))
    m = importlib.util.module_from_spec(importlib.util.spec_from_loader(name, ld))
    ld.exec_module(m)
    return m


T = load("owui_tests", W / "owui-tests.py")          # chat_turn (Conduit's shape), owui-admin inside
JAN_SERVERS = {"deep-research": "research", "web-search": "web", "calculator": "calc", "code": "code"}
ALL_TOOL_IDS = ["server:mcp:%s" % s for s in ("research", "web", "calc", "code")]
NO_WEB_TOOL_IDS = ["server:mcp:%s" % s for s in ("research", "calc", "code")]
PROMPTS = {
    "web": "What is the latest stable version of the Linux kernel, and when was it released? Search the web.",
    "fetch": "Fetch https://www.python.org/downloads/ and tell me which Python version is the newest release listed there.",
    "web2": "Search the web: how tall is Mount Kilimanjaro, in metres?",
    "calc": "Use the calculator: what is 37.5% of 2,846.40, plus 19.99? Give the exact result.",
    "code": "In the public GitHub project tqdm/tqdm, what is the default value of the mininterval parameter? "
            "Check the source code.",
    "ldr": "Start a quick research job (research_quick) on 'At what temperature does water boil at 2,000 m altitude?'. "
           "Tell me its job id, then check its progress once with research_status and tell me the state.",
}
WEB_PROMPTS = ("web", "fetch", "web2")


def metrics_requests():
    with _direct.open(STRATA + "/metrics", timeout=10) as r:
        return json.loads(r.read()).get("requests", [])


def idle_wait(max_s=600):
    t0 = time.time()
    while time.time() - t0 < max_s:
        with _direct.open(STRATA + "/metrics", timeout=10) as r:
            live = json.loads(r.read()).get("live") or {}
        if live.get("state") == "idle" and not live.get("queued"):
            return
        time.sleep(3)


class Mcp:
    """one of Jan's MCP servers, started exactly as mcp_config.json starts it (stdio)"""
    def __init__(self, name):
        s = json.loads((JAN / "mcp_config.json").read_text())["mcpServers"][name]
        env = {**os.environ, **(s.get("env") or {})}
        self.p = subprocess.Popen([s["command"], *s.get("args", [])], stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                                  stderr=subprocess.DEVNULL, text=True, env=env, bufsize=1)
        self.n = 0
        self.call("initialize", {"protocolVersion": "2025-06-18", "capabilities": {},
                                 "clientInfo": {"name": "parity-jan", "version": "1"}})
        self.p.stdin.write(json.dumps({"jsonrpc": "2.0", "method": "notifications/initialized"}) + "\n")
        self.tools = self.call("tools/list", {})["tools"]

    def call(self, method, params):
        self.n += 1
        self.p.stdin.write(json.dumps({"jsonrpc": "2.0", "id": self.n, "method": method, "params": params}) + "\n")
        self.p.stdin.flush()
        while True:
            m = json.loads(self.p.stdout.readline())
            if m.get("id") == self.n:
                return m.get("result") or {"error": m.get("error")}

    def close(self):
        try:
            self.p.stdin.close()
            self.p.wait(timeout=15)
        except Exception:
            self.p.kill()


def text_of(result):
    return "".join(x.get("text", "") for x in (result.get("content") or []) if isinstance(x, dict))


def arm_jan(prompt):
    servers = {n: Mcp(n) for n in JAN_SERVERS}
    try:
        owner = {t["name"]: srv for srv in servers.values() for t in srv.tools}
        tools = [{"type": "function", "function": {"name": t["name"], "description": t.get("description", ""),
                                                   "parameters": t.get("inputSchema") or {"type": "object"}}}
                 for srv in servers.values() for t in srv.tools]
        a = json.loads((JAN / "assistants" / "jan" / "assistant.json").read_text())
        system = a.get("instructions") or ""
        p = a.get("parameters") or {}
        params = {k: p[k] for k in ("temperature", "top_p", "top_k", "min_p", "reasoning_effort") if k in p}
        messages = ([{"role": "system", "content": system}] if system else []) + [{"role": "user", "content": prompt}]
        calls, prompt_tokens, answer, t0 = [], [], "", time.time()
        for _ in range(8):
            body = {"model": "strata", "messages": messages, "tools": tools, "tool_choice": "auto", "stream": False,
                    "max_tokens": 4096, **params}
            rq = urllib.request.Request(STRATA + "/v1/chat/completions", data=json.dumps(body).encode(),
                                        headers={"Content-Type": "application/json"})
            with _direct.open(rq, timeout=900) as r:
                resp = json.loads(r.read())
            prompt_tokens.append((resp.get("usage") or {}).get("prompt_tokens"))
            m = resp["choices"][0]["message"]
            tc = m.get("tool_calls") or []
            messages.append({"role": "assistant", "content": m.get("content") or "", "tool_calls": tc} if tc
                            else {"role": "assistant", "content": m.get("content") or ""})
            if not tc:
                answer = m.get("content") or ""
                break
            for c in tc:
                name = c["function"]["name"]
                try:
                    args = json.loads(c["function"].get("arguments") or "{}")
                except ValueError:
                    args = {"_unparsed": c["function"].get("arguments")}
                res = owner[name].call("tools/call", {"name": name, "arguments": args}) if name in owner else {}
                out = text_of(res) if name in owner else "unknown tool"
                calls.append({"tool": name, "args": args, "result": out})
                messages.append({"role": "tool", "tool_call_id": c.get("id", ""), "content": out[:30000]})
        jobs = [j for c in calls for j in re.findall(r"\b(\d{8}-\d{6}-[a-z0-9-]+)\b", c["result"])]
        for job in sorted(set(jobs)):      # Claude's own test job: cancel it after the progress check
            servers["deep-research"].call("tools/call", {"name": "research_cancel", "arguments": {"job": job}})
        return {"calls": calls, "prompt_tokens": prompt_tokens, "seconds": round(time.time() - t0, 1),
                "answer": answer, "cancelled_jobs": sorted(set(jobs))}
    finally:
        for srv in servers.values():
            srv.close()


def match_rounds(entries, total):
    """the requests of this chat: the (ordered) subset of the window's requests whose prompt tokens sum to
    Open WebUI's own input_tokens (a research job's requests can be in the same window)"""
    vals = [e.get("prompt_total") or 0 for e in entries]
    if total is None:
        return vals, False
    if sum(vals) == total:
        return vals, True
    for k in range(1, min(len(vals), 12) + 1):
        for idx in itertools.combinations(range(len(vals)), k):
            if sum(vals[i] for i in idx) == total:
                return [vals[i] for i in idx], True
    return vals, False


def arm_owui(prompt, tool_ids, web_search):
    before = {r["id"] for r in metrics_requests()}
    t0 = time.time()
    msg, _ = T.chat_turn("parity", prompt, tool_ids=tool_ids,
                         features={"web_search": web_search, "memory": True})
    secs = round(time.time() - t0, 1)
    time.sleep(4)
    window = sorted((r for r in metrics_requests() if r["id"] not in before), key=lambda r: r.get("time") or 0)
    usage = msg.get("usage") or {}
    per_request, exact = match_rounds(window, usage.get("input_tokens"))
    outs = {o.get("call_id"): o.get("output") for o in msg.get("output") or [] if o.get("type") == "function_call_output"}
    calls = []
    for o in msg.get("output") or []:
        if o.get("type") != "function_call":
            continue
        try:
            args = json.loads(o.get("arguments") or "{}")
        except (ValueError, TypeError):
            args = {"_unparsed": o.get("arguments")}
        res = outs.get(o.get("call_id"))
        if isinstance(res, list):
            res = "".join(x.get("text", "") if isinstance(x, dict) else str(x) for x in res)
        res = res if isinstance(res, str) else json.dumps(res)
        if o.get("hidden") or o.get("name") in ("recall_memories", "search_memories", "list_memory_paths"):
            res = "<memory content not kept: %d chars>" % len(res or "")   # Karl's memories: never printed or kept
        calls.append({"tool": o.get("name"), "hidden": bool(o.get("hidden")), "args": args, "result": res})
    answer = " ".join(((o.get("content") or [{}])[0].get("text") or "") for o in msg.get("output") or []
                      if o.get("type") == "message" and o.get("content")).strip()
    jobs = [j for c in calls for j in re.findall(r"\b(\d{8}-\d{6}-[a-z0-9-]+)\b", c["result"] or "")]
    if jobs:
        res = Mcp("deep-research")
        try:
            for job in sorted(set(jobs)):
                res.call("tools/call", {"name": "research_cancel", "arguments": {"job": job}})
        finally:
            res.close()
    return {"calls": calls, "prompt_tokens": per_request, "prompt_tokens_exact": exact,
            "input_tokens_total": usage.get("input_tokens"), "seconds": secs, "answer": answer,
            "cancelled_jobs": sorted(set(jobs)), "done": msg.get("done")}


def short(s, n=110):
    s = re.sub(r"\s+", " ", s or "")
    return s[:n] + ("..." if len(s) > n else "")


def main(names):
    OUT.mkdir(parents=True, exist_ok=True)
    for name in names or list(PROMPTS):
        prompt = PROMPTS[name]
        arms = [("A-jan", lambda: arm_jan(prompt)), ("B-owui", lambda: arm_owui(prompt, ALL_TOOL_IDS, False))]
        if name in WEB_PROMPTS:
            arms.append(("C-builtin", lambda: arm_owui(prompt, NO_WEB_TOOL_IDS, True)))
        for arm, fn in arms:
            idle_wait()
            r = fn()
            r.update({"prompt": name, "arm": arm})
            (OUT / ("%s-%s.json" % (name, arm))).write_text(json.dumps(r, indent=1, ensure_ascii=False))
            print("== %s / %s: %s s, prompt tokens per request %s%s" % (
                name, arm, r["seconds"], r["prompt_tokens"],
                "" if r.get("prompt_tokens_exact", True) else " (window, not matched)"), flush=True)
            for c in r["calls"]:
                print("   %s%s %s -> %d chars: %s" % (c["tool"], " (hidden)" if c.get("hidden") else "",
                                                     short(json.dumps(c["args"], ensure_ascii=False), 90),
                                                     len(c["result"] or ""), short(c["result"])), flush=True)
            print("   answer: %s" % short(r["answer"], 200), flush=True)
            if r.get("cancelled_jobs"):
                print("   cancelled test job(s): %s" % r["cancelled_jobs"], flush=True)


if __name__ == "__main__":
    main(sys.argv[1:])
