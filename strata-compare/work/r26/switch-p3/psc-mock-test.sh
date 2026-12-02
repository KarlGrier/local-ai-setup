#!/bin/bash
# psc-mock-test.sh - r26 switch prep (2026-11-23): post-switch-check.sh / psc.py against psc_fake_server.py on a free
# 127.0.0.1 port, under work/r26/switch-p3/scratch/psc-mock (never 8080; nothing else touched). The real clients run
# (lib/serve_client.py's guard + answer, lib/pic_client.py's picture, work/r22/toolrecovery/toolrecovery_live.py,
# chat-busy.py, port0211_rules.py's start lines); the tool shapes here are DS Harness's and OpenCode's recorded requests (the
# real run adds Jan's). Run it under work/r23/nogap-run.sh. Processes are stopped by PID only.
set -u
WS=/home/USER/ai-speed-testing/strata-compare; D=$WS/work/r26/switch-p3; M=$D/scratch/psc-mock; PY=$WS/.venv/bin/python
PORT=${PSC_MOCK_PORT:-18917}
rm -rf $M; mkdir -p $M
ss -H -ltn "( sport = :$PORT )" | grep -q . && { echo "port $PORT is in use: not run"; exit 2; }
F=0; N=0
chk() { N=$((N + 1)); if eval "$2"; then echo "  ok   $1"; else echo "  FAIL $1"; F=1; fi; }
SPID=""
start() {   # start [FAKE_X=..]...: a fresh fake server with the served environment (P3's five keys)
  rm -f $M/engine.log $M/requests.log
  env "$@" STRATA_GR_FORK=1 STRATA_PREFILL_V2=1 STRATA_POOL_DEP=${MOCK_POOL:-1} STRATA_ADAPT_FETCH=2 STRATA_HC_UPMIX=1 \
    $PY -I -B $D/psc_fake_server.py $PORT $M 8>&- 9>&- < /dev/null > $M/fake.out 2>&1 &
  SPID=$!
  for _ in $(seq 50); do curl -s -m 1 http://127.0.0.1:$PORT/health > /dev/null 2>&1 && break; sleep 0.2; done
}
stop() {
  [ -n "$SPID" ] || return 0
  local c; c=$(pgrep -P $SPID)
  kill -INT $SPID 2> /dev/null; for _ in $(seq 25); do kill -0 $SPID 2> /dev/null || break; sleep 0.2; done
  kill $SPID 2> /dev/null; for x in $c; do kill $x 2> /dev/null; done; SPID=""
}
trap stop EXIT
mkcfg() {   # the mock's config: P3's frozen copy with the fake engine and the fake engine log
  $PY -I -c "import json, sys; d = json.load(open('$WS/configs/P028x.json.p3-1123')); d['exe'] = '$M/engine/strata'; d['log'] = '$M/engine.log'; json.dump(d, open('$M/cfg.json', 'w'), indent=2)"
}
RC=0
runpsc() {   # runpsc NAME [PSC_X=..]...
  local n=$1; shift
  env PSC_TEST=1 PSC_PORT=$PORT PSC_CFG=$M/cfg.json PSC_P3=$M/cfg.json PSC_P3_SHA=$(sha256sum $M/cfg.json | cut -c1-12) \
      PSC_WANT_ESHA=$(sha256sum $M/engine/strata | cut -c1-12) PSC_KCHECK=$M/kcheck.sh PSC_SERVER_LOG=$M/server.log \
      PSC_TOOL_SHAPES=dsh,opencode PSC_TOOL_ONLY=d-ls,o-read PSC_LOCKPID=$M/lockpid PSC_LAN_STATE=$M/no-lan PSC_DS_SESSION=$M/no-ds "$@" \
      $PY -I -B $D/psc.py run --out $M/out-$n > $M/run-$n.txt 2>&1
  RC=$?
  echo "--- $n: rc $RC: $(tail -1 $M/run-$n.txt | cut -c1-200)"
}
st() { $PY -I -c "import json, sys; d = json.load(open('$M/out-$1/checks.json')); print(' '.join(c['check'] + '=' + c['status'] for c in d['checks']))"; }
printf '#!/bin/bash\nexit 0\n' > $M/kcheck.sh; printf '#!/bin/bash\necho "mock KCHECK FAIL"; exit 1\n' > $M/kcheck-fail.sh
: > $M/server.log
start; mkcfg
runpsc A
chk "A all good: PASS, exit 0, the 10 checks PASS" "[ $RC = 0 ] && [ \"\$(st A)\" = 'config=PASS health=PASS engine=PASS env=PASS startlines=PASS answer=PASS picture=PASS tools=PASS chatbusy=PASS kernel=PASS' ]"
chk "A the requests sent: the guard, the answer, the picture, the two tool calls (5 POSTs, all to /v1/chat/completions)" "[ \$(grep -c '^/v1/chat/completions\$' $M/requests.log) = 5 ] && [ \$(wc -l < $M/requests.log) = 5 ]"
chk "A the environment read: only the five named keys appear in the output" "! grep -qE '(PATH|HOME|USER|SHELL|LANG|DISPLAY)=' $M/out-A/checks.txt"
stop
start FAKE_GUARD=off; runpsc G
chk "G the model guard missing (DeepSeek's id answered): answer FAIL, exit 1" "[ $RC = 1 ] && st G | grep -q 'answer=FAIL' && [ \$(st G | grep -o FAIL | wc -l) = 1 ]"
stop
start FAKE_PIC_TOKENS=1052; runpsc PT
chk "PT the picture at 1,052 prompt tokens (mtmd at 1,000, not the own reader at 2,000): picture FAIL" "[ $RC = 1 ] && st PT | grep -q 'picture=FAIL' && [ \$(st PT | grep -o FAIL | wc -l) = 1 ]"
stop
start FAKE_NOTOOL=1; runpsc NT
chk "NT no tool call made: tools FAIL (NO CALL)" "[ $RC = 1 ] && st NT | grep -q 'tools=FAIL' && grep -q 'NO CALL' $M/out-NT/checks.txt"
stop
start FAKE_LOADED=0; runpsc HL
chk "HL /health says not loaded: health FAIL" "[ $RC = 1 ] && st HL | grep -q 'health=FAIL'"
stop
start FAKE_ABSENT_LINE=1; runpsc SL
chk "SL the engine started again without a drafter: startlines FAIL" "[ $RC = 1 ] && st SL | grep -q 'startlines=FAIL' && grep -q 'UNWANTED: starting again without a drafter' $M/out-SL/checks.txt"
stop
MOCK_POOL=0 start; runpsc EV
chk "EV the server and engine run STRATA_POOL_DEP=0: env FAIL, both named" "[ $RC = 1 ] && st EV | grep -q 'env=FAIL' && grep -q 'engine STRATA_POOL_DEP=0' $M/out-EV/checks.txt && grep -q 'server STRATA_POOL_DEP=0' $M/out-EV/checks.txt"
stop
start; runpsc ES PSC_WANT_ESHA=000000000000
chk "ES the engine is not f078f2684360 (another sha wanted): engine FAIL" "[ $RC = 1 ] && st ES | grep -q 'engine=FAIL'"
runpsc CF PSC_P3_SHA=111111111111
chk "CF configs/P028x.json is not P3: config FAIL" "[ $RC = 1 ] && st CF | grep -q 'config=FAIL'"
runpsc KC PSC_KCHECK=$M/kcheck-fail.sh
chk "KC the kernel check fails: kernel FAIL" "[ $RC = 1 ] && st KC | grep -q 'kernel=FAIL'"
sleep 600 & LP=$!; echo $LP > $M/lockpid; : > $M/requests.log
runpsc GAP
kill $LP 2> /dev/null; rm -f $M/lockpid
chk "GAP a gap open (a live lock holder): exit 3, NOT RUN, nothing sent" "[ $RC = 3 ] && grep -q 'NOT RUN: a gap is open' $M/run-GAP.txt && [ ! -s $M/requests.log ]"
stop
start FAKE_BUSY=1; : > $M/requests.log; runpsc BUSY
chk "BUSY 8080 is answering someone (chat-busy.py exit 0): exit 3, NOT RUN, nothing sent" "[ $RC = 3 ] && grep -q 'NOT RUN: 8080 is answering' $M/run-BUSY.txt && [ ! -s $M/requests.log ]"
stop
$PY -I -B $D/psc.py selftest $M/selftest > $M/selftest.txt 2>&1; SRC=$?
chk "psc.py selftest passes" "[ $SRC = 0 ] && grep -q 'psc selftest: 0 failure' $M/selftest.txt"
echo "psc-mock-test: $N checks, $([ $F = 0 ] && echo 'ALL CHECKS PASSED' || echo 'SOME CHECKS FAILED')"
exit $F
