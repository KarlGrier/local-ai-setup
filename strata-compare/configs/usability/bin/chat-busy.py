#!/usr/bin/python3 -I
"""chat-busy.py [--quiet-s N] [--port P] - is the model on 8080 answering someone? (Karl 11-06)

Asked of the server, not of an app, so every client counts: Jan, DS Harness, OpenCode, Codex, a script.
  exit 0  busy: a request is running or queued, or one finished less than N s ago (default 120: a multi-step turn in
          DS Harness shows idle between its model calls, while a tool runs), or the server is up but did not answer in time
  exit 1  quiet
  exit 2  nothing to wait for: nothing listens on the port, or what answers is not a Strata server
Used by the DeepSeek / Qwen switch (deepseek-session.sh) and by a gap's start (work/r22/port_gap4.sh). Prints only states
and times, never a request's content.
Karl 11-14: the second PC's DS Harness through the LAN gateway (configs/usability/lan-gateway/lan-gateway.py) counts for
its whole session: busy while one of its requests runs, and until it has been quiet for the gateway's session_s (900 s;
tmp/lan-gateway.state, this boot only) - so no gap opens mid-session. While Karl's own switch runs at the main PC (a
live tmp/ds-session: Stop model, Switch to DeepSeek, Back to Qwen) only a LAN request actually running counts.
"""
import argparse
import http.client
import json
import os
import socket
import sys
import time


LAN_STATE = "/home/USER/ai-speed-testing/strata-compare/tmp/lan-gateway.state"
DS_SESSION = "/home/USER/ai-speed-testing/strata-compare/tmp/ds-session"


def lan_session(state_path: str, ds_path: str) -> str | None:
    """Why the second PC's session (the LAN gateway) counts as busy now, or None."""
    try:
        with open("/proc/sys/kernel/random/boot_id", encoding="ascii") as f:
            boot = f.read().strip()
        with open(state_path, encoding="utf-8") as f:
            s = json.load(f)
    except (OSError, ValueError):
        return None
    if not isinstance(s, dict) or not boot or s.get("boot") != boot:
        return None
    try:
        inflight, last = int(s.get("inflight") or 0), float(s.get("last") or 0)
        session_s, pid = float(s.get("session_s") or 900), int(s.get("pid") or 0)
    except (TypeError, ValueError):
        return None
    if inflight > 0 and pid > 0 and os.path.exists(f"/proc/{pid}"):
        return "the second PC (LAN gateway) has a request running"
    try:
        with open(ds_path, encoding="utf-8", errors="replace") as f:
            own_switch = f"boot {boot}" in f.read().splitlines()
    except OSError:
        own_switch = False
    ago = time.time() - last
    if not own_switch and 0 <= ago < session_s:
        return f"the second PC (LAN gateway) used the model {ago:.0f} s ago (its session counts until {session_s:.0f} s quiet)"
    return None


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--quiet-s", type=float, default=120.0)
    ap.add_argument("--port", type=int, default=8080)
    ap.add_argument("--timeout", type=float, default=5.0)
    ap.add_argument("--lan-state", default=LAN_STATE)           # (tests)
    ap.add_argument("--ds-session", default=DS_SESSION)         # (tests)
    a = ap.parse_args()
    lan = lan_session(a.lan_state, a.ds_session)
    if lan:
        print(lan)
        return 0
    try:
        c = http.client.HTTPConnection("127.0.0.1", a.port, timeout=a.timeout)     # direct: no proxy variable applies
        c.request("GET", "/metrics")
        r = c.getresponse()
        raw = r.read()
        c.close()
    except (socket.timeout, TimeoutError):
        print("the server did not answer /metrics in time")
        return 0
    except (OSError, http.client.HTTPException):
        print("nothing answers")
        return 2
    try:
        m = json.loads(raw)
        live = m["live"]
    except (ValueError, KeyError, TypeError):
        print("not a Strata server")
        return 2
    if live.get("state") not in (None, "idle"):
        print(f"answering: {live.get('state')}")
        return 0
    if int(live.get("queued") or 0):
        print(f"{live.get('queued')} queued")
        return 0
    now = float(m.get("time") or time.time())
    ended = [float(q.get("time") or 0) + float(q.get("duration_s") or 0) for q in m.get("requests") or []]
    ago = now - max(ended) if ended else None
    if ago is not None and ago < a.quiet_s:
        print(f"a request finished {ago:.0f} s ago")
        return 0
    print("quiet")
    return 1


if __name__ == "__main__":
    sys.exit(main())
