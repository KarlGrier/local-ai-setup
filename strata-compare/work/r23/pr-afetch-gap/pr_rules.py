#!/usr/bin/env python3
"""pr_rules.py - r23 (written 2026-11-11 at the desk, NOT RUN on real data; only its selftest ran): the rules and the tools
of THE PR GAP for the upstream pull request "STRATA_ADAPT_FETCH beside helper GPUs" (branch adapt-fetch-beside-helper,
worktree strata-pr-afetch = current upstream main + our patch + its docs row; Karl 11-11: "Run upstream's tests, plus
force_check.py (token forcing) on the patched engine with STRATA_ADAPT_FETCH=1 and =2 and the helper cache on, alongside
unset, in a short gap I'll OK"). The driver: work/r23/pr-afetch-gap/gap-pr-afetch.sh. INFORMATION FOR THE PR ONLY:
nothing switches, nothing is served, no config of the served setup changes; the outputs fill the PR text's validation.

THE ARM (configs/FC.json, written by `cfg` before the gap; `cfg` checks it): the v0.2.13 baseline gate's stored ST.json
(stock v0.2.13 with the daily's pins: two GPUs, the RTX 5080 first, the helper cache --expert-cache-device1 3300,
STRATA_DISJOINT_ADAPT=1, STRATA_ADAPT_ASYNC=0, STRATA_ROUTE_TAIL_SKIP=0, the adaptive tier and the PCIe share at their
defaults, MTP drafts --spec 7) with exe = engine-pr-afetch/strata and "profile_src" (force_check.py gives every engine
start a fresh copy of the expert profile). Its args and env are ST.json's, key for key.

THE STEPS (8080 down; each with a time limit, the kernel / foreign-GPU / VmSwap watch, an engine environment check):
  G   upstream's GPU ctest entries of strata-pr-afetch/build-tests (gpu-names.txt from `ctestsplit`: every registered entry
      whose program carries the CUDA runtime), both GPUs, a time cap; counts by `parity`
  E   exact7 at pin 2500 of FC (STRATA_ADAPT_FETCH unset) against the gate's stored stock v0.2.13 run (E7_REF), INFO
  FC  tools/force_check.py of the PR tree (upstream's token-forcing check) on FC:
        gen    the forced continuations: the corpus (corpus.jsonl, GEN_ARGS), greedy, unset -> SET.json
        VF     score --path decode on the first VF_ITEMS items, STRATA_ADAPT_FETCH=2 + STRATA_ADAPT_FETCH_VERIFY=1 +
               STRATA_ADAPT_CHECKRES=1 (the read-back; not scored)
        U1 F1 F2 U2   score --path decode of SET: unset, =1, =2, unset (the two unset arms are force_check's stock arms)
        FAULT  score --path decode, unset + STRATA_FORCE_FAULT=7:0.3 (the harness check: force_check must REJECT it)

THE RULES (force_check.py's own rules decide its verdicts; this file only says which runs count):
  A RUN COUNTS when its gates are clean: rc_TAG (force_check exit 0), env_TAG (`envfc` PASS: every engine of the run as
  configured), line_TAG (`lines` PASS: the start lines and the exercise), and no foreign_TAG / swap_TAG / timeout_TAG /
  fatal_TAG / mem_TAG FAIL (mem: MemAvailable under the 12 GB floor on 2 polls in a row while the run was on - the
  driver stops its programs). A run that does not count is LEFT OUT (named). The six score runs start only when gen
  counts (`counts`).
  FC VERDICT of F1 / F2 = force_check.py check --stock U1 U2 --cand X: PASS / REJECT / INCONCLUSIVE as it says (its rate
  rule within +0.5 points at 95 % and its event rule); NOT DECIDED when X, U1 or U2 does not count, or gen did not count.
  THE HARNESS (FAULT): check --stock U1 U2 --cand FAULT must give REJECT -> "HARNESS OK"; PASS / INCONCLUSIVE -> "HARNESS
  BLIND" (flagged: the F verdicts are then reported but marked as not shown sensitive); not run / left out -> NOT RUN.
  READ-BACK (VF): PASS = no "FETCH VERIFY" line, every "fetch verify:" summary 0 differ / 0 also on a helper / 0 slots not
  unique / 0 pending-copy targets, the last one >= MIN_READ_BACK slots, no "res check: window" mismatch line, no "res
  check: the read-back failed" line and every "res check:" summary 0 with mismatches, >= 4 requests scored; FAIL = any
  mismatch or a failed residency read-back; else NOT DECIDED.
  EXACT7 (INFO; the slot-pin rule): FC unset 7/7 identical to E7_REF and slots MATCHED -> "bit-identical to stock
  v0.2.13"; fewer than 7 with slots MATCHED -> "differs from stock v0.2.13" (upstream main moved too since v0.2.13: not
  decided whether by this patch); slots DIFFER, a missing summary (?/7) or a left-out run -> NOT DECIDED.
  GPU TESTS: pass / skip / fail / not run (cut by the cap) of the registered GPU entries, from ctest's junit.xml, or from
  ctest.log's "N/M Test #k: NAME ... STATUS" lines when the cap's `timeout` cut ctest before it wrote junit.xml (Passed =
  pass, ***Skipped = skip, any other printed status = fail, never printed = not run). A junit "notrun" is a skip only
  with a "SKIP_..." message (SKIP_RETURN_CODE / SKIP_REGULAR_EXPRESSION), else a fail. PASS = 0 failures and all ran;
  any failure = FAIL; else NOT DECIDED. The watch's foreign_gpu / swap_gpu / mem_gpu FAIL (or the kernel stop) make the
  line NOT DECIDED, with the counts and the gates named.
  REPORTED (INFO): mismatch rates per arm, the stock-vs-stock spread, admissions per window (the "strata serve: fetch:"
  lines), the engines' decode rate (forced decode with logits out: not a speed claim), the settled PCIe share.
"""
import argparse, hashlib, importlib.util, json, os, re, signal, sys, time
from pathlib import Path

HERE = Path(__file__).resolve().parent
WS = Path("/home/USER/ai-speed-testing/strata-compare")
TREE = WS / "strata-pr-afetch"
BRANCH = "adapt-fetch-beside-helper"
FC_TOOL = TREE / "tools" / "force_check.py"
ENGINE = WS / "engine-pr-afetch"
BASE_CFG = WS / "results/r23/port-0213/gate/configs/ST.json"
E7_REF = "g1311101804-s213"          # the v0.2.13 gate's exact7 of stock v0.2.13 (ST.json), stored in bringup/out/logs/prof
PROF = WS / "bringup/out/logs/prof"
PROMPTS = WS / "bringup/out/r20a/prompts"
SQ_IDS = WS / "results/r23/adaptfetch/gap/sampled/prompt-ids.json"   # the 11-09 sampled test's rendered prompts (thinking off)
CORPUS = HERE / "corpus.jsonl"
# the corpus (`corpus` writes it, at the desk): chat-rendered prompts that end in an assistant turn; (file, id). ldrsyn20k
# and the rep*k repetition prompts are left out on purpose. 11-11 (the first gap: the 8 raw slices stopped after 1-29
# greedy tokens - each ends mid-document inside an open user turn, and the model ended it at once): the raw slices
# are gone; three LONG items are chat prompts built from the same long texts - the user text of tf-long16k / 24k / 28k
# cut after its last complete file, plus a file-by-file summary task (the 32k chat prompt's own task, which gave the full
# 800 tokens), rendered as the 11-09 sampled prompts were (thinking off: the answer starts at once).
CORPUS_CHAT = [("math.tokens", "math"), ("code.tokens", "code"), ("puzzle.tokens", "puzzle"), ("1k.tokens", "chat1k"),
               ("pp4k.tokens", "chat4k"), ("pp8k.tokens", "chat8k"), ("32k.tokens", "chat32k")]
CORPUS_SQ = ["math", "code", "conv", "prose"]
CORPUS_LONG = [("tf-long16k.prompt", "long16k"), ("tf-long24k.prompt", "long24k"), ("tf-long28k.prompt", "long28k")]
LONG_TASK = ("Task: Write a detailed, file-by-file technical summary of the material above. For each file, state its purpose, "
             "the main functions or sections it contains, and anything notable or unusual. Cover every file, and be thorough.")
FILE_RE = re.compile(r"\n\n===== FILE: [^\n]*? =====\n")
THINK_OFF_TAIL = [248068, 271, 248069, 271]   # "<think>\n\n</think>\n\n": the thinking-off generation prompt (as sq-*)
SQ_PY = WS / "work/r23/sampled-qwen/sq.py"     # its Renderer: the server's own render + tokenizer for thinking-off requests
GEN_ARGS = ["--kinds", "chat,long", "--per-kind", "11", "--offset", "0", "--new", "800"]
N_ITEMS = 14
VF_ITEMS = 10
ARMS = {"U1": {}, "F1": {"STRATA_ADAPT_FETCH": "1"}, "F2": {"STRATA_ADAPT_FETCH": "2"}, "U2": {},
        "VF": {"STRATA_ADAPT_FETCH": "2", "STRATA_ADAPT_FETCH_VERIFY": "1", "STRATA_ADAPT_CHECKRES": "1"},
        "FAULT": {"STRATA_FORCE_FAULT": "7:0.3"}}
FETCH_N = {"U1": 0, "U2": 0, "FAULT": 0, "gen": 0, "F1": 1, "F2": 2, "VF": 2}
MIN_ADMISSIONS = 100
MIN_READ_BACK = 200
KNOWN_SERVE_FAILS = {"test_hip_ordinal"}   # upstream's own on Linux (gap 12, 10-28: the same on pristine v0.2.7)
NODE_SKIP = "node is not installed"
FATAL_RE = re.compile(r"fatal GPU error|no progress for [0-9]+ s during a request|the engine had stopped \(exit code|"
                      r"became non-finite|an illegal memory access|unspecified launch failure|CUDA error")
START_RE = re.compile(r"^strata serve: STRATA_ADAPT_FETCH=(\d): the PCIe share takes each layer's most-routed misses", re.M)
OFF_RE = re.compile(r"STRATA_ADAPT_FETCH is off \(([^\n]*)\)")
ADM_RE = re.compile(r"^strata serve: fetch: (\d+) admissions in (\d+) windows", re.M)
VLINE_RE = re.compile(r"^strata serve: FETCH VERIFY .*$", re.M)
VSUM_RE = re.compile(r"^strata serve: fetch verify: (\d+) admitted slots read back, (\d+) differ, (\d+) also on a helper, "
                     r"(\d+) slots not unique, (\d+) pending-copy targets", re.M)
RES_BAD_RE = re.compile(r"^strata: res check: window \d+ layer .*$", re.M)
RES_SUM_RE = re.compile(r"^strata serve: res check: (\d+) windows, (\d+) with mismatches", re.M)
RES_FAIL_RE = re.compile(r"^strata: res check: the read-back failed.*$", re.M)   # generate.cpp res_check(): no comparison made
REQ_RE = re.compile(r"^strata serve: prompt \d+ tokens = .* (\d+) generated in ([0-9.]+) ms \(([0-9.]+) tok/s\)", re.M)
PCIE_RE = re.compile(r"pcie_frac ([0-9.]+)")
FC_KEYS = ("STRATA_FOLLOW", "STRATA_FOLLOW_LOGPOS", "STRATA_LOGPOS_TOPK")


def sha(p, n=12):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()[:n]


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def fct(path=None):
    """force_check.py of the PR tree (its check() and load_arm(); read only, CPU only)"""
    return load("force_check_pr", path or FC_TOOL)


def gate(a, status, detail):
    if getattr(a, "gates", None) and getattr(a, "gate", None):
        with open(a.gates, "a") as f:
            f.write(f"{a.gate} {status} {detail}\n")


def read_gates(p):
    g = {}
    for line in Path(p).read_text(errors="replace").splitlines() if Path(p).exists() else []:
        k, _, rest = line.partition(" ")
        s, _, det = rest.partition(" ")
        if k:
            g[k] = (s, det)
    return g


def last_val(argv, k):
    v = None
    for i, x in enumerate(argv[:-1]):
        if x == k:
            v = argv[i + 1]
    return v


# ================================================================================================ the corpus (desk)
def read_ids(p):
    return [int(x) for x in Path(p).read_text().replace("\n", "").split(",") if x.strip()]


def renderer():
    """sq.py's Renderer (read only, by path) on the PR tree's own frontend and tokenizer, with the arm config's tokenizer
    folder: the ids exactly as that server renders a thinking-off chat request"""
    sq = load("sq_pr_corpus", SQ_PY)
    tp = json.loads(Path(BASE_CFG).read_text())["tokenizer"]
    return sq.Renderer({"server": str(TREE / "serve" / "server.py"), "tokenizer": tp, "exe": str(ENGINE / "strata")})


def long_content(rend, ids):
    """(user message, file headers kept): the long text's user turn, cut before its last (incomplete) file header, plus
    LONG_TASK; the original system line and the cut-off tail are dropped"""
    text = rend.tok.decode(ids)
    user = text.split("<|im_start|>user\n", 1)[1]
    ms = list(FILE_RE.finditer(user))
    if len(ms) < 2:
        raise SystemExit("corpus: a long text without two file headers")
    body = user[:ms[-1].start()].rstrip("\n")
    return body + "\n\n" + LONG_TASK, len(ms) - 1


def build_corpus(prompts=PROMPTS, sq_ids=SQ_IDS):
    sq = json.loads(Path(sq_ids).read_text())["prompts"]
    rows, seen = [], set()
    for name in CORPUS_SQ:
        rows.append({"id": f"sq-{name}", "kind": "chat", "src": f"{Path(sq_ids).name}:{name}", "ids": [int(x) for x in sq[name]]})
    for f, i in CORPUS_CHAT:
        rows.append({"id": i, "kind": "chat", "src": f, "ids": read_ids(Path(prompts) / f)})
    rend = renderer()
    for f, i in CORPUS_LONG:
        content, nfiles = long_content(rend, read_ids(Path(prompts) / f))
        ids = list(rend([{"role": "user", "content": content}]))
        rows.append({"id": i, "kind": "long", "src": f"{f}: the user text through its last complete file ({nfiles} file headers) "
                     "+ a file-by-file summary task, thinking off", "ids": ids, "files": nfiles})
    for r in rows:
        key = tuple(r["ids"])
        if key in seen:
            raise SystemExit(f"corpus: {r['id']} duplicates another prompt")
        seen.add(key)
        r["split"] = "held"
        r["tokens"] = len(r["ids"])
        r["sha"] = hashlib.sha256(",".join(map(str, r["ids"])).encode()).hexdigest()[:12]
    return rows


def cmd_corpus(a):
    out = Path(a.out)
    if out.exists() and not a.force:
        raise SystemExit(f"{out} exists (it is reviewed by its sha): not overwritten")
    rows = build_corpus()
    with open(out, "w") as f:
        for r in rows:
            f.write(json.dumps(r) + "\n")
    kinds = {}
    for r in rows:
        kinds.setdefault(r["kind"], []).append(r["tokens"])
    print(f"corpus {out}: {len(rows)} prompts ({', '.join(f'{k} {len(v)}: {sum(v)} tokens' for k, v in kinds.items())}); sha {sha(out)}")
    return 0


def corpus_check(path=CORPUS):
    rows = [json.loads(x) for x in Path(path).read_text().splitlines() if x.strip()]
    bad = []
    if len(rows) != N_ITEMS:
        bad.append(f"{len(rows)} prompts, not {N_ITEMS}")
    for r in rows:
        h = hashlib.sha256(",".join(map(str, r["ids"])).encode()).hexdigest()[:12]
        if h != r.get("sha") or len(r["ids"]) != r.get("tokens") or r.get("split") != "held":
            bad.append(f"{r.get('id')}: ids do not match their sha / count")
    k = {r["kind"] for r in rows}
    if k != {"chat", "long"}:
        bad.append(f"kinds {sorted(k)}")
    for r in rows:   # every item ends in an assistant turn: thinking off (sq-*, long*) or an open <think> (the chat files)
        if r["kind"] == "long" and r["ids"][-4:] != THINK_OFF_TAIL:
            bad.append(f"{r['id']}: does not end in the thinking-off generation prompt")
        if r["kind"] == "chat" and r["ids"][-4:] != THINK_OFF_TAIL and r["ids"][-5:] != [248045, 74455, 198, 248068, 198]:
            bad.append(f"{r['id']}: does not end in an assistant turn")
    return rows, bad


# ================================================================================================ the arm config
def make_cfg(base, exe, log_dir):
    c = json.loads(Path(base).read_text())
    out = dict(c)
    out["exe"] = str(exe)
    out["log"] = str(Path(log_dir) / "engine-pra-FC.log")
    out["profile_src"] = last_val(c["args"], "--expert-profile")
    out["_comment"] = ("r23 PR gap (work/r23/pr-afetch-gap/pr_rules.py cfg): the v0.2.13 gate's ST.json (stock v0.2.13 with the "
                       "daily's pins, the helper cache on) on engine-pr-afetch (upstream main + the PR's patch). Measurement "
                       "only, never served.")
    return c, out


def cfg_problems(base, out, want_sha=None):
    bad = []
    for k in set(base) | set(out):
        if k in ("exe", "log", "profile_src", "_comment"):
            continue
        if base.get(k) != out.get(k):
            bad.append(f"{k} differs from the base")
    env, args = out.get("env", {}), out.get("args", [])
    for k, v in (("STRATA_DISJOINT_ADAPT", "1"), ("STRATA_ADAPT_ASYNC", "0"), ("STRATA_ROUTE_TAIL_SKIP", "0")):
        if env.get(k) != v:
            bad.append(f"{k}={env.get(k, 'unset')} (want {v})")
    for k in env:
        if k.startswith("STRATA_ADAPT_FETCH") or k in FC_KEYS or k in ("STRATA_FORCE_FAULT", "STRATA_ADAPT_CHECKRES", "STRATA_DEBUG"):
            bad.append(f"{k} in the base env")
    if len([x for x in env.get("CUDA_VISIBLE_DEVICES", "").split(",") if x]) != 2:
        bad.append("not two GPUs in CUDA_VISIBLE_DEVICES")
    if not last_val(args, "--expert-cache-device1"):
        bad.append("no helper cache (--expert-cache-device1)")
    for k, v in (("--adapt-swaps", "0"), ("--adapt-every", "100000"), ("--pcie-frac", "0")):
        if last_val(args, k) == v:
            bad.append(f"{k} {v}: the admissions could not run")
    for k in ("--adapt-async", "--batch", "--pipeline-windows", "--spec-split", "--peer-device", "--remote-expert-opt", "--serve"):
        if k in args:
            bad.append(f"{k} in the args")
    ps = out.get("profile_src")
    if not ps or not Path(ps).is_file():
        bad.append(f"profile_src {ps} is not a file")
    exe = Path(out["exe"])
    if want_sha is not None:
        if not exe.is_file():
            bad.append(f"{exe} missing")
        elif sha(exe) != want_sha:
            bad.append(f"{exe} sha {sha(exe)} (want {want_sha})")
    return bad


def cmd_cfg(a):
    base, out = make_cfg(a.base, a.exe, a.log_dir)
    want = None
    if not a.no_sha:
        sf = Path(a.exe).parent / "SHA256"
        want = sf.read_text().split()[0][:12] if sf.exists() else "no-SHA256-file"
    bad = cfg_problems(base, out, want)
    Path(a.outdir).mkdir(parents=True, exist_ok=True)
    (Path(a.outdir) / "FC.json").write_text(json.dumps(out, indent=1) + "\n")
    line = (f"CONFIG OK: FC.json = {Path(a.base).name} key for key + exe {out['exe']}"
            + (f" ({want})" if want else "") + f", profile_src {out['profile_src']}; {len(out['env'])} env keys, the helper "
            f"cache {last_val(out['args'], '--expert-cache-device1')} slots" if not bad else "CONFIG CHECK FAILED: " + "; ".join(bad))
    print(line)
    gate(a, "FAIL" if bad else "PASS", line[:400])
    return 1 if bad else 0


# ================================================================================================ environment checks
def proc_tree(root):
    kids = {}
    for d in Path("/proc").iterdir():
        if d.name.isdigit():
            try:
                pp = int((d / "stat").read_text().rsplit(")", 1)[1].split()[1])
            except (OSError, IndexError, ValueError):
                continue
            kids.setdefault(pp, []).append(int(d.name))
    out, todo = set(), [root]
    while todo:
        p = todo.pop()
        for c in kids.get(p, []):
            if c not in out:
                out.add(c)
                todo.append(c)
    return out


def alive(pid):
    try:
        os.kill(pid, 0)
        return Path(f"/proc/{pid}").exists() and "zombie" not in Path(f"/proc/{pid}/status").read_text()
    except OSError:
        return False


def proc_env(pid):
    env = dict(x.split("=", 1) for x in Path(f"/proc/{pid}/environ").read_bytes().decode("utf-8", "replace").split("\0")
               if "=" in x)
    argv = Path(f"/proc/{pid}/cmdline").read_bytes().decode("utf-8", "replace").split("\0")
    if argv and argv[-1] == "":
        argv = argv[:-1]
    return env, argv


def fc_expect(cfg, mode, out, sets):
    """(env wanted, argv[1:] wanted with the profile path as None) of a force_check engine: force_check.py's Engine drops every
    STRATA_* of its own environment and sets the config's env, then the run's --env keys (and, for score, its three keys)"""
    want = dict(cfg.get("env", {}))
    want.update(sets)
    args = list(cfg["args"])
    if mode == "score":
        out = str(Path(out).resolve())
        want.update({"STRATA_FOLLOW": out + ".follow.txt", "STRATA_FOLLOW_LOGPOS": out, "STRATA_LOGPOS_TOPK": "2"})
        if "--prompt-cache" in args:
            i = args.index("--prompt-cache")
            del args[i:i + 2]
        args += ["--prompt-cache", "0"]
    exp = ["--serve"] + [None if (i > 0 and args[i - 1] == "--expert-profile") else x for i, x in enumerate(args)]
    return want, exp


def fc_bad(env, argv, want, exp, sha_ok, out_dir):
    bad = [f"{k}={env.get(k, 'unset')} (want {v})" for k, v in want.items() if env.get(k) != v]
    bad += [f"{k}={env[k]} (not in the config)" for k in sorted(env) if k.startswith("STRATA_") and k not in want]
    got = argv[1:]
    if len(got) != len(exp):
        bad.append(f"{len(got)} args (want {len(exp)})")
    else:
        for g_, e_ in zip(got, exp):
            if e_ is None:
                if not (g_.endswith(".profile.bin") and str(Path(g_).resolve()).startswith(str(Path(out_dir).resolve()))):
                    bad.append(f"--expert-profile {g_} (want this run's fresh copy)")
            elif g_ != e_:
                bad.append(f"arg {g_} (want {e_})")
    if not sha_ok:
        bad.append("the binary's sha256 is not the arm's")
    return bad


def cmd_envfc(a):
    """the engines of one force_check job (gen / score), found under the job's process tree by /proc/PID/exe (never a
    command-line pattern), each checked as it starts; a mismatching one is stopped by its PID before it measures"""
    cfg = json.loads(Path(a.config).read_text())
    sets = dict(x.partition("=")[::2] for x in a.set or [])
    want, exp = fc_expect(cfg, a.mode, a.out, sets)
    exe = os.path.realpath(cfg["exe"])
    seen = {}
    while True:
        done = not alive(a.job)
        for pid in sorted(proc_tree(a.job) | {a.job}):
            if pid in seen:
                continue
            try:
                if os.readlink(f"/proc/{pid}/exe") != exe:
                    continue
                env, argv = proc_env(pid)
                sha_ok = a.sha is None or sha(f"/proc/{pid}/exe") == a.sha
            except OSError:
                continue
            bad = fc_bad(env, argv, want, exp, sha_ok, Path(a.out).parent)
            seen[pid] = bad
            killed = ""
            if bad and a.kill:
                try:
                    os.kill(pid, signal.SIGTERM)
                    killed = "; STOPPED (pid) before it measures"
                except OSError:
                    killed = "; could not stop it"
            print(f"engine pid {pid}: {len(want)} env keys ({a.mode}{', ' + ' '.join(sorted(sets)) if sets else ''})"
                  + (f" -> ENV MISMATCH {', '.join(bad)}{killed}" if bad else " -> ENV OK"), flush=True)
        if done:
            break
        time.sleep(0.2)
    bad_all = [b for v in seen.values() for b in v]
    if not seen:
        line = f"no engine {exe} started in job {a.job}"
    elif bad_all:
        line = f"{sum(1 for v in seen.values() if v)} of {len(seen)} engine start(s) not as configured: " + "; ".join(sorted(set(bad_all)))
    else:
        line = (f"{len(seen)} engine start(s) ({a.mode}): {len(want)} env keys as configured, no other STRATA_*, the args as "
                "force_check.py builds them" + (f", binary {a.sha}" if a.sha else ""))
    ok = len(seen) == 1 and not bad_all
    if len(seen) > 1 and not bad_all:
        line = f"{len(seen)} engine starts in one force_check job (want 1): " + line
    print(("ENV CHECK OK: " if ok else "ENV CHECK FAILED - the run is left out: ") + line)
    gate(a, "PASS" if ok else "FAIL", line[:400])
    return 0 if ok else 1


# ================================================================================================ one run's engine log
def log_facts(text):
    starts = [int(x) for x in START_RE.findall(text)]
    offs = OFF_RE.findall(text)
    adm = [(int(n), int(w)) for n, w in ADM_RE.findall(text)]
    reqs = [(int(n), float(ms), float(t)) for n, ms, t in REQ_RE.findall(text)]
    fatal = [ln for ln in text.splitlines() if FATAL_RE.search(ln)]   # (lines, not matches)
    pcie = PCIE_RE.findall(text)
    return {"starts": starts, "offs": offs, "adm": adm, "reqs": reqs, "fatal": fatal, "pcie": pcie}


def lines_verdict(text, arm):
    f = log_facts(text)
    n = FETCH_N.get(arm)
    bad = []
    if n is None:
        return "FAIL", f"unknown arm {arm}", f
    if f["fatal"]:
        bad.append(f"{len(f['fatal'])} fatal line(s): {f['fatal'][0][:100]}")
    if f["offs"]:
        bad.append(f"'STRATA_ADAPT_FETCH is off ({f['offs'][0][:80]})'")
    if n == 0:
        if f["starts"]:
            bad.append(f"a STRATA_ADAPT_FETCH={f['starts'][0]} start line in an unset arm")
    else:
        if f["starts"] != [n]:
            bad.append(f"start lines {f['starts'] or 'none'} (want one STRATA_ADAPT_FETCH={n} line)")
        tot = sum(x[0] for x in f["adm"])
        if tot < MIN_ADMISSIONS:
            bad.append(f"{tot} admissions in {len(f['adm'])} fetch line(s) (want >= {MIN_ADMISSIONS}: UNEXERCISED)")
    adm = sum(x[0] for x in f["adm"]); win = sum(x[1] for x in f["adm"])
    gen = sum(x[0] for x in f["reqs"]); ms = sum(x[1] for x in f["reqs"])
    info = (f"{len(f['reqs'])} requests, {gen} generated, {1000.0 * gen / ms if ms else 0:.1f} tok/s (engine)"
            + (f", {adm} admissions in {win} windows ({adm / win if win else 0:.2f} per window)" if n else "")
            + (f", PCIe share {f['pcie'][-1]}" if f["pcie"] else ""))
    return ("FAIL" if bad else "PASS"), ("; ".join(bad) + " | " if bad else "") + info, f


def cmd_lines(a):
    text = Path(a.log).read_text(errors="replace") if Path(a.log).exists() else ""
    v, t, _ = lines_verdict(text, a.arm)
    if not text:
        v, t = "FAIL", f"no engine log {a.log}"
    print(f"lines {a.arm}: {v} - {t}")
    gate(a, v, t[:400])
    return 0 if v == "PASS" else 1


def readback(text, scored):
    vl = VLINE_RE.findall(text)
    sums = [tuple(int(x) for x in m) for m in VSUM_RE.findall(text)]
    rbad = RES_BAD_RE.findall(text) + RES_FAIL_RE.findall(text)
    rsum = [(int(w), int(b)) for w, b in RES_SUM_RE.findall(text)]
    starts = [int(x) for x in START_RE.findall(text)]
    r = {"mismatch_lines": len(vl), "summaries": len(sums), "read_back": sums[-1][0] if sums else 0,
         "differ": max((s[1] for s in sums), default=0), "helper": max((s[2] for s in sums), default=0),
         "not_unique": max((s[3] for s in sums), default=0), "pending": max((s[4] for s in sums), default=0),
         "res_bad_lines": len(rbad), "res_windows": rsum[-1][0] if rsum else 0,
         "res_bad_windows": max((b for _, b in rsum), default=0), "scored": scored, "first": (vl + rbad)[:3]}
    fail = r["mismatch_lines"] or r["differ"] or r["helper"] or r["not_unique"] or r["pending"] or r["res_bad_lines"] or r["res_bad_windows"]
    if fail:
        v = "FAIL"
        why = (f"{r['mismatch_lines']} FETCH VERIFY line(s), max differ {r['differ']}, also on a helper {r['helper']}, not unique "
               f"{r['not_unique']}, pending-copy targets {r['pending']}; res check: {r['res_bad_lines']} mismatch or failed "
               f"read-back line(s), {r['res_bad_windows']} window(s) with mismatches")
    elif starts != [2] or not sums or r["read_back"] < MIN_READ_BACK or not rsum or scored < 4:
        v = "NOT DECIDED"
        why = (f"start lines {starts or 'none'}, {len(sums)} summary line(s), {r['read_back']} read back (want >= {MIN_READ_BACK}), "
               f"{len(rsum)} res check summary line(s), {scored} request(s) scored (want >= 4)")
    else:
        v = "PASS"
        why = (f"{r['read_back']} admitted slots read back, 0 differ, 0 also on a helper, 0 slots not unique, 0 pending-copy "
               f"targets; residency tables compared before {r['res_windows']} windows, 0 mismatches")
    r.update(verdict=v, why=why)
    return r


def cmd_verify(a):
    text = Path(a.log).read_text(errors="replace") if Path(a.log).exists() else ""
    scored = 0
    if a.meta and Path(a.meta).exists():
        scored = len(json.loads(Path(a.meta).read_text()).get("items", []))
    r = readback(text, scored)
    if a.json:
        Path(a.json).write_text(json.dumps(r, indent=1) + "\n")
    print(f"read-back VF: {r['verdict']} - {r['why']}")
    gate(a, r["verdict"].replace(" ", "-"), r["why"][:400])
    return 0 if r["verdict"] == "PASS" else 1


def cmd_subset(a):
    """the read-back's SET: the first N items of SET.json (the same continuations)"""
    st = json.loads(Path(a.set).read_text())
    st["items"] = st["items"][:a.n]
    st["subset_of"] = str(a.set)
    Path(a.out).write_text(json.dumps(st))
    print(f"subset {a.out}: {len(st['items'])} items of {a.set}")
    return 0 if len(st["items"]) == a.n else 1


def cmd_setcheck(a):
    """gen's SET.json: every corpus item there, in order, each with a continuation of the asked length"""
    rows, bad = corpus_check(a.corpus)
    try:
        st = json.loads(Path(a.set).read_text())
        items = st["items"]
    except (OSError, ValueError, KeyError) as e:
        items, bad = [], bad + [f"SET.json unreadable ({e})"]
    want_new = int(GEN_ARGS[GEN_ARGS.index("--new") + 1])
    ids = [it.get("id") for it in items]
    if ids != [r["id"] for r in rows]:
        bad.append(f"items {ids[:4]}... are not the corpus ({len(ids)} of {len(rows)})")
    short = [it["id"] for it in items if len(it.get("cont", [])) < want_new // 2]
    if short:
        bad.append(f"{len(short)} item(s) with under {want_new // 2} forced tokens: {', '.join(short[:4])}")
    for it, r in zip(items, rows):
        if it.get("prompt") != r["ids"]:
            bad.append(f"{it.get('id')}: the prompt is not the corpus's")
            break
    tok = sum(len(it.get("cont", [])) for it in items)
    line = (f"SET OK: {len(items)} items, {tok} forced tokens" if not bad else "SET CHECK FAILED: " + "; ".join(bad))
    print(line)
    gate(a, "FAIL" if bad else "PASS", line[:400])
    return 1 if bad else 0


# ================================================================================================ ctest
TOK_RE = re.compile(r'"((?:[^"\\]|\\.)*)"')
ADD_RE = re.compile(r"^add_test\(\[=\[(.+?)\]=\]\s*(.*)\)\s*$")


def ctest_entries(build):
    """the registered tests of BUILD's top-level CTestTestfile.cmake (read only): name, program (the binary a `cmake -E env`
    wrapper runs)"""
    out = []
    f = Path(build) / "CTestTestfile.cmake"
    for line in f.read_text(errors="replace").splitlines():
        m = ADD_RE.match(line.strip())
        if not m:
            continue
        argv = [re.sub(r"\\(.)", r"\1", x) for x in TOK_RE.findall(m.group(2))]
        prog = argv[0] if argv else ""
        if prog.endswith("/cmake") and argv[1:3] == ["-E", "env"]:
            rest = argv[3:]
            while rest and ("=" in rest[0].split("/")[0] or rest[0].startswith("--unset")):
                rest.pop(0)
            prog = rest[0] if rest else ""
        out.append({"name": m.group(1), "program": prog, "argv": argv})
    return out


def needs_cuda(prog):
    """True: the program carries the CUDA runtime (a CUDA fat binary or the driver's library name) - it may use a GPU"""
    try:
        b = Path(prog).read_bytes()
    except OSError:
        return None
    return b".nv_fatbin" in b or b"libcuda.so" in b or b"libcudart.so" in b


def cmd_ctestsplit(a):
    ents = ctest_entries(a.build)
    cpu, gpu, other = [], [], []
    for e in ents:
        p = e["program"]
        if p and Path(p).is_file() and os.access(p, os.X_OK) and not re.search(r"python[0-9.]*$|/node$|/sh$|/bash$", p):
            nc = needs_cuda(p)
            (gpu if nc else cpu).append(e)
        else:
            other.append(e)   # an interpreter or a wrapper script: CPU, run with no GPU visible
    Path(a.out_cpu).write_text("".join(e["name"] + "\n" for e in cpu + other))
    Path(a.out_gpu).write_text("".join(e["name"] + "\n" for e in gpu))
    if a.json_out:
        Path(a.json_out).write_text(json.dumps({"cpu": cpu, "gpu": gpu, "interpreted": other}, indent=1) + "\n")
    line = (f"ctestsplit {a.build}: {len(ents)} registered entries = {len(cpu) + len(other)} without the CUDA runtime "
            f"({len(other)} interpreted) + {len(gpu)} with it")
    print(line)
    gate(a, "PASS" if ents else "FAIL", line[:300])
    return 0 if ents else 1


CTLOG_RE = re.compile(r"^\s*\d+/\d+ Test\s+#\d+: (\S+) \.*\s*(\*\*\*)?([A-Za-z][^\n]*?)\s+[0-9.]+ sec\s*$", re.M)


def ctest_log_status(log):
    """{name: pass / skip / fail} from ctest's own "N/M Test #k: NAME .... STATUS  T sec" lines: Passed = pass,
    ***Skipped = skip, any other printed status (***Failed, ***Timeout, ***Exception, ***Not Run ...) = fail. A test that
    was running when `timeout` cut ctest has no such line (not run)"""
    out = {}
    text = Path(log).read_text(errors="replace") if Path(log).exists() else ""
    for name, stars, status in CTLOG_RE.findall(text):
        st = status.strip()
        out[name] = "pass" if (st == "Passed" and not stars) else ("skip" if st.startswith("Skipped") else "fail")
    return out


def junit_status(junit):
    """{name: pass / skip / fail} from ctest's --output-junit file (None when it is missing or does not parse): status
    run + <failure> = fail; notrun / disabled = skip only with a <skipped message="SKIP_..."> (SKIP_RETURN_CODE,
    SKIP_REGULAR_EXPRESSION), else fail (an executable that could not start)"""
    import xml.etree.ElementTree as ET
    if not Path(junit).exists():
        return None
    try:
        root = ET.parse(junit).getroot()
    except ET.ParseError:
        return None
    res = {}
    for tc in root.iter("testcase"):
        st = tc.get("status", "run")
        sk = tc.find("skipped")
        if tc.find("failure") is not None or st == "fail":
            res[tc.get("name")] = "fail"
        elif st in ("notrun", "disabled") or sk is not None:
            msg = (sk.get("message") if sk is not None else "") or ""
            res[tc.get("name")] = "skip" if msg.startswith("SKIP_") else "fail"
        else:
            res[tc.get("name")] = "pass"
    return res


def junit_counts(junit, names, log=None):
    """pass / skip / fail / notrun over NAMES: junit.xml first; a name missing there (or the whole file missing: a run
    cut by the cap's `timeout` writes none) is taken from ctest.log's own status lines; a name in neither = not run"""
    ju = junit_status(junit)
    lg = ctest_log_status(log) if log else {}
    c = {"pass": 0, "skip": 0, "fail": 0, "notrun": 0, "total": len(names), "fails": [], "notrun_names": [],
         "source": "junit.xml" if ju is not None else ("ctest.log (no junit.xml)" if lg else "none")}
    for n in names:
        s = (ju or {}).get(n) or lg.get(n)
        if s is None:
            c["notrun"] += 1
            c["notrun_names"].append(n)
        else:
            c[s] += 1
            if s == "fail":
                c["fails"].append(n)
    return c


def cmd_parity(a):
    names = [x for x in Path(a.names).read_text().split() if x]
    c = junit_counts(Path(a.dir) / "junit.xml", names, Path(a.dir) / "ctest.log")
    c["label"] = a.label
    (Path(a.dir) / "counts.json").write_text(json.dumps(c) + "\n")
    txt = (f"{a.label}: {c['pass']} pass / {c['skip']} skip / {c['fail']} fail / {c['notrun']} not run of {c['total']}"
           + (f"; failed: {', '.join(c['fails'][:8])}" if c["fails"] else "")
           + (f"; not run: {', '.join(c['notrun_names'][:6])}" if c["notrun"] else "")
           + ("" if c["source"] == "junit.xml" else f" [from {c['source']}]"))
    v = "FAIL" if c["fail"] else ("NOT-DECIDED" if c["notrun"] or c["total"] == 0 or c["pass"] == 0 else "PASS")
    (Path(a.dir) / "results.txt").write_text(txt + "\n")
    print(f"parity {txt} -> {v}")
    gate(a, v, txt[:400])
    return 0


def serve_status(path):
    """(status, text) of the server suite's -v output: failures only in KNOWN_SERVE_FAILS (work/r23/switch-gap/switch_rules.py's
    rule, copied)"""
    t = Path(path).read_text(errors="replace") if Path(path).exists() else ""
    ran = re.search(r"^Ran (\d+) tests?", t, re.M)
    bad = sorted(set(re.findall(r"^(?:FAIL|ERROR): (\S+)", t, re.M)))
    unknown = [b for b in bad if b not in KNOWN_SERVE_FAILS]
    m_sk = re.search(r"^(?:OK|FAILED) \((?:[^)]*?)skipped=(\d+)", t, re.M)   # unittest's own count (both quote forms)
    sk = int(m_sk.group(1)) if m_sk else len(re.findall(r"skipped (?:'[^']*'|\"[^\"]*\")", t))
    txt = (f"{ran.group(1) if ran else '?'} tests, {len(bad)} failed or erred"
           + (f" (known: {', '.join(sorted(set(bad) & KNOWN_SERVE_FAILS))})" if set(bad) & KNOWN_SERVE_FAILS else "")
           + (f"; NEW: {', '.join(unknown)}" if unknown else "") + f"; {sk} skipped")
    if not ran:
        return "NOT DECIDED", "no 'Ran N tests' line (not run, cut or crashed): " + txt
    return ("FAIL" if unknown else "PASS"), txt


def node_status(serve_out, node_check):
    """(status, text): the node tests ran inside the server suite and node --check app.js gave rc 0 (switch_rules.py's rule)"""
    t = Path(serve_out).read_text(errors="replace") if Path(serve_out).exists() else ""
    nc = Path(node_check).read_text(errors="replace").strip().splitlines() if Path(node_check).exists() else []
    rc = re.match(r"^rc (\d+)", nc[-1]) if nc else None
    skipped = len(re.findall(re.escape(f"skipped '{NODE_SKIP}'"), t))
    web = re.findall(r"^test_\w+ \((?:serve\.)?test_web_\w+\.[^)]*\) \.\.\. ?(.*)$", t, re.M)
    ran_node = sum(1 for x in web if NODE_SKIP not in x and not x.startswith("skipped"))
    txt = (f"node --check app.js rc {rc.group(1) if rc else '?'}; {ran_node} web / node test(s) ok, {skipped} skipped for "
           f"'{NODE_SKIP}'")
    if rc and rc.group(1) != "0":
        return "FAIL", txt
    if not rc or not re.search(r"^Ran \d+ tests?", t, re.M):
        return "NOT DECIDED", txt + " (not run)"
    if skipped or not ran_node:
        return "NOT DECIDED", txt + " (the node tests did not run)"
    return "PASS", txt


def cmd_servetests(a):
    s, t = serve_status(a.file)
    print(f"servetests: {t} -> {s}")
    gate(a, s.replace(" ", "-"), t[:300])
    return 0


def cmd_nodecheck(a):
    s, t = node_status(a.serve_out, a.node_check)
    print(f"node: {t} -> {s}")
    gate(a, s.replace(" ", "-"), t[:300])
    return 0


# ================================================================================================ the frozen rules
FROZEN = ["work/r23/pr-afetch-gap/pr_rules.py", "work/r23/pr-afetch-gap/gap-pr-afetch.sh", "work/r23/pr-afetch-gap/corpus.jsonl",
          "strata-pr-afetch/tools/force_check.py", "results/r23/port-0213/gate/configs/ST.json", "bringup/lib/exact7.sh",
          "bringup/lib/run.sh", "bringup/lib/guard.py", "bringup/lib/kcheck.sh", "bringup/lib/p0_table.py", "work/r22/port_gap4.sh",
          "work/r23/afetch-gap/afetch_rules.py", "work/r23/basalt_rules.py", "work/r23/basalt_fix_rules.py",
          "work/r23/sampled-qwen/sq.py", "strata-pr-afetch/serve/frontend.py", "strata-pr-afetch/tools/strata_tokenizer.py",
          "work/r23/gate-0213/gate0213_rules.py", "work/r23/port0211_rules.py", "work/r22/g17_rules.py",
          "engine-pr-afetch/strata"]


def rules_text():
    lines = [__doc__.rstrip(), "", f"constants: GEN_ARGS {' '.join(GEN_ARGS)}; N_ITEMS {N_ITEMS}; VF_ITEMS {VF_ITEMS}; ARMS "
             + json.dumps(ARMS) + f"; E7_REF {E7_REF}; MIN_ADMISSIONS {MIN_ADMISSIONS}; MIN_READ_BACK {MIN_READ_BACK}",
             "", "the files the gap runs or reads, sha256 at the freeze (each file's own sha covers its code, not only this text):"]
    for f in FROZEN:
        p = WS / f
        lines.append(f"  {f} {sha(p, 16) if p.exists() else 'MISSING'}")
    return "\n".join(lines) + "\n"


def cmd_rules(a):
    t = rules_text()
    Path(a.out).write_text(t)
    print(f"rules frozen: {a.out} sha {hashlib.sha256(t.encode()).hexdigest()[:12]}")
    return 0


def changed_files(o):
    p = Path(o) / "rules.txt"
    if not p.exists():
        return ["rules.txt missing"]
    out = []
    for line in p.read_text(errors="replace").split("not only this text):", 1)[-1].splitlines():
        m = re.match(r"^  (\S+) ([0-9a-f]{16}|MISSING)$", line)
        if not m:
            continue
        f = WS / m.group(1)
        now = sha(f, 16) if f.exists() else "MISSING"
        if now != m.group(2):
            out.append(f"{m.group(1)} ({m.group(2)} at the freeze, {now} now)")
    return out


# ================================================================================================ the decision
LEFT_OUT = ("foreign", "swap", "timeout", "fatal", "void", "mem")


def run_counts(g, tag):
    """(counts, why): a run counts when rc / env / line PASS and no foreign / swap / timeout / fatal FAIL"""
    why = []
    for k in ("rc", "env", "line"):
        s = g.get(f"{k}_{tag}", ("", ""))[0]
        if s != "PASS":
            why.append(f"{k}_{tag} {s or 'not written'}")
    for k in LEFT_OUT:
        if g.get(f"{k}_{tag}", ("", ""))[0] == "FAIL":
            why.append(f"{k}_{tag} FAIL")
    if "kstop" in g:
        why.append("the kernel-error stop")
    return not why, "; ".join(why)


def gen_counts(g):
    ok, why = run_counts(g, "gen")
    if g.get("set_gen", ("", ""))[0] != "PASS":
        ok, why = False, (why + "; " if why else "") + f"set_gen {g.get('set_gen', ('not written',))[0]}"
    return ok, why


def cmd_counts(a):
    """exit 0 when the run TAG counts by the gates so far (gen: also set_gen PASS) - the driver starts the score runs only
    when gen counts"""
    g = read_gates(a.gates_file)
    ok, why = gen_counts(g) if a.tag == "gen" else run_counts(g, a.tag)
    print(f"counts {a.tag}: {'yes' if ok else 'NO - ' + why}")
    return 0 if ok else 1


def fc_check(fc, o, cand, stock=("U1", "U2")):
    arms = [fc.load_arm(str(Path(o) / "fc" / f"{s}.tsv")) for s in stock]
    c = fc.load_arm(str(Path(o) / "fc" / f"{cand}.tsv"))
    return fc.check(arms, c)


def decide(o, fc_path=None):
    o = Path(o)
    g = read_gates(o / "gates.txt")
    d = {"lines": [], "flags": [], "fc": {}, "runs": {}}
    L = d["lines"]
    L.append("PR GAP (work/r23/pr-afetch-gap/gap-pr-afetch.sh; rules pr_rules.py): upstream main + the PR's patch "
             "(engine-pr-afetch) on the helper-cache config (configs/FC.json); information for the PR, nothing switches")
    ch = changed_files(o)
    if ch:
        d["flags"].append("files changed since the freeze: " + "; ".join(ch))
    # G: GPU tests
    gs = g.get("gpu_tests", ("NOT-RUN", "the GPU tests did not run"))
    gw = [f"{k}_gpu FAIL" for k in ("foreign", "swap", "mem", "timeout") if g.get(f"{k}_gpu", ("", ""))[0] == "FAIL"]
    if "kstop" in g:
        gw.append("the kernel-error stop")
    gstat = "NOT-DECIDED" if (gw and gs[0] != "NOT-RUN") else gs[0]
    gtext = gs[1] + (f" (the watch: {', '.join(gw)} - the counts are not judged)" if gw else "")
    d["gpu"] = {"status": gstat, "text": gtext, "watch": gw}
    L.append(f"G upstream's GPU ctest entries: {gstat} - {gtext}")
    # E: exact7 (INFO)
    e7 = g.get("e7_pr", ("NOT-RUN", ""))
    why7 = e7[1]
    m7 = re.search(r"(\d|\?)/7, slots (MATCHED|DIFFER|\?)", why7)
    n7, sl7 = (m7.group(1), m7.group(2)) if m7 else ("?", "?")
    bad7 = [f"{k}_e7pr FAIL" for k in LEFT_OUT + ("rc",) if g.get(f"{k}_e7pr", ("", ""))[0] == "FAIL"]
    if g.get("env_pr_e7", ("", ""))[0] != "PASS":
        bad7.append(f"env_pr_e7 {g.get('env_pr_e7', ('not written',))[0]}")
    if "kstop" in g:
        bad7.append("the kernel-error stop")
    if e7[0] == "NOT-RUN" or bad7:
        e7line = f"NOT DECIDED ({why7 or 'not run'}{'; the run was left out: ' + ', '.join(bad7) if bad7 and e7[0] != 'NOT-RUN' else ''})"
    elif n7 == "7" and sl7 == "MATCHED":
        e7line = f"bit-identical to stock v0.2.13 ({why7}; against {E7_REF})"
    elif n7 != "?" and sl7 == "MATCHED":
        e7line = f"differs from stock v0.2.13 ({why7}): upstream main moved too since v0.2.13 - not decided whether by the patch"
    else:
        e7line = f"NOT DECIDED ({why7 or 'no exact7 summary'}: the slot counts must match - the slot-pin rule)"
    d["exact7"] = e7line
    L.append(f"E exact7, STRATA_ADAPT_FETCH unset (INFO): {e7line}")
    # FC: the runs
    for t in ("gen", "VF", "U1", "F1", "F2", "U2", "FAULT"):
        ok, why = gen_counts(g) if t == "gen" else run_counts(g, t)
        d["runs"][t] = {"counts": ok, "why": why, "line": g.get(f"line_{t}", ("", ""))[1]}
    fc = None
    try:
        fc = fct(fc_path)
    except Exception as e:   # (the decision still writes what it can)
        d["flags"].append(f"force_check.py could not be loaded: {e}")
    stock_ok = d["runs"]["gen"]["counts"] and d["runs"]["U1"]["counts"] and d["runs"]["U2"]["counts"]
    for x in ("F1", "F2", "FAULT"):
        if not stock_ok or not d["runs"][x]["counts"] or fc is None:
            short = [t for t in ("gen", "U1", "U2", x) if not d["runs"][t]["counts"]]
            d["fc"][x] = {"verdict": "NOT DECIDED", "why": "left out or not run: " + (", ".join(
                f"{t} ({d['runs'][t]['why']})" for t in short) or "force_check.py not loadable")}
            continue
        try:
            r = fc_check(fc, o, x)
            d["fc"][x] = dict(r, why="")
        except (SystemExit, Exception) as e:
            d["fc"][x] = {"verdict": "NOT DECIDED", "why": f"force_check check failed: {e}"}
    fault = d["fc"]["FAULT"]
    harness = ("HARNESS OK (the planted fault was REJECTED)" if fault.get("verdict") == "REJECT" else
               ("NOT RUN" if fault.get("verdict") == "NOT DECIDED" else f"HARNESS BLIND (the planted fault gave {fault.get('verdict')})"))
    if harness.startswith("HARNESS BLIND"):
        d["flags"].append("force_check did not reject the planted fault: its F1 / F2 verdicts are not shown sensitive")
    d["harness"] = harness
    for x in ("F1", "F2"):
        r = d["fc"][x]
        if "mismatch_rate_cand_pct" in r:
            L.append(f"FC {x} (STRATA_ADAPT_FETCH={x[1]}) vs unset U1 + U2: {r['verdict']} - mismatch {r['mismatch_rate_cand_pct']} % vs "
                     f"{' / '.join(str(v) for v in r['mismatch_rate_stock_arms_pct'])} %, {r['diff_pts']:+.3f} pt (90 % CI "
                     f"{r['diff_ci90_pts'][0]:+.3f}..{r['diff_ci90_pts'][1]:+.3f}), rate rule {r['rate_rule']}, events {r['events_cand']} "
                     f"vs {r['events_stock_arms']} (p {r['events_p']}), {r['tokens_cand']} tokens over {r['requests']} requests"
                     f" | {d['runs'][x]['line'][:200]}")
        else:
            L.append(f"FC {x} (STRATA_ADAPT_FETCH={x[1]}): {r['verdict']} - {r['why']}")
    L.append(f"FC harness (unset + STRATA_FORCE_FAULT=7:0.3 must be REJECTED): {harness}"
             + (f" - mismatch {fault['mismatch_rate_cand_pct']} %, {fault['verdict']}" if "mismatch_rate_cand_pct" in fault else
                (f" - {fault.get('why')}" if fault.get("why") else "")))
    for t in ("U1", "U2"):
        L.append(f"  (info) {t}: {'counts' if d['runs'][t]['counts'] else 'LEFT OUT (' + d['runs'][t]['why'] + ')'} | {d['runs'][t]['line'][:220]}")
    # VF: the read-back
    vf = {}
    vp = o / "fc" / "verify-VF.json"
    if vp.exists():
        vf = json.loads(vp.read_text())
    vok, vwhy = run_counts(g, "VF")
    if not vf:
        vline = f"NOT DECIDED (not run{'; ' + vwhy if vwhy else ''})"
    elif vf.get("verdict") == "FAIL":
        vline = f"FAIL - {vf['why']}"
    elif not vok:
        vline = f"NOT DECIDED (the run was left out: {vwhy}; {vf.get('why')})"
    else:
        vline = f"{vf['verdict']} - {vf['why']}"
    d["readback"] = vline
    L.append(f"VF read-back (STRATA_ADAPT_FETCH=2 + STRATA_ADAPT_FETCH_VERIFY=1 + STRATA_ADAPT_CHECKRES=1, first {VF_ITEMS} items): {vline}")
    for f in d["flags"]:
        L.append(f"FLAG: {f}")
    ka = g.get("kcheck_after", ("", ""))
    if "kstop" in g or g.get("kfail", ("", ""))[0] == "FAIL" or ka[0] == "FAIL":
        L.append("KERNEL: a kernel error or a failed kernel check during or after the gap - read the gates before using any line")
    L.append("NOTHING SWITCHES: information for the PR text (results/r23/pr-afetch/PR-TEXT.txt's placeholder).")
    rl = (f"GPU tests {gs[0]}; exact7 {e7line.split(' (')[0]}; force_check F1 {d['fc']['F1']['verdict']}, F2 {d['fc']['F2']['verdict']}, "
          f"{harness.split(' (')[0]}; read-back {vline.split(' - ')[0].split(' (')[0]}")
    (o / "decision.txt").write_text("\n".join(L) + "\n")
    (o / "decision.json").write_text(json.dumps(d, indent=1, default=str) + "\n")
    (o / "result-line.txt").write_text(rl + "\n")
    return d, rl


def cmd_decide(a):
    d, rl = decide(a.outdir, a.fc)
    if not a.quiet:
        print((Path(a.outdir) / "decision.txt").read_text(), end="")
    print(rl)
    return 0


# ================================================================================================ selftest
def cmd_selftest(a):
    import random, shutil, tempfile
    st = Path(a.dir)
    if st.exists():
        shutil.rmtree(st)
    st.mkdir(parents=True)
    fails = []

    def ok(c, what):
        if not c:
            fails.append(what)
    n = 0
    # 1 the corpus: the reviewed file matches what `corpus` builds now
    rows, bad = corpus_check(CORPUS)
    ok(not bad, f"corpus.jsonl: {bad}"); n += 1
    ok([r["id"] for r in rows] == [r["id"] for r in build_corpus()] and all(
        r["sha"] == b["sha"] for r, b in zip(rows, build_corpus())), "corpus.jsonl = what `corpus` builds from the prompt files"); n += 1
    ok(sum(1 for r in rows if r["kind"] == "chat") == 11 and sum(1 for r in rows if r["kind"] == "long") == 3, "11 chat + 3 long"); n += 1
    ok(all(r["tokens"] > 14000 for r in rows if r["kind"] == "long") and all(r["ids"][-4:] == THINK_OFF_TAIL for r in rows if r["kind"] == "long"),
       "the long items: > 14K tokens each, thinking off"); n += 1
    tr = [dict(r) for r in rows]; tr[-1] = dict(tr[-1], ids=tr[-1]["ids"][:-4])
    tr[-1]["tokens"] = len(tr[-1]["ids"]); tr[-1]["sha"] = hashlib.sha256(",".join(map(str, tr[-1]["ids"])).encode()).hexdigest()[:12]
    (st / "c.jsonl").write_text("".join(json.dumps(x) + "\n" for x in tr))
    ok(any("thinking-off generation prompt" in b for b in corpus_check(st / "c.jsonl")[1]), "a long item without the generation prompt is caught"); n += 1
    # 2 the config: built from the real ST.json; a tampered one is caught
    base, out = make_cfg(BASE_CFG, ENGINE / "strata", st / "logs")
    ok(not cfg_problems(base, out, None), f"FC from ST.json: {cfg_problems(base, out, None)}"); n += 1
    t = json.loads(json.dumps(out)); t["env"]["STRATA_ADAPT_FETCH"] = "2"
    ok(any("STRATA_ADAPT_FETCH" in b for b in cfg_problems(base, t, None)), "a fetch key in the base env is caught"); n += 1
    t = json.loads(json.dumps(out)); t["args"] = [x for x in t["args"]] + ["--adapt-swaps", "0"]
    ok(any("--adapt-swaps" in b or "args differs" in b for b in cfg_problems(base, t, None)), "--adapt-swaps 0 is caught"); n += 1
    t = json.loads(json.dumps(out)); i = t["args"].index("--expert-cache-device1"); del t["args"][i:i + 2]
    ok(any("helper" in b for b in cfg_problems(base, t, None)), "no helper cache is caught"); n += 1
    # 3 the force_check engine's expected env / args, on synthetic readings
    od = st / "fc"; od.mkdir()
    want, exp = fc_expect(out, "score", od / "F2.tsv", {"STRATA_ADAPT_FETCH": "2"})
    good_env = dict(want, PATH="/usr/bin", LD_LIBRARY_PATH="x")
    argv = [out["exe"]] + [str(od / "F2.tsv.profile.bin") if e is None else e for e in exp]
    ok(not fc_bad(good_env, argv, want, exp, True, od), f"a correct score engine passes: {fc_bad(good_env, argv, want, exp, True, od)}"); n += 1
    e2 = dict(good_env, STRATA_MON_GPU="1")
    ok(fc_bad(e2, argv, want, exp, True, od), "a stray STRATA_* key fails"); n += 1
    e3 = dict(good_env); e3.pop("STRATA_ADAPT_FETCH")
    ok(fc_bad(e3, argv, want, exp, True, od), "a missing fetch key fails"); n += 1
    a3 = list(argv); a3[a3.index("--expert-profile") + 1] = out["profile_src"]
    ok(fc_bad(good_env, a3, want, exp, True, od), "the shared profile (not the fresh copy) fails"); n += 1
    ok(fc_bad(good_env, argv[:-2], want, exp, True, od), "a missing --prompt-cache 0 fails"); n += 1
    ok(fc_bad(good_env, argv, want, exp, False, od), "a wrong binary fails"); n += 1
    wg, eg = fc_expect(out, "gen", od / "SET.json", {})
    ok("STRATA_FOLLOW" not in wg and eg[-2:] != ["--prompt-cache", "0"], "gen has no forcing keys"); n += 1
    # 4 the engine-log rules
    ban = lambda k: f"strata serve: STRATA_ADAPT_FETCH={k}: the PCIe share takes each layer's most-routed misses and admits those routed >= 1.00 and 0.50 more than a resident one"
    req = "strata serve: prompt 140 tokens = 0 reused + 140 read in 50 ms (2800.0 tok/s), 500 generated in 3500 ms (142.9 tok/s), drafts accepted 300 of 400, 0 checkpoints"
    fl = lambda n_, w: f"strata serve: fetch: {n_} admissions in {w} windows ({n_ / w:.2f} per window)"
    ok(lines_verdict(f"{ban(2)}\n{req}\n{fl(900, 160)}\n", "F2")[0] == "PASS", "F2 with its line and admissions passes"); n += 1
    ok(lines_verdict(f"{ban(1)}\n{req}\n{fl(900, 160)}\n", "F2")[0] == "FAIL", "F2 with a =1 line fails"); n += 1
    ok(lines_verdict(f"{ban(2)}\n{req}\n{fl(40, 160)}\n", "F2")[0] == "FAIL", "F2 under 100 admissions = unexercised"); n += 1
    ok(lines_verdict(f"strata serve: STRATA_ADAPT_FETCH is off (helper GPUs)\n{req}\n", "F1")[0] == "FAIL", "'is off' fails"); n += 1
    ok(lines_verdict(f"{req}\n", "U1")[0] == "PASS", "an unset arm without a fetch line passes"); n += 1
    ok(lines_verdict(f"{ban(2)}\n{req}\n", "U2")[0] == "FAIL", "an unset arm with a fetch line fails"); n += 1
    ok(lines_verdict(f"{req}\nstrata: fatal GPU error: x\n", "U1")[0] == "FAIL", "a fatal line fails"); n += 1
    ok("1 fatal line(s)" in lines_verdict(f"{req}\nstrata: fatal GPU error: an illegal memory access\n", "U1")[1], "one line with two fatal words counts once"); n += 1
    ok(lines_verdict(f"{req}\n", "FAULT")[0] == "PASS" and lines_verdict(f"{req}\n", "gen")[0] == "PASS", "FAULT / gen unset"); n += 1
    # 5 the read-back
    vs = lambda r_, d_: f"strata serve: fetch verify: {r_} admitted slots read back, {d_} differ, 0 also on a helper, 0 slots not unique, 0 pending-copy targets"
    rs = lambda w, b: f"strata serve: res check: {w} windows, {b} with mismatches (0 entries), 0 layer-windows with CPU experts and no activation published"
    ok(readback(f"{ban(2)}\n{vs(500, 0)}\n{vs(9000, 0)}\n{rs(256, 0)}\n", 10)["verdict"] == "PASS", "a clean read-back passes"); n += 1
    ok(readback(f"{ban(2)}\n{vs(9000, 1)}\n{rs(256, 0)}\n", 10)["verdict"] == "FAIL", "a differing slot fails"); n += 1
    ok(readback(f"{ban(2)}\n{vs(9000, 0)}\nstrata serve: FETCH VERIFY slot 3 is held by 2 entries\n{rs(256, 0)}\n", 10)["verdict"] == "FAIL", "a mismatch line fails"); n += 1
    ok(readback(f"{ban(2)}\n{vs(9000, 0)}\n{rs(256, 1)}\n", 10)["verdict"] == "FAIL", "a res-check mismatch fails"); n += 1
    ok(readback(f"{ban(2)}\n{vs(50, 0)}\n{rs(256, 0)}\n", 10)["verdict"] == "NOT DECIDED", "too few slots = not decided"); n += 1
    ok(readback(f"{ban(2)}\n{vs(9000, 0)}\n", 10)["verdict"] == "NOT DECIDED", "no res-check line = not decided"); n += 1
    ok(readback(f"{ban(2)}\n{vs(9000, 0)}\n{rs(256, 0)}\n", 2)["verdict"] == "NOT DECIDED", "too few requests = not decided"); n += 1
    # 6 ctest: junit counts (a stored real file) and the split on two real binaries
    sj = WS / "results/r23/port-0213/switch-gap/c1/gpu"
    if (sj / "junit.xml").exists():
        names = [x for x in (sj / "names.txt").read_text().split() if x]
        c = junit_counts(sj / "junit.xml", names + ["no_such_test"])
        ok(c["pass"] == 88 and c["skip"] == 1 and c["fail"] == 0 and c["notrun"] == 1, f"stored junit: {c}"); n += 1
    ok(needs_cuda("/bin/true") is False, "/bin/true has no CUDA runtime"); n += 1
    eng = WS / "engine-r23afetch/strata"
    if eng.exists():
        ok(needs_cuda(eng) is True, "the engine has the CUDA runtime"); n += 1
    ok(serve_status(WS / "results/r23/port-0213/switch-gap/c1/servetests.txt")[0] == "PASS", "the stored server suite passes"); n += 1
    # 7 the decision on synthetic force_check arms (force_check.py's own check) and synthetic gates
    fc = fct()
    rng = random.Random(3)
    sset = {"items": []}
    for q in range(12):
        prompt = [248045, 1000 + q, 198]
        cont = [rng.randrange(1000, 2000) for _ in range(200)]
        sset["items"].append({"id": f"r{q}", "kind": "chat", "prompt": prompt, "cont": cont})
    (od / "SET.json").write_text(json.dumps(sset))

    def arm(name, p_mis, p_big=0.0):
        lines, meta = [], []
        for it in sset["items"]:
            ids = it["prompt"] + it["cont"]
            P = len(it["prompt"])
            n0 = len(lines)
            for pos in range(P - 1, len(ids) - 1):
                tgt = ids[pos + 1]
                if rng.random() < p_mis:
                    am, lp_am = tgt + 1, -0.1
                    lp_t = lp_am - (rng.uniform(1.5, 3.0) if rng.random() < p_big else rng.uniform(0.0, 0.3))
                    lp2 = (tgt, lp_t)
                else:
                    am, lp_t, lp_am = tgt, -0.05, -0.05
                    lp2 = (tgt + 7, -3.0)
                lines.append(f"{pos}\t{tgt}\t{lp_t:.4f}\t{am}\t{lp_am:.4f}\t0\t0\t0\t{am}:{lp_am:.4f}\t{lp2[0]}:{lp2[1]:.4f}")
            meta.append({"id": it["id"], "kind": "chat", "first_line": n0, "end_line": len(lines), "prompt_len": P, "ids": ids})
        (od / f"{name}.tsv").write_text("\n".join(lines) + "\n")
        (od / f"{name}.tsv.meta.json").write_text(json.dumps({"items": meta}))
    for nm, pm, pb in (("U1", 0.025, 0.0), ("U2", 0.025, 0.0), ("F1", 0.026, 0.0), ("F2", 0.025, 0.0), ("FAULT", 0.06, 0.6)):
        arm(nm, pm, pb)
    G = st / "gates.txt"
    gl = ["gpu_tests PASS gpu: 120 pass / 3 skip / 0 fail / 0 not run of 123", "e7_pr PASS exact7 x: 7/7, slots MATCHED",
          "env_pr_e7 PASS 7 engine start(s)", "set_gen PASS SET OK"]
    for t in ("gen", "VF", "U1", "F1", "F2", "U2", "FAULT"):
        gl += [f"rc_{t} PASS rc 0", f"env_{t} PASS ok", f"line_{t} PASS 12 requests"]
    G.write_text("\n".join(gl) + "\n")
    (od / "verify-VF.json").write_text(json.dumps(dict(readback(f"{ban(2)}\n{vs(9000, 0)}\n{rs(512, 0)}\n", 10))))
    Path(st / "rules.txt").write_text(rules_text())
    d, rl = decide(st)
    ok(d["fc"]["FAULT"]["verdict"] == "REJECT" and d["harness"].startswith("HARNESS OK"), f"the planted fault is REJECTED: {d['fc']['FAULT']}"); n += 1
    ok(d["fc"]["F2"]["verdict"] in ("PASS", "INCONCLUSIVE") and d["fc"]["F1"]["verdict"] != "REJECT", f"a level arm is not rejected: {d['fc']['F2'].get('verdict')}"); n += 1
    ok(d["readback"].startswith("PASS") and d["exact7"].startswith("bit-identical"), f"read-back / exact7 lines: {d['readback']} | {d['exact7']}"); n += 1
    ok(rl.startswith("GPU tests PASS") and "read-back PASS" in rl, f"result line: {rl}"); n += 1
    # a left-out stock arm: both candidates NOT DECIDED; a left-out F1 only F1
    G.write_text("\n".join(gl + ["swap_U2 FAIL VmSwap > 0"]) + "\n")
    d, rl = decide(st)
    ok(d["fc"]["F1"]["verdict"] == "NOT DECIDED" and d["fc"]["F2"]["verdict"] == "NOT DECIDED", "a left-out U2: F1 / F2 not decided"); n += 1
    G.write_text("\n".join(gl + ["foreign_F1 FAIL seen", "timeout_VF FAIL past"]) + "\n")
    d, rl = decide(st)
    ok(d["fc"]["F1"]["verdict"] == "NOT DECIDED" and d["fc"]["F2"]["verdict"] != "NOT DECIDED", "a left-out F1: only F1 not decided"); n += 1
    ok(d["readback"].startswith("NOT DECIDED"), f"a left-out VF: the read-back not decided ({d['readback']})"); n += 1
    G.write_text("\n".join(gl + ["e7_pr FAIL exact7 x: 5/7, slots MATCHED"]) + "\n")
    d, rl = decide(st)
    ok(d["exact7"].startswith("differs"), "exact7 5/7 = differs (INFO)"); n += 1
    G.write_text("\n".join([x for x in gl if not x.startswith("rc_gen")] + ["kstop INFO a kernel-error marker seen"]) + "\n")
    d, rl = decide(st)
    ok(all(d["fc"][x]["verdict"] == "NOT DECIDED" for x in ("F1", "F2", "FAULT")) and "KERNEL" in (st / "decision.txt").read_text(),
       "a kernel stop / no gen: nothing decided, the KERNEL line"); n += 1
    # 8 (review 11-11) the memory floor, ctest cut by the cap, junit notrun, the GPU watch, exact7 slots, the read-back
    G.write_text("\n".join(gl + ["mem_F2 FAIL MemAvailable under 12 GB"]) + "\n")
    d, rl = decide(st)
    ok(d["fc"]["F2"]["verdict"] == "NOT DECIDED" and "mem_F2 FAIL" in d["fc"]["F2"]["why"], "a mem_F2 FAIL leaves F2 out by name"); n += 1
    rv = WS / "work/r23/pr-afetch-gap/scratch/review"
    if (rv / "ctprobe/ctest.log").exists():
        c = junit_counts(rv / "ctprobe/junit.xml", ["quick", "failer", "slow"], rv / "ctprobe/ctest.log")
        ok(c["pass"] == 1 and c["fail"] == 1 and c["notrun"] == 1 and c["source"].startswith("ctest.log"),
           f"the review's ctprobe (cut by timeout, no junit.xml): 1 pass / 1 fail / 1 not run from ctest.log ({c})"); n += 1
    if (rv / "ctstop/junit.xml").exists():
        c = junit_counts(rv / "ctstop/junit.xml", ["quick", "failer", "slow"], rv / "ctstop/ctest.log")
        ok(c["pass"] == 1 and c["fail"] == 2, f"the review's ctstop junit: 1 pass / 2 fail ({c})"); n += 1
    lg = st / "cut.log"
    lg.write_text("    Start 1: a\n1/4 Test #1: a ................   Passed    0.10 sec\n    Start 2: b\n"
                  "2/4 Test #2: b ................***Skipped   0.00 sec\n3/4 Test #3: c ................***Failed    1.00 sec\n"
                  "    Start 4: d\n")
    c = junit_counts(st / "no-junit.xml", ["a", "b", "c", "d"], lg)
    ok((c["pass"], c["skip"], c["fail"], c["notrun"]) == (1, 1, 1, 1) and c["fails"] == ["c"], f"ctest.log: Passed / ***Skipped / ***Failed / cut ({c})"); n += 1
    ju = st / "nr.xml"
    ju.write_text('<testsuite><testcase name="a" status="notrun"><skipped message="SKIP_RETURN_CODE=77"/></testcase>'
                  '<testcase name="b" status="notrun"><skipped message="Unable to find executable"/></testcase>'
                  '<testcase name="c" status="notrun"/></testsuite>')
    c = junit_counts(ju, ["a", "b", "c"])
    ok((c["skip"], c["fail"]) == (1, 2), f"junit notrun: SKIP_... = skip, anything else = fail ({c})"); n += 1
    G.write_text("\n".join(gl + ["foreign_gpu FAIL seen during gpu"]) + "\n")
    d, rl = decide(st)
    ok(d["gpu"]["status"] == "NOT-DECIDED" and "foreign_gpu FAIL" in d["gpu"]["text"], f"the GPU watch's FAIL: NOT DECIDED, named ({d['gpu']})"); n += 1
    G.write_text("\n".join([x for x in gl if not x.startswith("e7_pr")] + ["e7_pr FAIL exact7 x: 7/7, slots DIFFER"]) + "\n")
    d, rl = decide(st)
    ok(d["exact7"].startswith("NOT DECIDED") and "slot-pin" in d["exact7"], f"exact7 7/7 with slots DIFFER = NOT DECIDED ({d['exact7']})"); n += 1
    G.write_text("\n".join([x for x in gl if not x.startswith("e7_pr")] + ["e7_pr MISSING exact7 x: ?/7, slots ?"]) + "\n")
    d, rl = decide(st)
    ok(d["exact7"].startswith("NOT DECIDED"), f"exact7 ?/7 = NOT DECIDED ({d['exact7']})"); n += 1
    G.write_text("\n".join([x for x in gl if not x.startswith("e7_pr")] + ["e7_pr FAIL exact7 x: 5/7, slots DIFFER"]) + "\n")
    d, rl = decide(st)
    ok(d["exact7"].startswith("NOT DECIDED"), f"exact7 5/7 with slots DIFFER = NOT DECIDED ({d['exact7']})"); n += 1
    ok(readback(f"{ban(2)}\n{vs(9000, 0)}\nstrata: res check: the read-back failed: an illegal memory access\n{rs(256, 0)}\n", 10)["verdict"] == "FAIL",
       "a failed residency read-back line = FAIL"); n += 1
    sv = st / "serve.txt"
    sv.write_text("test_a (serve.t.A.test_a) ... skipped 'x'\ntest_b (serve.t.A.test_b) ... skipped \"y (z)\"\n\nRan 2 tests in 0.1s\n\nOK (skipped=2)\n")
    ok(serve_status(sv) == ("PASS", "2 tests, 0 failed or erred; 2 skipped"), f"servetests counts a double-quoted skip ({serve_status(sv)})"); n += 1
    G.write_text("\n".join(gl) + "\n")
    ok(gen_counts(read_gates(G))[0], "gen counts with every gate clean"); n += 1
    for bad_ in ("line_gen FAIL fatal", "env_gen FAIL stray", "swap_gen FAIL VmSwap", "mem_gen FAIL low", "foreign_gen FAIL seen", "timeout_gen FAIL past"):
        G.write_text("\n".join(gl + [bad_]) + "\n")
        ok(not gen_counts(read_gates(G))[0], f"gen does not count with {bad_.split()[0]} FAIL"); n += 1
    shutil.rmtree(st)
    print(f"pr_rules selftest: {n} checks, {len(fails)} failure(s)" + ("".join(f"\n  FAILED: {f}" for f in fails)))
    return 1 if fails else 0


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sp = ap.add_subparsers(dest="cmd", required=True)

    def sub(name, *pos, **kw):
        p = sp.add_parser(name)
        for x in pos:
            p.add_argument(x)
        p.add_argument("--gate"); p.add_argument("--gates")
        return p
    p = sub("corpus", "out"); p.add_argument("--force", action="store_true")
    p = sub("cfg", "outdir"); p.add_argument("--base", default=str(BASE_CFG)); p.add_argument("--exe", default=str(ENGINE / "strata"))
    p.add_argument("--log-dir", required=True); p.add_argument("--no-sha", action="store_true")
    p = sub("envfc", "config"); p.add_argument("--job", type=int, required=True); p.add_argument("--mode", choices=["gen", "score"], required=True)
    p.add_argument("--out", required=True); p.add_argument("--set", action="append"); p.add_argument("--sha"); p.add_argument("--kill", action="store_true")
    p = sub("lines", "log"); p.add_argument("--arm", required=True)
    p = sub("verify", "log"); p.add_argument("--meta"); p.add_argument("--json")
    p = sub("subset", "set", "out"); p.add_argument("--n", type=int, default=VF_ITEMS)
    p = sub("setcheck", "set"); p.add_argument("--corpus", default=str(CORPUS))
    p = sub("ctestsplit", "build"); p.add_argument("--out-cpu", required=True); p.add_argument("--out-gpu", required=True); p.add_argument("--json-out")
    p = sub("parity", "dir"); p.add_argument("--names", required=True); p.add_argument("--label", required=True)
    sub("servetests", "file")
    sub("nodecheck", "serve_out", "node_check")
    sub("rules", "out")
    p = sub("decide", "outdir"); p.add_argument("--quiet", action="store_true"); p.add_argument("--fc")
    sub("selftest", "dir")
    sub("genargs")
    p = sub("counts", "gates_file", "tag")
    a = ap.parse_args()
    f = {"corpus": cmd_corpus, "cfg": cmd_cfg, "envfc": cmd_envfc, "lines": cmd_lines, "verify": cmd_verify, "subset": cmd_subset,
         "setcheck": cmd_setcheck, "ctestsplit": cmd_ctestsplit, "parity": cmd_parity, "servetests": cmd_servetests,
         "nodecheck": cmd_nodecheck, "rules": cmd_rules, "decide": cmd_decide, "selftest": cmd_selftest,
         "genargs": lambda a: print(" ".join(GEN_ARGS)) or 0, "counts": cmd_counts}[a.cmd]
    return f(a)


if __name__ == "__main__":
    sys.exit(main())
