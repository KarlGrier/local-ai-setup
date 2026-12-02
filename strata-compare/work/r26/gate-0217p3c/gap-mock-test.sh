#!/bin/bash
# gap-mock-test.sh - r26 (written 2026-11-23 by work/r26/gate-0217p3c/scratch/make_gate0217p3c.py from the live, reviewed
# work/r26/gate-0217s2c/gap-mock-test.sh (1d771c492d4c), every change counted there: P3's arms (the fork ON: scenario FK now turns it
# OFF behind the config; P3 not its recipe: P3; the own reader not built: NR is now a hard refusal), Karl's 11-21 spurious rule (the
# tool-call stub also writes the 96 more requests: scenarios TS / TW / TX / TE / TU), the pictures (P3's own reader judged: PW /
# PM swapped, the budget: PB), the starter's p3 / mkp3 shas (S1g / S1h). The 2C history: written 2026-11-20 by
# work/r26/gate-0217s2c/scratch/make_gate0217s2c.py from the reviewed work/r25/gate-0216s2c/gap-mock-test.sh, every change counted there: the names, + #6120's repeat probe (undrep: the stub runs the
# REAL run_undrep; scenarios RP / RD / RW and the A checks), undrep_case, reader_src (scenario RS); the stage-2 file = r26's).
# The r25 text, renamed: runs gap-gate0217p3c.sh --mock against stubs under work/r26/gate-0217p3c/scratch/mock, and the starter
# gate-start.sh against a stub driver, and checks their outputs (work/r25/gate-0216s2b/gap-mock-test.sh's form, copied, then
# changed for gate 2C-serve). Every tool the driver calls is a stub there (with_server.sh, kcheck.sh, srv.sh, stopmon.sh,
# port_gap4.sh (it runs PG_MAY_START as the real one does), gap9_verdicts.py, patchtest.sh, nvidia-smi, node, the serve suite,
# port0211_rules.py's envcheck, confirm_client.py, toolrecovery_live.py), and the clients' stubs RUN THE REAL serve_client.py
# (run_undecl / run_guard / run_keep against its FakeChat / FakeKeep) and THE REAL pic_client.py (set on the real stored
# pictures, cpu with fake reader processes, ask with a fake answer function), steered by MOCK_*; the driver's mock mode skips the
# real preflight / file / engine / tree checks, never kills a real process, never queries the GPU and writes no NOTES.md / alert
# / ntfy. The rules run for real: gate0217p3c_rules.py (armenv on the stubs' fake /proc readings with its dump, pins, window on a
# mock clock and state file, suite / namedtests on the stub suite's output, launcher on the real launcher files (read only) or a
# broken copy, srvpins, toolcalls, undecl, guard, keep, piccpu, picanswers, startlines, decide), make_configs0217p3c.py (into the
# mock's folder, --no-sha, from the real s1 / s2 configs - read only), port0211_rules.py fence4 (the real port tree's parser, CPU)
# / lost / pcie, switch_rules.py startline, afetch_rules.py priority (on a mock state file). Fake engines are copies of sleep
# named g3cmock-eng (never strata*), stopped by the test. Nothing outside scratch/mock is written. Exit 0 = every check passed.
set -u -o pipefail
WS=/home/USER/ai-speed-testing/strata-compare; GD=$WS/work/r26/gate-0217p3c; M=$GD/scratch/mock
STAMP=$GD/scratch/mock-start.stamp; touch $STAMP
P=$WS/.venv/bin/python; PY="$P -I -B"
S2REAL=$WS/results/r26/port0217/r26-port0217-s2.json; S2AREAL=$WS/results/r25/port0216/r25-port0216-s2.json
P3REAL=$WS/results/r26/port0217/r26-port0217-p3.json; MKP3REAL=$WS/work/r26/p3/make_p3.py
rm -rf $M; mkdir -p $M/bin $M/lib $M/kr $M/ru $M/clients $M/logs $M/slogs $M/starter $M/readers
# ---------------------------------------------------------------- the stubs
cat > $M/bin/mockeng.py <<'EOF'
# mockeng.py (gap-mock-test.sh only): the stub decode client's records and log lines (2B's; GBAL's stored base start FB1)
import json, os, re, sys
from pathlib import Path
M = Path(__file__).resolve().parents[1]
GBAL = Path("/home/USER/ai-speed-testing/strata-compare/results/r24/gaps/GBAL/req")
def append(p, text):
    if p:
        with open(p, "a") as f:
            f.write(text)
def prio_find():
    (M / "state.json").write_text(json.dumps({"repos": {"unsloth/Qwen4-Flash-GGUF": {"kind": "Flash", "access": {"private": False,
                                  "gated": False}, "weights": {"Qwen4-Flash-Q4_K_M.gguf": 1}, "first_seen": "mock"}}, "polls": 9,
                                  "last_poll": "mock"}))
cmd, a = sys.argv[1], sys.argv[2:]
slog, elog, lab = os.environ.get("SLOG"), os.environ.get("ELOG"), os.environ.get("MOCK_LABEL", "")
if os.environ.get("MOCK_PRIO_AT") and lab.endswith(os.environ["MOCK_PRIO_AT"]):
    prio_find()
if cmd == "decode":                 # decode OUTDIR: GBAL's stored base start FB1 as this start's seeded six
    out = Path(a[0])
    t = (GBAL / "FB1" / "engine.out").read_text(errors="replace")
    out.mkdir(parents=True, exist_ok=True)
    (out / "engine.out").write_text(t)
    names = ("think-s1", "code-s1", "W3-s1", "R1-s1", "R4-s1", "R4-s2")
    if os.environ.get("MOCK_SP_REFUSE") == "1":   # (run 1) confirm_client.py's refusal: nothing sent, rc 2
        print("refused (nothing sent): mock"); sys.exit(2)
    # (run 1) records in confirm_client.py's real form, as P2 writes them without STRATA_DEBUG: no ids -> the client's rc 1
    recs = [{"name": n, "finish": "stop", "completion_tokens": 512, "error": None, "ids": None,
             "ids_why": "0 raw-ids lines in the request's server-log slice", "continuation": n in ("think-s1", "R1-s1"),
             "eng_runs_seen": 1, "eng_off": [100 * k, 100 * k + 90]} for k, n in enumerate(names)]
    if os.environ.get("MOCK_SP_ERR") == "1":
        recs[2].update(finish="error", error="HTTP 500: mock")
    (out / "rec.jsonl").write_text("".join(json.dumps(r) + "\n" for r in recs))
    append(elog, "".join(x + "\n" for x in t.splitlines() if re.match(r"strata serve: (prompt \d|fetch: )", x)))
    append(slog, "".join("[strata] done: 512 tokens in 4 s (128.0 tok/s) (stop, cancel=False)\n" for _ in names))
    if os.environ.get("MOCK_LOST_AT") and lab.endswith(os.environ["MOCK_LOST_AT"]):
        append(slog, "[strata] a request ended without an answer and without a finish reason; it is answered as an error\n")
    print("done: 6 of 6 requests (main) (mock)")
    sys.exit(1)   # (as the real client: any record without ids -> rc 1)
EOF
printf 'import subprocess, sys\nfrom pathlib import Path\nM = Path(__file__).resolve().parents[1]\nsys.exit(subprocess.call([sys.executable, "-I", "-B", str(M / "bin/mockeng.py"), "decode", sys.argv[2]]))\n' > $M/clients/confirm_client.py
cat > $M/clients/toolrecovery_live.py <<'EOF'
# mock toolrecovery_live.py URL --label L --reps 2 --out-dir D: 54 records in the real one's form (shape, expect, verdict, flags);
# (11-23) --only IDS --reps R --seed-base S (the more requests, Karl 11-21): R records per id (rep 0..R-1, the real client's seed
# rule), OK but the unfenced ids' reps 0-1 spurious on both arms; MOCK_TC_XSPUR=<tag>:<n>: the first n more spurious on that tag
# (TBX / TPX); MOCK_TC_XDROP=<tag>: its last record left out. Index 2 of the base set is the REAL o-write-test r0 request on both
# arms (the daily's stored OK record), so both arms send the same requests;
# MOCK_TC_SPUR=<tag>:<n>: n more responses with a spurious call on that tag's start; MOCK_TC_ERR=<tag>: one ERROR;
# MOCK_TC_LOST=<tag>[,<tag>]: record 2 LOST? on those starts - the REAL stored case (v0.2.17 run 1's TP o-write-test r0, seed
# 3110288, its reasoning: the replay through the arm's own parser makes it NO CALL); MOCK_TC_LOSTCALL=<tag>: the same case with a
# complete unfenced write call after the reasoning's code fence (the replay parses it: CONFIRMED LOST) - rule 11-20
import json, os, sys, time, zlib
from pathlib import Path
from itertools import cycle
a = sys.argv[1:]
lab, out = a[a.index("--label") + 1], Path(a[a.index("--out-dir") + 1])
tag = out.name
out.mkdir(parents=True, exist_ok=True)
STORED = Path("/home/USER/ai-speed-testing/strata-compare/results/r26/gate-0217s2c/toolcalls")
if "--only" in a:   # the more requests (Karl 11-21)
    ids, reps, base = a[a.index("--only") + 1].split(","), int(a[a.index("--reps") + 1]), int(a[a.index("--seed-base") + 1])
    xs = os.environ.get("MOCK_TC_XSPUR", "")
    nx = int(xs.split(":")[1]) if xs and xs.split(":")[0] == tag else 0
    recs = []
    for i in ids:
        for r in range(reps):
            v = "SPURIOUS" if i in ("j-explain-unfenced", "o-test-unfenced") and r < 2 else "OK"
            if v == "OK" and nx:
                v, nx = "SPURIOUS", nx - 1
            recs.append({"shape": {"j": "jan", "o": "opencode", "d": "dsh"}[i[0]], "expect": "none", "verdict": v, "flags": [], "label": lab,
                         "id": i, "rep": r, "seed": base + (zlib.crc32(i.encode()) % 100000) * 16 + r})
    if os.environ.get("MOCK_TC_XDROP") == tag:
        recs = recs[:-1]
    (out / f"live-{lab}-mock.jsonl").write_text("".join(json.dumps(r) + "\n" for r in recs))
    print(f"  TOTAL {len(recs)} responses: {sum(r['verdict'].startswith('SPURIOUS') for r in recs)} with a spurious call, 0 with a lost call, 0 errors")
    sys.exit(0)
sp = os.environ.get("MOCK_TC_SPUR", "")
nsp = int(sp.split(":")[1]) if sp and sp.split(":")[0] == tag else 0
recs = []
for i, (shape, expect) in zip(range(54), cycle([("jan", "call"), ("jan", "none"), ("opencode", "call"), ("opencode", "none"), ("dsh", "call"), ("dsh", "none")])):
    v = "OK"
    if expect == "none" and i < 2 * 6:           # 2 quote prompts become calls on both arms (the model's habit)
        v = "SPURIOUS (QUOTE)" if i in (1, 3) else "OK"
    if expect == "none" and nsp and i >= 20:
        v, nsp = "SPURIOUS", nsp - 1
    if os.environ.get("MOCK_TC_ERR") == tag and i == 7:
        v = "ERROR"
    if i == 2:   # (11-23: on both arms the same request; LOST? only where asked)
        lost = tag in os.environ.get("MOCK_TC_LOST", "").split(",") or tag in os.environ.get("MOCK_TC_LOSTCALL", "").split(",")
        real = next(json.loads(x) for x in next((STORED / ("TP" if lost else "TB")).glob("live-*.jsonl")).read_text().splitlines()
                    if x.strip() and json.loads(x)["id"] == "o-write-test" and json.loads(x)["rep"] == 0)
        if tag in os.environ.get("MOCK_TC_LOSTCALL", "").split(","):
            real["reasoning"] += "\n```\n\nNow the call.\n<tool_call>\n<function=write>\n<parameter=path>\ntests/test_toolparse.py\n</parameter>\n<parameter=content>\nx = 1\n</parameter>\n</function>\n</tool_call>"
            real["reasoning_chars"] = len(real["reasoning"])
        recs.append(dict(real, label=lab))
        continue
    recs.append({"shape": shape, "expect": expect, "verdict": v, "flags": [], "label": lab, "id": f"m{i}", "rep": 0, "seed": 2810000 + 16 * i})
(out / f"live-{lab}-mock.jsonl").write_text("".join(json.dumps(r) + "\n" for r in recs))
if os.environ.get("SLOG"):   # (the live test can make undeclared calls too: they are in the same server log, before the probe's slice)
    with open(os.environ["SLOG"], "a") as f:
        f.write("[strata] 2 call(s) of a tool the request did not declare went out as call(s), the name as the model wrote it: run_tests (mock live test)\n")
print(f"  TOTAL 54 responses: {sum(r['verdict'].startswith('SPURIOUS') for r in recs)} with a spurious call, {sum(r['verdict'].startswith('LOST') for r in recs)} with a lost call, "
      f"{sum(r['verdict'] == 'ERROR' for r in recs)} errors")
EOF
cat > $M/clients/serve_client.py <<'EOF'
# mock serve_client.py undecl | guard | keep ...: THE REAL work/r26/gate-0217p3c/serve_client.py's run_undecl / run_guard /
# run_keep against its own fake servers. MOCK_UNDECL_<tag>=call|text|words|malformed|mixed|nows|trailing|notstop (default call; the "went out" lines go into $SLOG as the
# server writes them, unless MOCK_WENT_OFF=1), MOCK_GUARD_OFF=<tag> (the DeepSeek request answered), MOCK_KEEP=ok|nodrop|miss|wrapup2|nocont
import importlib.util, os, sys
from pathlib import Path
REAL = "/home/USER/ai-speed-testing/strata-compare/work/r26/gate-0217p3c/serve_client.py"
s = importlib.util.spec_from_file_location("serve_client_mock", REAL); C = importlib.util.module_from_spec(s); s.loader.exec_module(C)
E = os.environ
cmd, a = sys.argv[1], sys.argv[2:]
if cmd == "undecl":
    tag = Path(a[1]).name
    mode = E.get(f"MOCK_UNDECL_{tag}", "call")
    fc = C.FakeChat(mode)
    def post(url, path, body, timeout=600):   # (the fake server writes its "went out" line into its log, as the server does)
        r = fc.post(url, path, body, timeout)
        tc = ((r[1].get("choices") or [{}])[0].get("message") or {}).get("tool_calls") or [] if isinstance(r[1], dict) else []
        if any((c.get("function") or {}).get("name") == "lookup_order" for c in tc) and E.get("MOCK_WENT_OFF") != "1" and E.get("SLOG"):
            with open(E["SLOG"], "a") as f:
                f.write("[strata] 1 call(s) of a tool the request did not declare went out as call(s), the name as the model wrote it: lookup_order (mock)\n")
        return r
    sys.exit(C.run_undecl(a[0], a[1], a[a.index("--label") + 1], post_fn=post, stream_fn=post, get_fn=fc.get))
if cmd == "undrep":   # (r26) #6120's repeat: THE REAL run_undrep; MOCK_UNDREP_<tag>=call|text|declared|words|notstop (default call)
    tag = Path(a[1]).name
    fc = C.FakeChat("call", rep_mode=E.get(f"MOCK_UNDREP_{tag}", "call"))
    def post(url, path, body, timeout=600):
        r = fc.post(url, path, body, timeout)
        tc = ((r[1].get("choices") or [{}])[0].get("message") or {}).get("tool_calls") or [] if isinstance(r[1], dict) else []
        if any((c.get("function") or {}).get("name") == "lookup_order" for c in tc) and not fc.last_declared and E.get("MOCK_WENT_OFF") != "1" and E.get("SLOG"):
            with open(E["SLOG"], "a") as f:
                f.write("[strata] 1 call(s) of a tool the request did not declare went out as call(s), the name as the model wrote it: lookup_order (mock)\n")
        return r
    sys.exit(C.run_undrep(a[0], a[1], a[a.index("--label") + 1], post_fn=post, stream_fn=post, get_fn=fc.get))
if cmd == "guard":
    tag = Path(a[2]).parent.name
    fc = C.FakeChat()
    post = fc.post if E.get("MOCK_GUARD_OFF") != tag else (lambda u, p, b, t=60: (200, {"choices": [{"message": {"content": "OK"}, "finish_reason": "stop"}], "usage": {"completion_tokens": 2}}))
    sys.exit(C.run_guard(a[0], a[1], a[2], post_fn=post))
if cmd == "repeat":   # (run 1) THE REAL run_repeat with a stand-in for toolrecovery_live.py: the mock's 54 prompts (m0..m53);
    # MOCK_REPEAT_LOST=<tag> (TRB / TRP): that start's repeats come out LOST? too (else OK); each request is logged to
    # $M/repeat-asked.txt with its start's tag (the label's last part)
    tag = Path(a[1]).name if "--label" not in a else a[a.index("--label") + 1].rsplit("-", 1)[-1]
    class T:
        P = [{"id": f"m{i}", "shape": "opencode", "expect": "call"} for i in range(54)] + [{"id": "o-write-test", "shape": "opencode", "expect": "call"}]
        SHAPES = {"opencode": lambda d: ([], [], {})}
        def build_body(self, p, cache, args, rep):   # (rule 11-20: the real o-write-test case keeps its real seed 3110288 + rep)
            return {"seed": (3110288 if p["id"] == "o-write-test" else args.seed_base + 16 * int(p["id"][1:])) + rep, "stream": True}
        def ask(self, url, body):
            with open(Path(REAL).parent / "scratch" / "mock" / "repeat-asked.txt", "a") as f:
                f.write(f"{tag} {body['seed']}\n")
            lost = E.get("MOCK_REPEAT_LOST") == tag
            return {"calls": [] if lost else [{"name": "write"}], "content": "", "reasoning": "x", "finish": "stop", "error": None, "usage": {}, "secs": 0.0}
        def judge(self, p, res, tools):
            return ("LOST?" if not res["calls"] else "OK"), [], [{"name": c["name"]} for c in res["calls"]]
    i = a.index("--cases") + 1
    files = []
    while i < len(a) and not a[i].startswith("--"):
        files.append(a[i]); i += 1
    sys.exit(C.run_repeat(a[0], a[1], a[a.index("--label") + 1] if "--label" in a else "x", files,
                          a[a.index("--done") + 1] if "--done" in a else None, "--count" in a, trl=T()))
if cmd == "keep":
    mode = E.get("MOCK_KEEP", "ok")
    fk = C.FakeKeep(E["ELOG"], **({} if mode == "ok" else {mode: True}))
    sys.exit(C.run_keep(a[0], a[1], E["ELOG"], 0, post_fn=fk.post, wait_s=0.5, settle_s=0))
sys.exit(2)
EOF
cat > $M/clients/pic_client.py <<'EOF'
# mock pic_client.py set | cpu | ask ...: THE REAL work/r26/gate-0217p3c/pic_client.py (set on the real stored pictures, cpu with the
# fake reader processes the driver names, ask with a fake answer function: the table read right from truth.json unless
# MOCK_PIC_WRONG=<tag> (wrong durations)); (11-23) the prompt tokens an arm's budget gives (SP: P3's own reader at 2,000,
# else 1,000 - the picture A/B's form), MOCK_PIC_TOKENS=<tag>:<n> (that arm's budget n instead))
import importlib.util, json, os, sys
from pathlib import Path
REAL = "/home/USER/ai-speed-testing/strata-compare/work/r26/gate-0217p3c/pic_client.py"
s = importlib.util.spec_from_file_location("pic_client_mock", REAL); C = importlib.util.module_from_spec(s); s.loader.exec_module(C)
cmd, a = sys.argv[1], sys.argv[2:]
if cmd != "ask":
    sys.exit(C.main(sys.argv[1:]))
out = a[1]
tag = Path(out).name
setdir = a[a.index("--set") + 1]
truth = json.load(open(os.path.join(setdir, "truth.json")))
wrong = os.environ.get("MOCK_PIC_WRONG") == tag
def fake(url, img, text, n, seed):
    if "Transcribe" in text:
        rows = truth["rows"][:13]
        if wrong:
            rows = [dict(r, duration="1m 00s") for r in rows]
        ans = "\n".join(f"{r['num']} | {r['branch']} | {r['status']} | {r['duration']} | {r['tests']}" for r in rows) + "\n" + "\n".join(truth["logs"][:3])
    else:
        ans = "A build dashboard (mock)."
    pt = {"SP": 2000}.get(tag, 1000)
    mt = os.environ.get("MOCK_PIC_TOKENS", "")
    if mt and mt.split(":")[0] == tag:
        pt = int(mt.split(":")[1])
    pt += 50 if "Transcribe" in text else 2 if "3840" in os.path.basename(img) else -4
    return {"n": n, "first_answer_token_s": 8.9 if n == 1 else 1.2, "total_s": 10.0, "usage": {"prompt_tokens": pt}, "answer": ans}
sys.exit(C.cmd_ask(a[0], out, a[a.index("--label") + 1], setdir, ask_fn=fake))
EOF
$PY -c "import importlib.util as u; s = u.spec_from_file_location('p', '$GD/pic_client.py'); m = u.module_from_spec(s); s.loader.exec_module(m); print(m.FAKE_READER)" > $M/readers/fake.py.in
for k in old:mtmd new:own; do
  { echo "#!$P -I"; sed "s/__KIND__/${k#*:}/g; s/__SCALE__/1.0/" $M/readers/fake.py.in; } > $M/readers/${k%%:*}-reader; chmod +x $M/readers/${k%%:*}-reader
done
cat > $M/lib/with_server.sh <<'EOF'
#!/bin/bash
# mock with_server.sh LABEL CFG -- CMD: the engine's start lines into the config's log, the fake /proc env (engine + server), the
# server log, then CMD with $ELOG / $SLOG
M=$(dirname $(dirname $(readlink -f $0))); P=/home/USER/ai-speed-testing/strata-compare/.venv/bin/python
L=$1 CFG=$2; shift 3
export ELOG=$($P -I -c "import json, sys; print(json.load(open(sys.argv[1]))['log'])" $CFG)
mkdir -p $(dirname $ELOG); touch $ELOG
export SLOG=$M/slogs/server_${L}_mock.log MOCK_LABEL=$L
env | grep '^PAID_SEARCH' | sort > $M/paid-env-$L.txt   # (what the test server would inherit)
echo "# mock server log $L ($CFG)" > $SLOG
echo "=== mock $L start ($CFG)"
[ -n "${MOCK_FAIL_AT:-}" ] && [[ $L == *"$MOCK_FAIL_AT" ]] && { echo "server exited (mock)"; exit 1; }
fake() { $M/engines/$1/g3cmock-eng 600 > /dev/null 2>&1 < /dev/null & echo $! >> $M/fake.pids; echo $!; }   # a fake engine (never named strata*)
$P -I -B - "$CFG" "$L" <<'PYEOF'
import json, os, sys
from pathlib import Path
cfg_path, lab = sys.argv[1], sys.argv[2]
M = Path(os.environ["SLOG"]).parents[1]
cfg = json.loads(Path(cfg_path).read_text())
env = dict(cfg.get("env", {}))
port = "engine-r26p0217s2" in cfg["exe"]
if port and os.environ.get("MOCK_FORK_OFF") == "1":   # (the fork OFF behind P3's config: the env checks fail)
    env["STRATA_GR_FORK"] = "0"
sha = "153ce47d3ef0" if "engine-r23afetch" in cfg["exe"] else os.environ.get("MOCK_P_SHA", "abcdefabcdef") if port else "?"
penv = dict(env)
if port and os.environ.get("MOCK_SRVPIN_OFF") == "1":   # (the server process without STRATA_BLOCKING_CONSOLE)
    penv.pop("STRATA_BLOCKING_CONSOLE", None)
(M / "engine-env.json").write_text(json.dumps({"procs": [{"pid": 4242, "env": env, "sha12": sha, "parent_env": penv,
    "parent_argv": ["python", cfg["server"], "--engine", "strata", "--config", os.path.abspath(cfg_path)]}]}))
with open(cfg["log"], "a") as f:
    f.write("strata verify: the doorbell writes the CPU pool's Q8_K rows (mock)\nstrata mtp: EXACT speculative sampling on (STRATA_SPEC_EXACT)\n"
            "strata: cumulative draft length ON (STRATA_DRAFT_CUM mock)\nstrata: the cost gate prices draft steps 1-7 (mock)\n")
    if env.get("STRATA_PREFILL_V2") == "1" and not (port and os.environ.get("MOCK_NO_V2LINE_AT") and lab.endswith(os.environ["MOCK_NO_V2LINE_AT"])):
        f.write("strata: prompt experts: v2 kernels for IQ3_XXS gate/up (17 of 48 layers), IQ4_NL down (39 of 48 layers) (STRATA_PREFILL_V2=1, adapted from Basalt)\n")
    if env.get("STRATA_ADAPT_FETCH") == "2":
        f.write("strata serve: STRATA_ADAPT_FETCH=2: the PCIe share takes each layer's most-routed misses (mock)\n")
PYEOF
echo "server ready (mock: guard pid 1, server pid 2) load_time_s 1.0"
echo "engine pid 4242 pinned/locked: mock"
[ -n "${MOCK_SLEEP_AT:-}" ] && [[ $L == *"$MOCK_SLEEP_AT" ]] && sleep ${MOCK_SLEEP_S:-4}
if [ -n "${MOCK_SWAP_AT:-}" ] && [[ $L == *"$MOCK_SWAP_AT" ]]; then   # an engine of the gap with VmSwap 2048 kB for 1.5 s
  fp=$(fake engine-r26p0217s2); echo 2048 > $M/vmswap.kB; sleep 1.5; rm -f $M/vmswap.kB; kill $fp 2> /dev/null; wait $fp 2> /dev/null
fi
vm() { local i o; read i o <<< "$(awk '/^pswpin /{i=$2} /^pswpout /{o=$2} END{print i + 0, o + 0}' $M/vmstat 2> /dev/null)"; printf 'pswpin %d\npswpout %d\n' $(( ${i:-0} + $1 )) $(( ${o:-0} + $2 )) > $M/vmstat; }
if [ -n "${MOCK_PUSHOUT_AT:-}" ] && [[ $L == *"$MOCK_PUSHOUT_AT" ]]; then   # ONE push-out burst (the first episode: logged only)
  sleep 0.5; for i in 1 2 3; do vm 0 600; sleep 0.3; done; sleep 1
fi
if [ -n "${MOCK_KERR_AT:-}" ] && [[ $L == *"$MOCK_KERR_AT" ]]; then   # a kernel error during the run: kwatch's marker, an engine to kill
  fake engine-r26p0217s2 > $M/kerr-engine.pid; echo "Xid 79 (mock): GPU has fallen off the bus" > $M/kernel_error; sleep 1.5
fi
bash -c "$*"
[ -n "${MOCK_FATAL_AT:-}" ] && [[ $L == *"$MOCK_FATAL_AT" ]] && echo "[strata] the engine had stopped (exit code 139); it starts again" >> $SLOG
echo "=== mock $L done"
EOF
for x in srv.sh stopmon.sh; do printf '#!/bin/bash\necho "mock %s $*"\nexit 0\n' $x > $M/lib/$x; done
cat > $M/lib/kcheck.sh <<'EOF2'
#!/bin/bash
M=$(dirname $(dirname $(readlink -f $0)))
[ -e $M/kernel_error ] && { echo "mock KCHECK FAIL $1: kernel error seen"; exit 1; }
[ -n "${MOCK_KFAIL_AT:-}" ] && [[ "$1" == *"$MOCK_KFAIL_AT"* ]] && { echo "mock KCHECK FAIL $1"; exit 1; }
echo "mock kcheck ok $1"; exit 0
EOF2
printf '#!/bin/bash\nexit 0\n' > $M/lib/ntfy-note.py
printf '#!/bin/bash\necho "lossless cfg: PASS (tail skip 0, mock; CFG=$CFG ELOG=$ELOG); log clean"\n' > $M/lib/patchtest.sh
cat > $M/kr/port_gap4.sh <<'EOF'
#!/bin/bash
# mock port_gap4.sh begin WHAT | end: PG_MAY_START right before the lock (its "no" = exit 75, no lock), a lock holder (sleep), the hold
M=$(dirname $(dirname $(readlink -f $0)))
case $1 in
  begin) echo "begin $2" >> $M/pg4.log
         if [ -n "${PG_MAY_START:-}" ]; then
           [ -n "${MOCK_BEGIN_NOW:-}" ] && export G2B_NOW="$MOCK_BEGIN_NOW" WORKWIN_NOW="$MOCK_BEGIN_NOW"
           bash -c "$PG_MAY_START" > /dev/null 2>&1 || { echo "mock port_gap4: PG_MAY_START said no - not opened"; exit 75; }
         fi
         echo "phase 4 gap: $2 (since mock)" > $M/hold
         sleep 600 > /dev/null 2>&1 < /dev/null & echo $! > $M/lockpid; echo "mock port_gap4: gap open";;
  end) echo "end" >> $M/pg4.log
       [ "${MOCK_KERR_END:-0}" = 1 ] && echo "Xid 79 (mock): during port_gap4.sh end" > $M/kernel_error
       [ "${MOCK_END_FAIL:-0}" = 1 ] && { echo "mock port_gap4: the daily did not start"; exit 1; }
       kill $(cat $M/lockpid) 2> /dev/null; rm -f $M/lockpid $M/hold; echo "mock port_gap4: served build back";;
esac
EOF
printf 'import os\nprint("continuations: " + ("3 hits, 1 misses" if os.environ.get("MOCK_CONT_MISS") == "1" else "4 hits, 0 misses"))\n' > $M/kr/gap9_verdicts.py
cat > $M/ru/port0211_rules.py <<'EOF'
# mock port0211_rules.py envcheck EXE CFG --ngpu N ...: the config's env = the fake engine's (engine-env.json), N GPUs
import json, sys
from pathlib import Path
M = Path(__file__).resolve().parents[1]
a = sys.argv[1:]
def opt(k):
    return a[a.index(k) + 1] if k in a else None
cfg = json.loads(Path(a[2]).read_text())
env = json.loads((M / "engine-env.json").read_text())["procs"][0]["env"]
ng = len([x for x in env.get("CUDA_VISIBLE_DEVICES", "").split(",") if x])
ok = env == cfg.get("env", {}) and str(ng) == (opt("--ngpu") or "2")
print(f"engine pid 4242: mock, {ng} GPU(s); " + ("ENV CHECK OK" if ok else "ENV CHECK FAILED"))
if opt("--gates") and opt("--gate"):
    open(opt("--gates"), "a").write(f"{opt('--gate')} {'PASS' if ok else 'FAIL'} mock envcheck ({ng} GPU)\n")
sys.exit(0 if ok else 1)
EOF
cat > $M/bin/nvidia-smi <<'EOF'
#!/bin/bash
M=$(dirname $(dirname $(readlink -f $0))); n=$(( $(cat $M/nvsmi.count 2> /dev/null || echo 0) + 1 )); echo $n > $M/nvsmi.count
exit 0
EOF
cat > $M/bin/servetests <<'EOF'
#!/bin/bash
# mock serve suite TREE: unittest -v output with the three named modules; MOCK_SUITE_FAIL=1: one failure
for m in test_keep_live test_thinking_hold test_undeclared_calls test_web_start_question test_server; do
  for i in 1 2 3; do echo "test_$i (serve.$m.T.test_$i) ... ok"; done
done
if [ "${MOCK_SUITE_FAIL:-0}" = 1 ]; then
  echo "test_x (serve.test_server.T.test_x) ... FAIL"; echo; echo "======================================================================"
  echo "FAIL: test_x (serve.test_server.T.test_x)"; echo "----------------------------------------------------------------------"; echo "Ran 16 tests in 1.0s"; echo; echo "FAILED (failures=1)"
else echo "----------------------------------------------------------------------"; echo "Ran 15 tests in 1.0s"; echo; echo "OK (skipped=0)"; fi
EOF
printf '#!/bin/bash\nexit 0\n' > $M/bin/node
sed "s|$(printf '%s' 'mapfile -t envs < <(')|envs=(); : mapfile-removed <(|" $WS/run-strata.sh > $M/run-strata-broken.sh
chmod +x $M/lib/*.sh $M/kr/*.sh $M/bin/nvidia-smi $M/bin/servetests $M/bin/node
for d in engine-r23afetch engine-r26p0217s2; do mkdir -p $M/engines/$d; cp /bin/sleep $M/engines/$d/g3cmock-eng; done
echo '{"plan": "confirm0213 (mock)", "main": ["think-s1", "code-s1", "W3-s1", "R1-s1", "R4-s1", "R4-s2"], "requests": []}' > $M/reqplan.json
$P -I -B -c "import json, sys; c = json.load(open(sys.argv[1])); c['env']['STRATA_GR_FORK'] = '1'; json.dump(c, open(sys.argv[2], 'w'), indent=2)" $S2REAL $M/s2-forkon.json
$P -I -B -c "import json, sys; c = json.load(open(sys.argv[1])); c['env']['STRATA_POOL_DEP'] = '0'; json.dump(c, open(sys.argv[2], 'w'), indent=2)" $P3REAL $M/p3-pooldep0.json
NEXTL=$($P -I -B -c "import importlib.util as u; s = u.spec_from_file_location('r', '$GD/gate0217p3c_rules.py'); m = u.module_from_spec(s); s.loader.exec_module(m); print(m.NEXT_LINE)")
CLEAR='{"repos": {"Qwen/Qwen4-Flash": {"kind": "Flash", "access": {"private": false, "gated": "manual"}, "weights": {"model-00001.safetensors": 1}}}, "polls": 3, "last_poll": "mock"}'

# ---------------------------------------------------------------- the driver scenarios
F=0; NCHK=0
chk() { NCHK=$((NCHK + 1)); if eval "$2"; then echo "  ok   $1"; else echo "  FAIL $1"; F=1; fi; }
O=$M/out
setup() {   # a clean mock state (the watch state CLEAR, no gap open, no hold, no hooks left)
  [ -s $M/lockpid ] && kill $(cat $M/lockpid) 2> /dev/null
  for fp in $(cat $M/fake.pids 2> /dev/null); do kill $fp 2> /dev/null; done
  rm -f $M/pg4.log $M/lockpid $M/hold $M/engine-env.json $M/nvsmi.count $M/wdg.log $M/gate0217p3c-priority-done $M/driver.pid
  rm -f $M/fake.pids $M/*-engine.pid $M/kernel_error $M/vmswap.kB $M/memav.GB $M/paid-env-*.txt $M/vmstat $M/swapused.MB
  rm -rf $M/logs $M/slogs $M/rb-cache $O; mkdir -p $M/logs $M/slogs
  echo "$CLEAR" > $M/state.json; echo '[]' > $M/ww.json
}
run() {   # run NAME [VAR=VALUE ...]: the driver in mock mode -> $M/NAME.out, rc in RC
  local n=$1; shift
  env "$@" timeout 900 bash $GD/gap-gate0217p3c.sh --mock > $M/$n.out 2>&1; RC=$?
  rm -rf $M/out-$n; cp -r $O $M/out-$n 2> /dev/null
  echo "--- scenario $n: driver rc $RC"
}
bgrun() {   # bgrun NAME WAITFILE PATTERN [VAR=VALUE ...]: the driver in the background; TERM once PATTERN shows in WAITFILE
  local n=$1 wf=$2 pat=$3 i; shift 3
  env "$@" bash $GD/gap-gate0217p3c.sh --mock > $M/$n.out 2>&1 & local dp=$!
  for i in $(seq 900); do grep -qE "$pat" $wf 2> /dev/null && break; sleep 0.1; done
  grep -qE "$pat" $wf 2> /dev/null || { echo "  FAIL $n: /$pat/ never showed in 90 s (the TERM is sent anyway)"; F=1; }
  kill -TERM $dp; wait $dp; RC=$?
  rm -rf $M/out-$n; cp -r $O $M/out-$n 2> /dev/null
  echo "--- scenario $n: driver rc $RC (TERM sent once /$pat/ was in $(basename $wf))"
}
alive() { [ -s "$1" ] && kill -0 "$(cat $1)" 2> /dev/null; }
nbeg() { local n; n=$(grep -c '^begin' $M/pg4.log 2> /dev/null); echo ${n:-0}; }
nend() { local n; n=$(grep -c '^end' $M/pg4.log 2> /dev/null); echo ${n:-0}; }
line_of() { grep -n -- "$2" $1 | head -1 | cut -d: -f1; }
V() { head -1 $O/verdict.txt 2> /dev/null; }
PART() { grep -E "^$1 " $O/verdict.txt 2> /dev/null | head -1; }
DRV=$GD/gap-gate0217p3c.sh
PYF="$GD/gate0217p3c_rules.py $GD/make_configs0217p3c.py $GD/serve_client.py $GD/pic_client.py"

# U: an unknown argument runs nothing - the check itself and its place (the first command); the shell rules
sed -n '1,/^case \${1:-} in/p' $DRV > $M/argcheck.sh; echo 'echo PAST-THE-CHECK' >> $M/argcheck.sh
chk "U --bogus: exit 2, nothing after the check" "bash $M/argcheck.sh --bogus > $M/U.out 2>&1; [ \$? = 2 ] && ! grep -q PAST $M/U.out && grep -q 'nothing run' $M/U.out"
chk "U the check is the driver's first command (only set / exec / WS= before it)" "[ -z \"\$(sed -n '1,/^case \${1:-} in/p' $DRV | grep -vE '^#|^\$|^set -u -o pipefail\$|^exec 8>&- 9>&-|^WS=|^case ')\" ]"
chk "U no cd command in the shell scripts (driver, starter), no os.chdir in the Python files, no /tmp path in any" "! grep -nE '(^[[:space:]]*|[;&|(][[:space:]]*)cd [\$/A-Za-z~]' $DRV $GD/gate-start.sh && ! grep -n 'os.chdir' $PYF && ! grep -nE '[ =\"]/tmp/' $DRV $PYF $GD/gate-start.sh"
chk "U every alert is a critical 'Strata gaps' notify-send; no pgrep -f / pkill in the driver or starter; every background child of the driver closes fd 8 / 9" "! grep -nE 'notify-send' $DRV $GD/gate-start.sh | grep -v -- '-a \"Strata gaps\" -u critical' | grep -v 'NOTIFY:-notify-send' && ! grep -nE 'pgrep -f|pkill' $DRV $GD/gate-start.sh && [ -z \"\$(grep -nE '[^&]& (WGP|KGP|RWP|JP|WDG)=' $DRV | grep -v '8>&- 9>&-')\" ] && grep -q '^exec 8>&- 9>&-' $DRV && grep -q '^exec 8>&- 9>&-' $GD/gate-start.sh"
chk "U the window rule is gate 2B's, verbatim (window_ok, KARL_NIGHT_1119, cmd_window)" "$PY -c \"import sys; a = open('$WS/work/r25/gate-0216s2b/gate0216s2b_rules.py').read(); b = open('$GD/gate0217p3c_rules.py').read(); w0 = a.index('# (Karl 11-19 22:30'); w1 = a.index('# ----', w0); sys.exit(0 if a[w0:w1] in b else 1)\""

setup; sleep 0 & wait $!; echo $! > $M/driver.pid   # (a stale pid file: a dead pid)
run A MOCK_SELFTEST=1 MOCK_PUSHOUT_AT=-TB
chk "A exit 0, result DONE, a stale pid file taken over and gone at the exit" "[ $RC = 0 ] && grep -q '^DONE (measurements only, nothing switched' $O/result.txt && [ ! -e $M/driver.pid ]"
chk "A verdict: 2C-SERVE PASS IN EVERY PART, the 7 part lines PASS, the NEXT line" "[ \"\$(V)\" = '2C-SERVE PASS IN EVERY PART' ] && [ \$(grep -c ' PASS\$' $O/verdict.txt) = 7 ] && [ \"\$(tail -1 $O/verdict.txt)\" = \"$NEXTL\" ]"
chk "A before begin: the window (90 min), the rules' selftest, CONFIG CHECK OK, the pins on P3 / TP / SP / SV, the tool-call plan, the picture set, rules.txt, the CPU tests (suite, fence4, launcher, readers), the window again (60 min)" "b=\$(line_of $O/summary.txt 'mock port_gap4: gap open'); for p in 'the working window: a 90-min run' 'gate0217p3c selftest: [0-9]* checks, 0 failure' 'CONFIG CHECK OK' 'TOOL-CALL PLAN (Karl 11-21): 54 base requests a side' 'PICTURE SET OK' 'rules frozen' 'servesuite: the port' 'LAUNCHER PATH OK' 'cpu readers: BOTH READ EVERY PICTURE' 'the working window: a 60-min run'; do x=\$(line_of $O/summary.txt \"\$p\"); [ -n \"\$x\" ] && [ \$x -lt \$b ] || exit 1; done; for k in pins pins_tp pins_sp pins_sv cfg reqplan tcplan servesuite keep_live thinking_hold undecl_tests fence4 launcher undrep_case reader_src pic_cpu; do grep -qE \"^\$k (PASS|INFO)\" $O/gates.txt || exit 1; done; grep -q '^undrep_case PASS .*strata-r26p0217/terminal/serve/server_parts/http_api.py.s own with_history_tools: lookup_order NOT declared' $O/gates.txt && grep -q '^undrep_case_TB NOT-DECIDED .*no with_history_tools' $O/gates.txt"
chk "A port_gap4 begin once, end once; the gap closed" "[ \$(nbeg) = 1 ] && [ \$(nend) = 1 ] && [ ! -e $M/lockpid ] && [ ! -e $M/hold ]"
chk "A the order: TB TP SP SV - 4 starts; each start's env, armenv and fetch start line PASS (12 gates); no void / foreign / fatal / rc / swap / mem / timeout" "grep -oE 'server g3c[0-9]+-[A-Z]+ ' $O/summary.txt | sed -E 's/^server g3c[0-9]+-//; s/ \$//' | tr '\n' ',' | grep -qx 'TB,TP,SP,SV,' && [ \$(grep -cE '^(env|fenv|line)_(TB|TP|SP|SV) PASS' $O/gates.txt) = 12 ] && ! grep -qE '^(void|foreign|fatal|rc|swap|mem|timeout)_' $O/gates.txt && grep -q '^fenv_SP PASS ARM ENV OK: 1 engine, binary abcdefabcdef, .*STRATA_GR_FORK=1' $O/gates.txt && grep -q '^pins PASS r26-port0217-p3.json' $O/gates.txt && grep -q '^fenv_TB PASS ARM ENV OK: 1 engine, binary 153ce47d3ef0' $O/gates.txt"
chk "A after the gap: sl_ / srvpins_ PASS on TP SP SV (the fork ON); lossless, lost_answers, toolcalls, undecl_TB / TP, guard TB TP SP, keep_SP, cont_SP, pic_answers, pic_budget PASS - after port_gap4.sh end" "[ \$(grep -cE '^sl_(TP|SP|SV) PASS 5/5 wanted lines.*the fork ON' $O/gates.txt) = 3 ] && [ \$(grep -cE '^srvpins_(TP|SP|SV) PASS' $O/gates.txt) = 3 ] && for k in lossless lost_answers toolcalls undecl_TB undecl_TP undrep_TB undrep_TP guard_TB guard_TP guard_SP keep_SP cont_SP pic_answers pic_budget; do grep -q \"^\$k PASS\" $O/gates.txt || exit 1; done; [ \$(line_of $O/summary.txt 'port_gap4.sh end: the daily back') -lt \$(line_of $O/summary.txt 'gate lossless PASS') ]"
chk "A the records: the tool-call stub's 54 + 96 more per arm, the real undeclared probe's 10 per arm, keep's K1-K3, the real picture answers (5 per arm), the CPU readers' cpu.json, the dumps hold both server pins" "[ \$(wc -l < \$(ls $O/toolcalls/TP/live-*.jsonl)) = 54 ] && [ \$(wc -l < \$(ls $O/toolcalls/TPX/live-*.jsonl)) = 96 ] && [ \$(wc -l < \$(ls $O/toolcalls/TBX/live-*.jsonl)) = 96 ] && [ \$(wc -l < $O/pictures/SP/answers.jsonl) = 5 ] && [ \$(wc -l < $O/serve/TB/undecl.jsonl) = 10 ] && [ \$(wc -l < $O/serve/TP/undrep.jsonl) = 6 ] && grep -q '^undrep_TP PASS .*6 of 6 refused-then-asked-again.*+6 (counted as undeclared' $O/gates.txt && [ \$(wc -l < $O/serve/SP/keep.jsonl) = 3 ] && [ \$(wc -l < $O/pictures/SV/answers.jsonl) = 5 ] && [ -s $O/cpu/pics/cpu.json ] && grep -q '\"STRATA_BLOCKING_CONSOLE\": \"1\"' $O/englog/SP.env.json"
chk "A (Karl 11-21) toolcalls PASS by the paired test over this run's 150 requests (the port only 0, the daily only 0, both 6: the stub's 2 quote prompts + the unfenced reps 0-1), the power named, the stored runs INFO only; pic_budget names the 2,000 budget; the more requests asked with the plan's ids, reps and seed base" "grep -q '^toolcalls PASS .*spurious over 150 pairs by (prompt, rep, seed) (54 base + 96 more.*the port only 0, the daily only 0, both 6, neither 144.* = 1.0000 at alpha 0.05 -> not worse; power for a doubled port rate at the planned 150 pairs: 51 % .* 66 % at its per-kind rates' $O/gates.txt && grep -q 'stored run (INFO, not the test' $O/toolcalls/compare.txt && grep -q '^pic_budget PASS .*the 2,000 budget is in force' $O/gates.txt && grep -q 'with the daily.s mtmd reader at 1,000' $O/summary.txt"
chk "A the standing swap rule: TB's one push-out burst (the first swap-out episode) is logged only - info_swap_TB INFO, no swap_TB" "grep -q '^info_swap_TB INFO .*first swap-out episode' $O/gates.txt && ! grep -q '^swap_TB' $O/gates.txt"
chk "A every test server got PAID_SEARCH_KIND=test and no run id; 4 servers; nothing to NOTES.md / ntfy / alert (mock); the lock sweep before the end" "for f in $M/paid-env-g3c*.txt; do grep -qx 'PAID_SEARCH_KIND=test' \$f && ! grep -q 'PAID_SEARCH_RUN' \$f || exit 1; done; [ \$(ls $M/paid-env-g3c*.txt | wc -l) = 4 ] && grep -q 'mock: would add to NOTES.md' $O/summary.txt && grep -q 'would send the ntfy note: v0.2.17 P3 gate 2C-serve done - 2C-SERVE PASS IN EVERY PART' $O/summary.txt && [ \$(line_of $O/summary.txt 'lock sweep before the end') -lt \$(line_of $O/summary.txt 'port_gap4.sh end: the daily back') ] && ! [ $WS/logs/r26/gate0217p3c -nt $STAMP ]"

chk "A (run 1) SP's client ends rc 1 for its records without ids alone (P2 without STRATA_DEBUG): SP counted, client-rc.txt 1, main_SP PASS (6 without ids), no rc_SP; no LOST case -> no repeat, TRB / TRP not started (skip_TRB / skip_TRP INFO), toolcalls_repeat INFO nothing asked; TB's and TP's chains have no repeat; the counters read from /metrics/prometheus" "grep -qx 1 $O/req/SP/client-rc.txt && grep -q '^main_SP PASS .*6 of 6 answered.*6 without ids' $O/gates.txt && ! grep -q '^rc_SP' $O/gates.txt && grep -q '^skip_TRB INFO the LOST-case repeat: no LOST' $O/gates.txt && grep -q '^skip_TRP INFO the LOST-case repeat: no LOST' $O/gates.txt && grep -q '^toolcalls_repeat INFO .*nothing asked' $O/gates.txt && ! grep -qE 'server g3c[0-9]*-TR[BP] ' $O/summary.txt && [ \$(sed -n '/^tstart()/,/^}/p' $DRV | grep -c 'repeat') = 0 ] && grep -q '^undecl_TP PASS .*strata:tool_calls_undeclared_total +6' $O/gates.txt"

setup; run SF MOCK_SUITE_FAIL=1
chk "SF (part 1) the serve suite with a failure: servesuite FAIL naming it; the gap still ran; 2C-SERVE FAIL (serve suite + fence4)" "[ \"\$(V)\" = '2C-SERVE FAIL (serve suite + fence4)' ] && grep -q '^servesuite FAIL .*test_x (serve.test_server.T.test_x)' $O/gates.txt && grep -q 'server g3c[0-9]*-TB ' $O/summary.txt"
setup; run F4 MOCK_FENCE4_FAIL=1
chk "F4 (part 1) fence4 FAIL -> 2C-SERVE FAIL (serve suite + fence4)" "[ \"\$(V)\" = '2C-SERVE FAIL (serve suite + fence4)' ] && grep -q '^fence4 FAIL' $O/gates.txt"
setup; run UT MOCK_UNDECL_TP=text
chk "UT (part 2) the port sends undeclared calls back as text: undecl_TP FAIL (LOST), undecl_TB PASS -> 2C-SERVE FAIL (tool calls) + a FLAG" "[ \"\$(V)\" = '2C-SERVE FAIL (tool calls)' ] && grep -q '^undecl_TP FAIL .*6 undeclared strict-form call(s) on a stop turn went back as text.*markup classified by strata-r26p0217/terminal/serve/frontend.py.s own OutputParser' $O/gates.txt && grep -q '^undecl_TB PASS' $O/gates.txt && grep -q '^FLAG the undeclared probe differs' $O/decision.txt"
setup; run SE MOCK_SP_ERR=1
chk "SE (run 1) one of the seeded six fails (HTTP 500): main_SP FAIL naming W3-s1 -> 2C-SERVE FAIL (keep=1); SP still counted (keep / guard / pictures decided)" "[ \"\$(V)\" = '2C-SERVE FAIL (keep=1)' ] && grep -q '^main_SP FAIL .*W3-s1: error HTTP 500' $O/gates.txt && grep -q '^keep_SP PASS' $O/gates.txt && grep -q '^pic_answers PASS' $O/gates.txt"
setup; run SR MOCK_SP_REFUSE=1
chk "SR (run 1) the seeded six's client refuses (rc 2, nothing sent): the chain fails -> rc_SP FAIL, SP left out -> NOT DECIDED (mismatch guard, server pins, keep=1, pictures)" "[ \"\$(V)\" = '2C-SERVE NOT DECIDED (mismatch guard, server pins, keep=1, pictures)' ] && grep -qx 2 $O/req/SP/client-rc.txt && grep -q '^rc_SP FAIL' $O/gates.txt"
setup; rm -f $M/repeat-asked.txt; run RL MOCK_TC_LOST=TP MOCK_REPEAT_LOST=TRP
chk "RL (rr4; the rule of 11-20) the port's LOST? case (the real o-write-test r0 record), the daily none: the replay through TP's own parser says NO CALL -> toolcalls PASS; no repeat inside TB / TP; after SV, TRB (TB.json) and TRP (TP.json) each ask it 4 more times (seeds +1..+4, new); toolcalls_repeat INFO 'TB 0 of 4, TP 4 of 4' -> 2C-SERVE PASS IN EVERY PART; TRP is no P2 start (no sl_TRP / srvpins_TRP)" "[ \"\$(V)\" = '2C-SERVE PASS IN EVERY PART' ] && grep -q '^toolcalls PASS .*opencode/o-write-test r0 (seed 3110288) LOST? NO CALL' $O/gates.txt && grep -q '^toolcalls_repeat INFO .*TB 0 of 4, TP 4 of 4' $O/gates.txt && grep -oE 'server g3c[0-9]+-[A-Z]+ ' $O/summary.txt | sed -E 's/^server g3c[0-9]+-//; s/ \$//' | tr '\n' ',' | grep -qx 'TB,TP,SP,SV,TRB,TRP,' && [ \"\$(sort $M/repeat-asked.txt | tr '\n' ',')\" = 'TRB 3110289,TRB 3110290,TRB 3110291,TRB 3110292,TRP 3110289,TRP 3110290,TRP 3110291,TRP 3110292,' ] && grep -q '^env_TRB PASS' $O/gates.txt && grep -q '^env_TRP PASS' $O/gates.txt && ! grep -qE '^(sl|srvpins)_TRP' $O/gates.txt && grep -q '^undecl_TP PASS' $O/gates.txt && grep -q '^guard_TP PASS' $O/gates.txt"
setup; rm -f $M/repeat-asked.txt; run RB MOCK_TC_LOST=TB,TP
chk "RB (rr4) both arms lose the same case: toolcalls PASS (both replays NO CALL); TRB and TRP each ask it 4 times (the case once) -> PASS IN EVERY PART" "[ \"\$(V)\" = '2C-SERVE PASS IN EVERY PART' ] && grep -q '^toolcalls_repeat INFO .*1 case(s).*TB 0 of 4, TP 0 of 4' $O/gates.txt && [ \$(grep -c '^TRB ' $M/repeat-asked.txt) = 4 ] && [ \$(grep -c '^TRP ' $M/repeat-asked.txt) = 4 ] && ! grep -qE '^T[BP] ' $M/repeat-asked.txt"
setup; run RF MOCK_TC_LOST=TP MOCK_FATAL_AT=-TRP
chk "RF (rr4) TRP's engine dies (fatal_TRP FAIL): INFO only - still exactly 2C-SERVE PASS IN EVERY PART (the LOST? replays to NO CALL), the start checks PASS, TRP named as info" "[ \"\$(V)\" = '2C-SERVE PASS IN EVERY PART' ] && grep -q '^fatal_TRP FAIL' $O/gates.txt && grep -q 'BUILD / CONFIG / START CHECKS PASS' $O/verdict.txt && grep -q \"(info, not the verdict) the repeat's starts TRB / TRP: fatal_TRP FAIL\" $O/decision.txt"
setup; run RP MOCK_UNDREP_TP=text
chk "RP (#6120) the port sends the repeated undeclared calls back as text: undrep_TP FAIL (LOST, the port's own parser), undrep_TB PASS -> 2C-SERVE FAIL (tool calls) + a FLAG" "[ \"\$(V)\" = '2C-SERVE FAIL (tool calls)' ] && grep -q '^undrep_TP FAIL .*6 repeated undeclared call(s) on a stop turn went back as text.*strata-r26p0217/terminal/serve/frontend.py.s own OutputParser' $O/gates.txt && grep -q '^undrep_TB PASS' $O/gates.txt && grep -q '^undecl_TP PASS' $O/gates.txt && grep -q \"^FLAG #6120's repeat probe differs\" $O/decision.txt"
setup; run RD MOCK_UNDREP_TP=declared
chk "RD (#6120) the port sends the repeats as calls but does not count them as undeclared (the refused name declared again: #4663's reading): undrep_TP FAIL naming it -> 2C-SERVE FAIL (tool calls)" "[ \"\$(V)\" = '2C-SERVE FAIL (tool calls)' ] && grep -q \"^undrep_TP FAIL .*rose by 0, not by the 6 repeated call(s) - the refused name was declared again from the history (v0.2.16's #4663 reading\" $O/gates.txt"
setup; run RW MOCK_UNDREP_TP=words MOCK_UNDREP_TB=words
chk "RW (#6120) the model never repeats the refused call (both arms): undrep_TP NOT DECIDED -> 2C-SERVE NOT DECIDED (tool calls)" "[ \"\$(V)\" = '2C-SERVE NOT DECIDED (tool calls)' ] && grep -q '^undrep_TP NOT-DECIDED .*did not repeat the call' $O/gates.txt"
setup; run RS MOCK_READER_SRC=differ
chk "RS the reused reader's inputs differ at r26-port0217 HEAD: reader_src NOT DECIDED -> 2C-SERVE NOT DECIDED (pictures); SP and SV still run, the rest decided" "[ \"\$(V)\" = '2C-SERVE NOT DECIDED (pictures)' ] && grep -q '^reader_src NOT-DECIDED' $O/gates.txt && grep -q '^pic_answers PASS' $O/gates.txt && [ \"\$(PART 'TOOL CALLS')\" = 'TOOL CALLS PASS' ]"
setup; run UW MOCK_UNDECL_TP=words MOCK_UNDECL_TB=words
chk "UW (part 2) the model never writes the undeclared call (both arms): NOT DECIDED (tool calls)" "[ \"\$(V)\" = '2C-SERVE NOT DECIDED (tool calls)' ] && grep -q '^undecl_TP NOT-DECIDED .*wrote no undeclared call' $O/gates.txt"
setup; run UM MOCK_UNDECL_TP=mixed
chk "UM (review LOW 1) one undeclared reply is malformed markup (no </function>), left as text, the other five go out: undecl_TP PASS, the malformed one INFO" "[ \"\$(V)\" = '2C-SERVE PASS IN EVERY PART' ] && grep -q '^undecl_TP PASS .*5 of 6 out as calls.*left as text and right (INFO): 1 malformed' $O/gates.txt"
setup; run UX MOCK_UNDECL_TP=nows MOCK_UNDECL_TB=notstop
chk "UX (re-review) by each arm's OWN parser: the port's strict form with no whitespace left as text on a stop turn -> undecl_TP FAIL; the daily's strict form on a length turn left as text -> STRICT NOT STOP (INFO), undecl_TB NOT DECIDED -> 2C-SERVE FAIL (tool calls)" "[ \"\$(V)\" = '2C-SERVE FAIL (tool calls)' ] && grep -q '^undecl_TP FAIL .*6 undeclared strict-form call(s) on a stop turn' $O/gates.txt && grep -q '^undecl_TB NOT-DECIDED .*6 strict not stop.*strata-r22p028x/serve/frontend.py.s own OutputParser' $O/gates.txt"
setup; run UN MOCK_WENT_OFF=1
chk "UN (part 2) the server log has no 'went out' lines while 6 calls went out: undecl FAIL (the count disagrees)" "[ \"\$(V)\" = '2C-SERVE FAIL (tool calls)' ] && grep -q '^undecl_TP FAIL .*lines sum to 0, not 6' $O/gates.txt"
setup; run TS MOCK_TC_SPUR=TP:3
chk "TS (part 2; Karl 11-21) the port makes 3 more spurious calls in the base set: paired, the port only 3, the daily only 0, p 1/8 -> toolcalls PASS (not worse)" "[ \"\$(V)\" = '2C-SERVE PASS IN EVERY PART' ] && grep -q '^toolcalls PASS .*the port only 3, the daily only 0, both 6.* = 0.1250 at alpha 0.05 -> not worse' $O/gates.txt"
setup; run TW MOCK_TC_SPUR=TP:17
chk "TW (part 2; Karl 11-21) the port makes 17 more spurious calls in the base set: the port only 17 -> p < 0.05 -> toolcalls FAIL (WORSE) -> 2C-SERVE FAIL (tool calls)" "[ \"\$(V)\" = '2C-SERVE FAIL (tool calls)' ] && grep -q '^toolcalls FAIL TOOL-CALL RULE .*spurious: the port worse than the daily, paired over this run.s 150 requests - the port only 17, the daily only 0' $O/gates.txt"
setup; run TX MOCK_TC_XSPUR=TPX:5
chk "TX (Karl 11-21: add requests) the port spurious on 5 of the 96 more requests only: the port only 5, p 1/32 -> toolcalls FAIL (WORSE) - the more requests alone decide it" "[ \"\$(V)\" = '2C-SERVE FAIL (tool calls)' ] && grep -q '^toolcalls FAIL .*the port only 5, the daily only 0 (one-sided exact sign test p 0.0312 < 0.05)' $O/gates.txt"
setup; run TE MOCK_TC_SPUR=TB:8
chk "TE (one-sided) the daily makes 8 more spurious calls: the daily only 8 -> toolcalls PASS (the daily worse is no FAIL)" "[ \"\$(V)\" = '2C-SERVE PASS IN EVERY PART' ] && grep -q '^toolcalls PASS .*the port only 0, the daily only 8' $O/gates.txt"
setup; run TU MOCK_TC_XDROP=TPX
chk "TU (the same requests) the port's more requests one short: toolcalls FAIL (not the same requests on both arms)" "[ \"\$(V)\" = '2C-SERVE FAIL (tool calls)' ] && grep -q '^toolcalls FAIL .*not the same requests on both arms (Karl 11-21: the same requests and seeds): 1 on the daily only, 0 on the port only' $O/gates.txt"
setup; run TC MOCK_TC_LOSTCALL=TP
chk "TC (part 2; the rule of 11-20) the port's LOST? case holds a complete unfenced write call the parser reads: CONFIRMED LOST -> toolcalls FAIL -> 2C-SERVE FAIL (tool calls)" "[ \"\$(V)\" = '2C-SERVE FAIL (tool calls)' ] && grep -q \"^toolcalls FAIL TOOL-CALL RULE .*1 CONFIRMED LOST call(s) on the port: opencode/o-write-test r0 (seed 3110288) LOST? -> the arm's own parser parses \\['write'\\]\" $O/gates.txt"
setup; run TD MOCK_TC_LOSTCALL=TB,TP
chk "TD (part 2; the rule of 11-20) both arms lose a call (confirmed on both): still FAIL - a confirmed lost call on the port fails whatever the daily did" "[ \"\$(V)\" = '2C-SERVE FAIL (tool calls)' ] && grep -q '^toolcalls FAIL TOOL-CALL RULE .*1 CONFIRMED LOST' $O/gates.txt"
setup; run GD MOCK_GUARD_OFF=SP
chk "GD (part 3) the served form answers the DeepSeek request: guard_SP FAIL -> 2C-SERVE FAIL (mismatch guard)" "[ \"\$(V)\" = '2C-SERVE FAIL (mismatch guard)' ] && grep -q '^guard_SP FAIL' $O/gates.txt && grep -q '^guard_TP PASS' $O/gates.txt"
setup; run GB MOCK_GUARD_OFF=TB
chk "GB (part 3) the daily's own guard fails (INFO): still PASS, with a FLAG" "[ \"\$(V)\" = '2C-SERVE PASS IN EVERY PART' ] && grep -q '^FLAG the daily.s own guard check failed' $O/decision.txt"
setup; run PN MOCK_SRVPIN_OFF=1
chk "PN (part 4) the server processes lack STRATA_BLOCKING_CONSOLE: srvpins FAIL on TP SP SV -> 2C-SERVE FAIL (server pins)" "[[ \"\$(V)\" == '2C-SERVE FAIL (server pins'* ]] && [ \$(grep -cE '^srvpins_(TP|SP|SV) FAIL .*BLOCKING_CONSOLE=unset' $O/gates.txt) = 3 ]"
setup; run LB MOCK_LAUNCH_BROKEN=1
chk "LB (part 4) a run-strata.sh without its env line: launcher FAIL -> 2C-SERVE FAIL (server pins)" "[ \"\$(V)\" = '2C-SERVE FAIL (server pins)' ] && grep -q '^launcher FAIL LAUNCHER PATH FAILED: .*mapfile' $O/gates.txt"
setup; run KD MOCK_KEEP=nodrop
chk "KD (part 5) the engine keeps K2's session past K3 (no drop line): keep_SP FAIL -> 2C-SERVE FAIL (keep=1)" "[ \"\$(V)\" = '2C-SERVE FAIL (keep=1)' ] && grep -q '^keep_SP FAIL .*0 drop line(s) before its stats line' $O/gates.txt"
setup; run KM MOCK_KEEP=miss
chk "KM (part 5) K1's continuation re-reads the thinking: keep_SP FAIL" "[ \"\$(V)\" = '2C-SERVE FAIL (keep=1)' ] && grep -q '^keep_SP FAIL .*re-read' $O/gates.txt"
setup; run KW MOCK_KEEP=wrapup2
chk "KW (part 5) K2's wrap-up fit after all: keep_SP NOT DECIDED -> 2C-SERVE NOT DECIDED (keep=1)" "[ \"\$(V)\" = '2C-SERVE NOT DECIDED (keep=1)' ] && grep -q '^keep_SP NOT-DECIDED .*K2 ran 2 passes' $O/gates.txt"
setup; run CM MOCK_CONT_MISS=1
chk "CM (part 5) a continuation that did not resume: cont_SP FAIL -> 2C-SERVE FAIL (keep=1)" "[ \"\$(V)\" = '2C-SERVE FAIL (keep=1)' ] && grep -q '^cont_SP FAIL continuations: 3 hits, 1 misses' $O/gates.txt"
setup; run PW MOCK_PIC_WRONG=SP
chk "PW (part 6; Karl 11-21) P3's own reader at 2,000 (SP) reads the table wrong: pic_answers FAIL -> 2C-SERVE FAIL (pictures) + a FLAG (it reads less than the mtmd)" "[ \"\$(V)\" = '2C-SERVE FAIL (pictures)' ] && grep -q '^pic_answers FAIL P3.s own reader at 2,000 did not read the table right' $O/gates.txt && grep -q '^FLAG P3.s own reader at 2,000 read LESS than the daily.s mtmd' $O/decision.txt"
setup; run PM MOCK_PIC_WRONG=SV
chk "PM (part 6) the mtmd comparison (SV) reads the table wrong: NOT DECIDED (pictures) - no baseline this time" "[ \"\$(V)\" = '2C-SERVE NOT DECIDED (pictures)' ] && grep -q '^pic_answers NOT-DECIDED the daily.s mtmd reader did not read the table right' $O/gates.txt"
setup; run PB MOCK_PIC_TOKENS=SP:1000
chk "PB (part 6; Karl 11-21) P3's answers report a 1,000-token picture (the 2,000 budget not in force): pic_budget FAIL -> 2C-SERVE FAIL (pictures); the answers still right" "[ \"\$(V)\" = '2C-SERVE FAIL (pictures)' ] && grep -q '^pic_budget FAIL the budget is NOT AS CONFIGURED: SP P1 describe n1: 1002 prompt tokens, outside 1600-2150' $O/gates.txt && grep -q '^pic_answers PASS' $O/gates.txt"
setup; run NR MOCK_NEWR=$M/readers/not-built
chk "NR (part 6) P3's own reader not built: P3 cannot serve its pictures - the config check fails, a hard refusal (exit 6), no begin" "[ $RC = 6 ] && [ \$(nbeg) = 0 ] && grep -q \"the gate's configs do not check out\" $O/result.txt && grep -q '^cfg FAIL .*own reader .*not an executable file' $O/gates.txt"
setup; run SL MOCK_NO_V2LINE_AT=-SV
chk "SL SV's start without the v2 kernels' line: sl_SV FAIL -> 2C-SERVE FAIL (build / config / start checks) naming SV" "[[ \"\$(V)\" == '2C-SERVE FAIL (build / config / start checks'* ]] && grep -q '^sl_SV FAIL' $O/gates.txt && grep -q 'startlines_P3: 1 of 3 counted P3 starts fail (SV)' $O/decision.txt"
setup; run FK MOCK_FORK_OFF=1
chk "FK the fork OFF in P3's engines behind the config: env_ FAIL on TP SP SV -> 2C-SERVE FAIL (build / config / start checks)" "[[ \"\$(V)\" == '2C-SERVE FAIL (build / config / start checks'* ]] && [ \$(grep -cE '^env_(TP|SP|SV) FAIL' $O/gates.txt) = 3 ]"
setup; run V MOCK_SWAP_AT=-TP
chk "V (the standing swap rule) VmSwap during TP: swap_TP FAIL, TP left out -> its checks not written: NOT DECIDED (tool calls, mismatch guard, server pins), named" "grep -q '^swap_TP FAIL VmSwap > 0 during TP: peak 2048 kB' $O/gates.txt && ! grep -qE '^(toolcalls|undecl_TP|guard_TP|srvpins_TP) ' $O/gates.txt && [ \"\$(V)\" = '2C-SERVE NOT DECIDED (tool calls, mismatch guard, server pins)' ] && grep -q 'swap_TP left out' $O/decision.txt"
setup; run NT MOCK_LIMIT_S=6 MOCK_SLEEP_AT=-SP MOCK_SLEEP_S=20
chk "NT SP past its limit (6 s here): timeout_SP FAIL, SP left out (keep / guard SP / pictures not decided), the gap went on (SV ran), exit 0" "[ $RC = 0 ] && grep -q '^timeout_SP FAIL .*ran past its limit of 6 s' $O/gates.txt && grep -q 'server g3c[0-9]*-SV ' $O/summary.txt && [[ \"\$(V)\" == '2C-SERVE NOT DECIDED ('* ]] && [[ \"\$(V)\" == *keep=1* ]] && [[ \"\$(V)\" == *pictures* ]]"
setup; run F3 MOCK_FATAL_AT=-SV MOCK_LOST_AT=-SP
chk "F3 an engine restart on SV and #3961's lost-answer line on SP: 2C-SERVE FAIL (... build / config / start checks), fatal_SV and lost_answers named" "[[ \"\$(V)\" == '2C-SERVE FAIL ('*'build / config / start checks'* ]] && grep -q 'fatal_SV: FAIL' $O/decision.txt && grep -q '^lost_answers FAIL' $O/gates.txt"
setup; run DL G2C_MAX_MIN=0
chk "DL a 0-min deadline: the gap opens and closes, every start skipped -> NOT DECIDED, end once" "[ $RC = 0 ] && [ \$(nbeg) = 1 ] && [ \$(nend) = 1 ] && [[ \"\$(V)\" == '2C-SERVE NOT DECIDED ('* ]] && ! grep -q 'server g3c' $O/summary.txt && grep -q 'skipped TB' $O/summary.txt && grep -q 'skipped SP' $O/summary.txt"
setup; run WD MOCK_WDG_S=2 MOCK_SLEEP_AT=-TB MOCK_SLEEP_S=4
chk "WD the watchdog: still open past its (mock) time -> its one line; the gap still ends normally" "grep -q 'mock watchdog: the gap is still open past its deadline' $M/wdg.log && [ $RC = 0 ] && [ \$(nend) = 1 ]"

setup; run S2 MOCK_S2=$M/s2-forkon.json
chk "S2 a stage-2 config that is not its recipe (the fork on in P2): a hard refusal (exit 6), the config check names make_p3.py (P3 is not its output from this P2), no begin" "[ $RC = 6 ] && [ \$(nbeg) = 0 ] && grep -q \"the gate's configs do not check out\" $O/result.txt && grep -q '^cfg FAIL .*make_p3.py' $O/gates.txt && grep -q '^pins PASS r26-port0217-p3.json' $O/gates.txt"
setup; run P3 MOCK_P3=$M/p3-pooldep0.json
chk "P3 (Karl 11-21) a P3 that is not make_p3.py's output (STRATA_POOL_DEP back to 0): a hard refusal (exit 6), the pins FAIL naming Karl's 11-21 adoption, the config check names make_p3.py, no begin" "[ $RC = 6 ] && [ \$(nbeg) = 0 ] && grep -q \"the gate's configs do not check out\" $O/result.txt && grep -q \"^pins FAIL p3-pooldep0.json.*STRATA_POOL_DEP=0 (want 1: Karl's 11-21 adoption)\" $O/gates.txt && grep -q '^cfg FAIL .*make_p3.py' $O/gates.txt"
setup; run PX MOCK_P_MISSING=1
chk "PX the stage-2 engine missing: exit 6, no begin" "[ $RC = 6 ] && [ \$(nbeg) = 0 ] && grep -q 'engine-r26p0217s2/strata is missing' $O/result.txt"
setup; run MQ MOCK_MMQ_ON=1
chk "MQ a build with an MMQ line: exit 6, no begin" "[ $RC = 6 ] && [ \$(nbeg) = 0 ] && grep -q 'not v0.2.17.s default no-MMQ build.*names STRATA_MMQ' $O/result.txt"
setup; run B8 MOCK_BUILD8_FAIL=1
chk "B8 the configure log without 8-row windows: exit 6, no begin" "[ $RC = 6 ] && [ \$(nbeg) = 0 ] && grep -q 'does not say 8-row windows' $O/result.txt"
setup; run WW MOCK_NOW="2026-11-18 16:45"
chk "WW Wed 16:45 (the 90-min run would end past 18:00): busy (exit 1), no begin" "[ $RC = 1 ] && [ \$(nbeg) = 0 ] && grep -q 'outside the working window' $O/result.txt"
setup; run WE MOCK_NOW="2026-11-21 10:00"
chk "WE Saturday: busy, no begin" "[ $RC = 1 ] && [ \$(nbeg) = 0 ] && grep -q 'not inside 07:00-18:00 of a weekday' $O/result.txt"
setup; run WB MOCK_BEGIN_NOW="2026-11-18 17:20"
chk "WB the window closed while begin waited (PG_MAY_START said no): busy, no lock, the hold lifted, 8080 untouched" "[ $RC = 1 ] && [ \$(nbeg) = 1 ] && [ \$(nend) = 0 ] && [ ! -e $M/lockpid ] && [ ! -e $M/hold ] && grep -q 'it closed while port_gap4.sh begin waited' $O/result.txt"
setup; run K MOCK_BUILD_ACTIVE=1
chk "K a build unit active: exit 1 (busy), no begin" "[ $RC = 1 ] && [ \$(nbeg) = 0 ] && grep -q 'a build unit .* is still active' $O/result.txt"
setup; sleep 600 > /dev/null 2>&1 < /dev/null & SPID=$!; echo $SPID > $M/lockpid; run J; kill $SPID 2> /dev/null; rm -f $M/lockpid
chk "J another gap holds the lock: exit 1 (busy), no begin" "[ $RC = 1 ] && [ \$(nbeg) = 0 ] && grep -q 'another gap holds the test lock' $O/result.txt"
setup; echo "phase 4 gap: another gap's work (since now)" > $M/hold; run HF
chk "HF the research queue held by someone else: busy, no begin" "[ $RC = 1 ] && [ \$(nbeg) = 0 ] && grep -q 'research queue is held by someone else' $O/result.txt"
setup; mkdir -p $O; echo keep > $O/marker; bash -c 'exec -a gap-gate0217p3c-fake sleep 600' > /dev/null 2>&1 < /dev/null & FP=$!; sleep 0.3; echo $FP > $M/driver.pid
run I; kill $FP 2> /dev/null
chk "I a second instance exits 9 and touches nothing" "[ $RC = 9 ] && [ -s $M/out-I/marker ] && [ \"\$(cat $M/driver.pid)\" = $FP ] && [ \$(nbeg) = 0 ] && grep -q 'another gap-gate0217p3c.sh (pid $FP) is running' $M/I.out"
rm -f $M/driver.pid
FIND='{"repos": {"unsloth/Qwen4-Flash-GGUF": {"kind": "Flash", "access": {"private": false, "gated": false}, "weights": {"a.gguf": 1}}}}'
setup; echo "$FIND" > $M/state.json; run H
chk "H the priority hold before the gap: exit 8, no begin" "[ $RC = 8 ] && [ \$(nbeg) = 0 ] && grep -q '^HELD by the priority rule' $O/result.txt"
setup; run HP MOCK_PRIO_AT=-SP
chk "HP the priority rule finds open weights during SP: no later start (SV), the gap ends cleanly, exit 8, NOT DECIDED (stopped)" "[ $RC = 8 ] && ! grep -q 'server g3c[0-9]*-SV ' $O/summary.txt && [ \$(nend) = 1 ] && grep -q '^STOPPED by the priority rule' $O/result.txt && [[ \"\$(V)\" == '2C-SERVE NOT DECIDED (stopped'* ]]"
setup; run KE MOCK_KERR_AT=-TP
chk "KE a kernel error during TP: the engine killed at once, exit 3, no later start, the daily back, the marker kept, NOT DECIDED (stopped)" "[ $RC = 3 ] && ! alive $M/kerr-engine.pid && [ -e $M/out-KE/kerr.seen ] && ! grep -qE 'server g3c[0-9]+-(SP|SV) ' $O/summary.txt && [ \$(nend) = 1 ] && [ -s $M/kernel_error ] && grep -q '^KERNEL ERROR during the gap - stopped at once, the daily back on 8080 (it answers now); kwatch not cleared' $O/result.txt && [[ \"\$(V)\" == '2C-SERVE NOT DECIDED (stopped'* ]]"
setup; run KA MOCK_KFAIL_AT=g3c-after
chk "KA the kernel check after the daily came back fails: end once, the CPU checks and decide ran, exit 3, NOT DECIDED (stopped)" "[ $RC = 3 ] && [ \$(nend) = 1 ] && grep -q '^KERNEL ERROR after the gap.*the daily back on 8080 (it answers now)' $O/result.txt && [ \"\$(V)\" = '2C-SERVE NOT DECIDED (stopped)' ] && grep -q '^lossless PASS' $O/gates.txt"
setup; run N MOCK_ENGINES_LEFT=1
chk "N engines left after 8080 stopped: exit 5, the gap closed, nothing measured" "[ $RC = 5 ] && [ \$(nbeg) = 1 ] && [ \$(nend) = 1 ] && grep -q '^not run: engines still running after 8080 stopped' $O/result.txt && ! grep -q 'server g3c' $O/summary.txt"
setup; run K2 MOCK_END_FAIL=1
chk "K2 port_gap4.sh end fails: exit 4, an alert, the decision written" "[ $RC = 4 ] && grep -q '^port_gap4.sh end FAILED' $O/result.txt && [ -s $O/decision.txt ] && grep -q 'would alert: v0.2.17 P3 gate 2C-serve: 8080 not back' $O/summary.txt"
setup; bgrun T $O/summary.txt 'server g3c[0-9]+-TB ' MOCK_SLEEP_AT=-TB MOCK_SLEEP_S=4
chk "T a signal during a server run: exit 7, INTERRUPTED, the gap may still be open, no end, 8080's state named" "[ $RC = 7 ] && grep -q '^INTERRUPTED: the gap may still be open (tmp/port-gap.lockpid): close it with work/r22/port_gap4.sh end; 8080 is' $O/result.txt && [ \$(nend) = 0 ] && [ ! -e $M/driver.pid ]"
setup

# ---------------------------------------------------------------- the starter against a stub driver
ST=$M/starter
cat > $ST/drv.sh <<'EOF'
#!/bin/bash
# stub driver: MODE busy1 (busy once, then done), hold, busy, noresult, engines, other
ST=__ST__
n=$(( $(cat $ST/count 2> /dev/null || echo 0) + 1 )); echo $n > $ST/count
case $(cat $ST/mode) in
  busy1) if [ $n = 1 ]; then echo "not started (busy): mock" > $ST/result.txt; exit 1; fi; echo "DONE mock" > $ST/result.txt; exit 0;;
  hold) echo "HELD by the priority rule (mock)" > $ST/result.txt; exit 8;;
  busy) echo "not started (busy): mock" > $ST/result.txt; exit 1;;
  noresult) exit 1;;
  engines) echo "not run: engines still running after 8080 stopped (mock)" > $ST/result.txt; exit 5;;
  other) exit 9;;
esac
EOF
sed -i "s|__ST__|$ST|" $ST/drv.sh
printf '#!/bin/bash\necho "$*" >> %s/notify.log\n' $ST > $ST/notify.sh; chmod +x $ST/drv.sh $ST/notify.sh
sha() { sha256sum "$1" | cut -c1-12; }
srun() {   # srun NAME MODE [VAR=VALUE ...]: the starter with its test overrides -> rc in RC
  local n=$1 mode=$2; shift 2
  rm -f $ST/count $ST/result.txt $ST/notify.log $ST/starter.log; echo $mode > $ST/mode; rm -rf $ST/copies
  env GTS_DRIVER=$ST/drv.sh GTS_BUILD_UNITS="g3c-mock-no-such-unit g3c-mock-no-such-unit2" GTS_LOCKPID=$M/lockpid GTS_LOG=$ST/starter.log \
      GTS_COPIES=$ST/copies GTS_RESULT=$ST/result.txt GTS_POLL_S=1 GTS_RETRY_S=1 GTS_SETTLE_S=0 GTS_NOTIFY=$ST/notify.sh \
      "$@" timeout 120 bash $GD/gate-start.sh > $ST/$n.out 2>&1; RC=$?
  cp $ST/starter.log $ST/$n.log 2> /dev/null
  echo "--- starter $n: rc $RC"
}
ready() { echo "reviewed by mock: sha256 $(sha $ST/drv.sh), rules $(sha $GD/gate0217p3c_rules.py), mkcfg $(sha $GD/make_configs0217p3c.py), sclient $(sha $GD/serve_client.py), pclient $(sha $GD/pic_client.py), tclient $(sha $WS/work/r22/toolrecovery/toolrecovery_live.py), cr $(sha $WS/work/r23/confirm-0213/confirm0213_rules.py), dclient $(sha $WS/work/r23/confirm-0213/confirm_client.py), switch $(sha $WS/work/r23/switch-gap/switch_rules.py), ru $(sha $WS/work/r23/port0211_rules.py), g17 $(sha $WS/work/r22/g17_rules.py), sq $(sha $WS/work/r23/sampled-qwen/sq.py), mkid $(sha $WS/work/r26/gate-0217id/make_configs0217id.py), pb $(sha $WS/work/r22/pic_budget.py), s2a $(sha $S2AREAL), s2 $(sha $S2REAL), p3 $(sha $P3REAL), mkp3 $(sha $MKP3REAL), starter $(sha $GD/gate-start.sh)" > $ST/drv.sh.ready; }
setup; rm -f $ST/drv.sh.ready; srun S1 busy1
chk "S1 no .ready -> exit 6, an alert, no try" "[ $RC = 6 ] && grep -q 'v0.2.17 P3 gate 2C-serve not started' $ST/notify.log && [ ! -e $ST/count ]"
setup; ready; sed -i 's/, sclient [0-9a-f]*//' $ST/drv.sh.ready; srun S1b busy1
chk "S1b a .ready without the serve client's sha -> exit 6, no try" "[ $RC = 6 ] && [ ! -e $ST/count ]"
setup; ready; sed -i 's/, pclient [0-9a-f]*//' $ST/drv.sh.ready; srun S1c busy1
chk "S1c a .ready without the picture client's sha -> exit 6, no try" "[ $RC = 6 ] && [ ! -e $ST/count ]"
setup; ready; sed -i 's/, tclient [0-9a-f]*//' $ST/drv.sh.ready; srun S1e busy1
chk "S1e a .ready without the tool-call client's sha -> exit 6, no try" "[ $RC = 6 ] && [ ! -e $ST/count ]"
setup; ready; sed -i 's/, s2 [0-9a-f]*//' $ST/drv.sh.ready; srun S1f busy1
chk "S1f a .ready without the stage-2 config's sha -> exit 6, no try" "[ $RC = 6 ] && [ ! -e $ST/count ]"
setup; ready; sed -i 's/, p3 [0-9a-f]*//' $ST/drv.sh.ready; srun S1g busy1
chk "S1g (Karl 11-21) a .ready without P3's sha -> exit 6, no try" "[ $RC = 6 ] && [ ! -e $ST/count ]"
setup; ready; sed -i 's/, mkp3 [0-9a-f]*//' $ST/drv.sh.ready; srun S1h busy1
chk "S1h a .ready without make_p3.py's sha -> exit 6, no try" "[ $RC = 6 ] && [ ! -e $ST/count ]"
setup; ready; sed -i 's/, starter [0-9a-f]*//' $ST/drv.sh.ready; srun S1d busy1
chk "S1d a .ready without the starter's own sha -> exit 6, no try" "[ $RC = 6 ] && [ ! -e $ST/count ]"
setup; ready; sleep 600 > /dev/null 2>&1 < /dev/null & SPID=$!; echo $SPID > $M/lockpid; ( sleep 3; kill $SPID; rm -f $M/lockpid ) & srun S2 busy1
chk "S2 waited for the open gap to close, busy once, then done: 2 tries, exit 0" "[ $RC = 0 ] && [ \$(cat $ST/count) = 2 ] && grep -q 'a gap open: yes' $ST/S2.log && [ \$(ls $ST/copies | wc -l) = 2 ]"
setup; ready; srun S3 hold
chk "S3 the priority hold is final: 1 try, exit 8" "[ $RC = 8 ] && [ \$(cat $ST/count) = 1 ] && grep -q 'priority rule (final' $ST/S3.log"
setup; ready; srun S4 busy GTS_RETRY_FOR_S=4
chk "S4 busy past the retry window: exit 1, an alert, more than 1 try" "[ $RC = 1 ] && [ \$(cat $ST/count) -ge 2 ] && grep -q 'stayed busy' $ST/notify.log"
setup; ready; srun S5 noresult
chk "S5 the driver ended without a result line: exit 3, an alert, no retry" "[ $RC = 3 ] && [ \$(cat $ST/count) = 1 ] && grep -q 'without a result' $ST/notify.log"
setup; ready; srun S7 engines
chk "S7 engines left after 8080 stopped (exit 5): an alert, no retry" "[ $RC = 5 ] && [ \$(cat $ST/count) = 1 ] && grep -q 'v0.2.17 P3 gate 2C-serve not run' $ST/notify.log"
setup; ready; srun S8 other
chk "S8 another driver instance (exit 9): an alert, no retry" "[ $RC = 9 ] && [ \$(cat $ST/count) = 1 ] && grep -q 'another gate-2C-serve driver is running' $ST/notify.log"
setup; ready; srun S9 busy1 GTS_TEST_CORRUPT_SNAPSHOT=1
chk "S9 a snapshot that is not the reviewed file: exit 6, no try" "[ $RC = 6 ] && [ ! -e $ST/count ] && grep -q 'snapshot is not the reviewed file' $ST/notify.log"
setup; ready; echo "edited" >> $ST/drv.sh; srun S6 busy1
chk "S6 a driver edited after its review -> exit 6, no try" "[ $RC = 6 ] && [ ! -e $ST/count ]"
setup

echo "--- A decision.txt (first 12 lines, cut)"; head -12 $M/out-A/decision.txt | cut -c1-300
echo "--- A result.txt"; cut -c1-500 $M/out-A/result.txt
echo "gap-mock-test: $NCHK checks, $([ $F = 0 ] && echo 'ALL CHECKS PASSED' || echo 'FAILED')"
exit $F
