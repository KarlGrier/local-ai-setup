#!/bin/bash
# gap-mock-test.sh - r26 (written 2026-11-20 at the desk): runs gap-gatehelper.sh --mock against stubs under
# work/r26/gate-helper/scratch/mock, and the starter gate-start.sh against a stub driver, and checks their outputs (gate
# 2D-v17's work/r26/gate-0217s2d/gap-mock-test.sh form, copied, then changed for the helper gate: three arms H / HH / H0 on the
# daily's engine; the decode-client stub writes the engine's stats, decode-timing, hit-rate and CUDA1 lines in the real form;
# the needle starts through THE REAL prompt_client.py against its own FakeServer). Every tool the driver calls is a stub there
# (with_server.sh, guard.py, kcheck.sh, srv.sh, stopmon.sh, port_gap4.sh (it runs PG_MAY_START as the real one does),
# gap9_verdicts.py, patchtest.sh, nvidia-smi, port0211_rules.py's envcheck, confirm_client.py, prompt_client.py), steered by
# MOCK_*; the driver's mock mode skips the real preflight / file / engine checks, never kills a real process, never queries the
# GPU and writes no NOTES.md / alert / ntfy. The rules run for real: gatehelper_rules.py (armenv on the stubs' fake /proc
# readings, client, promptplan, window on a mock clock and state file, armlines on every start, decide), make_configs_helper.py
# (into the mock's folder, --no-sha, from the real configs/P028x.json - read only), switch_rules.py startline, port0211_rules.py
# lost / pcie, afetch_rules.py priority (on a mock state file). Fake engines are copies of sleep named ghelpmock-eng (never
# strata*), stopped by the test. Nothing outside scratch/mock is written. Exit 0 = every check passed.
set -u -o pipefail
WS=/home/USER/ai-speed-testing/strata-compare; GD=$WS/work/r26/gate-helper; M=$GD/scratch/mock
P=$WS/.venv/bin/python; PY="$P -I -B"
rm -rf $M; mkdir -p $M/bin $M/lib $M/kr $M/fr $M/ru $M/clients $M/logs $M/slogs $M/starter
# ---------------------------------------------------------------- the stubs
cat > $M/clients/prompt_client.py <<'EOF'
# mock prompt_client.py URL OUTDIR --short --label L --elog-base N: THE REAL work/r26/gate-helper/prompt_client.py's run()
# against its own FakeServer (its stats lines into $ELOG, as an engine would); MOCK_WRONG_AT=<tag> (wrong answers),
# MOCK_PRIO_AT=<tag> (the priority rule finds open weights during it)
import importlib.util, os, re, sys
from pathlib import Path
REAL = "/home/USER/ai-speed-testing/strata-compare/work/r26/gate-helper/prompt_client.py"
s = importlib.util.spec_from_file_location("prompt_client_mock", REAL); C = importlib.util.module_from_spec(s); s.loader.exec_module(C)
a = sys.argv[1:]
url, out = a[0], a[1]
base = int(a[a.index("--elog-base") + 1]) if "--elog-base" in a else 0
E = os.environ
tag = Path(out).name
fs = {"rate": 4400, "warm_ms": 40, "short_rate": 2500, "park_ms": 5, "ttft_add": 0.0, "wrong": E.get("MOCK_WRONG_AT") == tag}
if E.get("MOCK_PRIO_AT") == tag:
    (Path(__file__).resolve().parents[1] / "state.json").write_text('{"repos": {"unsloth/Qwen4-Flash-GGUF": {"kind": "Flash", '
        '"access": {"private": false, "gated": false}, "weights": {"Qwen4-Flash-Q4_K_M.gguf": 1}, "first_seen": "mock"}}, "polls": 9}')
elog = E["ELOG"]
sys.exit(C.run(url, out, None, "mock", elog, base, post=C.FakeServer(elog, **fs), wait_s=1, settle_s=0, short=True))
EOF
cat > $M/clients/confirm_client.py <<'EOF'
# mock confirm_client.py URL OUTDIR --plan PLAN --set main --label L --elog-base N: per engine run (6) the stats line in the real
# form (OUTDIR/engine.out and $ELOG), and into $ELOG the decode timing, the fetch admissions, the hit-rate line and (an arm with
# a helper: H / M, or MOCK_HELPER_LINE_Z=1) the CUDA1 line. Shares of the routed entries: main 75 %, CPU 7 %, helper H 13 % /
# M 8 % / Z 0 %, the rest PCIe. MOCK_DEC_<letter> (ms per window x), MOCK_ACC_<letter> (tokens per window x), MOCK_PRIO_AT=<tag>,
# MOCK_DEC_RC_AT=<tag> + MOCK_DEC_RC; a small pass-to-pass jitter
import json, os, re, sys
from pathlib import Path
a = sys.argv[1:]
out = Path(a[1]); out.mkdir(parents=True, exist_ok=True)
E = os.environ
tag = out.name
letter, k = tag[0], int(tag[1:])
f = float(E.get(f"MOCK_DEC_{letter}", "1.0")); acc = float(E.get(f"MOCK_ACC_{letter}", "1.0"))
tpw = (3.50, 3.52, 3.48, 3.51, 3.49, 3.51, 3.50, 3.52, 3.49, 3.51, 3.50, 3.48)[k - 1] * acc
hf = {"H": 0.13, "M": 0.08, "Z": 0.0}[letter]
if E.get("MOCK_PRIO_AT") == tag:
    (Path(__file__).resolve().parents[1] / "state.json").write_text('{"repos": {"unsloth/Qwen4-Flash-GGUF": {"kind": "Flash", '
        '"access": {"private": false, "gated": false}, "weights": {"Qwen4-Flash-Q4_K_M.gguf": 1}, "first_seen": "mock"}}, "polls": 9}')
lines, el = [], []
for r in range(6):
    w = 400 + 7 * r
    gen = round(tpw * w)
    msw = (10.38 + 3.03 * gen / w) * f * (1.0 + 0.0005 * (k - 6))
    width = 4.3745 + 0.832 * (gen / w - 3.5118)
    dr = round((width - 1) * w)
    T = 3.5
    R = round(w * T) * 480
    h, c, hp = round(R * 0.75), round(R * 0.07), round(R * hf)
    off = R - h - c
    pd = (off - hp) / (w * 48) / 1.3
    st = (f"strata serve: prompt 137 tokens = 0 reused + 137 read in 500 ms (274.0 tok/s), {gen} generated in "
          f"{round(msw * w)} ms (160.0 tok/s), drafts accepted {gen - w} of {dr}, 1 checkpoints, {w} windows, {dr / w:.2f} drafts per window")
    lines.append(st)
    el += [f"strata decode timing: {w} windows, avg T {T:.2f}, {gen / w:.2f} tokens/window, {msw:.2f} ms/window = adapt wait 0.00 + verify "
           "14.87 (GPU-reach wait 8.07 + per-layer host 5.95 [plan 0.64 actq 0.00 jobs 0.05 CPU 5.24] + stage 0.02) + commit/emit 0.01 + "
           f"draft 1.76 + adapt join 0.00 + other 0.00; per layer-window: CPU experts 2.54 (2.63 entries), VRAM hits 26.89, PCIe {pd:.2f}; 1.1 swaps/window",
           st, "strata serve: fetch: 120 admissions in 2463 windows (0.05 per window)",
           f"strata serve: decode expert cache hit rate: {100 * h / (h + c):.1f}% ({h} hits / {h + c} lookups); {off} more read by "
           f"the GPU over PCIe or from another GPU ({100 * off / R:.1f}% of all {R} routed)"]
    if letter != "Z" or E.get("MOCK_HELPER_LINE_Z") == "1":
        el.append(f"strata serve: CUDA1: {hp} expert entries, 92 active layer launches, 7.2 MiB returned (32.4 MiB with full rows) in this "
                  "request; host 3 ms staging+launching, 1 ms waiting for it in this request")
(out / "engine.out").write_text("\n".join(lines) + "\n")
with open(E["ELOG"], "a") as fh:
    fh.write("\n".join(el) + "\n")
names = ("think-s1", "code-s1", "W3-s1", "R1-s1", "R4-s1", "R4-s2")
recs = [{"name": n, "finish": "stop", "completion_tokens": 512, "error": None, "ids": [1, 2, 3], "continuation": n in ("think-s1", "R1-s1"),
         "eng_runs_seen": 1, "eng_off": [100 * j, 100 * j + 90]} for j, n in enumerate(names)]
(out / "rec.jsonl").write_text("".join(json.dumps(r) + "\n" for r in recs))
print("done: 6 of 6 requests (main) (mock)")
sys.exit(int(E.get("MOCK_DEC_RC", "0")) if E.get("MOCK_DEC_RC_AT") == tag else 0)
EOF
cat > $M/lib/with_server.sh <<'EOF'
#!/bin/bash
# mock with_server.sh LABEL CFG -- CMD: the engine's start lines into the config's log (the 5080, the main cache, the VRAM free
# line, the fetch=2 line, and the CUDA1 lines with the config's --expert-cache-device1), the fake /proc env (with the engine's
# argv), the server log, then CMD with $ELOG / $SLOG
M=$(dirname $(dirname $(readlink -f $0))); P=/home/USER/ai-speed-testing/strata-compare/.venv/bin/python
L=$1 CFG=$2; shift 3
export ELOG=$($P -I -c "import json, sys; print(json.load(open(sys.argv[1]))['log'])" $CFG)
mkdir -p $(dirname $ELOG); touch $ELOG
export SLOG=$M/slogs/server_${L}_mock.log MOCK_LABEL=$L
env | grep '^PAID_SEARCH' | sort > $M/paid-env-$L.txt   # (what the test server would inherit)
echo "# mock server log $L ($CFG)" > $SLOG
echo "=== mock $L start ($CFG)"
[ -n "${MOCK_FAIL_AT:-}" ] && [[ $L == *"$MOCK_FAIL_AT" ]] && { echo "server exited (mock)"; exit 1; }
fake() { $M/engines/$1/ghelpmock-eng 600 > /dev/null 2>&1 < /dev/null & echo $! >> $M/fake.pids; echo $!; }   # a fake engine (never named strata*)
$P -I -B - "$CFG" "$L" <<'PYEOF'
import json, os, re, sys
from pathlib import Path
cfg_path, lab = sys.argv[1], sys.argv[2]
M = Path(os.environ["SLOG"]).parents[1]
cfg = json.loads(Path(cfg_path).read_text())
env = dict(cfg.get("env", {}))
tag = lab.rsplit("-", 1)[-1]
mm = re.match(r"s?([HMZ])\d+$", tag)
letter = mm.group(1) if mm else "?"
argv = [cfg["exe"], "--serve"] + [str(x) for x in cfg["args"]]
if os.environ.get("MOCK_BOTH_GPUS") == letter:     # (the arm's engine sees both cards: armenv and envcheck fail)
    env["CUDA_VISIBLE_DEVICES"] = "GPU-UUID-RTX5080,GPU-UUID-RTX4060TI"
if os.environ.get("MOCK_DEV1_ARGV") == letter:     # (the engine's command line names 3300 helper slots: armenv fails)
    argv += ["--expert-cache-device1", "3300"]
penv = dict(env)
if os.environ.get("MOCK_SERVER_FETCH") == letter:  # (the server's fetch key differs: armenv catches it)
    penv["STRATA_ADAPT_FETCH"] = "1"
(M / "engine-env.json").write_text(json.dumps({"procs": [{"pid": 4242, "env": env, "argv": argv, "sha12": os.environ.get("MOCK_P_SHA", "abcdefabcdef"),
    "parent_env": penv, "parent_argv": ["python", cfg["server"], "--engine", "strata", "--config", os.path.abspath(cfg_path)]}]}))
a = [str(x) for x in cfg["args"]]
dev1 = [a[i + 1] for i, x in enumerate(a[:-1]) if x == "--expert-cache-device1"]
slots = int(os.environ.get(f"MOCK_SLOTS_{letter}", "4467"))
with open(cfg["log"], "a") as f:
    if dev1:
        f.write("strata generate: CUDA1 context ready, 7.56 GiB free before expert arena registration\n")
    f.write("strata generate: GPU 0: NVIDIA GeForce RTX 5080, compute capability 12.0\n"
            f"strata generate: expert cache auto: 9.31 GiB free, 713 MiB reserved (+89 MiB for the draft head) -> {slots - 1030} slots\n"
            f"strata generate: expert cache {slots} slots, 8.52 GiB of VRAM; policy is\n")
    if dev1:
        f.write(f"strata generate: CUDA1: {dev1[0]} additional experts, {6.21 * int(dev1[0]) / 3300:.2f} GiB; results return through pinned host rows\n")
    if os.environ.get("MOCK_NOFETCH_AT") != tag:
        f.write("strata serve: STRATA_ADAPT_FETCH=2: the PCIe share takes each layer's most-routed misses (mock)\n")
    f.write("strata serve: 521 MiB of VRAM free with everything loaded\n")
PYEOF
echo "server ready (mock: guard pid 1, server pid 2) load_time_s 1.0"
echo "engine pid 4242 pinned/locked: mock"
[ -n "${MOCK_SLEEP_AT:-}" ] && [[ $L == *"$MOCK_SLEEP_AT" ]] && sleep ${MOCK_SLEEP_S:-4}
if [ -n "${MOCK_SWAP_AT:-}" ] && [[ $L == *"$MOCK_SWAP_AT" ]]; then   # an engine of the gap with VmSwap 2048 kB for 1.5 s
  fp=$(fake engine-r23afetch); echo 2048 > $M/vmswap.kB; sleep 1.5; rm -f $M/vmswap.kB; kill $fp 2> /dev/null; wait $fp 2> /dev/null
fi
if [ -n "${MOCK_MEMLOW_AT:-}" ] && [[ $L == *"$MOCK_MEMLOW_AT" ]]; then   # MemAvailable 9 GB for 1.5 s (several polls)
  echo 9 > $M/memav.GB; sleep 1.5; rm -f $M/memav.GB
fi
if [ -n "${MOCK_KERR_AT:-}" ] && [[ $L == *"$MOCK_KERR_AT" ]]; then   # a kernel error during the run: kwatch's marker, an engine to kill
  fake engine-r23afetch > $M/kerr-engine.pid; echo "Xid 79 (mock): GPU has fallen off the bus" > $M/kernel_error; sleep 1.5
fi
if [ -n "${MOCK_FOREIGN_AT:-}" ] && [[ $L == *"$MOCK_FOREIGN_AT" ]]; then   # a foreign compute process (a plain sleep) for 1.5 s
  sleep 30 > /dev/null 2>&1 < /dev/null & fsp=$!; echo $fsp > $M/foreign.on; sleep 1.5; kill $fsp 2> /dev/null; wait $fsp 2> /dev/null; rm -f $M/foreign.on
fi
bash -c "$*"
[ -n "${MOCK_LEFTOVER_AT:-}" ] && [[ $L == *"$MOCK_LEFTOVER_AT" ]] && touch $M/leftover
[ -n "${MOCK_FATAL_AT:-}" ] && [[ $L == *"$MOCK_FATAL_AT" ]] && echo "[strata] the engine had stopped (exit code 139); it starts again" >> $SLOG
[ -n "${MOCK_LOST_AT:-}" ] && [[ $L == *"$MOCK_LOST_AT" ]] && echo "[strata] a request ended without an answer and without a finish reason; it is answered as an error" >> $SLOG
echo "=== mock $L done"
EOF
printf '# mock guard.py LABEL -- CMD...: runs CMD\nimport subprocess, sys\na = sys.argv[1:]\nsys.exit(subprocess.call(a[a.index("--") + 1:]))\n' > $M/lib/guard.py
for x in srv.sh stopmon.sh; do printf '#!/bin/bash\necho "mock %s $*"\nexit 0\n' $x > $M/lib/$x; done
cat > $M/lib/kcheck.sh <<'EOF2'
#!/bin/bash
M=$(dirname $(dirname $(readlink -f $0)))
[ -e $M/kernel_error ] && { echo "mock KCHECK FAIL $1: kernel error seen"; exit 1; }
[ -n "${MOCK_KFAIL_AT:-}" ] && [[ "$1" == *"$MOCK_KFAIL_AT"* ]] && { echo "mock KCHECK FAIL $1"; exit 1; }
echo "mock kcheck ok $1"; exit 0
EOF2
printf '#!/bin/bash\nexit 0\n' > $M/lib/ntfy-note.py
printf '#!/bin/bash\nif [ -n "${MOCK_LOSSY:-}" ] && [ "$(basename "$CFG")" = "$MOCK_LOSSY" ]; then echo "lossless cfg: FAIL STRATA_ROUTE_TAIL_SKIP=1 (mock; CFG=$CFG)"; else echo "lossless cfg: PASS (tail skip 0, mock; CFG=$CFG TREE=$TREE ELOG=$ELOG); log clean"; fi\n' > $M/lib/patchtest.sh
cat > $M/kr/port_gap4.sh <<'EOF'
#!/bin/bash
# mock port_gap4.sh begin WHAT | end: PG_MAY_START right before the lock (its "no" = exit 75, no lock), a lock holder (sleep), the hold
M=$(dirname $(dirname $(readlink -f $0)))
case $1 in
  begin) echo "begin $2" >> $M/pg4.log
         if [ -n "${PG_MAY_START:-}" ]; then
           [ -n "${MOCK_BEGIN_NOW:-}" ] && export G2B_NOW="$MOCK_BEGIN_NOW" WORKWIN_NOW="$MOCK_BEGIN_NOW"
           bash -c "$PG_MAY_START" > /dev/null 2>&1 || { echo "mock port_gap4: PG_MAY_START said no - not opened"; exit 75; }
         fi
         echo "phase 4 gap: $2 (since mock)" > $M/hold
         sleep 600 > /dev/null 2>&1 < /dev/null & echo $! > $M/lockpid; echo "mock port_gap4: gap open";;
  end) echo "end" >> $M/pg4.log
       [ "${MOCK_END_FAIL:-0}" = 1 ] && { echo "mock port_gap4: the daily did not start"; exit 1; }
       kill $(cat $M/lockpid) 2> /dev/null; rm -f $M/lockpid $M/hold; echo "mock port_gap4: served build back";;
esac
EOF
printf 'import os\nprint("continuations: " + ("3 hits, 1 misses" if os.environ.get("MOCK_CONT_MISS") == "1" else "4 hits, 0 misses"))\n' > $M/kr/gap9_verdicts.py
cat > $M/ru/port0211_rules.py <<'EOF'
# mock port0211_rules.py envcheck EXE CFG --ngpu N ...: the config's env = the fake engine's (engine-env.json), N GPUs
import json, sys
from pathlib import Path
M = Path(__file__).resolve().parents[1]
a = sys.argv[1:]
def opt(k):
    return a[a.index(k) + 1] if k in a else None
cfg = json.loads(Path(a[2]).read_text())
env = json.loads((M / "engine-env.json").read_text())["procs"][0]["env"]
ng = len([x for x in env.get("CUDA_VISIBLE_DEVICES", "").split(",") if x])
ok = env == cfg.get("env", {}) and str(ng) == (opt("--ngpu") or "2")
print(f"engine pid 4242: mock, {ng} GPU(s) (want {opt('--ngpu')}); " + ("ENV CHECK OK" if ok else "ENV CHECK FAILED"))
if opt("--gates") and opt("--gate"):
    open(opt("--gates"), "a").write(f"{opt('--gate')} {'PASS' if ok else 'FAIL'} mock envcheck ({ng} GPU, want {opt('--ngpu')})\n")
sys.exit(0 if ok else 1)
EOF
cat > $M/bin/nvidia-smi <<'EOF'
#!/bin/bash
# mock nvidia-smi: --query-gpu=uuid,name,memory.used,...: both cards (the 4060 Ti nearly empty when the arm has no helper);
# --query-compute-apps: a foreign process while foreign.on exists; else nothing
M=$(dirname $(dirname $(readlink -f $0))); n=$(( $(cat $M/nvsmi.count 2> /dev/null || echo 0) + 1 )); echo $n > $M/nvsmi.count
case "$*" in
  *--query-gpu=uuid,name,memory.used*)
    u1=7200; grep -q '"CUDA_VISIBLE_DEVICES": "GPU-UUID-RTX5080"' $M/engine-env.json 2> /dev/null && u1=300
    echo "GPU-UUID-RTX5080, NVIDIA GeForce RTX 5080, 15800, 16303"
    echo "GPU-UUID-RTX4060TI, NVIDIA GeForce RTX 4060 Ti, $u1, 8188";;
  *--query-compute-apps*) [ -s $M/foreign.on ] && echo "$(cat $M/foreign.on), 2048";;
esac
exit 0
EOF
chmod +x $M/lib/*.sh $M/kr/*.sh $M/bin/nvidia-smi
mkdir -p $M/engines/engine-r23afetch; cp /bin/sleep $M/engines/engine-r23afetch/ghelpmock-eng
echo '{"plan": "confirm0213 (mock)", "main": ["think-s1", "code-s1", "W3-s1", "R1-s1", "R4-s1", "R4-s2"], "requests": []}' > $M/reqplan.json
{ cat $GD/prompt_client.py; echo "# edited (mock)"; } > $M/client-edited.py
CLEAR='{"repos": {"Qwen/Qwen4-Flash": {"kind": "Flash", "access": {"private": false, "gated": "manual"}, "weights": {"model-00001.safetensors": 1}}}, "polls": 3, "last_poll": "mock"}'
NEXTL=$($PY -c "import importlib.util as u; s = u.spec_from_file_location('r', '$GD/gatehelper_rules.py'); m = u.module_from_spec(s); s.loader.exec_module(m); print(m.NEXT_LINE)")

# ---------------------------------------------------------------- the driver scenarios
F=0; NCHK=0
chk() { NCHK=$((NCHK + 1)); if eval "$2"; then echo "  ok   $1"; else echo "  FAIL $1"; F=1; fi; }
O=$M/out
setup() {   # a clean mock state (the watch state CLEAR, no gap open, no hold, no hooks left)
  [ -s $M/lockpid ] && kill $(cat $M/lockpid) 2> /dev/null
  for fp in $(cat $M/fake.pids 2> /dev/null); do kill $fp 2> /dev/null; done
  rm -f $M/pg4.log $M/lockpid $M/hold $M/engine-env.json $M/leftover $M/nvsmi.count $M/wdg.log $M/gatehelper-priority-done $M/driver.pid
  rm -f $M/fake.pids $M/*-engine.pid $M/kernel_error $M/vmswap.kB $M/memav.GB $M/paid-env-*.txt $M/vmstat $M/swapused.MB $M/foreign.on
  rm -rf $M/logs $M/slogs $M/rb-cache $O; mkdir -p $M/logs $M/slogs
  echo "$CLEAR" > $M/state.json; echo '[]' > $M/ww.json
}
run() {   # run NAME [VAR=VALUE ...]: the driver in mock mode -> $M/NAME.out, rc in RC
  local n=$1; shift 1
  env "$@" timeout 900 bash $GD/gap-gatehelper.sh --mock > $M/$n.out 2>&1; RC=$?
  rm -rf $M/out-$n; cp -r $O $M/out-$n 2> /dev/null
  echo "--- scenario $n: driver rc $RC"
}
bgrun() {   # bgrun NAME WAITFILE PATTERN [VAR=VALUE ...]: the driver in the background; TERM once PATTERN shows in WAITFILE
  local n=$1 wf=$2 pat=$3 i; shift 3
  env "$@" bash $GD/gap-gatehelper.sh --mock > $M/$n.out 2>&1 & local dp=$!
  for i in $(seq 900); do grep -qE "$pat" $wf 2> /dev/null && break; sleep 0.1; done
  grep -qE "$pat" $wf 2> /dev/null || { echo "  FAIL $n: /$pat/ never showed in 90 s (the TERM is sent anyway)"; F=1; }
  kill -TERM $dp; wait $dp; RC=$?
  rm -rf $M/out-$n; cp -r $O $M/out-$n 2> /dev/null
  echo "--- scenario $n: driver rc $RC (TERM sent once /$pat/ was in $(basename $wf))"
}
alive() { [ -s "$1" ] && kill -0 "$(cat $1)" 2> /dev/null; }
nbeg() { local n; n=$(grep -c '^begin' $M/pg4.log 2> /dev/null); echo ${n:-0}; }
nend() { local n; n=$(grep -c '^end' $M/pg4.log 2> /dev/null); echo ${n:-0}; }
line_of() { grep -n -- "$2" $1 | head -1 | cut -d: -f1; }
V() { head -1 $O/verdict.txt 2> /dev/null; }
VN() { sed -n ${1}p $O/verdict.txt 2> /dev/null; }
starts() { grep -oE 'server ghelp[0-9]+-[A-Za-z0-9]+ ' $O/summary.txt | sed -E 's/^server ghelp[0-9]+-//; s/ $//' | tr '\n' ','; }
DRV=$GD/gap-gatehelper.sh
PYF="$GD/gatehelper_rules.py $GD/make_configs_helper.py"

# U: a bad argument runs nothing - the check itself and its place (the first command); the shell rules
sed -n '1,/^case "\$#:/p' $DRV > $M/argcheck.sh; echo 'echo PAST-THE-CHECK' >> $M/argcheck.sh
chk "U bad arguments (v1, --bogus, --mock extra, --dry-run --mock): exit 2, nothing after the check; none and --mock pass it" "for a in 'v1' '--bogus' '--mock extra' '--dry-run --mock'; do bash $M/argcheck.sh \$a > $M/U.out 2>&1; [ \$? = 2 ] && ! grep -q PAST $M/U.out && grep -q 'nothing run' $M/U.out || exit 1; done; for a in '' '--mock'; do bash $M/argcheck.sh \$a 2>&1 | grep -q PAST || exit 1; done"
chk "U the check is the driver's first command (only set / exec / WS= before it)" "[ -z \"\$(sed -n '1,/^case \"\$#:/p' $DRV | grep -vE '^#|^\$|^set -u -o pipefail\$|^exec 8>&- 9>&-|^WS=|^case ')\" ]"
chk "U no cd command in the shell scripts (driver, starter), no os.chdir in the Python files, no /tmp path in any" "! grep -nE '(^[[:space:]]*|[;&|(][[:space:]]*)cd [\$/A-Za-z~]' $DRV $GD/gate-start.sh && ! grep -n 'os.chdir' $PYF && ! grep -nE '[ =\"]/tmp/' $DRV $PYF $GD/gate-start.sh"
chk "U every alert is a critical 'Strata gaps' notify-send; no pgrep -f / pkill in the driver or starter; every background child of the driver closes fd 8 / 9" "! grep -nE 'notify-send' $DRV $GD/gate-start.sh | grep -v -- '-a \"Strata gaps\" -u critical' | grep -v 'NOTIFY:-notify-send' && ! grep -nE 'pgrep -f|pkill' $DRV $GD/gate-start.sh && ! grep -nE '[^&]& *(WGP|KGP|RWP|JP|WDG)=' $DRV | grep -v '8>&- 9>&-' | grep -q ."
chk "U the base rules are 2D-v17's byte for byte; the client is 2B's reviewed client byte for byte" "cmp -s $GD/base_rules0217s2d.py $WS/work/r26/gate-0217s2d/gate0217s2d_rules.py && cmp -s $GD/prompt_client.py $WS/work/r25/gate-0216s2b/prompt_client.py"

setup; sleep 0 & wait $!; echo $! > $M/driver.pid   # (a stale pid file: a dead pid)
run A1 MOCK_SELFTEST=1 MOCK_DEC_Z=1.08
chk "A1 exit 0, result DONE, a stale pid file taken over and gone at the exit" "[ $RC = 0 ] && grep -q '^DONE (measurements only, nothing switched' $O/result.txt && [ ! -e $M/driver.pid ]"
chk "A1 verdict line 1: 'HELPER GATE: HH vs H WITHIN NOISE, H0 vs H SLOWER (decode, 4 v 4 ...'" "[[ \"\$(V)\" == 'HELPER GATE: HH vs H WITHIN NOISE, H0 vs H SLOWER (decode, 4 v 4 on the seeded six'* ]]"
chk "A1 line 2 DECODE: raw and adjusted at three slopes per arm, H0 about -7 % SLOWER at each slope; line 6 NOTHING SWITCHES" "[[ \"\$(VN 2)\" == 'DECODE (gate 2B'* ]] && [ \$(VN 2 | grep -oE '(H|HH|H0) raw [0-9.]+ tok/s, adjusted [0-9.]+ / [0-9.]+ / [0-9.]+' | wc -l) = 3 ] && VN 2 | grep -qE 'H0 raw .* vs H: -[67]\.[0-9]+ % \(noise [0-9.]+ %\) SLOWER, -[67]\.[0-9]+ % .* SLOWER, -[67]\.[0-9]+ % .* SLOWER' && [ \"\$(VN 6)\" = \"$NEXTL\" ]"
chk "A1 line 3 the split from the engine lines: H 75/13/5/7, HH 75/8/10/7, H0 75/0/18/7 (main / helper / PCIe / CPU), 24 requests each" "VN 3 | grep -q 'H main 75.00 % / helper 13.00 % / PCIe 5.00 % / CPU 7.00 % (24 requests)' && VN 3 | grep -q 'HH main 75.00 % / helper 8.00 % / PCIe 10.00 % / CPU 7.00 % (24 requests)' && VN 3 | grep -q 'H0 main 75.00 % / helper 0.00 % / PCIe 18.00 % / CPU 7.00 % (24 requests)'"
chk "A1 line 4 the main cache 4467 slots in each arm, helper 3300 / 1650 / none, nvidia-smi per card (the 4060 Ti 300 MiB under H0); line 5 needles 12/12 each, no flag" "VN 4 | grep -q 'H main 4467 slots (auto -> 3437, 8.52 GiB), helper 3300 (6.21 GiB)' && VN 4 | grep -q 'HH main 4467 slots (auto -> 3437, 8.52 GiB), helper 1650' && VN 4 | grep -q 'H0 main 4467 slots (auto -> 3437, 8.52 GiB), helper none, 5080 free after loading 521 MiB, nvidia-smi 4060ti used 300-300 MiB' && VN 5 | grep -q 'H 12/12, HH 12/12, H0 12/12 right; no flag'"
chk "A1 before begin: the window (70 min), the rules' selftest, CONFIG CHECK OK, CLIENT OK, the request plan, PROMPT PLAN OK, rules.txt, the window again (60 min)" "b=\$(line_of $O/summary.txt 'mock port_gap4: gap open'); for p in 'the working window: a 70-min run' 'gatehelper selftest:' 'CONFIG CHECK OK: H = ' 'CLIENT OK' 'gate reqplan PASS' 'PROMPT PLAN OK' 'rules frozen into' 'the working window: a 60-min run'; do l=\$(line_of $O/summary.txt \"\$p\"); [ -n \"\$l\" ] && [ \$l -lt \$b ] || { echo \"    (\$p: line \$l, begin \$b)\"; exit 1; }; done"
chk "A1 port_gap4 begin once, end once; the gap closed; the order H1 M2 Z3 Z4 M5 H6 H7 M8 Z9 Z10 M11 H12, then sH1 sM1 sZ1" "[ \$(nbeg) = 1 ] && [ \$(nend) = 1 ] && [ ! -e $M/lockpid ] && [ \"\$(starts)\" = 'H1,M2,Z3,Z4,M5,H6,H7,M8,Z9,Z10,M11,H12,sH1,sM1,sZ1,' ]"
chk "A1 every start's env (--ngpu 2 / 1), armenv and fetch line PASS: 15 starts = 45 gates; H0's envcheck asked for 1 GPU; no void / foreign / fatal / rc / swap / mem / timeout" "[ \$(grep -cE '^(env|fenv|line)_s?[HMZ][0-9]+ PASS' $O/gates.txt) = 45 ] && grep -q '^env_Z3 PASS mock envcheck (1 GPU, want 1)' $O/gates.txt && grep -q '^env_H1 PASS mock envcheck (2 GPU, want 2)' $O/gates.txt && ! grep -qE '^(void|foreign|fatal|rc|swap|mem|timeout)_' $O/gates.txt"
chk "A1 after the gap: 15 sl_ PASS, lossless_H / _HH / _H0 PASS (TREE strata-r22p028x), lost_answers PASS, cont_ / admits_ INFO per arm" "[ \$(grep -cE '^sl_s?[HMZ][0-9]+ PASS' $O/gates.txt) = 15 ] && for k in lossless_H lossless_HH lossless_H0 lost_answers; do grep -q \"^\$k PASS\" $O/gates.txt || exit 1; done && grep -q 'TREE=strata-r22p028x' $O/lossless-H0.txt && grep -q '^cont_H0 INFO continuations (H0): 4 hits, 0 misses' $O/gates.txt && grep -q '^admits_HH INFO fetch admissions over HH.s counted decode starts: 2880 admissions in 59112 windows' $O/gates.txt"
chk "A1 the VRAM reading of every start (englog/TAG.vram.csv, both cards) and its lines json; every test server got PAID_SEARCH_KIND=test and no run id (15); nothing to NOTES / ntfy / alert" "[ \$(ls $O/englog/*.vram.csv | wc -l) = 15 ] && [ \$(ls $O/englog/*.lines.json | wc -l) = 15 ] && grep -q 'RTX 4060 Ti, 300, 8188' $O/englog/Z3.vram.csv && grep -q 'RTX 4060 Ti, 7200, 8188' $O/englog/H1.vram.csv && [ \$(ls $M/paid-env-ghelp*.txt | wc -l) = 15 ] && for f in $M/paid-env-ghelp*.txt; do [ \"\$(cat \$f)\" = 'PAID_SEARCH_KIND=test' ] || exit 1; done && grep -q 'would add to NOTES.md' $O/summary.txt && grep -q 'would send the ntfy note' $O/summary.txt"
chk "A1 the arms' configs: H with 3300, HH 1650, H0 none and the 5080 alone (read from the args / env), the decision json's words" "$PY -c \"import json, sys; a = lambda n: json.load(open('$O/configs/' + n + '.json')); dv = lambda c: [c['args'][i + 1] for i, x in enumerate(c['args']) if x == '--expert-cache-device1']; d = json.load(open('$O/decision.json')); sys.exit(0 if dv(a('H')) == ['3300'] and dv(a('HH')) == ['1650'] and dv(a('H0')) == [] and a('H0')['env']['CUDA_VISIBLE_DEVICES'] == 'GPU-UUID-RTX5080' and d['words'] == {'HH': 'WITHIN NOISE', 'H0': 'SLOWER'} and d['verdict'] == 'DONE' else 1)\""

setup; run F1 MOCK_DEC_M=0.97 MOCK_DEC_Z=1.0
chk "F1 HH 3 % faster per window, H0 level: 'HH vs H FASTER, H0 vs H WITHIN NOISE'" "[ $RC = 0 ] && [[ \"\$(V)\" == 'HELPER GATE: HH vs H FASTER, H0 vs H WITHIN NOISE'* ]]"
setup; run AC MOCK_ACC_Z=1.07
chk "AC H0's acceptance +7 %: the acceptance guard -> H0 vs H NOT DECIDED" "[[ \"\$(V)\" == 'HELPER GATE: HH vs H WITHIN NOISE, H0 vs H NOT DECIDED'* ]] && grep -q 'acceptance guard tripped' $O/decision.txt"
setup; run SL MOCK_SLOTS_Z=4980 MOCK_DEC_Z=1.05
chk "SL H0's main cache resolved to 4980 slots: a FLAG naming the slots; the decode verdict stays" "[[ \"\$(V)\" == 'HELPER GATE: HH vs H WITHIN NOISE, H0 vs H SLOWER'* ]] && VN 5 | grep -q 'H0 4980 slots' && VN 5 | grep -q 'differs across the arms'"
setup; run HZ MOCK_HELPER_LINE_Z=1
chk "HZ a CUDA1 line in H0's request lines: FAIL (the hit split's lines: a CUDA1 line on a no-helper start)" "[[ \"\$(V)\" == 'HELPER GATE FAIL ('*'a CUDA1 line on a no-helper start'* ]]"
setup; run BG MOCK_BOTH_GPUS=Z
chk "BG H0's engine sees both cards: envcheck --ngpu 1 FAILS on its 5 starts (the chain stops there, no armenv) -> FAIL (named env_Z3 first)" "[[ \"\$(V)\" == 'HELPER GATE FAIL (env_Z3 FAIL'* ]] && [ \$(grep -cE '^env_s?Z[0-9]+ FAIL .*2 GPU, want 1' $O/gates.txt) = 5 ] && ! grep -qE '^fenv_s?Z' $O/gates.txt"
setup; run DA MOCK_DEV1_ARGV=Z
chk "DA H0's engine command line names --expert-cache-device1 3300: fenv_ FAIL -> FAIL" "[[ \"\$(V)\" == 'HELPER GATE FAIL ('*fenv_Z* ]] && grep -q \"^fenv_Z3 FAIL .*--expert-cache-device1 \['3300'\] (want absent for H0)\" $O/gates.txt"
setup; run SV MOCK_SERVER_FETCH=M
chk "SV the server's fetch key differs on HH's starts: armenv catches it -> FAIL (fenv_M...)" "[[ \"\$(V)\" == 'HELPER GATE FAIL ('*fenv_M* ]] && grep -q '^fenv_M2 FAIL .*server STRATA_ADAPT_FETCH=1 (want 2)' $O/gates.txt"
setup; run NF MOCK_NOFETCH_AT=H6
chk "NF H6's engine without the fetch=2 start line: line_H6 FAIL -> FAIL" "[[ \"\$(V)\" == 'HELPER GATE FAIL ('*line_H6* ]]"
setup; run LS MOCK_LOSSY=H0.json
chk "LS H0's config not lossless: FAIL (lossless_H0); lossless_H PASS" "[[ \"\$(V)\" == 'HELPER GATE FAIL (lossless_H0'* ]] && grep -q '^lossless_H PASS' $O/gates.txt"
setup; run F3 MOCK_FATAL_AT=-H1 MOCK_LOST_AT=-Z4
chk "F3 an engine restart on H1 and #3961's lost-answer line on Z4: FAIL naming fatal_H1 and lost_answers" "[[ \"\$(V)\" == 'HELPER GATE FAIL ('* ]] && [[ \"\$(V)\" == *lost_answers* ]] && [[ \"\$(V)\" == *fatal_H1* ]]"
setup; run V1 MOCK_SWAP_AT=-Z3 MOCK_MEMLOW_AT=-Z9 MOCK_FOREIGN_AT=-M5
chk "V1 VmSwap during Z3, MemAvailable 9 GB during Z9, a foreign GPU process during M5: swap_ / mem_ / foreign_ FAIL, left out -> H0 vs H NOT DECIDED (2 counted), HH vs H NOT DECIDED (3)" "grep -q '^swap_Z3 FAIL VmSwap > 0 during Z3: peak 2048 kB' $O/gates.txt && grep -q '^mem_Z9 FAIL' $O/gates.txt && grep -q '^foreign_M5 FAIL' $O/gates.txt && [[ \"\$(V)\" == 'HELPER GATE: HH vs H NOT DECIDED, H0 vs H NOT DECIDED'* ]] && VN 5 | grep -q 'Z3 left out (swap_Z3)'"
setup; run NT MOCK_LIMIT_S=6 MOCK_SLEEP_AT=-M8 MOCK_SLEEP_S=20 MOCK_FAIL_AT=-H7
chk "NT M8 past its limit (6 s here) and H7's server never served: timeout_M8 / rc_H7 FAIL, no line_H7, both comparisons NOT DECIDED (3 a side), exit 0" "[ $RC = 0 ] && grep -q '^timeout_M8 FAIL .*ran past its limit of 6 s' $O/gates.txt && grep -q '^rc_H7 FAIL' $O/gates.txt && ! grep -q '^line_H7' $O/gates.txt && [[ \"\$(V)\" == 'HELPER GATE: HH vs H NOT DECIDED, H0 vs H NOT DECIDED'* ]]"
setup; run WR MOCK_WRONG_AT=sZ1
chk "WR H0's needle start answers wrong: NEEDLES names it and a FLAG; the decode verdict unchanged" "VN 5 | grep -qE 'H0 [0-9]+/12' && ! VN 5 | grep -q 'H0 12/12' && VN 5 | grep -q 'needles: an arm answered more checks wrong than H' && [[ \"\$(V)\" == 'HELPER GATE: HH vs H WITHIN NOISE'* ]]"
setup; run DL GHELP_MAX_MIN=0
chk "DL a 0-min deadline: the gap opens and closes, every step skipped -> NOT DECIDED, end once" "[ $RC = 0 ] && [ \$(nbeg) = 1 ] && [ \$(nend) = 1 ] && [[ \"\$(V)\" == 'HELPER GATE NOT DECIDED ('* ]] && ! grep -q 'server ghelp' $O/summary.txt && grep -q 'skipped decode H1' $O/summary.txt"
setup; run WD MOCK_WDG_S=2 MOCK_SLEEP_AT=-H1 MOCK_SLEEP_S=4
chk "WD the watchdog: still open past its (mock) time -> its one line; the gap still ends normally" "grep -q 'mock watchdog: the gap is still open past its deadline' $M/wdg.log && [ $RC = 0 ] && [ \$(nend) = 1 ]"

# ---- the refusals
setup; run CL MOCK_CLIENT_FILE=$M/client-edited.py
chk "CL the prompt client is not 2B's reviewed client: a hard refusal (exit 6), no begin" "[ $RC = 6 ] && [ \$(nbeg) = 0 ] && grep -q 'not gate 2B.s reviewed client' $O/result.txt"
setup; run PS MOCK_P_SHA=111111111111
chk "PS another binary than the daily's (111111111111 vs abcdefabcdef in the mock): a hard refusal, no begin" "[ $RC = 6 ] && [ \$(nbeg) = 0 ] && grep -q 'not the daily.s abcdefabcdef' $O/result.txt"
setup; run PM MOCK_P_MISSING=1
chk "PM the engine missing: exit 6, no begin" "[ $RC = 6 ] && [ \$(nbeg) = 0 ] && grep -q 'engine-r23afetch/strata is missing' $O/result.txt"
setup; run WW MOCK_NOW="2026-11-18 16:51"
chk "WW Wed 16:51 (the 70-min run would end at 18:01, past 18:00: start by 16:50): busy (exit 1), no begin" "[ $RC = 1 ] && [ \$(nbeg) = 0 ] && grep -q 'outside the working window' $O/result.txt"
setup; run WK MOCK_NOW="2026-11-18 16:50"
chk "WK Wed 16:50 fits (ends 18:00): the gap runs" "[ $RC = 0 ] && [ \$(nbeg) = 1 ]"
setup; run WE MOCK_NOW="2026-11-21 10:00"
chk "WE Saturday: busy, no begin" "[ $RC = 1 ] && [ \$(nbeg) = 0 ] && grep -q 'not inside 07:00-18:00 of a weekday' $O/result.txt"
setup; run WB MOCK_BEGIN_NOW="2026-11-18 17:01"
chk "WB the window closed while begin waited (PG_MAY_START said no at 17:01 + 60): busy, no lock, the hold lifted, 8080 untouched" "[ $RC = 1 ] && [ \$(nbeg) = 1 ] && [ \$(nend) = 0 ] && [ ! -e $M/lockpid ] && [ ! -e $M/hold ] && grep -q 'it closed while port_gap4.sh begin waited' $O/result.txt"
setup; run K MOCK_BUILD_ACTIVE=1
chk "K a build unit active: exit 1 (busy), no begin" "[ $RC = 1 ] && [ \$(nbeg) = 0 ] && grep -q 'a build unit .* is still active' $O/result.txt"
setup; run GU MOCK_GATE_UNIT=gate0217s2d-v3.service
chk "GU another gate's unit active (gate0217s2d-v3): exit 1 (busy), no begin" "[ $RC = 1 ] && [ \$(nbeg) = 0 ] && grep -q \"another gate's unit is active (gate0217s2d-v3.service)\" $O/result.txt"
setup; sleep 600 > /dev/null 2>&1 < /dev/null & SP=$!; echo $SP > $M/lockpid; run J; kill $SP 2> /dev/null; rm -f $M/lockpid
chk "J another gap holds the lock: exit 1 (busy), no begin" "[ $RC = 1 ] && [ \$(nbeg) = 0 ] && grep -q 'another gap holds the test lock' $O/result.txt"
setup; echo "phase 4 gap: another gap's work (since now)" > $M/hold; run HF
chk "HF the research queue held by someone else: busy, no begin" "[ $RC = 1 ] && [ \$(nbeg) = 0 ] && grep -q 'research queue is held by someone else' $O/result.txt"
setup; mkdir -p $O; echo keep > $O/marker; bash -c 'exec -a gap-gatehelper-fake sleep 600' > /dev/null 2>&1 < /dev/null & FP=$!; sleep 0.3; echo $FP > $M/driver.pid
run I; kill $FP 2> /dev/null
chk "I a second instance exits 9 and touches nothing" "[ $RC = 9 ] && [ -s $M/out-I/marker ] && [ \"\$(cat $M/driver.pid)\" = $FP ] && [ \$(nbeg) = 0 ] && grep -q 'another gap-gatehelper.sh (pid $FP) is running' $M/I.out"
rm -f $M/driver.pid
FIND='{"repos": {"unsloth/Qwen4-Flash-GGUF": {"kind": "Flash", "access": {"private": false, "gated": false}, "weights": {"a.gguf": 1}}}}'
setup; echo "$FIND" > $M/state.json; run H
chk "H the priority hold before the gap: exit 8, no begin" "[ $RC = 8 ] && [ \$(nbeg) = 0 ] && grep -q '^HELD by the priority rule' $O/result.txt"
setup; run HP MOCK_PRIO_AT=Z3
chk "HP the priority rule finds open weights during Z3: no later start, the gap ends cleanly, exit 8, NOT DECIDED (stopped)" "[ $RC = 8 ] && ! grep -q 'server ghelp[0-9]*-Z4 ' $O/summary.txt && [ \$(nend) = 1 ] && grep -q '^STOPPED by the priority rule' $O/result.txt && [[ \"\$(V)\" == 'HELPER GATE NOT DECIDED ('*priority* ]]"
setup; run KE MOCK_KERR_AT=-Z3
chk "KE a kernel error during Z3: the engine killed at once, exit 3, no later start, the daily back, the marker kept, NOT DECIDED (stopped)" "[ $RC = 3 ] && ! alive $M/kerr-engine.pid && [ -e $M/out-KE/kerr.seen ] && ! grep -q 'server ghelp[0-9]*-Z4 ' $O/summary.txt && [ \$(nend) = 1 ] && [ -e $M/kernel_error ] && grep -q '^KERNEL ERROR during the gap - stopped at once' $O/result.txt && [[ \"\$(V)\" == 'HELPER GATE NOT DECIDED ('*kernel-error* ]]"
setup; run KA MOCK_KFAIL_AT=ghelp-after
chk "KA the kernel check after the daily came back fails: end once, the CPU checks and decide ran, exit 3" "[ $RC = 3 ] && [ \$(nend) = 1 ] && grep -q '^KERNEL ERROR after the gap' $O/result.txt && [ -s $O/verdict.txt ]"
setup; run N MOCK_ENGINES_LEFT=1
chk "N engines left after 8080 stopped: exit 5, the gap closed, nothing measured" "[ $RC = 5 ] && [ \$(nbeg) = 1 ] && [ \$(nend) = 1 ] && grep -q '^not run: engines still running after 8080 stopped' $O/result.txt && ! grep -q 'server ghelp' $O/summary.txt"
setup; run K2 MOCK_END_FAIL=1
chk "K2 port_gap4.sh end fails: exit 4, an alert, the decision written" "[ $RC = 4 ] && grep -q '^port_gap4.sh end FAILED' $O/result.txt && [ -s $O/decision.txt ] && grep -q 'would alert: r26 helper gate: 8080 not back' $O/summary.txt"
setup; bgrun T $O/summary.txt 'server ghelp[0-9]+-H1 ' MOCK_SLEEP_AT=-H1 MOCK_SLEEP_S=4
chk "T a signal during a server run: exit 7, INTERRUPTED, the gap may still be open, no end, 8080's state named" "[ $RC = 7 ] && grep -q '^INTERRUPTED: the gap may still be open (tmp/port-gap.lockpid): close it with work/r22/port_gap4.sh end; 8080 is' $O/result.txt && [ \$(nend) = 0 ]"
setup

# ---------------------------------------------------------------- the starter against a stub driver
ST=$M/starter
cat > $ST/drv.sh <<'EOF'
#!/bin/bash
# stub driver: MODE busy1 (busy once, then done), hold, busy, noresult, engines, other; records its arguments
ST=__ST__
n=$(( $(cat $ST/count 2> /dev/null || echo 0) + 1 )); echo $n > $ST/count; echo "args:$*" > $ST/args
case $(cat $ST/mode) in
  busy1) if [ $n = 1 ]; then echo "not started (busy): mock" > $ST/result.txt; exit 1; fi; echo "DONE mock" > $ST/result.txt; exit 0;;
  hold) echo "HELD by the priority rule (mock)" > $ST/result.txt; exit 8;;
  busy) echo "not started (busy): mock" > $ST/result.txt; exit 1;;
  noresult) exit 1;;
  engines) echo "not run: engines still running after 8080 stopped (mock)" > $ST/result.txt; exit 5;;
  other) exit 9;;
esac
EOF
sed -i "s|__ST__|$ST|" $ST/drv.sh
printf '#!/bin/bash\necho "$*" >> %s/notify.log\n' $ST > $ST/notify.sh; chmod +x $ST/drv.sh $ST/notify.sh
printf '#!/bin/bash\n[ -e %s/gate.on ] && echo "gate0217s2d-v3.service loaded active running v0.2.17 gate 2D-v17-3"\necho "gatehelper.service loaded active running r26 helper gate"\nexit 0\n' $ST $ST > $ST/units.sh; chmod +x $ST/units.sh
sha() { sha256sum "$1" | cut -c1-12; }
srun() {   # srun NAME MODE [VAR=VALUE ...] [-- ARGS]: the starter with its test overrides -> rc in RC
  local n=$1 mode=$2; shift 2
  rm -f $ST/count $ST/args $ST/result.txt $ST/notify.log $ST/starter.log; echo $mode > $ST/mode; rm -rf $ST/copies
  env GTS_DRIVER=$ST/drv.sh GTS_READY=$ST/drv.ready GTS_BUILD_UNITS="ghelp-mock-no-such-unit ghelp-mock-no-such-unit2" GTS_LOCKPID=$M/lockpid \
      GTS_GATE_UNITS_CMD=$ST/units.sh GTS_NOW_HM=${NOW_HM:-1000} GTS_NOW_DOW=${NOW_DOW:-3} \
      GTS_LOG=$ST/starter.log GTS_COPIES=$ST/copies GTS_RESULT=$ST/result.txt GTS_POLL_S=1 GTS_RETRY_S=1 GTS_SETTLE_S=0 GTS_NOTIFY=$ST/notify.sh \
      "$@" timeout 120 bash $GD/gate-start.sh ${SARGS:-} > $ST/$n.out 2>&1; RC=$?
  cp $ST/starter.log $ST/$n.log 2> /dev/null
  echo "--- starter $n: rc $RC"
}
ready() { echo "reviewed by mock: part ${1:-helper}; sha256 $(sha $ST/drv.sh), rules $(sha $GD/gatehelper_rules.py), mkcfg $(sha $GD/make_configs_helper.py), client $(sha $GD/prompt_client.py), base $(sha $GD/base_rules0217s2d.py), daily $(sha $WS/configs/P028x.json), switch $(sha $WS/work/r23/switch-gap/switch_rules.py), ru $(sha $WS/work/r23/port0211_rules.py), g17 $(sha $WS/work/r22/g17_rules.py), sq $(sha $WS/work/r23/sampled-qwen/sq.py), r24 $(sha $WS/work/r24/gaps/r24_rules.py), br $(sha $WS/work/r23/basalt_rules.py), cr $(sha $WS/work/r23/confirm-0213/confirm0213_rules.py), dclient $(sha $WS/work/r23/confirm-0213/confirm_client.py), s1plan $(sha $WS/results/r25/gate-0216s1/coldplan.json), starter $(sha $GD/gate-start.sh)" > $ST/drv.ready; }
setup; rm -f $ST/drv.ready; srun S0 busy1
chk "S0 no .ready -> exit 6, an alert, no try" "[ $RC = 6 ] && grep -q 'r26 helper gate not started' $ST/notify.log && [ ! -e $ST/count ]"
setup; ready; SARGS=v1 srun SA busy1
chk "SA an argument (v1) -> exit 2, nothing started" "[ $RC = 2 ] && [ ! -e $ST/count ] && grep -q 'nothing started' $ST/SA.out"
setup; ready v1; srun SP busy1
chk "SP a .ready for 'part v1' -> exit 6, no try" "[ $RC = 6 ] && [ ! -e $ST/count ]"
for key in client base daily rules mkcfg cr dclient starter; do
  setup; ready; sed -i "s/, $key [0-9a-f]*//" $ST/drv.ready; srun S1$key busy1
  chk "S1$key a .ready without the $key sha -> exit 6, no try" "[ $RC = 6 ] && [ ! -e $ST/count ]"
done
setup; ready; sleep 600 > /dev/null 2>&1 < /dev/null & SP=$!; echo $SP > $M/lockpid; ( sleep 3; kill $SP; rm -f $M/lockpid ) & srun S2 busy1
chk "S2 waited for the open gap to close, busy once, then done: 2 tries, exit 0, the driver given no argument" "[ $RC = 0 ] && [ \$(cat $ST/count) = 2 ] && grep -q 'a gap open: yes' $ST/S2.log && [ \$(ls $ST/copies | wc -l) = 2 ] && [ \"\$(cat $ST/args)\" = 'args:' ] && ls $ST/copies | grep -q '^gap-gatehelper-'"
setup; ready; touch $ST/gate.on; ( sleep 3; rm -f $ST/gate.on ) & srun SG busy1
chk "SG waited while another gate's unit (gate0217s2d-v3) was active - its own gatehelper.service not counted -, then ran" "[ $RC = 0 ] && grep -q \"another gate's unit: gate0217s2d-v3.service\" $ST/SG.log && ! grep -q \"another gate's unit: gatehelper\" $ST/SG.log && [ \$(cat $ST/count) = 2 ]"
setup; ready; NOW_HM=1651 srun SL busy1
chk "SL started at 16:51 (past the latest start): exit 1, an alert 'start it again on the next weekday morning', no try" "[ $RC = 1 ] && [ ! -e $ST/count ] && grep -q 'past the latest start' $ST/notify.log"
setup; ready; NOW_DOW=6 srun SW busy1
chk "SW a Saturday: exit 1, the latest-start alert, no try" "[ $RC = 1 ] && [ ! -e $ST/count ] && grep -q 'past the latest start' $ST/notify.log"
setup; ready; srun S3 hold
chk "S3 the priority hold is final: 1 try, exit 8" "[ $RC = 8 ] && [ \$(cat $ST/count) = 1 ] && grep -q 'priority rule (final' $ST/S3.log"
setup; ready; srun S4 busy GTS_RETRY_FOR_S=4
chk "S4 busy past the retry window: exit 1, an alert, more than 1 try" "[ $RC = 1 ] && [ \$(cat $ST/count) -ge 2 ] && grep -q 'stayed busy' $ST/notify.log"
setup; ready; srun S5 noresult
chk "S5 the driver ended without a result line: exit 3, an alert, no retry" "[ $RC = 3 ] && [ \$(cat $ST/count) = 1 ] && grep -q 'without a result' $ST/notify.log"
setup; ready; srun S7 engines
chk "S7 engines left after 8080 stopped (exit 5): an alert, no retry" "[ $RC = 5 ] && [ \$(cat $ST/count) = 1 ] && grep -q 'r26 helper gate not run' $ST/notify.log"
setup; ready; srun S8 other
chk "S8 another driver instance (exit 9): an alert, no retry" "[ $RC = 9 ] && [ \$(cat $ST/count) = 1 ] && grep -q 'another helper-gate driver' $ST/notify.log"
setup; ready; srun S9 busy1 GTS_TEST_CORRUPT_SNAPSHOT=1
chk "S9 a snapshot that is not the reviewed file: exit 6, no try" "[ $RC = 6 ] && [ ! -e $ST/count ] && grep -q 'snapshot is not the reviewed file' $ST/notify.log"
setup; ready; echo "edited" >> $ST/drv.sh; srun S6 busy1
chk "S6 a driver edited after its review -> exit 6, no try" "[ $RC = 6 ] && [ ! -e $ST/count ]"
setup

echo "--- A1 verdict.txt (cut)"; cut -c1-600 $M/out-A1/verdict.txt
echo "--- A1 decision.txt (lines 7-30, cut)"; sed -n '7,30p' $M/out-A1/decision.txt | cut -c1-300
echo "gap-mock-test: $NCHK checks, $([ $F = 0 ] && echo 'ALL CHECKS PASSED' || echo 'FAILED')"
exit $F
