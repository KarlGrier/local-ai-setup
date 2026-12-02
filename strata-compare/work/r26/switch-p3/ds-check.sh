#!/bin/bash
# ds-check.sh record | verify | static - r26 switch prep (2026-11-23): THE DEEPSEEK SETUP STAYS UNTOUCHED by the switch.
#   record  writes work/r26/switch-p3/DS-FILES-1123.sha256: the sha256 of every DeepSeek file and of the shared launch path
#           (configs/DS41-daily.json + its rollback .before-c2 + its shared settings + its profile seed; every
#           engine-*-ds41/strata-dsv41; strata-v026's server; deepseek-session.sh, switch-model.sh, strata-ensure.sh,
#           phase_end.sh, run-strata.sh; the four desktop icons). Refuses to overwrite an existing record.
#   verify  sha256sum -c of that record (before / after the switch): exit 0 = every file as recorded
#   static  what the switch and the changed checks touch, read from the files: served-p3.sh writes only configs/P028x.json
#           (+ its .before-p3-<date> copy, its .new temp) and its own log; none of the four changed checks' new lines names
#           a DeepSeek file; "Back to Qwen" (deepseek-session.sh -> strata-ensure.sh -> phase_end.sh -> switch-model.sh
#           strata -> run-strata.sh) starts the promoted config = switch-model.sh's default = configs/P028x.json, checks the
#           model id and the engine's exe against THAT file (no engine sha pinned), so after the switch it starts P3.
# Read only (record writes its one file). The DeepSeek engine's own profile write-back (logs/ds41/daily-profile.bin) and
# its logs are not in the record: they change by design whenever DeepSeek runs.
set -u -o pipefail
WS=/home/USER/ai-speed-testing/strata-compare; D=$WS/work/r26/switch-p3; REC=$D/DS-FILES-1123.sha256
files() {
  printf '%s\n' $WS/configs/DS41-daily.json $WS/configs/DS41-daily.json.before-c2 $WS/configs/DS41-daily.shared-settings.json \
    $WS/configs/DS41-daily-profile.seed.bin
  ls -1 $WS/engine-*-ds41/strata-dsv41 2> /dev/null
  printf '%s\n' $WS/strata-v026/serve/server.py $WS/configs/usability/bin/deepseek-session.sh $WS/switch-model.sh \
    $WS/configs/usability/bin/strata-ensure.sh $WS/bringup/lib/phase_end.sh $WS/run-strata.sh
  ls -1 $HOME/.local/share/applications/{switch-to-deepseek,back-to-qwen,stop-model,steam-stop-model}.desktop 2> /dev/null
}
case ${1:-} in
record)
  [ -e $REC ] && { echo "$REC exists - not overwritten (verify it instead)"; exit 1; }
  files | while read -r f; do [ -f "$f" ] && sha256sum "$f"; done > $REC.tmp && mv $REC.tmp $REC
  echo "recorded $(wc -l < $REC) files -> $REC ($(sha256sum $REC | cut -c1-12))";;
verify)
  [ -s $REC ] || { echo "no record $REC"; exit 1; }
  if out=$(sha256sum -c --quiet $REC 2>&1); then echo "DS FILES AS RECORDED: $(wc -l < $REC) of $(wc -l < $REC) ($(basename $REC))"; exit 0; fi
  echo "DS FILES CHANGED:"; echo "$out"; exit 1;;
static)
  bad=0
  # 1 served-p3.sh writes: every redirect / cp / mv / install / rm target in it
  w=$(grep -oE '(>>? *\$[A-Za-z_]+|cp -p "\$CFG" "\$B"|install -m 664 "\$SRC" "\$CFG.new"|mv "\$CFG.new" "\$CFG"|rm -f \$HOLD|tee -a \$LOGF)' $D/served-p3.sh | sort -u | tr '\n' ' ')
  echo "served-p3.sh writes: $w"
  grep -nE 'DS41|dsv41|deepseek-session|strata-v026|ds-session' $D/served-p3.sh | grep -v '^[0-9]*:#' && { echo "  FAIL: served-p3.sh names a DeepSeek file outside its comments"; bad=1; } \
    || echo "  ok: served-p3.sh names no DeepSeek file outside its comments (only configs/P028x.json, its backup and its log are written; port_gap4.sh waits for a DeepSeek session as for every gap)"
  # 2 the changed checks: their new lines
  for f in $WS/work/r22/port_gap4.sh $WS/work/qwen4-kit/dayone.py /home/USER/ai/deep-research/staging/post7d/boot-resume.sh $WS/work/r23/afetch-adopt/served-afetch.sh; do
    [ -e $f.before-p3 ] || { echo "  (no $f.before-p3: not changed)"; continue; }
    n=$(diff $f.before-p3 $f | grep '^>' | grep -ciE 'DS41|dsv41|deepseek|strata-v026')
    [ "$n" = 0 ] && echo "  ok: $(basename $f): $(diff $f.before-p3 $f | grep -c '^>') new line(s), none names a DeepSeek file" \
      || { echo "  FAIL: $(basename $f): $n new line(s) name a DeepSeek file"; bad=1; }
  done
  # 3 Back to Qwen = the promoted config
  pc=$(grep -o 'STRATA_CFG=\${STRATA_CONFIG:-[^}]*}' $WS/switch-model.sh | head -1 | sed "s/.*:-//; s/}//; s#\\\$WS#$WS#")
  pe=$(grep -o 'CFG=\${STRATA_CONFIG:-[^}]*}' $WS/switch-model.sh | head -1 | sed 's/.*:-//; s/}//; s#\$WS#'$WS'#')
  rs=$(grep -oE '^CFG=\$\{STRATA_CONFIG:-\$WS/[^}]+\}' $WS/run-strata.sh | sed 's/.*\$WS\///; s/}//')
  echo "  deepseek-session.sh promoted_cfg -> $pc; phase_end.sh's CFG -> $pe; run-strata.sh's default -> $WS/$rs"
  [ "$pc" = $WS/configs/P028x.json ] && [ "$pe" = $WS/configs/P028x.json ] && [ "$WS/$rs" = $WS/configs/P028x.json ] \
    && echo "  ok: Back to Qwen and every on-demand start use configs/P028x.json (after the switch: P3)" || { echo "  FAIL: the promoted config is not configs/P028x.json everywhere"; bad=1; }
  if grep -nE 'f4c4f654fb24|153ce47d3ef0|f078f2684360|engine-r23afetch|engine-r22p028x|engine-r26p0217' $WS/configs/usability/bin/deepseek-session.sh $WS/configs/usability/bin/strata-ensure.sh $WS/bringup/lib/phase_end.sh $WS/switch-model.sh $WS/run-strata.sh > /dev/null; then
    echo "  FAIL: a Back to Qwen script pins a Qwen engine"; bad=1
  else echo "  ok: no Back to Qwen script pins a Qwen engine (check_qwen compares the 8080 engine's exe with the promoted config's)"; fi
  grep -q 'want=$(cfg_get "$cfg" exe)' $WS/configs/usability/bin/deepseek-session.sh && echo "  ok: check_qwen's engine = cfg_get <promoted config> exe" || { echo "  FAIL: check_qwen's rule not found"; bad=1; }
  [ $bad = 0 ] && echo "DS STATIC CHECK PASS" || echo "DS STATIC CHECK FAIL"; exit $bad;;
*) sed -n 2,16p "$0"; exit 2;;
esac
