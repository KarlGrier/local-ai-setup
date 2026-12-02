#!/bin/bash
# gap-kldiag.sh [--dry-run] - (11-19, after Karl's stage-1 item 3) WHICH of our switches carries the port's text-loss shift?
# results/r25/KLSTOCK-RESULT-1119.md: stock v0.2.16 with the port's env minus our five switches passes kernel_rule3 (NLL
# +0.002); the port (p215) fails it (NLL +0.186). Three arms of the PORT's engine (engine-r25p0216) through the same
# yardstick (work/r22/pf_yardstick.py run CONFIG DIR --set long40), each from the stage-1 gate's PH config:
#   PSW0  the env of ST (= S16E's: all five of our switches off: STRATA_GR_FORK, STRATA_ROUTER_Q8K, STRATA_COST_GATE,
#         STRATA_DRAFT_CUM, STRATA_SPEC_EXACT) - PASS -> one of the switches; FAIL -> one of the unconditional commits
#   PF0   PH's env with STRATA_GR_FORK=0 only (the hyper-connection read's fork: verify.cpp / mtp.cpp)
#   PQ0   PH's env with STRATA_ROUTER_Q8K=0 only (the doorbell's Q8_K rows)
# The args = PH's (the chat-cache flags stay as in p215 and gap 8's ref; no prompt reused a token in any of the runs).
# After the gap (CPU): kernel_rule2 + kernel_rule3 against gap 8's references, with p215 and S16E beside them.
# Measurements only, nothing switches. The safety parts are gap-klstock.sh's as re-reviewed 11-19 (CLEAN WITH LOWS, LOWs
# fixed): the refusals, port_gap4.sh begin with PG_MAY_START = the window rule, the timeout inside guard.py, stop_arm after
# each arm and before the end, end_gap's status check + alert, a kernel check per arm, 8>&- 9>&-, no cd / tmp.
# Output: results/r25/kldiag-1119/ (summary.txt, configs/, pfy/, kl2.txt, kl3.txt, result.txt).
set -u -o pipefail
exec 8>&- 9>&-
for v in $(env | sed -n 's/^\(STRATA_[A-Za-z0-9_]*\)=.*/\1/p'); do unset "$v"; done   # (only the configs' env reaches the engines)
WS=/home/USER/ai-speed-testing/strata-compare
P=$WS/.venv/bin/python; LIB=$WS/bringup/lib; KR=$WS/work/r22; GRULES=$WS/work/r25/gate-0216s1/gate0216s1_rules.py
GO=$WS/results/r25/gate-0216s1; ST=$GO/configs/ST.json; PH=$GO/configs/PH.json; Y8=$WS/results/r22/gap8/pfy; P215=$GO/pfy/p215
S16E=$WS/results/r25/klstock-1119/pfy/s16e
O=$WS/results/r25/kldiag-1119; CF=$O/configs; Y=$O/pfy; S=$O/summary.txt; PIDF=$WS/tmp/kldiag.pid
LOCKPID=$WS/tmp/port-gap.lockpid; KERR=$WS/tmp/r19/KERNEL_ERROR
ARMS="PSW0 PF0 PQ0"; ARM_LIM_S=${KL_ARM_LIM_S:-1080}
WORST=$(( (3 * (ARM_LIM_S + 30) + 59) / 60 + 20 ))   # (re-review LOW 11-19: from the arm limit: 3 arms + their kills + begin / end / checks; 76 at 1080)
ENGS="$WS/engine-r25p0216/strata"; AJ=""
DRY=0; [ "${1:-}" = --dry-run ] && DRY=1
say() { echo "=== $(date '+%F %T') $*" | tee -a $S; }
refuse() { say "REFUSED: $*"; [ $DRY = 1 ] && return 0; echo "REFUSED: $*" > $O/result.txt; exit 1; }
desc() { local c; for c in $(pgrep -P $1 2> /dev/null); do echo $c; desc $c; done; }
ours() {   # the running engines of THIS gap: a strata / strata-host process whose exe is one of the three arm engines
  local p e x; for p in $(pgrep -x strata) $(pgrep -x strata-host); do e=$(readlink -f /proc/$p/exe 2> /dev/null)
    for x in $ENGS; do [ "$e" = "$x" ] && echo $p; done; done; }
stop_arm() {   # (review 11-19 MUST) the arm job's whole tree (guard.py starts pf_yardstick in a new session: by parent links) and any
  # engine of ours, TERM then KILL after 30 s; 0 = nothing of ours left
  local t k i; t=""; [ -n "$AJ" ] && t="$AJ $(desc $AJ)"; t="$t $(ours)"
  [ -n "${t// /}" ] || return 0
  for k in $t; do kill -TERM $k 2> /dev/null; done
  for i in $(seq 30); do [ -z "$(ours)" ] && { [ -z "$AJ" ] || ! kill -0 $AJ 2> /dev/null; } && break; sleep 1; done
  for k in $t $(ours); do kill -0 $k 2> /dev/null && kill -KILL $k 2> /dev/null; done
  sleep 2; AJ=""; [ -z "$(ours)" ]; }
end_gap() {   # port_gap4.sh end, its status checked (review 11-19 SHOULD): not back -> a critical alert and the result says so
  local erc
  $KR/port_gap4.sh end 8>&- 9>&- < /dev/null 2>&1 | tail -3 | tee -a $S; erc=${PIPESTATUS[0]}; OPEN=0
  if [ $erc != 0 ]; then
    say "port_gap4.sh end rc $erc: 8080 is NOT back"; END_BAD=1
    notify-send -a "Strata gaps" -u critical "kldiag gap: 8080 NOT back" "port_gap4.sh end rc $erc - check 8080 and tmp/port-gap.lockpid" 2> /dev/null || say "(notify-send failed)"
  fi
  $LIB/kcheck.sh kldiag-after > /dev/null 8>&- 9>&- < /dev/null && say "kernel check after: ok" || { say "KERNEL CHECK FAILED after the gap"; KF=1; }; }
mkdir -p $O $CF $Y
[ $DRY = 1 ] && S=$O/summary-dry.txt
: > $S
say "gap-kldiag.sh $([ $DRY = 1 ] && echo '(DRY RUN)'): the port's engine with our switches off, on long40, the KL rules against gap 8's references"
# -- refusals (nothing touched yet)
if [ -s $PIDF ] && kill -0 "$(cat $PIDF)" 2> /dev/null; then refuse "another gap-kldiag.sh runs (pid $(cat $PIDF))"; fi
[ -s $LOCKPID ] && refuse "a gap is open (tmp/port-gap.lockpid $(cat $LOCKPID))"
[ -e $KERR ] && refuse "a kernel-error marker is present (tmp/r19/KERNEL_ERROR): Karl clears kwatch"
$LIB/kcheck.sh kldiag-pre > /dev/null 8>&- 9>&- < /dev/null || refuse "the kernel check fails before the gap"
for u in build-v0216stockdef build-v0216stock build-r25p0216 gate0216s1 klstock; do
  systemctl --user is-active -q $u.service 2> /dev/null && refuse "the unit $u is still active"
done
for e in engine-r25p0216; do
  [ -x $WS/$e/strata ] && [ "$(sha256sum $WS/$e/strata | cut -c1-64)" = "$(cut -c1-64 $WS/$e/SHA256 2> /dev/null)" ] \
    || refuse "$e/strata is missing or not its SHA256 file's"
done
[ "$(cut -c1-12 $WS/engine-r25p0216/SHA256)" = 9e4ace6cd6d3 ] || refuse "engine-r25p0216 is not stage 1's engine (9e4ace6cd6d3)"
[ -f $S16E/index.json ] || refuse "the stock S16E run is missing ($S16E)"
for x in ref unfused cpushare; do [ -d $Y8/$x ] || refuse "gap 8's reference $x is missing ($Y8/$x)"; done
[ -f $P215/index.json ] || refuse "the stage-1 port's p215 run is missing ($P215)"
[ -f $ST ] && [ -f $PH ] || refuse "the stage-1 gate's ST / PH config is missing"
# -- the arm configs (from PH: the engine and the args; the env per arm)
$P -I - $PH $ST $CF $WS <<'EOF' | tee -a $S || refuse "the arm configs could not be made"
import json, sys
ph, st, cf, ws = sys.argv[1:5]
c = json.load(open(ph)); envst = json.load(open(st))["env"]
SW = ("STRATA_GR_FORK", "STRATA_ROUTER_Q8K", "STRATA_COST_GATE", "STRATA_DRAFT_CUM", "STRATA_SPEC_EXACT")
want = {k: v for k, v in c["env"].items() if k not in SW}
assert want == envst, "PH's env minus the five switches is not ST's env"
assert c["exe"] == f"{ws}/engine-r25p0216/strata", c["exe"]
def arm(name, env, what):
    d = json.loads(json.dumps(c)); d["env"] = env
    d["log"] = f"{ws}/results/r25/kldiag-1119/engine-{name}.log"
    d["_comment_kldiag"] = f"gap-kldiag.sh arm {name} (11-19): the stage-1 gate's PH config, {what}"
    json.dump(d, open(f"{cf}/{name}.json", "w"), indent=2)
    on = [k for k in SW if env.get(k, "0") not in ("0", "")]
    print(f"config {name}: engine-r25p0216, {len(env)} env keys, our switches on: {' '.join(k[7:] for k in on) or 'none'}")
arm("PSW0", dict(envst), "ST's env (our five switches off)")
e = dict(c["env"]); e["STRATA_GR_FORK"] = "0"; arm("PF0", e, "STRATA_GR_FORK=0 only")
e = dict(c["env"]); e["STRATA_ROUTER_Q8K"] = "0"; arm("PQ0", e, "STRATA_ROUTER_Q8K=0 only")
EOF
if [ $DRY = 1 ]; then
  say "DRY RUN: would run GAP_MAX_MIN=$WORST PG_MAY_START='$GRULES window $WORST' $KR/port_gap4.sh begin; then per arm ($ARMS): guard.py + pf_yardstick.py run CONFIG $Y/ARM --set long40 (timeout ${ARM_LIM_S}s) + kcheck; port_gap4.sh end; kernel_rule2/3 --cands psw0,pf0,pq0,p215,s16e"
  $P $GRULES window $WORST 2>&1 | tail -1 | tee -a $S
  say "DRY RUN done"; exit 0
fi
echo $$ > $PIDF
OPEN=0; END_BAD=0; KF=0
finish() {
  local rc=$?
  if [ $OPEN = 1 ]; then
    stop_arm || say "an engine of this gap is still there after KILL: port_gap4.sh end runs anyway (the daily must come back)"
    say "port_gap4.sh end (the daily back)"; end_gap
    [ $END_BAD = 1 ] && echo "STOPPED, 8080 NOT back (port_gap4.sh end failed): check 8080" > $O/result.txt
  fi
  rm -f $PIDF
  exit $rc
}
trap finish EXIT
trap 'say "signal: stopping"; exit 7' INT TERM
# -- the gap
say "port_gap4.sh begin (the window check inside: $WORST min must end before 18:00 on a weekday)"
GAP_MAX_MIN=$WORST PG_MAY_START="$P $GRULES window $WORST" $KR/port_gap4.sh begin "kldiag (11-19): the port's engine with our switches off on long40, measurements only" \
  8>&- 9>&- < /dev/null 2>&1 | tail -3 | tee -a $S
BRC=${PIPESTATUS[0]}
[ $BRC = 0 ] || { say "port_gap4.sh begin rc $BRC: not opened, nothing measured"; echo "NOT RUN: port_gap4.sh begin rc $BRC" > $O/result.txt; exit 1; }
OPEN=1
for i in $(seq 120); do pgrep -x strata-host > /dev/null || pgrep -x strata > /dev/null || break; sleep 1; done
if pgrep -x strata-host > /dev/null || pgrep -x strata > /dev/null; then say "an engine is still running after 120 s: nothing measured"; echo "NOT RUN: an engine left after 8080 stopped" > $O/result.txt; exit 5; fi
for arm in $ARMS; do
  lc=$(echo $arm | tr 'A-Z' 'a-z')
  say "arm $arm: pf_yardstick long40 ($CF/$arm.json)"
  # (review 11-19 MUST) the timeout INSIDE the guard: its process group holds pf_yardstick and the engine; the job in the
  # background and waited on, so a signal to the driver is handled at once (the trap's stop_arm, then the end)
  ( $P $LIB/guard.py kldiag-$lc -- timeout --kill-after=30 $ARM_LIM_S $P -I $KR/pf_yardstick.py run $CF/$arm.json $Y/$lc --set long40 2>&1 \
      | grep -v "^engine:" | tail -3 | sed "s/^/  $lc: /" | tee -a $S ) 8>&- 9>&- < /dev/null &
  AJ=$!; wait $AJ; AJ=""
  stop_arm || { say "an engine of this gap is still running after $arm: no further arm"; KF=1; break; }
  [ -f $Y/$lc/index.json ] && say "  $arm: done ($(ls $Y/$lc | grep -c '^first\.') logit files)" || say "  $arm: NO index.json (the run failed or timed out)"
  if [ -e $KERR ] || ! $LIB/kcheck.sh kldiag-$lc > /dev/null 8>&- 9>&- < /dev/null; then
    say "KERNEL CHECK FAILED after $arm: no further arm"; KF=1; break
  fi
done
say "the gap's arms are done"
# close the gap here (the CPU part after it needs the daily back); the trap's end then has nothing left to do
stop_arm || say "an engine of this gap is still there after KILL: port_gap4.sh end runs anyway"
end_gap
# -- after the gap (CPU): the KL rules against gap 8's references, the stage-1 port and stock S16E beside the arms
for x in ref unfused cpushare; do [ -e $Y/$x ] || ln -s $Y8/$x $Y/$x; done
[ -e $Y/p215 ] || ln -s $P215 $Y/p215
[ -e $Y/s16e ] || ln -s $S16E $Y/s16e
cands=$(for a in psw0 pf0 pq0; do [ -f $Y/$a/index.json ] && printf '%s,' $a; done)p215,s16e
nice -n 19 $P $KR/kernel_rule2.py $Y --ref ref --refs unfused,cpushare --cands $cands 8>&- 9>&- < /dev/null > $O/kl2.txt 2>&1
nice -n 19 $P -I $KR/kernel_rule3.py $Y --ref ref --refs unfused,cpushare --cands $cands 8>&- 9>&- < /dev/null > $O/kl3.txt 2>&1
cat $O/kl3.txt | tee -a $S
echo "$([ $END_BAD = 1 ] && echo 'DONE BUT 8080 NOT BACK (port_gap4.sh end failed)' || echo DONE) (measurements only, nothing switched; kernel check $([ $KF = 0 ] && echo ok || echo FAILED)): $(grep -E '^(psw0|pf0|pq0|p215|s16e) ' $O/kl3.txt | sed -E 's/ +/ /g' | tr '\n' ';')" > $O/result.txt
say "$(cat $O/result.txt)"
