#!/bin/bash
# steam-stop-model.sh [--dry-run] - the "Steam (stops model)" desktop icon (Karl 2026-11-13).
# Stops the daily exactly the way the Stop model icon does (deepseek-session.sh stop-model: a clean boundary, the
# research queue held, the test lock taken, 8080 stopped, both cards' VRAM and the RAM checked), and only when that
# stop succeeded opens Steam (flatpak com.valvesoftware.Steam), detached so closing this window doesn't close Steam.
# Why: the NVRM DMA-mapping / VA-space failures of 11-08 and 11-11 appeared only while Steam ran beside the daily.
# Back to Qwen brings the daily back afterwards. While Steam runs nothing starts a model (Karl 11-13, "Close Steam first",
# bringup/lib/steam-guard.sh): Back to Qwen, Jan and DS Harness refuse with that notice. Quit Steam (Steam > Exit; closing
# its window only hides it in the tray), then Back to Qwen - or opening Jan or DS Harness - brings the daily back.
# --dry-run: Stop model's own dry run, plus the Steam command that would run; nothing is stopped or started.
DSS=/home/USER/ai-speed-testing/strata-compare/configs/usability/bin/deepseek-session.sh
STEAM=(flatpak run com.valvesoftware.Steam)
pause_end() { if [ -t 0 ]; then printf '\nPress Enter to close this window. '; read -r _ || true; fi; }
if [ "${1:-}" = --dry-run ]; then
  "$DSS" stop-model --dry-run
  echo; echo "Then, only if the stop succeeded: setsid -f ${STEAM[*]} (detached)."
  exit 0
fi
[ -x "$DSS" ] || { echo "Steam (stops model): $DSS is missing or not executable - nothing was touched, Steam not opened."; pause_end; exit 1; }
DSS_CLOSE_S=0 "$DSS" stop-model
rc=$?
if [ $rc -ne 0 ]; then
  echo; echo "Steam (stops model): the stop did not finish cleanly (see the lines above), so Steam was NOT opened."
  echo "Open Steam by hand only if you're sure the model is off; Back to Qwen brings the daily back."
  pause_end; exit 1
fi
"$DSS" status 2> /dev/null | grep -q -E '^Stop model: STOPPED since' || { echo "Steam (stops model): the launcher doesn't report the model as stopped - Steam NOT opened."; pause_end; exit 1; }
echo; echo "Opening Steam. When you're done with Steam, quit it (Steam > Exit; closing its window only hides it in the tray), then click Back to Qwen to bring the daily back. While Steam runs, Back to Qwen, Jan and DS Harness say \"Close Steam first\" and start nothing."
setsid -f "${STEAM[@]}" > /dev/null 2>&1 < /dev/null 7>&- 8>&- 9>&-
sleep 3
exit 0
