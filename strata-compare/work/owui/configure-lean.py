#!/usr/bin/python3 -I
"""configure-lean.py - Karl 12-01: Open WebUI's lean settings for the single Strata slot (his request, items 2-5).

  1. tasks: title, tag, follow-up and autocomplete generation OFF (the other task settings unchanged)
  2. web search: on as a per-chat toggle (off by default), engine = the local SearXNG chat instance on 8888
  3. the model's override (same id as the connection's model): picture input on, native tool calling, built-in tools
     off except memory and web search, no sampling values (left to the server), reasoning shown as the server sends it
  4. memory on for Karl's account (his user setting; the global switch is on by default)
  5. tool servers: Jan's four MCP servers through the bridge on 127.0.0.1:8465 (per-chat, not on by default)
Prints each answer redacted. Uses owui-admin.py (Karl's API key; never printed).
"""
import importlib.machinery
import importlib.util
import sys

sys.dont_write_bytecode = True
SRC = "/home/USER/ai-speed-testing/strata-compare/configs/usability/open-webui/owui-admin.py"
ld = importlib.machinery.SourceFileLoader("owui_admin", SRC)
oa = importlib.util.module_from_spec(importlib.util.spec_from_loader("owui_admin", ld))
ld.exec_module(oa)
MODEL = "strata-qwen3.8-flash-next-iq3s"
CATEGORIES = ["automations", "calendar", "channels", "chats", "code_interpreter", "files", "image_generation",
              "knowledge", "memory", "notes", "notifications", "skills", "subagents", "tasks", "time", "tools",
              "user_input", "users", "video_generation", "visualizations", "web_search"]
KEEP = {"memory", "web_search"}
MCP = [("research", "Deep research (LDR)", "Start, follow and read local deep research jobs (job id right away)"),
       ("web", "Web search + fetch", "Search the web through the local SearXNG and fetch pages"),
       ("calc", "Calculator", "Exact arithmetic, offline"),
       ("code", "Code search", "Search and read code, GitHub")]


def step(name, st, j, want=200):
    print("== %s: HTTP %s" % (name, st))
    if st != want:
        oa.show(st, j)
        sys.exit("configure-lean: %s failed" % name)


def main():
    # 1. tasks
    st, cfg = oa.api("GET", "/api/v1/tasks/config")
    step("tasks (read)", st, cfg)
    cfg.update({"ENABLE_TITLE_GENERATION": False, "ENABLE_TAGS_GENERATION": False,
                "ENABLE_FOLLOW_UP_GENERATION": False, "ENABLE_AUTOCOMPLETE_GENERATION": False})
    st, j = oa.api("POST", "/api/v1/tasks/config/update", cfg)
    step("tasks off", st, j)
    print("   ", {k: j.get(k) for k in ("ENABLE_TITLE_GENERATION", "ENABLE_TAGS_GENERATION",
                                     "ENABLE_FOLLOW_UP_GENERATION", "ENABLE_AUTOCOMPLETE_GENERATION")})

    # 2. web search (global on; the per-chat toggle stays off unless switched on in a chat)
    web = {"ENABLE_WEB_SEARCH": True, "WEB_SEARCH_ENGINE": "searxng",
           "SEARXNG_QUERY_URL": "http://127.0.0.1:8888/search?q=<query>", "WEB_SEARCH_RESULT_COUNT": 3}
    st, j = oa.api("POST", "/api/v1/retrieval/config/update", {"web": web})
    step("web search", st, j)
    w = (j or {}).get("web") or {}
    print("   ", {k: w.get(k) for k in web})

    # 3. the model override
    meta = {"description": "Strata on this PC (local, single slot)",
            "capabilities": {"vision": True, "file_upload": True, "builtin_tools": True, "memory": True,
                             "web_search": True, "image_generation": False, "code_interpreter": False,
                             "citations": True, "status_updates": True, "usage": True},
            "builtinTools": {c: (c in KEEP) for c in CATEGORIES}}
    form = {"id": MODEL, "base_model_id": None, "name": MODEL, "meta": meta,
            "params": {"function_calling": "native"}, "access_grants": [], "is_active": True}
    st, have = oa.api("GET", "/api/v1/models/model?id=%s" % MODEL)
    if st == 200 and have:
        st, j = oa.api("POST", "/api/v1/models/model/update?id=%s" % MODEL, form)
        step("model override (update)", st, j)
    else:
        st, j = oa.api("POST", "/api/v1/models/create", form)
        step("model override (create)", st, j)
    m = j or {}
    print("    params:", m.get("params"), "| on:", sorted(k for k, v in ((m.get("meta") or {}).get("builtinTools") or {}).items() if v),
          "| vision:", ((m.get("meta") or {}).get("capabilities") or {}).get("vision"))

    # 4. memory on for Karl's account (his settings sent back whole, only ui.memory changed)
    st, s = oa.api("GET", "/api/v1/users/user/settings")
    step("user settings (read)", st, s)
    s = s or {}
    ui = dict(s.get("ui") or {})
    ui["memory"] = True
    st, j = oa.api("POST", "/api/v1/users/user/settings/update", {**s, "ui": ui})
    step("memory on (user setting)", st, j)
    print("    ui.memory:", ((j or {}).get("ui") or {}).get("memory"))

    # 5. tool servers (MCP, Streamable HTTP on loopback; no key)
    conns = [{"url": "http://127.0.0.1:8465/%s" % sid, "path": "", "type": "mcp", "auth_type": "none", "key": "",
              "config": {"enable": True}, "info": {"id": sid, "name": name, "description": desc}}
             for sid, name, desc in MCP]
    st, j = oa.api("POST", "/api/v1/configs/tool_servers", {"TOOL_SERVER_CONNECTIONS": conns})
    step("tool servers", st, j)
    print("    servers:", [(c.get("info") or {}).get("id") for c in (j or {}).get("TOOL_SERVER_CONNECTIONS", [])])


if __name__ == "__main__":
    main()
