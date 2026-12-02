# kwatch-usb.sh - Karl 2026-11-14: kernel "I/O error" lines about a USB storage disk stop nothing (a stick pulled while
# mounted, 16:56; powered off while a read was still in flight, 17:22 - both stopped the daily). Sourced (bash, no extra
# process) by bringup/lib/kwatch.sh (the live watcher) and by ~/ai/deep-research/staging/post7d/boot-resume.sh (its
# scan of the previous boot's kernel log), so both decide the same way from the same kind of history (the whole boot).
#   kusb_track LINE        every kernel line: which SCSI host is usb-storage / uas now ("scsi hostN: ..." sets or clears
#                          it: host numbers are reused), which sd disk is on which host now (every "sd H:C:T:L: [sdX]" line
#                          sets or clears it: the capacity line comes before the partition read, so a reused name is
#                          re-judged before its first I/O)
#   kusb_ignorable LINE PAT  0 = note it, stop nothing - only if ALL hold: the line has "I/O error"; it matches no other
#                          part of kwatch's PAT (PAT without its "I/O error" alternative, case-insensitive, as kwatch's
#                          grep -i); its message (after " kernel: ") names at least one sd disk and every sd disk it names
#                          is on a USB host now; and it names no other kind of block device (nvme, dm-, loop, mmcblk, sr,
#                          md, vd, xvd, zram, nbd). Anything else: 1 (kwatch stops as before).
# Backup / first try (an awk filter, dropped after the review: mawk -W interactive ends its input at a 4 KB line):
# work/kwatch-usb/kwatch-usb.awk.first-try-1114.
declare -gA KUSB_HOST=() KUSB_DISK=()
kusb_track() {
  local m=${1#* kernel: } h r d
  if [[ $m =~ ^scsi\ host([0-9]+):\ (.*)$ ]]; then
    h=${BASH_REMATCH[1]}; r=${BASH_REMATCH[2]}
    # (re-review 11-14: uas's own recovery lines - "scsi host13: uas_eh_device_reset_handler start" - keep it USB)
    if [[ $r =~ ^(usb-storage|uas) ]]; then KUSB_HOST[$h]=1; else unset "KUSB_HOST[$h]"; fi
  fi
  if [[ $m =~ ^sd\ ([0-9]+):[0-9]+:[0-9]+:[0-9]+:\ \[(sd[a-z]+)\] ]]; then
    h=${BASH_REMATCH[1]}; d=${BASH_REMATCH[2]}
    if [ -n "${KUSB_HOST[$h]:-}" ]; then KUSB_DISK[$d]=1; else unset "KUSB_DISK[$d]"; fi
  fi
  return 0
}
kusb_ignorable() {
  local line=$1 pat=$2 m=${1#* kernel: } other rest d any=0
  [[ $m == *"I/O error"* ]] || return 1
  other=${pat//|I\/O error|/|}
  [ "$other" != "$pat" ] || return 1                       # PAT changed shape: never guess - strict
  grep -qiE "$other" <<< "$line"; [ $? = 1 ] || return 1  # another error kind on the line (or grep failed): strict
  [[ $m =~ (^|[^a-z0-9])(nvme[0-9]|dm-[0-9]|loop[0-9]|mmcblk[0-9]|sr[0-9]|md[0-9]|vd[a-z]|xvd[a-z]|zram[0-9]|nbd[0-9]) ]] && return 1
  rest=$m
  while [[ $rest =~ (^|[^a-z0-9])sd([a-z]+) ]]; do
    d=sd${BASH_REMATCH[2]}
    [ -n "${KUSB_DISK[$d]:-}" ] || return 1
    any=1
    rest=${rest#*"${BASH_REMATCH[0]}"}
  done
  [ $any = 1 ]
}
