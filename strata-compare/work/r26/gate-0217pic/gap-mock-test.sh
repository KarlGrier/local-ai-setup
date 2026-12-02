#!/bin/bash
# gap-mock-test.sh - r26 (written 2026-11-20 at the desk by work/r26/gate-0217pic/scratch/make_gate0217pic.py): runs
# gap-gate0217pic.sh --mock against stubs under work/r26/gate-0217pic/scratch/mock, and the starter gate-start.sh against a stub
# driver, and checks their outputs. The stub section is gate picture A/B's reviewed mock's (work/r26/gate-0217pic/gap-mock-test.sh
# d91d1c7bbd00: with_server.sh, kcheck.sh, port_gap4.sh with PG_MAY_START, port0211_rules.py envcheck, nvidia-smi, the fake
# engines), renamed, + the picture client's stub (THE REAL pic_ab.py: its make, and its cmd_ask against its FakeServer at each
# arm's budget); the scenarios are this gate's. The rules run for real (gate0217pic_rules.py and, through it, picture A/B's pins /
# armenv / startlines / srvpins / window; make_configs0217pic.py; port0211_rules.py lost; afetch_rules.py priority). Nothing
# outside scratch/mock is written. Exit 0 = every check passed.
set -u -o pipefail
WS=/home/USER/ai-speed-testing/strata-compare; GD=$WS/work/r26/gate-0217pic; M=$GD/scratch/mock
STAMP=$GD/scratch/mock-start.stamp; touch $STAMP
P=$WS/.venv/bin/python; PY="$P -I -B"
S2REAL=$WS/results/r26/port0217/r26-port0217-s2.json; S2AREAL=$WS/results/r25/port0216/r25-port0216-s2.json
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
# MOCK_TC_SPUR=<tag>:<n>: n more responses with a spurious call on that tag's start; MOCK_TC_ERR=<tag>: one ERROR;
# MOCK_TC_LOST=<tag>[,<tag>]: record 2 (m2, an opencode must-call, rep 0) LOST? on those starts (run 1's case)
import json, os, sys, time
from pathlib import Path
from itertools import cycle
a = sys.argv[1:]
lab, out = a[a.index("--label") + 1], Path(a[a.index("--out-dir") + 1])
tag = out.name
out.mkdir(parents=True, exist_ok=True)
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
    if i == 2 and tag in os.environ.get("MOCK_TC_LOST", "").split(","):
        v = "LOST?"
    recs.append({"shape": shape, "expect": expect, "verdict": v, "flags": [], "label": lab, "id": f"m{i}", "rep": 0, "seed": 2810000 + 16 * i})
(out / f"live-{lab}-mock.jsonl").write_text("".join(json.dumps(r) + "\n" for r in recs))
if os.environ.get("SLOG"):   # (the live test can make undeclared calls too: they are in the same server log, before the probe's slice)
    with open(os.environ["SLOG"], "a") as f:
        f.write("[strata] 2 call(s) of a tool the request did not declare went out as call(s), the name as the model wrote it: run_tests (mock live test)\n")
print(f"  TOTAL 54 responses: {sum(r['verdict'].startswith('SPURIOUS') for r in recs)} with a spurious call, {sum(r['verdict'].startswith('LOST') for r in recs)} with a lost call, "
      f"{sum(r['verdict'] == 'ERROR' for r in recs)} errors")
EOF
cat > $M/clients/serve_client.py <<'EOF'
# mock serve_client.py undecl | guard | keep ...: THE REAL work/r26/gate-0217pic/serve_client.py's run_undecl / run_guard /
# run_keep against its own fake servers. MOCK_UNDECL_<tag>=call|text|words|malformed|mixed|nows|trailing|notstop (default call; the "went out" lines go into $SLOG as the
# server writes them, unless MOCK_WENT_OFF=1), MOCK_GUARD_OFF=<tag> (the DeepSeek request answered), MOCK_KEEP=ok|nodrop|miss|wrapup2|nocont
import importlib.util, os, sys
from pathlib import Path
REAL = "/home/USER/ai-speed-testing/strata-compare/work/r26/gate-0217pic/serve_client.py"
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
        P = [{"id": f"m{i}", "shape": "opencode", "expect": "call"} for i in range(54)]
        SHAPES = {"opencode": lambda d: ([], [], {})}
        def build_body(self, p, cache, args, rep):
            return {"seed": args.seed_base + 16 * int(p["id"][1:]) + rep, "stream": True}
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
# mock pic_client.py set | cpu | ask ...: THE REAL work/r26/gate-0217pic/pic_client.py (set on the real stored pictures, cpu with the
# fake reader processes the driver names, ask with a fake answer function: the table read right from truth.json unless
# MOCK_PIC_WRONG=<tag> (wrong durations))
import importlib.util, json, os, sys
from pathlib import Path
REAL = "/home/USER/ai-speed-testing/strata-compare/work/r26/gate-0217pic/pic_client.py"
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
    return {"n": n, "first_answer_token_s": 8.9 if n == 1 else 1.2, "total_s": 10.0, "usage": {"prompt_tokens": 1002}, "answer": ans}
sys.exit(C.cmd_ask(a[0], out, a[a.index("--label") + 1], setdir, ask_fn=fake))
EOF
$PY -c "import importlib.util as u; s = u.spec_from_file_location('p', '$GD/pic_client.py'); m = u.module_from_spec(s); s.loader.exec_module(m); print(m.FAKE_READER)" > $M/readers/fake.py.in
for k in old:mtmd new:own; do
  { echo "#!$P -I"; sed "s/__KIND__/${k#*:}/g; s/__SCALE__/1.0/" $M/readers/fake.py.in; } > $M/readers/${k%%:*}-reader; chmod +x $M/readers/${k%%:*}-reader
done
cat > $M/clients/pic_ab.py <<'EOF'
# mock pic_ab.py make DIR | ask URL OUTDIR --label L --set SETDIR --pass K: THE REAL work/r26/gate-0217pic/pic_ab.py (make: the real
# set; ask: its cmd_ask against its own FakeServer at the arm's budget), steered by MOCK_PB_TOK_<letter> (the picture tokens of that
# arm's answers: M 975, K 975, T 1960), MOCK_PB_ACC_<letter> (the share of characters right), MOCK_PB_FAIL_AT=<tag> (the server
# goes away), MOCK_PRIO_AT=<tag>, MOCK_SET_BAD=1 (make writes a set whose truth.json is not its recorded sha)
import importlib.util, json, os, sys
from pathlib import Path
REAL = "/home/USER/ai-speed-testing/strata-compare/work/r26/gate-0217pic/pic_ab.py"
s = importlib.util.spec_from_file_location("pic_ab_mock", REAL); C = importlib.util.module_from_spec(s); s.loader.exec_module(C)
a, E = sys.argv[1:], os.environ
if a[0] == "make":
    rc = C.cmd_make(a[1])
    if E.get("MOCK_SET_BAD") == "1":
        with open(os.path.join(a[1], "truth.json"), "a") as f:
            f.write("\n")
    sys.exit(rc)
out = a[2]
tag = Path(out).name
L = tag[0]
if E.get("MOCK_PRIO_AT") == tag:   # (the priority rule finds open weights during this start)
    (Path(__file__).resolve().parents[1] / "state.json").write_text('{"repos": {"unsloth/Qwen4-Flash-GGUF": {"kind": "Flash", '
        '"access": {"private": false, "gated": false}, "weights": {"Qwen4-Flash-Q4_K_M.gguf": 1}, "first_seen": "mock"}}, "polls": 9}')
setdir = a[a.index("--set") + 1]
fs = C.FakeServer(setdir, int(E.get(f"MOCK_PB_TOK_{L}", {"M": "975", "K": "975", "T": "1960"}[L])),
                  float(E.get(f"MOCK_PB_ACC_{L}", {"M": "0.95", "K": "0.93", "T": "0.99"}[L])), {"M": 0.6, "K": 0.2, "T": 0.3}[L], 0.05)
def ask(url, img, text, n, seed):
    if E.get("MOCK_PB_FAIL_AT") == tag and n == 5:
        raise ConnectionError("mock: the server went away")
    return fs(url, img, text, n, seed)
sys.exit(C.cmd_ask(a[1], out, a[a.index("--label") + 1], setdir, ask_fn=ask, pass_no=int(a[a.index("--pass") + 1]) if "--pass" in a else 1))
EOF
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
fake() { $M/engines/$1/g17pmock-eng 600 > /dev/null 2>&1 < /dev/null & echo $! >> $M/fake.pids; echo $!; }   # a fake engine (never named strata*)
$P -I -B - "$CFG" "$L" <<'PYEOF'
import json, os, sys
from pathlib import Path
cfg_path, lab = sys.argv[1], sys.argv[2]
M = Path(os.environ["SLOG"]).parents[1]
cfg = json.loads(Path(cfg_path).read_text())
env = dict(cfg.get("env", {}))
port = "engine-r26p0217s2" in cfg["exe"]
if port and os.environ.get("MOCK_FORK_ON") == "1":   # (the fork on behind P2's config: the env checks fail)
    env["STRATA_GR_FORK"] = "1"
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
for d in engine-r23afetch engine-r26p0217s2; do mkdir -p $M/engines/$d; cp /bin/sleep $M/engines/$d/g17pmock-eng; done
echo '{"plan": "confirm0213 (mock)", "main": ["think-s1", "code-s1", "W3-s1", "R1-s1", "R4-s1", "R4-s2"], "requests": []}' > $M/reqplan.json
$P -I -B -c "import json, sys; c = json.load(open(sys.argv[1])); c['env']['STRATA_GR_FORK'] = '1'; json.dump(c, open(sys.argv[2], 'w'), indent=2)" $S2REAL $M/s2-forkon.json
NEXTL=$($P -I -B -c "import importlib.util as u; s = u.spec_from_file_location('r', '$GD/gate0217pic_rules.py'); m = u.module_from_spec(s); s.loader.exec_module(m); print(m.NEXT_LINE)")
CLEAR='{"repos": {"Qwen/Qwen4-Flash": {"kind": "Flash", "access": {"private": false, "gated": "manual"}, "weights": {"model-00001.safetensors": 1}}}, "polls": 3, "last_poll": "mock"}'


# ---------------------------------------------------------------- the driver scenarios (the picture A/B)
F=0; NCHK=0
chk() { NCHK=$((NCHK + 1)); if ( eval "$2" ); then echo "  ok   $1"; else echo "  FAIL $1"; F=1; fi; }   # (a subshell: a check's exit ends only itself)
O=$M/out
setup() {   # a clean mock state (the watch state CLEAR, no gap open, no hold, no hooks left) - gate 2C-serve's, renamed
  [ -s $M/lockpid ] && kill $(cat $M/lockpid) 2> /dev/null
  for fp in $(cat $M/fake.pids 2> /dev/null); do kill $fp 2> /dev/null; done
  rm -f $M/pg4.log $M/lockpid $M/hold $M/engine-env.json $M/nvsmi.count $M/wdg.log $M/gate0217pic-priority-done $M/driver.pid
  rm -f $M/fake.pids $M/*-engine.pid $M/kernel_error $M/vmswap.kB $M/memav.GB $M/paid-env-*.txt $M/vmstat $M/swapused.MB
  rm -rf $M/logs $M/slogs $M/rb-cache $O; mkdir -p $M/logs $M/slogs
  echo "$CLEAR" > $M/state.json; echo '[]' > $M/ww.json
}
run() {   # run NAME [VAR=VALUE ...]: the driver in mock mode -> $M/NAME.out, rc in RC
  local n=$1; shift
  env "$@" timeout 900 bash $GD/gap-gate0217pic.sh --mock > $M/$n.out 2>&1; RC=$?
  rm -rf $M/out-$n; cp -r $O $M/out-$n 2> /dev/null
  echo "--- scenario $n: driver rc $RC"
}
bgrun() {   # bgrun NAME WAITFILE PATTERN [VAR=VALUE ...]: the driver in the background; TERM once PATTERN shows in WAITFILE
  local n=$1 wf=$2 pat=$3 i; shift 3
  env "$@" bash $GD/gap-gate0217pic.sh --mock > $M/$n.out 2>&1 & local dp=$!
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
VN() { sed -n ${1}p $O/verdict.txt 2> /dev/null; }
starts() { grep -oE 'server g17p[0-9]+-[A-Z0-9]+ ' $O/summary.txt | sed -E 's/^server g17p[0-9]+-//; s/ $//' | tr '\n' ','; }
DRV=$GD/gap-gate0217pic.sh
PYF="$GD/gate0217pic_rules.py $GD/make_configs0217pic.py $GD/pic_ab.py $GD/pic_client.py"
NEXTL=$($P -I -B -c "import importlib.util as u; s = u.spec_from_file_location('r', '$GD/gate0217pic_rules.py'); m = u.module_from_spec(s); s.loader.exec_module(m); print(m.NEXT_LINE)")

# U: an unknown argument runs nothing; the shell rules
sed -n '1,/^case \${1:-} in/p' $DRV > $M/argcheck.sh; echo 'echo PAST-THE-CHECK' >> $M/argcheck.sh
chk "U --bogus: exit 2, nothing after the check" "bash $M/argcheck.sh --bogus > $M/U.out 2>&1; [ \$? = 2 ] && ! grep -q PAST $M/U.out && grep -q 'nothing run' $M/U.out"
chk "U no cd command in the shell scripts, no os.chdir in the Python files, no /tmp path in any" "! grep -nE '(^[[:space:]]*|[;&|(][[:space:]]*)cd [\$/A-Za-z~]' $DRV $GD/gate-start.sh && ! grep -n 'os.chdir' $PYF && ! grep -nE '[ =\"]/tmp/' $DRV $GD/gate-start.sh $PYF"
chk "U every alert is a critical 'Strata gaps' notify-send; no pgrep -f / pkill in the driver or starter" "! grep -nE 'notify-send' $DRV $GD/gate-start.sh | grep -v -- '-a \"Strata gaps\" -u critical' | grep -v 'NOTIFY=' | grep -q . && ! grep -nE 'pgrep -f|pkill' $DRV $GD/gate-start.sh"
chk "U the picture client copy is 2C-serve's byte for byte; the generator's --check: the driver and the starter = its output" "cmp -s $GD/pic_client.py $WS/work/r26/gate-0217s2c/pic_client.py && $PY $GD/scratch/make_gate0217pic.py --check > /dev/null"
chk "U the driver keeps 2C-serve's machinery: the same refuse / hold / on_signal / end_gap / lock_sweep / test_cleanup / kill_ours / gwatch / kloop / wstop / srvrun / preflight / foreign / gpu_clear bodies (renamed)" "for f in refuse hold on_signal end_gap lock_sweep test_cleanup kill_ours gwatch kloop wstop srvrun preflight foreign gpu_clear; do diff <(sed -n \"/^\$f() {/,/^}/p\" $WS/work/r26/gate-0217s2c/gap-gate0217s2c.sh | sed 's/gate0217s2c/gate0217pic/g; s/gate-0217s2c/gate-0217pic/g; s/g17c/g17p/g; s/2C-SERVE/PICTURE A\\/B/g; s/2C-serve/picture A\\/B/g') <(sed -n \"/^\$f() {/,/^}/p\" $DRV) > /dev/null || { echo \$f; exit 1; }; done"

setup; run A MOCK_PUSHOUT_AT=-K1
chk "A exit 0, result DONE; the verdict 'PIC-AB DONE - the table for Karl (no adoption rule)', one line an arm, NOTHING SWITCHES last" "[ $RC = 0 ] && grep -q '^DONE (measurements only, nothing switched' $O/result.txt && [ \"\$(V)\" = 'PIC-AB DONE - the table for Karl (no adoption rule)' ] && [[ \"\$(VN 2)\" == 'PM (mtmd, 1,000): picture tokens 1025;'* ]] && [[ \"\$(VN 4)\" == 'P2K (own, 2,000): picture tokens 2010;'* ]] && [ \"\$(VN 5)\" = \"$NEXTL\" ]"
chk "A before begin: the window (65 min), CONFIG CHECK OK, 4 pin gates, CLIENT OK, the set made and PIC SET OK, reader_src PASS, rules.txt; after: begin once, end once" "b=\$(line_of $O/summary.txt 'mock port_gap4: gap open'); for p in 'a 65-min run' 'CONFIG CHECK OK' 'P2K.json: all 35 pins' 'CLIENT OK' 'PIC SET OK: 8 pictures' 'gate reader_src PASS' 'rules frozen'; do l=\$(line_of $O/summary.txt \"\$p\"); [ -n \"\$l\" ] && [ \$l -lt \$b ] || exit 1; done; [ \$(nbeg) = 1 ] && [ \$(nend) = 1 ] && [ ! -e $M/lockpid ]"
chk "A the order M1 K1 T1 T2 K2 M2; every start's env / armenv / fetch line PASS (18); 16 answers each; sl_ / srvpins_ PASS on all 6; lossless, lost_answers PASS; budget_ok PASS in decide; table.md written" "[ \"\$(starts)\" = 'M1,K1,T1,T2,K2,M2,' ] && [ \$(grep -cE '^(env|fenv|line)_(M|K|T)[12] PASS' $O/gates.txt) = 18 ] && for t in M1 K1 T1 T2 K2 M2; do [ \$(wc -l < $O/pictures/\$t/answers.jsonl) = 16 ] || exit 1; done; [ \$(grep -cE '^(sl|srvpins)_(M|K|T)[12] PASS' $O/gates.txt) = 12 ] && grep -q '^lossless PASS' $O/gates.txt && grep -q '^lost_answers PASS' $O/gates.txt && grep -q 'budget_ok: PASS' $O/decision.txt && [ -s $O/table.md ]"
chk "A the standing swap rule: K1's one push-out burst is logged only (info_swap_K1 INFO, no swap_K1); every test server got PAID_SEARCH_KIND=test and no run id (6 servers); nothing to NOTES / ntfy / alert (mock)" "grep -q '^info_swap_K1 INFO .*first swap-out' $O/gates.txt && ! grep -q '^swap_K1 ' $O/gates.txt && [ \$(grep -lx 'PAID_SEARCH_KIND=test' $M/paid-env-*.txt | wc -l) = 6 ] && ! grep -q 'PAID_SEARCH_RUN' $M/paid-env-*.txt && grep -q 'would add to NOTES.md' $O/summary.txt"
setup; run B MOCK_PB_TOK_T=975
chk "B P2K's answers at ~1,000 picture tokens (the budget not as configured): 'PIC-AB FAIL (budget_ok)', the band named" "[[ \"\$(V)\" == 'PIC-AB FAIL (budget_ok'* ]] && grep -q 'NOT AS CONFIGURED' $O/decision.txt && grep -q 'the P2K band 1600-2150' $O/decision.txt"
setup; run V MOCK_SWAP_AT=-T1
chk "V VmSwap during T1: swap_T1 FAIL, T1 left out; P2K's row from T2 alone -> still DONE, T1 named as left out" "grep -q '^swap_T1 FAIL VmSwap > 0 during T1' $O/gates.txt && [ \"\$(V)\" = 'PIC-AB DONE - the table for Karl (no adoption rule)' ] && grep -q 'starts left out: T1 (swap_T1)' $O/decision.txt && [[ \"\$(VN 4)\" == *'starts T2' ]]"
setup; run V2 MOCK_FAIL_AT=-T1 MOCK_PB_FAIL_AT=T2
chk "V2 T1's server never served and T2's client failed (rc): no counted P2K start -> 'PIC-AB NOT DECIDED (... answers ...)', P2K's row NOT DECIDED" "[[ \"\$(V)\" == 'PIC-AB NOT DECIDED ('*answers* ]] && [[ \"\$(VN 4)\" == 'P2K (own, 2,000): NOT DECIDED'* ]] && grep -q '^rc_T1 FAIL' $O/gates.txt"
setup; run W MOCK_PB_ACC_K=0.80
chk "W P1K reads worse (80 % of the characters): DONE, P1K's CER the highest in the table (a measurement, no rule)" "[ \"\$(V)\" = 'PIC-AB DONE - the table for Karl (no adoption rule)' ] && $PY -c \"import json, sys; r = json.load(open('$O/decision.json'))['rows']; sys.exit(0 if r['P1K']['cer'] > max(r['PM']['cer'], r['P2K']['cer']) else 1)\""
setup; run KE MOCK_KERR_AT=-K1
chk "KE a kernel error during K1: exit 3, no later start, the daily back, NOT DECIDED (stopped)" "[ $RC = 3 ] && ! grep -q 'server g17p[0-9]*-T1 ' $O/summary.txt && [ \$(nend) = 1 ] && [[ \"\$(V)\" == 'PIC-AB NOT DECIDED (stopped'* ]]"
setup; run DL GPIC_MAX_MIN=0
chk "DL a 0-min deadline: the gap opens and closes, every start skipped -> NOT DECIDED, end once" "[ $RC = 0 ] && [ \$(nbeg) = 1 ] && [ \$(nend) = 1 ] && [[ \"\$(V)\" == 'PIC-AB NOT DECIDED ('* ]] && ! grep -q 'server g17p' $O/summary.txt && grep -q 'skipped M1' $O/summary.txt"
setup; run RS MOCK_READER_SRC=differ
chk "RS the own reader not shown to be v0.2.17's own (reader_src NOT-DECIDED): a hard refusal (exit 6), no begin" "[ $RC = 6 ] && [ \$(nbeg) = 0 ] && grep -q 'reader_src' $O/result.txt"
setup; run PS MOCK_SET_BAD=1
chk "PS the picture set not as recorded (truth.json changed after make): picset FAIL, a hard refusal (exit 6), no begin" "[ $RC = 6 ] && [ \$(nbeg) = 0 ] && grep -q 'the picture set does not check out' $O/result.txt && grep -q '^picset FAIL' $O/gates.txt"
setup; run WW MOCK_NOW="2026-11-18 16:56"
chk "WW Wed 16:56 (the 65-min run would end at 18:01: start by 16:55): busy (exit 1), no begin" "[ $RC = 1 ] && [ \$(nbeg) = 0 ] && grep -q 'outside the working window' $O/result.txt"
FIND='{"repos": {"unsloth/Qwen4-Flash-GGUF": {"kind": "Flash", "access": {"private": false, "gated": false}, "weights": {"a.gguf": 1}}}}'
setup; echo "$FIND" > $M/state.json; run H
chk "H the priority hold before the gap: exit 8, no begin" "[ $RC = 8 ] && [ \$(nbeg) = 0 ] && grep -q '^HELD by the priority rule' $O/result.txt"
setup; run HP MOCK_PRIO_AT=K1
chk "HP the priority rule finds open weights during K1: no later start, the gap ends cleanly, exit 8, NOT DECIDED (stopped)" "[ $RC = 8 ] && ! grep -q 'server g17p[0-9]*-T1 ' $O/summary.txt && [ \$(nend) = 1 ] && [[ \"\$(V)\" == 'PIC-AB NOT DECIDED (stopped'* ]]"
setup; bgrun T $O/summary.txt 'server g17p[0-9]+-K1 ' MOCK_SLEEP_AT=-K1 MOCK_SLEEP_S=4
chk "T a signal during a server run: exit 7, INTERRUPTED, the gap may still be open, no end" "[ $RC = 7 ] && grep -q '^INTERRUPTED: the gap may still be open' $O/result.txt && [ \$(nend) = 0 ]"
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
  env GTS_DRIVER=$ST/drv.sh GTS_BUILD_UNITS="g17p-mock-no-such-unit g17p-mock-no-such-unit2" GTS_LOCKPID=$M/lockpid GTS_LOG=$ST/starter.log \
      GTS_COPIES=$ST/copies GTS_RESULT=$ST/result.txt GTS_POLL_S=1 GTS_RETRY_S=1 GTS_SETTLE_S=0 GTS_NOTIFY=$ST/notify.sh \
      "$@" timeout 120 bash $GD/gate-start.sh > $ST/$n.out 2>&1; RC=$?
  cp $ST/starter.log $ST/$n.log 2> /dev/null
  echo "--- starter $n: rc $RC"
}
ready() { echo "reviewed by mock: sha256 $(sha $ST/drv.sh), rules $(sha $GD/gate0217pic_rules.py), mkcfg $(sha $GD/make_configs0217pic.py), pab $(sha $GD/pic_ab.py), pclient $(sha $GD/pic_client.py), r2c $(sha $WS/work/r26/gate-0217s2c/gate0217s2c_rules.py), mk2c $(sha $WS/work/r26/gate-0217s2c/make_configs0217s2c.py), dclient $(sha $WS/work/r23/confirm-0213/confirm_client.py), switch $(sha $WS/work/r23/switch-gap/switch_rules.py), ru $(sha $WS/work/r23/port0211_rules.py), g17 $(sha $WS/work/r22/g17_rules.py), sq $(sha $WS/work/r23/sampled-qwen/sq.py), mkid $(sha $WS/work/r26/gate-0217id/make_configs0217id.py), pb $(sha $WS/work/r22/pic_budget.py), s2a $(sha $S2AREAL), s2 $(sha $S2REAL), starter $(sha $GD/gate-start.sh)" > $ST/drv.sh.ready; }
setup; rm -f $ST/drv.sh.ready; srun S1 busy1
chk "S1 no .ready -> exit 6, an alert, no try" "[ $RC = 6 ] && grep -q 'v0.2.17 gate picture A/B not started' $ST/notify.log && [ ! -e $ST/count ]"
for key in pab pclient r2c mk2c rules s2 starter; do
  setup; ready; sed -i "s/, $key [0-9a-f]*//" $ST/drv.sh.ready; srun S1$key busy1
  chk "S1$key a .ready without the $key sha -> exit 6, no try" "[ $RC = 6 ] && [ ! -e $ST/count ]"
done
setup; ready; sleep 600 > /dev/null 2>&1 < /dev/null & SPID=$!; echo $SPID > $M/lockpid; ( sleep 3; kill $SPID; rm -f $M/lockpid ) & srun S2 busy1
chk "S2 waited for the open gap to close, busy once, then done: 2 tries, exit 0" "[ $RC = 0 ] && [ \$(cat $ST/count) = 2 ] && grep -q 'a gap open: yes' $ST/S2.log && [ \$(ls $ST/copies | wc -l) = 2 ]"
setup; ready; srun S3 hold
chk "S3 the priority hold is final: 1 try, exit 8" "[ $RC = 8 ] && [ \$(cat $ST/count) = 1 ]"
setup; ready; srun S5 noresult
chk "S5 the driver ended without a result line: exit 3, an alert, no retry" "[ $RC = 3 ] && [ \$(cat $ST/count) = 1 ] && grep -q 'without a result' $ST/notify.log"
setup; ready; srun S9 busy1 GTS_TEST_CORRUPT_SNAPSHOT=1
chk "S9 a snapshot that is not the reviewed file: exit 6, no try" "[ $RC = 6 ] && [ ! -e $ST/count ] && grep -q 'snapshot is not the reviewed file' $ST/notify.log"
setup; ready; echo "edited" >> $ST/drv.sh; srun S6 busy1
chk "S6 a driver edited after its review -> exit 6, no try" "[ $RC = 6 ] && [ ! -e $ST/count ]"
setup

echo "--- A verdict.txt"; cut -c1-400 $M/out-A/verdict.txt
echo "--- A table.md"; cat $M/out-A/table.md
echo "gap-mock-test: $NCHK checks, $([ $F = 0 ] && echo 'ALL CHECKS PASSED' || echo 'FAILED')"
exit $F
