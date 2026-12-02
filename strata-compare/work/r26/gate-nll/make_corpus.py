#!/usr/bin/env python3
"""make_corpus.py - THE LONG-TEXT NLL GATE'S CORPUS (Karl 11-20: "about 100K forced tokens across at least 20 documents of mixed
kinds (code, agent transcripts, prose, research)"). Written 2026-11-20 at the desk. CPU only: no engine, no GPU, no request to any
port. The design: results/r26/NLL-GATE-DESIGN.md section 4.

  make_corpus.py build OUTDIR      read the sources below (read only), render, cut, tokenize -> OUTDIR/docs/NN-kind-name.txt (the
                                   frozen text), OUTDIR/ids.json (the token ids the engine reads), OUTDIR/manifest.json and
                                   OUTDIR/SHA256SUMS; then `check` on it
  make_corpus.py check OUTDIR      every frozen file = its sha256 in SHA256SUMS and manifest.json; every document's ids = the
                                   tokenizer's ids of its frozen text NOW (and decode(ids) = the text); >= 20 documents, all four
                                   kinds, 90K..115K tokens, each document MIN_TOK..MAX_TOK; no two documents share a token run of
                                   >= RUN tokens covering more than OVERLAP of the smaller one; exit 0 = all hold

STRICT SOURCES (the brief, 11-20): only text we own or public text already on this disk - the public Strata release v0.2.17 tree
(strata-v0217stock: its engine / app / terminal source, its docs, its paper) and our OWN model-test-suite runs (suite/results/*,
the answers of the agentic / coding / tools / research items: test items written for the suite and the models' answers to
them). NEVER read here: ~/ai/deep-research, results/deep-runs, results/quick-runs, any data/ folder, any Jan or LDR chat or
research store, run/next-research.used-*, ~/.claude. A source path containing one of FORBIDDEN is refused before it is opened.
Memorized text: no public-domain literature, licence text or well-known library code; the Strata release (2026-09..11) and the
suite's answers post-date the model's public training data as far as we know; the gate reports each document's reference NLL
and flags a document under 0.25 nats/token as possibly recalled (INFO). Keys: backup/tools/scan.py tree on OUTDIR/docs (the
desk step; the driver re-checks the sha256s only).

Agent transcripts are rendered in the pack's chat-template form (tokenizer/chat_template.jinja: <|im_start|>role ... <|im_end|>,
<tool_call><function=NAME><parameter=K>V</parameter></function></tool_call>, tool results as a user turn inside
<tool_response>), tokenized with parse_special; every other document is plain text, tokenized without it.
"""
import argparse
import hashlib
import json
import pathlib
import re
import subprocess
import sys

WS = pathlib.Path("/home/USER/ai-speed-testing/strata-compare")
ST = WS / "strata-v0217stock"
SUITE = WS / "suite/results"
TOKDIR = WS / "bringup/out/r20a/pack/tokenizer"
TOKPY = ST / "terminal/tools/strata_tokenizer.py"
FORBIDDEN = ("/ai/deep-research", "/results/deep-runs", "/results/quick-runs", "/data/", "/.claude", "next-research.used",
             "/jan", "/Jan", "/ldr", "/LDR")
MIN_TOK, MAX_TOK, TOTAL_LO, TOTAL_HI, N_MIN = 2000, 4400, 90000, 115000, 20
RUN, OVERLAP = 64, 0.10   # (an item template's shared instructions, ~150-220 tokens, are allowed; more is a duplicate)
KINDS = ("code", "agent", "prose", "research")

# (name, kind, how, source(s), start) - how: file = plain text from the char offset of `start` (snapped to a line start);
# pdf = pdftotext -layout of pages `start` (first, last); suite = rendered conversations [(run, category, item), ...]
PLAN = [
    ("expert-cache-cpp", "code", "file", "engine/src/core/expert_cache.cpp", 0),
    ("native-router-cu", "code", "file", "engine/src/kernels/cuda/native_router.cu", 0),
    ("serve-server-py", "code", "file", "terminal/serve/server.py", 0),
    ("gguf-preflight-rs", "code", "file", "terminal/crates/strata-gguf-preflight/src/lib.rs", 0),
    ("control-runtime-mjs", "code", "file", "app/host/server/control-runtime.mjs", 0),
    ("force-check-py", "code", "file", "terminal/tools/force_check.py", 0),
    ("agentic-a1-inventory", "agent", "suite", [("g1026-qwen-p021m-medium", "agentic", "a1")], 0),
    ("agentic-a2-textstats", "agent", "suite", [("opus-4-5-hard-r3", "agentic", "a2")], 0),
    ("agentic-a3-cronlite", "agent", "suite", [("or-qwen3.8-flash-full", "agentic", "a3")], 0),
    ("chat-coding-27b", "agent", "suite", [("or-qwen3.8-27b-full", "coding", i) for i in
                                           ("c16", "c17", "c18", "c20")]
     + [("or-qwen3.8-27b-full", "tools", i) for i in ("t01", "t02")], 0),
    ("chat-coding-flash", "agent", "suite", [("or-qwen3.8-flash-full", "coding", i) for i in
                                             ("c19", "c24", "c25", "c21", "c22")]
     + [("or-qwen3.8-flash-full", "tools", i) for i in ("t03", "t05")], 0),
    ("chat-coding-local", "agent", "suite", [("g1026-qwen-p021m-medium", "coding", i) for i in
                                             ("c06", "c08", "c10", "c12", "c13", "c14", "c15", "c23")]
     + [("g1026-qwen-p021m-medium", "tools", i) for i in ("t06", "t08", "t09", "t10")], 0),
    ("doc-safety", "prose", "file", "docs/SAFETY.md", 0),
    ("doc-multi-gpu", "prose", "file", "docs/MULTI_GPU.md", 0),
    ("doc-install", "prose", "file", "docs/INSTALL.md", 0),
    ("doc-models", "prose", "file", "docs/MODELS.md", 0),
    ("doc-gyro", "prose", "file", "docs/GYRO.md", 0),
    ("doc-quants", "prose", "file", "docs/QUANTS.md", 0),
    ("paper-part1", "research", "pdf", "docs/paper/Strata-Paper.pdf", (1, 4)),
    ("paper-part2", "research", "pdf", "docs/paper/Strata-Paper.pdf", (5, 9)),
    ("doc-kva", "research", "file", "docs/KVA.md", 0),
    ("doc-nvfp4", "research", "file", "docs/NVFP4.md", 0),
    ("research-answers-27b", "research", "suite", [("or-qwen3.8-27b-full", "research", i) for i in
                                                   ("r01", "r03", "r04", "r07")], 0),
    ("research-answers-mixed", "research", "suite", [("opus-4-6-hard-r3", "research", "r02"),
                                                     ("g1026-qwen-p021m-medium", "research", "r05"),
                                                     ("g1026-qwen-p021m-medium", "research", "r06")], 0),
]


def refuse_forbidden(p):
    s = str(p)
    for f in FORBIDDEN:
        if f in s:
            raise SystemExit(f"REFUSED: the source {s} is in a forbidden place ({f})")
    return p


def tokenizer():
    import importlib.util
    spec = importlib.util.spec_from_file_location("strata_tokenizer", TOKPY)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    vocab = json.loads((TOKDIR / "vocab.json").read_text(encoding="utf-8"))
    toks = [None] * len(vocab)
    for t, i in vocab.items():
        toks[i] = t
    return m.Tokenizer(toks, (TOKDIR / "merges.txt").read_text(encoding="utf-8").split("\n"),
                       json.loads((TOKDIR / "token_type.json").read_text()))


def suite_file(run, cat, item):
    hits = sorted((SUITE / run / "answers" / cat).glob(item + "_*.r0.json"))   # an item = its number prefix (c16, t03, a1, r02)
    if len(hits) != 1:
        raise SystemExit(f"suite item {run}/{cat}/{item}: {len(hits)} r0 files")
    return refuse_forbidden(hits[0])


def resp_text(resp):
    c = (resp or {}).get("content") or ""
    if not c:
        c = "".join(b.get("text", "") for b in (resp or {}).get("blocks") or [] if isinstance(b, dict) and b.get("type", "text") == "text")
    return c


def args_of(a):
    if isinstance(a, dict):
        return a
    try:
        v = json.loads(a or "{}")
        return v if isinstance(v, dict) else {"input": a}
    except ValueError:
        return {"input": a}


def call_markup(tc):
    fn = tc.get("function") or tc
    out = "<tool_call>\n<function=" + str(fn.get("name")) + ">\n"
    for k, v in args_of(fn.get("arguments")).items():
        out += "<parameter=" + str(k) + ">\n" + (v if isinstance(v, str) else json.dumps(v, ensure_ascii=False)) + "\n</parameter>\n"
    return out + "</function>\n</tool_call>"


def render_conv(path):
    """one suite answer -> the chat-template text of its conversation (no system prompt; the reasoning is not stored)"""
    d = json.loads(path.read_text(encoding="utf-8"))
    p = d["prompt"]["prompt"] if isinstance(d.get("prompt"), dict) else str(d.get("prompt"))
    out = "<|im_start|>user\n" + p + "<|im_end|>\n"
    steps = d.get("steps") or []
    if d.get("category") == "research":
        steps = []                                  # the research items: the question and the final report only
    last = ""
    for s in steps:
        body = (s.get("content") or "").strip()
        calls = s.get("tool_calls") or []
        parts = ([body] if body else []) + [call_markup(tc) for tc in calls]
        out += "<|im_start|>assistant\n" + "\n\n".join(parts) + "<|im_end|>\n"
        last = body
        res = s.get("tool_results") or []
        if res:
            out += "<|im_start|>user" + "".join("\n<tool_response>\n" + (r if isinstance(r, str) else json.dumps(r, ensure_ascii=False))
                                                 + "\n</tool_response>" for r in res) + "<|im_end|>\n"
    fin = resp_text(d.get("response")).strip()
    fcalls = (d.get("response") or {}).get("tool_calls") or []
    if not steps and (fin or fcalls):
        parts = ([fin] if fin else []) + [call_markup(tc) for tc in fcalls]
        out += "<|im_start|>assistant\n" + "\n\n".join(parts) + "<|im_end|>\n"
    elif fin and fin != last:
        out += "<|im_start|>assistant\n" + fin + "<|im_end|>\n"
    return out


def pdf_text(path, pages):
    r = subprocess.run(["pdftotext", "-layout", "-enc", "UTF-8", "-f", str(pages[0]), "-l", str(pages[1]), str(path), "-"],
                       capture_output=True, text=True, timeout=120)
    if r.returncode != 0:
        raise SystemExit(f"pdftotext {path}: rc {r.returncode} {r.stderr[:200]}")
    t = re.sub(r"[ \t]+\n", "\n", r.stdout.replace("\f", "\n"))
    return re.sub(r"\n{3,}", "\n\n", t)


def cut_lines(tok, text, special, max_tok):
    """the longest prefix of whole lines with <= max_tok tokens (binary search on the line count)"""
    lines = text.splitlines(keepends=True)
    if len(tok.encode(text, parse_special=special)) <= max_tok:
        return text
    lo, hi = 1, len(lines)
    while hi - lo > 1:
        mid = (lo + hi) // 2
        if len(tok.encode("".join(lines[:mid]), parse_special=special)) <= max_tok:
            lo = mid
        else:
            hi = mid
    return "".join(lines[:lo])


def source_text(how, src, start):
    if how == "file":
        p = refuse_forbidden(ST / src)
        t = p.read_text(encoding="utf-8")
        if start:
            k = t.find("\n", start)
            t = t[k + 1:] if k >= 0 else t
        return t, [str(p)], False
    if how == "pdf":
        p = refuse_forbidden(ST / src)
        return pdf_text(p, start), [f"{p} pages {start[0]}-{start[1]}"], False
    files = [suite_file(*x) for x in src]
    return "".join(render_conv(f) for f in files), [str(f) for f in files], True


def cmd_build(a):
    out = pathlib.Path(a.outdir)
    if (out / "SHA256SUMS").exists() and not a.force:
        raise SystemExit(f"{out} already holds a corpus (SHA256SUMS): not overwritten (--force to rebuild)")
    (out / "docs").mkdir(parents=True, exist_ok=True)
    for f in (out / "docs").glob("*.txt"):
        f.unlink()
    tok = tokenizer()
    docs, sums = [], []
    items_seen = {}
    for n, (name, kind, how, src, start) in enumerate(PLAN, 1):
        if how == "suite":
            for run, cat, item in src:
                if item in items_seen:   # (the same item answered by two models would share its prompt and tool results)
                    raise SystemExit(f"{name}: suite item {item} is already in {items_seen[item]} (one item, one document)")
                items_seen[item] = name
        text, srcs, special = source_text(how, src, start)
        text = cut_lines(tok, text, special, MAX_TOK)
        ids = tok.encode(text, parse_special=special)
        fn = f"{n:02d}-{kind}-{name}.txt"
        (out / "docs" / fn).write_text(text, encoding="utf-8")
        h = hashlib.sha256(text.encode("utf-8")).hexdigest()
        sums.append(f"{h}  docs/{fn}")
        docs.append({"n": n, "id": name, "kind": kind, "file": f"docs/{fn}", "sha256": h, "tokens": len(ids), "chars": len(text),
                     "parse_special": special, "sources": srcs, "ids": ids})
        print(f"{fn}: {len(ids)} tokens, {len(text)} chars <- {'; '.join(s.replace(str(WS) + '/', '') for s in srcs)[:200]}", flush=True)
    (out / "ids.json").write_text(json.dumps({"tokenizer": str(TOKDIR), "tokenizer_py": str(TOKPY), "docs": docs}))
    man = [{k: v for k, v in d.items() if k != "ids"} for d in docs]
    (out / "manifest.json").write_text(json.dumps({"docs": man, "total_tokens": sum(d["tokens"] for d in docs)}, indent=1))
    ih = hashlib.sha256((out / "ids.json").read_bytes()).hexdigest()
    (out / "SHA256SUMS").write_text("\n".join(sums + [f"{ih}  ids.json"]) + "\n")
    return cmd_check(a)


def shared_runs(a, b, run=RUN):
    """tokens of `a` inside a run of >= run tokens that also occurs in `b` (hashing windows of `run` tokens)"""
    if len(a) < run or len(b) < run:
        return 0
    hb = {tuple(b[i:i + run]) for i in range(len(b) - run + 1)}
    cover = [False] * len(a)
    for i in range(len(a) - run + 1):
        if tuple(a[i:i + run]) in hb:
            for j in range(i, i + run):
                cover[j] = True
    return sum(cover)


def problems(outdir, tok=None):
    out = pathlib.Path(outdir)
    bad = []
    try:
        idsd = json.loads((out / "ids.json").read_text())
        man = json.loads((out / "manifest.json").read_text())
        sums = dict(reversed(l.split("  ", 1)) for l in (out / "SHA256SUMS").read_text().splitlines() if l.strip())
    except (OSError, ValueError) as e:
        return [f"the corpus files cannot be read: {e}"]
    if hashlib.sha256((out / "ids.json").read_bytes()).hexdigest() != sums.get("ids.json"):
        bad.append("ids.json differs from its sha256 in SHA256SUMS")
    docs = idsd["docs"]
    if [d["id"] for d in docs] != [d["id"] for d in man["docs"]]:
        bad.append("manifest.json and ids.json list different documents")
    if tok is None:
        tok = tokenizer()
    for d in docs:
        p = out / d["file"]
        if not p.exists():
            bad.append(f"{d['file']} is missing")
            continue
        t = p.read_text(encoding="utf-8")
        h = hashlib.sha256(t.encode("utf-8")).hexdigest()
        if h != d["sha256"] or h != sums.get(d["file"]):
            bad.append(f"{d['file']}: sha256 {h[:12]} is not the recorded one")
        if tok.encode(t, parse_special=d["parse_special"]) != d["ids"]:
            bad.append(f"{d['file']}: the tokenizer's ids of the frozen text differ from ids.json")
        if tok.decode(d["ids"]) != t:
            bad.append(f"{d['file']}: decode(ids) is not the frozen text")
        if not MIN_TOK <= len(d["ids"]) <= MAX_TOK:
            bad.append(f"{d['file']}: {len(d['ids'])} tokens (want {MIN_TOK}..{MAX_TOK})")
        if d["kind"] not in KINDS:
            bad.append(f"{d['file']}: kind {d['kind']}")
        for s in d["sources"]:
            if any(f in s for f in FORBIDDEN):
                bad.append(f"{d['file']}: a source in a forbidden place: {s}")
    tot = sum(len(d["ids"]) for d in docs)
    if len(docs) < N_MIN:
        bad.append(f"{len(docs)} documents (want >= {N_MIN})")
    if not TOTAL_LO <= tot <= TOTAL_HI:
        bad.append(f"{tot} tokens in all (want {TOTAL_LO}..{TOTAL_HI})")
    if {d["kind"] for d in docs} != set(KINDS):
        bad.append(f"kinds {sorted({d['kind'] for d in docs})} (want all of {KINDS})")
    for i in range(len(docs)):
        for j in range(i + 1, len(docs)):
            a_, b_ = docs[i]["ids"], docs[j]["ids"]
            s_ = shared_runs(a_, b_) if len(a_) <= len(b_) else shared_runs(b_, a_)
            if s_ > OVERLAP * min(len(a_), len(b_)):
                bad.append(f"{docs[i]['file']} and {docs[j]['file']} share {s_} tokens in runs of >= {RUN} (> {OVERLAP:.0%})")
    return bad


def cmd_check(a):
    bad = problems(a.outdir)
    man = json.loads((pathlib.Path(a.outdir) / "manifest.json").read_text())
    by = {}
    for d in man["docs"]:
        by.setdefault(d["kind"], []).append(d["tokens"])
    print(f"corpus {a.outdir}: {len(man['docs'])} documents, {man['total_tokens']} tokens; "
          + ", ".join(f"{k} {len(v)} docs / {sum(v)} tokens" for k, v in sorted(by.items())))
    for b in bad:
        print("PROBLEM:", b)
    print("CORPUS CHECK OK" if not bad else f"CORPUS CHECK FAILED ({len(bad)} problem(s))")
    return 0 if not bad else 1


def main():
    ap = argparse.ArgumentParser()
    sp = ap.add_subparsers(dest="cmd", required=True)
    b = sp.add_parser("build")
    b.add_argument("outdir")
    b.add_argument("--force", action="store_true")
    c = sp.add_parser("check")
    c.add_argument("outdir")
    a = ap.parse_args()
    return cmd_build(a) if a.cmd == "build" else cmd_check(a)


if __name__ == "__main__":
    sys.exit(main())
