#!/bin/bash
# wait-and-deliver.sh JOB_ID - Karl 11-11: when the deep-research job ends, copy its report (unread) into Karl's research
# inbox and send ONE non-urgent ntfy. Reads only the job's metadata (state, report paths), never the report's text.
set -u
J=${1:?job id}; DR=$HOME/ai/deep-research; INBOX=$DR/inbox; LOG=/home/USER/ai-speed-testing/strata-compare/work/r23/research-1111/wait.log
NTFY=/home/USER/ai-speed-testing/strata-compare/configs/usability/bin/ntfy-note.py
meta() { /usr/bin/python3 -I - "$DR/tools" "$J" <<'PY'
import sys; sys.path.insert(0, sys.argv[1]); import research_common as rc
j = rc.load_job(sys.argv[2]) or {}
print(j.get("state", "missing"), j.get("report_md") or "-", j.get("report_html") or "-")
PY
}
echo "$(date '+%F %T') waiting for job $J" >> "$LOG"
while :; do
  read -r st md html <<< "$(meta)"
  case "$st" in finished|failed|cancelled|missing) break;; esac
  sleep 120
done
echo "$(date '+%F %T') job $J ended: $st" >> "$LOG"
if [ "$st" = finished ] && [ -f "$md" ]; then
  mkdir -p "$INBOX"; n=0
  for f in "$md" "$html"; do [ -f "$f" ] || continue; d="$INBOX/engine-speed-ideas-$(date +%Y%m%d)-$(basename "$f")"; cp -p "$f" "$d" && n=$((n + 1)); done
  echo "$(date '+%F %T') copied $n report file(s) into the inbox" >> "$LOG"
  /usr/bin/python3 -I "$NTFY" "Deep research done" "The engine-speed idea report (local Qwen) is in your research inbox." >> "$LOG" 2>&1 < /dev/null
else
  /usr/bin/python3 -I "$NTFY" "Deep research ended" "The engine-speed idea job ended as $st; no report was copied." >> "$LOG" 2>&1 < /dev/null
fi
echo "$(date '+%F %T') done" >> "$LOG"
