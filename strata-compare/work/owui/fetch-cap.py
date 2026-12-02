#!/usr/bin/python3 -I
"""fetch-cap.py - Karl 12-02: Open WebUI's page fetch (the built-in fetch_url tool) gets the same size cap as Jan's
fetch_page: 25,000 characters (Jan's default; Jan's model may ask for up to 30,000, Open WebUI's fetch has no such
argument). Sets web.WEB_FETCH_MAX_CONTENT_LENGTH only, reads it back, then refreshes the model list (Open WebUI caches
models in memory). Prints only that one setting. Uses owui-admin.py (Karl's API key; never printed).
"""
import importlib.machinery
import importlib.util
import sys

sys.dont_write_bytecode = True
SRC = "/home/USER/ai-speed-testing/strata-compare/configs/usability/open-webui/owui-admin.py"
ld = importlib.machinery.SourceFileLoader("owui_admin", SRC)
oa = importlib.util.module_from_spec(importlib.util.spec_from_loader("owui_admin", ld))
ld.exec_module(oa)
CAP = 25000


def cur():
    st, j = oa.api("GET", "/api/v1/retrieval/config")
    if st != 200:
        raise SystemExit("retrieval config read failed (HTTP %s)" % st)
    return (j.get("web") or {}).get("WEB_FETCH_MAX_CONTENT_LENGTH")


before = cur()
st, j = oa.api("POST", "/api/v1/retrieval/config/update", {"web": {"WEB_FETCH_MAX_CONTENT_LENGTH": CAP}})
if st != 200:
    raise SystemExit("update failed (HTTP %s)" % st)
after = cur()
st_r, _ = oa.api("GET", "/api/models?refresh=true")
print("WEB_FETCH_MAX_CONTENT_LENGTH: %s -> %s; model list refreshed: %s" % (before, after, st_r == 200))
sys.exit(0 if after == CAP else 1)
