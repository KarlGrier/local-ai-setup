#!/bin/bash
# (2026-11-30, ocq) the OCQ speed gate's mock test: the final speed comparison's, renamed by work/r26/gate-ocqs/scratch/make_gateocqs.py
# (B = P3 as served, P3 = the candidate on the ON engine).
# gap-mock-test.sh - runs gap-gateocqs.sh --mock [--part-a | --part-b] against stubs under work/r26/gate-ocqs/scratch/mock,
# and the starter gate-start.sh against a stub driver, and checks their outputs (gate 2B's work/r25/gate-0216s2b/gap-mock-test.sh, copied
# by work/r26/gate-ocqs/scratch/make_gateocqs.py, then changed: the arm P3, the mid-size part with its finite check, the
# plain words, the two parts). Every tool the driver calls is a stub there (with_server.sh, kcheck.sh, srv.sh, stopmon.sh,
# port_gap4.sh (it runs PG_MAY_START as the real one does), gap9_verdicts.py, patchtest.sh, nvidia-smi, port0211_rules.py's
# envcheck, confirm_client.py - stage 1's stub: gap GBAL's stored base starts results/r24/gaps/GBAL/req/FB1-4 as every decode
# start, their generated ms scaled by MOCK_DEC_* -, and prompt_client.py, whose stub RUNS THE REAL
# work/r26/gate-ocqs/prompt_client.py (its run() against its own FakeServer, steered by MOCK_*: the real records reach the
# rules; the mid-size starts' logprobs by MOCK_LP_<tag>); the driver's mock mode skips the real preflight / file / engine / tree
# checks, never kills a real process, never queries the GPU and writes no NOTES.md / alert / ntfy. The rules run for real:
# gateocqs_rules.py (armenv on the stubs' fake /proc readings with its dump, pins, promptplan, window on a mock clock and
# state file, startlines on every P3 start, decide), make_configsocqs.py (into the mock's folder, --no-sha, from the real
# 2A P2 / P2 / P3 configs - read only), confirm0213_rules.py is not called (the mock's request plan is a stub file),
# switch_rules.py startline, port0211_rules.py lost / pcie, afetch_rules.py priority (on a mock state file). Fake engines are
# copies of sleep named gosmock-eng (never strata*), stopped by the test. Nothing outside scratch/mock is written. Exit 0 =
# every check passed.
set -u -o pipefail
WS=/home/USER/ai-speed-testing/strata-compare; GD=$WS/work/r26/gate-ocqs; M=$GD/scratch/mock
STAMP=$GD/scratch/mock-start.stamp; touch $STAMP
P=$WS/.venv/bin/python; PY="$P -I -B"
P3REAL=$WS/results/r26/port0217/r26-port0217-p3.json
rm -rf $M; mkdir -p $M/bin $M/lib $M/kr $M/ru $M/clients $M/logs $M/slogs $M/starter
# ---------------------------------------------------------------- the stubs
cat > $M/bin/mockeng.py <<'EOF'
# mockeng.py (gap-mock-test.sh only): the stub decode client's records and log lines (stage 1's)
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
if cmd == "decode":                 # decode OUTDIR: GBAL's stored base start FBk as this start's (gen ms x MOCK_DEC_<tag|arm>)
    out = Path(a[0]); tag = out.name; k = {"B1": 1, "B4": 2, "B5": 3, "B8": 4, "P2": 1, "P3": 2, "P6": 3, "P7": 4}[tag]   # (both arms: FB1-4)
    f = float(os.environ.get(f"MOCK_DEC_{tag}", os.environ.get(f"MOCK_DEC_{tag[0]}", "1.0")))
    t = (GBAL / f"FB{k}" / "engine.out").read_text(errors="replace")
    t = re.sub(r"(\d+) generated in (\d+) ms", lambda m: f"{m.group(1)} generated in {round(int(m.group(2)) * f)} ms", t)
    if os.environ.get("MOCK_ADM0_AT") == tag:   # (the fetch tier unexercised in this start)
        t = re.sub(r"strata serve: fetch: \d+ admissions", "strata serve: fetch: 0 admissions", t)
    out.mkdir(parents=True, exist_ok=True)
    (out / "engine.out").write_text(t)
    names = ("think-s1", "code-s1", "W3-s1", "R1-s1", "R4-s1", "R4-s2")
    (out / "rec.jsonl").write_text("".join(json.dumps({"name": n, "ids": [1, 2, 3], "finish": "stop", "completion_tokens": 512,
        "eng_runs_seen": 2 if n == "R1-s1" else 1, "continuation": n == "R1-s1", "think_limit": 3072 if n == "R1-s1" else None})
        + "\n" for n in names))
    # (only the stats and fetch lines reach the engine log: GBAL's stored slice also holds the daily's own start lines - its v2
    # line among them - which would mask a missing start line on P3's decode starts; the start lines come from with_server.sh)
    append(elog, "".join(x + "\n" for x in t.splitlines() if re.match(r"strata serve: (prompt \d|fetch: )", x)))
    append(slog, "".join("[strata] done: 512 tokens in 4 s (128.0 tok/s) (stop, cancel=False)\n" for _ in names))
    if os.environ.get("MOCK_LOST_AT") and lab.endswith(os.environ["MOCK_LOST_AT"]):
        append(slog, "[strata] a request ended without an answer and without a finish reason; it is answered as an error\n")
    print(f"done: 6 of 6 requests (main), decode x {f} (mock)")
EOF
cat > $M/clients/prompt_client.py <<'EOF'
# mock prompt_client.py URL OUTDIR --size S | --short --label L --elog-base N: THE REAL work/r26/gate-ocqs/prompt_client.py's
# run() against its own FakeServer (its stats lines into $ELOG, as an engine would), steered by: MOCK_CP_<arm>_<size> (the cold
# read rate x), MOCK_WARM_<arm>_<size> (the follow-ups' read ms x), MOCK_NOREUSE=<arm>_<size> (the follow-ups re-read their
# context), MOCK_SHORT_<arm> (the short read rate x), MOCK_PARK_<arm> (the save in ms before each new short conversation;
# default 3), MOCK_WRONG_AT=<tag> (wrong answers), MOCK_PCFAIL_AT=<tag>:<n> (request n fails), MOCK_REREAD=<tag | arm_size>:<f0-f3 |
# all>:<tokens | all> (those follow-ups re-read that many tokens of the conversation: review 11-19); a 0.2 % pass-to-pass jitter;
# (11-23) --mid SIZE: the mid-size start, MOCK_LP_<tag> its logprobs (ok / nan / inf / none / short / e879)
import importlib.util, os, re, sys
from pathlib import Path
REAL = "/home/USER/ai-speed-testing/strata-compare/work/r26/gate-ocqs/prompt_client.py"
s = importlib.util.spec_from_file_location("prompt_client_mock", REAL); C = importlib.util.module_from_spec(s); s.loader.exec_module(C)
a = sys.argv[1:]
url, out = a[0], a[1]
short = "--short" in a
mid = a[a.index("--mid") + 1] if "--mid" in a else None
size = a[a.index("--size") + 1] if "--size" in a else mid
base = int(a[a.index("--elog-base") + 1]) if "--elog-base" in a else 0
E = os.environ
tag = Path(out).name
m = re.match(r"[csm]\d*([BP])(\d)$", tag)
arm, k = m.group(1), int(m.group(2))
jit = 1.0 + 0.002 * (k - 2)
fs = {}
if short:
    fs["short_rate"] = 2500 * jit * float(E.get(f"MOCK_SHORT_{arm}", "1.0"))
    fs["park_ms"] = int(E.get(f"MOCK_PARK_{arm}", "3"))
else:
    fs["rate"] = 4400 * jit * float(E.get(f"MOCK_CP_{arm}_{size}", "1.0"))
    fs["warm_ms"] = max(1, round(40 * jit * float(E.get(f"MOCK_WARM_{arm}_{size}", "1.0"))))
    fs["noreuse"] = E.get("MOCK_NOREUSE") == f"{arm}_{size}"
if mid:
    fs["lp"] = E.get(f"MOCK_LP_{tag}", "ok")
fs["wrong"] = E.get("MOCK_WRONG_AT") == tag
rr = E.get("MOCK_REREAD", "")
if rr and not short:
    tgt, fk, ex = rr.split(":")
    if tgt in (tag, f"{arm}_{size}"):
        fs["reread"] = (10 ** 9 if ex == "all" else int(ex), None if fk == "all" else {int(fk[1:])})
pf = E.get("MOCK_PCFAIL_AT", "")
if pf and pf.split(":")[0] == tag:
    fs["fail_at"] = int(pf.split(":")[1])
elog = E["ELOG"]
sys.exit(C.run(url, out, size, "mock", elog, base, post=C.FakeServer(elog, **fs), wait_s=1, settle_s=0, short=short, mid=bool(mid)))
EOF
printf 'import subprocess, sys\nfrom pathlib import Path\nM = Path(__file__).resolve().parents[1]\nsys.exit(subprocess.call([sys.executable, "-I", "-B", str(M / "bin/mockeng.py"), "decode", sys.argv[2]]))\n' > $M/clients/confirm_client.py
cat > $M/lib/with_server.sh <<'EOF'
#!/bin/bash
# mock with_server.sh LABEL CFG -- CMD: the engine's start lines into the config's log, the fake /proc env, the server log,
# then CMD with $ELOG / $SLOG
M=$(dirname $(dirname $(readlink -f $0))); P=/home/USER/ai-speed-testing/strata-compare/.venv/bin/python
L=$1 CFG=$2; shift 3
export ELOG=$($P -I -c "import json, sys; print(json.load(open(sys.argv[1]))['log'])" $CFG)
mkdir -p $(dirname $ELOG); touch $ELOG
export SLOG=$M/slogs/server_${L}_mock.log MOCK_LABEL=$L
env | grep '^PAID_SEARCH' | sort > $M/paid-env-$L.txt   # (what the test server would inherit)
echo "# mock server log $L ($CFG)" > $SLOG
echo "=== mock $L start ($CFG)"
[ -n "${MOCK_FAIL_AT:-}" ] && [[ $L == *"$MOCK_FAIL_AT" ]] && { echo "server exited (mock)"; exit 1; }
fake() { $M/engines/$1/gosmock-eng 600 > /dev/null 2>&1 < /dev/null & echo $! >> $M/fake.pids; echo $!; }   # a fake engine (never named strata*)
$P -I -B - "$CFG" "$L" <<'PYEOF'
import json, os, sys
from pathlib import Path
cfg_path, lab = sys.argv[1], sys.argv[2]
M = Path(os.environ["SLOG"]).parents[1]
cfg = json.loads(Path(cfg_path).read_text())
env = dict(cfg.get("env", {}))
port = "engine-r26p0217s2-ocq" in cfg["exe"]
if port and os.environ.get("MOCK_FORK_OFF") == "1":   # (the fork OFF behind P3's config: the env checks fail)
    env["STRATA_GR_FORK"] = "0"
sha = "f078f2684360" if "engine-r26p0217s2/" in cfg["exe"] else os.environ.get("MOCK_P_SHA", "abcdefabcdef") if port else "?"
penv = dict(env, STRATA_GR_FORK="0") if port and os.environ.get("MOCK_FORK_SERVER") == "1" else dict(env)   # (the fork OFF in the server only)
if port and os.environ.get("MOCK_POOLDEP_SERVER") == "1":   # (STRATA_POOL_DEP=0 in the server only)
    penv["STRATA_POOL_DEP"] = "0"
(M / "engine-env.json").write_text(json.dumps({"procs": [{"pid": 4242, "env": env, "sha12": sha, "parent_env": penv,
    "parent_argv": ["python", cfg["server"], "--engine", "strata", "--config", os.path.abspath(cfg_path)]}]}))
nov2 = os.environ.get("MOCK_NO_V2LINE") == "1" or (os.environ.get("MOCK_NO_V2LINE_AT") and lab.endswith(os.environ["MOCK_NO_V2LINE_AT"]))
with open(cfg["log"], "a") as f:
    f.write("strata verify: the doorbell writes the CPU pool's Q8_K rows (mock)\nstrata mtp: EXACT speculative sampling on (STRATA_SPEC_EXACT)\n"
            "strata: cumulative draft length ON (STRATA_DRAFT_CUM mock)\nstrata: the cost gate prices draft steps 1-7 (mock)\n")
    if env.get("STRATA_PREFILL_V2") == "1" and not (port and nov2):
        f.write("strata: prompt experts: v2 kernels for IQ3_XXS gate/up (17 of 48 layers), IQ4_NL down (39 of 48 layers) (STRATA_PREFILL_V2=1, adapted from Basalt)\n")
    if env.get("STRATA_ADAPT_FETCH") == "2":
        f.write("strata serve: STRATA_ADAPT_FETCH=2: the PCIe share takes each layer's most-routed misses (mock)\n")
    if os.environ.get("MOCK_879_AT") and lab.endswith(os.environ["MOCK_879_AT"]):   # (11-23: the engine's #879 line in this start)
        f.write("strata serve: non-finite logits (#879) in a decode window at position 45001 (row 2): its tokens are not emitted (mock)\n")
    if os.environ.get("MOCK_UNWANTED_AT") and lab.endswith(os.environ["MOCK_UNWANTED_AT"]):
        f.write("NVIDIA: --prefill auto may take chunks up to 32768 (mock: the 026 switch lost)\n")
PYEOF
echo "server ready (mock: guard pid 1, server pid 2) load_time_s 1.0"
echo "engine pid 4242 pinned/locked: mock"
[ -n "${MOCK_SLEEP_AT:-}" ] && [[ $L == *"$MOCK_SLEEP_AT" ]] && sleep ${MOCK_SLEEP_S:-4}
if [ -n "${MOCK_SWAP_AT:-}" ] && [[ $L == *"$MOCK_SWAP_AT" ]]; then   # an engine of the gap with VmSwap 2048 kB for 1.5 s
  fp=$(fake engine-r26p0217s2-ocq); echo 2048 > $M/vmswap.kB; sleep 1.5; rm -f $M/vmswap.kB; kill $fp 2> /dev/null; wait $fp 2> /dev/null
fi
if [ -n "${MOCK_MEMLOW_AT:-}" ] && [[ $L == *"$MOCK_MEMLOW_AT" ]]; then   # MemAvailable 9 GB for 1.5 s (several polls)
  echo 9 > $M/memav.GB; sleep 1.5; rm -f $M/memav.GB
fi
vm() { local i o; read i o <<< "$(awk '/^pswpin /{i=$2} /^pswpout /{o=$2} END{print i + 0, o + 0}' $M/vmstat 2> /dev/null)"; printf 'pswpin %d\npswpout %d\n' $(( ${i:-0} + $1 )) $(( ${o:-0} + $2 )) > $M/vmstat; }
if [ -n "${MOCK_SWAPIN_AT:-}" ] && [[ $L == *"$MOCK_SWAPIN_AT" ]]; then   # a swap-in streak: 400 pages every 0.25 s for 2.5 s (~15 MB)
  sleep 0.5; for i in $(seq 10); do vm 400 0; sleep 0.25; done
fi
if [ -n "${MOCK_PUSHOUT_AT:-}" ] && [[ $L == *"$MOCK_PUSHOUT_AT" ]]; then   # ONE push-out burst (the first episode: logged only)
  sleep 0.5; for i in 1 2 3; do vm 0 600; sleep 0.3; done; sleep 1
fi
if [ -n "${MOCK_KERR_AT:-}" ] && [[ $L == *"$MOCK_KERR_AT" ]]; then   # a kernel error during the run: kwatch's marker, an engine to kill
  fake engine-r26p0217s2-ocq > $M/kerr-engine.pid; echo "Xid 79 (mock): GPU has fallen off the bus" > $M/kernel_error; sleep 1.5
fi
bash -c "$*"
[ -n "${MOCK_LEFTOVER_AT:-}" ] && [[ $L == *"$MOCK_LEFTOVER_AT" ]] && touch $M/leftover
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
           [ -n "${MOCK_BEGIN_NOW:-}" ] && export GOS_NOW="$MOCK_BEGIN_NOW" WORKWIN_NOW="$MOCK_BEGIN_NOW"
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
chmod +x $M/lib/*.sh $M/kr/*.sh $M/bin/nvidia-smi
for d in engine-r26p0217s2 engine-r26p0217s2-ocq; do mkdir -p $M/engines/$d; cp /bin/sleep $M/engines/$d/gosmock-eng; done
echo '{"plan": "confirm0213 (mock)", "main": ["think-s1", "code-s1", "W3-s1", "R1-s1", "R4-s1", "R4-s2"], "requests": []}' > $M/reqplan.json
# (a bad P3: STRATA_POOL_DEP back to 0 - the PIN / CONFIG FAIL case)
$P -I -B -c "import json, sys; c = json.load(open(sys.argv[1])); c['env']['STRATA_POOL_DEP'] = '0'; json.dump(c, open(sys.argv[2], 'w'), indent=2)" $P3REAL $M/p3-pooldep0.json
NPIN=$($P -I -B -c "import importlib.util as u; s = u.spec_from_file_location('r', '$GD/gateocqs_rules.py'); m = u.module_from_spec(s); s.loader.exec_module(m); print(len(m.pins3()) + len(m.ARG_PINS))")
NKEY=$($P -I -B -c "import importlib.util as u; s = u.spec_from_file_location('r', '$GD/gateocqs_rules.py'); m = u.module_from_spec(s); s.loader.exec_module(m); print(len(m.KEYS))")
NEXTL=$($P -I -B -c "import importlib.util as u; s = u.spec_from_file_location('r', '$GD/gateocqs_rules.py'); m = u.module_from_spec(s); s.loader.exec_module(m); print(m.NEXT_LINE)")
CLEAR='{"repos": {"Qwen/Qwen4-Flash": {"kind": "Flash", "access": {"private": false, "gated": "manual"}, "weights": {"model-00001.safetensors": 1}}}, "polls": 3, "last_poll": "mock"}'
EQ="ON AT LEAST AS FAST"
ORDER='c16B1,c16P1,c128B1,c128P1,c200B1,c200P1,c16P2,c16B2,c128P2,c128B2,c200P2,c200B2,c16B3,c16P3,c128B3,c128P3,c200B3,c200P3,m24B1,m24P1,m32B1,m32P1,m45B1,m45P1,sB1,sP1,sP2,sB2,sB3,sP3,B1,P2,P3,B4,B5,P6,P7,B8,'

# ---------------------------------------------------------------- the driver scenarios
F=0; NCHK=0
chk() { NCHK=$((NCHK + 1)); if eval "$2"; then echo "  ok   $1"; else echo "  FAIL $1"; F=1; fi; }
O=$M/out
setup() {   # a clean mock state (the watch state CLEAR, no gap open, no hold, no hooks left)
  [ -s $M/lockpid ] && kill $(cat $M/lockpid) 2> /dev/null
  for fp in $(cat $M/fake.pids 2> /dev/null); do kill $fp 2> /dev/null; done
  rm -f $M/pg4.log $M/lockpid $M/hold $M/engine-env.json $M/leftover $M/nvsmi.count $M/wdg.log $M/gateocqs-priority-done $M/driver.pid
  rm -f $M/fake.pids $M/*-engine.pid $M/kernel_error $M/vmswap.kB $M/memav.GB $M/paid-env-*.txt $M/vmstat $M/swapused.MB
  rm -rf $M/logs $M/slogs $M/rb-cache $O; mkdir -p $M/logs $M/slogs
  echo "$CLEAR" > $M/state.json; echo '[]' > $M/ww.json
}
run() {   # run NAME [VAR=VALUE ...]: the driver in mock mode -> $M/NAME.out, rc in RC
  local n=$1; shift
  env "$@" timeout 900 bash $GD/gap-gateocqs.sh --mock > $M/$n.out 2>&1; RC=$?
  rm -rf $M/out-$n; cp -r $O $M/out-$n 2> /dev/null
  echo "--- scenario $n: driver rc $RC"
}
runp() {  # runp NAME PART [VAR=VALUE ...]: the driver in mock mode for one part (--part-a / --part-b) -> $M/NAME.out, rc in RC
  local n=$1 pa=$2; shift 2
  env "$@" timeout 900 bash $GD/gap-gateocqs.sh --mock $pa > $M/$n.out 2>&1; RC=$?
  rm -rf $M/out-$n; cp -r $O $M/out-$n 2> /dev/null
  echo "--- scenario $n: driver rc $RC ($pa)"
}
bgrun() {   # bgrun NAME WAITFILE PATTERN [VAR=VALUE ...]: the driver in the background; TERM once PATTERN shows in WAITFILE
  local n=$1 wf=$2 pat=$3 i; shift 3
  env "$@" bash $GD/gap-gateocqs.sh --mock > $M/$n.out 2>&1 & local dp=$!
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
DRV=$GD/gap-gateocqs.sh

# U: an unknown argument runs nothing - the check itself and its place (the first command); the shell rules
sed -n '1,/^case "\$#:\${1:-}|\${2:-}" in/p' $DRV > $M/argcheck.sh; echo 'echo PAST-THE-CHECK' >> $M/argcheck.sh
chk "U --bogus: exit 2, nothing after the check" "bash $M/argcheck.sh --bogus > $M/U.out 2>&1; [ \$? = 2 ] && ! grep -q PAST $M/U.out && grep -q 'nothing run' $M/U.out"
chk "U --part-c / --mock --dry-run / three arguments: exit 2 each; --dry-run --part-a and --part-b pass the check" "for a in '--part-c' '--mock --dry-run' '--mock --part-a x'; do bash $M/argcheck.sh \$a > $M/U2.out 2>&1; [ \$? = 2 ] && ! grep -q PAST $M/U2.out || exit 1; done; bash $M/argcheck.sh --dry-run --part-a | grep -q PAST && bash $M/argcheck.sh --part-b | grep -q PAST"
chk "U the check is the driver's first command (only set / exec / WS= before it)" "[ -z \"\$(sed -n '1,/^case \"\$#:\${1:-}|\${2:-}\" in/p' $DRV | grep -vE '^#|^\$|^set -u -o pipefail\$|^exec 8>&- 9>&-|^WS=|^case ')\" ]"
chk "U no cd command in the shell scripts (driver, starter), no os.chdir in the Python files, no /tmp path in any" "! grep -nE '(^[[:space:]]*|[;&|(][[:space:]]*)cd [\$/A-Za-z~]' $DRV $GD/gate-start.sh && ! grep -n 'os.chdir' $GD/gateocqs_rules.py $GD/make_configsocqs.py $GD/prompt_client.py && ! grep -nE '[ =\"]/tmp/' $DRV $GD/gateocqs_rules.py $GD/make_configsocqs.py $GD/prompt_client.py $GD/gate-start.sh"
chk "U every alert is a critical 'Strata gaps' notify-send; no pgrep -f / pkill in the driver or starter; every background child of the driver closes fd 8 / 9" "! grep -nE 'notify-send' $DRV $GD/gate-start.sh | grep -v -- '-a \"Strata gaps\" -u critical' | grep -v 'NOTIFY:-notify-send' && ! grep -nE 'pgrep -f|pkill' $DRV $GD/gate-start.sh && [ -z \"\$(grep -nE '[^&]& (WGP|KGP|RWP|JP|WDG)=' $DRV | grep -v '8>&- 9>&-')\" ] && grep -q '^exec 8>&- 9>&-' $DRV && grep -q '^exec 8>&- 9>&-' $GD/gate-start.sh"

setup; sleep 0 & wait $!; echo $! > $M/driver.pid   # (a stale pid file: a dead pid)
run A MOCK_SELFTEST=1 MOCK_PUSHOUT_AT=-B1
chk "A exit 0, result DONE, a stale pid file taken over and gone at the exit" "[ $RC = 0 ] && grep -q '^DONE (measurements only, nothing switched' $O/result.txt && [ ! -e $M/driver.pid ]"
chk "A verdict: SPEED: ON AT LEAST AS FAST IN EVERY PART / DECODE (2.30 / 3.03 / 4.20 within noise) / COLD x3 / WARM x3 / SHORT / MID FINITE PASS / PLAIN within noise: every part / NEEDLES (all right, + mid) / the NEXT line" "[ \"\$(V)\" = 'SPEED: ON AT LEAST AS FAST IN EVERY PART' ] && [ \"\$(VN 2)\" = 'DECODE $EQ (2.30 within noise, 3.03 within noise, 4.20 within noise)' ] && [ \"\$(VN 3)\" = 'COLD 16K $EQ, 128K $EQ, 200K $EQ' ] && [ \"\$(VN 4)\" = 'WARM 16K $EQ, 128K $EQ, 200K $EQ' ] && [ \"\$(VN 5)\" = 'SHORT $EQ' ] && [[ \"\$(VN 6)\" == 'MID 24K / 32K / 45K FINITE PASS (6 starts, the engine'?'s #879 check), NEEDLES B 3/3, P3 3/3' ]] && [[ \"\$(VN 7)\" == 'PLAIN (beside the rule'*'within noise: decode, cold 16k, cold 128k, cold 200k, warm 16k, warm 128k, warm 200k, short; MID FINITE PASS, MID NEEDLES PASS' ]] && [ \"\$(VN 8)\" = 'NEEDLES cold B 9/9, P3 9/9; warm B 36/36, P3 36/36; short B 36/36, P3 36/36; mid B 3/3, P3 3/3' ] && [ \"\$(VN 9)\" = \"$NEXTL\" ]"
chk "A before begin: the window (115 min), the rules' selftest, CONFIG CHECK OK, the pins ($NPIN + $NKEY keys) on the real P3 and P3.json, PROMPT PLAN OK (the cold texts = stage 1's, the mid-size set), WARM RENDER OK, rules.txt, the window again (105 min)" "b=\$(line_of $O/summary.txt 'mock port_gap4: gap open'); for p in 'the working window: a 115-min run' 'gateocqs selftest: [0-9]* checks, 0 failure' 'CONFIG CHECK OK' 'PROMPT PLAN OK: the cold texts are stage 1.*the mid-size set 24k' 'WARM RENDER OK: .*identical ids' 'rules frozen' 'the working window: a 105-min run'; do x=\$(line_of $O/summary.txt \"\$p\"); [ -n \"\$x\" ] && [ \$x -lt \$b ] || exit 1; done; grep -q '^pins PASS r26-port0217-p3.json: all $NPIN pins and all $NKEY keys' $O/gates.txt && grep -q '^pins_p3 PASS P3.json: all $NPIN pins' $O/gates.txt && for k in promptplan warm_render cfg reqplan build_p3 build8 buildopts; do grep -q \"^\$k PASS\" $O/gates.txt || exit 1; done"
chk "A port_gap4 begin once, end once; the gap closed; part.txt says all" "[ \$(nbeg) = 1 ] && [ \$(nend) = 1 ] && [ ! -e $M/lockpid ] && [ ! -e $M/hold ] && [ \"\$(cat $O/part.txt)\" = all ]"
chk "A the order: 18 cold + warm starts (stage 1's turned order), 6 mid-size starts (24K / 32K / 45K, B then P3), 6 short starts, the decode B1 P2 P3 B4 B5 P6 P7 B8 - 38 starts" "grep -oE 'server gos[0-9]+-[A-Za-z0-9]+ ' $O/summary.txt | sed -E 's/^server gos[0-9]+-//; s/ \$//' | tr '\n' ',' | grep -qx '$ORDER'"
chk "A every server start's env, armenv (the binary's sha, the fetch / INSTR / fork / v2 / v0.2.17-pin keys) and fetch start line PASS: 38 starts = 114 gates; no void / foreign / fatal / rc / swap / mem / timeout; the arms' configs B.json / P3.json; fenv on P3 with the fork 1 and POOL_DEP 1" "[ \$(grep -cE '^(env|fenv|line)_(B[1458]|P[2367]|c(16|128|200)[BP][123]|m(24|32|45)[BP]1|s[BP][123]) PASS' $O/gates.txt) = 114 ] && ! grep -qE '^(void|foreign|fatal|rc|swap|mem|timeout)_' $O/gates.txt && grep -q '^fenv_P2 PASS ARM ENV OK: 1 engine, binary abcdefabcdef, .*STRATA_GR_FORK=1, STRATA_POOL_DEP=1, STRATA_PREFILL_V2=1' $O/gates.txt && grep -q '^fenv_sB1 PASS ARM ENV OK: 1 engine, binary f078f2684360, .*STRATA_GR_FORK=1' $O/gates.txt && grep -q 'server gos[0-9]*-c16P1 (P3.json)' $O/summary.txt && grep -q 'server gos[0-9]*-B1 (B.json)' $O/summary.txt"
chk "A every start's picture reader count written before its client (rdr_, 38; 0 in the mock: no reader runs), the PICTURE READER line alike, the ARMS line names INSTR as the one deviation" "[ \$(grep -cE '^rdr_[A-Za-z0-9]+ INFO 0 picture reader' $O/gates.txt) = 38 ] && grep -q '^PICTURE READER .*B 0 of 19 starts, P3 0 of 19 - alike' $O/decision.txt && grep -q '^ARMS: both exactly as served .*INSTR the one deviation' $O/decision.txt"
chk "A the mid-size starts: nf_ PASS on all six (no #879 line), each record finite with the first token's 20 top logprobs, the needle right, 2 / 2 / 3 chunks of 16384" "[ \$(grep -cE '^nf_m(24|32|45)[BP]1 PASS' $O/gates.txt) = 6 ] && for t in m24B1 m24P1 m32B1 m32P1 m45B1 m45P1; do grep -q '\"finite\": true' $O/mid/\$t/rec.jsonl && grep -q '\"answer_ok\": true' $O/mid/\$t/rec.jsonl || exit 1; done; grep -q '\"chunks\": 3' $O/mid/m45P1/rec.jsonl && grep -q '\"chunks\": 2' $O/mid/m24B1/rec.jsonl && grep -q '^MID 24K / 32K / 45K .*FINITE PASS' $O/decision.txt"
chk "A every start's environment dumped (38 englog/*.env.json; P3's hold STRATA_GR_FORK 1 and STRATA_POOL_DEP 1); the real prompt client's records: a cold start 5, a short start 12, a mid start 1" "[ \$(ls $O/englog/*.env.json | wc -l) = 38 ] && grep -q '\"STRATA_GR_FORK\": \"1\"' $O/englog/sP2.env.json && grep -q '\"STRATA_POOL_DEP\": \"1\"' $O/englog/m32P1.env.json && [ \$(wc -l < $O/cold/c200P3/rec.jsonl) = 5 ] && [ \$(wc -l < $O/short/sB1/rec.jsonl) = 12 ] && [ \$(wc -l < $O/mid/m24P1/rec.jsonl) = 1 ] && [ \$(ls -d $O/cold/c* | wc -l) = 18 ] && [ \$(ls -d $O/mid/m* | wc -l) = 6 ] && [ \$(ls -d $O/short/s* | wc -l) = 6 ] && [ \$(ls -d $O/req/* | wc -l) = 8 ]"
chk "A after the gap, on every counted P3 start: 19 sl_ PASS (5/5 wanted with the v2 line, THE FORK ON from the dump); startlines_P3 19 of 19; lossless (P3's config, the P3 slices), lost_answers, cont_P PASS - after port_gap4.sh end" "[ \$(grep -cE '^sl_(P[2367]|c(16|128|200)P[123]|m(24|32|45)P1|sP[123]) PASS 5/5 wanted lines.*the fork ON' $O/gates.txt) = 19 ] && ! grep -qE '^sl_[A-Za-z0-9]*B' $O/gates.txt && grep -q 'START LINES AND THE ENVIRONMENT ON EVERY COUNTED P3 START: PASS - startlines_P3: 19 of 19' $O/decision.txt && for k in lossless lost_answers cont_P; do grep -q \"^\$k PASS\" $O/gates.txt || exit 1; done; grep -q 'CFG=$O/configs/P3.json' $O/lossless.txt && [ \$(line_of $O/summary.txt 'port_gap4.sh end: the daily back') -lt \$(line_of $O/summary.txt 'gate lossless PASS') ]"
chk "A the standing swap rule: B1's one push-out burst (the first swap-out episode) is logged only - info_swap_B1 INFO, no swap_B1" "grep -q '^info_swap_B1 INFO .*first swap-out episode' $O/gates.txt && ! grep -q '^swap_B1' $O/gates.txt"
chk "A the decision: the decode at slopes 2.30 / 3.03 / 4.20 with raw tok/s and both guards; COLD 3 v 3; WARM 3 v 3 x 3 follow-ups; SHORT 3 v 3 x 8 prompts; the save line INFO; NEEDLES; FETCH ADMISSIONS PASS; NEXT names Karl's proposal" "grep -q 'slope 2.30: .* WITHIN NOISE; slope 3.03: .*; slope 4.20: ' $O/decision.txt && grep -q 'raw tok/s' $O/decision.txt && grep -q 'guards: tokens/window' $O/decision.txt && for s in 16k 128k 200k; do grep -q \"^COLD \$s .*: $EQ - .*3 v 3 starts\" $O/decision.txt && grep -q \"^WARM \$s .*: $EQ - .*3 v 3 starts x 3 follow-ups\" $O/decision.txt || exit 1; done; grep -q '^SHORT .*: $EQ - .*3 v 3 starts x 8 prompts' $O/decision.txt && grep -q 'THE SAVE BEFORE A SHORT PROMPT .*median B 3 ms v P3 3 ms .*INFO only' $O/decision.txt && grep -q '^NEEDLES (INFO' $O/decision.txt && grep -q '^FETCH ADMISSIONS (each counted P3 decode start must admit): PASS' $O/decision.txt && grep -q 'adopting the ON engine is Karl.s call' $O/decision.txt"
chk "A every test server got PAID_SEARCH_KIND=test and no run id; 38 servers" "for f in $M/paid-env-gos*.txt; do grep -qx 'PAID_SEARCH_KIND=test' \$f && ! grep -q 'PAID_SEARCH_RUN' \$f || exit 1; done; [ \$(ls $M/paid-env-gos*.txt | wc -l) = 38 ]"
chk "A the lock sweep before port_gap4.sh end; nothing to NOTES.md / ntfy / alert (mock), the ntfy note starts with line 1 then DECODE; the engine logs only in scratch/mock; the GPU watch ran" "[ \$(line_of $O/summary.txt 'lock sweep before the end') -lt \$(line_of $O/summary.txt 'port_gap4.sh end: the daily back') ] && grep -q 'mock: would add to NOTES.md' $O/summary.txt && grep -q 'would send the ntfy note: OCQ speed gate done - SPEED: ON AT LEAST AS FAST IN EVERY PART | DECODE' $O/summary.txt && [ -s $M/logs/engine-gocqs-P3.log ] && [ -s $M/logs/engine-gocqs-B.log ] && ! [ $WS/logs/r26/gateocqs -nt $STAMP ] && [ \$(cat $M/nvsmi.count) -gt 30 ]"

setup; run D MOCK_DEC_P=1.02
chk "D P3's decode 2 % slower per window: line 1 'SPEED: ON SLOWER AT DECODE', DECODE ON SLOWER (2.30 slower, 3.03 slower, 4.20 slower), NEXT names it, PLAIN slower: decode" "[ $RC = 0 ] && [ \"\$(V)\" = 'SPEED: ON SLOWER AT DECODE' ] && [ \"\$(VN 2)\" = 'DECODE ON SLOWER (2.30 slower, 3.03 slower, 4.20 slower)' ] && grep -q 'the decode is slower on exactly the config that would be served' $O/decision.txt && [[ \"\$(VN 7)\" == *'slower: decode'* ]]"
setup; run CS MOCK_CP_P_128k=0.95
chk "CS P3's cold read 5 % slower at 128K: COLD 128K ON SLOWER, line 1 'SPEED: ON SLOWER AT COLD 128K'" "[ \"\$(V)\" = 'SPEED: ON SLOWER AT COLD 128K' ] && [ \"\$(VN 3)\" = 'COLD 16K $EQ, 128K ON SLOWER, 200K $EQ' ] && grep -q '^COLD 128k .*: ON SLOWER (prompt tok/s, TTFT beyond noise)' $O/decision.txt"
setup; run WS MOCK_WARM_P_200k=1.25
chk "WS P3's follow-ups 25 % slower to read at 200K: WARM 200K ON SLOWER (TTFT, new-token prompt tok/s), the cold row untouched" "[ \"\$(V)\" = 'SPEED: ON SLOWER AT WARM 200K' ] && [ \"\$(VN 4)\" = 'WARM 16K $EQ, 128K $EQ, 200K ON SLOWER' ] && [ \"\$(VN 3)\" = 'COLD 16K $EQ, 128K $EQ, 200K $EQ' ]"
setup; run WN MOCK_NOREUSE=P_16k
chk "WN P3's follow-ups read their 16K conversation again (the cache not reused): WARM 16K ON SLOWER (NOT REUSED), naming the starts (f0 among them); the FLAG 'follow-up re-read defect'" "[ \"\$(V)\" = 'SPEED: ON SLOWER AT WARM 16K' ] && grep -q '^WARM 16k .*: ON SLOWER (the cached conversation NOT REUSED.*c16P1 (f0 read [0-9]* > its bound' $O/decision.txt && grep -q '^FLAG warm 16k: follow-up re-read defect: a follow-up must read only the last answer + the new message - P3: c16P1' $O/decision.txt"
setup; run W0 MOCK_REREAD=c200P2:f0:all
chk "W0 (review SHOULD 2) only P3's uncounted f0 re-reads its 200K conversation in c200P2: WARM 200K ON SLOWER naming f0 alone, the FLAG; the other parts at least as fast" "[ \"\$(V)\" = 'SPEED: ON SLOWER AT WARM 200K' ] && grep -q '^WARM 200k .*: ON SLOWER .*c200P2 (f0 read [0-9]* > its bound' $O/decision.txt && ! grep -q '^WARM 200k .*f1 read' $O/decision.txt && grep -q '^FLAG warm 200k: follow-up re-read defect' $O/decision.txt && [ \"\$(VN 3)\" = 'COLD 16K $EQ, 128K $EQ, 200K $EQ' ]"
setup; run WP MOCK_REREAD=P_128k:all:200
chk "WP (review SHOULD 3) P3's follow-ups re-read 200 tokens of their 128K conversation (0.16 %: the old 98 % rule let it through): WARM 128K ON SLOWER, each over its bound, the FLAG" "[ \"\$(V)\" = 'SPEED: ON SLOWER AT WARM 128K' ] && grep -q '^WARM 128k .*: ON SLOWER .*c128P1 (f0 read [0-9]* > its bound [0-9]*, read [0-9]* > B.s [0-9]* + 64; f1 read' $O/decision.txt && grep -q '^FLAG warm 128k: follow-up re-read defect' $O/decision.txt && grep -q '(bound [0-9]*), NOT REUSED' $O/with_server/c128P2.txt"
setup; run WBR MOCK_REREAD=c16B2:all:all
chk "WBR (review LOW 1) the daily's c16B2 re-reads its follow-ups: that B start left out (WARM 16K decided on 2 v 3), the FLAG 'the daily re-read a follow-up: a reuse bug on the daily'" "grep -q '^WARM 16k .*: $EQ - .*2 v 3 starts .*left out: c16B2 (the cached conversation not reused' $O/decision.txt && grep -q '^FLAG warm 16k: the daily re-read a follow-up: a reuse bug on the daily - c16B2' $O/decision.txt && ! grep -q 'FLAG warm 16k: follow-up re-read defect' $O/decision.txt"
setup; run WF MOCK_PCFAIL_AT=c128P2:3
chk "WF a P3 follow-up fails in c128P2 (the client still rc 0: the cold prompt answered): WARM 128K NOT DECIDED (P3's follow-ups failed) and a FLAG; COLD 128K still decided" "[ \"\$(V)\" = 'SPEED NOT DECIDED (warm 128k)' ] && grep -q '^WARM 128k .*NOT DECIDED - P3.s follow-ups failed: c128P2' $O/decision.txt && grep -q '^FLAG warm 128k: P3.s follow-ups failed' $O/decision.txt && [ \"\$(VN 3)\" = 'COLD 16K $EQ, 128K $EQ, 200K $EQ' ] && ! grep -q '^rc_c128P2' $O/gates.txt"
setup; run SS MOCK_SHORT_P=0.9
chk "SS P3's short prompts 10 % slower: SHORT ON SLOWER (TTFT, prompt tok/s beyond noise)" "[ \"\$(V)\" = 'SPEED: ON SLOWER AT SHORT' ] && [ \"\$(VN 5)\" = 'SHORT ON SLOWER' ] && grep -q '^SHORT .*: ON SLOWER (TTFT, prompt tok/s beyond noise)' $O/decision.txt"
setup; run SP MOCK_PARK_P=60
chk "SP P3 pays a 60-ms save before each short prompt (B 3 ms), otherwise equal: the 11-07 amendment takes it out - SHORT ON AT LEAST AS FAST; the save line names it and a FLAG asks for review" "[ \"\$(VN 5)\" = 'SHORT $EQ' ] && grep -q 'THE SAVE BEFORE A SHORT PROMPT .*median B 3 ms v P3 60 ms.*FLAG' $O/decision.txt && grep -q '^FLAG short: the short prompts. save is 20 ms or more on P3' $O/decision.txt"
setup; run NW MOCK_WRONG_AT=c16P1
chk "NW P3's c16P1 answers wrong (its cold code and follow-ups): NEEDLES cold P3 8/9, warm P3 32/36, named; a FLAG; the speed verdict unchanged" "[ \"\$(VN 8)\" = 'NEEDLES cold B 9/9, P3 8/9; warm B 36/36, P3 32/36; short B 36/36, P3 36/36; mid B 3/3, P3 3/3' ] && grep -q '^NEEDLES (INFO.*wrong: c16P1 cold-16k' $O/decision.txt && grep -q '^FLAG needles: P3 answered 5 check' $O/decision.txt && [ \"\$(V)\" = 'SPEED: ON AT LEAST AS FAST IN EVERY PART' ]"
setup; run SL MOCK_NO_V2LINE=1
chk "SL P3's starts without the v2 kernels' line: every P3 sl_ FAIL -> SPEED FAIL (startlines_P3), 19 of 19 named" "[ \"\$(V)\" = 'SPEED FAIL (startlines_P3)' ] && [ \$(grep -cE '^sl_[A-Za-z0-9]+ FAIL 4/5 wanted lines .*missing: prompt experts: v2 kernels' $O/gates.txt) = 19 ] && grep -q 'startlines_P3: 19 of 19 counted P3 starts fail' $O/decision.txt"
setup; run SL1 MOCK_NO_V2LINE_AT=-sP2
chk "SL1 only the short start sP2 lacks the v2 line: SPEED FAIL (startlines_P3) naming sP2 alone (1 of 19)" "[ \"\$(V)\" = 'SPEED FAIL (startlines_P3)' ] && grep -q '^sl_sP2 FAIL' $O/gates.txt && grep -q 'startlines_P3: 1 of 19 counted P3 starts fail (sP2)' $O/decision.txt"
setup; run UW MOCK_UNWANTED_AT=-c200P1
chk "UW an unwanted start line on c200P1: sl_c200P1 FAIL (UNWANTED) -> SPEED FAIL (startlines_P3)" "[ \"\$(V)\" = 'SPEED FAIL (startlines_P3)' ] && grep -q '^sl_c200P1 FAIL .*UNWANTED' $O/gates.txt"
setup; run FK MOCK_FORK_OFF=1
chk "FK the fork OFF in P3's engines behind the config: env_ FAIL on every P3 start (19), no fenv_ for them, SPEED FAIL (env_...), every part NOT DECIDED" "[[ \"\$(V)\" == 'SPEED FAIL (env_'* ]] && [ \$(grep -cE '^env_(P[2367]|c(16|128|200)P[123]|m(24|32|45)P1|sP[123]) FAIL' $O/gates.txt) = 19 ] && ! grep -qE '^fenv_(P3|c16P1|sP1) ' $O/gates.txt && [ \"\$(VN 2)\" = 'DECODE NOT DECIDED (no slopes)' ] && [ \"\$(VN 5)\" = 'SHORT NOT DECIDED' ]"
setup; run FK2 MOCK_FORK_SERVER=1
chk "FK2 the fork OFF only in P3's server processes: armenv catches it - fenv_ FAIL (server STRATA_GR_FORK=0, want 1) on every P3 start -> SPEED FAIL (fenv_...)" "[[ \"\$(V)\" == 'SPEED FAIL (fenv_'* ]] && grep -q '^env_c16P1 PASS' $O/gates.txt && grep -q '^fenv_c16P1 FAIL .*server STRATA_GR_FORK=0 (want 1)' $O/gates.txt && [ \$(grep -cE '^fenv_[A-Za-z0-9]+ FAIL' $O/gates.txt) = 19 ]"
setup; run PD MOCK_POOLDEP_SERVER=1
chk "PD STRATA_POOL_DEP=0 only in P3's server processes: fenv_ FAIL (server STRATA_POOL_DEP=0, want 1) on every P3 start -> SPEED FAIL (fenv_...)" "[[ \"\$(V)\" == 'SPEED FAIL (fenv_'* ]] && grep -q '^fenv_m24P1 FAIL .*server STRATA_POOL_DEP=0 (want 1)' $O/gates.txt && [ \$(grep -cE '^fenv_[A-Za-z0-9]+ FAIL' $O/gates.txt) = 19 ]"
setup; run V MOCK_SWAP_AT=-P3 MOCK_SWAPIN_AT=-c16P2 MOCK_MEMLOW_AT=-sP1
chk "V (the standing swap rule, the 12 GB floor) VmSwap during P3, a swap-in streak during c16P2, MemAvailable 9 GB during sP1: swap_P3 / swap_c16P2 / mem_sP1 FAIL, DECODE NOT DECIDED (3 of 4), SPEED NOT DECIDED naming them; COLD 16K and SHORT still decided on 2 v 3" "grep -q '^swap_P3 FAIL VmSwap > 0 during P3: peak 2048 kB' $O/gates.txt && grep -q '^swap_c16P2 FAIL during c16P2: .*swap-ins in [0-9]* samples in a row' $O/gates.txt && grep -q '^mem_sP1 FAIL .*MemAvailable 9 GB' $O/gates.txt && [[ \"\$(VN 2)\" == 'DECODE NOT DECIDED'* ]] && [[ \"\$(V)\" == 'SPEED NOT DECIDED ('*swap_P3* ]] && [[ \"\$(V)\" == *swap_c16P2* ]] && [[ \"\$(V)\" == *mem_sP1* ]] && [[ \"\$(V)\" == *decode* ]] && grep -q '^COLD 16k .*$EQ - .*3 v 2 starts' $O/decision.txt && grep -q '^SHORT .*$EQ - .*3 v 2 starts' $O/decision.txt"
setup; run NT MOCK_LIMIT_S=6 MOCK_SLEEP_AT=-c128B2 MOCK_SLEEP_S=20 MOCK_FAIL_AT=-P6
chk "NT c128B2 past its limit (6 s here) and P6's server never served: timeout_c128B2 / rc_P6 FAIL, no line_P6, the gap went on (B8 ran), NOT DECIDED, exit 0" "[ $RC = 0 ] && grep -q '^timeout_c128B2 FAIL .*ran past its limit of 6 s' $O/gates.txt && grep -q '^rc_P6 FAIL' $O/gates.txt && ! grep -q '^line_P6' $O/gates.txt && grep -q 'server gos[0-9]*-B8 ' $O/summary.txt && [[ \"\$(V)\" == 'SPEED NOT DECIDED ('* ]] && [[ \"\$(V)\" == *timeout_c128B2* ]] && [[ \"\$(V)\" == *rc_P6* ]]"
setup; run F3 MOCK_FATAL_AT=-sP3 MOCK_LOST_AT=-P3
chk "F3 an engine restart on sP3 and #3961's lost-answer line on P3: SPEED FAIL (fatal_sP3, lost_answers)" "[[ \"\$(V)\" == 'SPEED FAIL ('* ]] && [[ \"\$(V)\" == *fatal_sP3* ]] && [[ \"\$(V)\" == *lost_answers* ]]"
setup; run CM MOCK_CONT_MISS=1 MOCK_ADM0_AT=P6
chk "CM a continuation that did not resume (cont_P FAIL) and P6 admitting nothing (admits_P3 not decided): SPEED FAIL (cont_P); also not decided: admits_P3" "[[ \"\$(V)\" == 'SPEED FAIL (cont_P); also not decided: admits_P3'* ]] && grep -q 'admits_P3 (admits_P3: P6 admitted nothing' $O/decision.txt"
setup; run DL GOS_MAX_MIN=0
chk "DL a 0-min deadline: the gap opens and closes, every step skipped -> NOT DECIDED, end once" "[ $RC = 0 ] && [ \$(nbeg) = 1 ] && [ \$(nend) = 1 ] && [[ \"\$(V)\" == 'SPEED NOT DECIDED ('* ]] && ! grep -q 'server gos' $O/summary.txt && grep -q 'skipped cold c16B1' $O/summary.txt && grep -q 'skipped mid m24B1' $O/summary.txt && grep -q 'skipped short sB1' $O/summary.txt && grep -q 'skipped decode B1' $O/summary.txt"
setup; run DR GOS_MAX_MIN=25
chk "DR a 25-min deadline: the decode's 24-min reserve leaves no room for a cold, mid-size or short start (2 + 24 > 25), the 8 decode starts still run" "[ \$(grep -c 'skipped cold ' $O/summary.txt) = 18 ] && [ \$(grep -c 'skipped mid ' $O/summary.txt) = 6 ] && [ \$(grep -c 'skipped short ' $O/summary.txt) = 6 ] && [ \$(grep -cE 'server gos[0-9]+-(B[1458]|P[2367]) ' $O/summary.txt) = 8 ]"
setup; run WD MOCK_WDG_S=2 MOCK_SLEEP_AT=-c16B1 MOCK_SLEEP_S=4
chk "WD the watchdog: still open past its (mock) time -> its one line; the gap still ends normally" "grep -q 'mock watchdog: the gap is still open past its deadline' $M/wdg.log && [ $RC = 0 ] && [ \$(nend) = 1 ]"

setup; run P3B MOCK_P3=$M/p3-pooldep0.json
chk "P3B a P3 that is not make_p3.py's output (STRATA_POOL_DEP back to 0): a hard refusal (exit 6), the pins FAIL naming Karl's 11-21 adoption, the config check names make_p3.py, no begin" "[ $RC = 6 ] && [ \$(nbeg) = 0 ] && grep -q \"the gate's configs do not check out\" $O/result.txt && grep -q \"^pins FAIL p3-pooldep0.json: 1 of $NPIN pins.*STRATA_POOL_DEP=0 (want 1: Karl's 11-21 adoption)\" $O/gates.txt && grep -q '^cfg FAIL .*make_p3.py' $O/gates.txt"
setup; run RDW MOCK_RENDER_DIFF=1
chk "RDW (review LOW 2) the warm conversation renders to different ids on the two trees: a hard refusal (exit 6), no begin" "[ $RC = 6 ] && [ \$(nbeg) = 0 ] && grep -q 'the warm conversation does not render to the same ids' $O/result.txt && grep -q '^warm_render FAIL' $O/gates.txt"
setup; run PM MOCK_P_MISSING=1
chk "PM the port's engine missing: exit 6, no begin" "[ $RC = 6 ] && [ \$(nbeg) = 0 ] && grep -q 'engine-r26p0217s2-ocq/strata is missing' $O/result.txt"
setup; run MQ MOCK_MMQ_ON=1
chk "MQ a build with an MMQ line: exit 6, no begin" "[ $RC = 6 ] && [ \$(nbeg) = 0 ] && grep -q 'not v0.2.17.s default no-MMQ build.*names STRATA_MMQ' $O/result.txt"
setup; run OQ MOCK_OWNQ_ON=1
chk "OQ a build with OWN_CPU_QUANT on: exit 6, no begin" "[ $RC = 6 ] && [ \$(nbeg) = 0 ] && grep -q 'not STRATA_OWN_CPU_QUANT:BOOL=ON' $O/result.txt"
setup; run B8 MOCK_BUILD8_FAIL=1
chk "B8 the configure log without 8-row windows: exit 6, no begin" "[ $RC = 6 ] && [ \$(nbeg) = 0 ] && grep -q 'does not say 8-row windows' $O/result.txt"
setup; run WW MOCK_NOW="2026-11-18 16:30"
chk "WW Wed 16:30 (the run would end past 18:00): busy (exit 1), no begin" "[ $RC = 1 ] && [ \$(nbeg) = 0 ] && grep -q 'outside the working window' $O/result.txt"
setup; run WE MOCK_NOW="2026-11-21 10:00"
chk "WE Saturday: busy, no begin" "[ $RC = 1 ] && [ \$(nbeg) = 0 ] && grep -q 'not inside 07:00-18:00 of a weekday' $O/result.txt"
setup; run WB MOCK_BEGIN_NOW="2026-11-18 17:00"
chk "WB the window closed while begin waited (PG_MAY_START said no): busy, no lock, the hold lifted, 8080 untouched" "[ $RC = 1 ] && [ \$(nbeg) = 1 ] && [ \$(nend) = 0 ] && [ ! -e $M/lockpid ] && [ ! -e $M/hold ] && grep -q 'it closed while port_gap4.sh begin waited' $O/result.txt"
setup; run K MOCK_BUILD_ACTIVE=1
chk "K a build unit active: exit 1 (busy), no begin" "[ $RC = 1 ] && [ \$(nbeg) = 0 ] && grep -q 'a build unit .* is still active' $O/result.txt"
setup; sleep 600 > /dev/null 2>&1 < /dev/null & SP=$!; echo $SP > $M/lockpid; run J; kill $SP 2> /dev/null; rm -f $M/lockpid
chk "J another gap holds the lock: exit 1 (busy), no begin" "[ $RC = 1 ] && [ \$(nbeg) = 0 ] && grep -q 'another gap holds the test lock' $O/result.txt"
setup; echo "phase 4 gap: another gap's work (since now)" > $M/hold; run HF
chk "HF the research queue held by someone else: busy, no begin" "[ $RC = 1 ] && [ \$(nbeg) = 0 ] && grep -q 'research queue is held by someone else' $O/result.txt"
setup; mkdir -p $O; echo keep > $O/marker; bash -c 'exec -a gap-gateocqs-fake sleep 600' > /dev/null 2>&1 < /dev/null & FP=$!; sleep 0.3; echo $FP > $M/driver.pid
run I; kill $FP 2> /dev/null
chk "I a second instance exits 9 and touches nothing" "[ $RC = 9 ] && [ -s $M/out-I/marker ] && [ \"\$(cat $M/driver.pid)\" = $FP ] && [ \$(nbeg) = 0 ] && grep -q 'another gap-gateocqs.sh (pid $FP) is running' $M/I.out"
rm -f $M/driver.pid
FIND='{"repos": {"unsloth/Qwen4-Flash-GGUF": {"kind": "Flash", "access": {"private": false, "gated": false}, "weights": {"a.gguf": 1}}}}'
setup; echo "$FIND" > $M/state.json; run H
chk "H the priority hold before the gap: exit 8, no begin" "[ $RC = 8 ] && [ \$(nbeg) = 0 ] && grep -q '^HELD by the priority rule' $O/result.txt"
setup; run HP MOCK_PRIO_AT=-B4
chk "HP the priority rule finds open weights during decode B4: no later start, the gap ends cleanly, exit 8, NOT DECIDED (stopped)" "[ $RC = 8 ] && ! grep -q 'server gos[0-9]*-B5 ' $O/summary.txt && [ \$(nend) = 1 ] && grep -q '^STOPPED by the priority rule' $O/result.txt && [[ \"\$(V)\" == 'SPEED NOT DECIDED (stopped'* ]]"

setup; run KE MOCK_KERR_AT=-c128P2
chk "KE a kernel error during the cold start c128P2: the engine killed at once, exit 3, no later start (no mid-size, no short, no decode), the daily back, the marker kept, NOT DECIDED (stopped)" "[ $RC = 3 ] && ! alive $M/kerr-engine.pid && [ -e $M/out-KE/kerr.seen ] && ! grep -q 'server gos[0-9]*-c128B2 ' $O/summary.txt && ! grep -qE 'server gos[0-9]+-(m24B1|sB1|B1) ' $O/summary.txt && [ \$(nend) = 1 ] && [ -s $M/kernel_error ] && grep -q '^KERNEL ERROR during the gap - stopped at once, the daily back on 8080 (it answers now); kwatch not cleared' $O/result.txt && [[ \"\$(V)\" == 'SPEED NOT DECIDED (stopped'* ]]"
setup; run KS MOCK_KERR_AT=-sB2
chk "KS a kernel error during the short start sB2: exit 3, no decode start, sB2 not judged (seen at the stop)" "[ $RC = 3 ] && ! grep -qE 'server gos[0-9]+-(sB3|B1) ' $O/summary.txt && [[ \"\$(V)\" == 'SPEED NOT DECIDED (stopped'* ]] && grep -q 'kstop INFO a kernel-error marker seen during sB2' $O/gates.txt"
setup; run KA MOCK_KFAIL_AT=gos-after
chk "KA the kernel check after the daily came back fails: end once, the CPU checks and decide ran, exit 3, NOT DECIDED (stopped)" "[ $RC = 3 ] && [ \$(nend) = 1 ] && grep -q '^KERNEL ERROR after the gap.*the daily back on 8080 (it answers now)' $O/result.txt && [ \"\$(V)\" = 'SPEED NOT DECIDED (stopped)' ] && grep -q '^lossless PASS' $O/gates.txt"
setup; run N MOCK_ENGINES_LEFT=1
chk "N engines left after 8080 stopped: exit 5, the gap closed, nothing measured" "[ $RC = 5 ] && [ \$(nbeg) = 1 ] && [ \$(nend) = 1 ] && grep -q '^not run: engines still running after 8080 stopped' $O/result.txt && ! grep -q 'server gos' $O/summary.txt"
setup; run K2 MOCK_END_FAIL=1
chk "K2 port_gap4.sh end fails: exit 4, an alert, the decision written" "[ $RC = 4 ] && grep -q '^port_gap4.sh end FAILED' $O/result.txt && [ -s $O/decision.txt ] && grep -q 'would alert: OCQ speed gate: 8080 not back' $O/summary.txt"
setup; bgrun T $O/summary.txt 'server gos[0-9]+-c16B1 ' MOCK_SLEEP_AT=-c16B1 MOCK_SLEEP_S=4
chk "T a signal during a server run: exit 7, INTERRUPTED, the gap may still be open, no end, 8080's state named" "[ $RC = 7 ] && grep -q '^INTERRUPTED: the gap may still be open (tmp/port-gap.lockpid): close it with work/r22/port_gap4.sh end; 8080 is' $O/result.txt && [ \$(nend) = 0 ] && [ ! -e $M/driver.pid ]"
setup; run MN MOCK_LP_m32P1=nan
chk "MN (7) a NaN first-token logprob on P3's 32K start (the client's rc 1 leaves the start out): SPEED FAIL (finite_mid), MID FINITE FAIL naming m32P1, the speed parts still judged" "[[ \"\$(V)\" == 'SPEED FAIL (finite_mid); also not decided: rc_m32P1'* ]] && [[ \"\$(VN 6)\" == 'MID 24K / 32K / 45K FINITE FAIL'* ]] && grep -q 'NON-FINITE: m32P1 (P3 32k' $O/decision.txt && [ \"\$(VN 3)\" = 'COLD 16K $EQ, 128K $EQ, 200K $EQ' ]"
setup; run MB MOCK_LP_m45B1=inf
chk "MB (7) -inf on the DAILY's 45K start: SPEED FAIL (finite_mid) too - any non-finite logit" "[[ \"\$(V)\" == 'SPEED FAIL (finite_mid)'* ]] && grep -q 'NON-FINITE: m45B1 (B 45k' $O/decision.txt"
setup; run M8 MOCK_LP_m24P1=e879
chk "M8 (7) the engine's #879 on P3's 24K start (no tokens, its #879 line in the engine log): nf_m24P1 FAIL, rc_m24P1 FAIL (the client's rc 1), SPEED FAIL (nf_m24P1, finite_mid)" "grep -q '^nf_m24P1 FAIL 1 #879 / non-finite line(s): strata serve: non-finite logits (#879)' $O/gates.txt && [[ \"\$(V)\" == 'SPEED FAIL (nf_m24P1, finite_mid)'* ]] && grep -q '^rc_m24P1 FAIL' $O/gates.txt"
setup; run M9 MOCK_879_AT=-m45P1
chk "M9 (7) a #879 line in P3's 45K engine log beside finite logprobs: nf_m45P1 FAIL -> SPEED FAIL (nf_m45P1, finite_mid)" "grep -q '^nf_m45P1 FAIL' $O/gates.txt && [[ \"\$(V)\" == 'SPEED FAIL (nf_m45P1, finite_mid)'* ]]"
setup; run MD MOCK_LP_m32P1=drop
chk "MD (review S1 c) P3's first LP entry at 32K dropped, the real servers' way with a NaN line: the client's record says the entries do not spell the reply and its rc 1 leaves the start out -> FINITE NOT DECIDED naming m32P1 (rc_m32P1 FAIL) -> SPEED NOT DECIDED, never PASS" "[[ \"\$(V)\" == 'SPEED NOT DECIDED (rc_m32P1, finite_mid'* ]] && grep -q 'FINITE NOT DECIDED - m32P1 (rc_m32P1 FAIL)' $O/decision.txt && grep -q 'do not spell the reply' $O/mid/m32P1/rec.jsonl && [[ \"\$(VN 6)\" == 'MID 24K / 32K / 45K FINITE NOT DECIDED (6 starts'* ]]"
setup; run MW MOCK_WRONG_AT=m24P1
chk "MW (7) P3's 24K needle wrong: SPEED FAIL (needle_mid), MID NEEDLES B 3/3, P3 2/3, the needle named" "[ \"\$(V)\" = 'SPEED FAIL (needle_mid)' ] && [[ \"\$(VN 6)\" == 'MID 24K / 32K / 45K FINITE PASS (6 starts, the engine'?'s #879 check), NEEDLES B 3/3, P3 2/3' ]] && grep -q 'P3 WRONG: m24P1' $O/decision.txt"
setup; run MZ MOCK_LP_m32B1=none
chk "MZ (7) no logprobs on the daily's 32K start: FINITE NOT DECIDED -> SPEED NOT DECIDED (rc_m32B1, finite_mid)" "[[ \"\$(V)\" == 'SPEED NOT DECIDED ('*finite_mid* ]] && grep -q 'FINITE NOT DECIDED - m32B1' $O/decision.txt"
setup; runp PA --part-a
chk "PA (9) --part-a: cold + warm + mid only (24 starts), the window 70 then 60 min, part.txt A; line 1 'SPEED (part A: cold, warm, mid): ON AT LEAST AS FAST IN EVERY PART', DECODE / SHORT 'in part B', no cont_P / admits required" "[ $RC = 0 ] && [ \$(grep -cE 'server gos[0-9]+-[A-Za-z0-9]+ ' $O/summary.txt) = 24 ] && ! grep -qE 'server gos[0-9]+-(s[BP][123]|B[1458]|P[2367]) ' $O/summary.txt && grep -q 'the working window: a 70-min run' $O/summary.txt && grep -q 'the working window: a 60-min run' $O/summary.txt && [ \"\$(cat $O/part.txt)\" = A ] && [ \"\$(V)\" = 'SPEED (part A: cold, warm, mid): ON AT LEAST AS FAST IN EVERY PART' ] && [ \"\$(VN 2)\" = 'DECODE: in part B' ] && [ \"\$(VN 5)\" = 'SHORT: in part B' ] && [[ \"\$(VN 7)\" == *'in part B: decode, short'* ]] && grep -q 'OCQ speed gate part A: the port' $M/pg4.log"
setup; runp PB --part-b
chk "PB (9) --part-b: short + decode only (14 starts), the window 65 then 55 min; line 1 'SPEED (part B: short, decode): ON AT LEAST AS FAST IN EVERY PART', COLD / WARM / MID 'in part A', cont_P PASS" "[ $RC = 0 ] && [ \$(grep -cE 'server gos[0-9]+-[A-Za-z0-9]+ ' $O/summary.txt) = 14 ] && ! grep -qE 'server gos[0-9]+-(c|m)[0-9]+' $O/summary.txt && grep -q 'the working window: a 65-min run' $O/summary.txt && grep -q 'the working window: a 55-min run' $O/summary.txt && [ \"\$(V)\" = 'SPEED (part B: short, decode): ON AT LEAST AS FAST IN EVERY PART' ] && [ \"\$(VN 3)\" = 'COLD: in part A' ] && [ \"\$(VN 6)\" = 'MID 24K / 32K / 45K: in part A' ] && grep -q '^cont_P PASS' $O/gates.txt"
setup; runp PBD --part-b MOCK_DEC_P=1.02
chk "PBD (9) part B with P3's decode 2 % slower: 'SPEED (part B: short, decode): ON SLOWER AT DECODE', PLAIN slower: decode" "[ \"\$(V)\" = 'SPEED (part B: short, decode): ON SLOWER AT DECODE' ] && [[ \"\$(VN 7)\" == *'slower: decode'* ]]"
setup; runp PAW --part-a MOCK_NOW="2026-11-18 16:55"
chk "PAW (9) part A at Wed 16:55 (16:55 + 70 min ends past 18:00): busy (exit 1), no begin; at 16:50 it would fit" "[ $RC = 1 ] && [ \$(nbeg) = 0 ] && grep -q 'outside the working window' $O/result.txt"
setup; runp PAF --part-a MOCK_NOW="2026-11-18 16:50"
chk "PAF (9) part A at Wed 16:50 (+ 70 min ends 18:00): the gap runs, exit 0" "[ $RC = 0 ] && [ \$(nbeg) = 1 ] && [ \$(nend) = 1 ]"
setup

# ---------------------------------------------------------------- the starter against a stub driver
ST=$M/starter
cat > $ST/drv.sh <<'EOF'
#!/bin/bash
# stub driver: MODE busy1 (busy once, then done), hold, busy, noresult, engines, other
ST=__ST__
n=$(( $(cat $ST/count 2> /dev/null || echo 0) + 1 )); echo $n > $ST/count; echo "args: $*" >> $ST/args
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
  rm -f $ST/count $ST/result.txt $ST/notify.log $ST/starter.log $ST/args; echo $mode > $ST/mode; rm -rf $ST/copies
  env GTS_DRIVER=$ST/drv.sh GTS_BUILD_UNITS="gos-mock-no-such-unit gos-mock-no-such-unit2" GTS_LOCKPID=$M/lockpid GTS_LOG=$ST/starter.log \
      GTS_COPIES=$ST/copies GTS_RESULT=$ST/result.txt GTS_POLL_S=1 GTS_RETRY_S=1 GTS_SETTLE_S=0 GTS_NOTIFY=$ST/notify.sh \
      "$@" timeout 120 bash $GD/gate-start.sh ${SPART:-} > $ST/$n.out 2>&1; RC=$?
  cp $ST/starter.log $ST/$n.log 2> /dev/null
  echo "--- starter $n: rc $RC"
}
ready() { echo "reviewed by mock: sha256 $(sha $ST/drv.sh), rules $(sha $GD/gateocqs_rules.py), mkcfg $(sha $GD/make_configsocqs.py), client $(sha $GD/prompt_client.py), r24 $(sha $WS/work/r24/gaps/r24_rules.py), cr $(sha $WS/work/r23/confirm-0213/confirm0213_rules.py), dclient $(sha $WS/work/r23/confirm-0213/confirm_client.py), switch $(sha $WS/work/r23/switch-gap/switch_rules.py), ru $(sha $WS/work/r23/port0211_rules.py), g17 $(sha $WS/work/r22/g17_rules.py), sq $(sha $WS/work/r23/sampled-qwen/sq.py), s2a $(sha $WS/results/r25/port0216/r25-port0216-s2.json), s2 $(sha $WS/results/r26/port0217/r26-port0217-s2.json), p3 $(sha $P3REAL), mkp3 $(sha $WS/work/r26/p3/make_p3.py), mkid $(sha $WS/work/r26/gate-0217id/make_configs0217id.py), s1plan $(sha $WS/results/r25/gate-0216s1/coldplan.json), starter $(sha $GD/gate-start.sh)" > $ST/drv.sh.ready; }
setup; rm -f $ST/drv.sh.ready; srun S1 busy1
chk "S1 no .ready -> exit 6, an alert, no try" "[ $RC = 6 ] && grep -q 'OCQ speed gate not started' $ST/notify.log && [ ! -e $ST/count ]"
setup; ready; sed -i 's/, client [0-9a-f]*//' $ST/drv.sh.ready; srun S1b busy1
chk "S1b a .ready without the prompt client's sha -> exit 6, no try" "[ $RC = 6 ] && [ ! -e $ST/count ]"
setup; ready; sed -i 's/, p3 [0-9a-f]*//' $ST/drv.sh.ready; srun S1c busy1
chk "S1c a .ready without P3's sha -> exit 6, no try" "[ $RC = 6 ] && [ ! -e $ST/count ]"
setup; ready; sed -i 's/, s1plan [0-9a-f]*//' $ST/drv.sh.ready; srun S1e busy1
chk "S1e a .ready without stage 1's cold plan sha (s1 still there) -> exit 6, no try" "[ $RC = 6 ] && [ ! -e $ST/count ]"
setup; ready; sed -i 's/, dclient [0-9a-f]*//' $ST/drv.sh.ready; srun S1f busy1
chk "S1f a .ready without the decode client's sha -> exit 6, no try" "[ $RC = 6 ] && [ ! -e $ST/count ]"
setup; ready; sed -i 's/, starter [0-9a-f]*//' $ST/drv.sh.ready; srun S1d busy1
chk "S1d a .ready without the starter's own sha -> exit 6, no try" "[ $RC = 6 ] && [ ! -e $ST/count ]"
setup; ready; sleep 600 > /dev/null 2>&1 < /dev/null & SP=$!; echo $SP > $M/lockpid; ( sleep 3; kill $SP; rm -f $M/lockpid ) & srun S2 busy1
chk "S2 waited for the open gap to close, busy once, then done: 2 tries, exit 0" "[ $RC = 0 ] && [ \$(cat $ST/count) = 2 ] && grep -q 'a gap open: yes' $ST/S2.log && [ \$(ls $ST/copies | wc -l) = 2 ]"
setup; ready; srun S3 hold
chk "S3 the priority hold is final: 1 try, exit 8" "[ $RC = 8 ] && [ \$(cat $ST/count) = 1 ] && grep -q 'priority rule (final' $ST/S3.log"
setup; ready; srun S4 busy GTS_RETRY_FOR_S=4
chk "S4 busy past the retry window: exit 1, an alert, more than 1 try" "[ $RC = 1 ] && [ \$(cat $ST/count) -ge 2 ] && grep -q 'stayed busy' $ST/notify.log"
setup; ready; srun S5 noresult
chk "S5 the driver ended without a result line: exit 3, an alert, no retry" "[ $RC = 3 ] && [ \$(cat $ST/count) = 1 ] && grep -q 'without a result' $ST/notify.log"
setup; ready; srun S7 engines
chk "S7 engines left after 8080 stopped (exit 5): an alert, no retry" "[ $RC = 5 ] && [ \$(cat $ST/count) = 1 ] && grep -q 'OCQ speed gate not run' $ST/notify.log"
setup; ready; srun S8 other
chk "S8 another driver instance (exit 9): an alert, no retry" "[ $RC = 9 ] && [ \$(cat $ST/count) = 1 ] && grep -q 'another P3 speed-gate driver is running' $ST/notify.log"
setup; ready; srun S9 busy1 GTS_TEST_CORRUPT_SNAPSHOT=1
chk "S9 a snapshot that is not the reviewed file: exit 6, no try" "[ $RC = 6 ] && [ ! -e $ST/count ] && grep -q 'snapshot is not the reviewed file' $ST/notify.log"
setup; ready; SPART=--part-a srun SA busy1
chk "SA the starter with --part-a: the snapshot runs with --part-a (both tries), its copy and the alerts name part A" "[ $RC = 0 ] && [ \$(grep -c '^args: --part-a\$' $ST/args) = 2 ] && ls $ST/copies | grep -q 'gap-gateocqs-a-' && grep -q 'driver .*--part-a' $ST/SA.log"
setup; ready; SPART=--part-x srun SX busy1
chk "SX the starter with an unknown argument: exit 2, nothing run" "[ $RC = 2 ] && [ ! -e $ST/count ]"
setup; ready; echo "edited" >> $ST/drv.sh; srun S6 busy1
chk "S6 a driver edited after its review -> exit 6, no try" "[ $RC = 6 ] && [ ! -e $ST/count ]"
setup

echo "--- A decision.txt (first 16 lines, cut)"; head -16 $M/out-A/decision.txt | cut -c1-300
echo "--- A result.txt"; cut -c1-500 $M/out-A/result.txt
echo "gap-mock-test: $NCHK checks, $([ $F = 0 ] && echo 'ALL CHECKS PASSED' || echo 'FAILED')"
exit $F
