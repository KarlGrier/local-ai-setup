#!/bin/bash
# kwatch.sh - round 19 (after the RAM fault at 6200 MT/s): follows the kernel log and, at the first error line, stops
# everything: records the line (logs/r19/kwatch.log, tmp/r19/KERNEL_ERROR), puts STOP at the head of the queue (the rest
# saved in work/r19/queue-at-kernel-error.txt), kills the queue's job tree by PID (tmp/r19/queue.pid) and every process named
# strata, strata-host (v0.2.8+'s engine name) or stressapptest, then exits. The user's rule: check the kernel log after each big run and stop at the first error.
# 11-05 (audit AUDIT-1105.md #13): strata-vision and strata-dsv41 (the DeepSeek engine) are stopped too - they were missed.
#   start:  systemctl --user start kwatch (user service since 2026-10-19, starts with the session at boot)   stop: systemctl --user stop kwatch
#   test:   bringup/lib/kwatch.sh --simulate   - the same stop once, now, logged as SIMULATED (no kernel error needed)
# 2026-10-18: the stop also ends Strata's server wrappers (serve/server.py): a wrapper left running kept 8080 taken, so
# the on-demand launcher waited for a ready that never came, and it would have reloaded the model on the next request.
WS=/home/USER/ai-speed-testing/strata-compare; cd $WS
LOG=logs/r19/kwatch.log; FLAG=tmp/r19/KERNEL_ERROR; Q=bringup/lib/queue.txt
mkdir -p logs/r19 tmp/r19
# 2026-11-13 (Karl): the NVRM DMA-mapping / VA-space failures of the 11-11 22:46 event also stop runs and hold the queue
# (intermapRegisterDmaMapping Failed to insert, gpu_vaspace.c assertions, dmaAllocMapping can't update VA space); backup
# kwatch.sh.before-nvrmmap1113. If Steam launches trip them regularly, tell Karl - never loosen them.
PAT='Oops|BUG:|kernel BUG|Machine check|mce: |\[Hardware Error\]|EDAC .*(error|CE|UE)|Bad page|Bad rss|general protection|soft lockup|hung_task|blocked for more than|Out of memory|oom-kill|oom_reaper|NVRM: Xid|segfault|WARNING: CPU|WARNING: [^ ]+:[0-9]+ at |\[ cut here \]|watchdog: |page allocation failure|I/O error|nvme.*(timeout|reset)|NVRM: intermapRegisterDmaMapping: Failed to insert|NVRM: .*Assertion failed: .*gpu_vaspace\.c|NVRM: dmaAllocMapping_[A-Za-z0-9]+: can.t update VA space'
# 2026-11-11 (Karl): exactly this informational boot line is ignored - the MCE decoder loading prints
# "MCE: In-kernel MCE decoding enabled.", which matches "mce: " case-insensitively and failed the 11-11 boot check.
# Every real MCE / [Hardware Error] / EDAC error line still matches. boot-resume.sh's prevboot_scan reads this same
# IGNORE line. Backup: kwatch.sh.before-mceinfo1111.
IGNORE='In-kernel MCE decoding enabled'
# 2026-11-14 (Karl): "I/O error" lines about a USB storage disk (the stick pulled while mounted at 16:56, and powered off
# while a read was in flight at 17:22 - both stopped the daily) are noted in this log and stop nothing. The decision is
# bringup/lib/kwatch-usb.sh (sourced, in this loop: no extra process; boot-resume.sh's previous-boot scan sources it
# too). The internal NVMe disks, any disk not on USB and every other pattern stop everything as before. The file
# missing or broken: every line as before (strict), and a line here says so. Backup kwatch.sh.before-usb1114.
USBF=$WS/bringup/lib/kwatch-usb.sh
if ! { [ -r "$USBF" ] && source "$USBF" && declare -F kusb_track > /dev/null && declare -F kusb_ignorable > /dev/null; }; then
  echo "$(date -Is) kwatch: $USBF missing or broken - USB-disk I/O errors stop everything as before" >> $LOG
  kusb_track() { :; }; kusb_ignorable() { return 1; }
fi
desc() { local p; for p in $(pgrep -P $1); do desc $p; echo $p; done; }
wrappers() {   # Strata's server wrappers: the engines' parents, and any wrapper in a pid file (its engine may be gone)
  local p pp f
  for p in $(pgrep -x 'strata|strata-host|strata-vision|strata-dsv41'); do pp=$(ps -o ppid= -p $p | tr -d ' '); [ -n "$pp" ] && echo $pp; done
  for f in logs/run/strata-*.pid; do [ -f "$f" ] && cat "$f"; done
}
stop_all() {   # $1 = the line that triggered it, $2 = label
  local line=$1 label=$2 p c w ws=""
  echo "$(date -Is) $label: $line" >> $LOG
  echo "$line" > $FLAG
  # Karl 11-05: the alert says what fired and how to clear it after a check (the watcher itself is unchanged)
  local msg="kwatch fired ($label, $(date '+%F %H:%M')): ${line:0:300} -- It stopped the Strata engines and server wrappers; the kernel-log tail is in strata-compare logs/r19/kwatch.log. To clear it after your check: rm ~/ai-speed-testing/strata-compare/tmp/r19/KERNEL_ERROR; systemctl --user restart kwatch; then ~/ai-speed-testing/strata-compare/bringup/lib/kcheck.sh must exit 0 (a taint bit W/D/M/B/L in /proc/sys/kernel/tainted, now $(cat /proc/sys/kernel/tainted), clears only with a reboot)."
  echo "* $msg" | tee -a $WS/NOTES.md >> /home/USER/ai/deep-research/NOTES.md
  DBUS_SESSION_BUS_ADDRESS=${DBUS_SESSION_BUS_ADDRESS:-unix:path=/run/user/$(id -u)/bus} notify-send -a "Kernel watch" -u critical "Kernel error - engines stopped" "$msg" 2> /dev/null || true
  cp $Q work/r19/queue-at-kernel-error.txt; { echo STOP; cat $Q; } > $Q.new && mv $Q.new $Q
  if [ -f tmp/r19/queue.pid ] && kill -0 "$(cat tmp/r19/queue.pid)" 2>/dev/null; then
    kids=$(desc "$(cat tmp/r19/queue.pid)"); [ -n "$kids" ] && kill $kids 2>/dev/null
    echo "$(date -Is) killed the queue's jobs: $kids" >> $LOG
  fi
  for w in $(wrappers | sort -u); do grep -qa "serve/server.py" /proc/$w/cmdline 2>/dev/null && ws="$ws $w"; done
  for p in $(pgrep -x 'strata|strata-host|strata-vision|strata-dsv41') $(pgrep -x stressapptest) $ws; do
    c=$(cat /proc/$p/comm 2>/dev/null); kill $p 2>/dev/null && echo "$(date -Is) killed $p ($c)" >> $LOG
  done
  for i in $(seq 15); do w=""; for p in $ws; do kill -0 $p 2>/dev/null && w="$w $p"; done; [ -z "$w" ] && break; sleep 1; done
  for p in $w; do kill -KILL $p 2>/dev/null && echo "$(date -Is) killed -9 $p (server wrapper still there after 15 s)" >> $LOG; done
  sleep 3; journalctl -k -b 0 --no-pager -o short-iso | tail -40 >> $LOG
}
if [ "${1:-}" = --simulate ]; then
  stop_all "SIMULATED (kwatch.sh --simulate, $(date -Is))" "SIMULATED STOP"
  echo "$(date -Is) simulated stop done (the running watcher, if any, keeps watching)" >> $LOG; exit 0
fi
echo $$ > tmp/r19/kwatch.pid
echo "$(date -Is) kwatch start (pid $$, tainted $(cat /proc/sys/kernel/tainted))" >> $LOG
journalctl -k -f -n 0 --no-pager -o short-iso | {
  # (11-14) first the USB disks of this boot so far, as boot-resume.sh's scan sees them (the follow above has already
  # started, so new lines wait in the pipe meanwhile; a line in both is only learned twice)
  while IFS= read -r l; do kusb_track "$l"; done < <(timeout 60 journalctl -k -b 0 --no-pager -o short-iso 2> /dev/null)
  while IFS= read -r line; do
    kusb_track "$line"
    grep -qF "$IGNORE" <<< "$line" && continue
    grep -qiE "$PAT" <<< "$line" || continue
    if kusb_ignorable "$line" "$PAT"; then
      echo "$(date -Is) kwatch ignored (a USB storage disk, Karl 11-14): $line" >> $LOG; continue
    fi
    stop_all "$line" "KERNEL ERROR"
    echo "$(date -Is) kwatch stop (tainted $(cat /proc/sys/kernel/tainted))" >> $LOG
    pkill -P $$ journalctl 2>/dev/null; exit 0
  done
  exit 3                                    # the kernel-log stream ended without a stop
}
if [ "${PIPESTATUS[1]}" != 0 ]; then        # (11-14) never a silent watcher: say so, critically (kcheck.sh fails too)
  echo "$(date -Is) kwatch: the kernel-log stream ended without a stop - the watcher is NOT running" >> $LOG
  DBUS_SESSION_BUS_ADDRESS=${DBUS_SESSION_BUS_ADDRESS:-unix:path=/run/user/$(id -u)/bus} notify-send -a "Kernel watch" -u critical "Kernel watch stopped watching" "kwatch's kernel-log stream ended without a stop; nothing watches the kernel log now. systemctl --user restart kwatch, then kcheck.sh." 2> /dev/null || true
  exit 1
fi
