#!/usr/bin/python3 -I
"""defaults-cost.py LABEL - Karl 12-01: what a plain "hi" in a new chat costs per request to Strata,
  before: memory on, no tools selected, web search off (how a new chat starts until 12-01)
  after:  memory on, deep research + calculator + code search selected, web search on (the new defaults)
Sent the way the app sends (saved chat, session id, user_message). Prints prompt tokens per request (Strata /metrics
metadata) and the tools called (names only; memory content is never printed). The test chat is deleted.
"""
import importlib.machinery
import importlib.util
import json
import sys
import time
import urllib.request

sys.dont_write_bytecode = True
W = "/home/USER/ai-speed-testing/strata-compare/work/owui/"
ld = importlib.machinery.SourceFileLoader("t", W + "owui-tests.py")
T = importlib.util.module_from_spec(importlib.util.spec_from_loader("t", ld))
ld.exec_module(T)
_direct = urllib.request.build_opener(urllib.request.ProxyHandler({}))
VARIANTS = {"before": ([], {"web_search": False, "memory": True}),
            "after": (["server:mcp:research", "server:mcp:calc", "server:mcp:code"], {"web_search": True, "memory": True})}


def metrics_requests():
    with _direct.open("http://127.0.0.1:8080/metrics", timeout=10) as r:
        return json.loads(r.read()).get("requests", [])


def main(label):
    tool_ids, feats = VARIANTS[label]
    before = {r["id"] for r in metrics_requests()}
    msg, _ = T.chat_turn("defaults " + label, "hi", tool_ids=tool_ids, features=feats)
    time.sleep(4)
    reqs = sorted((r for r in metrics_requests() if r["id"] not in before), key=lambda r: r.get("time") or 0)
    calls = [o.get("name") + (" (hidden)" if o.get("hidden") else "") for o in msg.get("output") or []
             if isinstance(o, dict) and o.get("type") == "function_call"]
    res = {"label": label, "prompt_tokens_per_request": [r.get("prompt_total") for r in reqs],
           "output_tokens": [r.get("output_tokens") for r in reqs], "tool_calls": calls}
    with open(W + "defaults-cost-%s.json" % label, "w") as f:
        json.dump(res, f, indent=1)
    print(json.dumps(res))


if __name__ == "__main__":
    main(sys.argv[1])
