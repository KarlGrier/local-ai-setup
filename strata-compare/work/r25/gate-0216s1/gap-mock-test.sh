#!/bin/bash
# gap-mock-test.sh - runs gap-gate0216s1.sh --mock against stubs under work/r25/gate-0216s1/scratch/mock, and the starter
# gate-start.sh against a stub driver, and checks their outputs (work/r23/gate-0213/gap-mock-test.sh's form, copied, then
# changed). Every tool the driver calls is a stub there (with_server.sh, exact7.sh, kcheck.sh, guard.py, srv.sh, stopmon.sh,
# port_gap4.sh (it runs PG_MAY_START as the real one does), pf_yardstick.py, kernel_rule2 / 3, gap9_verdicts.py,
# patchtest.sh, nvidia-smi, ctest, node, the serve suites, pr_rules.py's ctestsplit / parity, basalt_fix_rules.py's envcli,
# port0211_rules.py's envcheck, the unit-test programs, confirm_client.py, cold_client.py); the driver's mock mode skips the
# real preflight / file / engine / tree checks, never kills a real process, never queries the GPU and writes no NOTES.md /
# alert / ntfy. The rules run for real: gate0216s1_rules.py (armenv on the stubs' fake /proc readings, pins, window on a
# mock clock and state file, startlines, e7outs, e7ref, decide on the stubs' outputs: the decode starts' engine logs are
# gap GBAL's stored base starts, results/r24/gaps/GBAL/req/FB1-4), make_configs0216s1.py (into the mock's folder, --no-sha,
# from a pinned copy of the stage-1 config), cold_client.py plan, switch_rules.py startline, port0211_rules.py e7gate /
# fence4 (the port's real parser, read only) / lost / pcie, afetch_rules.py priority (on a mock state file). Fake engines
# are copies of sleep named g15mock-eng (never strata*), stopped by the test. Nothing outside scratch/mock is written (the
# configs, the stored results and the trees are only read). Exit 0 = every check passed.
set -u -o pipefail
WS=/home/USER/ai-speed-testing/strata-compare; GD=$WS/work/r25/gate-0216s1; M=$GD/scratch/mock
STAMP=$GD/scratch/mock-start.stamp; touch $STAMP   # (11-19: the real gate's own engine logs exist now; the check is 'not written by the mock')
P=$WS/.venv/bin/python; PY="$P -I -B"
GBAL=$WS/results/r24/gaps/GBAL; S1REAL=$WS/results/r25/port0216/r25-port0216-s1.json; S1OLD=$S1REAL.before-pins   # (the real config: the PASS case; the old draft: the FAIL case)
rm -rf $M; mkdir -p $M/bin $M/lib $M/kr $M/fr $M/ru $M/clients $M/logs $M/slogs $M/prof $M/starter $M/y8 $M/y16/x28h $M/tree/build-r25-tests
# ---------------------------------------------------------------- the stubs
cat > $M/bin/mockeng.py <<'EOF'
# mockeng.py (gap-mock-test.sh only): the stub clients' records and log lines
import json, os, re, sys
from pathlib import Path
M = Path(__file__).resolve().parents[1]
GBAL = Path("/home/USER/ai-speed-testing/strata-compare/results/r24/gaps/GBAL/req")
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
if cmd == "decode":                 # decode OUTDIR: GBAL's stored base start FBk as this start's (gen ms x MOCK_DEC_<tag|arm>)
    out = Path(a[0]); tag = out.name; k = {"B1": 1, "B4": 2, "B5": 3, "B8": 4, "P2": 1, "P3": 2, "P6": 3, "P7": 4, "PV": 1}[tag]   # (both arms: FB1-4)
    f = float(os.environ.get(f"MOCK_DEC_{tag}", os.environ.get(f"MOCK_DEC_{tag[0]}", "1.0")))
    t = (GBAL / f"FB{k}" / "engine.out").read_text(errors="replace")
    t = re.sub(r"(\d+) generated in (\d+) ms", lambda m: f"{m.group(1)} generated in {round(int(m.group(2)) * f)} ms", t)
    if os.environ.get("MOCK_ADM0_AT") == tag:   # (the fetch tier unexercised in this start)
        t = re.sub(r"strata serve: fetch: \d+ admissions", "strata serve: fetch: 0 admissions", t)
    out.mkdir(parents=True, exist_ok=True)
    (out / "engine.out").write_text(t)
    names = ("think-s1", "code-s1", "W3-s1", "R1-s1", "R4-s1", "R4-s2")
    (out / "rec.jsonl").write_text("".join(json.dumps({"name": n, "ids": [1, 2, 3], "finish": "stop", "completion_tokens": 512,
        "eng_runs_seen": 2 if n == "R1-s1" else 1, "continuation": n == "R1-s1", "think_limit": 3072 if n == "R1-s1" else None})
        + "\n" for n in names))
    append(elog, t)
    append(slog, "".join("[strata] done: 512 tokens in 4 s (128.0 tok/s) (stop, cancel=False)\n" for _ in names))
    if os.environ.get("MOCK_LOST_AT") and lab.endswith(os.environ["MOCK_LOST_AT"]):
        append(slog, "[strata] a request ended without an answer and without a finish reason; it is answered as an error\n")
    print(f"done: 6 of 6 requests (main), decode x {f} (mock)")
elif cmd == "cold":                 # cold OUTDIR SIZE: one cold record (rate x MOCK_CP_<arm>_<size>, TTFT / that factor)
    out, size = Path(a[0]), a[1]; tag = out.name; arm = re.match(r"c\d+([BP])(\d)", tag).group(1); k = int(tag[-1])
    base = {"16k": (4200.0, 4.0, 16100), "128k": (3900.0, 33.5, 128400), "200k": (3800.0, 53.0, 200300)}[size]
    f = float(os.environ.get(f"MOCK_CP_{arm}_{size}", "1.0")) * (1.0 + 0.002 * (k - 2))
    rate, ttft, n = base[0] * f, base[1] / f, base[2]
    out.mkdir(parents=True, exist_ok=True)
    rec = {"name": f"cold-{size}", "size": size, "finish": "stop", "ttft_s": round(ttft, 3), "prompt_tok_s": round(rate, 2), "cold": True,
           "eng": {"prompt": n, "reused": 0, "read": n, "read_ms": round(1000 * n / rate)}, "answer_ok": True}
    (out / "rec.jsonl").write_text(json.dumps(rec) + "\n")
    append(elog, f"strata serve: prompt {n} tokens = 0 reused + {n} read in {round(1000 * n / rate)} ms ({rate:.1f} tok/s), 8 generated in 80 ms (100.0 tok/s), drafts accepted 4 of 8, 0 checkpoints, 3 windows, 2.67 drafts per window\n")
    append(slog, "[strata] done: 8 tokens in 1 s (8.0 tok/s) (stop, cancel=False)\n")
    print(f"  cold-{size}: {n} prompt, TTFT {ttft:.2f} s, {rate:.0f} tok/s (mock)")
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
fake() { $M/engines/$1/g15mock-eng 600 > /dev/null 2>&1 < /dev/null & echo $! >> $M/fake.pids; echo $!; }   # a fake engine (never named strata*)
$P -I -B - "$CFG" "$L" <<'PYEOF'
import json, os, sys
from pathlib import Path
cfg_path, lab = sys.argv[1], sys.argv[2]
M = Path(os.environ["SLOG"]).parents[1]
cfg = json.loads(Path(cfg_path).read_text())
env = dict(cfg.get("env", {}))
sha = "153ce47d3ef0" if "engine-r23afetch" in cfg["exe"] else os.environ.get("MOCK_P_SHA", "abcdefabcdef") if "engine-r25p0216" in cfg["exe"] else "?"
(M / "engine-env.json").write_text(json.dumps({"procs": [{"pid": 4242, "env": env, "sha12": sha, "parent_env": dict(env),
    "parent_argv": ["python", cfg["server"], "--engine", "strata", "--config", os.path.abspath(cfg_path)]}]}))
with open(cfg["log"], "a") as f:
    f.write("strata verify: the doorbell writes the CPU pool's Q8_K rows (mock)\nstrata mtp: EXACT speculative sampling on (mock)\n"
            "strata: cumulative draft length ON (mock)\nstrata: the cost gate prices draft steps 1-7 (mock)\n")
    if env.get("STRATA_ADAPT_FETCH") == "2":
        f.write("strata serve: STRATA_ADAPT_FETCH=2: the PCIe share takes each layer's most-routed misses (mock)\n")
    if os.environ.get("MOCK_UNWANTED_AT") and lab.endswith(os.environ["MOCK_UNWANTED_AT"]):
        f.write("NVIDIA: --prefill auto may take chunks up to 32768 (mock: the 026 switch lost)\n")
    if env.get("STRATA_ADAPT_FETCH_VERIFY") == "1":   # (the read-back start: MOCK_RB=diff / none)
        rb = os.environ.get("MOCK_RB", "ok")
        n = 0 if rb == "none" else 340
        f.write(f"strata serve: fetch verify: {n} admitted slots read back, {2 if rb == 'diff' else 0} differ, 0 also on a helper, 0 slots not unique, 0 pending-copy targets\n")
        if rb == "diff":
            f.write("strata serve: FETCH VERIFY layer 12 expert 77 slot 1031: 4096 bytes differ (mock)\n")
        f.write("strata serve: res check: 256 windows, 0 with mismatches (0 entries), 0 layer-windows with CPU experts and no activation published\n")
PYEOF
echo "server ready (mock: guard pid 1, server pid 2) load_time_s 1.0"
echo "engine pid 4242 pinned/locked: mock"
[ -n "${MOCK_SLEEP_AT:-}" ] && [[ $L == *"$MOCK_SLEEP_AT" ]] && sleep ${MOCK_SLEEP_S:-4}
if [ -n "${MOCK_SWAP_AT:-}" ] && [[ $L == *"$MOCK_SWAP_AT" ]]; then   # an engine of the gap with VmSwap 2048 kB for 1.5 s
  fp=$(fake engine-r25p0216); echo 2048 > $M/vmswap.kB; sleep 1.5; rm -f $M/vmswap.kB; kill $fp 2> /dev/null; wait $fp 2> /dev/null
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
  fake engine-r25p0216 > $M/kerr-engine.pid; echo "Xid 79 (mock): GPU has fallen off the bus" > $M/kernel_error; sleep 1.5
fi
bash -c "$*"
[ -n "${MOCK_LEFTOVER_AT:-}" ] && [[ $L == *"$MOCK_LEFTOVER_AT" ]] && touch $M/leftover
[ -n "${MOCK_FATAL_AT:-}" ] && [[ $L == *"$MOCK_FATAL_AT" ]] && echo "[strata] the engine had stopped (exit code 139); it starts again" >> $SLOG
echo "=== mock $L done"
EOF
cat > $M/lib/exact7.sh <<'EOF'
#!/bin/bash
# mock exact7.sh LABEL CFG (PIN_CACHE, REF): MOCK_E7_<name> of 7 identical (default 7), slots MATCHED; the prof files the
# driver reads (x-math with the patch-guard line; every item's .out and .err); MOCK_KERR_E7=<name>: a kernel error
M=$(dirname $(dirname $(readlink -f $0)))
L=$1; n=${L##*-}; v=MOCK_E7_$n; k=${!v:-7}
[ "${MOCK_E7_SLEEP_AT:-}" = "$n" ] && sleep ${MOCK_E7_SLEEP_S:-20}
if [ "${MOCK_KERR_E7:-}" = "$n" ]; then
  : > $M/prof/$L-x-math.out
  $M/engines/engine-r25p0216/g15mock-eng 600 > /dev/null 2>&1 < /dev/null & echo $! >> $M/fake.pids; echo $! > $M/kerr-engine.pid
  echo "Xid 79 (mock): during exact7 $n" > $M/kernel_error; sleep 3
fi
g="strata patch guards: 6 checked, 0 off [spec_exact side_mixer router_q8k qsa_split_attn draft_cum gr_fork]"
[ "${MOCK_GUARDS_OFF:-0}" = 1 ] && g="strata patch guards: 6 checked, 1 off [gr_fork: off]"
for it in x-math s-math x-code s-code x-p2000 x-32k x-112k; do
  echo "output : 1 2 3 $it" > $M/prof/$L-$it.out; printf 'expert cache 2500 slots\nCUDA1: 3300 additional experts\n' > $M/prof/$L-$it.err
done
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
printf '#!/bin/bash\necho "lossless cfg: PASS (tail skip 0, mock); log clean"\n' > $M/lib/patchtest.sh
cat > $M/kr/port_gap4.sh <<'EOF'
#!/bin/bash
# mock port_gap4.sh begin WHAT | end: PG_MAY_START right before the lock (its "no" = exit 75, no lock), a lock holder (sleep), the hold
M=$(dirname $(dirname $(readlink -f $0)))
case $1 in
  begin) echo "begin $2" >> $M/pg4.log
         if [ -n "${PG_MAY_START:-}" ]; then
           [ -n "${MOCK_BEGIN_NOW:-}" ] && export G15_NOW="$MOCK_BEGIN_NOW" WORKWIN_NOW="$MOCK_BEGIN_NOW"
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
import json, sys
from pathlib import Path
out = Path(sys.argv[3]); out.mkdir(parents=True, exist_ok=True)
for i in range(40):
    (out / f"first.{i}").write_bytes(b"mock logits %d\n" % i)
(out / "index.json").write_text(json.dumps({"prompts": 40}))
print("pf_yardstick: 40 prompts (mock)")
EOF
printf 'import os\nprint("p215   top-1 agreement 40/40, changed picks 0 (mock) -> " + os.environ.get("MOCK_KL2", "PASS"))\n' > $M/kr/kernel_rule2.py
printf 'import os\nprint("p215   KL mean 0.0001 p90 0.0002 NLL +0.0001 (mock) -> " + os.environ.get("MOCK_KL3", "PASS"))\n' > $M/kr/kernel_rule3.py
printf 'import os\nprint("continuations: " + ("3 hits, 1 misses" if os.environ.get("MOCK_CONT_MISS") == "1" else "4 hits, 0 misses"))\n' > $M/kr/gap9_verdicts.py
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
printf 'import subprocess, sys\nfrom pathlib import Path\nM = Path(__file__).resolve().parents[1]\nsys.exit(subprocess.call([sys.executable, "-I", "-B", str(M / "bin/mockeng.py"), "decode", sys.argv[2]]))\n' > $M/clients/confirm_client.py
printf 'import subprocess, sys\nfrom pathlib import Path\nM = Path(__file__).resolve().parents[1]\na = sys.argv[1:]\nsys.exit(subprocess.call([sys.executable, "-I", "-B", str(M / "bin/mockeng.py"), "cold", a[1], a[a.index("--size") + 1]]))\n' > $M/clients/cold_client.py
cat > $M/bin/nvidia-smi <<'EOF'
#!/bin/bash
M=$(dirname $(dirname $(readlink -f $0))); n=$(( $(cat $M/nvsmi.count 2> /dev/null || echo 0) + 1 )); echo $n > $M/nvsmi.count
exit 0
EOF
printf '#!/bin/bash\necho "100%% tests passed, 0 tests failed out of 2 (mock ctest $*)" \nexit 0\n' > $M/bin/ctest
printf '#!/bin/bash\nexit 0\n' > $M/bin/node
cat > $M/bin/servetests <<'EOF'
#!/bin/bash
# mock serve suite TREE: stock (strata-v0216stock) fails test_hip_ordinal; the port fails only it too (MOCK_SERVE_NEW=1: and test_k2)
case $1 in
  *strata-v0216stock) printf 'test_a (serve.test_server.T) ... ok\nFAIL: test_hip_ordinal (serve.test_server.T)\n----\nRan 1500 tests in 600s\n\nFAILED (failures=1, skipped=17)\n';;
  *) printf 'test_k1 (serve.test_keep_live.T) ... ok\ntest_k2 (serve.test_keep_live.T) ... ok\ntest_h1 (serve.test_thinking_hold.T) ... ok\ntest_w (serve.test_web_app.T) ... ok\nFAIL: test_hip_ordinal (serve.test_server.T)\n'
     [ "${MOCK_SERVE_NEW:-0}" = 1 ] && printf 'FAIL: test_k2 (serve.test_keep_live.T)\n'
     printf -- '----\nRan 1530 tests in 610s\n\nFAILED (failures=1, skipped=17)\n';;
esac
EOF
for n in spec_verify_parity spec_proposal_parity patch_guard_test gr_parity prefill_fused_iq_test kv_host_dma_parity; do
  printf '#!/bin/bash\n# mock unit test %s: exit MOCK_UT_%s (default 0)\nv=MOCK_UT_%s; echo "%s (mock): $*"; exit ${!v:-0}\n' $n $n $n $n > $M/tree/build-r25-tests/$n
done
chmod +x $M/lib/*.sh $M/kr/*.sh $M/bin/nvidia-smi $M/bin/ctest $M/bin/node $M/bin/servetests $M/tree/build-r25-tests/*
for d in engine-r23afetch engine-r25p0216 engine-v0216stock; do mkdir -p $M/engines/$d; cp /bin/sleep $M/engines/$d/g15mock-eng; done
for x in ref unfused cpushare; do mkdir -p $M/y8/$x; echo '{}' > $M/y8/$x/index.json; done
for i in $(seq 0 39); do printf 'mock logits %d\n' $i > $M/y16/x28h/first.$i; done; echo '{}' > $M/y16/x28h/index.json
echo '{"plan": "confirm0213 (mock)", "main": ["think-s1", "code-s1", "W3-s1", "R1-s1", "R4-s1", "R4-s2"], "requests": []}' > $M/reqplan.json
# (review 11-18: the real stage-1 config carries the pins now - the PASS cases use it as it is; PN uses the old draft)
NPIN=$($P -I -B -c "import importlib.util as u; s = u.spec_from_file_location('r', '$GD/gate0216s1_rules.py'); m = u.module_from_spec(s); s.loader.exec_module(m); print(len(m.pins15()) + len(m.ARG_PINS))")
NKEY=$($P -I -B -c "import importlib.util as u; s = u.spec_from_file_location('r', '$GD/gate0216s1_rules.py'); m = u.module_from_spec(s); s.loader.exec_module(m); print(len(m.KEYS))")
STAGE2=$($P -I -B -c "import importlib.util as u; s = u.spec_from_file_location('r', '$GD/gate0216s1_rules.py'); m = u.module_from_spec(s); s.loader.exec_module(m); print(m.STAGE2_LINE)")
CLEAR='{"repos": {"Qwen/Qwen4-Flash": {"kind": "Flash", "access": {"private": false, "gated": "manual"}, "weights": {"model-00001.safetensors": 1}}}, "polls": 3, "last_poll": "mock"}'

# ---------------------------------------------------------------- the driver scenarios
F=0; NCHK=0
chk() { NCHK=$((NCHK + 1)); if eval "$2"; then echo "  ok   $1"; else echo "  FAIL $1"; F=1; fi; }
O=$M/out
setup() {   # a clean mock state (the watch state CLEAR, no gap open, no hold, no hooks left)
  [ -s $M/lockpid ] && kill $(cat $M/lockpid) 2> /dev/null
  for fp in $(cat $M/fake.pids 2> /dev/null); do kill $fp 2> /dev/null; done
  rm -f $M/pg4.log $M/lockpid $M/hold $M/engine-env.json $M/leftover $M/nvsmi.count $M/wdg.log $M/gate0216s1-priority-done $M/driver.pid
  rm -f $M/fake.pids $M/*-engine.pid $M/kernel_error $M/vmswap.kB $M/memav.GB $M/paid-env-*.txt $M/vmstat $M/swapused.MB
  rm -rf $M/logs $M/slogs $M/prof $M/rb-cache $O; mkdir -p $M/logs $M/slogs $M/prof
  echo "$CLEAR" > $M/state.json; echo '[]' > $M/ww.json
}
run() {   # run NAME [VAR=VALUE ...]: the driver in mock mode -> $M/NAME.out, rc in RC
  local n=$1; shift
  env "$@" timeout 900 bash $GD/gap-gate0216s1.sh --mock > $M/$n.out 2>&1; RC=$?
  rm -rf $M/out-$n; cp -r $O $M/out-$n 2> /dev/null
  echo "--- scenario $n: driver rc $RC"
}
bgrun() {   # bgrun NAME WAITFILE PATTERN [VAR=VALUE ...]: the driver in the background; TERM once PATTERN shows in WAITFILE
  local n=$1 wf=$2 pat=$3 i; shift 3
  env "$@" bash $GD/gap-gate0216s1.sh --mock > $M/$n.out 2>&1 & local dp=$!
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
DRV=$GD/gap-gate0216s1.sh

# U: an unknown argument runs nothing - the check itself and its place (the first command)
sed -n '1,/^case \${1:-} in/p' $DRV > $M/argcheck.sh; echo 'echo PAST-THE-CHECK' >> $M/argcheck.sh
chk "U --bogus: exit 2, nothing after the check" "bash $M/argcheck.sh --bogus > $M/U.out 2>&1; [ \$? = 2 ] && ! grep -q PAST $M/U.out && grep -q 'nothing run' $M/U.out"
chk "U the check is the driver's first command (only set / exec / WS= before it)" "[ -z \"\$(sed -n '1,/^case \${1:-} in/p' $DRV | grep -vE '^#|^\$|^set -u -o pipefail\$|^exec 8>&- 9>&-|^WS=|^case ')\" ]"
chk "U no cd command in the shell scripts (driver, starter, stock recipe), no os.chdir in the Python files, no /tmp path in any" "! grep -nE '(^[[:space:]]*|[;&|(][[:space:]]*)cd [\$/A-Za-z~]' $DRV $GD/gate-start.sh $WS/results/r25/port/build-v0216stock.sh && ! grep -n 'os.chdir' $GD/gate0216s1_rules.py $GD/make_configs0216s1.py $GD/cold_client.py && ! grep -nE '[ =\"]/tmp/' $DRV $GD/gate0216s1_rules.py $GD/make_configs0216s1.py $GD/cold_client.py $GD/gate-start.sh $WS/results/r25/port/build-v0216stock.sh"

setup; sleep 0 & wait $!; echo $! > $M/driver.pid   # (a stale pid file: a dead pid)
run A MOCK_SELFTEST=1 MOCK_PUSHOUT_AT=-B1
chk "A exit 0, result DONE, a stale pid file taken over and gone at the exit" "[ $RC = 0 ] && grep -q '^DONE (measurements only, nothing switched' $O/result.txt && [ ! -e $M/driver.pid ]"
chk "A verdict: STAGE 1 DONE - decode at least as fast / DECODE P AT LEAST AS FAST / PREFILL_V2 DROP / the stage-2 line (B = P: the same stored starts); never 'PASS' on line 1" "[ \"\$(V)\" = 'STAGE 1 DONE - decode at least as fast' ] && [ \"\$(V2)\" = 'DECODE P AT LEAST AS FAST' ] && [ \"\$(V3)\" = 'PREFILL_V2 DROP' ] && [ \"\$(V4)\" = \"$STAGE2\" ]"
chk "A the window line, the rules' selftest, cfg, the pins ($NPIN + keys) on the REAL stage-1 config and PH, fence4 on the port's own parser, the plans and rules.txt - all before begin" "b=\$(line_of $O/summary.txt 'mock port_gap4: gap open'); for p in 'the working window: a 170-min run' 'gate0216s1 selftest: [0-9]* checks, 0 failure' 'CONFIG CHECK OK' 'four-backtick fence' 'cold plan: COLD PLAN OK' 'rules frozen' 'the working window: a 130-min run'; do x=\$(line_of $O/summary.txt \"\$p\"); [ -n \"\$x\" ] && [ \$x -lt \$b ] || exit 1; done; grep -q '^pins PASS r25-port0216-s1.json: all $NPIN pins and all $NKEY keys' $O/gates.txt && grep -q '^pins_h PASS PH.json: all $NPIN pins' $O/gates.txt && grep -q '^fence4 PASS' $O/gates.txt && grep -q '^buildopts PASS' $O/gates.txt"
chk "A the CPU tests before begin: cpu_tests, servetests (the port's failures within stock's), keep_live, thinking_hold PASS; node INFO" "b=\$(line_of $O/summary.txt 'mock port_gap4: gap open'); x=\$(line_of $O/summary.txt 'servetests: the port:'); [ -n \"\$x\" ] && [ \$x -lt \$b ] && for k in cpu_tests servetests keep_live thinking_hold; do grep -q \"^\$k PASS\" $O/gates.txt || exit 1; done; grep -q '^node INFO' $O/gates.txt"
chk "A port_gap4 begin once, end once; the gap closed" "[ \$(nbeg) = 1 ] && [ \$(nend) = 1 ] && [ ! -e $M/lockpid ] && [ ! -e $M/hold ]"
chk "A the order: unit tests; exact7 s215 p215off p215a p215b; long40; 18 cold starts in turned order; the read-back start PV; decode B1 P2 P3 B4 B5 P6 P7 B8" "grep -oE '2 the GPU unit tests|exact7 g15[0-9]+-[a-z0-9]+ \(|4 KL: pf_yardstick|server g15[0-9]+-[A-Za-z0-9]+ ' $O/summary.txt | sed -E 's/^exact7 g15[0-9]+-([a-z0-9]+) \(/\1/; s/^server g15[0-9]+-//; s/ \$//; s/^4 KL.*/pfy/; s/^2 the GPU.*/ut/' | tr '\n' ',' | grep -qx 'ut,s215,p215off,p215a,p215b,pfy,c16B1,c16P1,c128B1,c128P1,c200B1,c200P1,c16P2,c16B2,c128P2,c128B2,c200P2,c200B2,c16B3,c16P3,c128B3,c128P3,c200B3,c200P3,PV,B1,P2,P3,B4,B5,P6,P7,B8,'"
chk "A the unit tests: 5 required PASS with their args (patch_guard_test GGUF + MTP, gr_parity --selftest, prefill_fused_iq_test --edge --no-timing, not --v2), kv_host_dma_parity INFO-gated PASS" "for n in spec_verify_parity spec_proposal_parity patch_guard_test gr_parity prefill_fused_iq_test kv_host_dma_parity; do grep -q \"^ut_\$n PASS\" $O/gates.txt || exit 1; done; grep -q 'gr_parity (mock): --selftest' $O/ut/direct-gr_parity.log && grep -q 'prefill_fused_iq_test (mock): --edge --no-timing\$' $O/ut/direct-prefill_fused_iq_test.log && grep -q 'patch_guard_test (mock): mock.gguf .*mtp/rt' $O/ut/direct-patch_guard_test.log"
chk "A exactness: e7_release, guards (6 checked, 0 off), e7_repeat PASS; e7_vs_x28h INFO against the stored g1311101804-x28h; e7ref.json written (the port's new reference)" "for k in e7_release guards e7_repeat; do grep -q \"^\$k PASS\" $O/gates.txt || exit 1; done; grep -q '^e7_vs_x28h INFO exact7 g15[0-9]*-p215a: 7/7' $O/gates.txt && grep -q 'REF=g1311101804-x28h\|against g1311101804-x28h' $O/summary.txt && [ -s $O/e7ref.json ] && grep -q '\"use\": \"exact7.sh REF=g15' $O/e7ref.json"
chk "A KL: env_pfy, kl2_p215, kl3_p215 PASS; logits INFO 0 of 40" "grep -q '^env_pfy PASS' $O/gates.txt && grep -q '^kl2_p215 PASS' $O/gates.txt && grep -q '^kl3_p215 PASS' $O/gates.txt && grep -q '^logits_vs_p028x INFO 0 of 40' $O/gates.txt"
chk "A every server start's env, armenv (the binary's sha, the fetch / read-back + INSTR keys) and fetch start line PASS: 27 starts = 81 gates; no void / foreign / fatal / rc / swap / mem" "[ \$(grep -cE '^(env|fenv|line)_(B[1458]|P[2367]|PV|c(16|128|200)[BP][123]) PASS' $O/gates.txt) = 81 ] && ! grep -qE '^(void|foreign|fatal|rc|swap|mem)_' $O/gates.txt && grep -q '^fenv_P2 PASS ARM ENV OK: 1 engine, binary abcdefabcdef' $O/gates.txt && grep -q '^fenv_PV PASS ARM ENV OK' $O/gates.txt && grep -q '^fenv_B1 PASS ARM ENV OK: 1 engine, binary 153ce47d3ef0' $O/gates.txt"
chk "A the read-back start PV: HOLDS (340 admissions checked, 0 differ), its line in the summary; every P decode start admitted, the B / P ratio INFO; the work-per-request INFO" "grep -q 'read-back: the read-back (PV): 340 admissions checked (an upper bound.*), 0 differ, 0 FETCH VERIFY lines, 0 residency mismatches .* -> HOLDS' $O/summary.txt && grep -q '^ADAPT_FETCH BESIDE THE HELPER (ff896ffa9, the read-back start PV): HOLDS' $O/decision.txt && grep -q '^FETCH ADMISSIONS (each counted P decode start must admit): PASS .*admissions per window B .* v P .* (P / B 1.00, INFO)' $O/decision.txt && grep -q 'WORK PER REQUEST (INFO, B v P.*R1-s1: tokens 512 v 512, passes 2.00 v 2.00, continued 1.00 v 1.00, think limit 3072 v 3072' $O/decision.txt"
chk "A the standing swap rule: B1's one push-out burst (the first swap-out episode) is logged only - info_swap_B1 INFO, no swap_B1" "grep -q '^info_swap_B1 INFO .*first swap-out episode' $O/gates.txt && ! grep -q '^swap_B1' $O/gates.txt"
chk "A after the gap: lossless, lost_answers, startlines_P (the stage-1 lines), cont_P PASS - after port_gap4.sh end" "for k in lossless lost_answers startlines_P cont_P; do grep -q \"^\$k PASS\" $O/gates.txt || exit 1; done; [ \$(line_of $O/summary.txt 'port_gap4.sh end: the daily back') -lt \$(line_of $O/summary.txt 'gate lossless PASS') ]"
chk "A the decision: the decode at slopes 2.30 / 3.03 / 4.20 with raw tok/s and both guards; the three prompt lines; the stage-2 line; NEXT stage 2 on Karl's OK" "grep -q 'slope 2.30: .* WITHIN NOISE; slope 3.03: .*; slope 4.20: ' $O/decision.txt && grep -q 'raw tok/s' $O/decision.txt && grep -q 'guards: tokens/window' $O/decision.txt && for s in 16k 128k 200k; do grep -q \"^PROMPT \$s (cold, B vs P): P AT LEAST AS FAST\" $O/decision.txt || exit 1; done; grep -q \"^$STAGE2\$\" $O/decision.txt && grep -q 'stage 2 may start on Karl.s OK' $O/decision.txt"
chk "A every test server got PAID_SEARCH_KIND=test and no run id; 27 servers" "for f in $M/paid-env-g15*.txt; do grep -qx 'PAID_SEARCH_KIND=test' \$f && ! grep -q 'PAID_SEARCH_RUN' \$f || exit 1; done; [ \$(ls $M/paid-env-g15*.txt | wc -l) = 27 ]"
chk "A the lock sweep before port_gap4.sh end; nothing to NOTES.md / ntfy / alert (mock), the ntfy note starts with DECODE; the engine logs only in scratch/mock; the GPU watch ran" "[ \$(line_of $O/summary.txt 'lock sweep before the end') -lt \$(line_of $O/summary.txt 'port_gap4.sh end: the daily back') ] && grep -q 'mock: would add to NOTES.md' $O/summary.txt && grep -q 'would send the ntfy note: v0.2.16 stage-1 gate done - DECODE P AT LEAST AS FAST | STAGE 1 DONE' $O/summary.txt && [ -s $M/logs/engine-g0216-P.log ] && ! [ $WS/logs/r25/gate0216s1/engine-g0216-P.log -nt $STAMP ] && [ \$(cat $M/nvsmi.count) -gt 30 ]"

setup; run D MOCK_DEC_P=1.02
chk "D P's decode 2 % slower per window: line 1 STOP AND REPORT (decode slower), DECODE STOP AND REPORT, the NEXT line" "[ $RC = 0 ] && [ \"\$(V)\" = 'STOP AND REPORT (decode slower)' ] && [ \"\$(V2)\" = 'DECODE STOP AND REPORT (decode slower)' ] && grep -q 'NEXT (Karl 11-18 item 5): STOP AND REPORT' $O/decision.txt && grep -q 'stage 2 does not start' $O/decision.txt"
setup; run CS MOCK_CP_P_128k=0.95 MOCK_UNWANTED_AT=-P2
chk "CS P 5 % slower at 128K and an unwanted start line on P2: PROMPT 128k P SLOWER, PREFILL_V2 PORT IT IN STAGE 2, STAGE 1 FAIL (startlines_P)" "grep -q '^PROMPT 128k (cold, B vs P): P SLOWER' $O/decision.txt && [ \"\$(V3)\" = 'PREFILL_V2 PORT IT IN STAGE 2' ] && [ \"\$(V)\" = 'STAGE 1 FAIL (startlines_P)' ]"
setup; run F1 MOCK_E7_p215off=6 MOCK_UT_gr_parity=1 MOCK_UT_kv_host_dma_parity=1
chk "F1 OFF 6/7 against stock and gr_parity rc 1 (kv_host_dma_parity rc 1: INFO): FAIL (ut_gr_parity, e7_release)" "[[ \"\$(V)\" == 'STAGE 1 FAIL ('* ]] && [[ \"\$(V)\" == *ut_gr_parity* ]] && [[ \"\$(V)\" == *e7_release* ]] && [[ \"\$(V)\" != *kv_host_dma* ]] && grep -q '(info) ut_kv_host_dma_parity: FAIL' $O/decision.txt"
setup; run F2 MOCK_E7_p215b=6 MOCK_E7_p215a=3
chk "F2 the port 6/7 against itself (and 3/7 against x28h: INFO): FAIL (e7_repeat), no e7ref.json, e7_vs_x28h INFO" "[ \"\$(V)\" = 'STAGE 1 FAIL (e7_repeat)' ] && [ ! -e $O/e7ref.json ] && grep -q '^e7_vs_x28h INFO exact7 g15[0-9]*-p215a: 3/7' $O/gates.txt"
setup; run F3 MOCK_SERVE_NEW=1 MOCK_FATAL_AT=-P2
chk "F3 a new serve-suite failure (test_keep_live) and an engine restart on P2: FAIL naming servetests, keep_live, fatal_P2; the gap still opened once" "[[ \"\$(V)\" == 'STAGE 1 FAIL ('* ]] && for x in servetests keep_live fatal_P2; do [[ \"\$(V)\" == *\$x* ]] || exit 1; done; [ \$(nbeg) = 1 ] && [ \$(nend) = 1 ] && grep -q 'STAGE 1 cannot PASS; the gap opens for the rest' $O/summary.txt"
setup; run RB MOCK_RB=diff MOCK_ADM0_AT=P6
chk "RB (ADAPT_FETCH beside the helper) PV's read-back finds 2 differing slots + a FETCH VERIFY line, and P6 admitted nothing: STAGE 1 FAIL (readback_PV) - correctness; admits_P not decided, named" "[ \"\$(V)\" = 'STAGE 1 FAIL (readback_PV)' ] && grep -q 'readback_PV: FAIL (correctness)' $O/decision.txt && grep -q '^ADAPT_FETCH BESIDE THE HELPER .*: BROKEN' $O/decision.txt && grep -q 'admits_P (admits_P: P6 admitted nothing' $O/decision.txt"
setup; run RN MOCK_RB=none
chk "RN PV read back nothing (0 admitted slots): STAGE 1 NOT DECIDED (readback_PV)" "[ \"\$(V)\" = 'STAGE 1 NOT DECIDED (readback_PV)' ]"
setup; run V MOCK_SWAP_AT=-P3 MOCK_MEMLOW_AT=-c200P1 MOCK_SWAPIN_AT=-c16P2
chk "V (the standing swap rule, the 12 GB floor) VmSwap during P3, a swap-in streak during c16P2, MemAvailable 9 GB during c200P1: swap_P3 / swap_c16P2 / mem_c200P1 FAIL, DECODE NOT DECIDED (3 of 4), STAGE 1 NOT DECIDED naming them" "grep -q '^swap_P3 FAIL VmSwap > 0 during P3: peak 2048 kB' $O/gates.txt && grep -q '^swap_c16P2 FAIL during c16P2: .*swap-ins in [0-9]* samples in a row, [0-9]* MB (the standing streak rule)' $O/gates.txt && grep -q '^mem_c200P1 FAIL .*MemAvailable 9 GB' $O/gates.txt && [[ \"\$(V2)\" == 'DECODE NOT DECIDED' ]] && [[ \"\$(V)\" == 'STAGE 1 NOT DECIDED ('*'swap_P3'* ]] && [[ \"\$(V)\" == *mem_c200P1* ]] && [[ \"\$(V)\" == *swap_c16P2* ]]"
setup; run NT MOCK_LIMIT_S=6 MOCK_SLEEP_AT=-c128B2 MOCK_SLEEP_S=20 MOCK_FAIL_AT=-P6
chk "NT c128B2 past its limit (6 s here) and P6's server never served: timeout_c128B2 / rc_P6 FAIL, no line_P6, the gap went on (B8 ran), NOT DECIDED, exit 0" "[ $RC = 0 ] && grep -q '^timeout_c128B2 FAIL .*ran past its limit of 6 s' $O/gates.txt && grep -q '^rc_P6 FAIL' $O/gates.txt && ! grep -q '^line_P6' $O/gates.txt && grep -q 'server g15[0-9]*-B8 ' $O/summary.txt && [[ \"\$(V)\" == 'STAGE 1 NOT DECIDED ('* ]] && [[ \"\$(V)\" == *timeout_c128B2* ]] && [[ \"\$(V)\" == *rc_P6* ]]"
setup; run DL G15_MAX_MIN=0
chk "DL a 0-min deadline: the gap opens and closes, every step skipped -> NOT DECIDED, end once" "[ $RC = 0 ] && [ \$(nbeg) = 1 ] && [ \$(nend) = 1 ] && [[ \"\$(V)\" == 'STAGE 1 NOT DECIDED ('* ]] && ! grep -q 'server g15' $O/summary.txt"

setup; run PN MOCK_S1=$S1OLD
chk "PN the old draft (.before-pins: no v0.2.13 pins, no WINDOW_WARM, no drafting / user_args keys): a hard refusal (exit 6) naming them, no begin" "[ $RC = 6 ] && [ \$(nbeg) = 0 ] && grep -qE \"the port's pins are not in the stage-1 config|the gate's configs do not check out\" $O/result.txt && grep -q 'STRATA_WINDOW_WARM' $O/gates.txt && grep -q 'drafting=None' $O/gates.txt"
setup; run SK MOCK_STOCK_MISSING=1
chk "SK the stock v0.2.16 engine missing: exit 6, no begin" "[ $RC = 6 ] && [ \$(nbeg) = 0 ] && grep -q 'engine-v0216stock/strata is missing' $O/result.txt"
setup; run PM MOCK_P_MISSING=1
chk "PM the port's engine missing: exit 6, no begin" "[ $RC = 6 ] && [ \$(nbeg) = 0 ] && grep -q 'engine-r25p0216/strata is missing' $O/result.txt"
setup; run MQ MOCK_MMQ_ON=1
chk "MQ a build with MMQ on: exit 6, no begin" "[ $RC = 6 ] && [ \$(nbeg) = 0 ] && grep -q 'not like-built stage-1 builds.*names STRATA_MMQ' $O/result.txt"
setup; run OQ MOCK_OWNQ_ON=1
chk "OQ a build with OWN_CPU_QUANT on: exit 6, no begin" "[ $RC = 6 ] && [ \$(nbeg) = 0 ] && grep -q 'not like-built stage-1 builds.*not STRATA_OWN_CPU_QUANT:BOOL=OFF' $O/result.txt"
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
setup; mkdir -p $O; echo keep > $O/marker; bash -c 'exec -a gap-gate0216s1-fake sleep 600' > /dev/null 2>&1 < /dev/null & FP=$!; sleep 0.3; echo $FP > $M/driver.pid
run I; kill $FP 2> /dev/null
chk "I a second instance exits 9 and touches nothing" "[ $RC = 9 ] && [ -s $M/out-I/marker ] && [ \"\$(cat $M/driver.pid)\" = $FP ] && [ \$(nbeg) = 0 ] && grep -q 'another gap-gate0216s1.sh (pid $FP) is running' $M/I.out"
rm -f $M/driver.pid
FIND='{"repos": {"unsloth/Qwen4-Flash-GGUF": {"kind": "Flash", "access": {"private": false, "gated": false}, "weights": {"a.gguf": 1}}}}'
setup; echo "$FIND" > $M/state.json; run H
chk "H the priority hold before the gap: exit 8, no begin" "[ $RC = 8 ] && [ \$(nbeg) = 0 ] && grep -q '^HELD by the priority rule' $O/result.txt"

setup; run KE MOCK_KERR_AT=-P3
chk "KE a kernel error during decode P3: the engine killed at once, exit 3, no later start, the daily back, the marker kept, NOT DECIDED (stopped)" "[ $RC = 3 ] && ! alive $M/kerr-engine.pid && [ -e $M/out-KE/kerr.seen ] && ! grep -q 'server g15[0-9]*-B4 ' $O/summary.txt && [ \$(nend) = 1 ] && [ -s $M/kernel_error ] && grep -q '^KERNEL ERROR during the gap - stopped at once, the daily back on 8080 (it answers now); kwatch not cleared' $O/result.txt && [[ \"\$(V)\" == 'STAGE 1 NOT DECIDED (stopped'* ]]"
setup; run KX MOCK_KERR_E7=p215a
chk "KX a kernel error during exact7 p215a: exit 3, no guards gate, no long40 / cold / read-back / decode, end once" "[ $RC = 3 ] && ! grep -q '^guards ' $O/gates.txt && ! grep -q '4 KL: pf_yardstick' $O/summary.txt && ! grep -q 'server g15' $O/summary.txt && [ \$(nend) = 1 ] && [[ \"\$(V)\" == 'STAGE 1 NOT DECIDED (stopped'* ]]"
setup; run KA MOCK_KFAIL_AT=g15-after
chk "KA the kernel check after the daily came back fails: end once, the CPU checks and decide ran, exit 3, NOT DECIDED (stopped)" "[ $RC = 3 ] && [ \$(nend) = 1 ] && grep -q '^KERNEL ERROR after the gap.*the daily back on 8080 (it answers now)' $O/result.txt && [ \"\$(V)\" = 'STAGE 1 NOT DECIDED (stopped)' ] && grep -q '^lossless PASS' $O/gates.txt"
setup; run N MOCK_ENGINES_LEFT=1
chk "N engines left after 8080 stopped: exit 5, the gap closed, nothing measured" "[ $RC = 5 ] && [ \$(nbeg) = 1 ] && [ \$(nend) = 1 ] && grep -q '^not run: engines still running after 8080 stopped' $O/result.txt && ! grep -q 'exact7 g15' $O/summary.txt"
setup; run K2 MOCK_END_FAIL=1
chk "K2 port_gap4.sh end fails: exit 4, an alert, the decision written" "[ $RC = 4 ] && grep -q '^port_gap4.sh end FAILED' $O/result.txt && [ -s $O/decision.txt ] && grep -q 'would alert: v0.2.16 stage-1 gate: 8080 not back' $O/summary.txt"
setup; bgrun T $O/summary.txt 'server g15[0-9]+-c16B1 ' MOCK_SLEEP_AT=-c16B1 MOCK_SLEEP_S=4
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
  env GTS_DRIVER=$ST/drv.sh GTS_BUILD_UNITS="g15-mock-no-such-unit g15-mock-no-such-unit2" GTS_LOCKPID=$M/lockpid GTS_LOG=$ST/starter.log \
      GTS_COPIES=$ST/copies GTS_RESULT=$ST/result.txt GTS_POLL_S=1 GTS_RETRY_S=1 GTS_SETTLE_S=0 GTS_NOTIFY=$ST/notify.sh \
      "$@" timeout 120 bash $GD/gate-start.sh > $ST/$n.out 2>&1; RC=$?
  cp $ST/starter.log $ST/$n.log 2> /dev/null
  echo "--- starter $n: rc $RC"
}
ready() { echo "reviewed by mock: sha256 $(sha $ST/drv.sh), rules $(sha $GD/gate0216s1_rules.py), mkcfg $(sha $GD/make_configs0216s1.py), cold $(sha $GD/cold_client.py), r24 $(sha $WS/work/r24/gaps/r24_rules.py), cr $(sha $WS/work/r23/confirm-0213/confirm0213_rules.py), client $(sha $WS/work/r23/confirm-0213/confirm_client.py), switch $(sha $WS/work/r23/switch-gap/switch_rules.py), ru $(sha $WS/work/r23/port0211_rules.py), g17 $(sha $WS/work/r22/g17_rules.py), s1 $(sha $S1REAL), starter $(sha $GD/gate-start.sh)" > $ST/drv.sh.ready; }
setup; rm -f $ST/drv.sh.ready; srun S1 busy1
chk "S1 no .ready -> exit 6, an alert, no try" "[ $RC = 6 ] && grep -q 'v0.2.16 stage-1 gate not started' $ST/notify.log && [ ! -e $ST/count ]"
setup; ready; sed -i 's/, r24 [0-9a-f]*//' $ST/drv.sh.ready; srun S1b busy1
chk "S1b a .ready without r24_rules.py's sha -> exit 6, no try" "[ $RC = 6 ] && [ ! -e $ST/count ]"
setup; ready; sed -i 's/, s1 [0-9a-f]*//' $ST/drv.sh.ready; srun S1c busy1
chk "S1c a .ready without the stage-1 config's sha -> exit 6, no try" "[ $RC = 6 ] && [ ! -e $ST/count ]"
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
chk "S7 engines left after 8080 stopped (exit 5): an alert, no retry" "[ $RC = 5 ] && [ \$(cat $ST/count) = 1 ] && grep -q 'v0.2.16 stage-1 gate not run' $ST/notify.log"
setup; ready; srun S8 other
chk "S8 another driver instance (exit 9): an alert, no retry" "[ $RC = 9 ] && [ \$(cat $ST/count) = 1 ] && grep -q 'another stage-1 gate driver is running' $ST/notify.log"
setup; ready; srun S9 busy1 GTS_TEST_CORRUPT_SNAPSHOT=1
chk "S9 a snapshot that is not the reviewed file: exit 6, no try" "[ $RC = 6 ] && [ ! -e $ST/count ] && grep -q 'snapshot is not the reviewed file' $ST/notify.log"
setup; ready; echo "edited" >> $ST/drv.sh; srun S6 busy1
chk "S6 a driver edited after its review -> exit 6, no try" "[ $RC = 6 ] && [ ! -e $ST/count ]"
setup

echo "--- A decision.txt (first 14 lines, cut)"; head -14 $M/out-A/decision.txt | cut -c1-300
echo "--- A result.txt"; cut -c1-400 $M/out-A/result.txt
echo "gap-mock-test: $NCHK checks, $([ $F = 0 ] && echo 'ALL CHECKS PASSED' || echo 'FAILED')"
exit $F
