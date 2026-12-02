#!/bin/bash
# test.sh - Karl 11-14: offline test of kwatch's USB rule (bringup/lib/kwatch-usb.sh, sourced by kwatch.sh and by
# boot-resume.sh's previous-boot scan). Runs kwatch.sh's own per-line decision (track -> IGNORE -> PAT -> USB rule) over
# fake kernel streams, plus the review's failing cases. Nothing real is touched: kwatch.sh itself is never run.
set -u
H=/home/USER/ai-speed-testing/strata-compare
K=$H/bringup/lib/kwatch.sh; U=$H/bringup/lib/kwatch-usb.sh; BR=/home/USER/ai/deep-research/staging/post7d/boot-resume.sh
pass=0; fail=0
ok() { if eval "$2"; then echo "PASS $1"; pass=$((pass + 1)); else echo "FAIL $1"; fail=$((fail + 1)); fi; }
PAT=$(sed -n "s/^PAT='\(.*\)'$/\1/p" "$K"); IGNORE=$(sed -n "s/^IGNORE='\(.*\)'$/\1/p" "$K")
ok "kwatch.sh: PAT and IGNORE still parse; it sources kwatch-usb.sh" '[ -n "$PAT" ] && [ -n "$IGNORE" ] && grep -q "^USBF=\$WS/bringup/lib/kwatch-usb.sh" "$K"'
ok "kwatch.sh: every line is tracked before the pattern test, the USB rule only after a PAT hit, history learned first" \
  'grep -A2 "^  while IFS= read -r line; do" "$K" | grep -q "kusb_track \"\$line\"" && grep -q "kusb_ignorable \"\$line\" \"\$PAT\"" "$K" && grep -q "kusb_track \"\$l\"; done < <(timeout 60 journalctl -k -b 0" "$K"'
ok "kwatch.sh: a stream that ends without a stop -> critical alert and exit 1" 'grep -q "PIPESTATUS\[1\]" "$K" && grep -q "Kernel watch stopped watching" "$K"'
ok "boot-resume.sh: the previous-boot scan uses the same file" 'grep -q "bringup/lib/kwatch-usb.sh" "$BR" && grep -q "prevboot_usb \"\$pat\"" "$BR"'
decide() {   # $1 = history lines (learned only), stdin = live lines; prints "STOP <msg>" / "NOTE <msg>" like kwatch would
  ( source "$U"; local l line
    while IFS= read -r l; do kusb_track "$l"; done <<< "$1"
    while IFS= read -r line; do
      kusb_track "$line"
      grep -qF "$IGNORE" <<< "$line" && continue
      grep -qiE "$PAT" <<< "$line" || continue
      if kusb_ignorable "$line" "$PAT"; then echo "NOTE ${line#* kernel: }"; else echo "STOP ${line#* kernel: }"; fi
    done )
}
k() { printf '2026-11-14T18:00:00-06:00 HOSTNAME kernel: %s\n' "$@"; }
ATTACH=$(k "scsi host12: usb-storage 3-12:1.0" "sd 12:0:0:0: [sda] 121145344 512-byte logical blocks: (62.0 GB/57.8 GiB)" " sda: sda1 sda2 sda3" "sd 12:0:0:0: [sda] Attached SCSI removable disk")
out=$( { echo "$ATTACH"; k "Buffer I/O error on dev sda3, logical block 6848512, lost sync page write" "JBD2: I/O error when updating journal superblock for sda3-8." \
         "I/O error, dev sda, sector 4096 op 0x0:(READ) flags 0x880700 phys_seg 1 prio class 2" "Buffer I/O error on dev sda, logical block 512, async page read" \
         "EXT4-fs (sda3): I/O error while writing superblock"; } | decide "")
ok "today's USB-stick lines (16:56, 17:22) are noted, none stops" '[ "$(grep -c ^NOTE <<< "$out")" = 5 ] && ! grep -q ^STOP <<< "$out"'
out=$(k "Buffer I/O error on dev sda3, logical block 1" | decide "$ATTACH")
ok "a stick attached before kwatch (re)started is known from this boot's history" 'grep -q ^NOTE <<< "$out"'
out=$(k "I/O error, dev nvme0n1, sector 4096 op 0x0:(READ) flags 0x0" "nvme nvme0: I/O 12 QID 3 timeout, reset controller" | decide "$ATTACH")
ok "the internal NVMe: an I/O error and a timeout both stop" '[ "$(grep -c ^STOP <<< "$out")" = 2 ]'
out=$( { echo "$ATTACH"; k "usb 3-12: USB disconnect, device number 5" "scsi host0: ahci" "sd 0:0:0:0: [sda] 1953525168 512-byte logical blocks: (1.00 TB/932 GiB)" \
         "Buffer I/O error on dev sda, logical block 0, async page read" "I/O error, dev sda, sector 0 op 0x0:(READ)"; } | decide "")
ok "review S1: the stick's name reused by a SATA disk stops at its first (probe-time) I/O error" '[ "$(grep -c ^STOP <<< "$out")" = 2 ]'
out=$( { echo "$ATTACH"; k "scsi host12: ahci" "sd 12:0:0:0: [sdc] Attached SCSI disk" "I/O error, dev sdc, sector 8 op 0x0:(READ)"; } | decide "")
ok "review S2: host12 reused by a non-USB controller -> its disk's I/O error stops" 'grep -q "^STOP I/O error, dev sdc" <<< "$out"'
long=$(printf 'x%.0s' $(seq 5000))
out=$( { echo "$ATTACH"; k "$long" "I/O error, dev nvme0n1, sector 1 op 0x0:(READ)"; } | decide "")
ok "review S3: a 5,000-character line does not end the stream (the NVMe error after it stops)" 'grep -q "^STOP I/O error, dev nvme0n1" <<< "$out"'
out=$( { echo "$ATTACH"; k "Buffer I/O error on dev sda1 page allocation failure" "Buffer I/O error on dev sda1, BUG: something"; } | decide "")
ok "review L1: another error kind on the same line stops (any case, PAT's own words)" '[ "$(grep -c ^STOP <<< "$out")" = 2 ]'
out=$( { echo "$ATTACH"; k "Buffer I/O error on dev dm-0 (sda)" "I/O error, dev loop0, sector 8" "I/O error, dev mmcblk0, sector 8" "I/O error, dev sdz, sector 8"; } | decide "")
ok "review L2: dm-/loop/mmcblk devices and an unknown sd disk stop" '[ "$(grep -c ^STOP <<< "$out")" = 4 ]'
out=$( { k "scsi host13: uas" "sd 13:0:0:0: [sdd] Attached SCSI disk"; printf '2026-11-14T18:00:00-06:00 my-sdx-box kernel: I/O error, dev sdd, sector 8 op 0x0:(READ)\n'; } | decide "")
ok "a uas stick is USB too; a hostname with 'sdx' in it is not read as a disk" 'grep -q "^NOTE I/O error, dev sdd" <<< "$out"'
out=$(k "MCE: In-kernel MCE decoding enabled." "INFO: task cp:123 blocked for more than 120 seconds." "NVRM: Xid (PCI:0000:01:00): 31, pid=1" | decide "$ATTACH")
ok "IGNORE still ignored; hung task and NVRM Xid stop" '[ "$(grep -c ^STOP <<< "$out")" = 2 ] && ! grep -q MCE <<< "$out"'
# the file missing: kwatch.sh's fallback (every line strict)
out=$( ( kusb_track() { :; }; kusb_ignorable() { return 1; }; { echo "$ATTACH"; k "I/O error, dev sda, sector 8"; } | while IFS= read -r line; do kusb_track "$line"; grep -qiE "$PAT" <<< "$line" || continue; kusb_ignorable "$line" "$PAT" || echo STOP; done ) )
ok "fallback (file missing): the USB stick's I/O error stops as before" '[ "$out" = STOP ]'
# boot-resume.sh's scan function itself, over short-unix lines
eval "$(sed -n '/^prevboot_usb() {/,/^}/p' "$BR")"
SC=$H
prev=$( { echo "$ATTACH"; k "I/O error, dev sda, sector 4096 op 0x0:(READ)" "I/O error, dev nvme0n1, sector 1 op 0x0:(READ)"; } | sed 's/^2026-11-14T[0-9:-]*/1794698527.000001/' | prevboot_usb "$PAT" | grep -iE "$PAT")
ok "boot-resume's prevboot_usb: the USB line out, the NVMe line kept (same decision as the live watcher)" '[ "$(wc -l <<< "$prev")" = 1 ] && grep -q nvme0n1 <<< "$prev"'
out=$( { k "scsi host13: uas" "sd 13:0:0:0: [sdb] Attached SCSI disk" "scsi host13: uas_eh_device_reset_handler start" \
         "sd 13:0:0:0: [sdb] tag#4 FAILED Result: hostbyte=DID_TIME_OUT driverbyte=DRIVER_OK cmd_age=30s" "scsi host13: uas_eh_device_reset_handler success" \
         "I/O error, dev sdb, sector 8 op 0x0:(READ)"; } | decide "")
ok "re-review: a uas stick stays USB through uas's own error recovery" 'grep -q "^NOTE I/O error, dev sdb" <<< "$out" && ! grep -q ^STOP <<< "$out"'
prev=$( { echo "$ATTACH"; k "I/O error, dev sda, sector 4096 op 0x0:(READ)"; } | sed 's/^2026-11-14T[0-9:-]*/1794698527.000001/' | (kusb_ignorable_orig=1; prevboot_usb "BROKEN-PAT-without-the-io-alternative") )
ok "boot-resume's prevboot_usb with an unusable PAT stays strict (the USB line kept)" 'grep -q "dev sda" <<< "$prev"'
echo "kwatch USB rule test: $pass passed, $fail failed"
[ $fail = 0 ]
