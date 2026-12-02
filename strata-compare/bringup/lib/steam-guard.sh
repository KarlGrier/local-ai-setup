#!/bin/bash
# steam-guard.sh - Karl 2026-11-13: "Close Steam first". The NVRM DMA-mapping / VA-space failures on the 4060 Ti (11-08,
# 11-11) appeared only while Steam ran beside the daily (8080, P028x, two GPUs). The paths that START the daily or
# DeepSeek on 8080 ask this check first and refuse while Steam runs: strata-ensure.sh (and so Jan, DS Harness, OpenCode,
# Codex, dsh, the research runner, the proxy, the bench queue, the replays, boot-resume - everything that calls it),
# switch-model.sh strata|deepseek, deepseek-session.sh to-deepseek / back-to-qwen / ensure-gate, ds-harness open, and the
# memory-relief restarts of the research runner and the bench queue. work/r22/port_gap4.sh WAITS instead of refusing: its
# begin opens no gap (no hold set) while Steam runs, and its end keeps the hold and brings the daily back once Steam has
# exited (one notice). The gap drivers' own test servers do NOT ask this check: they only run inside a gap, and a gap
# does not open while Steam runs (work/r24/gaps/gap-r24.sh also checks Steam before each of its GPU steps). A model that
# is already running keeps serving; stopping is never blocked (the "Steam (stops model)" icon stops the model, then
# opens Steam).
# Read-only: it only looks for processes, by EXACT process name (pgrep -x on the kernel's comm, 15 characters) - never
# pgrep -f, never a pattern that could match a launcher's own command line ("steam-stop-model.sh" has the comm
# "steam-stop-mode", not "steam"). The names, from Steam's own files (flatpak com.valvesoftware.Steam) and the journal of
# its 11-12 session (scope app-gnome-com.valvesoftware.Steam-*.scope):
#   steam           the flatpak's /app/bin/steam (-> steam-wrapper) and the client itself, Steam/steamrt64/steam
#                   (steam.sh runs it; journal: "Steam Client launched with: '.../Steam/steamrt64/steam'", _COMM=steam)
#   steamwebhelper  the client's UI and its Chromium child processes (Steam/steamrt64/steamwebhelper, through
#                   steamwebhelper.sh's "exec ./steamwebhelper")
# Closing Steam's window does not quit it (it stays in the tray, both processes keep running): the texts say "Quit it
# (Steam > Exit ...)".
#
# Source it:  steam_running        0 while Steam runs (the names found on stdout); 1 when not - also when pgrep itself
#                                  fails (fail-open, like strata-ensure's other gates: only a positive finding refuses)
#             steam_body [NEXT]    the notice's text: "Steam is running. Quit it (...), then NEXT. No model is started
#                                  while Steam runs." NEXT = what brings the model back for that caller (default "try
#                                  again"): "open Jan again", "click Back to Qwen" (only from Stop model's state) ...
#             steam_refusal [NEXT] the one refusal line: "Close Steam first: " + steam_body
#             STEAM_GATE_TITLE / STEAM_GATE_BODY (= steam_body "try again"), STEAM_QUIT, STEAM_GATE_RC = 3 (the exit code
#             of a refused start)
# Run it:     steam-guard.sh check   exit 0 = Steam not running (a start may go on); exit 3 = Steam runs (the line on stdout)
#             steam-guard.sh names   the process names it looks for
# Tests: work/r24/steamgate/test_steamgate.sh (a fake pgrep on PATH; nothing is started or stopped).
STEAM_GUARD_NAMES="steam steamwebhelper"
STEAM_GATE_TITLE="Close Steam first"
STEAM_QUIT="Quit it (Steam > Exit; it stays in the tray when its window closes)"
STEAM_GATE_BODY="Steam is running. $STEAM_QUIT, then try again. No model is started while Steam runs."
STEAM_GATE_RC=3
steam_running() {
  local n found=""
  for n in $STEAM_GUARD_NAMES; do pgrep -x "$n" > /dev/null 2>&1 7>&- 8>&- 9>&- < /dev/null && found="$found $n"; done
  [ -n "$found" ] || return 1
  echo "${found# }"
}
steam_body() { echo "Steam is running. $STEAM_QUIT, then ${1:-try again}. No model is started while Steam runs."; }
steam_refusal() { echo "$STEAM_GATE_TITLE: $(steam_body "${1:-}")"; }
if [ "${BASH_SOURCE[0]}" = "$0" ]; then
  case ${1:-check} in
    check) if steam_running > /dev/null; then steam_refusal; exit "$STEAM_GATE_RC"; fi; exit 0 ;;
    names) echo "$STEAM_GUARD_NAMES" ;;
    *) echo "usage: steam-guard.sh check | names   (or source it: steam_running, steam_body, steam_refusal)" >&2; exit 2 ;;
  esac
fi
