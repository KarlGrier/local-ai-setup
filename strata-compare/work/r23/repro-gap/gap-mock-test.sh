#!/bin/bash
# gap-mock-test.sh - runs gap-repro1111.sh --mock against stubs under work/r23/repro-gap/scratch/mock, and the starter
# repro-start.sh against a stub driver, and checks their outputs (work/r23/confirm-0213/gap-mock-test.sh's form). Every
# tool that would touch a GPU, a port, a lock or an engine is a stub there (with_server.sh, srv.sh, stopmon.sh, kcheck.sh,
# port_gap4.sh, port0211_rules.py's envcheck, the client confirm_client.py, nvidia-smi, ntfy-note.py); the driver's mock
# mode skips the real preflight / file / engine checks, never kills a real process, never queries the GPU and writes no
# NOTES.md / alert / ntfy. The rules run for real: repro_rules.py (plan on the real stored plan and abrun.py / C2 sources,
# argcheck and startline on the stubs' outputs, step and decide on the synthetic starts the stub client makes with
# `repro_rules.py synth`, the predictions against the stored starts), make_configs_repro.py (into the mock's folder,
# --no-sha, on a copy of the gate's B.json; the engine-source check by read-only git), switch_rules.py armenv (on the stubs'
# fake /proc readings), afetch_rules.py priority (on a mock state file). Fake engines are copies of sleep named rpmock-eng
# (never strata*), stopped by the test. Nothing outside scratch/mock is written (the configs, the stored results and the
# trees are only read). Exit 0 = every check passed. MOCK_*_AT values are regexes matched against the start's label.
set -u -o pipefail
WS=/home/USER/ai-speed-testing/strata-compare; RD=$WS/work/r23/repro-gap; M=$RD/scratch/mock
P=$WS/.venv/bin/python; PY="$P -I -B"
GREAL=$WS/results/r23/port-0213/gate
rm -rf $M; mkdir -p $M/bin $M/lib $M/kr $M/ru $M/clients $M/logs $M/slogs $M/starter $M/gatecfg
# ---------------------------------------------------------------- the stubs
cat > $M/lib/with_server.sh <<'EOF'
#!/bin/bash
# mock with_server.sh LABEL CFG -- CMD: the engine's start lines into the config's log, the fake /proc env and argv, the
# server log, then CMD with $ELOG / $SLOG
M=$(dirname $(dirname $(readlink -f $0))); P=/home/USER/ai-speed-testing/strata-compare/.venv/bin/python
L=$1 CFG=$2; shift 3
export ELOG=$($P -I -c "import json, sys; print(json.load(open(sys.argv[1]))['log'])" $CFG)
mkdir -p $(dirname $ELOG); touch $ELOG
export SLOG=$M/slogs/server_${L}_mock.log MOCK_LABEL=$L
env | grep '^PAID_SEARCH' | sort > $M/paid-env-$L.txt   # (what the test server would inherit)
echo "# mock server log $L ($CFG)" > $SLOG
echo "=== mock $L start ($CFG)"
at() { local v=${!1:-}; [ -n "$v" ] && [[ $L =~ $v ]]; }
at MOCK_FAIL_AT && { echo "server exited (mock)"; exit 1; }
fake() { $M/engines/$1/rpmock-eng 600 > /dev/null 2>&1 < /dev/null & echo $! >> $M/fake.pids; echo $!; }   # a fake engine (never named strata*)
if at MOCK_PRIO_AT; then   # open Qwen4 Flash weights appear during this start
  echo '{"repos": {"unsloth/Qwen4-Flash-GGUF": {"kind": "Flash", "access": {"private": false, "gated": false}, "weights": {"a.gguf": 1}, "first_seen": "mock"}}, "polls": 9, "last_poll": "mock"}' > $M/state.json
fi
$P -I -B - "$CFG" "$L" <<'PYEOF'
import json, os, re, sys, time
from pathlib import Path
cfg_path, lab = sys.argv[1], sys.argv[2]
M = Path(os.environ["SLOG"]).parents[1]
cfg = json.loads(Path(cfg_path).read_text())
env, args = dict(cfg.get("env", {})), list(cfg.get("args", []))
def at(k):
    v = os.environ.get(k)
    return bool(v) and re.search(v, lab) is not None
sha = {"engine-r23afetch": "153ce47d3ef0"}.get(Path(cfg["exe"]).parent.name, "?")
if at("MOCK_BADSHA_AT"):
    sha = "000000000000"
argv = [cfg["exe"], "--serve", *args]
if at("MOCK_BADARGS_AT"):
    argv = argv[:-2] if "--pcie-frac" in args else argv + ["--pcie-frac", "0.40"]
(M / "engine-env.json").write_text(json.dumps({"procs": [{"pid": 4242, "env": env, "sha12": sha, "argv": argv, "parent_env": dict(env),
    "parent_argv": ["python", cfg["server"], "--engine", "strata", "--config", os.path.abspath(cfg_path)]}]}))
fixed = "--pcie-frac" in args
with open(cfg["log"], "a") as f:
    f.write(f"[strata] {time.strftime('%Y-%m-%d %H:%M:%S')} engine started: {cfg['exe']} --serve {' '.join(args)}\n")
    if not fixed:
        f.write("strata generate: PCIe probe: 55.7 GB/s host->device (best of 55.7) -> pcie_frac 0.55 (default 0.55)\n")
    f.write("strata generate: expert cache 4585 slots, 8.75 GiB of VRAM; policy is\n")
    if "--adapt-swaps" in args and args[args.index("--adapt-swaps") + 1] == "0":
        f.write("strata serve: STRATA_ADAPT_FETCH is off (the adaptive tier is off)\n")
    else:
        f.write("strata serve: STRATA_ADAPT_FETCH=2: the PCIe share takes each layer's most-routed misses (mock)\n")
    if not fixed or at("MOCK_SHARELINE_AT"):
        f.write("strata serve: PCIe share: the CPU pool takes 47 us per missed expert (43.3 GB/s of expert bytes), the link 55.7 GB/s "
                "-> pcie_frac 0.40 (was 0.55; mock)\n")
PYEOF
echo "server ready (mock: guard pid 1, server pid 2) load_time_s 1.0"
echo "engine pid 4242 pinned/locked: mock"
at MOCK_SLEEP_AT && sleep ${MOCK_SLEEP_S:-4}
if at MOCK_FOREIGN_AT && [ ! -e $M/foreign-done ]; then   # a foreign GPU user during the run (once)
  touch $M/foreign-done; sleep 30 > /dev/null 2>&1 < /dev/null & echo $! > $M/foreign.pid; touch $M/foreign-on; sleep 1.2; rm -f $M/foreign-on; kill $(cat $M/foreign.pid)
fi
if at MOCK_SWAP_AT; then   # an engine of the gap with VmSwap 2048 kB for 1.5 s
  fp=$(fake engine-r23afetch); echo 2048 > $M/vmswap.kB; sleep 1.5; rm -f $M/vmswap.kB; kill $fp 2> /dev/null; wait $fp 2> /dev/null
fi
if at MOCK_KERR_AT; then   # a kernel error during the run: kwatch's marker, an engine to kill
  fake engine-r23afetch > $M/kerr-engine.pid; echo "Xid 79 (mock): GPU has fallen off the bus" > $M/kernel_error; sleep 1.5
fi
bash -c "$*"
at MOCK_LEFTOVER_AT && touch $M/leftover   # (its server "survives" the stop)
at MOCK_FATAL_AT && echo "[strata] the engine had stopped (exit code 139); it starts again" >> $SLOG
echo "=== mock $L done"
EOF
for x in srv.sh stopmon.sh; do printf '#!/bin/bash\necho "mock %s $*"\nexit 0\n' $x > $M/lib/$x; done
cat > $M/lib/kcheck.sh <<'EOF2'
#!/bin/bash
# mock kcheck.sh LABEL: fails once the label matches MOCK_KFAIL_AT, or (as the real one) while kwatch's marker exists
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
# formats (repro_rules.py synth, steered by MOCK_SYNTH = its JSON options); records its arguments
import os, re, subprocess, sys
from pathlib import Path
M = Path(__file__).resolve().parents[1]
a = sys.argv[1:]
out = a[1]; tag = Path(out).name
(M / f"client-args-{tag}.txt").write_text(" ".join(a) + "\n")
lab = os.environ.get("MOCK_LABEL", "")
rc = subprocess.call([sys.executable, "-I", "-B", "/home/USER/ai-speed-testing/strata-compare/work/r23/repro-gap/repro_rules.py",
                      "synth", out, "--tag", tag], env=dict(os.environ, RP_SYNTH=os.environ.get("MOCK_SYNTH", "{}")))
v = os.environ.get("MOCK_CLIENT_RC_AT")
if v and re.search(v, lab):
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
mkdir -p $M/engines/engine-r23afetch; cp /bin/sleep $M/engines/engine-r23afetch/rpmock-eng   # the fake engine: a copy of sleep
CLEAR='{"repos": {"Qwen/Qwen4-Flash": {"kind": "Flash", "access": {"private": false, "gated": "manual"}, "weights": {"model-00001.safetensors": 1}}}, "polls": 3, "last_poll": "mock"}'

# ---------------------------------------------------------------- the driver scenarios
F=0; NCHK=0
chk() { NCHK=$((NCHK + 1)); if eval "$2"; then echo "  ok   $1"; else echo "  FAIL $1"; F=1; fi; }
O=$M/out
setup() {   # a clean mock state (the watch state CLEAR, no gap open, no hold, no hooks left, the gate's B.json copied)
  [ -s $M/lockpid ] && kill $(cat $M/lockpid) 2> /dev/null
  for fp in $(cat $M/fake.pids 2> /dev/null); do kill $fp 2> /dev/null; done
  rm -f $M/pg4.log $M/lockpid $M/hold $M/engine-env.json $M/leftover $M/nvsmi.count $M/wdg.log $M/repro1111-priority-done $M/driver.pid
  rm -f $M/fake.pids $M/*-engine.pid $M/kernel_error $M/vmswap.kB $M/foreign-on $M/foreign.pid $M/foreign-done $M/paid-env-*.txt $M/client-args-*.txt
  rm -rf $M/logs $M/slogs $M/rb-cache $O; mkdir -p $M/logs $M/slogs
  echo "$CLEAR" > $M/state.json
  cp $GREAL/configs/B.json $M/gatecfg/B.json
}
run() {   # run NAME [VAR=VALUE ...]: the driver in mock mode -> $M/NAME.out, rc in RC
  local n=$1; shift
  env "$@" timeout 900 bash $RD/gap-repro1111.sh --mock > $M/$n.out 2>&1; RC=$?
  rm -rf $M/out-$n; cp -r $O $M/out-$n 2> /dev/null
  echo "--- scenario $n: driver rc $RC"
}
bgrun() {   # bgrun NAME WAITFILE PATTERN [VAR=VALUE ...]: the driver in the background; TERM once PATTERN shows in WAITFILE
  local n=$1 wf=$2 pat=$3 i; shift 3
  env "$@" bash $RD/gap-repro1111.sh --mock > $M/$n.out 2>&1 & local dp=$!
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
V() { sed -n ${1}p $O/verdict.txt 2> /dev/null; }
order() { grep -oE 'server rp[0-9]+-[A-Z0-9]+ ' $O/summary.txt | sed -E 's/^server rp[0-9]+-//; s/ $//' | tr '\n' ',' ; }
PRED='{"sched": {"D1": [["0.55", "0.40"]], "D2": [["0.55", "0.45"]], "D3": [["0.55", "0.40"]]}, "diff": [["D", "R1-s1"], ["DP", "R1-s1"]], "stored": true}'
DIFFD='{"diff": [["D", "R1-s1"]]}'

# U: an unknown argument runs nothing - the check itself and its place (the first command)
sed -n '1,/^case \${1:-} in/p' $RD/gap-repro1111.sh > $M/argcheck.sh; echo 'echo PAST-THE-CHECK' >> $M/argcheck.sh
chk "U --bogus: exit 2, nothing after the check" "bash $M/argcheck.sh --bogus > $M/U.out 2>&1; [ \$? = 2 ] && ! grep -q PAST $M/U.out && grep -q 'nothing run' $M/U.out"
chk "U --mock / --dry-run / no argument pass the check" "bash $M/argcheck.sh --mock | grep -q PAST && bash $M/argcheck.sh --dry-run | grep -q PAST && bash $M/argcheck.sh | grep -q PAST"
chk "U the check is the driver's first command (only set / exec / WS= before it)" "[ -z \"\$(sed -n '1,/^case \${1:-} in/p' $RD/gap-repro1111.sh | grep -vE '^#|^\$|^set -u -o pipefail\$|^exec 8>&- 9>&-|^WS=|^case ')\" ]"

setup; sleep 0 & wait $!; echo $! > $M/driver.pid   # (a stale pid file: a dead pid)
run A MOCK_SELFTEST=1 MOCK_SYNTH="$PRED"
chk "A exit 0, result DONE, a stale pid file taken over and gone at the exit" "[ $RC = 0 ] && grep -q '^DONE (measurements only, nothing switched' $O/result.txt && [ ! -e $M/driver.pid ]"
chk "A the desk's prediction: B1 DOES NOT REPEAT (SHORT ONLY), B2 DOES NOT REPEAT (SHORT ONLY), B3 REPEATS, B4 NOT RUN (only after a B3 like pair differed); EXPLANATION cause 1 CONFIRMED, cause 3 CONFIRMED ('the lookup drafter is involved'); 5 verdict lines" "[ \$(wc -l < $O/verdict.txt) = 5 ] && [[ \"\$(V 1)\" == 'STEP B1 D (the daily as served) (repro gap, '*'): DOES NOT REPEAT (SHORT ONLY)'* ]] && [[ \"\$(V 2)\" == *'DOES NOT REPEAT (SHORT ONLY)'* ]] && [[ \"\$(V 3)\" == *'): REPEATS - all 4 requests identical (ids and work)'* ]] && [[ \"\$(V 4)\" == *'NOT RUN (B4 runs only when a B3 like pair differed (B3 REPEATS))'* ]] && [[ \"\$(V 5)\" == 'EXPLANATION'*'cause 1 (the per-start PCIe share) CONFIRMED'*'cause 3 (the lookup drafter) CONFIRMED (the lookup drafter is involved'*'Nothing changes on the daily'* ]]"
chk "A the order D1 D2 D3 DP1 DP2 DP3 DPS1 DPS2 DPS3; the step lines exit 14, 14, 0 (a like pair differed on B1 / B2); no 4th start" "[ \"\$(order)\" = 'D1,D2,D3,DP1,DP2,DP3,DPS1,DPS2,DPS3,' ] && grep -q '^step_B1 INFO rc 14:' $O/gates.txt && grep -q '^step_B2 INFO rc 14:' $O/gates.txt && grep -q '^step_B3 INFO rc 0:' $O/gates.txt && grep -q '^notrun_B4 INFO B4 runs only when a B3 like pair differed (B3 REPEATS)' $O/gates.txt"
chk "A before the gap: the selftest, cfg, plan PASS; rules frozen - all before the gap opened" "grep -q 'repro selftest: [0-9]* checks, 0 failure(s)' $O/summary.txt && grep -q '^cfg PASS CONFIG CHECK OK' $O/gates.txt && grep -q '^plan PASS PLAN OK: 4 seeded requests' $O/gates.txt && [ -s $O/rules.txt ] && [ \$(line_of $O/summary.txt 'rules frozen') -lt \$(line_of $O/summary.txt 'mock port_gap4: gap open') ]"
chk "A port_gap4 begin once (GAP_MAX_MIN 45), end once; the gap closed" "[ \$(nbeg) = 1 ] && [ \$(nend) = 1 ] && grep -q 'GAP_MAX_MIN 45' $M/pg4.log && [ ! -e $M/lockpid ] && [ ! -e $M/hold ]"
chk "A every start's env, arm, args and start-line checks PASS (36 gates); no void / foreign / fatal / rc / swap / timeout" "[ \$(grep -cE '^(env|fenv|args|line)_(D[123]|DP[123]|DPS[123]) PASS' $O/gates.txt) = 36 ] && ! grep -qE '^(void|foreign|fatal|rc|swap|timeout)_' $O/gates.txt"
cargs_ok() { local t; for t in D1 D2 D3 DP1 DP2 DP3 DPS1 DPS2 DPS3; do grep -qF "http://127.0.0.1:8081 $O/req/$t --plan $O/plan.json --set main --label " $M/client-args-$t.txt && grep -qE -- "--label rp[0-9]+-$t --elog-base [0-9]+\$" $M/client-args-$t.txt || return 1; done; }
chk "A the client got the plan, --set main, its label and the engine-log offset on every start" "cargs_ok"
chk "A every test server got PAID_SEARCH_KIND=test and no run id (0 paid searches): 9 servers" "for f in $M/paid-env-rp*.txt; do grep -qx 'PAID_SEARCH_KIND=test' \$f && ! grep -q 'PAID_SEARCH_RUN' \$f || exit 1; done; [ \$(ls $M/paid-env-rp*.txt | wc -l) = 9 ]"
chk "A the configs: DP --pcie-frac 0.40, DPS + --suffix-draft 0, DPX + --adapt-swaps 0 and STRATA_IQ_MT_MIN=1, STRATA_DEBUG=1 everywhere, STRATA_DECODE_TIMING nowhere; the engine logs only in scratch/mock" "$PY -c \"import json,sys; c={a: json.load(open('$O/configs/'+a+'.json')) for a in ('D','DP','DPS','DPX')}; b=json.load(open('$M/gatecfg/B.json'))['args']; sys.exit(0 if c['D']['args']==b and c['DP']['args']==b+['--pcie-frac','0.40'] and c['DPS']['args']==b+['--pcie-frac','0.40','--suffix-draft','0'] and c['DPX']['args']==b+['--pcie-frac','0.40','--suffix-draft','0','--adapt-swaps','0'] and c['DPX']['env'].get('STRATA_IQ_MT_MIN')=='1' and 'STRATA_IQ_MT_MIN' not in c['DPS']['env'] and all(x['env'].get('STRATA_DEBUG')=='1' and 'STRATA_DECODE_TIMING' not in x['env'] for x in c.values()) else 1)\" && [ -s $M/logs/engine-rp-DP.log ] && [ ! -e $WS/logs/r23/repro1111/engine-rp-DP.log ]"
chk "A the lock sweep before port_gap4.sh end; the decision after it; nothing to NOTES.md / ntfy / alert (mock); the schedules INFO per start (D2 0.55 -> 0.45, DP1 fixed)" "[ \$(line_of $O/summary.txt 'lock sweep before the end') -lt \$(line_of $O/summary.txt 'port_gap4.sh end: the daily back') ] && [ \$(line_of $O/summary.txt 'port_gap4.sh end: the daily back') -lt \$(line_of $O/summary.txt '^STEP B1 D') ] && grep -q 'mock: would add to NOTES.md' $O/summary.txt && grep -q '^pcie_D2 INFO D2: slots 4585, probe 55.7 GB/s -> 0.55, think-s1#0: 0.55 -> 0.45' $O/gates.txt && grep -q '^pcie_DP1 INFO DP1: slots 4585, no probe, no share change' $O/gates.txt"
chk "A the GPU watch ran on every start (its .foreign file; nvidia-smi asked at least once a start); the predictions P1-P7 all HOLD (P2: the stored class-1 / class-2 ids)" "[ \$(cat $M/nvsmi.count) -ge 9 ] && [ \$(ls $O/foreign/*.foreign | wc -l) = 9 ] && [ \$(grep -c ': HOLDS (' $O/decision.txt) = 7 ] && grep -q 'P2 (B1) .*: HOLDS (D1 think-s1 = conf-B4' $O/decision.txt"

setup; run R MOCK_SYNTH='{}'
chk "R (review 2, Design B) D identical on 3 starts (one schedule): B1 REPEATS and B2 / B3 still run (and repeat); B4 NOT RUN (B3 REPEATS); cause 1 NOT EXERCISED ('repeated on this draw'), cause 3 NOT SEEN" "[ $RC = 0 ] && [ \"\$(order)\" = 'D1,D2,D3,DP1,DP2,DP3,DPS1,DPS2,DPS3,' ] && [[ \"\$(V 1)\" == *'): REPEATS - all 4 requests identical (ids and work) on 3 starts (D1 D2 D3)'* ]] && [[ \"\$(V 2)\" == *'): REPEATS'* ]] && [[ \"\$(V 4)\" == *'NOT RUN (B4 runs only when a B3 like pair differed (B3 REPEATS))'* ]] && [[ \"\$(V 5)\" == *'cause 1 (the per-start PCIe share) NOT EXERCISED (B1 repeated on this draw'*'cause 3 (the lookup drafter) NOT SEEN'* ]]"
setup; run S4 MOCK_SYNTH='{"sched": {"D1": [["0.55", "0.40"]], "D2": [["0.55", "0.45"]], "D3": [["0.55", "0.35"]], "D4": [["0.55", "0.40"]]}}'
chk "S4 D's 3 starts on 3 schedules: step exit 12 -> one 4th start D4 (D1's schedule) -> think-s1 REPEATS WITHIN THE SHARE, B1 DOES NOT REPEAT (SHARE-DEPENDENT); B2 REPEATS, B3 runs, B4 not" "[ \"\$(order)\" = 'D1,D2,D3,D4,DP1,DP2,DP3,DPS1,DPS2,DPS3,' ] && grep -q '^step_B1 INFO rc 12:' $O/gates.txt && grep -q 'one 4th start D4' $O/summary.txt && [[ \"\$(V 1)\" == *'DOES NOT REPEAT (SHARE-DEPENDENT)'*'think-s1 REPEATS WITHIN THE SHARE'* ]] && [[ \"\$(V 2)\" == *'): REPEATS'* ]]"
setup; run X MOCK_SYNTH='{"diff": [["D", "R1-s1"], ["DP", "R1-s1"], ["DPS", "R4-s1"]]}'
chk "X R4-s1 still differs on DPS (a like pair: step exit 14): B4 runs (DPX1-3, 'is off (the adaptive tier is off)' start lines PASS) and REPEATS; cause 3 NOT CONFIRMED; B4 'REPEATS where B3 did not ... narrow at the desk'" "[ $RC = 0 ] && grep -q '^step_B3 INFO rc 14:' $O/gates.txt && [ \"\$(order)\" = 'D1,D2,D3,DP1,DP2,DP3,DPS1,DPS2,DPS3,DPX1,DPX2,DPX3,' ] && [ \$(grep -cE '^line_DPX[123] PASS' $O/gates.txt) = 3 ] && [[ \"\$(V 4)\" == *'): REPEATS'* ]] && [[ \"\$(V 5)\" == *'cause 3 (the lookup drafter'*'NOT CONFIRMED'*'narrow at the desk'* ]]"
setup; run SL MOCK_SYNTH='{"diff": [["D", "R1-s1"], ["DP", "R1-s1"]], "slots": {"DPS2": 4580}}'
chk "SL (review 1 / 2 / 4) DPS2 got another slot count: B3 DOES NOT REPEAT (SLOT COUNT ONLY), exit 10 -> B4 NOT RUN ('no B3 like pair differed'); the slot FLAG is verdict.txt's 6th line" "[ $RC = 0 ] && grep -q '^step_B3 INFO rc 10:' $O/gates.txt && [ \"\$(order)\" = 'D1,D2,D3,DP1,DP2,DP3,DPS1,DPS2,DPS3,' ] && [[ \"\$(V 3)\" == *'DOES NOT REPEAT (SLOT COUNT ONLY)'* ]] && [[ \"\$(V 4)\" == *'NOT RUN (B4 runs only when a B3 like pair differed (B3 does not repeat, but no B3 like pair differed))'* ]] && [[ \"\$(V 6)\" == 'FLAG B3: the expert-cache slot counts differ between its starts (DPS1 4585, DPS2 4580'* ]]"
setup; run N3 MOCK_SYNTH="$DIFFD" MOCK_FOREIGN_AT='-DPS2$'
chk "N3 (review 2) a foreign GPU user during DPS2, DPS1 = DPS3: B3 NOT DECIDED (exit 11) -> B4 NOT RUN ('B3 not decided')" "[ $RC = 0 ] && grep -q '^step_B3 INFO rc 11:' $O/gates.txt && ! grep -q 'server rp[0-9]*-DPX1 ' $O/summary.txt && [[ \"\$(V 4)\" == *'NOT RUN (B4 runs only when a B3 like pair differed (B3 not decided))'* ]]"
setup; run LF MOCK_SYNTH="$DIFFD" MOCK_SHARELINE_AT='-DP[12]$'
chk "LF a share line on DP1 and DP2 (the share was not fixed): line_DP1 / line_DP2 FAIL, FLAGs; step exit 13 -> no further step (B3 / B4 NOT RUN, named)" "[ $RC = 0 ] && grep -q '^line_DP1 FAIL .*PCIe share' $O/gates.txt && grep -q '^line_DP2 FAIL' $O/gates.txt && grep -q '^step_B2 INFO rc 13:' $O/gates.txt && [ \"\$(order)\" = 'D1,D2,D3,DP1,DP2,DP3,' ] && [[ \"\$(V 3)\" == *'NOT RUN (the gap stopped after B2: 2 or more of its starts failed their evidence checks'* ]] && grep -q '^FLAG start DP1 left out (its evidence FAILED: line_DP1' $O/decision.txt"
setup; run BA MOCK_SYNTH="$DIFFD" MOCK_BADARGS_AT='-DP2$'
chk "BA DP2's engine argv lacks the step's --pcie-frac 0.40: args_DP2 FAIL, its client never ran (rc_DP2), a FLAG; B2 NOT DECIDED (DP 2 of 3)" "grep -q '^args_DP2 FAIL ARGS FAILED (DP)' $O/gates.txt && grep -q '^rc_DP2 FAIL' $O/gates.txt && [ ! -e $M/client-args-DP2.txt ] && grep -q '^FLAG start DP2 left out' $O/decision.txt && [[ \"\$(V 2)\" == *'NOT DECIDED - DP 2 of 3 clean starts'* ]]"
setup; run VO MOCK_FOREIGN_AT='-D2$'
chk "VO a foreign GPU user during D2: foreign_D2 FAIL, D2 left out -> B1 NOT DECIDED ('D 2 of 3'), the next step runs" "grep -q '^foreign_D2 FAIL seen during D2' $O/gates.txt && grep -q '(info) start D2 left out (foreign_D2)' $O/decision.txt && [[ \"\$(V 1)\" == *'NOT DECIDED - D 2 of 3 clean starts'* ]] && grep -q 'server rp[0-9]*-DP1 ' $O/summary.txt"
setup; run SW MOCK_SWAP_AT='-D3$'
chk "SW (the swap rule) an engine with VmSwap 2048 kB during D3: swap_D3 FAIL with the peak, D3 left out" "grep -q '^swap_D3 FAIL VmSwap > 0 during D3: peak 2048 kB' $O/gates.txt && grep -q '(info) start D3 left out (swap_D3)' $O/decision.txt"
setup; run FT MOCK_FATAL_AT='-D1$'
chk "FT an engine restart line on D1's start: fatal_D1 FAIL, a FLAG naming it, D1 left out" "grep -q '^fatal_D1 FAIL' $O/gates.txt && grep -q '^FLAG start D1 left out (its evidence FAILED: fatal_D1' $O/decision.txt"
setup; run BS MOCK_BADSHA_AT='-D2$'
chk "BS D2's engine is not the daily's binary (armenv): fenv_D2 FAIL, its client never ran (rc_D2), a FLAG" "grep -q '^fenv_D2 FAIL ARM ENV FAILED (B)' $O/gates.txt && grep -q '^rc_D2 FAIL' $O/gates.txt && [ ! -e $M/client-args-D2.txt ] && grep -q '^FLAG start D2 left out' $O/decision.txt"
setup; run LV MOCK_LEFTOVER_AT='-D3$'
chk "LV D3 left its server behind: void_D3 FAIL, left out" "grep -q '^void_D3 FAIL the run left' $O/gates.txt && grep -q '(info) start D3 left out (void_D3)' $O/decision.txt"
setup; run RC MOCK_CLIENT_RC_AT='-D2$'
chk "RC the client ended rc 1 on D2: rc_D2 FAIL, left out" "grep -q '^rc_D2 FAIL the client chain ended rc 1' $O/gates.txt && grep -q '(info) start D2 left out (rc_D2)' $O/decision.txt"
setup; run NS MOCK_FAIL_AT='-D2$'
chk "NS D2's server never served: no line_D2 gate, rc_D2 FAIL (no rc line), left out" "! grep -q '^line_D2' $O/gates.txt && grep -q '^rc_D2 FAIL the client chain wrote no rc line' $O/gates.txt"
setup; run TO MOCK_LIMIT_S=6 MOCK_SLEEP_AT='-D2$' MOCK_SLEEP_S=20
chk "TO D2's run passes its limit (6 s in the mock): its tree stopped, timeout_D2 FAIL, the gap went on (D3 ran), exit 0" "[ $RC = 0 ] && grep -q '^timeout_D2 FAIL .*ran past its limit of 6 s' $O/gates.txt && grep -q 'server rp[0-9]*-D3 ' $O/summary.txt"
setup; run DL RP_MAX_MIN=0
chk "DL a 0-min deadline: the gap opens and closes, no start, every step NOT RUN (the deadline), end once" "[ $RC = 0 ] && [ \$(nbeg) = 1 ] && [ \$(nend) = 1 ] && ! grep -q 'server rp' $O/summary.txt && [[ \"\$(V 1)\" == *'NOT RUN (the deadline'* ]] && [[ \"\$(V 4)\" == *'NOT RUN (the deadline'* ]]"

setup; $P -I -c "import json; p='$M/gatecfg/B.json'; c=json.load(open(p)); c['env']['STRATA_X_MOCK']='1'; json.dump(c, open(p,'w'))"; run R1
chk "R1 the gate's B.json is not the daily's test form now: a hard refusal (exit 6), no begin" "[ $RC = 6 ] && [ \$(nbeg) = 0 ] && grep -q 'the repro configs do not check out' $O/result.txt && grep -q 'would alert: repro gap not started' $O/summary.txt"
setup; sleep 600 > /dev/null 2>&1 < /dev/null & SP=$!; echo $SP > $M/lockpid; run J; kill $SP 2> /dev/null; rm -f $M/lockpid
chk "J another gap holds the lock: exit 1 (busy), no begin" "[ $RC = 1 ] && [ \$(nbeg) = 0 ] && grep -q 'another gap holds the test lock' $O/result.txt"
setup; echo "phase 4 gap: another gap's work (since now)" > $M/hold; run HF
chk "HF the research queue held by someone else: busy, no begin" "[ $RC = 1 ] && [ \$(nbeg) = 0 ] && grep -q 'research queue is held by someone else' $O/result.txt"
setup; mkdir -p $O; echo keep > $O/marker; bash -c 'exec -a gap-repro1111-fake sleep 600' > /dev/null 2>&1 < /dev/null & FP=$!; sleep 0.3; echo $FP > $M/driver.pid
run I; kill $FP 2> /dev/null
chk "I a second instance exits 9 and touches nothing" "[ $RC = 9 ] && [ -s $M/out-I/marker ] && [ \"\$(cat $M/driver.pid)\" = $FP ] && [ \$(nbeg) = 0 ] && grep -q 'another gap-repro1111.sh (pid $FP) is running' $M/I.out"
rm -f $M/driver.pid

FIND='{"repos": {"unsloth/Qwen4-Flash-GGUF": {"kind": "Flash", "access": {"private": false, "gated": false}, "weights": {"a.gguf": 1}}}}'
setup; echo "$FIND" > $M/state.json; run H
chk "H the priority hold before the gap: exit 8, no begin" "[ $RC = 8 ] && [ \$(nbeg) = 0 ] && grep -q '^HELD by the priority rule' $O/result.txt"
setup; echo "$FIND" > $M/state.json; echo "2026-11-14: Karl: the Qwen4 day-one work is done" > $M/repro1111-priority-done; run O_
chk "O the dated override: the gap runs, named in the summary and the decision" "[ $RC = 0 ] && grep -q 'THE PRIORITY HOLD IS OVERRIDDEN' $O/summary.txt && grep -q '(info) priority_override' $O/decision.txt && [[ \"\$(V 1)\" == *'): REPEATS'* ]]"
setup; run H2 MOCK_PRIO_AT='-D2$' MOCK_SYNTH="$DIFFD"
chk "H2 a find during D2: exit 8, no later start (skip_D3), the gap ended cleanly, the stop a FLAG, B1 decided on what ran (D1 D2), B2-B4 NOT RUN (the priority rule)" "[ $RC = 8 ] && [ \$(nbeg) = 1 ] && [ \$(nend) = 1 ] && ! grep -q 'server rp[0-9]*-D3 ' $O/summary.txt && grep -q '^FLAG the priority rule stopped the gap' $O/decision.txt && [[ \"\$(V 2)\" == *'NOT RUN (the priority rule stopped the gap)'* ]] && grep -q '^STOPPED by the priority rule' $O/result.txt"

setup; run KE MOCK_KERR_AT='-D2$'
chk "KE a kernel error during D2: the engine killed at once, exit 3, no later start, the daily back, the marker kept, every step that ran NOT DECIDED (stopped)" "[ $RC = 3 ] && ! alive $M/kerr-engine.pid && [ -e $M/out-KE/kerr.seen ] && ! grep -q 'server rp[0-9]*-D3 ' $O/summary.txt && [ \$(nend) = 1 ] && [ -s $M/kernel_error ] && grep -q '^KERNEL ERROR during the gap - stopped at once, the daily back on 8080 (it answers now); kwatch not cleared' $O/result.txt && [[ \"\$(V 1)\" == *'NOT DECIDED - stopped: a kernel error'* ]]"
setup; run KA MOCK_KFAIL_AT=rp-after
chk "KA the kernel check after the daily came back fails: end once, the decision written, exit 3, B1 NOT DECIDED (stopped)" "[ $RC = 3 ] && [ \$(nend) = 1 ] && grep -q '^KERNEL ERROR after the gap.*the daily back on 8080 (it answers now)' $O/result.txt && [[ \"\$(V 1)\" == *'NOT DECIDED - stopped: a kernel error'* ]]"
setup; run KAE MOCK_KERR_END=1 MOCK_8080_DOWN=1
chk "KAE kwatch's marker during port_gap4.sh end and 8080 not answering: kcheck_after FAIL, exit 3, the result says 8080 may be down" "[ $RC = 3 ] && grep -q \"^kcheck_after FAIL kwatch's marker appeared during port_gap4.sh end\" $O/gates.txt && grep -q '8080 may be down (kwatch stops every engine on a kernel error): check 8080' $O/result.txt && ! grep -q 'the daily back' $O/result.txt"
setup; bgrun T3 $O/summary.txt '\(mock\) after_gap sleeps' MOCK_AFTER_SLEEP=3
chk "T3 a signal during the CPU checks after port_gap4.sh end: exit 7, 'the gap had already closed', end once" "[ $RC = 7 ] && grep -q '^INTERRUPTED: the gap had already closed (port_gap4.sh end had run' $O/result.txt && [ \$(nend) = 1 ]"
setup; run N MOCK_ENGINES_LEFT=1
chk "N engines left after 8080 stopped: exit 5, the gap closed, nothing measured" "[ $RC = 5 ] && [ \$(nbeg) = 1 ] && [ \$(nend) = 1 ] && grep -q '^not run: engines still running after 8080 stopped' $O/result.txt && ! grep -q 'server rp' $O/summary.txt"
setup; run K2 MOCK_END_FAIL=1
chk "K2 port_gap4.sh end fails: exit 4, an alert, the decision written" "[ $RC = 4 ] && grep -q '^port_gap4.sh end FAILED' $O/result.txt && [ -s $O/decision.txt ] && grep -q 'would alert: repro gap: 8080 not back' $O/summary.txt"
setup; bgrun T $O/summary.txt 'server rp[0-9]+-D1 ' MOCK_SLEEP_AT='-D1$' MOCK_SLEEP_S=4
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
  env RPS_DRIVER=$ST/drv.sh RPS_UNITS="rp-mock-no-such-unit rp-mock-no-such-unit2" RPS_LOCKPID=$M/lockpid RPS_LOG=$ST/starter.log \
      RPS_COPIES=$ST/copies RPS_RESULT=$ST/result.txt RPS_POLL_S=1 RPS_RETRY_S=1 RPS_SETTLE_S=0 RPS_NOTIFY=$ST/notify.sh \
      "$@" timeout 120 bash $RD/repro-start.sh > $ST/$n.out 2>&1; RC=$?
  cp $ST/starter.log $ST/$n.log 2> /dev/null
  echo "--- starter $n: rc $RC"
}
C=$WS/work/r23/confirm-0213
ready() { echo "reviewed by mock: sha256 $(sha $ST/drv.sh), rules $(sha $RD/repro_rules.py), mkcfg $(sha $RD/make_configs_repro.py), client $(sha $C/confirm_client.py), crules $(sha $C/confirm0213_rules.py), c2 $(sha $WS/work/r23/switch-gap/c2_client.py), switch $(sha $WS/work/r23/switch-gap/switch_rules.py), ru $(sha $WS/work/r23/port0211_rules.py), g17 $(sha $WS/work/r22/g17_rules.py), afr $(sha $WS/work/r23/afetch-gap/afetch_rules.py), starter $(sha $RD/repro-start.sh)" > $ST/drv.sh.ready; }
setup; rm -f $ST/drv.sh.ready; srun S1 busy1
chk "S1 no .ready -> exit 6, an alert, no try" "[ $RC = 6 ] && grep -q 'repro gap not started' $ST/notify.log && [ ! -e $ST/count ]"
setup; ready; sed -i 's/, client [0-9a-f]*//' $ST/drv.sh.ready; srun S1b busy1
chk "S1b a .ready without the client's sha -> exit 6, no try" "[ $RC = 6 ] && [ ! -e $ST/count ]"
setup; ready; sed -i 's/, crules [0-9a-f]*//' $ST/drv.sh.ready; srun S1c busy1
chk "S1c a .ready without confirm0213_rules.py's sha -> exit 6, no try" "[ $RC = 6 ] && [ ! -e $ST/count ]"
setup; ready; sed -i 's/, starter [0-9a-f]*//' $ST/drv.sh.ready; srun S1d busy1
chk "S1d a .ready without the starter's own sha -> exit 6, no try" "[ $RC = 6 ] && [ ! -e $ST/count ]"
setup; ready; sleep 600 > /dev/null 2>&1 < /dev/null & SP=$!; echo $SP > $M/lockpid; ( sleep 3; kill $SP; rm -f $M/lockpid ) & srun S2 busy1
chk "S2 waited for the open gap to close, busy once, then done: 2 tries, exit 0, 2 snapshots" "[ $RC = 0 ] && [ \$(cat $ST/count) = 2 ] && grep -q 'a gap open: yes' $ST/S2.log && [ \$(ls $ST/copies | wc -l) = 2 ]"
setup; ready; srun S3 hold
chk "S3 the priority hold is final: 1 try, exit 8" "[ $RC = 8 ] && [ \$(cat $ST/count) = 1 ] && grep -q 'priority rule (final' $ST/S3.log"
setup; ready; srun S4 busy RPS_RETRY_FOR_S=4
chk "S4 busy past the retry window: exit 1, an alert, more than 1 try" "[ $RC = 1 ] && [ \$(cat $ST/count) -ge 2 ] && grep -q 'stayed busy' $ST/notify.log"
setup; ready; srun S5 noresult
chk "S5 the driver ended without a result line: exit 3, an alert, no retry" "[ $RC = 3 ] && [ \$(cat $ST/count) = 1 ] && grep -q 'without a result' $ST/notify.log"
setup; ready; srun S7 engines
chk "S7 engines left after 8080 stopped (exit 5): an alert, no retry" "[ $RC = 5 ] && [ \$(cat $ST/count) = 1 ] && grep -q 'repro gap not run' $ST/notify.log"
setup; ready; srun S8 other
chk "S8 another driver instance (exit 9): an alert, no retry" "[ $RC = 9 ] && [ \$(cat $ST/count) = 1 ] && grep -q 'another repro driver is running' $ST/notify.log"
setup; ready; srun S9 busy1 RPS_TEST_CORRUPT_SNAPSHOT=1
chk "S9 a snapshot that is not the reviewed file: exit 6, no try" "[ $RC = 6 ] && [ ! -e $ST/count ] && grep -q 'snapshot is not the reviewed file' $ST/notify.log"
setup; ready; echo "edited" >> $ST/drv.sh; srun S6 busy1
chk "S6 a driver edited after its review -> exit 6, no try" "[ $RC = 6 ] && [ ! -e $ST/count ]"
setup

echo "--- A verdict.txt (cut)"; cut -c1-300 $M/out-A/verdict.txt
echo "--- A result.txt"; cut -c1-300 $M/out-A/result.txt
echo "gap-mock-test: $NCHK checks, $([ $F = 0 ] && echo 'ALL CHECKS PASSED' || echo 'FAILED')"
exit $F
