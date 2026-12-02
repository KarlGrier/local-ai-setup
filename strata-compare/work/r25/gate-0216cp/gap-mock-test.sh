#!/bin/bash
# gap-mock-test.sh - runs gap-gate0216cp.sh --mock against stubs under work/r25/gate-0216cp/scratch/mock, and the starter
# gate-start.sh against a stub driver, and checks their outputs (the fixtures gate's work/r25/gate-0216fx/gap-mock-test.sh, copied,
# then changed for the coupling gap). Every tool the driver calls is a stub there (with_server.sh, kcheck.sh, srv.sh, stopmon.sh,
# port_gap4.sh - it runs PG_MAY_START as the real one does -, nvidia-smi, ntfy, confirm_client.py); THE STORED SOURCES and THE
# ENGINE'S RECORDS come from the fixtures gate's fwfx.py toy engine (gate0216cp_rules.py synth_stored: a synthetic RECL, its FX /
# FXalt / changes, coupled stored references and their pins; a replay's rows are COUPLED - a row's output depends on the window's
# later rows - while one of the true sources MOCK_SOURCE is not removed by the arm's switch set; MOCK_MOVES: the switches that move
# bits), with the start lines an engine-r25p0216rr start prints. The rules run for real: gate0216cp_rules.py (sources on the
# synthetic set, configs from the real s2 config - read only -, pins, window on a mock clock and state file, envchk on the stub's
# fake /proc reading, lines, samework, twins, decide), fwfx.py (validate, fault, fidelity, rows), afetch_rules.py priority (on a mock
# state file). Fake engines are copies of sleep named gcpmock-eng (never strata*), stopped by the test. Nothing outside
# scratch/mock is written. Exit 0 = every check passed.
set -u -o pipefail
WS=/home/USER/ai-speed-testing/strata-compare; GD=$WS/work/r25/gate-0216cp; FXD=$WS/work/r25/gate-0216fx; M=$GD/scratch/mock
STAMP=$GD/scratch/mock-start.stamp; mkdir -p $GD/scratch; touch $STAMP
P=$WS/.venv/bin/python; PY="$P -I -B"
S2REAL=$WS/results/r25/port0216/r25-port0216-s2.json
rm -rf $M; mkdir -p $M/bin $M/lib $M/kr $M/clients $M/logs $M/slogs $M/starter
# ---------------------------------------------------------------- the stubs
cat > $M/bin/mockeng.py <<'EOF'
# mockeng.py CFG LABEL (gap-mock-test.sh only): what an engine-r25p0216rr replay start leaves behind - its start lines in the
# config's log, the fake /proc reading for envchk, and its window record (fwfx.py's toy engine). MOCK_SOURCE (default mt; a comma
# list of mt / old / att / dec / other, or none): the true coupling sources - the rows are coupled while one of them is not
# removed by the ENGINE's switches (other: never). MOCK_MOVES (default mt,att): the switches that change the arithmetic - their
# arm's X hashes are rehashed (rows equal in two arms stay equal). Knobs naming arms: MOCK_NONDET_ARM, MOCK_NOX_ARM, MOCK_K7_ARM,
# MOCK_PROBE_AT, MOCK_MISMATCH_AT, MOCK_ENVDROP_AT (the arm's own switches missing in the engine), MOCK_SLOTS_AT, MOCK_LEAK_ARMS
# (the toy engine's rollback leak: the state advances by every row)
import hashlib, importlib.util, json, os, sys
from pathlib import Path
def load(n, p):
    s = importlib.util.spec_from_file_location(n, p); m = importlib.util.module_from_spec(s); s.loader.exec_module(m); return m
F = load("fwfx_mock", "/home/USER/ai-speed-testing/strata-compare/work/r25/gate-0216fx/fwfx.py")
RU = load("rules_mock", "/home/USER/ai-speed-testing/strata-compare/work/r25/gate-0216cp/gate0216cp_rules.py")
cfg_path, lab = sys.argv[1], sys.argv[2]
M = Path(__file__).resolve().parents[1]
E = os.environ
cfg = json.loads(Path(cfg_path).read_text())
env = dict(cfg["env"])
tag = Path(env["STRATA_WINDOW_RECORD"]).stem
arms = lambda k: tag in [x for x in E.get(k, "").split(",") if x]   # noqa: E731
penv = dict(env)
sw = RU.ARM[tag][1]
if arms("MOCK_ENVDROP_AT") and sw:
    for k in RU.SW[sw]:
        env.pop(k, None)
(M / "engine-env.json").write_text(json.dumps({"procs": [{"pid": 4242, "env": env, "argv": [cfg["exe"], "--serve"] + RU.served_args(cfg),
    "sha12": E.get("MOCK_R_SHA", "abcdefabcdef"), "parent_env": penv,
    "parent_argv": ["python", cfg["server"], "--engine", "strata", "--config", os.path.abspath(cfg_path)]}]}))
rec, src = env["STRATA_WINDOW_RECORD"], env["STRATA_WINDOW_REPLAY"]
Path(rec).parent.mkdir(parents=True, exist_ok=True)
on = lambda s: all(env.get(k) == v for k, v in RU.SW[s].items())   # noqa: E731
srcs = [x for x in E.get("MOCK_SOURCE", "mt").split(",") if x and x != "none"]
coupled = any(s == "other" or not on(s) for s in srcs)
F.synth_replay(src, rec, coupling=coupled, nondet=arms("MOCK_NONDET_ARM"), drop_x=arms("MOCK_NOX_ARM"), k=7 if arms("MOCK_K7_ARM") else 8,
               leak=arms("MOCK_LEAK_ARMS"))
salt = ",".join(s for s in [x for x in E.get("MOCK_MOVES", "mt,att").split(",") if x] if on(s))
if salt:
    t = [(" ".join(x.split()[:4] + [hashlib.sha256((salt + x.split()[4]).encode()).hexdigest()[:16]]) if x.startswith("X ") else x)
         for x in Path(rec).read_text().splitlines()]
    Path(rec).write_text("\n".join(t) + "\n")
nreq = sum(1 for x in Path(rec).read_text().splitlines() if x.startswith("R "))
nw = sum(1 for x in Path(src).read_text().splitlines() if x.startswith("W "))
sl = "3237" if arms("MOCK_SLOTS_AT") else "3238"
with open(cfg["log"], "a") as f:
    f.write(f"[strata] 2026-11-20 09:00:00 engine started: {' '.join([cfg['exe'], '--serve'] + RU.served_args(cfg))}\n")
    f.write("strata mtp: EXACT speculative sampling on (STRATA_SPEC_EXACT): sampled requests draft from q (mock)\n")
    f.write(f"strata generate: expert cache {sl} slots, 6.20 GiB of VRAM; policy is\nstrata generate: CUDA1: 3300 additional experts, 6.21 GiB\n")
    f.write(f"strata serve: STRATA_WINDOW_REPLAY {src}: {nreq} requests, {nw} windows, replayed in order (each GEN must carry the next recorded prompt); no sampling; the drafter is skipped\n")
    f.write(f"strata serve: STRATA_WINDOW_RECORD {rec}: every decode window is written (rows, accepted count, bonus) with each row's top head logits (STRATA_WINDOW_RECORD_LOGITS)\n")
    if arms("MOCK_PROBE_AT"):
        f.write("strata generate: PCIe probe: 57.8 GB/s host->device (best of 57.8) -> pcie_frac 0.55 (mock)\n")
    for i in range(nreq):
        f.write(f"strata serve: STRATA_WINDOW_REPLAY: request {i} replayed recorded request {i}: 14 windows, 60 tokens (length)\n")
    if arms("MOCK_MISMATCH_AT"):
        f.write("strata serve: STRATA_WINDOW_REPLAY: request 2 (recorded 2) MISMATCH - not a faithful replay: 13 of 14 recorded windows (mock)\n")
print(f"mock engine {tag}: {nreq} request(s) replaying {src} into {rec} (coupled {coupled}, salt '{salt}')")
EOF
cat > $M/clients/confirm_client.py <<'EOF'
# mock confirm_client.py URL OUTDIR --plan P --set fallback --label L --elog-base N: the fallback set's 3 records, their ids the
# committed sequence of the record the mock engine wrote (as a replay hands out exactly its record's tokens); MOCK_CLIENT_FAIL_AT
import importlib.util, json, os, sys
from pathlib import Path
s = importlib.util.spec_from_file_location("fwfx_mock", "/home/USER/ai-speed-testing/strata-compare/work/r25/gate-0216fx/fwfx.py")
F = importlib.util.module_from_spec(s); s.loader.exec_module(F)
M = Path(__file__).resolve().parents[1]
out = Path(sys.argv[2]); tag = out.name
out.mkdir(parents=True, exist_ok=True)
if os.environ.get("MOCK_CLIENT_FAIL_AT") == tag:
    print("R4-s1: no raw-ids line (mock)"); sys.exit(1)
env = json.loads((M / "engine-env.json").read_text())["procs"][0]["env"]
rec = F.read_record(env["STRATA_WINDOW_RECORD"])
names = ["R1-s1", "R4-s1", "R4-s2"]
with open(out / "rec.jsonl", "w") as f:
    for n, r in zip(names, rec["reqs"]):
        ids = [t for w in r["W"] for t in w["commit"]]
        f.write(json.dumps({"name": n, "ids": ids, "prompt_tokens": r["n"], "finish": "length"}) + "\n")
(out / "engine.out").write_text("(mock)\n")
print(f"done: 3 of 3 requests (fallback) (mock)")
EOF
cat > $M/lib/with_server.sh <<'EOF'
#!/bin/bash
# mock with_server.sh LABEL CFG -- CMD: the mock engine (start lines, the fake /proc env, its record), the server log, then CMD
M=$(dirname $(dirname $(readlink -f $0))); P=/home/USER/ai-speed-testing/strata-compare/.venv/bin/python
L=$1 CFG=$2; shift 3
ELOG=$($P -I -c "import json, sys; print(json.load(open(sys.argv[1]))['log'])" $CFG)
mkdir -p $(dirname $ELOG); touch $ELOG
export SLOG=$M/slogs/server_${L}_mock.log
env | grep '^PAID_SEARCH' | sort > $M/paid-env-$L.txt   # (what the test server would inherit)
echo "# mock server log $L ($CFG)" > $SLOG
echo "=== mock $L start ($CFG)"
[ -n "${MOCK_FAIL_AT:-}" ] && [[ $L == *"$MOCK_FAIL_AT" ]] && { echo "server exited (mock)"; exit 1; }
fake() { $M/engines/engine-r25p0216rr/gcpmock-eng 600 > /dev/null 2>&1 < /dev/null & echo $! >> $M/fake.pids; echo $!; }   # a fake engine (never named strata*)
$P -I -B $M/bin/mockeng.py $CFG $L
echo "server ready (mock: guard pid 1, server pid 2) load_time_s 1.0"
[ -n "${MOCK_SLEEP_AT:-}" ] && [[ $L == *"$MOCK_SLEEP_AT" ]] && sleep ${MOCK_SLEEP_S:-4}
if [ -n "${MOCK_SWAP_AT:-}" ] && [[ $L == *"$MOCK_SWAP_AT" ]]; then   # an engine of the gap with VmSwap 2048 kB for 1.5 s
  fp=$(fake); echo 2048 > $M/vmswap.kB; sleep 1.5; rm -f $M/vmswap.kB; kill $fp 2> /dev/null; wait $fp 2> /dev/null
fi
if [ -n "${MOCK_KERR_AT:-}" ] && [[ $L == *"$MOCK_KERR_AT" ]]; then   # a kernel error during the run: kwatch's marker, an engine to kill
  fake > $M/kerr-engine.pid; echo "Xid 79 (mock): GPU has fallen off the bus" > $M/kernel_error; sleep 1.5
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
cat > $M/kr/port_gap4.sh <<'EOF'
#!/bin/bash
# mock port_gap4.sh begin WHAT | end: PG_MAY_START right before the lock (its "no" = exit 75, no lock), a lock holder (sleep), the hold
M=$(dirname $(dirname $(readlink -f $0)))
case $1 in
  begin) echo "begin $2" >> $M/pg4.log
         if [ -n "${PG_MAY_START:-}" ]; then
           [ -n "${MOCK_BEGIN_NOW:-}" ] && export GCP_NOW="$MOCK_BEGIN_NOW" WORKWIN_NOW="$MOCK_BEGIN_NOW"
           bash -c "$PG_MAY_START" > /dev/null 2>&1 || { echo "mock port_gap4: PG_MAY_START said no - not opened"; exit 75; }
         fi
         echo "phase 4 gap: $2 (since mock)" > $M/hold
         sleep 600 > /dev/null 2>&1 < /dev/null & echo $! > $M/lockpid; echo "mock port_gap4: gap open";;
  end) echo "end" >> $M/pg4.log
       [ "${MOCK_END_FAIL:-0}" = 1 ] && { echo "mock port_gap4: the daily did not start"; exit 1; }
       kill $(cat $M/lockpid) 2> /dev/null; rm -f $M/lockpid $M/hold; echo "mock port_gap4: served build back";;
esac
EOF
cat > $M/bin/nvidia-smi <<'EOF'
#!/bin/bash
M=$(dirname $(dirname $(readlink -f $0))); n=$(( $(cat $M/nvsmi.count 2> /dev/null || echo 0) + 1 )); echo $n > $M/nvsmi.count
exit 0
EOF
chmod +x $M/lib/*.sh $M/kr/*.sh $M/bin/nvidia-smi
mkdir -p $M/engines/engine-r25p0216rr; cp /bin/sleep $M/engines/engine-r25p0216rr/gcpmock-eng
echo '{"plan": "confirm0213 (mock)", "main": [], "fallback": ["R1-s1", "R4-s1", "R4-s2"], "requests": []}' > $M/reqplan.json
# the synthetic stored set (the toy engine; its pins) and a copy with one byte changed (the SB case)
$PY -c "import importlib.util as u; s = u.spec_from_file_location('r', '$GD/gate0216cp_rules.py'); m = u.module_from_spec(s); s.loader.exec_module(m); m.synth_stored('$M/stored')"
cp -r $M/stored $M/stored-bad; echo "# changed after its pin (mock)" >> $M/stored-bad/fw/FXalt.wrec
# (a bad stage-2 config: the fork back on - the PIN / CONFIG FAIL case)
$P -I -B -c "import json, sys; c = json.load(open(sys.argv[1])); c['env']['STRATA_GR_FORK'] = '1'; json.dump(c, open(sys.argv[2], 'w'), indent=2)" $S2REAL $M/s2-forkon.json
NEXTL=$($P -I -B -c "import importlib.util as u; s = u.spec_from_file_location('r', '$GD/gate0216cp_rules.py'); m = u.module_from_spec(s); s.loader.exec_module(m); print(m.NEXT_LINE)")
CLEAR='{"repos": {"Qwen/Qwen4-Flash": {"kind": "Flash", "access": {"private": false, "gated": "manual"}, "weights": {"model-00001.safetensors": 1}}}, "polls": 3, "last_poll": "mock"}'
ORDER='FX0,FXmt,FXaltmt,FXall,FXaltall,FXold,FXaltold,FXatt,FXaltatt,FXdec,FXaltdec,FXallrep,'
ALLA="FX0 FXmt FXaltmt FXall FXaltall FXold FXaltold FXatt FXaltatt FXdec FXaltdec FXallrep"

# ---------------------------------------------------------------- the driver scenarios
F=0; NCHK=0
chk() { NCHK=$((NCHK + 1)); if eval "$2"; then echo "  ok   $1"; else echo "  FAIL $1"; F=1; fi; }
O=$M/out
setup() {   # a clean mock state (the watch state CLEAR, no gap open, no hold, no hooks left)
  [ -s $M/lockpid ] && kill $(cat $M/lockpid) 2> /dev/null
  for fp in $(cat $M/fake.pids 2> /dev/null); do kill $fp 2> /dev/null; done
  rm -f $M/pg4.log $M/lockpid $M/hold $M/engine-env.json $M/leftover $M/nvsmi.count $M/wdg.log $M/gate0216cp-priority-done $M/driver.pid
  rm -f $M/fake.pids $M/*-engine.pid $M/kernel_error $M/vmswap.kB $M/memav.GB $M/paid-env-*.txt $M/vmstat $M/swapused.MB
  rm -rf $M/logs $M/slogs $M/rb-cache $O; mkdir -p $M/logs $M/slogs
  echo "$CLEAR" > $M/state.json; echo '[]' > $M/ww.json
}
run() {   # run NAME [VAR=VALUE ...]: the driver in mock mode -> $M/NAME.out, rc in RC
  local n=$1; shift
  env "$@" timeout 900 bash $GD/gap-gate0216cp.sh --mock > $M/$n.out 2>&1; RC=$?
  rm -rf $M/out-$n; cp -r $O $M/out-$n 2> /dev/null
  echo "--- scenario $n: driver rc $RC"
}
bgrun() {   # bgrun NAME WAITFILE PATTERN [VAR=VALUE ...]: the driver in the background; TERM once PATTERN shows in WAITFILE
  local n=$1 wf=$2 pat=$3 i; shift 3
  env "$@" bash $GD/gap-gate0216cp.sh --mock > $M/$n.out 2>&1 & local dp=$!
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
nsrv() { grep -cE 'server gcp[0-9]+-' $O/summary.txt 2> /dev/null; }
DRV=$GD/gap-gate0216cp.sh
PYS="$GD/gate0216cp_rules.py"

# U: an unknown argument runs nothing - the check itself and its place (the first command); the shell rules
sed -n '1,/^case \${1:-} in/p' $DRV > $M/argcheck.sh; echo 'echo PAST-THE-CHECK' >> $M/argcheck.sh
chk "U --bogus: exit 2, nothing after the check" "bash $M/argcheck.sh --bogus > $M/U.out 2>&1; [ \$? = 2 ] && ! grep -q PAST $M/U.out && grep -q 'nothing run' $M/U.out"
chk "U the check is the driver's first command (only set / exec / WS= before it)" "[ -z \"\$(sed -n '1,/^case \${1:-} in/p' $DRV | grep -vE '^#|^\$|^set -u -o pipefail\$|^exec 8>&- 9>&-|^WS=|^case ')\" ]"
chk "U no cd command in the shell scripts (driver, starter, this test), no os.chdir in the rules, no /tmp path in any" "! grep -nE '(^[[:space:]]*|[;&|(][[:space:]]*)cd [\$/A-Za-z~]' $DRV $GD/gate-start.sh $GD/gap-mock-test.sh && ! grep -n 'os.chdir' $PYS && ! grep -nE '[ =\"]/tmp/' $DRV $PYS $GD/gate-start.sh"
chk "U every alert is a critical 'Strata gaps' notify-send; no pgrep -f / pkill in the driver or starter; every background child of the driver closes fd 8 / 9" "! grep -nE 'notify-send' $DRV $GD/gate-start.sh | grep -v -- '-a \"Strata gaps\" -u critical' | grep -v 'NOTIFY:-notify-send' && ! grep -nE 'pgrep -f|pkill' $DRV $GD/gate-start.sh && [ -z \"\$(grep -nE '[^&]& (WGP|KGP|RWP|JP|WDG)=' $DRV | grep -v '8>&- 9>&-')\" ] && grep -q '^exec 8>&- 9>&-' $DRV && grep -q '^exec 8>&- 9>&-' $GD/gate-start.sh"
cat > $M/bin/wincheck.py <<'EOF2'
# wincheck.py: gate0216cp_rules.py's window rule IS gate 2B's window_ok (called through its rules file, its result passed on)
import datetime as dt, importlib.util, inspect, sys
def load(n, p):
    s = importlib.util.spec_from_file_location(n, p); m = importlib.util.module_from_spec(s); s.loader.exec_module(m); return m
a = load("cp_rules", sys.argv[1]); b = load("s2b_rules", sys.argv[2])
src = inspect.getsource(a.window_ok)
env = {"WORKWIN_STATE": sys.argv[3]}
same = all(a.window_ok(m, t, env) == b.window_ok(m, t, env) for m, t in ((53, dt.datetime(2026, 11, 18, 9, 0)), (53, dt.datetime(2026, 11, 18, 17, 30)), (30, dt.datetime(2026, 11, 21, 10, 0))))
sys.exit(0 if 'mod("s2b").window_ok(' in src and same and "KARL_NIGHT_1119" in inspect.getsource(b.window_ok) else 1)
EOF2
chk "U the window rule: gate0216cp_rules.py window_ok calls gate 2B's window_ok (its rules file) and answers as it does (weekday 09:00, 17:30, Saturday)" "$PY $M/bin/wincheck.py $GD/gate0216cp_rules.py $WS/work/r25/gate-0216s2b/gate0216s2b_rules.py $M/ww-none.json"

setup; sleep 0 & wait $!; echo $! > $M/driver.pid   # (a stale pid file: a dead pid)
run A MOCK_SELFTEST=1
chk "A exit 0, result DONE, a stale pid file taken over and gone at the exit" "[ $RC = 0 ] && grep -q '^DONE (the coupling gap, a diagnostic; nothing switched' $O/result.txt && [ ! -e $M/driver.pid ]"
chk "A verdict line 1 COUPLING ISOLATED: mt (the CPU pool's group-size rule, STRATA_IQ_MT_MIN=1 alone, PLACEMENT) with its evidence; line 2 KARL'S QUESTION PLACEMENT (rounding-level); the NEXT line" "[[ \"\$(V)\" == \"COUPLING ISOLATED: mt = the CPU pool's group-size rule (#152) (STRATA_IQ_MT_MIN=1 removes it alone; class PLACEMENT) - request 0 window \"*'byte-identical'*'the evidence here: old KEPT, att KEPT, dec KEPT, FX0 = the stored FX bit for bit' ]] && [[ \"\$(VN 2)\" == \"KARL'S QUESTION: PLACEMENT - mt: \"*'(rounding-level: the divergence rule)' ]] && [ \"\$(VN 7)\" = \"$NEXTL\" ]"
chk "A the RULE line (mt / all REMOVED and identical over the whole replay, old / att / dec KEPT), the bits INFO (mt / all / att move bits, old / dec move none), the determinism INFO (FX0 = the stored FX, FXall = FXallrep, base KEPT)" "[[ \"\$(VN 3)\" == 'RULE row 0 of the first changed window: mt REMOVED (identical over the whole replay) | all REMOVED (identical over the whole replay) | old KEPT ('*'| att KEPT ('*'| dec KEPT ('* ]] && [[ \"\$(VN 5)\" == *'mt: moves bits (first at'*'| all: moves bits'*'| old: moves no bit | att: moves bits'*'| dec: moves no bit' ]] && [[ \"\$(VN 6)\" == \"INFO determinism: FX0 (the baseline) vs the fixtures gate's FX identical; FXall vs FXallrep identical; the rule on the fixtures gate's own FX vs FXalt (base): KEPT (\"* ]]"
chk "A before begin: the window (58 min), the rules' selftest, SOURCES OK (the synthetic stored set, the premise KEPT), CONFIG CHECK OK (12 arms), the pins on the real s2, rules frozen, the window again (53 min: WORST_OVER 17)" "b=\$(line_of $O/summary.txt 'mock port_gap4: gap open'); for p in 'the working window: a 58-min run' 'gate0216cp selftest: [0-9]* checks, 0 failure' 'SOURCES OK: the 6 stored files' 'CONFIG CHECK OK: 12 arms' 'rules frozen' 'the working window: a 53-min run'; do x=\$(line_of $O/summary.txt \"\$p\"); [ -n \"\$x\" ] && [ \$x -lt \$b ] || exit 1; done; grep -q '^pins PASS r25-port0216-s2.json: all 27 pins and all 4 keys' $O/gates.txt && grep -q '^cfg PASS' $O/gates.txt && grep -q '^reqplan PASS' $O/gates.txt && grep -q '^src PASS SOURCES OK' $O/gates.txt"
chk "A port_gap4 begin once, end once; the gap closed" "[ \$(nbeg) = 1 ] && [ \$(nend) = 1 ] && [ ! -e $M/lockpid ] && [ ! -e $M/hold ]"
chk "A the order: FX0, the mt pair, the ALL pair, old, att, dec, then the optional FXallrep - 12 starts" "grep -oE 'server gcp[0-9]+-[A-Za-z0-9]+ ' $O/summary.txt | sed -E 's/^server gcp[0-9]+-//; s/ \$//' | tr '\n' ',' | grep -qx '$ORDER'"
chk "A every start's env / line / rec / fault / fid / rows / same PASS (84); no void / foreign / fatal / rc / swap / mem / timeout" "[ \$(grep -cE '^(env|line|rec|fault|fid|rows|same)_(FX0|FXmt|FXaltmt|FXall|FXaltall|FXold|FXaltold|FXatt|FXaltatt|FXdec|FXaltdec|FXallrep) PASS' $O/gates.txt) = 84 ] && ! grep -qE '^(void|foreign|fatal|rc|swap|mem|timeout)_' $O/gates.txt"
chk "A the arms' configs: the frozen form on every arm, no fault key anywhere, the sources as designed, the switches per arm (FXaltatt STRATA_QSA_SPLIT_ATTN=0, FX0 P2's 1; FXall all four); envchk named FXmt's switch" "for t in $ALLA; do c=$O/configs/\$t.json; $PY -c \"import json, sys; c = json.load(open(sys.argv[1])); a = c['args']; e = c['env']; ok = a[a.index('--pcie-frac') + 1] == '0' and a[a.index('--adapt-swaps') + 1] == '0' and a[a.index('--expert-cache') + 1] == '2500' and e['STRATA_ADAPT_FETCH'] == '0' and 'STRATA_WINDOW_FAULT' not in e and e['STRATA_WINDOW_REPLAY'].endswith('/fw/FXalt.wrec' if '/FXalt' in e['STRATA_WINDOW_RECORD'] else '/fw/FX.wrec'); raise SystemExit(0 if ok else 1)\" \$c || exit 1; done; grep -q '\"STRATA_QSA_SPLIT_ATTN\": \"0\"' $O/configs/FXaltatt.json && grep -q '\"STRATA_QSA_SPLIT_ATTN\": \"1\"' $O/configs/FX0.json && grep -q '\"STRATA_DEC_BATCH\": \"0\"' $O/configs/FXall.json && grep -q '\"STRATA_IQ_MT_MIN\": \"1\"' $O/configs/FXall.json && ! grep -q STRATA_IQ_MT_MIN $O/configs/FXold.json && grep -q '^env_FXmt PASS ENGINE OK (FXmt): .*switches: STRATA_IQ_MT_MIN=1' $O/gates.txt"
chk "A the pair gates written after port_gap4.sh end: twin_mt / twin_all REMOVED, twin_old / att / dec KEPT, info_base KEPT, info_cross BYTE-IDENTICAL" "grep -q '^twin_mt REMOVED FXmt vs FXaltmt' $O/gates.txt && grep -q '^twin_all REMOVED FXall vs FXaltall' $O/gates.txt && for k in old att dec; do grep -q \"^twin_\$k KEPT\" $O/gates.txt || exit 1; done; grep -q '^info_base INFO ref:FX vs ref:FXalt: KEPT' $O/gates.txt && grep -q '^info_cross INFO FX0 vs stored FX: BYTE-IDENTICAL' $O/gates.txt && [ \$(line_of $O/summary.txt 'port_gap4.sh end: the daily back') -lt \$(line_of $O/summary.txt 'twins:') ]"
chk "A every test server got PAID_SEARCH_KIND=test and no run id; 12 servers; nothing to NOTES.md / ntfy / alert; the engine logs only in scratch/mock; the GPU watch ran" "for f in $M/paid-env-gcp*.txt; do grep -qx 'PAID_SEARCH_KIND=test' \$f && ! grep -q 'PAID_SEARCH_RUN' \$f || exit 1; done; [ \$(ls $M/paid-env-gcp*.txt | wc -l) = 12 ] && grep -q 'mock: would add to NOTES.md' $O/summary.txt && grep -q 'would send the ntfy note: v0.2.16 coupling gap done - COUPLING ISOLATED: mt' $O/summary.txt && [ -s $M/logs/engine-g0216cp-FXmt.log ] && ! [ $WS/logs/r25/gate0216cp -nt $STAMP ] && [ \$(cat $M/nvsmi.count) -gt 11 ]"
chk "A the stored sources copied into the gap's folder (fw, ref), unchanged" "cmp -s $M/stored/fw/FX.wrec $O/fw/FX.wrec && cmp -s $M/stored/rec/FXalt.wrec $O/ref/rec/FXalt.wrec && cmp -s $M/stored/req/RECL/rec.jsonl $O/ref/req/RECL/rec.jsonl"

setup; run AT MOCK_SOURCE=att
chk "AT the split attention the source: COUPLING ISOLATED: att; KARL'S QUESTION MODEL STATE (suspected), desk before any rule" "[[ \"\$(V)\" == 'COUPLING ISOLATED: att = the QSA split tensor-core attention'* ]] && [[ \"\$(VN 2)\" == \"KARL'S QUESTION: MODEL STATE (suspected) - att: \"* ]]"
setup; run CO MOCK_SOURCE=mt,att
chk "CO two sources together (mt + att): COUPLING ISOLATED TO A COMBINATION (every single pair KEPT, ALL REMOVED)" "[[ \"\$(V)\" == 'COUPLING ISOLATED TO A COMBINATION: no single switch removes it'* ]] && [[ \"\$(VN 2)\" == \"KARL'S QUESTION: a combination - \"* ]]"
setup; run OT MOCK_SOURCE=other
chk "OT a source no switch removes: COUPLING NOT ISOLATED (it survives all four switches at once ...; FXall vs FXallrep identical); not answered" "[[ \"\$(V)\" == 'COUPLING NOT ISOLATED (it survives all four switches at once: another source - desk;'*'FXall vs FXallrep identical)' ]] && [[ \"\$(VN 2)\" == \"KARL'S QUESTION: not answered by this gap\"* ]]"
setup; run NO MOCK_SOURCE=none
chk "NO no coupling in this gap at all (every pair REMOVED, FX0 not the stored FX): COUPLING NOT DECIDED (no evidence in this gap ...)" "[[ \"\$(V)\" == 'COUPLING NOT DECIDED (no evidence in this gap: mt, old, att, dec remove(s) it, but no pair of this gap is KEPT and FX0 is not the stored FX bit for bit'* ]]"
setup; run NM MOCK_MISMATCH_AT=FXaltmt
chk "NM a MISMATCH line in FXaltmt's engine log: line_FXaltmt FAIL -> mt NA -> NOT ISOLATED (the ALL control removes it; ... not available: mt: FXaltmt: line_FXaltmt FAIL)" "grep -q '^line_FXaltmt FAIL .*MISMATCH' $O/gates.txt && [[ \"\$(V)\" == 'COUPLING NOT ISOLATED (the ALL control removes it; no single pair that ran does; not available: mt: FXaltmt: line_FXaltmt FAIL'* ]]"
setup; run NX MOCK_NOX_ARM=FXmt
chk "NX FXmt's record without its X lines: rows_FXmt FAIL -> mt NA" "grep -q '^rows_FXmt FAIL ROWS INCOMPLETE' $O/gates.txt && [[ \"\$(V)\" == 'COUPLING NOT ISOLATED ('*'not available: mt: FXmt: rows_FXmt FAIL'* ]]"
setup; run NK MOCK_K7_ARM=FXaltall
chk "NK FXaltall's L lines of 7 ids: rows_FXaltall FAIL -> the ALL control NA; mt still isolated (one removal, with the evidence)" "grep -q '^rows_FXaltall FAIL .*of 7 ids (want 8)' $O/gates.txt && [[ \"\$(V)\" == 'COUPLING ISOLATED: mt ='*'the ALL control NA (FXaltall: rows_FXaltall FAIL'* ]]"
setup; run NE MOCK_ENVDROP_AT=FXaltold
chk "NE FXaltold's switch missing in its engine: env_FXaltold FAIL (STRATA_OLD_IQ_MMVQ=unset (want 1)), its client never ran -> old NA; mt still isolated" "grep -q '^env_FXaltold FAIL .*STRATA_OLD_IQ_MMVQ=unset (want 1)' $O/gates.txt && grep -q '^rc_FXaltold FAIL' $O/gates.txt && [[ \"\$(VN 3)\" == *'| old NA (FXaltold: env_FXaltold'* ]] && [[ \"\$(V)\" == 'COUPLING ISOLATED: mt ='* ]]"
setup; run ND MOCK_NONDET_ARM=FXaltmt
chk "ND (review MUST 1) a late difference in FXaltmt (its last window): mt REMOVED only AT THE FIRST CHANGED WINDOW, the pair differs later - not isolated, KARL'S QUESTION not answered, twin_mt REMOVED-FIRST" "[[ \"\$(V)\" == 'COUPLING REMOVED AT THE FIRST CHANGED WINDOW (by mt); THE PAIR DIFFERS LATER: mt: '*' - not isolated: desk' ]] && [[ \"\$(VN 2)\" == \"KARL'S QUESTION: not answered - a later difference under the removing switch set (mt: \"* ]] && [[ \"\$(VN 3)\" == 'RULE row 0 of the first changed window: mt REMOVED AT THE FIRST CHANGED WINDOW, DIFFERS LATER ('* ]] && grep -q '^twin_mt REMOVED-FIRST ' $O/gates.txt"
setup; run LK MOCK_LEAK_ARMS=FXmt,FXaltmt
chk "LK (review MUST 1) a rollback leak in the mt pair (mt the source): REMOVED AT THE FIRST CHANGED WINDOW; THE PAIR DIFFERS LATER: mt: after at ... (a rollback-leak reading, the MODEL STATE kind) - never ISOLATED / PLACEMENT" "[[ \"\$(V)\" == 'COUPLING REMOVED AT THE FIRST CHANGED WINDOW (by mt); THE PAIR DIFFERS LATER: mt: after at request '*'(a rollback-leak reading (the MODEL STATE kind)) - not isolated: desk' ]] && [[ \"\$(VN 2)\" == \"KARL'S QUESTION: not answered - a later difference under the removing switch set (mt: a rollback-leak reading\"* ]] && ! grep -q 'PLACEMENT' $O/verdict.txt"
setup; run NP MOCK_PROBE_AT=FXatt
chk "NP a PCIe probe line in FXatt (the share not pinned): line_FXatt FAIL -> att NA; mt still isolated" "grep -q '^line_FXatt FAIL .*PCIe probe' $O/gates.txt && [[ \"\$(VN 3)\" == *'| att NA (FXatt: line_FXatt FAIL'* ]] && [[ \"\$(V)\" == 'COUPLING ISOLATED: mt ='* ]]"
setup; run NS MOCK_SLOTS_AT=FXdec
chk "NS another slot count on FXdec: COUPLING GAP NOT AVAILABLE (the slot counts differ ...)" "[[ \"\$(V)\" == 'COUPLING GAP NOT AVAILABLE ('*'the slot counts differ between the starts'* ]]"
setup; run CF MOCK_CLIENT_FAIL_AT=FXaltall MOCK_FATAL_AT=-FXold
chk "CF FXaltall's client fails (rc_FXaltall) and FXold's server log has an engine restart (fatal_FXold): the ALL control and old NA, named; the gap went on; mt still isolated" "grep -q '^rc_FXaltall FAIL' $O/gates.txt && grep -q '^fatal_FXold FAIL' $O/gates.txt && [[ \"\$(VN 3)\" == *'| all NA (FXaltall: rc_FXaltall'*'| old NA (FXold: line_FXold, fatal_FXold FAIL)'* ]] && grep -q 'server gcp[0-9]*-FXaltdec ' $O/summary.txt && [[ \"\$(V)\" == 'COUPLING ISOLATED: mt ='* ]]"
setup; run SW MOCK_SWAP_AT=-FXaltdec
chk "SW VmSwap during FXaltdec (the standing swap rule): swap_FXaltdec FAIL -> dec NA" "grep -q '^swap_FXaltdec FAIL VmSwap > 0 during FXaltdec: peak 2048 kB' $O/gates.txt && [[ \"\$(VN 3)\" == *'| dec NA (FXaltdec: swap_FXaltdec FAIL'* ]]"
setup; run DM MOCK_DEADLINE_AT=FXold
chk "DM (LOW 3, kept) the deadline reached before the required arm FXold: FXold skipped, NO further GPU step, the later arms' skip lines, the daily back once; mt isolated on FX0's evidence (old / att / dec NA)" "[ $RC = 0 ] && grep -q 'skipped FXold' $O/summary.txt && grep -q 'the required arm FXold did not start: no further GPU step' $O/summary.txt && ! grep -qE 'server gcp[0-9]+-(FXaltold|FXatt|FXaltatt|FXdec|FXaltdec|FXallrep) ' $O/summary.txt && [ \$(nsrv) = 5 ] && grep -q '^skip_FXaltdec INFO not run: the required arm FXold did not start' $O/gates.txt && [ \$(nend) = 1 ] && [[ \"\$(V)\" == 'COUPLING ISOLATED: mt ='*'the evidence here: FX0 = the stored FX bit for bit' ]]"
setup; run DL GCP_MAX_MIN=0
chk "DL a 0-min deadline: the gap opens and closes, every step skipped -> COUPLING GAP NOT AVAILABLE (every pair not available), end once" "[ $RC = 0 ] && [ \$(nbeg) = 1 ] && [ \$(nend) = 1 ] && [[ \"\$(V)\" == 'COUPLING GAP NOT AVAILABLE (every pair not available'* ]] && ! grep -q 'server gcp' $O/summary.txt && grep -q 'skipped FX0' $O/summary.txt"

setup; run SB MOCK_SRC=$M/stored-bad
chk "SB a stored source changed after its pin: a hard refusal (exit 6), the src gate FAIL naming the file, no begin" "[ $RC = 6 ] && [ \$(nbeg) = 0 ] && grep -q 'the stored sources are not the fixtures gate' $O/result.txt && grep -q '^src FAIL SOURCES NOT AVAILABLE: fw/FXalt.wrec: sha256' $O/gates.txt"
setup; run S2 MOCK_S2=$M/s2-forkon.json
chk "S2 a stage-2 config that is not its recipe (the fork back on): a hard refusal (exit 6), the pins FAIL naming STRATA_GR_FORK, no begin" "[ $RC = 6 ] && [ \$(nbeg) = 0 ] && grep -qE \"the gate's configs do not check out|the port's pins are not in P2\" $O/result.txt && grep -q 'STRATA_GR_FORK=1 (want 0)' $O/gates.txt"
setup; run RM MOCK_R_MISSING=1
chk "RM the diagnostic engine missing: exit 6, no begin" "[ $RC = 6 ] && [ \$(nbeg) = 0 ] && grep -q 'engine-r25p0216rr/strata is missing' $O/result.txt"
setup; run NF MOCK_NOFAULTS=1
chk "NF a build without STRATA_DIAG_FAULTS=ON: exit 6, no begin" "[ $RC = 6 ] && [ \$(nbeg) = 0 ] && grep -q 'build-rr is not the diagnostic build' $O/result.txt"
setup; run WE MOCK_NOW="2026-11-21 10:00"
chk "WE Saturday: busy (exit 1), no begin" "[ $RC = 1 ] && [ \$(nbeg) = 0 ] && grep -q 'not inside 07:00-18:00 of a weekday' $O/result.txt"
setup; run WL MOCK_NOW="2026-11-18 17:20"
chk "WL Wed 17:20 (the 58-min run would end past 18:00): busy, no begin" "[ $RC = 1 ] && [ \$(nbeg) = 0 ] && grep -q 'outside the working window' $O/result.txt"
setup; run WB MOCK_BEGIN_NOW="2026-11-18 17:30"
chk "WB the window closed while begin waited (PG_MAY_START said no): busy, no lock, the hold lifted, 8080 untouched" "[ $RC = 1 ] && [ \$(nbeg) = 1 ] && [ \$(nend) = 0 ] && [ ! -e $M/lockpid ] && [ ! -e $M/hold ] && grep -q 'it closed while port_gap4.sh begin waited' $O/result.txt"
setup; run K MOCK_BUILD_ACTIVE=1
chk "K a build unit active: exit 1 (busy), no begin" "[ $RC = 1 ] && [ \$(nbeg) = 0 ] && grep -q 'a build unit .* is still active' $O/result.txt"
setup; sleep 600 > /dev/null 2>&1 < /dev/null & SP=$!; echo $SP > $M/lockpid; run J; kill $SP 2> /dev/null; rm -f $M/lockpid
chk "J another gap holds the lock: exit 1 (busy), no begin" "[ $RC = 1 ] && [ \$(nbeg) = 0 ] && grep -q 'another gap holds the test lock' $O/result.txt"
setup; mkdir -p $O; echo keep > $O/marker; bash -c 'exec -a gap-gate0216cp-fake sleep 600' > /dev/null 2>&1 < /dev/null & FP=$!; sleep 0.3; echo $FP > $M/driver.pid
run I; kill $FP 2> /dev/null
chk "I a second instance exits 9 and touches nothing" "[ $RC = 9 ] && [ -s $M/out-I/marker ] && [ \"\$(cat $M/driver.pid)\" = $FP ] && [ \$(nbeg) = 0 ] && grep -q 'another gap-gate0216cp.sh (pid $FP) is running' $M/I.out"
rm -f $M/driver.pid
FIND='{"repos": {"unsloth/Qwen4-Flash-GGUF": {"kind": "Flash", "access": {"private": false, "gated": false}, "weights": {"a.gguf": 1}}}}'
setup; echo "$FIND" > $M/state.json; run H
chk "H the priority hold before the gap: exit 8, no begin" "[ $RC = 8 ] && [ \$(nbeg) = 0 ] && grep -q '^HELD by the priority rule' $O/result.txt"
setup; run KE MOCK_KERR_AT=-FXaltmt
chk "KE a kernel error during FXaltmt: the engine killed at once, exit 3, no later start, the daily back, the marker kept, NOT AVAILABLE (stopped ...)" "[ $RC = 3 ] && ! alive $M/kerr-engine.pid && [ -e $M/out-KE/kerr.seen ] && ! grep -q 'server gcp[0-9]*-FXall ' $O/summary.txt && [ \$(nend) = 1 ] && [ -s $M/kernel_error ] && grep -q '^KERNEL ERROR during the gap - stopped at once, the daily back on 8080 (it answers now); kwatch not cleared' $O/result.txt && [[ \"\$(V)\" == 'COUPLING GAP NOT AVAILABLE (stopped'* ]]"
setup; run N MOCK_ENGINES_LEFT=1
chk "N engines left after 8080 stopped: exit 5, the gap closed, nothing run" "[ $RC = 5 ] && [ \$(nbeg) = 1 ] && [ \$(nend) = 1 ] && grep -q '^not run: engines still running after 8080 stopped' $O/result.txt && ! grep -q 'server gcp' $O/summary.txt"
setup; run K2 MOCK_END_FAIL=1
chk "K2 port_gap4.sh end fails: exit 4, an alert, the decision written" "[ $RC = 4 ] && grep -q '^port_gap4.sh end FAILED' $O/result.txt && [ -s $O/decision.txt ] && grep -q 'would alert: v0.2.16 coupling gap: 8080 not back' $O/summary.txt"
setup; bgrun T $O/summary.txt 'server gcp[0-9]+-FXmt ' MOCK_SLEEP_AT=-FXmt MOCK_SLEEP_S=4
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
  env GTS_DRIVER=$ST/drv.sh GTS_BUILD_UNITS="gcp-mock-no-such-unit gcp-mock-no-such-unit2" GTS_LOCKPID=$M/lockpid GTS_LOG=$ST/starter.log \
      GTS_COPIES=$ST/copies GTS_RESULT=$ST/result.txt GTS_POLL_S=1 GTS_RETRY_S=1 GTS_SETTLE_S=0 GTS_NOTIFY=$ST/notify.sh \
      "$@" timeout 120 bash $GD/gate-start.sh > $ST/$n.out 2>&1; RC=$?
  cp $ST/starter.log $ST/$n.log 2> /dev/null
  echo "--- starter $n: rc $RC"
}
ready() { echo "reviewed by mock: sha256 $(sha $ST/drv.sh), rules $(sha $GD/gate0216cp_rules.py), fxr $(sha $FXD/gate0216fx_rules.py), fwfx $(sha $FXD/fwfx.py), fwh $(sha $WS/work/r24/gaps/fw_harness.py), r24 $(sha $WS/work/r24/gaps/r24_rules.py), s2b $(sha $WS/work/r25/gate-0216s2b/gate0216s2b_rules.py), s2bmk $(sha $WS/work/r25/gate-0216s2b/make_configs0216s2b.py), switch $(sha $WS/work/r23/switch-gap/switch_rules.py), cr $(sha $WS/work/r23/confirm-0213/confirm0213_rules.py), dclient $(sha $WS/work/r23/confirm-0213/confirm_client.py), s1 $(sha $WS/results/r25/port0216/r25-port0216-s1.json), s2 $(sha $S2REAL), build $(sha $WS/results/r25/port/build-r25p0216rr.sh), starter $(sha $GD/gate-start.sh)" > $ST/drv.sh.ready; }
setup; rm -f $ST/drv.sh.ready; srun S1 busy1
chk "S1 no .ready -> exit 6, an alert, no try" "[ $RC = 6 ] && grep -q 'v0.2.16 coupling gap not started' $ST/notify.log && [ ! -e $ST/count ]"
setup; ready; sed -i 's/, fwfx [0-9a-f]*//' $ST/drv.sh.ready; srun S1b busy1
chk "S1b a .ready without fwfx.py's sha -> exit 6, no try" "[ $RC = 6 ] && [ ! -e $ST/count ]"
setup; ready; sed -i 's/, fxr [0-9a-f]*//' $ST/drv.sh.ready; srun S1e busy1
chk "S1e a .ready without the fixtures gate's rules' sha (imported read only) -> exit 6, no try" "[ $RC = 6 ] && [ ! -e $ST/count ]"
setup; ready; sed -i 's/, s2b [0-9a-f]*//' $ST/drv.sh.ready; srun S1c busy1
chk "S1c a .ready without gate 2B's rules' sha -> exit 6, no try" "[ $RC = 6 ] && [ ! -e $ST/count ]"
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
chk "S7 engines left after 8080 stopped (exit 5): an alert, no retry" "[ $RC = 5 ] && [ \$(cat $ST/count) = 1 ] && grep -q 'v0.2.16 coupling gap not run' $ST/notify.log"
setup; ready; srun S8 other
chk "S8 another driver instance (exit 9): an alert, no retry" "[ $RC = 9 ] && [ \$(cat $ST/count) = 1 ] && grep -q 'another coupling-gap driver is running' $ST/notify.log"
setup; ready; srun S9 busy1 GTS_TEST_CORRUPT_SNAPSHOT=1
chk "S9 a snapshot that is not the reviewed file: exit 6, no try" "[ $RC = 6 ] && [ ! -e $ST/count ] && grep -q 'snapshot is not the reviewed file' $ST/notify.log"
setup; ready; echo "edited" >> $ST/drv.sh; srun S6 busy1
chk "S6 a driver edited after its review -> exit 6, no try" "[ $RC = 6 ] && [ ! -e $ST/count ]"
setup

echo "--- A decision.txt (first 14 lines, cut)"; head -14 $M/out-A/decision.txt | cut -c1-300
echo "--- A verdict.txt (cut)"; cut -c1-400 $M/out-A/verdict.txt
echo "--- A result.txt"; cut -c1-500 $M/out-A/result.txt
echo "gap-mock-test: $NCHK checks, $([ $F = 0 ] && echo 'ALL CHECKS PASSED' || echo 'FAILED')"
exit $F
