#!/usr/bin/python3 -I
"""compaction.py - Karl 12-01: Open WebUI context compaction on at ~200K tokens, with Strata's 256K context as the cap
(no per-model or per-chat trigger can go past the real context), and a test that it fires.

  set     ENABLE_CONTEXT_COMPACTION on, threshold 200,000, cap 262,144 (Strata's max_context); the rest unchanged
  test    two test chats with ~3,000 tokens of made-up history and a new question:
            control: the global 200K trigger      -> must NOT compact
            fire:    this chat's trigger 1,500     -> must compact, then answer from the summary
          (the per-chat trigger is a request parameter, so the global 200K is never changed); both chats deleted
Prints only this test's own data. Uses owui-admin.py (Karl's API key; never printed).
"""
import importlib.machinery
import importlib.util
import json
import sys
import time
import urllib.request
import uuid

sys.dont_write_bytecode = True
SRC = "/home/USER/ai-speed-testing/strata-compare/configs/usability/open-webui/owui-admin.py"
ld = importlib.machinery.SourceFileLoader("owui_admin", SRC)
oa = importlib.util.module_from_spec(importlib.util.spec_from_loader("owui_admin", ld))
ld.exec_module(oa)
MODEL = "strata-qwen3.8-flash-next-iq3s"
THRESHOLD, CAP = 200000, 262144
_direct = urllib.request.build_opener(urllib.request.ProxyHandler({}))
FACTS = ["the test greenhouse is called Juniper Hall", "it holds 14 tomato plants of the variety Black Krim",
         "the watering timer runs at 06:15 every morning", "the compost bin is emptied on the first Sunday of a month",
         "the spare key hangs behind the blue lantern", "the seed order goes to a shop called Fernbrook Seeds"]


def metrics_requests():
    with _direct.open("http://127.0.0.1:8080/metrics", timeout=10) as r:
        return json.loads(r.read()).get("requests", [])


def show_cfg(c):
    return {k: c.get(k) for k in ("ENABLE_CONTEXT_COMPACTION", "CONTEXT_COMPACTION_TOKEN_THRESHOLD",
                                  "CONTEXT_COMPACTION_TOKEN_CAP", "CONTEXT_COMPACTION_RETENTION_PERCENTAGE",
                                  "CONTEXT_COMPACTION_MODEL")}


def set_config():
    st, cur = oa.api("GET", "/api/v1/chats/config")
    if st != 200:
        raise SystemExit("chat config read failed (HTTP %s)" % st)
    print("before:", show_cfg(cur))
    for k in ("DEFAULT_TOOL_PERMISSIONS_AUTO_PROMPT", "DEFAULT_TOOL_SEARCH_DECISIONS_PROMPT", "TOOL_SEARCH_EMBEDDING_MODEL"):
        cur.pop(k, None)
    cur.update({"ENABLE_CONTEXT_COMPACTION": True, "CONTEXT_COMPACTION_TOKEN_THRESHOLD": THRESHOLD,
                "CONTEXT_COMPACTION_TOKEN_CAP": CAP})
    st, j = oa.api("POST", "/api/v1/chats/config", cur)
    if st != 200:
        raise SystemExit("chat config update failed (HTTP %s)" % st)
    print("after: ", show_cfg(j))


def history_chat(title):
    """a saved test chat: 6 made-up user/assistant pairs (~3,000 tokens), then the question + an empty reply"""
    now = int(time.time())
    msgs, parent = [], None
    filler = (" This is part of Claude's compaction test for Karl; the details are invented and only the fact above "
              "matters. ") * 6
    for i, fact in enumerate(FACTS, 1):
        u, a = str(uuid.uuid4()), str(uuid.uuid4())
        msgs.append({"id": u, "parentId": parent, "role": "user", "content": "Note %d: %s.%s" % (i, fact, filler),
                     "timestamp": now, "models": [MODEL]})
        msgs.append({"id": a, "parentId": u, "role": "assistant", "content": "Noted (note %d): %s.%s" % (i, fact, filler),
                     "model": MODEL, "modelName": MODEL, "modelIdx": 0, "timestamp": now, "done": True})
        parent = a
    U, A = str(uuid.uuid4()), str(uuid.uuid4())
    question = "From my notes: what is the greenhouse called, and when does the watering timer run? One line."
    msgs.append({"id": U, "parentId": parent, "role": "user", "content": question, "timestamp": now, "models": [MODEL]})
    msgs.append({"id": A, "parentId": U, "role": "assistant", "content": "", "model": MODEL, "modelName": MODEL,
                 "modelIdx": 0, "timestamp": now, "done": False})
    for m, nxt in zip(msgs, msgs[1:] + [None]):
        m["childrenIds"] = [nxt["id"]] if nxt else []
    chat = {"id": "", "title": "[Claude test] " + title, "models": [MODEL], "params": {},
            "history": {"messages": {m["id"]: m for m in msgs}, "currentId": A}, "messages": msgs, "tags": [],
            "timestamp": now * 1000}
    st, j = oa.api("POST", "/api/v1/chats/new", {"chat": chat})
    if st != 200:
        raise SystemExit("could not create the test chat (HTTP %s)" % st)
    est = sum(len(m["content"]) for m in msgs) // 4
    user_message = {k: msgs[-2][k] for k in ("id", "parentId", "role", "content", "timestamp", "models")}
    return j["id"], user_message, A, [{"role": m["role"], "content": m["content"]} for m in msgs[:-1]], est


def run(title, params):
    cid, user_message, A, wire, est = history_chat(title)
    before = {r["id"] for r in metrics_requests()}
    body = {"stream": True, "model": MODEL, "messages": wire, "params": params,
            "features": {"memory": False, "web_search": False}, "session_id": "claude-cc-" + uuid.uuid4().hex[:8],
            "chat_id": cid, "id": A, "parent_id": user_message["parentId"], "user_message": user_message,
            "tool_ids": []}
    try:
        oa.api("POST", "/api/chat/completions", body, timeout=600)
        msg, t0 = {}, time.time()
        while time.time() - t0 < 600:
            time.sleep(3)
            st, c = oa.api("GET", "/api/v1/chats/%s" % cid)
            msg = (((c or {}).get("chat") or {}).get("history") or {}).get("messages", {}).get(A) or {}
            if msg.get("done"):
                break
        time.sleep(4)
        reqs = sorted((r for r in metrics_requests() if r["id"] not in before), key=lambda r: r.get("time") or 0)
    finally:
        st_del, _ = oa.api("DELETE", "/api/v1/chats/%s" % cid)
    # a successful compaction leaves no output item; it saves contextSummary on the kept user message
    summaries = [m.get("id") for m in (((c or {}).get("chat") or {}).get("history") or {}).get("messages", {}).values()
                 if m.get("contextSummary")]
    items = [o for o in msg.get("output") or [] if isinstance(o, dict)]
    cc = [o for o in items if o.get("type") == "open_webui:context_compaction"]
    answer = " ".join(((o.get("content") or [{}])[0].get("text") or "") for o in items
                      if o.get("type") == "message" and o.get("content")).strip()
    print("== %s: history ~%d tokens (chars/4), trigger %s" % (title, est, params.get("compact_token_threshold", "global")))
    print("   summary checkpoint saved: %s | failed compaction item: %s" % (bool(summaries), [o.get("status") for o in cc] or "none"))
    print("   requests to Strata (prompt tokens): %s" % [r.get("prompt_total") for r in reqs])
    print("   answer: %s" % answer.replace("\n", " ")[:200])
    print("   test chat deleted: %s" % (st_del == 200))
    return bool(summaries), [r.get("prompt_total") for r in reqs], answer


def main(a):
    if a[:1] == ["set"]:
        set_config()
    elif a[:1] == ["test"]:
        fired_ctl, req_ctl, _ = run("compaction control", {})
        fired, req, ans = run("compaction fire", {"compact_token_threshold": 1500})
        st, cfg = oa.api("GET", "/api/v1/chats/config")
        print("config after the test:", show_cfg(cfg))
        ok = (not fired_ctl) and fired and "juniper" in ans.lower() and "6:15" in ans.replace("06:15", "6:15")
        print("RESULT:", "PASS" if ok else "FAIL",
              "(control compacted: %s; low trigger compacted: %s; answer kept the facts: %s)" % (
                  fired_ctl, fired, "juniper" in ans.lower()))
    else:
        print(__doc__)


if __name__ == "__main__":
    main(sys.argv[1:])
