#!/bin/bash
# gap-kldiag2.sh [--dry-run] - (11-19 night, Karl's item 4: what broke our hyper-connection fork on v0.2.16) does the fork
# break the long40 text check also with OUR v2 prompt kernels on? The v0.2.13 port passed kernel_rule3 with the fork on AND
# v2 on (results/r23/port-0213/gate/kl3-p213.txt); v0.2.16 failed with the fork on and v2 off (stage 1's p215 / kldiag's
# PQ0); gate 2A passed with v2 on and the fork off (P2 = stock bytes). Two arms of the stage-2 engine (engine-r25p0216s2)
# through the same yardstick (work/r22/pf_yardstick.py run CONFIG DIR --set long40), each from gate 2A's P2H config:
#   P2F    P2's env with STRATA_GR_FORK=1 (v2 on): PASS -> the break depends on which prompt kernels ran (a buffer the
#          prompt path shares with the fork: v2's math is bit-identical (2A), so a PASS here points at a layout / ordering
#          side effect - its group scratch is 64 bytes larger - not the kernels); FAIL -> the fork itself is broken on v0.2.16
#   P2FN   P2's env with STRATA_GR_FORK=1 and STRATA_PREFILL_V2=0: the control (should reproduce p215's +0.186)
# After the gap (CPU): kernel_rule2 + kernel_rule3 against gap 8's references, with 2A's P2H (p216h), stage 1's p215 and
# stock S16E beside them, and a byte compare of each arm's logits with p215. Measurements only, nothing switches.
# The safety parts are gap-kldiag.sh's (reviewed 11-19), with the window check of gate 2B's rules (Karl's 11-19 22:30 open
# night counts; any other override keeps weekday 07:00-18:00).
# Output: results/r25/kldiag2-1119/.
set -u -o pipefail
exec 8>&- 9>&-
for v in $(env | sed -n 's/^\(STRATA_[A-Za-z0-9_]*\)=.*/\1/p'); do unset "$v"; done   # (only the configs' env reaches the engines)
WS=/home/USER/ai-speed-testing/strata-compare
P=$WS/.venv/bin/python; LIB=$WS/bringup/lib; KR=$WS/work/r22; GRULES=$WS/work/r25/gate-0216s2b/gate0216s2b_rules.py
GO=$WS/results/r25/gate-0216s1; G2A=$WS/results/r25/gate-0216s2a; PH=$G2A/configs/P2H.json; Y8=$WS/results/r22/gap8/pfy; P215=$GO/pfy/p215
S16E=$WS/results/r25/klstock-1119/pfy/s16e; P216H=$G2A/pfy/p216
O=$WS/results/r25/kldiag2-1119; CF=$O/configs; Y=$O/pfy; S=$O/summary.txt; PIDF=$WS/tmp/kldiag2.pid
LOCKPID=$WS/tmp/port-gap.lockpid; KERR=$WS/tmp/r19/KERNEL_ERROR
ARMS="P2F P2FN"; ARM_LIM_S=${KL_ARM_LIM_S:-1080}
WORST=$(( (2 * (ARM_LIM_S + 30) + 59) / 60 + 20 ))   # (re-review LOW 11-19: from the arm limit: 2 arms + their kills + begin / end / checks; 57 at 1080)
ENGS="$WS/engine-r25p0216s2/strata"; AJ=""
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
    notify-send -a "Strata gaps" -u critical "kldiag2 gap: 8080 NOT back" "port_gap4.sh end rc $erc - check 8080 and tmp/port-gap.lockpid" 2> /dev/null || say "(notify-send failed)"
  fi
  $LIB/kcheck.sh kldiag2-after > /dev/null 8>&- 9>&- < /dev/null && say "kernel check after: ok" || { say "KERNEL CHECK FAILED after the gap"; KF=1; }; }
mkdir -p $O $CF $Y
[ $DRY = 1 ] && S=$O/summary-dry.txt
: > $S
say "gap-kldiag2.sh $([ $DRY = 1 ] && echo '(DRY RUN)'): the fork on with v2 on / off, on long40, the KL rules against gap 8's references"
# -- refusals (nothing touched yet)
if [ -s $PIDF ] && kill -0 "$(cat $PIDF)" 2> /dev/null; then refuse "another gap-kldiag2.sh runs (pid $(cat $PIDF))"; fi
[ -s $LOCKPID ] && refuse "a gap is open (tmp/port-gap.lockpid $(cat $LOCKPID))"
[ -e $KERR ] && refuse "a kernel-error marker is present (tmp/r19/KERNEL_ERROR): Karl clears kwatch"
$LIB/kcheck.sh kldiag2-pre > /dev/null 8>&- 9>&- < /dev/null || refuse "the kernel check fails before the gap"
for u in build-r25p0216s2 build-r25p0216s2t build-r25p0216rr build-r25p0216rr-tests gate0216s2a gate0216s2b klstock kldiag; do
  systemctl --user is-active -q $u.service 2> /dev/null && refuse "the unit $u is still active"
done
for e in engine-r25p0216s2; do
  [ -x $WS/$e/strata ] && [ "$(sha256sum $WS/$e/strata | cut -c1-64)" = "$(cut -c1-64 $WS/$e/SHA256 2> /dev/null)" ] \
    || refuse "$e/strata is missing or not its SHA256 file's"
done
[ "$(cut -c1-12 $WS/engine-r25p0216s2/SHA256)" = f2a94d8c83a9 ] || refuse "engine-r25p0216s2 is not stage 2's engine (f2a94d8c83a9)"
[ -f $P216H/index.json ] || refuse "gate 2A's P2H long40 run is missing ($P216H)"
[ -f $S16E/index.json ] || refuse "the stock S16E run is missing ($S16E)"
for x in ref unfused cpushare; do [ -d $Y8/$x ] || refuse "gap 8's reference $x is missing ($Y8/$x)"; done
[ -f $P215/index.json ] || refuse "the stage-1 port's p215 run is missing ($P215)"
[ -f $PH ] || refuse "gate 2A's P2H config is missing ($PH)"
# -- the arm configs (from PH: the engine and the args; the env per arm)
$P -I - $PH $CF $WS <<'EOF' | tee -a $S || refuse "the arm configs could not be made"
import json, sys
ph, cf, ws = sys.argv[1:4]
c = json.load(open(ph))
assert c["exe"] == f"{ws}/engine-r25p0216s2/strata", c["exe"]
assert c["env"].get("STRATA_GR_FORK") == "0" and c["env"].get("STRATA_PREFILL_V2") == "1", "P2H is not gate 2A's (fork 0, v2 1)"
def arm(name, env, what):
    d = json.loads(json.dumps(c)); d["env"] = env
    d["log"] = f"{ws}/results/r25/kldiag2-1119/engine-{name}.log"
    d["_comment_kldiag2"] = f"gap-kldiag2.sh arm {name} (11-19 night): gate 2A's P2H config, {what}"
    json.dump(d, open(f"{cf}/{name}.json", "w"), indent=2)
    print(f"config {name}: engine-r25p0216s2, {len(env)} env keys, GR_FORK={env.get('STRATA_GR_FORK')} PREFILL_V2={env.get('STRATA_PREFILL_V2')}")
e = dict(c["env"]); e["STRATA_GR_FORK"] = "1"; arm("P2F", e, "STRATA_GR_FORK=1 (v2 on)")
e = dict(c["env"]); e["STRATA_GR_FORK"] = "1"; e["STRATA_PREFILL_V2"] = "0"; arm("P2FN", e, "STRATA_GR_FORK=1 and STRATA_PREFILL_V2=0 (the control)")
EOF
if [ $DRY = 1 ]; then
  say "DRY RUN: would run GAP_MAX_MIN=$WORST PG_MAY_START='$GRULES window $WORST' $KR/port_gap4.sh begin; then per arm ($ARMS): guard.py + pf_yardstick.py run CONFIG $Y/ARM --set long40 (timeout ${ARM_LIM_S}s) + kcheck; port_gap4.sh end; kernel_rule2/3 --cands p2f,p2fn,p216h,p215,s16e"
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
say "port_gap4.sh begin (the window check inside: $WORST min must end inside the window: weekday 07:00-18:00 or Karl's 11-19 open night)"
GAP_MAX_MIN=$WORST PG_MAY_START="$P $GRULES window $WORST" $KR/port_gap4.sh begin "kldiag2 (11-20 night, the fork hunt): the fork on with v2 on / off on long40, measurements only" \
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
  ( $P $LIB/guard.py kldiag2-$lc -- timeout --kill-after=30 $ARM_LIM_S $P -I $KR/pf_yardstick.py run $CF/$arm.json $Y/$lc --set long40 2>&1 \
      | grep -v "^engine:" | tail -3 | sed "s/^/  $lc: /" | tee -a $S ) 8>&- 9>&- < /dev/null &
  AJ=$!; wait $AJ; AJ=""
  stop_arm || { say "an engine of this gap is still running after $arm: no further arm"; KF=1; break; }
  [ -f $Y/$lc/index.json ] && say "  $arm: done ($(ls $Y/$lc | grep -c '^first\.') logit files)" || say "  $arm: NO index.json (the run failed or timed out)"
  if [ -e $KERR ] || ! $LIB/kcheck.sh kldiag2-$lc > /dev/null 8>&- 9>&- < /dev/null; then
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
[ -e $Y/p216h ] || ln -s $P216H $Y/p216h
cands=$(for a in p2f p2fn; do [ -f $Y/$a/index.json ] && printf '%s,' $a; done)p216h,p215,s16e
nice -n 19 $P $KR/kernel_rule2.py $Y --ref ref --refs unfused,cpushare --cands $cands 8>&- 9>&- < /dev/null > $O/kl2.txt 2>&1
nice -n 19 $P -I $KR/kernel_rule3.py $Y --ref ref --refs unfused,cpushare --cands $cands 8>&- 9>&- < /dev/null > $O/kl3.txt 2>&1
cat $O/kl3.txt | tee -a $S
for a in p2f p2fn; do
  [ -f $Y/$a/index.json ] || continue
  nd=0; nf=0; for f in $Y/$a/first.*; do nf=$((nf+1)); cmp -s $f $P215/$(basename $f) || nd=$((nd+1)); done
  say "bytes: $a vs stage 1's p215: $nd of $nf first-token logit files differ"
done
echo "$([ $END_BAD = 1 ] && echo 'DONE BUT 8080 NOT BACK (port_gap4.sh end failed)' || echo DONE) (measurements only, nothing switched; kernel check $([ $KF = 0 ] && echo ok || echo FAILED)): $(grep -E '^(p2f|p2fn|p216h|p215|s16e) ' $O/kl3.txt | sed -E 's/ +/ /g' | tr '\n' ';')" > $O/result.txt
say "$(cat $O/result.txt)"
