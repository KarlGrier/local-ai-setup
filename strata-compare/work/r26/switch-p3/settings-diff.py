#!/usr/bin/env python3
"""settings-diff.py - r26 switch prep (2026-11-23, Karl approved the switch of the daily 8080 from P028x to P3): THE SERVED
SETTINGS, P028x v P3. Read only (the two config files, the two servers' sources for their built-in output cap, the reviewed
pin lists); it starts nothing and sends nothing.

  settings-diff.py [OLD.json NEW.json] [--out FILE]      default: configs/P028x.json (today's daily) v
                                                          configs/P028x.json.p3-1123 (P3, the frozen copy, = results/r26/
                                                          port0217/r26-port0217-p3.json 70b7a1133538)
  settings-diff.py selftest

Prints (1) THE KEY SETTINGS side by side, equal or not: the context window, the output cap (a config cap and the server's own
rule), sampling, the helper / expert slots, ADAPT_FETCH, HC_UPMIX, the fork, v2, POOL_DEP, undeclared_tool_calls, the tool
repairs, the picture reader and its budget, the model id and guard, the fallback, the devices; (2) EVERY difference (every
top-level key, every env key, every arg, every nested key), each marked
  INTENDED   P3's recipe (Karl 11-21; results/r26/SWITCH-PROPOSAL-P3-1123.md "What would be served"): the engine / tree
             (exe, server), the fork (STRATA_GR_FORK), STRATA_POOL_DEP=1, v2 (STRATA_PREFILL_V2), the pins of the new
             v0.2.9-v0.2.17 defaults (switch_rules.py port_pins = the v0.2.13 port's 19, + the pins named in P3's own recipe
             comments: v0.2.14's three, v0.2.16's two, v0.2.17's), the v0.2.10+ server keys the pins came with (drafting,
             user_args, tool_markup_retry), --short-read 64, --conversation-spill-mib 0 (v0.2.16's SSD tier off, the recipe),
             the own reader at 2,000 (vision.exe, vision.max_tokens), the log
  INFO       documentation only (the _comment keys, the args' order)
  UNEXPECTED anything else
and (3) a last line: "SETTINGS DIFF: N differences, I INTENDED, U UNEXPECTED". Exit 0 = no UNEXPECTED, 1 = some, 2 = usage.
"""
import importlib.util
import json
import re
import sys
from pathlib import Path

WS = Path("/home/USER/ai-speed-testing/strata-compare")
OLD = WS / "configs/P028x.json"
NEW = WS / "configs/P028x.json.p3-1123"
SWITCH_RULES = WS / "work/r23/switch-gap/switch_rules.py"     # port_pins(): the v0.2.13 port's 19 env pins (reviewed)
SERVERS = {"old": None, "new": None}
INTENDED_TOP = {
    "exe": "the engine: engine-r26p0217s2 (f078f2684360 = v0.2.17 + our 39 commits)",
    "server": "the tree: strata-r26p0217's server (v0.2.17 layout, terminal/serve)",
    "log": "the log: P3's own engine log (see the NOTE on a gate re-using P3's file)",
    "drafting": "v0.2.10+'s server key, pinned with the defaults (the drafter = the MTP head, as P028x)",
    "user_args": "v0.2.10+'s server key, pinned with the defaults (--kv-resident 32768, as P028x's args)",
    "tool_markup_retry": "v0.2.16's tool-markup retry off beside the strict undeclared-call rule (the recipe)",
}
INTENDED_NESTED = {
    "vision.exe": "the reader: the port's own CPU picture reader (engine-r25p0216vision, = v0.2.17's)",
    "vision.max_tokens": "the reader's budget: 2,000 (the picture A/B's P2K arm)",
}
INTENDED_ARGS = {
    "--short-read": ("64", "--short-read 64, the recipe's value (P2 and P3 alike; the --short-read 40 arm is an open item)"),
    "--conversation-spill-mib": ("0", "v0.2.16's conversation-cache SSD tier off (the recipe)"),
}
INTENDED_ENV = {"STRATA_GR_FORK": ("1", "the fork ON"), "STRATA_POOL_DEP": ("1", "POOL_DEP adopted (Karl 11-21)"),
                "STRATA_PREFILL_V2": ("1", "the v2 prompt kernels")}


def load(name, path):
    s = importlib.util.spec_from_file_location(name, path)
    m = importlib.util.module_from_spec(s)
    s.loader.exec_module(m)
    return m


def port_pins():
    """switch_rules.py port_pins() (the reviewed v0.2.13 port's pins), or {} when it cannot be loaded (then only P3's own
    recipe comments name the pins - fewer keys INTENDED, never more)"""
    try:
        sys.path.insert(0, str(WS / "work/r22"))
        return dict(load("switch_rules_sd", SWITCH_RULES).port_pins())
    except Exception as e:      # noqa: BLE001
        print(f"(switch_rules.py port_pins could not be loaded: {type(e).__name__}: {e})")
        return {}


def argmap(args):
    """{flag: [values]} of an args list (a flag followed by a value that is not a flag; a bare flag = True)"""
    out, i = {}, 0
    args = [str(x) for x in args]
    while i < len(args):
        k = args[i]
        if i + 1 < len(args) and not args[i + 1].startswith("--"):
            out.setdefault(k, []).append(args[i + 1])
            i += 2
        else:
            out.setdefault(k, []).append(True)
            i += 1
    return out


def server_cap(cfg):
    """the server's built-in output rule: ANSWER_ROOM_MIN_CAP and fit_max_tokens' default, read from its sources"""
    srv = Path(cfg.get("server", ""))
    txt = ""
    for f in [srv] + sorted((srv.parent / "server_parts").glob("*.py")):
        try:
            txt += f.read_text(errors="replace")
        except OSError:
            pass
    m = re.search(r"^ANSWER_ROOM_MIN_CAP\s*=\s*(\d+)", txt, re.M)
    fit = "clamp to the room left (fit_max_tokens)" if "self.fit_max_tokens = fit_max_tokens" in txt else "?"
    return f"answer-room cap from {m.group(1) if m else '?'} tokens; no request cap: {fit}"


def get(c, path):
    d = c
    for k in path.split("."):
        if not isinstance(d, dict) or k not in d:
            return "<absent>"
        d = d[k]
    return d


def key_table(a, b):
    A, B = argmap(a.get("args", [])), argmap(b.get("args", []))
    rows = []

    def arg(f):
        return (" ".join(map(str, A[f])) if f in A else "<absent>"), (" ".join(map(str, B[f])) if f in B else "<absent>")
    for label, f in (("context window (--max-context)", "--max-context"), ("resident KV (--kv-resident)", "--kv-resident"),
                     ("KV format (--kv)", "--kv"), ("drafting window (--spec)", "--spec"), ("draft gate (--spec-min-p)", "--spec-min-p"),
                     ("prompt reads (--prefill)", "--prefill"), ("5080 expert slots (--expert-cache)", "--expert-cache"),
                     ("helper slots (--expert-cache-device1)", "--expert-cache-device1"), ("VRAM reserve (--vram-reserve-mib)", "--vram-reserve-mib"),
                     ("chat cache (--chat-cache / -mib)", "--chat-cache"), ("chat cache MiB", "--chat-cache-mib"),
                     ("conversation cache MiB", "--conversation-cache-mib"), ("conversation spill MiB", "--conversation-spill-mib"),
                     ("PLE in flight", "--ple-inflight"), ("short read", "--short-read"), ("pictures (--vision)", "--vision")):
        rows.append((label, *arg(f)))
    rows.append(("output cap (config sampling.max_tokens)", str(get(a, "sampling.max_tokens")), str(get(b, "sampling.max_tokens"))))
    rows.append(("output cap (the server's own rule)", server_cap(a), server_cap(b)))
    for k in ("temperature", "top_p", "top_k", "min_p"):
        rows.append((f"sampling default {k}", str(get(a, f"sampling.{k}")), str(get(b, f"sampling.{k}"))))
    for k in ("STRATA_ADAPT_FETCH", "STRATA_HC_UPMIX", "STRATA_GR_FORK", "STRATA_PREFILL_V2", "STRATA_POOL_DEP",
              "STRATA_DEFAULTS", "STRATA_PREFILL_CPU_SHARE", "CUDA_VISIBLE_DEVICES"):
        rows.append((f"env {k}", str(a.get("env", {}).get(k, "<absent>")), str(b.get("env", {}).get(k, "<absent>"))))
    for k in ("undeclared_tool_calls", "tool_call_recovery", "tool_markup_retry", "drafting", "model_name", "fallback", "port",
              "host", "cwd", "tokenizer", "log"):
        rows.append((k, str(get(a, k)), str(get(b, k))))
    rows.append(("model guard (model_not_running)", ", ".join(sorted(a.get("model_not_running") or {})) or "<absent>",
                 ", ".join(sorted(b.get("model_not_running") or {})) or "<absent>"))
    for k in ("vision.exe", "vision.max_tokens", "vision.gpu", "vision.threads", "vision.mmproj"):
        rows.append((f"picture reader {k.split('.')[1]}", str(get(a, k)), str(get(b, k))))
    for k in ("web_search", "mcp"):
        rows.append((k, json.dumps(a.get(k), sort_keys=True), json.dumps(b.get(k), sort_keys=True)))
    return rows


def diff(a, b, pins):
    """every difference: (where, old, new, INTENDED / INFO / UNEXPECTED, why)"""
    out = []
    comments = " ".join(str(v) for k, v in b.items() if k.startswith("_comment"))
    for k in sorted(set(a) | set(b)):
        if k in ("args", "env"):
            continue
        va, vb = a.get(k, "<absent>"), b.get(k, "<absent>")
        if va == vb:
            continue
        if k.startswith("_comment"):
            out.append((k, "(text)" if va != "<absent>" else va, "(text)" if vb != "<absent>" else vb, "INFO", "documentation"))
        elif isinstance(va, dict) and isinstance(vb, dict):
            for kk in sorted(set(va) | set(vb)):
                x, y = va.get(kk, "<absent>"), vb.get(kk, "<absent>")
                if x != y:
                    w = f"{k}.{kk}"
                    out.append((w, x, y, "INTENDED" if w in INTENDED_NESTED else "UNEXPECTED", INTENDED_NESTED.get(w, "not in P3's recipe")))
        else:
            out.append((k, va, vb, "INTENDED" if k in INTENDED_TOP else "UNEXPECTED", INTENDED_TOP.get(k, "not in P3's recipe")))
    ea, eb = a.get("env", {}), b.get("env", {})
    for k in sorted(set(ea) | set(eb)):
        x, y = ea.get(k, "<absent>"), eb.get(k, "<absent>")
        if x == y:
            continue
        if k in INTENDED_ENV and y == INTENDED_ENV[k][0]:
            st, why = "INTENDED", INTENDED_ENV[k][1]
        elif x == "<absent>" and k in pins and str(pins[k]) == str(y):
            st, why = "INTENDED", "a pinned new default (switch_rules.py port_pins, the v0.2.13 port's pins)"
        elif x == "<absent>" and re.search(rf"\b{re.escape(k)}=?{re.escape(str(y))}\b", comments):
            st, why = "INTENDED", "a pinned new default, named with this value in P3's recipe comments"
        elif x == "<absent>" and k in comments:
            st, why = "INTENDED", "a pinned new default, named in P3's recipe comments"
        else:
            st, why = "UNEXPECTED", "not in P3's recipe"
        out.append((f"env {k}", x, y, st, why))
    A, B = argmap(a.get("args", [])), argmap(b.get("args", []))
    for f in sorted(set(A) | set(B)):
        x, y = A.get(f, "<absent>"), B.get(f, "<absent>")
        if x == y:
            continue
        yv = " ".join(map(str, y)) if y != "<absent>" else y
        xv = " ".join(map(str, x)) if x != "<absent>" else x
        if f in INTENDED_ARGS and yv == INTENDED_ARGS[f][0]:
            out.append((f"arg {f}", xv, yv, "INTENDED", INTENDED_ARGS[f][1]))
        else:
            out.append((f"arg {f}", xv, yv, "UNEXPECTED", "not in P3's recipe"))
    fa = [x for x in a.get("args", []) if str(x).startswith("--")]
    fb = [x for x in b.get("args", []) if str(x).startswith("--")]
    if [x for x in fb if x in fa] != [x for x in fa if x in fb]:
        out.append(("args order", "(order)", "(order)", "UNEXPECTED", "the shared flags are in another order"))
    elif fa != fb:
        out.append(("args order", "(order)", "(order)", "INFO", "the new flags only add places; the shared flags keep their order"))
    return out


def report(old, new, pins):
    a, b = json.loads(Path(old).read_text()), json.loads(Path(new).read_text())
    lines = [f"SERVED SETTINGS: {old} (old) v {new} (new)", "", "(1) THE KEY SETTINGS (old | new; = when equal)"]
    for label, x, y in key_table(a, b):
        lines.append(f"  {label:42} {'=' if x == y else '*'} {x[:80]}" + ("" if x == y else f"  ->  {y[:110]}"))
    d = diff(a, b, pins)
    lines += ["", f"(2) EVERY DIFFERENCE ({len(d)})"]
    for w, x, y, st, why in d:
        lines.append(f"  {st:10} {w}: {str(x)[:90]} -> {str(y)[:110]}  [{why}]")
    nu = sum(1 for r in d if r[3] == "UNEXPECTED")
    ni = sum(1 for r in d if r[3] == "INTENDED")
    lines += ["", f"SETTINGS DIFF: {len(d)} differences, {ni} INTENDED, {len(d) - ni - nu} INFO, {nu} UNEXPECTED"]
    return lines, nu


def selftest():
    fails = []

    def ok(c, what):
        print(("ok   " if c else "FAIL ") + what)
        if not c:
            fails.append(what)
    pins = {"STRATA_X_PIN": "0"}
    a = {"exe": "/e/a", "server": "/s/a/serve/server.py", "args": ["--max-context", "262144", "--spec", "7", "--vision"],
         "env": {"STRATA_GR_FORK": "1", "STRATA_ADAPT_FETCH": "2"}, "sampling": {"temperature": 1.0}, "log": "/l/a",
         "vision": {"exe": "/v/a", "max_tokens": 1000}, "_comment": "x"}
    b = json.loads(json.dumps(a))
    b.update(exe="/e/b", server="/s/b/terminal/serve/server.py", log="/l/b", drafting="mtp", _comment_p3="P3 ... STRATA_Y_NEW=0 ...")
    b["vision"].update(exe="/v/b", max_tokens=2000)
    b["env"].update(STRATA_POOL_DEP="1", STRATA_X_PIN="0", STRATA_Y_NEW="0")
    b["args"] = ["--max-context", "262144", "--spec", "7", "--vision", "--short-read", "64"]
    d = {r[0]: r for r in diff(a, b, pins)}
    ok(all(d[k][3] == "INTENDED" for k in ("exe", "server", "log", "drafting", "vision.exe", "vision.max_tokens", "env STRATA_POOL_DEP",
                                           "env STRATA_X_PIN", "env STRATA_Y_NEW", "arg --short-read")) and d["_comment_p3"][3] == "INFO",
       "the recipe's changes INTENDED (engine, tree, log, reader + budget, POOL_DEP, a port pin, a pin named in the comments, "
       "--short-read 64, the drafting key); a comment INFO")
    c = json.loads(json.dumps(b))
    c["env"].update(STRATA_ADAPT_FETCH="1", STRATA_Z="1")
    c["args"] = ["--max-context", "131072", "--spec", "7", "--vision", "--short-read", "40"]
    c["sampling"] = {"temperature": 0.7}
    c["undeclared_tool_calls"] = "text"
    d = {r[0]: r for r in diff(a, c, pins)}
    ok(all(d[k][3] == "UNEXPECTED" for k in ("env STRATA_ADAPT_FETCH", "env STRATA_Z", "arg --max-context", "arg --short-read",
                                             "sampling.temperature", "undeclared_tool_calls")),
       "UNEXPECTED: ADAPT_FETCH changed, an env key not in the recipe, the context window, --short-read 40, a sampling "
       "default, the undeclared-call rule")
    e = json.loads(json.dumps(a))
    e["env"]["STRATA_GR_FORK"] = "0"
    ok({r[0]: r for r in diff(a, e, pins)}["env STRATA_GR_FORK"][3] == "UNEXPECTED", "the fork turned OFF is UNEXPECTED (only =1 is the recipe)")
    f = json.loads(json.dumps(a))
    f["args"] = ["--spec", "7", "--max-context", "262144", "--vision"]
    ok({r[0]: r for r in diff(a, f, pins)}["args order"][3] == "UNEXPECTED", "shared flags in another order: UNEXPECTED")
    ok(argmap(["--a", "1", "--b", "--c", "2"]) == {"--a": ["1"], "--b": [True], "--c": ["2"]}, "argmap: a flag with a value, a bare flag")
    print(f"settings-diff selftest: 5 checks, {len(fails)} failure(s)")
    return 1 if fails else 0


def main(argv):
    if argv[:1] == ["selftest"]:
        return selftest()
    out = None
    if "--out" in argv:
        i = argv.index("--out")
        out = argv[i + 1]
        argv = argv[:i] + argv[i + 2:]
    if len(argv) not in (0, 2):
        print(__doc__)
        return 2
    old, new = (argv if argv else (OLD, NEW))
    lines, nu = report(old, new, port_pins())
    print("\n".join(lines))
    if out:
        Path(out).write_text("\n".join(lines) + "\n")
    return 1 if nu else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
