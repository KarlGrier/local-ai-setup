#!/bin/bash
# nogap-run.sh LOG CMD... (11-05, Karl: "Builds and other heavy CPU work run under nice -n 19 and only while no gap is
# open; check the gap's hold before starting, and pause if one opens.") Runs CMD under nice -n 19 in its own process
# group. A gap counts as OPEN while tmp/port-gap.lockpid is non-empty (the driver took the test lock and stopped 8080 -
# measurements run); a hold file alone (a driver waiting for a research question) is not an open gap. Before starting
# it waits while a gap is open; while CMD runs it checks every 5 s and freezes the whole process group (SIGSTOP) as soon
# as a gap opens, resuming it (SIGCONT) when the gap closes. Exit = CMD's exit status. Children get 8>&- 9>&-.
# 11-10 (review of the weekly backup job): the freeze is by SESSION, not process group. `timeout` and ninja put their
# children in new process groups (never a new session), so `kill -STOP -- -PGID` left them running through a gap.
# CMD starts as a session leader (setsid); every poll while a gap is open stops each process of that session by PID
# (again each poll, so a child forked during the freeze is caught); resuming continues each one. A process that
# makes its own session (a systemd scope, a nested setsid) is outside, by design. NOGAP_LP overrides the gap file
# (tests only). Backup: nogap-run.sh.before-session1110.
set -u
SC=/home/USER/ai-speed-testing/strata-compare; LP=${NOGAP_LP:-$SC/tmp/port-gap.lockpid}
LOG=${1:?usage: nogap-run.sh LOG CMD...}; shift
log() { echo "$(date '+%F %T') nogap-run: $*" >> "$LOG"; }
gap_open() { [ -s "$LP" ]; }
while gap_open; do log "a gap is open ($(cat "$LP" 2> /dev/null)) - waiting to start"; sleep 30; done
log "start: $*"
setsid nice -n 19 "$@" 8>&- 9>&- >> "$LOG" 2>&1 < /dev/null &
pid=$!; sleep 1; sid=$(ps -o sid= -p $pid 2> /dev/null | tr -d ' '); sid=${sid:-$pid}
members() { ps -o pid= -s "$sid" 2> /dev/null | tr -d ' '; }   # every process of CMD's session, by PID
signal_all() { local p n=0; for p in $(members); do kill -"$1" "$p" 2> /dev/null && n=$((n + 1)); done; echo $n; }
stopped=0
while kill -0 $pid 2> /dev/null; do
  if gap_open; then
    n=$(signal_all STOP)                                 # each poll: also catches a child forked during the freeze
    [ $stopped = 1 ] || { stopped=1; log "gap opened - session $sid frozen ($n processes)"; }
  elif [ $stopped = 1 ]; then
    n=$(signal_all CONT); stopped=0; log "gap closed - session $sid resumed ($n processes)"
  fi
  sleep 5
done
wait $pid; rc=$?
log "end: rc $rc"
exit $rc
