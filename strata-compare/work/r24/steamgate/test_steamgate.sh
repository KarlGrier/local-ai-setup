#!/bin/bash
# test_steamgate.sh - Claude 2026-11-13: sandbox tests of the "Close Steam first" gate (bringup/lib/steam-guard.sh) in every
# start path: the guard itself, strata-ensure.sh (+ the four app launchers that call it), ds-harness open, deepseek-session.sh
# (to-deepseek, back-to-qwen, ensure-gate, the dry runs, status, stop-model), switch-model.sh, the bench queue's relief
# restart (its function, extracted: the queue itself is a service loop) and research-runner.py's restart_strata (the real
# file imported, test_runner_steam.py). The REAL files are executed. A fake pgrep on PATH says whether "Steam" runs: only
# `pgrep -x steam|steamwebhelper` can match (the names in sb/<case>/steam-procs); every other pgrep finds nothing.
# notify-send, systemctl, systemd-run, curl, ss and nvidia-smi are stubs that log to sb/<case>/calls. deepseek-session.sh's
# steps that touch 8080, the GPUs or memory are stubbed through its DSS_TEST_HOOK (as work/ds-launcher/stop-model's tests);
# strata-ensure.sh runs on a sandbox WS (STRATA_ENSURE_TEST_WS); ds-harness on a sandbox home / port / unit / lock / ensure.
# Every case that could reach a real start has a second barrier (a refusing ensure-gate stub, a missing config, a fake
# "other model server"), so even a broken gate starts nothing. Nothing here starts, stops or holds anything outside
# work/r24/steamgate/sb (ds-harness's no-Steam case probes the real test locks without waiting, as its icon does).
# Review 11-13: the texts say "Quit it (Steam > Exit ...)" and what brings the model back for each case; port_gap4.sh
# (begin waits while Steam runs, end waits for Steam to exit with one notice) runs as a SANDBOX COPY of the real file -
# only its SC= / DR= lines, the 8080 stop, three wait lengths and the end's engine-identity lines (no engine in a
# sandbox) changed, each checked - the way the 11-09 tests ran it; gap-series.sh's alert() runs extracted from the real
# file; deepseek-session.sh's fail-open (the guard missing) and its LOW-8 paths run on the real file.
set -u
SC0=/home/USER/ai-speed-testing/strata-compare; DR0=/home/USER/ai/deep-research; BIN0=$SC0/configs/usability/bin
EN=$BIN0/strata-ensure.sh; S=$BIN0/deepseek-session.sh; H=$BIN0/ds-harness; SM=$SC0/switch-model.sh; Q=$DR0/tools/bench2-queue.sh
GUARD=$SC0/bringup/lib/steam-guard.sh; HERE=$SC0/work/r24/steamgate; PG=$SC0/work/r22/port_gap4.sh; GS=$SC0/work/r23/gap-series.sh
B=$HERE/sb; rm -rf "$B"; mkdir -p "$B"
BOOT=$(cat /proc/sys/kernel/random/boot_id)
TITLE="Close Steam first"; QUIT="Quit it (Steam > Exit; it stays in the tray when its window closes)"
body() { echo "Steam is running. $QUIT, then ${1:-try again}. No model is started while Steam runs."; }   # = steam_body
refusal() { echo "$TITLE: $(body "${1:-}")"; }
REFUSAL=$(refusal)
QWEN=strata-qwen3.8-flash-next-iq3s
pass=0; fail=0
ok() { if eval "$2"; then pass=$((pass + 1)); echo "ok   $1"; else fail=$((fail + 1)); echo "FAIL $1"; fi; }
cleanup_case() { [ -n "${SC:-}" ] || return 0; local p; p=$(cat "$SC/tmp/port-gap.lockpid" 2> /dev/null); [ -n "$p" ] && kill "$p" 2> /dev/null; return 0; }
stub() { local f=$1; { echo '#!/bin/bash'; sed "s#__SB__#$SB#g"; } > "$f"; chmod +x "$f"; }   # the body from stdin
new() {   # new CASE: a fresh sandbox (SC = a sandbox WS, DR), the stubs, the deepseek-session hook; Qwen up on 8080, Steam off
  cleanup_case
  SB=$B/$1; SC=$SB/SC; DR=$SB/DR
  mkdir -p "$SC/tmp" "$SC/logs/run" "$SC/configs/usability/bin" "$SC/bringup/lib" "$DR/tmp" "$DR/run" "$DR/logs" "$SB/bin" "$SB/dsh"
  : > "$DR/run/bench.lock"; : > "$SC/tmp/gpu-test.lock"; : > "$DR/NOTES.md"; : > "$DR/logs/bench2-queue.log"; : > "$SB/calls"
  stub "$SB/bin/pgrep" <<'EOF'
echo "pgrep $*" >> __SB__/calls
if [ "$1" = -x ] && [ $# = 2 ]; then grep -qxF -- "$2" __SB__/steam-procs 2> /dev/null && { echo 4242; exit 0; }; exit 1; fi
if [ "$1" = -f ] && [ -e __SB__/fake-other ]; then echo 999999; exit 0; fi
exit 1
EOF
  stub "$SB/bin/notify-send" <<'EOF'
{ printf 'notify'; for a in "$@"; do printf ' [%s]' "$a"; done; echo; } >> __SB__/calls
EOF
  stub "$SB/bin/systemctl" <<'EOF'
echo "systemctl $*" >> __SB__/calls
case "$*" in *is-active*) [ -e __SB__/units-up ] && exit 0; exit 3;; *is-activating*) exit 3;; esac
exit 0
EOF
  stub "$SB/bin/systemd-run" <<'EOF'
echo "systemd-run $*" >> __SB__/calls
if [ -e __SB__/start-ok ]; then sleep 0.3; echo strata-qwen3.8-flash-next-iq3s > __SB__/model; fi
exit 0
EOF
  stub "$SB/bin/curl" <<'EOF'
echo "curl $*" >> __SB__/calls
case "$*" in
  *8080/health*) m=$(cat __SB__/model 2> /dev/null); [ -n "$m" ] && { echo "{\"status\": \"ok\", \"model\": \"$m\", \"loaded\": true}"; exit 0; }; exit 7;;
  *8080/metrics*) echo '{"live": {"state": "idle", "queued": 0}}'; exit 0;;
  *127.0.0.1:39999/*) exit 0;;
esac
exit 7
EOF
  stub "$SB/bin/ss" <<'EOF'
echo "ss $*" >> __SB__/calls
case "$*" in
  *:8080*) [ -e __SB__/listening ] && echo 'LISTEN 0 4096 127.0.0.1:8080 0.0.0.0:* users:(("python",pid=999998,fd=3))';;
  *) [ -e __SB__/fake-other ] && echo 'LISTEN 0 4096 127.0.0.1:18081 0.0.0.0:* users:(("python",pid=999999,fd=3))';;
esac
exit 0
EOF
  stub "$SB/bin/nvidia-smi" <<'EOF'
echo "nvidia-smi $*" >> __SB__/calls; echo 15000
EOF
  stub "$SB/bin/fake-open" <<'EOF'
echo "open $*" >> __SB__/calls
EOF
  stub "$SC/run-strata.sh" <<'EOF'
echo "run-strata $*" >> __SB__/calls; rm -f __SB__/listening
EOF
  stub "$SC/bringup/lib/phase_end.sh" <<'EOF'
echo "phase_end $*" >> __SB__/calls
EOF
  stub "$SC/configs/usability/bin/strata-ensure.sh" <<'EOF'
echo "ensure $*" >> __SB__/calls
EOF
  stub "$SB/dss" <<'EOF'
echo "dss $*" >> __SB__/calls; exit "$(cat __SB__/dss-rc 2> /dev/null || echo 0)"
EOF
  stub "$SB/ensure-stub" <<'EOF'
echo "ensure-stub $*" >> __SB__/calls
EOF
  printf 'dsh web: http://127.0.0.1:39999/?token=TEST-NOT-A-SECRET ready\n' > "$SB/dsh/service.log"
  sed "s#__SB__#$SB#g" > "$SB/hook.sh" <<'EOF'
SBX=__SB__
memav_mib() { cat $SBX/mem 2> /dev/null || echo 90000; }
need_mib() { echo 81305; }
engines_left() { cat $SBX/engines 2> /dev/null; }
old_server_gone() { return 0; }
jan_active() { [ -e $SBX/jan ]; }
jan_eta() { echo "a Jan job"; }
chat_busy() { [ -e $SBX/chat ]; }
model_8080() { cat $SBX/model 2> /dev/null; }
listening_8080() { grep -qs . $SBX/model; }
server_rss_mib() { grep -qs . $SBX/model && echo 40000 || echo 0; }
gpu_mem() { printf '0, NVIDIA GeForce RTX 4060 Ti, 3, 8188\n1, NVIDIA GeForce RTX 5080, 2, 16303\n'; }
gpu_apps() { :; }
take_lock() { echo "take_lock" >> $SBX/calls
  setsid bash -c "exec flock -s '$TESTLOCK' bash -c 'echo \$\$ > \"$LP\"; exec sleep infinity'" < /dev/null > /dev/null 2>&1 7>&- &
  local i; for i in $(seq 50); do [ -s "$LP" ] && break; sleep 0.1; done; touch $SBX/lock-ours; [ -s "$LP" ]; }
lock_is_ours() { [ -s "$LP" ] && [ -e $SBX/lock-ours ]; }
stop_8080() { echo "stop_8080 model=$(model_8080)" >> $SBX/calls; rm -f $SBX/model; echo 90000 > $SBX/mem
  [ -e $SBX/steam-on-stop ] && echo steam > $SBX/steam-procs; return 0; }
start_ds() { echo "start_ds" >> $SBX/calls; [ -e $SBX/steam-on-startds ] && { echo steam > $SBX/steam-procs; return 1; }
  echo deepseek-v4.1-flash > $SBX/model; [ -e $SBX/steam-after-startds ] && echo steam > $SBX/steam-procs; return 0; }
health_ds() { [ -e $SBX/health-fail ] && { echo "bad health (stub)"; return 1; }; echo "ok: stub"; }
placement_ds() { echo "ok: stub"; }
start_guard() { echo "start_guard" >> $SBX/calls; }
start_qwen() { echo "start_qwen lockfree=$(flock -n -x "$TESTLOCK" true && echo yes || echo no) state=$(mark_get state)" >> $SBX/calls
  [ -e $SBX/steam-on-start ] && { echo steam > $SBX/steam-procs; return 1; }
  echo strata-qwen3.8-flash-next-iq3s > $SBX/model; }
check_qwen() { echo "ok: stub"; }
is_qwen_8080() { grep -qs qwen $SBX/model; }
real_check() { return 0; }
promoted_cfg() { echo /nonexistent; }
arm_held_alert() { echo "arm_held_alert" >> $SBX/calls; }
arm_reminder() { echo "arm_reminder" >> $SBX/calls; }
pause_end() { :; }
DSS_MEM_LOOK_S=0.05
EOF
  echo "$QWEN" > "$SB/model"; echo 50000 > "$SB/mem"
}
steam_on() { printf '%s\n' "${@:-steam}" > "$SB/steam-procs"; }
steam_off() { rm -f "$SB/steam-procs"; }
calls() { cat "$SB/calls"; }
noticed() {   # noticed APP [NEXT]: the Close Steam first notice from that app name (with NEXT: the exact body)
  if [ $# -gt 1 ]; then grep -F "notify [-a] [$1]" "$SB/calls" | grep -qF "[$TITLE] [$(body "$2")]"
  else grep -F "notify [-a] [$1]" "$SB/calls" | grep -qF "[$TITLE] [Steam is running. $QUIT"; fi; }
no_notice() { ! grep -qF "[$TITLE]" "$SB/calls"; }
n_notices() { grep -cF "[$TITLE] [" "$SB/calls"; }
# strata-ensure.sh (the real file) on the sandbox WS; rc in $erc, the last stderr line in $last
ens() { env PATH=$SB/bin:$PATH STRATA_ENSURE_TEST_WS=$SC STRATA_ENSURE_DSS=$SB/dss STRATA_START_WAIT_S=${WAITS:-4} "$EN" "$1" > "$SB/ens.out" 2> "$SB/ens.err" < /dev/null; erc=$?; last=$(tail -1 "$SB/ens.err"); }
EL() { cat "$SC/logs/run/strata-ensure.log" 2> /dev/null; }
# deepseek-session.sh (the real file) on the sandbox SC/DR with the hook
dssenv() { echo PATH=$SB/bin:$PATH DSS_SC=$SC DSS_DR=$DR DSS_TEST_HOOK=$SB/hook.sh DSS_POLL_S=0.2 DSS_LOOK_S=0.3 DSS_MEM_WAIT_S=1 DSS_MEM_BACK_S=1 DSS_ENGINE_WAIT_S=1 DSS_CLOSE_S=0; }
dss() { env $(dssenv) "$S" "$@" > "$SB/dss.out" 2>&1 < /dev/null; }
L() { cat "$SC/logs/run/deepseek-session.log" 2> /dev/null; }
mark() { sed -n "s/^$1 //p" "$SC/tmp/ds-session" 2> /dev/null | head -1; }
lockfree() { flock -n -x "$SC/tmp/gpu-test.lock" true; }
# ds-harness (the real file) on a sandbox home / port / unit / lock / ensure
hrun() { env PATH=$SB/bin:$PATH DS_HARNESS_HOME=$SB/dsh DS_HARNESS_PORT=39999 DS_HARNESS_UNIT=steamgate-test-fake.service DS_HARNESS_OPEN=$SB/bin/fake-open \
           DS_HARNESS_ENSURE=$SB/ensure-stub DS_HARNESS_OPEN_LOCK=$SB/ds-open.lock DS_HARNESS_WAIT_S=3 "$H" open > "$SB/h.out" 2>&1 < /dev/null; hrc=$?; sleep 0.6; }

echo "== the guard (bringup/lib/steam-guard.sh)"
new g; out=$(PATH=$SB/bin:$PATH "$GUARD" check); grc=$?
ok "G1 Steam not running: check exit 0, says nothing" '[ $grc = 0 ] && [ -z "$out" ]'
ok "G1 it asks exactly pgrep -x steam and pgrep -x steamwebhelper (no -f)" '[ "$(grep "^pgrep" "$SB/calls" | sort | tr "\n" "|")" = "pgrep -x steam|pgrep -x steamwebhelper|" ]'
steam_on steam; out=$(PATH=$SB/bin:$PATH "$GUARD" check); grc=$?
ok "G2 steam running: exit 3, the refusal line" '[ $grc = 3 ] && [ "$out" = "$REFUSAL" ]'
steam_on steamwebhelper; out=$(PATH=$SB/bin:$PATH "$GUARD" check); grc=$?
ok "G3 only steamwebhelper running: exit 3" '[ $grc = 3 ]'
steam_on steam steamwebhelper; o2=$(PATH=$SB/bin:$PATH bash -c 'source "$1"; steam_running' _ "$GUARD"); grc=$?
ok "G4 sourced: steam_running 0 and names both" '[ $grc = 0 ] && [ "$o2" = "steam steamwebhelper" ]'
ok "G5 names" '[ "$("$GUARD" names)" = "steam steamwebhelper" ]'
# G6 the REAL pgrep: processes whose names only contain "steam" do not count (exact names only, no self-match)
mkdir -p "$SB/look"; for n in steam-stop-model.sh steamy Steam steam.sh-x; do cp /usr/bin/sleep "$SB/look/$n"; done
for n in steam-stop-model.sh steamy Steam steam.sh-x; do "$SB/look/$n" 4 & done; sleep 0.3
"$GUARD" check > /dev/null; grc=$?; realsteam=$( (pgrep -x steam; pgrep -x steamwebhelper) | wc -l )
ok "G6 real pgrep: steam-stop-mode(l.sh) / steamy / Steam / steam.sh-x running, no real Steam -> exit 0" '[ $grc = 0 ] || [ "$realsteam" != 0 ]'
wait

echo "== strata-ensure.sh (the real file, a sandbox WS)"
new e1; rm -f "$SB/model"; steam_on steam; ens Jan
ok "E1 Jan, Steam running, nothing on 8080: exit 3, the refusal (quit Steam, then open Jan again) as the last stderr line" '[ $erc = 3 ] && [ "$last" = "strata: $(refusal "open Jan again")" ]'
ok "E1 the notice from Strata (title + body exact); logged with the names" 'noticed Strata "open Jan again" && EL | grep -qF "[Jan] not started: Steam is running (steam) - $(refusal "open Jan again")"'
ok "E1 nothing started or asked: no systemd-run, no ensure-gate, no start lock taken" '! grep -q "^systemd-run" "$SB/calls" && ! grep -q "^dss" "$SB/calls" && [ ! -e "$SC/tmp/strata-ensure.lock" ]'
new e2; rm -f "$SB/model"; steam_on steamwebhelper; ens "DS Harness"
ok "E2 DS Harness, only steamwebhelper: exit 3, notice, nothing started" '[ $erc = 3 ] && noticed Strata "open DS Harness again" && EL | grep -qF "[DS Harness] not started: Steam is running (steamwebhelper)" && ! grep -q "^systemd-run" "$SB/calls"'
new e3; steam_on steam; ens Jan
ok "E3 the daily already serves (Steam running): exit 0, no notice, nothing started (it keeps serving)" '[ $erc = 0 ] && no_notice && ! grep -q "^systemd-run" "$SB/calls" && ! grep -q "^dss" "$SB/calls"'
new e4; rm -f "$SB/model"; touch "$SB/start-ok"; ens Jan
ok "E4 Steam not running, nothing on 8080: unchanged - ensure-gate asked, phase_end.sh started in its scope, ready, exit 0" '[ $erc = 0 ] && grep -q "^dss ensure-gate Jan" "$SB/calls" && grep -q "^systemd-run --user --scope .*/bringup/lib/phase_end.sh ondemand keep" "$SB/calls" && grep -qF "[Starting Strata…]" "$SB/calls" && EL | grep -q "ready after" && no_notice'
new e5; rm -f "$SB/model"; steam_on steam; ens "Deep research"; e5a=$erc; l5a=$last; ens "Deep research"; e5b=$erc; l5b=$last; ens "phase 4 gap end"; e5c=$erc
X5="open Jan (or wait: Deep research tries again by itself)"
ok "E5 background callers (the runner twice, a gap end): exit 3 each, the refusal last on stderr each time" '[ $e5a = 3 ] && [ $e5b = 3 ] && [ $e5c = 3 ] && [ "$l5a" = "strata: $(refusal "$X5")" ] && [ "$l5b" = "strata: $(refusal "$X5")" ]'
ok "E5 ... only one notice in 30 min (the stamp), none for the gap end (port_gap4 sends its own), each refusal logged" '[ "$(n_notices)" = 1 ] && noticed Strata "$X5" && [ -e "$SC/tmp/steam-gate-note.stamp" ] && [ "$(EL | grep -c "not started: Steam is running")" = 3 ]'
ens "Back to Qwen"; ok "E5 Back to Qwen (deepseek-session sends its own notice): exit 3, no notice from Strata" '[ $erc = 3 ] && [ "$(n_notices)" = 1 ]'
new e6; rm -f "$SB/model"; steam_on steam; echo 10 > "$SB/dss-rc"; printf 'boot %s\npid 1\nstate stopped\nrequested 1\nstopped_since 1\n' "$BOOT" > "$SC/tmp/ds-session"; ens Jan
ok "E6 the model stopped (the gate would run Back to Qwen for Jan): refused first, the gate never asked; the notice says Back to Qwen" '[ $erc = 3 ] && ! grep -q "^dss" "$SB/calls" && noticed Strata "click Back to Qwen (or open Jan or DS Harness again)"'
new e7; rm -f "$SB/model"; touch "$SB/start-ok"
( exec 9> "$SC/tmp/strata-ensure.lock"; flock -x 9; sleep 2 ) & LH=$!; sleep 0.3
( ens Jan; echo "$erc" > "$SB/erc" ) & EP=$!; sleep 0.8; steam_on steam; wait $EP; wait $LH; erc=$(cat "$SB/erc")
ok "E7 Steam opened while it waited for another launcher's start: the second check refuses (exit 3), nothing started" '[ "$erc" = 3 ] && grep -q "^dss ensure-gate Jan" "$SB/calls" && ! grep -q "^systemd-run" "$SB/calls" && EL | grep -q "not started: Steam is running"'
new e8; rm -f "$SB/model"; touch "$SB/listening"
( WAITS=2; ens Jan; echo "$erc" > "$SB/erc" ) & EP=$!; sleep 1; steam_on steam; wait $EP; erc=$(cat "$SB/erc")
ok "E8 8080 taken but never ready, Steam opened meanwhile: refused before the stale server is stopped (exit 3)" '[ "$erc" = 3 ] && ! grep -q "^run-strata" "$SB/calls" && ! grep -q "^systemd-run" "$SB/calls" && EL | grep -q "8080 is listening but not ready yet"'
new e9; rm -f "$SB/model"; ( flock -x "$SC/tmp/gpu-test.lock" sleep 3 ) & LH=$!; sleep 0.3; ens Jan; wait $LH
ok "E9 Steam not running, a test holds the lock: unchanged - busy, exit 1, nothing started" '[ $erc = 1 ] && grep -qF "[Strata is busy with a test]" "$SB/calls" && ! grep -q "^systemd-run" "$SB/calls" && no_notice'

echo "== the app launchers (the real files; strata-ensure on the sandbox WS, a refusing ensure-gate as a second barrier)"
for pair in "jan-strata|Jan" "dsh-strata|DeepSeek Harness" "opencode-strata|OpenCode" "codex-strata|Codex"; do
  f=${pair%%|*}; app=${pair#*|}
  new "j-$f"; rm -f "$SB/model"; steam_on steam; echo 1 > "$SB/dss-rc"
  env PATH=$SB/bin:$PATH STRATA_ENSURE_TEST_WS=$SC STRATA_ENSURE_DSS=$SB/dss STRATA_START_WAIT_S=1 "$BIN0/$f" > "$SB/app.out" 2> "$SB/app.err" < /dev/null; arc=$?
  ok "J $f, Steam running: exit 1 (app not opened), the notice, the refusal last on stderr, nothing started" '[ $arc = 1 ] && noticed Strata "open $app again" && EL | grep -qF "[$app] not started: Steam is running (steam)" && ! grep -q "^dss" "$SB/calls" && ! grep -q "^systemd-run" "$SB/calls" && [ "$(tail -1 "$SB/app.err")" = "strata: $(refusal "open $app again")" ]'
done

echo "== ds-harness open (the real file; sandbox home, port 39999, unit, lock, ensure)"
new h1; rm -f "$SB/model"; touch "$SB/units-up"; steam_on steam; hrun
ok "H1 Steam running, nothing on 8080: exit 3, the page opened, the model not started, the notice from DS Harness" '[ $hrc = 3 ] && grep -q "^open http://127.0.0.1:39999/" "$SB/calls" && ! grep -q "^ensure-stub" "$SB/calls" && noticed "DS Harness" "open DS Harness again"'
new h2; rm -f "$SB/model"; touch "$SB/units-up"; hrun
locks_free() { flock -n -x "$SC0/tmp/gpu-test.lock" true 2> /dev/null && { [ ! -e "$SC0/tmp/suite/heavy.lock" ] || flock -n -s "$SC0/tmp/suite/heavy.lock" true; }; }
ok "H2 Steam not running, nothing on 8080: unchanged - page opened, the model start asked for DS Harness, exit 0" '[ $hrc = 0 ] && grep -q "^open http://127.0.0.1:39999/" "$SB/calls" && no_notice && { grep -q "^ensure-stub DS Harness" "$SB/calls" || ! locks_free; }'
new h3; touch "$SB/units-up"; steam_on steam; hrun
ok "H3 the daily already serves, Steam running: exit 0, page opened, no start, no notice" '[ $hrc = 0 ] && grep -q "^open http" "$SB/calls" && ! grep -q "^ensure-stub" "$SB/calls" && no_notice'

echo "== deepseek-session.sh (the real file; DSS_TEST_HOOK)"
new d1; steam_on steam; dss to-deepseek; rc=$?
ok "D1 to-deepseek, Qwen up, Steam running: exit 3, nothing written / held / stopped / started" '[ $rc = 3 ] && [ ! -e "$DR/tmp/bench2.hold" ] && [ ! -e "$SC/tmp/ds-session" ] && ! grep -qE "^(take_lock|stop_8080|start_ds)" "$SB/calls" && grep -q qwen "$SB/model"'
ok "D1 the notice from DeepSeek session; the window says why, that Qwen keeps serving and what to do" 'noticed "DeepSeek session" "click Switch to DeepSeek again" && L | grep -qF "Close Steam first: Steam is running (steam). Switch to DeepSeek: nothing was held, stopped or started - $QWEN keeps serving 8080. $QUIT, then click Switch to DeepSeek again."'
new d2; dss stop-model; steam_on steam; : > "$SB/calls"; dss to-deepseek; rc=$?
ok "D2 to-deepseek from the stopped state, Steam running: exit 3, still stopped, hold kept, no start" '[ $rc = 3 ] && [ "$(mark state)" = stopped ] && grep -q "Model stopped" "$DR/tmp/bench2.hold" && ! grep -q "^start_ds" "$SB/calls" && ! lockfree && L | grep -q "the model stays stopped"'
new d3; touch "$SB/chat"; env $(dssenv) "$S" to-deepseek > /dev/null 2>&1 < /dev/null & SP=$!; sleep 1.2; steam_on steam; rm -f "$SB/chat"; wait $SP; rc=$?
ok "D3 Steam opened while to-deepseek waited for a chat: exit 3, the hold and marker released, nothing stopped" '[ $rc = 3 ] && [ ! -e "$DR/tmp/bench2.hold" ] && [ ! -e "$SC/tmp/ds-session" ] && ! grep -qE "^(take_lock|stop_8080|start_ds)" "$SB/calls" && grep -q qwen "$SB/model" && noticed "DeepSeek session" "click Switch to DeepSeek again"'
new d4; dss to-deepseek; rc=$?
ok "D4 to-deepseek, Steam not running: unchanged - DeepSeek started, session up, no notice" '[ $rc = 0 ] && grep -q "^start_ds" "$SB/calls" && [ "$(mark state)" = up ] && grep -q "DeepSeek session" "$DR/tmp/bench2.hold" && no_notice'
new d5; touch "$SB/steam-on-stop"; dss to-deepseek; rc=$?
ok "D5 Steam opened while Qwen was being stopped: DeepSeek NOT started, exit 3" '[ $rc = 3 ] && grep -q "^stop_8080" "$SB/calls" && ! grep -q "^start_ds" "$SB/calls"'
ok "D5 ... the switch ends in Stop model's state: stopped, Model stopped hold, test lock kept, reminder armed, notice, NOTES" '[ "$(mark state)" = stopped ] && [ -n "$(mark stopped_since)" ] && grep -q "Model stopped" "$DR/tmp/bench2.hold" && ! lockfree && grep -q "^arm_reminder" "$SB/calls" && noticed "DeepSeek session" "click Back to Qwen (the model stays stopped until then)" && grep -q "STEAM GATE: Switch to DeepSeek" "$DR/NOTES.md"'
new d6; dss to-deepseek; steam_on steam; : > "$SB/calls"; dss back-to-qwen; rc=$?
ok "D6 back-to-qwen from a DeepSeek session, Steam running: exit 3, DeepSeek keeps serving, session untouched" '[ $rc = 3 ] && ! grep -qE "^(stop_8080|start_qwen)" "$SB/calls" && grep -q deepseek "$SB/model" && [ "$(mark state)" = up ] && grep -q "DeepSeek session" "$DR/tmp/bench2.hold" && noticed "DeepSeek session" "click Back to Qwen again" && L | grep -q "deepseek-v4.1-flash keeps serving 8080"'
new d7; dss stop-model; steam_on steam; : > "$SB/calls"; dss back-to-qwen; rc=$?
ok "D7 back-to-qwen from the stopped state, Steam running: exit 3, Qwen not started, still stopped" '[ $rc = 3 ] && ! grep -q "^start_qwen" "$SB/calls" && [ "$(mark state)" = stopped ] && ! lockfree && L | grep -q "the model stays stopped"'
new d8; dss stop-model; : > "$SB/calls"; dss back-to-qwen; rc=$?; sleep 0.3
ok "D8 back-to-qwen from the stopped state, Steam not running: unchanged - Qwen started, all released" '[ $rc = 0 ] && grep -q "^start_qwen lockfree=yes state=back" "$SB/calls" && lockfree && [ ! -e "$DR/tmp/bench2.hold" ] && [ ! -e "$SC/tmp/ds-session" ] && no_notice'
new d9; dss to-deepseek; echo "$QWEN" > "$SB/model"; steam_on steam; : > "$SB/calls"; dss back-to-qwen; rc=$?; sleep 0.3
ok "D9 Qwen already serves with a session left over, Steam running: the leftovers released (exit 0), nothing started" '[ $rc = 0 ] && ! grep -qE "^(stop_8080|start_qwen)" "$SB/calls" && lockfree && [ ! -e "$SC/tmp/ds-session" ] && no_notice'
new d10; dss stop-model; steam_on steam; : > "$SB/calls"; G=$(env $(dssenv) "$S" ensure-gate Jan 2> /dev/null < /dev/null); grc=$?
ok "D10 ensure-gate Jan while stopped, Steam running: rc 1, 'Close Steam first', no Back to Qwen path" '[ $grc = 1 ] && [ "$G" = "$(refusal "click Back to Qwen (or open Jan again)") Jan was not opened" ] && ! grep -q "^start_qwen" "$SB/calls" && [ "$(mark state)" = stopped ]'
steam_off; env $(dssenv) "$S" ensure-gate Jan > /dev/null 2>&1 < /dev/null; grc=$?; sleep 0.3
ok "D10b ... Steam closed: unchanged - rc 10, the full Back to Qwen path ran" '[ $grc = 10 ] && grep -q "^start_qwen" "$SB/calls" && [ ! -e "$SC/tmp/ds-session" ]'
new d11; dss to-deepseek; touch "$SB/steam-on-stop"; : > "$SB/calls"; dss back-to-qwen; rc=$?
ok "D11 Steam opened while back-to-qwen stopped DeepSeek: exit 3, Qwen not started, Stop model's state (lock kept)" '[ $rc = 3 ] && grep -q "^stop_8080 model=deepseek" "$SB/calls" && ! grep -q "^start_qwen" "$SB/calls" && [ "$(mark state)" = stopped ] && grep -q "Model stopped" "$DR/tmp/bench2.hold" && ! lockfree && noticed "DeepSeek session" "click Back to Qwen (the model stays stopped until then)"'
new d12; dss stop-model; touch "$SB/steam-on-start"; : > "$SB/calls"; dss back-to-qwen; rc=$?
ok "D12 Steam opened in the seconds before strata-ensure's start: exit 3, the lock taken again, stopped, no critical alert" '[ $rc = 3 ] && grep -q "^start_qwen" "$SB/calls" && grep -q "^take_lock" "$SB/calls" && [ "$(mark state)" = stopped ] && ! lockfree && ! grep -q "Qwen did not come back" "$SB/calls" && ! grep -q "\[critical\]" "$SB/calls"'
new d13; steam_on steam; env $(dssenv) "$S" to-deepseek --dry-run > "$SB/dry1" 2>&1 < /dev/null; steam_off; dss to-deepseek; env $(dssenv) "$S" status > "$SB/st0" 2>&1 < /dev/null
steam_on steam; env $(dssenv) "$S" status > "$SB/st1" 2>&1 < /dev/null; env $(dssenv) "$S" back-to-qwen --dry-run > "$SB/dry2" 2>&1 < /dev/null
ok "D13 dry runs say REFUSE: Close Steam first; status shows Steam" 'grep -qF "REFUSE: $REFUSAL (nothing would be held, stopped or started)" "$SB/dry1" && grep -qF "REFUSE: $REFUSAL (nothing would be stopped or started)" "$SB/dry2" && grep -qx "Steam: not running" "$SB/st0" && grep -q "^Steam: running (steam) - no model is started while it runs" "$SB/st1"'
new d14; steam_on steam; dss stop-model; rc=$?
ok "D14 stop-model while Steam runs: never blocked (rc 0, stopped) - the Steam (stops model) icon relies on it" '[ $rc = 0 ] && grep -q "^stop_8080" "$SB/calls" && [ "$(mark state)" = stopped ] && no_notice'
# review LOW 7: the guard file missing (simulated: the hook removes steam_running after the guard was sourced) -> fail-open
new d15; echo 'unset -f steam_running' >> "$SB/hook.sh"; steam_on steam; dss stop-model; : > "$SB/calls"; dss back-to-qwen; rc=$?; sleep 0.3
ok "D15 the guard missing: Back to Qwen goes on (fail-open), a WARNING logged, real_check no longer refuses for it" '[ $rc = 0 ] && grep -q "^start_qwen" "$SB/calls" && grep -q "WARNING: the Steam check (.*steam-guard.sh) is missing - going on without it" "$SC/logs/run/deepseek-session.log" && ! grep -q "missing:bringup/lib/steam-guard.sh" "$S"'
# review LOW 8: DeepSeek started by hand, Steam opened during the switch -> a desktop notice too (no session: an app starts Qwen)
new d16; echo deepseek-v4.1-flash > "$SB/model"; touch "$SB/steam-on-start"; dss back-to-qwen; rc=$?
ok "D16 hand-started DeepSeek, Steam opened during the switch: exit 3, the notice says to open Jan (Back to Qwen would start nothing)" '[ $rc = 3 ] && grep -q "^stop_8080 model=deepseek" "$SB/calls" && noticed "DeepSeek session" "open Jan (or another app): it starts Qwen on demand. DeepSeek was stopped" && ! L | grep -q "Qwen did not start: see logs"'
new d17; touch "$SB/steam-on-startds"; dss to-deepseek; rc=$?
ok "D17 switch-model's Steam backstop refused the DeepSeek start (the race): exit 3, Stop model's state, a normal Steam notice, no critical" '[ $rc = 3 ] && grep -q "^start_ds" "$SB/calls" && [ "$(mark state)" = stopped ] && grep -q "Model stopped" "$DR/tmp/bench2.hold" && ! lockfree && noticed "DeepSeek session" "click Back to Qwen (the model stays stopped until then)" && ! grep -qF "[critical]" "$SB/calls" && ! grep -qF "[DeepSeek did not start]" "$SB/calls" && ! grep -q "^start_qwen" "$SB/calls"'
new d18; touch "$SB/steam-after-startds" "$SB/health-fail"; dss to-deepseek; rc=$?
ok "D18 a failed check while Steam runs: fail_back names Steam (normal urgency, one notice), no Qwen start, Stop model's state" '[ $rc = 1 ] && [ "$(grep -cF "[DeepSeek did not start]" "$SB/calls")" = 1 ] && grep -F "[DeepSeek did not start]" "$SB/calls" | grep -qF "[-u] [normal]" && grep -F "[DeepSeek did not start]" "$SB/calls" | grep -qF "Steam is running. $QUIT" && ! grep -qF "[critical]" "$SB/calls" && ! grep -qF "[$TITLE]" "$SB/calls" && ! grep -q "^start_qwen" "$SB/calls" && [ "$(mark state)" = stopped ] && [ "$(grep -c "^stop_8080" "$SB/calls")" = 2 ]'

echo "== switch-model.sh (the real file; a second barrier in every case: a missing config or a fake other server)"
new s1; steam_on steam; touch "$SB/fake-other"
[ "$(PATH=$SB/bin:$PATH command -v ss)" = "$SB/bin/ss" ] && [ "$(PATH=$SB/bin:$PATH command -v pgrep)" = "$SB/bin/pgrep" ] || { echo "ABORT: the stubs are not first on PATH"; exit 1; }
env PATH=$SB/bin:$PATH STRATA_CONFIG=$SB/none.json "$SM" strata > "$SB/sm.out" 2> "$SB/sm.err" < /dev/null; rc=$?
ok "S1 strata, Steam running: exit 3 before anything (no other-server scan, no stop)" '[ $rc = 3 ] && grep -qF "switch-model: $REFUSAL (running: steam; nothing was stopped or started)" "$SB/sm.err" && ! grep -q "^pgrep -f" "$SB/calls" && ! grep -q "port 8080 is free" "$SB/sm.out"'
: > "$SB/calls"; env PATH=$SB/bin:$PATH "$SM" deepseek > "$SB/sm.out" 2> "$SB/sm.err" < /dev/null; rc=$?
ok "S2 deepseek, Steam running: exit 3 before anything" '[ $rc = 3 ] && grep -qF "switch-model: $REFUSAL" "$SB/sm.err" && ! grep -q "^pgrep -f" "$SB/calls"'
new s3; rm -f "$SB/model"
env PATH=$SB/bin:$PATH STRATA_CONFIG=$SB/none.json "$SM" strata > "$SB/sm.out" 2> "$SB/sm.err" < /dev/null; rc=$?
ok "S3 strata, Steam not running: unchanged - past the gate to its own checks (port free, then the missing config: exit 1)" '[ $rc = 1 ] && grep -q "port 8080 is free" "$SB/sm.out" && grep -qF "switch-model: missing $SB/none.json" "$SB/sm.err"'
touch "$SB/fake-other"; env PATH=$SB/bin:$PATH "$SM" deepseek > "$SB/sm.out" 2> "$SB/sm.err" < /dev/null; rc=$?
ok "S3b deepseek, Steam not running: unchanged - past the gate to its other-server check (exit 1)" '[ $rc = 1 ] && grep -q "another model server is running" "$SB/sm.err"'
steam_on steam; env PATH=$SB/bin:$PATH "$SM" status > "$SB/sm.out" 2> "$SB/sm.err" < /dev/null; rc=$?
ok "S4 status while Steam runs: not gated" '[ $rc = 0 ] && grep -q "^port 8080: nothing listening" "$SB/sm.out"'

echo "== bench2-queue.sh's ensure_strata (its function, extracted from the real file; the queue itself is a service loop)"
qrun() { { echo 'set -u'; echo "LOG=$SB/q.log; SC=$SC; STEAM_GUARD=$GUARD"; echo 'say() { echo "$(date "+%F %T") $*" >> "$LOG"; }'
           echo 'avail() { echo 10; }'; sed -n '/^ensure_strata() {/,/^}/p' "$Q"; echo 'ensure_strata; echo "rc=$?"'; } > "$SB/q.sh"
         PATH=$SB/bin:$PATH bash "$SB/q.sh" > "$SB/q.out" 2>&1 < /dev/null; }
new q1; steam_on steam; qrun
ok "Q1 MemAvailable 10 GB + idle, Steam running: no restart (Strata keeps serving), says why" 'grep -qx "rc=0" "$SB/q.out" && ! grep -q "^run-strata" "$SB/calls" && [ "$(grep -c "^ensure" "$SB/calls")" = 1 ] && grep -qF "but not restarting Strata: $REFUSAL" "$SB/q.log"'
new q2; qrun
ok "Q2 Steam not running: unchanged - stop + ensure again" 'grep -qx "rc=0" "$SB/q.out" && grep -q "^run-strata stop" "$SB/calls" && [ "$(grep -c "^ensure" "$SB/calls")" = 2 ]'

echo "== port_gap4.sh begin / end (a sandbox copy of the real file; see the header)"
pg_copy() {
  sed -e "s#^SC=/home/USER/ai-speed-testing/strata-compare\$#SC=$SC#" -e "s#^DR=/home/USER/ai/deep-research\$#DR=$DR#" \
      -e 's/^      sleep 45$/      sleep 0.2/' -e 's/do sleep 20; done/do sleep 0.2; done/' -e 's/^    sleep 5; cur=\$(memav)/    sleep 0.2; cur=$(memav)/' \
      -e 's#(cd "$SC" \&\& STRATA_PORT=8080 ./run-strata.sh stop) || true#echo gap-stopped-8080 >> '"$SB"'/calls#' \
      -e 's#^  sha=\$(engine_sha)$#  sha=f4c4f654fb24#' -e 's#^  want=\$(served_want)$#  want=f4c4f654fb24#' "$PG" > "$SB/pg.sh"
  [ "$(grep -c -e "^SC=$SC\$" -e "^DR=$DR\$" -e "gap-stopped-8080" -e "^  sha=f4c4f654fb24\$" -e "^  want=f4c4f654fb24\$" -e "^      sleep 0.2\$" -e "^    sleep 0.2; cur=" "$SB/pg.sh")" = 7 ] \
    || { echo "ABORT: the sandbox copy of port_gap4.sh is not as expected"; exit 1; }
  ! grep -q -e "^SC=/home/USER/ai-speed-testing/strata-compare\$" -e "^DR=/home/USER/ai/deep-research\$" -e "run-strata.sh stop" "$SB/pg.sh" || { echo "ABORT: the sandbox copy still names a real path or the real stop"; exit 1; }
  echo '{"enabled": true}' > "$DR/run/chat-cache-policy.json"
  stub "$SC/configs/usability/bin/strata-ensure.sh" <<'EOF'
echo "ensure $*" >> __SB__/calls
[ -e __SB__/steam-procs ] && { echo "strata: Close Steam first: (stub)" >&2; exit 3; }
[ -e __SB__/ensure-fails ] && exit 1
exit 0
EOF
}
pgrun() { env PATH=$SB/bin:$PATH PG_STEAM_POLL_S=0.3 GAP_END_MEMAV_GB=0 bash "$SB/pg.sh" "$@" >> "$SB/pg.out" 2>&1 < /dev/null; }
new p1; pg_copy; steam_on steam
( pgrun begin "steamgate test gap" ) & PP=$!; sleep 1.5
ok "P1 begin while Steam runs: waits - no hold set, no lock taken, 8080 not stopped, says why" 'kill -0 $PP 2> /dev/null && [ ! -e "$DR/tmp/bench2.hold" ] && [ ! -s "$SC/tmp/port-gap.lockpid" ] && ! grep -q gap-stopped-8080 "$SB/calls" && grep -q "Steam is running - the gap waits until Steam exits (no hold set meanwhile" "$SB/pg.out"'
steam_off; wait $PP; prc=$?
ok "P1 ... Steam exited: the gap opens as before (hold, lock, 8080 stopped, the NOTES BEGIN line)" '[ $prc = 0 ] && grep -q "^phase 4 gap: steamgate test gap" "$DR/tmp/bench2.hold" && [ -s "$SC/tmp/port-gap.lockpid" ] && grep -q gap-stopped-8080 "$SB/calls" && grep -q "phase 4 gap BEGIN (steamgate test gap)" "$DR/NOTES.md" && grep -q "Steam has exited - going on" "$SB/pg.out"'
new p2; pg_copy
( flock -x "$DR/run/bench.lock" sleep 2 ) & LH=$!; sleep 0.3
( pgrun begin "steamgate test gap" ) & PP=$!; sleep 1; steam_on steam; wait $LH; sleep 1.5
ok "P2 Steam opened while begin waited for the running question: right before the lock it lifts its hold and waits" 'kill -0 $PP 2> /dev/null && [ ! -e "$DR/tmp/bench2.hold" ] && [ ! -s "$SC/tmp/port-gap.lockpid" ] && ! grep -q gap-stopped-8080 "$SB/calls" && grep -q "Steam was opened meanwhile - the hold lifted" "$SB/pg.out"'
steam_off; wait $PP; prc=$?
ok "P2 ... Steam exited: the gap opens" '[ $prc = 0 ] && [ -s "$SC/tmp/port-gap.lockpid" ] && grep -q gap-stopped-8080 "$SB/calls" && grep -q "^phase 4 gap: steamgate test gap" "$DR/tmp/bench2.hold"'
steam_on steam; : > "$SB/calls"
( pgrun end ) & PP=$!; sleep 2.5
ok "P3 end while Steam runs: waits - the hold kept, the test lock released, ONE notice (Strata gaps, normal), a NOTES line" 'kill -0 $PP 2> /dev/null && [ -e "$DR/tmp/bench2.hold" ] && [ ! -s "$SC/tmp/port-gap.lockpid" ] && [ "$(n_notices)" = 1 ] && grep -F "notify [-a] [Strata gaps] [-u] [normal] [Close Steam first] [Steam is running. $QUIT" "$SB/calls" | grep -qF "end waits and brings the daily back once Steam has exited" && grep -q "phase 4 gap END waits: Steam is running" "$DR/NOTES.md" && grep -q "the research-queue hold is kept" "$SB/pg.out"'
sleep 1.5
ok "P3 ... still waiting, still one notice" 'kill -0 $PP 2> /dev/null && [ "$(n_notices)" = 1 ]'
steam_off; wait $PP; prc=$?
ok "P3 ... Steam exited: P028x started (strata-ensure again), checked, the hold released, exit 0" '[ $prc = 0 ] && [ "$(grep -c "^ensure phase 4 gap end" "$SB/calls")" -ge 2 ] && [ ! -e "$DR/tmp/bench2.hold" ] && grep -q "served build back (f4c4f654fb24), policy on, queue released" "$SB/pg.out" && grep -q "phase 4 gap END: the served build" "$DR/NOTES.md"'
new p4; pg_copy; echo "phase 4 gap: steamgate test gap (since now)" > "$DR/tmp/bench2.hold"; pgrun end; prc=$?
ok "P4 end, Steam not running: unchanged - one start, the hold released, no notice, exit 0" '[ $prc = 0 ] && [ "$(grep -c "^ensure phase 4 gap end" "$SB/calls")" = 1 ] && [ ! -e "$DR/tmp/bench2.hold" ] && no_notice'
new p5; pg_copy; echo "phase 4 gap: steamgate test gap (since now)" > "$DR/tmp/bench2.hold"; touch "$SB/ensure-fails"; pgrun end; prc=$?
ok "P5 end, the start fails for another reason: unchanged - P021 did not start, exit 1, the hold kept" '[ $prc = 1 ] && grep -q "P021 did not start" "$SB/pg.out" && [ -e "$DR/tmp/bench2.hold" ] && no_notice'

echo "== gap-series.sh alert() (extracted from the real file)"
new a1; { echo 'set -u'; echo "SC=$SC; L=$SB/series.log"; echo 'say() { echo "$(date "+%F %T") $*" | tee -a $L; }'
          sed -n '/^STEAM_GUARD=/,/-u critical "Gap series stopped"/p' "$GS"; echo 'alert "gap-x.sh did not complete (exit 4; see the log)"'; } > "$SB/gs.sh"
steam_on steam; : > "$SC/NOTES.md"; PATH=$SB/bin:$PATH bash "$SB/gs.sh" > /dev/null 2>&1
ok "A1 a series alert while Steam runs names Steam (the NOTES line and the critical notice)" 'grep -q "GAP SERIES STOPPED: gap-x.sh did not complete (exit 4; see the log) - NOTE: Steam is running" "$SC/NOTES.md" && grep -F "[Gap series stopped]" "$SB/calls" | grep -qF "NOTE: Steam is running"'
steam_off; : > "$SC/NOTES.md"; : > "$SB/calls"; PATH=$SB/bin:$PATH bash "$SB/gs.sh" > /dev/null 2>&1
ok "A2 ... Steam not running: the alert as before (no Steam note)" 'grep -qx "[0-9-]* [0-9:]* GAP SERIES STOPPED: gap-x.sh did not complete (exit 4; see the log)" "$SC/NOTES.md" && grep -qF "[Gap series stopped]" "$SB/calls" && ! grep -q "Steam is running" "$SB/calls"'

echo "== research-runner.py restart_strata (the real file imported; test_runner_steam.py)"
new r; PATH=$SB/bin:$PATH "$DR0/.venv/bin/python" -I -B "$HERE/test_runner_steam.py" "$SB" > "$SB/r.out" 2>&1; rrc=$?
sed 's/^/  /' "$SB/r.out" | grep -E '^  (ok|FAIL|passed)'
ok "R the runner's tests pass" '[ $rrc = 0 ]'

cleanup_case
echo "passed $pass, failed $fail"; [ $fail = 0 ]
