#!/bin/bash
# run-gpu-tonight.sh [--list | --chain | --dry-run] - the "Run GPU work tonight" desktop icon (Karl 2026-11-13).
# During the evening/weekend pause, runs ONLY gaps that are already reviewed and marked ready (work/r24/gaps/ready/
# GAP.ready, the starter re-checks it) and not yet done, back to back, in the schedule order, each through its own
# reviewed starter with every normal precondition (pre-gap NVRM check, Steam gate, kwatch, foreign GPU user, memory
# floor - all inside the driver). Opens a NIGHT window in work/r24/schedule/workwin.py (ready gaps only, until 07:00;
# no desk work), stops before a gap that would end after 07:00, then makes sure the daily is back and stops. Results
# are read at 7 AM. If nothing is ready it says so and does nothing.
#   (no option)  the icon: list, open the night window, start the chain as a transient unit, show what runs
#   --list       print "GAP minutes" for each ready, not-done gap (used by the 17:45 note)
#   --chain      the chain itself (run by the transient unit)
#   --dry-run    show what would run; nothing is started or written
W=/home/USER/ai-speed-testing/strata-compare; G=$W/work/r24/gaps; R=$W/results/r24/gaps
WW=$W/work/r24/schedule/workwin.py; NTFY=$W/configs/usability/bin/ntfy-note.py
ORDER="A1 A2 A3 A4 A5 B1 X9 X14ref C256 A3c A3p GBAL BV X11S FE"   # (11-17 night: every r24 gap in schedule order; done ones are skipped)
LOG=$W/logs/run/run-gpu-tonight.log
say() { echo "$*"; echo "$(date '+%F %T') $*" >> "$LOG"; }
pause_end() { if [ -t 0 ]; then printf '\nPress Enter to close this window. '; read -r _ || true; fi; }
worst_min() {   # the gap's worst case in minutes: the driver's own number if it offers one, else max_min + 15
  local a=$G/arms/$1.json w
  w=$(/usr/bin/python3 -I -B "$G/r24_rules.py" worst "$a" 2> /dev/null | tail -1)
  [[ "$w" =~ ^[0-9]+$ ]] && { echo "$w"; return; }
  /usr/bin/python3 -I -c 'import json,sys; d=json.load(open(sys.argv[1])); print(int(d.get("max_min", 60)) + 15)' "$a" 2> /dev/null || echo 75
}
is_done() { head -1 "$R/$1/result.txt" 2> /dev/null | grep -qE '^DONE \(|RESULT: DONE'; }   # (11-17 night: result.txt starts "DONE (")
ready_list() {   # GAP minutes, in order, for gaps with a .ready file and no DONE result
  local g; for g in $ORDER; do
    [ -s "$G/ready/$g.ready" ] && [ -f "$G/arms/$g.json" ] && ! is_done "$g" && echo "$g $(worst_min "$g")"
  done
}
case "${1:-}" in
  --list) ready_list; exit 0 ;;
  --dry-run)
    L=$(ready_list); if [ -z "$L" ]; then echo "Run GPU work tonight: nothing is reviewed and ready - nothing would run."; exit 0; fi
    echo "Would run, back to back (worst-case minutes):"; echo "$L" | sed 's/^/  /'
    echo "total ~$(echo "$L" | awk '{s += $2} END {print s}') min; window now: $(/usr/bin/python3 -I "$WW" status)"; exit 0 ;;
  --chain)
    say "chain start: $(ready_list | tr '\n' ' ')"; done_list=""
    for g in $(ready_list | awk '{print $1}'); do
      m=$(worst_min "$g")
      if ! /usr/bin/python3 -I "$WW" may-start "$m" > /dev/null; then say "$g not started: $(/usr/bin/python3 -I "$WW" may-start "$m") - the chain stops"; break; fi
      say "$g: starting (worst ~$m min)"
      bash "$G/r24-start.sh" "$g" < /dev/null > /dev/null 2>&1 7>&- 8>&- 9>&-; rc=$?
      say "$g: starter exit $rc ($(tail -1 "$R/$g/result-line.txt" 2> /dev/null | cut -c1-160))"
      done_list="$done_list $g:$rc"
      [ $rc -eq 3 ] && { say "kernel stop or no result: the chain stops (Karl reads it at 7 AM)"; break; }
      [ $rc -ne 0 ] && { say "$g did not finish cleanly: the chain stops"; break; }
    done
    if ! curl -s -m 5 http://127.0.0.1:8080/health | grep -q '"loaded": *true'; then
      say "the daily is not serving after the chain: starting it (strata-ensure; the Steam gate applies)"
      bash "$W/configs/usability/bin/strata-ensure.sh" < /dev/null > /dev/null 2>&1 7>&- 8>&- 9>&-; say "strata-ensure exit $?"
    fi
    {
      echo "Run GPU work tonight, $(date '+%F'): ran${done_list:- nothing}"
      for g in $ORDER; do [ -f "$R/$g/result-line.txt" ] && echo "  $g: $(tail -1 "$R/$g/result-line.txt" | cut -c1-200)"; done
      echo "8080 at the end: $(curl -s -m 5 http://127.0.0.1:8080/health | grep -o '"loaded": *[a-z]*' || echo 'not answering')"
    } > "$W/results/r24/NIGHT-$(date +%F).txt"
    /usr/bin/python3 -I "$NTFY" "GPU work tonight" "Done:${done_list:- nothing ran}. Results at 7 AM." > /dev/null 2>&1 || true
    say "chain end"; exit 0 ;;
  "") ;;
  *) echo "usage: $0 [--list | --chain | --dry-run]"; exit 2 ;;
esac
L=$(ready_list)
if [ -z "$L" ]; then
  say "Run GPU work tonight: nothing is reviewed and ready - nothing was started."
  notify-send -a "Strata gaps" "Run GPU work tonight" "Nothing is reviewed and ready, so nothing was started." 2> /dev/null || true
  pause_end; exit 0
fi
total=$(echo "$L" | awk '{s += $2} END {print s}')
/usr/bin/python3 -I "$WW" set night "Run GPU work tonight (icon)" > /dev/null
u=gpu-tonight-$(date +%m%d%H%M)
if systemd-run --user --unit="$u" --description="Run GPU work tonight (Karl's icon)" /bin/bash "$0" --chain < /dev/null > /dev/null 2>&1 7>&- 8>&- 9>&-; then
  say "Started ($u): $(echo "$L" | awk '{printf "%s (~%s min) ", $1, $2}')- about $total min in all, back to back. Each gap checks the NVRM pre-gap check, Steam, kwatch and other GPU users itself. The daily comes back at the end. Results at 7 AM."
else
  say "Could not start the chain unit - nothing runs."; pause_end; exit 1
fi
sleep 4; exit 0
