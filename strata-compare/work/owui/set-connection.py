#!/usr/bin/python3 -I
"""set-connection.py - Karl 12-01: Open WebUI's one model connection = the local gateway instance (127.0.0.1:8461),
with its key read from ~/.config/open-webui/gateway.key inside this process (never printed). Then lists the model ids
Open WebUI sees. Uses owui-admin.py (Karl's API key)."""
import importlib.machinery
import importlib.util
import sys

sys.dont_write_bytecode = True
SRC = "/home/USER/ai-speed-testing/strata-compare/configs/usability/open-webui/owui-admin.py"
ld = importlib.machinery.SourceFileLoader("owui_admin", SRC)
oa = importlib.util.module_from_spec(importlib.util.spec_from_loader("owui_admin", ld))
ld.exec_module(oa)

body = {
    "ENABLE_OPENAI_API": True,
    "OPENAI_API_BASE_URLS": ["http://127.0.0.1:8461/v1"],
    "OPENAI_API_KEYS": [oa.gateway_key()],
    "OPENAI_API_CONFIGS": {"0": {"enable": True, "connection_type": "external", "auth_type": "bearer"}},
}
st, j = oa.api("POST", "/openai/config/update", body)
oa.show(st, j)
if st != 200:
    sys.exit(1)
st, j = oa.api("GET", "/api/models?refresh=true")
ids = [m.get("id") for m in (j or {}).get("data", [])] if isinstance(j, dict) else j
print("models: HTTP %s %s" % (st, ids))
