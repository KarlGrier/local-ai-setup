#!/bin/bash
# gap-mock-test.sh - runs gap-pr-afetch.sh --mock against stubs under work/r23/pr-afetch-gap/scratch/mock, and the starter
# pr-start.sh against a stub driver, and checks their outputs (work/r23/confirm-0213/gap-mock-test.sh's form). Every tool that
# would touch a GPU, a port, a lock or an engine is a stub there: port_gap4.sh, kcheck.sh, exact7.sh, nvidia-smi, ctest,
# ntfy-note.py and tools/force_check.py (a stand-in that starts a fake engine with force_check.py's own environment and args,
# then writes outputs in force_check.py's formats); the driver's mock mode skips the real preflight / file / engine / tree
# checks, never kills a real process, never queries the GPU and writes no NOTES.md / alert / ntfy. The rules run for real:
# pr_rules.py (cfg on the real ST.json, ctestsplit on the stub tree, envfc on the fake engines' real /proc, lines, verify,
# setcheck on the real corpus, parity, decide with the PR tree's real force_check.py check), basalt_rules.py envcli --mode e7
# (on the fake engines), gate0213_rules.py e7outs, port0211_rules.py e7gate, afetch_rules.py priority (on a mock state file).
# Fake engines are a compiled sleeper named prmock-eng (never strata*), stopped by the test. Nothing outside scratch/mock is
# written (the configs, the corpus, the stored results and the trees are only read). Exit 0 = every check passed.
set -u -o pipefail
WS=/home/USER/ai-speed-testing/strata-compare; PD=$WS/work/r23/pr-afetch-gap; M=$PD/scratch/mock
P=$WS/.venv/bin/python; PY="$P -I -B"
rm -rf $M; mkdir -p $M/bin $M/lib $M/kr $M/fc $M/logs $M/prof $M/starter $M/tree/build-tests $M/engines/engine-pr-afetch
# ---------------------------------------------------------------- the stubs
cat > $M/eng.c <<'EOF'
/* the fake engine: ignores its arguments, sleeps MOCK_ENGINE_S seconds (default 1.2) */
#include <stdlib.h>
#include <unistd.h>
int main(void) { const char* v = getenv("MOCK_ENGINE_S"); double s = v ? atof(v) : 1.2; usleep((useconds_t) (s * 1e6)); return 0; }
EOF
gcc -O1 -o $M/engines/engine-pr-afetch/prmock-eng $M/eng.c || { echo "gap-mock-test: gcc failed"; exit 1; }
printf 'mock engine\n' > $M/engines/engine-pr-afetch/SOURCE
cat > $M/fc/force_check.py <<'EOF'
# mock tools/force_check.py gen CFG OUT --corpus C ... | score CFG SET OUT --path decode [--env K=V ...]: starts the fake engine
# with force_check.py's own environment and args (its Engine and fresh_profile, copied), waits for it, then writes the outputs in
# force_check.py's formats (SET.json; OUT.tsv + OUT.tsv.meta.json; OUT.engine.log with the engine's lines). MOCK_* steer it.
import argparse, json, os, random, shutil, subprocess, sys, time
from pathlib import Path
M = Path(__file__).resolve().parents[1]
ap = argparse.ArgumentParser(); sp = ap.add_subparsers(dest="cmd")
g = sp.add_parser("gen"); g.add_argument("config"); g.add_argument("out"); g.add_argument("--corpus"); g.add_argument("--kinds", default="")
g.add_argument("--per-kind", type=int, default=4); g.add_argument("--offset", type=int, default=8); g.add_argument("--new", type=int, default=300)
g.add_argument("--env", action="append")
s = sp.add_parser("score"); s.add_argument("config"); s.add_argument("set"); s.add_argument("out"); s.add_argument("--path", default="decode")
s.add_argument("--env", action="append"); s.add_argument("--arg", action="append")
a = ap.parse_args()
cfg = json.load(open(a.config))
tag = "gen" if a.cmd == "gen" else Path(a.out).name[:-4]
def at(var):
    return tag in [x for x in os.environ.get(var, "").split(",") if x]
extra = dict(x.partition("=")[::2] for x in a.env or [])
out = Path(a.out).resolve()
args = list(cfg["args"])
if a.cmd == "score":
    extra.update({"STRATA_FOLLOW": str(out) + ".follow.txt", "STRATA_FOLLOW_LOGPOS": str(out), "STRATA_LOGPOS_TOPK": "2"})
    if "--prompt-cache" in args:
        i = args.index("--prompt-cache"); del args[i:i + 2]
    args += ["--prompt-cache", "0"]
if cfg.get("profile_src") and "--expert-profile" in args:   # fresh_profile
    dst = os.path.abspath(str(a.out)) + ".profile.bin"; shutil.copyfile(cfg["profile_src"], dst); args[args.index("--expert-profile") + 1] = dst
env = dict(os.environ)
for k in list(env):
    if k.startswith("STRATA_"):
        env.pop(k)
env.update(cfg.get("env", {})); env.update(extra)
if at("MOCK_FC_STRAY_AT"):
    env["STRATA_MOCK_STRAY"] = "1"
if cfg.get("lib_dirs"):
    env["LD_LIBRARY_PATH"] = ":".join(cfg["lib_dirs"] + [env.get("LD_LIBRARY_PATH", "")])
if at("MOCK_KERR_AT") or at("MOCK_FC_LOWMEM_AT"):
    env["MOCK_ENGINE_S"] = "30"
if at("MOCK_FC_SLEEP_AT"):
    env["MOCK_ENGINE_S"] = os.environ.get("MOCK_FC_SLEEP_S", "20")
errf = open(str(out) + ".engine.log", "w")
p = subprocess.Popen([cfg["exe"], "--serve"] + args, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=errf, env=env, start_new_session=True)
time.sleep(0.4)
if at("MOCK_FOREIGN_AT") and not (M / "foreign-done").exists():   # a foreign GPU user during the run (once)
    (M / "foreign-done").touch(); fp = subprocess.Popen(["sleep", "30"]); (M / "foreign.pid").write_text(str(fp.pid)); (M / "foreign-on").touch()
    time.sleep(1.2); (M / "foreign-on").unlink(); fp.kill()
if at("MOCK_SWAP_AT"):
    (M / "vmswap.kB").write_text("2048\n"); time.sleep(1.0); (M / "vmswap.kB").unlink()
if at("MOCK_PRIO_AT"):
    (M / "state.json").write_text(json.dumps({"repos": {"unsloth/Qwen4-Flash-GGUF": {"kind": "Flash", "access": {"private": False, "gated": False}, "weights": {"a.gguf": 1}}}}))
if at("MOCK_KERR_AT"):
    (M / "kerr-engine.pid").write_text(str(p.pid)); (M / "kernel_error").write_text("Xid 79 (mock): GPU has fallen off the bus\n")
if at("MOCK_FC_LOWMEM_AT"):   # MemAvailable 8 GB while this engine lives (the driver's memav_mb reads "MB PID")
    (M / "lowmem-engine.pid").write_text(str(p.pid)); (M / "memav.mb").write_text(f"8000 {p.pid}\n")
rc = p.wait()
fetch = int(extra.get("STRATA_ADAPT_FETCH", "0") or 0)
rng = random.Random(hash(tag) & 0xffff)
L = ["strata generate: mock engine start", "strata serve: PCIe share: the CPU pool takes 47 us per missed expert (mock) -> pcie_frac 0.40 (was 0.55)"]
if fetch and not at("MOCK_FC_NOSTART_AT"):
    L.append(f"strata serve: STRATA_ADAPT_FETCH={fetch}: the PCIe share takes each layer's most-routed misses and admits those routed >= 1.00 and 0.50 more than a resident one")
if rc != 0:
    errf.write("\n".join(L) + "\n"); errf.close(); print("the engine ended before READY, see the engine log"); sys.exit(1)
if at("MOCK_FC_RC_AT"):
    errf.write("\n".join(L) + "\n"); errf.close(); print("mock: force_check failed"); sys.exit(1)
if a.cmd == "gen":
    rows = [json.loads(l) for l in open(a.corpus) if l.strip()]
    kinds = a.kinds.split(",")
    sel = []
    for k in kinds:
        sel += [r for r in rows if r["kind"] == k][a.offset:a.offset + a.per_kind]
    items = [{"id": r["id"], "kind": r["kind"], "prompt": r["ids"], "cont": [rng.randrange(1000, 60000) for _ in range(a.new)]} for r in sel]
    for it in items:
        L.append(f"strata serve: prompt {len(it['prompt'])} tokens = 0 reused + {len(it['prompt'])} read in 50 ms (2800.0 tok/s), {a.new} generated in 3500 ms (142.9 tok/s), drafts accepted 300 of 400, 0 checkpoints")
    json.dump({"config": a.config, "env": a.env or [], "items": items}, open(a.out, "w"))
else:
    st = json.load(open(a.set)); items = st["items"]
    pm = {"U1": 0.025, "U2": 0.025, "F1": 0.026, "F2": 0.05 if os.environ.get("MOCK_FC_F2_BAD") else 0.025, "VF": 0.025,
          "FAULT": 0.025 if os.environ.get("MOCK_FC_FAULT_BLIND") else 0.07}[tag]
    pb = 0.6 if tag == "FAULT" and not os.environ.get("MOCK_FC_FAULT_BLIND") else 0.0
    lines, meta = [], []
    for it in items:
        ids = it["prompt"] + it["cont"]; P_ = len(it["prompt"]); n0 = len(lines)
        for pos in range(P_ - 1, len(ids) - 1):
            tgt = ids[pos + 1]
            if rng.random() < pm:
                am, lp_am = tgt + 1, -0.1
                lp_t = lp_am - (rng.uniform(1.5, 3.0) if rng.random() < pb else rng.uniform(0.0, 0.3))
                lines.append(f"{pos}\t{tgt}\t{lp_t:.4f}\t{am}\t{lp_am:.4f}\t0\t0\t0\t{am}:{lp_am:.4f}\t{tgt}:{lp_t:.4f}")
            else:
                lines.append(f"{pos}\t{tgt}\t-0.0500\t{tgt}\t-0.0500\t0\t0\t0\t{tgt}:-0.0500\t{tgt + 7}:-3.0000")
        meta.append({"id": it["id"], "kind": it["kind"], "first_line": n0, "end_line": len(lines), "prompt_len": P_, "ids": ids})
        L.append(f"strata serve: prompt {P_} tokens = 0 reused + {P_} read in 50 ms (2800.0 tok/s), {len(it['cont'])} generated in 3900 ms (128.2 tok/s), drafts accepted 300 of 400, 0 checkpoints")
        if fetch:
            n_ = 5 if at("MOCK_FC_FEWADM_AT") else 900
            L.append(f"strata serve: fetch: {n_} admissions in 160 windows ({n_ / 160:.2f} per window)")
    if tag == "VF":
        L.append("strata serve: fetch verify: 512 admitted slots read back, 0 differ, 0 also on a helper, 0 slots not unique, 0 pending-copy targets")
        if os.environ.get("MOCK_FC_VFBAD"):
            L.append("strata serve: FETCH VERIFY layer 31 expert 117 slot 2207: the slot's bytes differ from the expert's blob")
        L.append(f"strata serve: fetch verify: 9000 admitted slots read back, {1 if os.environ.get('MOCK_FC_VFBAD') else 0} differ, 0 also on a helper, 0 slots not unique, 0 pending-copy targets")
        if os.environ.get("MOCK_FC_VFRESFAIL"):
            L.append("strata: res check: the read-back failed: an illegal memory access was encountered (mock)")
        L.append("strata serve: res check: 1280 windows, 0 with mismatches (0 entries), 0 layer-windows with CPU experts and no activation published")
    open(a.out, "w").write("\n".join(lines) + "\n")
    json.dump({"set": a.set, "config": a.config, "path": "decode", "env": a.env or [], "args": args, "items": meta}, open(str(a.out) + ".meta.json", "w"))
if at("MOCK_FATAL_AT"):
    L.append("strata: fatal GPU error: an illegal memory access was encountered (mock)")
errf.write("\n".join(L) + "\n"); errf.close()
print(f"mock force_check {a.cmd} {tag}: done")
EOF
cat > $M/lib/exact7.sh <<'EOF'
#!/bin/bash
# mock exact7.sh LABEL CFG: 7 fake engine starts with the config's env and args + exact7's (as run.sh starts them), the .out /
# .err files, exact7's summary lines (MOCK_E7_DIFF=1: 5/7)
M=$(dirname $(dirname $(readlink -f $0))); P=/home/USER/ai-speed-testing/strata-compare/.venv/bin/python
$P -I -B - "$1" "$2" "${REF:-c13}" "$M" <<'PYEOF'
import json, os, subprocess, sys
from pathlib import Path
L, cfgp, R, M = sys.argv[1:5]
cfg = json.loads(Path(cfgp).read_text())
env = {k: v for k, v in os.environ.items() if not k.startswith("STRATA_")}
env.update(cfg.get("env", {})); env["MOCK_ENGINE_S"] = "0.3"
X = ["--adapt-swaps", "0", "--suffix-draft", "0", "--expert-cache", os.environ.get("PIN_CACHE", "2500")]
for k in ("x-math", "s-math", "x-code", "s-code", "x-p2000", "x-32k", "x-112k"):
    subprocess.call([cfg["exe"]] + cfg["args"] + ["--tokens-file", f"{k}.tokens", "--max-new", "64"] + X, env=env)
    Path(M, "prof", f"{L}-{k}.out").write_text("output : 1234abcd\n")
    Path(M, "prof", f"{L}-{k}.err").write_text("expert cache 3238 slots\nCUDA1: 3300 additional experts\n")
    print(f"{L}-{k:8s} out 1234abcd ({R} 1234abcd) =  ms/round 30.00  prompt ms 500")
n = 5 if os.environ.get("MOCK_E7_DIFF") else 7
print(f"exact7 {L}: {n}/7 identical to {R}")
print(f"exact7-slots {L}: 3238+3300 slots (5080 + 4060 Ti); {R}: 3238+3300 -> {'DIFFER' if os.environ.get('MOCK_E7_SLOTS_DIFFER') else 'MATCHED'}")
PYEOF
EOF
cat > $M/lib/kcheck.sh <<'EOF'
#!/bin/bash
# mock kcheck.sh LABEL: fails once the label contains MOCK_KFAIL_AT, or (as the real one) while kwatch's marker exists
M=$(dirname $(dirname $(readlink -f $0)))
[ -e $M/kernel_error ] && { echo "mock KCHECK FAIL $1: kernel error seen"; exit 1; }
[ -n "${MOCK_KFAIL_AT:-}" ] && [[ "$1" == *"$MOCK_KFAIL_AT"* ]] && { echo "mock KCHECK FAIL $1"; exit 1; }
echo "mock kcheck ok $1"; exit 0
EOF
printf '#!/bin/bash\nexit 0\n' > $M/lib/ntfy-note.py
cat > $M/kr/port_gap4.sh <<'EOF'
#!/bin/bash
# mock port_gap4.sh begin WHAT | end: a lock holder (sleep), the hold file, a log line per call
M=$(dirname $(dirname $(readlink -f $0)))
case $1 in
  begin) echo "begin $2 (GAP_MAX_MIN ${GAP_MAX_MIN:-unset})" >> $M/pg4.log; echo "phase 4 gap: $2 (since mock)" > $M/hold
         sleep 600 > /dev/null 2>&1 < /dev/null & echo $! > $M/lockpid; echo "mock port_gap4: gap open";;
  end) echo "end" >> $M/pg4.log; [ -n "${MOCK_END_SLEEP:-}" ] && sleep $MOCK_END_SLEEP
       [ "${MOCK_KERR_END:-0}" = 1 ] && echo "Xid 79 (mock): during port_gap4.sh end" > $M/kernel_error
       [ "${MOCK_END_FAIL:-0}" = 1 ] && { echo "mock port_gap4: the daily did not start"; exit 1; }
       kill $(cat $M/lockpid) 2> /dev/null; rm -f $M/lockpid $M/hold; echo "mock port_gap4: served build back";;
esac
EOF
cat > $M/bin/nvidia-smi <<'EOF'
#!/bin/bash
# mock nvidia-smi: no compute process; a foreign one while foreign-on exists
M=$(dirname $(dirname $(readlink -f $0))); n=$(( $(cat $M/nvsmi.count 2> /dev/null || echo 0) + 1 )); echo $n > $M/nvsmi.count
[ -e $M/foreign-on ] && echo "$(cat $M/foreign.pid), 1000"
exit 0
EOF
cat > $M/bin/ctest <<'EOF'
#!/bin/bash
# mock ctest --test-dir D -R ^(a|b)$ ... --output-junit F: every named test passes (MOCK_CTEST_FAIL=name fails, MOCK_CTEST_SKIP=name
# is skipped); ctest's own "N/M Test #k: NAME ... STATUS" lines; MOCK_CTEST_SLEEP seconds first; records its environment's
# CUDA_VISIBLE_DEVICES. MOCK_CTEST_CUT=1: the first test fails, then it hangs (the cap cuts it before junit.xml is written);
# MOCK_CTEST_LOWMEM=1: MemAvailable 8 GB while this stub lives, after the first test, then it hangs; MOCK_CTEST_FOREIGN=1: a foreign GPU
# user for 1.2 s
M=$(dirname $(dirname $(readlink -f $0)))
re=""; ju=""; while [ $# -gt 0 ]; do case $1 in -R) re=$2; shift;; --output-junit) ju=$2; shift;; esac; shift; done
echo "CUDA_VISIBLE_DEVICES=${CUDA_VISIBLE_DEVICES-unset}" >> $M/ctest-env.txt
[ -n "${MOCK_CTEST_SLEEP:-}" ] && sleep $MOCK_CTEST_SLEEP
names=$(echo "$re" | sed 's/^\^(//; s/)\$$//' | tr '|' ' ')
n=$(echo $names | wc -w)
if [ "${MOCK_CTEST_FOREIGN:-0}" = 1 ]; then
  sleep 30 > /dev/null 2>&1 < /dev/null & echo $! > $M/foreign.pid; touch $M/foreign-on; sleep 1.2; mv -f $M/foreign-on $M/foreign-off; kill $(cat $M/foreign.pid)
fi
k=0; for x in $names; do
  k=$((k + 1)); echo "    Start $k: $x"
  if [ "${MOCK_CTEST_CUT:-0}" = 1 ] && [ $k = 1 ]; then echo "$k/$n Test #$k: $x ......................***Failed    0.10 sec"; continue; fi
  [ "${MOCK_CTEST_CUT:-0}" = 1 ] && [ $k = 2 ] && sleep 30
  if [ "${MOCK_CTEST_LOWMEM:-0}" = 1 ] && [ $k = 2 ]; then echo "8000 $$" > $M/memav.mb; sleep 30; fi
  if [ "$x" = "${MOCK_CTEST_FAIL:-}" ]; then echo "$k/$n Test #$k: $x ......................***Failed    0.10 sec"
  elif [ "$x" = "${MOCK_CTEST_SKIP:-}" ]; then echo "$k/$n Test #$k: $x ......................***Skipped   0.00 sec"
  else echo "$k/$n Test #$k: $x ......................   Passed    0.10 sec"; fi
done
{ echo '<?xml version="1.0" encoding="UTF-8"?>'; echo '<testsuite name="(empty)">'
  for x in $names; do
    if [ "$x" = "${MOCK_CTEST_FAIL:-}" ]; then echo "<testcase name=\"$x\" status=\"fail\"><failure message=\"mock\"/></testcase>"
    elif [ "$x" = "${MOCK_CTEST_SKIP:-}" ]; then echo "<testcase name=\"$x\" status=\"notrun\"><skipped message=\"SKIP_RETURN_CODE=77\"/></testcase>"
    else echo "<testcase name=\"$x\" status=\"run\"/>"; fi
  done; echo '</testsuite>'; } > $ju
if [ -n "${MOCK_CTEST_FAIL:-}" ]; then echo "50% tests passed, 1 tests failed out of $n"; exit 8; fi
echo "100% tests passed, 0 tests failed out of $n"; exit 0
EOF
chmod +x $M/lib/* $M/kr/*.sh $M/bin/*
BT=$M/tree/build-tests
printf '#!/bin/sh\n# links libcuda.so (mock GPU test)\nexit 0\n' > $BT/gpu_a; cp $BT/gpu_a $BT/gpu_b; printf '#!/bin/sh\nexit 0\n' > $BT/cpu_c; chmod +x $BT/gpu_a $BT/gpu_b $BT/cpu_c
{ echo "add_test([=[gpu_a]=] \"$BT/gpu_a\")"; echo "add_test([=[gpu_b]=] \"$BT/gpu_b\" \"--x\")"; echo "add_test([=[cpu_c]=] \"$BT/cpu_c\")"; } > $BT/CTestTestfile.cmake
CLEAR='{"repos": {"Qwen/Qwen4-Flash": {"kind": "Flash", "access": {"private": false, "gated": "manual"}, "weights": {"model-00001.safetensors": 1}}}, "polls": 3, "last_poll": "mock"}'

# ---------------------------------------------------------------- the driver scenarios
F=0; NCHK=0
chk() { NCHK=$((NCHK + 1)); if eval "$2"; then echo "  ok   $1"; else echo "  FAIL $1"; F=1; fi; }
O=$M/out
setup() {   # a clean mock state (the watch state CLEAR, no gap open, no hold, no hooks left)
  [ -s $M/lockpid ] && kill $(cat $M/lockpid) 2> /dev/null
  for fp in $(pgrep -x prmock-eng); do kill $fp 2> /dev/null; done
  rm -f $M/pg4.log $M/lockpid $M/hold $M/nvsmi.count $M/wdg.log $M/prafetch-priority-done $M/driver.pid $M/ctest-env.txt
  rm -f $M/kerr-engine.pid $M/kernel_error $M/vmswap.kB $M/foreign-on $M/foreign.pid $M/foreign-done
  : > $M/memav.mb; : > $M/lowmem-engine.pid   # (empty = the real MemAvailable; no low-memory engine)
  rm -rf $M/logs $M/rb-cache $O $M/prof; mkdir -p $M/logs $M/prof
  echo "$CLEAR" > $M/state.json
}
run() {   # run NAME [VAR=VALUE ...]: the driver in mock mode -> $M/NAME.out, rc in RC
  local n=$1; shift
  env "$@" timeout 900 bash $PD/gap-pr-afetch.sh --mock > $M/$n.out 2>&1; RC=$?
  rm -rf $M/out-$n; cp -r $O $M/out-$n 2> /dev/null
  echo "--- scenario $n: driver rc $RC"
}
bgrun() {   # bgrun NAME WAITFILE PATTERN [VAR=VALUE ...]: the driver in the background; TERM once PATTERN shows in WAITFILE
  local n=$1 wf=$2 pat=$3 i; shift 3
  env "$@" bash $PD/gap-pr-afetch.sh --mock > $M/$n.out 2>&1 & local dp=$!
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
order() { grep -oE '=== [0-9-]+ [0-9:]+ force_check [A-Za-z0-9]+:' $O/summary.txt | sed -E 's/.*force_check //; s/:$//' | tr '\n' ',' ; }
D() { cat $O/decision.txt 2> /dev/null; }

# U: an unknown argument runs nothing - the check itself and its place (the first command)
sed -n '1,/^case \${1:-} in/p' $PD/gap-pr-afetch.sh > $M/argcheck.sh; echo 'echo PAST-THE-CHECK' >> $M/argcheck.sh
chk "U --bogus: exit 2, nothing after the check" "bash $M/argcheck.sh --bogus > $M/U.out 2>&1; [ \$? = 2 ] && ! grep -q PAST $M/U.out && grep -q 'nothing run' $M/U.out"
chk "U the check is the driver's first command (only set / exec / WS= before it)" "[ -z \"\$(sed -n '1,/^case \${1:-} in/p' $PD/gap-pr-afetch.sh | grep -vE '^#|^\$|^set -u -o pipefail\$|^exec 8>&- 9>&-|^WS=|^case ')\" ]"

setup; sleep 0 & wait $!; echo $! > $M/driver.pid   # (a stale pid file: a dead pid)
run A MOCK_SELFTEST=1
chk "A exit 0, result DONE, a stale pid file taken over and gone at the exit" "[ $RC = 0 ] && grep -q '^DONE (measurements only, nothing switched' $O/result.txt && [ ! -e $M/driver.pid ]"
chk "A before the gap: the selftest, cfg, ctestsplit (2 GPU entries) PASS; rules frozen - all before the gap opened" "grep -q 'pr_rules selftest: [0-9]* checks, 0 failure(s)' $O/summary.txt && grep -q '^cfg PASS CONFIG OK' $O/gates.txt && grep -q '^ctestsplit PASS .*3 registered entries = 1 without the CUDA runtime .* + 2 with it' $O/gates.txt && [ \"\$(cat $O/gpu/names.txt | tr '\n' ' ')\" = 'gpu_a gpu_b ' ] && [ -s $O/rules.txt ] && [ \$(line_of $O/summary.txt 'rules frozen') -lt \$(line_of $O/summary.txt 'mock port_gap4: gap open') ]"
chk "A port_gap4 begin once (GAP_MAX_MIN 65), end once; the gap closed" "[ \$(nbeg) = 1 ] && [ \$(nend) = 1 ] && grep -q 'GAP_MAX_MIN 65' $M/pg4.log && [ ! -e $M/lockpid ] && [ ! -e $M/hold ]"
chk "A the order gen VF U1 F1 F2 U2 FAULT; the GPU tests after them; exact7 last" "[ \"\$(order)\" = 'gen,VF,U1,F1,F2,U2,FAULT,' ] && [ \$(line_of $O/summary.txt 'force_check FAULT:') -lt \$(line_of $O/summary.txt \"3 upstream's GPU ctest\") ] && [ \$(line_of $O/summary.txt \"3 upstream's GPU ctest\") -lt \$(line_of $O/summary.txt '4 exact7') ]"
chk "A every run's env, rc and line gates PASS (21); the SET and the read-back PASS; no foreign / swap / timeout" "[ \$(grep -cE '^(env|rc|line)_(gen|VF|U1|F1|F2|U2|FAULT) PASS' $O/gates.txt) = 21 ] && grep -q '^set_gen PASS SET OK: 14 items, 11200 forced tokens' $O/gates.txt && grep -q '^readback_VF PASS 9000 admitted slots read back' $O/gates.txt && ! grep -qE '^(foreign|swap|timeout)_' $O/gates.txt"
chk "A the engines got force_check's env: the fetch keys per arm (F1 =1, F2 =2, VF the three), the forcing keys on the scores, the fresh profile" "grep -q '^env_F2 PASS 1 engine start(s) (score)' $O/gates.txt && grep -q 'STRATA_ADAPT_FETCH STRATA_ADAPT_FETCH_VERIFY STRATA_ADAPT_CHECKRES\\|STRATA_ADAPT_CHECKRES STRATA_ADAPT_FETCH STRATA_ADAPT_FETCH_VERIFY' $O/summary.txt && [ -s $O/fc/F2.tsv.profile.bin ] && grep -q '^env_gen PASS 1 engine start(s) (gen)' $O/gates.txt"
chk "A the decision: F1 / F2 decided by force_check's check, HARNESS OK, read-back PASS, GPU tests PASS, exact7 bit-identical (INFO)" "D | grep -q '^FC F1 (STRATA_ADAPT_FETCH=1) vs unset U1 + U2: \\(PASS\\|INCONCLUSIVE\\)' && D | grep -q '^FC F2 (STRATA_ADAPT_FETCH=2) vs unset U1 + U2: \\(PASS\\|INCONCLUSIVE\\)' && D | grep -q 'HARNESS OK' && D | grep -q '^VF read-back .*: PASS' && D | grep -q '^G upstream.s GPU ctest entries: PASS - gpu: 2 pass / 0 skip / 0 fail / 0 not run of 2' && D | grep -q '^E exact7.*bit-identical to stock v0.2.13'"
chk "A the GPU tests saw FC's two GPUs; exact7's engines checked (env_pr_e7 PASS, 7 starts); e7_pr PASS" "grep -q 'CUDA_VISIBLE_DEVICES=GPU-.*,GPU-' $M/ctest-env.txt && grep -q '^env_pr_e7 PASS 7 engine start(s) (e7)' $O/gates.txt && grep -q '^e7_pr PASS exact7 pra[0-9]*-pr: 7/7, slots MATCHED' $O/gates.txt"
chk "A gen counts before the score runs (pr_rules.py counts: yes); no mem_ gate" "grep -q 'counts gen: yes' $O/summary.txt && ! grep -q '^mem_' $O/gates.txt"
chk "A the lock sweep before port_gap4.sh end; the decision after it; nothing to NOTES.md / ntfy / alert (mock)" "[ \$(line_of $O/summary.txt 'lock sweep before the end') -lt \$(line_of $O/summary.txt 'port_gap4.sh end: the daily back') ] && [ \$(line_of $O/summary.txt 'port_gap4.sh end: the daily back') -lt \$(line_of $O/summary.txt '^PR GAP (work/r23') ] && grep -q 'mock: would add to NOTES.md' $O/summary.txt"
chk "A the GPU watch ran on every run (its .foreign file; nvidia-smi asked); no fake engine left" "[ \$(ls $O/foreign/*.foreign | wc -l) = 9 ] && [ \$(cat $M/nvsmi.count) -ge 9 ] && ! pgrep -x prmock-eng > /dev/null"

setup; run BAD MOCK_FC_F2_BAD=1
chk "BAD F2 with twice the mismatches: force_check REJECTs F2, F1 still decided" "D | grep -q '^FC F2 (STRATA_ADAPT_FETCH=2) vs unset U1 + U2: REJECT' && ! D | grep -q '^FC F1 .*: REJECT'"
setup; run BL MOCK_FC_FAULT_BLIND=1
chk "BL the planted fault not seen: HARNESS BLIND, a FLAG" "D | grep -q 'HARNESS BLIND' && D | grep -q '^FLAG: force_check did not reject the planted fault'"
setup; run VB MOCK_FC_VFBAD=1
chk "VB a differing admitted slot: read-back FAIL (the mismatch line named)" "grep -q '^readback_VF FAIL' $O/gates.txt && D | grep -q '^VF read-back .*: FAIL'"
setup; run ST MOCK_FC_STRAY_AT=F1
chk "ST a stray STRATA_* key in F1's engine: env_F1 FAIL, the engine stopped before it measures, rc_F1 FAIL, F1 NOT DECIDED; F2 decided" "grep -q '^env_F1 FAIL .*STRATA_MOCK_STRAY=1 (not in the config)' $O/gates.txt && grep -q '^rc_F1 FAIL' $O/gates.txt && D | grep -q '^FC F1 (STRATA_ADAPT_FETCH=1): NOT DECIDED' && ! D | grep -q '^FC F2 (STRATA_ADAPT_FETCH=2): NOT DECIDED'"
setup; run NS MOCK_FC_NOSTART_AT=F2
chk "NS no STRATA_ADAPT_FETCH=2 start line in F2: line_F2 FAIL, F2 NOT DECIDED" "grep -q '^line_F2 FAIL start lines none' $O/gates.txt && D | grep -q '^FC F2 (STRATA_ADAPT_FETCH=2): NOT DECIDED'"
setup; run FA MOCK_FC_FEWADM_AT=F1
chk "FA F1 with 5 admissions a request: UNEXERCISED, F1 NOT DECIDED" "grep -q '^line_F1 FAIL .*UNEXERCISED' $O/gates.txt && D | grep -q '^FC F1 (STRATA_ADAPT_FETCH=1): NOT DECIDED'"
setup; run SW MOCK_SWAP_AT=U2
chk "SW (the swap rule) VmSwap 2048 kB during U2: swap_U2 FAIL, U2 left out -> F1 / F2 NOT DECIDED (a stock arm short)" "grep -q '^swap_U2 FAIL VmSwap > 0 during U2: peak 2048 kB' $O/gates.txt && D | grep -q '^FC F1 (STRATA_ADAPT_FETCH=1): NOT DECIDED - left out or not run: U2' && D | grep -q '^FC F2 (STRATA_ADAPT_FETCH=2): NOT DECIDED'"
setup; run FG MOCK_FOREIGN_AT=F2
chk "FG a foreign GPU user during F2: foreign_F2 FAIL, F2 left out" "grep -q '^foreign_F2 FAIL seen during F2' $O/gates.txt && D | grep -q '^FC F2 (STRATA_ADAPT_FETCH=2): NOT DECIDED'"
setup; run FT MOCK_FATAL_AT=U1
chk "FT a fatal GPU line in U1's engine log: line_U1 FAIL, F1 / F2 NOT DECIDED" "grep -q '^line_U1 FAIL 1 fatal line' $O/gates.txt && D | grep -q '^FC F1 (STRATA_ADAPT_FETCH=1): NOT DECIDED'"
setup; run TO MOCK_LIMIT_S=5 MOCK_FC_SLEEP_AT=F1 MOCK_FC_SLEEP_S=20
chk "TO F1 runs past its limit (5 s in the mock): its tree stopped, timeout_F1 FAIL, the gap went on (F2 ran), exit 0" "[ $RC = 0 ] && grep -q '^timeout_F1 FAIL .*ran past its limit of 5 s' $O/gates.txt && grep -q 'force_check F2:' $O/summary.txt && ! pgrep -x prmock-eng > /dev/null"
setup; run GR MOCK_FC_RC_AT=gen
chk "GR gen fails: no score run, every force_check line NOT DECIDED, the GPU tests and exact7 still run" "grep -q '^rc_gen FAIL' $O/gates.txt && grep -q '^skip_scores INFO' $O/gates.txt && ! grep -q 'force_check U1:' $O/summary.txt && D | grep -q '^FC F2 (STRATA_ADAPT_FETCH=2): NOT DECIDED' && grep -q '^gpu_tests PASS' $O/gates.txt && grep -q '^e7_pr PASS' $O/gates.txt"
setup; run CF MOCK_CTEST_FAIL=gpu_b
chk "CF a failing GPU test: gpu_tests FAIL naming it" "grep -q '^gpu_tests FAIL gpu: 1 pass / 0 skip / 1 fail / 0 not run of 2; failed: gpu_b' $O/gates.txt"
setup; run CUT MOCK_CTEST_CUT=1 MOCK_GPU_CAP_S=3
chk "CUT the cap cut ctest after a failure (no junit.xml): gpu_tests FAIL from ctest.log - gpu_a failed, gpu_b not run" "[ ! -e $O/gpu/junit.xml ] && grep -q '^gpu_tests FAIL gpu: 0 pass / 0 skip / 1 fail / 1 not run of 2; failed: gpu_a; not run: gpu_b \[from ctest.log (no junit.xml)\]' $O/gates.txt"
setup; run MG MOCK_CTEST_LOWMEM=1
chk "MG MemAvailable 8 GB during the GPU tests: mem_gpu FAIL, ctest's tree stopped, the G line NOT-DECIDED naming it; exact7 still ran" "grep -q '^mem_gpu FAIL .*MemAvailable 8000 MB < 12288 MB on 2 polls in a row' $O/gates.txt && D | grep -q '^G upstream.s GPU ctest entries: NOT-DECIDED - .*mem_gpu FAIL' && grep -q '^e7_pr PASS' $O/gates.txt"
setup; run GF MOCK_CTEST_FOREIGN=1
chk "GF a foreign GPU user during the GPU tests: foreign_gpu FAIL, the G line NOT-DECIDED naming it" "grep -q '^foreign_gpu FAIL seen during gpu' $O/gates.txt && D | grep -q '^G upstream.s GPU ctest entries: NOT-DECIDED - .*foreign_gpu FAIL'"
setup; run MEM MOCK_FC_LOWMEM_AT=F1
chk "MEM MemAvailable 8 GB during F1: its engine (own session) and job stopped, mem_F1 FAIL, F1 NOT DECIDED by name; F2 ran" "grep -q '^mem_F1 FAIL .*MemAvailable 8000 MB < 12288 MB' $O/gates.txt && ! alive $M/lowmem-engine.pid && D | grep -q '^FC F1 (STRATA_ADAPT_FETCH=1): NOT DECIDED - left out or not run: F1 (.*mem_F1 FAIL' && grep -q 'force_check F2: score' $O/summary.txt && ! pgrep -x prmock-eng > /dev/null"
setup; echo 8000 > $M/memav.mb; run MS
chk "MS MemAvailable under the floor before every run: no run starts (mem_gen / mem_gpu / mem_e7pr FAIL 'not started'), nothing decided, end once" "[ $RC = 0 ] && grep -q '^mem_gen FAIL not started: MemAvailable 8000 MB' $O/gates.txt && grep -q '^mem_gpu FAIL not started' $O/gates.txt && grep -q '^mem_e7pr FAIL not started' $O/gates.txt && ! grep -q 'force_check gen:' $O/summary.txt && [ \$(nend) = 1 ] && D | grep -q '^FC F1 (STRATA_ADAPT_FETCH=1): NOT DECIDED'"
: > $M/memav.mb
setup; run GL MOCK_FATAL_AT=gen
chk "GL gen exits 0 but its log has a fatal line: line_gen FAIL, gen does not count -> no score run (skip_scores says why); GPU tests and exact7 still run" "grep -q '^rc_gen PASS' $O/gates.txt && grep -q '^line_gen FAIL' $O/gates.txt && grep -q 'counts gen: NO - line_gen FAIL' $O/summary.txt && grep -q '^skip_scores INFO gen does not count' $O/gates.txt && ! grep -q 'force_check VF:' $O/summary.txt && grep -q '^gpu_tests PASS' $O/gates.txt"
setup; run VR MOCK_FC_VFRESFAIL=1
chk "VR the residency read-back failed in VF: readback_VF FAIL" "grep -q '^readback_VF FAIL .*1 mismatch or failed read-back line' $O/gates.txt && D | grep -q '^VF read-back .*: FAIL'"
setup; run E7S MOCK_E7_SLOTS_DIFFER=1
chk "E7S exact7 7/7 but slots DIFFER: e7_pr FAIL; the decision NOT DECIDED (the slot-pin rule), not 'differs'" "grep -q '^e7_pr FAIL exact7 pra[0-9]*-pr: 7/7, slots DIFFER' $O/gates.txt && D | grep -q '^E exact7.*NOT DECIDED (.*the slot-pin rule)' && ! D | grep -q '^E exact7.*: differs'"
setup; run E7 MOCK_E7_DIFF=1
chk "E7 exact7 5/7: e7_pr FAIL, the decision says 'differs from stock v0.2.13' (INFO)" "grep -q '^e7_pr FAIL exact7 pra[0-9]*-pr: 5/7' $O/gates.txt && D | grep -q '^E exact7.*differs from stock v0.2.13'"
setup; run WB MOCK_PR_SHA=000000000000
chk "WB the engine is not the arm's binary: every env_* FAIL, nothing decided" "[ \$(grep -cE '^env_(gen) FAIL .*the binary.s sha256 is not the arm.s' $O/gates.txt) = 1 ] && D | grep -q '^FC F2 (STRATA_ADAPT_FETCH=2): NOT DECIDED'"
setup; run DL PRG_MAX_MIN=0
chk "DL a 0-min deadline: the gap opens and closes, every run skipped, end once" "[ $RC = 0 ] && [ \$(nbeg) = 1 ] && [ \$(nend) = 1 ] && ! grep -q 'force_check gen:' $O/summary.txt && D | grep -q '^FC F1 (STRATA_ADAPT_FETCH=1): NOT DECIDED'"
setup; sleep 600 > /dev/null 2>&1 < /dev/null & SP=$!; echo $SP > $M/lockpid; run J; kill $SP 2> /dev/null; rm -f $M/lockpid
chk "J another gap holds the lock: exit 1 (busy), no begin" "[ $RC = 1 ] && [ \$(nbeg) = 0 ] && grep -q 'another gap holds the test lock' $O/result.txt"
setup; echo "phase 4 gap: another gap's work (since now)" > $M/hold; run HF
chk "HF the research queue held by someone else: busy, no begin" "[ $RC = 1 ] && [ \$(nbeg) = 0 ] && grep -q 'research queue is held by someone else' $O/result.txt"
setup; mkdir -p $O; echo keep > $O/marker; bash -c 'exec -a gap-pr-afetch-fake sleep 600' > /dev/null 2>&1 < /dev/null & FP=$!; sleep 0.3; echo $FP > $M/driver.pid
run I; kill $FP 2> /dev/null
chk "I a second instance exits 9 and touches nothing" "[ $RC = 9 ] && [ -s $M/out-I/marker ] && [ \"\$(cat $M/driver.pid)\" = $FP ] && [ \$(nbeg) = 0 ] && grep -q 'another gap-pr-afetch.sh (pid $FP) is running' $M/I.out"
rm -f $M/driver.pid
FIND='{"repos": {"unsloth/Qwen4-Flash-GGUF": {"kind": "Flash", "access": {"private": false, "gated": false}, "weights": {"a.gguf": 1}}}}'
setup; echo "$FIND" > $M/state.json; run H
chk "H the priority hold before the gap: exit 8, no begin" "[ $RC = 8 ] && [ \$(nbeg) = 0 ] && grep -q '^HELD by the priority rule' $O/result.txt"
setup; echo "$FIND" > $M/state.json; echo "2026-11-14: Karl: the Qwen4 day-one work is done" > $M/prafetch-priority-done; run O_
chk "O the dated override: the gap runs, named in the summary and the gates" "[ $RC = 0 ] && grep -q 'THE PRIORITY HOLD IS OVERRIDDEN' $O/summary.txt && grep -q '^priority_override INFO' $O/gates.txt"
setup; run H2 MOCK_PRIO_AT=F1
chk "H2 a find during F1: exit 8, no later run, the gap ended cleanly, the decision on what ran" "[ $RC = 8 ] && [ \$(nbeg) = 1 ] && [ \$(nend) = 1 ] && ! grep -q '^=== [0-9-]* [0-9:]* force_check F2: score' $O/summary.txt && grep -q 'PRIORITY RULE before force_check F2' $O/summary.txt && grep -q '^STOPPED by the priority rule' $O/result.txt && [ -s $O/decision.txt ]"
setup; run KE MOCK_KERR_AT=F1
chk "KE a kernel error during F1: the engine killed at once, exit 3, no later run, the daily back, the marker kept, nothing decided" "[ $RC = 3 ] && ! alive $M/kerr-engine.pid && [ -e $M/out-KE/kerr.seen ] && ! grep -q 'force_check F2:' $O/summary.txt && [ \$(nend) = 1 ] && [ -s $M/kernel_error ] && grep -q '^KERNEL ERROR during the gap - stopped at once, the daily back on 8080 (it answers now); kwatch not cleared' $O/result.txt && D | grep -q '^KERNEL:'"
setup; run KA MOCK_KFAIL_AT=pra-after
chk "KA the kernel check after the daily came back fails: end once, the decision written, exit 3" "[ $RC = 3 ] && [ \$(nend) = 1 ] && grep -q '^KERNEL ERROR after the gap.*the daily back on 8080 (it answers now)' $O/result.txt && [ -s $O/decision.txt ]"
setup; run N MOCK_ENGINES_LEFT=1
chk "N engines left after 8080 stopped: exit 5, the gap closed, nothing measured" "[ $RC = 5 ] && [ \$(nbeg) = 1 ] && [ \$(nend) = 1 ] && grep -q '^not run: engines still running after 8080 stopped' $O/result.txt && ! grep -q 'force_check gen:' $O/summary.txt"
setup; run K2 MOCK_END_FAIL=1
chk "K2 port_gap4.sh end fails: exit 4, an alert, the decision written" "[ $RC = 4 ] && grep -q '^port_gap4.sh end FAILED' $O/result.txt && [ -s $O/decision.txt ] && grep -q 'would alert: PR gap: 8080 not back' $O/summary.txt"
setup; bgrun T $O/summary.txt 'force_check U1:' MOCK_FC_SLEEP_AT=U1 MOCK_FC_SLEEP_S=6
chk "T a signal during a force_check run: exit 7, INTERRUPTED, the gap may still be open, no end, the fake engine stopped" "[ $RC = 7 ] && grep -q '^INTERRUPTED: the gap may still be open (tmp/port-gap.lockpid): close it with work/r22/port_gap4.sh end; 8080 is' $O/result.txt && [ \$(nend) = 0 ] && [ ! -e $M/driver.pid ] && sleep 1 && ! pgrep -x prmock-eng > /dev/null"
setup; bgrun T3 $O/summary.txt '\(mock\) after_gap sleeps' MOCK_AFTER_SLEEP=3
chk "T3 a signal during the CPU checks after port_gap4.sh end: exit 7, 'the gap had already closed', end once" "[ $RC = 7 ] && grep -q '^INTERRUPTED: the gap had already closed (port_gap4.sh end had run' $O/result.txt && [ \$(nend) = 1 ]"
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
  env PRS_DRIVER=$ST/drv.sh PRS_UNIT=pra-mock-no-such-unit PRS_LOCKPID=$M/lockpid PRS_LOG=$ST/starter.log \
      PRS_COPIES=$ST/copies PRS_RESULT=$ST/result.txt PRS_POLL_S=1 PRS_RETRY_S=1 PRS_SETTLE_S=0 PRS_NOTIFY=$ST/notify.sh \
      "$@" timeout 120 bash $PD/pr-start.sh > $ST/$n.out 2>&1; RC=$?
  cp $ST/starter.log $ST/$n.log 2> /dev/null
  echo "--- starter $n: rc $RC"
}
ready() { echo "reviewed by mock: sha256 $(sha $ST/drv.sh), rules $(sha $PD/pr_rules.py), corpus $(sha $PD/corpus.jsonl), fct $(sha $WS/strata-pr-afetch/tools/force_check.py), fr $(sha $WS/work/r23/basalt_fix_rules.py), br $(sha $WS/work/r23/basalt_rules.py), gr $(sha $WS/work/r23/gate-0213/gate0213_rules.py), ru $(sha $WS/work/r23/port0211_rules.py), afr $(sha $WS/work/r23/afetch-gap/afetch_rules.py), starter $(sha $PD/pr-start.sh)" > $ST/drv.sh.ready; }
setup; rm -f $ST/drv.sh.ready; srun S1 busy1
chk "S1 no .ready -> exit 6, an alert, no try" "[ $RC = 6 ] && grep -q 'PR gap not started' $ST/notify.log && [ ! -e $ST/count ]"
setup; ready; sed -i 's/, corpus [0-9a-f]*//' $ST/drv.sh.ready; srun S1b busy1
chk "S1b a .ready without the corpus's sha -> exit 6, no try" "[ $RC = 6 ] && [ ! -e $ST/count ]"
setup; ready; sed -i 's/, starter [0-9a-f]*//' $ST/drv.sh.ready; srun S1c busy1
chk "S1c a .ready without the starter's own sha -> exit 6, no try" "[ $RC = 6 ] && [ ! -e $ST/count ]"
setup; ready; sleep 600 > /dev/null 2>&1 < /dev/null & SP=$!; echo $SP > $M/lockpid; ( sleep 3; kill $SP; rm -f $M/lockpid ) & srun S2 busy1
chk "S2 waited for the open gap to close, busy once, then done: 2 tries, exit 0, 2 snapshots" "[ $RC = 0 ] && [ \$(cat $ST/count) = 2 ] && grep -q 'a gap open: yes' $ST/S2.log && [ \$(ls $ST/copies | wc -l) = 2 ]"
setup; ready; srun S3 hold
chk "S3 the priority hold is final: 1 try, exit 8" "[ $RC = 8 ] && [ \$(cat $ST/count) = 1 ] && grep -q 'priority rule (final' $ST/S3.log"
setup; ready; srun S4 busy PRS_RETRY_FOR_S=4
chk "S4 busy past the retry window: exit 1, an alert, more than 1 try" "[ $RC = 1 ] && [ \$(cat $ST/count) -ge 2 ] && grep -q 'stayed busy' $ST/notify.log"
setup; ready; srun S5 noresult
chk "S5 the driver ended without a result line: exit 3, an alert, no retry" "[ $RC = 3 ] && [ \$(cat $ST/count) = 1 ] && grep -q 'without a result' $ST/notify.log"
setup; ready; srun S7 engines
chk "S7 engines left after 8080 stopped (exit 5): an alert, no retry" "[ $RC = 5 ] && [ \$(cat $ST/count) = 1 ] && grep -q 'PR gap not run' $ST/notify.log"
setup; ready; srun S8 other
chk "S8 another driver instance (exit 9): an alert, no retry" "[ $RC = 9 ] && [ \$(cat $ST/count) = 1 ] && grep -q 'another PR-gap driver is running' $ST/notify.log"
setup; ready; srun S9 busy1 PRS_TEST_CORRUPT_SNAPSHOT=1
chk "S9 a snapshot that is not the reviewed file: exit 6, no try" "[ $RC = 6 ] && [ ! -e $ST/count ] && grep -q 'snapshot is not the reviewed file' $ST/notify.log"
setup; ready; echo "edited" >> $ST/drv.sh; srun S6 busy1
chk "S6 a driver edited after its review -> exit 6, no try" "[ $RC = 6 ] && [ ! -e $ST/count ]"
setup

echo "--- A decision.txt"; cut -c1-300 $M/out-A/decision.txt
echo "--- A result.txt"; cut -c1-300 $M/out-A/result.txt
echo "gap-mock-test: $NCHK checks, $([ $F = 0 ] && echo 'ALL CHECKS PASSED' || echo 'FAILED')"
exit $F
