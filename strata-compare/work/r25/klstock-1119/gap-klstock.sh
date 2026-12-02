#!/bin/bash
# gap-klstock.sh [--dry-run] - (Karl 11-19, item 3) does upstream's prompt path ITSELF show the text-loss shift that the
# v0.2.16 port's stage 1 found (kl3_p215: NLL +0.186 over gap 8's reference, limit +0.086)? Measurements only, nothing
# switches. One short gap, three stock arms through the same yardstick (work/r22/pf_yardstick.py run CONFIG DIR --set long40):
#   S16D  stock v0.2.16 with its default CMake options: engine-v0216stockdef (OWN_CPU_QUANT on, the vendored ggml), env = CUDA_* only
#   S16E  stock v0.2.16 like-built with the port (engine-v0216stock, OWN_CPU_QUANT off) with the PORT's env (ST's: our pins
#         and upstream switch settings) - the port minus our patches
#   S13D  stock v0.2.13 (engine-v0213stock, its default build: MMQ prompt kernels), env = CUDA_* only, args minus v0.2.16's
#         --conversation-spill-mib
# The args of every arm = the stage-1 gate's ST config (the daily's model, cache and window flags); the yardstick replaces
# its own fixed set (FP16 K/V, the prompt CPU share 0, no PCIe share, tail skip off). After the gap (CPU): kernel_rule2 +
# kernel_rule3 against gap 8's references (ref; unfused, cpushare), with the stage-1 port's p215 beside them.
# Safety: refuses (exit 1, nothing touched) on an open gap, a kernel-error marker / failed kcheck, an active build unit,
# a missing engine, another instance; the window check runs inside port_gap4.sh begin (PG_MAY_START, weekday 07-18, the
# worst case 60 min); every engine under guard.py with a hard timeout; a kernel check after each arm (a failure: no
# further arm); port_gap4.sh end on every exit after begin (trap); children started with 8>&- 9>&-; no cd, no /tmp.
# Output: results/r25/klstock-1119/ (summary.txt, configs/, pfy/, kl2.txt, kl3.txt, result.txt).
set -u -o pipefail
exec 8>&- 9>&-
for v in $(env | sed -n 's/^\(STRATA_[A-Za-z0-9_]*\)=.*/\1/p'); do unset "$v"; done   # (review 11-19: S16D / S13D get CUDA_* only)
WS=/home/USER/ai-speed-testing/strata-compare
P=$WS/.venv/bin/python; LIB=$WS/bringup/lib; KR=$WS/work/r22; GRULES=$WS/work/r25/gate-0216s1/gate0216s1_rules.py
GO=$WS/results/r25/gate-0216s1; ST=$GO/configs/ST.json; Y8=$WS/results/r22/gap8/pfy; P215=$GO/pfy/p215
O=$WS/results/r25/klstock-1119; CF=$O/configs; Y=$O/pfy; S=$O/summary.txt; PIDF=$WS/tmp/klstock.pid
LOCKPID=$WS/tmp/port-gap.lockpid; KERR=$WS/tmp/r19/KERNEL_ERROR
ARMS="S16D S16E S13D"; ARM_LIM_S=${KL_ARM_LIM_S:-1080}
WORST=$(( (3 * (ARM_LIM_S + 30) + 59) / 60 + 20 ))   # (re-review LOW 11-19: from the arm limit: 3 arms + their kills + begin / end / checks; 76 at 1080)
ENGS="$WS/engine-v0216stockdef/strata $WS/engine-v0216stock/strata $WS/engine-v0213stock/strata"; AJ=""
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
    notify-send -a "Strata gaps" -u critical "klstock gap: 8080 NOT back" "port_gap4.sh end rc $erc - check 8080 and tmp/port-gap.lockpid" 2> /dev/null || say "(notify-send failed)"
  fi
  $LIB/kcheck.sh klstock-after > /dev/null 8>&- 9>&- < /dev/null && say "kernel check after: ok" || { say "KERNEL CHECK FAILED after the gap"; KF=1; }; }
mkdir -p $O $CF $Y
[ $DRY = 1 ] && S=$O/summary-dry.txt
: > $S
say "gap-klstock.sh $([ $DRY = 1 ] && echo '(DRY RUN)'): stock prompt paths on long40, the KL rules against gap 8's references"
# -- refusals (nothing touched yet)
if [ -s $PIDF ] && kill -0 "$(cat $PIDF)" 2> /dev/null; then refuse "another gap-klstock.sh runs (pid $(cat $PIDF))"; fi
[ -s $LOCKPID ] && refuse "a gap is open (tmp/port-gap.lockpid $(cat $LOCKPID))"
[ -e $KERR ] && refuse "a kernel-error marker is present (tmp/r19/KERNEL_ERROR): Karl clears kwatch"
$LIB/kcheck.sh klstock-pre > /dev/null 8>&- 9>&- < /dev/null || refuse "the kernel check fails before the gap"
for u in build-v0216stockdef build-v0216stock build-r25p0216 gate0216s1; do
  systemctl --user is-active -q $u.service 2> /dev/null && refuse "the unit $u is still active"
done
for e in engine-v0216stockdef engine-v0216stock engine-v0213stock; do
  [ -x $WS/$e/strata ] && [ "$(sha256sum $WS/$e/strata | cut -c1-64)" = "$(cut -c1-64 $WS/$e/SHA256 2> /dev/null)" ] \
    || refuse "$e/strata is missing or not its SHA256 file's"
done
grep -q 'OWN_CPU_QUANT=ON' $WS/engine-v0216stockdef/SOURCE || refuse "engine-v0216stockdef is not the release-default build"
for x in ref unfused cpushare; do [ -d $Y8/$x ] || refuse "gap 8's reference $x is missing ($Y8/$x)"; done
[ -f $P215/index.json ] || refuse "the stage-1 port's p215 run is missing ($P215)"
[ -f $ST ] || refuse "the stage-1 gate's ST config is missing ($ST)"
# -- the arm configs (from ST: the args; the engine and the env per arm)
$P -I - $ST $CF $WS <<'EOF' | tee -a $S || refuse "the arm configs could not be made"
import json, sys
st, cf, ws = sys.argv[1:4]
c = json.load(open(st))
cuda = {k: v for k, v in c["env"].items() if not k.startswith("STRATA_")}
def arm(name, exe, env, drop=()):
    d = json.loads(json.dumps(c))
    d["exe"] = f"{ws}/{exe}/strata"; d["env"] = env
    a, out, i = d["args"], [], 0
    while i < len(a):
        if a[i] in drop:
            i += 2; continue
        out.append(a[i]); i += 1
    d["args"] = out
    d["log"] = f"{ws}/results/r25/klstock-1119/engine-{name}.log"
    d["_comment_klstock"] = f"gap-klstock.sh arm {name} (11-19): from the stage-1 gate's ST config"
    json.dump(d, open(f"{cf}/{name}.json", "w"), indent=2)
    print(f"config {name}: {exe}, {len(env)} env keys ({sum(1 for k in env if k.startswith('STRATA_'))} STRATA_*), {len(out)} args")
arm("S16D", "engine-v0216stockdef", cuda)
arm("S16E", "engine-v0216stock", dict(c["env"]))
arm("S13D", "engine-v0213stock", cuda, drop=("--conversation-spill-mib",))
EOF
if [ $DRY = 1 ]; then
  say "DRY RUN: would run GAP_MAX_MIN=$WORST PG_MAY_START='$GRULES window $WORST' $KR/port_gap4.sh begin; then per arm ($ARMS): guard.py + pf_yardstick.py run CONFIG $Y/ARM --set long40 (timeout ${ARM_LIM_S}s) + kcheck; port_gap4.sh end; kernel_rule2/3 --cands s16d,s16e,s13d,p215"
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
GAP_MAX_MIN=$WORST PG_MAY_START="$P $GRULES window $WORST" $KR/port_gap4.sh begin "klstock (Karl 11-19): stock prompt paths on long40, measurements only" \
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
  ( $P $LIB/guard.py klstock-$lc -- timeout --kill-after=30 $ARM_LIM_S $P -I $KR/pf_yardstick.py run $CF/$arm.json $Y/$lc --set long40 2>&1 \
      | grep -v "^engine:" | tail -3 | sed "s/^/  $lc: /" | tee -a $S ) 8>&- 9>&- < /dev/null &
  AJ=$!; wait $AJ; AJ=""
  stop_arm || { say "an engine of this gap is still running after $arm: no further arm"; KF=1; break; }
  [ -f $Y/$lc/index.json ] && say "  $arm: done ($(ls $Y/$lc | grep -c '^first\.') logit files)" || say "  $arm: NO index.json (the run failed or timed out)"
  if [ -e $KERR ] || ! $LIB/kcheck.sh klstock-$lc > /dev/null 8>&- 9>&- < /dev/null; then
    say "KERNEL CHECK FAILED after $arm: no further arm"; KF=1; break
  fi
done
say "the gap's arms are done"
# close the gap here (the CPU part after it needs the daily back); the trap's end then has nothing left to do
stop_arm || say "an engine of this gap is still there after KILL: port_gap4.sh end runs anyway"
end_gap
# -- after the gap (CPU): the KL rules against gap 8's references, the stage-1 port beside the stock arms
for x in ref unfused cpushare; do [ -e $Y/$x ] || ln -s $Y8/$x $Y/$x; done
[ -e $Y/p215 ] || ln -s $P215 $Y/p215
cands=$(for a in s16d s16e s13d; do [ -f $Y/$a/index.json ] && printf '%s,' $a; done)p215
nice -n 19 $P $KR/kernel_rule2.py $Y --ref ref --refs unfused,cpushare --cands $cands 8>&- 9>&- < /dev/null > $O/kl2.txt 2>&1
nice -n 19 $P -I $KR/kernel_rule3.py $Y --ref ref --refs unfused,cpushare --cands $cands 8>&- 9>&- < /dev/null > $O/kl3.txt 2>&1
cat $O/kl3.txt | tee -a $S
echo "$([ $END_BAD = 1 ] && echo 'DONE BUT 8080 NOT BACK (port_gap4.sh end failed)' || echo DONE) (measurements only, nothing switched; kernel check $([ $KF = 0 ] && echo ok || echo FAILED)): $(grep -E '^(s16d|s16e|s13d|p215) ' $O/kl3.txt | sed -E 's/ +/ /g' | tr '\n' ';')" > $O/result.txt
say "$(cat $O/result.txt)"
