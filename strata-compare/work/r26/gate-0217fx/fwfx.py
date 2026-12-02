#!/usr/bin/env python3
"""fwfx.py - r26: THE FIXTURES HARNESS of the v0.2.17 fixtures gate in the test-only mt mode (work/r26/gate-0217fx/
gap-gate0217fx.sh), written from the reviewed work/r25/gate-0216fx/fwfx.py by work/r26/gate-0217fx/scratch/make_gate0217fx.py, every
change counted there: + the twin's `lag` (Karl's condition 3: the norollback fault's leak must first show in the window right
after the first changed window, lag 1) and the toy engine's `fault_reqs` knob (a fault acting in some requests only: the test of
that rule). The r25 text, renamed:
THE FIXTURES HARNESS of the v0.2.17 port's fixtures gate (work/r26/gate-0217fx/gap-gate0217fx.sh), Karl's rule (c)
(11-19) with the coordinator's decisions of 11-20 (results/r25/RR-PORT-0216.md section 4; the note results/r25/GATE-FX-1120.md).
Written 2026-11-20 at the desk, NOT RUN on a gap: only `selftest` ran (synthetic records in the real file form, no engine, no
GPU). It reads the window records of engine-r26p0217rr (window_record.hpp: H / R / P / W [| g] / L / X / E) and builds on r24's
harness work/r24/gaps/fw_harness.py, imported read-only: its make_fixtures (the 7 forced rejections, unchanged), req_problems
(the replay's own history rules), fidelity, clone / win / renumber and write_record are used as they are. Its reader is
extended here (read_record) with the X lines it does not know, keeping each L line's text as written (%.9g since d00095dd4).

  validate REC [--json F]          the record's form and the replay's history rules (every request ends with its E line)
  fixtures RECL OUTDIR             OUTDIR/FX.wrec (fw_harness.make_fixtures on RECL: MTP depths 1-6 + lookup 7 - ALL 7 required,
                                   else FAIL naming the missing depths), OUTDIR/FXalt.wrec + FXalt.changes.json (FX with each
                                   fixture window's rejected rows replaced: THE ALT RULE), OUTDIR/CTLalt.wrec +
                                   CTLalt.changes.json (RECL with every natural rejection's rejected rows replaced), fixtures.json
  fidelity SRC OWN                 the replay's own record holds exactly the replayed windows (fw_harness.fidelity)
  rows OWN --k K                   (review SHOULD 2) one L line of exactly K ids and one X line for EVERY row of every window
                                   (each count = the sum of T), no other L / X line, and every W line's '| g' picks (LOW 1)
  fault OWN [--want NAME]          the H line's fault= key: NAME (a fault arm) or absent (every other arm)
  twin A B --changes F|none --json OUT [--info]   the masked record-against-record comparison (below)
  selftest DIR                     synthetic records (DIR under work/r26/gate-0217fx/scratch/)
Every subcommand takes --gate G --gates F (one line "G STATUS text" appended).

THE ALT RULE: in a changed window (a fixture window of FX, or a natural rejection of RECL: a < T - 1, never a merged or first
window), row t for t > a (the rows the record rejects) becomes the request's own prompt token at index (7919 t + 104729 seq)
mod n; when that equals the original, the next prompt index, and so on (a prompt of one repeated token: original + 1). Nothing
else changes: the W line's src, T, T_mtp, chain_n, a, bonus and emit, every other window, the R / P / E lines - so the engine's
history checks and `validate` hold, and the committed sequence is the source's.

THE TWIN COMPARISON (rule (c)): A and B are two replays' own records whose sources differ only in the changed windows' rejected
rows (CHANGES: the changes.json of the alt file; none = no window changed). Masked: the H lines (their keys are preconditions:
`fault`), and in a changed window the rejected rows - their tokens in the W line, their `| g` picks, their L and X lines. Every
other part must be byte-identical: the R / P / E lines, every W line's fields and rows, every other row's g pick, L line text and
X hash. The records are in decode order, so the FIRST difference (request, window, row, field) is classified:
  before     a line before the first changed window: nothing differs there yet -> NON-DETERMINISM
  in-window  a kept row (t <= a) of a changed window whose window just before is unchanged (or which is the request's first
             window): computed in the same window as the changed rows, before that window's commit - no rollback can be
             involved -> COUPLING (row independence fails)
  ambiguous  a kept row of a changed window right after another changed window (review 11-20 SHOULD): a leak from that window
             or coupling - the comparison cannot tell; the gate takes it as a leak (ctl: NOT DECIDED (CTL); fx / blind:
             NOT DECIDED (premise: ambiguous))
  after      any later line, everything before it identical: the changed rows' content reached a later window through the state
             -> a ROLLBACK LEAK. (r26) Its `lag`: the windows from the first changed window to the first difference when both are
             in one request (1 = the next window), else None
  structure  the two records do not hold the same windows (fields, unmasked rows, R / P / E lines), or a masked row holds the
             same token in both (review 11-20 LOW 2: the changes file is checked against the records): not twins (a precondition)
Exit / status: identical = PASS (0), a difference = FAIL (1) with its class, structure = NOTAVAIL (2). --info: status INFO.
"""
import argparse
import hashlib
import importlib.util
import json
import os
import random
import re
import sys
from pathlib import Path

sys.dont_write_bytecode = True
WS = "/home/USER/ai-speed-testing/strata-compare"
FWH = f"{WS}/work/r24/gaps/fw_harness.py"
HERE = os.path.dirname(os.path.abspath(__file__))
K_LOGITS = 8
TARGETS = None   # (fw_harness.TARGETS: MTP depths 1-6 + lookup 7)
_FW = {}


def fw():
    """work/r24/gaps/fw_harness.py, read-only (its pure functions; its reader is NOT used: it refuses X lines)"""
    if "m" not in _FW:
        s = importlib.util.spec_from_file_location("fw_harness_fx", FWH)
        m = importlib.util.module_from_spec(s)
        s.loader.exec_module(m)
        _FW["m"] = m
    return _FW["m"]


def gate(a, status, text):
    if getattr(a, "gates", None) and getattr(a, "gate", None):
        with open(a.gates, "a") as f:
            f.write(f"{a.gate} {status} {text}\n")


# ============================================================================ the reader (fw_harness.read_record + X lines)
def read_record(path):
    """fw_harness.read_record's dict form (head, reqs: R keys, P, W, L, E; a window's ids / g / commit / lt / lid) plus, per
    request, "Lraw" {(seq, t): the L line's text after its row number}, "X" {(seq, t): 16 hex}, "Ln" / "Xn" {(seq, t): count}"""
    F = fw()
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
                kv = F._kv(tok[2:], where)
                if not all(x in kv for x in ("n", "hash", "pos0")):
                    raise ValueError(f"{where}: an R line needs n=, hash= and pos0=")
                r = {"req": rq, "n": int(kv["n"]), "hash": int(kv["hash"], 16), "max_new": int(kv.get("max_new", 0)),
                     "tcap": int(kv.get("tcap", 0)), "tend": int(kv.get("tend", -1)), "pos0": int(kv["pos0"]),
                     "keys": kv, "P": None, "W": [], "L": {}, "E": None, "Lraw": {}, "X": {}, "Ln": {}, "Xn": {}, "Rline": s}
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
                if tok[5] not in F.SRCS:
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
                if len(tok) < 4:
                    raise ValueError(f"{where}: L <req> <seq> <t> <id>:<logit> ... expected")
                key = (int(tok[2]), int(tok[3]))
                r["L"][key] = [(int(x.split(":")[0]), float(x.split(":")[1])) for x in tok[4:]]
                r["Lraw"][key] = " ".join(tok[4:])
                r["Ln"][key] = r["Ln"].get(key, 0) + 1
            elif k == "X":
                if len(tok) != 5 or not re.fullmatch(r"[0-9a-f]{16}", tok[4]):
                    raise ValueError(f"{where}: X <req> <seq> <t> <16 hex> expected")
                key = (int(tok[2]), int(tok[3]))
                r["X"][key] = tok[4]
                r["Xn"][key] = r["Xn"].get(key, 0) + 1
            elif k == "E":
                r["E"] = F._kv(tok[2:], where)
            else:
                raise ValueError(f"{where}: unknown record {k!r}")
    if not header:
        raise ValueError(f"{path}: no H header line")
    for r in reqs:
        for w in r["W"]:
            ls = [r["L"].get((w["seq"], t)) for t in range(w["T"])]
            if any(ls):
                w["lt"] = [x[0][1] if x else None for x in ls]
                w["lid"] = [x[0][0] if x else None for x in ls]
    return {"head": head, "reqs": reqs}


def head_keys(rec):
    for h in rec["head"]:
        if h.startswith("H "):
            return dict(x.split("=", 1) for x in h.split()[2:] if "=" in x)
    return {}


def windows(rec):
    return [w for r in rec["reqs"] for w in r["W"]]


def problems(rec, limit=20):
    """fw_harness's rules on this reader's dict (every request ends with its E line, windows= its W lines, produced=)"""
    F = fw()
    bad = []
    for r in rec["reqs"]:
        bad += F.req_problems(r)
        if len(bad) >= limit:
            break
    if not rec["reqs"]:
        bad.append("no request")
    return bad[:limit]


# ============================================================================ fixtures, the alt rule
def alt_token(prompt, seq, t, orig):
    n = len(prompt)
    if n == 0:
        return orig + 1
    i = (7919 * t + 104729 * seq) % n
    for k in range(n):
        x = prompt[(i + k) % n]
        if x != orig:
            return x
    return orig + 1


def alt_of(rec, pick):
    """(the record with the rejected rows of the windows PICK(req, k, w) says True replaced by the alt rule, [change])"""
    F = fw()
    out = F.clone(rec)
    changes = []
    for ro, r in zip(out["reqs"], rec["reqs"]):
        nw = []
        for k, w in enumerate(r["W"]):
            x = F.win(w)
            x["T_mtp"], x["chain_n"] = w["T_mtp"], w["chain_n"]   # (win() resets them when T is given; keep the source's)
            if pick(r, k, w) and w["a"] < w["T"] - 1 and w["src"] not in ("merged", "first"):
                ids = list(w["ids"])
                for t in range(w["a"] + 1, w["T"]):
                    ids[t] = alt_token(r["P"] or [], w["seq"], t, w["ids"][t])
                x["ids"] = ids
                x["commit"] = ids[1:x["a"] + 1] + [x["bonus"]]
                changes.append({"req": r["req"], "seq": w["seq"], "kept": w["a"] + 1, "T": w["T"], "src": w["src"],
                                "rows": list(range(w["a"] + 1, w["T"]))})
            nw.append(x)
        ro["W"] = nw
    return out, changes


def write_changes(path, base, alt, changes):
    Path(path).write_text(json.dumps({"base": base, "alt": alt, "changed": changes, "windows": len(changes),
                                      "rows": sum(len(c["rows"]) for c in changes)}, indent=1) + "\n")


def build_fixtures(recl_path, out):
    """(ok, line): FX / FXalt / CTLalt and their changes, fixtures.json - all 7 depths required"""
    F = fw()
    rec = read_record(recl_path)
    bad = problems(rec)
    if bad:
        return False, f"RECL is not a complete record: {'; '.join(bad[:3])}"
    if any(r["P"] is None for r in rec["reqs"]):
        return False, "RECL has a request without its P line (the alt rule takes the prompt's own tokens)"
    fx, fr, fixtures, missing = F.make_fixtures(rec)
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    if missing or len(fixtures) != len(F.TARGETS):
        return False, f"NOT COVERED: {len(fixtures)} of {len(F.TARGETS)} forced rejections ({'; '.join(missing)}) - all 7 are required"
    fxp = out / "FX.wrec"
    F.write_record(fxp, fx)
    fx_back = read_record(fxp)
    if F.committed_stream(fx_back) != F.committed_stream(rec):
        return False, "FX's committed sequence is not RECL's"
    # the fixture windows in FX's numbering: the window at the fixture's pos0 with a = depth - 1 and T = the fixture's T
    keyset = set()
    for fz in fixtures:
        r = next(x for x in fx_back["reqs"] if x["req"] == fz["req"])
        w = next(w for w in r["W"] if w["pos0"] == fz["pos0"] and w["a"] == fz["depth"] - 1 and w["T"] == fz["T"])
        keyset.add((r["req"], w["seq"]))
        fz["fx_seq"] = w["seq"]
    fxalt, ch = alt_of(fx_back, lambda r, k, w: (r["req"], w["seq"]) in keyset)
    if len(ch) != len(fixtures):
        return False, f"the alt writer changed {len(ch)} windows, the fixtures are {len(fixtures)}"
    F.write_record(out / "FXalt.wrec", fxalt)
    write_changes(out / "FXalt.changes.json", "FX.wrec", "FXalt.wrec", ch)
    ctl, cc = alt_of(rec, lambda r, k, w: True)
    F.write_record(out / "CTLalt.wrec", ctl)
    write_changes(out / "CTLalt.changes.json", "RECL", "CTLalt.wrec", cc)
    for p, base in ((out / "FXalt.wrec", fx_back), (out / "CTLalt.wrec", rec)):
        back = read_record(p)
        b2 = problems(back)
        if b2:
            return False, f"{p.name} is not a valid record: {'; '.join(b2[:3])}"
        if F.committed_stream(back) != F.committed_stream(base):
            return False, f"{p.name}'s committed sequence is not its base's"
    (out / "fixtures.json").write_text(json.dumps({"fixtures": fixtures, "not_covered": missing, "ctl_windows": len(cc),
                                                   "ctl_rows": sum(len(c["rows"]) for c in cc),
                                                   "counts": F.counts(rec)}, indent=1) + "\n")
    deps = ", ".join(f"{f['src']} {f['depth']}" for f in fixtures)
    return True, (f"FIXTURES OK: {len(fixtures)} of {len(F.TARGETS)} forced rejections ({deps}) in FX.wrec; FXalt.wrec = FX with "
                  f"the {len(ch)} fixture windows' {sum(len(c['rows']) for c in ch)} rejected rows replaced; CTLalt.wrec = RECL with "
                  f"{len(cc)} natural rejections' {sum(len(c['rows']) for c in cc)} rejected rows replaced; every committed sequence "
                  "RECL's")


# ============================================================================ rows (SHOULD 2), fault
def rows_problems(rec, k=K_LOGITS):
    bad = []
    nrows = nl = nx = 0
    for r in rec["reqs"]:
        want = {(w["seq"], t) for w in r["W"] for t in range(w["T"])}
        nrows += len(want)
        nog = [w["seq"] for w in r["W"] if w["g"] is None]   # (review 11-20 LOW 1: a replay's own record carries every row's pick)
        if nog:
            bad.append(f"request {r['req']}: {len(nog)} W line(s) without their '| g' picks (windows {nog[:3]})")
        for key in sorted(want):
            if r["Ln"].get(key, 0) != 1:
                bad.append(f"request {r['req']} window {key[0]} row {key[1]}: {r['Ln'].get(key, 0)} L line(s)")
            elif len(r["L"][key]) != k:
                bad.append(f"request {r['req']} window {key[0]} row {key[1]}: an L line of {len(r['L'][key])} ids (want {k})")
            if r["Xn"].get(key, 0) != 1:
                bad.append(f"request {r['req']} window {key[0]} row {key[1]}: {r['Xn'].get(key, 0)} X line(s)")
            if len(bad) > 8:
                break
        extra = (set(r["Ln"]) | set(r["Xn"])) - want
        if extra:
            bad.append(f"request {r['req']}: L / X lines for rows no window holds ({sorted(extra)[:3]})")
        nl += sum(r["Ln"].values())
        nx += sum(r["Xn"].values())
    return bad, nrows, nl, nx


# ============================================================================ the twin comparison
FIELDS = ("req", "seq", "pos0", "T", "src", "T_mtp", "chain_n", "a", "bonus", "emit")
RKEYS = ("n", "hash", "max_new", "tcap", "tend", "pos0")


def load_changes(path):
    if not path or path == "none":
        return {}
    d = json.loads(Path(path).read_text())
    return {(c["req"], c["seq"]): set(c["rows"]) for c in d["changed"]}


def twin(a, b, changes):
    """{"identical": bool, "class": None|before|in-window|ambiguous|after|structure, "first": text, "diff_rows": n, "where": [...],
    "lag": n|None (r26: an "after" difference's distance in windows from the first changed window, in that request)}"""
    ra, rb = a["reqs"], b["reqs"]

    def out(cls, first, **kw):
        return dict({"identical": cls is None, "class": cls, "first": first}, **kw)
    if [r["req"] for r in ra] != [r["req"] for r in rb]:
        return out("structure", f"different requests ({[r['req'] for r in ra]} vs {[r['req'] for r in rb]})")
    known = {(r["req"], w["seq"]) for r in ra for w in r["W"]}
    if set(changes) - known:
        return out("structure", f"the changes file names windows the records do not hold ({sorted(set(changes) - known)[:3]})")
    order = []   # (req, k, w_a, w_b) in decode order
    for x, y in zip(ra, rb):
        ka = {k: x["keys"].get(k) for k in RKEYS}   # (the R line's structural keys; resume / sampling / replay= are the
        kb = {k: y["keys"].get(k) for k in RKEYS}   #  engine's notes and not compared)
        if ka != kb or x["P"] != y["P"]:
            return out("structure", f"request {x['req']}: its R line ({', '.join(k for k in RKEYS if ka[k] != kb[k]) or 'P'}) differs")
        if x["E"] != y["E"]:
            return out("structure", f"request {x['req']}: its E line differs ({x['E']} vs {y['E']})")
        if len(x["W"]) != len(y["W"]):
            return out("structure", f"request {x['req']}: {len(x['W'])} vs {len(y['W'])} windows")
        for k, (wa, wb) in enumerate(zip(x["W"], y["W"])):
            d = [f for f in FIELDS if wa[f] != wb[f]]
            m = changes.get((x["req"], wa["seq"]), set())
            d += [f"row {t}" for t in range(wa["T"]) if t not in m and wa["ids"][t] != wb["ids"][t]]
            if d:
                return out("structure", f"request {x['req']} window {wa['seq']}: {', '.join(d[:4])} differ")
            same = [t for t in sorted(m) if t >= wa["T"] or wa["ids"][t] == wb["ids"][t]]   # (review 11-20 LOW 2)
            if same:
                return out("structure", f"request {x['req']} window {wa['seq']}: masked row(s) {same[:4]} hold the same token in "
                                        "both records (or lie past the window) - the changes file does not describe these twins")
            order.append((x, y, wa, wb))
    first_changed = next((i for i, (x, _y, wa, _wb) in enumerate(order) if (x["req"], wa["seq"]) in changes), None)
    first, cls, ndiff, where, lag = None, None, 0, [], None
    for i, (x, y, wa, wb) in enumerate(order):
        key = (x["req"], wa["seq"])
        m = changes.get(key, set())
        for t in range(wa["T"]):
            if t in m:
                continue
            fd = []
            ga, gb = (wa["g"] or [None] * wa["T"])[t], (wb["g"] or [None] * wb["T"])[t]
            if ga != gb:
                fd.append("g")
            if x["Lraw"].get((wa["seq"], t)) != y["Lraw"].get((wb["seq"], t)):
                fd.append("L")
            if x["X"].get((wa["seq"], t)) != y["X"].get((wb["seq"], t)):
                fd.append("X")
            if not fd:
                continue
            ndiff += 1
            if len(where) < 12:
                where.append(f"req {x['req']} window {wa['seq']} row {t} ({'/'.join(fd)})")
            if first is None:
                prev_changed = i > 0 and order[i - 1][0] is x and (x["req"], order[i - 1][2]["seq"]) in changes
                if first_changed is None or i < first_changed:
                    cls = "before"
                elif key in changes:   # (review 11-20 SHOULD: coupling only when nothing changed right before this window)
                    cls = "ambiguous" if prev_changed else "in-window"
                else:
                    cls = "after"
                    # (r26, condition 3) the windows from the first changed window to this one when both are in one request
                    # (1 = the next window: where the norollback fault's leak must show); None = another request
                    lag = (i - first_changed) if order[first_changed][0] is x else None
                first = f"request {x['req']} window {wa['seq']} row {t} (pos {wa['pos0'] + t}): {'/'.join(fd)} differ"
    nrows = sum(wa["T"] for _x, _y, wa, _wb in order)
    nmask = sum(len(v) for v in changes.values())
    return out(cls, first, diff_rows=ndiff, where=where, rows=nrows, masked=nmask, windows=len(order), lag=lag,
               changed=len(changes), first_changed=(None if first_changed is None else
                                                    f"request {order[first_changed][0]['req']} window {order[first_changed][2]['seq']}"))


WORDS = {"before": "NON-DETERMINISM (a difference before the first changed window)",
         "in-window": "COUPLING (a kept row of a changed window moved: row independence fails)",
         "ambiguous": ("AMBIGUOUS (after or in-window: a kept row of a changed window moved right after another changed window - "
                       "a leak from that window or coupling; taken as a leak)"),
         "after": "A ROLLBACK LEAK (the changed rows' content reached a later window)",
         "structure": "NOT TWINS (the records do not hold the same windows)"}


def twin_line(res, na, nb):
    if res["class"] == "structure":
        return f"{na} vs {nb}: {WORDS['structure']}: {res['first']}"
    if res["identical"]:
        return (f"{na} vs {nb}: BYTE-IDENTICAL - {res['windows']} windows, {res['rows'] - res['masked']} compared rows (g, L, X), "
                f"{res['masked']} rows masked in {res['changed']} changed window(s)")
    return (f"{na} vs {nb}: DIFFER - first at {res['first']}: {WORDS[res['class']]}; {res['diff_rows']} differing row(s) of "
            f"{res['rows'] - res['masked']} compared; first changed window {res['first_changed']}"
            + (f"; the first difference {res['lag']} window(s) after it" if res.get("lag") else ""))


# ============================================================================ commands
def _read(path, a, what):
    try:
        return read_record(path)
    except (OSError, ValueError) as e:
        gate(a, "FAIL", f"{what} {path}: {e}")
        print(f"{what} {path}: {e} -> FAIL")
        return None


def cmd_validate(a):
    rec = _read(a.rec, a, "RECORD")
    if rec is None:
        return 1
    bad = problems(rec)
    F = fw()
    c = F.counts(rec)
    if a.json:
        Path(a.json).write_text(json.dumps(c, indent=1) + "\n")
    line = (f"RECORD OK: {c['requests']} requests, {c['windows']} windows, {c['committed']} committed tokens" if not bad else
            "RECORD INVALID: " + "; ".join(bad[:6]))
    print(line)
    gate(a, "PASS" if not bad else "FAIL", line[:400])
    return 0 if not bad else 1


def cmd_fixtures(a):
    try:
        ok, line = build_fixtures(a.recl, a.out)
    except (OSError, ValueError, StopIteration) as e:
        ok, line = False, f"the fixtures could not be built: {type(e).__name__}: {e}"
    print(line)
    gate(a, "PASS" if ok else "FAIL", line[:500])
    return 0 if ok else 1


def cmd_fidelity(a):
    src, own = _read(a.src, a, "SOURCE"), _read(a.own, a, "OWN RECORD")
    if src is None or own is None:
        return 1
    ok, t = fw().fidelity(src, own)
    print(t)
    gate(a, "PASS" if ok else "FAIL", t[:400])
    return 0 if ok else 1


def cmd_rows(a):
    rec = _read(a.own, a, "OWN RECORD")
    if rec is None:
        return 1
    bad, nrows, nl, nx = rows_problems(rec, a.k)
    line = (f"ROWS OK: {nrows} rows (the sum of T), every W line with its '| g' picks, {nl} L lines of {a.k} ids and {nx} X lines - one each per row" if not bad else
            f"ROWS INCOMPLETE ({nrows} rows, {nl} L lines, {nx} X lines): " + "; ".join(bad[:5]))
    print(line)
    gate(a, "PASS" if not bad else "FAIL", line[:400])
    return 0 if not bad else 1


def cmd_fault(a):
    rec = _read(a.own, a, "OWN RECORD")
    if rec is None:
        return 1
    hk = head_keys(rec)
    got = hk.get("fault")
    ok = (got == a.want) if a.want else got is None
    line = (f"H line fault={got or 'absent'} (want {a.want or 'absent'})" + ("" if ok else " - the arm is not what was asked")
            + f"; replay={hk.get('replay', '?')}")
    print(line + (" -> PASS" if ok else " -> FAIL"))
    gate(a, "PASS" if ok else "FAIL", line)
    return 0 if ok else 1


def cmd_twin(a):
    ra, rb = _read(a.a, a, "RECORD A"), _read(a.b, a, "RECORD B")
    if ra is None or rb is None:
        return 2
    try:
        ch = load_changes(a.changes)
    except (OSError, ValueError, KeyError) as e:
        gate(a, "NOTAVAIL", f"the changes file {a.changes}: {e}")
        return 2
    res = twin(ra, rb, ch)
    na, nb = Path(a.a).stem, Path(a.b).stem
    line = twin_line(res, na, nb)
    if a.json:
        Path(a.json).write_text(json.dumps(dict(res, a=str(a.a), b=str(a.b), changes=str(a.changes), line=line), indent=1) + "\n")
    st = "INFO" if a.info else ("PASS" if res["identical"] else "NOTAVAIL" if res["class"] == "structure" else "FAIL")
    print(f"{line} -> {st}")
    gate(a, st, line[:500])
    return 0 if res["identical"] else 2 if res["class"] == "structure" else 1


# ============================================================================ selftest
def synth_recl(path, seed=7, n_req=3, lead=()):
    """a synthetic RECL in the engine's form: windows covering MTP depths 1-6 (T 7, a >= 6), lookup 7 (T 8, a 7), natural
    rejections (MTP and chain windows with a < T - 1), merged / first windows; every request ends with its E line"""
    rnd = random.Random(seed)
    F = fw()
    out = ["# strata window record (r24 P2)", "H 1 version=0.1.62 spec=8 vocab=248046 n_layers=48 replay=0"]
    for rq in range(n_req):
        n = 40 + rq
        prompt = [rnd.randrange(1, 240000) for _ in range(n)]
        out.append(f"R {rq} n={n} hash={F.fnv1a_ids(prompt):016x} max_new=2048 tcap=0 tend=-1 pos0={n - 1} resume=0 temp=1 replay=0")
        out.append(f"P {rq} " + " ".join(map(str, prompt)))
        pos, x, seq, produced = n - 1, prompt[-1], 0, 0
        shapes = [("first", 1, 0, 0)] + (list(lead) if rq == 0 else []) + [("mtp", 7, 6, 0), ("mtp", 7, 6, 0), ("mtp", 7, 2, 0), ("lookup", 8, 7, 0),
                                          ("chain", 7, 3, 3), ("mtp", 7, 6, 0), ("mtp", 5, 1, 0), ("lookup", 8, 7, 0),
                                          ("mtp", 7, 6, 0), ("chain", 8, 5, 2), ("mtp", 7, 0, 0), ("mtp", 7, 6, 0), ("mtp", 4, 3, 0)]
        for src, T, a, chain in shapes:
            ids = [x] + [rnd.randrange(1, 240000) for _ in range(T - 1)]
            bonus = rnd.randrange(1, 240000)
            out.append(f"W {rq} {seq} {pos} {T} {src} {T - chain} {chain} {a} {bonus} {a + 1} :" + "".join(f" {v}" for v in ids))
            produced += a + 1
            pos, x, seq = pos + a + 1, bonus, seq + 1
        out.append(f"E {rq} windows={seq} produced={produced} finish=length")
    Path(path).write_text("\n".join(out) + "\n")


def synth_replay(src_path, own_path, k=K_LOGITS, leak=False, coupling=False, fault=None, drop_x=False, nondet=False, fault_reqs=None):
    """a replay's own record from SRC by a toy engine: row t's output = H(the committed state, rows 0..t) (+ the window's later
    rows with COUPLING); the state advances by the kept rows (LEAK / fault norollback: by every row; depth: one row more);
    (r26) FAULT_REQS: the fault acts only in those requests (None = every request; the H line names the fault either way)"""
    rec = read_record(src_path)
    head = ["# strata window record (r24 P2)", "H 1 version=0.1.62 spec=8 vocab=248046 n_layers=48 replay=1"
            + (f" fault={fault}" if fault else "")]
    out = list(head)
    for r in rec["reqs"]:
        out.append(r["Rline"].replace("replay=0", "replay=1"))
        out.append(f"P {r['req']} " + " ".join(map(str, r["P"])))
        st = hashlib.sha256(str(r["P"]).encode()).hexdigest()
        for w in r["W"]:
            g, lines = [], []
            for t in range(w["T"]):
                vis = w["ids"][:t + 1] + (w["ids"][t + 1:] if coupling else [])
                h = hashlib.sha256(f"{st}|{vis}".encode()).hexdigest()
                if nondet and w is r["W"][-1] and r is rec["reqs"][-1] and t == 0:
                    h = hashlib.sha256((h + "jitter").encode()).hexdigest()
                g.append(int(h[:8], 16) % 248046)
                ent = " ".join(f"{(int(h[2 * j:2 * j + 6], 16) % 248046)}:{(int(h[2 * j + 6:2 * j + 10], 16) / 997.0):.9g}" for j in range(k))
                lines.append(f"L {r['req']} {w['seq']} {t} {ent}")
                if not drop_x:
                    lines.append(f"X {r['req']} {w['seq']} {t} {h[:16]}")
            out.append(fw().w_line(dict(w, g=g)))
            out += lines
            fl = fault if fault_reqs is None or r["req"] in fault_reqs else None   # (r26: a fault acting in some requests only)
            kept = w["T"] if (leak or fl == "norollback") else min(w["T"], w["a"] + 2) if fl == "depth" else w["a"] + 1
            st = hashlib.sha256(f"{st}|{w['ids'][:kept]}|{w['bonus']}".encode()).hexdigest()
        out.append(f"E {r['req']} " + " ".join(f"{a}={b}" for a, b in r["E"].items()))
    Path(own_path).write_text("\n".join(out) + "\n")


def selftest(d):
    d = Path(d)
    if not str(d.resolve()).startswith(str(Path(HERE, "scratch").resolve())):
        print(f"selftest: DIR must be under {HERE}/scratch")
        return 2
    d.mkdir(parents=True, exist_ok=True)
    F = fw()
    fails, n = [], 0

    def check(name, cond, got=""):
        nonlocal n
        n += 1
        if not cond:
            fails.append(f"{name} ({str(got)[:200]})")
            print(f"  FAIL {name}: {str(got)[:200]}")
    recl = d / "RECL.wrec"
    synth_recl(recl)
    rec = read_record(recl)
    check("validate: the synthetic RECL is a complete record", not problems(rec), problems(rec))
    ok, line = build_fixtures(recl, d / "fw")
    check("fixtures: all 7 forced rejections", ok and "7 of 7 forced rejections" in line, line)
    fx, fxalt, ctl = (read_record(d / "fw" / f) for f in ("FX.wrec", "FXalt.wrec", "CTLalt.wrec"))
    chf, chc = json.loads((d / "fw" / "FXalt.changes.json").read_text()), json.loads((d / "fw" / "CTLalt.changes.json").read_text())
    check("fixtures: FXalt changes exactly the 7 fixture windows, each only past its kept rows", chf["windows"] == 7 and all(
        c["rows"] == list(range(c["kept"], c["T"])) for c in chf["changed"]), chf)
    dif = [(w1["seq"], t) for w1, w2 in zip(windows(fx), windows(fxalt)) for t in range(w1["T"]) if w1["ids"][t] != w2["ids"][t]]
    want = [(c["seq"], t) for c in chf["changed"] for t in c["rows"]]
    check("alt rule: FXalt differs from FX exactly in the changed rows, every one of them", sorted(dif) == sorted(want), (dif[:5], want[:5]))
    check("alt rule: the committed sequences are FX's / RECL's", F.committed_stream(fxalt) == F.committed_stream(fx) ==
          F.committed_stream(rec) and F.committed_stream(ctl) == F.committed_stream(rec))
    check("alt rule: CTLalt changes every natural rejection (a < T-1), never a first / merged window", chc["windows"] == sum(
        1 for w in windows(rec) if w["a"] < w["T"] - 1 and w["src"] not in ("first", "merged")) and all(
        c["src"] not in ("first", "merged") for c in chc["changed"]), chc["windows"])
    check("alt rule: the replaced ids are the prompt's own tokens", all(
        t in set(r["P"]) for r in ctl["reqs"] for w, w0 in zip(r["W"], next(x for x in rec["reqs"] if x["req"] == r["req"])["W"])
        for t, t0 in zip(w["ids"], w0["ids"]) if t != t0))
    check("alt files validate", not problems(fxalt) and not problems(ctl), (problems(fxalt), problems(ctl)))
    # a RECL without lookup 7: NOT COVERED, never built
    t = recl.read_text().replace(" lookup ", " mtp ")
    (d / "RECL-nolook.wrec").write_text(t)
    ok2, l2 = build_fixtures(d / "RECL-nolook.wrec", d / "fw-nolook")
    check("fixtures: a record without a lookup depth-7 window is NOT COVERED (all 7 required)", not ok2 and "NOT COVERED" in l2
          and "lookup depth 7" in l2, l2)
    # replays by the toy engine
    rp = lambda name, src, **kw: (synth_replay(d / "fw" / src if src != "RECL" else recl, d / f"{name}.wrec", **kw), read_record(d / f"{name}.wrec"))[1]   # noqa: E731
    FO, CTL, FXr, FXr2, FXa = rp("FO", "RECL"), rp("CTL", "CTLalt.wrec"), rp("FX", "FX.wrec"), rp("FXrep", "FX.wrec"), rp("FXalt", "FXalt.wrec")
    FXf, FXb = rp("FXf", "FX.wrec", fault="norollback"), rp("FXbroken", "FXalt.wrec", fault="norollback")
    lf, lfb = load_changes(d / "fw" / "FXalt.changes.json"), load_changes(d / "fw" / "CTLalt.changes.json")
    check("fidelity: every replay holds its source's windows", all(F.fidelity(s, o)[0] for s, o in (
        (rec, FO), (ctl, CTL), (fx, FXr), (fxalt, FXa), (fx, FXf), (fxalt, FXb))))
    b, nr, nl, nx = rows_problems(FXr)
    check("rows: one L line of 8 ids and one X line per row (count = the sum of T)", not b and nr == nl == nx == sum(w["T"] for w in windows(FXr)), (b, nr, nl, nx))
    synth_replay(d / "fw" / "FX.wrec", d / "FXnox.wrec", drop_x=True)
    b2, *_ = rows_problems(read_record(d / "FXnox.wrec"))
    check("rows: a record without its X lines is incomplete", b2 and "0 X line" in b2[0], b2[:1])
    synth_replay(d / "fw" / "FX.wrec", d / "FXk7.wrec", k=7)
    b3, *_ = rows_problems(read_record(d / "FXk7.wrec"))
    check("rows: L lines of 7 ids when K is 8 are incomplete", b3 and "of 7 ids (want 8)" in b3[0], b3[:1])
    r1 = twin(FXr, FXr2, {})
    check("twin: FX vs FXrep (a deterministic toy) byte-identical", r1["identical"], r1)
    r2 = twin(FXr, FXa, lf)
    check("twin: FX vs FXalt with a clean rollback byte-identical (the replaced rows masked)", r2["identical"] and r2["masked"] > 0, r2)
    r3 = twin(FO, CTL, lfb)
    check("twin: FO vs CTL clean byte-identical", r3["identical"], r3)
    r4 = twin(FXf, FXb, lf)
    check("twin: FXf vs FXbroken (norollback) differ AFTER the first fixture window", r4["class"] == "after", r4)
    check("twin (r26, condition 3): ... first in the window right after the first changed window (lag 1), named in the line",
          r4.get("lag") == 1 and "the first difference 1 window(s) after it" in twin_line(r4, "FXf", "FXbroken"), r4)
    rp("FXf12", "FX.wrec", fault="norollback", fault_reqs={1, 2})
    rp("FXb12", "FXalt.wrec", fault="norollback", fault_reqs={1, 2})
    r4b = twin(read_record(d / "FXf12.wrec"), read_record(d / "FXb12.wrec"), lf)
    check("twin (r26): a fault acting in requests 1-2 only shows AFTER, first in request 1 - another request than the first changed window (lag None)",
          r4b["class"] == "after" and r4b.get("lag") is None and r4b["first"].startswith("request 1 ") and
          r4b["first_changed"].startswith("request 0 "), r4b)
    check("twin (r26): no lag on an identical pair", r1.get("lag") is None and r2.get("lag") is None, (r1.get("lag"), r2.get("lag")))
    r5 = twin(FXr, FXb, lf)
    check("twin: FX vs FXbroken differ (the first class before / after the first fixture: INFO)", not r5["identical"], r5)
    rp("FXl", "FX.wrec", leak=True)
    rp("FXal", "FXalt.wrec", leak=True)
    r6 = twin(read_record(d / "FXl.wrec"), read_record(d / "FXal.wrec"), lf)
    check("twin: a leak in both arms (an engine bug) shows AFTER the first fixture window", r6["class"] == "after", r6)
    rp("FXc", "FX.wrec", coupling=True)
    rp("FXac", "FXalt.wrec", coupling=True)
    r7 = twin(read_record(d / "FXc.wrec"), read_record(d / "FXac.wrec"), lf)
    check("twin: row coupling shows IN-WINDOW (a kept row of the first changed window)", r7["class"] == "in-window", r7)
    rp("FXn", "FX.wrec", nondet=True)
    r8 = twin(FXr, read_record(d / "FXn.wrec"), {})
    check("twin: a non-deterministic difference with no change is BEFORE", r8["class"] == "before", r8)
    t9 = (d / "FXalt.wrec").read_text().splitlines()
    for i, x in enumerate(t9):
        if x.startswith("W ") and x.split()[2] == "3":
            p = x.split()
            p[9] = str(int(p[9]) + 1)
            t9[i] = " ".join(p)
            break
    (d / "FXalt-bad.wrec").write_text("\n".join(t9) + "\n")
    r9 = twin(FXr, read_record(d / "FXalt-bad.wrec"), lf)
    check("twin: a W line that differs (the bonus) is STRUCTURE (not twins)", r9["class"] == "structure", r9)
    check("fault: H line keys", head_keys(FXf).get("fault") == "norollback" and "fault" not in head_keys(FXr))
    # the engine's own form: an X line of a 64-bit hash, L at %.9g, parse back
    xl = "X 0 0 0 fc179f83ee0724dd"
    (d / "x.wrec").write_text("H 1\nR 0 n=1 hash=0 pos0=0\nP 0 5\nW 0 0 0 1 first 1 0 0 7 1 : 5 | g 7\nL 0 0 0 7:12.5 3:3.25\n" + xl + "\nE 0 windows=1 produced=1 finish=length\n")
    xr = read_record(d / "x.wrec")
    check("reader: X and L lines kept (raw L text, X hex)", xr["reqs"][0]["X"][(0, 0)] == "fc179f83ee0724dd" and xr["reqs"][0]["Lraw"][(0, 0)] == "7:12.5 3:3.25", xr["reqs"][0])
    (d / "xbad.wrec").write_text("H 1\nR 0 n=1 hash=0 pos0=0\nX 0 0 0 abc\n")
    try:
        read_record(d / "xbad.wrec")
        bad_ok = False
    except ValueError as e:
        bad_ok = "X <req>" in str(e)
    check("reader: a malformed X line is refused", bad_ok)
    # (review 11-20 SHOULD) a leak at a natural rejection whose next window is also changed: AMBIGUOUS (a leak), never COUPLING
    synth_recl(d / "RECL-lead.wrec", lead=[("mtp", 7, 2, 0), ("mtp", 7, 1, 0)])
    rl = read_record(d / "RECL-lead.wrec")
    ctl2, cc2 = alt_of(rl, lambda r, k, w: True)
    F.write_record(d / "CTLalt-lead.wrec", ctl2)
    write_changes(d / "CTLalt-lead.changes.json", "RECL", "CTLalt-lead.wrec", cc2)
    synth_replay(d / "RECL-lead.wrec", d / "FO-lead.wrec", leak=True)
    synth_replay(d / "CTLalt-lead.wrec", d / "CTL-lead.wrec", leak=True)
    r10 = twin(read_record(d / "FO-lead.wrec"), read_record(d / "CTL-lead.wrec"), load_changes(d / "CTLalt-lead.changes.json"))
    check("twin (SHOULD): a leak at a natural rejection whose next window is also changed is AMBIGUOUS (a leak), not COUPLING",
          r10["class"] == "ambiguous" and "window 2 " in r10["first"], r10)
    synth_replay(d / "RECL-lead.wrec", d / "FO-lead-c.wrec", coupling=True)
    synth_replay(d / "CTLalt-lead.wrec", d / "CTL-lead-c.wrec", coupling=True)
    r11 = twin(read_record(d / "FO-lead-c.wrec"), read_record(d / "CTL-lead-c.wrec"), load_changes(d / "CTLalt-lead.changes.json"))
    check("twin: coupling in the first changed window (its window before unchanged) is still IN-WINDOW", r11["class"] == "in-window"
          and "window 1 " in r11["first"], r11)
    # (LOW 2) a changes file that does not describe the records: masked rows equal in both -> NOT TWINS
    r12 = twin(FXr, FXr2, lf)
    check("twin (LOW 2): masked rows that hold the same token in both records are NOT TWINS (structure)", r12["class"] == "structure"
          and "masked row" in r12["first"], r12)
    # (LOW 1) a replay record whose W line lost its '| g' picks
    tg = (d / "FX.wrec").read_text().splitlines()
    k = next(i for i, x in enumerate(tg) if x.startswith("W ") and " | g " in x)
    tg[k] = tg[k].split(" | g ")[0]
    (d / "FXnog.wrec").write_text("\n".join(tg) + "\n")
    b4, *_ = rows_problems(read_record(d / "FXnog.wrec"))
    check("rows (LOW 1): a W line without its '| g' picks is incomplete", b4 and "without their '| g' picks" in b4[0], b4[:1])
    print(f"fwfx selftest: {n} checks, {len(fails)} failure(s)")
    return 0 if not fails else 1


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    sp = ap.add_subparsers(dest="cmd", required=True)
    p = sp.add_parser("validate")
    p.add_argument("rec")
    p.add_argument("--json")
    q = sp.add_parser("fixtures")
    q.add_argument("recl")
    q.add_argument("out")
    f = sp.add_parser("fidelity")
    f.add_argument("src")
    f.add_argument("own")
    r = sp.add_parser("rows")
    r.add_argument("own")
    r.add_argument("--k", type=int, default=K_LOGITS)
    u = sp.add_parser("fault")
    u.add_argument("own")
    u.add_argument("--want")
    t = sp.add_parser("twin")
    t.add_argument("a")
    t.add_argument("b")
    t.add_argument("--changes", required=True)
    t.add_argument("--json")
    t.add_argument("--info", action="store_true")
    s = sp.add_parser("selftest")
    s.add_argument("dir")
    for x in (p, q, f, r, u, t):
        x.add_argument("--gate")
        x.add_argument("--gates")
    a = ap.parse_args()
    if a.cmd == "selftest":
        return selftest(a.dir)
    return {"validate": cmd_validate, "fixtures": cmd_fixtures, "fidelity": cmd_fidelity, "rows": cmd_rows, "fault": cmd_fault,
            "twin": cmd_twin}[a.cmd](a)


if __name__ == "__main__":
    sys.exit(main())
