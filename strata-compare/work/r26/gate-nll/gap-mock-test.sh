#!/bin/bash
# gap-mock-test.sh - runs gap-gatenll.sh PART --mock against stubs under work/r26/gate-nll/scratch/mock, and the starter
# gate-start.sh against a stub driver, and checks their outputs (the identity gate's work/r26/gate-0217id/gap-mock-test.sh stubs,
# copied: kcheck.sh, guard.py, srv.sh, stopmon.sh, ntfy-note.py, port_gap4.sh running PG_MAY_START as the real one does,
# nvidia-smi). THE ENGINE is gatenll_rules.py's MOCK_ENGINE (the --serve stdin protocol, STRATA_LOGPOS rows in the engine's
# format; the tail-skip line when STRATA_ROUTE_TAIL_SKIP > 0; MOCK_KERR_DOC writes the kernel-error marker inside a document).
# The rules run for real: gatenll_rules.py (corpus on the real frozen corpus, mkcfg --no-sha --mock-exe from the real source
# configs - read only, run, envwatch --mock, armcheck, window on a mock clock and state file, rules, decide), afetch_rules.py
# priority (on a mock state file). Nothing outside scratch/mock is written; no real process is killed; no GPU query. Exit 0 =
# every check passed. 11-23 (Karl 11-21: the KL condition, MT): MT in cal, the part mt, the 7-line verdict (gap-mock-test.sh.before-kl).
set -u -o pipefail
WS=/home/USER/ai-speed-testing/strata-compare; GD=$WS/work/r26/gate-nll; M=$GD/scratch/mock
STAMP=$GD/scratch/mock-start.stamp; touch $STAMP
P=$WS/.venv/bin/python; PY="$P -I -B"
rm -rf $M; mkdir -p $M/bin $M/lib $M/kr $M/logs $M/slogs $M/prof $M/starter
# ---------------------------------------------------------------- the stubs
$PY -c "import importlib.util as u; s = u.spec_from_file_location('r', '$GD/gatenll_rules.py'); m = u.module_from_spec(s); s.loader.exec_module(m); open('$M/mock_engine.py', 'w').write(m.MOCK_ENGINE)"
chmod +x $M/mock_engine.py
printf '# mock guard.py LABEL -- CMD...: runs CMD\nimport subprocess, sys\na = sys.argv[1:]\nsys.exit(subprocess.call(a[a.index("--") + 1:]))\n' > $M/lib/guard.py
for x in srv.sh stopmon.sh; do printf '#!/bin/bash\necho "mock %s $*"\nexit 0\n' $x > $M/lib/$x; done
cat > $M/lib/kcheck.sh <<'EOF2'
#!/bin/bash
M=$(dirname $(dirname $(readlink -f $0)))
[ -e $M/kernel_error ] && { echo "mock KCHECK FAIL $1: kernel error seen"; exit 1; }
echo "mock kcheck ok $1"; exit 0
EOF2
printf '#!/bin/bash\nexit 0\n' > $M/lib/ntfy-note.py
cat > $M/kr/port_gap4.sh <<'EOF2'
#!/bin/bash
# mock port_gap4.sh begin WHAT | end: PG_MAY_START right before the lock (its "no" = exit 75, no lock), a lock holder (sleep), the hold
M=$(dirname $(dirname $(readlink -f $0)))
case $1 in
  begin) echo "begin $2" >> $M/pg4.log
         if [ -n "${PG_MAY_START:-}" ]; then bash -c "$PG_MAY_START" > /dev/null 2>&1 || { echo "mock port_gap4: PG_MAY_START said no - not opened"; exit 75; }; fi
         echo "phase 4 gap: $2 (since mock)" > $M/hold
         sleep 600 > /dev/null 2>&1 < /dev/null & echo $! > $M/lockpid; echo "mock port_gap4: gap open";;
  end) echo "end" >> $M/pg4.log
       kill $(cat $M/lockpid) 2> /dev/null; rm -f $M/lockpid $M/hold; echo "mock port_gap4: served build back";;
esac
EOF2
cat > $M/bin/nvidia-smi <<'EOF2'
#!/bin/bash
M=$(dirname $(dirname $(readlink -f $0))); n=$(( $(cat $M/nvsmi.count 2> /dev/null || echo 0) + 1 )); echo $n > $M/nvsmi.count
exit 0
EOF2
chmod +x $M/lib/*.sh $M/kr/*.sh $M/bin/nvidia-smi
CLEAR='{"repos": {"Qwen/Qwen4-Flash": {"kind": "Flash", "access": {"private": false, "gated": "manual"}, "weights": {"model-00001.safetensors": 1}}}, "polls": 3, "last_poll": "mock"}'
FIND='{"repos": {"unsloth/Qwen4-Flash-GGUF": {"kind": "Flash", "access": {"private": false, "gated": false}, "weights": {"a.gguf": 1}, "first_seen": "mock"}}, "polls": 9, "last_poll": "mock"}'
# ---------------------------------------------------------------- the driver scenarios
F=0; NCHK=0
chk() { NCHK=$((NCHK + 1)); if eval "$2"; then echo "  ok   $1"; else echo "  FAIL $1"; F=1; fi; }
setup() {   # a clean mock state (keep=cal: the calibration's outputs stay for the cand scenarios)
  [ -s $M/lockpid ] && kill $(cat $M/lockpid) 2> /dev/null
  rm -f $M/pg4.log $M/lockpid $M/hold $M/nvsmi.count $M/gatenll-priority-done $M/driver.pid $M/kernel_error
  [ "${1:-}" = keep ] || rm -rf $M/out-cal
  rm -rf $M/logs $M/slogs $M/prof $M/rb-cache $M/out-cand; mkdir -p $M/logs $M/slogs $M/prof
  echo "$CLEAR" > $M/state.json; echo '[]' > $M/ww.json
}
run() {   # run NAME PART [VAR=VALUE ...]: the driver in mock mode -> $M/NAME.out, rc in RC, its outputs copied to $M/res-NAME
  local n=$1 pt=$2; shift 2
  env "$@" timeout 1200 bash $GD/gap-gatenll.sh $pt --mock > $M/$n.out 2>&1; RC=$?
  rm -rf $M/res-$n; cp -r $M/out-$pt $M/res-$n 2> /dev/null
  echo "--- scenario $n ($pt): driver rc $RC"
}
nbeg() { grep -c '^begin' $M/pg4.log 2> /dev/null || echo 0; }
nend() { grep -c '^end' $M/pg4.log 2> /dev/null || echo 0; }
line_of() { grep -n -m1 -E "$2" $1 2> /dev/null | cut -d: -f1 || echo 0; }

setup; run E1 calx
chk "E1 a bad part: exit 2, nothing run" "[ $RC = 2 ] && grep -q 'usage: gap-gatenll.sh cal|cand' $M/E1.out && [ \$(nbeg) = 0 ]"
setup; run W cal MOCK_NOW="2026-11-21 10:00"
chk "W Saturday (outside the working window): busy (exit 1), not started, no begin" "[ $RC = 1 ] && grep -q '^not started (busy): outside the working window' $M/res-W/result.txt && [ \$(nbeg) = 0 ]"
setup; echo "$FIND" > $M/state.json; run H cal
chk "H open Qwen4 Flash weights found: HELD by the priority rule (exit 8), no begin" "[ $RC = 8 ] && grep -q '^HELD by the priority rule' $M/res-H/result.txt && [ \$(nbeg) = 0 ]"
setup; run C0 cand
chk "C0 cand before any calibration: a hard refusal (exit 6), no begin" "[ $RC = 6 ] && grep -q 'has not said CALIBRATED' $M/res-C0/result.txt && [ \$(nbeg) = 0 ]"
setup; run M0 mt
chk "M0 mt before any calibration: a hard refusal (exit 6), no begin" "[ $RC = 6 ] && grep -q 'has not said CALIBRATED.*mt does not run' $M/res-M0/result.txt && [ \$(nbeg) = 0 ]"
setup; run A cal
O=$M/res-A
chk "A cal: done (exit 0), one begin and one end, CALIBRATED (POS PASS, NEG FAIL)" "[ $RC = 0 ] && [ \$(nbeg) = 1 ] && [ \$(nend) = 1 ] && head -1 $O/verdict.txt | grep -q '^NLL GATE CALIBRATION: CALIBRATED' && grep -q '\"verdict\": \"CALIBRATED\"' $O/decision.json"
chk "A every arm in order REF ST B MT POS NEG: the engine as configured (envwatch PASS) and counted (armcheck PASS)" "for a in REF ST B MT POS NEG; do grep -q \"^env_\$a PASS\" $O/gates.txt && grep -q \"^arm_\$a PASS\" $O/gates.txt || exit 1; done; [ \$(line_of $O/summary.txt 'arm REF ') -lt \$(line_of $O/summary.txt 'arm MT ') ] && [ \$(line_of $O/summary.txt 'arm MT ') -lt \$(line_of $O/summary.txt 'arm NEG ') ]"
chk "A NEG's tail-skip line was seen; no other arm's; every arm 98354 tokens, 0 reused" "grep -q '^arm_NEG PASS NEG: 24 documents, 98354 tokens.*tail skip' $O/gates.txt && grep -q '^arm_REF PASS REF: 24 documents, 98354 tokens, every row checked, 0 reused' $O/gates.txt"
chk "A the rules frozen before the gap; the decision after port_gap4.sh end; the lock sweep before it" "[ -s $O/rules.txt ] && [ \$(line_of $O/summary.txt 'rules frozen into') -lt \$(line_of $O/summary.txt 'gap open') ] && [ \$(line_of $O/summary.txt 'lock sweep before the end') -lt \$(line_of $O/summary.txt 'port_gap4.sh end: the daily back') ] && [ \$(line_of $O/summary.txt 'port_gap4.sh end: the daily back') -lt \$(line_of $O/summary.txt 'NLL GATE CALIBRATION') ]"
chk "A the configs: 9 arms from the real sources, the mock engine as exe; nothing to NOTES.md / ntfy / alert (mock); no real engine log written" "[ \$(ls $O/configs/*.json | wc -l) = 10 ] && grep -q 'mock: would add to NOTES.md' $O/summary.txt && grep -q 'would send the ntfy note: the NLL gate done - NLL GATE CALIBRATION: CALIBRATED' $O/summary.txt && ! [ $WS/logs/r26/gatenll -nt $STAMP ] && [ \$(cat $M/nvsmi.count) -gt 3 ]"
chk "A verdict.txt: 7 lines (the bands, the NLL rule, the KL condition, leave-one-out, KL INFO), NOTHING SWITCHES last" "[ \$(wc -l < $O/verdict.txt) = 7 ] && sed -n 2p $O/verdict.txt | grep -q '^BAND (NLL) max(|d_ST|.*|d_MT|.*BAND (KL) max(KL_ST .*KL_MT ' && sed -n 4p $O/verdict.txt | grep -q '^KL CONDITION.*POS PASS.*NEG FAIL' && sed -n 5p $O/verdict.txt | grep -q '^INFO leave-one-out' && tail -1 $O/verdict.txt | grep -q '^NOTHING SWITCHES'"
chk "A line 1 names how NEG was caught (the NLL rule and the KL condition); MT acted (its rows differ from B's)" "head -1 $O/verdict.txt | grep -q 'fails both: the NLL rule through .* and the KL condition' && grep -q '\"positions_differ\": [1-9]' $O/decision.json"
setup keep; run B cand
O=$M/res-B
chk "B cand after cal: done, CAND PASS, the ANCHOR byte-identical, the fork's own effect reported" "[ $RC = 0 ] && head -1 $O/verdict.txt | grep -q '^NLL GATE: CAND PASS' && grep -q 'ANCHOR byte-identical' $O/verdict.txt && grep -q 'the fork.s own effect' $O/verdict.txt"
chk "B arms ANCHOR CAND P2 counted; the ANCHOR read 4 documents" "for a in ANCHOR CAND P2; do grep -q \"^arm_\$a PASS\" $O/gates.txt || exit 1; done; grep -q '^arm_ANCHOR PASS ANCHOR: 4 documents' $O/gates.txt"
setup keep; run T mt
O=$M/res-T
chk "T mt after cal: done (exit 0), one begin / one end, MT MEASURED, the ANCHOR byte-identical, MT acted, the calibration with it named" "[ $RC = 0 ] && [ \$(nbeg) = 1 ] && [ \$(nend) = 1 ] && head -1 $O/verdict.txt | grep -q '^NLL GATE MT POINT: MEASURED (the ANCHOR byte-identical; MT acted: [1-9]' && head -1 $O/verdict.txt | grep -q 'the calibration with it under these rules: CALIBRATED' && grep -q '\"verdict\": \"MT MEASURED\"' $O/decision.json"
chk "T arms ANCHOR MT counted (the ANCHOR 4 documents, MT 24); the rules frozen; the decision ran with --cal; 7 lines" "grep -q '^arm_ANCHOR PASS ANCHOR: 4 documents' $O/gates.txt && grep -q '^arm_MT PASS MT: 24 documents' $O/gates.txt && grep -q '^env_MT PASS' $O/gates.txt && [ -s $O/rules.txt ] && grep -q 'mt: cal.s stored decision CALIBRATED' $O/summary.txt && [ \$(wc -l < $O/verdict.txt) = 7 ] && ! grep -q 'arm REF ' $O/summary.txt"
setup; run D cal MOCK_TAIL_LOSS=0
chk "D the negative control does not hurt (MOCK_TAIL_LOSS=0): NOT DECIDED - BLIND" "[ $RC = 0 ] && head -1 $M/res-D/verdict.txt | grep -q 'NOT DECIDED - BLIND'"
setup; run K cal MOCK_KERR_DOC=3 MOCK_KERR_FILE=$M/kernel_error
O=$M/res-K
chk "K a kernel error inside REF: stopped at once (exit 3), end once, the part NOT DECIDED, no later arm" "[ $RC = 3 ] && grep -q '^KERNEL ERROR during the gap' $O/result.txt && [ \$(nend) = 1 ] && head -1 $O/verdict.txt | grep -q 'NOT DECIDED' && ! grep -q 'arm ST ' $O/summary.txt"
# ---------------------------------------------------------------- the starter
ST=$M/starter; mkdir -p $ST/copies
printf '#!/bin/bash\necho "stub driver $*"; mkdir -p %s/out; echo "DONE (stub)" > %s/out/result.txt; exit 0\n' $ST $ST > $ST/drv.sh
printf '#!/bin/bash\necho "$*" >> %s/notify.log\n' $ST > $ST/notify.sh; chmod +x $ST/drv.sh $ST/notify.sh
s() { sha256sum "$1" | cut -c1-12; }
mkready() { echo "reviewed (mock): part $1; sha256 $(s $ST/drv.sh), rules $(s $GD/gatenll_rules.py), corpus $(s $GD/make_corpus.py), sums $(s $GD/corpus/SHA256SUMS), rules2b $(s $WS/work/r25/gate-0216s2b/gate0216s2b_rules.py), afr $(s $WS/work/r23/afetch-gap/afetch_rules.py), ref $(s $WS/configs/r21n1.json), daily $(s $WS/configs/P028x.json), s2 $(s $WS/results/r26/port0217/r26-port0217-s2.json), starter $(s $GD/gate-start.sh)" > $ST/ready; }
gts() { env GTS_DRIVER=$ST/drv.sh GTS_READY=$ST/ready GTS_LOG=$ST/log GTS_COPIES=$ST/copies GTS_RESULT=$ST/out/result.txt GTS_LOCKPID=$ST/nolock \
        GTS_BUILD_UNITS=gnll-mock-no-such-unit GTS_POLL_S=0.1 GTS_SETTLE_S=0 GTS_RETRY_S=1 GTS_NOTIFY=$ST/notify.sh "$@" bash $GD/gate-start.sh $PT > /dev/null 2>&1; SRC=$?; }
PT=calx; gts; chk "S1 the starter with a bad part: exit 2" "[ $SRC = 2 ]"
PT=cal; rm -f $ST/ready; gts; chk "S2 the starter without a .ready: exit 6, an alert" "[ $SRC = 6 ] && grep -q 'not started' $ST/notify.log"
PT=cal; mkready cand; gts; chk "S3 a .ready for the other part: exit 6" "[ $SRC = 6 ]"
PT=cal; mkready cal; gts; chk "S4 a .ready naming part cal and every sha: the snapshot runs (exit 0)" "[ $SRC = 0 ] && grep -q 'running the snapshot' $ST/log && grep -q 'done (exit 0)' $ST/log"
PT=cal; mkready cal; gts GTS_TEST_CORRUPT_SNAPSHOT=1; chk "S5 a snapshot that is not the reviewed file: exit 6" "[ $SRC = 6 ]"
PT=mt; mkready mt; gts; chk "S6 the starter with part mt and a .ready naming part mt: the snapshot runs (exit 0)" "[ $SRC = 0 ] && grep -q 'running the snapshot .* mt ' $ST/log"
echo "gap-mock-test: $NCHK checks, $([ $F = 0 ] && echo 'ALL CHECKS PASSED' || echo 'FAILURES')"
exit $F
