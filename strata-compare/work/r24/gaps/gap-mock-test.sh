#!/bin/bash
# gap-mock-test.sh - runs work/r24/gaps/gap-r24.sh --mock against stubs under work/r24/gaps/scratch/mock (the earlier gaps'
# form: work/r23/pr-afetch-gap/gap-mock-test.sh), on the REAL arm files (A1 A2 A4 A5 B1 X9 X14ref, their engine / P1 / pins
# pointed at the mock) and on a small mock arm file for the failure cases, and the starter r24-start.sh against a stub
# driver. Every tool that would touch a GPU, a port, a lock or an engine is a stub: with_server.sh (a fake server.py that
# starts the fake engine with the config's env and argv and writes its start lines with r24_rules.py synth), srv.sh,
# stopmon.sh, kcheck.sh, exact7.sh, guard.py, pf_yardstick.py, port_gap4.sh, nvidia-smi, ntfy-note.py, the client (it
# writes rec.jsonl, the engine's stats / decode-timing lines and the window records), sq.py / sq_client.py, the X8 and X14
# programs. The rules run for real: r24_rules.py (armcheck, configs, plan, when, envchk on the fake engines' real /proc,
# lines, samework, e7gate, pingate, corpusplan, decide), fw_harness.py (validate, fixtures, resplit, fidelity, compare,
# widthcmp, kernelcmp, tracecheck), the pre-gap NVRM check and Steam (stubs), the private outputs of B1 / X9,
# confirm0213_rules.py plan, afetch_rules.py priority (a mock state file), basalt_rules.py envcli e7 / pfy and envcheck (on
# the fake engines) and kl (on copies of gap 8's unfused long40 rows - read only, copied into scratch). Fake engines are a
# compiled sleeper named r24mock-eng (never strata*), stopped by the test. Nothing outside scratch/mock is written. Exit 0
# = every check passed.
set -u -o pipefail
WS=/home/USER/ai-speed-testing/strata-compare; GD=$WS/work/r24/gaps; M=$GD/scratch/mock
P=$WS/.venv/bin/python; PY="$P -I -B"
# the working window (workwin.py's test overrides): a Monday 09:00 with no override, unless a scenario sets its own
export WORKWIN_NOW="2026-11-16 09:00" WORKWIN_STATE=$M/work-window.json
for fp in $(pgrep -x r24mock-eng); do kill $fp 2> /dev/null; done
rm -rf $M; mkdir -p $M/bin $M/lib $M/kr $M/clients $M/sq $M/x8 $M/x14 $M/arms $M/starter $M/res $M/slogs $M/corpus \
  $M/engines/engine-r24diag2 $M/engines/engine-r24diag
# ---------------------------------------------------------------- the fake engine and the mock's interface files
cat > $M/eng.c <<'EOF'
/* the fake engine: ignores its arguments, sleeps MOCK_ENGINE_S seconds (default 600) */
#include <stdlib.h>
#include <unistd.h>
int main(void) { const char* v = getenv("MOCK_ENGINE_S"); double s = v ? atof(v) : 600; usleep((useconds_t) (s * 1e6)); return 0; }
EOF
gcc -O1 -o $M/engines/engine-r24diag2/r24mock-eng $M/eng.c || { echo "gap-mock-test: gcc failed"; exit 1; }
cp $M/engines/engine-r24diag2/r24mock-eng $M/engines/engine-r24diag/r24mock-eng; cp $M/engines/engine-r24diag2/r24mock-eng $M/x14/x14mock
ESHA=$(sha256sum $M/engines/engine-r24diag2/r24mock-eng | cut -c1-12)
cat > $M/engines.json <<EOF
{"r24diag2": {"dir": "$M/engines/engine-r24diag2", "exe": "$M/engines/engine-r24diag2/r24mock-eng", "sha12": "$ESHA", "source": "mock"},
 "r24diag": {"dir": "$M/engines/engine-r24diag", "exe": "$M/engines/engine-r24diag/r24mock-eng", "sha12": "$ESHA", "source": "mock"},
 "daily": {"dir": "$M/engines/engine-r24diag", "exe": "$M/engines/engine-r24diag/r24mock-eng", "sha12": "$ESHA", "source": "mock (C256)"},
 "r24diag3": {"dir": "$M/engines/engine-r24diag2", "exe": "$M/engines/engine-r24diag2/r24mock-eng", "sha12": "$ESHA", "source": "mock (BV, 11-17)"},
 "r24x11": {"dir": "$M/engines/engine-r24diag2", "exe": "$M/engines/engine-r24diag2/r24mock-eng", "sha12": "$ESHA", "source": "mock (X11S, 11-17)"}}
EOF
echo '{"formats_sha": "mock"}' > $M/p1iface.json
cat > $M/p1lines.json <<'EOF'
{"STRATA_PCIE_BALANCE": "strata serve: pcie model (STRATA_PCIE_BALANCE): CPU 5 us + 40 an expert + 3 a PCIe one, GPU 20 us + 30 a PCIe expert; fitted (mock)",
 "STRATA_PCIE_MIN1": "strata serve: PCIE_MIN1: 12 of this request's 960 decode layer-steps read 1 expert over PCIe where the share gave 0",
 "STRATA_POOL_WAKE": "strata serve: pool wake (STRATA_POOL_WAKE): 960 phases, 0 idle and 2 late worker wake-ups (mock)",
 "STRATA_DECODE_TIMING": "strata decode bytes: CPU experts 1.2 GB (40.0 GB/s over 30.0 ms, 10.0 GB/s over 120.0 ms), 300 blob reads (mock)",
 "STRATA_PCIE_STAMPS": "strata serve: pcie stamps (STRATA_PCIE_STAMPS=1): 200 windows read, 9600 layer-steps (3000 with PCIe blobs, 0 unstamped); plan wait (mock)",
 "STRATA_CLOCK_PAIR": "strata serve: clock pair (STRATA_CLOCK_PAIR): 200 windows this request (200 since the start); host steady_clock - GPU globaltimer in [1000, 1500] ns (width 500 ns), mean per-window bound width 12.5 us"}
EOF
echo "# FORMATS.md (mock)" > $M/FORMATS.md; sha256sum $M/FORMATS.md | cut -c1-64 > $M/adapted_to.txt; echo '["lp"]' > $M/row_fields.json
cat > $M/x8/x8_test <<'EOF'
#!/bin/bash
# mock X8 test binary (its real line formats, README 9aa0c1bdba7f): MOCK_X8_KILL=1 -> FAIL (exit 1); MOCK_X8_SLOW=1 -> ratios
# above 1.01; MOCK_X8_RCBAD=1 -> its line says exit 0 but it exits 2
r=0.950; lo=0.930; hi=0.970; [ "${MOCK_X8_SLOW:-0}" = 1 ] && { r=1.050; lo=1.030; hi=1.070; }
for T in 1 2 3 4 5 6 7 8; do echo "X8 TIMING kind=full T=$T rounds=100 served_us_med=10.0 served_us_mean=10.1 packed_us_med=9.5 packed_us_mean=9.6 ratio_med=$r ratio_ci95_lo=$lo ratio_ci95_hi=$hi"; done
echo "X8 TIMING kind=full T=1-8 weights=equal rounds=100 served_us_mean=10.1 packed_us_mean=9.6 ratio_med=$r ratio_ci95_lo=$lo ratio_ci95_hi=$hi"
if [ "${MOCK_X8_KILL:-0}" = 1 ]; then echo "X8 RESULT: FAIL (exit 1); the timing is information for the X8 grade"; exit 1; fi
echo "X8 RESULT: PASS (exit 0); the timing is information for the X8 grade"
[ "${MOCK_X8_RCBAD:-0}" = 1 ] && exit 2
exit 0
EOF
chmod +x $M/x8/x8_test
cat > $M/pins.json <<EOF
{"x8": {"bin": "$M/x8/x8_test", "sha12": "$(sha256sum $M/x8/x8_test | cut -c1-12)", "args": ["--manifest", "m.tsv", "--out", "{out}/x8-result.txt"]},
 "b1corpus": {"file": "$M/corpus/b1-mock.jsonl", "sha256": "@CSHA@", "requests": 32},
 "x14": {"folder": "$M/x14", "cmd": "MOCK_ENGINE_S=\${MOCK_X14_S:-4} ./x14mock && echo 'x14 mock: p50 95 us p99 140 us' > x14-result.txt", "bin_sha12": "$ESHA", "out": "x14-result.txt"}}
EOF
# a synthetic corpus in the real line structure (session 0: 30 agent steps, sessions 1-2: one request each)
$P -I -B - $M/corpus/b1-mock.jsonl <<'PYEOF'
import json, sys, hashlib
rows = []
for i in range(32):
    si, tu = (0, i) if i < 30 else (i - 29, 0)
    b = {"model": "m", "messages": [{"role": "user", "content": f"synthetic {i}"}], "stream": True, "seed": 7600000 + 1000 * si + tu,
         "max_tokens": 256, "temperature": 1.0, "top_p": 0.95, "top_k": 20, "min_p": 0.05}
    rows.append({"req_idx": i, "session_idx": si, "turn_idx": tu, "source_kind": "dsh" if si == 0 else "jan", "seed": b["seed"],
                 "recorded": {"engine_s": 2.0}, "body_sha256": hashlib.sha256(json.dumps(b, sort_keys=True, ensure_ascii=False).encode()).hexdigest(), "body": b})
open(sys.argv[1], "w").write("".join(json.dumps(r) + "\n" for r in rows))
PYEOF
sed -i "s/@CSHA@/$(sha256sum $M/corpus/b1-mock.jsonl | cut -c1-64)/" $M/pins.json
# (11-17 night, gap FE) mock test binaries in the real last-line formats (fetch_early_test, qsa_rows_bench) + engine r24fe
mkdir -p $M/fe
printf '#!/bin/bash\necho "  ok   mock grid check"\necho "fetch_early_test: ${MOCK_FE_FAILS:-0} failure(s)"\n[ "${MOCK_FE_FAILS:-0}" = 0 ]\n' > $M/fe/fetch_early_test
printf '#!/bin/bash\necho "  parity: 8 cases, 0 differ -> bit-identical"\necho "qsa_rows_bench: done"\n' > $M/fe/qsa_rows_bench
chmod +x $M/fe/fetch_early_test $M/fe/qsa_rows_bench
$P -I -B - $M <<'PYEOF'
import json, sys, hashlib
M = sys.argv[1]
sha = lambda f: hashlib.sha256(open(f, "rb").read()).hexdigest()[:12]
p = json.load(open(M + "/pins.json"))
p["fetest"] = {"bin": M + "/fe/fetch_early_test", "sha12": sha(M + "/fe/fetch_early_test"), "args": [], "judge": "lastline",
               "pass_re": r"^fetch_early_test: 0 failure\(s\)$", "fail_re": r"^fetch_early_test: [1-9]\d* failure\(s\)$"}
for k in ("16k", "64k", "131k", "200k"):
    p["qsa" + k] = {"bin": M + "/fe/qsa_rows_bench", "sha12": sha(M + "/fe/qsa_rows_bench"), "args": ["--rows"], "judge": "lastline",
                    "pass_re": r"^qsa_rows_bench: done$", "fail_re": r"^qsa_rows_bench: FAIL$|^  parity: .* -> FAIL$"}
json.dump(p, open(M + "/pins.json", "w"))
e = json.load(open(M + "/engines.json"))
e["r24fe"] = dict(e["r24x11"], source="mock (FE, 11-17 night)",
                  new_env=["STRATA_FETCH_EARLY", "STRATA_FETCH_EARLY_BLOCKS", "STRATA_X11", "STRATA_X11_B", "STRATA_WINDOW_RECORD_QLIST"])
json.dump(e, open(M + "/engines.json", "w"))
PYEOF
printf '#!/bin/bash\n# mock pregap-nvrm-check.sh: MOCK_NVRM_RC (default 0)\necho "pre-gap NVRM check (mock): rc ${MOCK_NVRM_RC:-0}"\nexit ${MOCK_NVRM_RC:-0}\n' > $M/lib/pregap-nvrm-check.sh
CLEAR='{"repos": {"Qwen/Qwen4-Flash": {"kind": "Flash", "access": {"private": false, "gated": "manual"}, "weights": {"model-00001.safetensors": 1}}}, "polls": 3, "last_poll": "mock"}'
FIND='{"repos": {"unsloth/Qwen4-Flash-GGUF": {"kind": "Flash", "access": {"private": false, "gated": false}, "weights": {"a.gguf": 1}}}}'
# ---------------------------------------------------------------- the stubs
cat > $M/lib/with_server.sh <<'EOF'
#!/bin/bash
# mock with_server.sh LABEL CFG -- CMD: a fake server.py (lib/fakeserver.py) with the config's env starts the fake engine; CMD
# runs with ELOG / MOCK_CFG / MOCK_TAG; then the server is stopped (MOCK_LEFTOVER_AT=TAG: left running, $M/leftover marks it)
M=$(dirname $(dirname $(readlink -f $0))); P=/home/USER/ai-speed-testing/strata-compare/.venv/bin/python
L=$1 CFG=$2; shift 3
jv() { $P -I -c "import json, sys; print(json.load(open(sys.argv[1]))$2)" "$1"; }
export ELOG=$(jv $CFG "['log']") MOCK_CFG=$CFG MOCK_TAG=${L##*-}
ENVS=$($P -I -c "import json, sys; print(' '.join(f'{k}={v}' for k, v in json.load(open(sys.argv[1])).get('env', {}).items()))" $CFG)
mkdir -p $(dirname $ELOG); touch $ELOG; rm -f $M/srv.ready
SLD=${SRV_LOG_DIR:-$M/slogs}; mkdir -p $SLD   # (srv.sh's SRV_LOG_DIR: a private gap's server logs)
setsid env $ENVS $P -I -B $M/lib/fakeserver.py "$(jv $CFG "['server']")" --config "$CFG" >> $SLD/server_${L}_mock.log 2>&1 < /dev/null &
echo $! > $M/srv.pid
for i in $(seq 100); do [ -e $M/srv.ready ] && break; sleep 0.1; done
echo "=== $L start ($CFG)"; echo "server ready (mock guard pid $(cat $M/srv.pid))"
echo "vram after load: 0, 15000 MiB, ${MOCK_VRAM5080:-480} MiB 1, 6600 MiB, 1290 MiB "
bash -c "$*"
case ",${MOCK_LEFTOVER_AT:-}," in *",$MOCK_TAG,"*) touch $M/leftover;; *) kill $(cat $M/srv.pid) 2> /dev/null; for i in $(seq 50); do kill -0 $(cat $M/srv.pid) 2> /dev/null || break; sleep 0.1; done;; esac
echo "=== $L done"
EOF
cat > $M/lib/fakeserver.py <<'EOF'
# mock server.py SERVERPATH --config CFG: starts the fake engine [exe, --serve, *args] with this process's env (= the config's),
# writes the engine log's start lines (r24_rules.py synth + the "engine started" line), then waits; SIGTERM stops both
import json, os, signal, subprocess, sys, time
from pathlib import Path
M = Path(__file__).resolve().parents[1]
cfgp = sys.argv[3]; cfg = json.load(open(cfgp)); tag = os.environ.get("MOCK_TAG", "")
at = lambda v: tag in os.environ.get(v, "").split(",")
env = dict(os.environ); env["MOCK_ENGINE_S"] = "600"
if at("MOCK_STRAY_AT"):
    env["STRATA_MOCK_STRAY"] = "1"
p = subprocess.Popen([cfg["exe"], "--serve"] + cfg["args"], env=env, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
(M / "engine.pid").write_text(str(p.pid))
lines = subprocess.run(["/home/USER/ai-speed-testing/strata-compare/.venv/bin/python", "-I", "-B",
                        "/home/USER/ai-speed-testing/strata-compare/work/r24/gaps/r24_rules.py", "synth", cfgp],
                       capture_output=True, text=True, env=dict(os.environ)).stdout
if at("MOCK_FATAL_AT"):
    lines += "strata: fatal GPU error: an illegal memory access was encountered (mock)\n"
_a = cfg["args"]
if "--max-context" in _a:   # (C256: the engine's KV start line, its pinned size scaling with the context)
    _c = int(_a[_a.index("--max-context") + 1])
    lines += f"strata generate: KV streaming: 32768 of {_c} cells per QSA layer in VRAM, the K/V in {1.55 * _c / 131072:.2f} GiB of pinned RAM\n"
with open(cfg["log"], "a") as f:
    f.write(lines)
(M / "srv.ready").touch()
def stop(*_):   # (no wait inside the handler: the main thread holds Popen's wait lock; exiting lets init reap the engine)
    try:
        os.kill(p.pid, signal.SIGKILL)
    except OSError:
        pass
    os._exit(0)
signal.signal(signal.SIGTERM, stop)
p.wait()
EOF
cat > $M/lib/srv.sh <<'EOF'
#!/bin/bash
# mock srv.sh stop: stops the fake server left running (its pid file)
M=$(dirname $(dirname $(readlink -f $0)))
[ "${1:-}" = stop ] && { kill $(cat $M/srv.pid 2> /dev/null) 2> /dev/null; sleep 0.3; }; exit 0
EOF
printf '#!/bin/bash\nexit 0\n' > $M/lib/stopmon.sh
printf '#!/bin/bash\nexit 0\n' > $M/lib/ntfy-note.py
cat > $M/lib/kcheck.sh <<'EOF'
#!/bin/bash
# mock kcheck.sh LABEL: fails while the marker exists, or once LABEL contains MOCK_KFAIL_AT
M=$(dirname $(dirname $(readlink -f $0)))
[ -e $M/kernel_error ] && { echo "mock KCHECK FAIL $1: kernel error seen"; exit 1; }
[ -n "${MOCK_KFAIL_AT:-}" ] && [[ "$1" == *"$MOCK_KFAIL_AT"* ]] && { echo "mock KCHECK FAIL $1"; exit 1; }
exit 0
EOF
cat > $M/lib/guard.py <<'EOF'
# mock guard.py LABEL -- CMD...: runs CMD (the real one samples the memory floor too)
import os, sys
i = sys.argv.index("--"); os.execvp(sys.argv[i + 1], sys.argv[i + 1:])
EOF
cat > $M/lib/exact7.sh <<'EOF'
#!/bin/bash
# mock exact7.sh LABEL CFG: 7 fake engine starts with the config's env + args + exact7's (as run.sh starts them), the summary lines
M=$(dirname $(dirname $(readlink -f $0))); P=/home/USER/ai-speed-testing/strata-compare/.venv/bin/python
$P -I -B - "$1" "$2" "${REF:-c13}" "$M" <<'PYEOF'
import json, os, subprocess, sys
L, cfgp, R, M = sys.argv[1:5]
cfg = json.load(open(cfgp))
env = {k: v for k, v in os.environ.items() if not k.startswith("STRATA_") or k == "STRATA_MON_GPU"}
env.update(cfg.get("env", {})); env["MOCK_ENGINE_S"] = "0.5"
X = ["--adapt-swaps", "0", "--suffix-draft", "0", "--expert-cache", os.environ.get("PIN_CACHE", "2500")]
# (11-16) run.sh's per-item outputs in $M/prof/<label>-<item>.out (the CLI's 'output :' ids): a pinned share moves the decode
# items at MOCK_E7_SHARE_AT (+ the item's index), BALANCE (no --pcie-frac: hooked) at MOCK_E7_BAL_AT and prints its
# 'pcie model' line (MOCK_E7_BAL_NOREP: its position moves with the label = no CLI repeat; MOCK_E7_BAL_NOLINE: no line)
DEC = ("x-math", "s-math", "x-code", "s-code")
a_ = cfg["args"]; os.makedirs(f"{M}/prof", exist_ok=True)
share = a_[a_.index("--pcie-frac") + 1] if "--pcie-frac" in a_ else None
bal = cfg.get("env", {}).get("STRATA_PCIE_BALANCE") == "1" and share is None
cmp = []   # (per item: the same ids as REF's, None = REF has no outputs here: the old count)
for k in ("x-math", "s-math", "x-code", "s-code", "x-p2000", "x-32k", "x-112k"):
    subprocess.call([cfg["exe"]] + cfg["args"] + ["--tokens-file", f"{k}.tokens", "--max-new", "64"] + X, env=env)
    print(f"{L}-{k:8s} out 1234abcd ({R} 1234abcd) =  ms/round 30.00  prompt ms 500")
    tk = [str(1000 + i) for i in range(1024 if k in DEC else 64)]
    ex = f"pcie experts             8.45 distinct experts per layer read over PCIe (share {round(256 * float(share)) if share else 141}/256 of the misses)\n"
    if k in DEC and share:
        tk[int(os.environ.get("MOCK_E7_SHARE_AT", "60")) + DEC.index(k)] = "7"
    if k in DEC and bal:
        fo = dict(x.split(":") for x in os.environ.get("MOCK_E7_BAL_AT_FOR", "").split(",") if x)   # (TAG:N: this exact7 step's position)
        tk[int(fo.get(L.rsplit("-", 1)[1], os.environ.get("MOCK_E7_BAL_AT", "50"))) + DEC.index(k) + (len(L) % 7 + 1 if os.environ.get("MOCK_E7_BAL_NOREP") else 0)] = "8"
        if not os.environ.get("MOCK_E7_BAL_NOLINE"):
            ex += "pcie model               CPU 44 us + 24 an expert + 21 a PCIe one, GPU 69 us + 62 a PCIe expert (the PCIe count per layer from these)\n"
    open(f"{M}/prof/{L}-{k}.out", "w").write(f"prompt   : {k} (mock)\n{ex}output  : {' '.join(tk)}\n")
    try:
        cmp.append(open(f"{M}/prof/{R}-{k}.out").read().split("output  :")[1] == f" {' '.join(tk)}\n")
    except (OSError, IndexError):
        cmp.append(None)
n = 5 if os.environ.get("MOCK_E7_DIFF") and R != "c13" else 7 if None in cmp else sum(cmp)
print(f"exact7 {L}: {n}/7 identical to {R}")
print(f"exact7-slots {L}: 2500+3300 slots (5080 + 4060 Ti); {R}: 2500+3300 -> {'DIFFER' if os.environ.get('MOCK_E7_SLOTS_DIFFER') else 'MATCHED'}")
PYEOF
EOF
cat > $M/lib/pf_yardstick.py <<'EOF'
# mock pf_yardstick.py run CFG OUT --set long40: the fake engine with pf_yardstick's own args / env (its run(), copied), then
# gap 8's 'unfused' long40 rows copied as this run's rows (read only), so the KL rule runs for real
import importlib.util, json, os, shutil, subprocess, sys, time
from pathlib import Path
WS = "/home/USER/ai-speed-testing/strata-compare"
spec = importlib.util.spec_from_file_location("pfy", f"{WS}/work/r22/pf_yardstick.py"); pfy = importlib.util.module_from_spec(spec)
sys.dont_write_bytecode = True; spec.loader.exec_module(pfy)
cfg = json.load(open(sys.argv[2])); out = Path(sys.argv[3]); out.mkdir(parents=True, exist_ok=True)
qq = pfy.tool()
env = {k: v for k, v in os.environ.items() if not k.startswith("STRATA_") or k == "STRATA_MON_GPU"}
env.update(cfg.get("env", {})); env.update(qq.FIXED_ENV); env["STRATA_DUMP_FIRST_LOGITS"] = str(out / "first"); env["MOCK_ENGINE_S"] = "0.8"
args = qq.engine_args(cfg, False, 32768)
k = args.index("--short-read"); del args[k:k + 2]
k = args.index("--prefill"); args[k + 1] = "auto"
k = args.index("--kv"); args[k + 1] = "fp16"
print("engine:", " ".join(args), flush=True)
subprocess.call(args, env=env, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL)
src = Path(f"{WS}/results/r22/gap8/pfy/unfused")
for f in src.iterdir():
    if f.name.startswith("first.") or f.name == "index.json":
        shutil.copyfile(f, out / f.name)
print("40 prompts, 40 logit rows")
EOF
cat > $M/kr/port_gap4.sh <<'EOF'
#!/bin/bash
# mock port_gap4.sh begin WHAT | end: a lock holder (sleep), the hold file, a log line per call
M=$(dirname $(dirname $(readlink -f $0)))
case $1 in
  begin) echo "begin $2 (GAP_MAX_MIN ${GAP_MAX_MIN:-unset}) (PG_MAY_START ${PG_MAY_START:-unset})" >> $M/pg4.log; echo "phase 4 gap: $2 (since mock)" > $M/hold
         [ "${MOCK_BEGIN_CLOSE:-0}" = 1 ] && echo '[{"day": "mock", "mode": "pause", "start": 0, "end": null, "why": "mock: the window closed while begin waited"}]' > $WORKWIN_STATE
         if [ -n "${PG_MAY_START:-}" ] && ! bash -c "$PG_MAY_START" > /dev/null 2>&1 < /dev/null; then
           rm -f $M/hold; echo "refused-at-the-lock" >> $M/pg4.log; echo "mock port_gap4: PG_MAY_START said no right before the lock - not opened"; exit 75
         fi
         sleep 600 > /dev/null 2>&1 < /dev/null & echo $! > $M/lockpid; echo "mock port_gap4: gap open";;
  end) echo "end" >> $M/pg4.log; [ -n "${MOCK_END_SLEEP:-}" ] && sleep $MOCK_END_SLEEP
       [ "${MOCK_KERR_END:-0}" = 1 ] && echo "Xid 79 (mock): during port_gap4.sh end" > $M/kernel_error
       [ "${MOCK_END_FAIL:-0}" = 1 ] && { echo "mock port_gap4: the daily did not start"; exit 1; }
       kill $(cat $M/lockpid) 2> /dev/null; rm -f $M/lockpid $M/hold; echo "mock port_gap4: served build back";;
esac
EOF
cat > $M/bin/nvidia-smi <<'EOF'
#!/bin/bash
# mock nvidia-smi: compute apps (a foreign one while foreign-on exists); --query-gpu ... -lms N: 2 GPUs' clock lines until stopped
M=$(dirname $(dirname $(readlink -f $0))); n=$(( $(cat $M/nvsmi.count 2> /dev/null || echo 0) + 1 )); echo $n > $M/nvsmi.count
case "$*" in
  *--query-gpu*) while :; do echo "0, 2805 MHz, 15001 MHz, 180.5 W, 61, 87 %"; echo "1, 2535 MHz, 9001 MHz, 60.2 W, 50, 31 %"; sleep 0.3; done;;
  *) [ -e $M/foreign-on ] && echo "$(cat $M/foreign.pid), 1000";;
esac
exit 0
EOF
cat > $M/clients/client.py <<'EOF'
# mock confirm_client.py URL OUT --plan PLAN --set SET --label L --elog-base N: per planned request a record (fixed work: the
# same ids as the record; free-running: ids by the arm's env and the start), the engine's stats / decode-timing lines, the
# window record (STRATA_WINDOW_RECORD: a synthetic one; a replay: the replayed windows) with "lp" per row. MOCK_* hooks.
import argparse, hashlib, importlib.util, json, os, random, shutil, subprocess, sys, time
from pathlib import Path
M = Path(__file__).resolve().parents[1]
sys.dont_write_bytecode = True
spec = importlib.util.spec_from_file_location("fw", "/home/USER/ai-speed-testing/strata-compare/work/r24/gaps/fw_harness.py")
fw = importlib.util.module_from_spec(spec); spec.loader.exec_module(fw)
ap = argparse.ArgumentParser(); ap.add_argument("url"); ap.add_argument("out"); ap.add_argument("--plan"); ap.add_argument("--set", default="main")
ap.add_argument("--label"); ap.add_argument("--elog-base", type=int, default=0); ap.add_argument("--corpus-plan"); ap.add_argument("--server-log")
ap.add_argument("--kind")
a = ap.parse_args()
if a.server_log is not None:
    (Path(a.out) / "server-log-arg.txt").parent.mkdir(parents=True, exist_ok=True); (Path(a.out) / "server-log-arg.txt").write_text(a.server_log + "\n")
cfg = json.load(open(os.environ["MOCK_CFG"])); env, args = cfg["env"], cfg["args"]
tag = a.label.rsplit("-", 1)[1]
at = lambda v: tag in os.environ.get(v, "").split(",")
epid = int((M / "engine.pid").read_text())
out = Path(a.out); out.mkdir(parents=True, exist_ok=True)
if at("MOCK_SLEEP_AT"):
    time.sleep(float(os.environ.get("MOCK_SLEEP_S", "20")))
if at("MOCK_KERR_AT"):
    (M / "kerr-engine.pid").write_text(str(epid)); (M / "kernel_error").write_text("Xid 79 (mock): GPU has fallen off the bus\n"); time.sleep(30)
if at("MOCK_LOWMEM_AT"):
    (M / "lowmem-engine.pid").write_text(str(epid)); (M / "memav.mb").write_text(f"8000 {epid}\n"); time.sleep(30)
if at("MOCK_SWAP_AT"):
    (M / "vmswap.kB").write_text("2048\n"); time.sleep(1.2); (M / "vmswap.kB").unlink()
if at("MOCK_FOREIGN_AT"):
    fp = subprocess.Popen(["sleep", "30"]); (M / "foreign.pid").write_text(str(fp.pid)); (M / "foreign-on").touch()
    time.sleep(1.5); (M / "foreign-on").unlink(); fp.kill()
if at("MOCK_STEAM_AT"):   # Steam appears during this start (the watch kills it) and exits ~5 s later
    # (the remover is detached - not a descendant of this client, so the watch's kill of the step's tree leaves it running)
    (M / "steam-on").touch(); subprocess.call(["bash", "-c", f"(sleep 5; rm -f {M}/steam-on) > /dev/null 2>&1 < /dev/null &"]); time.sleep(8)
if at("MOCK_PRIO_AT"):
    (M / "state.json").write_text(json.dumps({"repos": {"unsloth/Qwen4-Flash-GGUF": {"kind": "Flash", "access": {"private": False, "gated": False}, "weights": {"a.gguf": 1}}}}))
if a.kind:   # (the C256 client: its request classes, stats.json / long.json, the engine's stats lines)
    big = "--max-context" in args and args[args.index("--max-context") + 1] == "262144"
    slow = float(os.environ.get("MOCK_C256_SLOW", "0")) if big else 0.0
    jit = (int(hashlib.sha256(tag.encode()).hexdigest()[:4], 16) % 5 - 2) * 0.002
    L, recs = [], []
    def line(p, ru, rd, rms, g, gms):
        L.append(f"strata serve: prompt {p} tokens = {ru} reused + {rd} read in {rms} ms ({1000.0 * rd / max(1, rms):.1f} tok/s), {g} generated in {gms} ms "
                 f"({1000.0 * g / max(1, gms):.1f} tok/s), drafts accepted 1 of 2, 0 checkpoints, 3 windows, 1.00 drafts per window")
    if a.kind == "normal":
        dt, pt = 45.0 * (1 - slow) * (1 + jit), 2500.0 * (1 - slow) * (1 - jit)
        for n in ("short1", "p4k1", "short2", "p4k2"):
            if n.startswith("short"):
                line(60, 0, 60, 30, 700, int(700 * 1000 / dt))
            else:
                line(4029, 0, 4029, int(4029 * 1000 / pt), 8, 200)
            recs.append({"name": n, "class": n[:-1] if n.startswith("p4k") else "short", "prompt_tokens": 1, "completion_tokens": 1, "finish": "stop"})
        st = {"short": {"n": 2, "gen": 1400, "gen_ms": 2 * int(700 * 1000 / dt), "tok_s": 1400 * 1000 / (2 * int(700 * 1000 / dt))},
              "p4k": {"n": 2, "read": 8058, "read_ms": 2 * int(4029 * 1000 / pt), "prompt_tok_s": 8058 * 1000 / (2 * int(4029 * 1000 / pt)),
                      "reused": 0, "prompt": [4029, 4029], "needles_right": 2}, "memavail_mb_after_load": int(os.environ.get("MOCK_C256_MEMAV", "30000"))}
        (out / "stats.json").write_text(json.dumps(st))
    else:
        line(201348, 0, 201348, 120000, 2, 300)
        nd = [{"name": f"q{k}", "depth": d, "what": "x", "code": "C0C-0000", "answer": "C0C-0000", "answer_ok": not (os.environ.get("MOCK_C256_WRONG") and k == 3),
               "prompt": 201360 + 40 * k, "reused": 0 if (os.environ.get("MOCK_C256_NOREUSE") and k == 2) else 201350 + 40 * (k - 1), "read": 30,
               "reuse_ok": not (os.environ.get("MOCK_C256_NOREUSE") and k == 2)} for k, d in enumerate((0.1, 0.3, 0.5, 0.7, 0.9), 1)]
        for x in nd:
            line(x["prompt"], x["reused"], x["read"], 40, 8, 400)
        line(201600, 201560, 40, 40, 380, 12000)
        recs = [{"name": n, "prompt_tokens": 1, "completion_tokens": 1, "finish": "stop"} for n in ("warm", "q1", "q2", "q3", "q4", "q5", "dec")]
        lj = {"read": {"prompt": 201348, "read": 201348, "read_ms": 120000, "prompt_tok_s": 1677.9}, "needles": nd,
              "all_right": all(x["answer_ok"] for x in nd), "cache_reused": all(x["reuse_ok"] for x in nd),
              "decode": {"depth": 201600, "reused": 201560, "gen": 380, "gen_ms": 12000, "tok_s": 31.7}, "memavail_mb_after_load": 28500}
        (out / "long.json").write_text(json.dumps(lj))
    with open(os.environ["ELOG"], "a") as fh:
        fh.write("\n".join(L) + "\n")
    with open(os.environ["ELOG"], "rb") as fh:
        fh.seek(a.elog_base); (out / "engine.out").write_bytes(fh.read())
    (out / "rec.jsonl").write_text("".join(json.dumps(r) + "\n" for r in recs)); (out / "server.out").write_text("mock\n")
    print(f"c256 client ({a.kind}): {len(recs)} requests, failed: 0 (none) (mock)")
    sys.exit(0)
plan = json.load(open(a.plan)); names = list(plan[a.set])
if a.corpus_plan:   # (the corpus client: the seeded six, the corpus plan's extra requests, then its corpus requests)
    _cp = json.load(open(a.corpus_plan))
    names += [e["name"] for e in _cp.get("extra") or []] + [r["name"] for r in _cp["requests"]]
rec_p, rpl_p = env.get("STRATA_WINDOW_RECORD"), env.get("STRATA_WINDOW_REPLAY")
fixed = bool(rec_p)
def ids_for(n):
    s = n if fixed else n + json.dumps(sorted((k, v) for k, v in env.items() if k.startswith("STRATA_") and k != "STRATA_DEBUG")) + tag
    if not fixed and "--pcie-frac" in args and os.environ.get("MOCK_PIN_REPEATS"):   # (11-16) pinned free starts repeat
        s = s[:-len(tag)]
    if at("MOCK_IDS_BAD_AT"):
        s += "bad"
    r = random.Random(hashlib.sha256(s.encode()).hexdigest()); return [r.randrange(1000, 60000) for _ in range(40)]
f = 1.0
if env.get("STRATA_QIL") == "1": f *= 0.97
if env.get("STRATA_PCIE_MIN1") == "1": f *= 0.995
if "--pool-workers" in args: f *= {"12": 1.01, "8": 1.06}.get(args[args.index("--pool-workers") + 1], 1.0)
if env.get("STRATA_SPEC_COST") == "1" and os.environ.get("MOCK_SC_FASTER"): f *= 0.93
if env.get("STRATA_PCIE_BALANCE") == "1" and os.environ.get("MOCK_BAL_FASTER"): f *= 0.97
jit = (int(hashlib.sha256(tag.encode()).hexdigest()[:4], 16) % 5 - 2) * 0.001
ms = 30.0 * f * (1 + jit)
L, recs = [], []
if not fixed and "--pcie-frac" not in args:   # (11-16) PcieAuto's re-price line of a free start (its settled share)
    L.append("strata serve: PCIe share: the CPU pool takes 45 us per missed expert (mock) -> pcie_frac 0.40 (was 0.55)")
    if at("MOCK_SHARE_MOVE_AT"):
        L.append("strata serve: PCIe share: the CPU pool takes 49 us per missed expert (mock) -> pcie_frac 0.45 (was 0.40)")
for n in names:
    ids = ids_for(n); w = 200
    if env.get("STRATA_DECODE_TIMING") == "1":
        L.append(f"strata decode timing: {w} windows, avg T 4.40, 3.10 tokens/window, {ms:.3f} ms/window = adapt wait 0.1 + verify 20.0 (GPU-reach wait 5.0 + "
                 "per-layer host 9.0 [plan 1.0 actq 0.2 jobs 0.3 CPU 8.0] + stage 0.5) + commit/emit 0.4 + draft 2.3 + adapt join 0.1 + other 0.2; per "
                 "layer-window: CPU experts 3.0 (4.0 entries), VRAM hits 6.0, PCIe 1.0; 0.5 swaps/window")
    L.append(f"strata serve: prompt 1000 tokens = 0 reused + 1000 read in 300 ms (3333.3 tok/s), 620 generated in {int(w * ms)} ms (100.0 tok/s), "
             f"drafts accepted 420 of 700, 0 checkpoints, {w} windows, 3.50 drafts per window")
    if env.get("STRATA_SPEC_DEPTH") == "1":
        L.append("strata serve: spec depth: accepted/tested 90/100 70/90 50/70 30/50 20/30 10/20 0/0")
    recs.append({"name": n, "prompt_tokens": 1000, "completion_tokens": len(ids), "ids": ids, "finish": "length"})
    if rpl_p:
        L.append("strata serve: STOPPED after 3 of its 40 recorded windows" if at("MOCK_REPLAY_STOP_AT")
                 else "strata serve: MISMATCH - not a faithful replay: window 3 committed rows differ" if at("MOCK_REPLAY_MISMATCH_AT")
                 else f"strata serve: replayed recorded request {len(recs) - 1}: 40 windows, 120 tokens (length)")
with open(os.environ["ELOG"], "a") as fh:
    fh.write("\n".join(L) + "\n")
with open(os.environ["ELOG"], "rb") as fh:
    fh.seek(a.elog_base); (out / "engine.out").write_bytes(fh.read())
(out / "rec.jsonl").write_text("".join(json.dumps(r) + "\n" for r in recs))
(out / "server.out").write_text("mock\n")
if rec_p:
    if rpl_p:
        own = fw.with_replay_fields(fw.read_record(rpl_p), logits=int(env.get("STRATA_WINDOW_RECORD_LOGITS", "0") or 0),
                                    shift=(0, 4, 0.5) if os.environ.get("MOCK_FX_LEAK") and tag == "FX" else (0, -1, 0.5) if at("MOCK_LOGIT_SHIFT_AT") else None)
    else:
        own = fw.synth(n_win=120, seed=7)
    if at("MOCK_FID_BAD_AT"):
        w3 = own["reqs"][0]["W"][3]; w3["a"] = max(0, w3["a"] - 1) if w3["a"] else 1
    if not at("MOCK_NOREC_AT"):
        fw.write_record(rec_p, own, keep_logits=True)
if "--dump-routing-v2" in args:
    fw.synth_trace(args[args.index("--dump-routing-v2") + 1], cand=int(env.get("STRATA_ROUTE_TRACE_CAND", "0") or 0),
                   nxt=int(env.get("STRATA_ROUTE_TRACE_NEXT", "0") or 0), bad_layer=at("MOCK_TRACE_BAD_AT"))
print(f"done: {len(recs)} of {len(names)} requests ({a.set}) (mock)")
sys.exit(1 if at("MOCK_CLIENT_RC_AT") else 0)
EOF
cat > $M/sq/sq.py <<'EOF'
# mock sq.py derive SPEC OUT | rule SPEC | envcheck OUT ARM | ids OUT ARM... | score OUT ARM... | envwatch JOB OUT | decide OUT
import json, os, sys, importlib.util
from pathlib import Path
M = Path(__file__).resolve().parents[1]
c = sys.argv[1]
if c == "derive":
    sys.dont_write_bytecode = True
    spec = importlib.util.spec_from_file_location("r24", "/home/USER/ai-speed-testing/strata-compare/work/r24/gaps/r24_rules.py")
    r = importlib.util.module_from_spec(spec); spec.loader.exec_module(r)
    o = Path(sys.argv[3]); (o / "cfg").mkdir(parents=True, exist_ok=True)
    for arm, ch in (("R1", {}), ("R2", {}), ("X1", {"STRATA_SPEC_COST": "1", "STRATA_COST_GATE": None, "STRATA_DRAFT_CUM": None})):
        cf = r.test_form(); cf["exe"] = r.ENGINES["r24diag"]["exe"]; cf["log"] = str(M / "logs" / f"engine-sq-{arm}.log")
        e = dict(cf["env"], STRATA_DEBUG="1")
        for k, v in ch.items():
            e.pop(k, None) if v is None else e.__setitem__(k, v)
        cf["env"] = e; (o / "cfg" / f"{arm}.json").write_text(json.dumps(cf, indent=1))
    (o / "spec.json").write_text("{}"); print("derive OK: 3 arm configs + the scorer (mock)")
elif c == "rule":
    print("the sampled test's rule (mock)")
elif c == "decide":
    rc = int(os.environ.get("MOCK_SQ_RC", "0"))
    Path(sys.argv[2], "decision.txt").write_text(f"SAMPLED TEST (mock): X1 {['PASS', 'FAIL', 'NOT DECIDED'][rc]}\n"); sys.exit(rc)
else:
    print(f"mock sq.py {c}: ok")
EOF
cat > $M/sq/sq_client.py <<'EOF'
# mock sq_client.py URL OUTDIR: the samples (mock)
import os, sys
from pathlib import Path
Path(sys.argv[2]).mkdir(parents=True, exist_ok=True); Path(sys.argv[2], "sampled.jsonl").write_text('{"mock": 1}\n'); print("done (mock)")
EOF
chmod +x $M/lib/*.sh $M/kr/*.sh $M/bin/*
# the small arm file of the failure cases (its engine the mock's; QIL arm faster; byte contract on exact7)
cat > $M/arms/MK.json <<'EOF'
{"gap": "MK", "title": "the mock's small arm file", "plan_ref": "gap-mock-test.sh", "kind": "fixed", "schedule_min": "5", "estimate_min": 3,
 "max_min": 30, "worst_over": 5, "engine": "r24diag2", "units": [], "set": "fallback", "lookup": "off",
 "arms": {"B": {"desc": "base", "env": {}}, "Q": {"desc": "QIL", "env": {"STRATA_QIL": "1"}}},
 "steps": [
  {"tag": "REC", "kind": "serve", "form": "record", "arm": "B", "placement": "held", "groups": ["A", "B", "C"], "min": 0.2, "limit": 2},
  {"tag": "B1", "kind": "serve", "form": "replay", "of": "REC", "arm": "B", "placement": "held", "groups": ["A", "B", "C"], "min": 0.2, "limit": 2},
  {"tag": "Q1", "kind": "serve", "form": "replay", "of": "REC", "arm": "Q", "placement": "held", "groups": ["A", "B", "C"], "min": 0.2, "limit": 2},
  {"tag": "B2", "kind": "serve", "form": "replay", "of": "REC", "arm": "B", "placement": "held", "groups": ["A", "B", "C"], "min": 0.2, "limit": 2},
  {"tag": "Q2", "kind": "serve", "form": "replay", "of": "REC", "arm": "Q", "placement": "held", "groups": ["A", "B", "C"], "min": 0.2, "limit": 2},
  {"tag": "E7B", "kind": "exact7", "arm": "B", "ref": null, "min": 0.2, "limit": 2},
  {"tag": "E7Q", "kind": "exact7", "arm": "Q", "ref": "E7B", "min": 0.2, "limit": 2}
 ],
 "decide": {"min_starts": 2, "compare": [{"name": "QIL", "metric": "ms_window", "base_tags": ["B1", "B2"], "arm_tags": ["Q1", "Q2"],
            "contract": "byte", "e7": "E7Q", "slots_matched": true}], "text": "the mock's decision text", "limits": "mock"}}
EOF

# ---------------------------------------------------------------- the driver scenarios
F=0; NCHK=0
chk() { NCHK=$((NCHK + 1)); if eval "$2"; then echo "  ok   $1"; else echo "  FAIL $1"; F=1; fi; }
O=$M/out
setup() {   # a clean mock state (the watch state CLEAR, no gap open, no hold, no hooks left)
  [ -s $M/lockpid ] && kill $(cat $M/lockpid) 2> /dev/null
  for fp in $(pgrep -x r24mock-eng) $(pgrep -x x14mock); do kill $fp 2> /dev/null; done
  rm -f $M/pg4.log $M/lockpid $M/hold $M/nvsmi.count $M/wdg.log $M/r24-*-priority-done $M/driver.pid $M/leftover $M/srv.pid
  rm -f $M/kerr-engine.pid $M/kernel_error $M/vmswap.kB $M/foreign-on $M/foreign.pid $M/engine.pid $M/steam-on $M/work-window.json
  : > $M/memav.mb; : > $M/lowmem-engine.pid
  rm -rf $M/logs $M/rb-cache $O; mkdir -p $M/logs
  echo "$CLEAR" > $M/state.json
}
run() {   # run NAME ARMFILE [VAR=VALUE ...]: the driver in mock mode -> $M/NAME.out, rc in RC, outputs copied to out-NAME
  local n=$1 af=$2; shift 2
  env "$@" timeout 900 bash $GD/gap-r24.sh $af --mock > $M/$n.out 2>&1; RC=$?
  rm -rf $M/out-$n; cp -r $O $M/out-$n 2> /dev/null
  echo "--- scenario $n: driver rc $RC"
}
bgrun() {   # bgrun NAME ARMFILE WAITFILE PATTERN [VAR=VALUE ...]: the driver in the background; TERM once PATTERN shows
  local n=$1 af=$2 wf=$3 pat=$4 i; shift 4
  env "$@" bash $GD/gap-r24.sh $af --mock > $M/$n.out 2>&1 & local dp=$!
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
D() { cat $O/decision.txt 2> /dev/null; }
noleft() { ! pgrep -x r24mock-eng > /dev/null && ! pgrep -x x14mock > /dev/null; }
MK=$M/arms/MK.json

# U: a bad argument / no arm file runs nothing - the check itself and its place (the first commands)
sed -n '1,/^\[ \$# -le 2 \]/p' $GD/gap-r24.sh > $M/argcheck.sh; echo 'echo PAST-THE-CHECK' >> $M/argcheck.sh
chk "U --bogus: exit 2, nothing after the check" "bash $M/argcheck.sh $MK --bogus > $M/U.out 2>&1; [ \$? = 2 ] && ! grep -q PAST $M/U.out && grep -q 'nothing run' $M/U.out"
chk "U no arm file: exit 2, nothing after the check" "bash $M/argcheck.sh $M/no-such.json > $M/U2.out 2>&1; [ \$? = 2 ] && ! grep -q PAST $M/U2.out"
chk "U the checks are the driver's first commands (only set / exec / WS= before them)" "[ -z \"\$(sed -n '1,/^\[ \$# -le 2 \]/p' $GD/gap-r24.sh | grep -vE '^#|^\$|^set -u -o pipefail\$|^exec 8>&- 9>&-|^WS=|^case |^\[ .# -le 2 \]')\" ]"
echo '{"gap": "BAD"}' > $M/arms/BAD.json
setup; run BAD $M/arms/BAD.json
chk "U a broken arm file: exit 2 before any output folder" "[ $RC = 2 ] && grep -q 'does not check out' $M/BAD.out && [ ! -e $O ]"

# MK: the full machinery on the small arm file
setup; sleep 0 & wait $!; echo $! > $M/driver.pid   # (a stale pid file: a dead pid)
run MK $MK MOCK_SELFTEST=1
chk "MK exit 0, DONE, the stale pid file taken over and gone at the exit" "[ $RC = 0 ] && grep -q '^DONE (measurements only, nothing switched' $O/result.txt && [ ! -e $M/driver.pid ]"
chk "MK before the gap: both selftests, cfg, plan, reqplan PASS, rules frozen - all before the gap opened" "grep -q 'r24 selftest: [0-9]* checks, 0 failure(s); fw_harness selftest: [0-9]* checks, 0 failure(s)' $O/summary.txt && grep -q '^cfg PASS CONFIGS OK: 7 step config' $O/gates.txt && grep -q '^plan PASS' $O/gates.txt && grep -q '^reqplan PASS' $O/gates.txt && [ -s $O/rules.txt ] && [ \$(line_of $O/summary.txt 'rules frozen') -lt \$(line_of $O/summary.txt 'mock port_gap4: gap open') ]"
chk "MK port_gap4 begin once (GAP_MAX_MIN 35), end once; the gap closed; the daily checked" "[ \$(nbeg) = 1 ] && [ \$(nend) = 1 ] && grep -q 'GAP_MAX_MIN 35' $M/pg4.log && [ ! -e $M/lockpid ] && [ ! -e $M/hold ] && grep -q '^daily_back PASS' $O/gates.txt && grep -q '^served_cfg PASS' $O/gates.txt"
chk "MK every serve start: env, line, rc PASS (5 x 3); REC's record validates; B1 Q1 B2 Q2 fidelity + samework PASS" "[ \$(grep -cE '^(env|line)_(REC|B1|Q1|B2|Q2) PASS' $O/gates.txt) = 10 ] && ! grep -qE '^rc_' $O/gates.txt && grep -q '^rec_REC PASS RECORD OK' $O/gates.txt && [ \$(grep -cE '^(fid|same)_(B1|Q1|B2|Q2) PASS' $O/gates.txt) = 8 ]"
chk "MK the engines got exactly their configs (envchk on the fake engines' /proc): held placement + the pinned share in the argv" "grep -q 'ENGINE OK (Q1)' $O/gates.txt && grep -q -- '--adapt-swaps 0' $O/englog/Q1.englog && grep -q -- '--pcie-frac 0.40' $O/englog/Q1.englog && grep -q 'STRATA_QIL' $O/configs/Q1.json && ! grep -q 'STRATA_QIL' $O/configs/B1.json"
chk "MK exact7: E7B INFO, E7Q 7/7 MATCHED -> e7_E7Q PASS; their 7 engine starts checked (envcli e7)" "grep -q '^e7_E7B INFO' $O/gates.txt && grep -q '^e7_E7Q PASS exact7 r24mk[0-9]*-E7Q: 7/7 identical to r24mk[0-9]*-E7B, slots MATCHED' $O/gates.txt && grep -q '^env_E7Q PASS 7 engine start(s) (e7)' $O/gates.txt"
chk "MK the decision: QIL KEEP CANDIDATE (3 % faster at matched work, byte-identical), NOTHING SWITCHES" "D | grep -q '^QIL (MK, fixed work, time per window at matched work): KEEP CANDIDATE - ms/window [0-9.]* -> [0-9.]* (-[23]\\.' && D | grep -q 'BYTE-IDENTICAL (exact7 7/7, slots MATCHED)' && D | grep -q '^NOTHING SWITCHES'"
chk "MK the watch ran on every step (.foreign files); no fake engine left; nothing to NOTES.md / alert (mock)" "[ \$(ls $O/foreign/*.foreign | wc -l) = 7 ] && noleft && grep -q 'mock: would add to NOTES.md' $O/summary.txt && ! grep -q 'would alert' $O/summary.txt"

setup; run E7D $MK MOCK_E7_DIFF=1
chk "E7D exact7 5/7: e7_E7Q FAIL -> QIL DROP (CORRECTNESS) though faster" "grep -q '^e7_E7Q FAIL exact7 .*: 5/7' $O/gates.txt && D | grep -q '^QIL (MK, .*): DROP (CORRECTNESS)'"
setup; run E7S $MK MOCK_E7_SLOTS_DIFFER=1
chk "E7S exact7 7/7 but slots DIFFER: QIL NOT DECIDED (the slot-pin rule), never 'differs'" "D | grep -q '^QIL (MK, .*): NOT DECIDED - .*slot-pin rule'"
setup; run ST $MK MOCK_STRAY_AT=Q1
chk "ST a stray STRATA_* key in Q1's engine: env_Q1 FAIL, Q1 left out (QIL NOT DECIDED: 1 arm start)" "grep -q '^env_Q1 FAIL ENGINE CHECK FAILED (Q1).*STRATA_MOCK_STRAY=1 set behind the config' $O/gates.txt && D | grep -q '^QIL (MK, .*): NOT DECIDED - 2 base / 1 arm start(s) complete .*Q1 (env_Q1[,) ]'"
setup; run FT $MK MOCK_FATAL_AT=B2
chk "FT a fatal GPU line in B2's start: line_B2 FAIL, B2 left out" "grep -q '^line_B2 FAIL B2: 1 fatal line' $O/gates.txt && D | grep -q 'left out: B2 (line_B2 FAIL'"
setup; run FD $MK MOCK_FID_BAD_AT=B1
chk "FD B1's replay did not follow the record: fid_B1 FAIL (window 3 named), B1 left out" "grep -q '^fid_B1 FAIL window 3' $O/gates.txt && D | grep -q 'left out: B1 (fid_B1[,) ]'"
setup; run RS $MK MOCK_REPLAY_STOP_AT=B2
chk "RS B2's replay STOPPED before its recorded end: line_B2 FAIL, B2 left out" "grep -q '^line_B2 FAIL .*replay refusal / stop line' $O/gates.txt && D | grep -q 'left out: B2 (line_B2'"
setup; run MM $MK MOCK_REPLAY_MISMATCH_AT=B2
chk "MM B2's replay ended 'MISMATCH - not a faithful replay': line_B2 FAIL, B2 left out" "grep -q '^line_B2 FAIL .*replay refusal / stop line' $O/gates.txt && D | grep -q 'left out: B2 (line_B2'"
setup; touch $M/steam-on; run STB $MK
chk "STB Steam running before the gap: exit 1 (busy), no begin, nothing changed" "[ $RC = 1 ] && [ \$(nbeg) = 0 ] && grep -q 'Steam is running' $O/result.txt"
rm -f $M/steam-on
setup; run STM $MK MOCK_STEAM_AT=Q1
chk "STM Steam appears DURING Q1: the watch kills Q1's tree (steam_Q1 FAIL, left out = NOT DECIDED), no GPU step after it, the daily back only once Steam had exited (an alert while waiting), end once" "grep -q '^steam_Q1 FAIL .*Steam appeared during Q1' $O/gates.txt && grep -q '^steam FAIL Steam started during the gap (during Q1' $O/gates.txt && D | grep -q 'left out: .*Q1 ([^)]*steam_Q1 FAIL)' && ! grep -q 'start B2:' $O/summary.txt && grep -q '^skip_E7Q INFO Steam is running' $O/gates.txt && grep -q 'the daily waits for it to exit' $O/summary.txt && grep -q 'would alert: r24 gap MK: waiting for Steam' $O/summary.txt && [ \$(line_of $O/summary.txt 'the daily waits') -lt \$(line_of $O/summary.txt 'mock port_gap4: served build back') ] && [ \$(nend) = 1 ] && D | grep -q '^STEAM: ' && noleft"
setup; run STP $MK MOCK_STEAM_PRE_AT=B2
chk "STP Steam seen BETWEEN steps (before B2): steam FAIL, B2 not started, no GPU step after it, end once" "grep -q '^steam FAIL Steam started during the gap (seen before B2)' $O/gates.txt && grep -q '^skip_B2 INFO Steam is running' $O/gates.txt && ! grep -q 'start B2:' $O/summary.txt && grep -q '^skip_E7B INFO Steam is running: no further GPU step' $O/gates.txt && [ \$(nend) = 1 ]"
setup; run WW3 $MK MOCK_BEGIN_CLOSE=1
chk "WW3 the window closes while port_gap4.sh begin waits: PG_MAY_START (may-start 35) says no right before the lock -> begin exit 75, no lock, the hold lifted, no end, busy (exit 1), nothing measured" "[ $RC = 1 ] && [ \$(nbeg) = 1 ] && [ \$(nend) = 0 ] && grep -q 'PG_MAY_START /usr/bin/python3 -I -B .*workwin.py may-start 35' $M/pg4.log && grep -q '^refused-at-the-lock' $M/pg4.log && [ ! -e $M/lockpid ] && [ ! -e $M/hold ] && grep -q 'outside the working window: it closed while port_gap4.sh begin waited' $O/result.txt && ! grep -q 'start REC:' $O/summary.txt"
setup; run WW1 $MK WORKWIN_NOW="2026-11-14 10:00"
chk "WW1 a Saturday with no window opened: refused busy right before port_gap4.sh begin (exit 1), no begin, the reason named" "[ $RC = 1 ] && [ \$(nbeg) = 0 ] && grep -q 'outside the working window: wait: paused: weekend' $O/result.txt && [ \$(line_of $O/summary.txt 'the working window (35 min worst case)') -gt \$(line_of $O/summary.txt 'rules frozen') ]"
setup; run WW2 $MK WORKWIN_NOW="2026-11-16 17:40"
chk "WW2 Monday 17:40: MK's 35-min worst case would end after 18:00 -> refused busy, no begin" "[ $RC = 1 ] && [ \$(nbeg) = 0 ] && grep -q 'outside the working window: wait: a 35-min gap would end after the window' $O/result.txt"
setup; run NV2 $MK MOCK_NVRM_RC=2
chk "NV2 the pre-gap NVRM check says not yet (2): exit 1 (busy, the starter retries), no begin" "[ $RC = 1 ] && [ \$(nbeg) = 0 ] && grep -q 'the pre-gap NVRM check: not yet' $O/result.txt"
setup; run NV1 $MK MOCK_NVRM_RC=1
chk "NV1 the pre-gap NVRM check FAILS (1): exit 6 (hard), an alert, no begin" "[ $RC = 6 ] && [ \$(nbeg) = 0 ] && grep -q 'the pre-gap NVRM check FAILED' $O/result.txt && grep -q 'would alert: r24 gap MK not started' $O/summary.txt"
setup; run SW1 $MK MOCK_IDS_BAD_AT=Q2
chk "SW1 Q2's client ids differ from REC's: same_Q2 FAIL, Q2 left out" "grep -q '^same_Q2 FAIL .*differs at generated position' $O/gates.txt && D | grep -q 'Q2 (same_Q2 FAIL'"
setup; run NR $MK MOCK_NOREC_AT=REC
chk "NR the engine wrote no record: rec_REC FAIL; every replay skipped (its record did not validate); nothing decided" "grep -q '^rec_REC FAIL the engine wrote no window record' $O/gates.txt && [ \$(grep -c '^skip_[BQ][12] INFO when: its record REC did not validate' $O/gates.txt) = 4 ] && ! grep -q 'start B1:' $O/summary.txt && D | grep -q '^QIL (MK, .*): NOT DECIDED'"
setup; run LO $MK MOCK_LEFTOVER_AT=B1
chk "LO B1's server left running: void_B1 FAIL (stopped), B1 left out" "grep -q '^void_B1 FAIL the run left' $O/gates.txt && D | grep -q 'B1 (void_B1 FAIL' && noleft"
setup; run RCF $MK MOCK_CLIENT_RC_AT=Q2
chk "RCF Q2's client chain rc 1: rc_Q2 FAIL, left out" "grep -q '^rc_Q2 FAIL the client chain ended rc 1' $O/gates.txt && D | grep -q 'Q2 (rc_Q2 FAIL'"
setup; run SWP $MK MOCK_SWAP_AT=B2
chk "SWP (the swap rule) VmSwap 2048 kB during B2: swap_B2 FAIL, left out" "grep -q '^swap_B2 FAIL VmSwap > 0 during B2: peak 2048 kB' $O/gates.txt && D | grep -q 'B2 (swap_B2 FAIL'"
setup; run FG $MK MOCK_FOREIGN_AT=Q1
chk "FG a foreign GPU user during Q1: foreign_Q1 FAIL, left out" "grep -q '^foreign_Q1 FAIL seen during Q1' $O/gates.txt && D | grep -q 'Q1 (foreign_Q1 FAIL'"
setup; run TO $MK MOCK_LIMIT_S=4 MOCK_SLEEP_AT=Q1 MOCK_SLEEP_S=20
chk "TO Q1 runs past its limit (4 s in the mock): its tree stopped, timeout_Q1 FAIL, the gap went on (B2 ran), exit 0" "[ $RC = 0 ] && grep -q '^timeout_Q1 FAIL .*ran past its limit of 4 s' $O/gates.txt && grep -q 'start B2:' $O/summary.txt && noleft"
setup; run MEM $MK MOCK_LOWMEM_AT=Q1
chk "MEM MemAvailable 8 GB during Q1: its engine and job stopped by PID, mem_Q1 FAIL, Q1 left out; B2 ran" "grep -q '^mem_Q1 FAIL .*MemAvailable 8000 MB < 12288 MB on 2 polls in a row' $O/gates.txt && ! alive $M/lowmem-engine.pid && D | grep -q 'left out: Q1 (.*mem_Q1' && grep -q 'start B2:' $O/summary.txt && noleft"
setup; echo 8000 > $M/memav.mb; run MS $MK
chk "MS MemAvailable under the floor before every step: no step starts (mem_* FAIL 'not started'), end once" "[ $RC = 0 ] && grep -q '^mem_REC FAIL not started: MemAvailable 8000 MB' $O/gates.txt && grep -q '^mem_E7B FAIL not started' $O/gates.txt && ! grep -q 'start REC:' $O/summary.txt && [ \$(nend) = 1 ]"
: > $M/memav.mb
setup; run DL $MK GAP_DEADLINE_MIN=0
chk "DL a 0-min deadline: the gap opens and closes, every step skipped, end once" "[ $RC = 0 ] && [ \$(nbeg) = 1 ] && [ \$(nend) = 1 ] && grep -q '^skip_REC INFO the deadline' $O/gates.txt && D | grep -q '^QIL (MK, .*): NOT DECIDED'"
setup; sleep 600 > /dev/null 2>&1 < /dev/null & SP=$!; echo $SP > $M/lockpid; run J $MK; kill $SP 2> /dev/null; rm -f $M/lockpid
chk "J another gap holds the lock: exit 1 (busy), no begin" "[ $RC = 1 ] && [ \$(nbeg) = 0 ] && grep -q 'another gap holds the test lock' $O/result.txt"
setup; echo "phase 4 gap: another gap's work (since now)" > $M/hold; run HF $MK
chk "HF the research queue held by someone else: busy, no begin" "[ $RC = 1 ] && [ \$(nbeg) = 0 ] && grep -q 'research queue is held by someone else' $O/result.txt"
setup; mkdir -p $O; echo keep > $O/marker; bash -c 'exec -a gap-r24-fake sleep 600' > /dev/null 2>&1 < /dev/null & FP=$!; sleep 0.3; echo $FP > $M/driver.pid
run I $MK; kill $FP 2> /dev/null
chk "I a second instance exits 9 and touches nothing" "[ $RC = 9 ] && [ -s $M/out-I/marker ] && [ \"\$(cat $M/driver.pid)\" = $FP ] && [ \$(nbeg) = 0 ] && grep -q 'another gap-r24.sh (pid $FP) is running' $M/I.out"
rm -f $M/driver.pid
setup; echo "$FIND" > $M/state.json; run H $MK
chk "H the priority hold before the gap: exit 8, no begin" "[ $RC = 8 ] && [ \$(nbeg) = 0 ] && grep -q '^HELD by the priority rule' $O/result.txt"
setup; echo "$FIND" > $M/state.json; echo "2026-11-14: Karl: the Qwen4 day-one work is done" > $M/r24-MK-priority-done; run O_ $MK
chk "O the dated override: the gap runs, named in the summary and the gates" "[ $RC = 0 ] && grep -q 'THE PRIORITY HOLD IS OVERRIDDEN' $O/summary.txt && grep -q '^priority_override INFO' $O/gates.txt"
setup; run H2 $MK MOCK_PRIO_AT=B1
chk "H2 a find during B1: exit 8, no later step, the gap ended cleanly, the decision on what ran" "[ $RC = 8 ] && [ \$(nbeg) = 1 ] && [ \$(nend) = 1 ] && ! grep -q '^=== [0-9-]* [0-9:]* start Q1:' $O/summary.txt && grep -q 'PRIORITY RULE before the start Q1' $O/summary.txt && grep -q '^STOPPED by the priority rule' $O/result.txt && [ -s $O/decision.txt ]"
setup; run KE $MK MOCK_KERR_AT=Q1
chk "KE a kernel error during Q1: the engine killed at once, exit 3, no later step, the daily back, the marker kept, NOT DECIDED" "[ $RC = 3 ] && ! alive $M/kerr-engine.pid && [ -e $M/out-KE/kerr.seen ] && ! grep -q 'start B2:' $O/summary.txt && [ \$(nend) = 1 ] && [ -s $M/kernel_error ] && grep -q '^KERNEL ERROR during the gap - stopped at once, the daily back on 8080 (it answers now); kwatch not cleared' $O/result.txt && D | grep -q '^KERNEL:' && D | grep -q '^QIL (MK, .*): NOT DECIDED - .*stopped (kernel error)\|^QIL (MK, .*): NOT DECIDED'"
setup; run KA $MK MOCK_KFAIL_AT=MK-after
chk "KA the kernel check after the daily came back fails: end once, the decision written, exit 3" "[ $RC = 3 ] && [ \$(nend) = 1 ] && grep -q '^KERNEL ERROR after the gap.*the daily back on 8080 (it answers now)' $O/result.txt && [ -s $O/decision.txt ]"
setup; run N $MK MOCK_ENGINES_LEFT=1
chk "N engines left after 8080 stopped: exit 5, the gap closed, nothing measured" "[ $RC = 5 ] && [ \$(nbeg) = 1 ] && [ \$(nend) = 1 ] && grep -q '^not run: engines still running after 8080 stopped' $O/result.txt && ! grep -q 'start REC:' $O/summary.txt"
setup; run K2 $MK MOCK_END_FAIL=1
chk "K2 port_gap4.sh end fails: exit 4, an alert, the decision written" "[ $RC = 4 ] && grep -q '^port_gap4.sh end FAILED' $O/result.txt && [ -s $O/decision.txt ] && grep -q 'would alert: r24 gap MK: 8080 not back' $O/summary.txt"
setup; run D8 $MK MOCK_8080_DOWN=1
chk "D8 8080 does not answer after the end: daily_back FAIL and an alert (exit 0: the measurements stand)" "grep -q '^daily_back FAIL' $O/gates.txt && grep -q 'would alert: r24 gap MK: the daily is not back' $O/summary.txt"
setup; bgrun T $MK $O/summary.txt 'start Q1:' MOCK_SLEEP_AT=Q1 MOCK_SLEEP_S=6
chk "T a signal during a start: exit 7, INTERRUPTED, the gap may still be open, no end, the fake engine stopped" "[ $RC = 7 ] && grep -q '^INTERRUPTED: the gap may still be open (tmp/port-gap.lockpid): close it with work/r22/port_gap4.sh end; 8080 is' $O/result.txt && [ \$(nend) = 0 ] && [ ! -e $M/driver.pid ] && sleep 1 && noleft"
setup; bgrun T3 $MK $O/summary.txt '\(mock\) after_gap sleeps' MOCK_AFTER_SLEEP=3
chk "T3 a signal during the CPU checks after port_gap4.sh end: exit 7, 'the gap had already closed', end once" "[ $RC = 7 ] && grep -q '^INTERRUPTED: the gap had already closed (port_gap4.sh end had run' $O/result.txt && [ \$(nend) = 1 ]"
# a HARD need: the engine not pinned (the real state of r24diag2 on 11-13) -> exit 6, nothing opened
setup; cp $M/engines.json $M/engines.json.keep; $PY -c "import json; p='$M/engines.json'; d=json.load(open(p)); d['r24diag2']['sha12']='PENDING'; json.dump(d, open(p, 'w'))"
run PEND $MK; mv $M/engines.json.keep $M/engines.json
chk "PEND the engine PENDING: exit 6 (hard), no begin, the need named" "[ $RC = 6 ] && [ \$(nbeg) = 0 ] && grep -q 'engine r24diag2: not built / not pinned yet' $O/result.txt"
setup; rm -f $M/adapted_to.txt; run FMT $MK; sha256sum $M/FORMATS.md | cut -c1-64 > $M/adapted_to.txt
chk "FMT FORMATS.md not adapted: exit 6 (hard), no begin" "[ $RC = 6 ] && [ \$(nbeg) = 0 ] && grep -q 'is not the version this harness was adapted to' $O/result.txt"

# the real arm files on the mock. A2 first WITHOUT A1's width-to-width reference (HC_PERSIST's decode-path check NOT DECIDED,
# X8 graded on the binary's equal-weight line), then A1 (its output = the mock's res/A1), then A2 again with it
order() { grep -E '^=== [0-9-]+ [0-9:]+ (start|exact7|long40|cpu|test binary|X14|sampled start) [A-Za-z0-9]+:' $O/summary.txt | sed -E 's/^=== [0-9-]+ [0-9:]+ (start|exact7|long40|cpu|test binary|X14|sampled start) ([A-Za-z0-9]+):.*/\2/' | tr '\n' ' '; }
rm -rf "${M:?}/res/A1" "${M:?}/private"
setup; run A2N $GD/arms/A2.json
chk "A2N exit 0; the order REC, B1..B6, HB1 HH HB2 HCMP, X8, B7..B9, the picks, E7B E7Q, L40B L40H, KL" "[ $RC = 0 ] && [ \"\$(order)\" = 'REC B1 Q1 B2 H1 B3 B4 Q2 B5 H2 B6 HB1 HH HB2 HCMP X8 B7 Q3 B8 H3 B9 BPICK QPICK HPICK E7B E7Q L40B L40H KL ' ]"
chk "A2N no A1 width-to-width reference: hcd_HCMP NOT DECIDED (named) -> HC_PERSIST's contract NOT DECIDED; X8 graded on the equal-weight line" "grep -q '^hcd_HCMP NOTDECIDED .*A1.s width-to-width reference (WCMP) is missing' $O/gates.txt && D | grep -q '^HC_PERSIST (A2, .*contract (rounding): the decode-path check hcd_HCMP NOTDECIDED' && D | grep -q '^X8 GRADE (A2): SCREEN PASS - .*equal-weight line (A1.s width histogram not available)'"
setup; run A1 $GD/arms/A1.json
chk "A1 exit 0; the fixtures (7 depths: MTP 1-6, lookup 7) made, FX / FR replayed on the same committed sequence, FIXTURE STATE PASS (pooled X2)" "[ $RC = 0 ] && grep -q '^fix_FIX PASS FIXTURES OK: 7 forced rejection(s)' $O/gates.txt && grep -q '^same_FX PASS' $O/gates.txt && grep -q '^fid_FX PASS' $O/gates.txt && grep -q '^same_FR PASS' $O/gates.txt && grep -q '^fwc_FCMP PASS 7 fixture(s): lt (every fixture region pooled)' $O/gates.txt"
chk "A1 the overhead and distortion READ-OUTs, the admission read-back HOLDS, the narrow path (1-row windows) replayed" "D | grep -q '^OVERHEAD A-E+H (A1, fixed work.*): READ-OUT' && D | grep -q '^DISTORTION F+G+I (A1, .*): READ-OUT' && D | grep -q '^ADMISSION READ-BACK .*: HOLDS - the read-back (AV): 512 admitted slots read back, 0 differ' && grep -q '^fid_N1R PASS' $O/gates.txt && grep -q '^rsp_RSP1 PASS' $O/gates.txt"
chk "A1 the P1 switches reached the engines (D in F1a, G in F2, the logits on FX); logging off unsets DECODE_TIMING / SPEC_DEPTH; lookup off = --spec 8 --mtp-max-t 7 --suffix-draft 0" "grep -q '\"STRATA_POOL_WAKE\": \"1\"' $O/configs/F1a.json && ! grep -q 'STRATA_POOL_WAKE' $O/configs/F0a.json && grep -q '\"--dump-routing-v2\"' $O/configs/F2.json && grep -q 'STRATA_WINDOW_REPLAY_DRAFT' $O/configs/F0a.json && grep -q '\"STRATA_WINDOW_RECORD_LOGITS\": \"8\"' $O/configs/FX.json && ! grep -qE 'LOGITS|STRATA_DECODE_TIMING|STRATA_SPEC_DEPTH' $O/configs/F0a.json && $PY -c \"import json, sys; a = json.load(open('$O/configs/REC.json'))['args']; i = len(a) - 1 - a[::-1].index('--spec'); sys.exit(not (a[i + 1] == '8' and a[a.index('--mtp-max-t') + 1] == '7' and a[a.index('--suffix-draft') + 1] == '0'))\""
chk "A1 FORMATS.md section 6: PICK1 / PICK2 0 greedy-pick mismatches (same windows), F2's trace read back, the stamps / clock-pair sanity line" "grep -q '^fww_PICK1 INFO differences in the same windows .*g: [0-9]* positions, mismatches 0' $O/gates.txt && grep -q '^fww_PICK2 INFO .*mismatches 0' $O/gates.txt && grep -q '^trc_TRC PASS TRACE OK' $O/gates.txt && D | grep -q '^STAMPS / CLOCK PAIRS (A1): [0-9]* pcie-stamps line(s), unstamped layer-steps 0 (none.*widths 500..500 ns (none negative)'"
chk "A1 the CPU-phase line against the 96 GB/s ceiling; WCMP's width-to-width line and its per-position file (A2's reference); every step watched (22, the CPU steps too)" "D | grep -q '^CPU PHASE (A1): CPU expert bytes at 40.0-40.0 GB/s .* = 42 % of 96 GB/s' && grep -q '^fww_WCMP INFO today.s width-to-width differences FO vs N1R' $O/gates.txt && [ -s $O/fw/WCMP.json ] && [ \$(ls $O/foreign/*.foreign | wc -l) = 22 ]"
rm -rf "${M:?}/res/A1"; cp -r $O $M/res/A1
setup; run A1L $GD/arms/A1.json MOCK_FX_LEAK=1 MOCK_FV_BAD=1 MOCK_TRACE_BAD_AT=F2
chk "A1L a state leak after a forced rejection: FIXTURE STATE FAIL; a differing admitted slot: the read-back BROKEN; a short trace window: TRC FAIL" "grep -q '^fwc_FCMP FAIL' $O/gates.txt && D | grep -q '^ADMISSION READ-BACK .*: BROKEN' && grep -q '^trc_TRC FAIL TRACE FAILED: .*LAYER records' $O/gates.txt"
setup; run A1F $GD/arms/A1.json MOCK_FID_BAD_AT=FO
chk "A1F FO's replay did not follow its record: FCMP not run (ok:FO), never a FIXTURE STATE PASS" "grep -q '^fid_FO FAIL' $O/gates.txt && grep -q '^skip_FCMP INFO when:' $O/gates.txt && ! grep -q '^fwc_FCMP' $O/gates.txt"
setup; run A2 $GD/arms/A2.json
chk "A2 exit 0; QIL KEEP CANDIDATE (byte-identical); HC_PERSIST's decode-path check PASS against A1's reference -> ROUNDING-LEVEL, long40 KL no-regression PASS, within noise -> DROP" "[ $RC = 0 ] && D | grep -q '^QIL (A2, .*): KEEP CANDIDATE .*BYTE-IDENTICAL' && grep -q '^hcd_HCMP PASS' $O/gates.txt && grep -q '^kl2_H_long40 PASS' $O/gates.txt && grep -q '^kl3_H_long40 PASS' $O/gates.txt && grep -q '^line_H1 PASS' $O/gates.txt && D | grep -q '^HC_PERSIST (A2, .*): DROP - .*ROUNDING-LEVEL ON THE DECODE PATH (hcd_HCMP'"
chk "A2 exact7 B against P028x's stored run (label:g1311101804-x28h): e7_E7B PASS = OFF = UNCHANGED; long40 B and H checked as they started" "grep -q '^e7_E7B PASS exact7 .*: 7/7 identical to g1311101804-x28h, slots MATCHED' $O/gates.txt && D | grep -q '^OFF = UNCHANGED .*: PASS' && grep -q '^env_L40B PASS 1 engine start(s) (pfy)' $O/gates.txt && grep -q '^env_L40H PASS 1 engine start(s) (pfy)' $O/gates.txt"
chk "A2 X8: EQUALITY PASS from the binary's line + exit code, on the 5080, --out in the gap's folder; graded on A1's width histogram -> SCREEN PASS with the next step" "grep -q '^x8_X8 PASS EQUALITY PASS' $O/gates.txt && grep -q 'CUDA_VISIBLE_DEVICES the 5080' $O/summary.txt && grep -q -- \"--out $O/X8/x8-result.txt\" $O/summary.txt && D | grep -q '^X8 GRADE (A2): SCREEN PASS - .*A1.s width histogram (720 windows .*whole-window test'"
chk "A2 the greedy-pick comparisons in the same windows ran (BPICK / QPICK / HPICK INFO, mismatches 0 on the mock); WIDTHS read; no fake engine left" "[ \$(grep -cE '^fww_(B|Q|H)PICK INFO differences in the same windows .*mismatches 0' $O/gates.txt) = 3 ] && D | grep -q '^WIDTHS (A2, the record REC): 720 windows' && noleft"
setup; run A2H $GD/arms/A2.json MOCK_HCP_OFF=1 MOCK_X8_KILL=1
chk "A2H HC_PERSIST's 'is off here' line: line_H* FAIL -> HC_PERSIST NOT DECIDED; X8 FAIL (exit 1) -> KILL THIS ROUND (correctness)" "grep -q '^line_H1 FAIL' $O/gates.txt && D | grep -q '^HC_PERSIST (A2, .*): NOT DECIDED' && grep -q '^x8_X8 KILL KILL THIS ROUND (correctness)' $O/gates.txt && D | grep -q '^X8 GRADE (A2): KILL THIS ROUND (correctness)'"
setup; run A2S $GD/arms/A2.json MOCK_X8_SLOW=1 MOCK_LOGIT_SHIFT_AT=HH
chk "A2S HH's top-1 logits moved: hcd_HCMP FAIL -> HC_PERSIST's contract BROKEN; X8 lower bound 1.03 > 1.01 -> KILL THIS ROUND (slower)" "grep -q '^hcd_HCMP FAIL' $O/gates.txt && D | grep -q '^HC_PERSIST (A2, .*the decode-path check hcd_HCMP FAILED' && D | grep -q '^X8 GRADE (A2): KILL THIS ROUND (slower)'"
setup; run A2R $GD/arms/A2.json MOCK_X8_RCBAD=1
chk "A2R X8's line says exit 0 but the binary exited 2: the equality NOT DECIDED, the grade NOT DECIDED" "grep -q '^x8_X8 NOTDECIDED .*but the binary exited 2' $O/gates.txt && D | grep -q '^X8 GRADE (A2): NOT DECIDED'"
setup; run A4 $GD/arms/A4.json
chk "A4 exit 0; every worker / CCD / aux arm's pool line PASSed (the mapping recorded); the clocks recorded during every start (REC too: the arm file's nvsmi)" "[ $RC = 0 ] && [ \$(grep -cE '^line_(W15|W12|W8|CCD|AUX)[abc] PASS' $O/gates.txt) = 11 ] && [ \$(ls $O/nvsmi/*.csv | wc -l) = 12 ] && D | grep -q '^CLOCKS (A4): nvidia-smi during 11 of 11 start(s)'"
chk "A4 8 workers 6 % slower -> DROP; the root-only X5 arms named as LIMITS; no nvidia-smi left" "D | grep -q '^workers 8 vs 15 (A4, .*): DROP - ms/window .*(+6' && D | grep -q 'ROOT-ONLY X5 ARMS, RECORDED AS LIMITS' && ! pgrep -f 'bin/nvidia-sm[i] --query-gpu' > /dev/null"
setup; run A5 $GD/arms/A5.json
chk "A5 SPEC_COST not faster: a5speed FAIL, the sampled test NOT run, SPEC_COST DROP" "[ $RC = 0 ] && grep -q '^a5speed FAIL' $O/gates.txt && grep -q '^skip_SQR1 INFO when: gate a5speed is FAIL' $O/gates.txt && D | grep -q '^SPEC_COST (A5, free-running, decode tok/s): DROP'"
chk "A5 the served-policy arm shows DRAFT_CUM's start line, the SPEC_COST arm does not (line gates PASS)" "[ \$(grep -cE '^line_S[BC][123] PASS' $O/gates.txt) = 6 ] && ! grep -q '\"STRATA_DRAFT_CUM\":' $O/configs/SC1.json && ! grep -q '\"STRATA_COST_GATE\":' $O/configs/SC1.json && grep -q '\"STRATA_SPEC_COST\": \"1\"' $O/configs/SC1.json && grep -q '\"STRATA_DRAFT_CUM\": \"1\"' $O/configs/SB1.json"
setup; run A5F $GD/arms/A5.json MOCK_SC_FASTER=1
chk "A5F SPEC_COST 7 % faster: the sampled test runs (R1 X1 R2, ids, scorer, decide) and PASSes -> KEEP CANDIDATE" "grep -q '^a5speed PASS' $O/gates.txt && [ \$(grep -cE '^env_SQ(R1|X1|R2) PASS' $O/gates.txt) = 3 ] && grep -q '^sqsc_SQSC PASS' $O/gates.txt && grep -q '^sq_X1 PASS' $O/gates.txt && D | grep -q '^SPEC_COST (A5, .*): KEEP CANDIDATE'"
setup; run A5X $GD/arms/A5.json MOCK_SC_FASTER=1 MOCK_SQ_RC=1
chk "A5X faster but the sampled test FAILs: DROP (CORRECTNESS)" "grep -q '^sq_X1 FAIL' $O/gates.txt && D | grep -q '^SPEC_COST (A5, .*): DROP (CORRECTNESS)'"
# A3p (Karl 11-16): the share pinned at 0.40 on the base and on MIN1, beside the base as served
setup; run A3p $GD/arms/A3p.json MOCK_PIN_REPEATS=1
chk "A3p exit 0; the order REC AVM, then base-pinned / MIN1-pinned / base-free x 4" "[ $RC = 0 ] && [ \"\$(order)\" = 'REC AVM FBP1 FMP1 FBF1 FBP2 FMP2 FBF2 FBP3 FMP3 FBF3 FBP4 FMP4 FBF4 ' ]"
chk "A3p the pinned configs carry exactly --pcie-frac 0.40 (MIN1's too), the free base none; every start's line gate PASS (no probe / share line when pinned)" "$PY -c \"import json, sys; c = {t: json.load(open('$O/configs/' + t + '.json')) for t in ('FBP1', 'FMP1', 'FBF1')}; p = lambda x: [x['args'][i + 1] for i, v in enumerate(x['args']) if v == '--pcie-frac']; sys.exit(not (p(c['FBP1']) == ['0.40'] and p(c['FMP1']) == ['0.40'] and p(c['FBF1']) == [] and c['FMP1']['env'].get('STRATA_PCIE_MIN1') == '1' and 'STRATA_PCIE_MIN1' not in c['FBP1']['env']))\" && [ \$(grep -cE '^line_(FBP|FMP|FBF)[1-4] PASS' $O/gates.txt) = 12 ]"
chk "A3p the decision: MIN1 at the pinned share with the read-back HOLDS, pinning a READ-OUT, BALANCE named as not pinnable in LIMITS" "D | grep -q '^PCIE_MIN1 at a pinned share 0.40 (A3p, free-running, decode tok/s): [A-Z].* contract (policy): the read-back (AVM): 512 admitted slots read back, 0 differ' && D | grep -q '^pinning the share (base 0.40 vs base free) (A3p, free-running, decode tok/s): READ-OUT (' && D | grep -q '^LIMITS (A3p): BALANCE is not in this gap: by the engine code a given --pcie-frac unhooks'"
chk "A3p REPEAT: the pinned arms the same in every start (MOCK_PIN_REPEATS), the free base never; SHARES: the free starts settled 0.40, the pinned ones no share line" "D | grep -qE '^REPEAT \(A3p, base pinned 0.40\): ([0-9]+)/\\1 seeded requests gave the same output in all 4 counted starts' && D | grep -qE '^REPEAT \(A3p, MIN1 pinned 0.40\): ([0-9]+)/\\1 seeded' && D | grep -qE '^REPEAT \(A3p, base free \(as served\)\): 0/[0-9]+ seeded' && D | grep -q '^SHARES (A3p): FBF1 settled 0.40 (1 line(s)); .*FBP1 pinned 0.40 (no share line)'"
setup; run A3pX $GD/arms/A3p.json MOCK_PROBE_AT=FBP2 MOCK_SHARE_MOVE_AT=FBF3
chk "A3pX a PCIe probe line in the pinned FBP2: its line gate FAILs, the start left out -> MIN1 at the pinned share NOT DECIDED (3 base starts); FBF3's share move read out" "grep -q '^line_FBP2 FAIL .*PCIe probe' $O/gates.txt && D | grep -q '^PCIE_MIN1 at a pinned share 0.40 (A3p, .*): NOT DECIDED - 3 base / 4 arm start(s) complete' && D | grep -q 'FBF3 settled 0.45 (2 line(s): 0.40 -> 0.45)'"
# GBAL (Karl 11-16): BALANCE as served through exact7 (E7DIV), long40 and the sampled test
setup; run GBAL $GD/arms/GBAL.json MOCK_BAL_FASTER=1
chk "GBAL exit 0; the order FB / FL / FLM x 4, the read-back LMV, the sampled test (no speed precondition; its scorer SQSC between SQIDS and SQDEC), exact7 B S L L2, long40 B L, KL" "[ $RC = 0 ] && [ \"\$(order)\" = 'FB1 FL1 FLM1 FB2 FL2 FLM2 FB3 FL3 FLM3 FB4 FL4 FLM4 LMV SQR1 SQX1 SQR2 SQIDS SQDEC E7B E7S E7L E7L2 L40B L40L KL ' ] && grep -q '^sqsc_SQSC PASS' $O/gates.txt && [ \$(line_of $O/summary.txt 'the sampled test.s scorer SQSC') -gt \$(line_of $O/summary.txt 'cpu SQIDS:') ]"
chk "GBAL the configs: FL = FB + STRATA_PCIE_BALANCE=1, FLM = FL + MIN1, LMV = FLM + the read-back, none with --pcie-frac; E7S pins 0.40, E7L / E7L2 carry BALANCE and no --pcie-frac, every exact7 at --max-context 131072" "$PY -c \"import json, sys; c = {t: json.load(open('$O/configs/' + t + '.json')) for t in ('FB1', 'FL1', 'FLM1', 'LMV', 'E7B', 'E7S', 'E7L', 'E7L2')}; v = lambda x, k: x['args'][x['args'].index(k) + 1] if k in x['args'] else None; sys.exit(not (c['FL1']['args'] == c['FB1']['args'] and {k: x for k, x in c['FL1']['env'].items() if k != 'STRATA_PCIE_BALANCE'} == c['FB1']['env'] and v(c['FL1'], '--pcie-frac') is None and v(c['E7S'], '--pcie-frac') == '0.40' and {k: x for k, x in c['FLM1']['env'].items() if k != 'STRATA_PCIE_MIN1'} == c['FL1']['env'] and c['FLM1']['env'].get('STRATA_PCIE_MIN1') == '1' and v(c['FLM1'], '--pcie-frac') is None and v(c['LMV'], '--pcie-frac') is None and c['LMV']['env'].get('STRATA_ADAPT_FETCH_VERIFY') == '1' and c['LMV']['env'].get('STRATA_PCIE_BALANCE') == '1' and v(c['E7L'], '--pcie-frac') is None and c['E7L2']['env'].get('STRATA_PCIE_BALANCE') == '1' and all(v(c[t], '--max-context') == '131072' for t in ('E7B', 'E7S', 'E7L', 'E7L2'))))\""
chk "GBAL the gates: E7B 7/7 vs the stored run, E7S / E7L differ (expected), E7L2 7/7, long40 KL PASS both, the sampled test PASS" "grep -q '^e7_E7B PASS' $O/gates.txt && grep -q '^e7_E7S FAIL exact7 .*: 3/7' $O/gates.txt && grep -q '^e7_E7L FAIL exact7 .*: 3/7' $O/gates.txt && grep -q '^e7_E7L2 PASS exact7 .*: 7/7' $O/gates.txt && grep -q '^kl3_L_long40 PASS' $O/gates.txt && grep -q '^kl3_B_long40 PASS' $O/gates.txt && grep -q '^sq_X1 PASS' $O/gates.txt"
chk "GBAL the decision: BALANCE 3 % faster + the spread contract HOLDS (E7DIV PASS) -> KEEP CANDIDATE; REPEAT and SHARES read out" "D | grep -q '^PCIE_BALANCE (as served, share free) (GBAL, free-running, decode tok/s): KEEP CANDIDATE - .*contract (spread): ROUNDING-LEVEL BY THE REFERENCE SPREAD AND DISTRIBUTION-PRESERVING (E7DIV PASS: the arm 3/7 identical to the base, median matching prefix over the decode items 52 tokens; the rounding reference 3/7, 62 tokens' && D | grep -q '^REPEAT (GBAL, BALANCE): 0/' && D | grep -q '^SHARES (GBAL): FB1 settled 0.40' && D | grep -q '^OFF = UNCHANGED .*: PASS' && D | grep -q 'E7DIV PASS: the repeat E7L2 7/7 identical to E7L'"
chk "GBAL the stack: MIN1 on BALANCE against BALANCE (FL the base), MIN1's read-back from LMV under BALANCE HOLDS" "D | grep -q '^PCIE_MIN1 stacked on PCIE_BALANCE (share free) (GBAL, free-running, decode tok/s): KEEP CANDIDATE - .*4 v 4 starts); contract (policy): the read-back (LMV): 512 admitted slots read back, 0 differ' && D | grep -q '^ADMISSION READ-BACK under BALANCE + MIN1 (LMV, share free) (GBAL): HOLDS' && [ \$(grep -cE '^line_(FLM[1-4]|LMV) PASS' $O/gates.txt) = 5 ]"
setup; run GBALF $GD/arms/GBAL.json MOCK_BAL_FASTER=1 MOCK_E7_BAL_AT=5
chk "GBALF BALANCE's CLI outputs part far earlier than the reference's (median 6 vs 62): E7DIV FAIL -> DROP (CORRECTNESS) though faster" "D | grep -q '^PCIE_BALANCE (as served, share free) (GBAL, .*): DROP (CORRECTNESS) - .*E7DIV FAIL'"
setup; run GBALR $GD/arms/GBAL.json MOCK_BAL_FASTER=1 MOCK_E7_BAL_NOREP=1
chk "GBALR BALANCE's CLI form not byte-repeatable (E7L2 3/7) but its repeat within the reference spread (E7DIV): KEEP CANDIDATE (Karl 11-16: no 7/7)" "grep -q '^e7_E7L2 FAIL exact7 .*: 3/7' $O/gates.txt && D | grep -q '^PCIE_BALANCE (as served, share free) (GBAL, .*): KEEP CANDIDATE - .*E7DIV PASS: the repeat E7L2 3/7 identical to E7L'"
setup; run GBALRF $GD/arms/GBAL.json MOCK_BAL_FASTER=1 MOCK_E7_BAL_AT_FOR=E7L2:5
chk "GBALRF BALANCE's repeat parts from E7L far earlier than the reference (median 6 vs 62): the repeat's E7DIV FAIL -> DROP (CORRECTNESS)" "D | grep -q '^PCIE_BALANCE (as served, share free) (GBAL, .*): DROP (CORRECTNESS) - .*own CLI repeat beyond the rounding reference.*E7DIV FAIL: the repeat E7L2'"
setup; run GBALQ $GD/arms/GBAL.json MOCK_BAL_FASTER=1 MOCK_SQ_RC=1
chk "GBALQ the sampled test FAILs: DROP (CORRECTNESS)" "grep -q '^sq_X1 FAIL' $O/gates.txt && D | grep -q '^PCIE_BALANCE (as served, share free) (GBAL, .*): DROP (CORRECTNESS) - .*the sampled-distribution test FAILED'"
setup; run GBALS $GD/arms/GBAL.json MOCK_E7_BAL_NOLINE=1
chk "GBALS not faster, BALANCE's CLI line missing: the sampled test still ran (Karl: whatever the speed) and the verdict is NOT DECIDED (the CLI engagement), never a pass" "grep -q '^sq_X1 PASS' $O/gates.txt && D | grep -q '^PCIE_BALANCE (as served, share free) (GBAL, .*): NOT DECIDED\\|^PCIE_BALANCE (as served, share free) (GBAL, .*): DROP' && D | grep -q 'engagement line /^pcie model'"
# C256 (Karl 11-14): the daily at 262K vs 131K - memory, normal lengths, the long haystack
setup; run C256 $GD/arms/C256.json
chk "C256 exit 0; the order L262 then N131/N262 interleaved; the configs differ ONLY in --max-context (131072 / 262144) on the daily's engine, no P1 switch" "[ $RC = 0 ] && [ \"\$(order)\" = 'L262 N131a N262a N131b N262b N131c N262c ' ] && $PY -c \"import json, sys; a = json.load(open('$O/configs/N131a.json')); b = json.load(open('$O/configs/N262a.json')); ia, ib = a['args'].index('--max-context'), b['args'].index('--max-context'); sys.exit(not (a['args'][ia + 1] == '131072' and b['args'][ib + 1] == '262144' and a['env'] == b['env'] and a['args'][:ia] + a['args'][ia + 2:] == b['args'][:ib] + b['args'][ib + 2:] and '--vision' not in a['args'] and not any(k in a['env'] for k in ('STRATA_DECODE_TIMING', 'STRATA_SPEC_DEPTH'))))\""
chk "C256 the decision: MEMORY WITHIN THE FLOORS (pinned K/V 1.55 vs 3.10 GiB read from the start lines), NO COST AT NORMAL LENGTHS (both read-outs within noise), LONG CONTEXT PASS (every needle right, the context reused), the 262,144-as-daily proposal" "D | grep -q '^MEMORY (C256): WITHIN THE FLOORS - S131: pinned K/V 1.55-1.55 GiB for 131072-131072 cells.*S262: pinned K/V 3.1-3.1 GiB for 262144-262144' && D | grep -q '^NORMAL LENGTHS (C256, .*): NO COST AT NORMAL LENGTHS' && D | grep -q '^LONG CONTEXT (C256, the 262K config): PASS - the 201348-token haystack' && D | grep -q '^PROPOSAL (C256): 262,144 COSTS NOTHING AT NORMAL LENGTHS'"
setup; run C256S $GD/arms/C256.json MOCK_C256_SLOW=0.06 MOCK_C256_WRONG=1
chk "C256S 262K 6 % slower + one needle wrong: A COST AT NORMAL LENGTHS, LONG CONTEXT FAIL, no proposal to switch" "D | grep -q '^NORMAL LENGTHS (C256, .*): A COST AT NORMAL LENGTHS' && D | grep -q '^LONG CONTEXT (C256, the 262K config): FAIL - .*70% WRONG\\|^LONG CONTEXT (C256, the 262K config): FAIL - .*50% WRONG' && D | grep -q '^PROPOSAL (C256): NO PROPOSAL'"
setup; run C256R $GD/arms/C256.json MOCK_C256_NOREUSE=1 MOCK_VRAM5080=250
chk "C256R the context read again on one follow-up + the 5080 at 250 MiB free: LONG CONTEXT FAIL (not reused), MEMORY OUTSIDE A FLOOR" "D | grep -q '^LONG CONTEXT (C256, the 262K config): FAIL - .*reused by every follow-up: NO' && D | grep -q '^MEMORY (C256): OUTSIDE A FLOOR - .*5080 free 250 MiB'"
setup; run C256M $GD/arms/C256.json MOCK_LOWMEM_AT=N262b
chk "C256M MemAvailable under the floor during N262b (mem_N262b FAIL, the start left out): MEMORY OUTSIDE A FLOOR, never WITHIN" "grep -q '^mem_N262b FAIL' $O/gates.txt && D | grep -q '^MEMORY (C256): OUTSIDE A FLOOR - .*mem_N262b FAIL' && ! D | grep -q '^MEMORY (C256): WITHIN' && ! D | grep -q '^PROPOSAL (C256): 262,144'"
# B1 / X9: PRIVATE (Karl 11-13) - every raw output under the mock's private/ (700 / 600), only the text files in out/
PV=$M/private/gaps/B1
setup; run B1 $GD/arms/B1.json
chk "B1 exit 0; the order SLOFF CAP SLON; the corpus plans (slice 18, full 32) PASS; SLOFF / SLON sent the seeded six + 18, CAP the six + R2-s1 + 32; three records validate; both traces read back" "[ $RC = 0 ] && [ \"\$(order)\" = 'SLOFF CAP SLON TRC TRCS ' ] && grep -q '^cplan_slice PASS CORPUS PLAN OK (slice): 18 corpus request(s) (session 0: 18, others: 0)' $O/gates.txt && grep -q '^cplan_full PASS CORPUS PLAN OK (full): 32 corpus request(s) (session 0: 30, others: 2) after the 6 seeded ones + R2-s1 (R2-report54k, limit 600 s)' $O/gates.txt && ! grep -q 'R2-s1' $PV/corpus-slice.json && [ \$(grep -c . $PV/req/SLOFF/rec.jsonl) = 24 ] && [ \$(grep -c . $PV/req/SLON/rec.jsonl) = 24 ] && [ \$(grep -c . $PV/req/CAP/rec.jsonl) = 39 ] && sed -n 7p $PV/req/CAP/rec.jsonl | grep -q '\"name\": \"R2-s1\"' && [ \$(grep -cE '^rec_(SLOFF|SLON|CAP) PASS' $O/gates.txt) = 3 ] && grep -q '^trc_TRC PASS' $O/gates.txt && grep -q '^trc_TRCS PASS' $O/gates.txt"
chk "B1 the trace switches only on SLON / CAP; the overhead READ-OUT (SLON vs SLOFF); X10 LOW-CONFIDENCE in the limits" "grep -q '\"--dump-routing-v2\"' $PV/configs/CAP.json && grep -q 'STRATA_ROUTE_TRACE_CAND' $PV/configs/CAP.json && grep -q '\"--dump-routing-v2\"' $PV/configs/SLON.json && ! grep -q 'dump-routing' $PV/configs/SLOFF.json && D | grep -q '^TRACE OVERHEAD (SLON vs SLOFF, the slice) (B1, .*: READ-OUT' && D | grep -q 'X10 LOW-CONFIDENCE'"
chk "B1 PRIVATE: out/ holds only result / result-line / decision / summary / gates / rules; no corpus text in it; the private dirs 700, files 600; the server and engine logs inside private/" "[ -z \"\$(ls $O | grep -vxE 'result.txt|result-line.txt|decision.txt|decision.json|summary.txt|gates.txt|rules.txt')\" ] && ! grep -rqi 'synthetic' $O && [ -z \"\$(find $M/private -type d ! -perm 700)\" ] && [ -z \"\$(find $M/private -type f ! -perm 600)\" ] && [ \$(ls $PV/slogs | wc -l) = 3 ] && grep -q "^$PV/slogs/server_r24b1[0-9]*-SLOFF_mock.log\$" $PV/req/SLOFF/server-log-arg.txt && ! ls $M/slogs | grep -q '^server_r24b1' && [ \$(ls $M/private/logs/B1/engine-*.log | wc -l) = 3 ] && [ -f $M/private/logs/B1/driver-stderr.log ] && [ ! -e $M/logs/engine-B1-CAP.log ]"
setup; run X9 $GD/arms/X9.json
chk "X9 exit 0; B1's SLOFF (private) replayed three times on its first six requests (fidelity --prefix + samework --subset), the trace read back" "[ $RC = 0 ] && [ \$(grep -cE '^fid_(XOFF|XT|XOFF2) PASS .*the first 6 of the record' $O/gates.txt) = 3 ] && [ \$(grep -cE '^same_(XOFF|XT|XOFF2) PASS SAME WORK: 6 requests' $O/gates.txt) = 3 ] && D | grep -q 'candidate low-traffic intervals' && grep -q '^trc_TRC PASS' $O/gates.txt"
chk "X9 PRIVATE too: its raw outputs under private/gaps/X9, only the text files in out/" "[ -s $M/private/gaps/X9/rec/XT.wrec ] && [ -z \"\$(ls $O | grep -vxE 'result.txt|result-line.txt|decision.txt|decision.json|summary.txt|gates.txt|rules.txt')\" ] && [ -z \"\$(find $M/private -type f ! -perm 600)\" ]"
setup; run X14 $GD/arms/X14ref.json
chk "X14 exit 0; the command ran once with 8080 down (begin / end once), its output copied, the layout sampled until it ended, nothing left" "[ $RC = 0 ] && [ \$(nbeg) = 1 ] && [ \$(nend) = 1 ] && grep -q '^x14_X14 PASS exit 0, x14-result.txt copied' $O/gates.txt && [ -s $O/x14/x14-result.txt ] && grep -q 'x14mock' $O/x14/layout.txt && noleft"
setup

# ---------------------------------------------------------------- work/r22/port_gap4.sh's PG_MAY_START hook, on a SANDBOX copy
# (every path of the real script rewritten into scratch/mock/pg4sb - the research hold, the locks, NOTES, the Steam guard -
# the 45-s debounce 0; begin only: it takes a sandbox lock and finds no run-strata.sh there, so nothing outside is touched)
SB=$M/pg4sb; rm -rf "${SB:?}"; mkdir -p $SB/sc/tmp $SB/dr/tmp $SB/dr/run
sed -e "s|/home/USER/ai-speed-testing/strata-compare|$SB/sc|g" -e "s|/home/USER/ai/deep-research|$SB/dr|g" -e 's/sleep 45$/sleep 0/' \
  $WS/work/r22/port_gap4.sh > $SB/pg4.sh
chk "PG0 the sandbox copy names no path outside the sandbox (the hold, the locks, NOTES, the Steam guard)" "[ -z \"\$(grep -oE '/home/USER/ai[A-Za-z0-9_./-]*' $SB/pg4.sh | grep -v \"^$SB\")\" ] && grep -q 'PG_MAY_START' $SB/pg4.sh && grep -q 'sleep 0\$' $SB/pg4.sh"
( PG_MAY_START="exit 2" timeout 60 bash $SB/pg4.sh begin "r24 gap PGT: sandbox" > $SB/no.out 2>&1 8>&- 9>&- < /dev/null; echo $? > $SB/no.rc )
chk "PG1 PG_MAY_START fails right before the lock: exit 75, the hold lifted, no lock pid, nothing in NOTES" "[ \"\$(cat $SB/no.rc)\" = 75 ] && grep -q 'PG_MAY_START said no right before the lock' $SB/no.out && [ ! -e $SB/dr/tmp/bench2.hold ] && [ ! -s $SB/sc/tmp/port-gap.lockpid ] && [ ! -s $SB/dr/NOTES.md ]"
( PG_MAY_START="exit 0" timeout 60 bash $SB/pg4.sh begin "r24 gap PGT: sandbox" > $SB/yes.out 2>&1 8>&- 9>&- < /dev/null; echo $? > $SB/yes.rc )
chk "PG2 PG_MAY_START passes: begin opens as before (the sandbox lock taken, the hold set, the NOTES line)" "[ \"\$(cat $SB/yes.rc)\" = 0 ] && [ -s $SB/sc/tmp/port-gap.lockpid ] && grep -q 'phase 4 gap: r24 gap PGT' $SB/dr/tmp/bench2.hold && grep -q 'phase 4 gap BEGIN (r24 gap PGT' $SB/dr/NOTES.md"
[ -s $SB/sc/tmp/port-gap.lockpid ] && kill $(cat $SB/sc/tmp/port-gap.lockpid) 2> /dev/null; rm -f $SB/sc/tmp/port-gap.lockpid $SB/dr/tmp/bench2.hold $SB/dr/NOTES.md
( timeout 60 bash $SB/pg4.sh begin "r24 gap PGT: sandbox" > $SB/unset.out 2>&1 8>&- 9>&- < /dev/null; echo $? > $SB/unset.rc )
chk "PG3 PG_MAY_START unset: exactly the earlier behavior (opens; no hook line)" "[ \"\$(cat $SB/unset.rc)\" = 0 ] && [ -s $SB/sc/tmp/port-gap.lockpid ] && ! grep -q PG_MAY_START $SB/unset.out"
[ -s $SB/sc/tmp/port-gap.lockpid ] && kill $(cat $SB/sc/tmp/port-gap.lockpid) 2> /dev/null; rm -f $SB/sc/tmp/port-gap.lockpid

# ---------------------------------------------------------------- the starter against a stub driver
ST=$M/starter
cat > $ST/drv.sh <<'EOF'
#!/bin/bash
# stub driver: MODE busy1 (busy once, then done), hold, busy, noresult, engines, other; records its arguments
ST=__ST__
n=$(( $(cat $ST/count 2> /dev/null || echo 0) + 1 )); echo $n > $ST/count; echo "$*" > $ST/args
case $(cat $ST/mode) in
  busy1) if [ $n = 1 ]; then echo "not started (busy): mock" > $ST/result.txt; exit 1; fi; echo "DONE mock" > $ST/result.txt; exit 0;;
  busyclose) echo '[{"day": "mock", "mode": "pause", "start": 0, "end": null, "why": "mock: Karl paused"}]' > $WORKWIN_STATE
             echo "not started (busy): mock" > $ST/result.txt; exit 1;;
  hold) echo "HELD by the priority rule (mock)" > $ST/result.txt; exit 8;;
  busy) echo "not started (busy): mock" > $ST/result.txt; exit 1;;
  noresult) exit 1;;
  engines) echo "not run: engines still running after 8080 stopped (mock)" > $ST/result.txt; exit 5;;
  other) exit 9;;
esac
EOF
sed -i "s|__ST__|$ST|" $ST/drv.sh
printf '#!/bin/bash\necho "$*" >> %s/notify.log\n' $ST > $ST/notify.sh; chmod +x $ST/drv.sh $ST/notify.sh
cp $MK $ST/arm.json; echo "# mock rules" > $ST/rules.py; echo "# mock fw" > $ST/fw.py; echo "# mock afr" > $ST/afr.py
printf 'sha256 %s\nfw %s\narm %s\nstarter %s\nafr %s\n' $ST/drv.sh $ST/fw.py $ST/arm.json $GD/r24-start.sh $ST/afr.py > $ST/keys.txt
sha() { sha256sum "$1" | cut -c1-12; }
srun() {   # srun NAME MODE [VAR=VALUE ...]: the starter with its test overrides -> rc in RC
  local n=$1 mode=$2; shift 2
  rm -f $ST/count $ST/result.txt $ST/notify.log $ST/starter.log $ST/args $ST/ww.json; echo $mode > $ST/mode; rm -rf $ST/copies
  env R24S_DRIVER=$ST/drv.sh R24S_ARM=$ST/arm.json R24S_READY=$ST/MK.ready R24S_KEYS=$ST/keys.txt R24S_RULES=$ST/rules.py \
      R24S_UNITS=r24-mock-no-such-unit R24S_LOCKPID=$M/lockpid R24S_LOG=$ST/starter.log R24S_COPIES=$ST/copies \
      R24S_RESULT=$ST/result.txt R24S_POLL_S=1 R24S_RETRY_S=1 R24S_SETTLE_S=0 R24S_NOTIFY=$ST/notify.sh R24S_WORST=35 WORKWIN_STATE=$ST/ww.json \
      "$@" timeout 120 bash $GD/r24-start.sh MK > $ST/$n.out 2>&1; RC=$?
  cp $ST/starter.log $ST/$n.log 2> /dev/null
  echo "--- starter $n: rc $RC"
}
ready() { echo "reviewed by mock: sha256 $(sha $ST/drv.sh), rules $(sha $ST/rules.py), fw $(sha $ST/fw.py), arm $(sha $ST/arm.json), afr $(sha $ST/afr.py), starter $(sha $GD/r24-start.sh)" > $ST/MK.ready; }
setup; rm -f $ST/MK.ready; srun S1 busy1
chk "S1 no .ready -> exit 6, an alert, no try" "[ $RC = 6 ] && grep -q 'r24 gap MK not started' $ST/notify.log && [ ! -e $ST/count ]"
setup; ready; sed -i 's/, arm [0-9a-f]*//' $ST/MK.ready; srun S1b busy1
chk "S1b a .ready without the arm file's sha -> exit 6, no try, the key named" "[ $RC = 6 ] && [ ! -e $ST/count ] && grep -q 'does not name the current sha256 of arm' $ST/S1b.log"
setup; ready; sed -i 's/, starter [0-9a-f]*//' $ST/MK.ready; srun S1c busy1
chk "S1c a .ready without the starter's own sha -> exit 6, no try" "[ $RC = 6 ] && [ ! -e $ST/count ]"
setup; ready; sleep 600 > /dev/null 2>&1 < /dev/null & SP=$!; echo $SP > $M/lockpid; ( sleep 3; kill $SP; rm -f $M/lockpid ) & srun S2 busy1
chk "S2 waited for the open gap to close, busy once, then done: 2 tries, exit 0, 4 snapshots (driver + arm file), the arm snapshot passed" "[ $RC = 0 ] && [ \$(cat $ST/count) = 2 ] && grep -q 'a gap open: yes' $ST/S2.log && [ \$(ls $ST/copies | wc -l) = 4 ] && grep -q 'copies/arm-MK-' $ST/args"
setup; ready; srun S3 hold
chk "S3 the priority hold is final: 1 try, exit 8" "[ $RC = 8 ] && [ \$(cat $ST/count) = 1 ] && grep -q 'priority rule (final' $ST/S3.log"
setup; ready; srun S4 busy R24S_RETRY_FOR_S=4
chk "S4 busy past the retry window: exit 1, an alert, more than 1 try" "[ $RC = 1 ] && [ \$(cat $ST/count) -ge 2 ] && grep -q 'stayed busy' $ST/notify.log"
setup; ready; srun S5 noresult
chk "S5 the driver ended without a result line: exit 3, an alert, no retry" "[ $RC = 3 ] && [ \$(cat $ST/count) = 1 ] && grep -q 'without a result' $ST/notify.log"
setup; ready; srun S7 engines
chk "S7 engines left after 8080 stopped (exit 5): an alert, no retry" "[ $RC = 5 ] && [ \$(cat $ST/count) = 1 ] && grep -q 'r24 gap MK not run' $ST/notify.log"
setup; ready; srun S8 other
chk "S8 another driver instance (exit 9): an alert, no retry" "[ $RC = 9 ] && [ \$(cat $ST/count) = 1 ] && grep -q 'another r24 gap driver is running' $ST/notify.log"
setup; ready; srun S9 busy1 R24S_TEST_CORRUPT_SNAPSHOT=1
chk "S9 a snapshot that is not the reviewed file: exit 6, no try" "[ $RC = 6 ] && [ ! -e $ST/count ] && grep -q 'snapshot is not the reviewed file' $ST/notify.log"
setup; ready; echo "edited" >> $ST/drv.sh; srun S6 busy1
chk "S6 a driver edited after its review -> exit 6, no try" "[ $RC = 6 ] && [ ! -e $ST/count ]"
setup; ready; srun SW1 busy1 WORKWIN_NOW="2026-11-14 10:00"
chk "SW1 outside the working window (a Saturday): exit 1 before any try, the reason logged, no alert" "[ $RC = 1 ] && [ ! -e $ST/count ] && grep -q 'outside the working window: wait: paused: weekend' $ST/SW1.log && [ ! -s $ST/notify.log ]"
setup; ready; srun SW2 busyclose
chk "SW2 busy, then the window closed (Karl paused): no second try - exit 1 after 1 try, outside the working window" "[ $RC = 1 ] && [ \$(cat $ST/count) = 1 ] && grep -q 'outside the working window: wait: paused: mock: Karl paused' $ST/SW2.log"
setup; ready; srun SW3 busy1 WORKWIN_NOW="2026-11-16 17:30"
chk "SW3 Monday 17:30 with a 35-min worst case: would end after 18:00 -> exit 1, no try" "[ $RC = 1 ] && [ ! -e $ST/count ] && grep -q 'would end after the window' $ST/SW3.log"
setup; chk "S0 a bad gap name -> exit 2" "bash $GD/r24-start.sh 'a;b' > /dev/null 2>&1; [ \$? = 2 ]"

echo "--- MK decision.txt"; cut -c1-300 $M/out-MK/decision.txt
echo "--- A2 decision.txt"; cut -c1-300 $M/out-A2/decision.txt
echo "gap-mock-test: $NCHK checks, $([ $F = 0 ] && echo 'ALL CHECKS PASSED' || echo 'FAILED')"
exit $F
