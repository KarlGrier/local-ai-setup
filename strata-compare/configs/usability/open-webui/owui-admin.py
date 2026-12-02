#!/usr/bin/python3 -I
"""owui-admin.py - Karl 2026-12-01: Open WebUI's admin side from this PC (127.0.0.1:8470 only), for Claude's setup steps.

  make-admin          the one admin account: a random password into ~/.config/open-webui/admin.pw (mode 600, never
                      printed; Karl reads it himself and may change it in Open WebUI), the sign-in name into admin.email.
                      Signup is closed for everyone else (ENABLE_SIGNUP=False; the first account is always allowed).
  get PATH            GET an API path as the admin; prints JSON with every secret-looking value redacted
  post PATH JSON      POST JSON (a string, or @file) as the admin; prints the answer redacted

Admin access (Karl 12-01): his own account, made in the browser. If ~/.config/open-webui/admin-api.key exists (an API
key Karl made and saved himself; mode 600 or it is refused), it is used; otherwise the admin.email / admin.pw sign-in.
As a module (python3 -I with this folder on sys.path): api(method, path, body) -> (status, json) as the admin.
Secrets (the API key, the admin password, the gateway key ~/.config/open-webui/gateway.key, Open WebUI's session token) are read
or held inside this process only: never printed, logged, put in an env var or written anywhere else.
"""
import json
import os
import pwd
import re
import secrets
import sys
import urllib.request

HOME = pwd.getpwuid(os.getuid()).pw_dir
CDIR = os.path.join(HOME, ".config", "open-webui")
PW_FILE = os.path.join(CDIR, "admin.pw")
EMAIL_FILE = os.path.join(CDIR, "admin.email")
GW_KEY = os.path.join(CDIR, "gateway.key")
API_KEY_FILE = os.path.join(CDIR, "admin-api.key")
BASE = "http://127.0.0.1:8470"
EMAIL = "EMAIL"            # a sign-in name only (no mail is ever sent); home.arpa = local by RFC 8375
NAME = "Karl"
SECRET_NAME = re.compile(r"(key|password|secret|token|authorization|cookie)", re.I)
# (Karl 12-01) account details are never printed either: these keys, and anything shaped like an email address
ACCOUNT_NAME = re.compile(r"^(email|username|name|profile_image_url|profile_banner_image_url|oauth_sub|oauth|"
                          r"user_id|id|date_of_birth|gender|bio|phone|location)$", re.I)
EMAIL_RE = re.compile(r"[^@\s\"']+@[^@\s\"']+\.[A-Za-z]{2,}")
_opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))   # loopback: never through a proxy
_token = None


def _read(path):
    with open(path, encoding="ascii") as f:
        return f.read().strip()


def gateway_key():
    return _read(GW_KEY)


def redact(o, secrets_seen=(), account=False):
    """secret-looking values -> <redacted>; with account=True (any /users or /auths answer) account fields too"""
    if isinstance(o, dict):
        if account:
            o = {k: ("<account>" if ACCOUNT_NAME.search(str(k)) else v) for k, v in o.items()}
        return {k: ("<redacted>" if SECRET_NAME.search(str(k)) and v not in (None, "", [], {}) and not isinstance(v, bool)
                    else redact(v, secrets_seen, account)) for k, v in o.items()}
    if isinstance(o, list):
        return [redact(v, secrets_seen, account) for v in o]
    if isinstance(o, str) and (o.startswith(("slk_", "sk-", "eyJ", "data:image")) or any(s and s in o for s in secrets_seen)):
        return "<redacted>"
    if isinstance(o, str) and EMAIL_RE.search(o):
        return EMAIL_RE.sub("<email>", o)
    return o


def _req(method, path, body=None, token=None, timeout=120):
    data = json.dumps(body).encode() if body is not None else None
    r = urllib.request.Request(BASE + path, data=data, method=method)
    r.add_header("Content-Type", "application/json")
    if token:
        r.add_header("Authorization", "Bearer " + token)
    try:
        with _opener.open(r, timeout=timeout) as resp:
            raw = resp.read()
            st = resp.status
    except urllib.error.HTTPError as e:
        raw, st = e.read(), e.code
    try:
        return st, json.loads(raw) if raw else None
    except ValueError:
        return st, raw.decode("utf-8", "replace")[:500]


def token():
    global _token
    if _token is None and os.path.exists(API_KEY_FILE):
        if os.stat(API_KEY_FILE).st_mode & 0o077:
            raise SystemExit("owui-admin: %s is readable by others - run: chmod 600 %s" % (API_KEY_FILE, API_KEY_FILE))
        _token = _read(API_KEY_FILE)
        if not _token:
            raise SystemExit("owui-admin: %s is empty" % API_KEY_FILE)
    if _token is None:
        st, j = _req("POST", "/api/v1/auths/signin", {"email": _read(EMAIL_FILE), "password": _read(PW_FILE)})
        if st != 200 or not isinstance(j, dict) or not j.get("token"):
            raise SystemExit("owui-admin: sign-in failed (HTTP %s)" % st)
        _token = j["token"]
    return _token


def api(method, path, body=None, timeout=120):
    return _req(method, path, body, token(), timeout)


def _secrets():
    out = []
    for p in (PW_FILE, GW_KEY, API_KEY_FILE):
        try:
            out.append(_read(p))
        except OSError:
            pass
    return out


ACCOUNT_PATHS = ("/users", "/auths", "/memories", "/chats")


def show(st, j, path=""):
    print("HTTP %s" % st)
    if any(seg in path for seg in ACCOUNT_PATHS):   # (Karl 12-01) account answers: the status only, never the content
        print("(an account / personal endpoint: content not printed)")
        return
    print(json.dumps(redact(j, _secrets()), indent=1, ensure_ascii=False)[:20000])


def make_admin():
    os.makedirs(CDIR, mode=0o700, exist_ok=True)
    os.chmod(CDIR, 0o700)
    if os.path.exists(PW_FILE):
        raise SystemExit("make-admin: %s exists already - nothing done" % PW_FILE)
    pw = secrets.token_urlsafe(18)
    fd = os.open(PW_FILE, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    with os.fdopen(fd, "w", encoding="ascii") as f:
        f.write(pw + "\n")
    with open(EMAIL_FILE, "w", encoding="ascii") as f:
        f.write(EMAIL + "\n")
    st, j = _req("POST", "/api/v1/auths/signup", {"name": NAME, "email": EMAIL, "password": pw})
    role = j.get("role") if isinstance(j, dict) else None
    print("make-admin: HTTP %s, role %s; sign-in name %s; password in %s (mode 600, not shown)" % (st, role, EMAIL, PW_FILE))
    return 0 if st == 200 and role == "admin" else 1


def main(a):
    if a == ["make-admin"]:
        return make_admin()
    if len(a) == 2 and a[0] == "get":
        show(*api("GET", a[1]), path=a[1])
        return 0
    if len(a) == 3 and a[0] == "post":
        body = json.load(open(a[2][1:])) if a[2].startswith("@") else json.loads(a[2])
        show(*api("POST", a[1], body), path=a[1])
        return 0
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
