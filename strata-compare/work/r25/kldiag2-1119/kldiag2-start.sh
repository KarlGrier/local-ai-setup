#!/bin/bash
# kldiag2-start.sh - the starter of gap-kldiag2.sh (11-19 night, the fork hunt). Started by Claude as a user unit:
#   systemd-run --user --unit=kldiag2 --description="fork-on KL diagnosis" /bin/bash <this file>
# Refuses (exit 6, a critical alert) unless gap-kldiag2.sh.ready names the driver's current sha256 (first 12 hex) as
# "sha256 <12>" and bash -n passes; runs a snapshot copy (results/r25/run-copies/, cp -p, its sha checked) once, no
# retries, with 8>&- 9>&- and stdin from /dev/null; a result.txt not starting with DONE -> a critical alert. Holds no lock.
set -u
exec 8>&- 9>&-
WS=/home/USER/ai-speed-testing/strata-compare; K=$WS/work/r25/kldiag2-1119; DRV=$K/gap-kldiag2.sh
LOG=$WS/results/r25/kldiag2-1119-starter.log; RES=$WS/results/r25/kldiag2-1119/result.txt; COP=$WS/results/r25/run-copies
say() { echo "$(date '+%F %T') kldiag2-start: $*" >> $LOG; }
alert() { notify-send -a "Strata gaps" -u critical "kldiag2 gap" "$1" 2> /dev/null || say "(notify-send failed)"; }
mkdir -p $COP
want=$(sed -n 's/^sha256 \([0-9a-f]\{12\}\)$/\1/p' $DRV.ready 2> /dev/null | head -1)
have=$(sha256sum $DRV | cut -c1-12)
if [ -z "$want" ] || [ "$want" != "$have" ] || ! bash -n $DRV; then
  say "REFUSED: the driver is not the reviewed one (ready '$want', now '$have') or bash -n fails"; alert "not started: the driver changed since its review"; exit 6
fi
SNAP=$COP/gap-kldiag2-$(date +%m%d-%H%M).sh
cp -p $DRV $SNAP
[ "$(sha256sum $SNAP | cut -c1-12)" = "$want" ] || { say "REFUSED: the snapshot's sha differs"; alert "not started: the snapshot's sha differs"; exit 6; }
say "start $SNAP (sha256 $want)"
/bin/bash $SNAP 8>&- 9>&- < /dev/null >> $LOG 2>&1
rc=$?
say "the driver exit $rc; result: $(head -c 300 $RES 2> /dev/null)"
case "$(head -c 4 $RES 2> /dev/null)" in
  DONE) : ;;
  *) alert "the gap ended without DONE (exit $rc) - see results/r25/kldiag2-1119/summary.txt" ;;
esac
exit $rc
