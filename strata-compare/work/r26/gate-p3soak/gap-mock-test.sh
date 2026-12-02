#!/bin/bash
# gap-mock-test.sh - r26 2026-11-23 evening: gap-soak.sh --mock (a shortened soak: ~5 s of traffic, polls every 0.3 s) against
# stubs under work/r26/gate-p3soak/scratch/mock, and the starter against a stub driver. The stubs: with_server.sh (the start
# lines into the arm's private engine log, the fake /proc env for armenv / envcheck, a fake engine = a copy of sleep named
# gskmock-eng whose pid the soak client watches), port_gap4.sh (PG_MAY_START as the real one), kcheck.sh, srv.sh, stopmon.sh,
# nvidia-smi (two cards' memory), port0211_rules.py envcheck, and the four traffic clients (corpus / prompt / tool-call stubs
# writing engine timing lines and records; a picture library stub). THE REAL soak_client.py, soak_rules.py (cfgcheck, armenv,
# window on a mock clock and state file, decide), make_configs_soak.py (from the real P3 file), switch_rules.py startline and
# afetch_rules.py priority run. Nothing outside scratch/mock is written; fake engines are stopped by PID. Exit 0 = every check
# passed. Run it under work/r23/nogap-run.sh.
set -u -o pipefail
WS=/home/USER/ai-speed-testing/strata-compare; GD=$WS/work/r26/gate-p3soak; M=$GD/scratch/mock
P=$WS/.venv/bin/python; PY="$P -I -B"
rm -rf $M; mkdir -p $M/bin $M/lib $M/kr $M/ru $M/clients $M/logs $M/starter
# ---------------------------------------------------------------- the stubs
cat > $M/lib/with_server.sh <<'EOF'
#!/bin/bash
# mock with_server.sh LABEL CFG -- CMD
M=$(dirname $(dirname $(readlink -f $0))); P=/home/USER/ai-speed-testing/strata-compare/.venv/bin/python
L=$1 CFG=$2; shift 3
export ELOG=$($P -I -c "import json, sys; print(json.load(open(sys.argv[1]))['log'])" $CFG)
mkdir -p $(dirname $ELOG) ${SRV_LOG_DIR:-$M/slogs}; touch $ELOG
export SLOG=${SRV_LOG_DIR:-$M/slogs}/server_${L}_mock.log
echo "# mock server log $L" > $SLOG
# (review 11-23, MUST) STRATA_DEBUG=1's content lines in the server log, holding the failure phrases: never a failure, never copied
{ echo "[strata] raw: 'PRIVPHRASE non-finite logits (#879) in a window; fatal GPU error (x); the engine had stopped (exit code 1)'"
  echo "[strata] raw ids: [1, 2, 3] strata serve: non-finite logits (#879) in a window PRIVPHRASE"
  echo "[strata] req chat: msgs=3 tools=2 last='user':'PRIVPHRASE the engine's logits became non-finite fatal GPU error'"; } >> $SLOG
$M/engines/engine-r26p0217s2/gskmock-eng 600 > /dev/null 2>&1 < /dev/null & FE=$!
echo $FE > $M/soak-engine.pid; echo $FE >> $M/fake.pids
$P -I -B - "$CFG" <<'PYEOF'
import json, os, sys
from pathlib import Path
cfg_path = sys.argv[1]
M = Path(os.environ["SLOG"]).parents[2] if "priv" in os.environ["SLOG"] else Path(os.environ["SLOG"]).parents[1]
M = Path("/home/USER/ai-speed-testing/strata-compare/work/r26/gate-p3soak/scratch/mock")
cfg = json.loads(Path(cfg_path).read_text())
env = dict(cfg.get("env", {}))
(M / "engine-env.json").write_text(json.dumps({"procs": [{"pid": 4242, "env": env, "sha12": os.environ.get("MOCK_P_SHA", "abcdefabcdef"),
    "parent_env": dict(env), "parent_argv": ["python", cfg["server"], "--engine", "strata", "--config", os.path.abspath(cfg_path)]}]}))
with open(cfg["log"], "a") as f:
    f.write("[strata] 2026-11-23 23:00:00 engine started: /x/strata --serve (mock)\n"
            "strata serve: STRATA_ADAPT_FETCH=2: the PCIe share takes each layer's most-routed misses (mock)\n")
PYEOF
echo "server ready (mock)"
echo "engine pid 4242 pinned/locked: mock"
if [ -n "${MOCK_KILL_ENGINE_S:-}" ]; then ( sleep $MOCK_KILL_ENGINE_S; kill $FE 2> /dev/null ) & fi
if [ -n "${MOCK_SWAP_S:-}" ]; then ( sleep $MOCK_SWAP_S; echo 2048 > $M/vmswap.kB ) & fi
if [ -n "${MOCK_MEMLOW_S:-}" ]; then ( sleep $MOCK_MEMLOW_S; echo 9 > $M/memav.GB ) & fi
if [ -n "${MOCK_KERR_S:-}" ]; then ( sleep $MOCK_KERR_S; echo "Xid 79 (mock): GPU has fallen off the bus" > $M/kernel_error ) & fi
bash -c "$*"
kill $FE 2> /dev/null; wait $FE 2> /dev/null
echo "=== mock $L done"
EOF
for x in srv.sh stopmon.sh; do printf '#!/bin/bash\necho "mock %s $*"\nexit 0\n' $x > $M/lib/$x; done
cat > $M/lib/kcheck.sh <<'EOF2'
#!/bin/bash
M=$(dirname $(dirname $(readlink -f $0)))
[ -e $M/kernel_error ] && { echo "mock KCHECK FAIL $1: kernel error seen"; exit 1; }
echo "mock kcheck ok $1"; exit 0
EOF2
printf '#!/bin/bash\nexit 0\n' > $M/lib/ntfy-note.py
printf '#!/bin/bash\necho "lossless cfg: PASS (mock)"\n' > $M/lib/patchtest.sh
cat > $M/kr/port_gap4.sh <<'EOF'
#!/bin/bash
M=$(dirname $(dirname $(readlink -f $0)))
case $1 in
  begin) echo "begin $2" >> $M/pg4.log
         if [ -n "${PG_MAY_START:-}" ]; then
           bash -c "$PG_MAY_START" > /dev/null 2>&1 || { echo "mock port_gap4: PG_MAY_START said no - not opened"; exit 75; }
         fi
         echo "phase 4 gap: $2 (since mock)" > $M/hold
         sleep 600 > /dev/null 2>&1 < /dev/null & echo $! > $M/lockpid; echo "mock port_gap4: gap open";;
  end) echo "end" >> $M/pg4.log
       kill $(cat $M/lockpid) 2> /dev/null; rm -f $M/lockpid $M/hold; echo "mock port_gap4: served build back";;
esac
EOF
cat > $M/ru/port0211_rules.py <<'EOF'
import json, sys
from pathlib import Path
M = Path(__file__).resolve().parents[1]
a = sys.argv[1:]
def opt(k):
    return a[a.index(k) + 1] if k in a else None
cfg = json.loads(Path(a[2]).read_text())
env = json.loads((M / "engine-env.json").read_text())["procs"][0]["env"]
ok = env == cfg.get("env", {})
print("engine pid 4242: mock, 2 GPU(s); " + ("ENV CHECK OK" if ok else "ENV CHECK FAILED"))
if opt("--gates") and opt("--gate"):
    open(opt("--gates"), "a").write(f"{opt('--gate')} {'PASS' if ok else 'FAIL'} mock envcheck\n")
sys.exit(0 if ok else 1)
EOF
cat > $M/bin/nvidia-smi <<'EOF'
#!/bin/bash
case "$*" in *query-gpu=index,memory.used*) echo "0, 14000"; echo "1, 6000";; esac
exit 0
EOF
# the traffic stubs: timing lines into $ELOG (MOCK_DEC_DRIFT: each cycle that much slower), records, failures on request
cat > $M/clients/corpus_client.py <<'EOF'
import json, os, re, sys, time
from pathlib import Path
a = sys.argv[1:]
out = Path(a[1]); out.mkdir(parents=True, exist_ok=True)
lab = a[a.index("--label") + 1]; cyc = int(re.search(r"-c(\d+)$", lab).group(1)); base = int(a[a.index("--elog-base") + 1])
elog = os.environ["ELOG"]
dec = 150.0 * (1 - float(os.environ.get("MOCK_DEC_DRIFT", "0")) * (cyc - 1))
recs = []
for i in range(25):
    a0 = os.path.getsize(elog) - base
    with open(elog, "a") as f:
        f.write(f"strata serve: prompt 30000 tokens = 0 reused + 30000 read in 900 ms (3000.0 tok/s), 500 generated in {int(500 / dec * 1000)} ms ({dec:.1f} tok/s), drafts accepted 70 of 100, 1 checkpoints, 100 windows, 1.00 drafts per window\n")
        if os.environ.get("MOCK_879_CYC") == str(cyc) and i == 3:
            f.write("strata serve: non-finite logits (#879) in a decode window at position 9 (row 1) MARKER879 (mock)\n")
    recs.append({"name": f"c{i:03d}", "eng_off": [a0, os.path.getsize(elog) - base], "finish": "stop", "text": "PRIVATE-CORPUS-TEXT"})
    time.sleep(0.01)
(out / "rec.jsonl").write_text("".join(json.dumps(r) + "\n" for r in recs))
time.sleep(0.3)
sys.exit(1 if os.environ.get("MOCK_STEP_FAIL_CYC") == str(cyc) else 0)
EOF
cat > $M/clients/prompt_client.py <<'EOF'
import os, sys
with open(os.environ["ELOG"], "a") as f:
    f.write("strata serve: prompt 128000 tokens = 0 reused + 128000 read in 30000 ms (4266.0 tok/s), 300 generated in 2500 ms (120.0 tok/s), drafts accepted 60 of 100, 1 checkpoints, 80 windows, 1.25 drafts per window\n")
sys.exit(0)
EOF
cat > $M/clients/toolrecovery_live.py <<'EOF'
import json, os, sys
from pathlib import Path
a = sys.argv[1:]
d = Path(a[a.index("--out-dir") + 1]); d.mkdir(parents=True, exist_ok=True)
v = "ERROR" if os.environ.get("MOCK_TOOL_ERROR") == "1" else "OK"
(d / "live-mock.jsonl").write_text(json.dumps({"id": "o-read", "verdict": v}) + "\n")
EOF
cat > $M/clients/pic_lib.py <<'EOF'
import json, os
from pathlib import Path
P1_NAME, P2_NAME, PIC_SEED0 = "p1.png", "p2.png", 20261120
class _PB:
    DESCRIBE, TRANSCRIBE = "describe", "transcribe"
def pb():
    return _PB
def cmd_set(out):
    Path(out).mkdir(parents=True, exist_ok=True)
    for n in (P1_NAME, P2_NAME):
        (Path(out) / n).write_bytes(b"png")
    (Path(out) / "truth.json").write_text("{}")
def ask(url, img, text, n, seed):
    return {"n": n, "answer": "" if os.environ.get("MOCK_PIC_EMPTY") == "1" else "a picture answer", "usage": {"prompt_tokens": 2031}}
EOF
chmod +x $M/lib/*.sh $M/kr/*.sh $M/bin/nvidia-smi
mkdir -p $M/engines/engine-r26p0217s2 $M/engines/engine-r23afetch; cp /bin/sleep $M/engines/engine-r26p0217s2/gskmock-eng
echo '{"plan": "confirm0213 (mock)", "main": [], "requests": []}' > $M/reqplan.json
echo '{"which": "full", "requests": []}' > $M/corpusplan.json
CLEAR='{"repos": {"Qwen/Qwen4-Flash": {"kind": "Flash", "access": {"private": false, "gated": "manual"}, "weights": {"model-00001.safetensors": 1}}}, "polls": 3, "last_poll": "mock"}'
NIGHT=$($P -I -c "import json, datetime as d; s = d.datetime(2026, 11, 23, 20, 0).timestamp(); e = d.datetime(2026, 11, 24, 6, 30).timestamp(); print(json.dumps([{'day': '2026-11-23', 'mode': 'until', 'start': s, 'end': e, 'why': 'Karl 11-23 20:00: open night until 06:30 Tue 11-24 (mock)'}]))")

# ---------------------------------------------------------------- the driver scenarios
F=0; NCHK=0
chk() { NCHK=$((NCHK + 1)); if eval "$2"; then echo "  ok   $1"; else echo "  FAIL $1"; F=1; fi; }
O=$M/out
setup() {
  [ -s $M/lockpid ] && kill $(cat $M/lockpid) 2> /dev/null
  for fp in $(cat $M/fake.pids 2> /dev/null); do kill $fp 2> /dev/null; done
  rm -f $M/pg4.log $M/lockpid $M/hold $M/engine-env.json $M/fake.pids $M/soak-engine.pid $M/kernel_error $M/vmswap.kB $M/memav.GB $M/driver.pid
  rm -f $M/gate-p3soak-priority-done $M/vmstat $M/swapused.MB
  rm -rf $M/logs $M/rb-cache $O $M/priv; mkdir -p $M/logs
  echo "$CLEAR" > $M/state.json; echo "${1:-[]}" > $M/ww.json
}
run() { local n=$1; shift; env "$@" timeout 300 bash $GD/gap-soak.sh --mock > $M/$n.out 2>&1; RC=$?; rm -rf $M/out-$n; cp -r $O $M/out-$n 2> /dev/null; echo "--- scenario $n: driver rc $RC: $(head -1 $O/result.txt 2> /dev/null | cut -c1-160)"; }
V() { head -1 $O/verdict.txt 2> /dev/null; }
nbeg() { grep -c '^begin' $M/pg4.log 2> /dev/null || echo 0; }
nend() { grep -c '^end' $M/pg4.log 2> /dev/null || echo 0; }

setup; run A MOCK_SELFTEST=1
chk "A a clean shortened soak: exit 0, DONE, SOAK PASS, the deviation (STRATA_DEBUG=1) named, the gap opened and ended once" "[ $RC = 0 ] && grep -q '^DONE' $O/result.txt && [[ \"\$(V)\" == 'SOAK PASS'* ]] && grep -q 'STRATA_DEBUG=1 (the one named deviation' $O/verdict.txt && [ \$(nbeg) = 1 ] && [ \$(nend) = 1 ]"
chk "A the arm: P3's served file + STRATA_DEBUG=1 + the private log (cfg PASS); armenv PASS; envcheck PASS; the fetch start line" "grep -q '^cfg PASS' $O/gates.txt && grep -q '^fenv_SOAK PASS' $O/gates.txt && grep -q '^env_SOAK PASS' $O/gates.txt && grep -q '^line_SOAK' $O/gates.txt"
chk "A >= 2 cycles, the aging pair judged (PASS), samples taken, steps of all four kinds" "grep -q 'INFO cache aging: cycle' $O/decision.txt && [ \$(grep -c . $O/soak/samples.jsonl) -ge 5 ] && for k in corpus pictures cold tools; do grep -q \"\\\"kind\\\": \\\"\$k\\\"\" $O/soak/steps.jsonl || exit 1; done"
chk "A PRIVATE: no corpus text anywhere under results (the mock's OUTDIR); the records and the engine log only in the private folder (mode 700)" "! grep -rq 'PRIVATE-CORPUS-TEXT' $O && grep -rq 'PRIVATE-CORPUS-TEXT' $M/priv && [ \$(stat -c %a $M/priv) = 700 ] && [ -s $M/priv/engine-soak.log ] && [ ! -e $O/englog ]"
chk "A (review MUST) the server log's raw-reply / raw-ids / request-preview lines holding #879 / non-finite / fatal GPU error / engine-stopped phrases: no failure (SOAK PASS, nf_SOAK and fatal_SOAK pass) and their text nowhere under results (gates, summary, decision, the alert lines)" "[[ \"\$(V)\" == 'SOAK PASS'* ]] && grep -q '^nf_SOAK PASS' $O/gates.txt && ! grep -q '^fatal_SOAK' $O/gates.txt && grep -rq PRIVPHRASE $M/priv && ! grep -rq PRIVPHRASE $O"
chk "A (review LOW 2) the verdict names the shortened soak beside the deviation" "grep -q 'min of traffic (~4.7 h with 8080 down), shortened to fit the night' $O/verdict.txt"
chk "A the rules' selftest ran before the gap; the rules frozen" "grep -q 'soak_rules selftest: 0 failure' $O/summary.txt && [ -s $O/rules.txt ]"
setup "$NIGHT"; run NIGHT MOCK_NOW="2026-11-23 23:00"
chk "NIGHT Mon 23:00 inside Karl's 11-23 open night (KARL_NIGHT_1123): the gap opens" "[ $RC = 0 ] && [ \$(nbeg) = 1 ] && grep -q 'inside a window Karl opened' $O/summary.txt"
setup "$NIGHT"; run LATE MOCK_NOW="2026-11-24 06:25"
chk "LATE Tue 06:25 (the soak would end past 06:30): busy, no begin" "[ $RC = 1 ] && [ \$(nbeg) = 0 ] && grep -q 'outside the working window' $O/result.txt"
setup; run CRASH MOCK_KILL_ENGINE_S=1.5
chk "CRASH the engine gone mid-soak: the first failure stops it, SOAK FAIL (crash), a critical alert, the daily back (end once)" "[ $RC = 0 ] && [[ \"\$(V)\" == 'SOAK FAIL: THE FIRST FAILURE'*'crash'* ]] && grep -q 'would alert: v0.2.17 P3 soak FAILED' $O/summary.txt && [ \$(nend) = 1 ]"
setup; run N879 MOCK_879_CYC=2
chk "N879 the engine's own #879 line in cycle 2: SOAK FAIL (log: nonfinite-engine at its byte offset), stopped then (no cycle 4); the line's text nowhere under results (nor in the alert)" "[[ \"\$(V)\" == 'SOAK FAIL: THE FIRST FAILURE'*'log - nonfinite-engine at byte '* ]] && ! grep -q '\"cycle\": 4' $O/soak/steps.jsonl && ! grep -rq MARKER879 $O && grep -q MARKER879 $M/priv/engine-soak.log"
setup; run STEP MOCK_STEP_FAIL_CYC=2
chk "STEP the corpus replayer exits 1 in cycle 2: SOAK FAIL (step)" "[[ \"\$(V)\" == 'SOAK FAIL: THE FIRST FAILURE'*'step'*'cycle 2 corpus'* ]]"
setup; run TOOLERR MOCK_TOOL_ERROR=1
chk "TOOLERR a tool prompt answered with an error: SOAK FAIL (step)" "[[ \"\$(V)\" == 'SOAK FAIL: THE FIRST FAILURE'*'tools'* ]]"
setup; run SWAP MOCK_SWAP_S=1.5
chk "SWAP the engine's VmSwap > 0 (the driver's swap watch): SOAK FAIL" "[[ \"\$(V)\" == 'SOAK FAIL'* ]] && grep -qE 'driver-swap|swap_SOAK' $O/decision.txt"
setup; run MEM MOCK_MEMLOW_S=1.5
chk "MEM MemAvailable 9 GB on 2 polls: SOAK FAIL (mem)" "[[ \"\$(V)\" == 'SOAK FAIL'* ]] && grep -qE 'mem' $O/decision.txt"
setup; run KERR MOCK_KERR_S=1.5
chk "KERR a kernel error mid-soak: stopped at once, exit 3, the daily back, KERNEL ERROR result" "[ $RC = 3 ] && grep -q '^KERNEL ERROR during the gap' $O/result.txt && [ \$(nend) = 1 ]"
setup; run AGING MOCK_DEC_DRIFT=0.06
chk "AGING each cycle 6 % slower on the same requests: SOAK FAIL (cache aging)" "[[ \"\$(V)\" == 'SOAK FAIL: cache aging'* ]]"
setup; run ND MOCK_SOAK_MIN=0.005
chk "ND a one-cycle soak (no aging pair): SOAK NOT DECIDED" "[[ \"\$(V)\" == 'SOAK NOT DECIDED'* ]]"
setup; run PICEMPTY MOCK_PIC_EMPTY=1
chk "PICEMPTY a picture answered empty: SOAK FAIL (step)" "[[ \"\$(V)\" == 'SOAK FAIL: THE FIRST FAILURE'*'pictures'* ]]"
bash $GD/gap-soak.sh --bogus > $M/bogus.out 2>&1; BR=$?
chk "U a bad argument: exit 2, nothing run" "[ $BR = 2 ] && grep -q 'nothing run' $M/bogus.out"
chk "U no cd, every alert critical 'Strata gaps', no pgrep -f / pkill outside the copied reviewed lines, children close fd 8 / 9" "! grep -nE '(^[[:space:]]*|[;&|(][[:space:]]*)cd [\$/A-Za-z~]' $GD/gap-soak.sh $GD/gate-start.sh && ! grep -nE 'notify-send' $GD/gap-soak.sh | grep -v -- '-a \"Strata gaps\" -u critical' && grep -q '^exec 8>&- 9>&-' $GD/gap-soak.sh"
setup

# ---------------------------------------------------------------- the starter against a stub driver
ST=$M/starter
cat > $ST/drv.sh <<EOF
#!/bin/bash
ST=$ST; n=\$(( \$(cat \$ST/count 2> /dev/null || echo 0) + 1 )); echo \$n > \$ST/count
case \$(cat \$ST/mode) in busy1) [ \$n = 1 ] && { echo "not started (busy): mock" > \$ST/result.txt; exit 1; }; echo "DONE mock" > \$ST/result.txt; exit 0;;
  *) echo "DONE mock" > \$ST/result.txt; exit 0;; esac
EOF
printf '#!/bin/bash\necho "$*" >> %s/notify.log\n' $ST > $ST/notify.sh; chmod +x $ST/drv.sh $ST/notify.sh
sha() { sha256sum "$1" | cut -c1-12; }
ready() { echo "reviewed by mock: sha256 $(sha $ST/drv.sh), rules $(sha $GD/soak_rules.py), mkcfg $(sha $GD/make_configs_soak.py), soak $(sha $GD/soak_client.py), corpus $(sha $WS/work/r24/gaps/corpus_client.py), dclient $(sha $WS/work/r23/confirm-0213/confirm_client.py), cr $(sha $WS/work/r23/confirm-0213/confirm0213_rules.py), r24 $(sha $WS/work/r24/gaps/r24_rules.py), client $(sha $WS/work/r26/gate-0217p3f/prompt_client.py), tools $(sha $WS/work/r22/toolrecovery/toolrecovery_live.py), pic $(sha $WS/work/r26/gate-0217p3c/pic_client.py), p3 $(sha $WS/configs/P028x.json.p3-1123), starter $(sha $GD/gate-start.sh)" > $ST/drv.sh.ready; }
srun() { local n=$1 mode=$2; shift 2
  rm -f $ST/count $ST/result.txt $ST/notify.log $ST/starter.log; echo $mode > $ST/mode; rm -rf $ST/copies
  env GTS_DRIVER=$ST/drv.sh GTS_BUILD_UNITS="gsk-mock-no-such-unit" GTS_LOCKPID=$M/lockpid GTS_LOG=$ST/starter.log \
      GTS_COPIES=$ST/copies GTS_RESULT=$ST/result.txt GTS_POLL_S=1 GTS_RETRY_S=1 GTS_SETTLE_S=0 GTS_NOTIFY=$ST/notify.sh \
      GTS_NOW="${SNOW:-2026-11-23 22:00}" "$@" timeout 120 bash $GD/gate-start.sh > /dev/null 2>&1; RC=$?; echo "--- starter $n: rc $RC"; }
rm -f $ST/drv.sh.ready; srun S1 run
chk "S1 no .ready -> exit 6, an alert, no try" "[ $RC = 6 ] && grep -q 'not started' $ST/notify.log && [ ! -e $ST/count ]"
ready; srun S2 run
chk "S2 a .ready naming every file, 22:00: one try, exit 0" "[ $RC = 0 ] && [ \$(cat $ST/count) = 1 ]"
ready; SNOW="2026-11-24 00:50" srun S3 run
chk "S3 at 00:50, past the latest start 00:45: exit 1, an alert, no try" "[ $RC = 1 ] && grep -q 'past the latest start' $ST/notify.log && [ ! -e $ST/count ]"
ready; srun S4 busy1
chk "S4 busy once at 22:00, then done: 2 tries, exit 0" "[ $RC = 0 ] && [ \$(cat $ST/count) = 2 ]"
ready; SNOW="2026-11-24 00:40" srun S5 busy1 GTS_RETRY_S=900
chk "S5 busy at 00:40 and the next try (15 min) would be past 00:45: exit 1, an alert, 1 try" "[ $RC = 1 ] && grep -q 'past the latest start' $ST/notify.log && [ \$(cat $ST/count) = 1 ]"
ready; sed -i 's/, corpus [0-9a-f]*//' $ST/drv.sh.ready; srun S6 run
chk "S6 a .ready without the corpus replayer's sha -> exit 6, no try" "[ $RC = 6 ] && [ ! -e $ST/count ]"
echo "gap-mock-test: $NCHK checks, $([ $F = 0 ] && echo 'ALL CHECKS PASSED' || echo 'SOME CHECKS FAILED')"
exit $F
