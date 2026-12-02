#!/bin/bash
# gap-series.sh (11-04, Karl: "queue them in the table's order, one per gap between the remaining 7d questions: Gap 19
# (already chained), NLL many-positions, decode items part a, decode items part b, Basalt prompt-path port. P028x stays
# served; nothing switches until item 7 is done."). Runs each gap driver in turn, each one only after the previous gap
# has ended AND the bench queue has started a question since then - so every gap sits between two questions (the
# driver's port_gap4 begin then waits for that question to finish). The first step waits for gap 19 (unit gap19-chain).
# A driver not written yet is waited for (up to 12 h). A driver's exit 1 (refused before its gap opened) skips it;
# exit 3 (kernel-check failure, gap left OPEN), 4 (P028x not back) or any other non-zero exit stops the series with a desktop alert and a NOTES line: Karl decides. Children get 8>&- 9>&-.
set -u
SC=/home/USER/ai-speed-testing/strata-compare; Q=/home/USER/ai/deep-research/logs/bench2-queue.log
L=$SC/results/r23/gap-series.log; mkdir -p $SC/results/r23
# a step written '+path' runs right after the previous gap, with no question in between (Karl 11-05: the screen rerun
# reuses the decode-path check's downtime)
STEPS=(work/ds41/gate/gap-ctie-served.sh)
say() { echo "$(date '+%F %T') $*" | tee -a $L; }
# 11-13 (Karl, "Close Steam first"; review MUST 2): an alert names Steam while it runs (no model starts beside it; a
# gap's end waits for it) - bringup/lib/steam-guard.sh check: exit 3 = Steam runs. Backup: gap-series.sh.before-review1113
STEAM_GUARD=/home/USER/ai-speed-testing/strata-compare/bringup/lib/steam-guard.sh
steam_note() { local r=0; bash "$STEAM_GUARD" check > /dev/null 2>&1 < /dev/null 8>&- 9>&- || r=$?
  [ "$r" = 3 ] && echo " - NOTE: Steam is running (no model starts while it runs; quit it with Steam > Exit)"; return 0; }
alert() { local m; m="$1$(steam_note)"; say "$m"; echo "$(date '+%m-%d %H:%M') GAP SERIES STOPPED: $m" >> $SC/NOTES.md
          notify-send -a "Strata gaps" -u critical "Gap series stopped" "$m" 2> /dev/null || true; }
# a question has started after the gap launched at time T ended: the first "hold released" line at or after T (the
# queue logs it when the gap's hold goes), then a "running" line at or after that - or the queue has nothing left / is
# not running. (During a gap the queue is held, so no question can start between T and the release.)
# 11-05: an idle queue counts as "nothing left" only when the post-7d chain is not about to start the next plan -
# otherwise the gaps would run back to back after 7d's last question and hold the next plan off for hours
nothing_left() { ! systemctl --user is-active -q post7d-chain.service; }
started_after_gap() { local rel run
  rel=$(awk -v t="$1" 'substr($0, 1, 19) >= t && /hold released/ {print substr($0, 1, 19); exit}' $Q)
  # 11-05 14:3x fix: no release logged yet + the queue active = wait (the 07:0x edit returned 0 here, which started Basalt a
  # straight after the screen rerun with no question in between)
  if [ -z "$rel" ]; then systemctl --user is-active -q deep-research-bench.service && return 1; nothing_left; return; fi
  # 11-05 18:4x (audit AUDIT-1105.md #6): only TIMESTAMPED lines count - the queue's untimestamped LDR / proxy status
  # lines ("LDR (...): running") sort after any date, so an old one matched at once and every gap counted as followed
  # by a question
  run=$(awk -v t="$rel" '/^20[0-9][0-9]-[0-9][0-9]-[0-9][0-9] [0-9][0-9]:[0-9][0-9]:[0-9][0-9] / && substr($0, 1, 19) >= t && /: running/ {print; exit}' $Q)
  [ -n "$run" ] && return 0
  systemctl --user is-active -q deep-research-bench.service || { nothing_left; return; }
  awk -v t="$rel" 'substr($0, 1, 19) >= t && /queue finished|all planned questions done/ {f = 1} END {exit !f}' $Q && nothing_left; }

say "series start: ${STEPS[*]}; first after gap19-chain"
for i in $(seq 5040); do systemctl --user is-active -q gap19-chain.service || break; sleep 10; done
systemctl --user is-active -q gap19-chain.service && { alert "gap 19 still running after 14 h - series not started"; exit 1; }
t_gap=${GAP19_T0:-2026-11-04 10:01:28}; say "gap 19 ended (it set the hold at $t_gap)"
KEEP=$SC/tmp/gap-keep-hold; HOLDF=/home/USER/ai/deep-research/tmp/bench2.hold
# Karl 11-05: a refused step gets ONE retry at the next question boundary (a question started after its refusal), then
# it is skipped with an alert. SERIES_RETRIED = steps already retried, SERIES_RETRY_AT = the first step's refusal time
# (both set by a restart waiter when a step refused under the previous series)
RETRIED=" ${SERIES_RETRIED:-} "; retry_at=${SERIES_RETRY_AT:-}
# 11-06 (Claude): the boundary = a question that started after the previous gap ENDED (t_end: recorded when its driver
# returned; SERIES_T_END for the first step of a restarted series). The old test needed the queue's "hold released"
# line, which the queue logs only when it was waiting at the hold - on 11-05 23:26 the gap ended during its 10-min retry
# sleep, then the queue restarted on a new plan: no such line, and gap-ud31.sh waited for 7 h beside running questions.
t_end=${SERIES_T_END:-}
# 11-06 (Karl, the DeepSeek launcher): no driver starts during a DeepSeek session (tmp/ds-session of this boot)
ds_session() { grep -qsF "boot $(cat /proc/sys/kernel/random/boot_id)" $SC/tmp/ds-session; }
boundary() { if [ -n "$t_end" ]; then question_since "$t_end"; else started_after_gap "$t_gap"; fi; }
question_since() {   # a TIMESTAMPED question line at or after $1, or the queue has nothing left
  awk -v t="$1" '/^20[0-9][0-9]-[0-9][0-9]-[0-9][0-9] [0-9][0-9]:[0-9][0-9]:[0-9][0-9] / && substr($0, 1, 19) >= t && /: running/ {f = 1; exit} END {exit !f}' $Q && return 0
  systemctl --user is-active -q deep-research-bench.service && return 1
  nothing_left
}
for ((idx = 0; idx < ${#STEPS[@]}; idx++)); do
  s=${STEPS[$idx]}; nxt=${STEPS[$((idx + 1))]:-}
  now=0; case $s in +*) now=1; s=${s#+};; esac
  f=$SC/$s
  # a driver is used only after Claude reviewed it and wrote "$f.ready"; the series runs a snapshot copy, so a later
  # edit of the driver cannot change a running gap
  for i in $(seq 4320); do [ -f "$f.ready" ] && bash -n "$f" 2> /dev/null && break; sleep 10; done
  { [ -f "$f.ready" ] && bash -n "$f" 2> /dev/null; } || { alert "driver $s not ready (no .ready file, or bash -n fails) after 12 h"; exit 1; }
  snap=$SC/results/r23/run-copies/$(basename "$f" .sh)-$(date +%m%d-%H%M).sh; mkdir -p $SC/results/r23/run-copies; cp -p "$f" "$snap"
  if [ -n "$t_end" ]; then bwhat="the gap that ended at $t_end"; else bwhat="the gap launched at $t_gap"; fi
  say "$s ready; waiting for a question to start after $bwhat"
  ra=$retry_at; retry_at=""
  if [ -n "$ra" ]; then say "$s: its one retry waits for a question to start after its refusal at $ra"
    until question_since "$ra"; do sleep 10; done
  elif [ $now = 1 ]; then say "$s runs right after the previous gap (no question in between)"
  else   # 11-05 (audit #12): no blind launch after 4 h - keep waiting for a question, with a notice every 4 h
    w=0; until boundary; do
      sleep 10; w=$((w + 1))
      if [ $((w % 1440)) = 0 ]; then say "$s: still no question since the gap launched at $t_gap ($((w / 360)) h) - still waiting"
        notify-send -a "Strata gaps" "Gap series waiting" "$s: no research question has started for $((w / 360)) h (see $L)" 2> /dev/null || true; fi
    done
  fi
  say "a question started after that gap: $(grep -E '^20[0-9][0-9]-[0-9][0-9]-[0-9][0-9] [0-9:]+ .*: running' $Q | tail -1 | cut -c1-110); starting $s"
  if ds_session; then say "$s: a DeepSeek session holds the GPUs - waiting for Back to Qwen"
    while ds_session; do sleep 30; done; say "$s: the DeepSeek session is over - going on"; fi
  t_prev=$t_gap; t_gap=$(date '+%F %T')
  # 11-05 (Karl): the next step runs straight after this gap -> this gap's end keeps the research queue held for it
  case $nxt in +*) echo "${nxt#+}" > $KEEP; say "the next step (${nxt#+}) runs straight after: this gap's end keeps the queue held";; *) rm -f $KEEP;; esac
  say "running the snapshot $snap"
  bash "$snap" 8>&- 9>&- >> $L 2>&1
  rc=$?; say "$s exit $rc"
  t_end_prev=$t_end; t_end=$(date '+%F %T')    # 11-06: this gap's end (a refusal below restores the previous one)
  if [ $rc = 3 ]; then alert "$s: kernel-check failure, the gap is left OPEN (8080 down) - Karl decides"; exit 3; fi
  # a step that ended without consuming the keep marker leaves no stale marker; a straight-after step that refused leaves
  # no queue held for it
  [ $rc != 0 ] && rm -f $KEEP
  if [ $rc = 1 ] && [ $now = 1 ] && grep -q 'held for the next series step' $HOLDF 2> /dev/null && ! [ -s $SC/tmp/port-gap.lockpid ]; then
    rm -f $HOLDF; say "$s refused: the hold kept for it is lifted (queue released)"; fi
  # 11-05 18:4x (audit #1): an exit 1 with the gap still OPEN (test lock holder recorded) is a crash after begin, not a
  # refusal - skipping it would leave the next driver waiting for the test lock forever
  if [ $rc = 1 ] && [ -s $SC/tmp/port-gap.lockpid ] && ! ds_session; then
    alert "$s exited 1 with its gap still OPEN (tmp/port-gap.lockpid set, 8080 down) - a crash after begin, not a refusal - Karl decides"; exit 1; fi
  if [ $rc = 1 ]; then   # the drivers' exit 1 = refused before the gap opened, 8080 untouched
    t_gap=$t_prev; t_end=$t_end_prev
    case "$RETRIED" in
      *" $s "*)   # its one retry refused too: skip it, alert Karl
        say "$s refused again on its one retry (exit 1; 8080 untouched) - skipped; the next step goes on"
        notify-send -a "Strata gaps" -u critical "Gap skipped" "$s refused twice (its one retry too) - skipped; see $L$(steam_note)" 2> /dev/null || true
        echo "$(date '+%m-%d %H:%M') GAP SERIES: $s refused twice (before opening its gap, also on its one retry) - SKIPPED; Karl decides whether to rerun it" >> $SC/NOTES.md
        continue ;;
    esac
    RETRIED="$RETRIED$s "; retry_at=$(date '+%F %T'); idx=$((idx - 1))
    say "$s refused before opening its gap (exit 1; 8080 untouched) - one retry at the next question boundary (Karl 11-05)"
    echo "$(date '+%m-%d %H:%M') GAP SERIES: $s refused before opening its gap (exit 1) - one retry after the next question starts" >> $SC/NOTES.md
    continue; fi
  if [ $rc != 0 ]; then alert "$s did not complete (exit $rc; see $L)"; exit 1; fi
done
say "series done"
