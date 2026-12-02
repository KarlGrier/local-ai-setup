#!/bin/bash
# gap-mock-test.sh - r26 (written 2026-11-20 at the desk): runs gap-gate0217s2d.sh PART --mock against stubs under
# work/r26/gate-0217s2d-v6stage/scratch/mock, and the starter gate-start.sh PART against a stub driver, and checks their outputs (gate
# 2D's work/r25/gate-0216s2d/gap-mock-test.sh form, copied, then changed for 2D-v17: five parts; gate 2B's decode starts with a
# decode-client stub writing engine stats lines in the real form; the cold 16k and short starts through THE REAL prompt_client.py
# against its own FakeServer; v6's follow-up starts through THE REAL sr_client.py against its SrFakeServer - added 11-20 afternoon
# by scratch/v6/edit_mock.py, every edit counted; no long40). Every tool the driver calls is a stub there (with_server.sh, exact7.sh, guard.py,
# kcheck.sh, srv.sh, stopmon.sh, port_gap4.sh (it runs PG_MAY_START as the real one does), gap9_verdicts.py, patchtest.sh,
# nvidia-smi, basalt_fix_rules.py's envcli, port0211_rules.py's envcheck, confirm_client.py, prompt_client.py), steered by MOCK_*;
# the driver's mock mode skips the real preflight / file / engine / tree checks, never kills a real process, never queries the
# GPU and writes no NOTES.md / alert / ntfy. The rules run for real: gate0217s2d_rules.py (armenv on the stubs' fake /proc
# readings with its dump, pins, client, refs on mock references built here, promptplan, window on a mock clock and state file,
# acted, e7outs, startlines on every start, decide), make_configs0217s2d.py (into the mock's folder, --no-sha, from the real
# r26 / 2A P2 configs and the identity gate's / 2B's makers - read only), switch_rules.py startline, port0211_rules.py e7gate /
# lost / pcie, afetch_rules.py priority (on a mock state file). Fake engines are copies of sleep named g17dmock-eng (never
# strata*), stopped by the test. Nothing outside scratch/mock is written. Exit 0 = every check passed.
set -u -o pipefail
WS=/home/USER/ai-speed-testing/strata-compare; GD=$WS/work/r26/gate-0217s2d-v6stage; M=$GD/scratch/mock
STAMP=$GD/scratch/mock-start.stamp; touch $STAMP
P=$WS/.venv/bin/python; PY="$P -I -B"
S2REAL=$WS/results/r26/port0217/r26-port0217-s2.json; P2HID=$WS/results/r26/gate-0217id/configs/P2H.json
rm -rf $M; mkdir -p $M/bin $M/lib $M/kr $M/fr $M/ru $M/clients $M/logs $M/slogs $M/prof $M/starter
# ---------------------------------------------------------------- the stubs
cat > $M/clients/prompt_client.py <<'EOF'
# mock prompt_client.py URL OUTDIR (--size S | --short) --label L --elog-base N: THE REAL work/r26/gate-0217s2d-v6stage/prompt_client.py's
# run() against its own FakeServer (its stats lines into $ELOG, as an engine would), steered by: MOCK_CP_<arm> (the cold read
# rate x), MOCK_SH_<arm> (the short read rate x), MOCK_TTFT_<arm> (seconds added to every TTFT), MOCK_WRONG_AT=<tag> (wrong
# answers), MOCK_PRIO_AT=<tag> (the priority rule finds open weights during it); a 0.2 % pass-to-pass jitter
import importlib.util, os, re, sys
from pathlib import Path
REAL = "/home/USER/ai-speed-testing/strata-compare/work/r26/gate-0217s2d-v6stage/prompt_client.py"
s = importlib.util.spec_from_file_location("prompt_client_mock", REAL); C = importlib.util.module_from_spec(s); s.loader.exec_module(C)
a = sys.argv[1:]
url, out = a[0], a[1]
short = "--short" in a
size = None if short else a[a.index("--size") + 1]
base = int(a[a.index("--elog-base") + 1]) if "--elog-base" in a else 0
E = os.environ
tag = Path(out).name
m = re.match(r"(?:c16|s)([PS])(\d)$", tag)
arm, k = m.group(1), int(m.group(2))
jit = 1.0 + 0.002 * (k - 2)
fs = {"rate": 4400 * jit * float(E.get(f"MOCK_CP_{arm}", "1.0")), "warm_ms": max(1, round(40 * jit)),
      "short_rate": 2500 * jit * float(E.get(f"MOCK_SH_{arm}", "1.0")), "park_ms": 5,
      "ttft_add": float(E.get(f"MOCK_TTFT_{arm}", "0")), "wrong": E.get("MOCK_WRONG_AT") == tag}
if E.get("MOCK_PRIO_AT") == tag:   # (the priority rule finds open weights during this start)
    (Path(__file__).resolve().parents[1] / "state.json").write_text('{"repos": {"unsloth/Qwen4-Flash-GGUF": {"kind": "Flash", '
        '"access": {"private": false, "gated": false}, "weights": {"Qwen4-Flash-Q4_K_M.gguf": 1}, "first_seen": "mock"}}, "polls": 9}')
elog = E["ELOG"]
sys.exit(C.run(url, out, size, "mock", elog, base, post=C.FakeServer(elog, **fs), wait_s=1, settle_s=0, short=short))
EOF
cat > $M/clients/sr_client.py <<'EOF'
# mock sr_client.py URL OUTDIR --size S --label L --elog-base N: THE REAL work/r26/gate-0217s2d-v6stage/sr_client.py's run() against its
# own SrFakeServer (its stats lines into $ELOG, as an engine would; logprobs from the request), steered by: MOCK_SRREAD_<arm>
# (that arm's --short-read in the fake: P 64, R 16 by default), MOCK_SR_PERTURB=1 (R's batched 17-64-token parts move the first
# logprob), MOCK_SR_JIT=1 (every server its own logprob offset: the served path not repeating), MOCK_SR_TTFT_<arm> (seconds
# added), MOCK_SR_OFFPLAN_AT=<tag> (that start's follow-ups read one token more), MOCK_WRONG_AT=<tag>, MOCK_PRIO_AT=<tag>; a
# 0.2 % pass-to-pass jitter. (S1) v6's frozen tags x16P / x16R / x16N (P2F 64, PRF 16, the control PNF 0): MOCK_FZ_PERTURB = the
# letters whose batched 17-64-token parts move the first logprob (default "N": the control sees the path change), MOCK_FZ_JIT=1
# (each frozen server its own offset: the frozen form not repeating), MOCK_FZREAD_<arm>; MOCK_SR_BATCHMS (both arms' batched
# read in ms, default 100: 400 -> PR slower where it acts)
import importlib.util, os, re, sys
from pathlib import Path
REAL = "/home/USER/ai-speed-testing/strata-compare/work/r26/gate-0217s2d-v6stage/sr_client.py"
s = importlib.util.spec_from_file_location("sr_client_mock", REAL); C = importlib.util.module_from_spec(s); s.loader.exec_module(C)
a = sys.argv[1:]
url, out = a[0], a[1]
size = a[a.index("--size") + 1]
base = int(a[a.index("--elog-base") + 1]) if "--elog-base" in a else 0
E = os.environ
tag = Path(out).name
m = re.match(r"([fx])(?:16|128)([PRN])(\d)$", tag)
fz, arm, k = m.group(1) == "x", m.group(2), int(m.group(3))   # (x16*: v6's frozen set, S1)
jit = 1.0 + 0.002 * (k - 2)
bms = float(E.get("MOCK_SR_BATCHMS", "100"))
fzs = {"short_read": int(E.get(f"MOCK_FZREAD_{arm}", {"P": "64", "R": "16", "N": "0"}[arm])), "win_ms": 6.5 * jit, "batch_ms": bms * jit,
       "perturb": arm in E.get("MOCK_FZ_PERTURB", "N"), "lp_jitter": 1e-4 if E.get("MOCK_FZ_JIT") == "1" else 0.0,
       "seed": 200 + k + (10 if arm == "R" else 0), "offplan": E.get("MOCK_SR_OFFPLAN_AT") == tag, "wrong": E.get("MOCK_WRONG_AT") == tag}
fs = {"short_read": int(E.get(f"MOCK_SRREAD_{arm}", "64" if arm == "P" else "16")), "win_ms": 6.5 * jit, "batch_ms": bms * jit,
      "ttft_add": float(E.get(f"MOCK_SR_TTFT_{arm}", "0")), "perturb": E.get("MOCK_SR_PERTURB") == "1" and arm == "R",
      "lp_jitter": 1e-4 if E.get("MOCK_SR_JIT") == "1" else 0.0, "seed": k + (10 if arm == "R" else 0) + (100 if size == "128k" else 0),
      "offplan": E.get("MOCK_SR_OFFPLAN_AT") == tag, "wrong": E.get("MOCK_WRONG_AT") == tag}
fs = fzs if fz else fs
if E.get("MOCK_PRIO_AT") == tag:   # (the priority rule finds open weights during this start)
    (Path(__file__).resolve().parents[1] / "state.json").write_text('{"repos": {"unsloth/Qwen4-Flash-GGUF": {"kind": "Flash", '
        '"access": {"private": false, "gated": false}, "weights": {"Qwen4-Flash-Q4_K_M.gguf": 1}, "first_seen": "mock"}}, "polls": 9}')
elog = E["ELOG"]
sys.exit(C.run(url, out, size, "mock", elog, base, post=C.SrFakeServer(elog, **fs), wait_s=1, settle_s=0))
EOF
cat > $M/clients/confirm_client.py <<'EOF'
# mock confirm_client.py URL OUTDIR --plan PLAN --set main --label L --elog-base N: the seeded six's engine stats lines in the real
# form (OUTDIR/engine.out and $ELOG, with the fetch admissions line), OUTDIR/rec.jsonl (with ids: the decode arms carry STRATA_DEBUG).
# MOCK_DEC_<letter> (ms per window x), MOCK_ACC_<letter> (tokens per window x), MOCK_NOADM_AT=<tag> (no admissions line),
# MOCK_PRIO_AT=<tag>; a small pass-to-pass jitter
import json, os, re, sys
from pathlib import Path
a = sys.argv[1:]
out = Path(a[1]); out.mkdir(parents=True, exist_ok=True)
E = os.environ
tag = out.name
letter, k = tag[0], int(tag[1:])
f = float(E.get(f"MOCK_DEC_{letter}", "1.0")); acc = float(E.get(f"MOCK_ACC_{letter}", "1.0"))
tpw = (3.50, 3.52, 3.48, 3.51, 3.49, 3.51, 3.50, 3.52)[k - 1] * acc
if E.get("MOCK_PRIO_AT") == tag:
    (Path(__file__).resolve().parents[1] / "state.json").write_text('{"repos": {"unsloth/Qwen4-Flash-GGUF": {"kind": "Flash", '
        '"access": {"private": false, "gated": false}, "weights": {"Qwen4-Flash-Q4_K_M.gguf": 1}, "first_seen": "mock"}}, "polls": 9}')
lines = []
for r in range(6):
    w = 400 + 7 * r
    gen = round(tpw * w)
    msw = (10.38 + 3.03 * gen / w) * f * (1.0 + 0.0005 * (k - 4))
    width = 4.3745 + 0.832 * (gen / w - 3.5118)
    dr = round((width - 1) * w)
    lines.append(f"strata serve: prompt 137 tokens = 0 reused + 137 read in 500 ms (274.0 tok/s), {gen} generated in "
                 f"{round(msw * w)} ms (160.0 tok/s), drafts accepted {gen - w} of {dr}, 1 checkpoints, {w} windows, "
                 f"{dr / w:.2f} drafts per window")
(out / "engine.out").write_text("\n".join(lines) + "\n")
with open(E["ELOG"], "a") as fh:
    fh.write("\n".join(lines) + "\n")
    if E.get("MOCK_NOADM_AT") != tag:
        fh.write("strata serve: fetch: 120 admissions in 2463 windows\n")
names = ("think-s1", "code-s1", "W3-s1", "R1-s1", "R4-s1", "R4-s2")
recs = [{"name": n, "finish": "stop", "completion_tokens": 512, "error": None, "ids": [1, 2, 3], "continuation": n in ("think-s1", "R1-s1"),
         "eng_runs_seen": 1, "eng_off": [100 * j, 100 * j + 90]} for j, n in enumerate(names)]
(out / "rec.jsonl").write_text("".join(json.dumps(r) + "\n" for r in recs))
print("done: 6 of 6 requests (main) (mock)")
sys.exit(int(E.get("MOCK_DEC_RC", "0")) if E.get("MOCK_DEC_RC_AT") == tag else 0)
EOF
cat > $M/lib/with_server.sh <<'EOF'
#!/bin/bash
# mock with_server.sh LABEL CFG -- CMD: the engine's start lines into the config's log (the five, the v2 line, the fetch line; the
# L2_PF line when the config sets it, the two share lines when it leaves the CPU share unset), the fake /proc env, the server log,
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
fake() { $M/engines/$1/g17dmock-eng 600 > /dev/null 2>&1 < /dev/null & echo $! >> $M/fake.pids; echo $!; }   # a fake engine (never named strata*)
$P -I -B - "$CFG" "$L" <<'PYEOF'
import json, os, re, sys
from pathlib import Path
cfg_path, lab = sys.argv[1], sys.argv[2]
M = Path(os.environ["SLOG"]).parents[1]
cfg = json.loads(Path(cfg_path).read_text())
env = dict(cfg.get("env", {}))
tag = lab.rsplit("-", 1)[-1]
mm = re.match(r"(?:c16|s|f16|f128|x16)?([A-Z])\d$", tag)
letter = mm.group(1) if mm else "?"
undo = {"L": ("STRATA_L2_PF", "0"), "Q": ("STRATA_Q80_ROWS1", "0"), "E": ("STRATA_EXP_MODE", "0"), "D": ("STRATA_POOL_DEP", "0"),
        "S": ("STRATA_PREFILL_CPU_SHARE", "0.4")}
if os.environ.get("MOCK_SWITCH_OFF") == letter:      # (the arm's change not in its engine: the env checks fail)
    env[undo[letter][0]] = undo[letter][1]
penv = dict(env)
argv = [cfg["exe"], "--serve"] + [str(x) for x in cfg.get("args", [])]   # (the engine's own argv: armenv dumps it, v6's sl_ reads it)
if os.environ.get("MOCK_SR_OFF") == "1" and letter == "R":               # (v6: PR's engine at P2's --short-read 64)
    argv = [x if i == 0 or argv[i - 1] != "--short-read" else "64" for i, x in enumerate(argv)]
if os.environ.get("MOCK_SWITCH_SERVER") == letter:   # (the arm's change undone in its server only: armenv catches it)
    penv[undo[letter][0]] = undo[letter][1]
(M / "engine-env.json").write_text(json.dumps({"procs": [{"pid": 4242, "env": env, "sha12": os.environ.get("MOCK_P_SHA", "abcdefabcdef"),
    "parent_env": penv, "parent_argv": ["python", cfg["server"], "--engine", "strata", "--config", os.path.abspath(cfg_path)], "argv": argv}]}))
hit = lambda k: os.environ.get(k) and lab.endswith(os.environ[k])   # noqa: E731
with open(cfg["log"], "a") as f:
    f.write("strata verify: the doorbell writes the CPU pool's Q8_K rows (mock)\nstrata mtp: EXACT speculative sampling on (STRATA_SPEC_EXACT)\n"
            "strata: cumulative draft length ON (STRATA_DRAFT_CUM mock)\nstrata: the cost gate prices draft steps 1-7 (mock)\n")
    if env.get("STRATA_PREFILL_V2") == "1":
        f.write("strata: prompt experts: v2 kernels for IQ3_XXS gate/up (17 of 48 layers), IQ4_NL down (39 of 48 layers) (STRATA_PREFILL_V2=1, adapted from Basalt)\n")
    if env.get("STRATA_ADAPT_FETCH") == "2":
        f.write("strata serve: STRATA_ADAPT_FETCH=2: the PCIe share takes each layer's most-routed misses (mock)\n")
    if "--expert-cache" in argv and argv[argv.index("--expert-cache") + 1] == "2500":   # (v6's frozen set: its slot line)
        f.write(f"strata generate: expert cache {3300 if os.environ.get('MOCK_FZ_SLOTS_AT') == tag else 3238} slots, 6.20 GiB of VRAM; policy is\n")
    if re.match(r"[fx](?:16|128)[PRN]\d$", tag):   # (v6's starts: the prompt-kernels start line, INFO in sl_)
        f.write("strata: prompt kernels: chunks of 1792 tokens or more run 48 of 48 layers on the fused kernels; shorter chunks run 48 on the staged fused entry.\n")
    if env.get("STRATA_L2_PF") == "1" and not hit("MOCK_NOL2_AT"):
        f.write("strata: STRATA_L2_PF=1: next-layer dense-weight L2 prefetch while the window waits for CPU experts (largest layer 31.2 MiB)\n")
    if ("STRATA_PREFILL_CPU_SHARE" not in env and not hit("MOCK_NOSHARE_AT")) or (letter == "P" and os.environ.get("MOCK_SHARE_LEAK") == "1"):
        f.write("prefill: CPU share rule: the card's link reads 52.4 GB/s and 19991 of 24576 experts are not on it (29.9 GB, a stream floor of 571 ms), "
                "32 pool workers: chunks up to 3072 tokens take the share, experts of up to 8 tokens go to the CPU. (mock)\n"
                "prefill: the CPU share is ON by default for prompt chunks up to 3072 tokens (the idle CPU takes some of the experts the GPU would stream; mock)\n")
PYEOF
echo "server ready (mock: guard pid 1, server pid 2) load_time_s 1.0"
echo "engine pid 4242 pinned/locked: mock"
[ -n "${MOCK_SLEEP_AT:-}" ] && [[ $L == *"$MOCK_SLEEP_AT" ]] && sleep ${MOCK_SLEEP_S:-4}
if [ -n "${MOCK_SWAP_AT:-}" ] && [[ $L == *"$MOCK_SWAP_AT" ]]; then   # an engine of the gap with VmSwap 2048 kB for 1.5 s
  fp=$(fake engine-r26p0217s2); echo 2048 > $M/vmswap.kB; sleep 1.5; rm -f $M/vmswap.kB; kill $fp 2> /dev/null; wait $fp 2> /dev/null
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
  fake engine-r26p0217s2 > $M/kerr-engine.pid; echo "Xid 79 (mock): GPU has fallen off the bus" > $M/kernel_error; sleep 1.5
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
# not); the prof files the driver reads (x-math with the patch-guard line; every item's .out and .err; the L2_PF line in every
# item's .err when CFG sets STRATA_L2_PF=1 - MOCK_NOL2_E7=1: none -; the two share lines when CFG leaves STRATA_PREFILL_CPU_SHARE
# unset - MOCK_NOSHARE_E7=1: none); MOCK_KERR_E7=<name>: a kernel error; MOCK_GUARDS=6: six guards; MOCK_E7_SLEEP_AT=<name>
M=$(dirname $(dirname $(readlink -f $0)))
L=$1; n=${L##*-}; v=MOCK_E7_$n; k=${!v:-7}; vs=MOCK_E7SLOTS_$n; sl=${!vs:-MATCHED}
[ "${MOCK_E7_SLEEP_AT:-}" = "$n" ] && sleep ${MOCK_E7_SLEEP_S:-20}
if [ "${MOCK_KERR_E7:-}" = "$n" ]; then
  : > $M/prof/$L-x-math.out
  $M/engines/engine-r26p0217s2/g17dmock-eng 600 > /dev/null 2>&1 < /dev/null & echo $! >> $M/fake.pids; echo $! > $M/kerr-engine.pid
  echo "Xid 79 (mock): during exact7 $n" > $M/kernel_error; sleep 3
fi
g="strata patch guards: 7 checked, 0 off [spec_exact side_mixer router_q8k qsa_split_attn draft_cum gr_fork prefill_v2]"
[ "${MOCK_GUARDS:-7}" = 6 ] && g="strata patch guards: 6 checked, 0 off [spec_exact side_mixer router_q8k qsa_split_attn draft_cum gr_fork]"
l2=0; grep -q '"STRATA_L2_PF": "1"' $2 && l2=1
sh=1; grep -q '"STRATA_PREFILL_CPU_SHARE"' $2 && sh=0
for it in x-math s-math x-code s-code x-p2000 x-32k x-112k; do
  echo "output : 1 2 3 $it" > $M/prof/$L-$it.out; printf 'expert cache 2500 slots\nCUDA1: 3300 additional experts\n' > $M/prof/$L-$it.err
  [ $l2 = 1 ] && [ "${MOCK_NOL2_E7:-0}" != 1 ] && echo "strata: STRATA_L2_PF=1: next-layer dense-weight L2 prefetch while the window waits for CPU experts (largest layer 31.2 MiB)" >> $M/prof/$L-$it.err
  if [ $sh = 1 ] && [ "${MOCK_NOSHARE_E7:-0}" != 1 ]; then
    echo "strata: prompt kernels: chunks of 3072 tokens or more run 48 of 48 layers on the fused kernels; shorter chunks run 48 on the staged fused entry." >> $M/prof/$L-$it.err
    echo "prefill: CPU share rule: the card's link reads 52.4 GB/s and 19991 of 24576 experts are not on it (mock)" >> $M/prof/$L-$it.err
    echo "prefill: the CPU share is ON by default for prompt chunks up to 3072 tokens (mock)" >> $M/prof/$L-$it.err
  fi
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
           [ -n "${MOCK_BEGIN_NOW:-}" ] && export G2B_NOW="$MOCK_BEGIN_NOW" WORKWIN_NOW="$MOCK_BEGIN_NOW"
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
mkdir -p $M/engines/engine-r26p0217s2; cp /bin/sleep $M/engines/engine-r26p0217s2/g17dmock-eng
echo '{"plan": "confirm0213 (mock)", "main": ["think-s1", "code-s1", "W3-s1", "R1-s1", "R4-s1", "R4-s2"], "requests": []}' > $M/reqplan.json
# (the mock reference: the identity gate's exact7 reference g17idmock-p217a - its 7 outputs and e7ref.json, of the REAL stored P2H)
for it in x-math s-math x-code s-code x-p2000 x-32k x-112k; do echo "output : 1 2 3 $it" > $M/prof/g17idmock-p217a-$it.out; done
$PY - $GD/gate0217s2d_rules.py $M $P2HID <<'PYEOF'
import importlib.util, json, sys
from pathlib import Path
s = importlib.util.spec_from_file_location("r", sys.argv[1]); r = importlib.util.module_from_spec(s); s.loader.exec_module(r)
M = Path(sys.argv[2])
items = {it: r.e7_hash(M / "prof", "g17idmock-p217a", it) for it in r.E7_ITEMS}
(M / "e7ref.json").write_text(json.dumps({"label": "g17idmock-p217a", "engine_sha": "abcdefabcdef", "config_sha": r.sha(sys.argv[3], 16),
                                          "items": items, "slots": [[2500, 3300]]}, indent=1))
PYEOF
cp $M/e7ref.json $M/e7ref.good.json
# (a bad stage-2 config: the fork back on - the PIN / CONFIG FAIL case); an edited client copy
$P -I -B -c "import json, sys; c = json.load(open(sys.argv[1])); c['env']['STRATA_GR_FORK'] = '1'; json.dump(c, open(sys.argv[2], 'w'), indent=2)" $S2REAL $M/s2-forkon.json
{ cat $GD/prompt_client.py; echo "# edited (mock)"; } > $M/client-edited.py
RV() { $PY -c "import importlib.util as u; s = u.spec_from_file_location('r', '$GD/gate0217s2d_rules.py'); m = u.module_from_spec(s); s.loader.exec_module(m); print(m.$1)"; }
NEXTL=$(RV NEXT_LINE); PROML=$(RV PROMPTS_LINE); DECL=$(RV DECODE_LINE)
CLEAR='{"repos": {"Qwen/Qwen4-Flash": {"kind": "Flash", "access": {"private": false, "gated": "manual"}, "weights": {"model-00001.safetensors": 1}}}, "polls": 3, "last_poll": "mock"}'
WN="WITHIN NOISE"

# ---------------------------------------------------------------- the driver scenarios
F=0; NCHK=0
chk() { NCHK=$((NCHK + 1)); if eval "$2"; then echo "  ok   $1"; else echo "  FAIL $1"; F=1; fi; }
O=$M/out
setup() {   # a clean mock state (the watch state CLEAR, no gap open, no hold, no hooks left; the part before's verdict there)
  [ -s $M/lockpid ] && kill $(cat $M/lockpid) 2> /dev/null
  for fp in $(cat $M/fake.pids 2> /dev/null); do kill $fp 2> /dev/null; done
  rm -f $M/pg4.log $M/lockpid $M/hold $M/engine-env.json $M/leftover $M/nvsmi.count $M/wdg.log $M/gate0217s2d-priority-done $M/driver.pid
  rm -f $M/fake.pids $M/*-engine.pid $M/kernel_error $M/vmswap.kB $M/memav.GB $M/paid-env-*.txt $M/vmstat $M/swapused.MB
  rm -rf $M/logs $M/slogs $M/rb-cache $O; mkdir -p $M/logs $M/slogs
  find $M/prof -name 'g17d[1-6]*' -delete
  cp $M/e7ref.good.json $M/e7ref.json
  echo "$CLEAR" > $M/state.json; echo '[]' > $M/ww.json
  echo "2D-v17-N PX: NOT ADOPTABLE - WITHIN NOISE AT DECODE (mock: the part before)" > $M/prev-verdict.txt
}
run() {   # run NAME PART [VAR=VALUE ...]: the driver in mock mode -> $M/NAME.out, rc in RC
  local n=$1 pt=$2; shift 2
  env "$@" timeout 900 bash $GD/gap-gate0217s2d.sh $pt --mock > $M/$n.out 2>&1; RC=$?
  rm -rf $M/out-$n; cp -r $O $M/out-$n 2> /dev/null
  echo "--- scenario $n ($pt): driver rc $RC"
}
bgrun() {   # bgrun NAME PART WAITFILE PATTERN [VAR=VALUE ...]: the driver in the background; TERM once PATTERN shows in WAITFILE
  local n=$1 pt=$2 wf=$3 pat=$4 i; shift 4
  env "$@" bash $GD/gap-gate0217s2d.sh $pt --mock > $M/$n.out 2>&1 & local dp=$!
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
starts() { grep -oE 'server g17d[1-6][0-9]+-[A-Za-z0-9]+ ' $O/summary.txt | sed -E 's/^server g17d[1-6][0-9]+-//; s/ $//' | tr '\n' ','; }
DRV=$GD/gap-gate0217s2d.sh
PYF="$GD/gate0217s2d_rules.py $GD/make_configs0217s2d.py $GD/sr_client.py"

# U: a bad argument runs nothing - the check itself and its place (the first command); the shell rules
sed -n '1,/^case "\$#:/p' $DRV > $M/argcheck.sh; echo 'echo PAST-THE-CHECK' >> $M/argcheck.sh
chk "U bad arguments (none, --mock alone, v7, v0, d1, v1 --bogus, v1 --mock extra): exit 2, nothing after the check; v5 --mock passes it" "for a in '' '--mock' 'v7' 'v0' 'd1' 'v1 --bogus' 'v1 --mock extra'; do bash $M/argcheck.sh \$a > $M/U.out 2>&1; [ \$? = 2 ] && ! grep -q PAST $M/U.out && grep -q 'nothing run' $M/U.out || exit 1; done; bash $M/argcheck.sh v5 --mock > $M/U.out 2>&1; grep -q PAST $M/U.out"
chk "U the check is the driver's first command (only set / exec / WS= before it)" "[ -z \"\$(sed -n '1,/^case \"\$#:/p' $DRV | grep -vE '^#|^\$|^set -u -o pipefail\$|^exec 8>&- 9>&-|^WS=|^case ')\" ]"
chk "U no cd command in the shell scripts (driver, starter), no os.chdir in the Python files, no /tmp path in any" "! grep -nE '(^[[:space:]]*|[;&|(][[:space:]]*)cd [\$/A-Za-z~]' $DRV $GD/gate-start.sh && ! grep -n 'os.chdir' $PYF && ! grep -nE '[ =\"]/tmp/' $DRV $PYF $GD/gate-start.sh"
chk "U every alert is a critical 'Strata gaps' notify-send; no pgrep -f / pkill in the driver or starter; every background child of the driver closes fd 8 / 9" "! grep -nE 'notify-send' $DRV $GD/gate-start.sh | grep -v -- '-a \"Strata gaps\" -u critical' | grep -v 'NOTIFY:-notify-send' && ! grep -nE 'pgrep -f|pkill' $DRV $GD/gate-start.sh && [ -z \"\$(grep -nE '[^&]& (WGP|KGP|RWP|JP|WDG)=' $DRV | grep -v '8>&- 9>&-')\" ] && grep -q '^exec 8>&- 9>&-' $DRV && grep -q '^exec 8>&- 9>&-' $GD/gate-start.sh"
chk "U the client copy is 2B's reviewed client byte for byte; the window rule is gate 2B's, verbatim" "cmp -s $GD/prompt_client.py $WS/work/r25/gate-0216s2b/prompt_client.py && $PY -c \"import sys; a = open('$WS/work/r25/gate-0216s2b/gate0216s2b_rules.py').read(); b = open('$GD/gate0217s2d_rules.py').read(); w0 = a.index('# (Karl 11-19 22:30'); w1 = a.index('# ----', w0); sys.exit(0 if a[w0:w1] in b else 1)\""

setup; sleep 0 & wait $!; echo $! > $M/driver.pid   # (a stale pid file: a dead pid)
run A1 v1 MOCK_SELFTEST=1 MOCK_PUSHOUT_AT=-P1
chk "A1 exit 0, result DONE, a stale pid file taken over and gone at the exit" "[ $RC = 0 ] && grep -q '^DONE (measurements only, nothing switched' $O/result.txt && [ ! -e $M/driver.pid ]"
chk "A1 verdict (PL = P2): '2D-v17-1 PL: NOT ADOPTABLE - WITHIN NOISE AT DECODE' / EXACTNESS EXACT / DECODE WITHIN NOISE at each slope / WORK / PROMPTS NOT MEASURED / NOTHING SWITCHES" "[[ \"\$(V)\" == '2D-v17-1 PL: NOT ADOPTABLE - WITHIN NOISE AT DECODE'* ]] && [[ \"\$(VN 2)\" == 'EXACTNESS EXACT - exact7 7/7'* ]] && [ \"\$(VN 3)\" = 'DECODE $WN (2.30 within noise, 3.03 within noise, 4.20 within noise)' ] && [[ \"\$(VN 4)\" == 'WORK PER REQUEST (INFO'* ]] && [ \"\$(VN 5)\" = \"$PROML\" ] && [ \"\$(VN 6)\" = \"$NEXTL\" ]"
chk "A1 before begin: the window (65 min), the rules' selftest, CONFIG CHECK OK (part v1), the 5 pin gates, CLIENT OK, E7REF OK, the request plan, rules.txt, the window again (55 min); no prev_first on v1" "b=\$(line_of $O/summary.txt 'mock port_gap4: gap open'); for p in 'the working window: a 65-min run' 'gate0217s2d selftest: [0-9]* checks, 0 failure' 'CONFIG CHECK OK: part v1' 'CLIENT OK' 'E7REF OK' 'rules frozen' 'the working window: a 55-min run'; do x=\$(line_of $O/summary.txt \"\$p\"); [ -n \"\$x\" ] && [ \$x -lt \$b ] || exit 1; done; for k in pins pins_p2 pins_p2h pins_arm pins_armh cfg client_ok e7ref_ok reqplan; do grep -q \"^\$k PASS\" $O/gates.txt || exit 1; done; ! grep -q '^prev_first' $O/gates.txt"
chk "A1 port_gap4 begin once, end once; the gap closed; the order: exact7 (l217 vs g17idmock-p217a), then the 8 decode starts P1 L2 L3 P4 P5 L6 L7 P8; no control run" "[ \$(nbeg) = 1 ] && [ \$(nend) = 1 ] && [ ! -e $M/lockpid ] && [ \$(line_of $O/summary.txt 'exact7 g17d1[0-9]*-l217 (PLH.json against g17idmock-p217a') -lt \$(line_of $O/summary.txt 'server g17d1[0-9]*-P1 ') ] && [ \"\$(starts)\" = 'P1,L2,L3,P4,P5,L6,L7,P8,' ] && ! grep -q 'p217c' $O/summary.txt"
chk "A1 exactness gates: e7_arm PASS (7/7, MATCHED), env_l217_e7 PASS, guards PASS, acted_e7 PASS (the L2_PF line in 7 of 7 items)" "grep -q '^e7_arm PASS exact7 g17d1[0-9]*-l217: 7/7, slots MATCHED' $O/gates.txt && grep -q '^env_l217_e7 PASS' $O/gates.txt && grep -q '^guards PASS' $O/gates.txt && grep -q '^acted_e7 PASS ACTED: the L2_PF line in 7 of 7 items' $O/gates.txt"
chk "A1 every start's env, armenv and fetch start line PASS: 8 starts = 24 gates; no void / foreign / fatal / rc / swap / mem / timeout; PL's dump holds L2_PF 1, P2's 0" "[ \$(grep -cE '^(env|fenv|line)_[PL][1-8] PASS' $O/gates.txt) = 24 ] && ! grep -qE '^(void|foreign|fatal|rc|swap|mem|timeout)_' $O/gates.txt && grep -q '\"STRATA_L2_PF\": \"1\"' $O/englog/L2.env.json && grep -q '\"STRATA_L2_PF\": \"0\"' $O/englog/P1.env.json"
chk "A1 after the gap: 8 sl_ PASS (5/5, the L2_PF line on the PL starts, none on P2's), startlines_all 8 of 8; lossless_P / _X, cont_P / _X, lost_answers PASS; the admissions PASS - after port_gap4.sh end" "[ \$(grep -cE '^sl_[PL][1-8] PASS 5/5 wanted lines' $O/gates.txt) = 8 ] && grep -q '^sl_L2 PASS .*the L2_PF line present' $O/gates.txt && grep -q '^sl_P1 PASS .*the L2_PF line absent' $O/gates.txt && grep -q 'START LINES AND THE PART.S KEYS ON EVERY COUNTED START: PASS - startlines_all: 8 of 8' $O/decision.txt && for k in lossless_P lossless_X cont_P cont_X lost_answers; do grep -q \"^\$k PASS\" $O/gates.txt || exit 1; done; grep -q '^FETCH ADMISSIONS .*: PASS - admits: every counted decode start admitted' $O/decision.txt && [ \$(line_of $O/summary.txt 'port_gap4.sh end: the daily back') -lt \$(line_of $O/summary.txt 'gate lossless_P PASS') ]"
chk "A1 the standing swap rule: P1's one push-out burst is logged only (info_swap_P1 INFO, no swap_P1); every test server got PAID_SEARCH_KIND=test and no run id (8 servers); nothing to NOTES / ntfy / alert (mock)" "grep -q '^info_swap_P1 INFO .*first swap-out episode' $O/gates.txt && ! grep -q '^swap_P1' $O/gates.txt && for f in $M/paid-env-g17d*.txt; do grep -qx 'PAID_SEARCH_KIND=test' \$f && ! grep -q 'PAID_SEARCH_RUN' \$f || exit 1; done; [ \$(ls $M/paid-env-g17d*.txt | wc -l) = 8 ] && grep -q 'mock: would add to NOTES.md' $O/summary.txt && grep -q 'would send the ntfy note: v0.2.17 gate 2D-v17-1 done' $O/summary.txt && ! [ $WS/logs/r26/gate0217s2d-v1 -nt $STAMP ]"

setup; run F1 v1 MOCK_DEC_L=0.97
chk "F1 PL 3 % faster per window, exact: '2D-v17-1 PL: ADOPTABLE - EXACT, FASTER AT EVERY SLOPE (2.3 / 3.03 / 4.2) (a proposal ...)', DECODE FASTER (better at each)" "[ $RC = 0 ] && [[ \"\$(V)\" == '2D-v17-1 PL: ADOPTABLE - EXACT, FASTER AT EVERY SLOPE (2.3 / 3.03 / 4.2) (a proposal: Karl decides; nothing switches)' ]] && [ \"\$(VN 3)\" = 'DECODE FASTER (2.30 better, 3.03 better, 4.20 better)' ] && grep -q '^ADOPTABLE: YES' $O/decision.txt"
setup; run S1 v2 MOCK_DEC_Q=1.03
chk "S1 (v2) PQ 3 % slower: '2D-v17-2 PQ: NOT ADOPTABLE - SLOWER AT DECODE'; prev_first PASS" "[ \"\$(V)\" = '2D-v17-2 PQ: NOT ADOPTABLE - SLOWER AT DECODE' ] && grep -q '^prev_first PASS gate 2D-v17-1 wrote its verdict' $O/gates.txt && [ \"\$(starts)\" = 'P1,Q2,Q3,P4,P5,Q6,Q7,P8,' ] && grep -q '^acted_e7_info INFO' $O/gates.txt"
setup; run AC v4 MOCK_ACC_D=1.07
chk "AC (v4) PD's acceptance +7 %: the acceptance guard -> '2D-v17-4 NOT DECIDED (decode)'" "[[ \"\$(V)\" == '2D-v17-4 NOT DECIDED (decode)'* ]] && grep -q 'acceptance guard tripped' $O/decision.txt"
setup; run E1 v3 MOCK_E7_e217=6 MOCK_DEC_E=0.97
chk "E1 (v3) PE 6/7 against the reference at matched slots, the P2 control 7/7 in this gap: NOT EXACT (though faster) -> '2D-v17-3 PE: NOT ADOPTABLE - NOT EXACT'" "[ \"\$(V)\" = '2D-v17-3 PE: NOT ADOPTABLE - NOT EXACT' ] && grep -q '^e7_arm FAIL exact7 g17d3[0-9]*-e217: 6/7, slots MATCHED' $O/gates.txt && grep -q '^e7_ctl PASS exact7 g17d3[0-9]*-p217c: 7/7' $O/gates.txt && [ \$(line_of $O/summary.txt 'p217c') -lt \$(line_of $O/summary.txt 'server g17d3[0-9]*-P1 ') ]"
setup; run E2 v3 MOCK_E7_e217=6 MOCK_E7_p217c=6
chk "E2 (v3) PE 6/7 and P2's control 6/7 too: '2D-v17-3 NOT DECIDED (exactness ...)' and a FLAG" "[[ \"\$(V)\" == '2D-v17-3 NOT DECIDED (exactness'* ]] && grep -q '^FLAG exact7: P2 did not reproduce the identity gate.s reference' $O/decision.txt"
setup; run E3 v2 MOCK_E7SLOTS_q217=DIFFER
chk "E3 (v2) PQ's slots not MATCHED: no control, exactness NOT DECIDED (the slot-pin rule)" "[[ \"\$(V)\" == '2D-v17-2 NOT DECIDED (exactness'* ]] && ! grep -q 'p217c' $O/summary.txt && grep -q 'slots not MATCHED' $O/decision.txt"
setup; run NL v1 MOCK_NOL2_AT=-L3 MOCK_DEC_L=0.97
chk "NL (v1) L3's start without the L2_PF line: sl_L3 FAIL -> '2D-v17-1 FAIL (startlines_all)' naming it, though faster" "[[ \"\$(V)\" == '2D-v17-1 FAIL (startlines_all)'* ]] && grep -q '^sl_L3 FAIL .*the prefetch did not engage' $O/gates.txt && grep -q 'startlines_all: 1 of 8 counted starts fail (L3)' $O/decision.txt"
setup; run NLE v1 MOCK_NOL2_E7=1
chk "NLE (v1) no L2_PF line in PL's exact7 items: acted_e7 FAIL -> '2D-v17-1 FAIL (acted_e7)'" "[[ \"\$(V)\" == '2D-v17-1 FAIL (acted_e7)'* ]] && grep -q '^acted_e7 FAIL NOT ACTED' $O/gates.txt"
setup; run AD v2 MOCK_NOADM_AT=Q6 MOCK_DEC_Q=0.97
chk "AD (v2) Q6 admitted nothing (the fetch tier unexercised): '2D-v17-2 NOT DECIDED (admits)'" "[[ \"\$(V)\" == '2D-v17-2 NOT DECIDED (admits'* ]] && grep -q 'Q6 admitted nothing' $O/decision.txt"
setup; run CM v4 MOCK_CONT_MISS=1
chk "CM (v4) a continuation that did not resume on both arms: '2D-v17-4 FAIL (cont_P, cont_X)'" "[[ \"\$(V)\" == '2D-v17-4 FAIL (cont_P, cont_X)'* ]] && grep -q '^cont_X FAIL continuations (D): 3 hits, 1 misses' $O/gates.txt"
setup; run SW v3 MOCK_SWITCH_OFF=E
chk "SW (v3) PE's engines with EXP_MODE 0 behind the config: env_ FAIL on its 4 starts -> '2D-v17-3 FAIL (env_E...)', DECODE NOT DECIDED" "[[ \"\$(V)\" == '2D-v17-3 FAIL (env_E'* ]] && [ \$(grep -cE '^env_E[2367] FAIL' $O/gates.txt) = 4 ] && [[ \"\$(VN 3)\" == 'DECODE NOT DECIDED'* ]]"
setup; run SV v1 MOCK_SWITCH_SERVER=L
chk "SV (v1) L2_PF 0 in PL's server processes only: armenv catches it - fenv_ FAIL (server STRATA_L2_PF=0, want 1) -> '2D-v17-1 FAIL (fenv_L...)'" "[[ \"\$(V)\" == '2D-v17-1 FAIL (fenv_L'* ]] && grep -q '^env_L2 PASS' $O/gates.txt && grep -q '^fenv_L2 FAIL .*server STRATA_L2_PF=0 (want 1)' $O/gates.txt"
setup; run EV v4 MOCK_ENVCLI_BAD=PDH.json
chk "EV (v4) PDH's CLI engines not as configured (envcli): env_d217_e7 FAIL -> '2D-v17-4 FAIL (env_d217_e7 ...)'; the decode still ran" "[[ \"\$(V)\" == '2D-v17-4 FAIL ('*env_d217_e7* ]] && grep -q 'server g17d4[0-9]*-P8 ' $O/summary.txt"
setup; run GU v2 MOCK_GUARDS=6
chk "GU (v2) the patch guards say 6: '2D-v17-2 FAIL (guards)'" "[[ \"\$(V)\" == '2D-v17-2 FAIL (guards)'* ]]"
setup; run LS v1 MOCK_LOSSY=PL.json
chk "LS (v1) PL's config not lossless: '2D-v17-1 FAIL (lossless_X)'; lossless_P PASS" "[[ \"\$(V)\" == '2D-v17-1 FAIL (lossless_X)'* ]] && grep -q '^lossless_P PASS' $O/gates.txt"
setup; run F3 v3 MOCK_FATAL_AT=-P1 MOCK_LOST_AT=-E6
chk "F3 (v3) an engine restart on P1 and #3961's lost-answer line on E6: '2D-v17-3 FAIL (fatal_P1, lost_answers)'" "[[ \"\$(V)\" == '2D-v17-3 FAIL ('* ]] && [[ \"\$(V)\" == *fatal_P1* ]] && [[ \"\$(V)\" == *lost_answers* ]]"
setup; run V1 v2 MOCK_SWAP_AT=-Q2 MOCK_SWAPIN_AT=-P5 MOCK_MEMLOW_AT=-Q7
chk "V1 (v2; the standing swap rule, the 12 GB floor) VmSwap during Q2, a swap-in streak during P5, MemAvailable 9 GB during Q7: swap_ / swap_ / mem_ FAIL, left out -> '2D-v17-2 NOT DECIDED (...)' naming them, decode NOT DECIDED (2 PQ starts)" "grep -q '^swap_Q2 FAIL VmSwap > 0 during Q2: peak 2048 kB' $O/gates.txt && grep -q '^swap_P5 FAIL during P5: .*swap-ins in' $O/gates.txt && grep -q '^mem_Q7 FAIL' $O/gates.txt && [[ \"\$(V)\" == '2D-v17-2 NOT DECIDED ('*swap_Q2* ]] && [[ \"\$(VN 3)\" == 'DECODE NOT DECIDED'* ]]"
setup; run NT v1 MOCK_LIMIT_S=6 MOCK_SLEEP_AT=-L6 MOCK_SLEEP_S=20 MOCK_FAIL_AT=-P4
chk "NT (v1) L6 past its limit (6 s here) and P4's server never served: timeout_L6 / rc_P4 FAIL, no line_P4, NOT DECIDED, exit 0" "[ $RC = 0 ] && grep -q '^timeout_L6 FAIL .*ran past its limit of 6 s' $O/gates.txt && grep -q '^rc_P4 FAIL' $O/gates.txt && ! grep -q '^line_P4' $O/gates.txt && [[ \"\$(V)\" == '2D-v17-1 NOT DECIDED ('* ]]"
setup; run E7T v2 MOCK_LIMIT_S=6 MOCK_E7_SLEEP_AT=q217 MOCK_E7_SLEEP_S=20
chk "E7T (v2) PQ's exact7 past its limit: timeout_e7q217 FAIL, e7_arm not written, exactness NOT DECIDED; the decode still ran" "grep -q '^timeout_e7q217 FAIL' $O/gates.txt && ! grep -q '^e7_arm ' $O/gates.txt && [[ \"\$(V)\" == '2D-v17-2 NOT DECIDED ('*exactness* ]] && grep -q 'server g17d2[0-9]*-P8 ' $O/summary.txt"
setup; run DL v1 G2D_MAX_MIN=0
chk "DL (v1) a 0-min deadline: the gap opens and closes, every step skipped -> NOT DECIDED, end once" "[ $RC = 0 ] && [ \$(nbeg) = 1 ] && [ \$(nend) = 1 ] && [[ \"\$(V)\" == '2D-v17-1 NOT DECIDED ('* ]] && ! grep -q 'server g17d' $O/summary.txt && grep -q 'skipped exact7' $O/summary.txt && grep -q 'skipped decode P1' $O/summary.txt"
setup; run DR v1 G2D_MAX_MIN=27
chk "DR (v1) a 27-min deadline: the decode's 24-min reserve leaves no room for exact7 (5 + 24), the 8 decode starts still run" "grep -q 'skipped exact7' $O/summary.txt && [ \$(grep -cE 'server g17d1[0-9]+-[PL][1-8] ' $O/summary.txt) = 8 ] && [[ \"\$(V)\" == '2D-v17-1 NOT DECIDED ('*exactness* ]]"
setup; run WD v1 MOCK_WDG_S=2 MOCK_SLEEP_AT=-P1 MOCK_SLEEP_S=4
chk "WD the watchdog: still open past its (mock) time -> its one line; the gap still ends normally" "grep -q 'mock watchdog: the gap is still open past its deadline' $M/wdg.log && [ $RC = 0 ] && [ \$(nend) = 1 ]"

# ---- v5: the link-aware CPU prompt share
setup; run P5 v5
chk "P5 (v5) PS = P2: '2D-v17-5 PS: NOT ADOPTABLE - WITHIN NOISE AT SHORT' / EXACTNESS EXACT with the share's plain statement / SHORT WITHIN NOISE | COLD 16K WITHIN NOISE / NEEDLES all right / DECODE NOT MEASURED / NOTHING SWITCHES" "[[ \"\$(V)\" == '2D-v17-5 PS: NOT ADOPTABLE - WITHIN NOISE AT SHORT'* ]] && [[ \"\$(VN 2)\" == 'EXACTNESS EXACT - exact7 7/7'*'no rounding-level rule'* ]] && [ \"\$(VN 3)\" = 'SHORT $WN | COLD 16K $WN' ] && [ \"\$(VN 4)\" = 'NEEDLES short P2 36/36, PS 36/36; cold P2 4/4, PS 4/4; warm P2 16/16, PS 16/16 (INFO)' ] && [ \"\$(VN 5)\" = \"$DECL\" ] && [ \"\$(VN 6)\" = \"$NEXTL\" ]"
chk "P5 (v5) the order: exact7 (s217), 8 cold 16k starts (P S / S P / P S / S P), then 6 short (P S / S P / P S); acted_e7 PASS (the limit 3072); the prompt plan; every sl_ PASS (PS: the share armed, P2: its explicit share)" "[ \"\$(starts)\" = 'c16P1,c16S1,c16S2,c16P2,c16P3,c16S3,c16S4,c16P4,sP1,sS1,sS2,sP2,sP3,sS3,' ] && grep -q '^acted_e7 PASS ACTED: the default share armed and the link rule ran .*limit 3072' $O/gates.txt && grep -q '^promptplan PASS' $O/gates.txt && [ \$(grep -cE '^sl_(c16|s)[PS][1-4] PASS' $O/gates.txt) = 14 ] && grep -q '^sl_sS1 PASS .*the default share armed (its limit 3072' $O/gates.txt && grep -q \"^sl_sP1 PASS .*P2's explicit share\" $O/gates.txt && ! grep -qE '^(cont|reqplan)' $O/gates.txt"
setup; run F5 v5 MOCK_SH_S=1.25
chk "F5 (v5) PS's short prompts 25 % faster to read, cold 16K level, exact: '2D-v17-5 PS: ADOPTABLE - EXACT, FASTER AT THE SHORT PROMPTS (COLD 16K NOT SLOWER) ...'" "[[ \"\$(V)\" == '2D-v17-5 PS: ADOPTABLE - EXACT, FASTER AT THE SHORT PROMPTS (COLD 16K NOT SLOWER) (a proposal'* ]] && [ \"\$(VN 3)\" = 'SHORT FASTER | COLD 16K $WN' ]"
setup; run C5 v5 MOCK_SH_S=1.25 MOCK_CP_S=0.95
chk "C5 (v5) PS faster at short but 5 % slower at cold 16K: '2D-v17-5 PS: NOT ADOPTABLE - SLOWER AT COLD 16K'" "[ \"\$(V)\" = '2D-v17-5 PS: NOT ADOPTABLE - SLOWER AT COLD 16K' ] && [ \"\$(VN 3)\" = 'SHORT FASTER | COLD 16K SLOWER' ]"
setup; run E5 v5 MOCK_E7_s217=5 MOCK_SH_S=1.25
chk "E5 (v5) PS 5/7 (the control 7/7): NOT EXACT -> '2D-v17-5 PS: NOT ADOPTABLE - NOT EXACT', the exactness line says the share's plain fact" "[ \"\$(V)\" = '2D-v17-5 PS: NOT ADOPTABLE - NOT EXACT' ] && [[ \"\$(VN 2)\" == 'EXACTNESS NOT EXACT'*'rounding-level differences'* ]]"
setup; run NS5 v5 MOCK_NOSHARE_AT=-sS2 MOCK_SH_S=1.25
chk "NS5 (v5) sS2's start without the share lines: sl_sS2 FAIL -> '2D-v17-5 FAIL (startlines_all)'" "[[ \"\$(V)\" == '2D-v17-5 FAIL (startlines_all)'* ]] && grep -q '^sl_sS2 FAIL .*the link-aware share did not arm' $O/gates.txt"
setup; run NSE5 v5 MOCK_NOSHARE_E7=1
chk "NSE5 (v5) no share lines in PS's exact7 prompt items: acted_e7 FAIL -> '2D-v17-5 FAIL (acted_e7)'" "[[ \"\$(V)\" == '2D-v17-5 FAIL (acted_e7)'* ]] && grep -q '^acted_e7 FAIL NOT ACTED: x-p2000' $O/gates.txt"
setup; run LK5 v5 MOCK_SHARE_LEAK=1
chk "LK5 (v5) a default-share line on every P2 start (the explicit share not in effect): '2D-v17-5 FAIL (startlines_all)'" "[[ \"\$(V)\" == '2D-v17-5 FAIL (startlines_all)'* ]] && grep -q '^sl_c16P1 FAIL .*a default-share line on a P2 start' $O/gates.txt"
setup; run SW5 v5 MOCK_SWITCH_OFF=S
chk "SW5 (v5) PS's engines with STRATA_PREFILL_CPU_SHARE behind the config: env_ FAIL on its 7 starts -> FAIL (env_...)" "[[ \"\$(V)\" == '2D-v17-5 FAIL (env_'* ]] && [ \$(grep -cE '^env_(c16|s)S[1-4] FAIL' $O/gates.txt) = 7 ]"
setup; run NW5 v5 MOCK_SH_S=1.25 MOCK_WRONG_AT=sS2
chk "NW5 (v5) PS faster and exact, but sS2 answers its codes wrong: 'NOT ADOPTABLE AS MEASURED - ... a FLAG on PS'" "[[ \"\$(V)\" == '2D-v17-5 PS: NOT ADOPTABLE AS MEASURED - EXACT and FASTER, but a FLAG on PS'* ]] && grep -q '^FLAG needles: PS answered' $O/decision.txt"
setup; run DR5 v5 G2D_MAX_MIN=32
chk "DR5 (v5) a 32-min deadline: the speed part's 28-min reserve leaves no room for exact7 (5 + 28); the 14 prompt starts still run" "grep -q 'skipped exact7' $O/summary.txt && [ \$(grep -cE 'server g17d5[0-9]+-(c16|s)[PS][1-4] ' $O/summary.txt) = 14 ]"

# ---- v6: --short-read (the follow-ups)
SRL=$(RV SR_LINE); NLL=$(RV SR_NLL)
SR6='f16P1,f16R1,f128P1,f128R1,f16R2,f16P2,f128R2,f128P2,f16P3,f16R3,f128P3,f128R3,f16R4,f16P4,f128R4,f128P4,'
SR6F="${SR6}x16P1,x16R1,x16R2,x16P2,x16N1,"   # (S1: the frozen set, then the control - PRF = P2F at 24-64 by default)
setup; run P6 v6 MOCK_SRREAD_R=64
chk "P6 (v6) PR read like P2 (64 in the fake): '2D-v17-6 PR: NOT ADOPTABLE - WITHIN NOISE AT THE FOLLOW-UPS' / EXACTNESS EXACT (exact7 and every length) / TTFT WITHIN NOISE / the TTFT numbers and needles / DECODE NOT MEASURED / NOTHING SWITCHES" "[[ \"\$(V)\" == '2D-v17-6 PR: NOT ADOPTABLE - WITHIN NOISE AT THE FOLLOW-UPS'* ]] && [[ \"\$(VN 2)\" == 'EXACTNESS EXACT - exact7 part: EXACT'*'8 EXACT, 16 EXACT, 24 EXACT, 32 EXACT, 48 EXACT, 64 EXACT, 128 EXACT, 512 EXACT'* ]] && [[ \"\$(VN 2)\" == *'FROZEN 16K (P2F v PRF, the FX freeze): 8 EXACT'* ]] && [[ \"\$(VN 3)\" == 'TTFT WITHIN NOISE | 16K: 8 wn (same path), 16 wn (same path), 24 wn'* ]] && [[ \"\$(VN 4)\" == *'NEEDLES P2 192/192, PR 192/192' ]] && [ \"\$(VN 5)\" = \"$SRL\" ] && [ \"\$(VN 6)\" = \"$NEXTL\" ]"
chk "P6 (v6) the order: exact7 (r217), the 16 follow-up starts (per pass f16 then f128, P R / R P); srplan PASS (the reference tokenizer); acted_e7_info INFO; prev_first PASS; every sl_ PASS with the engine's --short-read (16 on PR, 64 on P2); no cont / reqplan / promptplan gate" "[ \"\$(starts)\" = '$SR6F' ] && grep -q '^srplan PASS SR PLAN OK.*exactly L tokens' $O/gates.txt && grep -q '^acted_e7_info INFO --short-read is read in --serve only' $O/gates.txt && grep -q '^prev_first PASS gate 2D-v17-5 wrote its verdict' $O/gates.txt && [ \$(grep -cE '^sl_f(16|128)[PR][1-4] PASS' $O/gates.txt) = 16 ] && grep -q \"^sl_f16R1 PASS .*the engine's --short-read 16\" $O/gates.txt && grep -q \"^sl_f128P2 PASS .*the engine's --short-read 64\" $O/gates.txt && ! grep -qE '^(cont|reqplan|promptplan)' $O/gates.txt && grep -q '^e7_arm PASS exact7 g17d6[0-9]*-r217: 7/7' $O/gates.txt"
chk "P6 (v6) every start's env / armenv / fetch line PASS (16 x 3); each start's records: the cold record + 24 follow-ups on plan" "[ \$(grep -cE '^(env|fenv|line)_f(16|128)[PR][1-4] PASS' $O/gates.txt) = 48 ] && [ \$(cat $O/sr/f*/rec.jsonl | grep -c '\"on_plan\": true') = 384 ]"
chk "P6 (v6, S1) the frozen set: pins_p2f / _prf / _pnf PASS (the named exception); x16P1 x16R1 x16R2 x16P2 then the control x16N1 (fzneed yes): env / fenv / line PASS (5 x 3, line = no fetch=2 line), sl_ PASS (--short-read 64 / 16 / 0), 120 rows on plan; lossless_FP / _FR / _FN PASS; the frozen verdict EXACT, the control differs at 8 / 16" "grep -q '^pins_p2f PASS P2F.json: all .* THE NAMED EXCEPTION' $O/gates.txt && grep -q '^pins_prf PASS' $O/gates.txt && grep -q '^pins_pnf PASS' $O/gates.txt && [ \$(grep -cE '^(env|fenv|line)_x16[PRN][12] PASS' $O/gates.txt) = 15 ] && grep -q '^line_x16P1 PASS .*no .STRATA_ADAPT_FETCH=2. start line' $O/gates.txt && [ \$(grep -cE '^sl_x16[PRN][12] PASS' $O/gates.txt) = 5 ] && grep -q \"^sl_x16N1 PASS .*the engine's --short-read 0\" $O/gates.txt && [ \$(cat $O/sr/x16*/rec.jsonl | grep -c '\"on_plan\": true') = 120 ] && grep -q '^lossless_FP PASS' $O/gates.txt && grep -q '^lossless_FR PASS' $O/gates.txt && grep -q '^lossless_FN PASS' $O/gates.txt && grep -q 'THE FROZEN SET (16K.*: EXACT - PRF = P2F at every length.*the negative control differs at L8 r1' $O/decision.txt && grep -q '3c PRF = P2F at 24-64: the negative control x16N1' $O/summary.txt"
setup; run F6 v6
chk "F6 (v6) PR reads 24-64 batched (faster), the same logprobs: '2D-v17-6 PR: ADOPTABLE - EXACT, FASTER ON THE 17-64-TOKEN FOLLOW-UPS (NO LENGTH SLOWER) (a proposal ...)'; TTFT FASTER, 24-64 better at both sizes" "[ $RC = 0 ] && [[ \"\$(V)\" == '2D-v17-6 PR: ADOPTABLE - EXACT, FASTER ON THE 17-64-TOKEN FOLLOW-UPS (NO LENGTH SLOWER) (a proposal'* ]] && [ \"\$(VN 3)\" = 'TTFT FASTER | 16K: 8 wn (same path), 16 wn (same path), 24 better, 32 better, 48 better, 64 better, 128 wn (same path), 512 wn (same path) | 128K: 8 wn (same path), 16 wn (same path), 24 better, 32 better, 48 better, 64 better, 128 wn (same path), 512 wn (same path)' ]"
setup; run N6 v6 MOCK_SR_PERTURB=1 MOCK_FZ_PERTURB=RN
chk "N6 (v6, S1: the frozen set decides) PR faster but its batched 24-64-token parts change the first logprob on the frozen PRF (P2F repeats; no control run: fzneed no): '2D-v17-6 PR: NOT ADOPTABLE - NOT EXACT (at the follow-ups of 24, 32, 48, 64 tokens) - the TTFT numbers are INFO; awaits the long-text NLL rule ...'" "[ \"\$(V)\" = \"2D-v17-6 PR: NOT ADOPTABLE - NOT EXACT (at the follow-ups of 24, 32, 48, 64 tokens) - the TTFT numbers are INFO; $NLL\" ] && [[ \"\$(VN 2)\" == *'FROZEN 16K (P2F v PRF, the FX freeze): 8 EXACT, 16 EXACT, 24 NOT EXACT, 32 NOT EXACT, 48 NOT EXACT, 64 NOT EXACT, 128 EXACT'* ]] && [[ \"\$(VN 3)\" == 'TTFT FASTER'* ]] && ! grep -q 'server g17d6[0-9]*-x16N1 ' $O/summary.txt && grep -q '3c the negative control not run (fzneed: no' $O/summary.txt"
setup; run NS6 v6 MOCK_SR_PERTURB=1
chk "NS6 (v6, S1) the served PR's logprobs differ at 24-64 but the frozen PRF = P2F (the control differs): the served LP is INFO -> '2D-v17-6 PR: ADOPTABLE - EXACT, ...'; the served NOT EXACT named as info" "[[ \"\$(V)\" == '2D-v17-6 PR: ADOPTABLE - EXACT, FASTER ON THE 17-64-TOKEN FOLLOW-UPS'* ]] && grep -q \"(info) the served set's per-length LP check (P2's 4 starts its own control): NOT EXACT\" $O/decision.txt"
setup; run J6 v6 MOCK_SR_JIT=1
chk "J6 (v6, S1) every SERVED server its own logprobs (the served P2 does not repeat - INFO now), the frozen set repeats and decides: '2D-v17-6 PR: ADOPTABLE - EXACT ...'; the served control named" "[[ \"\$(V)\" == '2D-v17-6 PR: ADOPTABLE - EXACT'* ]] && grep -q \"P2's own 4 starts differ\" $O/decision.txt"
setup; run FJ6 v6 MOCK_FZ_JIT=1
chk "FJ6 (v6, S1) every FROZEN server its own logprobs (P2F's two starts differ): '2D-v17-6 NOT DECIDED (exactness)', named; no control run" "[[ \"\$(V)\" == '2D-v17-6 NOT DECIDED (exactness'* ]] && grep -q \"P2F's own two starts differ\" $O/decision.txt && ! grep -q 'server g17d6[0-9]*-x16N1 ' $O/summary.txt"
setup; run FC6 v6 MOCK_FZ_PERTURB=-
chk "FC6 (v6, S1) the negative control reads 8 / 16 like P2F (the probe blind to the path): it ran (fzneed yes), '2D-v17-6 NOT DECIDED (exactness)', named" "[[ \"\$(V)\" == '2D-v17-6 NOT DECIDED (exactness'* ]] && grep -q 'cannot tell the windows from the batched read' $O/decision.txt && grep -q 'server g17d6[0-9]*-x16N1 ' $O/summary.txt"
setup; run FS6 v6 MOCK_FZ_SLOTS_AT=x16R2
chk "FS6 (v6, S1) one frozen start at another slot count (3300): '2D-v17-6 NOT DECIDED (exactness)', the counts named" "[[ \"\$(V)\" == '2D-v17-6 NOT DECIDED (exactness'* ]] && grep -q 'x16R2 \[3300\]' $O/decision.txt"
setup; run LF6 v6 MOCK_LOSSY=PRF.json
chk "LF6 (v6, S1) the frozen PRF's config not lossless: '2D-v17-6 FAIL (lossless_FR ...)'; lossless_P / _X PASS" "[[ \"\$(V)\" == '2D-v17-6 FAIL (lossless_FR'* ]] && grep -q '^lossless_P PASS' $O/gates.txt && grep -q '^lossless_X PASS' $O/gates.txt"
setup; run SL6 v6 MOCK_SR_TTFT_R=0.05
chk "SL6 (v6, L2) PR 50 ms slower on every follow-up, the same path too (8 / 16 / 128 / 512): the noise control tripped -> '2D-v17-6 NOT DECIDED (follow-ups)', never SLOWER" "[[ \"\$(V)\" == '2D-v17-6 NOT DECIDED (follow-ups'* ]] && grep -q 'the same path SLOWER: the noise control tripped' $O/decision.txt"
setup; run SA6 v6 MOCK_SR_BATCHMS=400
chk "SA6 (v6, L2) a 400-ms batched read on both arms (128 / 512 equal): PR slower where it acts -> '2D-v17-6 PR: NOT ADOPTABLE - SLOWER AT THE FOLLOW-UPS OF 24 AT 16K, 32 AT 16K, 48 AT 16K, ...'" "[[ \"\$(V)\" == '2D-v17-6 PR: NOT ADOPTABLE - SLOWER AT THE FOLLOW-UPS OF 24 AT 16K, 32 AT 16K, 48 AT 16K'* ]]"
setup; run OP6 v6 MOCK_SR_OFFPLAN_AT=f16R2
chk "OP6 (v6) f16R2's follow-ups read one token more than planned: left out of every length at 16k (3 v 4 still decides), the rows named, a FLAG on PR -> NOT ADOPTABLE AS MEASURED" "grep -q 'rows OFF PLAN (left out of their length): f16R2 L8 r' $O/decision.txt && grep -q '^FLAG PR: follow-up rows off plan' $O/decision.txt && [[ \"\$(V)\" == '2D-v17-6 PR: NOT ADOPTABLE AS MEASURED - EXACT and FASTER, but a FLAG on PR'* ]]"
setup; run SO6 v6 MOCK_SR_OFF=1
chk "SO6 (v6) PR's engines at --short-read 64 (the arm's change not in the engine): armenv's argv check - fenv_ FAIL on PR's 8 starts -> '2D-v17-6 FAIL (fenv_...)'" "[[ \"\$(V)\" == '2D-v17-6 FAIL (fenv_f'* ]] && [ \$(grep -cE '^fenv_f(16|128)R[1-4] FAIL .*the engine.s --short-read' $O/gates.txt) = 8 ] && [ \$(grep -cE '^fenv_x16R[12] FAIL .*the engine.s --short-read' $O/gates.txt) = 2 ]"
setup; run E6 v6 MOCK_E7_r217=6
chk "E6 (v6) PRH's exact7 6/7 with the P2 control 7/7 (the CLI never reads --short-read: a real finding): NOT EXACT (exact7)" "[ \"\$(V)\" = \"2D-v17-6 PR: NOT ADOPTABLE - NOT EXACT (exact7) - the TTFT numbers are INFO; $NLL\" ]"
setup; rm -f $M/prev-verdict.txt; run PV6 v6
chk "PV6 (v6) before 2D-v17-5's verdict exists: a hard refusal (exit 6), prev_first FAIL, no begin" "[ $RC = 6 ] && [ \$(nbeg) = 0 ] && grep -q '2D-v17-6 runs after 2D-v17-5 (one at a time, in order)' $O/result.txt && grep -q '^prev_first FAIL' $O/gates.txt"
setup; run DR6 v6 G2D_MAX_MIN=46
chk "DR6 (v6) a 46-min deadline: the 42-min reserve (16 served + 4 frozen + the control, 2 min each) leaves no room for exact7 (5 + 42); the 16 served and the 5 frozen starts still run" "grep -q 'skipped exact7' $O/summary.txt && [ \$(grep -cE 'server g17d6[0-9]+-f(16|128)[PR][1-4] ' $O/summary.txt) = 16 ] && [ \$(grep -cE 'server g17d6[0-9]+-x16[PRN][12] ' $O/summary.txt) = 5 ]"
setup; run WW6 v6 MOCK_NOW="2026-11-18 16:42"
chk "WW6 (v6) Wed 16:42 (the 79-min run would end at 18:01: start by 16:41): busy (exit 1), no begin" "[ $RC = 1 ] && [ \$(nbeg) = 0 ] && grep -q 'outside the working window' $O/result.txt"
setup; run HP6 v6 MOCK_PRIO_AT=f128R1
chk "HP6 (v6) the priority rule during f128R1: no later start, exit 8, NOT DECIDED (stopped)" "[ $RC = 8 ] && ! grep -q 'server g17d6[0-9]*-f16R2 ' $O/summary.txt && ! grep -q 'server g17d6[0-9]*-x16P1 ' $O/summary.txt && [[ \"\$(V)\" == '2D-v17-6 NOT DECIDED (sto'* ]]"

# ---- the refusals
setup; rm -f $M/prev-verdict.txt; run PV v3
chk "PV (v3) before 2D-v17-2's verdict exists: a hard refusal (exit 6, one at a time), prev_first FAIL, no begin" "[ $RC = 6 ] && [ \$(nbeg) = 0 ] && grep -q '2D-v17-3 runs after 2D-v17-2 (one at a time, in order)' $O/result.txt && grep -q '^prev_first FAIL' $O/gates.txt"
setup; run CL v1 MOCK_CLIENT_FILE=$M/client-edited.py
chk "CL the prompt client is not 2B's reviewed client: a hard refusal (exit 6), no begin" "[ $RC = 6 ] && [ \$(nbeg) = 0 ] && grep -q 'not gate 2B.s reviewed client' $O/result.txt"
setup; $P -I -B -c "import json, sys; d = json.load(open(sys.argv[1])); d['items']['x-112k'] = '0000000000000000'; json.dump(d, open(sys.argv[1], 'w'))" $M/e7ref.json; run RF v2
chk "RF the reference with a stored output that no longer hashes as recorded: a hard refusal (exit 6), no begin" "[ $RC = 6 ] && [ \$(nbeg) = 0 ] && grep -q 'exact7 reference is not intact' $O/result.txt && grep -q '^e7ref_ok FAIL .*x-112k' $O/gates.txt"
setup; run PS v1 MOCK_P_SHA=111111111111
chk "PS another binary than the reference's (111111111111 vs abcdefabcdef in the mock): a hard refusal, no begin" "[ $RC = 6 ] && [ \$(nbeg) = 0 ] && grep -q 'not abcdefabcdef: the identity gate.s exact7 reference is of' $O/result.txt"
setup; run S2 v1 MOCK_S2=$M/s2-forkon.json
chk "S2 a stage-2 config that is not its recipe (the fork back on): a hard refusal (exit 6), the pins FAIL naming STRATA_GR_FORK, no begin" "[ $RC = 6 ] && [ \$(nbeg) = 0 ] && grep -qE \"the gate's configs do not check out|the port's pins are not\" $O/result.txt && grep -q '^pins FAIL s2-forkon.json: 1 of 35 pins' $O/gates.txt"
setup; run PM v1 MOCK_P_MISSING=1
chk "PM the engine missing: exit 6, no begin" "[ $RC = 6 ] && [ \$(nbeg) = 0 ] && grep -q 'engine-r26p0217s2/strata is missing' $O/result.txt"
setup; run MQ v1 MOCK_MMQ_ON=1
chk "MQ a build with an MMQ line: exit 6, no begin" "[ $RC = 6 ] && [ \$(nbeg) = 0 ] && grep -q 'not v0.2.17.s default no-MMQ build.*names STRATA_MMQ' $O/result.txt"
setup; run B8 v1 MOCK_BUILD8_FAIL=1
chk "B8 the configure log without 8-row windows: exit 6, no begin" "[ $RC = 6 ] && [ \$(nbeg) = 0 ] && grep -q 'does not say 8-row windows' $O/result.txt"
setup; run WW v1 MOCK_NOW="2026-11-18 16:56"
chk "WW Wed 16:56 (the 65-min run would end at 18:01, past 18:00: start by 16:55): busy (exit 1), no begin" "[ $RC = 1 ] && [ \$(nbeg) = 0 ] && grep -q 'outside the working window' $O/result.txt"
setup; run WE v1 MOCK_NOW="2026-11-21 10:00"
chk "WE Saturday: busy, no begin" "[ $RC = 1 ] && [ \$(nbeg) = 0 ] && grep -q 'not inside 07:00-18:00 of a weekday' $O/result.txt"
setup; run WB v1 MOCK_BEGIN_NOW="2026-11-18 17:10"
chk "WB the window closed while begin waited (PG_MAY_START said no): busy, no lock, the hold lifted, 8080 untouched" "[ $RC = 1 ] && [ \$(nbeg) = 1 ] && [ \$(nend) = 0 ] && [ ! -e $M/lockpid ] && [ ! -e $M/hold ] && grep -q 'it closed while port_gap4.sh begin waited' $O/result.txt"
setup; run K v1 MOCK_BUILD_ACTIVE=1
chk "K a build unit active: exit 1 (busy), no begin" "[ $RC = 1 ] && [ \$(nbeg) = 0 ] && grep -q 'a build unit .* is still active' $O/result.txt"
setup; sleep 600 > /dev/null 2>&1 < /dev/null & SP=$!; echo $SP > $M/lockpid; run J v1; kill $SP 2> /dev/null; rm -f $M/lockpid
chk "J another gap holds the lock: exit 1 (busy), no begin" "[ $RC = 1 ] && [ \$(nbeg) = 0 ] && grep -q 'another gap holds the test lock' $O/result.txt"
setup; echo "phase 4 gap: another gap's work (since now)" > $M/hold; run HF v1
chk "HF the research queue held by someone else: busy, no begin" "[ $RC = 1 ] && [ \$(nbeg) = 0 ] && grep -q 'research queue is held by someone else' $O/result.txt"
setup; mkdir -p $O; echo keep > $O/marker; bash -c 'exec -a gap-gate0217s2d-fake sleep 600' > /dev/null 2>&1 < /dev/null & FP=$!; sleep 0.3; echo $FP > $M/driver.pid
run I v2; kill $FP 2> /dev/null
chk "I a second instance (another part) exits 9 and touches nothing" "[ $RC = 9 ] && [ -s $M/out-I/marker ] && [ \"\$(cat $M/driver.pid)\" = $FP ] && [ \$(nbeg) = 0 ] && grep -q 'another gap-gate0217s2d.sh (pid $FP) is running' $M/I.out"
rm -f $M/driver.pid
FIND='{"repos": {"unsloth/Qwen4-Flash-GGUF": {"kind": "Flash", "access": {"private": false, "gated": false}, "weights": {"a.gguf": 1}}}}'
setup; echo "$FIND" > $M/state.json; run H v1
chk "H the priority hold before the gap: exit 8, no begin" "[ $RC = 8 ] && [ \$(nbeg) = 0 ] && grep -q '^HELD by the priority rule' $O/result.txt"
setup; run HP v1 MOCK_PRIO_AT=L3
chk "HP the priority rule finds open weights during the decode start L3: no later start, the gap ends cleanly, exit 8, NOT DECIDED (stopped)" "[ $RC = 8 ] && ! grep -q 'server g17d1[0-9]*-P4 ' $O/summary.txt && [ \$(nend) = 1 ] && grep -q '^STOPPED by the priority rule' $O/result.txt && [[ \"\$(V)\" == '2D-v17-1 NOT DECIDED (stopped'* ]]"
setup; run HP5 v5 MOCK_PRIO_AT=c16S2
chk "HP5 (v5) the priority rule during the cold start c16S2: no short start, exit 8, NOT DECIDED (stopped)" "[ $RC = 8 ] && ! grep -q 'server g17d5[0-9]*-sP1 ' $O/summary.txt && [[ \"\$(V)\" == '2D-v17-5 NOT DECIDED (stopped'* ]]"
setup; run KE v1 MOCK_KERR_AT=-L3
chk "KE a kernel error during the decode start L3: the engine killed at once, exit 3, no later start, the daily back, the marker kept, NOT DECIDED (stopped)" "[ $RC = 3 ] && ! alive $M/kerr-engine.pid && [ -e $M/out-KE/kerr.seen ] && ! grep -q 'server g17d1[0-9]*-P4 ' $O/summary.txt && [ \$(nend) = 1 ] && [ -s $M/kernel_error ] && grep -q '^KERNEL ERROR during the gap - stopped at once, the daily back on 8080 (it answers now); kwatch not cleared' $O/result.txt && [[ \"\$(V)\" == '2D-v17-1 NOT DECIDED (stopped'* ]]"
setup; run K7 v2 MOCK_KERR_E7=q217
chk "K7 a kernel error during PQ's exact7: exit 3, no decode start, kstop during e7q217, NOT DECIDED (stopped)" "[ $RC = 3 ] && ! grep -q 'server g17d' $O/summary.txt && grep -q 'kstop INFO a kernel-error marker seen during e7q217' $O/gates.txt && [[ \"\$(V)\" == '2D-v17-2 NOT DECIDED (stopped'* ]]"
setup; run KA v1 MOCK_KFAIL_AT=g17d-after
chk "KA the kernel check after the daily came back fails: end once, the CPU checks and decide ran, exit 3, NOT DECIDED (stopped)" "[ $RC = 3 ] && [ \$(nend) = 1 ] && grep -q '^KERNEL ERROR after the gap.*the daily back on 8080 (it answers now)' $O/result.txt && [[ \"\$(V)\" == '2D-v17-1 NOT DECIDED (stopped)'* ]] && grep -q '^lossless_P PASS' $O/gates.txt"
setup; run N v1 MOCK_ENGINES_LEFT=1
chk "N engines left after 8080 stopped: exit 5, the gap closed, nothing measured" "[ $RC = 5 ] && [ \$(nbeg) = 1 ] && [ \$(nend) = 1 ] && grep -q '^not run: engines still running after 8080 stopped' $O/result.txt && ! grep -q 'server g17d' $O/summary.txt && ! grep -q 'exact7 g17d' $O/summary.txt"
setup; run K2 v1 MOCK_END_FAIL=1
chk "K2 port_gap4.sh end fails: exit 4, an alert, the decision written" "[ $RC = 4 ] && grep -q '^port_gap4.sh end FAILED' $O/result.txt && [ -s $O/decision.txt ] && grep -q 'would alert: v0.2.17 gate 2D-v17-1: 8080 not back' $O/summary.txt"
setup; bgrun T v1 $O/summary.txt 'server g17d1[0-9]+-P1 ' MOCK_SLEEP_AT=-P1 MOCK_SLEEP_S=4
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
  env GTS_DRIVER=$ST/drv.sh GTS_READY=$ST/drv.ready GTS_BUILD_UNITS="g17d-mock-no-such-unit g17d-mock-no-such-unit2" GTS_LOCKPID=$M/lockpid \
      GTS_LOG=$ST/starter.log GTS_COPIES=$ST/copies GTS_RESULT=$ST/result.txt GTS_POLL_S=1 GTS_RETRY_S=1 GTS_SETTLE_S=0 GTS_NOTIFY=$ST/notify.sh \
      "$@" timeout 120 bash $GD/gate-start.sh $pt > $ST/$n.out 2>&1; RC=$?
  cp $ST/starter.log $ST/$n.log 2> /dev/null
  echo "--- starter $n: rc $RC"
}
ready() { echo "reviewed by mock: part ${1:-v1}; sha256 $(sha $ST/drv.sh), rules $(sha $GD/gate0217s2d_rules.py), mkcfg $(sha $GD/make_configs0217s2d.py), client $(sha $GD/prompt_client.py), mkid $(sha $WS/work/r26/gate-0217id/make_configs0217id.py), mk2b $(sha $WS/work/r25/gate-0216s2b/make_configs0216s2b.py), rules2b $(sha $WS/work/r25/gate-0216s2b/gate0216s2b_rules.py), rules2d $(sha $WS/work/r25/gate-0216s2d/gate0216s2d_rules.py), switch $(sha $WS/work/r23/switch-gap/switch_rules.py), ru $(sha $WS/work/r23/port0211_rules.py), g17 $(sha $WS/work/r22/g17_rules.py), sq $(sha $WS/work/r23/sampled-qwen/sq.py), r24 $(sha $WS/work/r24/gaps/r24_rules.py), br $(sha $WS/work/r23/basalt_rules.py), cr $(sha $WS/work/r23/confirm-0213/confirm0213_rules.py), dclient $(sha $WS/work/r23/confirm-0213/confirm_client.py), s2a $(sha $WS/results/r25/port0216/r25-port0216-s2.json), s2 $(sha $S2REAL), e7ref $(sha $WS/results/r26/gate-0217id/e7ref.json), s1plan $(sha $WS/results/r25/gate-0216s1/coldplan.json), starter $(sha $GD/gate-start.sh), srclient $(sha $GD/sr_client.py)" > $ST/drv.ready; }
setup; rm -f $ST/drv.ready; srun S0 v1 busy1
chk "S0 no .ready -> exit 6, an alert, no try" "[ $RC = 6 ] && grep -q 'v0.2.17 gate 2D-v17-1 not started' $ST/notify.log && [ ! -e $ST/count ]"
setup; ready; srun SA v7 busy1
chk "SA a bad part (v7) -> exit 2, nothing started" "[ $RC = 2 ] && [ ! -e $ST/count ] && grep -q 'nothing started' $ST/SA.out"
setup; ready v1; srun SP v2 busy1
chk "SP a .ready for part v1 used for v2 -> exit 6, no try" "[ $RC = 6 ] && [ ! -e $ST/count ]"
for key in client e7ref rules2d mkid cr dclient s2a starter; do
  setup; ready; sed -i "s/, $key [0-9a-f]*//" $ST/drv.ready; srun S1$key v1 busy1
  chk "S1$key a .ready without the $key sha -> exit 6, no try" "[ $RC = 6 ] && [ ! -e $ST/count ]"
done
setup; ready v5; sleep 600 > /dev/null 2>&1 < /dev/null & SP=$!; echo $SP > $M/lockpid; ( sleep 3; kill $SP; rm -f $M/lockpid ) & srun S2 v5 busy1
chk "S2 (v5) waited for the open gap to close, busy once, then done: 2 tries, exit 0, the driver given 'v5'" "[ $RC = 0 ] && [ \$(cat $ST/count) = 2 ] && grep -q 'a gap open: yes' $ST/S2.log && [ \$(ls $ST/copies | wc -l) = 2 ] && [ \"\$(cat $ST/args)\" = v5 ] && ls $ST/copies | grep -q '^gap-gate0217s2d-v5-'"
setup; ready v6; srun S6v v6 busy1
chk "S6v (v6) a v6 .ready naming sr_client.py too: busy once, then done; the driver given 'v6'" "[ $RC = 0 ] && [ \$(cat $ST/count) = 2 ] && [ \"\$(cat $ST/args)\" = v6 ]"
setup; ready v6; sed -i "s/, srclient [0-9a-f]*//" $ST/drv.ready; srun S6c v6 busy1
chk "S6c (v6) a v6 .ready without the srclient sha -> exit 6, no try (v1-v5 do not need it)" "[ $RC = 6 ] && [ ! -e $ST/count ]"
setup; ready v5; sed -i "s/, srclient [0-9a-f]*//" $ST/drv.ready; srun S5c v5 busy1
chk "S5c (v5) a v5 .ready without the srclient sha (the reviewed form) still starts" "[ $RC = 0 ] && [ \"\$(cat $ST/args)\" = v5 ]"
setup; ready; srun S3 v1 hold
chk "S3 the priority hold is final: 1 try, exit 8" "[ $RC = 8 ] && [ \$(cat $ST/count) = 1 ] && grep -q 'priority rule (final' $ST/S3.log"
setup; ready; srun S4 v1 busy GTS_RETRY_FOR_S=4
chk "S4 busy past the retry window: exit 1, an alert, more than 1 try" "[ $RC = 1 ] && [ \$(cat $ST/count) -ge 2 ] && grep -q 'stayed busy' $ST/notify.log"
setup; ready; srun S5 v1 noresult
chk "S5 the driver ended without a result line: exit 3, an alert, no retry" "[ $RC = 3 ] && [ \$(cat $ST/count) = 1 ] && grep -q 'without a result' $ST/notify.log"
setup; ready; srun S7 v1 engines
chk "S7 engines left after 8080 stopped (exit 5): an alert, no retry" "[ $RC = 5 ] && [ \$(cat $ST/count) = 1 ] && grep -q 'v0.2.17 gate 2D-v17-1 not run' $ST/notify.log"
setup; ready; srun S8 v1 other
chk "S8 another driver instance (exit 9): an alert, no retry" "[ $RC = 9 ] && [ \$(cat $ST/count) = 1 ] && grep -q 'another gate-2D-v17 driver' $ST/notify.log"
setup; ready; srun S9 v1 busy1 GTS_TEST_CORRUPT_SNAPSHOT=1
chk "S9 a snapshot that is not the reviewed file: exit 6, no try" "[ $RC = 6 ] && [ ! -e $ST/count ] && grep -q 'snapshot is not the reviewed file' $ST/notify.log"
setup; ready; echo "edited" >> $ST/drv.sh; srun S6 v1 busy1
chk "S6 a driver edited after its review -> exit 6, no try" "[ $RC = 6 ] && [ ! -e $ST/count ]"
setup

echo "--- A1 decision.txt (first 16 lines, cut)"; head -16 $M/out-A1/decision.txt | cut -c1-300
echo "--- F1 verdict.txt"; cut -c1-300 $M/out-F1/verdict.txt
echo "--- F5 verdict.txt"; cut -c1-300 $M/out-F5/verdict.txt
echo "--- N6 verdict.txt"; cut -c1-400 $M/out-N6/verdict.txt
echo "gap-mock-test: $NCHK checks, $([ $F = 0 ] && echo 'ALL CHECKS PASSED' || echo 'FAILED')"
exit $F
