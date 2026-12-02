#!/bin/bash
# gap-mock-test.sh - r26 (2026-11-23, by work/r26/gate-0217sh/scratch/make_gate0217sh.py from the reviewed
# work/r25/gate-0216s2s/gap-mock-test.sh, every change counted there: the names; the mock ctest also knows the q2n entry (a
# FAIL at q4_mid / q4_big as on v0.2.16, its output in the junit, the same output from the stub stock builds unless
# MOCK_Q2N=<row>:stockpass|differ|nostock|flaky) and logs every call's arguments (qsa_rows_bench never selected); the
# scenarios Q1-Q5 (the q2n rule), PM (a row's own minimum), the -E check; the starter's p3 and stock keys). The r25 text:
# gap-mock-test.sh - runs gap-shape0217.sh --mock against stubs under work/r26/gate-0217sh/scratch/mock, and the starter
# gate-start.sh against a stub driver, and checks their outputs. The stubs are work/r23/shape-gap/gap-mock-test.sh's (ctest with
# its --show-only listing, run.sh's guard lines, with_server.sh's env / chat / manifest files, the build trees' direct programs,
# the prep records) and work/r25/gate-0216s2b/gap-mock-test.sh's (port_gap4.sh running PG_MAY_START, kcheck.sh with the kernel
# marker, srv.sh / stopmon.sh / ntfy / nvidia-smi, fake engines named g7smock-eng for the swap rule), copied, then steered by MOCK_*:
# MOCK_PARITY_FAIL=<row>:<name> (a parity entry fails), MOCK_SERVE_FAIL=<shape> (its PLE-on start fails), MOCK_GUARD_BAD=<shape>,
# MOCK_MANIFEST_BAD=<shape>, MOCK_KERR_AT=<row> / MOCK_PRIO_AT=<row> / MOCK_SLEEP_AT=<row> (in that row's ctest run),
# MOCK_SWAP_AT=<label part> (in a served start). The rules run for real (shape_rules0217.py: cfg on the real P3, ctestlist, parity,
# guards from q4geo_synth.py's real shape table, manifest, window on a mock clock, rules, decide). Nothing outside scratch/mock is
# written; nothing real runs. Exit 0 = every check passed.
set -u -o pipefail
WS=/home/USER/ai-speed-testing/strata-compare; SG=$WS/work/r26/gate-0217sh; M=$SG/scratch/mock
P=$WS/.venv/bin/python; PY="$P -I -B"
rm -rf $M; mkdir -p $M/bin $M/lib $M/kr $M/prep $M/models $M/engines $M/prof $M/logs $M/slogs $M/starter
SHAPES="q4_mid q4_big q4_deep"
# ---- the registered tests the mock ctest knows (name program), a non-GEO entry among them (r23's list)
cat > $M/names-all.txt <<'EOF'
gguf_geometry_test gguf_geometry_test
gr_parity gr_parity
gr_multi_parity gr_multi_parity
qsa_parity qsa_parity
prefill_fused_iq_test prefill_fused_iq_test
prefill_fused_iq_test_ws prefill_fused_iq_test
prefill_fused_iq_test_q2n prefill_fused_iq_test
prefill_fused_v2_test prefill_fused_iq_test
native_expert_parity_q4_K_q8_0 native_expert_parity
cost_gate_test cost_gate_test
EOF
cat > $M/bin/ctest <<EOF
#!/bin/bash
# mock ctest: --show-only=json-v1 lists \$M/names-all.txt; a run writes a log + junit (gguf_geometry_test fails at the q4 rows, as
# upstream's known test does; *_ws skips; MOCK_PARITY_FAIL=<row>:<name> fails one more; MOCK_KERR_AT / MOCK_PRIO_AT / MOCK_SLEEP_AT=<row>)
td=""; re=""; junit=""; show=0
echo "\$*" >> $M/ctest-calls.txt   # (every call's arguments: the -E qsa_rows_bench check)
while [ \$# -gt 0 ]; do case \$1 in --test-dir) td=\$2; shift;; -R) re=\$2; shift;; -E) shift;; --output-junit) junit=\$2; shift;; --show-only=json-v1) show=1;; esac; shift; done
row=\$(basename \$td); row=\${row#build-}
q2o() {   # (v0.2.17) the q2n program's output (the real v0.2.17 lines, shortened; a random timing, masked by the rule): \$1 = the worst
  echo "prefill fused MoE (native formats) parity failed: Q2_0 / Q2_0: the int8-rounded model is further from FP32 than the ceiling of its class (no-MMQ rule) (timing)"
  echo "  (fused back to back: median 3.7\$RANDOM ms, min 3.720)"; echo "  fused output bits hash 0e60050d82bb95d9"
  echo "  sample of 96 pairs, fused vs the int8-rounded model: rel RMS 5.284e-07 worst 3.941e-06; the model vs FP32: rel RMS 1.947e-02 worst \$1"
}
if [ "\$re" = '^prefill_fused_iq_test_q2n\$' ]; then   # (v0.2.17) the q2n pair: the port's re-run or stock's (a path under stock/)
  q=\${MOCK_Q2N:-}; side=port; [[ \$td == */stock/* ]] && side=stock
  [ "\$q" = "\$row:nostock" ] && [ \$side = stock ] && { echo "stock build missing (mock)"; exit 8; }
  echo "Test project \$td"; echo "    Start 242: prefill_fused_iq_test_q2n"
  if [ \$row = flash_next ] || [ \$row = q4_deep ] || { [ "\$q" = "\$row:stockpass" ] && [ \$side = stock ]; } || { [ "\$q" = "\$row:flaky" ] && [ \$side = port ]; }; then
    echo "1/1 Test #242: prefill_fused_iq_test_q2n ....   Passed    5.10 sec"; echo; echo "100% tests passed, 0 tests failed out of 1"; exit 0; fi
  w=5.813e-01; [ "\$q" = "\$row:differ" ] && [ \$side = stock ] && w=6.001e-01
  echo "1/1 Test #242: prefill_fused_iq_test_q2n ....***Failed    5.54 sec"; q2o \$w
  echo; echo "0% tests passed, 1 tests failed out of 1"; exit 8
fi
if [ \$show = 1 ]; then
  echo -n '{"kind": "ctestInfo", "tests": ['; first=1
  while read -r n p; do [ \$first = 1 ] || echo -n ', '; first=0; echo -n "{\"name\": \"\$n\", \"command\": [\"\$td/\$p\"], \"properties\": []}"; done < $M/names-all.txt
  echo ']}'; exit 0
fi
[ "\${MOCK_KERR_AT:-}" = \$row ] && { echo "Xid 79 (mock): GPU has fallen off the bus" > $M/kernel_error; sleep 3; }
[ "\${MOCK_PRIO_AT:-}" = \$row ] && echo '{"repos": {"unsloth/Qwen4-Flash-GGUF": {"kind": "Flash", "access": {"private": false, "gated": false}, "weights": {"a.gguf": 1}}}, "polls": 9, "last_poll": "mock"}' > $M/state.json
[ "\${MOCK_SLEEP_AT:-}" = \$row ] && sleep \${MOCK_SLEEP_S:-20}
echo "Test project \$td"; i=0; tot=\$(awk '{print \$1}' $M/names-all.txt | grep -cE "\$re")
echo '<?xml version="1.0" encoding="UTF-8"?>' > \$junit; echo '<testsuite name="mock">' >> \$junit
while read -r n p; do
  echo "\$n" | grep -qE "\$re" || continue; i=\$((i + 1))
  if { [ \$row != flash_next ] && [ \$n = gguf_geometry_test ]; } || [ "\${MOCK_PARITY_FAIL:-}" = "\$row:\$n" ] || { [ \$n = prefill_fused_iq_test_q2n ] && { [ \$row = q4_mid ] || [ \$row = q4_big ]; }; }; then
    printf '%3d/%d Test  #%d: %s ....***Failed    0.40 sec\n' \$i \$tot \$i \$n; { [ \$n = prefill_fused_iq_test_q2n ] && echo "<testcase name=\"\$n\" time=\"0.4\" status=\"fail\"><failure message=\"Failed\"/><system-out>\$(q2o 5.813e-01)</system-out></testcase>" || echo "<testcase name=\"\$n\" time=\"0.4\" status=\"fail\"><failure message=\"Failed\"/></testcase>"; } >> \$junit
  elif [[ \$n == *_ws ]]; then printf '%3d/%d Test  #%d: %s ....***Skipped   0.01 sec\n' \$i \$tot \$i \$n; echo "<testcase name=\"\$n\" time=\"0.01\" status=\"notrun\"><skipped message=\"SKIP_RETURN_CODE=77\"/></testcase>" >> \$junit
  elif [ "\${MOCK_EARLY_FAIL_CUT:-}" = \$row ] && [ \$n = gr_parity ]; then   # (re-review) a real FAIL, then the run is cut
    printf '%3d/%d Test  #%d: %s ....***Failed    0.40 sec\n' \$i \$tot \$i \$n; printf '      Start  %d: gr_multi_parity\n' \$((i + 1)); sleep 6
  else printf '%3d/%d Test  #%d: %s ....   Passed    0.30 sec\n' \$i \$tot \$i \$n; echo "<testcase name=\"\$n\" time=\"0.3\" status=\"run\"/>" >> \$junit; fi
done < $M/names-all.txt
echo '</testsuite>' >> \$junit
echo "mock: tests run \$i"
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
cat > $M/lib/run.sh <<EOF
#!/bin/bash
# mock run.sh LABEL CFG TOKENS NEW: the guard lines a 4-layer build prints (gr_fork OFF at q4_mid / q4_big; MOCK_GUARD_BAD=<shape>: wrong)
L=\$1 CFG=\$2; s=\$(basename \$(dirname \$CFG))
[ "\${MOCK_PROBE_SLEEP:-}" = \$s ] && sleep 6   # (a probe slower than the mock's shortened cap)
{ if [ \$s = q4_deep ] && [ "\${MOCK_GUARD_BAD:-}" != q4_deep ]; then echo "strata patch guard: gr_fork on - B.1"; off=0; list="gr_fork"
  else echo "strata patch guard: gr_fork OFF (STRATA_GR_FORK=0; upstream's path): this build is compiled for n_embd 3072, 4 streams, low rank 384; the fork read is built for Flash-Next's 2560 / 4 / 320 only"; off=1; list="gr_fork(off)"; fi
  echo "strata patch guard: prefill_v2 on - v2 fused prompt expert kernels"
  echo "strata patch guards: 7 checked, \$off off [spec_exact side_mixer router_q8k qsa_split_attn \$list draft_cum prefill_v2]; model qwen4exp x 4 layers"
  echo "decode 16 tokens (mock)"; } > $M/prof/\$L.out
echo "mock stderr" > $M/prof/\$L.err
echo "=== mock run \$L"; echo "exit 0"
EOF
cat > $M/lib/with_server.sh <<EOF
#!/bin/bash
# mock with_server.sh LABEL CFG -- CMD: MOCK_SERVE_FAIL=<shape>'s PLE-on start fails; otherwise "ready", a manifest, the env and
# chat files; MOCK_SWAP_AT: an engine of the gap with VmSwap for 1.5 s; MOCK_MANIFEST_BAD=<shape>: gdn_tc 1
L=\$1 CFG=\$2; shift 3; CMD="\$*"
echo "=== mock \$L start (\$CFG)"
s=\$(basename \$(dirname \$CFG))
if [ "\${MOCK_SERVE_FAIL:-}" = \$s ] && [[ \$L != *-nople ]]; then echo "server exited"; exit 1; fi
echo "server ready (guard pid 1, server pid 2) load_time_s 3.2 log /mock"
if [ -n "\${MOCK_SWAP_AT:-}" ] && [[ \$L == *"\$MOCK_SWAP_AT" ]]; then
  $M/engines/engine-r26p0217s2/g7smock-eng 600 > /dev/null 2>&1 < /dev/null & fp=\$!; echo \$fp >> $M/fake.pids; echo 2048 > $M/vmswap.kB; sleep 1.5; rm -f $M/vmswap.kB; kill \$fp; wait \$fp 2> /dev/null
fi
tc=0; [ "\${MOCK_MANIFEST_BAD:-}" = \$s ] && tc=1
man=\$(nice -n 19 $P -I -B -c "import json, sys; print(json.load(open(sys.argv[1]))['env']['STRATA_MANIFEST'])" \$CFG)
echo '{"manifest_version": 1, "stage": "ready", "engine": {"gdn_tc": "'\$tc'", "gdn_convl2": "0", "engine": "native-layer-split", "drafter": "none-or-lookup", "kv_format": "int8"}, "budgets": {}, "paths": [{"area": "prefill", "name": "experts", "selected": true, "reason": "", "detail": "v2 down"}], "tensors": {}}' > \$man
outs=(\$(echo "\$CMD" | grep -oE -- '--out [^ ;]+' | awk '{print \$2}'))
printf 'engine pid 123: 52 config env keys checked, 2 GPU(s), --native mock\nENV CHECK OK\n' | tee \${outs[0]}
echo '{"reply": {"choices": [{"finish_reason": "length", "message": {"content": "x"}}], "usage": {"completion_tokens": 32}}, "problems": []}' > \${outs[1]}
echo "chat: finish length, usage {'completion_tokens': 32}, 1.0 s; CHAT OK"
echo "=== mock \$L done"
EOF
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
       [ "${MOCK_END_FAIL:-0}" = 1 ] && { echo "mock port_gap4: the daily did not start"; exit 1; }
       kill $(cat $M/lockpid) 2> /dev/null; rm -f $M/lockpid $M/hold; echo "mock port_gap4: served build back";;
esac
EOF
printf '#!/bin/bash\nM=$(dirname $(dirname $(readlink -f $0))); n=$(( $(cat $M/nvsmi.count 2> /dev/null || echo 0) + 1 )); echo $n > $M/nvsmi.count\nexit 0\n' > $M/bin/nvidia-smi
chmod +x $M/bin/* $M/lib/* $M/kr/*
for d in engine-r23afetch engine-r26p0217s2; do mkdir -p $M/engines/$d; cp /bin/sleep $M/engines/$d/g7smock-eng; done
# ---- the builds, models, engines, prep records (r23's)
for r in flash_next $SHAPES; do
  mkdir -p $M/tree/build-$r
  printf '#!/bin/bash\necho mock prefill edge; exit 0\n' > $M/tree/build-$r/prefill_fused_iq_test
  printf '#!/bin/bash\necho "SKIP (mock)"; exit 77\n' > $M/tree/build-$r/qsa_prompt_attn_parity
  printf '#!/bin/bash\necho "patch_guard_test: 0 failures"; exit 0\n' > $M/tree/build-$r/patch_guard_test
  chmod +x $M/tree/build-$r/*
  grep -v cost_gate_test $M/names-all.txt | awk '{print $1}' > $M/prep/names-$r.txt
done
for s in $SHAPES; do   # (v0.2.17) the stock builds of the q2n confirmation (stubs: the mock ctest answers for them)
  mkdir -p $M/stock/build-$s; printf '#!/bin/bash\nexit 0\n' > $M/stock/build-$s/prefill_fused_iq_test; chmod +x $M/stock/build-$s/prefill_fused_iq_test
  echo prefill_fused_iq_test_q2n > $M/prep/names-stock-$s.txt
done
for s in $SHAPES; do
  mkdir -p $M/models/pack-$s-4l/tokenizer $M/engines/engine-r26p0217-$s-4l $M/tree/build-$s-4l
  : > $M/models/$s-4l.gguf; : > $M/models/pack-$s-4l/expert-profile-4x256.bin
  printf '#!/bin/bash\nexit 1\n' > $M/engines/engine-r26p0217-$s-4l/strata; cp $M/engines/engine-r26p0217-$s-4l/strata $M/tree/build-$s-4l/strata
  chmod +x $M/engines/engine-r26p0217-$s-4l/strata $M/tree/build-$s-4l/strata
done
printf 'flash_next=build rc 0\nq4_mid=full shape build rc 0, 4-layer build rc 0\nq4_big=full shape build rc 0, 4-layer build rc 0\nq4_deep=full shape build rc 0, 4-layer build rc 0\n' > $M/prep/builds.txt
echo '{"recipe": "fused-iq"}' > $M/prep/READY.json
CLEAR='{"repos": {"Qwen/Qwen4-Flash": {"kind": "Flash", "access": {"private": false, "gated": "manual"}, "weights": {"model-00001.safetensors": 1}}}, "polls": 3, "last_poll": "mock"}'

F=0; NCHK=0
chk() { NCHK=$((NCHK + 1)); if eval "$2"; then echo "  ok   $1"; else echo "  FAIL $1"; F=1; fi; }
O=$M/out
setup() {
  [ -s $M/lockpid ] && kill $(cat $M/lockpid) 2> /dev/null
  for fp in $(cat $M/fake.pids 2> /dev/null); do kill $fp 2> /dev/null; done
  rm -f $M/pg4.log $M/lockpid $M/hold $M/nvsmi.count $M/wdg.log $M/gate0217sh-priority-done $M/driver.pid $M/fake.pids $M/kernel_error $M/vmswap.kB $M/vmstat
  rm -rf $M/rb-cache $O $M/prof/* $M/ctest-calls.txt; echo "$CLEAR" > $M/state.json; echo '[]' > $M/ww.json
}
run() { local n=$1; shift; env "$@" timeout 900 bash $SG/gap-shape0217.sh --mock > $M/$n.out 2>&1; RC=$?; rm -rf $M/out-$n; cp -r $O $M/out-$n 2> /dev/null; echo "--- scenario $n: driver rc $RC"; }
nbeg() { local n; n=$(grep -c '^begin' $M/pg4.log 2> /dev/null); echo ${n:-0}; }
nend() { local n; n=$(grep -c '^end' $M/pg4.log 2> /dev/null); echo ${n:-0}; }
V() { head -1 $O/verdict.txt 2> /dev/null; }
DRV=$SG/gap-shape0217.sh
sed -n '1,/^case \${1:-} in/p' $DRV > $M/argcheck.sh; echo 'echo PAST-THE-CHECK' >> $M/argcheck.sh
chk "U --bogus: exit 2, nothing after the check" "bash $M/argcheck.sh --bogus > $M/U.out 2>&1; [ \$? = 2 ] && ! grep -q PAST $M/U.out && grep -q 'nothing run' $M/U.out"
chk "U no cd, no /tmp, every alert critical 'Strata gaps', no pgrep -f / pkill, background children close fd 8 / 9 (driver, starter, prep, build, stock build)" "! grep -nE '(^[[:space:]]*|[;&|(][[:space:]]*)cd [\$/A-Za-z~]' $DRV $SG/gate-start.sh $SG/shape_prep0217.sh $SG/build-shapes0217.sh $SG/build-stock0217.sh && ! grep -nE '[ =\"]/tmp/' $DRV $SG/shape_rules0217.py $SG/gate-start.sh $SG/shape_prep0217.sh $SG/build-shapes0217.sh $SG/build-stock0217.sh && ! grep -nE 'notify-send' $DRV $SG/gate-start.sh | grep -v -- '-a \"Strata gaps\" -u critical' | grep -v 'NOTIFY:-notify-send' && ! grep -nE 'pgrep -f|pkill' $DRV $SG/gate-start.sh $SG/shape_prep0217.sh $SG/build-shapes0217.sh $SG/build-stock0217.sh && [ -z \"\$(grep -nE '[^&]& (WGP|KGP|RWP|JP|WDG)=' $DRV | grep -v '8>&- 9>&-')\" ] && grep -q '^exec 8>&- 9>&-' $DRV && grep -q '^exec 8>&- 9>&-' $SG/build-stock0217.sh"
chk "U the window rule is gate 2B's, verbatim" "$PY -c \"import sys; a = open('$WS/work/r25/gate-0216s2b/gate0216s2b_rules.py').read(); b = open('$SG/shape_rules0217.py').read(); w0 = a.index('# (Karl 11-19 22:30'); w1 = a.index('# ----', w0); sys.exit(0 if a[w0:w1] in b else 1)\""
chk "U (review SHOULD 2) the disk check uses FREE_GB=100, as 2C-serve's" "grep -q 'FREE_GB=100' $DRV && grep -q '\[ \"\${free:-0}\" -ge \$FREE_GB \]' $DRV"
chk "U SG_STEPS: an unknown step refuses (exit 2)" "SG_STEPS=parity:q4_huge bash $DRV --mock > /dev/null 2>&1; [ \$? = 2 ]"

setup; run A MOCK_SELFTEST=1
chk "A exit 0, DONE, 2C-SHAPES PASS: flash_next, q4_mid, q4_big, q4_deep (gguf_geometry_test fails at the q4 rows as known)" "[ $RC = 0 ] && grep -q '^DONE (measurements only' $O/result.txt && [ \"\$(V)\" = '2C-SHAPES PASS: flash_next, q4_mid, q4_big, q4_deep' ] && [ \$(grep -c 'gguf_geometry_test fails as known' $O/decision.txt) = 3 ]"
chk "A the order (r23's): parity flash_next, parity + smoke q4_mid, parity + smoke q4_big, smoke q4_deep, parity q4_deep; begin once, end once" "s=\$(grep -oE '^=== .* 2[ab] [a-z0-9_]+' $O/summary.txt | awk '{print \$4 \":\" \$5}' | tr '\n' ' '); [ \"\$s\" = '2a:flash_next 2a:q4_mid 2b:q4_mid 2a:q4_big 2b:q4_big 2b:q4_deep 2a:q4_deep ' ] && [ \$(nbeg) = 1 ] && [ \$(nend) = 1 ] && [ ! -e $M/lockpid ]"
chk "A the selftest and the frozen rules before begin; the guards / manifest / env of the three smokes in the decision" "grep -q 'shape_rules0217 selftest: [0-9]* checks, 0 failure' $O/summary.txt && [ -s $O/rules.txt ] && [ \$(grep -c 'guards: GUARDS AS EXPECTED' $O/decision.txt) = 3 ] && [ \$(grep -c 'manifest: MANIFEST GDN PINS AS CONFIGURED' $O/decision.txt) = 3 ] && [ \$(grep -c 'env: ENV CHECK OK' $O/decision.txt) = 3 ]"
chk "A the smoke configs derived from P3 (the fork ON, v2 on, STRATA_POOL_DEP=1, no reader / fallback / guard key)" "for s in $SHAPES; do $PY -c \"import json, sys; c = json.load(open('$O/smoke/\$s/cfg.json')); sys.exit(0 if c['env']['STRATA_GR_FORK'] == '1' and c['env']['STRATA_PREFILL_V2'] == '1' and c['env']['STRATA_POOL_DEP'] == '1' and 'vision' not in c and c['fallback'] is None and 'model_not_running' not in c else 1)\" || exit 1; done"
chk "A (v0.2.17) q2n fails at q4_mid and q4_big, stock fails identically in the same gap: named UPSTREAM'S, the rows PASS; the q2n pair ran at every q4 row (port + stock, a q2n_ROW INFO gate), never at flash_next" "[ \$(grep -c \"prefill_fused_iq_test_q2n fails as UPSTREAM'S\" $O/decision.txt) = 2 ] && for r in q4_mid q4_big q4_deep; do [ -s $O/parity/\$r/q2n-port.log ] && [ -s $O/parity/\$r/q2n-stock.log ] && [ -s $O/parity/\$r/q2n.json ] && grep -q \"^q2n_\$r INFO\" $O/gates.txt || exit 1; done; [ ! -e $O/parity/flash_next/q2n-stock.log ] && grep -q '\"verdict\": \"UPSTREAM\"' $O/parity/q4_mid/q2n.json"
chk "A qsa_rows_bench never selected: every ctest run call carries -E qsa_rows_bench (4 rows + 3 q2n pairs), no -R names it" "[ \$(grep -c -- ' -R ' $M/ctest-calls.txt) = 10 ] && [ \$(grep -- ' -R ' $M/ctest-calls.txt | grep -vc -- '-E qsa_rows_bench') = 0 ] && ! grep -- ' -R ' $M/ctest-calls.txt | grep -oE -- '-R [^ ]+' | grep -q qsa_rows_bench"
chk "A nothing to NOTES.md / ntfy (mock); the lock sweep before the end" "grep -q 'mock: would add to NOTES.md' $O/summary.txt && grep -q 'would send the ntfy note: v0.2.17 gate 2C-shapes done - 2C-SHAPES PASS' $O/summary.txt"
setup; run Q1 MOCK_Q2N=q4_mid:stockpass
chk "Q1 (the q2n rule) stock v0.2.17 PASSES q2n at q4_mid: the port's FAIL is ours -> 2C-SHAPES FAIL (q4_mid); q4_big still upstream's" "[ \"\$(V)\" = '2C-SHAPES FAIL (q4_mid)' ] && grep -q \"q4_mid: prefill_fused_iq_test_q2n (FAIL.*not upstream's: stock v0.2.17 PASSES\" $O/decision.txt && grep -q \"q4_big: prefill_fused_iq_test_q2n fails as UPSTREAM'S\" $O/decision.txt"
setup; run Q2 MOCK_Q2N=q4_big:differ
chk "Q2 (the q2n rule) stock fails q2n at q4_big DIFFERENTLY (another worst value): FAIL (q4_big), the difference named" "[ \"\$(V)\" = '2C-SHAPES FAIL (q4_big)' ] && grep -q 'fails it DIFFERENTLY.*6.001e-01' $O/decision.txt"
setup; run Q3 MOCK_Q2N=q4_mid:nostock
chk "Q3 (the q2n rule) the stock run at q4_mid did not run through: NOT DECIDED (q4_mid), never PASS" "[ \"\$(V)\" = '2C-SHAPES NOT DECIDED (q4_mid)' ] && grep -q 'the q2n confirmation did not' $O/decision.txt"
setup; run Q4 MOCK_PARITY_FAIL=flash_next:prefill_fused_iq_test_q2n
chk "Q4 (the q2n rule) q2n fails at the reference row: FAIL (flash_next) - no stock excuse there, no pair run there" "[[ \"\$(V)\" == '2C-SHAPES FAIL (flash_next'* ]] && [ ! -e $O/parity/flash_next/q2n-port.log ]"
setup; run Q5 MOCK_Q2N=q4_big:flaky
chk "Q5 (the q2n rule) the port's re-run PASSES at q4_big (the gate run failed): not a stable failure -> FAIL (q4_big)" "[ \"\$(V)\" = '2C-SHAPES FAIL (q4_big)' ] && grep -q \"the port's re-run PASSED\" $O/decision.txt"
setup; run PM G2S_MAX_MIN=18
chk "PM (the deadline fix) an 18-min deadline: the rows whose own minimum (19 / 26 / 19) no longer fits are SKIPPED, not begun and cut; flash_next (12) runs -> NOT DECIDED (q4_mid, q4_big, q4_deep)" "grep -q '^skip_parity_q4_mid INFO the deadline (its 19-min minimum)' $O/gates.txt && grep -q '^skip_parity_q4_big INFO the deadline (its 26-min minimum)' $O/gates.txt && grep -q '^skip_parity_q4_deep INFO the deadline (its 19-min minimum)' $O/gates.txt && ! grep -q '^skip_parity_flash_next' $O/gates.txt && ! grep -q '^cut_parity_' $O/gates.txt && [[ \"\$(V)\" == '2C-SHAPES NOT DECIDED (q4_mid, q4_big, q4_deep'* ]]"
setup; run PF MOCK_PARITY_FAIL=q4_big:qsa_parity
chk "PF qsa_parity fails at q4_big: 2C-SHAPES FAIL (q4_big), named with its program" "[ \"\$(V)\" = '2C-SHAPES FAIL (q4_big)' ] && grep -q '  q4_big: qsa_parity (FAIL' $O/decision.txt"
setup; run KR MOCK_PARITY_FAIL=flash_next:gguf_geometry_test
chk "KR the known failure at the reference row: 2C-SHAPES FAIL (flash_next)" "[ \"\$(V)\" = '2C-SHAPES FAIL (flash_next)' ]"
setup; run SM MOCK_SERVE_FAIL=q4_big
chk "SM q4_big's PLE-on start fails, the --no-ple start comes up (INFO): 2C-SHAPES FAIL (q4_big), the retry recorded" "[ \"\$(V)\" = '2C-SHAPES FAIL (q4_big)' ] && grep -q 'q4_big nople: with --no-ple: started yes, env OK, chat OK' $O/decision.txt && grep -q '^smoke_q4_big FAIL the server did not start' $O/gates.txt"
setup; run GU MOCK_GUARD_BAD=q4_deep
chk "GU q4_deep's guard lines say the fork is not built (it is): 2C-SHAPES FAIL (q4_deep)" "[ \"\$(V)\" = '2C-SHAPES FAIL (q4_deep)' ] && grep -q 'q4_deep guards: GUARDS UNEXPECTED' $O/decision.txt"
setup; run MN MOCK_MANIFEST_BAD=q4_mid
chk "MN q4_mid's manifest has gdn_tc 1: 2C-SHAPES FAIL (q4_mid)" "[ \"\$(V)\" = '2C-SHAPES FAIL (q4_mid)' ] && grep -q 'q4_mid: manifest - MANIFEST GDN PINS NOT 0 / 0' $O/decision.txt"
setup; run CT MOCK_CAP_S=2 MOCK_SLEEP_AT=q4_big MOCK_SLEEP_S=6
chk "CT (review SHOULD 1) q4_big's ctest run cut at a cap the deadline shortened (2 s here) before any entry finished: cut_parity_q4_big INFO, the NOT RUN entries excused -> NOT DECIDED (q4_big), never FAIL" "grep -q '^cut_parity_q4_big INFO ctest cut at 2 s' $O/gates.txt && [ \"\$(V)\" = '2C-SHAPES NOT DECIDED (q4_big)' ] && grep -q 'q4_big: cut by the deadline' $O/decision.txt"
setup; run CF MOCK_CAP_S=2 MOCK_EARLY_FAIL_CUT=q4_big
chk "CF (re-review) q4_big: a real early FAIL (gr_parity), then the ctest run is cut: the finished entry judged -> 2C-SHAPES FAIL (q4_big), the cut entry and the NOT RUN ones excused" "[ \"\$(V)\" = '2C-SHAPES FAIL (q4_big)' ] && grep -q '  q4_big: gr_parity (FAIL' $O/decision.txt && ! grep -q '  q4_big: gr_multi_parity (' $O/decision.txt && grep -q '^cut_parity_q4_big INFO' $O/gates.txt"
setup; run CP MOCK_CAP_S=2 MOCK_PROBE_SLEEP=q4_mid
chk "CP (review SHOULD 1) q4_mid's CLI probe cut at a shortened cap: cut_probe_q4_mid, its missing guard lines not judged -> NOT DECIDED (q4_mid)" "grep -q '^cut_probe_q4_mid FAIL the CLI probe' $O/gates.txt && [ \"\$(V)\" = '2C-SHAPES NOT DECIDED (q4_mid)' ] && grep -q '^answers=not run (left out: cut_probe_q4_mid' $O/smoke/q4_mid/smoke.txt"
setup; run ND SG_STEPS=parity:flash_next
chk "ND only the reference row run: 2C-SHAPES NOT DECIDED (q4_mid, q4_big, q4_deep)" "[ \"\$(V)\" = '2C-SHAPES NOT DECIDED (q4_mid, q4_big, q4_deep)' ]"
setup; run V MOCK_SWAP_AT=-q4_mid
chk "V (the swap rule) VmSwap during q4_mid's served start: swap_serve_q4_mid FAIL, the smoke left out -> NOT DECIDED (q4_mid)" "grep -q '^swap_serve_q4_mid FAIL VmSwap > 0' $O/gates.txt && [ \"\$(V)\" = '2C-SHAPES NOT DECIDED (q4_mid)' ]"
setup; run NT MOCK_LIMIT_S=5 MOCK_SLEEP_AT=q4_big MOCK_SLEEP_S=30
chk "NT q4_big's parity job past its limit (5 s here): timeout_parity_q4_big FAIL, the gap went on (q4_deep ran), NOT DECIDED (q4_big)" "grep -q '^timeout_parity_q4_big FAIL' $O/gates.txt && grep -q '2a q4_deep' $O/summary.txt && [[ \"\$(V)\" == '2C-SHAPES NOT DECIDED ('*q4_big* ]]"
setup; run DL G2S_MAX_MIN=0
chk "DL a 0-min deadline: the gap opens and closes, every step skipped -> NOT DECIDED (every row), end once" "[ $RC = 0 ] && [ \$(nend) = 1 ] && [ \"\$(V)\" = '2C-SHAPES NOT DECIDED (flash_next, q4_mid, q4_big, q4_deep)' ]"
setup; run KE MOCK_KERR_AT=q4_big
chk "KE a kernel error during q4_big's parity: its job killed, exit 3, no later step, the daily back, NOT DECIDED (stopped)" "[ $RC = 3 ] && ! grep -q '2b q4_big' $O/summary.txt && [ \$(nend) = 1 ] && grep -q '^KERNEL ERROR during the gap - stopped at once' $O/result.txt && [[ \"\$(V)\" == '2C-SHAPES NOT DECIDED (stopped'* ]]"
setup; run KA MOCK_KFAIL_AT=g7s-after
chk "KA the kernel check after the daily came back fails: exit 3, NOT DECIDED (stopped)" "[ $RC = 3 ] && [ \$(nend) = 1 ] && [[ \"\$(V)\" == '2C-SHAPES NOT DECIDED (stopped'* ]]"
setup; run VF MOCK_VERIFY_FAIL=1
chk "VF the prep record does not match the disk: a hard refusal (exit 6), no begin" "[ $RC = 6 ] && [ \$(nbeg) = 0 ] && grep -q 'the prep record does not match the disk' $O/result.txt"
setup; run WW MOCK_NOW="2026-11-18 16:30"
chk "WW Wed 16:30 (the 120-min run would end past 18:00): busy (exit 1), no begin" "[ $RC = 1 ] && [ \$(nbeg) = 0 ] && grep -q 'outside the working window' $O/result.txt"
setup; run WE MOCK_NOW="2026-11-21 10:00"
chk "WE Saturday: busy, no begin" "[ $RC = 1 ] && [ \$(nbeg) = 0 ] && grep -q 'not inside 07:00-18:00 of a weekday' $O/result.txt"
setup; run WB MOCK_BEGIN_NOW="2026-11-18 16:50"
chk "WB the window closed while begin waited: busy, no lock, the hold lifted" "[ $RC = 1 ] && [ \$(nbeg) = 1 ] && [ \$(nend) = 0 ] && [ ! -e $M/lockpid ] && [ ! -e $M/hold ]"
setup; run K MOCK_BUILD_ACTIVE=1
chk "K a build unit active: exit 1 (busy), no begin" "[ $RC = 1 ] && [ \$(nbeg) = 0 ] && grep -q 'a build unit .* is still active' $O/result.txt"
setup; sleep 600 > /dev/null 2>&1 < /dev/null & SPID=$!; echo $SPID > $M/lockpid; run J; kill $SPID 2> /dev/null; rm -f $M/lockpid
chk "J another gap holds the lock: exit 1 (busy), no begin" "[ $RC = 1 ] && [ \$(nbeg) = 0 ] && grep -q 'another gap holds the test lock' $O/result.txt"
setup; echo "phase 4 gap: another gap's work (since now)" > $M/hold; run HF
chk "HF the research queue held by someone else: busy, no begin" "[ $RC = 1 ] && [ \$(nbeg) = 0 ] && grep -q 'research queue is held by someone else' $O/result.txt"
setup; mkdir -p $O; echo keep > $O/marker; bash -c 'exec -a gap-shape0217-fake sleep 600' > /dev/null 2>&1 < /dev/null & FP=$!; sleep 0.3; echo $FP > $M/driver.pid
run I; kill $FP 2> /dev/null
chk "I a second instance exits 9 and touches nothing" "[ $RC = 9 ] && [ -s $M/out-I/marker ] && [ \$(nbeg) = 0 ]"
rm -f $M/driver.pid
setup; echo '{"repos": {"unsloth/Qwen4-Flash-GGUF": {"kind": "Flash", "access": {"private": false, "gated": false}, "weights": {"a.gguf": 1}}}}' > $M/state.json; run H
chk "H the priority hold before the gap: exit 8, no begin" "[ $RC = 8 ] && [ \$(nbeg) = 0 ] && grep -q '^HELD by the priority rule' $O/result.txt"
setup; run HP MOCK_PRIO_AT=q4_mid
chk "HP the priority rule finds open weights during q4_mid's parity: no later step, the gap ends cleanly, exit 8, NOT DECIDED (stopped)" "[ $RC = 8 ] && ! grep -q '2b q4_mid' $O/summary.txt && [ \$(nend) = 1 ] && grep -q '^STOPPED by the priority rule' $O/result.txt && [[ \"\$(V)\" == '2C-SHAPES NOT DECIDED (stopped'* ]]"
setup; run N MOCK_ENGINES_LEFT=1
chk "N engines left after 8080 stopped: exit 5, the gap closed, nothing measured" "[ $RC = 5 ] && [ \$(nend) = 1 ] && ! grep -q '2a flash_next' $O/summary.txt"
setup; run K2 MOCK_END_FAIL=1
chk "K2 port_gap4.sh end fails: exit 4, the decision written" "[ $RC = 4 ] && grep -q '^port_gap4.sh end FAILED' $O/result.txt && [ -s $O/decision.txt ]"
setup; env MOCK_SLEEP_AT=flash_next MOCK_SLEEP_S=8 bash $DRV --mock > $M/T.out 2>&1 & DP=$!
for i in $(seq 300); do grep -q '2a flash_next' $O/summary.txt 2> /dev/null && break; sleep 0.1; done; sleep 0.5; kill -TERM $DP; wait $DP; RC=$?
chk "T a signal during a parity job: exit 7, INTERRUPTED, no end, the pid file gone" "[ $RC = 7 ] && grep -q '^INTERRUPTED: the gap may still be open' $O/result.txt && [ \$(nend) = 0 ] && [ ! -e $M/driver.pid ]"
setup

# ---------------------------------------------------------------- the starter against a stub driver (2B's form)
ST=$M/starter
cat > $ST/drv.sh <<'EOF'
#!/bin/bash
ST=__ST__
n=$(( $(cat $ST/count 2> /dev/null || echo 0) + 1 )); echo $n > $ST/count
case $(cat $ST/mode) in
  busy1) if [ $n = 1 ]; then echo "not started (busy): mock" > $ST/result.txt; exit 1; fi; echo "DONE mock" > $ST/result.txt; exit 0;;
  hold) echo "HELD by the priority rule (mock)" > $ST/result.txt; exit 8;;
  noresult) exit 1;;
esac
EOF
sed -i "s|__ST__|$ST|" $ST/drv.sh
printf '#!/bin/bash\necho "$*" >> %s/notify.log\n' $ST > $ST/notify.sh; chmod +x $ST/drv.sh $ST/notify.sh
echo '{"recipe": "fused-iq", "mock": 1}' > $ST/READY.json
sha() { sha256sum "$1" | cut -c1-12; }
srun() { local n=$1 mode=$2; shift 2
  rm -f $ST/count $ST/result.txt $ST/notify.log $ST/starter.log; echo $mode > $ST/mode; rm -rf $ST/copies
  env GTS_DRIVER=$ST/drv.sh GTS_READY=$ST/READY.json GTS_BUILD_UNITS="g7s-mock-no-such-unit" GTS_LOCKPID=$M/lockpid GTS_LOG=$ST/starter.log \
      GTS_COPIES=$ST/copies GTS_RESULT=$ST/result.txt GTS_POLL_S=1 GTS_RETRY_S=1 GTS_SETTLE_S=0 GTS_NOTIFY=$ST/notify.sh \
      "$@" timeout 120 bash $SG/gate-start.sh > $ST/$n.out 2>&1; RC=$?; echo "--- starter $n: rc $RC"; }
ready() { echo "reviewed by mock: sha256 $(sha $ST/drv.sh), rules $(sha $SG/shape_rules0217.py), prep $(sha $SG/shape_prep0217.sh), build $(sha $SG/build-shapes0217.sh), stock $(sha $SG/build-stock0217.sh), synth $(sha $WS/strata-r26p0217/terminal/tools/q4geo_synth.py), p3 $(sha $WS/results/r26/port0217/r26-port0217-p3.json), ready $(sha $ST/READY.json), starter $(sha $SG/gate-start.sh)" > $ST/drv.sh.ready; }
setup; rm -f $ST/drv.sh.ready; srun S1 busy1
chk "S1 no .ready -> exit 6, an alert, no try" "[ $RC = 6 ] && grep -q 'v0.2.17 gate 2C-shapes not started' $ST/notify.log && [ ! -e $ST/count ]"
setup; ready; sed -i 's/, ready [0-9a-f]*//' $ST/drv.sh.ready; srun S1b busy1
chk "S1b a .ready without READY.json's sha -> exit 6, no try" "[ $RC = 6 ] && [ ! -e $ST/count ]"
setup; ready; sed -i 's/, p3 [0-9a-f]*//' $ST/drv.sh.ready; srun S1c busy1
chk "S1c a .ready without P3's sha (the smoke configs' base) -> exit 6, no try" "[ $RC = 6 ] && [ ! -e $ST/count ]"
setup; ready; sed -i 's/, stock [0-9a-f]*//' $ST/drv.sh.ready; srun S1d busy1
chk "S1d a .ready without the stock build script's sha -> exit 6, no try" "[ $RC = 6 ] && [ ! -e $ST/count ]"
setup; ready; srun S2 busy1
chk "S2 busy once, then done: 2 tries, exit 0" "[ $RC = 0 ] && [ \$(cat $ST/count) = 2 ]"
setup; ready; srun S3 hold
chk "S3 the priority hold is final: 1 try, exit 8" "[ $RC = 8 ] && [ \$(cat $ST/count) = 1 ]"
setup; ready; srun S5 noresult
chk "S5 no result line: exit 3, an alert" "[ $RC = 3 ] && grep -q 'without a result' $ST/notify.log"
setup; ready; echo '{"changed": 1}' > $ST/READY.json; srun S6 busy1
chk "S6 READY.json changed after the review -> exit 6, no try" "[ $RC = 6 ] && [ ! -e $ST/count ]"
setup

echo "--- A decision.txt"; head -14 $M/out-A/decision.txt | cut -c1-260
echo "gap-mock-test: $NCHK checks, $([ $F = 0 ] && echo 'ALL CHECKS PASSED' || echo 'FAILED')"
exit $F
