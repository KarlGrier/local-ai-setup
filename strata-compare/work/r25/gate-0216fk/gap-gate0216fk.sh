#!/bin/bash
# gap-gate0216fk.sh [--dry-run] - (11-20) ONE diagnostic GPU gap, measurements only, nothing switches. Two arms:
#   FK   (Karl 11-20: "the fork's diagnostic shadow switch ... beside the gates") engine-r25p0216fk = r25-port0216-fk (r25-port0216
#        981f2ab47 + ONE commit: STRATA_GR_FORK_SHADOW, the fork read's DIAGNOSTIC SHADOW, built with -DSTRATA_DIAG_SHADOW=ON; never
#        served), gate 2A's P2H config with STRATA_GR_FORK=1 and STRATA_GR_FORK_SHADOW=1 (+ STRATA_GR_FORK_SHADOW_LOG), through
#        work/r22/pf_yardstick.py long40 = kldiag2's P2F arm plus the shadow. Every fork read (verify.cpp's two layer halves
#        and the head's final mixer, mtp.cpp's attention, MLP and head reads) also runs upstream's read of the same inputs
#        into the shadow's own buffers and is compared on the GPU; the shadow log names the FIRST read whose outputs differ
#        beyond the tolerance (site, layer, half, window T, row, output, max abs diff) and sums every drained window.
#        Before it, step 0: the shadow's own GPU selftest (gr_shadow_selftest, seconds; clean reads, a graph replay, the fork's
#        bits unchanged, the must-fail control). Its FAIL marks the shadow UNVALIDATED; the arm still runs.
#   Q2N  (Karl 11-20: "confirm it on stock v0.2.16") the stock v0.2.16 q4_mid test build's prefill_fused_iq_test_q2n
#        (ctest -R, its own args and environment; no server, ~1 min of GPU). Gate 2C-shapes saw it FAIL on the port at q4_mid
#        ("the int8-rounded model is further from FP32 than the ceiling of its class (no-MMQ rule) (timing)"): stock failing
#        the same way = upstream's threshold. Information only.
# After the gap (CPU): the shadow log's verdict; FK's 40 first-token logit files byte-compared with kldiag2's P2F (0 differ =
# the shadow did not change what the engine computes); kernel_rule2 / 3 (INFO: the fork's known NLL FAIL is expected); Q2N's
# PASS / FAIL and its message beside the port's.
# The safety parts are gap-kldiag2.sh's (reviewed 11-20: guard.py, the timeout inside the guard, stop_arm, end_gap's status
# check + alert, a kernel check after each arm, 8>&- 9>&-), the window check = gate 2B's window_ok (its rules file, verbatim).
# No selftest of its own (kldiag's form). Output: results/r25/gate-0216fk/.
set -u -o pipefail
exec 8>&- 9>&-
for v in $(env | sed -n 's/^\(STRATA_[A-Za-z0-9_]*\)=.*/\1/p'); do unset "$v"; done   # (only the configs' env reaches the engines)
WS=/home/USER/ai-speed-testing/strata-compare
P=$WS/.venv/bin/python; LIB=$WS/bringup/lib; KR=$WS/work/r22; GRULES=$WS/work/r25/gate-0216s2b/gate0216s2b_rules.py
G2A=$WS/results/r25/gate-0216s2a; PH=$G2A/configs/P2H.json; Y8=$WS/results/r22/gap8/pfy
KD2=$WS/results/r25/kldiag2-1119; P2F=$KD2/pfy/p2f; P2FC=$KD2/configs/P2F.json
FKE=$WS/engine-r25p0216fk; FK_SHA=5f8920b44ec2; FKW=$WS/strata-r25p0216fk; FK_HEAD=d49d1db824da856cd6ad75a46775324734b01583
SELFTEST=$FKW/build-fk-tests/gr_shadow_selftest; ST_SHA=f6da4a67440c
SQ4=$WS/strata-v0216stock/build-q4_mid; SQPREP=$WS/results/r25/gate-0216fk-prep; SQ_SHA=6c886052c7cb
PORTQ2N=$WS/results/r25/gate-0216s2s/parity/q4_mid/junit.xml
O=$WS/results/r25/gate-0216fk; CF=$O/configs; Y=$O/pfy; S=$O/summary.txt; PIDF=$WS/tmp/gate0216fk.pid; SH=$O/shadow.log
LOCKPID=$WS/tmp/port-gap.lockpid; KERR=$WS/tmp/r19/KERNEL_ERROR
FK_LIM_S=${FK_LIM_S:-1500}; ST_LIM_S=120; Q2N_LIM_S=300
WORST=$(( (FK_LIM_S + 30 + ST_LIM_S + 30 + Q2N_LIM_S + 30 + 59) / 60 + 20 ))   # (the three steps + their kills + begin / end / checks; 54 at 1500)
ENGS="$FKE/strata"; AJ=""
DRY=0; [ "${1:-}" = --dry-run ] && DRY=1
say() { echo "=== $(date '+%F %T') $*" | tee -a $S; }
refuse() { say "REFUSED: $*"; [ $DRY = 1 ] && return 0; echo "REFUSED: $*" > $O/result.txt; exit 1; }
desc() { local c; for c in $(pgrep -P $1 2> /dev/null); do echo $c; desc $c; done; }
ours() {   # the running engines of THIS gap: a strata / strata-host process whose exe is the arm engine
  local p e x; for p in $(pgrep -x strata) $(pgrep -x strata-host); do e=$(readlink -f /proc/$p/exe 2> /dev/null)
    for x in $ENGS; do [ "$e" = "$x" ] && echo $p; done; done; }
stop_arm() {   # (kldiag review 11-19 MUST) the arm job's whole tree (guard.py starts its command in a new session: by parent links)
  # and any engine of ours, TERM then KILL after 30 s; 0 = nothing of ours left
  local t k i; t=""; [ -n "$AJ" ] && t="$AJ $(desc $AJ)"; t="$t $(ours)"
  [ -n "${t// /}" ] || return 0
  for k in $t; do kill -TERM $k 2> /dev/null; done
  for i in $(seq 30); do [ -z "$(ours)" ] && { [ -z "$AJ" ] || ! kill -0 $AJ 2> /dev/null; } && break; sleep 1; done
  for k in $t $(ours); do kill -0 $k 2> /dev/null && kill -KILL $k 2> /dev/null; done
  sleep 2; AJ=""; [ -z "$(ours)" ]; }
end_gap() {   # port_gap4.sh end, its status checked (kldiag review 11-19 SHOULD): not back -> a critical alert and the result says so
  local erc
  $KR/port_gap4.sh end 8>&- 9>&- < /dev/null 2>&1 | tail -3 | tee -a $S; erc=${PIPESTATUS[0]}; OPEN=0
  if [ $erc != 0 ]; then
    say "port_gap4.sh end rc $erc: 8080 is NOT back"; END_BAD=1
    notify-send -a "Strata gaps" -u critical "gate0216fk gap: 8080 NOT back" "port_gap4.sh end rc $erc - check 8080 and tmp/port-gap.lockpid" 2> /dev/null || say "(notify-send failed)"
  fi
  $LIB/kcheck.sh gate0216fk-after > /dev/null 8>&- 9>&- < /dev/null && say "kernel check after: ok" || { say "KERNEL CHECK FAILED after the gap"; KF=1; }; }
mkdir -p $O $CF $Y
[ $DRY = 1 ] && S=$O/summary-dry.txt
: > $S
say "gap-gate0216fk.sh $([ $DRY = 1 ] && echo '(DRY RUN)'): FK (the fork's shadow on long40) + Q2N (stock v0.2.16's q4_mid prefill_fused_iq_test_q2n)"
# -- refusals (nothing touched yet)
if [ -s $PIDF ] && kill -0 "$(cat $PIDF)" 2> /dev/null; then refuse "another gap-gate0216fk.sh runs (pid $(cat $PIDF))"; fi
[ -s $LOCKPID ] && refuse "a gap is open (tmp/port-gap.lockpid $(cat $LOCKPID))"
[ -e $KERR ] && refuse "a kernel-error marker is present (tmp/r19/KERNEL_ERROR): Karl clears kwatch"
$LIB/kcheck.sh gate0216fk-pre > /dev/null 8>&- 9>&- < /dev/null || refuse "the kernel check fails before the gap"
for u in $(systemctl --user list-units --plain --no-legend --state=active 'build-*' 2> /dev/null | awk '{print $1}'); do
  refuse "the build unit $u is active (one thing at a time)"
done
for u in gate0216s2a gate0216s2b gate0216s2c gate0216s2s gate0216fx gate0216s2d-d1 gate0216s2d-d2 klstock kldiag kldiag2; do
  systemctl --user is-active -q $u.service 2> /dev/null && refuse "the unit $u is still active"
done
# the FK engine: the reviewed build of r25-port0216-fk's head, with the diagnostic option
[ -x $FKE/strata ] && [ "$(sha256sum $FKE/strata | cut -c1-64)" = "$(cut -c1-64 $FKE/SHA256 2> /dev/null)" ] \
  || refuse "engine-r25p0216fk/strata is missing or not its SHA256 file's"
[ "$(cut -c1-12 $FKE/SHA256 2> /dev/null)" = "$FK_SHA" ] || refuse "engine-r25p0216fk is not the reviewed build ($FK_SHA)"
grep -q "(branch r25-port0216-fk $FK_HEAD: r25-port0216 981f2ab47 + STRATA_GR_FORK_SHADOW" $FKE/SOURCE 2> /dev/null && grep -q 'DSTRATA_DIAG_SHADOW=ON' $FKE/SOURCE \
  || refuse "engine-r25p0216fk/SOURCE does not name r25-port0216-fk ${FK_HEAD:0:9} built with -DSTRATA_DIAG_SHADOW=ON"
[ -x $SELFTEST ] && [ "$(sha256sum $SELFTEST | cut -c1-12)" = "$ST_SHA" ] || refuse "the shadow's GPU selftest is missing or not the reviewed build ($ST_SHA)"
# the stock q4_mid test build (results/r25/port/build-v0216stock-q4mid.sh): rc 0, its program's sha, the same ctest entry as the port's
head -1 $SQPREP/stock-q4_mid.txt 2> /dev/null | grep -q '^stock q4_mid: build rc 0 (stock v0.2.16 ' || refuse "the stock q4_mid test build is not a clean build ($SQPREP/stock-q4_mid.txt)"
[ -x $SQ4/prefill_fused_iq_test ] && [ "$(sha256sum $SQ4/prefill_fused_iq_test | cut -c1-64)" = "$(cut -c1-64 $SQPREP/stock-q4_mid.sha256 2> /dev/null)" ] \
  && [ "$(cut -c1-12 $SQPREP/stock-q4_mid.sha256)" = "$SQ_SHA" ] || refuse "the stock q4_mid prefill_fused_iq_test is missing or not the recorded build ($SQ_SHA)"
tail -1 $SQPREP/q2n-entry.txt 2> /dev/null | grep -q '^SAME entry' || refuse "the stock tree's prefill_fused_iq_test_q2n entry is not the port's ($SQPREP/q2n-entry.txt)"
[ -f $PORTQ2N ] || refuse "gate 2C-shapes' q4_mid junit (the port's q2n output) is missing ($PORTQ2N)"
for x in ref unfused cpushare; do [ -d $Y8/$x ] || refuse "gap 8's reference $x is missing ($Y8/$x)"; done
[ -f $P2F/index.json ] && [ "$(ls $P2F | grep -c '^first\.')" = 40 ] || refuse "kldiag2's P2F run is missing or not 40 logit files ($P2F)"
[ -f $PH ] && [ -f $P2FC ] || refuse "gate 2A's P2H config or kldiag2's P2F config is missing"
GPUS=$($P -I -c "import json, sys; print(json.load(open(sys.argv[1]))['env']['CUDA_VISIBLE_DEVICES'])" $PH 2> /dev/null)
GPU0=${GPUS%%,*}
[ -n "$GPUS" ] && [ -n "$GPU0" ] || refuse "no CUDA_VISIBLE_DEVICES in P2H ($PH)"
# -- the arm config (from PH: the args; the engine and three env keys replaced) and its check against kldiag2's P2F
$P -I - $PH $P2FC $CF $WS $SH <<'EOF' | tee -a $S || refuse "the FK config could not be made"
import json, sys
ph, p2fc, cf, ws, sh = sys.argv[1:6]
c = json.load(open(ph))
assert c["exe"] == f"{ws}/engine-r25p0216s2/strata", c["exe"]
e0 = c["env"]
assert e0.get("STRATA_GR_FORK") == "0" and e0.get("STRATA_PREFILL_V2") == "1" and e0.get("STRATA_GR_V3") == "1", \
    "P2H is not gate 2A's (fork 0, v2 1, v3 1: the shadow's upstream read is the v3 read)"
assert not any(k.startswith("STRATA_GR_FORK_SHADOW") for k in e0), "P2H names the shadow"
d = json.loads(json.dumps(c))
d["exe"] = f"{ws}/engine-r25p0216fk/strata"
e = dict(e0); e["STRATA_GR_FORK"] = "1"; e["STRATA_GR_FORK_SHADOW"] = "1"; e["STRATA_GR_FORK_SHADOW_LOG"] = sh
d["env"] = e
d["log"] = f"{ws}/results/r25/gate-0216fk/engine-FK.log"
d["_comment_gate0216fk"] = ("gap-gate0216fk.sh arm FK (11-20): gate 2A's P2H config on engine-r25p0216fk (r25-port0216-fk, DIAGNOSTIC "
                            "ONLY) with STRATA_GR_FORK=1 and STRATA_GR_FORK_SHADOW=1 (+ the log): kldiag2's P2F plus the shadow")
json.dump(d, open(f"{cf}/FK.json", "w"), indent=2)
# FK = kldiag2's P2F apart from the engine, the shadow's two keys and the log (so the byte compare is like for like)
f = json.load(open(p2fc))
fe = dict(f["env"])
ge = {k: v for k, v in e.items() if not k.startswith("STRATA_GR_FORK_SHADOW")}
diff = sorted(set(fe.items()) ^ set(ge.items()))
assert not diff, f"FK's env (shadow keys aside) differs from P2F's: {diff[:6]}"
for k in ("args", "cwd", "lib_dirs", "user_args"):
    assert f.get(k) == d.get(k), f"FK's {k} differs from P2F's"
print(f"config FK: engine-r25p0216fk, {len(e)} env keys, GR_FORK={e['STRATA_GR_FORK']} SHADOW={e['STRATA_GR_FORK_SHADOW']} "
      f"PREFILL_V2={e['STRATA_PREFILL_V2']} GR_V3={e['STRATA_GR_V3']}; = kldiag2's P2F apart from the engine and the shadow's keys")
EOF
if [ $DRY = 1 ]; then
  say "DRY RUN: would run GAP_MAX_MIN=$WORST PG_MAY_START='$GRULES window $WORST' $KR/port_gap4.sh begin; then"
  say "  FK step 0: guard.py + timeout ${ST_LIM_S}s env CUDA_VISIBLE_DEVICES=$GPU0 $SELFTEST $O/selftest-shadow.log + kcheck"
  say "  FK: guard.py + timeout ${FK_LIM_S}s pf_yardstick.py run $CF/FK.json $Y/fk --set long40 + kcheck (shadow log $SH)"
  say "  Q2N: guard.py + timeout ${Q2N_LIM_S}s env CUDA_VISIBLE_DEVICES=$GPUS ctest --test-dir $SQ4 -R '^prefill_fused_iq_test_q2n\$' --timeout 300 + kcheck"
  say "  port_gap4.sh end; the shadow log's verdict; FK vs P2F bytes; kernel_rule2/3 --cands fk,p2f; Q2N vs the port's"
  $P $GRULES window $WORST 2>&1 | tail -1 | tee -a $S
  say "DRY RUN done"; exit 0
fi
echo $$ > $PIDF
OPEN=0; END_BAD=0; KF=0; ST_RC=""; FK_RC=""; Q2N_RC=""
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
rm -f $SH $O/selftest-shadow.log
# -- the gap
say "port_gap4.sh begin (the window check inside: $WORST min must end inside the window: weekday 07:00-18:00 and Karl's working window)"
GAP_MAX_MIN=$WORST PG_MAY_START="$P $GRULES window $WORST" $KR/port_gap4.sh begin "gate0216fk (11-20, the fork hunt + the q2n check): the fork's diagnostic shadow on long40, stock q4_mid q2n; measurements only" \
  8>&- 9>&- < /dev/null 2>&1 | tail -3 | tee -a $S
BRC=${PIPESTATUS[0]}
[ $BRC = 0 ] || { say "port_gap4.sh begin rc $BRC: not opened, nothing measured"; echo "NOT RUN: port_gap4.sh begin rc $BRC" > $O/result.txt; exit 1; }
OPEN=1
for i in $(seq 120); do pgrep -x strata-host > /dev/null || pgrep -x strata > /dev/null || break; sleep 1; done
if pgrep -x strata-host > /dev/null || pgrep -x strata > /dev/null; then say "an engine is still running after 120 s: nothing measured"; echo "NOT RUN: an engine left after 8080 stopped" > $O/result.txt; exit 5; fi
# FK step 0: the shadow's GPU selftest (one card, random weights, no model)
say "FK step 0: the shadow's GPU selftest ($SELFTEST, card $GPU0)"
( $P $LIB/guard.py gate0216fk-selftest -- timeout --kill-after=30 $ST_LIM_S env CUDA_VISIBLE_DEVICES=$GPU0 $SELFTEST $O/selftest-shadow.log \
    > $O/selftest.txt 2>&1 ) 8>&- 9>&- < /dev/null &
AJ=$!; wait $AJ; ST_RC=$?; AJ=""
stop_arm || { say "a process of the selftest is still running: no further step"; KF=1; }
say "  selftest rc $ST_RC: $(grep -E '^gr_shadow_selftest: [0-9]+ checks' $O/selftest.txt | tail -1)"
if [ -e $KERR ] || ! $LIB/kcheck.sh gate0216fk-selftest > /dev/null 8>&- 9>&- < /dev/null; then say "KERNEL CHECK FAILED after the selftest: no further step"; KF=1; fi
if [ $KF = 0 ]; then
  say "arm FK: pf_yardstick long40 ($CF/FK.json; the shadow log $SH)"
  # (kldiag review 11-19 MUST) the timeout INSIDE the guard: its process group holds pf_yardstick and the engine; the job in the
  # background and waited on, so a signal to the driver is handled at once (the trap's stop_arm, then the end)
  ( $P $LIB/guard.py gate0216fk-fk -- timeout --kill-after=30 $FK_LIM_S $P -I $KR/pf_yardstick.py run $CF/FK.json $Y/fk --set long40 2>&1 \
      | grep -v "^engine:" | tail -3 | sed "s/^/  fk: /" | tee -a $S ) 8>&- 9>&- < /dev/null &
  AJ=$!; wait $AJ; FK_RC=$?; AJ=""
  stop_arm || { say "an engine of this gap is still running after FK: no further arm"; KF=1; }
  [ -f $Y/fk/index.json ] && say "  FK: done ($(ls $Y/fk | grep -c '^first\.') logit files)" || say "  FK: NO index.json (the run failed or timed out)"
  if [ -e $KERR ] || ! $LIB/kcheck.sh gate0216fk-fk > /dev/null 8>&- 9>&- < /dev/null; then say "KERNEL CHECK FAILED after FK: no further arm"; KF=1; fi
fi
if [ $KF = 0 ]; then
  mkdir -p $O/q2n
  say "arm Q2N: stock v0.2.16 q4_mid prefill_fused_iq_test_q2n (ctest, cards $GPUS)"
  ( $P $LIB/guard.py gate0216fk-q2n -- timeout --kill-after=30 $Q2N_LIM_S env CUDA_VISIBLE_DEVICES=$GPUS ctest --test-dir $SQ4 \
      -R '^prefill_fused_iq_test_q2n$' --timeout 300 --no-tests=error -V --output-junit $O/q2n/junit.xml > $O/q2n/ctest.log 2>&1 ) 8>&- 9>&- < /dev/null &
  AJ=$!; wait $AJ; Q2N_RC=$?; AJ=""
  stop_arm || { say "a process of Q2N is still running"; KF=1; }
  say "  Q2N: ctest rc $Q2N_RC ($(grep -E 'tests passed|tests failed' $O/q2n/ctest.log | tail -1))"
  if [ -e $KERR ] || ! $LIB/kcheck.sh gate0216fk-q2n > /dev/null 8>&- 9>&- < /dev/null; then say "KERNEL CHECK FAILED after Q2N"; KF=1; fi
fi
say "the gap's arms are done"
# close the gap here (the CPU part after it needs the daily back); the trap's end then has nothing left to do
stop_arm || say "an engine of this gap is still there after KILL: port_gap4.sh end runs anyway"
end_gap
# -- after the gap (CPU)
for x in ref unfused cpushare; do [ -e $Y/$x ] || ln -s $Y8/$x $Y/$x; done
[ -e $Y/p2f ] || ln -s $P2F $Y/p2f
FKV="FK NOT RUN"; BYTES="FK vs P2F: not compared"; KLV=""
if [ -f $Y/fk/index.json ]; then
  nice -n 19 $P $KR/kernel_rule2.py $Y --ref ref --refs unfused,cpushare --cands fk,p2f 8>&- 9>&- < /dev/null > $O/kl2.txt 2>&1
  nice -n 19 $P -I $KR/kernel_rule3.py $Y --ref ref --refs unfused,cpushare --cands fk,p2f 8>&- 9>&- < /dev/null > $O/kl3.txt 2>&1
  cat $O/kl3.txt | tee -a $S
  KLV=$(grep -E '^fk ' $O/kl3.txt | sed -E 's/ +/ /g')
  nd=0; nf=0; for f in $Y/fk/first.*; do nf=$((nf+1)); cmp -s $f $P2F/$(basename $f) || nd=$((nd+1)); done
  BYTES="FK vs kldiag2's P2F: $nd of $nf first-token logit files differ$([ $nd = 0 ] && [ $nf = 40 ] && echo ' (the shadow did not change the logits)' || echo ' - LOOK: the shadow build or its work changed the logits; with NO DIVERGENCE in the shadow, the extra allocation or timing changed the outcome, which itself points at an overrun or a race (review LOW 3)')"
  say "bytes: $BYTES"
fi
# the shadow log's verdict (FIRST lines, totals, unshadowed reads) and the engine's start line
$P -I - "$SH" "$Y/fk/stderr.txt" "$O/selftest.txt" "$ST_RC" <<'EOF' > $O/shadow-verdict.txt 2>&1
import pathlib, re, sys
sh, err, stf, st_rc = sys.argv[1:5]
p = pathlib.Path(sh)
lines = p.read_text(errors="replace").splitlines() if p.exists() else []
started = any(l.startswith("SHADOW START") for l in lines)
owners = [l for l in lines if l.startswith("SHADOW OWNER")]
first = [l for l in lines if l.startswith("SHADOW FIRST")]
totals = [l for l in lines if l.startswith("SHADOW TOTAL")]
wins = [l for l in lines if l.startswith("SHADOW W ")]
diffs = [l for l in lines if l.startswith("SHADOW DIFF")]
ctrs = [l for l in lines if l.startswith("SHADOW CTR")]
warns = [l for l in lines if l.startswith(("SHADOW WARN", "SHADOW ERR"))]
end = [l for l in lines if l.startswith("SHADOW END")]
unsh = int(re.search(r"without a shadow: (\d+)", end[-1]).group(1)) if end else None
es = pathlib.Path(err).read_text(errors="replace") if pathlib.Path(err).exists() else ""
startline = "STRATA_GR_FORK_SHADOW=1: DIAGNOSTIC SHADOW" in es
def tot(l, key):
    m = re.search(rf" {key}=(\d+)", l)
    return int(m.group(1)) if m else 0
# from the drained windows (every drain prints one W line, the owner's last one too): an engine killed before its TOTAL lines
# still counts what it drained
reads = sum(tot(l, "reads") for l in wins)
over = sum(tot(l, "over") for l in wins)
ctr = sum(tot(l, "ctr_before") + tot(l, "ctr_after") for l in wins)
stt = pathlib.Path(stf).read_text(errors="replace") if pathlib.Path(stf).exists() else ""
st_line = (re.findall(r"^gr_shadow_selftest: .*$", stt, re.M) or ["(no selftest line)"])[-1]
st_ok = st_rc == "0" and " 0 failures" in st_line
print(f"engine start line: {'yes' if startline else 'NO'}; log: START {'yes' if started else 'NO'}, {len(owners)} owners, {len(wins)} windows, "
      f"{len(diffs)} DIFF + {len(ctrs)} CTR lines, {len(warns)} WARN/ERR, {len(totals)} TOTAL lines, unshadowed fork reads: {unsh}")
print(f"selftest: {'PASS' if st_ok else 'FAIL / not run'} (rc {st_rc}): {st_line}")
for l in owners + totals + warns + end:
    print("  " + l[:600])
for l in first:
    print("  " + l[:600])
for l in (diffs + ctrs)[:12]:
    print("  " + l[:400])
if not started or not owners:
    v = "SHADOW DID NOT RUN (no START / OWNER lines)"
elif first:
    v = f"DIVERGENCE FOUND in {over} (row, output) comparisons and {ctr} counter checks of {reads} fork reads; the first: " + \
        " || ".join(re.sub(r"^SHADOW FIRST ", "", l)[:300] for l in first)
elif not reads:   # (review LOW 1) started, but no fork read was shadowed
    v = "NOT COVERED: the shadow started but shadowed 0 fork reads"
else:
    v = f"NO DIVERGENCE in {reads} fork reads (every output within the tolerance, the counters 0)"
if not totals:
    v += f"; the engine ended without its TOTAL lines (killed?): counted from {len(wins)} drained windows"
if unsh:
    v += f"; COVERAGE GAP: {unsh} fork reads ran without a shadow"
elif unsh is None:
    v += "; no END line (unshadowed reads unknown)"
if not st_ok:
    v += "; the shadow's selftest did not pass: UNVALIDATED"
print("VERDICT " + v)
EOF
cat $O/shadow-verdict.txt | tee -a $S
if [ -n "$FK_RC" ]; then
  FKV=$(grep '^VERDICT ' $O/shadow-verdict.txt | sed 's/^VERDICT //' | cut -c1-700)
  [ -f $Y/fk/index.json ] || FKV="FK rc $FK_RC, no index.json (the yardstick failed or timed out): $FKV"
fi
# Q2N: PASS / FAIL, its message beside the port's (gate 2C-shapes' q4_mid run)
Q2NV="Q2N NOT RUN"
if [ -n "$Q2N_RC" ]; then
  $P -I - "$O/q2n/junit.xml" "$O/q2n/ctest.log" "$PORTQ2N" <<'EOF' > $O/q2n/verdict.txt 2>&1
import pathlib, re, sys
import xml.etree.ElementTree as ET
jx, log, port = sys.argv[1:4]
def one(path):
    try:
        r = ET.parse(path).getroot()
    except Exception as e:
        return None, f"(no junit: {type(e).__name__})"
    for tc in r.iter("testcase"):
        if tc.get("name") == "prefill_fused_iq_test_q2n":
            out = tc.findtext("system-out") or ""
            return tc.get("status"), out
    return None, "(no prefill_fused_iq_test_q2n entry)"
s_st, s_out = one(jx)
# the stock run's text from ctest -V (junit cuts a test's output at 1024 bytes); the port's run left only its junit
t = pathlib.Path(log).read_text(errors="replace") if pathlib.Path(log).exists() else ""
s_out = s_out + "\n" + t
p_st, p_out = one(port)
msg = lambda o: (re.findall(r"parity failed: .*$", o, re.M) or [""])[0]
model = lambda o: (re.findall(r"the model vs FP32: rel RMS [0-9.e+-]+ worst [0-9.e+-]+", o) or [""])[-1]
print(f"stock: status {s_st}; {msg(s_out) or '(no failure line)'}; {model(s_out)}")
print(f"port (gate 2C-shapes, q4_mid): status {p_st}; {msg(p_out) or '(no failure line)'}; {model(p_out)}")
if s_st == "fail" and msg(s_out) and msg(s_out) == msg(p_out):
    v = "stock v0.2.16 FAILS the same way (the same no-MMQ ceiling message): upstream's threshold at the synthetic q4 shape"
elif s_st == "fail":
    v = "stock v0.2.16 FAILS, with another message: LOOK"
elif s_st == "run":
    v = "stock v0.2.16 PASSES where the port fails: the port's difference - ours to find"
elif s_st == "notrun":
    v = "stock v0.2.16 SKIPPED the entry (77): NOT DECIDED"
else:
    v = "NOT DECIDED (no result)"
print("VERDICT " + v)
EOF
  cat $O/q2n/verdict.txt | tee -a $S
  Q2NV=$(grep '^VERDICT ' $O/q2n/verdict.txt | sed 's/^VERDICT //')
fi
echo "$([ $END_BAD = 1 ] && echo 'DONE BUT 8080 NOT BACK (port_gap4.sh end failed)' || echo DONE) (diagnostic, nothing switched; kernel check $([ $KF = 0 ] && echo ok || echo FAILED)): FK shadow: $FKV; $BYTES; FK KL (INFO): ${KLV:-none}; Q2N: $Q2NV" > $O/result.txt
say "$(cat $O/result.txt)"
