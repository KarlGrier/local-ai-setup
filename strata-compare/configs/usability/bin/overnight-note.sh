#!/bin/bash
# overnight-note.sh [--dry-run] - Karl 2026-11-13: around 5:45 PM on weekdays (and when a weekend window Karl set
# ends), one non-urgent line to his phone: is there reviewed, ready GPU work worth running overnight, and roughly how
# long it would take. Read-only apart from the note (ntfy-note.py: non-urgent, path-free, the topic never printed).
W=/home/USER/ai-speed-testing/strata-compare; B=$W/configs/usability/bin
L=$("$B/run-gpu-tonight.sh" --list 2> /dev/null)
if [ -n "$L" ]; then
  n=$(echo "$L" | wc -l); total=$(echo "$L" | awk '{s += $2} END {print s}')
  msg="Ready for tonight: $(echo "$L" | awk '{printf "%s%s", (NR > 1 ? ", " : ""), $1}') - about $(( (total + 29) / 60 )) h ($total min worst case). Press 'Run GPU work tonight' to run it."
else
  msg="No reviewed GPU work is ready for tonight."
fi
if [ "${1:-}" = --dry-run ]; then echo "$msg"; exit 0; fi
/usr/bin/python3 -I "$B/ntfy-note.py" "Overnight GPU work" "$msg"
