#!/bin/bash
# (2026-11-30, ocq) the OCQ exactness gate's mock test: the fixtures gate's, written by work/r26/gate-ocq/scratch/make_gateocq.py - the names;
# the fake engines' per-arm sha (MOCK_R_SHA_ON / MOCK_FAKE_SHA_ON), the mt flip (MOCK_NOMT_AT / MOCK_NOMTSRV_AT: dropped on a control arm,
# set on a served-rule arm), the control's rounding (the mt arms move one row unless MOCK_BLINDCTL=1), both engines' folders; the OCQ
# scenarios replace the fixtures gate's (A / NE1 NE2 BC BX PD PO LM NM SX MT MS ... and the generic ones on the new arms). The original's header, renamed:
# gap-mock-test.sh - r26 (written 2026-11-20 by work/r26/gate-ocq/scratch/make_gateocq.py from the reviewed
# work/r25/gate-0216fx/gap-mock-test.sh, every change counted there: the names; the r26 P2; the test-only mt mode checked (MT / MS: an
# engine / a server without STRATA_IQ_MT_MIN=1; SM: a P2 that sets it); Karl's three conditions (A's seven verdict lines; CT / AM
# now FAIL condition 2; BQ: the fault's leak not where it predicts -> NOT DECIDED (blind)); the starter's new keys (S1e).
# The r25 text, renamed: runs gap-gateocq.sh --mock against stubs under work/r26/gate-ocq/scratch/mock, and the starter
# gate-start.sh against a stub driver, and checks their outputs (work/r25/gate-0216s2b/gap-mock-test.sh's form, copied, then changed
# for the fixtures gate). Every tool the driver calls is a stub there (with_server.sh, kcheck.sh, srv.sh, stopmon.sh, port_gap4.sh
# - it runs PG_MAY_START as the real one does -, nvidia-smi, ntfy, confirm_client.py); THE ENGINE'S RECORDS come from fwfx.py's
# toy engine (its synth_recl / synth_replay: a row's output depends only on the committed state and its own and earlier rows -
# a clean rollback - unless a MOCK_* knob injects coupling, a leak, non-determinism or a missing line), with the start lines an
# engine-r26p0217rr start prints. The rules run for real: gateocq_rules.py (configs from the real s2 config - read only -,
# pins, window on a mock clock and state file, envchk on the stub's fake /proc reading, lines, samework, twins, decide), fwfx.py
# (validate, fixtures, fault, fidelity, rows, twin), afetch_rules.py priority (on a mock state file). Fake engines are copies of
# sleep named gocqmock-eng (never strata*), stopped by the test. Nothing outside scratch/mock is written. Exit 0 = every check passed.
set -u -o pipefail
WS=/home/USER/ai-speed-testing/strata-compare; GD=$WS/work/r26/gate-ocq; M=$GD/scratch/mock
STAMP=$GD/scratch/mock-start.stamp; mkdir -p $GD/scratch; touch $STAMP
P=$WS/.venv/bin/python; PY="$P -I -B"
S2REAL=$WS/results/r26/port0217/r26-port0217-s2.json; S2AREAL=$WS/results/r25/port0216/r25-port0216-s2.json
rm -rf $M; mkdir -p $M/bin $M/lib $M/kr $M/clients $M/logs $M/slogs $M/starter
# ---------------------------------------------------------------- the stubs
cat > $M/bin/mockeng.py <<'EOF'
# mockeng.py CFG LABEL (gap-mock-test.sh only): what an engine-r26p0217rr start leaves behind - its start lines in the config's
# log, the fake /proc reading for envchk, and its window record (fwfx.py's toy engine), steered by MOCK_* (each names arms):
#   MOCK_LEAK=1 (every replay leaks: an engine bug), MOCK_LEAK_ARMS=a,b, MOCK_COUPLING=1, MOCK_NONDET_ARM, MOCK_NOX_ARM, MOCK_K7_ARM,
#   MOCK_BLIND=1 (the fault has no effect), MOCK_NOLOOKUP=1 (RECL without lookup windows), MOCK_PROBE_AT, MOCK_MISMATCH_AT,
#   MOCK_ENVFAULT_AT (a fault behind the config), MOCK_SLOTS_AT (another slot count), MOCK_RECL_LEAD=1 (RECL's first two natural
#   rejections adjacent: the review's SHOULD case); (r26) MOCK_NOMT_AT / MOCK_NOMTSRV_AT (the engine / its server without
#   STRATA_IQ_MT_MIN), MOCK_FAULT_REQS=1,2 (the fault acts in those requests only)
import importlib.util, json, os, sys
from pathlib import Path
s = importlib.util.spec_from_file_location("fwfx_mock", "/home/USER/ai-speed-testing/strata-compare/work/r26/gate-ocq/fwfx.py")
F = importlib.util.module_from_spec(s); s.loader.exec_module(F)
rs = importlib.util.spec_from_file_location("rules_mock", "/home/USER/ai-speed-testing/strata-compare/work/r26/gate-ocq/gateocq_rules.py")
RU = importlib.util.module_from_spec(rs); rs.loader.exec_module(RU)   # (11-20 run fix) the server's argv order: user_args last
cfg_path, lab = sys.argv[1], sys.argv[2]
M = Path(__file__).resolve().parents[1]
E = os.environ
cfg = json.loads(Path(cfg_path).read_text())
env = dict(cfg["env"])
tag = Path(env["STRATA_WINDOW_RECORD"]).stem
arms = lambda k: tag in [x for x in E.get(k, "").split(",") if x]   # noqa: E731
penv = dict(env)
if arms("MOCK_ENVFAULT_AT"):
    env["STRATA_WINDOW_FAULT"] = "norollback"
if arms("MOCK_NOMT_AT"):       # (ocq) the engine's mt key flipped: dropped on a control arm, set on a served-rule arm
    env.pop("STRATA_IQ_MT_MIN", None) if "STRATA_IQ_MT_MIN" in env else env.update(STRATA_IQ_MT_MIN="1")
if arms("MOCK_NOMTSRV_AT"):    # (ocq) the same in its server only
    penv.pop("STRATA_IQ_MT_MIN", None) if "STRATA_IQ_MT_MIN" in penv else penv.update(STRATA_IQ_MT_MIN="1")
(M / "engine-env.json").write_text(json.dumps({"procs": [{"pid": 4242, "env": env, "argv": [cfg["exe"], "--serve"] + RU.served_args(cfg),
    "sha12": E.get("MOCK_FAKE_SHA_ON", E.get("MOCK_R_SHA_ON", "fedcbafedcba")) if tag in RU.ON_ARMS else E.get("MOCK_R_SHA", "abcdefabcdef"), "parent_env": penv,
    "parent_argv": ["python", cfg["server"], "--engine", "strata", "--config", os.path.abspath(cfg_path)]}]}))
rec, src, fault = env["STRATA_WINDOW_RECORD"], env.get("STRATA_WINDOW_REPLAY"), env.get("STRATA_WINDOW_FAULT")
Path(rec).parent.mkdir(parents=True, exist_ok=True)
if not src:
    F.synth_recl(rec, lead=[("mtp", 7, 2, 0), ("mtp", 7, 1, 0)] if E.get("MOCK_RECL_LEAD") == "1" else ())
    if E.get("MOCK_NOLOOKUP") == "1":
        Path(rec).write_text(Path(rec).read_text().replace(" lookup ", " mtp "))
else:
    kw = {"leak": E.get("MOCK_LEAK") == "1" or arms("MOCK_LEAK_ARMS"), "coupling": E.get("MOCK_COUPLING") == "1",
          "nondet": arms("MOCK_NONDET_ARM") or (cfg["env"].get("STRATA_IQ_MT_MIN") == "1" and E.get("MOCK_BLINDCTL") != "1"), "drop_x": arms("MOCK_NOX_ARM"), "k": 7 if arms("MOCK_K7_ARM") else 8,
          "fault": None if E.get("MOCK_BLIND") == "1" else fault,
          "fault_reqs": {int(x) for x in E["MOCK_FAULT_REQS"].split(",")} if E.get("MOCK_FAULT_REQS") else None}
    F.synth_replay(src, rec, **kw)
    if E.get("MOCK_BLIND") == "1" and fault:   # (the H line still names the fault: the engine took it, it did nothing)
        t = Path(rec).read_text().splitlines()
        t[1] = t[1] + f" fault={fault}"
        Path(rec).write_text("\n".join(t) + "\n")
nreq = sum(1 for x in Path(rec).read_text().splitlines() if x.startswith("R "))
sl = "3237" if arms("MOCK_SLOTS_AT") else "3238"
with open(cfg["log"], "a") as f:
    f.write(f"[strata] 2026-11-20 09:00:00 engine started: {' '.join([cfg['exe'], '--serve'] + RU.served_args(cfg))}\n")
    f.write("strata mtp: EXACT speculative sampling on (STRATA_SPEC_EXACT): sampled requests draft from q (mock)\n")
    f.write(f"strata generate: expert cache {sl} slots, 6.20 GiB of VRAM; policy is\nstrata generate: CUDA1: 3300 additional experts, 6.21 GiB\n")
    if src:
        nw = sum(1 for x in Path(src).read_text().splitlines() if x.startswith("W "))
        f.write(f"strata serve: STRATA_WINDOW_REPLAY {src}: {nreq} requests, {nw} windows, replayed in order (each GEN must carry the next recorded prompt); no sampling; the drafter is skipped\n")
        if fault:
            f.write(f"strata serve: STRATA_WINDOW_FAULT={fault}: DIAGNOSTIC FAULT INJECTION - every commit that rejects rows restores ... (mock)\n")
    f.write(f"strata serve: STRATA_WINDOW_RECORD {rec}: every decode window is written (rows, accepted count, bonus)"
            + (" with each row's top head logits (STRATA_WINDOW_RECORD_LOGITS)" if src else "") + "\n")
    if arms("MOCK_PROBE_AT"):
        f.write("strata generate: PCIe probe: 57.8 GB/s host->device (best of 57.8) -> pcie_frac 0.55 (mock)\n")
    if src:
        for i in range(nreq):
            f.write(f"strata serve: STRATA_WINDOW_REPLAY: request {i} replayed recorded request {i}: 14 windows, 60 tokens (length)\n")
        if arms("MOCK_MISMATCH_AT"):
            f.write("strata serve: STRATA_WINDOW_REPLAY: request 2 (recorded 2) MISMATCH - not a faithful replay: 13 of 14 recorded windows (mock)\n")
print(f"mock engine {tag}: {nreq} request(s) recorded into {rec}" + (f" (replaying {src}{', ' + fault if fault else ''})" if src else ""))
EOF
cat > $M/clients/confirm_client.py <<'EOF'
# mock confirm_client.py URL OUTDIR --plan P --set fallback --label L --elog-base N: the fallback set's 3 records, their ids the
# committed sequence of the record the mock engine wrote (as a replay hands out exactly its record's tokens); MOCK_CLIENT_FAIL_AT
import importlib.util, json, os, sys
from pathlib import Path
s = importlib.util.spec_from_file_location("fwfx_mock", "/home/USER/ai-speed-testing/strata-compare/work/r26/gate-ocq/fwfx.py")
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
fake() { $M/engines/$(case $L in *-ON|*-ONrep|*-FXon|*-ONmt) echo engine-r26p0217rr-ocq;; *) echo engine-r26p0217rr;; esac)/gocqmock-eng 600 > /dev/null 2>&1 < /dev/null & echo $! >> $M/fake.pids; echo $!; }   # a fake engine (never named strata*)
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
           [ -n "${MOCK_BEGIN_NOW:-}" ] && export GOCQ_NOW="$MOCK_BEGIN_NOW" WORKWIN_NOW="$MOCK_BEGIN_NOW"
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
mkdir -p $M/engines/engine-r26p0217rr $M/engines/engine-r26p0217rr-ocq; cp /bin/sleep $M/engines/engine-r26p0217rr/gocqmock-eng; cp /bin/sleep $M/engines/engine-r26p0217rr-ocq/gocqmock-eng
echo '{"plan": "confirm0213 (mock)", "main": [], "fallback": ["R1-s1", "R4-s1", "R4-s2"], "requests": []}' > $M/reqplan.json
# (a bad stage-2 config: the fork back on - the PIN / CONFIG FAIL case)
$P -I -B -c "import json, sys; c = json.load(open(sys.argv[1])); c['env']['STRATA_GR_FORK'] = '1'; json.dump(c, open(sys.argv[2], 'w'), indent=2)" $S2REAL $M/s2-forkon.json
# (r26: a P2 that sets the test-only mt mode - the served config must keep upstream's rule)
$P -I -B -c "import json, sys; c = json.load(open(sys.argv[1])); c['env']['STRATA_IQ_MT_MIN'] = '1'; json.dump(c, open(sys.argv[2], 'w'), indent=2)" $S2REAL $M/s2-mt.json
NEXTL=$($P -I -B -c "import importlib.util as u; s = u.spec_from_file_location('r', '$GD/gateocq_rules.py'); m = u.module_from_spec(s); s.loader.exec_module(m); print(m.NEXT_LINE)")
CLEAR='{"repos": {"Qwen/Qwen4-Flash": {"kind": "Flash", "access": {"private": false, "gated": "manual"}, "weights": {"model-00001.safetensors": 1}}}, "polls": 3, "last_poll": "mock"}'
ORDER='RECL,OFF,OFFrep,ON,ONrep,CTLmt,FXoff,FXon,ONmt,'
REPL="OFF OFFrep ON ONrep CTLmt FXoff FXon ONmt"

# ---------------------------------------------------------------- the driver scenarios
F=0; NCHK=0
chk() { NCHK=$((NCHK + 1)); if eval "$2"; then echo "  ok   $1"; else echo "  FAIL $1"; F=1; fi; }
O=$M/out
setup() {   # a clean mock state (the watch state CLEAR, no gap open, no hold, no hooks left)
  [ -s $M/lockpid ] && kill $(cat $M/lockpid) 2> /dev/null
  for fp in $(cat $M/fake.pids 2> /dev/null); do kill $fp 2> /dev/null; done
  rm -f $M/pg4.log $M/lockpid $M/hold $M/engine-env.json $M/leftover $M/nvsmi.count $M/wdg.log $M/gateocq-priority-done $M/driver.pid
  rm -f $M/fake.pids $M/*-engine.pid $M/kernel_error $M/vmswap.kB $M/memav.GB $M/paid-env-*.txt $M/vmstat $M/swapused.MB
  rm -rf $M/logs $M/slogs $M/rb-cache $O; mkdir -p $M/logs $M/slogs
  echo "$CLEAR" > $M/state.json; echo '[]' > $M/ww.json
}
run() {   # run NAME [VAR=VALUE ...]: the driver in mock mode -> $M/NAME.out, rc in RC
  local n=$1; shift
  env "$@" timeout 900 bash $GD/gap-gateocq.sh --mock > $M/$n.out 2>&1; RC=$?
  rm -rf $M/out-$n; cp -r $O $M/out-$n 2> /dev/null
  echo "--- scenario $n: driver rc $RC"
}
bgrun() {   # bgrun NAME WAITFILE PATTERN [VAR=VALUE ...]: the driver in the background; TERM once PATTERN shows in WAITFILE
  local n=$1 wf=$2 pat=$3 i; shift 3
  env "$@" bash $GD/gap-gateocq.sh --mock > $M/$n.out 2>&1 & local dp=$!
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
DRV=$GD/gap-gateocq.sh
PYS="$GD/gateocq_rules.py $GD/fwfx.py"

# U: an unknown argument runs nothing - the check itself and its place (the first command); the shell rules
sed -n '1,/^case \${1:-} in/p' $DRV > $M/argcheck.sh; echo 'echo PAST-THE-CHECK' >> $M/argcheck.sh
chk "U --bogus: exit 2, nothing after the check" "bash $M/argcheck.sh --bogus > $M/U.out 2>&1; [ \$? = 2 ] && ! grep -q PAST $M/U.out && grep -q 'nothing run' $M/U.out"
chk "U the check is the driver's first command (only set / exec / WS= before it)" "[ -z \"\$(sed -n '1,/^case \${1:-} in/p' $DRV | grep -vE '^#|^\$|^set -u -o pipefail\$|^exec 8>&- 9>&-|^WS=|^case ')\" ]"
chk "U no cd command in the shell scripts (driver, starter), no os.chdir in the Python files, no /tmp path in any" "! grep -nE '(^[[:space:]]*|[;&|(][[:space:]]*)cd [\$/A-Za-z~]' $DRV $GD/gate-start.sh && ! grep -n 'os.chdir' $PYS && ! grep -nE '[ =\"]/tmp/' $DRV $PYS $GD/gate-start.sh"
chk "U every alert is a critical 'Strata gaps' notify-send; no pgrep -f / pkill in the driver or starter; every background child of the driver closes fd 8 / 9" "! grep -nE 'notify-send' $DRV $GD/gate-start.sh | grep -v -- '-a \"Strata gaps\" -u critical' | grep -v 'NOTIFY:-notify-send' && ! grep -nE 'pgrep -f|pkill' $DRV $GD/gate-start.sh && [ -z \"\$(grep -nE '[^&]& (WGP|KGP|RWP|JP|WDG)=' $DRV | grep -v '8>&- 9>&-')\" ] && grep -q '^exec 8>&- 9>&-' $DRV && grep -q '^exec 8>&- 9>&-' $GD/gate-start.sh"
cat > $M/bin/wincheck.py <<'EOF2'
# wincheck.py: gateocq_rules.py's window_ok and KARL_NIGHT_1119 are gate 2B's, text for text
import importlib.util, inspect, sys
def load(n, p):
    s = importlib.util.spec_from_file_location(n, p); m = importlib.util.module_from_spec(s); s.loader.exec_module(m); return m
a = load("fx_rules", sys.argv[1]); b = load("s2b_rules", sys.argv[2])
sys.exit(0 if inspect.getsource(a.window_ok) == inspect.getsource(b.window_ok) and a.KARL_NIGHT_1119 == b.KARL_NIGHT_1119 else 1)
EOF2
chk "U the window rule: gateocq_rules.py window_ok is gate 2B's text, byte for byte (not widened)" "$PY $M/bin/wincheck.py $GD/gateocq_rules.py $WS/work/r25/gate-0216s2b/gate0216s2b_rules.py"

setup; sleep 0 & wait $!; echo $! > $M/driver.pid   # (a stale pid file: a dead pid)
run A MOCK_SELFTEST=1
chk "A exit 0, result DONE, a stale pid file taken over and gone at the exit" "[ $RC = 0 ] && grep -q '^DONE (OWN_CPU_QUANT exactness; nothing switched' $O/result.txt && [ ! -e $M/driver.pid ]"
chk "A verdict line 1 OCQ EXACT (...) + the arms' sentence; lines 2-4 conditions 1-3 HOLD (3: the control differs); 5 determinism both sides; 6 INFO CTLmt vs ONmt; 7 the NEXT line" "[[ \"\$(V)\" == 'OCQ EXACT (bit-exact against the current pool: (1) OFF = ON byte-identical - '*'(3) the control OFF vs CTLmt first differs at '*'determinism OFF = OFFrep, ON = ONrep) | STRATA_IQ_MT_MIN=1 only on the control arms CTLmt / ONmt'* ]] && [[ \"\$(VN 2)\" == 'CONDITION 1 ('*'): HOLDS (byte-identical, '*' | OFF vs ON: BYTE-IDENTICAL'* ]] && [[ \"\$(VN 3)\" == 'CONDITION 2 ('*'): HOLDS (byte-identical, '*' | FXoff vs FXon: BYTE-IDENTICAL'* ]] && [[ \"\$(VN 4)\" == 'CONDITION 3 ('*'): HOLDS (they first differ at '*'| OFF vs CTLmt: DIFFER - first at '* ]] && [ \"\$(VN 5)\" = 'PREMISE determinism OFF vs OFFrep identical; ON vs ONrep identical' ] && [[ \"\$(VN 6)\" == 'INFO CTLmt vs ONmt: BYTE-IDENTICAL'* ]] && [ \"\$(VN 7)\" = \"$NEXTL\" ]"
chk "A before begin: the window (54 min), the rules' selftest, CONFIG CHECK OK (9 arms), the pins on the real r26 P2 (PINS3), rules frozen, the window again (49 min: WORST_OVER 17); both builds' gates PASS" "b=\$(line_of $O/summary.txt 'mock port_gap4: gap open'); for p in 'the working window: a 54-min run' 'gateocq selftest: [0-9]* checks, 0 failure' 'CONFIG CHECK OK: 9 arms' 'rules frozen' 'the working window: a 49-min run'; do x=\$(line_of $O/summary.txt \"\$p\"); [ -n \"\$x\" ] && [ \$x -lt \$b ] || exit 1; done; grep -q '^pins PASS r26-port0217-s2.json: all 35 pins and all 4 keys (PINS3' $O/gates.txt && grep -q '^cfg PASS' $O/gates.txt && grep -q '^reqplan PASS' $O/gates.txt && for k in build_rr buildopts_rr build_rron buildopts_rron; do grep -q \"^\$k PASS\" $O/gates.txt || exit 1; done"
chk "A port_gap4 begin once, end once; the gap closed" "[ \$(nbeg) = 1 ] && [ \$(nend) = 1 ] && [ ! -e $M/lockpid ] && [ ! -e $M/hold ]"
chk "A the order: RECL, the required replays OFF OFFrep ON ONrep CTLmt FXoff FXon, then the optional ONmt - 9 starts" "grep -oE 'server gocq[0-9]+-[A-Za-z]+ ' $O/summary.txt | sed -E 's/^server gocq[0-9]+-//; s/ \$//' | tr '\n' ',' | grep -qx '$ORDER'"
chk "A every start's env / line / rec / fault PASS (36), every replay's fid / rows / same PASS (24); fix_FIX PASS 7 of 7; no void / foreign / fatal / rc / swap / mem / timeout" "[ \$(grep -cE '^(env|line|rec|fault)_(RECL|OFF|OFFrep|ON|ONrep|CTLmt|FXoff|FXon|ONmt) PASS' $O/gates.txt) = 36 ] && [ \$(grep -cE '^(fid|rows|same)_(OFF|OFFrep|ON|ONrep|CTLmt|FXoff|FXon|ONmt) PASS' $O/gates.txt) = 24 ] && grep -q '^fix_FIX PASS FIXTURES OK: 7 of 7 forced rejections' $O/gates.txt && ! grep -qE '^(void|foreign|fatal|rc|swap|mem|timeout)_' $O/gates.txt"
chk "A the arms' configs: the frozen form and P3's STRATA_POOL_DEP=1 on every arm, STRATA_IQ_MT_MIN=1 on CTLmt / ONmt only; the ON arms on engine-r26p0217rr-ocq; envchk pinned each arm's own engine sha and named the mt rule" "for t in RECL $REPL; do c=$O/configs/\$t.json; $PY -c \"import json, sys; c = json.load(open(sys.argv[1])); t = sys.argv[2]; a = c['args']; e = c['env']; ok = a[a.index('--pcie-frac') + 1] == '0' and a[a.index('--adapt-swaps') + 1] == '0' and a[a.index('--expert-cache') + 1] == '2500' and e['STRATA_ADAPT_FETCH'] == '0' and e['STRATA_POOL_DEP'] == '1' and (e.get('STRATA_IQ_MT_MIN') == '1') == (t in ('CTLmt', 'ONmt')) and c['exe'].endswith('engine-r26p0217rr-ocq/strata') == (t in ('ON', 'ONrep', 'FXon', 'ONmt')); raise SystemExit(0 if ok else 1)\" \$c \$t || exit 1; done; ! grep -q STRATA_WINDOW_FAULT $O/configs/*.json && grep -q 'fw/FX.wrec' $O/configs/FXon.json && grep -q 'rec/RECL.wrec' $O/configs/ON.json && grep -q '^env_ON PASS ENGINE OK (ON): 1 engine, binary fedcbafedcba,.*STRATA_IQ_MT_MIN unset (the served rule) and STRATA_POOL_DEP=1' $O/gates.txt && grep -q '^env_OFF PASS ENGINE OK (OFF): 1 engine, binary abcdefabcdef,' $O/gates.txt && grep -q '^env_CTLmt PASS ENGINE OK (CTLmt): .*STRATA_IQ_MT_MIN=1 (the control.s mt mode)' $O/gates.txt"
chk "A the twin pairs written after port_gap4.sh end: det_off / det_on / exact / exact_fx PASS, control FAIL (it must differ), the INFO pair" "for k in det_off det_on exact exact_fx; do grep -q \"^twin_\$k PASS\" $O/gates.txt || exit 1; done; grep -q '^twin_control FAIL' $O/gates.txt && grep -q '^twin_info_mt INFO' $O/gates.txt && [ \$(line_of $O/summary.txt 'port_gap4.sh end: the daily back') -lt \$(line_of $O/summary.txt 'twins:') ]"
chk "A every test server got PAID_SEARCH_KIND=test and no run id; 9 servers; nothing to NOTES.md / ntfy / alert; the engine logs only in scratch/mock; the GPU watch ran" "for f in $M/paid-env-gocq*.txt; do grep -qx 'PAID_SEARCH_KIND=test' \$f && ! grep -q 'PAID_SEARCH_RUN' \$f || exit 1; done; [ \$(ls $M/paid-env-gocq*.txt | wc -l) = 9 ] && grep -q 'mock: would add to NOTES.md' $O/summary.txt && grep -q 'would send the ntfy note: OCQ exactness gate done - OCQ EXACT' $O/summary.txt && [ -s $M/logs/engine-gocq-ON.log ] && ! [ $WS/logs/r26/gateocq -nt $STAMP ] && [ \$(cat $M/nvsmi.count) -gt 8 ]"

setup; run NE1 MOCK_NONDET_ARM=ON,ONrep,FXon
chk "NE1 the ON pool moves one row on every ON arm (deterministically): OCQ NOT EXACT naming condition 1 (OFF vs ON) and condition 2, the NLL + KL rule named; lines 2 and 3 DOES NOT HOLD, line 4 HOLDS" "[ $RC = 0 ] && [[ \"\$(V)\" == 'OCQ NOT EXACT (condition 1: OFF vs ON first differ at '*'; condition 2: FXoff vs FXon first differ at '*'the NLL + KL rule (Karl 11-23)'* ]] && [[ \"\$(VN 2)\" == *'): DOES NOT HOLD (they first differ at '* ]] && [[ \"\$(VN 3)\" == *'): DOES NOT HOLD (they first differ at '* ]] && [[ \"\$(VN 4)\" == *'): HOLDS ('* ]]"
setup; run NE2 MOCK_NONDET_ARM=FXon
chk "NE2 only the fixture twin moves (FXon): OCQ NOT EXACT (condition 2 alone)" "[[ \"\$(V)\" == 'OCQ NOT EXACT (condition 2: FXoff vs FXon first differ at '* ]]"
setup; run BC MOCK_BLINDCTL=1
chk "BC the control does not move (the mt mode changes nothing): OCQ NOT DECIDED (blind ...), condition 3 DOES NOT HOLD - never EXACT" "[[ \"\$(V)\" == 'OCQ NOT DECIDED (blind: the negative control byte-identical'* ]] && [[ \"\$(VN 4)\" == *'): DOES NOT HOLD (byte-identical'* ]]"
setup; run BX MOCK_BLINDCTL=1 MOCK_NONDET_ARM=ON,ONrep,FXon
chk "BX a blind control but ON differs: OCQ NOT EXACT (a difference that was seen needs no control)" "[[ \"\$(V)\" == 'OCQ NOT EXACT (condition 1: '* ]]"
setup; run PD MOCK_NONDET_ARM=ONrep
chk "PD ONrep differs from ON with nothing changed: OCQ NOT DECIDED (premise: determinism: ON vs ONrep differ ...)" "[[ \"\$(V)\" == 'OCQ NOT DECIDED (premise: determinism: ON vs ONrep differ'* ]]"
setup; run PO MOCK_NONDET_ARM=OFFrep
chk "PO OFFrep differs from OFF: OCQ NOT DECIDED (premise: determinism: OFF vs OFFrep differ ...)" "[[ \"\$(V)\" == 'OCQ NOT DECIDED (premise: determinism: OFF vs OFFrep differ'* ]]"
setup; run LM MOCK_MISMATCH_AT=ON
chk "LM (review 11-30 MUST) a MISMATCH line in ON's engine log (a harness stop: the replay forces the rows): line_ON FAIL -> OCQ NOT AVAILABLE (ON: line_ON FAIL), never NOT EXACT" "grep -q '^line_ON FAIL .*MISMATCH' $O/gates.txt && [[ \"\$(V)\" == 'OCQ NOT AVAILABLE (ON: line_ON FAIL'* ]]"
setup; run NM MOCK_MISMATCH_AT=OFF
chk "NM a MISMATCH line in OFF's engine log: line_OFF FAIL -> OCQ NOT AVAILABLE (OFF: line_OFF FAIL), never NOT EXACT" "grep -q '^line_OFF FAIL .*MISMATCH' $O/gates.txt && [[ \"\$(V)\" == 'OCQ NOT AVAILABLE (OFF: line_OFF FAIL'* ]]"
setup; run SX MOCK_FAKE_SHA_ON=abcdefabcdef
chk "SX an ON arm served by the OFF binary: env_ON FAIL (binary abcdefabcdef is not the pinned fedcbafedcba) -> OCQ NOT AVAILABLE (ON: env_ON ...)" "grep -q '^env_ON FAIL .*binary sha256 abcdefabcdef is not the pinned fedcbafedcba' $O/gates.txt && [[ \"\$(V)\" == 'OCQ NOT AVAILABLE (ON: env_ON, '* ]]"
setup; run MT MOCK_NOMT_AT=CTLmt
chk "MT the control's engine started without STRATA_IQ_MT_MIN=1: env_CTLmt FAIL naming its mt mode -> NOT AVAILABLE (CTLmt: env_CTLmt ...); its client never ran" "grep -q '^env_CTLmt FAIL .*STRATA_IQ_MT_MIN=unset in the engine: not the control.s mt mode' $O/gates.txt && [[ \"\$(V)\" == 'OCQ NOT AVAILABLE (CTLmt: env_CTLmt'* ]] && [ ! -s $O/req/CTLmt/rec.jsonl ]"
setup; run MS MOCK_NOMTSRV_AT=ON
chk "MS ON's server with STRATA_IQ_MT_MIN=1 (not the served rule): env_ON FAIL (server ...) -> NOT AVAILABLE (ON: env_ON ...)" "grep -q '^env_ON FAIL .*server STRATA_IQ_MT_MIN=1: not the served rule' $O/gates.txt && [[ \"\$(V)\" == 'OCQ NOT AVAILABLE (ON: env_ON'* ]]"
setup; run NX MOCK_NOX_ARM=FXon
chk "NX FXon's record without its X lines: rows_FXon FAIL -> OCQ NOT AVAILABLE (FXon: rows_FXon FAIL ...)" "grep -q '^rows_FXon FAIL ROWS INCOMPLETE' $O/gates.txt && [[ \"\$(V)\" == 'OCQ NOT AVAILABLE (FXon: rows_FXon FAIL'* ]]"
setup; run NL MOCK_K7_ARM=CTLmt
chk "NL CTLmt's L lines of 7 ids: rows_CTLmt FAIL -> NOT AVAILABLE naming it" "grep -q '^rows_CTLmt FAIL .*of 7 ids (want 8)' $O/gates.txt && [[ \"\$(V)\" == 'OCQ NOT AVAILABLE (CTLmt: rows_CTLmt FAIL'* ]]"
setup; run NP MOCK_PROBE_AT=ONrep
chk "NP a PCIe probe line in ONrep (the share not pinned): line_ONrep FAIL -> NOT AVAILABLE" "grep -q '^line_ONrep FAIL .*PCIe probe' $O/gates.txt && [[ \"\$(V)\" == 'OCQ NOT AVAILABLE (ONrep: line_ONrep'* ]]"
setup; run NV MOCK_ENVFAULT_AT=ON
chk "NV a fault behind ON's config in its engine: env_ON FAIL (set behind the config) -> NOT AVAILABLE; ON's client never ran" "grep -q '^env_ON FAIL .*STRATA_WINDOW_FAULT=norollback set behind the config' $O/gates.txt && [[ \"\$(V)\" == 'OCQ NOT AVAILABLE (ON: env_ON'* ]] && [ ! -s $O/req/ON/rec.jsonl ]"
setup; run NS MOCK_SLOTS_AT=FXon
chk "NS another slot count on FXon: NOT AVAILABLE (the slot counts differ ...)" "[[ \"\$(V)\" == 'OCQ NOT AVAILABLE ('*'the slot counts differ between the starts'* ]]"
setup; run NF MOCK_NOLOOKUP=1
chk "NF a RECL without lookup windows: fix_FIX FAIL (NOT COVERED: lookup depth 7), no further GPU step after RECL, NOT AVAILABLE" "grep -q '^fix_FIX FAIL NOT COVERED: 6 of 7 forced rejections (lookup ' $O/gates.txt && [ \$(grep -c 'server gocq[0-9]*-' $O/summary.txt) = 1 ] && [[ \"\$(V)\" == 'OCQ NOT AVAILABLE ('* ]]"
setup; run CF MOCK_CLIENT_FAIL_AT=OFFrep MOCK_FATAL_AT=-ONrep
chk "CF OFFrep's client fails (rc_OFFrep) and ONrep's server log has an engine restart (fatal_ONrep): NOT AVAILABLE naming both; the gap went on" "grep -q '^rc_OFFrep FAIL' $O/gates.txt && grep -q '^fatal_ONrep FAIL' $O/gates.txt && [[ \"\$(V)\" == 'OCQ NOT AVAILABLE ('*'OFFrep: '*'ONrep: '* ]] && grep -q 'server gocq[0-9]*-FXon ' $O/summary.txt"
setup; run SW MOCK_SWAP_AT=-CTLmt
chk "SW VmSwap during CTLmt (the standing swap rule): swap_CTLmt FAIL -> NOT AVAILABLE (CTLmt: swap_CTLmt FAIL)" "grep -q '^swap_CTLmt FAIL VmSwap > 0 during CTLmt: peak 2048 kB' $O/gates.txt && [[ \"\$(V)\" == 'OCQ NOT AVAILABLE (CTLmt: swap_CTLmt FAIL'* ]]"
setup; run SW2 MOCK_SWAP_AT=-ONrep
chk "SW2 (re-review 11-30) VmSwap during ONrep, an ON arm whose engine runs from the ON folder: swap_ONrep FAIL -> NOT AVAILABLE (ONrep: swap_ONrep FAIL)" "grep -q '^swap_ONrep FAIL VmSwap > 0 during ONrep: peak 2048 kB' $O/gates.txt && [[ \"\$(V)\" == 'OCQ NOT AVAILABLE (ONrep: swap_ONrep FAIL'* ]]"
setup; run DM MOCK_DEADLINE_AT=ONrep
chk "DM the deadline reached before the required arm ONrep: ONrep skipped, NO further GPU step (no CTLmt / FXoff / FXon / ONmt server), the later arms' skip lines, the daily back" "grep -q '^skip_ONrep INFO' $O/gates.txt && ! grep -qE 'server gocq[0-9]+-(CTLmt|FXoff|FXon|ONmt) ' $O/summary.txt && for t in CTLmt FXoff FXon; do grep -q \"^skip_\$t INFO not run: the required arm ONrep did not start\" $O/gates.txt || exit 1; done; [ \$(nend) = 1 ] && [[ \"\$(V)\" == 'OCQ NOT AVAILABLE (ONrep: skipped'* ]]"
setup; run DL GOCQ_MAX_MIN=0
chk "DL a 0-min deadline: the gap opens and closes, every step skipped -> NOT AVAILABLE, end once" "[ $RC = 0 ] && [ \$(nbeg) = 1 ] && [ \$(nend) = 1 ] && [[ \"\$(V)\" == 'OCQ NOT AVAILABLE ('* ]]"
setup; run S2 MOCK_S2=$M/s2-forkon.json
chk "S2 a stage-2 config that is not its recipe (the fork back on): a hard refusal (exit 6), no begin" "[ $RC = 6 ] && [ \$(nbeg) = 0 ] && grep -qE \"the gate's configs do not check out|the port's pins are not in P2\" $O/result.txt"
setup; run SM MOCK_S2=$M/s2-mt.json
chk "SM a P2 that sets STRATA_IQ_MT_MIN=1 (the served config must keep upstream's rule): a hard refusal (exit 6), the configs FAIL naming it first, no begin" "[ $RC = 6 ] && [ \$(nbeg) = 0 ] && grep -q '^cfg FAIL CONFIG CHECK FAILED: P2 sets STRATA_IQ_MT_MIN=1' $O/gates.txt"
setup; run RM MOCK_R_MISSING=1
chk "RM the OFF diagnostic engine missing: exit 6, no begin" "[ $RC = 6 ] && [ \$(nbeg) = 0 ] && grep -q 'engine-r26p0217rr/strata is missing' $O/result.txt"
setup; run RN MOCK_RON_MISSING=1
chk "RN (ocq) the ON engine missing: exit 6, no begin" "[ $RC = 6 ] && [ \$(nbeg) = 0 ] && grep -q 'engine-r26p0217rr-ocq/strata is missing' $O/result.txt"
setup; run RO MOCK_RON_OFF=1
chk "RO (ocq) an ON build whose cache does not say OWN_CPU_QUANT ON: exit 6, no begin" "[ $RC = 6 ] && [ \$(nbeg) = 0 ] && grep -q 'the ON build is not the recorded OWN_CPU_QUANT=ON diag build' $O/result.txt"
setup; run NO MOCK_NOFAULTS=1
chk "NO an OFF build without STRATA_DIAG_FAULTS=ON: exit 6, no begin" "[ $RC = 6 ] && [ \$(nbeg) = 0 ] && grep -q 'build-rr is not the diagnostic build' $O/result.txt"
setup; run WE MOCK_NOW="2026-11-21 10:00"
chk "WE Saturday: busy (exit 1), no begin" "[ $RC = 1 ] && [ \$(nbeg) = 0 ] && grep -q 'not inside 07:00-18:00 of a weekday' $O/result.txt"
setup; run WL MOCK_NOW="2026-11-18 17:20"
chk "WL Wed 17:20 (the 54-min run would end past 18:00): busy, no begin" "[ $RC = 1 ] && [ \$(nbeg) = 0 ] && grep -q 'outside the working window' $O/result.txt"
setup; run WB MOCK_BEGIN_NOW="2026-11-18 17:30"
chk "WB the window closed while begin waited (PG_MAY_START said no): busy, no lock, the hold lifted, 8080 untouched" "[ $RC = 1 ] && [ \$(nbeg) = 1 ] && [ \$(nend) = 0 ] && [ ! -e $M/lockpid ] && [ ! -e $M/hold ] && grep -q 'outside the working window: it closed while port_gap4.sh begin waited' $O/result.txt"
setup; run K MOCK_BUILD_ACTIVE=1
chk "K a build unit active: exit 1 (busy), no begin" "[ $RC = 1 ] && [ \$(nbeg) = 0 ] && grep -q 'a build unit .* is still active' $O/result.txt"
setup; sleep 600 > /dev/null 2>&1 < /dev/null & SP=$!; echo $SP > $M/lockpid; run J; kill $SP 2> /dev/null; rm -f $M/lockpid
chk "J another gap holds the lock: exit 1 (busy), no begin" "[ $RC = 1 ] && [ \$(nbeg) = 0 ] && grep -q 'another gap holds the test lock' $O/result.txt"
setup; mkdir -p $O; echo keep > $O/marker; bash -c 'exec -a gap-gateocq-fake sleep 600' > /dev/null 2>&1 < /dev/null & FP=$!; sleep 0.3; echo $FP > $M/driver.pid
run I; kill $FP 2> /dev/null
chk "I a second instance exits 9 and touches nothing" "[ $RC = 9 ] && [ -s $M/out-I/marker ] && [ \"\$(cat $M/driver.pid)\" = $FP ] && [ \$(nbeg) = 0 ] && grep -q 'another gap-gateocq.sh (pid $FP) ' $M/I.out"
rm -f $M/driver.pid
FIND='{"repos": {"unsloth/Qwen4-Flash-GGUF": {"kind": "Flash", "access": {"private": false, "gated": false}, "weights": {"a.gguf": 1}}}}'
setup; echo "$FIND" > $M/state.json; run H
chk "H the priority hold before the gap: exit 8, no begin" "[ $RC = 8 ] && [ \$(nbeg) = 0 ] && grep -q '^HELD by the priority rule' $O/result.txt"
setup; run KE MOCK_KERR_AT=-ONrep
chk "KE a kernel error during ONrep: the engine killed at once, exit 3, no later start, the daily back, the marker kept, NOT AVAILABLE (stopped ...)" "[ $RC = 3 ] && ! alive $M/kerr-engine.pid && [ -e $M/kernel_error ] && ! grep -qE 'server gocq[0-9]+-(CTLmt|FXoff|FXon|ONmt) ' $O/summary.txt && [ \$(nend) = 1 ] && [[ \"\$(V)\" == 'OCQ NOT AVAILABLE ('*'stopped ('* ]]"
setup; run N MOCK_ENGINES_LEFT=1
chk "N engines left after 8080 stopped: exit 5, the gap closed, nothing run" "[ $RC = 5 ] && [ \$(nbeg) = 1 ] && [ \$(nend) = 1 ] && grep -q '^not run: engines still running after 8080 stopped' $O/result.txt"
setup; run K2 MOCK_END_FAIL=1
chk "K2 port_gap4.sh end fails: exit 4, an alert, the decision written" "[ $RC = 4 ] && grep -q '^port_gap4.sh end FAILED' $O/result.txt && [ -s $O/decision.txt ] && grep -q 'would alert: OCQ exactness gate' $O/summary.txt"
setup; bgrun T $O/summary.txt 'server gocq[0-9]+-CTLmt ' MOCK_SLEEP_AT=-CTLmt MOCK_SLEEP_S=4
chk "T a signal during a server run: exit 7, INTERRUPTED, the gap may still be open, no end, 8080's state named" "[ $RC = 7 ] && grep -q '^INTERRUPTED: the gap may still be open (tmp/port-gap.lockpid)' $O/result.txt && [ \$(nend) = 0 ]"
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
  env GTS_DRIVER=$ST/drv.sh GTS_BUILD_UNITS="gocq-mock-no-such-unit gocq-mock-no-such-unit2" GTS_LOCKPID=$M/lockpid GTS_LOG=$ST/starter.log \
      GTS_COPIES=$ST/copies GTS_RESULT=$ST/result.txt GTS_POLL_S=1 GTS_RETRY_S=1 GTS_SETTLE_S=0 GTS_NOTIFY=$ST/notify.sh \
      "$@" timeout 120 bash $GD/gate-start.sh > $ST/$n.out 2>&1; RC=$?
  cp $ST/starter.log $ST/$n.log 2> /dev/null
  echo "--- starter $n: rc $RC"
}
ready() { echo "reviewed by mock: sha256 $(sha $ST/drv.sh), rules $(sha $GD/gateocq_rules.py), fwfx $(sha $GD/fwfx.py), fwh $(sha $WS/work/r24/gaps/fw_harness.py), r24 $(sha $WS/work/r24/gaps/r24_rules.py), s2b $(sha $WS/work/r25/gate-0216s2b/gate0216s2b_rules.py), mkid $(sha $WS/work/r26/gate-0217id/make_configs0217id.py), g17id $(sha $WS/work/r26/gate-0217id/gate0217id_rules.py), switch $(sha $WS/work/r23/switch-gap/switch_rules.py), cr $(sha $WS/work/r23/confirm-0213/confirm0213_rules.py), dclient $(sha $WS/work/r23/confirm-0213/confirm_client.py), s2a $(sha $S2AREAL), s2 $(sha $S2REAL), build $(sha $WS/results/r26/port/build-r26p0217rrocq.sh), starter $(sha $GD/gate-start.sh)" > $ST/drv.sh.ready; }
setup; rm -f $ST/drv.sh.ready; srun S1 busy1
chk "S1 no .ready -> exit 6, an alert, no try" "[ $RC = 6 ] && grep -q 'OCQ exactness gate not started' $ST/notify.log && [ ! -e $ST/count ]"
setup; ready; sed -i 's/, fwfx [0-9a-f]*//' $ST/drv.sh.ready; srun S1b busy1
chk "S1b a .ready without fwfx.py's sha -> exit 6, no try" "[ $RC = 6 ] && [ ! -e $ST/count ]"
setup; ready; sed -i 's/, s2b [0-9a-f]*//' $ST/drv.sh.ready; srun S1c busy1
chk "S1c a .ready without gate 2B's rules' sha -> exit 6, no try" "[ $RC = 6 ] && [ ! -e $ST/count ]"
setup; ready; sed -i 's/, starter [0-9a-f]*//' $ST/drv.sh.ready; srun S1d busy1
chk "S1d a .ready without the starter's own sha -> exit 6, no try" "[ $RC = 6 ] && [ ! -e $ST/count ]"
setup; ready; sed -i 's/, g17id [0-9a-f]*//' $ST/drv.sh.ready; srun S1e busy1
chk "S1e (r26) a .ready without the identity gate's rules' sha -> exit 6, no try" "[ $RC = 6 ] && [ ! -e $ST/count ]"
setup; ready; sleep 600 > /dev/null 2>&1 < /dev/null & SP=$!; echo $SP > $M/lockpid; ( sleep 3; kill $SP; rm -f $M/lockpid ) & srun S2 busy1
chk "S2 waited for the open gap to close, busy once, then done: 2 tries, exit 0" "[ $RC = 0 ] && [ \$(cat $ST/count) = 2 ] && grep -q 'a gap open: yes' $ST/S2.log && [ \$(ls $ST/copies | wc -l) = 2 ]"
setup; ready; srun S3 hold
chk "S3 the priority hold is final: 1 try, exit 8" "[ $RC = 8 ] && [ \$(cat $ST/count) = 1 ] && grep -q 'priority rule (final' $ST/S3.log"
setup; ready; srun S4 busy GTS_RETRY_FOR_S=4
chk "S4 busy past the retry window: exit 1, an alert, more than 1 try" "[ $RC = 1 ] && [ \$(cat $ST/count) -ge 2 ] && grep -q 'stayed busy' $ST/notify.log"
setup; ready; srun S5 noresult
chk "S5 the driver ended without a result line: exit 3, an alert, no retry" "[ $RC = 3 ] && [ \$(cat $ST/count) = 1 ] && grep -q 'without a result' $ST/notify.log"
setup; ready; srun S7 engines
chk "S7 engines left after 8080 stopped (exit 5): an alert, no retry" "[ $RC = 5 ] && [ \$(cat $ST/count) = 1 ] && grep -q 'OCQ exactness gate not run' $ST/notify.log"
setup; ready; srun S8 other
chk "S8 another driver instance (exit 9): an alert, no retry" "[ $RC = 9 ] && [ \$(cat $ST/count) = 1 ] && grep -q 'another exactness-gate driver is running' $ST/notify.log"
setup; ready; srun S9 busy1 GTS_TEST_CORRUPT_SNAPSHOT=1
chk "S9 a snapshot that is not the reviewed file: exit 6, no try" "[ $RC = 6 ] && [ ! -e $ST/count ] && grep -q 'snapshot is not the reviewed file' $ST/notify.log"
setup; ready; echo "edited" >> $ST/drv.sh; srun S6 busy1
chk "S6 a driver edited after its review -> exit 6, no try" "[ $RC = 6 ] && [ ! -e $ST/count ]"
setup

echo "--- A decision.txt (first 14 lines, cut)"; head -14 $M/out-A/decision.txt | cut -c1-300
echo "--- A result.txt"; cut -c1-500 $M/out-A/result.txt
echo "gap-mock-test: $NCHK checks, $([ $F = 0 ] && echo 'ALL CHECKS PASSED' || echo 'FAILED')"
exit $F
