#!/bin/bash
# pregap-nvrm-check.sh [--since "2026-11-13 13:00"] [--min-hours 3] - Karl 2026-11-13: before the first gap of the
# engine-speed round, (1) the kernel log since the 13:00 resume has no NVRM error / Xid lines (the 11-08 / 11-11
# DMA-mapping + NV_ERR_NO_MEMORY kind, or any other), and (2) the daily has served on 8080 for a few hours in that
# time without them. Read-only. Exit 0 = PASS, 1 = FAIL (prints why), 2 = not enough serving time yet (look again later).
SINCE="2026-11-13 13:00"; MINH=3
while [ $# -gt 0 ]; do case $1 in --since) SINCE=$2; shift 2;; --min-hours) MINH=$2; shift 2;; *) echo "usage: $0 [--since TIME] [--min-hours H]"; exit 2;; esac; done
W=/home/USER/ai-speed-testing/strata-compare
nv=$(journalctl -k --since "$SINCE" --no-pager -o short-iso 2> /dev/null | grep -E 'NVRM|Xid' | grep -v -E 'loading NVIDIA|Open Kernel Module|Mode Setting Driver')
nn=$(printf '%s' "$nv" | grep -c . || true)
# serving time: 8080 run logs started at or after SINCE that reached "ready", up to their last write (or now if live)
s0=$(date -d "$SINCE" +%s); secs=0; runs=0
for f in "$W"/logs/run/strata_*_8080.log; do
  b=$(basename "$f"); st=$(date -d "$(sed -E 's/strata_([0-9]{4})([0-9]{2})([0-9]{2})T([0-9]{2})([0-9]{2})([0-9]{2})_8080\.log/\1-\2-\3 \4:\5:\6/' <<< "$b")" +%s 2> /dev/null) || continue
  [ "$st" -ge "$s0" ] || continue; grep -q '^ready:' "$f" || continue
  e=$(stat -c %Y "$f"); [ "$(( $(date +%s) - e ))" -lt 120 ] && e=$(date +%s); secs=$(( secs + e - st )); runs=$((runs + 1))
done
reqs=$(cat "$W"/logs/run/strata_*_8080.log 2> /dev/null | grep -c -E '^\[strata\] done: ' || true)
h=$(awk -v s=$secs 'BEGIN { printf "%.1f", s / 3600 }')
echo "pre-gap NVRM check since $SINCE: kernel NVRM/Xid lines: $nn; the daily served ${h} h over $runs run(s)"
if [ "$nn" -gt 0 ]; then echo "FAIL: NVRM/Xid lines since $SINCE (first: $(printf '%s\n' "$nv" | head -1 | cut -c1-160)) - no gap; tell Karl"; exit 1; fi
awk -v s=$secs -v m=$MINH 'BEGIN { exit !(s >= m * 3600) }' || { echo "NOT YET: under $MINH h of serving since $SINCE - look again later"; exit 2; }
echo "PASS: no NVRM/Xid lines and >= $MINH h of serving since $SINCE"; exit 0
