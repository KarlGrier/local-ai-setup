#!/usr/bin/python3 -I
"""owui-tests.py [chat|photo|ldr|memory ...] - Karl 12-01: his test list for Open WebUI, run through its API the way
the app sends messages (saved chat, session id). Each test chat is Claude's own scratch ("[Claude test] ...") and is
deleted at the end; the memory test leaves its one memory for Karl to see (Settings > Personalization > Memory).
Prints only this test's own replies (shortened) and token counts. Uses owui-admin.py (Karl's API key; never printed).
"""
import base64
import importlib.machinery
import importlib.util
import json
import struct
import sys
import time
import uuid
import zlib

sys.dont_write_bytecode = True
SRC = "/home/USER/ai-speed-testing/strata-compare/configs/usability/open-webui/owui-admin.py"
ld = importlib.machinery.SourceFileLoader("owui_admin", SRC)
oa = importlib.util.module_from_spec(importlib.util.spec_from_loader("owui_admin", ld))
ld.exec_module(oa)
MODEL = "strata-qwen3.8-flash-next-iq3s"


def png_red_blue(w=96, h=64):
    """a made-up test picture: left half red, right half blue"""
    rows = b"".join(b"\x00" + b"".join((b"\xd0\x20\x20" if x < w // 2 else b"\x20\x40\xd0") for x in range(w))
                    for _ in range(h))
    def chunk(t, d):
        return struct.pack(">I", len(d)) + t + d + struct.pack(">I", zlib.crc32(t + d) & 0xffffffff)
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0))
            + chunk(b"IDAT", zlib.compress(rows)) + chunk(b"IEND", b""))


def chat_turn(title, content, tool_ids=None, features=None, keep=False, wait_s=600):
    """one user turn in a new saved chat; returns (assistant message, chat id)"""
    now = int(time.time())
    U, A = str(uuid.uuid4()), str(uuid.uuid4())
    umsg = {"id": U, "parentId": None, "childrenIds": [A], "role": "user", "content": content, "timestamp": now,
            "models": [MODEL]}
    amsg = {"id": A, "parentId": U, "childrenIds": [], "role": "assistant", "content": "", "model": MODEL,
            "modelName": MODEL, "modelIdx": 0, "timestamp": now, "done": False}
    chat = {"id": "", "title": "[Claude test] " + title, "models": [MODEL], "params": {},
            "history": {"messages": {U: umsg, A: amsg}, "currentId": A}, "messages": [umsg, amsg], "tags": [],
            "timestamp": now * 1000}
    st, j = oa.api("POST", "/api/v1/chats/new", {"chat": chat})
    if st != 200:
        raise SystemExit("could not create the test chat (HTTP %s)" % st)
    cid = j["id"]
    feats = {"image_generation": False, "code_interpreter": False, "web_search": False, "memory": True}
    feats.update(features or {})
    body = {"stream": True, "model": MODEL, "messages": [{"role": "user", "content": content}], "params": {},
            "features": feats, "session_id": "claude-test-" + uuid.uuid4().hex[:8], "chat_id": cid, "id": A,
            "parent_id": None, "user_message": umsg, "tool_ids": tool_ids or [],
            "background_tasks": {"title_generation": True, "tags_generation": True, "follow_up_generation": True}}
    st, j = oa.api("POST", "/api/chat/completions", body, timeout=wait_s)
    t0, msg = time.time(), {}
    while time.time() - t0 < wait_s:
        time.sleep(3)
        st, c = oa.api("GET", "/api/v1/chats/%s" % cid)
        msg = (((c or {}).get("chat") or {}).get("history") or {}).get("messages", {}).get(A) or {}
        if msg.get("done"):
            break
    if not keep:
        oa.api("DELETE", "/api/v1/chats/%s" % cid)
    return msg, cid


def summary(name, msg):
    text = msg.get("content") or ""
    out = msg.get("output") or []
    kinds = [o.get("type") for o in out if isinstance(o, dict)]
    calls = [o.get("name") for o in out if isinstance(o, dict) and o.get("type") == "function_call"]
    reasoning = "reasoning" in kinds or '<details type="reasoning"' in text
    answer = text.split("</details>")[-1].strip() if "</details>" in text else text.strip()
    if not answer:
        answer = " ".join(((o.get("content") or [{}])[0].get("text") or "") for o in out
                          if isinstance(o, dict) and o.get("type") == "message" and o.get("content")).strip()
    print("== %s: done=%s reasoning_shown=%s tool_calls=%s" % (name, msg.get("done"), reasoning, calls))
    print("   answer: %s" % (answer.replace("\n", " ")[:300] or "(none)"))
    return answer, calls, reasoning


def t_chat():
    msg, _ = chat_turn("chat", "In one sentence: why is the sky blue?")
    return summary("chat", msg)


def t_photo():
    url = "data:image/png;base64," + base64.b64encode(png_red_blue()).decode()
    content = [{"type": "text", "text": "Which two colours are in this picture, and which one is on the left?"},
               {"type": "image_url", "image_url": {"url": url}}]
    msg, _ = chat_turn("photo", content)
    return summary("photo", msg)


def t_ldr():
    msg, _ = chat_turn("LDR", "Use the research tools: start a QUICK research job (research_quick) on the question "
                              "'At what temperature does water boil at 2,000 m altitude?'. Tell me its job id, then "
                              "check its progress once with research_status and tell me the state.",
                       tool_ids=["server:mcp:research"])
    return summary("LDR start + progress", msg)


def t_memory():
    msg, _ = chat_turn("memory save", "Please remember this for later: my favourite test colour is teal "
                                      "(this is Claude's setup test).")
    summary("memory save", msg)
    time.sleep(3)
    msg, _ = chat_turn("memory recall", "What is my favourite test colour?")
    return summary("memory recall", msg)


TESTS = {"chat": t_chat, "photo": t_photo, "ldr": t_ldr, "memory": t_memory}

if __name__ == "__main__":
    for name in sys.argv[1:] or list(TESTS):
        TESTS[name]()
