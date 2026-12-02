#!/bin/bash
# gap-mock-test.sh - runs gap-confirm0213.sh --mock against stubs under work/r23/confirm-0213/scratch/mock, and the starter
# confirm-start.sh against a stub driver, and checks their outputs (work/r23/gate-0213/gap-mock-test.sh's form). Every tool
# that would touch a GPU, a port, a lock or an engine is a stub there (with_server.sh, srv.sh, stopmon.sh, kcheck.sh,
# port_gap4.sh, port0211_rules.py's envcheck, the client confirm_client.py, nvidia-smi, ntfy-note.py); the driver's mock
# mode skips the real preflight / file / engine / tree checks, never kills a real process, never queries the GPU and writes
# no NOTES.md / alert / ntfy. The rules run for real: confirm0213_rules.py (gateref on a copy of the baseline gate's result
# files and configs, plan on the real abrun.py / C2 sources, bself, armenvx and fetchoff on the stubs' outputs, decide on
# the synthetic starts the stub client makes with `confirm0213_rules.py synth`, the matched-work fit with the gate's stored
# B runs), make_configs_confirm.py (into the mock's folder, --no-sha, on the copy of the gate's configs, with
# make_configs0213.py's own check), switch_rules.py armenv (on the stubs' fake /proc readings) and startline,
# gate0213_rules.py switchref (on a copy of the switch gap's result files), port0211_rules.py pcie, afetch_rules.py priority
# (on a mock state file). Fake engines are copies of sleep named c13mock-eng (never strata*), stopped by the test. Nothing
# outside scratch/mock is written (the configs, the stored results and the trees are only read). Exit 0 = every check passed.
set -u -o pipefail
WS=/home/USER/ai-speed-testing/strata-compare; CD=$WS/work/r23/confirm-0213; M=$CD/scratch/mock
P=$WS/.venv/bin/python; PY="$P -I -B"
GREAL=$WS/results/r23/port-0213/gate; SWREAL=$WS/results/r23/port-0213/switch-gap
rm -rf $M; mkdir -p $M/bin $M/lib $M/kr $M/ru $M/clients $M/logs $M/slogs $M/starter $M/swref/configs $M/gateref/configs $M/gateref/speed
# ---------------------------------------------------------------- the stubs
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
fake() { $M/engines/$1/c13mock-eng 600 > /dev/null 2>&1 < /dev/null & echo $! >> $M/fake.pids; echo $!; }   # a fake engine (never named strata*)
if [ -n "${MOCK_PRIO_AT:-}" ] && [[ $L == *"$MOCK_PRIO_AT" ]]; then   # open Qwen4 Flash weights appear during this start
  echo '{"repos": {"unsloth/Qwen4-Flash-GGUF": {"kind": "Flash", "access": {"private": false, "gated": false}, "weights": {"a.gguf": 1}, "first_seen": "mock"}}, "polls": 9, "last_poll": "mock"}' > $M/state.json
fi
$P -I -B - "$CFG" "$L" <<'PYEOF'
import json, os, sys
from pathlib import Path
cfg_path, lab = sys.argv[1], sys.argv[2]
M = Path(os.environ["SLOG"]).parents[1]
cfg = json.loads(Path(cfg_path).read_text())
env = dict(cfg.get("env", {}))
sha = {"engine-r23afetch": "153ce47d3ef0", "engine-r23p0213": "639dfb1b7042", "engine-r22p028x": "f4c4f654fb24"}.get(Path(cfg["exe"]).parent.name, "?")
if os.environ.get("MOCK_BADSHA_AT") and lab.endswith(os.environ["MOCK_BADSHA_AT"]):
    sha = "000000000000"
(M / "engine-env.json").write_text(json.dumps({"procs": [{"pid": 4242, "env": env, "sha12": sha, "parent_env": dict(env),
    "parent_argv": ["python", cfg["server"], "--engine", "strata", "--config", os.path.abspath(cfg_path)]}]}))
with open(cfg["log"], "a") as f:
    f.write("strata generate: the doorbell writes the CPU pool's Q8_K rows (mock)\nstrata mtp: EXACT speculative sampling on (mock)\n")
    if env.get("STRATA_ADAPT_FETCH") == "2":
        f.write("strata serve: STRATA_ADAPT_FETCH=2: the PCIe share takes each layer's most-routed misses (mock)\n")
    f.write("strata serve: PCIe share: the CPU pool takes 46 us per missed expert (mock) -> pcie_frac 0.40 (was 0.55)\n")
PYEOF
echo "server ready (mock: guard pid 1, server pid 2) load_time_s 1.0"
echo "engine pid 4242 pinned/locked: mock"
[ -n "${MOCK_SLEEP_AT:-}" ] && [[ $L == *"$MOCK_SLEEP_AT" ]] && sleep ${MOCK_SLEEP_S:-4}
if [ -n "${MOCK_FOREIGN_AT:-}" ] && [[ $L == *"$MOCK_FOREIGN_AT" ]] && [ ! -e $M/foreign-done ]; then   # a foreign GPU user during the run (once)
  touch $M/foreign-done; sleep 30 > /dev/null 2>&1 < /dev/null & echo $! > $M/foreign.pid; touch $M/foreign-on; sleep 1.2; rm -f $M/foreign-on; kill $(cat $M/foreign.pid)
fi
if [ -n "${MOCK_SWAP_AT:-}" ] && [[ $L == *"$MOCK_SWAP_AT" ]]; then   # an engine of the gap with VmSwap 2048 kB for 1.5 s
  fp=$(fake engine-r23afetch); echo 2048 > $M/vmswap.kB; sleep 1.5; rm -f $M/vmswap.kB; kill $fp 2> /dev/null; wait $fp 2> /dev/null
fi
if [ -n "${MOCK_KERR_AT:-}" ] && [[ $L == *"$MOCK_KERR_AT" ]]; then   # a kernel error during the run: kwatch's marker, an engine to kill
  fake engine-r23p0213 > $M/kerr-engine.pid; echo "Xid 79 (mock): GPU has fallen off the bus" > $M/kernel_error; sleep 1.5
fi
bash -c "$*"
[ -n "${MOCK_LEFTOVER_AT:-}" ] && [[ $L == *"$MOCK_LEFTOVER_AT" ]] && touch $M/leftover   # (its server "survives" the stop)
[ -n "${MOCK_FATAL_AT:-}" ] && [[ $L == *"$MOCK_FATAL_AT" ]] && echo "[strata] the engine had stopped (exit code 139); it starts again" >> $SLOG
echo "=== mock $L done"
EOF
for x in srv.sh stopmon.sh; do printf '#!/bin/bash\necho "mock %s $*"\nexit 0\n' $x > $M/lib/$x; done
cat > $M/lib/kcheck.sh <<'EOF2'
#!/bin/bash
# mock kcheck.sh LABEL: fails once the label contains MOCK_KFAIL_AT, or (as the real one) while kwatch's marker exists
M=$(dirname $(dirname $(readlink -f $0)))
[ -e $M/kernel_error ] && { echo "mock KCHECK FAIL $1: kernel error seen"; exit 1; }
[ -n "${MOCK_KFAIL_AT:-}" ] && [[ "$1" == *"$MOCK_KFAIL_AT"* ]] && { echo "mock KCHECK FAIL $1"; exit 1; }
echo "mock kcheck ok $1"; exit 0
EOF2
printf '#!/bin/bash\nexit 0\n' > $M/lib/ntfy-note.py
cat > $M/kr/port_gap4.sh <<'EOF'
#!/bin/bash
# mock port_gap4.sh begin WHAT | end: a lock holder (sleep), the hold file, a log line per call
M=$(dirname $(dirname $(readlink -f $0)))
case $1 in
  begin) echo "begin $2 (GAP_MAX_MIN ${GAP_MAX_MIN:-unset})" >> $M/pg4.log; echo "phase 4 gap: $2 (since mock)" > $M/hold
         sleep 600 > /dev/null 2>&1 < /dev/null & echo $! > $M/lockpid; echo "mock port_gap4: gap open";;
  end) echo "end" >> $M/pg4.log; [ -n "${MOCK_END_SLEEP:-}" ] && sleep $MOCK_END_SLEEP
       [ "${MOCK_KERR_END:-0}" = 1 ] && echo "Xid 79 (mock): during port_gap4.sh end" > $M/kernel_error
       [ "${MOCK_END_FAIL:-0}" = 1 ] && { echo "mock port_gap4: the daily did not start"; exit 1; }
       kill $(cat $M/lockpid) 2> /dev/null; rm -f $M/lockpid $M/hold; echo "mock port_gap4: served build back";;
esac
EOF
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
cat > $M/clients/confirm_client.py <<'EOF'
# mock confirm_client.py URL OUTDIR --plan PLAN --set S --label L --elog-base N: a synthetic start in the real client's
# formats (confirm0213_rules.py synth, steered by MOCK_SYNTH = its JSON options); records its arguments
import os, subprocess, sys
from pathlib import Path
M = Path(__file__).resolve().parents[1]
a = sys.argv[1:]
out = a[1]; tag = Path(out).name; set_ = a[a.index("--set") + 1]
(M / f"client-args-{tag}.txt").write_text(" ".join(a) + "\n")
lab = os.environ.get("MOCK_LABEL", "")
rc = subprocess.call([sys.executable, "-I", "-B", "/home/USER/ai-speed-testing/strata-compare/work/r23/confirm-0213/confirm0213_rules.py",
                      "synth", out, "--tag", tag, "--set", set_], env=dict(os.environ, C13_SYNTH=os.environ.get("MOCK_SYNTH", "{}")))
if os.environ.get("MOCK_CLIENT_RC_AT") and lab.endswith(os.environ["MOCK_CLIENT_RC_AT"]):
    print("mock client: a request failed"); sys.exit(1)
sys.exit(rc)
EOF
cat > $M/bin/nvidia-smi <<'EOF'
#!/bin/bash
# mock nvidia-smi: no compute process; a foreign one while foreign-on exists
M=$(dirname $(dirname $(readlink -f $0))); n=$(( $(cat $M/nvsmi.count 2> /dev/null || echo 0) + 1 )); echo $n > $M/nvsmi.count
[ -e $M/foreign-on ] && echo "$(cat $M/foreign.pid), 1000"
exit 0
EOF
chmod +x $M/lib/* $M/kr/*.sh $M/bin/nvidia-smi
for d in engine-r23afetch engine-r23p0213 engine-r22p028x; do   # the fake engines: copies of sleep
  mkdir -p $M/engines/$d; cp /bin/sleep $M/engines/$d/c13mock-eng
done
for f in verdict.txt result.txt summary.txt decision.txt result-line.txt rules.txt; do cp $SWREAL/$f $M/swref/$f; done
cp $SWREAL/configs/manifest.json $M/swref/configs/manifest.json
for f in result.txt verdict.txt decision.txt summary.txt; do cp $GREAL/$f $M/gateref/$f; done
cp $GREAL/configs/*.json $M/gateref/configs/
cp $GREAL/speed/B[123][nar].jsonl $GREAL/speed/B[123][nar].englog $M/gateref/speed/
CLEAR='{"repos": {"Qwen/Qwen4-Flash": {"kind": "Flash", "access": {"private": false, "gated": "manual"}, "weights": {"model-00001.safetensors": 1}}}, "polls": 3, "last_poll": "mock"}'

# ---------------------------------------------------------------- the driver scenarios
F=0; NCHK=0
chk() { NCHK=$((NCHK + 1)); if eval "$2"; then echo "  ok   $1"; else echo "  FAIL $1"; F=1; fi; }
O=$M/out
setup() {   # a clean mock state (the watch state CLEAR, no gap open, no hold, no hooks left)
  [ -s $M/lockpid ] && kill $(cat $M/lockpid) 2> /dev/null
  for fp in $(cat $M/fake.pids 2> /dev/null); do kill $fp 2> /dev/null; done
  rm -f $M/pg4.log $M/lockpid $M/hold $M/engine-env.json $M/leftover $M/nvsmi.count $M/wdg.log $M/confirm0213-priority-done $M/driver.pid
  rm -f $M/fake.pids $M/*-engine.pid $M/kernel_error $M/vmswap.kB $M/foreign-on $M/foreign.pid $M/foreign-done $M/paid-env-*.txt $M/client-args-*.txt
  rm -rf $M/logs $M/slogs $M/rb-cache $O; mkdir -p $M/logs $M/slogs
  echo "$CLEAR" > $M/state.json
  cp $SWREAL/verdict.txt $M/swref/verdict.txt; cp $GREAL/result.txt $M/gateref/result.txt
}
run() {   # run NAME [VAR=VALUE ...]: the driver in mock mode -> $M/NAME.out, rc in RC
  local n=$1; shift
  env "$@" timeout 900 bash $CD/gap-confirm0213.sh --mock > $M/$n.out 2>&1; RC=$?
  rm -rf $M/out-$n; cp -r $O $M/out-$n 2> /dev/null
  echo "--- scenario $n: driver rc $RC"
}
bgrun() {   # bgrun NAME WAITFILE PATTERN [VAR=VALUE ...]: the driver in the background; TERM once PATTERN shows in WAITFILE
  local n=$1 wf=$2 pat=$3 i; shift 3
  env "$@" bash $CD/gap-confirm0213.sh --mock > $M/$n.out 2>&1 & local dp=$!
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
V2() { sed -n 2p $O/verdict.txt 2> /dev/null; }
V3() { sed -n 3p $O/verdict.txt 2> /dev/null; }
order() { grep -oE 'server c13[0-9]+-[A-Z0-9]+ ' $O/summary.txt | sed -E 's/^server c13[0-9]+-//; s/ $//' | tr '\n' ',' ; }
D1="DECODE (confirmation, 2026-11-10):"

# U: an unknown argument runs nothing - the check itself and its place (the first command)
sed -n '1,/^case \${1:-} in/p' $CD/gap-confirm0213.sh > $M/argcheck.sh; echo 'echo PAST-THE-CHECK' >> $M/argcheck.sh
chk "U --bogus: exit 2, nothing after the check" "bash $M/argcheck.sh --bogus > $M/U.out 2>&1; [ \$? = 2 ] && ! grep -q PAST $M/U.out && grep -q 'nothing run' $M/U.out"
chk "U --mock / --dry-run / no argument pass the check" "bash $M/argcheck.sh --mock | grep -q PAST && bash $M/argcheck.sh --dry-run | grep -q PAST && bash $M/argcheck.sh | grep -q PAST"
chk "U the check is the driver's first command (only set / exec / WS= before it)" "[ -z \"\$(sed -n '1,/^case \${1:-} in/p' $CD/gap-confirm0213.sh | grep -vE '^#|^\$|^set -u -o pipefail\$|^exec 8>&- 9>&-|^WS=|^case ')\" ]"

setup; sleep 0 & wait $!; echo $! > $M/driver.pid   # (a stale pid file: a dead pid)
run A MOCK_SELFTEST=1
chk "A exit 0, result DONE, a stale pid file taken over and gone at the exit" "[ $RC = 0 ] && grep -q '^DONE (measurements only, nothing switched' $O/result.txt && [ ! -e $M/driver.pid ]"
chk "A DECODE WITHIN NOISE (every request EXACT), IDENTITY ACCEPTANCE IDENTICAL AT LONG CONTEXT, P-x WITHIN NOISE" "[[ \"\$(V)\" == \"$D1 WITHIN NOISE - P \"* ]] && [[ \"\$(V)\" == *'every request EXACT'* ]] && [[ \"\$(V2)\" == 'IDENTITY (confirmation, 2026-11-10): ACCEPTANCE IDENTICAL AT LONG CONTEXT'* ]] && [[ \"\$(V3)\" == *'WITHIN NOISE'* ]]"
chk "A before the gap: gateref, switchref, the selftest, cfg, plan PASS; rules frozen - all before the gap opened" "grep -q '^gateref PASS the baseline gate' $O/gates.txt && grep -q '^switchref PASS' $O/gates.txt && grep -q 'confirm0213 selftest: [0-9]* checks, 0 failure(s)' $O/summary.txt && grep -q '^cfg PASS CONFIG CHECK OK' $O/gates.txt && grep -q '^plan PASS PLAN OK: 6 seeded requests' $O/gates.txt && [ -s $O/rules.txt ] && [ \$(line_of $O/summary.txt 'rules frozen') -lt \$(line_of $O/summary.txt 'mock port_gap4: gap open') ]"
chk "A port_gap4 begin once (GAP_MAX_MIN 45), end once; the gap closed" "[ \$(nbeg) = 1 ] && [ \$(nend) = 1 ] && grep -q 'GAP_MAX_MIN 45' $M/pg4.log && [ ! -e $M/lockpid ] && [ ! -e $M/hold ]"
chk "A the order B1 P2 P3 B4 B5 P6 PX7 P8 PX9, no fallback (bself: B reproduces itself; skip_fallback INFO)" "[ \"\$(order)\" = 'B1,P2,P3,B4,B5,P6,PX7,P8,PX9,' ] && grep -q '^bself INFO B reproduces itself at long context' $O/gates.txt && grep -q '^skip_fallback INFO not needed' $O/gates.txt"
chk "A every start's env, arm check and fetch=2 start line PASS (27 gates); no void / foreign / fatal / rc / swap / timeout" "[ \$(grep -cE '^(env|fenv|line)_(B[145]|P[2368]|PX[79]) PASS' $O/gates.txt) = 27 ] && ! grep -qE '^(void|foreign|fatal|rc|swap|timeout)_' $O/gates.txt"
cargs_ok() { local t; for t in B1 P2 P3 B4 B5 P6 PX7 P8 PX9; do grep -qF "http://127.0.0.1:8081 $O/req/$t --plan $O/plan.json --set main --label " $M/client-args-$t.txt && grep -qE -- "--label c13[0-9]+-$t --elog-base [0-9]+\$" $M/client-args-$t.txt || return 1; done; }
chk "A the client got the plan, --set main, its label and the engine-log offset on every start" "cargs_ok"
chk "A every test server got PAID_SEARCH_KIND=test and no run id (0 paid searches): 9 servers" "for f in $M/paid-env-c13*.txt; do grep -qx 'PAID_SEARCH_KIND=test' \$f && ! grep -q 'PAID_SEARCH_RUN' \$f || exit 1; done; [ \$(ls $M/paid-env-c13*.txt | wc -l) = 9 ]"
chk "A the configs B P PX FX FP from the gate's (copied) configs; PX has both switches; the engine logs only in scratch/mock" "grep -q '\"STRATA_DISPATCH_STATS\": \"0\"' $O/configs/PX.json && grep -q '\"STRATA_NO_IQ4XS512\": \"1\"' $O/configs/PX.json && ! grep -q STRATA_NO_IQ4XS512 $O/configs/P.json && grep -q '\"STRATA_DECODE_TIMING\": \"1\"' $O/configs/B.json && [ -s $M/logs/engine-c0213-P.log ] && [ ! -e $WS/logs/r23/confirm0213/engine-c0213-P.log ]"
chk "A the lock sweep before port_gap4.sh end; the decision after it; nothing to NOTES.md / ntfy / alert (mock); the PCIe share per start INFO" "[ \$(line_of $O/summary.txt 'lock sweep before the end') -lt \$(line_of $O/summary.txt 'port_gap4.sh end: the daily back') ] && [ \$(line_of $O/summary.txt 'port_gap4.sh end: the daily back') -lt \$(line_of $O/summary.txt '^DECODE (confirmation') ] && grep -q 'mock: would add to NOTES.md' $O/summary.txt && grep -q '^pcie_P2 INFO P2.englog: 0.40' $O/gates.txt"
chk "A the GPU watch ran on every start (its .foreign file, made by its first poll; nvidia-smi asked at least once a start); the anchors and the gate's flags read under the amendment are INFO in the decision" "[ \$(cat $M/nvsmi.count) -ge 9 ] && [ \$(ls $O/foreign/*.foreign | wc -l) = 9 ] && grep -q '(info) anchor think-s1 against the stored C2' $O/decision.txt && grep -q \"(info) THE GATE'S FLAGS UNDER THE AMENDMENT\" $O/decision.txt"

setup; run D MOCK_SYNTH='{"slow": {"P": 1.01}}'
chk "D P 1 % slower per window on every request: DECODE REAL LOSS (overall and per request, exact)" "[ $RC = 0 ] && [[ \"\$(V)\" == \"$D1 REAL LOSS (overall -\"* ]] && [[ \"\$(V)\" == *'[exact]'* ]]"
setup; run NR MOCK_SYNTH='{"diff": [["B4", "R1-s1"]]}'
chk "NR B4's R1-s1 differs: bself exit 10 -> the fallback FX1 FP2 FX3 FP4 after P6 and before PX7, --set fallback, FX's arm check (x28h's sha) and the fetch-off start lines PASS" "[ \"\$(order)\" = 'B1,P2,P3,B4,B5,P6,FX1,FP2,FX3,FP4,PX7,P8,PX9,' ] && grep -q '^bself INFO B does NOT reproduce itself' $O/gates.txt && grep -q -- '--set fallback' $M/client-args-FX1.txt && grep -q '^fenv_FX1 PASS ARM ENV OK (FX)' $O/gates.txt && grep -q '^line_FP2 PASS' $O/gates.txt && grep -q '^line_FX3 PASS' $O/gates.txt"
chk "NR IDENTITY: B NOT REPRODUCIBLE ... IN THE SERVED FORM; ACCEPTANCE IDENTICAL ON THE FETCH-OFF FORMS; R1-s1 judged matched (3 v 3), the DECODE line decided; the fallback's reference named engine-r22p028x" "[[ \"\$(V2)\" == *'B NOT REPRODUCIBLE AT LONG CONTEXT IN THE SERVED FORM; ACCEPTANCE IDENTICAL ON THE FETCH-OFF FORMS'* ]] && [[ \"\$(V2)\" == *'engine-r22p028x'* ]] && [[ \"\$(V)\" == *'R1-s1 '*'matched, 3 v 3)'* ]] && [[ \"\$(V)\" != \"$D1 NOT DECIDED\"* ]]"
setup; run XF MOCK_SYNTH='{"slow": {"PX": 0.99}}'
chk "XF P-x 1 % faster: line 3 'FASTER beyond noise: P-x +... vs P beyond a 2-v-2 noise ... (weak evidence) ... candidate switch arm ...; Karl decides'; DECODE WITHIN NOISE" "[[ \"\$(V3)\" == *'FASTER beyond noise: P-x +'*'vs P beyond a 2-v-2 noise of'*'(weak evidence'*'a candidate switch arm'*'Karl decides'* ]] && [[ \"\$(V3)\" != *'add them'* ]] && [[ \"\$(V)\" == \"$D1 WITHIN NOISE\"* ]]"
setup; run PD MOCK_SYNTH='{"diff": [["P", "R4-s1"]]}'
chk "PD P differs from B on R4-s1 (B reproduces itself): no fallback; IDENTITY P DIFFERS FROM B AT LONG CONTEXT, a FLAG" "! grep -q 'server c13[0-9]*-FX1' $O/summary.txt && [[ \"\$(V2)\" == *'P DIFFERS FROM B AT LONG CONTEXT'* ]] && grep -q '^FLAG P DIFFERS FROM B' $O/decision.txt"
setup; run VO MOCK_FOREIGN_AT=-P3 MOCK_SYNTH='{"jitter": 0}'
chk "VO a foreign GPU user during P3: foreign_P3 FAIL, P3 left out -> DECODE NOT DECIDED ('P 2 of 3' named: the 3-start minimum)" "grep -q '^foreign_P3 FAIL seen during P3' $O/gates.txt && grep -q '(info) start P3 left out (foreign_P3)' $O/decision.txt && [[ \"\$(V)\" == \"$D1 NOT DECIDED (think-s1: P 2 of 3 starts;\"*'the overall: P 2 of 3 complete starts)'* ]]"
setup; run SW MOCK_SWAP_AT=-B4
chk "SW (the swap rule) an engine with VmSwap 2048 kB during B4: swap_B4 FAIL with the peak, B4 left out" "grep -q '^swap_B4 FAIL VmSwap > 0 during B4: peak 2048 kB' $O/gates.txt && grep -q '(info) start B4 left out (swap_B4)' $O/decision.txt"
setup; run FT MOCK_FATAL_AT=-P2
chk "FT an engine restart line on P2's start: fatal_P2 FAIL, a FLAG naming it, P2 left out" "grep -q '^fatal_P2 FAIL' $O/gates.txt && grep -q '^FLAG start P2 left out (its evidence FAILED: fatal_P2' $O/decision.txt"
setup; run BS MOCK_BADSHA_AT=-B5
chk "BS B5's engine is not the arm's binary (armenv): fenv_B5 FAIL, its client never ran (rc_B5), a FLAG" "grep -q '^fenv_B5 FAIL ARM ENV FAILED (B)' $O/gates.txt && grep -q '^rc_B5 FAIL' $O/gates.txt && [ ! -e $M/client-args-B5.txt ] && grep -q '^FLAG start B5 left out' $O/decision.txt"
setup; run LV MOCK_LEFTOVER_AT=-P6
chk "LV P6 left its server behind: void_P6 FAIL, left out" "grep -q '^void_P6 FAIL the run left' $O/gates.txt && grep -q '(info) start P6 left out (void_P6)' $O/decision.txt"
setup; run RC MOCK_CLIENT_RC_AT=-B5 MOCK_SYNTH='{"jitter": 0}'
chk "RC the client ended rc 1 on B5: rc_B5 FAIL, left out -> DECODE NOT DECIDED ('B 2 of 3' named); P-x (2 v 2) still decided" "grep -q '^rc_B5 FAIL the client chain ended rc 1' $O/gates.txt && [[ \"\$(V)\" == \"$D1 NOT DECIDED (think-s1: B 2 of 3 starts;\"* ]] && [[ \"\$(V3)\" == *'WITHIN NOISE: P-x'* ]]"
setup; run NS MOCK_FAIL_AT=-P3
chk "NS P3's server never served: no line_P3 gate, rc_P3 FAIL (no rc line), left out" "! grep -q '^line_P3' $O/gates.txt && grep -q '^rc_P3 FAIL the client chain wrote no rc line' $O/gates.txt"
setup; run TO MOCK_LIMIT_S=6 MOCK_SLEEP_AT=-B4 MOCK_SLEEP_S=20
chk "TO B4's run passes its limit (6 s in the mock): its tree stopped, timeout_B4 FAIL, the gap went on (B5 ran), exit 0" "[ $RC = 0 ] && grep -q '^timeout_B4 FAIL .*ran past its limit of 6 s' $O/gates.txt && grep -q 'server c13[0-9]*-B5 ' $O/summary.txt"
setup; run TW MOCK_SYNTH='{"diff": [["B1", "R4-s2"], ["B4", "R4-s2"]]}' MOCK_FAIL_AT=-B5
chk "TW B1 and B4 differ on R4-s2 and B5 never served: bself 10 (the fallback runs); R4-s2 matched and NOT DECIDED (B 2 of 3)" "grep -q '^bself INFO B does NOT reproduce itself' $O/gates.txt && grep -q 'server c13[0-9]*-FX1 ' $O/summary.txt && [[ \"\$(V)\" == *'R4-s2 NOT DECIDED (B 2 of 3 starts, matched)'* ]]"
setup; run DL C0213_MAX_MIN=0
chk "DL a 0-min deadline: the gap opens and closes, every start skipped -> DECODE NOT DECIDED, end once" "[ $RC = 0 ] && [ \$(nbeg) = 1 ] && [ \$(nend) = 1 ] && [[ \"\$(V)\" == \"$D1 NOT DECIDED\"* ]] && ! grep -q 'server c13' $O/summary.txt"

setup; echo "INTERRUPTED: mock" > $M/gateref/result.txt; run R1
chk "R1 the baseline gate's result is not DONE: a hard refusal (exit 6), no begin" "[ $RC = 6 ] && [ \$(nbeg) = 0 ] && grep -q 'the baseline gate does not stand for this build' $O/result.txt && grep -q 'would alert: v0.2.13 decode confirmation not started' $O/summary.txt"
setup; run R2 MOCK_P_SHA=000000000000
chk "R2 engine-r23p0213 is not the sha the gate measured: exit 6, no begin" "[ $RC = 6 ] && [ \$(nbeg) = 0 ] && grep -q 'engine-r23p0213 is 000000000000 now' $O/result.txt"
setup; run R3 MOCK_HEAD=0123456789abcdef0123456789abcdef01234567
chk "R3 the port's tree moved since the gate: exit 6, no begin" "[ $RC = 6 ] && [ \$(nbeg) = 0 ] && grep -q 'strata-r23p0213 is at 0123456789ab now' $O/result.txt"
setup; echo "INCOMPLETE (C4 NOT RUN)" > $M/swref/verdict.txt; run R4
chk "R4 the switch gap the gate stood on did not PASS: exit 6, no begin" "[ $RC = 6 ] && [ \$(nbeg) = 0 ] && grep -q 'the switch gap the gate stood on does not stand' $O/result.txt"
setup; sleep 600 > /dev/null 2>&1 < /dev/null & SP=$!; echo $SP > $M/lockpid; run J; kill $SP 2> /dev/null; rm -f $M/lockpid
chk "J another gap holds the lock: exit 1 (busy), no begin" "[ $RC = 1 ] && [ \$(nbeg) = 0 ] && grep -q 'another gap holds the test lock' $O/result.txt"
setup; echo "phase 4 gap: another gap's work (since now)" > $M/hold; run HF
chk "HF the research queue held by someone else: busy, no begin" "[ $RC = 1 ] && [ \$(nbeg) = 0 ] && grep -q 'research queue is held by someone else' $O/result.txt"
setup; mkdir -p $O; echo keep > $O/marker; bash -c 'exec -a gap-confirm0213-fake sleep 600' > /dev/null 2>&1 < /dev/null & FP=$!; sleep 0.3; echo $FP > $M/driver.pid
run I; kill $FP 2> /dev/null
chk "I a second instance exits 9 and touches nothing" "[ $RC = 9 ] && [ -s $M/out-I/marker ] && [ \"\$(cat $M/driver.pid)\" = $FP ] && [ \$(nbeg) = 0 ] && grep -q 'another gap-confirm0213.sh (pid $FP) is running' $M/I.out"
rm -f $M/driver.pid

FIND='{"repos": {"unsloth/Qwen4-Flash-GGUF": {"kind": "Flash", "access": {"private": false, "gated": false}, "weights": {"a.gguf": 1}}}}'
setup; echo "$FIND" > $M/state.json; run H
chk "H the priority hold before the gap: exit 8, no begin" "[ $RC = 8 ] && [ \$(nbeg) = 0 ] && grep -q '^HELD by the priority rule' $O/result.txt"
setup; echo "$FIND" > $M/state.json; echo "2026-11-14: Karl: the Qwen4 day-one work is done" > $M/confirm0213-priority-done; run O_
chk "O the dated override: the gap runs, named in the summary and the decision" "[ $RC = 0 ] && grep -q 'THE PRIORITY HOLD IS OVERRIDDEN' $O/summary.txt && grep -q '(info) priority_override' $O/decision.txt && [[ \"\$(V)\" == \"$D1 WITHIN NOISE\"* ]]"
setup; run H2 MOCK_PRIO_AT=-B4 MOCK_SYNTH='{"jitter": 0}'
chk "H2 a find during B4: exit 8, no later start, the gap ended cleanly, the stop a FLAG, the DECODE line on what ran (B1 B4 vs P2 P3: NOT DECIDED, 2 of 3 on each arm)" "[ $RC = 8 ] && [ \$(nbeg) = 1 ] && [ \$(nend) = 1 ] && ! grep -q 'server c13[0-9]*-B5 ' $O/summary.txt && grep -q '^FLAG the priority rule stopped the gap' $O/decision.txt && [[ \"\$(V)\" == \"$D1 NOT DECIDED (think-s1: B 2 of 3 starts, P 2 of 3 starts;\"* ]] && grep -q '^STOPPED by the priority rule' $O/result.txt"

setup; run KE MOCK_KERR_AT=-P2
chk "KE a kernel error during P2: the engine killed at once, exit 3, no later start, the daily back, the marker kept, DECODE NOT DECIDED (stopped)" "[ $RC = 3 ] && ! alive $M/kerr-engine.pid && [ -e $M/out-KE/kerr.seen ] && ! grep -q 'server c13[0-9]*-P3 ' $O/summary.txt && [ \$(nend) = 1 ] && [ -s $M/kernel_error ] && grep -q '^KERNEL ERROR during the gap - stopped at once, the daily back on 8080 (it answers now); kwatch not cleared' $O/result.txt && [[ \"\$(V)\" == \"$D1 NOT DECIDED (stopped: a kernel error)\"* ]]"
setup; run KA MOCK_KFAIL_AT=c13-after
chk "KA the kernel check after the daily came back fails: end once, the decision written, exit 3, DECODE NOT DECIDED (stopped)" "[ $RC = 3 ] && [ \$(nend) = 1 ] && grep -q '^KERNEL ERROR after the gap.*the daily back on 8080 (it answers now)' $O/result.txt && [[ \"\$(V)\" == \"$D1 NOT DECIDED (stopped: a kernel error)\"* ]]"
setup; run KAE MOCK_KERR_END=1 MOCK_8080_DOWN=1
chk "KAE kwatch's marker during port_gap4.sh end and 8080 not answering: kcheck_after FAIL, exit 3, the result says 8080 may be down" "[ $RC = 3 ] && grep -q \"^kcheck_after FAIL kwatch's marker appeared during port_gap4.sh end\" $O/gates.txt && grep -q '8080 may be down (kwatch stops every engine on a kernel error): check 8080' $O/result.txt && ! grep -q 'the daily back' $O/result.txt"
setup; bgrun T3 $O/summary.txt '\(mock\) after_gap sleeps' MOCK_AFTER_SLEEP=3
chk "T3 a signal during the CPU checks after port_gap4.sh end: exit 7, 'the gap had already closed', end once" "[ $RC = 7 ] && grep -q '^INTERRUPTED: the gap had already closed (port_gap4.sh end had run' $O/result.txt && [ \$(nend) = 1 ]"
setup; run N MOCK_ENGINES_LEFT=1
chk "N engines left after 8080 stopped: exit 5, the gap closed, nothing measured" "[ $RC = 5 ] && [ \$(nbeg) = 1 ] && [ \$(nend) = 1 ] && grep -q '^not run: engines still running after 8080 stopped' $O/result.txt && ! grep -q 'server c13' $O/summary.txt"
setup; run K2 MOCK_END_FAIL=1
chk "K2 port_gap4.sh end fails: exit 4, an alert, the decision written" "[ $RC = 4 ] && grep -q '^port_gap4.sh end FAILED' $O/result.txt && [ -s $O/decision.txt ] && grep -q 'would alert: v0.2.13 decode confirmation: 8080 not back' $O/summary.txt"
setup; bgrun T $O/summary.txt 'server c13[0-9]+-B1 ' MOCK_SLEEP_AT=-B1 MOCK_SLEEP_S=4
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
  env CTS_DRIVER=$ST/drv.sh CTS_UNIT=c13-mock-no-such-unit CTS_LOCKPID=$M/lockpid CTS_LOG=$ST/starter.log \
      CTS_COPIES=$ST/copies CTS_RESULT=$ST/result.txt CTS_POLL_S=1 CTS_RETRY_S=1 CTS_SETTLE_S=0 CTS_NOTIFY=$ST/notify.sh \
      "$@" timeout 120 bash $CD/confirm-start.sh > $ST/$n.out 2>&1; RC=$?
  cp $ST/starter.log $ST/$n.log 2> /dev/null
  echo "--- starter $n: rc $RC"
}
ready() { echo "reviewed by mock: sha256 $(sha $ST/drv.sh), rules $(sha $CD/confirm0213_rules.py), mkcfg $(sha $CD/make_configs_confirm.py), client $(sha $CD/confirm_client.py), c2 $(sha $WS/work/r23/switch-gap/c2_client.py), switch $(sha $WS/work/r23/switch-gap/switch_rules.py), mk13 $(sha $WS/work/r23/gate-0213/make_configs0213.py), gr $(sha $WS/work/r23/gate-0213/gate0213_rules.py), ru $(sha $WS/work/r23/port0211_rules.py), g17 $(sha $WS/work/r22/g17_rules.py), starter $(sha $CD/confirm-start.sh)" > $ST/drv.sh.ready; }
setup; rm -f $ST/drv.sh.ready; srun S1 busy1
chk "S1 no .ready -> exit 6, an alert, no try" "[ $RC = 6 ] && grep -q 'v0.2.13 decode confirmation not started' $ST/notify.log && [ ! -e $ST/count ]"
setup; ready; sed -i 's/, client [0-9a-f]*//' $ST/drv.sh.ready; srun S1b busy1
chk "S1b a .ready without the client's sha -> exit 6, no try" "[ $RC = 6 ] && [ ! -e $ST/count ]"
setup; ready; sed -i 's/, starter [0-9a-f]*//' $ST/drv.sh.ready; srun S1c busy1
chk "S1c a .ready without the starter's own sha -> exit 6, no try" "[ $RC = 6 ] && [ ! -e $ST/count ]"
setup; ready; sleep 600 > /dev/null 2>&1 < /dev/null & SP=$!; echo $SP > $M/lockpid; ( sleep 3; kill $SP; rm -f $M/lockpid ) & srun S2 busy1
chk "S2 waited for the open gap to close, busy once, then done: 2 tries, exit 0, 2 snapshots" "[ $RC = 0 ] && [ \$(cat $ST/count) = 2 ] && grep -q 'a gap open: yes' $ST/S2.log && [ \$(ls $ST/copies | wc -l) = 2 ]"
setup; ready; srun S3 hold
chk "S3 the priority hold is final: 1 try, exit 8" "[ $RC = 8 ] && [ \$(cat $ST/count) = 1 ] && grep -q 'priority rule (final' $ST/S3.log"
setup; ready; srun S4 busy CTS_RETRY_FOR_S=4
chk "S4 busy past the retry window: exit 1, an alert, more than 1 try" "[ $RC = 1 ] && [ \$(cat $ST/count) -ge 2 ] && grep -q 'stayed busy' $ST/notify.log"
setup; ready; srun S5 noresult
chk "S5 the driver ended without a result line: exit 3, an alert, no retry" "[ $RC = 3 ] && [ \$(cat $ST/count) = 1 ] && grep -q 'without a result' $ST/notify.log"
setup; ready; srun S7 engines
chk "S7 engines left after 8080 stopped (exit 5): an alert, no retry" "[ $RC = 5 ] && [ \$(cat $ST/count) = 1 ] && grep -q 'v0.2.13 decode confirmation not run' $ST/notify.log"
setup; ready; srun S8 other
chk "S8 another driver instance (exit 9): an alert, no retry" "[ $RC = 9 ] && [ \$(cat $ST/count) = 1 ] && grep -q 'another confirmation driver is running' $ST/notify.log"
setup; ready; srun S9 busy1 CTS_TEST_CORRUPT_SNAPSHOT=1
chk "S9 a snapshot that is not the reviewed file: exit 6, no try" "[ $RC = 6 ] && [ ! -e $ST/count ] && grep -q 'snapshot is not the reviewed file' $ST/notify.log"
setup; ready; echo "edited" >> $ST/drv.sh; srun S6 busy1
chk "S6 a driver edited after its review -> exit 6, no try" "[ $RC = 6 ] && [ ! -e $ST/count ]"
setup

echo "--- A verdict.txt (cut)"; cut -c1-300 $M/out-A/verdict.txt
echo "--- A result.txt"; cut -c1-300 $M/out-A/result.txt
echo "gap-mock-test: $NCHK checks, $([ $F = 0 ] && echo 'ALL CHECKS PASSED' || echo 'FAILED')"
exit $F
