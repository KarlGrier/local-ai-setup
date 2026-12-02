#!/bin/bash
# gap-mock-test.sh - runs gap-gate0216s2d.sh PART --mock against stubs under work/r25/gate-0216s2d/scratch/mock, and the
# starter gate-start.sh PART against a stub driver, and checks their outputs (gate 2B's gap-mock-test.sh form with gate 2A's
# exact7 / long40 stubs, copied, then changed for gate 2D). Every tool the driver calls is a stub there (with_server.sh,
# exact7.sh, guard.py, kcheck.sh, srv.sh, stopmon.sh, port_gap4.sh (it runs PG_MAY_START as the real one does), pf_yardstick.py,
# kernel_rule2 / 3, patchtest.sh, nvidia-smi, basalt_fix_rules.py's envcli, port0211_rules.py's envcheck, and prompt_client.py,
# whose stub RUNS THE REAL work/r25/gate-0216s2d/prompt_client.py - its run() against its own FakeServer, steered by MOCK_*: the
# real records reach the rules); the driver's mock mode skips the real preflight / file / engine / tree checks, never kills a
# real process, never queries the GPU and writes no NOTES.md / alert / ntfy. The rules run for real: gate0216s2d_rules.py
# (armenv on the stubs' fake /proc readings with its dump, pins, client, refs on mock references built here, promptplan, window
# on a mock clock and state file, acted, e7outs, bytes, pfystream, startlines on every start, decide), make_configs0216s2d.py
# (into the mock's folder, --no-sha, from the real s1 / s2 configs and 2A's / 2B's makers - read only), switch_rules.py
# startline, port0211_rules.py e7gate / lost / pcie, afetch_rules.py priority (on a mock state file). Fake engines are copies
# of sleep named g2dmock-eng (never strata*), stopped by the test. Nothing outside scratch/mock is written.
# Exit 0 = every check passed.
set -u -o pipefail
WS=/home/USER/ai-speed-testing/strata-compare; GD=$WS/work/r25/gate-0216s2d; M=$GD/scratch/mock
STAMP=$GD/scratch/mock-start.stamp; touch $STAMP
P=$WS/.venv/bin/python; PY="$P -I -B"
S2REAL=$WS/results/r25/port0216/r25-port0216-s2.json; P2H2A=$WS/results/r25/gate-0216s2a/configs/P2H.json
rm -rf $M; mkdir -p $M/bin $M/lib $M/kr $M/fr $M/ru $M/clients $M/logs $M/slogs $M/prof $M/starter $M/p216 $M/s16e
mkdir -p $M/y8/ref $M/y8/unfused $M/y8/cpushare
# ---------------------------------------------------------------- the stubs
cat > $M/clients/prompt_client.py <<'EOF'
# mock prompt_client.py URL OUTDIR --size S --label L --elog-base N: THE REAL work/r25/gate-0216s2d/prompt_client.py's run()
# against its own FakeServer (its stats lines into $ELOG, as an engine would), steered by: MOCK_CP_<arm>_<size> (the cold read
# rate x), MOCK_TTFT_<arm>_<size> (seconds added to every TTFT), MOCK_WRONG_AT=<tag> (wrong answers), MOCK_REREAD=<tag>:<f0-f3 |
# all>:<tokens | all>, MOCK_PRIO_AT=<tag> (the priority rule finds open weights during it); a 0.2 % pass-to-pass jitter. After the run: the engine's KV prefetch line when the start's config sets it
# (MOCK_KVPF=1 from with_server.sh), or on a P2 start with MOCK_PF_LEAK=1
import importlib.util, os, re, sys
from pathlib import Path
REAL = "/home/USER/ai-speed-testing/strata-compare/work/r25/gate-0216s2d/prompt_client.py"
s = importlib.util.spec_from_file_location("prompt_client_mock", REAL); C = importlib.util.module_from_spec(s); s.loader.exec_module(C)
a = sys.argv[1:]
url, out = a[0], a[1]
size = a[a.index("--size") + 1]
base = int(a[a.index("--elog-base") + 1]) if "--elog-base" in a else 0
E = os.environ
tag = Path(out).name
m = re.match(r"c\d+([PDK])(\d)$", tag)
arm, k = m.group(1), int(m.group(2))
jit = 1.0 + 0.002 * (k - 2)
fs = {"rate": 4400 * jit * float(E.get(f"MOCK_CP_{arm}_{size}", "1.0")), "warm_ms": max(1, round(40 * jit)),
      "ttft_add": float(E.get(f"MOCK_TTFT_{arm}_{size}", "0")), "wrong": E.get("MOCK_WRONG_AT") == tag}
rr = E.get("MOCK_REREAD", "")
if rr:
    tgt, fk, ex = rr.split(":")
    if tgt == tag:
        fs["reread"] = (10 ** 9 if ex == "all" else int(ex), None if fk == "all" else {int(fk[1:])})
if E.get("MOCK_PRIO_AT") == tag:   # (the priority rule finds open weights during this start)
    (Path(__file__).resolve().parents[1] / "state.json").write_text('{"repos": {"unsloth/Qwen4-Flash-GGUF": {"kind": "Flash", '
        '"access": {"private": false, "gated": false}, "weights": {"Qwen4-Flash-Q4_K_M.gguf": 1}, "first_seen": "mock"}}, "polls": 9}')
elog = E["ELOG"]
rc = C.run(url, out, size, "mock", elog, base, post=C.FakeServer(elog, **fs), wait_s=1, settle_s=0)
if E.get("MOCK_KVPF") == "1" or (arm == "P" and E.get("MOCK_PF_LEAK") == "1"):
    with open(elog, "a") as f:
        f.write("strata KV prefetch: 108 layer prefixes, single existing staging pool\n")
sys.exit(rc)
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
fake() { $M/engines/$1/g2dmock-eng 600 > /dev/null 2>&1 < /dev/null & echo $! >> $M/fake.pids; echo $!; }   # a fake engine (never named strata*)
export MOCK_KVPF=$($P -I -B - "$CFG" "$L" <<'PYEOF'
import json, os, re, sys
from pathlib import Path
cfg_path, lab = sys.argv[1], sys.argv[2]
M = Path(os.environ["SLOG"]).parents[1]
cfg = json.loads(Path(cfg_path).read_text())
env = dict(cfg.get("env", {}))
mm = re.search(r"c\d+([PDK])\d$", lab)
letter = mm.group(1) if mm else "?"
sw = {"D": "STRATA_KV_HOST_DMA", "K": "STRATA_KV_PREFETCH"}
if os.environ.get("MOCK_SWITCH_OFF") == letter:      # (the arm's switch not in its engine: the env checks fail)
    env.pop(sw[letter], None)
penv = dict(env)
if os.environ.get("MOCK_SWITCH_SERVER") == letter:   # (the arm's switch flipped in its server only: armenv catches it)
    penv[sw[letter]] = "0"
(M / "engine-env.json").write_text(json.dumps({"procs": [{"pid": 4242, "env": env, "sha12": os.environ.get("MOCK_P_SHA", "abcdefabcdef"),
    "parent_env": penv, "parent_argv": ["python", cfg["server"], "--engine", "strata", "--config", os.path.abspath(cfg_path)]}]}))
nostream = os.environ.get("MOCK_NOSTREAM_AT") and lab.endswith(os.environ["MOCK_NOSTREAM_AT"])
with open(cfg["log"], "a") as f:
    f.write("strata verify: the doorbell writes the CPU pool's Q8_K rows (mock)\nstrata mtp: EXACT speculative sampling on (STRATA_SPEC_EXACT)\n"
            "strata: cumulative draft length ON (STRATA_DRAFT_CUM mock)\nstrata: the cost gate prices draft steps 1-7 (mock)\n")
    if env.get("STRATA_PREFILL_V2") == "1":
        f.write("strata: prompt experts: v2 kernels for IQ3_XXS gate/up (17 of 48 layers), IQ4_NL down (39 of 48 layers) (STRATA_PREFILL_V2=1, adapted from Basalt)\n")
    if not nostream:
        f.write("strata generate: KV streaming: 32768 of 262144 cells per QSA layer in VRAM, the K/V in 3.09 GiB of pinned RAM\n")
    if env.get("STRATA_ADAPT_FETCH") == "2":
        f.write("strata serve: STRATA_ADAPT_FETCH=2: the PCIe share takes each layer's most-routed misses (mock)\n")
nopf = os.environ.get("MOCK_NOPF_AT") and lab.endswith(os.environ["MOCK_NOPF_AT"])
print("1" if env.get("STRATA_KV_PREFETCH") == "1" and not nopf else "0")
PYEOF
)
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
[ -n "${MOCK_LOST_AT:-}" ] && [[ $L == *"$MOCK_LOST_AT" ]] && echo "[strata] a request ended without an answer and without a finish reason; it is answered as an error" >> $SLOG
echo "=== mock $L done"
EOF
cat > $M/lib/exact7.sh <<'EOF'
#!/bin/bash
# mock exact7.sh LABEL CFG (PIN_CACHE, REF): MOCK_E7_<name> of 7 identical (default 7), slots MATCHED (MOCK_E7SLOTS_<name>=DIFFER:
# not); the prof files the driver reads (x-math with the patch-guard line; every item's .out and .err; the prompt items' .err
# with the KV streaming line - MOCK_NOSTREAM_E7=1: none - and, when CFG sets STRATA_KV_PREFETCH=1, the prefetch lines -
# MOCK_NOPF_E7=1: none); MOCK_KERR_E7=<name>: a kernel error; MOCK_GUARDS=6: six guards; MOCK_E7_SLEEP_AT=<name>: a slow run
M=$(dirname $(dirname $(readlink -f $0)))
L=$1; n=${L##*-}; v=MOCK_E7_$n; k=${!v:-7}; vs=MOCK_E7SLOTS_$n; sl=${!vs:-MATCHED}
[ "${MOCK_E7_SLEEP_AT:-}" = "$n" ] && sleep ${MOCK_E7_SLEEP_S:-20}
if [ "${MOCK_KERR_E7:-}" = "$n" ]; then
  : > $M/prof/$L-x-math.out
  $M/engines/engine-r25p0216s2/g2dmock-eng 600 > /dev/null 2>&1 < /dev/null & echo $! >> $M/fake.pids; echo $! > $M/kerr-engine.pid
  echo "Xid 79 (mock): during exact7 $n" > $M/kernel_error; sleep 3
fi
g="strata patch guards: 7 checked, 0 off [spec_exact side_mixer router_q8k qsa_split_attn draft_cum gr_fork prefill_v2]"
[ "${MOCK_GUARDS:-7}" = 6 ] && g="strata patch guards: 6 checked, 0 off [spec_exact side_mixer router_q8k qsa_split_attn draft_cum gr_fork]"
pfk=0; grep -q '"STRATA_KV_PREFETCH": "1"' $2 && pfk=1
for it in x-math s-math x-code s-code x-p2000 x-32k x-112k; do
  echo "output : 1 2 3 $it" > $M/prof/$L-$it.out; printf 'expert cache 2500 slots\nCUDA1: 3300 additional experts\n' > $M/prof/$L-$it.err
done
for it in x-p2000 x-32k x-112k; do
  [ "${MOCK_NOSTREAM_E7:-0}" = 1 ] || echo "strata generate: KV streaming: 32768 of 131072 cells per QSA layer in VRAM, the K/V in 1.55 GiB of pinned RAM" >> $M/prof/$L-$it.err
  case $it in x-p2000) np=0;; x-32k) np=24;; *) np=96;; esac
  [ $pfk = 1 ] && [ "${MOCK_NOPF_E7:-0}" != 1 ] && echo "strata KV prefetch: $np layer prefixes, single existing staging pool" >> $M/prof/$L-$it.err
done
printf '%s\noutput : 1 2 3 x-math\n' "$g" > $M/prof/$L-x-math.out
echo "exact7 $L: $k/7 identical to ${REF:-C*13}"
echo "exact7-slots $L: 2500+3300 slots (5080 + 4060 Ti); ${REF:-C*13}: 2500+3300 -> $sl"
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
printf '#!/bin/bash\nif [ -n "${MOCK_LOSSY:-}" ] && [ "$(basename "$CFG")" = "$MOCK_LOSSY" ]; then echo "lossless cfg: FAIL STRATA_ROUTE_TAIL_SKIP=1 (mock; CFG=$CFG)"; else echo "lossless cfg: PASS (tail skip 0, mock; CFG=$CFG ELOG=$ELOG); log clean"; fi\n' > $M/lib/patchtest.sh
cat > $M/kr/port_gap4.sh <<'EOF'
#!/bin/bash
# mock port_gap4.sh begin WHAT | end: PG_MAY_START right before the lock (its "no" = exit 75, no lock), a lock holder (sleep), the hold
M=$(dirname $(dirname $(readlink -f $0)))
case $1 in
  begin) echo "begin $2" >> $M/pg4.log
         if [ -n "${PG_MAY_START:-}" ]; then
           [ -n "${MOCK_BEGIN_NOW:-}" ] && export G2D_NOW="$MOCK_BEGIN_NOW" WORKWIN_NOW="$MOCK_BEGIN_NOW"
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
# mock pf_yardstick.py run CFG OUTDIR --set long40: 40 first-token logit files (= the mock p216's; MOCK_LOGITS_DIFF_<dir>=N: the
# first N changed), index.json, stderr.txt (no KV streaming line: pf_yardstick drops --kv-resident; a prefetch line per prompt
# with 0 prefixes when CFG sets STRATA_KV_PREFETCH=1)
import json, os, sys
from pathlib import Path
cfg, out = json.loads(Path(sys.argv[2]).read_text()), Path(sys.argv[3]); out.mkdir(parents=True, exist_ok=True)
nd = int(os.environ.get(f"MOCK_LOGITS_DIFF_{out.name}", "0"))
for i in range(40):
    (out / f"first.{i}").write_bytes((b"mock logits changed %d\n" if i < nd else b"mock logits %d\n") % i)
(out / "index.json").write_text(json.dumps({"prompts": 40}))
pf = cfg.get("env", {}).get("STRATA_KV_PREFETCH") == "1"
(out / "stderr.txt").write_text("strata generate: session is up (mock)\n" + ("strata KV prefetch: 0 layer prefixes, single existing staging pool\n" * 40 if pf else ""))
print("pf_yardstick: 40 prompts (mock)")
EOF
cat > $M/kr/kernel_rule2.py <<'EOF'
import os, sys
c = sys.argv[sys.argv.index("--cands") + 1]
print(f"{c}      top-1 37/40  KL mean 0.112368  p90 0.280592  rows > 1: 1  (max 1.9281, not judged)  -> " + os.environ.get("MOCK_KL2", "PASS"))
EOF
cat > $M/kr/kernel_rule3.py <<'EOF'
import os, sys
c = sys.argv[sys.argv.index("--cands") + 1]
print(f"{c}      KL mean 0.112368  p90 0.280592  rows > 1: 1  changed top-1 3/40  NLL 4.1292 (+0.0019)  -> " + os.environ.get("MOCK_KL3", "PASS"))
EOF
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
cat > $M/bin/nvidia-smi <<'EOF'
#!/bin/bash
M=$(dirname $(dirname $(readlink -f $0))); n=$(( $(cat $M/nvsmi.count 2> /dev/null || echo 0) + 1 )); echo $n > $M/nvsmi.count
exit 0
EOF
chmod +x $M/lib/*.sh $M/kr/*.sh $M/bin/nvidia-smi
mkdir -p $M/engines/engine-r25p0216s2; cp /bin/sleep $M/engines/engine-r25p0216s2/g2dmock-eng
# (the mock references: 2A's exact7 reference g2amock-p216a - its 7 outputs and e7ref.json -, p216 = s16e, gap 8's dirs)
for it in x-math s-math x-code s-code x-p2000 x-32k x-112k; do echo "output : 1 2 3 $it" > $M/prof/g2amock-p216a-$it.out; done
for i in $(seq 0 39); do printf 'mock logits %d\n' $i > $M/p216/first.$i; printf 'mock logits %d\n' $i > $M/s16e/first.$i; done
echo '{"prompts": 40}' | tee $M/p216/index.json $M/s16e/index.json $M/y8/ref/index.json $M/y8/unfused/index.json $M/y8/cpushare/index.json > /dev/null
$PY - $GD/gate0216s2d_rules.py $M $P2H2A <<'PYEOF'
import importlib.util, json, sys
from pathlib import Path
s = importlib.util.spec_from_file_location("r", sys.argv[1]); r = importlib.util.module_from_spec(s); s.loader.exec_module(r)
M = Path(sys.argv[2])
items = {it: r.e7_hash(M / "prof", "g2amock-p216a", it) for it in r.E7_ITEMS}
(M / "e7ref.json").write_text(json.dumps({"label": "g2amock-p216a", "engine_sha": "abcdefabcdef", "config_sha": r.sha(sys.argv[3], 16),
                                          "items": items, "slots": [[2500, 3300]]}, indent=1))
PYEOF
cp $M/e7ref.json $M/e7ref.good.json
# (a bad stage-2 config: the fork back on - the PIN / CONFIG FAIL case); an edited client copy
$P -I -B -c "import json, sys; c = json.load(open(sys.argv[1])); c['env']['STRATA_GR_FORK'] = '1'; json.dump(c, open(sys.argv[2], 'w'), indent=2)" $S2REAL $M/s2-forkon.json
{ cat $GD/prompt_client.py; echo "# edited (mock)"; } > $M/client-edited.py
NEXTL=$($PY -c "import importlib.util as u; s = u.spec_from_file_location('r', '$GD/gate0216s2d_rules.py'); m = u.module_from_spec(s); s.loader.exec_module(m); print(m.NEXT_LINE)")
DECL=$($PY -c "import importlib.util as u; s = u.spec_from_file_location('r', '$GD/gate0216s2d_rules.py'); m = u.module_from_spec(s); s.loader.exec_module(m); print(m.DECODE_LINE)")
CLEAR='{"repos": {"Qwen/Qwen4-Flash": {"kind": "Flash", "access": {"private": false, "gated": "manual"}, "weights": {"model-00001.safetensors": 1}}}, "polls": 3, "last_poll": "mock"}'
ORD1='c128P1,c128D1,c200P1,c200D1,c128D2,c128P2,c200D2,c200P2,c128P3,c128D3,c200P3,c200D3,c128D4,c128P4,c200D4,c200P4,'
ORD2='c128P1,c128K1,c200P1,c200K1,c128K2,c128P2,c200K2,c200P2,c128P3,c128K3,c200P3,c200K3,c128K4,c128P4,c200K4,c200P4,'
WN="WITHIN NOISE"

# ---------------------------------------------------------------- the driver scenarios
F=0; NCHK=0
chk() { NCHK=$((NCHK + 1)); if eval "$2"; then echo "  ok   $1"; else echo "  FAIL $1"; F=1; fi; }
O=$M/out
setup() {   # a clean mock state (the watch state CLEAR, no gap open, no hold, no hooks left; 2D-1's verdict there for d2)
  [ -s $M/lockpid ] && kill $(cat $M/lockpid) 2> /dev/null
  for fp in $(cat $M/fake.pids 2> /dev/null); do kill $fp 2> /dev/null; done
  rm -f $M/pg4.log $M/lockpid $M/hold $M/engine-env.json $M/leftover $M/nvsmi.count $M/wdg.log $M/gate0216s2d-priority-done $M/driver.pid
  rm -f $M/fake.pids $M/*-engine.pid $M/kernel_error $M/vmswap.kB $M/memav.GB $M/paid-env-*.txt $M/vmstat $M/swapused.MB
  rm -rf $M/logs $M/slogs $M/rb-cache $O; mkdir -p $M/logs $M/slogs
  find $M/prof -name 'g2d*' -delete
  cp $M/e7ref.good.json $M/e7ref.json
  echo "$CLEAR" > $M/state.json; echo '[]' > $M/ww.json
  echo "2D-1 PD: NOT ADOPTABLE - WITHIN NOISE AT 128K, 200K (mock)" > $M/d1-verdict.txt
}
run() {   # run NAME PART [VAR=VALUE ...]: the driver in mock mode -> $M/NAME.out, rc in RC
  local n=$1 pt=$2; shift 2
  env "$@" timeout 900 bash $GD/gap-gate0216s2d.sh $pt --mock > $M/$n.out 2>&1; RC=$?
  rm -rf $M/out-$n; cp -r $O $M/out-$n 2> /dev/null
  echo "--- scenario $n ($pt): driver rc $RC"
}
bgrun() {   # bgrun NAME PART WAITFILE PATTERN [VAR=VALUE ...]: the driver in the background; TERM once PATTERN shows in WAITFILE
  local n=$1 pt=$2 wf=$3 pat=$4 i; shift 4
  env "$@" bash $GD/gap-gate0216s2d.sh $pt --mock > $M/$n.out 2>&1 & local dp=$!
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
starts() { grep -oE 'server g2d[12][0-9]+-[A-Za-z0-9]+ ' $O/summary.txt | sed -E 's/^server g2d[12][0-9]+-//; s/ $//' | tr '\n' ','; }
DRV=$GD/gap-gate0216s2d.sh

# U: a bad argument runs nothing - the check itself and its place (the first command); the shell rules
sed -n '1,/^case "\$#:/p' $DRV > $M/argcheck.sh; echo 'echo PAST-THE-CHECK' >> $M/argcheck.sh
chk "U bad arguments (none, --mock alone, d3, d1 --bogus, d1 --mock extra): exit 2, nothing after the check" "for a in '' '--mock' 'd3' 'd1 --bogus' 'd1 --mock extra'; do bash $M/argcheck.sh \$a > $M/U.out 2>&1; [ \$? = 2 ] && ! grep -q PAST $M/U.out && grep -q 'nothing run' $M/U.out || exit 1; done; bash $M/argcheck.sh d2 --mock > $M/U.out 2>&1; grep -q PAST $M/U.out"
chk "U the check is the driver's first command (only set / exec / WS= before it)" "[ -z \"\$(sed -n '1,/^case \"\$#:/p' $DRV | grep -vE '^#|^\$|^set -u -o pipefail\$|^exec 8>&- 9>&-|^WS=|^case ')\" ]"
chk "U no cd command in the shell scripts (driver, starter), no os.chdir in the Python files, no /tmp path in any" "! grep -nE '(^[[:space:]]*|[;&|(][[:space:]]*)cd [\$/A-Za-z~]' $DRV $GD/gate-start.sh && ! grep -n 'os.chdir' $GD/gate0216s2d_rules.py $GD/make_configs0216s2d.py && ! grep -nE '[ =\"]/tmp/' $DRV $GD/gate0216s2d_rules.py $GD/make_configs0216s2d.py $GD/gate-start.sh"
chk "U every alert is a critical 'Strata gaps' notify-send; no pgrep -f / pkill in the driver or starter; every background child of the driver closes fd 8 / 9" "! grep -nE 'notify-send' $DRV $GD/gate-start.sh | grep -v -- '-a \"Strata gaps\" -u critical' | grep -v 'NOTIFY:-notify-send' && ! grep -nE 'pgrep -f|pkill' $DRV $GD/gate-start.sh && [ -z \"\$(grep -nE '[^&]& (WGP|KGP|RWP|JP|WDG)=' $DRV | grep -v '8>&- 9>&-')\" ] && grep -q '^exec 8>&- 9>&-' $DRV && grep -q '^exec 8>&- 9>&-' $GD/gate-start.sh"
chk "U the client copy is 2B's reviewed client byte for byte" "cmp -s $GD/prompt_client.py $WS/work/r25/gate-0216s2b/prompt_client.py"

setup; sleep 0 & wait $!; echo $! > $M/driver.pid   # (a stale pid file: a dead pid)
run A1 d1 MOCK_SELFTEST=1 MOCK_PUSHOUT_AT=-c128P1
chk "A1 exit 0, result DONE, a stale pid file taken over and gone at the exit" "[ $RC = 0 ] && grep -q '^DONE (measurements only, nothing switched' $O/result.txt && [ ! -e $M/driver.pid ]"
chk "A1 verdict (PD = P2): '2D-1 PD: NOT ADOPTABLE - WITHIN NOISE AT 128K, 200K' / EXACTNESS EXACT / COLD both within noise / NEEDLES all right / DECODE NOT MEASURED / NOTHING SWITCHES" "[[ \"\$(V)\" == '2D-1 PD: NOT ADOPTABLE - WITHIN NOISE AT 128K, 200K'* ]] && [[ \"\$(VN 2)\" == 'EXACTNESS EXACT - exact7 7/7'*\"exactness rests on exact7's x-32k / x-112k items + the cold needles\"* ]] && [ \"\$(VN 3)\" = 'COLD 128K $WN, 200K $WN' ] && [ \"\$(VN 4)\" = 'NEEDLES cold P2 8/8, PD 8/8; warm P2 32/32, PD 32/32 (INFO)' ] && [ \"\$(VN 5)\" = \"$DECL\" ] && [ \"\$(VN 6)\" = \"$NEXTL\" ]"
chk "A1 before begin: the window (100 min), the rules' selftest, CONFIG CHECK OK (part d1), the 5 pin gates, CLIENT OK, E7REF OK, P216 OK, PROMPT PLAN OK, rules.txt, the window again (90 min)" "b=\$(line_of $O/summary.txt 'mock port_gap4: gap open'); for p in 'the working window: a 100-min run' 'gate0216s2d selftest: [0-9]* checks, 0 failure' 'CONFIG CHECK OK: part d1' 'CLIENT OK' 'E7REF OK: 2A.s exact7 reference g2amock-p216a' 'P216 OK' 'PROMPT PLAN OK: the cold texts are stage 1' 'rules frozen' 'the working window: a 90-min run'; do x=\$(line_of $O/summary.txt \"\$p\"); [ -n \"\$x\" ] && [ \$x -lt \$b ] || exit 1; done; for k in pins pins_p2 pins_p2h pins_arm pins_armh cfg client_ok e7ref_ok p216_ok promptplan; do grep -q \"^\$k PASS\" $O/gates.txt || exit 1; done; grep -q '^pins_arm PASS PD.json: all 27 pins and all 4 keys (STRATA_KV_HOST_DMA=1' $O/gates.txt"
chk "A1 port_gap4 begin once, end once; the gap closed; the order: exact7 (pd216 vs g2amock-p216a), long40 (pd216), then the 16 cold starts in 2B's turned order (4 passes); no control run" "[ \$(nbeg) = 1 ] && [ \$(nend) = 1 ] && [ ! -e $M/lockpid ] && [ \$(line_of $O/summary.txt 'exact7 g2d1[0-9]*-pd216 (PDH.json against g2amock-p216a') -lt \$(line_of $O/summary.txt 'long40 pfy: pf_yardstick long40 on PDH.json') ] && [ \$(line_of $O/summary.txt 'long40 pfy:') -lt \$(line_of $O/summary.txt 'server g2d1[0-9]*-c128P1 ') ] && [ \"\$(starts)\" = '$ORD1' ] && ! grep -q 'p216c' $O/summary.txt && ! grep -qE '^(e7_ctl|bytes_ctl) ' $O/gates.txt"
chk "A1 exactness gates: e7_arm PASS (7/7, MATCHED), env_pd216_e7 PASS, guards PASS, acted_e7 PASS (the staged path), env_pfy PASS, bytes_arm PASS (0 of 40), kl2_arm / kl3_arm PASS, pfy_stream INFO 0 streaming lines" "grep -q '^e7_arm PASS exact7 g2d1[0-9]*-pd216: 7/7, slots MATCHED' $O/gates.txt && for k in env_pd216_e7 guards acted_e7 env_pfy bytes_arm kl2_arm kl3_arm; do grep -q \"^\$k PASS\" $O/gates.txt || exit 1; done; grep -q '^bytes_arm PASS 0 of 40 first-token logit files differ' $O/gates.txt && grep -q '^pfy_stream INFO the long40 engine.s log: 0 .KV streaming. line' $O/gates.txt && grep -q '^acted_e7 PASS ACTED: the staged path in x-p2000' $O/gates.txt"
chk "A1 every server start's env, armenv (both switches) and fetch start line PASS: 16 starts = 48 gates; no void / foreign / fatal / rc / swap / mem / timeout; PD's dump holds DMA 1, P2's DMA 0; the configs P2.json / PD.json" "[ \$(grep -cE '^(env|fenv|line)_c(128|200)[PD][1-4] PASS' $O/gates.txt) = 48 ] && ! grep -qE '^(void|foreign|fatal|rc|swap|mem|timeout)_' $O/gates.txt && grep -q '^fenv_c128D1 PASS ARM ENV OK: .*STRATA_KV_HOST_DMA=1, STRATA_KV_PREFETCH=unset' $O/gates.txt && grep -q '^fenv_c128P1 PASS ARM ENV OK: .*STRATA_KV_HOST_DMA=0' $O/gates.txt && grep -q '\"STRATA_KV_HOST_DMA\": \"1\"' $O/englog/c200D3.env.json && grep -q '\"STRATA_KV_HOST_DMA\": \"0\"' $O/englog/c200P3.env.json && grep -q 'server g2d1[0-9]*-c128D1 (PD.json)' $O/summary.txt && [ \$(wc -l < $O/cold/c200D3/rec.jsonl) = 5 ]"
chk "A1 after the gap on every counted start: 16 sl_ PASS (5/5 wanted, the staged path, the switches; no prefetch line), startlines_all 16 of 16; lossless_P (P2.json) / lossless_X (PD.json) and lost_answers PASS - after port_gap4.sh end" "[ \$(grep -cE '^sl_c(128|200)[PD][1-4] PASS 5/5 wanted lines' $O/gates.txt) = 16 ] && grep -q 'startlines_all: 16 of 16 counted starts' $O/decision.txt && for k in lossless_P lossless_X lost_answers; do grep -q \"^\$k PASS\" $O/gates.txt || exit 1; done; grep -q 'CFG=$O/configs/PD.json' $O/lossless-D.txt && grep -q 'CFG=$O/configs/P2.json' $O/lossless-P.txt && [ \$(line_of $O/summary.txt 'port_gap4.sh end: the daily back') -lt \$(line_of $O/summary.txt 'gate lossless_P PASS') ]"
chk "A1 the standing swap rule: c128P1's one push-out burst is logged only - info_swap_c128P1 INFO, no swap_c128P1; the decision's lines (cold with noise, WARM INFO, DECODE NOT MEASURED); nothing to NOTES / ntfy / alert (mock); the GPU watch ran" "grep -q '^info_swap_c128P1 INFO .*first swap-out episode' $O/gates.txt && ! grep -q '^swap_c128P1' $O/gates.txt && grep -q '^COLD 128k .*: WITHIN NOISE - prompt tok/s (engine) P2 ' $O/decision.txt && grep -q '^WARM 200k (INFO' $O/decision.txt && grep -q '^DECODE NOT MEASURED' $O/decision.txt && grep -q 'mock: would add to NOTES.md' $O/summary.txt && grep -q 'would send the ntfy note: v0.2.16 gate 2D-1 done - 2D-1 PD: NOT ADOPTABLE' $O/summary.txt && [ \$(cat $M/nvsmi.count) -gt 10 ] && ! [ $WS/logs/r25/gate0216s2d-d1 -nt $STAMP ]"
chk "A1 every test server got PAID_SEARCH_KIND=test and no run id; 16 servers" "for f in $M/paid-env-g2d*.txt; do grep -qx 'PAID_SEARCH_KIND=test' \$f && ! grep -q 'PAID_SEARCH_RUN' \$f || exit 1; done; [ \$(ls $M/paid-env-g2d*.txt | wc -l) = 16 ]"

setup; run F1 d1 MOCK_CP_D_128k=1.03 MOCK_CP_D_200k=1.03
chk "F1 PD 3 % faster at both sizes, exact: '2D-1 PD: ADOPTABLE - EXACT, FASTER AT 128K AND 200K (a proposal ...)'" "[ $RC = 0 ] && [[ \"\$(V)\" == '2D-1 PD: ADOPTABLE - EXACT, FASTER AT 128K AND 200K (a proposal: Karl decides; nothing switches)' ]] && [ \"\$(VN 3)\" = 'COLD 128K FASTER, 200K FASTER' ] && grep -q '^ADOPTABLE: YES (a proposal)' $O/decision.txt"
setup; run S1 d1 MOCK_CP_D_200k=0.95
chk "S1 PD 5 % slower at 200K: '2D-1 PD: NOT ADOPTABLE - SLOWER AT 200K', COLD 128K within noise" "[ \"\$(V)\" = '2D-1 PD: NOT ADOPTABLE - SLOWER AT 200K' ] && [ \"\$(VN 3)\" = 'COLD 128K $WN, 200K SLOWER' ]"
setup; run S1T d1 MOCK_CP_D_128k=1.03 MOCK_CP_D_200k=1.03 MOCK_TTFT_D_128k=2.0
chk "S1T PD's engine read 3 % faster but its TTFT 2 s longer at 128K: SLOWER AT 128K (TTFT), never FASTER" "[ \"\$(V)\" = '2D-1 PD: NOT ADOPTABLE - SLOWER AT 128K' ] && grep -q '^COLD 128k .*: SLOWER (TTFT beyond noise)' $O/decision.txt"
setup; run E1 d1 MOCK_E7_pd216=6
chk "E1 PD 6/7 against 2A's reference at matched slots, the P2 control (P2H) 7/7 in this gap: NOT EXACT -> '2D-1 PD: NOT ADOPTABLE - NOT EXACT'" "[ \"\$(V)\" = '2D-1 PD: NOT ADOPTABLE - NOT EXACT' ] && grep -q '^e7_arm FAIL exact7 g2d1[0-9]*-pd216: 6/7, slots MATCHED' $O/gates.txt && grep -q '^e7_ctl PASS exact7 g2d1[0-9]*-p216c: 7/7, slots MATCHED' $O/gates.txt && grep -q 'exact7 g2d1[0-9]*-p216c (P2H.json against g2amock-p216a' $O/summary.txt && [[ \"\$(VN 2)\" == 'EXACTNESS NOT EXACT - exact7'* ]]"
setup; run E2 d1 MOCK_E7_pd216=6 MOCK_E7_p216c=6
chk "E2 PD 6/7 and P2's control 6/7 too (the reference does not reproduce today): '2D-1 NOT DECIDED (exactness)' and a FLAG" "[ \"\$(V)\" = '2D-1 NOT DECIDED (exactness)' ] && grep -q '^FLAG exact7: P2 did not reproduce 2A.s reference' $O/decision.txt"
setup; run E3 d1 MOCK_E7SLOTS_pd216=DIFFER
chk "E3 PD's slots not MATCHED: no control, exact7 NOT DECIDED (the slot-pin rule)" "[[ \"\$(V)\" == '2D-1 NOT DECIDED (exactness'* ]] && ! grep -q 'p216c' $O/summary.txt && grep -q 'slots not MATCHED' $O/decision.txt"
setup; run B1 d2 MOCK_LOGITS_DIFF_pk216=3
chk "B1 (d2) PK's long40: 3 of 40 files differ from p216, P2's control reproduces p216: NOT EXACT (long40 bytes named) -> '2D-2 PK: NOT ADOPTABLE - NOT EXACT'" "[ \"\$(V)\" = '2D-2 PK: NOT ADOPTABLE - NOT EXACT' ] && grep -q '^bytes_arm FAIL 3 of 40 first-token logit files differ' $O/gates.txt && grep -q '^bytes_ctl PASS 0 of 40' $O/gates.txt && grep -q 'long40 pfyc: pf_yardstick long40 on P2H.json' $O/summary.txt && [[ \"\$(VN 2)\" == *'long40 bytes: 3 of 40'* ]]"
setup; run B2 d2 MOCK_LOGITS_DIFF_pk216=3 MOCK_LOGITS_DIFF_p216c=2
chk "B2 (d2) PK's long40 and P2's control both differ from p216: NOT DECIDED (exactness) and a FLAG" "[ \"\$(V)\" = '2D-2 NOT DECIDED (exactness)' ] && grep -q '^FLAG long40: P2 did not reproduce 2A.s p216' $O/decision.txt"
setup; run KL d1 MOCK_KL3=FAIL
chk "KL kl3 FAIL with the bytes equal to p216 (a contradiction): NOT DECIDED (exactness) and a FLAG, no control" "[ \"\$(V)\" = '2D-1 NOT DECIDED (exactness)' ] && grep -q '^kl3_arm FAIL' $O/gates.txt && grep -q '^FLAG long40: kl2 PASS, kl3 FAIL although' $O/decision.txt && ! grep -q 'pfyc' $O/summary.txt"
setup; run A2 d2
chk "A2 (d2) PK = P2: '2D-2 PK: NOT ADOPTABLE - WITHIN NOISE AT 128K, 200K'; d1_first PASS; acted_e7 PASS with the prefetch (24 / 96 prefixes); PK's 8 starts' sl_ PASS with their prefetch line, P2's 8 without; pins_armh 28 pins; the order" "[[ \"\$(V)\" == '2D-2 PK: NOT ADOPTABLE - WITHIN NOISE AT 128K, 200K'* ]] && grep -q '^d1_first PASS' $O/gates.txt && grep -q '^acted_e7 PASS ACTED: the staged path and the prefetch in x-32k / x-112k (x-p2000 0 prefixes, x-32k 24 prefixes, x-112k 96 prefixes)' $O/gates.txt && [ \$(grep -cE '^sl_c(128|200)K[1-4] PASS .*the prefetch ran \\(108' $O/gates.txt) = 8 ] && [ \$(grep -cE '^sl_c(128|200)P[1-4] PASS .*no prefetch line' $O/gates.txt) = 8 ] && grep -q '^pins_armh PASS PKH.json: all 28 pins' $O/gates.txt && [ \"\$(starts)\" = '$ORD2' ] && grep -q '^pfy_stream INFO .*40 .KV prefetch. line(s), 0 prefixes' $O/gates.txt"
setup; run F2 d2 MOCK_CP_K_128k=1.02 MOCK_CP_K_200k=1.025
chk "F2 (d2) PK 2 / 2.5 % faster: '2D-2 PK: ADOPTABLE - EXACT, FASTER AT 128K AND 200K'" "[[ \"\$(V)\" == '2D-2 PK: ADOPTABLE - EXACT, FASTER AT 128K AND 200K'* ]]"
setup; run NP d2 MOCK_CP_K_128k=1.03 MOCK_CP_K_200k=1.03 MOCK_NOPF_AT=K2
chk "NP (d2) the prefetch line missing on PK's second-pass starts (c128K2, c200K2): sl_ FAIL -> '2D-2 FAIL (startlines_all)' naming them, though faster" "[[ \"\$(V)\" == '2D-2 FAIL (startlines_all)'* ]] && grep -q '^sl_c128K2 FAIL .*the prefetch did not run' $O/gates.txt && grep -q 'startlines_all: 2 of 16 counted starts fail (c128K2, c200K2)' $O/decision.txt"
setup; run NPE d2 MOCK_NOPF_E7=1
chk "NPE (d2) no prefetch line in PK's exact7 prompt items: acted_e7 FAIL -> '2D-2 FAIL (acted_e7)'" "[[ \"\$(V)\" == '2D-2 FAIL (acted_e7)'* ]] && grep -q '^acted_e7 FAIL NOT ACTED: x-32k' $O/gates.txt"
setup; run PL d1 MOCK_PF_LEAK=1
chk "PL a prefetch line on every P2 start (the switch set behind the configs): '2D-1 FAIL (startlines_all)'" "[[ \"\$(V)\" == '2D-1 FAIL (startlines_all)'* ]] && grep -q '^sl_c128P1 FAIL .*on a start that does not set it' $O/gates.txt"
setup; run NS d1 MOCK_NOSTREAM_AT=-c128D2
chk "NS c128D2 without the KV streaming start line: sl_c128D2 FAIL -> '2D-1 FAIL (startlines_all)'" "[[ \"\$(V)\" == '2D-1 FAIL (startlines_all)'* ]] && grep -q '^sl_c128D2 FAIL .*no .KV streaming: 32768 of 262144' $O/gates.txt"
setup; run NSE d1 MOCK_NOSTREAM_E7=1
chk "NSE no KV streaming line in PD's exact7 prompt items: acted_e7 FAIL -> '2D-1 FAIL (acted_e7)'" "[[ \"\$(V)\" == '2D-1 FAIL (acted_e7)'* ]]"
setup; run SW d1 MOCK_SWITCH_OFF=D
chk "SW PD's engines without STRATA_KV_HOST_DMA=1 behind the config: env_ FAIL on its 8 starts, no fenv_ for them -> '2D-1 FAIL (env_...)', COLD NOT DECIDED" "[[ \"\$(V)\" == '2D-1 FAIL (env_c'* ]] && [ \$(grep -cE '^env_c(128|200)D[1-4] FAIL' $O/gates.txt) = 8 ] && ! grep -qE '^fenv_c128D1 ' $O/gates.txt && [ \"\$(VN 3)\" = 'COLD 128K NOT DECIDED, 200K NOT DECIDED' ]"
setup; run SV d2 MOCK_SWITCH_SERVER=K
chk "SV (d2) the prefetch off in PK's server processes only: armenv catches it - fenv_ FAIL (server STRATA_KV_PREFETCH=0, want 1) on PK's 8 starts -> '2D-2 FAIL (fenv_...)'" "[[ \"\$(V)\" == '2D-2 FAIL (fenv_c'* ]] && grep -q '^env_c128K1 PASS' $O/gates.txt && grep -q '^fenv_c128K1 FAIL .*server STRATA_KV_PREFETCH=0 (want 1)' $O/gates.txt && [ \$(grep -cE '^fenv_c(128|200)K[1-4] FAIL' $O/gates.txt) = 8 ]"
setup; run EV d1 MOCK_ENVCLI_BAD=PDH.json
chk "EV PDH's CLI engines not as configured (envcli): env_pd216_e7 / env_pfy FAIL -> '2D-1 FAIL (env_pd216_e7 ...)'; the cold part still ran" "[[ \"\$(V)\" == '2D-1 FAIL ('*env_pd216_e7* ]] && [[ \"\$(V)\" == *env_pfy* ]] && grep -q 'server g2d1[0-9]*-c200D3 ' $O/summary.txt"
setup; run GU d1 MOCK_GUARDS=6
chk "GU the patch guards say 6: '2D-1 FAIL (guards)'" "[[ \"\$(V)\" == '2D-1 FAIL (guards)'* ]]"
setup; run LS d1 MOCK_LOSSY=PD.json
chk "LS PD's config not lossless: '2D-1 FAIL (lossless_X)'; lossless_P PASS" "[[ \"\$(V)\" == '2D-1 FAIL (lossless_X)'* ]] && grep -q '^lossless_P PASS' $O/gates.txt"
setup; run F3 d1 MOCK_FATAL_AT=-c128P1 MOCK_LOST_AT=-c200D1
chk "F3 an engine restart on c128P1 and #3961's lost-answer line on c200D1: '2D-1 FAIL (fatal_c128P1, lost_answers)'" "[[ \"\$(V)\" == '2D-1 FAIL ('* ]] && [[ \"\$(V)\" == *fatal_c128P1* ]] && [[ \"\$(V)\" == *lost_answers* ]]"
setup; run NW d1 MOCK_CP_D_128k=1.03 MOCK_CP_D_200k=1.03 MOCK_WRONG_AT=c200D2
chk "NW PD faster and exact, but c200D2 answers its needles wrong: 'NOT ADOPTABLE AS MEASURED - ... a FLAG on PD', NEEDLES PD 7/8 and 29/32 (one fake wrong answer happens to name the place), the FLAG" "[[ \"\$(V)\" == '2D-1 PD: NOT ADOPTABLE AS MEASURED - EXACT and FASTER, but a FLAG on PD'* ]] && [ \"\$(VN 4)\" = 'NEEDLES cold P2 8/8, PD 7/8; warm P2 32/32, PD 29/32 (INFO)' ] && grep -q '^FLAG needles: PD answered 4 check' $O/decision.txt"
setup; run RR d2 MOCK_REREAD=c128K3:all:200
chk "RR (d2) PK's c128K3 follow-ups re-read 200 tokens: the WARM INFO line names them, the FLAG 'follow-up re-read defect on PK'" "grep -q '^WARM 128k (INFO.*c128K3 f0 read' $O/decision.txt && grep -q '^FLAG warm 128k: follow-up re-read defect on PK' $O/decision.txt"
setup; run V1 d1 MOCK_SWAP_AT=-c128D1 MOCK_SWAPIN_AT=-c200D2 MOCK_MEMLOW_AT=-c200P3
chk "V1 (the standing swap rule, the 12 GB floor) VmSwap during c128D1, a swap-in streak during c200D2, MemAvailable 9 GB during c200P3: swap_ / swap_ / mem_ FAIL, left out, '2D-1 NOT DECIDED (...)' naming them; the cold sizes decided on 4 v 3 / 3 v 3" "grep -q '^swap_c128D1 FAIL VmSwap > 0 during c128D1: peak 2048 kB' $O/gates.txt && grep -q '^swap_c200D2 FAIL during c200D2: .*swap-ins in [0-9]* samples in a row' $O/gates.txt && grep -q '^mem_c200P3 FAIL .*MemAvailable 9 GB' $O/gates.txt && [[ \"\$(V)\" == '2D-1 NOT DECIDED ('*mem_c200P3*swap_c128D1*swap_c200D2* ]] && grep -q '^COLD 128k .*4 v 3 starts' $O/decision.txt && grep -q '^COLD 200k .*3 v 3 starts' $O/decision.txt"
setup; run NT d1 MOCK_LIMIT_S=6 MOCK_SLEEP_AT=-c200D3 MOCK_SLEEP_S=20 MOCK_FAIL_AT=-c128P2
chk "NT c200D3 past its limit (6 s here) and c128P2's server never served: timeout_c200D3 / rc_c128P2 FAIL, no line_c128P2, NOT DECIDED, exit 0" "[ $RC = 0 ] && grep -q '^timeout_c200D3 FAIL .*ran past its limit of 6 s' $O/gates.txt && grep -q '^rc_c128P2 FAIL' $O/gates.txt && ! grep -q '^line_c128P2' $O/gates.txt && [[ \"\$(V)\" == '2D-1 NOT DECIDED ('*rc_c128P2*timeout_c200D3* ]]"
setup; run E7T d1 MOCK_LIMIT_S=6 MOCK_E7_SLEEP_AT=pd216 MOCK_E7_SLEEP_S=20
chk "E7T PD's exact7 past its limit: timeout_e7pd216 FAIL, e7_arm not written, exactness NOT DECIDED; long40 and the cold part still ran" "grep -q '^timeout_e7pd216 FAIL' $O/gates.txt && ! grep -q '^e7_arm ' $O/gates.txt && [[ \"\$(V)\" == '2D-1 NOT DECIDED ('*exactness* ]] && grep -q '^bytes_arm PASS' $O/gates.txt && grep -q 'server g2d1[0-9]*-c200D3 ' $O/summary.txt"
setup; run DL d1 G2D_MAX_MIN=0
chk "DL a 0-min deadline: the gap opens and closes, every step skipped -> NOT DECIDED, end once" "[ $RC = 0 ] && [ \$(nbeg) = 1 ] && [ \$(nend) = 1 ] && [[ \"\$(V)\" == '2D-1 NOT DECIDED ('* ]] && ! grep -q 'server g2d' $O/summary.txt && grep -q 'skipped exact7' $O/summary.txt && grep -q 'skipped long40' $O/summary.txt && grep -q 'skipped cold c128P1' $O/summary.txt"
setup; run DR d1 G2D_MAX_MIN=42
chk "DR a 42-min deadline: the cold part's 40-min reserve leaves no room for exact7 (5 + 40) or long40 (10 + 40), the 16 cold starts still run" "grep -q 'skipped exact7' $O/summary.txt && grep -q 'skipped long40' $O/summary.txt && [ \$(grep -cE 'server g2d1[0-9]+-c(128|200)[PD][1-4] ' $O/summary.txt) = 16 ] && [[ \"\$(V)\" == '2D-1 NOT DECIDED ('* ]]"
setup; run WD d1 MOCK_WDG_S=2 MOCK_SLEEP_AT=-c128P1 MOCK_SLEEP_S=4
chk "WD the watchdog: still open past its (mock) time -> its one line; the gap still ends normally" "grep -q 'mock watchdog: the gap is still open past its deadline' $M/wdg.log && [ $RC = 0 ] && [ \$(nend) = 1 ]"

setup; rm -f $M/d1-verdict.txt; run D1 d2
chk "D1 (d2) before 2D-1's verdict exists: a hard refusal (exit 6, PD first), d1_first FAIL, no begin" "[ $RC = 6 ] && [ \$(nbeg) = 0 ] && grep -q '2D-2 runs after 2D-1 (PD first' $O/result.txt && grep -q '^d1_first FAIL' $O/gates.txt"
setup; run CL d1 MOCK_CLIENT_FILE=$M/client-edited.py
chk "CL the prompt client is not 2B's reviewed client: a hard refusal (exit 6), no begin" "[ $RC = 6 ] && [ \$(nbeg) = 0 ] && grep -q 'not gate 2B.s reviewed client' $O/result.txt"
setup; $P -I -B -c "import json, sys; d = json.load(open(sys.argv[1])); d['items']['x-112k'] = '0000000000000000'; json.dump(d, open(sys.argv[1], 'w'))" $M/e7ref.json; run RF d1
chk "RF 2A's reference with a stored output that no longer hashes as recorded: a hard refusal (exit 6), no begin" "[ $RC = 6 ] && [ \$(nbeg) = 0 ] && grep -q 'exact7 reference is not intact' $O/result.txt && grep -q '^e7ref_ok FAIL .*x-112k' $O/gates.txt"
setup; rm -f $M/p216/first.9; run RP d1; printf 'mock logits %d\n' 9 > $M/p216/first.9
chk "RP 2A's p216 missing a file: a hard refusal (exit 6), no begin" "[ $RC = 6 ] && [ \$(nbeg) = 0 ] && grep -q 'long40 run p216 is not intact' $O/result.txt"
setup; run PS d1 MOCK_P_SHA=111111111111
chk "PS another binary than the references' (111111111111 vs abcdefabcdef in the mock): a hard refusal, no begin" "[ $RC = 6 ] && [ \$(nbeg) = 0 ] && grep -q 'not abcdefabcdef: 2A.s exact7 reference and long40 p216 are of' $O/result.txt"
setup; run S2 d1 MOCK_S2=$M/s2-forkon.json
chk "S2 a stage-2 config that is not its recipe (the fork back on): a hard refusal (exit 6), the pins FAIL naming STRATA_GR_FORK, no begin" "[ $RC = 6 ] && [ \$(nbeg) = 0 ] && grep -qE \"the gate's configs do not check out|the port's pins are not\" $O/result.txt && grep -q '^pins FAIL s2-forkon.json: 1 of 27 pins' $O/gates.txt && grep -q 'STRATA_GR_FORK=1 (want 0)' $O/gates.txt"
setup; run PM d1 MOCK_P_MISSING=1
chk "PM the stage-2 engine missing: exit 6, no begin" "[ $RC = 6 ] && [ \$(nbeg) = 0 ] && grep -q 'engine-r25p0216s2/strata is missing' $O/result.txt"
setup; run MQ d1 MOCK_MMQ_ON=1
chk "MQ a build with an MMQ line: exit 6, no begin" "[ $RC = 6 ] && [ \$(nbeg) = 0 ] && grep -q 'not v0.2.16.s default no-MMQ build.*names STRATA_MMQ' $O/result.txt"
setup; run B8 d1 MOCK_BUILD8_FAIL=1
chk "B8 the configure log without 8-row windows: exit 6, no begin" "[ $RC = 6 ] && [ \$(nbeg) = 0 ] && grep -q 'does not say 8-row windows' $O/result.txt"
setup; run WW d1 MOCK_NOW="2026-11-18 16:25"
chk "WW Wed 16:25 (the 100-min run would end at 18:05, past 18:00: start by 16:20): busy (exit 1), no begin" "[ $RC = 1 ] && [ \$(nbeg) = 0 ] && grep -q 'outside the working window' $O/result.txt"
setup; run WE d1 MOCK_NOW="2026-11-21 10:00"
chk "WE Saturday: busy, no begin" "[ $RC = 1 ] && [ \$(nbeg) = 0 ] && grep -q 'not inside 07:00-18:00 of a weekday' $O/result.txt"
setup; run WB d1 MOCK_BEGIN_NOW="2026-11-18 17:00"
chk "WB the window closed while begin waited (PG_MAY_START said no): busy, no lock, the hold lifted, 8080 untouched" "[ $RC = 1 ] && [ \$(nbeg) = 1 ] && [ \$(nend) = 0 ] && [ ! -e $M/lockpid ] && [ ! -e $M/hold ] && grep -q 'it closed while port_gap4.sh begin waited' $O/result.txt"
setup; run K d1 MOCK_BUILD_ACTIVE=1
chk "K a build unit active: exit 1 (busy), no begin" "[ $RC = 1 ] && [ \$(nbeg) = 0 ] && grep -q 'a build unit .* is still active' $O/result.txt"
setup; sleep 600 > /dev/null 2>&1 < /dev/null & SP=$!; echo $SP > $M/lockpid; run J d1; kill $SP 2> /dev/null; rm -f $M/lockpid
chk "J another gap holds the lock: exit 1 (busy), no begin" "[ $RC = 1 ] && [ \$(nbeg) = 0 ] && grep -q 'another gap holds the test lock' $O/result.txt"
setup; echo "phase 4 gap: another gap's work (since now)" > $M/hold; run HF d1
chk "HF the research queue held by someone else: busy, no begin" "[ $RC = 1 ] && [ \$(nbeg) = 0 ] && grep -q 'research queue is held by someone else' $O/result.txt"
setup; mkdir -p $O; echo keep > $O/marker; bash -c 'exec -a gap-gate0216s2d-fake sleep 600' > /dev/null 2>&1 < /dev/null & FP=$!; sleep 0.3; echo $FP > $M/driver.pid
run I d2; kill $FP 2> /dev/null
chk "I a second instance (the other part) exits 9 and touches nothing" "[ $RC = 9 ] && [ -s $M/out-I/marker ] && [ \"\$(cat $M/driver.pid)\" = $FP ] && [ \$(nbeg) = 0 ] && grep -q 'another gap-gate0216s2d.sh (pid $FP) is running' $M/I.out"
rm -f $M/driver.pid
FIND='{"repos": {"unsloth/Qwen4-Flash-GGUF": {"kind": "Flash", "access": {"private": false, "gated": false}, "weights": {"a.gguf": 1}}}}'
setup; echo "$FIND" > $M/state.json; run H d1
chk "H the priority hold before the gap: exit 8, no begin" "[ $RC = 8 ] && [ \$(nbeg) = 0 ] && grep -q '^HELD by the priority rule' $O/result.txt"
setup; run HP d1 MOCK_PRIO_AT=c128D2
chk "HP the priority rule finds open weights during the cold start c128D2: no later start, the gap ends cleanly, exit 8, NOT DECIDED (stopped)" "[ $RC = 8 ] && ! grep -q 'server g2d1[0-9]*-c128P2 ' $O/summary.txt && [ \$(nend) = 1 ] && grep -q '^STOPPED by the priority rule' $O/result.txt && [[ \"\$(V)\" == '2D-1 NOT DECIDED (stopped'* ]]"
setup; run KE d1 MOCK_KERR_AT=-c128D2
chk "KE a kernel error during the cold start c128D2: the engine killed at once, exit 3, no later start, the daily back, the marker kept, NOT DECIDED (stopped)" "[ $RC = 3 ] && ! alive $M/kerr-engine.pid && [ -e $M/out-KE/kerr.seen ] && ! grep -q 'server g2d1[0-9]*-c128P2 ' $O/summary.txt && [ \$(nend) = 1 ] && [ -s $M/kernel_error ] && grep -q '^KERNEL ERROR during the gap - stopped at once, the daily back on 8080 (it answers now); kwatch not cleared' $O/result.txt && [[ \"\$(V)\" == '2D-1 NOT DECIDED (stopped'* ]]"
setup; run K7 d1 MOCK_KERR_E7=pd216
chk "K7 a kernel error during PD's exact7: exit 3, no long40, no cold start, kstop during e7pd216, NOT DECIDED (stopped)" "[ $RC = 3 ] && ! grep -q 'long40 pfy:' $O/summary.txt && ! grep -q 'server g2d' $O/summary.txt && grep -q 'kstop INFO a kernel-error marker seen during e7pd216' $O/gates.txt && [[ \"\$(V)\" == '2D-1 NOT DECIDED (stopped'* ]]"
setup; run KA d1 MOCK_KFAIL_AT=g2d-after
chk "KA the kernel check after the daily came back fails: end once, the CPU checks and decide ran, exit 3, NOT DECIDED (stopped)" "[ $RC = 3 ] && [ \$(nend) = 1 ] && grep -q '^KERNEL ERROR after the gap.*the daily back on 8080 (it answers now)' $O/result.txt && [[ \"\$(V)\" == '2D-1 NOT DECIDED (stopped)'* ]] && grep -q '^lossless_P PASS' $O/gates.txt"
setup; run N d1 MOCK_ENGINES_LEFT=1
chk "N engines left after 8080 stopped: exit 5, the gap closed, nothing measured" "[ $RC = 5 ] && [ \$(nbeg) = 1 ] && [ \$(nend) = 1 ] && grep -q '^not run: engines still running after 8080 stopped' $O/result.txt && ! grep -q 'server g2d' $O/summary.txt && ! grep -q 'exact7 g2d' $O/summary.txt"
setup; run K2 d1 MOCK_END_FAIL=1
chk "K2 port_gap4.sh end fails: exit 4, an alert, the decision written" "[ $RC = 4 ] && grep -q '^port_gap4.sh end FAILED' $O/result.txt && [ -s $O/decision.txt ] && grep -q 'would alert: v0.2.16 gate 2D-1: 8080 not back' $O/summary.txt"
setup; bgrun T d1 $O/summary.txt 'server g2d1[0-9]+-c128P1 ' MOCK_SLEEP_AT=-c128P1 MOCK_SLEEP_S=4
chk "T a signal during a server run: exit 7, INTERRUPTED, the gap may still be open, no end, 8080's state named" "[ $RC = 7 ] && grep -q '^INTERRUPTED: the gap may still be open (tmp/port-gap.lockpid): close it with work/r22/port_gap4.sh end; 8080 is' $O/result.txt && [ \$(nend) = 0 ] && [ ! -e $M/driver.pid ]"
setup

# ---------------------------------------------------------------- the starter against a stub driver
ST=$M/starter
cat > $ST/drv.sh <<'EOF'
#!/bin/bash
# stub driver: MODE busy1 (busy once, then done), hold, busy, noresult, engines, other; records its argument
ST=__ST__
n=$(( $(cat $ST/count 2> /dev/null || echo 0) + 1 )); echo $n > $ST/count; echo "$*" > $ST/args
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
srun() {   # srun NAME PART MODE [VAR=VALUE ...]: the starter with its test overrides -> rc in RC
  local n=$1 pt=$2 mode=$3; shift 3
  rm -f $ST/count $ST/args $ST/result.txt $ST/notify.log $ST/starter.log; echo $mode > $ST/mode; rm -rf $ST/copies
  env GTS_DRIVER=$ST/drv.sh GTS_READY=$ST/drv.ready GTS_BUILD_UNITS="g2d-mock-no-such-unit g2d-mock-no-such-unit2" GTS_LOCKPID=$M/lockpid \
      GTS_LOG=$ST/starter.log GTS_COPIES=$ST/copies GTS_RESULT=$ST/result.txt GTS_POLL_S=1 GTS_RETRY_S=1 GTS_SETTLE_S=0 GTS_NOTIFY=$ST/notify.sh \
      "$@" timeout 120 bash $GD/gate-start.sh $pt > $ST/$n.out 2>&1; RC=$?
  cp $ST/starter.log $ST/$n.log 2> /dev/null
  echo "--- starter $n: rc $RC"
}
ready() { echo "reviewed by mock: part ${1:-d1}; sha256 $(sha $ST/drv.sh), rules $(sha $GD/gate0216s2d_rules.py), mkcfg $(sha $GD/make_configs0216s2d.py), client $(sha $GD/prompt_client.py), mk2a $(sha $WS/work/r25/gate-0216s2a/make_configs0216s2a.py), mk2b $(sha $WS/work/r25/gate-0216s2b/make_configs0216s2b.py), rules2b $(sha $WS/work/r25/gate-0216s2b/gate0216s2b_rules.py), switch $(sha $WS/work/r23/switch-gap/switch_rules.py), ru $(sha $WS/work/r23/port0211_rules.py), g17 $(sha $WS/work/r22/g17_rules.py), sq $(sha $WS/work/r23/sampled-qwen/sq.py), r24 $(sha $WS/work/r24/gaps/r24_rules.py), br $(sha $WS/work/r23/basalt_rules.py), s1 $(sha $WS/results/r25/port0216/r25-port0216-s1.json), s2 $(sha $S2REAL), e7ref $(sha $WS/results/r25/gate-0216s2a/e7ref.json), s1plan $(sha $WS/results/r25/gate-0216s1/coldplan.json), starter $(sha $GD/gate-start.sh)" > $ST/drv.ready; }
setup; rm -f $ST/drv.ready; srun S0 d1 busy1
chk "S0 no .ready -> exit 6, an alert, no try" "[ $RC = 6 ] && grep -q 'v0.2.16 gate 2D-1 not started' $ST/notify.log && [ ! -e $ST/count ]"
setup; ready; srun SA d3 busy1
chk "SA a bad part (d3) -> exit 2, nothing started" "[ $RC = 2 ] && [ ! -e $ST/count ] && grep -q 'nothing started' $ST/SA.out"
setup; ready d1; srun SP d2 busy1
chk "SP a .ready for part d1 used for d2 -> exit 6, no try" "[ $RC = 6 ] && [ ! -e $ST/count ]"
for key in client e7ref rules2b mk2a br starter; do
  setup; ready; sed -i "s/, $key [0-9a-f]*//" $ST/drv.ready; srun S1$key d1 busy1
  chk "S1$key a .ready without the $key sha -> exit 6, no try" "[ $RC = 6 ] && [ ! -e $ST/count ]"
done
setup; ready d2; sleep 600 > /dev/null 2>&1 < /dev/null & SP=$!; echo $SP > $M/lockpid; ( sleep 3; kill $SP; rm -f $M/lockpid ) & srun S2 d2 busy1
chk "S2 (d2) waited for the open gap to close, busy once, then done: 2 tries, exit 0, the driver given 'd2'" "[ $RC = 0 ] && [ \$(cat $ST/count) = 2 ] && grep -q 'a gap open: yes' $ST/S2.log && [ \$(ls $ST/copies | wc -l) = 2 ] && [ \"\$(cat $ST/args)\" = d2 ] && ls $ST/copies | grep -q '^gap-gate0216s2d-d2-'"
setup; ready; srun S3 d1 hold
chk "S3 the priority hold is final: 1 try, exit 8" "[ $RC = 8 ] && [ \$(cat $ST/count) = 1 ] && grep -q 'priority rule (final' $ST/S3.log"
setup; ready; srun S4 d1 busy GTS_RETRY_FOR_S=4
chk "S4 busy past the retry window: exit 1, an alert, more than 1 try" "[ $RC = 1 ] && [ \$(cat $ST/count) -ge 2 ] && grep -q 'stayed busy' $ST/notify.log"
setup; ready; srun S5 d1 noresult
chk "S5 the driver ended without a result line: exit 3, an alert, no retry" "[ $RC = 3 ] && [ \$(cat $ST/count) = 1 ] && grep -q 'without a result' $ST/notify.log"
setup; ready; srun S7 d1 engines
chk "S7 engines left after 8080 stopped (exit 5): an alert, no retry" "[ $RC = 5 ] && [ \$(cat $ST/count) = 1 ] && grep -q 'v0.2.16 gate 2D-1 not run' $ST/notify.log"
setup; ready; srun S8 d1 other
chk "S8 another driver instance (exit 9): an alert, no retry" "[ $RC = 9 ] && [ \$(cat $ST/count) = 1 ] && grep -q 'another gate-2D driver' $ST/notify.log"
setup; ready; srun S9 d1 busy1 GTS_TEST_CORRUPT_SNAPSHOT=1
chk "S9 a snapshot that is not the reviewed file: exit 6, no try" "[ $RC = 6 ] && [ ! -e $ST/count ] && grep -q 'snapshot is not the reviewed file' $ST/notify.log"
setup; ready; echo "edited" >> $ST/drv.sh; srun S6 d1 busy1
chk "S6 a driver edited after its review -> exit 6, no try" "[ $RC = 6 ] && [ ! -e $ST/count ]"
setup

echo "--- A1 decision.txt (first 14 lines, cut)"; head -14 $M/out-A1/decision.txt | cut -c1-300
echo "--- F1 verdict.txt"; cut -c1-300 $M/out-F1/verdict.txt
echo "gap-mock-test: $NCHK checks, $([ $F = 0 ] && echo 'ALL CHECKS PASSED' || echo 'FAILED')"
exit $F
