#!/usr/bin/env python3
"""gatenll_rules.py - THE LONG-TEXT NLL GATE (Karl 11-20: "Fork text rule: (b). Add the long-text NLL check (text NLL over the
base, across thousands of tokens) and let the fork back on if that and every other rule pass. Calibrate it first: stock v0.2.17
and today's daily must pass the same check against the same reference ... Make it the rule for every future change ... keep the
per-row KL figures in the report as information."). The design: results/r26/NLL-GATE-DESIGN.md. Written 2026-11-20 at the desk,
NOT RUN on a gap. THIS DOCSTRING IS THE RULE TEXT (frozen into the gate's rules.txt before the gap opens).
EXTENDED 2026-11-23 at the desk (the 11-20 file: gatenll_rules.py.before-kl), Karl 11-21: "Add a KL condition to the long-text
rule: the candidate's mean per-token KL to the reference (document bootstrap) must sit inside the band of known rounding-level
changes, and the lossy negative control must fail it. Add STRATA_IQ_MT_MIN=1 (kernel choice) as a second rounding-level
calibration point beside stock v0.2.17, so one comparison doesn't set the band alone."

THE MEASUREMENT. Every arm reads the frozen corpus (work/r26/gate-nll/corpus: 24 documents, 98,354 tokens, 4 kinds x 6:
code, agent transcripts, prose, research; make_corpus.py check must pass) through the VERIFY WINDOWS, where STRATA_GR_FORK acts:
one `strata --serve` engine per arm, `GEN 1 <ids>` per document from position 0, STRATA_LOGPOS rows (FP32 head logits, top 64).
The fixed scorer form, the same on every arm (only the exe and the arm's env differ): the RTX 5080 alone; --expert-cache 1
(every routed expert on the CPU pool), --adapt-every 100000, --adapt-swaps 0, --pcie-frac 0, --suffix-draft 0, --prompt-cache 0,
--kv fp16, --spec 7, --prefill 512, --short-read 4464, --max-context 4912; STRATA_ROUTE_TAIL_SKIP=0 (NEG: 4),
STRATA_PREFILL_CPU_SHARE=0, STRATA_PCIE_FRAC_DEFAULT=old, STRATA_ADAPT_FETCH=0, STRATA_ADAPT_ASYNC=0, STRATA_LOGPOS_TOPK=64.

THE ARMS (configs written at run time by `mkcfg` into the gate's configs/, each = its recipe; `mkcfg --check` key by key):
  REF    THE REFERENCE: configs/r21n1.json (P021n, engine-r22p021n 68befe4e03bf) - kernel_rule3's / gap 8's `ref`
  ST     stock v0.2.17 (engine-v0217stock): P2 minus our five switches (the identity gate's ST recipe)
  B      the daily: configs/P028x.json (engine-r23afetch 153ce47d3ef0)
  MT     B + STRATA_IQ_MT_MIN=1 (the multi-token CPU expert kernels for every token group, a lone token too: a kernel choice,
         read by native_expert.cpp's getenv / atoi, default 2; B = REF byte for byte in this form, so MT measures the kernel
         choice alone) - the second calibration point (Karl 11-21)
  P2     the port as configured: results/r26/port0217/r26-port0217-s2.json (engine-r26p0217s2, STRATA_GR_FORK=0)
  POS    P2 + STRATA_GR_V3=0 (the positive control: another summation order of the read the fork replaces) - must PASS
  NEG    P2 + STRATA_ROUTE_TAIL_SKIP=4 (the negative control: up to 6 of the 10 routed experts dropped) - must FAIL
  CAND   P2 with STRATA_GR_FORK=1 (the candidate)
  ANCHOR REF again, on documents 1, 7, 13, 19 (one per kind), in the candidate gap
PARTS: cal = REF ST B MT POS NEG; cand = ANCHOR CAND P2 (only after cal's decision says CALIBRATED); mt = ANCHOR MT (completes
the 11-20 calibration, which ran before MT existed: needs cal's stored decision CALIBRATED - under the rules it ran under, which
differ from these by design - and its REF and B rows).

AN ARM COUNTS only when: the engine's environment and arguments as it started = its config + the fixed form (envwatch, by
/proc/PID/exe in the run's tree; a mismatch is stopped by PID before it measures); every planned document read, each with
exactly n-1 rows at positions 0..n-2 naming the corpus's next token, every request "0 reused"; for NEG the engine's "route tail
skip: N missed experts skipped" line with N > 0, for every other arm no such line with N > 0; and none of the driver's
left-out gates (foreign GPU user, swap, memory floor, run limit, the start voided, the rc). MT ALSO must show it acted: no
engine line announces STRATA_IQ_MT_MIN (envwatch shows it set as the engine started), so its rows must not be B's byte for byte
(else NOT DECIDED: the kernel choice changed nothing). A kernel-error stop during a part: that part is NOT DECIDED (stopped).

THE STATISTICS. NLL_X,j,t = -log p_X(next token) at position t of document j. On the reference's positions:
  d_X = sum_j sum_t (NLL_X - NLL_REF) / sum_j (n_j - 1) (token-weighted nats/token); d_X,j = the same within document j.
  KL_X = sum_j sum_t KL_X,j,t / sum_j (n_j - 1), KL_X,j,t = KL(REF || X) at that position over REF's stored top 64 + the rest
  (a token X does not list gets X's 64th log-probability: kl_top).
  THE BAND (NLL)  B = max(|d_ST|, |d_B|, |d_MT|); per document B_j = max(|d_ST,j|, |d_B,j|, |d_MT,j|) (Karl 11-21: MT beside
  stock, so one comparison does not set it alone; in this form d_B = 0, so before MT stock set it alone).
  THE BAND (KL)   B_KL = 1.10 x max(KL_ST, KL_MT) (Karl 11-23: the NLL yardstick's factor): the known rounding-level changes
                  (B is not one: it is REF here, KL 0). NEG's ratio to the band is reported each time; a lossy control
                  within 1.5x of the band is FLAGGED (Karl 11-23).
  BOOTSTRAP BY DOCUMENT: 10,000 replicates, seed 20261120, documents drawn with replacement WITHIN each kind (as many as the kind
  has), the same draws for every arm and for the NLL and the KL figures; each replicate recomputes every d*, B*, KL* and B_KL*.
THE RULE for an arm X (the candidate; the controls):
  AGGREGATE  Delta = d_X - B. X FAILS the aggregate if the 5th percentile of Delta* > 0 (its excess over the band shown at
             one-sided 95 %); otherwise it passes (an excess inside the interval is not a failure). A lower NLL than REF never
             fails (signed for X, |d| for the calibrators: kernel_rule3's form).
  DOCUMENT   document j STANDS OUT if d_X,j - B_j > z * s_j, s_j = sqrt(SE_j^2 + tau^2): SE_j = the sd of (d_X,j - B_j)* over
             2,000 within-document block-bootstrap replicates (blocks of 256 positions, the same blocks for every arm, seed
             20261120 + j); tau = the RMS over the documents of (d_ST,j - d_B,j), how far the two accepted builds disagree on a
             document (a document-level shift persists through a text, so blocks inside it understate its noise: 11-05); z = 2.865
             (the one-sided 1 - 0.05/24 normal quantile: Bonferroni over the documents). X fails if any document stands out.
             tau is UNCHANGED by MT (ST vs B): a document-level noise figure between the two builds of 11-20's rule; INFO the
             tau MT would give (the RMS over the documents and the three pairs ST-B, ST-MT, B-MT) for Karl to judge.
  THE NLL RULE = AGGREGATE PASS and no document stands out.
  KL CONDITION (Karl 11-21)  Delta_KL = KL_X - B_KL. X FAILS it if the 5th percentile of Delta_KL* > 0 (KL_X shown above the
             band at one-sided 95 %, the aggregate rule's form); otherwise it passes.
  X PASSES = THE NLL RULE PASSES and THE KL CONDITION PASSES.
THE VERDICTS.
  cal:  CALIBRATED when REF ST B MT POS NEG all count (MT acted), POS PASSES (the NLL rule and the KL condition) and NEG FAILS
        BOTH: the NLL rule in its 11-20 form (the aggregate or a document: the verdict names which caught it) AND the KL condition.
        POS fails either -> NOT CALIBRATED - TOO TIGHT (named). NEG passes either -> NOT DECIDED - BLIND (named). An arm missing
        / not counted -> NOT DECIDED (named, e.g. MT missing; the lines are still computed from the calibration points present
        and marked PROVISIONAL). ST, B and MT define the bands (they pass by construction): INFO leave-one-out (each against
        the others alone, NLL and KL).
  cand: needs cal's CALIBRATED decision (its rows, the same rules.txt sha) AND the ANCHOR's rows byte-identical to cal's REF rows
        on its documents (else NOT DECIDED: the reference does not reproduce across gaps). CAND PASS | CAND FAIL (the aggregate,
        the documents and / or the KL condition, named). INFO: P2 (fork off) against the same bands; THE FORK'S OWN EFFECT
        d(CAND) - d(P2) with its document-bootstrap 90 % interval, beside the positive control's own effect d(POS) - d(P2); and
        its KL form, KL(P2 || CAND) beside KL(P2 || POS).
  mt:   needs cal's stored decision CALIBRATED AND the ANCHOR's rows byte-identical to cal's REF rows AND MT counted and acted:
        MT MEASURED (then the calibration - cal's stored arms + this MT - judged under these rules, cal's lines) | NOT DECIDED.
  redecide (the desk, no gap): cal + cand + mt re-judged from their stored arms under these rules -> results/r26/
        gate-nll-redecide-MMDD.txt (+ .json); it never writes into the stored folders (every file's size and mtime the same
        before and after, checked). MT comes from cal's own arms if there, else from mt's (whose ANCHOR must reproduce cal's REF).
  INFO everywhere (Karl: the per-row KL figures stay as information): top-64 KL(REF || X) mean / p90 / rows > 1, changed top-1,
  the equal-weight mean over documents, per kind, the NLL without <|im_end|>'s mass, each document's REF NLL (a document under
  0.25 nats/token flagged as possibly recalled), the minimum detectable excess (B + 1.645 x the sd of Delta*).
NOTHING SWITCHES: every verdict is a proposal to Karl.

  mkcfg OUTDIR --log-dir D [--no-sha] [--mock-exe PATH] [--gate G --gates F]   the arm configs + manifest.json, then the check
  mkcfg-check OUTDIR [--no-sha] [--mock-exe PATH] [--gate G --gates F]
  corpus [--gate G --gates F]                    make_corpus.py's check on the frozen corpus
  run CONFIG OUTDIR [--docs all|anchor] [--corpus DIR]     the runner (score.tsv, index.json, stderr.txt)
  envwatch --job PID --config CFG --arm ARM [--kill] [--mock] [--max-s S] [--gate G --gates F]
  armcheck ARMDIR --config CFG --arm ARM [--docs all|anchor] [--gate G --gates F]
  window MINUTES [--gate G --gates F]            gate 2B's window_ok, imported from its rules file
  rules OUT | decide OUTDIR --part cal|cand|mt [--cal CALDIR] [--quiet] | selftest SCRATCH
  redecide [--cal D] [--cand D] [--mt D] [--out FILE]   (defaults: results/r26/gate-nll-cal, -cand, -mt; the dated file)
"""
import argparse
import datetime as dt
import hashlib
import importlib.util
import json
import math
import os
import re
import signal
import subprocess
import sys
import time
from pathlib import Path

import numpy as np

WS = Path("/home/USER/ai-speed-testing/strata-compare")
GD = WS / "work/r26/gate-nll"
CORPUS = GD / "corpus"
MKC = GD / "make_corpus.py"
R2B = WS / "work/r25/gate-0216s2b/gate0216s2b_rules.py"
S2 = WS / "results/r26/port0217/r26-port0217-s2.json"
P028X = WS / "configs/P028x.json"
R21N1 = WS / "configs/r21n1.json"
E_REF, E_B = WS / "engine-r22p021n/strata", WS / "engine-r23afetch/strata"
E_ST, E_P = WS / "engine-v0217stock/strata", WS / "engine-r26p0217s2/strata"
SHA_REF, SHA_B = "68befe4e03bf", "153ce47d3ef0"
CARD5080 = "GPU-UUID-RTX5080"
OURS = ("STRATA_SPEC_EXACT", "STRATA_GR_FORK", "STRATA_ROUTER_Q8K", "STRATA_COST_GATE", "STRATA_DRAFT_CUM")
L_MAX = 4400
FIXED_ARGS = [("--expert-cache", "1"), ("--adapt-every", "100000"), ("--adapt-swaps", "0"), ("--pcie-frac", "0"),
              ("--suffix-draft", "0"), ("--prompt-cache", "0"), ("--kv", "fp16"), ("--spec", "7"), ("--prefill", "512"),
              ("--short-read", str(L_MAX + 64)), ("--max-context", str(L_MAX + 512))]
DROP_VALUE = {k for k, _ in FIXED_ARGS} | {"--chat-cache", "--chat-cache-mib", "--conversation-cache-mib", "--conversation-spill-mib",
                                          "--kv-resident", "--expert-cache-device1", "--prompt-cache-every", "--eos-ids"}
DROP_FLAG = {"--serve", "--vision", "--resident-experts", "--resident-cpu-experts"}
FIXED_ENV = {"STRATA_ROUTE_TAIL_SKIP": "0", "STRATA_PREFILL_CPU_SHARE": "0", "STRATA_PCIE_FRAC_DEFAULT": "old",
             "STRATA_ADAPT_FETCH": "0", "STRATA_ADAPT_ASYNC": "0", "CUDA_VISIBLE_DEVICES": CARD5080}
TOPK = 64
NEG_RANK = "4"
ARMS = ("REF", "ST", "B", "MT", "P2", "POS", "NEG", "CAND", "ANCHOR")
PARTS = {"cal": ("REF", "ST", "B", "MT", "POS", "NEG"), "cand": ("ANCHOR", "CAND", "P2"), "mt": ("ANCHOR", "MT")}
CAL_NLL = ("ST", "B", "MT")   # the NLL band's calibration points (Karl 11-21: MT beside stock, so one comparison doesn't set it)
CAL_KL = ("ST", "MT")         # the KL band's: the known rounding-level changes (stock v0.2.17, the kernel choice)
MT_KEY = ("STRATA_IQ_MT_MIN", "1")
RESULTS = WS / "results/r26"
ANCHOR_DOCS = (1, 7, 13, 19)
SEED, BOOT, DBOOT, BLOCK, Z_DOC = 20261120, 10000, 2000, 256, 2.865
RECALL_NLL = 0.25
LEFT_OUT = ("env", "fenv", "line", "fatal", "foreign", "void", "swap", "rc", "timeout", "mem", "arm")
INFO_KEYS = ("kstop", "gapend", "window", "priority_override", "lock_sweep", "start", "skip", "info_swap", "corpus", "rules")
TAIL_RE = re.compile(r"route tail skip: (\d+) missed experts skipped")
REUSE_RE = re.compile(r"strata serve: prompt (\d+) tokens = (\d+) reused")
_M = {}


def load(name, path):
    if name not in _M:
        spec = importlib.util.spec_from_file_location(name, path)
        m = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(m)
        _M[name] = m
    return _M[name]


def sha(p, n=12):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()[:n]


def gate(a, status, detail):
    if getattr(a, "gates", None) and getattr(a, "gate", None):
        with open(a.gates, "a") as f:
            f.write(f"{a.gate} {status} {detail} [gnll {dt.datetime.now():%m-%d %H:%M}]\n")


def read_gates(path):
    g = {}
    if Path(path).exists():
        for ln in Path(path).read_text().splitlines():
            p = ln.split(" ", 2)
            if len(p) >= 2:
                g[p[0]] = (p[1], p[2] if len(p) > 2 else "")
    return g


# ================================================================================================ the arm configs
def scorer_form(cfg, extra_env=None, exe=None):
    """the fixed scorer form of a config: the drop lists, the fixed arguments, the fixed env (+ the arm's change)"""
    base, out, i = list(cfg["args"]), [], 0
    while i < len(base):
        x = base[i]
        if x in DROP_FLAG:
            i += 1
        elif x in DROP_VALUE:
            i += 2
        else:
            out.append(x)
            i += 1
    for k, v in FIXED_ARGS:
        out += [k, v]
    env = dict(cfg.get("env", {}))
    env.update(FIXED_ENV)
    env.update(extra_env or {})
    return {"exe": str(exe or cfg["exe"]), "args": out, "env": dict(sorted(env.items())), "cwd": cfg.get("cwd"),
            "lib_dirs": cfg.get("lib_dirs", [])}


def recipe(arm, log_dir, mock_exe=None):
    src = {"REF": R21N1, "ANCHOR": R21N1, "B": P028X, "MT": P028X}.get(arm, S2)
    cfg = json.loads(Path(src).read_text(encoding="utf-8-sig"))
    extra, exe = {}, None
    if arm == "ST":
        cfg = dict(cfg, env={k: v for k, v in cfg["env"].items() if k not in OURS})
        exe = E_ST
    elif arm == "POS":
        extra = {"STRATA_GR_V3": "0"}
    elif arm == "NEG":
        extra = {"STRATA_ROUTE_TAIL_SKIP": NEG_RANK}
    elif arm == "CAND":
        extra = {"STRATA_GR_FORK": "1"}
    elif arm == "MT":
        extra = {MT_KEY[0]: MT_KEY[1]}
    c = scorer_form(cfg, extra, exe)
    if mock_exe:
        c["exe"] = str(mock_exe)
    c["log"] = str(Path(log_dir) / f"engine-gnll-{arm}.log")
    c["_recipe"] = {"source": str(src), "source_sha256": sha(src), "arm": arm, "change": extra, "stock_exe": arm == "ST"}
    return c


def cfg_problems(outdir, no_sha=False, mock_exe=None):
    out, bad = Path(outdir), []
    man = json.loads((out / "manifest.json").read_text()) if (out / "manifest.json").exists() else {}
    log_dir = man.get("log_dir", "")
    cs = {}
    for arm in ARMS:
        p = out / f"{arm}.json"
        if not p.exists():
            bad.append(f"{arm}.json missing")
            continue
        cs[arm] = json.loads(p.read_text())
        want = recipe(arm, log_dir, mock_exe)
        if cs[arm] != want:
            keys = sorted(k for k in set(want) | set(cs[arm]) if want.get(k) != cs[arm].get(k))
            bad.append(f"{arm}.json is not its recipe now (keys {', '.join(keys)})")
    if len(cs) == len(ARMS):
        p2 = cs["P2"]["env"]
        for arm, k, v in (("POS", "STRATA_GR_V3", "0"), ("NEG", "STRATA_ROUTE_TAIL_SKIP", NEG_RANK), ("CAND", "STRATA_GR_FORK", "1")):
            e = cs[arm]["env"]
            diff = sorted(x for x in set(e) | set(p2) if e.get(x) != p2.get(x))
            if diff != [k] or e[k] != v or cs[arm]["args"] != cs["P2"]["args"] or cs[arm]["exe"] != cs["P2"]["exe"]:
                bad.append(f"{arm} differs from P2 in {diff} (want only {k}={v}) or in args / exe")
        if p2.get("STRATA_GR_FORK") != "0":
            bad.append(f"P2's STRATA_GR_FORK is {p2.get('STRATA_GR_FORK')} (want 0)")
        eb, em = cs["B"]["env"], cs["MT"]["env"]
        diff = sorted(x for x in set(eb) | set(em) if eb.get(x) != em.get(x))
        if diff != [MT_KEY[0]] or em[MT_KEY[0]] != MT_KEY[1] or cs["MT"]["args"] != cs["B"]["args"] or cs["MT"]["exe"] != cs["B"]["exe"]:
            bad.append(f"MT differs from B in {diff} (want only {MT_KEY[0]}={MT_KEY[1]}) or in args / exe")
        if any(k in cs["ST"]["env"] for k in OURS):
            bad.append("ST still sets one of our five switches")
        if cs["ANCHOR"]["args"] != cs["REF"]["args"] or cs["ANCHOR"]["env"] != cs["REF"]["env"] or cs["ANCHOR"]["exe"] != cs["REF"]["exe"]:
            bad.append("ANCHOR is not REF")
        for arm, c in cs.items():
            e = c["env"]
            want_skip = NEG_RANK if arm == "NEG" else "0"
            if e.get("STRATA_ROUTE_TAIL_SKIP") != want_skip:
                bad.append(f"{arm}: STRATA_ROUTE_TAIL_SKIP={e.get('STRATA_ROUTE_TAIL_SKIP')} (want {want_skip})")
            if e.get("CUDA_VISIBLE_DEVICES") != CARD5080:
                bad.append(f"{arm}: not the RTX 5080 alone")
            for k in ("STRATA_LOGPOS", "STRATA_LOGPOS_TOPK", "STRATA_DEBUG", "STRATA_FORCE_FAULT"):
                if k in e:
                    bad.append(f"{arm}: the config sets {k}")
            a = c["args"]
            for k, v in FIXED_ARGS:
                if last_val(a, k) != v:
                    bad.append(f"{arm}: {k} {last_val(a, k)} (want {v})")
            if any(x in a for x in DROP_FLAG) or any(x in a for x in DROP_VALUE - {k for k, _ in FIXED_ARGS}):
                bad.append(f"{arm}: a dropped argument is still there")
        if not no_sha and not mock_exe:
            for arm, exe, want in (("REF", E_REF, SHA_REF), ("B", E_B, SHA_B), ("ST", E_ST, None), ("P2", E_P, None)):
                if cs[arm]["exe"] != str(exe) or not exe.exists():
                    bad.append(f"{arm}: exe {cs[arm]['exe']} (want {exe}, present)")
                    continue
                w = want or (exe.parent / "SHA256").read_text().split()[0][:12]
                if sha(exe) != w:
                    bad.append(f"{arm}: {exe} is {sha(exe)} (want {w})")
    for s in (R21N1, P028X, S2):
        if man.get("sources", {}).get(str(s)) not in (None, sha(s)):
            bad.append(f"{s} changed since mkcfg ({man['sources'][str(s)]} -> {sha(s)})")
    return bad


def cmd_mkcfg(a):
    out = Path(a.outdir)
    out.mkdir(parents=True, exist_ok=True)
    for arm in ARMS:
        (out / f"{arm}.json").write_text(json.dumps(recipe(arm, a.log_dir, a.mock_exe), indent=1))
    (out / "manifest.json").write_text(json.dumps({"log_dir": str(a.log_dir), "sources": {str(s): sha(s) for s in (R21N1, P028X, S2)},
                                                   "written": time.strftime("%F %T")}, indent=1))
    return cmd_mkcfg_check(a)


def cmd_mkcfg_check(a):
    bad = cfg_problems(a.outdir, a.no_sha, a.mock_exe)
    line = (f"configs OK: {len(ARMS)} arms = their recipes (REF r21n1, ST = P2 minus our five on stock, B P028x, MT = B + "
            f"{MT_KEY[0]}={MT_KEY[1]}, P2, POS / NEG / CAND = P2 + one key), the fixed scorer form on each" if not bad else
            "CONFIG CHECK FAILED: " + "; ".join(bad))
    print(line)
    gate(a, "PASS" if not bad else "FAIL", line[:400])
    return 0 if not bad else 1


def cmd_corpus(a):
    MC = load("make_corpus", MKC)
    bad = MC.problems(a.corpus or CORPUS)
    nsum = (Path(a.corpus or CORPUS) / "SHA256SUMS").read_text().count("\n")
    line = f"corpus OK: {nsum} sha256 lines checked, the ids = the tokenizer's now" if not bad else "CORPUS CHECK FAILED: " + "; ".join(bad)
    print(line)
    gate(a, "PASS" if not bad else "FAIL", line[:400])
    return 0 if not bad else 1


def last_val(argv, k):
    v = None
    for i, x in enumerate(argv[:-1]):
        if x == k:
            v = argv[i + 1]
    return v


# ================================================================================================ the runner
def corpus_docs(corpus=None, which="all"):
    d = json.loads((Path(corpus or CORPUS) / "ids.json").read_text())["docs"]
    return [x for x in d if which == "all" or x["n"] in ANCHOR_DOCS]


def count_lines(p):
    if not Path(p).exists():
        return 0
    with open(p, "rb") as f:
        return sum(1 for _ in f)


def cmd_run(a):
    cfg = json.loads(Path(a.config).read_text())
    out = Path(a.outdir).resolve()
    out.mkdir(parents=True, exist_ok=True)
    tsv, idxp = out / "score.tsv", out / "index.json"
    for p in (tsv, idxp, out / "stderr.txt"):
        p.unlink(missing_ok=True)
    env = {k: v for k, v in os.environ.items() if not k.startswith("STRATA_")}
    env.update(cfg["env"])
    if cfg.get("lib_dirs"):
        env["LD_LIBRARY_PATH"] = ":".join(cfg["lib_dirs"] + [env.get("LD_LIBRARY_PATH", "")])
    env["STRATA_LOGPOS"] = str(tsv)
    env["STRATA_LOGPOS_TOPK"] = str(TOPK)
    docs = corpus_docs(a.corpus, a.docs)
    args = [cfg["exe"], "--serve"] + cfg["args"]
    idx = {"config": a.config, "docs_plan": a.docs, "args": args, "requests": [], "problems": [], "done": False,
           "started": time.strftime("%F %T")}
    t0 = time.time()

    def save():
        idx["seconds"] = round(time.time() - t0)
        idxp.write_text(json.dumps(idx, indent=1))
    errf = open(out / "stderr.txt", "w")
    print("engine:", " ".join(args), flush=True)
    p = subprocess.Popen(args, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=errf, text=True, cwd=cfg.get("cwd"), env=env,
                         bufsize=1, start_new_session=False)
    for line in p.stdout:
        if line.startswith("READY"):
            break
    else:
        idx["problems"].append(f"the engine ended before READY (exit {p.wait()})")
        save()
        print("PROBLEM:", idx["problems"][-1])
        return 2
    idx["ready_s"] = round(time.time() - t0, 1)
    save()
    for d in docs:
        ids, n0, t1 = d["ids"], count_lines(tsv), time.time()
        p.stdin.write("GEN 1 " + ",".join(map(str, ids)) + "\n")
        p.stdin.flush()
        done = None
        for line in p.stdout:
            if line.startswith(("DONE", "ERR")):
                done = line.strip()
                break
        secs = time.time() - t1
        if done is None or not done.startswith("DONE") or "nonfinite" in done:
            idx["problems"].append(f"document {d['n']} ({d['id']}): the engine answered {done!r} (exit {p.poll()})")
            save()
            p.kill()
            errf.close()
            print("PROBLEM:", idx["problems"][-1])
            return 2
        n1 = count_lines(tsv)
        r = {"n": d["n"], "id": d["id"], "kind": d["kind"], "tokens": len(ids), "first_line": n0, "end_line": n1,
             "seconds": round(secs, 1), "tok_s": round(len(ids) / secs, 1) if secs > 0 else None}
        if n1 - n0 != len(ids) - 1:
            idx["problems"].append(f"document {d['n']}: {n1 - n0} LOGPOS rows, expected {len(ids) - 1}")
        idx["requests"].append(r)
        save()
        print(f"document {d['n']:2d} {d['id']}: {len(ids)} tokens in {secs:.0f} s ({r['tok_s']} tok/s)", flush=True)
    p.stdin.write("QUIT\n")
    p.stdin.flush()
    try:
        p.wait(timeout=300)
    except subprocess.TimeoutExpired:
        p.kill()
    errf.close()
    idx["done"] = True
    save()
    tot = sum(r["tokens"] for r in idx["requests"])
    print(f"{len(idx['requests'])} documents read ({tot} tokens) in {time.time() - t0:.0f} s"
          + "".join(f"; PROBLEM: {b}" for b in idx["problems"]))
    return 1 if idx["problems"] else 0


# ================================================================================================ the engine's env as it starts
def proc_tree(root):
    kids, seen = {}, set()
    for d in Path("/proc").iterdir():
        if d.name.isdigit():
            try:
                pp = int((d / "stat").read_text().rsplit(")", 1)[1].split()[1])
                kids.setdefault(pp, []).append(int(d.name))
            except (OSError, IndexError, ValueError):
                pass
    todo = [root]
    while todo:
        q = todo.pop()
        for c in kids.get(q, []):
            if c not in seen:
                seen.add(c)
                todo.append(c)
    return seen


def engine_problems(env, argv, cfg, arm):
    """the engine's environment and argv against its config + the fixed form + the runner's two keys"""
    want = dict(cfg["env"])
    bad = [f"{k}={env.get(k, 'unset')} (want {v})" for k, v in sorted(want.items()) if env.get(k) != v]
    extra = {"STRATA_MON_GPU", "STRATA_LOGPOS", "STRATA_LOGPOS_TOPK"}
    bad += [f"{k}={env[k]} (not in the config)" for k in sorted(env) if k.startswith("STRATA_") and k not in want and k not in extra]
    if not env.get("STRATA_LOGPOS") or env.get("STRATA_LOGPOS_TOPK") != str(TOPK):
        bad.append(f"STRATA_LOGPOS / STRATA_LOGPOS_TOPK={TOPK} not set")
    want_skip = NEG_RANK if arm == "NEG" else "0"
    if env.get("STRATA_ROUTE_TAIL_SKIP") != want_skip:
        bad.append(f"STRATA_ROUTE_TAIL_SKIP={env.get('STRATA_ROUTE_TAIL_SKIP', 'unset')} (want {want_skip})")
    if env.get("CUDA_VISIBLE_DEVICES") != CARD5080:
        bad.append("not the RTX 5080 alone")
    if len(argv) < 2 or argv[1] != "--serve" or argv[2:] != cfg["args"]:
        bad.append("argv is not '--serve' + the config's scorer args")
    return bad


def cmd_envwatch(a):
    cfg = json.loads(Path(a.config).read_text())
    exe = os.path.realpath(cfg["exe"])
    seen, t_end = {}, time.time() + a.max_s
    while time.time() < t_end and not seen:
        alive = Path(f"/proc/{a.job}").exists()
        for pid in sorted(proc_tree(a.job)):
            try:
                if a.mock:   # (the mock: the mock engine is a script; it is matched by its command line)
                    argv = Path(f"/proc/{pid}/cmdline").read_bytes().decode("utf-8", "replace").split("\0")[:-1]
                    if exe not in argv:
                        continue
                    argv = argv[argv.index(exe):]
                else:
                    if os.readlink(f"/proc/{pid}/exe") != exe:
                        continue
                    argv = Path(f"/proc/{pid}/cmdline").read_bytes().decode("utf-8", "replace").split("\0")[:-1]
                env = dict(x.split("=", 1) for x in Path(f"/proc/{pid}/environ").read_bytes().decode("utf-8", "replace")
                           .split("\0") if "=" in x)
            except OSError:
                continue
            bad = engine_problems(env, argv, cfg, a.arm)
            seen[pid] = bad
            killed = ""
            if bad and a.kill:
                try:
                    os.kill(pid, signal.SIGTERM)
                    killed = "; STOPPED (by pid) before it measures"
                except OSError:
                    killed = "; could not stop it"
            print(f"engine pid {pid}: {len(cfg['env'])} env keys, STRATA_ROUTE_TAIL_SKIP={env.get('STRATA_ROUTE_TAIL_SKIP', 'unset')}, "
                  f"STRATA_GR_FORK={env.get('STRATA_GR_FORK', 'unset')}" + (f" -> ENV MISMATCH {', '.join(bad)}{killed}" if bad else " -> ENV OK"),
                  flush=True)
        if not alive:
            break
        time.sleep(0.3)
    bad_all = [b for v in seen.values() for b in v]
    line = (f"no engine {exe} started in job {a.job}" if not seen else
            f"{len(seen)} start(s) not as configured: " + "; ".join(sorted(set(bad_all))) if bad_all else
            f"{a.arm}: the engine started as configured ({len(cfg['env'])} env keys + LOGPOS, the scorer args)")
    ok = bool(seen) and not bad_all
    print(("ENV CHECK OK: " if ok else "ENV CHECK FAILED - the arm is void: ") + line, flush=True)
    gate(a, "PASS" if ok else "FAIL", line[:400])
    return 0 if ok else 1


# ================================================================================================ after an arm
def read_arm(armdir, corpus=None, which="all"):
    """-> (rows {doc n: dict(nll, nll_wo, am, top)}, problems); every row checked against the corpus"""
    d = Path(armdir)
    bad, rows = [], {}
    try:
        idx = json.loads((d / "index.json").read_text())
    except (OSError, ValueError):
        return {}, [f"{d.name}: no index.json"]
    if not idx.get("done"):
        bad.append(f"{d.name}: the runner did not finish")
    bad += [f"{d.name}: {p}" for p in idx.get("problems", [])]
    docs = {x["n"]: x for x in corpus_docs(corpus, which)}
    got = {r["n"]: r for r in idx.get("requests", [])}
    miss = sorted(set(docs) - set(got))
    if miss:
        bad.append(f"{d.name}: documents not read: {miss}")
    lines = (d / "score.tsv").read_text().splitlines() if (d / "score.tsv").exists() else []
    for n, r in got.items():
        if n not in docs:
            continue
        ids = docs[n]["ids"]
        seg = lines[r["first_line"]:r["end_line"]]
        nll, wo, am, top = [], [], [], []
        ok = len(seg) == len(ids) - 1
        for t, ln in enumerate(seg):
            f = ln.split("\t")
            if int(f[0]) != t or int(f[1]) != ids[t + 1]:
                ok = False
                break
            nll.append(-float(f[2]))
            wo.append(-float(f[7]) if f[7] not in ("nan", "-nan") else -float(f[2]))
            am.append(int(f[3]))
            top.append(f[8:8 + TOPK])
        if not ok:
            bad.append(f"{d.name}: document {n}: the rows are not positions 0..{len(ids) - 2} naming the corpus's next tokens")
            continue
        rows[n] = {"nll": np.array(nll), "nll_wo": np.array(wo), "am": np.array(am), "top": top}
    return rows, bad


def cmd_armcheck(a):
    cfg = json.loads(Path(a.config).read_text())
    rows, bad = read_arm(a.armdir, a.corpus, a.docs)
    err = (Path(a.armdir) / "stderr.txt").read_text(errors="replace") if (Path(a.armdir) / "stderr.txt").exists() else ""
    reuse = [(int(m.group(1)), int(m.group(2))) for m in REUSE_RE.finditer(err)]
    if any(r > 0 for _, r in reuse):
        bad.append(f"{sum(1 for _, r in reuse if r > 0)} request(s) reused cached tokens")
    if len(reuse) < len(rows):
        bad.append(f"{len(reuse)} per-request lines for {len(rows)} documents")
    tails = [int(x) for x in TAIL_RE.findall(err)]
    if a.arm == "NEG" and not any(x > 0 for x in tails):
        bad.append("NEG: no 'route tail skip: N missed experts skipped' line with N > 0 (the control did not act)")
    if a.arm != "NEG" and any(x > 0 for x in tails):
        bad.append(f"{a.arm}: a route tail skip acted ({max(tails)} experts)")
    if cfg["env"].get("STRATA_ROUTE_TAIL_SKIP") != (NEG_RANK if a.arm == "NEG" else "0"):
        bad.append(f"{a.arm}: the config's tail skip is wrong")
    toks = sum(len(r["nll"]) + 1 for r in rows.values())
    line = (f"{a.arm}: {len(rows)} documents, {toks} tokens, every row checked, 0 reused"
            + (f", tail skip {max(tails)} experts" if tails and a.arm == "NEG" else "")) if not bad else f"{a.arm}: " + "; ".join(bad)[:380]
    print(("ARM OK: " if not bad else "ARM NOT COUNTED: ") + line)
    gate(a, "PASS" if not bad else "FAIL", line[:400])
    return 0 if not bad else 1


# ================================================================================================ the statistics
def parse_top(top):
    ids, lps = [], []
    for x in top:
        i, _, v = x.partition(":")
        ids.append(int(i))
        lps.append(float(v))
    return ids, lps


def kl_top(ref_top, x_top):
    """KL(REF || X) over REF's top-K + the rest; a token X does not list gets X's K-th log-probability (a floor)"""
    ri, rl = parse_top(ref_top)
    xi, xl = parse_top(x_top)
    xm = dict(zip(xi, xl))
    floor = min(xl) if xl else -30.0
    p = np.exp(np.array(rl))
    q = np.exp(np.array([xm.get(i, floor) for i in ri]))
    pr, qr = max(1e-12, 1 - p.sum()), max(1e-12, 1 - q.sum())
    return float((p * (np.log(p) - np.log(q))).sum() + pr * (math.log(pr) - math.log(qr)))


def doc_sums(rows, ref, docs, key="nll"):
    return np.array([float((rows[n][key] - ref[n][key]).sum()) for n in docs])


def boot_draws(docs_kind, reps=BOOT, seed=SEED):
    """reps x len(docs) indices: documents drawn with replacement within each kind (the same draws for every arm)"""
    rng = np.random.default_rng(seed)
    kinds = sorted(set(docs_kind))
    cols = []
    for k in kinds:
        pos = np.array([i for i, x in enumerate(docs_kind) if x == k])
        cols.append(pos[rng.integers(0, len(pos), size=(reps, len(pos)))])
    return np.concatenate(cols, axis=1)


# (Karl 11-23 ~14:55) the KL tolerance and the negative control's distance: report NEG's KL / band each time; FLAG when a lossy
# control lands within NEG_FLAG_RATIO x the band
KL_TOL, NEG_FLAG_RATIO = 1.10, 1.5


def neg_ratio_text(rt):
    """the negative control's KL line tail (Karl 11-23): its ratio to the band each time; a FLAG within NEG_FLAG_RATIO x"""
    if rt is None:
        return ""
    return (f"; NEG's ratio to the band {rt:.2f}x"
            + (f" - FLAG: a lossy control within {NEG_FLAG_RATIO}x of the band (Karl 11-23)" if rt < NEG_FLAG_RATIO else ""))


def kl_condition(K, cnt, kinds, arm, cal_kl=CAL_KL, reps=BOOT):
    """the KL condition (Karl 11-21). K: {arm: per-document sums of KL(REF || X)}; cnt: positions per document.
    B_KL = the largest mean KL of the calibration points present; per replicate (the NLL rule's draws: boot_draws, the same
    seed) every KL* and B_KL* recomputed; FAIL if the 5th percentile of (KL_X* - B_KL*) > 0"""
    cal = [c for c in cal_kl if c in K]
    tot = cnt.sum()
    kl = {x: float(K[x].sum() / tot) for x in K}
    draw = boot_draws(kinds, reps)
    n_ = cnt[draw].sum(axis=1)
    ks = {x: K[x][draw].sum(axis=1) / n_ for x in set([arm] + cal)}
    # (Karl 11-23 ~14:55) the tolerance: band = KL_TOL x the larger calibration point (the NLL yardstick's 1.10 factor), per replicate
    band = KL_TOL * max(kl[c] for c in cal)
    bs = KL_TOL * np.max(np.vstack([ks[c] for c in cal]), axis=0)
    delta = ks[arm] - bs
    q05, q95 = float(np.quantile(delta, 0.05)), float(np.quantile(delta, 0.95))
    return {"kl": kl[arm], "kl_ci90": [float(np.quantile(ks[arm], 0.05)), float(np.quantile(ks[arm], 0.95))], "band": band,
            "band_from": {c: kl[c] for c in cal}, "band_missing": [c for c in cal_kl if c not in K], "excess": kl[arm] - band,
            "excess_q05": q05, "excess_q95": q95, "verdict": "FAIL" if q05 > 0 else "PASS",
            "ratio_to_band": kl[arm] / band if band > 0 else None, "tol": KL_TOL}


def judge(S, cnt, kinds, arm, rows=None, ref=None, docs=None, reps=BOOT, dreps=DBOOT, K=None, cal_nll=CAL_NLL, cal_kl=CAL_KL):
    """S: {arm: per-document sums of NLL - NLL_REF}; cnt: positions per document; K: the same for KL(REF || X) (None: no KL
    condition). -> the rule's numbers for `arm`. The bands: the calibration points present (MT missing: ST and B alone, the
    11-20 numbers exactly - the caller marks them PROVISIONAL)"""
    cal = [c for c in cal_nll if c in S]
    tot = cnt.sum()
    d = {x: float(S[x].sum() / tot) for x in S}
    B = max(abs(d[c]) for c in cal)
    draw = boot_draws(kinds, reps)
    n_ = cnt[draw].sum(axis=1)
    ds = {x: S[x][draw].sum(axis=1) / n_ for x in S}
    Bs = np.max(np.abs(np.vstack([ds[c] for c in cal])), axis=0)
    delta = ds[arm] - Bs
    q05, q95 = float(np.quantile(delta, 0.05)), float(np.quantile(delta, 0.95))
    agg_fail = q05 > 0
    out = {"d": d[arm], "d_ST": d["ST"], "d_B": d["B"], "d_MT": d.get("MT"), "band": B, "band_from": {c: d[c] for c in cal},
           "band_missing": [c for c in cal_nll if c not in S], "delta": d[arm] - B, "delta_q05": q05, "delta_q95": q95,
           "delta_sd": float(delta.std(ddof=1)), "mde": B + 1.645 * float(delta.std(ddof=1)), "aggregate": "FAIL" if agg_fail else "PASS",
           "d_ci90": [float(np.quantile(ds[arm], 0.05)), float(np.quantile(ds[arm], 0.95))], "docs_out": []}
    tau = float(np.sqrt(np.mean((S["ST"] / cnt - S["B"] / cnt) ** 2)))
    out["tau"] = tau
    if "MT" in S:   # INFO only: the tau MT would give (the RMS over the documents and the three pairs)
        pr = [(S[a_] - S[b_]) / cnt for a_, b_ in (("ST", "B"), ("ST", "MT"), ("B", "MT"))]
        out["tau_three_info"] = float(np.sqrt(np.mean(np.concatenate(pr) ** 2)))
    if rows is not None:
        for j, n in enumerate(docs):
            dx = rows[arm][n]["nll"] - ref[n]["nll"]
            dc = [rows[c][n]["nll"] - ref[n]["nll"] for c in cal]
            m = len(dx)
            nb = max(1, math.ceil(m / BLOCK))
            bsum = lambda v: np.add.reduceat(v, np.arange(0, m, BLOCK))
            bl = np.diff(np.append(np.arange(0, m, BLOCK), m))
            sx, sc = bsum(dx), [bsum(v) for v in dc]
            rng = np.random.default_rng(SEED + int(n))
            pk = rng.integers(0, nb, size=(dreps, nb))
            ln = bl[pk].sum(axis=1)
            dj = sx[pk].sum(axis=1) / ln - np.max(np.abs(np.vstack([s_[pk].sum(axis=1) / ln for s_ in sc])), axis=0)
            band_j = max(abs(v.mean()) for v in dc)
            pt = dx.mean() - band_j
            se = float(dj.std(ddof=1)) if nb > 1 else float("inf")
            s_j = math.sqrt(se ** 2 + tau ** 2)
            if pt > Z_DOC * s_j:
                out["docs_out"].append({"n": int(n), "excess": float(pt), "se": se, "s": s_j, "d": float(dx.mean()),
                                        "band": float(band_j)})
    out["nll_verdict"] = "PASS" if not agg_fail and not out["docs_out"] else "FAIL"
    if K is not None:
        out["klc"] = kl_condition(K, cnt, kinds, arm, cal_kl, reps)
    out["verdict"] = "PASS" if out["nll_verdict"] == "PASS" and out.get("klc", {}).get("verdict", "PASS") == "PASS" else "FAIL"
    return out


def paired_effect(S, cnt, kinds, a_, b_, reps=BOOT):
    draw = boot_draws(kinds, reps)
    n_ = cnt[draw].sum(axis=1)
    e = (S[a_][draw].sum(axis=1) - S[b_][draw].sum(axis=1)) / n_
    return {"effect": float((S[a_].sum() - S[b_].sum()) / cnt.sum()), "ci90": [float(np.quantile(e, 0.05)), float(np.quantile(e, 0.95))]}


def kl_rows(rows, ref, docs):
    """per document: the per-token KL(REF || X) over the stored top-64 rows (kl_top), REF's positions"""
    return {n: np.array([kl_top(ref[n]["top"][t], rows[n]["top"][t]) for t in range(len(ref[n]["nll"]))]) for n in docs}


def kl_pair(rows_a, rows_b, cnt, kinds, docs, reps=BOOT):
    """INFO: the mean per-token KL(A || B) with its document-bootstrap 90 % interval (the same draws)"""
    kr = kl_rows(rows_b, rows_a, docs)   # (kl_rows(X, REF) = KL(REF || X))
    s = np.array([kr[n].sum() for n in docs])
    draw = boot_draws(kinds, reps)
    bs = s[draw].sum(axis=1) / cnt[draw].sum(axis=1)
    return {"kl": float(s.sum() / cnt.sum()), "ci90": [float(np.quantile(bs, 0.05)), float(np.quantile(bs, 0.95))]}


def info_stats(rows, ref, docs, arm, klr=None):
    flips = 0
    klr = klr if klr is not None else kl_rows(rows, ref, docs)
    for n in docs:
        flips += int((rows[n]["am"] != ref[n]["am"]).sum())
    kl = np.concatenate([klr[n] for n in docs])
    eq = float(np.mean([(rows[n]["nll"] - ref[n]["nll"]).mean() for n in docs]))
    wo = float(np.sum([(rows[n]["nll_wo"] - ref[n]["nll_wo"]).sum() for n in docs]) / sum(len(ref[n]["nll"]) for n in docs))
    return {"kl_mean": float(kl.mean()), "kl_p90": float(np.percentile(kl, 90)), "kl_gt1": int((kl > 1).sum()), "top1_changed": flips,
            "positions": len(kl), "d_equal_weight": eq, "d_without_im_end": wo}


# ================================================================================================ the window, the rules
def window_ok(minutes, now=None, ww_env=None):
    """gate 2B's window rule, IMPORTED from its rules file (never copied)"""
    return load("gate0216s2b_rules", R2B).window_ok(minutes, now, ww_env)


def cmd_window(a):
    now = None
    if os.environ.get("GNLL_NOW"):          # (tests and the mock only)
        now = dt.datetime.strptime(os.environ["GNLL_NOW"], "%Y-%m-%d %H:%M")
    ok, line = window_ok(a.minutes, now)
    print(line)
    gate(a, "INFO", line[:300])
    return 0 if ok else 2


FROZEN = [Path(__file__).resolve(), MKC, CORPUS / "SHA256SUMS", CORPUS / "ids.json", R2B, R21N1, P028X, S2]


def rules_text():
    return __doc__ + "\nFROZEN FILES (sha256, first 12):\n" + "".join(f"  {sha(p)}  {p}\n" for p in FROZEN)


def cmd_rules(a):
    Path(a.out).write_text(rules_text())
    print(f"rules frozen into {a.out}: " + ", ".join(f"{p.name} {sha(p)}" for p in FROZEN))
    return 0


# ================================================================================================ decide
def counted(g, arm):
    why = [f"{k}_{arm} {g[k + '_' + arm][1][:120]}" for k in LEFT_OUT if g.get(f"{k}_{arm}", ("",))[0] == "FAIL"]
    if f"arm_{arm}" not in g:
        why.append(f"arm_{arm}: not run")
    if g.get(f"env_{arm}", ("",))[0] != "PASS":
        why.append(f"env_{arm}: {g.get(f'env_{arm}', ('not written',))[0]}")
    return why


def fmt(x, nd=4):
    return f"{x:+.{nd}f}"


def gather(srcs, corpus=None):
    """srcs: {label: (arm, armdir)}. Every arm is counted by ITS OWN gap's gates.txt (armdir/../..: a kernel-error stop there,
    the left-out gates, env / arm PASS); a folder that is not there is named 'LABEL missing'. -> (rows {label: rows}, notdec)"""
    notdec, rows, gs = [], {}, {}
    for lab, (arm, p) in srcs.items():
        p = Path(p)
        o_ = p.parent.parent
        if o_ not in gs:
            gs[o_] = read_gates(o_ / "gates.txt")
            stop = [k for k in gs[o_] if k in ("kstop", "kfail")]
            if stop:
                notdec.append(f"a kernel-error stop during {o_.name} (" + "; ".join(f"{k}: {gs[o_][k][1][:80]}" for k in stop) + ")")
        if not p.is_dir():
            notdec.append(f"{lab} missing (no {p})")
            why = counted(gs[o_], arm) if (o_ / "gates.txt").exists() else []
            if why:
                notdec.append(f"{lab} does not count: " + "; ".join(why))
            continue
        why = counted(gs[o_], arm)
        if why:
            notdec.append(f"{lab} does not count: " + "; ".join(why))
        r, bad = read_arm(p, corpus, "anchor" if arm == "ANCHOR" else "all")
        if bad:
            notdec.append("; ".join(bad)[:300])
        rows[lab] = r
    return rows, notdec


def anchor_diff(anc, ref):
    """the anchor documents on which the ANCHOR's rows are not the reference's byte for byte"""
    return [n for n in ANCHOR_DOCS if n not in anc or n not in ref
            or not (np.array_equal(anc[n]["nll"], ref[n]["nll"]) and anc[n]["top"] == ref[n]["top"])]


def rows_differ(a, b, docs):
    """(positions where two arms' rows differ - the NLL or the top-64 list -, positions); None when either is incomplete"""
    if any(n not in a or n not in b for n in docs):
        return None
    k = tot = 0
    for n in docs:
        ne = a[n]["nll"] != b[n]["nll"]
        k += int(sum(1 for t in range(len(ne)) if ne[t] or a[n]["top"][t] != b[n]["top"][t]))
        tot += len(ne)
    return k, tot


def mt_acted(rows, docs, res, notdec):
    """MT must show it acted (no engine line announces STRATA_IQ_MT_MIN): its rows not B's byte for byte"""
    if "MT" in rows and "B" in rows:
        r = rows_differ(rows["MT"], rows["B"], docs)
        if r is not None:
            res["mt_acted"] = {"positions_differ": r[0], "positions": r[1]}
            if r[0] == 0:
                notdec.append("MT did not act: its rows are B's byte for byte (no engine line announces STRATA_IQ_MT_MIN; envwatch "
                              "showed it set as the engine started)")


def evaluate(rows, docs, kinds, judged, reps=BOOT, dreps=DBOOT, fork=False):
    """the numbers from complete arms (REF, ST and B needed): d, KL, each judged arm's NLL rule + KL condition, INFO. An arm
    not complete is left out here (the caller has named it); a calibration point left out = the bands from the others."""
    ref = rows["REF"]
    cnt = np.array([len(ref[n]["nll"]) for n in docs])
    have = [x for x in rows if x != "REF" and not x.startswith("ANCHOR") and len(rows[x]) == len(docs)]
    S = {x: doc_sums(rows[x], ref, docs) for x in have}
    KR = {x: kl_rows(rows[x], ref, docs) for x in have}
    K = {x: np.array([KR[x][n].sum() for n in docs]) for x in have}
    rr = {x: rows[x] for x in have}
    res = {"d": {x: float(S[x].sum() / cnt.sum()) for x in have}, "kl": {x: float(K[x].sum() / cnt.sum()) for x in have},
           "ref_nll": {int(n): float(ref[n]["nll"].mean()) for n in docs},
           "recall_flag": [int(n) for n in docs if ref[n]["nll"].mean() < RECALL_NLL]}
    res["judge"] = {x: judge(S, cnt, kinds, x, rr, ref, docs, reps, dreps, K) for x in judged if x in S}
    res["info"] = {x: info_stats(rows[x], ref, docs, x, KR[x]) for x in have}
    res["per_kind"] = {x: {k: float(sum(S[x][i] for i in range(len(docs)) if kinds[i] == k) /
                           sum(cnt[i] for i in range(len(docs)) if kinds[i] == k)) for k in sorted(set(kinds))} for x in S}
    calp = [c for c in CAL_NLL if c in S]
    loo = {}
    if len(calp) >= 2:   # INFO: each calibration point against the others alone (NLL; and KL where two KL points exist)
        draw = boot_draws(kinds, reps)
        n_ = cnt[draw].sum(axis=1)
        for a_ in calp:
            oth = [c for c in calp if c != a_]
            dl = S[a_][draw].sum(axis=1) / n_ - np.max(np.abs(np.vstack([S[c][draw].sum(axis=1) / n_ for c in oth])), axis=0)
            loo[a_] = {"d": res["d"][a_], "band_other": max(abs(res["d"][c]) for c in oth), "q05": float(np.quantile(dl, 0.05)),
                       "verdict": "FAIL" if np.quantile(dl, 0.05) > 0 else "PASS"}
    res["leave_one_out"] = loo
    calk = [c for c in CAL_KL if c in K]
    res["leave_one_out_kl"] = ({a_: kl_condition(K, cnt, kinds, a_, tuple(c for c in calk if c != a_), reps) for a_ in calk}
                               if len(calk) >= 2 else {})
    if fork and "CAND" in S and "P2" in S:
        res["fork_effect"] = paired_effect(S, cnt, kinds, "CAND", "P2", reps)
        res["fork_kl"] = kl_pair(rows["P2"], rows["CAND"], cnt, kinds, docs, reps)
        if "POS" in S:
            res["pos_effect"] = paired_effect(S, cnt, kinds, "POS", "P2", reps)
            res["pos_kl"] = kl_pair(rows["P2"], rows["POS"], cnt, kinds, docs, reps)
    return res


def nll_how(r):
    """which part of the NLL rule an arm fails: the aggregate and / or the per-document rule (named)"""
    w = (["the aggregate"] if r["aggregate"] == "FAIL" else []) + (
        ["the per-document rule (documents " + ", ".join(str(q["n"]) for q in r["docs_out"]) + ")"] if r["docs_out"] else [])
    return " and ".join(w)


def cal_verdict(res, notdec):
    j = res.get("judge", {})
    if notdec or "POS" not in j or "NEG" not in j:
        return "NOT DECIDED", "NLL GATE CALIBRATION: NOT DECIDED (" + "; ".join(notdec or ["the controls were not judged"])[:400] + ")"
    p, q = j["POS"], j["NEG"]
    pf = ([f"the NLL rule ({nll_how(p)})"] if p["nll_verdict"] == "FAIL" else []) + (["the KL condition"] if p["klc"]["verdict"] == "FAIL" else [])
    if pf:
        return "NOT CALIBRATED - TOO TIGHT", "NLL GATE CALIBRATION: NOT CALIBRATED - TOO TIGHT (the positive control GR_V3=0 fails " + " and ".join(pf) + ")"
    npass = (["the NLL rule"] if q["nll_verdict"] == "PASS" else []) + (["the KL condition"] if q["klc"]["verdict"] == "PASS" else [])
    caught = ([f"the NLL rule through {nll_how(q)}"] if q["nll_verdict"] == "FAIL" else []) + (
        [f"the KL condition (KL {q['klc']['kl']:.4f} v the band {q['klc']['band']:.4f}, excess 5th pct {fmt(q['klc']['excess_q05'])})"]
        if q["klc"]["verdict"] == "FAIL" else [])
    if npass:
        return "NOT DECIDED - BLIND", ("NLL GATE CALIBRATION: NOT DECIDED - BLIND (the negative control tail-skip 4 passes " + " and ".join(npass)
                                       + (f"; it fails only {caught[0]}" if caught else "") + ")")
    return "CALIBRATED", ("NLL GATE CALIBRATION: CALIBRATED - the positive control passes the NLL rule and the KL condition; the negative "
                          "control fails both: " + " and ".join(caught))


def cand_verdict(res, notdec):
    j = res.get("judge", {})
    if notdec or "CAND" not in j:
        return "NOT DECIDED", "NLL GATE: NOT DECIDED (" + "; ".join(notdec or ["the candidate was not judged"])[:400] + ")"
    c = j["CAND"]
    if c["verdict"] == "PASS":
        return "CAND PASS", "NLL GATE: CAND PASS - the port with the fork on is inside the calibrated bands (the NLL rule and the KL condition)"
    why = ([nll_how(c)] if c["nll_verdict"] == "FAIL" else []) + (
        [f"the KL condition (KL {c['klc']['kl']:.4f} v the band {c['klc']['band']:.4f}, excess 5th pct {fmt(c['klc']['excess_q05'])})"]
        if c["klc"]["verdict"] == "FAIL" else [])
    return "CAND FAIL", "NLL GATE: CAND FAIL - " + " and ".join(why)


def body_lines(res, judged, mode):
    """verdict lines 2-6: the bands, the NLL rule, the KL condition, the part's INFO, the KL / top-1 INFO"""
    j = res.get("judge", {})
    js = [x for x in judged if x in j]
    if not js:
        return ["BAND not computed (the rows are incomplete)", "-", "-", "-", "-"]
    jj, kk = j[js[0]], j[js[0]]["klc"]
    miss = sorted(set(jj["band_missing"]) | set(kk["band_missing"]))
    pv = (f" - PROVISIONAL: {', '.join(miss)} missing, the bands from {', '.join(jj['band_from'])} (NLL) and "
          f"{', '.join(kk['band_from'])} (KL) alone") if miss else ""
    l2 = ("BAND (NLL) max(" + ", ".join(f"|d_{c}| {abs(v):.4f}" for c, v in jj["band_from"].items()) + f") = {jj['band']:.4f} nats/token; "
          f"minimum detectable excess ~{jj['mde']:.4f} (band + 1.645 x sd {jj['delta_sd']:.4f}) | BAND (KL) {KL_TOL:.2f} x max("
          + ", ".join(f"KL_{c} {v:.4f}" for c, v in kk["band_from"].items()) + f") = {kk['band']:.4f}" + pv)

    def armline(x):
        r = j[x]
        dl = ", ".join(f"doc {q['n']} {fmt(q['excess'])} > {Z_DOC} x {q['s']:.4f}" for q in r["docs_out"]) or "none"
        return (f"{x} {r['nll_verdict']}: d {fmt(r['d'])} (90 % {fmt(r['d_ci90'][0])}..{fmt(r['d_ci90'][1])}), band {r['band']:.4f}, "
                f"excess {fmt(r['delta'])} (5th pct {fmt(r['delta_q05'])}) -> aggregate {r['aggregate']}; documents standing out (tau "
                f"{r['tau']:.4f}): {dl}")

    def klline(x):
        k = j[x]["klc"]
        neg = neg_ratio_text(k.get("ratio_to_band")) if x == "NEG" else ""
        return (f"{x} {k['verdict']}: KL {k['kl']:.4f} (90 % {k['kl_ci90'][0]:.4f}..{k['kl_ci90'][1]:.4f}), band {k['band']:.4f} "
                f"(= {k.get('tol', 1.0):.2f} x the larger calibration point), excess {fmt(k['excess'])} (5th pct {fmt(k['excess_q05'])}){neg}")
    l3 = "NLL RULE: " + " | ".join(armline(x) for x in js)
    l4 = "KL CONDITION (mean per-token KL(REF || X), top 64, the NLL rule's document bootstrap): " + " | ".join(klline(x) for x in js)
    lo, lk = res.get("leave_one_out", {}), res.get("leave_one_out_kl", {})
    loo = ("leave-one-out: " + "; ".join(f"{k} against the others alone {v['verdict']} (d {fmt(v['d'])}, band {v['band_other']:.4f})"
                                         for k, v in lo.items())
           + "".join(f"; KL {k} against the other alone {v['verdict']} (KL {v['kl']:.4f}, band {v['band']:.4f})" for k, v in lk.items())
           + f"; tau (ST v B) {jj['tau']:.4f}" + (f", the tau MT would give (three pairs) {jj['tau_three_info']:.4f}" if "tau_three_info" in jj else ""))
    if mode == "cand":
        fe, pe = res.get("fork_effect"), res.get("pos_effect")
        fk, pk = res.get("fork_kl"), res.get("pos_kl")
        l5 = "INFO " + ("; ".join(
            ([f"the fork's own effect d(CAND) - d(P2) {fmt(fe['effect'])} (90 % {fmt(fe['ci90'][0])}..{fmt(fe['ci90'][1])})"] if fe else [])
            + ([f"the positive control's d(POS) - d(P2) {fmt(pe['effect'])} (90 % {fmt(pe['ci90'][0])}..{fmt(pe['ci90'][1])})"] if pe else [])
            + ([f"the fork's own KL(P2 || CAND) {fk['kl']:.4f} (90 % {fk['ci90'][0]:.4f}..{fk['ci90'][1]:.4f})"] if fk else [])
            + ([f"the positive control's KL(P2 || POS) {pk['kl']:.4f} (90 % {pk['ci90'][0]:.4f}..{pk['ci90'][1]:.4f})"] if pk else []))
            + f"; ANCHOR {res.get('anchor')}")
    elif mode == "mt":
        ma = res.get("mt_acted")
        l5 = (f"INFO the ANCHOR {res.get('anchor')}; MT acted: "
              + (f"its rows differ from B's on {ma['positions_differ']} of {ma['positions']} positions" if ma else "not checked (rows incomplete)")
              + " (no engine line announces STRATA_IQ_MT_MIN; envwatch showed it set); " + loo)
    else:
        ma = res.get("mt_acted")
        l5 = "INFO " + loo + (f"; MT's rows differ from B's on {ma['positions_differ']} of {ma['positions']} positions" if ma else "")
    l6 = "INFO KL (top 64) / top-1: " + "; ".join(f"{x} KL mean {i['kl_mean']:.4f} p90 {i['kl_p90']:.4f} >1 {i['kl_gt1']} "
                                                  f"top-1 changed {i['top1_changed']}/{i['positions']}" for x, i in res.get("info", {}).items())
    return [l2, l3, l4, l5, l6]


def detail_lines(res):
    det = []
    if "d" in res:
        det += ["d (nats/token, vs REF): " + ", ".join(f"{x} {fmt(y)}" for x, y in res["d"].items())]
        det += ["KL (mean per-token KL(REF || X)): " + ", ".join(f"{x} {y:.5f}" for x, y in res["kl"].items())]
        det += [f"per kind {x}: " + ", ".join(f"{k} {fmt(y)}" for k, y in pk.items()) for x, pk in res["per_kind"].items()]
        det += [f"INFO {x}: equal-weight {fmt(i['d_equal_weight'])}, without <|im_end|> {fmt(i['d_without_im_end'])}" for x, i in res["info"].items()]
        det += ["REF NLL per document: " + ", ".join(f"{n}:{v_:.3f}" for n, v_ in res["ref_nll"].items())
                + (f"; possibly recalled (< {RECALL_NLL}): {res['recall_flag']}" if res["recall_flag"] else "")]
    return det


JUDGED = {"cal": ("POS", "NEG"), "mt": ("POS", "NEG"), "cand": ("CAND", "P2")}


def decide(o, part, cal=None, corpus=None, reps=BOOT, dreps=DBOOT):
    o = Path(o)
    res = {"part": part, "written": time.strftime("%F %T"), "rules_sha": sha(o / "rules.txt") if (o / "rules.txt").exists() else None}
    notdec = []
    docs = [x["n"] for x in corpus_docs(corpus)]
    kinds = [x["kind"] for x in corpus_docs(corpus)]
    cal_o = Path(cal) if cal else None
    srcs = {x: (x, o / "arms" / x) for x in PARTS[part]}
    if part in ("cand", "mt"):
        try:
            cd = json.loads((cal_o / "decision.json").read_text())
        except (OSError, ValueError, TypeError):
            cd = {}
        if cd.get("verdict") != "CALIBRATED":
            notdec.append(f"the calibration ({cal_o}) is not CALIBRATED ({cd.get('verdict', 'no decision')})")
        elif part == "cand" and cd.get("rules_sha") != res["rules_sha"]:
            notdec.append(f"the calibration ran under other rules ({cd.get('rules_sha')} vs {res['rules_sha']})")
        res["cal_rules_sha"] = cd.get("rules_sha")
        for x in PARTS["cal"]:
            if x not in srcs:
                srcs[x] = (x, cal_o / "arms" / x if cal_o else Path("/nonexistent/arms") / x)
    rows, nd = gather(srcs, corpus)
    notdec += nd
    if part in ("cand", "mt") and rows.get("ANCHOR") and rows.get("REF"):
        diff = anchor_diff(rows["ANCHOR"], rows["REF"])
        res["anchor"] = "byte-identical" if not diff else f"differs on documents {diff}"
        if diff:
            notdec.append(f"the ANCHOR's rows differ from the calibration's REF on documents {diff}: the reference does not reproduce "
                          "across gaps (run the calibration and the candidate in one gap)")
    mt_acted(rows, docs, res, notdec)
    judged = JUDGED[part]
    if all(len(rows.get(x, {})) == len(docs) for x in ("REF", "ST", "B") + judged):
        res.update(evaluate(rows, docs, kinds, judged, reps, dreps, fork=part == "cand"))
    elif not notdec:
        notdec.append("an arm's rows are incomplete")
    if part == "cal":
        v, l1 = cal_verdict(res, notdec)
    elif part == "cand":
        v, l1 = cand_verdict(res, notdec)
    else:
        cv, cl1 = cal_verdict(res, [])
        res["calibration"] = cv if not notdec else None
        v = "MT MEASURED" if not notdec else "NOT DECIDED"
        ma = res.get("mt_acted", {})
        l1 = (f"NLL GATE MT POINT: MEASURED (the ANCHOR byte-identical; MT acted: {ma.get('positions_differ')} of {ma.get('positions')} "
              f"positions differ from B's) - the calibration with it under these rules: " + cl1.replace("NLL GATE CALIBRATION: ", "")
              if not notdec else "NLL GATE MT POINT: NOT DECIDED (" + "; ".join(notdec)[:400] + ")")
    res["verdict"], res["not_decided"] = v, notdec
    lines = [l1] + body_lines(res, judged, part) + ["NOTHING SWITCHES: every verdict is a proposal to Karl"]
    (o / "verdict.txt").write_text("\n".join(lines) + "\n")
    det = [f"part {part}; rules {res['rules_sha']}; verdict {v}"] + [f"NOT DECIDED: {x}" for x in notdec] + detail_lines(res)
    (o / "decision.txt").write_text("\n".join(lines + [""] + det) + "\n")
    (o / "decision.json").write_text(json.dumps(res, indent=1, default=float))
    (o / "result-line.txt").write_text(l1[:300] + "\n")
    return res


def cmd_decide(a):
    r = decide(a.outdir, a.part, a.cal)
    if not a.quiet:
        print((Path(a.outdir) / "verdict.txt").read_text())
    print("decision:", r["verdict"])
    return 0


# ================================================================================================ redecide (the desk)
def snapshot(dirs):
    """every file under the folders: (size, mtime_ns) - the redecide's proof that it wrote nothing into them"""
    out = {}
    for d in dirs:
        if Path(d).is_dir():
            for p in sorted(Path(d).rglob("*")):
                if p.is_file():
                    st = p.stat()
                    out[str(p)] = (st.st_size, st.st_mtime_ns)
    return out


def redecide(cal, cand, mt, out, corpus=None, reps=BOOT, dreps=DBOOT):
    """cal + cand + mt re-judged from their stored arms under these rules; writes only OUT (and OUT's .json). -> (res, rc)"""
    cal, cand, mt, out = Path(cal), Path(cand), Path(mt), Path(out)
    for d in (cal, cand, mt):
        if out.resolve().is_relative_to(d.resolve()):
            print(f"REDECIDE REFUSED: the output {out} is inside the stored folder {d} (it never writes there)")
            return None, 2
    before = snapshot([cal, cand, mt])
    docs = [x["n"] for x in corpus_docs(corpus)]
    kinds = [x["kind"] for x in corpus_docs(corpus)]
    mt_src = cal / "arms" / "MT" if (cal / "arms" / "MT").is_dir() else mt / "arms" / "MT"
    cs = {x: (x, cal / "arms" / x) for x in ("REF", "ST", "B", "POS", "NEG")}
    cs["MT"] = ("MT", mt_src)
    if mt_src.parent.parent == mt and mt_src.is_dir():
        cs["ANCHOR (mt)"] = ("ANCHOR", mt / "arms" / "ANCHOR")
    rows, nd_cal = gather(cs, corpus)
    r2, nd_cand = gather({"ANCHOR (cand)": ("ANCHOR", cand / "arms" / "ANCHOR"), "CAND": ("CAND", cand / "arms" / "CAND"),
                          "P2": ("P2", cand / "arms" / "P2")}, corpus)
    rows.update(r2)
    res = {"mode": "redecide", "written": time.strftime("%F %T"), "rules_sha": sha(Path(__file__).resolve()),
           "sources": {}, "mt_from": str(mt_src)}
    for k, d in (("cal", cal), ("cand", cand), ("mt", mt)):
        try:
            sd = json.loads((d / "decision.json").read_text())
        except (OSError, ValueError):
            sd = {}
        res["sources"][k] = {"folder": str(d), "present": d.is_dir(), "rules_txt": sha(d / "rules.txt") if (d / "rules.txt").exists() else None,
                             "verdict_then": sd.get("verdict")}
    for lab, nd in (("ANCHOR (mt)", nd_cal), ("ANCHOR (cand)", nd_cand)):
        if rows.get(lab) and rows.get("REF"):
            diff = anchor_diff(rows[lab], rows["REF"])
            res[lab] = "byte-identical" if not diff else f"differs on documents {diff}"
            if diff:
                nd.append(f"{lab}'s rows differ from cal's REF on documents {diff}: the reference does not reproduce across gaps")
    mt_acted(rows, docs, res, nd_cal)
    allj = ("POS", "NEG", "CAND", "P2")
    ev = {x: rows[x] for x in rows if not x.startswith("ANCHOR")}
    if all(len(ev.get(x, {})) == len(docs) for x in ("REF", "ST", "B", "POS", "NEG")):
        res.update(evaluate(ev, docs, kinds, tuple(x for x in allj if len(ev.get(x, {})) == len(docs)), reps, dreps, fork=True))
    elif not nd_cal:
        nd_cal.append("an arm's rows are incomplete")
    cv, cl1 = cal_verdict(res, nd_cal)
    if cv != "CALIBRATED":
        nd_cand = nd_cand + [f"the calibration under these rules is {cv}"]
    res["anchor"] = res.get("ANCHOR (cand)")
    kv, kl1 = cand_verdict(res, nd_cand)
    res["calibration"], res["candidate"] = {"verdict": cv, "not_decided": nd_cal}, {"verdict": kv, "not_decided": nd_cand}
    after = snapshot([cal, cand, mt])
    same = before == after
    src = "; ".join(f"{k} {v['folder']}" + (f" (rules.txt {v['rules_txt']}, its verdict then: {v['verdict_then']})" if v["present"] else " (MISSING)")
                    for k, v in res["sources"].items())
    lines = [f"NLL GATE REDECIDE (the desk, {res['written']}): the stored arms re-judged under gatenll_rules.py {res['rules_sha']} (Karl 11-21: "
             "the KL condition; STRATA_IQ_MT_MIN=1 as a second calibration point); no gap, no GPU",
             f"SOURCES: {src}; MT from {mt_src}" + ("" if mt_src.is_dir() else " (MISSING)"),
             "== THE CALIBRATION (REF ST B MT POS NEG)", cl1] + body_lines(res, ("POS", "NEG"), "cal") + [
             "== THE CANDIDATE (ANCHOR CAND P2; the calibration above)", kl1] + body_lines(res, ("CAND", "P2"), "cand") + [
             "NOTHING SWITCHES: every verdict is a proposal to Karl",
             (f"CHECK: the stored folders untouched - {len(after)} files, each one's size and mtime the same before and after" if same else
              "CHECK FAILED: a stored folder CHANGED during the redecide: " + ", ".join(sorted(set(before) ^ set(after)) or
                                                                                    [k for k in before if before[k] != after.get(k)])[:300])]
    lines += [""] + [f"NOT DECIDED (calibration): {x}" for x in nd_cal] + [f"NOT DECIDED (candidate): {x}" for x in nd_cand] + detail_lines(res)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text("\n".join(lines) + "\n")
    res["untouched"] = same
    out.with_suffix(".json").write_text(json.dumps(res, indent=1, default=float))
    return res, 0 if same else 1


def cmd_redecide(a):
    out = a.out or str(RESULTS / f"gate-nll-redecide-{dt.date.today():%m%d}.txt")
    res, rc = redecide(a.cal, a.cand, a.mt, out)
    if res is not None:
        print(Path(out).read_text())
        import resource
        print(f"redecide: wrote {out} (+ .json); calibration {res['calibration']['verdict']}, candidate {res['candidate']['verdict']}; "
              f"peak RSS {resource.getrusage(resource.RUSAGE_SELF).ru_maxrss // 1024} MiB")
    return rc


# ================================================================================================ the mock engine (selftest, mock)
MOCK_ENGINE = r'''#!/home/USER/ai-speed-testing/strata-compare/.venv/bin/python -IB
# the NLL gate's mock engine (selftest and --mock only): the --serve stdin protocol, STRATA_LOGPOS rows in the engine's format.
# NLL per row = a fixed function of (document, position, token) + MOCK_SHIFT (per arm env) + doc-level noise from the arm's env;
# STRATA_ROUTE_TAIL_SKIP > 0 adds MOCK_TAIL_LOSS and prints the engine's tail-skip line; MOCK_DIE_DOC=k ends inside document k.
import math, os, sys, random, hashlib
env = os.environ
out = open(env["STRATA_LOGPOS"], "a")
K = int(env.get("STRATA_LOGPOS_TOPK", "0"))
arm = env.get("STRATA_GR_FORK", "") + env.get("STRATA_GR_V3", "") + env.get("STRATA_ROUTE_TAIL_SKIP", "") + env.get("STRATA_SPEC_EXACT", "") + env.get("CUDA_MODULE_LOADING", "") + env.get("STRATA_IQ_MT_MIN", "")
shift = float(env.get("MOCK_SHIFT", "0"))
tail = int(env.get("STRATA_ROUTE_TAIL_SKIP", "0") or 0)
if tail > 0:
    shift += float(env.get("MOCK_TAIL_LOSS", "0.4"))
import time
time.sleep(float(env.get("MOCK_READY_S", "1.0")))   # (the real engine loads ~12 s before READY: the env watch sees it start)
print("READY 4912 stop hold holdb", flush=True)
docn, skipped = 0, 0
for line in sys.stdin:
    if line.startswith("QUIT"):
        break
    if not line.startswith("GEN "):
        continue
    docn += 1
    ids = [int(x) for x in line.split()[2].split(",")]
    kf = env.get("MOCK_KERR_FILE")
    if kf and env.get("MOCK_KERR_DOC") == str(docn) and not os.path.exists(kf):
        open(kf, "w").write("Xid 79 (mock): inside a document\n")
        import time
        time.sleep(120)
    if env.get("MOCK_DIE_DOC") == str(docn):
        sys.exit(3)
    seed = int(hashlib.sha256((arm + "|" + str(ids[0]) + "|" + str(len(ids))).encode()).hexdigest()[:8], 16)
    rng = random.Random(seed)
    dshift = rng.gauss(0, float(env.get("MOCK_DOC_SD", "0.02")))
    if env.get("MOCK_OUTLIER_DOC") == str(docn):
        dshift += float(env.get("MOCK_OUTLIER", "1.0"))
    for t in range(len(ids) - 1):
        tg = ids[t + 1]
        base = 0.2 + ((tg * 31 + t * 7) % 97) / 30.0
        nll = max(1e-6, base + shift + dshift + rng.gauss(0, 0.05))
        lp = -nll
        am = tg if nll < 1.0 else (tg + 1) % 248320
        lam = lp if am == tg else -0.5
        tops = [f"{am}:{lam:.6f}"] + ([f"{tg}:{lp:.6f}"] if am != tg else []) + [f"{(tg + 2 + j) % 248320}:{-3.0 - j * 0.1:.6f}" for j in range(max(0, K - 2))]
        out.write(f"{t}\t{tg}\t{lp:.9f}\t{am}\t{lam:.9f}\t{int(am == tg)}\t-20.0\t{lp:.9f}\t" + "\t".join(tops[:min(K, 4)]) + "\n")
    out.flush()
    if tail > 0:
        skipped += 10 * len(ids)
        print(f"strata serve: route tail skip: {skipped} missed experts skipped ({skipped} entries) since the start", file=sys.stderr, flush=True)
    print(f"strata serve: prompt {len(ids)} tokens = 0 reused + {len(ids)} read in 10 ms (100.0 tok/s), 1 generated", file=sys.stderr, flush=True)
    print("DONE 1 mock", flush=True)
'''


# ================================================================================================ selftest
def selftest(scratch):
    root = Path(scratch)
    root.mkdir(parents=True, exist_ok=True)
    fails, n = [], [0]

    def check(name, ok, detail=""):
        n[0] += 1
        print(("ok   " if ok else "FAIL ") + name + ("" if ok else f"  [{str(detail)[:300]}]"), flush=True)
        if not ok:
            fails.append(name)

    def quiet(fn, ns):
        import contextlib, io
        with contextlib.redirect_stdout(io.StringIO()):
            return fn(ns)
    # 1 the window: gate 2B's rule, imported (2B's own cases)
    wst = root / "ww.json"
    wst.write_text("[]")
    cases = [("2026-11-20 09:00", 105, True), ("2026-11-20 16:20", 105, False), ("2026-11-21 10:00", 105, False),
             ("2026-11-20 06:30", 30, False), ("2026-11-20 16:15", 105, True), ("2026-11-20 16:25", 95, True)]
    rw = [window_ok(m, dt.datetime.strptime(t_, "%Y-%m-%d %H:%M"), {"WORKWIN_NOW": t_, "WORKWIN_STATE": str(wst)})[0] for t_, m, _ in cases]
    check("window = 2B's window_ok via its rules file: Fri 09:00 +105 ok; 16:20 +105 no; Sat no; 06:30 no; 16:15 +105 ok; 16:25 +95 ok",
          rw == [x for _, _, x in cases] and window_ok.__doc__.startswith("gate 2B's") and
          load("gate0216s2b_rules", R2B).window_ok.__module__ == "gate0216s2b_rules", rw)
    # 2 the real corpus checks out; a changed byte does not
    MC = load("make_corpus", MKC)
    check("corpus: the frozen corpus passes make_corpus.py's check (24 documents, 4 kinds, ids = the tokenizer's)", MC.problems(CORPUS) == [])
    import shutil
    cc = root / "corpus-bad"
    shutil.rmtree(cc, ignore_errors=True)
    shutil.copytree(CORPUS, cc)
    f0 = sorted((cc / "docs").glob("*.txt"))[0]
    f0.write_text(f0.read_text().replace("e", "E", 1))
    pb = MC.problems(cc)
    check("corpus: one changed character in a frozen document -> named (sha256 and ids)", any("sha256" in x for x in pb) and any("ids" in x for x in pb), pb)
    # 3 the configs: the recipes from the real source configs; a tampered arm fails
    cf = root / "cfg"
    shutil.rmtree(cf, ignore_errors=True)
    ns = argparse.Namespace(outdir=str(cf), log_dir=str(root / "logs"), no_sha=True, mock_exe=None, gate=None, gates=None)
    rc = quiet(cmd_mkcfg, ns)
    c = {x: json.loads((cf / f"{x}.json").read_text()) for x in ARMS}
    check("mkcfg: 9 arms from the real configs, the check passes; ST = stock exe without our five; CAND / POS / NEG = P2 + one key",
          rc == 0 and c["ST"]["exe"] == str(E_ST) and not any(k in c["ST"]["env"] for k in OURS) and c["CAND"]["env"]["STRATA_GR_FORK"] == "1"
          and c["P2"]["env"]["STRATA_GR_FORK"] == "0" and c["NEG"]["env"]["STRATA_ROUTE_TAIL_SKIP"] == "4" and c["REF"]["exe"] == str(E_REF)
          and c["B"]["exe"] == str(E_B), rc)
    check("mkcfg: MT = B (the daily's exe, args, env) + STRATA_IQ_MT_MIN=1 and nothing else; B does not set the key",
          c["MT"]["exe"] == c["B"]["exe"] == str(E_B) and c["MT"]["args"] == c["B"]["args"] and "STRATA_IQ_MT_MIN" not in c["B"]["env"]
          and {k: v for k, v in c["MT"]["env"].items() if k != "STRATA_IQ_MT_MIN"} == c["B"]["env"] and c["MT"]["env"]["STRATA_IQ_MT_MIN"] == "1")
    check("mkcfg: the fixed form on every arm (5080 alone, --expert-cache 1, --spec 7, no --expert-cache-device1 / --vision / chat cache)",
          all(last_val(c[x]["args"], "--expert-cache") == "1" and last_val(c[x]["args"], "--spec") == "7" and "--vision" not in c[x]["args"]
              and "--expert-cache-device1" not in c[x]["args"] and "--chat-cache" not in c[x]["args"]
              and c[x]["env"]["CUDA_VISIBLE_DEVICES"] == CARD5080 for x in ARMS))
    t = dict(c["CAND"])
    t["env"] = dict(t["env"], STRATA_GR_V3="0")
    (cf / "CAND.json").write_text(json.dumps(t))
    pb = cfg_problems(cf, True)
    check("mkcfg check: CAND with a second key changed -> CONFIG CHECK FAILED (not its recipe; differs from P2 in two keys)",
          any("CAND.json is not its recipe" in x for x in pb) and any("CAND differs from P2" in x for x in pb), pb)
    (cf / "CAND.json").write_text(json.dumps(c["CAND"]))
    t = dict(c["MT"])
    t["env"] = dict(t["env"], STRATA_IQ_MT_MIN="2")
    (cf / "MT.json").write_text(json.dumps(t))
    pb = cfg_problems(cf, True)
    check("mkcfg check: MT with STRATA_IQ_MT_MIN=2 -> CONFIG CHECK FAILED (not its recipe; MT differs from B wrongly), nothing else",
          any("MT.json is not its recipe" in x for x in pb) and any("MT differs from B" in x for x in pb) and len(pb) == 2, pb)
    # 4 the runner and armcheck on the mock engine (a 3-document mini corpus)
    me = root / "mock_engine.py"
    me.write_text(MOCK_ENGINE)
    me.chmod(0o755)
    mini = root / "mini"
    (mini).mkdir(exist_ok=True)
    rng = np.random.default_rng(7)
    mdocs = [{"n": i, "id": f"m{i}", "kind": ["code", "agent", "prose", "research"][(i - 1) % 4],
              "ids": [int(x) for x in rng.integers(0, 248000, size=300 + 40 * i)]} for i in (1, 7, 13, 19)]
    (mini / "ids.json").write_text(json.dumps({"docs": mdocs}))
    mcfg = dict(c["REF"], exe=str(me))
    (root / "mref.json").write_text(json.dumps(mcfg))
    ra = root / "arm-mref"
    rc = quiet(cmd_run, argparse.Namespace(config=str(root / "mref.json"), outdir=str(ra), docs="all", corpus=str(mini)))
    rows, bad = read_arm(ra, mini)
    check("runner: the mock engine reads 4 documents, n-1 rows each at 0..n-2 naming the next token, done", rc == 0 and not bad and len(rows) == 4, (rc, bad))
    ga = root / "g-arm.txt"
    rc = quiet(cmd_armcheck, argparse.Namespace(armdir=str(ra), config=str(root / "mref.json"), arm="REF", docs="all", corpus=str(mini),
                                                gate="arm_REF", gates=str(ga)))
    check("armcheck: REF counted (0 reused, no tail-skip line)", rc == 0 and read_gates(ga)["arm_REF"][0] == "PASS", read_gates(ga))
    rc = quiet(cmd_armcheck, argparse.Namespace(armdir=str(ra), config=str(root / "mref.json"), arm="NEG", docs="all", corpus=str(mini),
                                                gate="arm_NEG", gates=str(ga)))
    check("armcheck: the same rows as NEG -> NOT COUNTED (no tail-skip line, the config's skip is 0)", rc == 1 and "did not act" in read_gates(ga)["arm_NEG"][1])
    os.environ["MOCK_DIE_DOC"] = "3"
    rd = root / "arm-die"
    rc = quiet(cmd_run, argparse.Namespace(config=str(root / "mref.json"), outdir=str(rd), docs="all", corpus=str(mini)))
    os.environ.pop("MOCK_DIE_DOC")
    rows, bad = read_arm(rd, mini)
    check("runner: an engine ending inside document 3 -> rc 2, the arm incomplete (not done, documents named)",
          rc == 2 and any("did not finish" in x for x in bad) and any("not read" in x for x in bad), (rc, bad))
    (ra / "stderr.txt").write_text((ra / "stderr.txt").read_text().replace("= 0 reused", "= 5 reused", 1))
    rc = quiet(cmd_armcheck, argparse.Namespace(armdir=str(ra), config=str(root / "mref.json"), arm="REF", docs="all", corpus=str(mini),
                                                gate="arm_REF2", gates=str(ga)))
    check("armcheck: a request that reused cached tokens -> NOT COUNTED", rc == 1 and "reused" in read_gates(ga)["arm_REF2"][1])
    # 5 the engine check (envwatch's rule) on synthetic /proc readings
    envok = dict(c["NEG"]["env"], STRATA_LOGPOS="/x/score.tsv", STRATA_LOGPOS_TOPK="64")
    argv = [c["NEG"]["exe"], "--serve"] + c["NEG"]["args"]
    b0 = engine_problems(envok, argv, c["NEG"], "NEG")
    b1 = engine_problems(dict(envok, STRATA_ROUTE_TAIL_SKIP="0"), argv, c["NEG"], "NEG")
    b2 = engine_problems({k: v for k, v in envok.items() if k != "STRATA_LOGPOS"}, argv, c["NEG"], "NEG")
    b3 = engine_problems(dict(envok, STRATA_GR_FORK="1"), argv, c["NEG"], "NEG")
    b4 = engine_problems(envok, argv[:-2] + ["--spec", "2"], c["NEG"], "NEG")
    check("envwatch rule: NEG as configured -> ok; tail skip 0 / no STRATA_LOGPOS / the fork on / --spec 2 -> mismatch",
          not b0 and b1 and b2 and b3 and b4, (b0, b1, b2, b3, b4))
    # 6 the statistics on synthetic per-document data: 24 documents, 4 kinds x 6
    syn = root / "syn"
    shutil.rmtree(syn, ignore_errors=True)
    syn.mkdir()
    sdocs = [{"n": i, "id": f"s{i}", "kind": ["code", "agent", "prose", "research"][(i - 1) // 6],
              "ids": [int(x) for x in np.random.default_rng(i).integers(0, 248000, size=1200)]} for i in range(1, 25)]
    (syn / "ids.json").write_text(json.dumps({"docs": sdocs}))

    def write_arm(o_, arm, shift=0.0, doc_sd=0.03, outlier=None, seed=0, docs_=None, same_as=None, alt=-4.0, tok_sd=0.05):
        """alt: the second listed token's log-probability (REF's -4.0): moves the distribution, not the next token's NLL. The
        per-token noise: a part shared by every arm (sd 0.3, seeded by the document: the same model) + the arm's own (tok_sd)"""
        d_ = o_ / "arms" / arm
        d_.mkdir(parents=True, exist_ok=True)
        if same_as is not None:
            for f_ in ("score.tsv", "index.json"):
                (d_ / f_).write_bytes((same_as / f_).read_bytes())
            return
        r_ = np.random.default_rng(1000 * seed + 17)
        lines_, reqs = [], []
        for dd in sdocs if docs_ is None else [x for x in sdocs if x["n"] in docs_]:
            ds_ = r_.normal(0, doc_sd) + (outlier[1] if outlier and outlier[0] == dd["n"] else 0.0)
            common = np.random.default_rng(500000 + dd["n"]).normal(0, 0.3, size=len(dd["ids"]) - 1)
            first = len(lines_)
            for t_ in range(len(dd["ids"]) - 1):
                tg = dd["ids"][t_ + 1]
                base = 0.3 + ((tg * 31 + t_ * 7) % 97) / 30.0
                nl = max(1e-6, base + shift + ds_ + common[t_] + r_.normal(0, tok_sd))
                lines_.append(f"{t_}\t{tg}\t{-nl:.9f}\t{tg}\t{-nl:.9f}\t1\t-20.0\t{-nl:.9f}\t{tg}:{-nl:.6f}\t{tg + 1}:{alt}")
            reqs.append({"n": dd["n"], "id": dd["id"], "kind": dd["kind"], "tokens": len(dd["ids"]), "first_line": first, "end_line": len(lines_)})
        (d_ / "score.tsv").write_text("\n".join(lines_) + "\n")
        (d_ / "index.json").write_text(json.dumps({"done": True, "problems": [], "requests": reqs}))

    def gates_ok(o_, arms_):
        with open(o_ / "gates.txt", "w") as f_:
            for x in arms_:
                f_.write(f"env_{x} PASS ok [t]\narm_{x} PASS ok [t]\n")
        (o_ / "rules.txt").write_text("rules")

    def cal_dir(name, pos=0.0, neg=0.4, st=-0.04, b=0.0, pos_out=None, mt=0.0, pos_alt=-4.0, neg_alt=-4.0, with_mt=True, mt_same=False):
        o_ = syn / name
        shutil.rmtree(o_, ignore_errors=True)
        write_arm(o_, "REF", 0.0, seed=1)
        write_arm(o_, "ST", st, seed=2)
        write_arm(o_, "B", b, seed=3)
        if with_mt:
            write_arm(o_, "MT", mt, seed=8, same_as=(o_ / "arms" / "B") if mt_same else None)
        write_arm(o_, "POS", pos, seed=4, outlier=pos_out, alt=pos_alt)
        write_arm(o_, "NEG", neg, seed=5, alt=neg_alt)
        gates_ok(o_, [x for x in PARTS["cal"] if with_mt or x != "MT"])
        return o_
    R, DR = 1500, 300
    o1 = cal_dir("cal-ok")
    r1 = decide(o1, "cal", corpus=syn, reps=R, dreps=DR)
    check("statistics: a build inside the band (POS +0.00) PASSES; a shifted build (NEG +0.40) FAILS -> CALIBRATED",
          r1["verdict"] == "CALIBRATED" and r1["judge"]["POS"]["verdict"] == "PASS" and r1["judge"]["NEG"]["aggregate"] == "FAIL", r1["verdict"])
    check("statistics: the NLL band = max(|d_ST|, |d_B|, |d_MT|) and d token-weighted (recomputed by hand)",
          abs(r1["judge"]["POS"]["band"] - max(abs(r1["d"]["ST"]), abs(r1["d"]["B"]), abs(r1["d"]["MT"]))) < 1e-12
          and abs(r1["d"]["ST"] + 0.04) < 0.03 and set(r1["judge"]["POS"]["band_from"]) == {"ST", "B", "MT"}, r1["d"])
    check("KL condition: the KL band = KL_TOL x max(KL_ST, KL_MT) (by hand); POS PASSES it, NEG (+0.40) FAILS it; line 1 names both rules",
          abs(r1["judge"]["POS"]["klc"]["band"] - KL_TOL * max(r1["kl"]["ST"], r1["kl"]["MT"])) < 1e-12 and r1["judge"]["POS"]["klc"]["verdict"] == "PASS"
          and r1["judge"]["NEG"]["klc"]["verdict"] == "FAIL" and "the KL condition" in (o1 / "verdict.txt").read_text().splitlines()[0]
          and "the NLL rule through the aggregate" in (o1 / "verdict.txt").read_text().splitlines()[0],
          (r1["kl"], r1["judge"]["NEG"]["klc"]))
    r2 = decide(cal_dir("cal-shift", pos=0.15), "cal", corpus=syn, reps=R, dreps=DR)
    check("statistics: POS shifted +0.15 (past a ~0.04 band) -> aggregate FAIL -> NOT CALIBRATED - TOO TIGHT",
          r2["verdict"] == "NOT CALIBRATED - TOO TIGHT" and r2["judge"]["POS"]["aggregate"] == "FAIL", (r2["verdict"], r2["judge"]["POS"]["delta_q05"]))
    r3 = decide(cal_dir("cal-outlier", pos_out=(9, 0.8)), "cal", corpus=syn, reps=R, dreps=DR)
    check("statistics: one outlier document (+0.8 on document 9) -> aggregate PASS but document 9 stands out -> FAIL",
          r3["judge"]["POS"]["aggregate"] == "PASS" and [q["n"] for q in r3["judge"]["POS"]["docs_out"]] == [9]
          and r3["verdict"] == "NOT CALIBRATED - TOO TIGHT", (r3["judge"]["POS"]["aggregate"], r3["judge"]["POS"]["docs_out"]))
    r4 = decide(cal_dir("cal-blind", neg=0.0), "cal", corpus=syn, reps=R, dreps=DR)
    check("statistics: NEG not shifted -> it passes both -> NOT DECIDED - BLIND (the NLL rule and the KL condition named)",
          r4["verdict"] == "NOT DECIDED - BLIND" and "passes the NLL rule and the KL condition" in (syn / "cal-blind" / "verdict.txt").read_text(), r4["verdict"])
    r5 = decide(cal_dir("cal-lower", pos=-0.3), "cal", corpus=syn, reps=R, dreps=DR)
    check("statistics: a LOWER NLL than REF (POS -0.30) never fails the NLL rule", r5["judge"]["POS"]["nll_verdict"] == "PASS", r5["judge"]["POS"])
    r1b = decide(o1, "cal", corpus=syn, reps=R, dreps=DR)
    check("statistics: the bootstrap is seeded (the same decision twice)", r1b["judge"] == r1["judge"])
    o6 = cal_dir("cal-missing")
    shutil.rmtree(o6 / "arms" / "B")
    (o6 / "gates.txt").write_text((o6 / "gates.txt").read_text() + "foreign_NEG FAIL seen [t]\n")
    r6 = decide(o6, "cal", corpus=syn, reps=R, dreps=DR)
    check("decide: B missing and a foreign GPU user during NEG -> NOT DECIDED, both named",
          r6["verdict"] == "NOT DECIDED" and any("B missing" in x or "B does not count" in x for x in r6["not_decided"])
          and any("foreign_NEG" in x for x in r6["not_decided"]), r6["not_decided"])
    o7 = cal_dir("cal-kstop")
    (o7 / "gates.txt").write_text((o7 / "gates.txt").read_text() + "kstop INFO a kernel-error marker seen during POS [t]\n")
    check("decide: a kernel-error stop -> NOT DECIDED (stopped)", decide(o7, "cal", corpus=syn, reps=R, dreps=DR)["verdict"] == "NOT DECIDED")
    # 6b the KL condition itself, on synthetic per-document KL sums (Karl 11-21)
    cnt_ = np.full(24, 1000)
    kinds_ = [x["kind"] for x in sdocs]
    rk = np.random.default_rng(42)
    Ks = {"ST": 1000 * 0.013 * (1 + 0.25 * rk.standard_normal(24)), "MT": 1000 * 0.010 * (1 + 0.25 * rk.standard_normal(24))}
    Ks["IN"] = 1000 * 0.012 * (1 + 0.25 * rk.standard_normal(24))
    Ks["UP"] = 1000 * 0.030 * (1 + 0.25 * rk.standard_normal(24))
    Ks["NEGL"] = 1000 * 0.150 * (1 + 0.25 * rk.standard_normal(24))
    kc = {x: kl_condition(Ks, cnt_, kinds_, x, reps=R) for x in ("IN", "UP", "NEGL", "ST", "MT")}
    draw_ = boot_draws(kinds_, R)
    n_ = cnt_[draw_].sum(axis=1)
    hand = np.quantile(Ks["UP"][draw_].sum(axis=1) / n_ - KL_TOL * np.maximum(Ks["ST"][draw_].sum(axis=1) / n_, Ks["MT"][draw_].sum(axis=1) / n_), 0.05)
    check("KL condition (synthetic): inside the band (0.012 v max(0.013, 0.010)) PASS; shifted above (0.030) FAIL; NEG-like (0.150) FAIL; "
          "the calibration points themselves PASS", [kc[x]["verdict"] for x in ("IN", "UP", "NEGL", "ST", "MT")] == ["PASS", "FAIL", "FAIL", "PASS", "PASS"],
          {x: (round(v["kl"], 4), round(v["excess_q05"], 4)) for x, v in kc.items()})
    check("KL condition (synthetic): the band recomputed per replicate as KL_TOL x the max of ST* and MT* (the 5th percentile by hand), the NLL "
          "rule's draws", abs(kc["UP"]["excess_q05"] - hand) < 1e-12 and abs(kc["UP"]["band"] - KL_TOL * max(Ks["ST"].sum(), Ks["MT"].sum()) / 24000) < 1e-12,
          (kc["UP"]["excess_q05"], hand))
    check("KL condition (Karl 11-23): the band = 1.10 x the larger point; NEG-like's ratio to the band reported (well above 1.5x)",
          KL_TOL == 1.10 and NEG_FLAG_RATIO == 1.5 and kc["NEGL"]["ratio_to_band"] is not None and kc["NEGL"]["ratio_to_band"] > NEG_FLAG_RATIO,
          kc["NEGL"].get("ratio_to_band"))
    check("the NEG flag (Karl 11-23): 10.34x -> the ratio, no FLAG; 1.2x and 0.9x -> the ratio AND the FLAG; none -> nothing",
          neg_ratio_text(10.34) == "; NEG's ratio to the band 10.34x" and "FLAG: a lossy control within 1.5x" in neg_ratio_text(1.2)
          and "1.20x" in neg_ratio_text(1.2) and "FLAG" in neg_ratio_text(0.9) and neg_ratio_text(None) == "" and "FLAG" not in neg_ratio_text(1.5),
          (neg_ratio_text(1.2), neg_ratio_text(0.9)))
    Ks1 = {k: v for k, v in Ks.items() if k != "MT"}
    check("KL condition (synthetic): MT missing -> the band from ST alone, MT named as missing",
          kl_condition(Ks1, cnt_, kinds_, "IN", reps=R)["band_missing"] == ["MT"] and
          abs(kl_condition(Ks1, cnt_, kinds_, "IN", reps=R)["band"] - KL_TOL * Ks["ST"].sum() / 24000) < 1e-12)
    r8 = decide(cal_dir("cal-poskl", pos_alt=-2.0), "cal", corpus=syn, reps=R, dreps=DR)
    check("decide: POS inside the NLL band but its distribution moved (KL above the band) -> NOT CALIBRATED - TOO TIGHT (the KL condition)",
          r8["verdict"] == "NOT CALIBRATED - TOO TIGHT" and r8["judge"]["POS"]["nll_verdict"] == "PASS" and r8["judge"]["POS"]["klc"]["verdict"] == "FAIL"
          and "fails the KL condition" in (syn / "cal-poskl" / "verdict.txt").read_text().splitlines()[0], (r8["verdict"], r8["judge"]["POS"]["klc"]))
    r9 = decide(cal_dir("cal-neglike", neg=-0.05, neg_alt=-2.0), "cal", corpus=syn, reps=R, dreps=DR)
    check("decide: NEG-like (a LOWER NLL, the distribution moved): the KL condition FAILS it, the NLL rule passes it -> NOT DECIDED - BLIND "
          "(the NLL rule), the KL condition named as what caught it", r9["verdict"] == "NOT DECIDED - BLIND" and r9["judge"]["NEG"]["klc"]["verdict"] == "FAIL"
          and "passes the NLL rule; it fails only the KL condition" in (syn / "cal-neglike" / "verdict.txt").read_text().splitlines()[0], r9["verdict"])
    r10 = decide(cal_dir("cal-nomt", with_mt=False), "cal", corpus=syn, reps=R, dreps=DR)
    vt10 = (syn / "cal-nomt" / "verdict.txt").read_text().splitlines()
    check("decide: MT missing -> NOT DECIDED (MT missing); the KL lines still computed, the bands PROVISIONAL from ST / B and ST alone",
          r10["verdict"] == "NOT DECIDED" and any(x.startswith("MT missing") for x in r10["not_decided"]) and "PROVISIONAL: MT missing" in vt10[1]
          and vt10[3].startswith("KL CONDITION") and "NEG FAIL" in vt10[3], vt10[:4])
    r11 = decide(cal_dir("cal-mtsame", mt_same=True), "cal", corpus=syn, reps=R, dreps=DR)
    check("decide: MT's rows = B's byte for byte -> NOT DECIDED (MT did not act)", r11["verdict"] == "NOT DECIDED"
          and any("MT did not act" in x for x in r11["not_decided"]) and r11["mt_acted"]["positions_differ"] == 0, r11["not_decided"])
    check("decide: MT acted in cal-ok (its rows differ from B's), shown on line 5", r1["mt_acted"]["positions_differ"] > 0
          and "MT's rows differ from B's" in (o1 / "verdict.txt").read_text().splitlines()[4], r1.get("mt_acted"))
    # 7 the candidate part against the calibrated rows
    (o1 / "rules.txt").write_text("rules")

    def cand_dir(name, cand=0.0, anchor_same=True, cal=o1, cand_alt=-4.0):
        o_ = syn / name
        shutil.rmtree(o_, ignore_errors=True)
        if anchor_same:
            write_arm(o_, "ANCHOR", same_as=cal / "arms" / "REF")
        else:
            write_arm(o_, "ANCHOR", 0.001, seed=9)
        write_arm(o_, "CAND", cand, seed=6, alt=cand_alt)
        write_arm(o_, "P2", 0.0, seed=7)
        gates_ok(o_, PARTS["cand"])
        return o_
    rc1 = decide(cand_dir("cand-ok"), "cand", cal=o1, corpus=syn, reps=R, dreps=DR)
    check("cand: CAND inside the bands, the ANCHOR byte-identical -> CAND PASS (the fork's own effect reported, NLL and KL)",
          rc1["verdict"] == "CAND PASS" and rc1["anchor"] == "byte-identical" and "fork_effect" in rc1 and "fork_kl" in rc1,
          (rc1["verdict"], rc1["not_decided"]))
    rc2 = decide(cand_dir("cand-bad", cand=0.25), "cand", cal=o1, corpus=syn, reps=R, dreps=DR)
    check("cand: CAND +0.25 -> CAND FAIL (the aggregate)", rc2["verdict"] == "CAND FAIL" and rc2["judge"]["CAND"]["aggregate"] == "FAIL", rc2["verdict"])
    rc2k = decide(cand_dir("cand-kl", cand_alt=-2.0), "cand", cal=o1, corpus=syn, reps=R, dreps=DR)
    check("cand: CAND inside the NLL band, its distribution moved -> CAND FAIL (the KL condition, named)", rc2k["verdict"] == "CAND FAIL"
          and rc2k["judge"]["CAND"]["nll_verdict"] == "PASS" and "the KL condition" in (syn / "cand-kl" / "verdict.txt").read_text().splitlines()[0],
          rc2k["verdict"])
    rc3 = decide(cand_dir("cand-anchor", anchor_same=False), "cand", cal=o1, corpus=syn, reps=R, dreps=DR)
    check("cand: the ANCHOR differs from the calibration's REF -> NOT DECIDED (the reference does not reproduce)",
          rc3["verdict"] == "NOT DECIDED" and any("ANCHOR" in x for x in rc3["not_decided"]), rc3["not_decided"])
    rc4 = decide(cand_dir("cand-nocal", cal=syn / "cal-shift"), "cand", cal=syn / "cal-shift", corpus=syn, reps=R, dreps=DR)
    check("cand: the calibration is not CALIBRATED -> NOT DECIDED", rc4["verdict"] == "NOT DECIDED"
          and any("not CALIBRATED" in x for x in rc4["not_decided"]), rc4["not_decided"])
    vt = (syn / "cand-ok" / "verdict.txt").read_text().splitlines()
    check("cand: verdict.txt has 7 lines (BAND, NLL RULE, KL CONDITION, INFO, INFO KL), the last NOTHING SWITCHES; result-line.txt = line 1",
          len(vt) == 7 and vt[1].startswith("BAND (NLL)") and vt[2].startswith("NLL RULE") and vt[3].startswith("KL CONDITION")
          and vt[-1].startswith("NOTHING SWITCHES") and (syn / "cand-ok" / "result-line.txt").read_text().strip() == vt[0][:300], vt)
    # 7b the mt part (ANCHOR + MT) against an 11-20-style calibration without MT; the redecide
    o0 = cal_dir("cal-old", with_mt=False)
    (o0 / "decision.json").write_text(json.dumps({"verdict": "CALIBRATED", "rules_sha": "old0rules000"}))

    def mt_dir(name, cal=o0, anchor_same=True, mt_same=False):
        o_ = syn / name
        shutil.rmtree(o_, ignore_errors=True)
        write_arm(o_, "ANCHOR", same_as=cal / "arms" / "REF") if anchor_same else write_arm(o_, "ANCHOR", 0.001, seed=9)
        write_arm(o_, "MT", 0.0, seed=8, same_as=(cal / "arms" / "B") if mt_same else None)
        gates_ok(o_, PARTS["mt"])
        return o_
    om = mt_dir("mt-ok")
    rm1 = decide(om, "mt", cal=o0, corpus=syn, reps=R, dreps=DR)
    vm = (om / "verdict.txt").read_text().splitlines()
    check("mt: the ANCHOR byte-identical, MT counted and acted -> MT MEASURED; the calibration with it CALIBRATED (line 1); 7 lines",
          rm1["verdict"] == "MT MEASURED" and rm1["calibration"] == "CALIBRATED" and vm[0].startswith("NLL GATE MT POINT: MEASURED")
          and "CALIBRATED" in vm[0] and len(vm) == 7 and "MT acted" in vm[4], (rm1["verdict"], rm1["not_decided"], vm[0]))
    rm2 = decide(mt_dir("mt-anchor", anchor_same=False), "mt", cal=o0, corpus=syn, reps=R, dreps=DR)
    rm3 = decide(mt_dir("mt-same", mt_same=True), "mt", cal=o0, corpus=syn, reps=R, dreps=DR)
    rm4 = decide(mt_dir("mt-nocal", cal=syn / "cal-shift"), "mt", cal=syn / "cal-shift", corpus=syn, reps=R, dreps=DR)
    check("mt: the ANCHOR differs / MT = B byte for byte / the calibration not CALIBRATED -> NOT DECIDED (each named)",
          rm2["verdict"] == rm3["verdict"] == rm4["verdict"] == "NOT DECIDED" and any("ANCHOR" in x for x in rm2["not_decided"])
          and any("did not act" in x for x in rm3["not_decided"]) and any("not CALIBRATED" in x for x in rm4["not_decided"]),
          (rm2["not_decided"], rm3["not_decided"], rm4["not_decided"]))
    ocd = cand_dir("cand-old", cal=o0)
    snap0 = {k: hashlib.sha256(Path(k).read_bytes()).hexdigest() for k in snapshot([o0, ocd, om])}
    import contextlib, io
    with contextlib.redirect_stdout(io.StringIO()):
        rr1, rrc = redecide(o0, ocd, om, root / "redecide" / "rd-ok.txt", corpus=syn, reps=R, dreps=DR)
    rt1 = (root / "redecide" / "rd-ok.txt").read_text()
    check("redecide: cal (no MT) + cand + mt -> the calibration CALIBRATED, CAND PASS; the stored folders byte for byte untouched (sha256)",
          rrc == 0 and rr1["calibration"]["verdict"] == "CALIBRATED" and rr1["candidate"]["verdict"] == "CAND PASS" and rr1["untouched"]
          and snap0 == {k: hashlib.sha256(Path(k).read_bytes()).hexdigest() for k in snapshot([o0, ocd, om])}
          and "CHECK: the stored folders untouched" in rt1 and rt1.count("KL CONDITION") == 2, (rr1["calibration"], rr1["candidate"]))
    with contextlib.redirect_stdout(io.StringIO()):
        rr2, rrc2 = redecide(o0, ocd, syn / "no-mt-here", root / "redecide" / "rd-nomt.txt", corpus=syn, reps=R, dreps=DR)
    rt2 = (root / "redecide" / "rd-nomt.txt").read_text().splitlines()
    check("redecide without MT: the calibration NOT DECIDED (MT missing), the candidate NOT DECIDED (the calibration); the KL lines printed",
          rrc2 == 0 and rr2["calibration"]["verdict"] == "NOT DECIDED" and any(x.startswith("MT missing") for x in rr2["calibration"]["not_decided"])
          and rr2["candidate"]["verdict"] == "NOT DECIDED" and sum(1 for x in rt2 if x.startswith("KL CONDITION") and "PASS" in x) == 2
          and "PROVISIONAL: MT missing" in rt2[4], rt2[:6])
    with contextlib.redirect_stdout(io.StringIO()):
        rr3, rrc3 = redecide(o0, ocd, om, o0 / "rd-inside.txt", corpus=syn, reps=R, dreps=DR)
    check("redecide: an output inside a stored folder -> refused (rc 2), nothing written", rrc3 == 2 and rr3 is None and not (o0 / "rd-inside.txt").exists())
    # 8 the frozen rules, the KL helper
    rt = rules_text()
    check("rules: the frozen text = this docstring + the sha256 of the rules, the corpus builder, SHA256SUMS, ids.json, 2B's rules, "
          "the three source configs", rt.startswith(__doc__) and all(sha(p) in rt for p in FROZEN))
    ref_top = ["5:-0.1", "6:-2.5"]
    check("KL helper: identical top lists -> 0; a moved token -> > 0", abs(kl_top(ref_top, ref_top)) < 1e-12 and kl_top(ref_top, ["6:-0.1", "5:-2.5"]) > 0.1)
    print(f"gatenll selftest: {n[0]} checks, {len(fails)} failure(s)" + (": " + "; ".join(fails) if fails else ""))
    return 0 if not fails else 1


def main():
    ap = argparse.ArgumentParser()
    sp = ap.add_subparsers(dest="cmd", required=True)
    gs = []
    p = sp.add_parser("mkcfg"); p.add_argument("outdir"); p.add_argument("--log-dir", required=True); gs.append(p)
    p.add_argument("--no-sha", action="store_true"); p.add_argument("--mock-exe")
    p = sp.add_parser("mkcfg-check"); p.add_argument("outdir"); p.add_argument("--no-sha", action="store_true"); p.add_argument("--mock-exe"); gs.append(p)
    p = sp.add_parser("corpus"); p.add_argument("--corpus"); gs.append(p)
    p = sp.add_parser("run"); p.add_argument("config"); p.add_argument("outdir"); p.add_argument("--docs", default="all", choices=["all", "anchor"])
    p.add_argument("--corpus")
    p = sp.add_parser("envwatch"); p.add_argument("--job", type=int, required=True); p.add_argument("--config", required=True)
    p.add_argument("--arm", required=True); p.add_argument("--kill", action="store_true"); p.add_argument("--mock", action="store_true")
    p.add_argument("--max-s", type=float, default=180); gs.append(p)
    p = sp.add_parser("armcheck"); p.add_argument("armdir"); p.add_argument("--config", required=True); p.add_argument("--arm", required=True)
    p.add_argument("--docs", default="all", choices=["all", "anchor"]); p.add_argument("--corpus"); gs.append(p)
    p = sp.add_parser("window"); p.add_argument("minutes", type=int); gs.append(p)
    p = sp.add_parser("rules"); p.add_argument("out")
    p = sp.add_parser("decide"); p.add_argument("outdir"); p.add_argument("--part", required=True, choices=["cal", "cand", "mt"])
    p.add_argument("--cal"); p.add_argument("--quiet", action="store_true")
    p = sp.add_parser("redecide"); p.add_argument("--cal", default=str(RESULTS / "gate-nll-cal"))
    p.add_argument("--cand", default=str(RESULTS / "gate-nll-cand")); p.add_argument("--mt", default=str(RESULTS / "gate-nll-mt"))
    p.add_argument("--out")
    p = sp.add_parser("selftest"); p.add_argument("scratch")
    for p in gs:
        p.add_argument("--gate"); p.add_argument("--gates")
    a = ap.parse_args()
    if a.cmd == "selftest":
        return selftest(a.scratch)
    return {"mkcfg": cmd_mkcfg, "mkcfg-check": cmd_mkcfg_check, "corpus": cmd_corpus, "run": cmd_run, "envwatch": cmd_envwatch,
            "armcheck": cmd_armcheck, "window": cmd_window, "rules": cmd_rules, "decide": cmd_decide, "redecide": cmd_redecide}[a.cmd](a)


if __name__ == "__main__":
    sys.exit(main())
