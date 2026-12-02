#!/bin/bash
# gap-mock-test.sh - runs gap-gate0216s2a.sh --mock against stubs under work/r25/gate-0216s2a/scratch/mock, and the starter
# gate-start.sh against a stub driver, and checks their outputs (work/r25/gate-0216s1/gap-mock-test.sh's form, copied, then
# changed for gate 2A). Every tool the driver calls is a stub there (with_server.sh, exact7.sh, kcheck.sh, guard.py, srv.sh,
# stopmon.sh, port_gap4.sh (it runs PG_MAY_START as the real one does), pf_yardstick.py, kernel_rule2 / 3, patchtest.sh,
# nvidia-smi, ctest, pr_rules.py's ctestsplit / parity, basalt_fix_rules.py's envcli, port0211_rules.py's envcheck, the
# unit-test programs (prefill_fused_iq_test also in its --v2 form, per card), the sampled harness's envcheck / ids / score /
# envwatch / decide / selftests and sq_client.py); the driver's mock mode skips the real preflight / file / engine / tree
# checks, never kills a real process, never queries the GPU and writes no NOTES.md / alert / ntfy. The rules run for real:
# gate0216s2a_rules.py (armenv on the stubs' fake /proc readings with its dump, pins, fixtures, v2log, bytes, window on a mock
# clock and state file, startlines, e7outs, e7ref, cpuknown, sampled, decide), make_configs0216s2a.py (into the mock's
# folder, --no-sha, from the real s1 / s2 configs - read only), sq.py derive / rule and the render (CPU, the real spec and
# both real server trees, read only, writing into the mock's folder), switch_rules.py startline, port0211_rules.py e7gate /
# lost / pcie, afetch_rules.py priority (on a mock state file). Fake engines are copies of sleep named g2amock-eng (never
# strata*), stopped by the test. Nothing outside scratch/mock is written. Exit 0 = every check passed.
set -u -o pipefail
WS=/home/USER/ai-speed-testing/strata-compare; GD=$WS/work/r25/gate-0216s2a; M=$GD/scratch/mock
STAMP=$GD/scratch/mock-start.stamp; touch $STAMP
P=$WS/.venv/bin/python; PY="$P -I -B"
S2REAL=$WS/results/r25/port0216/r25-port0216-s2.json; V2LOG=$WS/results/r22/gap16/prefill_fused_v2_test.txt
rm -rf $M; mkdir -p $M/bin $M/lib $M/kr $M/fr $M/ru $M/sq $M/logs $M/slogs $M/prof $M/starter $M/y8 $M/s16e $M/tree/build-r25-tests
# ---------------------------------------------------------------- the stubs
cat > $M/bin/mockeng.py <<'EOF'
# mockeng.py (gap-mock-test.sh only): the stub sampled client's records and log lines
import json, os, sys
from pathlib import Path
M = Path(__file__).resolve().parents[1]
def append(p, text):
    if p:
        with open(p, "a") as f:
            f.write(text)
def prio_find():
    (M / "state.json").write_text(json.dumps({"repos": {"unsloth/Qwen4-Flash-GGUF": {"kind": "Flash", "access": {"private": False,
                                  "gated": False}, "weights": {"Qwen4-Flash-Q4_K_M.gguf": 1}, "first_seen": "mock"}}, "polls": 9,
                                  "last_poll": "mock"}))
cmd, a = sys.argv[1], sys.argv[2:]
slog, elog, lab = os.environ.get("SLOG"), os.environ.get("ELOG"), os.environ.get("MOCK_LABEL", "")
if os.environ.get("MOCK_PRIO_AT") and lab.endswith(os.environ["MOCK_PRIO_AT"]):
    prio_find()
if cmd == "sqclient":               # sqclient OUTDIR: the arm's samples (K 8 = 32, R2's K 4 = 16), its engine and server slices
    out = Path(a[0]); arm = out.name; n = 16 if arm == "R2" else 32
    out.mkdir(parents=True, exist_ok=True)
    (out / "sampled.jsonl").write_text("".join(json.dumps({"arm": arm, "prompt": ("math", "code", "conv", "prose")[i % 4], "round": i // 4,
                                       "seed": 7000000 + i, "finish": "length", "completion_tokens": 512}) + "\n" for i in range(n)))
    lines = "".join("strata serve: prompt 97 tokens = 0 reused + 97 read in 40 ms (2425.0 tok/s), 512 generated in 3100 ms (165.2 tok/s), "
                    "drafts accepted 380 of 520, 0 checkpoints, 170 windows, 3.06 drafts per window\n"
                    "strata serve: fetch: 40 admissions in 170 windows (0.24 per window)\n" for _ in range(n))
    append(elog, lines)
    base = int(os.environ.get("SQ_ELOG_BASE") or 0)
    (out / "engine.out").write_bytes(Path(elog).read_bytes()[base:] if elog and Path(elog).exists() else b"")
    append(slog, "".join("[strata] done: 512 tokens in 3 s (165.2 tok/s) (length, cancel=False)\n[strata] raw ids: [1, 2, 3]\n" for _ in range(n)))
    if os.environ.get("MOCK_LOST_AT") and lab.endswith(os.environ["MOCK_LOST_AT"]):
        append(slog, "[strata] a request ended without an answer and without a finish reason; it is answered as an error\n")
    (out / "server.out").write_text(Path(slog).read_text() if slog and Path(slog).exists() else "")
    print(f"done: {n} of {n} requests in 60 s; server.out / engine.out copied (mock)")
EOF
cat > $M/lib/with_server.sh <<'EOF'
#!/bin/bash
# mock with_server.sh LABEL CFG -- CMD: the engine's start lines into the config's log, the fake /proc env, the server log,
# then CMD with $ELOG / $SLOG
M=$(dirname $(dirname $(readlink -f $0))); P=/home/USER/ai-speed-testing/strata-compare/.venv/bin/python
L=$1 CFG=$2; shift 3
export ELOG=$($P -I -c "import json, sys; print(json.load(open(sys.argv[1]))['log'])" $CFG)
mkdir -p $(dirname $ELOG); touch $ELOG
export SLOG=$M/slogs/server_${L}_mock.log MOCK_LABEL=$L
env | grep '^PAID_SEARCH' | sort > $M/paid-env-$L.txt   # (what the test server would inherit)
echo "# mock server log $L ($CFG)" > $SLOG
echo "=== mock $L start ($CFG)"
[ -n "${MOCK_FAIL_AT:-}" ] && [[ $L == *"$MOCK_FAIL_AT" ]] && { echo "server exited (mock)"; exit 1; }
fake() { $M/engines/$1/g2amock-eng 600 > /dev/null 2>&1 < /dev/null & echo $! >> $M/fake.pids; echo $!; }   # a fake engine (never named strata*)
$P -I -B - "$CFG" "$L" <<'PYEOF'
import json, os, sys
from pathlib import Path
cfg_path, lab = sys.argv[1], sys.argv[2]
M = Path(os.environ["SLOG"]).parents[1]
cfg = json.loads(Path(cfg_path).read_text())
env = dict(cfg.get("env", {}))
port = "engine-r25p0216s2" in cfg["exe"]
if port and os.environ.get("MOCK_FORK_ON") == "1":   # (the fork on behind P2's config: the env checks and the start-line check fail)
    env["STRATA_GR_FORK"] = "1"
sha = "153ce47d3ef0" if "engine-r23afetch" in cfg["exe"] else os.environ.get("MOCK_P_SHA", "abcdefabcdef") if port else "?"
penv = dict(env, STRATA_GR_FORK="1") if port and os.environ.get("MOCK_FORK_SERVER") == "1" else dict(env)   # (the fork on in the server only)
(M / "engine-env.json").write_text(json.dumps({"procs": [{"pid": 4242, "env": env, "sha12": sha, "parent_env": penv,
    "parent_argv": ["python", cfg["server"], "--engine", "strata", "--config", os.path.abspath(cfg_path)]}]}))
with open(cfg["log"], "a") as f:
    f.write("strata verify: the doorbell writes the CPU pool's Q8_K rows (mock)\nstrata mtp: EXACT speculative sampling on (STRATA_SPEC_EXACT)\n"
            "strata: cumulative draft length ON (STRATA_DRAFT_CUM mock)\nstrata: the cost gate prices draft steps 1-7 (mock)\n")
    if env.get("STRATA_PREFILL_V2") == "1" and os.environ.get("MOCK_NO_V2LINE") != "1":
        f.write("strata: prompt experts: v2 kernels for IQ3_XXS gate/up (17 of 48 layers), IQ4_NL down (39 of 48 layers) (STRATA_PREFILL_V2=1, adapted from Basalt)\n")
    if env.get("STRATA_ADAPT_FETCH") == "2":
        f.write("strata serve: STRATA_ADAPT_FETCH=2: the PCIe share takes each layer's most-routed misses (mock)\n")
    if os.environ.get("MOCK_UNWANTED_AT") and lab.endswith(os.environ["MOCK_UNWANTED_AT"]):
        f.write("NVIDIA: --prefill auto may take chunks up to 32768 (mock: the 026 switch lost)\n")
PYEOF
echo "server ready (mock: guard pid 1, server pid 2) load_time_s 1.0"
echo "engine pid 4242 pinned/locked: mock"
[ -n "${MOCK_SLEEP_AT:-}" ] && [[ $L == *"$MOCK_SLEEP_AT" ]] && sleep ${MOCK_SLEEP_S:-4}
if [ -n "${MOCK_SWAP_AT:-}" ] && [[ $L == *"$MOCK_SWAP_AT" ]]; then   # an engine of the gap with VmSwap 2048 kB for 1.5 s
  fp=$(fake engine-r25p0216s2); echo 2048 > $M/vmswap.kB; sleep 1.5; rm -f $M/vmswap.kB; kill $fp 2> /dev/null; wait $fp 2> /dev/null
fi
if [ -n "${MOCK_MEMLOW_AT:-}" ] && [[ $L == *"$MOCK_MEMLOW_AT" ]]; then   # MemAvailable 9 GB for 1.5 s (several polls)
  echo 9 > $M/memav.GB; sleep 1.5; rm -f $M/memav.GB
fi
vm() { local i o; read i o <<< "$(awk '/^pswpin /{i=$2} /^pswpout /{o=$2} END{print i + 0, o + 0}' $M/vmstat 2> /dev/null)"; printf 'pswpin %d\npswpout %d\n' $(( ${i:-0} + $1 )) $(( ${o:-0} + $2 )) > $M/vmstat; }
if [ -n "${MOCK_SWAPIN_AT:-}" ] && [[ $L == *"$MOCK_SWAPIN_AT" ]]; then   # a swap-in streak: 400 pages every 0.25 s for 2.5 s (~15 MB)
  sleep 0.5; for i in $(seq 10); do vm 400 0; sleep 0.25; done
fi
if [ -n "${MOCK_PUSHOUT_AT:-}" ] && [[ $L == *"$MOCK_PUSHOUT_AT" ]]; then   # ONE push-out burst (the first episode: logged only)
  sleep 0.5; for i in 1 2 3; do vm 0 600; sleep 0.3; done; sleep 1
fi
if [ -n "${MOCK_KERR_AT:-}" ] && [[ $L == *"$MOCK_KERR_AT" ]]; then   # a kernel error during the run: kwatch's marker, an engine to kill
  fake engine-r25p0216s2 > $M/kerr-engine.pid; echo "Xid 79 (mock): GPU has fallen off the bus" > $M/kernel_error; sleep 1.5
fi
bash -c "$*"
[ -n "${MOCK_LEFTOVER_AT:-}" ] && [[ $L == *"$MOCK_LEFTOVER_AT" ]] && touch $M/leftover
[ -n "${MOCK_FATAL_AT:-}" ] && [[ $L == *"$MOCK_FATAL_AT" ]] && echo "[strata] the engine had stopped (exit code 139); it starts again" >> $SLOG
echo "=== mock $L done"
EOF
cat > $M/lib/exact7.sh <<'EOF'
#!/bin/bash
# mock exact7.sh LABEL CFG (PIN_CACHE, REF): MOCK_E7_<name> of 7 identical (default 7), slots MATCHED; the prof files the
# driver reads (x-math with the patch-guard line; every item's .out and .err, the prompt items' .err with v2's start line);
# MOCK_KERR_E7=<name>: a kernel error; MOCK_GUARDS=6: stage 1's six guards (the seventh missing)
M=$(dirname $(dirname $(readlink -f $0)))
L=$1; n=${L##*-}; v=MOCK_E7_$n; k=${!v:-7}
[ "${MOCK_E7_SLEEP_AT:-}" = "$n" ] && sleep ${MOCK_E7_SLEEP_S:-20}
if [ "${MOCK_KERR_E7:-}" = "$n" ]; then
  : > $M/prof/$L-x-math.out
  $M/engines/engine-r25p0216s2/g2amock-eng 600 > /dev/null 2>&1 < /dev/null & echo $! >> $M/fake.pids; echo $! > $M/kerr-engine.pid
  echo "Xid 79 (mock): during exact7 $n" > $M/kernel_error; sleep 3
fi
g="strata patch guards: 7 checked, 0 off [spec_exact side_mixer router_q8k qsa_split_attn draft_cum gr_fork prefill_v2]"
[ "${MOCK_GUARDS:-7}" = 6 ] && g="strata patch guards: 6 checked, 0 off [spec_exact side_mixer router_q8k qsa_split_attn draft_cum gr_fork]"
for it in x-math s-math x-code s-code x-p2000 x-32k x-112k; do
  echo "output : 1 2 3 $it" > $M/prof/$L-$it.out; printf 'expert cache 2500 slots\nCUDA1: 3300 additional experts\n' > $M/prof/$L-$it.err
done
for it in x-p2000 x-32k x-112k; do grep -q 'engine-r25p0216s2' $2 && echo "strata: prompt experts: v2 kernels for IQ3_XXS gate/up (17 of 48 layers), IQ4_NL down (39 of 48 layers) (mock)" >> $M/prof/$L-$it.err; done
printf '%s\noutput : 1 2 3 x-math\n' "$g" > $M/prof/$L-x-math.out
echo "exact7 $L: $k/7 identical to ${REF:-C*13}"
echo "exact7-slots $L: 2500+3300 slots (5080 + 4060 Ti); ${REF:-C*13}: 2500+3300 -> MATCHED"
exit 0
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
printf '#!/bin/bash\necho "lossless cfg: PASS (tail skip 0, mock; CFG=$CFG ELOG=$ELOG); log clean"\n' > $M/lib/patchtest.sh
cat > $M/kr/port_gap4.sh <<'EOF'
#!/bin/bash
# mock port_gap4.sh begin WHAT | end: PG_MAY_START right before the lock (its "no" = exit 75, no lock), a lock holder (sleep), the hold
M=$(dirname $(dirname $(readlink -f $0)))
case $1 in
  begin) echo "begin $2" >> $M/pg4.log
         if [ -n "${PG_MAY_START:-}" ]; then
           [ -n "${MOCK_BEGIN_NOW:-}" ] && export G2A_NOW="$MOCK_BEGIN_NOW" WORKWIN_NOW="$MOCK_BEGIN_NOW"
           bash -c "$PG_MAY_START" > /dev/null 2>&1 || { echo "mock port_gap4: PG_MAY_START said no - not opened"; exit 75; }
         fi
         echo "phase 4 gap: $2 (since mock)" > $M/hold
         sleep 600 > /dev/null 2>&1 < /dev/null & echo $! > $M/lockpid; echo "mock port_gap4: gap open";;
  end) echo "end" >> $M/pg4.log
       [ "${MOCK_KERR_END:-0}" = 1 ] && echo "Xid 79 (mock): during port_gap4.sh end" > $M/kernel_error
       [ "${MOCK_END_FAIL:-0}" = 1 ] && { echo "mock port_gap4: the daily did not start"; exit 1; }
       kill $(cat $M/lockpid) 2> /dev/null; rm -f $M/lockpid $M/hold; echo "mock port_gap4: served build back";;
esac
EOF
cat > $M/kr/pf_yardstick.py <<'EOF'
import json, os, sys
from pathlib import Path
out = Path(sys.argv[3]); out.mkdir(parents=True, exist_ok=True)
nd = int(os.environ.get("MOCK_LOGITS_DIFF", "0"))
for i in range(40):
    (out / f"first.{i}").write_bytes((b"mock logits changed %d\n" if i < nd else b"mock logits %d\n") % i)
(out / "index.json").write_text(json.dumps({"prompts": 40}))
print("pf_yardstick: 40 prompts (mock)")
EOF
printf 'import os\nprint("p216   top-1 agreement 40/40, changed picks 0 (mock) -> " + os.environ.get("MOCK_KL2", "PASS"))\n' > $M/kr/kernel_rule2.py
printf 'import os\nprint("p216   KL mean 0.0001 p90 0.0002 NLL +0.0001 (mock) -> " + os.environ.get("MOCK_KL3", "PASS"))\n' > $M/kr/kernel_rule3.py
cat > $M/fr/basalt_fix_rules.py <<'EOF'
# mock basalt_fix_rules.py br envcli EXE CFG --job J ...: waits for the job; MOCK_ENVCLI_BAD=<config file name> -> FAIL
import os, sys, time
from pathlib import Path
a = sys.argv[2:]
def opt(k, d=None):
    return a[a.index(k) + 1] if k in a else d
def gate(st, det):
    if opt("--gates") and opt("--gate"):
        with open(opt("--gates"), "a") as f:
            f.write(f"{opt('--gate')} {st} {det}\n")
def alive(pid):
    try:
        os.kill(pid, 0)
        return Path(f"/proc/{pid}").exists() and "zombie" not in Path(f"/proc/{pid}/status").read_text()
    except OSError:
        return False
job = int(opt("--job"))
while alive(job):
    time.sleep(0.1)
if os.environ.get("MOCK_ENVCLI_BAD") == Path(a[2]).name:
    print("ENV CHECK FAILED - the arm is void: mock"); gate("FAIL", "mock envcli mismatch"); sys.exit(1)
print(f"ENV CHECK OK: 7 engine start(s) ({opt('--mode')}), mock"); gate("PASS", "mock envcli"); sys.exit(0)
EOF
cat > $M/fr/pr_rules.py <<'EOF'
# mock pr_rules.py ctestsplit BUILD --out-cpu F --out-gpu F ... | parity DIR --names F --label L ... (MOCK_CPU_FAIL=1: a failure)
import os, sys
a = sys.argv[1:]
def opt(k):
    return a[a.index(k) + 1] if k in a else None
def gate(st, det):
    if opt("--gates") and opt("--gate"):
        open(opt("--gates"), "a").write(f"{opt('--gate')} {st} {det}\n")
if a[0] == "ctestsplit":
    open(opt("--out-cpu"), "w").write("gguf_geometry_test\ncost_gate_test\n"); open(opt("--out-gpu"), "w").write("gr_parity\n")
    print("ctestsplit (mock): 3 registered entries = 2 without the CUDA runtime + 1 with it"); gate("PASS", "mock ctestsplit")
else:
    bad = os.environ.get("MOCK_CPU_FAIL") == "1"
    txt = "cpu: 1 pass / 0 skip / 1 fail / 0 not run of 2; failed: cost_gate_test" if bad else "cpu: 2 pass / 0 skip / 0 fail / 0 not run of 2"
    print(f"parity {txt} -> {'FAIL' if bad else 'PASS'} (mock)"); gate("FAIL" if bad else "PASS", txt)
EOF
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
print(f"engine pid 4242: mock, {ng} GPU(s); " + ("ENV CHECK OK" if ok else "ENV CHECK FAILED"))
if opt("--gates") and opt("--gate"):
    open(opt("--gates"), "a").write(f"{opt('--gate')} {'PASS' if ok else 'FAIL'} mock envcheck ({ng} GPU)\n")
sys.exit(0 if ok else 1)
EOF
cat > $M/sq/sq.py <<'EOF'
# mock sq.py (the harness the gap runs): envcheck / ids / score / envwatch / decide / selftest / selftest-real
import json, os, sys, time
from pathlib import Path
a = sys.argv[1:]
cmd = a[0]
def alive(pid):
    try:
        os.kill(pid, 0)
        return Path(f"/proc/{pid}").exists() and "zombie" not in Path(f"/proc/{pid}/status").read_text()
    except OSError:
        return False
if cmd == "selftest":
    print("SELFTEST OK")
elif cmd == "selftest-real":
    print("SELFTEST-REAL OK")
elif cmd == "envcheck":
    o, arm = a[1], a[2]
    ok = os.environ.get("MOCK_SQENV_BAD") != arm
    Path(o, f"envcheck-{arm}.txt").write_text(f"engine pid 4242 (mock)\n{'ENV CHECK OK' if ok else 'ENV CHECK FAILED'}: {arm} (mock)\n")
    print(f"{'ENV CHECK OK' if ok else 'ENV CHECK FAILED'}: {arm} (mock)")
    sys.exit(0 if ok else 1)
elif cmd == "ids":
    for arm in a[2:]:
        n = len(Path(a[1], arm, "sampled.jsonl").read_text().splitlines())
        print(f"ids {arm}: {n} of {n} samples valid -> {a[1]}/{arm}/score-ids.json (mock)")
elif cmd == "score":
    time.sleep(float(os.environ.get("MOCK_SCORE_S", "0.5")))
    print("scorer engine: mock"); print("scored 80 of 80 samples (46260 positions) in 1 s (mock)")
elif cmd == "envwatch":
    job = int(a[1])
    while alive(job):
        time.sleep(0.1)
    print("ENV CHECK FAILED - the scorer is not its config (mock)" if os.environ.get("MOCK_SQ_ENVWATCH") == "bad" else
          "ENV CHECK OK: the scorer engine as configured (mock)")
elif cmd == "decide":
    o = Path(a[1]); v = os.environ.get("MOCK_SQ", "PASS")
    if not (o / "X" / "sampled.jsonl").exists() or not (o / "R1" / "sampled.jsonl").exists():
        v = "NOT DECIDED"
    why = {"PASS": "D2(X, R1) 1.402 <= the noise bound 11.345 (band >= it whatever R2 gives)",
           "FAIL": "D2(X, R1) 31.7 > the band 11.345"}.get(v, "R1 or X has no samples")
    (o / "decision.json").write_text(json.dumps({"verdict": f"ALL {v}" if v != "NOT DECIDED" else v, "band": 11.3449,
        "candidates": {"X": {"verdict": v, "why": why, "d2_x_ref": 1.402}}, "flags": []}))
    print(f"decision {v}: X {v} (mock)")
    sys.exit({"PASS": 0, "FAIL": 1}.get(v, 2))
EOF
cat > $M/sq/sq_client.py <<'EOF'
# mock sq_client.py: selftest; URL OUTDIR -> mockeng.py sqclient OUTDIR
import subprocess, sys
from pathlib import Path
M = Path(__file__).resolve().parents[1]
if sys.argv[1] == "selftest":
    print("CLIENT SELFTEST OK"); sys.exit(0)
sys.exit(subprocess.call([sys.executable, "-I", "-B", str(M / "bin/mockeng.py"), "sqclient", sys.argv[2]]))
EOF
cat > $M/bin/nvidia-smi <<'EOF'
#!/bin/bash
M=$(dirname $(dirname $(readlink -f $0))); n=$(( $(cat $M/nvsmi.count 2> /dev/null || echo 0) + 1 )); echo $n > $M/nvsmi.count
exit 0
EOF
printf '#!/bin/bash\necho "100%% tests passed, 0 tests failed out of 2 (mock ctest $*)" \nexit 0\n' > $M/bin/ctest
for n in spec_verify_parity spec_proposal_parity patch_guard_test gr_parity kv_host_dma_parity; do
  printf '#!/bin/bash\n# mock unit test %s: exit MOCK_UT_%s (default 0)\nv=MOCK_UT_%s; echo "%s (mock, CUDA_VISIBLE_DEVICES=$CUDA_VISIBLE_DEVICES): $*"; exit ${!v:-0}\n' $n $n $n $n > $M/tree/build-r25-tests/$n
done
cp $V2LOG $M/v2-lines.txt
cat > $M/tree/build-r25-tests/prefill_fused_iq_test <<'EOF'
#!/bin/bash
# mock prefill_fused_iq_test: --edge (stage 1's form, both GPUs): exit MOCK_UT_prefill_fused_iq_test; --v2 (one card alone):
# the stored gap-16 v2 output, exit MOCK_V2_<card> (default 0); MOCK_V2_NONBIT=<card>: one pair's down rows not bit for bit
M=$(dirname $(dirname $(dirname $(readlink -f $0))))
echo "prefill_fused_iq_test (mock, CUDA_VISIBLE_DEVICES=$CUDA_VISIBLE_DEVICES): $*"
case " $* " in
  *" --v2 "*)
    case $CUDA_VISIBLE_DEVICES in *,*) card=both;; *UUID-RTX5080*) card=5080;; *UUID-RTX4060TI*) card=4060ti;; *) card=none;; esac
    v=MOCK_V2_$card; rc=${!v:-0}
    [ "$rc" = 77 ] && { echo "the v2 kernels (STRATA_PREFILL_V2) do not run on this device: skipped"; exit 77; }
    if [ "${MOCK_V2_NONBIT:-}" = $card ]; then sed '0,/down v2 vs current rel RMS 0.000e+00 worst row 0.000e+00/s//down v2 vs current rel RMS 1.250e-07 worst row 3.0e-07/' $M/v2-lines.txt | grep -v '^20[0-9][0-9]-'
    else grep -v '^20[0-9][0-9]-' $M/v2-lines.txt; fi
    exit $rc;;
  *) v=MOCK_UT_prefill_fused_iq_test; exit ${!v:-0};;
esac
EOF
chmod +x $M/lib/*.sh $M/kr/*.sh $M/bin/nvidia-smi $M/bin/ctest $M/tree/build-r25-tests/*
for d in engine-r23afetch engine-r25p0216s2 engine-v0216stock engine-r22p028x; do mkdir -p $M/engines/$d; cp /bin/sleep $M/engines/$d/g2amock-eng; done
printf 'mock binary\0STRATA_WINDOW_RECORD\0STRATA_WINDOW_REPLAY\0' > $M/fwcap.bin
for x in ref unfused cpushare; do mkdir -p $M/y8/$x; echo '{}' > $M/y8/$x/index.json; done
for i in $(seq 0 39); do printf 'mock logits %d\n' $i > $M/s16e/first.$i; done; echo '{}' > $M/s16e/index.json
# (a bad stage-2 config: the fork back on - the PIN / CONFIG FAIL case)
$P -I -B -c "import json, sys; c = json.load(open(sys.argv[1])); c['env']['STRATA_GR_FORK'] = '1'; json.dump(c, open(sys.argv[2], 'w'), indent=2)" $S2REAL $M/s2-forkon.json
NPIN=$($P -I -B -c "import importlib.util as u; s = u.spec_from_file_location('r', '$GD/gate0216s2a_rules.py'); m = u.module_from_spec(s); s.loader.exec_module(m); print(len(m.pins2()) + len(m.ARG_PINS))")
NKEY=$($P -I -B -c "import importlib.util as u; s = u.spec_from_file_location('r', '$GD/gate0216s2a_rules.py'); m = u.module_from_spec(s); s.loader.exec_module(m); print(len(m.KEYS))")
NEXTL=$($P -I -B -c "import importlib.util as u; s = u.spec_from_file_location('r', '$GD/gate0216s2a_rules.py'); m = u.module_from_spec(s); s.loader.exec_module(m); print(m.NEXT_LINE)")
CLEAR='{"repos": {"Qwen/Qwen4-Flash": {"kind": "Flash", "access": {"private": false, "gated": "manual"}, "weights": {"model-00001.safetensors": 1}}}, "polls": 3, "last_poll": "mock"}'

# ---------------------------------------------------------------- the driver scenarios
F=0; NCHK=0
chk() { NCHK=$((NCHK + 1)); if eval "$2"; then echo "  ok   $1"; else echo "  FAIL $1"; F=1; fi; }
O=$M/out
setup() {   # a clean mock state (the watch state CLEAR, no gap open, no hold, no hooks left)
  [ -s $M/lockpid ] && kill $(cat $M/lockpid) 2> /dev/null
  for fp in $(cat $M/fake.pids 2> /dev/null); do kill $fp 2> /dev/null; done
  rm -f $M/pg4.log $M/lockpid $M/hold $M/engine-env.json $M/leftover $M/nvsmi.count $M/wdg.log $M/gate0216s2a-priority-done $M/driver.pid
  rm -f $M/fake.pids $M/*-engine.pid $M/kernel_error $M/vmswap.kB $M/memav.GB $M/paid-env-*.txt $M/vmstat $M/swapused.MB
  rm -rf $M/logs $M/slogs $M/prof $M/rb-cache $O; mkdir -p $M/logs $M/slogs $M/prof
  echo "$CLEAR" > $M/state.json; echo '[]' > $M/ww.json
}
run() {   # run NAME [VAR=VALUE ...]: the driver in mock mode -> $M/NAME.out, rc in RC
  local n=$1; shift
  env "$@" timeout 900 bash $GD/gap-gate0216s2a.sh --mock > $M/$n.out 2>&1; RC=$?
  rm -rf $M/out-$n; cp -r $O $M/out-$n 2> /dev/null
  echo "--- scenario $n: driver rc $RC"
}
bgrun() {   # bgrun NAME WAITFILE PATTERN [VAR=VALUE ...]: the driver in the background; TERM once PATTERN shows in WAITFILE
  local n=$1 wf=$2 pat=$3 i; shift 3
  env "$@" bash $GD/gap-gate0216s2a.sh --mock > $M/$n.out 2>&1 & local dp=$!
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
V2() { sed -n 2p $O/verdict.txt 2> /dev/null; }
V3() { sed -n 3p $O/verdict.txt 2> /dev/null; }
V4() { sed -n 4p $O/verdict.txt 2> /dev/null; }
V5() { sed -n 5p $O/verdict.txt 2> /dev/null; }
DRV=$GD/gap-gate0216s2a.sh

# U: an unknown argument runs nothing - the check itself and its place (the first command)
sed -n '1,/^case \${1:-} in/p' $DRV > $M/argcheck.sh; echo 'echo PAST-THE-CHECK' >> $M/argcheck.sh
chk "U --bogus: exit 2, nothing after the check" "bash $M/argcheck.sh --bogus > $M/U.out 2>&1; [ \$? = 2 ] && ! grep -q PAST $M/U.out && grep -q 'nothing run' $M/U.out"
chk "U the check is the driver's first command (only set / exec / WS= before it)" "[ -z \"\$(sed -n '1,/^case \${1:-} in/p' $DRV | grep -vE '^#|^\$|^set -u -o pipefail\$|^exec 8>&- 9>&-|^WS=|^case ')\" ]"
chk "U no cd command in the shell scripts (driver, starter), no os.chdir in the Python files, no /tmp path in any" "! grep -nE '(^[[:space:]]*|[;&|(][[:space:]]*)cd [\$/A-Za-z~]' $DRV $GD/gate-start.sh && ! grep -n 'os.chdir' $GD/gate0216s2a_rules.py $GD/make_configs0216s2a.py && ! grep -nE '[ =\"]/tmp/' $DRV $GD/gate0216s2a_rules.py $GD/make_configs0216s2a.py $GD/gate-start.sh $GD/spec-s2a.json"
chk "U every alert is a critical 'Strata gaps' notify-send; no pgrep -f / pkill in the driver or starter" "! grep -nE 'notify-send' $DRV $GD/gate-start.sh | grep -v -- '-a \"Strata gaps\" -u critical' | grep -v 'NOTIFY:-notify-send' && ! grep -nE 'pgrep -f|pkill' $DRV $GD/gate-start.sh"

setup; sleep 0 & wait $!; echo $! > $M/driver.pid   # (a stale pid file: a dead pid)
run A MOCK_SELFTEST=1 MOCK_PUSHOUT_AT=-sqR1
chk "A exit 0, result DONE, a stale pid file taken over and gone at the exit" "[ $RC = 0 ] && grep -q '^DONE (measurements only, nothing switched' $O/result.txt && [ ! -e $M/driver.pid ]"
chk "A verdict: 2A NOT DECIDED (fixtures) / SAMPLED PASS / LONG40 kl2 PASS, kl3 PASS; 0 of 40 ... S16E / FIXTURES NOT RUNNABLE ON P2 / the NEXT line (every other gate passed)" "[ \"\$(V)\" = '2A NOT DECIDED (fixtures)' ] && [ \"\$(V2)\" = 'SAMPLED PASS' ] && [ \"\$(V3)\" = 'LONG40 kl2 PASS, kl3 PASS; 0 of 40 logit files differ from stock S16E (INFO)' ] && [[ \"\$(V4)\" == 'FIXTURES NOT RUNNABLE ON P2'* ]] && [ \"\$(V5)\" = \"$NEXTL\" ]"
chk "A before begin: the window, the rules' selftest, CONFIG CHECK OK, the pins ($NPIN + $NKEY keys) on the real s2 and P2H, derive OK, SAMPLED ARMS OK, RENDER OK (identical ids), the sampled rule, rules.txt, the CPU ctest" "b=\$(line_of $O/summary.txt 'mock port_gap4: gap open'); for p in 'the working window: a 120-min run' 'gate0216s2a selftest: [0-9]* checks, 0 failure' 'CONFIG CHECK OK' 'sq.py derive: derive OK' 'SAMPLED ARMS OK' 'RENDER OK: .* identical ids' 'the sampled rule frozen' 'rules frozen' 'the CPU ctest before the gap' 'the working window: a 105-min run'; do x=\$(line_of $O/summary.txt \"\$p\"); [ -n \"\$x\" ] && [ \$x -lt \$b ] || exit 1; done; grep -q '^pins PASS r25-port0216-s2.json: all $NPIN pins and all $NKEY keys' $O/gates.txt && grep -q '^pins_h PASS P2H.json: all $NPIN pins' $O/gates.txt && grep -q '^cpu_tests PASS' $O/gates.txt && grep -q '^render PASS' $O/gates.txt && grep -q '^cfg_sampled PASS' $O/gates.txt"
chk "A the fixtures before begin: NOT-DECIDED 'NOT RUNNABLE ON P2' (the mock engine has no record / replay strings), the gap still opened" "grep -q '^fixtures NOT-DECIDED NOT RUNNABLE ON P2' $O/gates.txt && [ \$(line_of $O/gates.txt '^fixtures ') -lt \$(line_of $O/gates.txt '^ut_spec_verify_parity ') ] && grep -q 'gate 2A cannot PASS (Karl decides); the gap opens for the rest' $O/summary.txt"
chk "A port_gap4 begin once, end once; the gap closed" "[ \$(nbeg) = 1 ] && [ \$(nend) = 1 ] && [ ! -e $M/lockpid ] && [ ! -e $M/hold ]"
chk "A the order: unit tests; exact7 s216 p216off p216a p216b; long40; the sampled starts sqR1 sqX sqR2; the scorer" "grep -oE '2 the GPU unit tests|exact7 g2a[0-9]+-[a-z0-9]+ \(|4 KL: pf_yardstick|server g2a[0-9]+-[A-Za-z0-9]+ |the scorer: one CLI' $O/summary.txt | sed -E 's/^exact7 g2a[0-9]+-([a-z0-9]+) \(/\1/; s/^server g2a[0-9]+-//; s/ \$//; s/^4 KL.*/pfy/; s/^2 the GPU.*/ut/; s/^the scorer.*/score/' | tr '\n' ',' | grep -qx 'ut,s216,p216off,p216a,p216b,pfy,sqR1,sqX,sqR2,score,'"
chk "A the unit tests: 5 required + kv_host_dma_parity PASS with both GPUs and stage 1's args; v2 on each card ALONE (5080, then 4060 Ti) -> ut_v2_5080 / ut_v2_4060ti PASS (bit for bit, read by the rules)" "for n in spec_verify_parity spec_proposal_parity patch_guard_test gr_parity prefill_fused_iq_test kv_host_dma_parity v2_5080 v2_4060ti; do grep -q \"^ut_\$n PASS\" $O/gates.txt || exit 1; done; grep -q 'prefill_fused_iq_test (mock, CUDA_VISIBLE_DEVICES=GPU-UUID-RTX5080): --v2 --no-timing' $O/ut/direct-v2_5080.log && grep -q 'CUDA_VISIBLE_DEVICES=GPU-UUID-RTX4060TI): --v2 --no-timing' $O/ut/direct-v2_4060ti.log && grep -q 'CUDA_VISIBLE_DEVICES=GPU-UUID-RTX5080,GPU-UUID-RTX4060TI): --edge --no-timing' $O/ut/direct-prefill_fused_iq_test.log && grep -q '^ut_v2_5080 PASS 5080: rc 0; 6 v2 pair(s), 1 mode-3 line(s): H and the down rows bit for bit' $O/gates.txt"
chk "A exactness: e7_release, guards (7 checked, 0 off), e7_repeat PASS; e7_vs_s1 INFO against stage 1's g1511190823-p215a; v2line_e7 INFO 3 of 3; e7ref.json (the stage-2 reference)" "for k in e7_release guards e7_repeat; do grep -q \"^\$k PASS\" $O/gates.txt || exit 1; done; grep -q '^guards PASS strata patch guards: 7 checked, 0 off' $O/gates.txt && grep -q '^e7_vs_s1 INFO exact7 g2a[0-9]*-p216a: 7/7' $O/gates.txt && grep -q 'against g1511190823-p215a' $O/summary.txt && grep -q '^v2line_e7 INFO the v2 kernels. start line in 3 of' $O/gates.txt && [ -s $O/e7ref.json ] && grep -q '\"use\": \"exact7.sh REF=g2a' $O/e7ref.json"
chk "A KL: env_pfy, kl2_p216, kl3_p216 PASS; logits_vs_s16e INFO 0 of 40, byte-identical" "grep -q '^env_pfy PASS' $O/gates.txt && grep -q '^kl2_p216 PASS' $O/gates.txt && grep -q '^kl3_p216 PASS' $O/gates.txt && grep -q '^logits_vs_s16e INFO 0 of 40 first-token logit files differ from s16e .* byte-identical' $O/gates.txt"
chk "A the sampled starts: env / fenv / envsq / line PASS for sqR1 sqX sqR2 (12 gates; fenv_sqX with the fork 0 and v2 1); envwatch_score PASS; ids, score, sampled_decide INFO; no void / foreign / fatal / rc / swap / mem" "[ \$(grep -cE '^(env|fenv|envsq|line)_sq(R1|X|R2) PASS' $O/gates.txt) = 12 ] && grep -q '^fenv_sqX PASS ARM ENV OK: 1 engine, binary abcdefabcdef, .*STRATA_GR_FORK=0, STRATA_PREFILL_V2=1' $O/gates.txt && grep -q '^envwatch_score PASS' $O/gates.txt && for k in ids score sampled_decide; do grep -q \"^\$k INFO\" $O/gates.txt || exit 1; done; ! grep -qE '^(void|foreign|fatal|rc|swap|mem|timeout)_' $O/gates.txt"
chk "A the sampled verdict: PASS (sq.py decide's X, every start clean), its line in the summary and the decision" "grep -q 'the sampled test (X = P2 vs R1 = the daily): PASS - D2(X, R1) 1.402' $O/summary.txt && grep -q '^SAMPLED (X = P2 vs R1 = the daily as served, the noise twin R2): PASS' $O/decision.txt"
chk "A the standing swap rule: sqR1's one push-out burst (the first swap-out episode) is logged only - info_swap_sqR1 INFO, no swap_sqR1" "grep -q '^info_swap_sqR1 INFO .*first swap-out episode' $O/gates.txt && ! grep -q '^swap_sqR1' $O/gates.txt"
chk "A after the gap, on sqX: lossless (X's config), lost_answers, startlines_P2 (5/5 wanted with the v2 line, the fork OFF from the engine's environment) PASS - after port_gap4.sh end" "for k in lossless lost_answers startlines_P2; do grep -q \"^\$k PASS\" $O/gates.txt || exit 1; done; grep -q '^startlines_P2 PASS 5/5 wanted lines (the v2 kernels. line required); none of the unwanted lines; the fork OFF' $O/gates.txt && grep -q 'CFG=$O/sampled/cfg/X.json' $O/lossless.txt && [ \$(line_of $O/summary.txt 'port_gap4.sh end: the daily back') -lt \$(line_of $O/summary.txt 'gate lossless PASS') ] && grep -q '\"STRATA_GR_FORK\": \"0\"' $O/englog/sqX.env.json"
chk "A the decision: V2 BITS 5080 PASS, 4060ti PASS; EXACT7, LONG40, FIXTURES, START LINES lines; NEXT names Karl's choice on the fixtures" "grep -q 'V2 BITS (prefill_fused_iq_test --v2 --no-timing, part 3, each card alone): 5080 PASS, 4060ti PASS' $O/decision.txt && grep -q '^EXACT7 (pin 2500): P2OFF = the release PASS; P2 repeats itself PASS' $O/decision.txt && grep -q '^LONG40 KL (P2H): kl2 PASS, kl3 PASS' $O/decision.txt && grep -q '^START LINES (P2.s served start sqX): PASS' $O/decision.txt && grep -q 'planned as their own gate on a record / replay diagnostic build of the port' $O/decision.txt"
chk "A every test server got PAID_SEARCH_KIND=test and no run id; 3 servers" "for f in $M/paid-env-g2a*.txt; do grep -qx 'PAID_SEARCH_KIND=test' \$f && ! grep -q 'PAID_SEARCH_RUN' \$f || exit 1; done; [ \$(ls $M/paid-env-g2a*.txt | wc -l) = 3 ]"
chk "A the lock sweep before port_gap4.sh end; nothing to NOTES.md / ntfy / alert (mock), the ntfy note starts with the verdict; the engine logs only in scratch/mock; the GPU watch ran" "[ \$(line_of $O/summary.txt 'lock sweep before the end') -lt \$(line_of $O/summary.txt 'port_gap4.sh end: the daily back') ] && grep -q 'mock: would add to NOTES.md' $O/summary.txt && grep -q 'would send the ntfy note: v0.2.16 gate 2A done - 2A NOT DECIDED (fixtures) | SAMPLED PASS | FIXTURES' $O/summary.txt && [ -s $O/sampled/logs/engine-X.log ] && [ -s $M/logs/engine-g0216s2a-P2H.log -o ! -e $M/logs/engine-g0216s2a-P2H.log ] && ! [ $WS/logs/r25/gate0216s2a -nt $STAMP ] && [ \$(cat $M/nvsmi.count) -gt 10 ]"

setup; run V2F MOCK_V2_4060ti=1
chk "V2F (v2 on the 4060 Ti fails, rc 1): 2A FAIL (ut_v2_4060ti), the 5080's PASS" "[ $RC = 0 ] && [ \"\$(V)\" = '2A FAIL (ut_v2_4060ti); also not decided: fixtures' ] && grep -q '^ut_v2_5080 PASS' $O/gates.txt && grep -q '^ut_v2_4060ti FAIL 4060ti: rc 1' $O/gates.txt"
setup; run V2B MOCK_V2_NONBIT=5080
chk "V2B (v2 on the 5080 exits 0 but one pair's down rows are not bit for bit): 2A FAIL (ut_v2_5080), the rules name it" "[ \"\$(V)\" = '2A FAIL (ut_v2_5080); also not decided: fixtures' ] && grep -q '^ut_v2_5080 FAIL 5080: rc 0; .*NOT bit for bit: IQ2_XS / IQ4_NL' $O/gates.txt"
setup; run V2S MOCK_V2_5080=77
chk "V2S (v2 does not run on the 5080: exit 77): SKIP -> 2A NOT DECIDED (fixtures, ut_v2_5080), not FAIL" "[ \"\$(V)\" = '2A NOT DECIDED (fixtures, ut_v2_5080)' ] && grep -q '^ut_v2_5080 SKIP' $O/gates.txt"
setup; run F1 MOCK_E7_p216off=6 MOCK_GUARDS=6 MOCK_UT_kv_host_dma_parity=1
chk "F1 P2OFF 6/7 against stock and only stage 1's six patch guards (kv_host_dma_parity rc 1: INFO): 2A FAIL (guards, e7_release)" "[[ \"\$(V)\" == '2A FAIL ('* ]] && [[ \"\$(V)\" == *e7_release* ]] && [[ \"\$(V)\" == *guards* ]] && [[ \"\$(V)\" != *kv_host_dma* ]] && grep -q '^guards FAIL strata patch guards: 6 checked' $O/gates.txt && grep -q '(info) ut_kv_host_dma_parity: FAIL' $O/decision.txt"
setup; run F2 MOCK_E7_p216b=6 MOCK_E7_p216a=3
chk "F2 P2H 6/7 against itself (and 3/7 against stage 1's reference: INFO): 2A FAIL (e7_repeat), no e7ref.json, e7_vs_s1 INFO" "[ \"\$(V)\" = '2A FAIL (e7_repeat); also not decided: fixtures' ] && [ ! -e $O/e7ref.json ] && grep -q '^e7_vs_s1 INFO exact7 g2a[0-9]*-p216a: 3/7' $O/gates.txt"
setup; run KL MOCK_KL3=FAIL MOCK_LOGITS_DIFF=3
chk "KL kl3 FAIL and 3 logit files differing from S16E (INFO, named): 2A FAIL (kl3_p216), LONG40 names 3 of 40" "[ \"\$(V)\" = '2A FAIL (kl3_p216); also not decided: fixtures' ] && grep -q '^logits_vs_s16e INFO 3 of 40 first-token logit files differ from s16e .*: first.0 first.1 first.2' $O/gates.txt && [ \"\$(V3)\" = 'LONG40 kl2 PASS, kl3 FAIL; 3 of 40 logit files differ from stock S16E (INFO)' ]"
setup; run SQF MOCK_SQ=FAIL
chk "SQF the sampled test FAIL (D2 above the band): 2A FAIL (sampled), SAMPLED FAIL" "[ \"\$(V)\" = '2A FAIL (sampled); also not decided: fixtures' ] && [ \"\$(V2)\" = 'SAMPLED FAIL' ] && grep -q 'sampled: FAIL (the distribution)' $O/decision.txt"
setup; run SQV MOCK_SWAP_AT=-sqX MOCK_MEMLOW_AT=-sqR2 MOCK_SWAPIN_AT=-sqR1
chk "SQV (the standing swap rule, the 12 GB floor) VmSwap during sqX, a swap-in streak during sqR1, MemAvailable 9 GB during sqR2: swap_sqX / swap_sqR1 / mem_sqR2 FAIL, SAMPLED NOT DECIDED, 2A NOT DECIDED naming them, sqX's after-checks not run" "grep -q '^swap_sqX FAIL VmSwap > 0 during sqX: peak 2048 kB' $O/gates.txt && grep -q '^swap_sqR1 FAIL during sqR1: .*swap-ins in [0-9]* samples in a row' $O/gates.txt && grep -q '^mem_sqR2 FAIL .*MemAvailable 9 GB' $O/gates.txt && [ \"\$(V2)\" = 'SAMPLED NOT DECIDED' ] && [[ \"\$(V)\" == '2A NOT DECIDED ('*'swap_sqX'* ]] && [[ \"\$(V)\" == *mem_sqR2* ]] && [[ \"\$(V)\" == *sampled* ]] && ! grep -q '^startlines_P2' $O/gates.txt"
setup; run SQE MOCK_SQ_ENVWATCH=bad
chk "SQE the scorer's env check fails (sq.py envwatch): envwatch_score FAIL -> SAMPLED NOT DECIDED, 2A NOT DECIDED (fixtures, envwatch_score, sampled)" "grep -q '^envwatch_score FAIL ENV CHECK FAILED' $O/gates.txt && [ \"\$(V2)\" = 'SAMPLED NOT DECIDED' ] && [ \"\$(V)\" = '2A NOT DECIDED (fixtures, envwatch_score, sampled)' ]"
setup; run SL MOCK_NO_V2LINE=1
chk "SL P2's served start without the v2 kernels' line (stage 1's exclusion is gone): 2A FAIL (startlines_P2) naming the missing line" "[ \"\$(V)\" = '2A FAIL (startlines_P2); also not decided: fixtures' ] && grep -q '^startlines_P2 FAIL 4/5 wanted lines (the v2 kernels. line required) (missing: prompt experts: v2 kernels)' $O/gates.txt"
setup; run FK MOCK_FORK_ON=1
chk "FK the fork on in P2's engine behind its config: env_sqX FAIL (the env check comes first; the chain stops, no fenv_sqX) -> 2A FAIL (env_sqX), SAMPLED NOT DECIDED, sqX's start lines not judged" "[ \"\$(V)\" = '2A FAIL (env_sqX); also not decided: fixtures, startlines_P2, lost_answers, lossless, rc_sqX, sampled' ] && grep -q '^env_sqX FAIL' $O/gates.txt && ! grep -q '^fenv_sqX' $O/gates.txt && [ \"\$(V2)\" = 'SAMPLED NOT DECIDED' ] && ! grep -q '^startlines_P2' $O/gates.txt"
setup; run FK2 MOCK_FORK_SERVER=1
chk "FK2 the fork on only in P2's server process (the engine's env as configured, so the env check passes): armenv catches it - fenv_sqX FAIL (server STRATA_GR_FORK=1, want 0) -> 2A FAIL (fenv_sqX), SAMPLED NOT DECIDED" "[ \"\$(V)\" = '2A FAIL (fenv_sqX); also not decided: fixtures, startlines_P2, lost_answers, lossless, rc_sqX, sampled' ] && grep -q '^env_sqX PASS' $O/gates.txt && grep -q '^fenv_sqX FAIL .*server STRATA_GR_FORK=1 (want 0)' $O/gates.txt && [ \"\$(V2)\" = 'SAMPLED NOT DECIDED' ] && ! grep -q '^startlines_P2' $O/gates.txt"
setup; run FX MOCK_FWCAP=1
chk "FX an engine that carries the record / replay strings: still NOT-DECIDED ('implements no fixture steps'), never PASS; FIXTURES NOT DECIDED" "grep -q '^fixtures NOT-DECIDED .*carries STRATA_WINDOW_RECORD and STRATA_WINDOW_REPLAY, but gate 2A implements no fixture steps' $O/gates.txt && [ \"\$(V)\" = '2A NOT DECIDED (fixtures)' ] && [ \"\$(V4)\" = 'FIXTURES NOT DECIDED (no fixture steps in this gate)' ]"
setup; run CPU MOCK_CPU_FAIL=1 MOCK_FATAL_AT=-sqX
chk "CPU a CPU ctest failure (not a known one) and an engine restart on sqX: 2A FAIL (cpu_tests, fatal_sqX); the gap still opened once" "[[ \"\$(V)\" == '2A FAIL ('* ]] && [[ \"\$(V)\" == *cpu_tests* ]] && [[ \"\$(V)\" == *fatal_sqX* ]] && grep -q 'not a known failure: cost_gate_test' $O/gates.txt && [ \$(nbeg) = 1 ] && [ \$(nend) = 1 ] && grep -q 'gate 2A cannot PASS; the gap opens for the rest' $O/summary.txt"
setup; run NT MOCK_LIMIT_S=6 MOCK_SLEEP_AT=-sqR2 MOCK_SLEEP_S=20 MOCK_FAIL_AT=-sqX
chk "NT sqR2 past its limit (6 s here) and sqX's server never served: timeout_sqR2 / rc_sqX FAIL, no line_sqX, the scorer still ran on R1 (and R2's samples were not there), NOT DECIDED, exit 0" "[ $RC = 0 ] && grep -q '^timeout_sqR2 FAIL .*ran past its limit of 6 s' $O/gates.txt && grep -q '^rc_sqX FAIL' $O/gates.txt && ! grep -q '^line_sqX' $O/gates.txt && grep -q 'the scorer: one CLI engine' $O/summary.txt && [[ \"\$(V)\" == '2A NOT DECIDED ('* ]] && [[ \"\$(V)\" == *timeout_sqR2* ]] && [[ \"\$(V)\" == *rc_sqX* ]]"
setup; run DL G2A_MAX_MIN=0
chk "DL a 0-min deadline: the gap opens and closes, every step skipped -> NOT DECIDED, end once" "[ $RC = 0 ] && [ \$(nbeg) = 1 ] && [ \$(nend) = 1 ] && [[ \"\$(V)\" == '2A NOT DECIDED ('* ]] && ! grep -q 'server g2a' $O/summary.txt && ! grep -qE '^=== [0-9: -]+ exact7 g2a[0-9]+-[a-z0-9]+ \(' $O/summary.txt && grep -q 'skipped exact7 g2a[0-9]*-s216' $O/summary.txt"

setup; run S2 MOCK_S2=$M/s2-forkon.json
chk "S2 a stage-2 config that is not its recipe (the fork back on): a hard refusal (exit 6) naming it, the pins FAIL naming STRATA_GR_FORK, no begin" "[ $RC = 6 ] && [ \$(nbeg) = 0 ] && grep -qE \"the gate's configs do not check out|the port's pins are not in P2\" $O/result.txt && grep -q '^pins FAIL s2-forkon.json: 1 of $NPIN pins' $O/gates.txt && grep -q 'STRATA_GR_FORK=1 (want 0)' $O/gates.txt"
setup; run RD MOCK_RENDER_DIFF=1
chk "RD the sampled prompts render differently on the two server trees: a hard refusal (exit 6), no begin" "[ $RC = 6 ] && [ \$(nbeg) = 0 ] && grep -q 'do not render to the same ids' $O/result.txt"
setup; run SK MOCK_STOCK_MISSING=1
chk "SK the stock v0.2.16 engine missing: exit 6, no begin" "[ $RC = 6 ] && [ \$(nbeg) = 0 ] && grep -q 'engine-v0216stock/strata is missing' $O/result.txt"
setup; run PM MOCK_P_MISSING=1
chk "PM the stage-2 engine missing: exit 6, no begin" "[ $RC = 6 ] && [ \$(nbeg) = 0 ] && grep -q 'engine-r25p0216s2/strata is missing' $O/result.txt"
setup; run OQ MOCK_OWNQ_ON=1
chk "OQ a build with OWN_CPU_QUANT on: exit 6, no begin" "[ $RC = 6 ] && [ \$(nbeg) = 0 ] && grep -q 'not like-built.*not STRATA_OWN_CPU_QUANT:BOOL=OFF' $O/result.txt"
setup; run WW MOCK_NOW="2026-11-18 16:30"
chk "WW Wed 16:30 (the run would end past 18:00): busy (exit 1), no begin" "[ $RC = 1 ] && [ \$(nbeg) = 0 ] && grep -q 'outside the working window' $O/result.txt"
setup; run WE MOCK_NOW="2026-11-21 10:00"
chk "WE Saturday: busy, no begin" "[ $RC = 1 ] && [ \$(nbeg) = 0 ] && grep -q 'not inside 07:00-18:00 of a weekday' $O/result.txt"
setup; run WB MOCK_BEGIN_NOW="2026-11-18 17:00"
chk "WB the window closed while begin waited (PG_MAY_START said no): busy, no lock, the hold lifted, 8080 untouched" "[ $RC = 1 ] && [ \$(nbeg) = 1 ] && [ \$(nend) = 0 ] && [ ! -e $M/lockpid ] && [ ! -e $M/hold ] && grep -q 'it closed while port_gap4.sh begin waited' $O/result.txt"
setup; run K MOCK_BUILD_ACTIVE=1
chk "K a build unit active: exit 1 (busy), no begin" "[ $RC = 1 ] && [ \$(nbeg) = 0 ] && grep -q 'a build unit .* is still active' $O/result.txt"
setup; sleep 600 > /dev/null 2>&1 < /dev/null & SP=$!; echo $SP > $M/lockpid; run J; kill $SP 2> /dev/null; rm -f $M/lockpid
chk "J another gap holds the lock: exit 1 (busy), no begin" "[ $RC = 1 ] && [ \$(nbeg) = 0 ] && grep -q 'another gap holds the test lock' $O/result.txt"
setup; echo "phase 4 gap: another gap's work (since now)" > $M/hold; run HF
chk "HF the research queue held by someone else: busy, no begin" "[ $RC = 1 ] && [ \$(nbeg) = 0 ] && grep -q 'research queue is held by someone else' $O/result.txt"
setup; mkdir -p $O; echo keep > $O/marker; bash -c 'exec -a gap-gate0216s2a-fake sleep 600' > /dev/null 2>&1 < /dev/null & FP=$!; sleep 0.3; echo $FP > $M/driver.pid
run I; kill $FP 2> /dev/null
chk "I a second instance exits 9 and touches nothing" "[ $RC = 9 ] && [ -s $M/out-I/marker ] && [ \"\$(cat $M/driver.pid)\" = $FP ] && [ \$(nbeg) = 0 ] && grep -q 'another gap-gate0216s2a.sh (pid $FP) is running' $M/I.out"
rm -f $M/driver.pid
FIND='{"repos": {"unsloth/Qwen4-Flash-GGUF": {"kind": "Flash", "access": {"private": false, "gated": false}, "weights": {"a.gguf": 1}}}}'
setup; echo "$FIND" > $M/state.json; run H
chk "H the priority hold before the gap: exit 8, no begin" "[ $RC = 8 ] && [ \$(nbeg) = 0 ] && grep -q '^HELD by the priority rule' $O/result.txt"
setup; run HP MOCK_PRIO_AT=-sqR1
chk "HP the priority rule finds open weights during sqR1: no later start, the gap ends cleanly, exit 8, NOT DECIDED (stopped)" "[ $RC = 8 ] && ! grep -q 'server g2a[0-9]*-sqX ' $O/summary.txt && [ \$(nend) = 1 ] && grep -q '^STOPPED by the priority rule' $O/result.txt && [[ \"\$(V)\" == '2A NOT DECIDED (stopped'* ]]"

setup; run KE MOCK_KERR_AT=-sqX
chk "KE a kernel error during sqX: the engine killed at once, exit 3, no later start, the daily back, the marker kept, NOT DECIDED (stopped)" "[ $RC = 3 ] && ! alive $M/kerr-engine.pid && [ -e $M/out-KE/kerr.seen ] && ! grep -q 'server g2a[0-9]*-sqR2 ' $O/summary.txt && [ \$(nend) = 1 ] && [ -s $M/kernel_error ] && grep -q '^KERNEL ERROR during the gap - stopped at once, the daily back on 8080 (it answers now); kwatch not cleared' $O/result.txt && [[ \"\$(V)\" == '2A NOT DECIDED (stopped'* ]]"
setup; run KX MOCK_KERR_E7=p216a
chk "KX a kernel error during exact7 p216a: exit 3, no guards gate, no long40 / sampled start, end once" "[ $RC = 3 ] && ! grep -q '^guards ' $O/gates.txt && ! grep -q '4 KL: pf_yardstick' $O/summary.txt && ! grep -q 'server g2a' $O/summary.txt && [ \$(nend) = 1 ] && [[ \"\$(V)\" == '2A NOT DECIDED (stopped'* ]]"
setup; run KA MOCK_KFAIL_AT=g2a-after
chk "KA the kernel check after the daily came back fails: end once, the CPU checks and decide ran, exit 3, NOT DECIDED (stopped, fixtures)" "[ $RC = 3 ] && [ \$(nend) = 1 ] && grep -q '^KERNEL ERROR after the gap.*the daily back on 8080 (it answers now)' $O/result.txt && [ \"\$(V)\" = '2A NOT DECIDED (stopped, fixtures)' ] && grep -q '^lossless PASS' $O/gates.txt"
setup; run N MOCK_ENGINES_LEFT=1
chk "N engines left after 8080 stopped: exit 5, the gap closed, nothing measured" "[ $RC = 5 ] && [ \$(nbeg) = 1 ] && [ \$(nend) = 1 ] && grep -q '^not run: engines still running after 8080 stopped' $O/result.txt && ! grep -q 'exact7 g2a' $O/summary.txt"
setup; run K2 MOCK_END_FAIL=1
chk "K2 port_gap4.sh end fails: exit 4, an alert, the decision written" "[ $RC = 4 ] && grep -q '^port_gap4.sh end FAILED' $O/result.txt && [ -s $O/decision.txt ] && grep -q 'would alert: v0.2.16 gate 2A: 8080 not back' $O/summary.txt"
setup; bgrun T $O/summary.txt 'server g2a[0-9]+-sqR1 ' MOCK_SLEEP_AT=-sqR1 MOCK_SLEEP_S=4
chk "T a signal during a server run: exit 7, INTERRUPTED, the gap may still be open, no end, 8080's state named" "[ $RC = 7 ] && grep -q '^INTERRUPTED: the gap may still be open (tmp/port-gap.lockpid): close it with work/r22/port_gap4.sh end; 8080 is' $O/result.txt && [ \$(nend) = 0 ] && [ ! -e $M/driver.pid ]"
setup

# ---------------------------------------------------------------- the starter against a stub driver
ST=$M/starter
cat > $ST/drv.sh <<'EOF'
#!/bin/bash
# stub driver: MODE busy1 (busy once, then done), hold, busy, noresult, engines, other
ST=__ST__
n=$(( $(cat $ST/count 2> /dev/null || echo 0) + 1 )); echo $n > $ST/count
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
sha() { sha256sum "$1" | cut -c1-12; }
srun() {   # srun NAME MODE [VAR=VALUE ...]: the starter with its test overrides -> rc in RC
  local n=$1 mode=$2; shift 2
  rm -f $ST/count $ST/result.txt $ST/notify.log $ST/starter.log; echo $mode > $ST/mode; rm -rf $ST/copies
  env GTS_DRIVER=$ST/drv.sh GTS_BUILD_UNITS="g2a-mock-no-such-unit g2a-mock-no-such-unit2" GTS_LOCKPID=$M/lockpid GTS_LOG=$ST/starter.log \
      GTS_COPIES=$ST/copies GTS_RESULT=$ST/result.txt GTS_POLL_S=1 GTS_RETRY_S=1 GTS_SETTLE_S=0 GTS_NOTIFY=$ST/notify.sh \
      "$@" timeout 120 bash $GD/gate-start.sh > $ST/$n.out 2>&1; RC=$?
  cp $ST/starter.log $ST/$n.log 2> /dev/null
  echo "--- starter $n: rc $RC"
}
Q=$WS/work/r23/sampled-qwen
ready() { echo "reviewed by mock: sha256 $(sha $ST/drv.sh), rules $(sha $GD/gate0216s2a_rules.py), mkcfg $(sha $GD/make_configs0216s2a.py), spec $(sha $GD/spec-s2a.json), switch $(sha $WS/work/r23/switch-gap/switch_rules.py), ru $(sha $WS/work/r23/port0211_rules.py), g17 $(sha $WS/work/r22/g17_rules.py), sq $(sha $Q/sq.py), sqstat $(sha $Q/sq_stat.py), sqclient $(sha $Q/sq_client.py), s1 $(sha $WS/results/r25/port0216/r25-port0216-s1.json), s2 $(sha $S2REAL), starter $(sha $GD/gate-start.sh)" > $ST/drv.sh.ready; }
setup; rm -f $ST/drv.sh.ready; srun S1 busy1
chk "S1 no .ready -> exit 6, an alert, no try" "[ $RC = 6 ] && grep -q 'v0.2.16 gate 2A not started' $ST/notify.log && [ ! -e $ST/count ]"
setup; ready; sed -i 's/, spec [0-9a-f]*//' $ST/drv.sh.ready; srun S1b busy1
chk "S1b a .ready without the spec's sha -> exit 6, no try" "[ $RC = 6 ] && [ ! -e $ST/count ]"
setup; ready; sed -i 's/, s2 [0-9a-f]*//' $ST/drv.sh.ready; srun S1c busy1
chk "S1c a .ready without the stage-2 config's sha -> exit 6, no try" "[ $RC = 6 ] && [ ! -e $ST/count ]"
setup; ready; sed -i 's/, sq [0-9a-f]*//' $ST/drv.sh.ready; srun S1e busy1
chk "S1e a .ready without sq.py's sha (sqstat / sqclient still there) -> exit 6, no try" "[ $RC = 6 ] && [ ! -e $ST/count ]"
setup; ready; sed -i 's/, starter [0-9a-f]*//' $ST/drv.sh.ready; srun S1d busy1
chk "S1d a .ready without the starter's own sha -> exit 6, no try" "[ $RC = 6 ] && [ ! -e $ST/count ]"
setup; ready; sleep 600 > /dev/null 2>&1 < /dev/null & SP=$!; echo $SP > $M/lockpid; ( sleep 3; kill $SP; rm -f $M/lockpid ) & srun S2 busy1
chk "S2 waited for the open gap to close, busy once, then done: 2 tries, exit 0" "[ $RC = 0 ] && [ \$(cat $ST/count) = 2 ] && grep -q 'a gap open: yes' $ST/S2.log && [ \$(ls $ST/copies | wc -l) = 2 ]"
setup; ready; srun S3 hold
chk "S3 the priority hold is final: 1 try, exit 8" "[ $RC = 8 ] && [ \$(cat $ST/count) = 1 ] && grep -q 'priority rule (final' $ST/S3.log"
setup; ready; srun S4 busy GTS_RETRY_FOR_S=4
chk "S4 busy past the retry window: exit 1, an alert, more than 1 try" "[ $RC = 1 ] && [ \$(cat $ST/count) -ge 2 ] && grep -q 'stayed busy' $ST/notify.log"
setup; ready; srun S5 noresult
chk "S5 the driver ended without a result line: exit 3, an alert, no retry" "[ $RC = 3 ] && [ \$(cat $ST/count) = 1 ] && grep -q 'without a result' $ST/notify.log"
setup; ready; srun S7 engines
chk "S7 engines left after 8080 stopped (exit 5): an alert, no retry" "[ $RC = 5 ] && [ \$(cat $ST/count) = 1 ] && grep -q 'v0.2.16 gate 2A not run' $ST/notify.log"
setup; ready; srun S8 other
chk "S8 another driver instance (exit 9): an alert, no retry" "[ $RC = 9 ] && [ \$(cat $ST/count) = 1 ] && grep -q 'another gate-2A driver is running' $ST/notify.log"
setup; ready; srun S9 busy1 GTS_TEST_CORRUPT_SNAPSHOT=1
chk "S9 a snapshot that is not the reviewed file: exit 6, no try" "[ $RC = 6 ] && [ ! -e $ST/count ] && grep -q 'snapshot is not the reviewed file' $ST/notify.log"
setup; ready; echo "edited" >> $ST/drv.sh; srun S6 busy1
chk "S6 a driver edited after its review -> exit 6, no try" "[ $RC = 6 ] && [ ! -e $ST/count ]"
setup

echo "--- A decision.txt (first 12 lines, cut)"; head -12 $M/out-A/decision.txt | cut -c1-300
echo "--- A result.txt"; cut -c1-400 $M/out-A/result.txt
echo "gap-mock-test: $NCHK checks, $([ $F = 0 ] && echo 'ALL CHECKS PASSED' || echo 'FAILED')"
exit $F
