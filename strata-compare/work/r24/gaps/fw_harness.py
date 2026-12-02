#!/usr/bin/env python3
"""fw_harness.py - P2, THE FIXED-WORK HARNESS of the r24 gaps (work/r24/gaps/gap-r24.sh), written 2026-11-13 at the desk.
NOT RUN against a real record: only `selftest` ran (synthetic records in the real file form, no engine, no GPU). ADAPTED
to results/r24/P1/FORMATS.md (sha256 in ADAPTED_TO; engine-r24diag2 01afd7048267, branch r24-diag2 6fb63f039; the reference parser
include/strata/program/window_record.hpp). Every read or write of a record goes through read_record() / write_record()
(THE ADAPTER); `formats` refuses (exit 3 / 4) when FORMATS.md is absent or is not the adapted version.

THE FILE FORM (FORMATS.md section 2, text, version 1): `#` comments; `H 1 ...`; per request `R <req> n= hash= max_new=
tcap= tend= pos0= ...`, `P <req> <ids>`, `W <req> <seq> <pos0> <T> <src> <T_mtp> <chain_n> <a> <bonus> <emit> : <rows>
[| g <greedy picks>]` per window, `L <req> <seq> <t> <id>:<logit> ...` (STRATA_WINDOW_RECORD_LOGITS=K), `E <req>
windows= produced= finish=`. src first / mtp / lookup / chain / merged. Committed tokens of a window: rows 1..a, then the
bonus; the next window sits at pos0 + a + 1 with row 0 = the bonus. A replay's own record adds `| g` (the head's greedy
pick per row) and replay=1 on its R lines.
`validate` = the engine's own rules (wrec::validate + the parser's): H version 1; R with n / hash / pos0; a P line of n
ids (its FNV-1a hash = the R line's); windows numbered 0, 1, ...; window 0 at pos0, row 0 = the prompt's token there,
source first or merged; each next window at the previous pos0 + a + 1 with row 0 = the previous bonus; 0 <= a <= T - 1;
T_mtp + chain_n = T; emit in -1..a + 1; merged only first with a = T - 1; T <= MAX_T (8: the served --spec 7 + the
lookup window); greedy picks T long; and (review 11-13) every request ENDS with its E line whose windows= is the number
of W lines; (counts, INFO) the served form's MTP windows of <= 7 rows (A0 Q0).
THE FORCED-PATH FIXTURES (main plan testing rules; Karl 11-13: MTP depths 1-6, lookup depth 7 only)
  `fixtures REC OUT` writes ONE record FX with every forced rejection and ONE reference FR, both consuming THE SAME
  COMMITTED SEQUENCE as REC (so the client sees the same tokens and every later window is the recorded one). DEPTH d =
  draft d rejected after d - 1 accepted (FORMATS.md section 3 counts the same thing from 0: "a = d and a bonus !=
  row_d+1"):
  - in window w (src mtp or lookup, not a request's first or last window, emit = a + 1, T - 1 >= d drafts, originally a >= d)
    FX writes a = d - 1 and bonus = row d (the replay takes a as written "also when the bonus equals the next draft":
    rows d .. T - 1 must be rolled back), then a FILLER window (pos0 + d, rows d .. a, all accepted, the original bonus);
  - FR splits w the same way without the rejected rows: a d-row window (rows 0 .. d - 1, all accepted, bonus row d) + the
    same filler. FX and FR differ ONLY in the rows FX computed and rejected; FX's window w is REC's window w;
  - full acceptance + bonus: REC's own windows with a = T - 1 (counted per T, replayed in every replay);
  - admission / eviction / in-flight copies: not a record edit - the policy-form replay with STRATA_ADAPT_FETCH_VERIFY=1 +
    STRATA_ADAPT_CHECKRES=1 (arm files).
  A depth the record cannot supply is NOT COVERED by name, never claimed.
THE COMPARISONS (Karl 11-13 on X2: each speculative arm against a reference scored in its own windows; separately the
wider path within rounding level of the narrow path = per-token differences no larger than today's width-to-width ones).
THE X2 STATISTIC (Karl 11-13): per field, D = the mean per-position difference (greedy picks: the mismatch fraction; top-1
logits: the mean |difference|); RATIO = D(arm, its own reference) / D(today's width-to-width pair), with its 95 %
bootstrap interval (blocks of 64 consecutive positions, 1000 resamples, at least 10 blocks a side). THE DATA DECIDE
(coordinator 11-13): the WHOLE interval <= 1.0 = PASS and the whole interval > 1.0 = FAIL, whatever its width; an
interval that straddles 1.0 decides only with a half-width <= 0.10, and then by its point (<= 1.0 PASS, > 1.0 FAIL);
straddling with a half-width > 0.10 = NOT DECIDED (resolution). A byte-identical reference (D = 0) demands D = 0.
  `fidelity SRC OWN`  the replay's own record holds exactly the replayed windows (req, seq, pos0, T, src, T_mtp, chain_n,
                      a, bonus, rows; emit where the source's is >= 0)
  `compare O FR FX FIXTURES`  per fixture region (its filler .. the next fixture of that request) and per row field: the
                      greedy pick `g` (mismatches) and the top-1 head logit `lt` (L lines; max |difference|): FX against
                      its own-windows reference FR, bounded by today's width-to-width O-FR (O = a plain replay of REC; O
                      and FR consume the same tokens in other windows): PASS when FX-FR <= TOL x O-FR (0 -> 0); NOT
                      AVAILABLE when the replays carry neither field; a fixture region with fewer common positions than
                      its filler's rows is NOT COVERED, and the verdict is PASS only when EVERY region was compared
  `resplit REC OUT --width W`  the same committed sequence, every window but a request's first and last cut to <= W rows,
                      all accepted, each window's bonus the next committed token: W = 1 is the narrow path
  `widthcmp A B [--same] [--json F]`  per field over every common position (INFO): without --same, today's width-to-width
                      differences (A and B consume the same tokens in different windows); with --same, the differences
                      between two replays of the SAME windows (a switch on vs off; FORMATS.md section 6 item 2)
  `kernelcmp BASE REPEAT ARM --wref W.json`  THE DECODE-PATH CHECK of a rounding-level kernel switch (review 11-13, A2's
                      HC_PERSIST): three replays of the same windows with the top-K logits; per field the arm's difference
                      from BASE (greedy-pick mismatch fraction; max |top-1 logit difference|) must be <= TOL x the larger of
                      the BASE-vs-REPEAT repeat and A1's width-to-width difference (W.json, A1's WCMP: Karl's X2 rule);
                      no W.json = NOT DECIDED
  `tracecheck TRACE`  the v2 routing trace (FORMATS.md section 4) read back: the STRTRC2 magic, every record's length, one
                      FILE, REQUEST = REQEND, per WINDOW one TRAILER and a multiple of n_layers LAYER records (48 with one
                      group), CAND = n_layers / NEXT = n_layers - 1 per window when the FILE record says they are on
Exit codes: 0 OK / PASS, 1 a problem / FAIL, 2 NOT AVAILABLE / cannot run, 3 FORMATS.md absent / NOT COVERED (compare),
4 FORMATS.md not the adapted version / NOT DECIDED (compare: the X2 statistic's resolution). `fw_harness.py selftest DIR` (DIR under work/r24/gaps/scratch/).
"""
import argparse
import hashlib
import struct
import json
import os
import random
import re
import sys
from pathlib import Path

sys.dont_write_bytecode = True
WS = "/home/USER/ai-speed-testing/strata-compare"
HERE = os.path.dirname(os.path.abspath(__file__))
FORMATS = os.environ.get("R24_FORMATS") if os.environ.get("R24_MOCK_DIR") else None
FORMATS = FORMATS or f"{WS}/results/r24/P1/FORMATS.md"
ADAPTED_TO = "515ed90b34661a5902a12a11c7689c4a9f85a4b1f707b47d7bd2a89804b162ef"   # FORMATS.md of 11-13 13:36 (+ the E line's produced=, the replay end line)
ROW_FIELDS = ("g", "lt")   # the replay's greedy pick per row (`| g`), the top-1 head logit (L lines)
ID_FIELDS = ("g",)
SRCS = ("first", "mtp", "lookup", "chain", "merged")
MAX_T = 8
TOL = 1.0                # Karl 11-13 (X2): (the arm's per-token difference from its own reference) / (today's width-to-width
                         # difference): the whole 95 % interval <= 1.0 PASS, wholly > 1.0 FAIL (any width)
HALF_WIDTH = 0.10        # ... an interval straddling 1.0 decides by its point only with a half-width <= 0.10, else NOT DECIDED
N_BOOT, BLOCK = 1000, 64 # moving-block bootstrap: blocks of 64 consecutive positions, 1000 resamples, a fixed seed
MIN_BLOCKS = 10          # fewer blocks a side than this: NOT DECIDED (the bootstrap cannot see the variance)
TARGETS = [("mtp", d) for d in range(1, 7)] + [("lookup", 7)]
if os.environ.get("R24_MOCK_DIR"):                  # (gap-mock-test.sh only: its own FORMATS.md)
    _m = Path(os.environ["R24_MOCK_DIR"])
    ADAPTED_TO = (_m / "adapted_to.txt").read_text().strip() if (_m / "adapted_to.txt").exists() else None


# ============================================================================ THE ADAPTER (the only file-form code)
def fnv1a_ids(ids):
    """FORMATS.md section 2: FNV-1a 64 over the ids as 4-byte little-endian int32"""
    h = 14695981039346656037
    for x in ids:
        for b in int(x).to_bytes(4, "little", signed=True):
            h ^= b
            h = (h * 1099511628211) & 0xFFFFFFFFFFFFFFFF
    return h


def _kv(toks, where):
    out = {}
    for t in toks:
        k, eq, v = t.partition("=")
        if not eq or not k:
            raise ValueError(f"{where}: key=value expected: {t}")
        out[k] = v
    return out


def read_record(path):
    """{"head": [the H / comment lines before the first request], "reqs": [request]}; a request: {"req", "n", "hash",
    "max_new", "tcap", "tend", "pos0", "keys" (the R line's key=value, in order), "P" (ids or None), "W" [window],
    "L" {(seq, t): [(id, logit)]}, "E" (key=value or None)}; a window: {"req", "seq", "pos0", "T", "src", "T_mtp",
    "chain_n", "a", "bonus", "emit", "ids" (the rows), "g" (picks or None), "commit" (rows 1..a + the bonus)} (+ "lt",
    "lid": the top-1 logit / id per row where L lines exist)"""
    head, reqs, at, header = [], [], {}, False
    with open(path, encoding="utf-8") as f:
        for n, line in enumerate(f, 1):
            s = line.strip()
            if not s:
                continue
            if s.startswith("#"):
                if not reqs:
                    head.append(s)
                continue
            tok = s.split()
            k = tok[0]
            where = f"{path}:{n}"
            if k == "H":
                if len(tok) < 2 or tok[1] != "1":
                    raise ValueError(f"{where}: header version 1 expected")
                header = True
                head.append(s)
                continue
            if not header:
                raise ValueError(f"{where}: the H header line must come first")
            if len(tok) < 2 or not tok[1].lstrip("-").isdigit():
                raise ValueError(f"{where}: a request id expected after {k!r}")
            rq = int(tok[1])
            if k == "R":
                if rq in at:
                    raise ValueError(f"{where}: request {rq} starts twice")
                kv = _kv(tok[2:], where)
                if not all(x in kv for x in ("n", "hash", "pos0")):
                    raise ValueError(f"{where}: an R line needs n=, hash= and pos0=")
                r = {"req": rq, "n": int(kv["n"]), "hash": int(kv["hash"], 16), "max_new": int(kv.get("max_new", 0)),
                     "tcap": int(kv.get("tcap", 0)), "tend": int(kv.get("tend", -1)), "pos0": int(kv["pos0"]),
                     "keys": kv, "P": None, "W": [], "L": {}, "E": None}
                at[rq] = r
                reqs.append(r)
                continue
            if rq not in at:
                raise ValueError(f"{where}: request {rq} has no R line before this")
            r = at[rq]
            if r["E"] is not None:
                raise ValueError(f"{where}: request {rq} already ended (E)")
            if k == "P":
                if r["P"] is not None:
                    raise ValueError(f"{where}: a second P line")
                r["P"] = [int(x) for x in tok[2:]]
                if len(r["P"]) != r["n"]:
                    raise ValueError(f"{where}: the P line holds {len(r['P'])} ids, n={r['n']}")
            elif k == "W":
                if len(tok) < 12 or tok[11] != ":":
                    raise ValueError(f"{where}: W <req> <seq> <pos0> <T> <src> <T_mtp> <chain_n> <a> <bonus> <emit> : <rows>")
                if tok[5] not in SRCS:
                    raise ValueError(f"{where}: unknown draft source {tok[5]!r}")
                rest = tok[12:]
                g = None
                if "|" in rest:
                    i = rest.index("|")
                    if i + 1 >= len(rest) or rest[i + 1] != "g":
                        raise ValueError(f"{where}: '| g <picks>' expected")
                    g = [int(x) for x in rest[i + 2:]]
                    rest = rest[:i]
                w = {"req": rq, "seq": int(tok[2]), "pos0": int(tok[3]), "T": int(tok[4]), "src": tok[5], "T_mtp": int(tok[6]),
                     "chain_n": int(tok[7]), "a": int(tok[8]), "bonus": int(tok[9]), "emit": int(tok[10]),
                     "ids": [int(x) for x in rest], "g": g}
                if not 1 <= w["T"] <= 16 or len(w["ids"]) != w["T"]:
                    raise ValueError(f"{where}: the window holds {len(w['ids'])} rows, T={w['T']}")
                if g is not None and len(g) != w["T"]:
                    raise ValueError(f"{where}: the greedy picks are not T")
                w["commit"] = w["ids"][1:w["a"] + 1] + [w["bonus"]]
                r["W"].append(w)
            elif k == "L":
                r["L"][(int(tok[2]), int(tok[3]))] = [(int(x.split(":")[0]), float(x.split(":")[1])) for x in tok[4:]]
            elif k == "E":
                r["E"] = _kv(tok[2:], where)
            else:
                raise ValueError(f"{where}: unknown record {k!r}")
    if not header:
        raise ValueError(f"{path}: no H header line")
    for r in reqs:            # the top-1 logit / id per row from the L lines
        for w in r["W"]:
            ls = [r["L"].get((w["seq"], t)) for t in range(w["T"])]
            if any(ls):
                w["lt"] = [x[0][1] if x else None for x in ls]
                w["lid"] = [x[0][0] if x else None for x in ls]
    return {"head": head, "reqs": reqs}


def windows_of(rec):
    return [w for r in rec["reqs"] for w in r["W"]]


def read_windows(path):
    return windows_of(read_record(path))


def w_line(w):
    s = (f"W {w['req']} {w['seq']} {w['pos0']} {w['T']} {w['src']} {w['T_mtp']} {w['chain_n']} {w['a']} {w['bonus']} {w['emit']} :"
         + "".join(f" {x}" for x in w["ids"]))
    if w.get("g"):
        s += " | g" + "".join(f" {x}" for x in w["g"])
    return s


def write_record(path, rec, keep_logits=False):
    """the record (its H line, every request's R / P / W / [L] / E); E's windows= follows the windows written"""
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    out = list(rec["head"]) or ["# strata window record (r24 P2)", "H 1"]
    for r in rec["reqs"]:
        out.append(f"R {r['req']} " + " ".join(f"{k}={v}" for k, v in r["keys"].items()))
        if r["P"] is not None:
            out.append(f"P {r['req']} " + " ".join(map(str, r["P"])))
        for w in r["W"]:
            out.append(w_line(w))
            if keep_logits:
                for t in range(w["T"]):
                    lg = r["L"].get((w["seq"], t))
                    if lg:
                        out.append(f"L {r['req']} {w['seq']} {t} " + " ".join(f"{i}:{v:.6g}" for i, v in lg))
        if r["E"] is not None:
            e = dict(r["E"], windows=str(len(r["W"])))
            out.append(f"E {r['req']} " + " ".join(f"{k}={v}" for k, v in e.items()))
    tmp = str(path) + ".new"
    Path(tmp).write_text("\n".join(out) + "\n", encoding="utf-8")
    os.replace(tmp, path)


def sha256_file(p, n=None):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()[:n] if n else h.hexdigest()


def formats_state():
    """(code, text): 0 the adapter matches FORMATS.md; 3 FORMATS.md absent; 4 present but not the adapted version"""
    if not os.path.exists(FORMATS):
        return 3, f"WAITS ON FORMATS.md: {FORMATS} does not exist yet"
    s = sha256_file(FORMATS)
    if ADAPTED_TO is None or s != ADAPTED_TO:
        return 4, (f"FORMATS.md (sha256 {s[:12]}) is not the version this harness was adapted to "
                   f"({'none' if ADAPTED_TO is None else ADAPTED_TO[:12]}): re-check read_record / write_record / validate / "
                   "ROW_FIELDS and r24_rules.py P1_IFACE against it, then set ADAPTED_TO")
    return 0, f"FORMATS OK: the adapter matches FORMATS.md {s[:12]}"


# ============================================================================ validate / counts
def req_problems(r, max_t=MAX_T):
    bad = []
    tag = f"request {r['req']}"
    if not r["W"]:
        return [f"{tag}: no window"]
    if r["pos0"] >= r["n"]:
        bad.append(f"{tag}: pos0 is not inside the prompt")
    if r["P"] is not None and fnv1a_ids(r["P"]) != r["hash"]:
        bad.append(f"{tag}: the P line's FNV-1a hash is not the R line's")
    pos, x = r["pos0"], (r["P"][r["pos0"]] if r["P"] is not None and r["pos0"] < len(r["P"]) else None)
    for i, w in enumerate(r["W"]):
        t = f"{tag} window {w['seq']}"
        if w["seq"] != i:
            bad.append(f"{t}: window numbers must run 0, 1, ... (expected {i})")
        if w["T"] > max_t:
            bad.append(f"{t}: T {w['T']} is wider than the engine's windows ({max_t})")
        if not 0 <= w["a"] <= w["T"] - 1:
            bad.append(f"{t}: a must be in 0..T-1")
        if w["T_mtp"] < 1 or w["chain_n"] < 0 or w["T_mtp"] + w["chain_n"] != w["T"]:
            bad.append(f"{t}: T_mtp + chain_n must be T")
        if not -1 <= w["emit"] <= w["a"] + 1:
            bad.append(f"{t}: emit must be -1 or 0..a+1")
        if w["src"] == "merged" and (i != 0 or w["a"] != w["T"] - 1):
            bad.append(f"{t}: a merged window is the first and commits all its rows")
        if i == 0 and w["src"] not in ("first", "merged"):
            bad.append(f"{t}: the first window's source is first or merged")
        if i > 0 and w["src"] in ("first", "merged"):
            bad.append(f"{t}: source {w['src']} after the first window")
        if w["pos0"] != pos:
            bad.append(f"{t}: pos0 {w['pos0']}, the history says {pos}")
        if x is not None and w["ids"][0] != x:
            bad.append(f"{t}: row 0 is {w['ids'][0]}, the history says {x}")
        pos, x = w["pos0"] + w["a"] + 1, w["bonus"]
        if len(bad) > 6:
            break
    if r["E"] is None:
        bad.append(f"{tag}: no E line (the request did not end in the record)")
    elif r["E"].get("windows") != str(len(r["W"])):
        bad.append(f"{tag}: the E line says windows={r['E'].get('windows')}, the record holds {len(r['W'])}")
    elif "produced" not in r["E"]:
        bad.append(f"{tag}: the E line has no produced= (the replay refuses it)")
    return bad


def problems(rec, limit=20):
    bad = []
    for r in rec["reqs"]:
        bad += req_problems(r)
        if len(bad) >= limit:
            break
    if not rec["reqs"]:
        bad.append("no request")
    return bad[:limit]


def counts(rec):
    wins = windows_of(rec)
    by, acc, full = {}, {}, {}
    dt = {s: [0] * 16 for s in SRCS}
    da = {s: [0] * 16 for s in SRCS}
    for w in wins:
        k = f"{w['src']}:{w['T']}"
        by[k] = by.get(k, 0) + 1
        acc.setdefault(k, [0] * w["T"])[w["a"]] += 1
        for j in range(1, w["T"]):
            if w["a"] >= j - 1:
                dt[w["src"]][j] += 1
                if w["a"] >= j:
                    da[w["src"]][j] += 1
        if w["T"] > 1 and w["a"] == w["T"] - 1:
            full[k] = full.get(k, 0) + 1
    return {"requests": len(rec["reqs"]), "windows": len(wins), "by_src_T": dict(sorted(by.items())),
            "accepted_hist": dict(sorted(acc.items())),
            "depth": {s: {str(j): [da[s][j], dt[s][j]] for j in range(1, 16) if dt[s][j]} for s in SRCS if any(dt[s])},
            "full_acceptance": dict(sorted(full.items())), "committed": sum(len(w["commit"]) for w in wins),
            "info": [f"{n} MTP window(s) of 8 rows (A0: the served form's MTP windows hold <= 7)" for n in [by.get("mtp:8", 0)] if n]}


def committed_stream(rec):
    """{req: [(pos, token)]}: per window rows 1..a + the bonus at pos0 + 1 .."""
    return {r["req"]: [(w["pos0"] + 1 + i, t) for w in r["W"] for i, t in enumerate(w["commit"])] for r in rec["reqs"]}


# ============================================================================ fixtures / resplit
def clone(rec):
    return {"head": list(rec["head"]),
            "reqs": [dict(r, keys=dict(r["keys"]), P=None if r["P"] is None else list(r["P"]), W=[], L={},
                          E=None if r["E"] is None else dict(r["E"])) for r in rec["reqs"]]}


def renumber(ws):
    for k, w in enumerate(ws):
        w["seq"] = k
    return ws


def win(base, **kw):
    w = {k: base[k] for k in ("req", "seq", "pos0", "T", "src", "T_mtp", "chain_n", "a", "bonus", "emit")}
    w["ids"] = list(base["ids"])
    w["g"] = None
    w.update(kw)
    if w["chain_n"] == 0 or "T" in kw:
        w["T_mtp"], w["chain_n"] = w["T"], 0
    w["commit"] = w["ids"][1:w["a"] + 1] + [w["bonus"]]
    return w


def make_fixtures(rec, targets=TARGETS):
    """(FX record, FR record, [fixture], [not covered])"""
    reqs = rec["reqs"]
    used_req, plan, missing, taken = set(), [], [], set()
    for s, d in targets:
        best = None
        for pass_ in (0, 1):                         # pass 0: a request without a fixture yet; pass 1: any request
            for r in reqs:
                if pass_ == 0 and r["req"] in used_req:
                    continue
                ws = r["W"]
                for k in range(1, len(ws) - 1):     # never a request's first or last window
                    w = ws[k]
                    if (r["req"], k) in taken or (r["req"], k - 1) in taken or (r["req"], k + 1) in taken:
                        continue
                    if w["src"] == s and w["chain_n"] == 0 and w["T"] - 1 >= d and w["a"] >= d and w["emit"] == w["a"] + 1:
                        best = (r["req"], k)
                        break
                if best:
                    break
            if best:
                break
        if best is None:
            missing.append(f"{s} depth {d}: no {s} window with {d} or more drafts and draft {d} accepted (not a first or last window)")
            continue
        taken.add(best)
        used_req.add(best[0])
        plan.append((s, d) + best)
    edits = {(rq, k): (s, d) for s, d, rq, k in plan}
    fx, fr, fixtures = clone(rec), clone(rec), []
    for rx, rf, r in zip(fx["reqs"], fr["reqs"], reqs):
        ox, orf = [], []
        for k, w in enumerate(r["W"]):
            if (r["req"], k) not in edits:
                ox.append(win(w))
                orf.append(win(w))
                continue
            s, d = edits[(r["req"], k)]
            a, ids = w["a"], w["ids"]
            ox.append(win(w, a=d - 1, bonus=ids[d], emit=d))                          # rows d .. T-1 rejected
            orf.append(win(w, T=d, ids=list(ids[:d]), a=d - 1, bonus=ids[d], emit=d))  # the same rows, the rejected ones never fed
            fill = dict(pos0=w["pos0"] + d, T=a - d + 1, ids=list(ids[d:a + 1]), a=a - d, bonus=w["bonus"], emit=a - d + 1)
            ox.append(win(w, **fill))
            orf.append(win(w, **fill))
            fixtures.append({"src": s, "depth": d, "req": r["req"], "seq": w["seq"], "pos0": w["pos0"], "T": w["T"], "a_orig": a,
                             "rejected_rows": w["T"] - d, "filler_T": a - d + 1})
        rx["W"], rf["W"] = renumber(ox), renumber(orf)
    return fx, fr, fixtures, missing


def resplit(rec, width):
    """the same committed sequence; every window but a request's first and last cut into windows of <= WIDTH rows, all
    accepted, each one's bonus the next committed token"""
    out = clone(rec)
    for ro, r in zip(out["reqs"], rec["reqs"]):
        ws = r["W"]
        if len(ws) < 3:
            ro["W"] = [win(w) for w in ws]
            continue
        tok = {}
        for w in ws:
            for i, t in enumerate(w["commit"]):
                tok[w["pos0"] + 1 + i] = t
        p, end = ws[1]["pos0"], ws[-1]["pos0"]
        nw = [win(ws[0])]
        while p < end:
            T = min(width, end - p)
            nw.append(win(ws[1], src="mtp", pos0=p, T=T, ids=[tok[p + i] for i in range(T)], a=T - 1, bonus=tok[p + T], emit=T))
            p += T
        nw.append(win(ws[-1]))
        ro["W"] = renumber(nw)
    return out


# ============================================================================ fidelity / compare
FKEYS = ("req", "seq", "pos0", "T", "src", "T_mtp", "chain_n", "a", "bonus")


def fidelity(src, own, prefix=False):
    if prefix:   # (X9: a replay of the first requests of another gap's record)
        src = {"head": src["head"], "reqs": src["reqs"][:len(own["reqs"])]}
    a, b = windows_of(src), windows_of(own)
    if len(a) != len(b):
        n = min(len(a), len(b))
        first = next((i for i in range(n) if any(a[i][k] != b[i][k] for k in FKEYS) or a[i]["ids"] != b[i]["ids"]), n)
        return False, f"{len(b)} windows replayed for {len(a)} recorded; the first difference at window {first}"
    for i, (x, y) in enumerate(zip(a, b)):
        diff = [k for k in FKEYS if x[k] != y[k]] + (["rows"] if x["ids"] != y["ids"] else []) \
            + (["emit"] if x["emit"] >= 0 and x["emit"] != y["emit"] else [])
        if diff:
            return False, f"window {i} (req {x['req']} seq {x['seq']}) differs in {diff}"
    return True, f"FIDELITY OK: {len(a)} windows, {sum(len(w['commit']) for w in a)} committed tokens, identical"


def per_pos(wins, field):
    """{(req, pos0 + t): value} of a per-row field, rows 0 .. a (the outputs the window used)"""
    out = {}
    for w in wins:
        v = w.get(field)
        if not isinstance(v, list):
            continue
        for t, x in enumerate(v[:w["a"] + 1]):
            if x is not None:
                out[(w["req"], w["pos0"] + t)] = x
    return out


def dist(field, va, vb, keys):
    if field in ID_FIELDS:
        return sum(1 for k in keys if va[k] != vb[k])
    return max((abs(va[k] - vb[k]) for k in keys), default=0.0)


def compare(o, fr, fx, fixtures, fields=None):
    """(code, lines): code 0 PASS, 1 FAIL, 2 NOT AVAILABLE"""
    fields = list(ROW_FIELDS if fields is None else fields)
    wo, wr, wx = windows_of(o), windows_of(fr), windows_of(fx)
    lines, code, used, uncovered = [], 0, 0, 0
    for f in fields:
        po, pr, px = per_pos(wo, f), per_pos(wr, f), per_pos(wx, f)
        if not (po and pr and px):
            lines.append(f"{f}: NOT AVAILABLE (a replay without the field)")
            continue
        used += 1
        for fz in fixtures:
            r, p0 = fz["req"], fz["pos0"]
            nxt = min([q["pos0"] for q in fixtures if q["req"] == r and q["pos0"] > p0], default=None)
            keys = [k for k in px if k[0] == r and k[1] >= p0 + fz["depth"] and (nxt is None or k[1] < nxt) and k in pr and k in po]
            if len(keys) < max(1, int(fz.get("filler_T", 1))):
                uncovered += 1
                lines.append(f"{f} {fz['src']} depth {fz['depth']} (req {r}): NOT COVERED ({len(keys)} common positions after "
                             f"the fixture, fewer than its filler's {fz.get('filler_T')} rows)")
                continue
            dfr, dfo, dor = dist(f, px, pr, keys), dist(f, px, po, keys), dist(f, po, pr, keys)
            u = "mismatches" if f in ID_FIELDS else "max |diff|"
            lines.append(f"{f} {fz['src']} depth {fz['depth']} (req {r}, {len(keys)} positions, INFO): {u} FX-FR {dfr:.6g}, "
                         f"width-to-width O-FR {dor:.6g}, FX-O {dfo:.6g}")
        regions = [(fz["req"], fz["pos0"] + fz["depth"], min([q["pos0"] for q in fixtures if q["req"] == fz["req"] and q["pos0"] > fz["pos0"]],
                    default=None)) for fz in fixtures]
        inreg = lambda k: any(k[0] == r_ and k[1] >= a_ and (b_ is None or k[1] < b_) for r_, a_, b_ in regions)
        num, den = diffs(fx, fr, f, inreg), diffs(o, fr, f, inreg)
        common = {(r_, q) for r_, q, _ in num} & {(r_, q) for r_, q, _ in den}
        num = [x for x in num if (x[0], x[1]) in common]
        den = [x for x in den if (x[0], x[1]) in common]
        c_, t_ = x2_verdict(num, den_paired=den)
        c_ = 4 if c_ == 2 else c_                       # (4 = NOT DECIDED: resolution; 2 stays NOT AVAILABLE)
        code = 1 if (code == 1 or c_ == 1) else max(code, c_)
        lines.insert(0, f"{f} (every fixture region pooled): FX-FR against the width-to-width O-FR: {t_}")
    if not used:
        return 2, ["NOT AVAILABLE: the replays carry no per-row target values (no `| g` picks, no L lines): the fixtures show the "
                   "forced path RAN on the same committed sequence, not that the target state after it is right"] + lines
    if code in (0, 4) and uncovered:
        return 3, [f"NOT COVERED: {uncovered} fixture region(s) not compared - PASS needs every region"] + lines
    if not fixtures:
        return 3, ["NOT COVERED: no fixture"] + lines
    return code, lines


def metrics(a, b, fields=None):
    """{field: {"positions", "mismatches" | "max_abs", "frac" (ids)}} over the common positions of two records"""
    wa, wb = windows_of(a), windows_of(b)
    out = {}
    for f in list(ROW_FIELDS if fields is None else fields):
        pa, pb = per_pos(wa, f), per_pos(wb, f)
        keys = [k for k in pa if k in pb]
        if not keys:
            continue
        if f in ID_FIELDS:
            m = dist(f, pa, pb, keys)
            out[f] = {"positions": len(keys), "mismatches": m, "frac": m / len(keys)}
        else:
            out[f] = {"positions": len(keys), "max_abs": dist(f, pa, pb, keys)}
    return out


def diffs(a, b, field, keep=None):
    """[(req, pos, d)] over the common positions: d = |va - vb| (logits) or 1 / 0 (picks differ / agree); KEEP filters keys"""
    pa, pb = per_pos(windows_of(a), field), per_pos(windows_of(b), field)
    out = []
    for k in sorted(pa):
        if k in pb and (keep is None or keep(k)):
            out.append((k[0], k[1], float(pa[k] != pb[k]) if field in ID_FIELDS else abs(pa[k] - pb[k])))
    return out


def blocks(ds):
    """the per-position values cut into blocks of BLOCK consecutive positions (within a request)"""
    out, cur, last = [], [], None
    for r, _, d in ds:
        if (r != last and cur) or len(cur) >= BLOCK:
            out.append(cur)
            cur = []
        cur.append(d)
        last = r
    if cur:
        out.append(cur)
    return out


def mean(x):
    return sum(x) / len(x) if x else 0.0


def ratio_ci(num, den_paired=None, den_indep=None, seed=11):
    """(point, lo, hi) of mean(num) / max(mean(den_paired), mean(den_indep)); NUM and DEN_PAIRED share positions (the same
    blocks are drawn for both), DEN_INDEP is another run's (its own blocks); None when a denominator is 0"""
    import random as _r
    rng = _r.Random(seed)
    bn = blocks(num)
    bp = blocks(den_paired) if den_paired else None
    bi = blocks(den_indep) if den_indep else None

    def r_of(nb, pb, ib):
        n = mean([d for b in nb for d in b])
        dd = max(mean([d for b in pb for d in b]) if pb else 0.0, mean([d for b in ib for d in b]) if ib else 0.0)
        return None if dd == 0 else n / dd
    pt = r_of(bn, bp, bi)
    if pt is None:
        return None
    rs = []
    for _ in range(N_BOOT):
        idx = [rng.randrange(len(bn)) for _ in bn]
        nb = [bn[i] for i in idx]
        pb = [bp[i] for i in idx] if bp and len(bp) == len(bn) else bp
        ib = [bi[rng.randrange(len(bi))] for _ in bi] if bi else None
        v = r_of(nb, pb, ib)
        if v is not None:
            rs.append(v)
    rs.sort()
    if not rs:
        return pt, pt, pt
    return pt, rs[int(0.025 * (len(rs) - 1))], rs[int(0.975 * (len(rs) - 1))]


def x2_verdict(num, den_paired=None, den_indep=None):
    """(code, text): 0 PASS, 1 FAIL, 2 NOT DECIDED (resolution), by THE X2 STATISTIC"""
    if not num:
        return 2, "no positions"
    dn = mean([d for _, _, d in num])
    nb = [len(blocks(x)) for x in (num, den_indep) if x]
    if min(nb) < MIN_BLOCKS:
        return 2, (f"{len(num)} positions ({nb[0]} blocks of {BLOCK}){'; the reference ' + str(len(den_indep)) + ' (' + str(nb[-1]) + ' blocks)' if den_indep else ''}: "
                   f"fewer than {MIN_BLOCKS} blocks a side - NOT DECIDED (resolution; more positions needed)")
    rc = ratio_ci(num, den_paired, den_indep)
    if rc is None:
        return (0, f"the reference pair is identical (D = 0) and so is the arm (D {dn:.3g})") if dn == 0 else                (1, f"the reference pair is identical (D = 0) but the arm differs (D {dn:.3g}) -> FAIL")
    pt, lo, hi = rc
    hw = (hi - lo) / 2
    txt = f"ratio {pt:.3f} [95 % {lo:.3f}, {hi:.3f}] over {len(num)} positions"
    if hi <= TOL:
        return 0, f"{txt} -> PASS (the whole interval <= {TOL})"
    if lo > TOL:
        return 1, f"{txt} -> FAIL (the whole interval > {TOL})"
    if hw > HALF_WIDTH:
        return 2, (f"{txt}: the interval straddles {TOL} with a half-width {hw:.3f} > {HALF_WIDTH} - NOT DECIDED (resolution; "
                   "more positions needed)")
    return (0 if pt <= TOL else 1), (f"{txt}: the interval straddles {TOL}, half-width {hw:.3f} <= {HALF_WIDTH} -> "
                                     f"{'PASS (point <= ' if pt <= TOL else 'FAIL (point > '}{TOL})")


def n_needed(ds):
    """positions a side for a 0.10 half-width at a ratio near 1 (two independent means): 2 x (1.96 CV / 0.10)^2"""
    x = [d for _, _, d in ds]
    m = mean(x)
    if not x or m == 0:
        return None
    sd = (sum((v - m) ** 2 for v in x) / max(1, len(x) - 1)) ** 0.5
    return int(2 * (1.96 * (sd / m) / HALF_WIDTH) ** 2 * max(1.0, BLOCK ** 0.5 / 4)) + 1


def widthcmp(a, b, fields=None):
    m = metrics(a, b, fields)
    out = []
    for f in list(ROW_FIELDS if fields is None else fields):
        if f not in m:
            out.append(f"{f}: no common positions")
        elif f in ID_FIELDS:
            out.append(f"{f}: {m[f]['positions']} positions, mismatches {m[f]['mismatches']}")
        else:
            out.append(f"{f}: {m[f]['positions']} positions, max |diff| {m[f]['max_abs']:.6g}")
    return out


def kernelcmp(base, rep_, arm, wref):
    """(code, lines): 0 PASS (rounding-level on the decode path by THE X2 STATISTIC), 1 FAIL, 2 NOT DECIDED. The arm's
    per-position difference from BASE over max(the BASE-vs-REPEAT repeat (the same positions), A1's width-to-width WREF
    (its per-position values, another run))"""
    lines, code, used = [], 0, 0
    for f in ROW_FIELDS:
        num, rp = diffs(base, arm, f), diffs(base, rep_, f)
        w = (wref or {}).get(f, {}).get("diffs")
        if not num or not rp:
            lines.append(f"{f}: NOT AVAILABLE in the three replays")
            continue
        if w is None:
            lines.append(f"{f}: A1's width-to-width reference has no per-position values - NOT DECIDED")
            code = max(code, 2) if code != 1 else 1
            continue
        used += 1
        wd = [(r_, q, d) for r_, q, d in w]
        c_, t_ = x2_verdict(num, den_paired=rp, den_indep=wd)
        code = 1 if (code == 1 or c_ == 1) else max(code, c_)
        lines.append(f"{f} ({'greedy-pick mismatch' if f in ID_FIELDS else 'top-1 logit |difference|'}, arm-base over max(repeat, A1's "
                     f"width-to-width)): {t_}; A1's count for a 0.10 half-width {(wref or {}).get(f, {}).get('n_needed', '?')}")
    if not used:
        return 2, ["NOT DECIDED: " + ("no field both in the replays and in A1's reference" if wref else "A1's width-to-width reference (WCMP) is missing")] + lines
    return code, lines


# ============================================================================ the v2 routing trace (section 4)
TRACE_MAGIC = b"STRTRC2\0"
TNAMES = {1: "FILE", 2: "REQUEST", 3: "RESIDENCY", 4: "WINDOW", 5: "LAYER", 6: "TRAILER", 7: "CAND", 8: "NEXT", 9: "ADAPT",
          10: "APPLY", 11: "REQEND"}


def trace_check(path):
    """(problems, summary) of a --dump-routing-v2 file: the record framing and the per-window counts"""
    data = Path(path).read_bytes()
    bad, cnt, per, hdr = [], {}, {}, None
    if data[:8] != TRACE_MAGIC:
        return [f"not a v2 trace (the first 8 bytes are {data[:8]!r})"], {}
    off = 8
    while off < len(data):
        if off + 8 > len(data):
            bad.append(f"a truncated record header at byte {off}")
            break
        typ, ln = struct.unpack_from("<II", data, off)
        off += 8
        if off + ln > len(data):
            bad.append(f"a truncated {TNAMES.get(typ, typ)} record at byte {off - 8} ({ln} bytes)")
            break
        pl = data[off:off + ln]
        off += ln
        nm = TNAMES.get(typ, f"type{typ}")
        cnt[nm] = cnt.get(nm, 0) + 1
        if typ == 1 and ln >= 36:
            v = struct.unpack_from("<I8i", pl)
            hdr = {"version": v[0], "n_layers": v[1], "n_expert": v[2], "k": v[3], "max_t": v[4], "n_helpers": v[5],
                   "cand_m": v[6], "next_k": v[7], "next_p": v[8]}
        elif typ in (4, 5, 6, 7, 8) and ln >= 16:
            key = struct.unpack_from("<qq", pl)
            d = per.setdefault(key, {"WINDOW": 0, "LAYER": 0, "TRAILER": 0, "CAND": 0, "NEXT": 0})
            d[nm] += 1
    if cnt.get("FILE") != 1 or hdr is None:
        bad.append(f"{cnt.get('FILE', 0)} FILE record(s) (want 1)")
    elif hdr["version"] != 2:
        bad.append(f"FILE version {hdr['version']} (want 2)")
    if cnt.get("REQUEST", 0) != cnt.get("REQEND", 0) or not cnt.get("REQUEST"):
        bad.append(f"{cnt.get('REQUEST', 0)} REQUEST / {cnt.get('REQEND', 0)} REQEND records")
    nl = hdr["n_layers"] if hdr else 0
    wb = []
    for key, d in per.items():
        why = []
        if d["WINDOW"] != 1 or d["TRAILER"] != 1:
            why.append(f"{d['WINDOW']} WINDOW / {d['TRAILER']} TRAILER")
        if nl and (d["LAYER"] == 0 or d["LAYER"] % nl):
            why.append(f"{d['LAYER']} LAYER records (want a multiple of {nl})")
        if hdr and hdr["cand_m"] > 0 and d["CAND"] != nl:
            why.append(f"{d['CAND']} CAND (want {nl})")
        if hdr and hdr["next_p"] > 0 and d["NEXT"] != nl - 1:
            why.append(f"{d['NEXT']} NEXT (want {nl - 1})")
        if why:
            wb.append(f"window {key}: {', '.join(why)}")
    if wb:
        bad.append(f"{len(wb)} of {len(per)} windows: {wb[0]}")
    lay = sorted({d["LAYER"] for d in per.values()})
    return bad, {"bytes": len(data), "records": cnt, "windows": len(per), "file": hdr, "layer_records_per_window": lay[:4]}


def synth_trace(path, n_req=2, n_win=5, n_layers=48, cand=0, nxt=0, bad_layer=False):
    """(the selftest and the mock) a framing-correct v2 trace with empty-but-keyed payloads"""
    rec = lambda typ, pl: struct.pack("<II", typ, len(pl)) + pl
    out = [TRACE_MAGIC, rec(1, struct.pack("<I8i", 2, n_layers, 256, 10, 8, 1, cand, 14 if nxt else 0, nxt) + b"\0" * 32)]
    for r in range(n_req):
        out.append(rec(2, struct.pack("<qq", r, 0) + b"\0" * 16))
        out.append(rec(3, struct.pack("<qq", r, 0)))
        for s in range(n_win):
            k = struct.pack("<qq", r, s)
            out.append(rec(4, k + b"\0" * 8))
            for l in range(n_layers - (1 if bad_layer and s == 2 else 0)):
                out.append(rec(5, k + struct.pack("<i", l)))
            out.append(rec(6, k))
            out += [rec(7, k)] * (n_layers if cand else 0) + [rec(8, k)] * (n_layers - 1 if nxt else 0)
        out.append(rec(11, struct.pack("<qq", r, 0)))
    Path(path).write_bytes(b"".join(out))


# ============================================================================ CLI
REDACT = False
_NUM = re.compile(r"(?<![\w.])\d{3,}(?![\w.])")


def red(t):
    """(--redact, a private gap: its gates and summary are published) every number of 3+ digits in a failure text -> #
    (token ids, positions); a PASS text keeps its counts"""
    return _NUM.sub("#", str(t)) if REDACT else str(t)


def gate(a, status, text):
    if status != "PASS":
        text = red(text)
    if getattr(a, "gates", None) and getattr(a, "gate", None):
        with open(a.gates, "a") as f:
            f.write(f"{a.gate} {status} {' '.join(str(text).split())[:400]} [fw]\n")


def _read(path, a, what="RECORD"):
    try:
        return read_record(path)
    except (OSError, ValueError) as e:
        print(red(f"{what} UNREADABLE: {e}"))
        gate(a, "FAIL", f"{Path(path).name} unreadable: {str(e)[:200]}")
        return None


def cmd_formats(a):
    c, t = formats_state()
    print(t)
    gate(a, {0: "PASS", 3: "WAIT", 4: "WAIT"}[c], t)
    return c


def cmd_validate(a):
    rec = _read(a.rec, a)
    if rec is None:
        return 1
    bad = problems(rec)
    c = counts(rec)
    if a.json:
        Path(a.json).write_text(json.dumps({"problems": bad, "counts": c}, indent=1) + "\n")
    line = (f"RECORD OK: {c['requests']} requests, {c['windows']} windows, {c['committed']} committed tokens, by source x T "
            f"{c['by_src_T']}" if not bad else f"RECORD FAILED ({len(bad)} problem(s)): " + "; ".join(bad[:4]))
    print(line if not bad else red(line))
    gate(a, "PASS" if not bad else "FAIL", line)
    return 0 if not bad else 1


def cmd_counts(a):
    print(json.dumps(counts(read_record(a.rec)), indent=1))
    return 0


def cmd_fixtures(a):
    rec = _read(a.rec, a)
    if rec is None:
        return 1
    bad = problems(rec)
    if bad:
        print("FIXTURES REFUSED: the record does not validate: " + "; ".join(bad[:3]))
        gate(a, "FAIL", "the record does not validate")
        return 1
    fx, fr, fixtures, missing = make_fixtures(rec)
    out = Path(a.out)
    write_record(out / "FX.wrec", fx)
    write_record(out / "FR.wrec", fr)
    fx2, fr2 = read_record(out / "FX.wrec"), read_record(out / "FR.wrec")   # (checked as the engine will read them)
    pb = problems(fx2) + problems(fr2)
    same = committed_stream(fx2) == committed_stream(rec) == committed_stream(fr2)
    c = counts(rec)
    rep = {"fixtures": fixtures, "not_covered": missing, "full_acceptance": c["full_acceptance"], "same_committed_sequence": same,
           "problems": pb, "sha256": {"REC": sha256_file(a.rec, 12), "FX": sha256_file(out / "FX.wrec", 12), "FR": sha256_file(out / "FR.wrec", 12)}}
    (out / "fixtures.json").write_text(json.dumps(rep, indent=1) + "\n")
    ok = same and not pb and bool(fixtures)
    line = (f"FIXTURES {'OK' if ok else 'FAILED'}: {len(fixtures)} forced rejection(s) ({', '.join(f'{f['src']} {f['depth']}' for f in fixtures)}) "
            f"in FX + the split reference FR, the committed sequence {'unchanged' if same else 'CHANGED'}; not covered: "
            f"{len(missing)} ({'; '.join(missing) or 'none'}); full acceptance + bonus windows in the record: {c['full_acceptance'] or 'none'}")
    print(line)
    gate(a, "PASS" if ok else "FAIL", line)
    return 0 if ok else 1


def cmd_resplit(a):
    rec = _read(a.rec, a)
    if rec is None:
        return 1
    write_record(a.out, resplit(rec, a.width))
    o2 = read_record(a.out)
    same = committed_stream(o2) == committed_stream(rec)
    bad = problems(o2)
    line = (f"RESPLIT {'OK' if same and not bad else 'FAILED'}: {len(windows_of(rec))} windows -> {len(windows_of(o2))} windows of at "
            f"most {a.width} row(s) between each request's first and last, the committed sequence {'unchanged' if same else 'CHANGED'}"
            + (f"; {'; '.join(bad[:2])}" if bad else ""))
    print(line)
    gate(a, "PASS" if same and not bad else "FAIL", line)
    return 0 if same and not bad else 1


def cmd_fidelity(a):
    src, own = _read(a.ref, a, "SOURCE"), _read(a.own, a, "OWN RECORD")
    if src is None or own is None:
        return 1
    ok, t = fidelity(src, own, a.prefix)
    if ok and a.prefix:
        t += f" (the first {len(own['reqs'])} of the record's {len(src['reqs'])} requests)"
    print(t if ok else red(f"FIDELITY FAILED: {t}"))
    gate(a, "PASS" if ok else "FAIL", t)
    return 0 if ok else 1


def cmd_compare(a):
    try:
        o, fr, fx = read_record(a.o), read_record(a.fr), read_record(a.fx)
        fixtures = json.loads(Path(a.fixtures).read_text())["fixtures"]
    except (OSError, ValueError, KeyError) as e:
        print(f"COMPARE NOT READ: {e}")
        gate(a, "NOTDECIDED", f"not read: {str(e)[:200]}")
        return 2
    c, lines = compare(o, fr, fx, fixtures)
    for x in lines:
        print(x)
    gate(a, {0: "PASS", 1: "FAIL", 2: "NOTAVAIL", 3: "NOTCOVERED", 4: "NOTDECIDED"}[c], f"{len(fixtures)} fixture(s): " + "; ".join(lines))
    return c


def cmd_tracecheck(a):
    try:
        bad, sm = trace_check(a.trace)
    except OSError as e:
        bad, sm = [f"not read: {e}"], {}
    line = (f"TRACE OK: {sm.get('windows')} windows, records {sm.get('records')}, LAYER records per window {sm.get('layer_records_per_window')}"
            if not bad else "TRACE FAILED: " + "; ".join(bad[:3]))
    print(line)
    gate(a, "PASS" if not bad else "FAIL", line)
    return 0 if not bad else 1


def cmd_widthcmp(a):
    try:
        x, y = read_record(a.a), read_record(a.b)
    except (OSError, ValueError) as e:
        print(f"WIDTHCMP NOT READ: {e}")
        gate(a, "NOTDECIDED", str(e)[:200])
        return 2
    what = (f"differences in the same windows (a switch on vs off), {Path(a.a).stem} vs {Path(a.b).stem}" if a.same
            else f"today's width-to-width differences {Path(a.a).stem} vs {Path(a.b).stem}")
    t = f"{what}: " + "; ".join(widthcmp(x, y))
    if a.json:
        mt = metrics(x, y)
        for f in mt:
            ds = diffs(x, y, f)
            mt[f]["diffs"] = [[r_, q, round(d, 6)] for r_, q, d in ds]
            mt[f]["mean"] = mean([d for _, _, d in ds])
            mt[f]["n_needed"] = n_needed(ds)
        Path(a.json).write_text(json.dumps({"what": what, "metrics": mt}, indent=1) + "\n")
        t += "; positions needed a side for a 0.10 half-width: " + ", ".join(f"{f} {mt[f]['n_needed']}" for f in mt)
    print(t)
    gate(a, "INFO", t)
    return 0


def cmd_kernelcmp(a):
    try:
        b, r, x = read_record(a.base), read_record(a.repeat), read_record(a.arm)
    except (OSError, ValueError) as e:
        print(f"KERNELCMP NOT READ: {e}")
        gate(a, "NOTDECIDED", str(e)[:200])
        return 2
    w = None
    if a.wref and os.path.isfile(a.wref):
        try:
            w = json.loads(Path(a.wref).read_text())["metrics"]
        except (OSError, ValueError, KeyError):
            w = None
    c, lines = kernelcmp(b, r, x, w)
    for x_ in lines:
        print(x_)
    gate(a, {0: "PASS", 1: "FAIL", 2: "NOTDECIDED"}[c], f"the decode path at the token level ({Path(a.arm).stem} vs "
         f"{Path(a.base).stem}, repeat {Path(a.repeat).stem}): " + "; ".join(lines))
    return c


# ============================================================================ synth (the mock's records) and selftest
def synth(n_req=6, n_win=40, seed=7, lookup=True):
    rng = random.Random(seed)
    reqs = []
    for r in range(n_req):
        n = 100 + 50 * r
        prompt = [rng.randrange(1000, 60000) for _ in range(n)]
        pos, last, W = n - 1, prompt[-1], []
        for k in range(n_win):
            if k == 0:
                src, T = "first", 1
            else:
                src = "lookup" if lookup and k % 9 == 5 else "mtp"
                T = rng.choice([1, 2, 3, 4, 5, 6, 7]) if src == "mtp" else 8
                if k == n_win // 2 and src == "mtp":
                    T = 7
            rows = [last] + [rng.randrange(1000, 60000) for _ in range(T - 1)]
            a = rng.randrange(0, T) if T > 1 else 0
            if src == "lookup" or k in (3, 13, 23, 33):
                a = T - 1
            bonus = rng.randrange(1000, 60000)
            w = {"req": r, "seq": k, "pos0": pos, "T": T, "src": src, "T_mtp": T, "chain_n": 0, "a": a, "bonus": bonus,
                 "emit": a + 1, "ids": rows, "g": None}
            w["commit"] = rows[1:a + 1] + [bonus]
            W.append(w)
            pos, last = pos + a + 1, bonus
        keys = {"n": str(n), "hash": f"{fnv1a_ids(prompt):016x}", "max_new": "2048", "tcap": "0", "tend": "-1", "pos0": str(n - 1),
                "temp": "1", "seed": str(7100001 + r), "replay": "0"}
        reqs.append({"req": r, "n": n, "hash": fnv1a_ids(prompt), "max_new": 2048, "tcap": 0, "tend": -1, "pos0": n - 1, "keys": keys,
                     "P": prompt, "W": W, "L": {}, "E": {"windows": str(n_win), "produced": str(sum(len(w["commit"]) for w in W)),
                                                         "finish": "length"}})
    return {"head": ["# strata window record (r24 P2)", "H 1 version=0.1.54 spec=8 n_layers=48 replay=0"], "reqs": reqs}


def with_replay_fields(rec, logits=0, shift=None):
    """(the mock's replay) the record as a replay writes it: `| g` picks and L lines from a deterministic function of the
    position; SHIFT = (req, after_seq, delta) moves the top-1 logits of a request's later windows (a planted state leak)"""
    out = clone(rec)
    for ro, r in zip(out["reqs"], rec["reqs"]):
        ro["keys"]["replay"] = "1"
        ro["W"] = [win(w) for w in r["W"]]
        for w in ro["W"]:
            w["g"] = [(w["pos0"] + t) * 7 % 50000 for t in range(w["T"])]
            for t in range(w["T"]) if logits else []:
                v = 10.0 + ((w["pos0"] + t) % 13) * 0.25
                if shift and ro["req"] == shift[0] and w["seq"] > shift[1]:
                    v += shift[2]
                ro["L"][(w["seq"], t)] = [((w["pos0"] + t) * 7 % 50000, v), (1, v - 1.0)]
            if logits:
                w["lt"] = [ro["L"][(w["seq"], t)][0][1] for t in range(w["T"])]
                w["lid"] = [ro["L"][(w["seq"], t)][0][0] for t in range(w["T"])]
    return out


def selftest(d):
    d = Path(d)
    d.mkdir(parents=True, exist_ok=True)
    fails, n = [], 0

    def check(name, ok, info=""):
        nonlocal n
        n += 1
        if not ok:
            fails.append(name)
        print(f"  {'ok  ' if ok else 'FAIL'} {name}" + (f"  [{str(info)[:200]}]" if not ok and info else ""))

    check("FNV-1a 64 as FORMATS.md section 2: the id 0x64636261 -> 0xfc179f83ee0724dd", fnv1a_ids([0x64636261]) == 0xfc179f83ee0724dd,
          hex(fnv1a_ids([0x64636261])))
    rec = synth()
    write_record(d / "rec.wrec", rec)
    r = read_record(d / "rec.wrec")
    strip = lambda ws: [{k: v for k, v in w.items() if k not in ("lt", "lid")} for w in ws]
    check("the adapter writes the FORMATS.md text form and reads back the same windows and prompts",
          strip(windows_of(r)) == strip(windows_of(rec)) and [x["P"] for x in r["reqs"]] == [x["P"] for x in rec["reqs"]])
    txt = (d / "rec.wrec").read_text().splitlines()
    check("the written lines: H 1, R with n / hash / pos0, P, W with ' : ', E with windows=", txt[1].startswith("H 1")
          and txt[2].startswith("R 0 n=100 hash=") and " pos0=99" in txt[2] and txt[3].startswith("P 0 ") and " : " in txt[4]
          and any(x.startswith("E 0 windows=40 ") for x in txt))
    check("a synthetic record validates (the engine's rules)", problems(r) == [], problems(r))
    (d / "bad.wrec").write_text("H 2\n")
    try:
        read_record(d / "bad.wrec")
        check("a version-2 header is refused", False)
    except ValueError:
        check("a version-2 header is refused", True)
    b = read_record(d / "rec.wrec")
    b["reqs"][0]["W"][5]["bonus"] += 1
    check("row 0 != the previous bonus is found", any("the history says" in p for p in problems(b)), problems(b)[:2])
    b = read_record(d / "rec.wrec")
    b["reqs"][1]["W"][7]["seq"] = 99
    check("window numbers that do not run 0, 1, ... are found", any("window numbers" in p for p in problems(b)))
    b = read_record(d / "rec.wrec")
    b["reqs"][0]["W"][2]["T_mtp"] = 99
    check("T_mtp + chain_n != T is found", any("T_mtp + chain_n" in p for p in problems(b)))
    b = read_record(d / "rec.wrec")
    b["reqs"][0]["W"][0]["src"] = "mtp"
    check("a first window that is not 'first' / 'merged' is found", any("first window's source" in p for p in problems(b)))
    b = read_record(d / "rec.wrec")
    b["reqs"][2]["P"][0] += 1
    check("a P line whose hash is not the R line's is found", any("FNV-1a" in p for p in problems(b)))
    b = read_record(d / "rec.wrec")
    w9 = b["reqs"][0]["W"][9]
    b["reqs"][0]["W"][9] = dict(w9, T=9, T_mtp=9, ids=w9["ids"] + [1] * (9 - w9["T"]))
    check("T wider than 8 is found", any("wider than the engine's windows" in p for p in problems(b)))
    c = counts(r)
    check("counts: every window and committed token counted", c["windows"] == 240 and c["committed"] == sum(len(w["commit"]) for w in windows_of(r)))
    fx, fr, fixtures, missing = make_fixtures(r)
    write_record(d / "FX.wrec", fx)
    write_record(d / "FR.wrec", fr)
    fx2, fr2 = read_record(d / "FX.wrec"), read_record(d / "FR.wrec")
    check("fixtures: all 7 targets covered (MTP 1-6, lookup 7)", len(fixtures) == 7 and not missing, missing)
    check("fixtures: FX and FR as written validate by the engine's rules", problems(fx2) == [] and problems(fr2) == [], problems(fx2)[:2] + problems(fr2)[:2])
    check("fixtures: FX, FR and the record commit the same sequence", committed_stream(fx2) == committed_stream(r) == committed_stream(fr2))
    ok = True
    for f in fixtures:
        rq = next(x for x in fx2["reqs"] if x["req"] == f["req"])
        wx = next(x for x in rq["W"] if x["pos0"] == f["pos0"])
        ok &= wx["a"] == f["depth"] - 1 and wx["T"] == f["T"] and wx["bonus"] == wx["ids"][f["depth"]]
    check("fixtures: each forced window keeps its T and rows, a = depth - 1, the bonus = the original draft at the depth", ok)
    check("fixtures: never a request's first or last window; E's windows= follows the edit",
          all(0 < f["seq"] < 39 for f in fixtures) and all(x["E"]["windows"] == str(len(x["W"])) for x in fx2["reqs"]))
    _, _, fxl, miss2 = make_fixtures(synth(lookup=False))
    check("fixtures: no lookup windows -> lookup depth 7 NOT COVERED by name", any("lookup depth 7" in m for m in miss2) and len(fxl) == 6, miss2)
    write_record(d / "N1.wrec", resplit(r, 1))
    n1r = read_record(d / "N1.wrec")
    mid = [w for x in n1r["reqs"] for w in x["W"][1:-1]]
    check("resplit 1: one row a window between first and last, the same committed sequence, validates", all(w["T"] == 1 for w in mid)
          and committed_stream(n1r) == committed_stream(r) and problems(n1r) == [], problems(n1r)[:2])
    n3 = resplit(r, 3)
    check("resplit 3: at most 3 rows between first and last, the same committed sequence",
          max(w["T"] for x in n3["reqs"] for w in x["W"][1:-1]) <= 3 and committed_stream(n3) == committed_stream(r))
    ok_, t = fidelity(r, with_replay_fields(r))
    check("fidelity: a replay's own record (with | g picks, replay=1) -> FIDELITY OK", ok_, t)
    rr = read_record(d / "rec.wrec")
    rr["reqs"][0]["W"][11]["a"] = max(0, rr["reqs"][0]["W"][11]["a"] - 1)
    ok_, t = fidelity(r, rr)
    check("fidelity: a changed accepted count is found", not ok_ and "window 11" in t, t)
    rr = read_record(d / "rec.wrec")
    rr["reqs"][-1]["W"] = rr["reqs"][-1]["W"][:-3]
    ok_, t = fidelity(r, rr)
    check("fidelity: a short replay is found", not ok_ and "windows replayed" in t, t)
    code, lines = compare(r, fr2, fx2, fixtures, fields=())
    check("compare without per-row fields -> NOT AVAILABLE (says what the fixtures do not show)", code == 2 and "not that the target state" in lines[0])
    o3, fr3, fx3 = (with_replay_fields(x, logits=4) for x in (r, fr2, fx2))
    write_record(d / "FXg.wrec", fx3, keep_logits=True)
    fx3r = read_record(d / "FXg.wrec")
    check("the `| g` picks and the L lines are written and read back (lt / lid per row)", fx3r["reqs"][0]["W"][3]["g"] is not None
          and fx3r["reqs"][0]["W"][3].get("lt") is not None)
    code, lines = compare(o3, fr3, fx3r, fixtures)
    check("compare: FX identical to FR in its own windows -> PASS", code == 0, lines[:2])
    f0 = fixtures[0]
    fxl_ = with_replay_fields(fx2, logits=4, shift=(f0["req"], f0["seq"], 0.5))
    code, lines = compare(o3, fr3, fxl_, fixtures)
    check("compare: a state leak after a fixture (its later logits moved) -> FAIL (the pooled X2 statistic)", code == 1
          and any("FAIL" in x and "pooled" in x for x in lines), lines[:3])
    o4 = with_replay_fields(r, logits=4, shift=(f0["req"], f0["seq"], 0.6))
    code, lines = compare(o4, fr3, fxl_, fixtures)
    check("compare: a difference no larger than today's width-to-width O-FR -> PASS (the X2 rule's bound)", code == 0, lines[:3])
    wl = widthcmp(o3, with_replay_fields(n1r, logits=4))
    check("widthcmp: per field over the common positions", any(x.startswith("g: ") for x in wl) and any(x.startswith("lt: ") for x in wl), wl)
    synth_trace(d / "t.bin", cand=32, nxt=4)
    b_, sm = trace_check(d / "t.bin")
    check("tracecheck: a framing-correct trace with CAND / NEXT on -> OK (48 LAYER records a window)", not b_ and sm["layer_records_per_window"] == [48], (b_, sm))
    synth_trace(d / "t2.bin", bad_layer=True)
    b_, _ = trace_check(d / "t2.bin")
    check("tracecheck: a window with 47 LAYER records -> FAIL", any("LAYER records" in x for x in b_), b_)
    (d / "t3.bin").write_bytes((d / "t.bin").read_bytes()[:-5])
    b_, _ = trace_check(d / "t3.bin")
    check("tracecheck: a truncated file -> FAIL", any("truncated" in x for x in b_), b_)
    same = widthcmp(o3, with_replay_fields(r, logits=4))
    check("widthcmp between two replays of the same windows: 0 greedy-pick mismatches", any(x.startswith("g: ") and x.endswith("mismatches 0") for x in same), same)
    b = read_record(d / "rec.wrec")
    b["reqs"][1]["E"] = None
    check("validate: a request without its E line is found", any("no E line" in x for x in problems(b)))
    b = read_record(d / "rec.wrec")
    b["reqs"][1]["E"]["windows"] = "39"
    check("validate: an E line whose windows= is not the W count is found", any("windows=39" in x for x in problems(b)))
    fz2 = [dict(fixtures[0], filler_T=10 ** 6)] + fixtures[1:]
    code, lines = compare(o3, fr3, fx3r, fz2)
    check("compare: a region with fewer positions than its filler -> NOT COVERED (never PASS)", code == 3 and "NOT COVERED" in lines[0], lines[:2])
    code, lines = compare(o3, fr3, fx3r, [])
    check("compare: no fixture -> NOT COVERED", code == 3)
    rng2 = random.Random(9)

    def noisy(rec_, sd, seed_):
        g2 = random.Random(seed_)
        o_ = with_replay_fields(rec_, logits=4)
        for w_ in windows_of(o_):
            w_["lt"] = [v + g2.gauss(0, sd) for v in w_["lt"]]
        return o_
    base = noisy(r, 0.0, 1)
    wref = {"lt": {"diffs": [[x, y, abs(rng2.gauss(0, 0.05))] for x, y, _ in diffs(base, base, "lt")]},
            "g": {"diffs": [[x, y, 0.0] for x, y, _ in diffs(base, base, "g")]}}
    code, lines = kernelcmp(base, base, noisy(r, 0.02, 2), wref)
    check("kernelcmp (X2 statistic): an arm well inside A1's width-to-width difference -> PASS with a narrow interval", code == 0, lines)
    code, lines = kernelcmp(base, base, noisy(r, 0.06, 3), wref)
    check("kernelcmp: an arm 20 % beyond A1's width-to-width difference, a narrow interval -> FAIL", code == 1, lines)
    code, lines = kernelcmp(base, base, noisy(r, 0.2, 3), wref)
    check("kernelcmp: an arm 4x beyond it, a wide interval wholly above 1.0 -> FAIL (the data decide, whatever the width)", code == 1
          and "the whole interval > 1.0" in " ".join(lines), lines)
    rb_ = random.Random(11)
    dref = [(0, i, abs(rb_.gauss(0, 0.05))) for i in range(2000)]
    blk = lambda vals: [(0, i, vals[(i // BLOCK) % len(vals)]) for i in range(BLOCK * 12)]
    c1, t1 = x2_verdict(blk([0.0, 0.08]), den_indep=dref)
    mref = mean([d for _, _, d in dref])
    c2, t2 = x2_verdict(blk([0.0, 0.03]), den_indep=dref)
    c3, t3 = x2_verdict(blk([0.98 * mref, 1.02 * mref]), den_indep=dref)
    check("x2_verdict: an interval straddling 1.0 with a half-width > 0.10 -> NOT DECIDED (resolution)", c1 == 2 and "straddles" in t1, t1)
    check("x2_verdict: a wide interval (half-width > 0.10) wholly below 1.0 -> PASS", c2 == 0 and "whole interval <=" in t2
          and (lambda m: m and (float(m.group(2)) - float(m.group(1))) / 2 > HALF_WIDTH)(re.search(r"\[95 % ([\d.]+), ([\d.]+)\]", t2)), t2)
    check("x2_verdict: a narrow interval straddling 1.0 -> the point decides", c3 in (0, 1) and "straddles" in t3 and "<= 0.1" in t3, t3)
    wsmall = {"lt": {"diffs": wref["lt"]["diffs"][:300]}, "g": wref["g"]}
    code, lines = kernelcmp(base, base, noisy(r, 0.04, 4), wsmall)
    check("kernelcmp: too few reference positions for a 0.10 half-width -> NOT DECIDED (resolution), never PASS / FAIL", code == 2
          and "resolution" in " ".join(lines), lines)
    code, lines = kernelcmp(base, noisy(r, 0.3, 5), noisy(r, 0.2, 6), wref)
    check("kernelcmp: a non-repeatable base widens the denominator to the repeat's difference", code == 0, lines)
    code, lines = kernelcmp(base, base, base, None)
    check("kernelcmp: no A1 reference -> NOT DECIDED", code == 2 and "missing" in lines[0], lines)
    global REDACT
    REDACT = True
    rt = red("RECORD FAILED (1 problem(s)): req 2 window 3: row 0 is 48213, the history says 1207; 720 windows")
    REDACT = False
    check("--redact: token ids (3+ digits) in a failure text -> #; short numbers stay", "48213" not in rt and "1207" not in rt
          and "row 0 is #" in rt and "req 2 window 3" in rt, rt)
    rp_ = {"head": r["head"], "reqs": r["reqs"][:2]}
    ok_, t_ = fidelity(r, with_replay_fields(rp_), prefix=True)
    check("fidelity --prefix: a replay of the first 2 requests of a 6-request record -> OK", ok_, t_)
    global FORMATS, ADAPTED_TO
    keep = (FORMATS, ADAPTED_TO)
    FORMATS = str(d / "no-such-FORMATS.md")
    check("formats: FORMATS.md absent -> exit 3", formats_state()[0] == 3)
    (d / "FORMATS.md").write_text("# formats (selftest)\n")
    FORMATS = str(d / "FORMATS.md")
    check("formats: present but not the adapted version -> exit 4", formats_state()[0] == 4)
    ADAPTED_TO = sha256_file(FORMATS)
    check("formats: present and adapted -> 0", formats_state()[0] == 0)
    FORMATS, ADAPTED_TO = keep
    print(f"fw_harness selftest: {n} checks, {len(fails)} failure(s)")
    return 1 if fails else 0


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    sp = ap.add_subparsers(dest="cmd", required=True)

    def sub(name, *pos):
        p = sp.add_parser(name)
        for x in pos:
            p.add_argument(x)
        p.add_argument("--gate")
        p.add_argument("--gates")
        p.add_argument("--redact", action="store_true")
        return p
    sub("formats")
    p = sub("validate", "rec")
    p.add_argument("--json")
    sub("counts", "rec")
    sub("fixtures", "rec", "out")
    p = sub("resplit", "rec", "out")
    p.add_argument("--width", type=int, required=True)
    p = sub("fidelity", "ref", "own")
    p.add_argument("--prefix", action="store_true")
    sub("compare", "o", "fr", "fx", "fixtures")
    p = sub("widthcmp", "a", "b")
    p.add_argument("--same", action="store_true")
    p.add_argument("--json")
    p = sub("kernelcmp", "base", "repeat", "arm")
    p.add_argument("--wref")
    sub("tracecheck", "trace")
    p = sp.add_parser("synthtrace")
    p.add_argument("out")
    p.add_argument("--cand", type=int, default=0)
    p.add_argument("--next", type=int, default=0)
    p = sp.add_parser("synth")
    p.add_argument("out")
    p.add_argument("--seed", type=int, default=7)
    p.add_argument("--no-lookup", action="store_true")
    sp.add_parser("selftest").add_argument("dir", nargs="?", default=f"{HERE}/scratch/fw-selftest")
    a = ap.parse_args()
    global REDACT
    REDACT = bool(getattr(a, "redact", False))
    if a.cmd == "synth":
        write_record(a.out, synth(seed=a.seed, lookup=not a.no_lookup))
        return 0
    if a.cmd == "selftest":
        return selftest(a.dir)
    if a.cmd == "synthtrace":
        synth_trace(a.out, cand=a.cand, nxt=a.next)
        return 0
    return {"formats": cmd_formats, "validate": cmd_validate, "counts": cmd_counts, "fixtures": cmd_fixtures, "resplit": cmd_resplit,
            "fidelity": cmd_fidelity, "compare": cmd_compare, "widthcmp": cmd_widthcmp, "tracecheck": cmd_tracecheck,
            "kernelcmp": cmd_kernelcmp}[a.cmd](a)


if __name__ == "__main__":
    sys.exit(main())
