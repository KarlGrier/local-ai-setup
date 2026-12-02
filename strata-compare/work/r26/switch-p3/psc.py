#!/usr/bin/env python3
"""psc.py - THE POST-SWITCH CHECK of the daily 8080 on P3 (r26, written 2026-11-23 at the desk; NOT RUN on 8080 - only its
selftest and the mock against a fake server ran). Run by work/r26/switch-p3/post-switch-check.sh right after
served-p3.sh p3 has switched the daily, 8080 serving P3. It sends a handful of requests to 127.0.0.1:8080 (the daily
itself, nothing else; no proxy), reads the engine's /proc entries (exe, cmdline and ONLY the named STRATA_ keys of its
environment - nothing else of it is read or printed), the engine and server logs, and runs the kernel check. It changes
nothing and starts nothing.

THE CHECKS (each PASS / FAIL; the verdict "POST-SWITCH CHECK PASS" only when every one passes):
  config     configs/P028x.json is P3 (sha256 = configs/P028x.json.p3-1123 = 70b7a1133538)
  health     /health: status ok, loaded, model = the config's model_name, max_context 262144, images on (the LAN gateway's
             "daily" test reads the same fields)
  engine     the 8080 listener's engine child: its exe = the config's exe, sha256 f078f2684360 (engine-r26p0217s2), running
             "--serve"
  env        the engine's AND the server's environment: STRATA_GR_FORK=1 (the fork ON; v0.2.17 prints no line for it),
             STRATA_PREFILL_V2=1, STRATA_POOL_DEP=1, STRATA_ADAPT_FETCH=2, STRATA_HC_UPMIX=1
  startlines the engine log since its last "engine started:" line + the server log: all five wanted lines (the v2 kernels'
             "prompt experts: v2 kernels" among them) and none of the unwanted (work/r23/port0211_rules.py BASE_PRESENT /
             BASE_ABSENT, gate 2A/2B's rule - "starting again without a drafter" among the unwanted)
  answer     the model guard and a short answer (serve_client.run_guard, gate 2C's, copied in lib/): a request naming
             deepseek-v4.1-flash -> HTTP 400 with the guard's text; then one chat (T 1.0 / top-p 0.95 / top-k 20 / min-p 0.05)
             answered with tokens
  picture    one generated picture (the round-22 synthetic 4K dashboard, pic_client.py's P1; its truth.json): the TRANSCRIBE
             prompt as Jan sends a pasted screenshot; answered, prompt tokens 1,900-2,100 (the own reader at 2,000: 2,031 in
             gate 2C on P3; mtmd at 1,000 would give ~1,050), and read: >= 10 of its 13 table rows exact (13 in the gate)
  tools      a tool call in Jan's request shape (j-calc: calculate) and in DS Harness's (d-ls: bash), toolrecovery_live.py
             (work/r22/toolrecovery, the gates' client): verdict OK each (the named tool, valid JSON, its required keys)
  chatbusy   configs/usability/bin/chat-busy.py reads the new server's /metrics (exit 0 busy / 1 quiet; 2 = it cannot
             read it: a gap could then stop 8080 mid-answer)
  kernel     bringup/lib/kcheck.sh psc-<time> (exit 0)
Before the checks: no gap open (tmp/port-gap.lockpid) and nobody being answered (chat-busy.py) - else exit 3, nothing sent.

  psc.py run [--out DIR]      the checks -> DIR/checks.txt + checks.json (default results/r26/switch-p3/post-switch-<time>/)
  psc.py selftest DIR         the verdict logic and the parsers on fixtures (no server)
Test overrides (the mock only, PSC_TEST=1 required for any of them): PSC_PORT, PSC_CFG, PSC_P3, PSC_WANT_ESHA, PSC_KCHECK,
PSC_SERVER_LOG, PSC_TOOL_SHAPES, PSC_TOOL_ONLY, PSC_LOCKPID, PSC_LAN_STATE, PSC_DS_SESSION, PSC_P3_SHA.
Exit 0 = PASS, 1 = FAIL, 3 = not run (a gap / a chat), 2 = usage.
"""
import datetime as dt
import hashlib
import importlib.util
import json
import os
import re
import subprocess
import sys
import time
from pathlib import Path

WS = Path("/home/USER/ai-speed-testing/strata-compare")
HERE = Path(__file__).resolve().parent
TEST = os.environ.get("PSC_TEST") == "1"


def ov(name, default):
    return os.environ.get(name, default) if TEST else default


PORT = int(ov("PSC_PORT", "8080"))
URL = f"http://127.0.0.1:{PORT}"
CFG = Path(ov("PSC_CFG", str(WS / "configs/P028x.json")))
P3 = Path(ov("PSC_P3", str(WS / "configs/P028x.json.p3-1123")))
P3_SHA = ov("PSC_P3_SHA", "70b7a1133538")
WANT_ESHA = ov("PSC_WANT_ESHA", "f078f2684360")
KCHECK = ov("PSC_KCHECK", str(WS / "bringup/lib/kcheck.sh"))
LOCKPID = Path(ov("PSC_LOCKPID", str(WS / "tmp/port-gap.lockpid")))
CHATBUSY = WS / "configs/usability/bin/chat-busy.py"
TOOLREC = WS / "work/r22/toolrecovery/toolrecovery_live.py"
RU = WS / "work/r23/port0211_rules.py"
TOOL_SHAPES = ov("PSC_TOOL_SHAPES", "jan,dsh")
TOOL_ONLY = ov("PSC_TOOL_ONLY", "j-calc,d-ls")
ENV_WANT = {"STRATA_GR_FORK": "1", "STRATA_PREFILL_V2": "1", "STRATA_POOL_DEP": "1", "STRATA_ADAPT_FETCH": "2", "STRATA_HC_UPMIX": "1"}
PIC_TOKENS = (1900, 2100)
PIC_ROWS_MIN = 10
PY = str(WS / ".venv/bin/python")
_M = {}


def load(name, path):
    if name not in _M:
        s = importlib.util.spec_from_file_location(name, path)
        m = importlib.util.module_from_spec(s)
        s.loader.exec_module(m)
        _M[name] = m
    return _M[name]


def sha12(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 22), b""):
            h.update(b)
    return h.hexdigest()[:12]


def http_get(path, timeout=10):
    import urllib.request
    op = urllib.request.build_opener(urllib.request.ProxyHandler({}))
    with op.open(urllib.request.Request(URL + path), timeout=timeout) as r:
        return r.status, json.loads(r.read())


def listener_pid():
    out = subprocess.run(["ss", "-ltnpH", f"sport = :{PORT}"], capture_output=True, text=True).stdout
    m = re.search(r"pid=(\d+)", out)
    return int(m.group(1)) if m else None


def children(pid):
    out = subprocess.run(["pgrep", "-P", str(pid)], capture_output=True, text=True).stdout
    return [int(x) for x in out.split()]


def proc_env_keys(pid, keys):
    """ONLY the named keys of a process's environment (nothing else is kept or printed)"""
    try:
        raw = Path(f"/proc/{pid}/environ").read_bytes()
    except OSError:
        return None
    out = {}
    for item in raw.split(b"\0"):
        k, _, v = item.partition(b"=")
        k = k.decode("utf-8", "replace")
        if k in keys:
            out[k] = v.decode("utf-8", "replace")
    return out


def engine_proc(cfg):
    """(pid, exe, cmdline) of the listener's child running the config's exe, or (None, why, None)"""
    lp = listener_pid()
    if lp is None:
        return None, f"nothing listens on {PORT}", None, None
    for c in children(lp):
        try:
            exe = os.readlink(f"/proc/{c}/exe")
            cmd = Path(f"/proc/{c}/cmdline").read_bytes().split(b"\0")
        except OSError:
            continue
        if exe == cfg["exe"]:
            return c, exe, [x.decode("utf-8", "replace") for x in cmd if x], lp
    return None, f"no child of the {PORT} listener (pid {lp}) runs {cfg['exe']}", None, lp


def start_slice(text):
    i = text.rfind("engine started: ")
    return text[i:] if i >= 0 else ""


def startlines_state(engine_log_text, server_log_text):
    ru = load("port0211_rules_psc", RU)
    txt = start_slice(engine_log_text) + "\n" + server_log_text
    want, nogo = list(ru.BASE_PRESENT), list(ru.BASE_ABSENT)
    miss = [x for x in want if x not in txt]
    found = [x for x in nogo if x in txt]
    ok = bool(start_slice(engine_log_text)) and not miss and not found
    line = (f"{len(want) - len(miss)}/{len(want)} wanted lines" + (f" (missing: {'; '.join(miss)})" if miss else "")
            + (f"; UNWANTED: {'; '.join(found)}" if found else "; none of the unwanted")
            + ("" if start_slice(engine_log_text) else "; NO 'engine started:' line in the engine log"))
    return ok, line


def picture_state(rec, pb_score=None):
    """(ok, line) of one picture answer record (pic_client.ask's + its score)"""
    if rec.get("error"):
        return False, f"error {rec['error']}"
    pt = (rec.get("usage") or {}).get("prompt_tokens")
    sc = rec.get("score") or {}
    ok_t = isinstance(pt, int) and PIC_TOKENS[0] <= pt <= PIC_TOKENS[1]
    ok_a = bool((rec.get("answer") or "").strip())
    ok_r = (sc.get("rows_exact") or 0) >= PIC_ROWS_MIN
    line = (f"prompt tokens {pt} (want {PIC_TOKENS[0]:,}-{PIC_TOKENS[1]:,}: the own reader at 2,000), answer {len(rec.get('answer') or '')} chars, "
            f"rows {sc.get('rows_exact')}/{sc.get('rows')} exact (want >= {PIC_ROWS_MIN}), fields {sc.get('fields_ok')}/{sc.get('fields')}, "
            f"logs {sc.get('logs_exact')}/{sc.get('logs')}, first word {rec.get('first_answer_token_s')} s")
    return ok_t and ok_a and ok_r, line


def tools_state(rows, want_ids):
    """(ok, line) of toolrecovery_live.py's records: every wanted prompt answered once with verdict OK, no FINISH / CUT / LEAK"""
    by = {r.get("id"): r for r in rows}
    parts, ok = [], True
    for i in want_ids:
        r = by.get(i)
        if r is None:
            parts.append(f"{i}: NOT RUN")
            ok = False
            continue
        bad_flags = [f for f in r.get("flags") or [] if f.startswith(("FINISH", "CUT", "LEAK", "server rejected"))]
        good = r.get("verdict") == "OK" and not bad_flags
        ok &= good
        parts.append(f"{i} ({r.get('shape')}): {r.get('verdict')}, calls {[c.get('name') for c in r.get('calls') or []]}, "
                     f"finish {r.get('finish')}" + (f", {'; '.join(bad_flags)}" if bad_flags else ""))
    return ok, "; ".join(parts)


def health_state(code, j, cfg):
    bad = []
    if code != 200 or not isinstance(j, dict):
        return False, f"HTTP {code}"
    for k, v in (("status", "ok"), ("loaded", True), ("model", cfg.get("model_name")), ("max_context", 262144), ("images", True)):
        if j.get(k) != v:
            bad.append(f"{k}={j.get(k)!r} (want {v!r})")
    return not bad, ("status ok, loaded, model " + str(j.get("model")) + f", max_context {j.get('max_context')}, images on") if not bad else "; ".join(bad)


def run(out):
    out.mkdir(parents=True, exist_ok=True)
    res = []

    def put(name, ok, line):
        res.append({"check": name, "status": "PASS" if ok else "FAIL", "line": line})
        print(f"{'PASS' if ok else 'FAIL'} {name}: {line}", flush=True)
    # before: no gap, nobody answered
    if LOCKPID.exists() and LOCKPID.read_text().strip():
        try:
            os.kill(int(LOCKPID.read_text().split()[0]), 0)
            print(f"NOT RUN: a gap is open ({LOCKPID}) - nothing sent", flush=True)
            return 3
        except (OSError, ValueError):
            pass
    cb = [PY, "-I", str(CHATBUSY), "--port", str(PORT)] + (["--lan-state", ov("PSC_LAN_STATE", ""), "--ds-session", ov("PSC_DS_SESSION", "")]
                                                         if TEST and os.environ.get("PSC_LAN_STATE") else [])
    r0 = subprocess.run(cb, capture_output=True, text=True)
    if r0.returncode == 0:
        print(f"NOT RUN: 8080 is answering someone or just did ({r0.stdout.strip()}) - nothing sent; try again in a few minutes", flush=True)
        return 3
    cfg = json.loads(CFG.read_text())
    # config
    s = sha12(CFG)
    put("config", s == P3_SHA and s == sha12(P3), f"configs/P028x.json sha {s} (P3 = {P3_SHA})")
    # health
    try:
        code, j = http_get("/health")
    except Exception as e:      # noqa: BLE001
        code, j = None, str(e)
    put("health", *health_state(code, j, cfg))
    # engine + env
    pid, exe, cmd, lp = engine_proc(cfg)
    if pid is None:
        put("engine", False, exe)
        put("env", False, "no engine process")
    else:
        es = sha12(f"/proc/{pid}/exe")
        put("engine", es == WANT_ESHA and sha12(cfg["exe"]) == WANT_ESHA and "--serve" in cmd,
            f"pid {pid} (comm {Path(f'/proc/{pid}/comm').read_text().strip()}), exe {exe}, sha {es} (want {WANT_ESHA}), "
            f"{'--serve' if '--serve' in cmd else 'NO --serve'}")
        bad = []
        for who, p in (("engine", pid), ("server", lp)):
            e = proc_env_keys(p, set(ENV_WANT)) or {}
            bad += [f"{who} {k}={e.get(k, 'unset')} (want {v})" for k, v in ENV_WANT.items() if e.get(k) != v]
        put("env", not bad, "engine and server: " + ", ".join(f"{k}={v}" for k, v in ENV_WANT.items()) if not bad else "; ".join(bad))
    # start lines
    try:
        elog = Path(cfg["log"]).read_text(errors="replace")
    except OSError:
        elog = ""
    slog_path = ov("PSC_SERVER_LOG", "")
    if not slog_path:
        lpf = WS / f"logs/run/strata-{PORT}.logpath"
        slog_path = lpf.read_text().strip() if lpf.exists() else ""
    try:
        slog = Path(slog_path).read_text(errors="replace") if slog_path else ""
    except OSError:
        slog = ""
    put("startlines", *startlines_state(elog, slog))
    # the guard + a short answer
    sc = load("serve_client_psc", HERE / "lib/serve_client.py")
    rg = sc.run_guard(URL, cfg["model_name"], str(out / "guard.json"))
    g = json.loads((out / "guard.json").read_text())
    put("answer", rg == 0, " | ".join(g.get("lines", [])[:2]))
    # one picture
    pc = load("pic_client_psc", HERE / "lib/pic_client.py")
    setdir = out / "picset"
    try:
        pc.cmd_set(str(setdir))
        truth = json.load(open(setdir / "truth.json"))
        text = pc.pb().TRANSCRIBE
        rec = {"picture": "P1", "kind": "transcribe", "seed": pc.PIC_SEED0 + 3}
        rec.update(pc.ask(URL, str(setdir / pc.P1_NAME), text, 1, pc.PIC_SEED0 + 3))
        rec["score"] = pc.pb().score(truth, rec.get("answer") or "")
    except Exception as e:      # noqa: BLE001
        rec = {"error": f"{type(e).__name__}: {str(e)[:200]}"}
    (out / "picture.json").write_text(json.dumps(rec, indent=1))
    put("picture", *picture_state(rec))
    # tools: Jan's shape and DS Harness's
    td = out / "tools"
    td.mkdir(exist_ok=True)
    r = subprocess.run([PY, "-I", "-B", str(TOOLREC), URL, "--label", "psc", "--shapes", TOOL_SHAPES, "--only", TOOL_ONLY,
                        "--reps", "1", "--out-dir", str(td)], capture_output=True, text=True, timeout=1800)
    (out / "tools.txt").write_text(r.stdout[-20000:] + r.stderr[-4000:])
    rows = []
    for f in sorted(td.glob("live-psc-*.jsonl")):
        rows += [json.loads(l) for l in f.read_text().splitlines() if l.strip()]
    ok, line = tools_state(rows, TOOL_ONLY.split(","))
    put("tools", ok and r.returncode == 0, line + ("" if r.returncode == 0 else f"; toolrecovery_live.py rc {r.returncode}"))
    # chat-busy reads the new server
    r1 = subprocess.run(cb, capture_output=True, text=True)
    put("chatbusy", r1.returncode in (0, 1), f"chat-busy.py exit {r1.returncode} ({r1.stdout.strip()[:120]})")
    # the kernel check
    r2 = subprocess.run(["bash", KCHECK, f"psc-{time.strftime('%m%d%H%M')}"], capture_output=True, text=True)
    put("kernel", r2.returncode == 0, f"kcheck.sh exit {r2.returncode} ({(r2.stdout + r2.stderr).strip()[-160:]})")
    fails = [x["check"] for x in res if x["status"] != "PASS"]
    verdict = "POST-SWITCH CHECK PASS: 8080 serves P3 (" + ", ".join(x["check"] for x in res) + ")" if not fails else \
        "POST-SWITCH CHECK FAIL: " + ", ".join(fails)
    print(verdict, flush=True)
    (out / "checks.json").write_text(json.dumps({"time": time.strftime("%F %T"), "url": URL, "checks": res, "verdict": verdict}, indent=1))
    (out / "checks.txt").write_text("\n".join(f"{x['status']} {x['check']}: {x['line']}" for x in res) + "\n" + verdict + "\n")
    return 0 if not fails else 1


def selftest(d):
    d = Path(d)
    d.mkdir(parents=True, exist_ok=True)
    fails = []

    def ok(c, what):
        print(("ok   " if c else "FAIL ") + what)
        if not c:
            fails.append(what)
    ru = load("port0211_rules_psc", RU)
    good = "[strata] x engine started: /e --serve\n" + "\n".join(ru.BASE_PRESENT) + "\n"
    ok(startlines_state("old run\n" + "\n".join(ru.BASE_ABSENT) + "\n" + good, "")[0], "startlines: only the slice after the LAST start counts")
    ok(not startlines_state(good + "starting again without a drafter\n", "")[0], "startlines: the drafter dropped at the start -> FAIL")
    ok(not startlines_state(good.replace("prompt experts: v2 kernels", "x"), "")[0], "startlines: no v2 kernels line -> FAIL")
    ok(not startlines_state("\n".join(ru.BASE_PRESENT), "")[0], "startlines: no 'engine started:' line -> FAIL")
    base = {"usage": {"prompt_tokens": 2031}, "answer": "x" * 900, "score": {"rows_exact": 13, "rows": 13, "fields_ok": 65, "fields": 65}}
    ok(picture_state(base)[0], "picture: 2,031 prompt tokens, 13/13 rows -> PASS")
    ok(not picture_state(dict(base, usage={"prompt_tokens": 1052}))[0], "picture: 1,052 tokens (mtmd at 1,000) -> FAIL")
    ok(not picture_state(dict(base, score={"rows_exact": 4, "rows": 13}))[0], "picture: 4/13 rows -> FAIL")
    ok(not picture_state({"error": "HTTPError"})[0], "picture: an error -> FAIL")
    rows = [{"id": "j-calc", "shape": "jan", "verdict": "OK", "flags": [], "calls": [{"name": "calculate"}], "finish": "tool_calls"},
            {"id": "d-ls", "shape": "dsh", "verdict": "OK", "flags": [], "calls": [{"name": "bash"}], "finish": "tool_calls"}]
    ok(tools_state(rows, ["j-calc", "d-ls"])[0], "tools: both OK -> PASS")
    ok(not tools_state(rows[:1], ["j-calc", "d-ls"])[0], "tools: one not run -> FAIL")
    ok(not tools_state([dict(rows[0], verdict="LOST"), rows[1]], ["j-calc", "d-ls"])[0], "tools: a LOST call -> FAIL")
    ok(not tools_state([dict(rows[0], flags=["FINISH 'stop' with 1 call(s)"]), rows[1]], ["j-calc", "d-ls"])[0], "tools: a wrong finish -> FAIL")
    cfg = {"model_name": "m"}
    hj = {"status": "ok", "loaded": True, "model": "m", "max_context": 262144, "images": True}
    ok(health_state(200, hj, cfg)[0], "health: the daily's fields -> PASS")
    ok(not health_state(200, dict(hj, loaded=False), cfg)[0] and not health_state(200, dict(hj, max_context=131072), cfg)[0]
       and not health_state(200, dict(hj, model="deepseek-v4.1-flash"), cfg)[0], "health: not loaded / 131K (a fallback) / another model -> FAIL")
    ok(proc_env_keys("self", {"PATH"}) is not None and "SECRET_THING" not in json.dumps(proc_env_keys("self", {"PATH"})),
       "proc_env_keys returns only the named keys")
    print(f"psc selftest: {len(fails)} failure(s)")
    return 1 if fails else 0


def main(argv):
    if argv[:1] == ["selftest"] and len(argv) == 2:
        return selftest(argv[1])
    if argv[:1] == ["run"]:
        out = Path(argv[argv.index("--out") + 1]) if "--out" in argv else WS / f"results/r26/switch-p3/post-switch-{time.strftime('%m%d-%H%M%S')}"
        return run(out)
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
