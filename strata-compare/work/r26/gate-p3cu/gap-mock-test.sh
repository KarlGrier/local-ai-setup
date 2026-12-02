#!/bin/bash
# gap-mock-test.sh - r26 (written 2026-11-23 evening by work/r26/gate-p3cu/scratch/make_gatep3cu.py from gate 2D-v17's reviewed
# mock work/r26/gate-0217s2d/gap-mock-test.sh: its stubs and helpers with counted edits, its scenarios replaced by this gate's -
# scratch/mock_scen.txt and scratch/mock_starter.txt): runs gap-gatep3cu.sh PART --mock against stubs under
# work/r26/gate-p3cu/scratch/mock, and the starter gate-start.sh PART [--chain-until HH:MM] against stub drivers, and checks their
# outputs. Gate 2B's decode starts with a decode-client stub writing engine stats lines in the real form; the cold 16k and short
# starts through THE REAL prompt_client.py against its own FakeServer. Every tool the driver calls is a stub there
# (with_server.sh, exact7.sh, guard.py, kcheck.sh, srv.sh, stopmon.sh, port_gap4.sh (it runs PG_MAY_START as the real one does),
# gap9_verdicts.py, patchtest.sh, nvidia-smi, basalt_fix_rules.py's envcli, port0211_rules.py's envcheck, confirm_client.py,
# prompt_client.py), steered by MOCK_*; the driver's mock mode skips the real preflight / file / engine / tree checks, never kills
# a real process, never queries the GPU and writes no NOTES.md / alert / ntfy. The rules run for real: gatep3cu_rules.py (armenv
# on the stubs' fake /proc readings with its dump, pins, client, promptplan, window on a mock clock and state file - Karl's 11-23
# night window among the cases -, acted, e7outs, startlines on every start, decide), make_configsp3cu.py (into the mock's
# folder, --no-sha, from P3's real file and the identity gate's / 2B's / p3f's makers - read only), switch_rules.py startline,
# port0211_rules.py e7gate / lost / pcie, afetch_rules.py priority (on a mock state file). Fake engines are copies of sleep named
# gcumock-eng (never strata*), stopped by the test. Nothing outside scratch/mock is written. Exit 0 = every check passed.
set -u -o pipefail
WS=/home/USER/ai-speed-testing/strata-compare; GD=$WS/work/r26/gate-p3cu; M=$GD/scratch/mock
STAMP=$GD/scratch/mock-start.stamp; touch $STAMP
P=$WS/.venv/bin/python; PY="$P -I -B"
S2REAL=$WS/results/r26/port0217/r26-port0217-s2.json; P3REAL=$WS/results/r26/port0217/r26-port0217-p3.json
rm -rf $M; mkdir -p $M/bin $M/lib $M/kr $M/fr $M/ru $M/clients $M/logs $M/slogs $M/prof $M/starter
# ---------------------------------------------------------------- the stubs
cat > $M/clients/prompt_client.py <<'EOF'
# mock prompt_client.py URL OUTDIR (--size S | --short) --label L --elog-base N: THE REAL work/r26/gate-p3cu/prompt_client.py's
# run() against its own FakeServer (its stats lines into $ELOG, as an engine would), steered by: MOCK_CP_<arm> (the cold read
# rate x), MOCK_SH_<arm> (the short read rate x), MOCK_TTFT_<arm> (seconds added to every TTFT), MOCK_WRONG_AT=<tag> (wrong
# answers), MOCK_PRIO_AT=<tag> (the priority rule finds open weights during it); a 0.2 % pass-to-pass jitter
import importlib.util, os, re, sys
from pathlib import Path
REAL = "/home/USER/ai-speed-testing/strata-compare/work/r26/gate-p3cu/prompt_client.py"
s = importlib.util.spec_from_file_location("prompt_client_mock", REAL); C = importlib.util.module_from_spec(s); s.loader.exec_module(C)
a = sys.argv[1:]
url, out = a[0], a[1]
short = "--short" in a
size = None if short else a[a.index("--size") + 1]
base = int(a[a.index("--elog-base") + 1]) if "--elog-base" in a else 0
E = os.environ
tag = Path(out).name
m = re.match(r"(?:c16|s)([A-Z])(\d)$", tag)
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
# mock sr_client.py URL OUTDIR --size S --label L --elog-base N: THE REAL work/r26/gate-p3cu/sr_client.py's run() against its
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
REAL = "/home/USER/ai-speed-testing/strata-compare/work/r26/gate-p3cu/sr_client.py"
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
fake() { $M/engines/$1/gcumock-eng 600 > /dev/null 2>&1 < /dev/null & echo $! >> $M/fake.pids; echo $!; }   # a fake engine (never named strata*)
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
undo = {"F": ("STRATA_LFUSE", "0"), "C": ("STRATA_PLE_COMPACT", "0"), "S": ("STRATA_DEQUANT_SIDE", "0"), "Q": ("STRATA_Q80_ROWS1", "0"),
        "U": ("STRATA_QFUSE", "0"), "K": ("STRATA_NO_KQ512", "1"), "T": ("STRATA_SPLIT_CPU_SHARE", "0"), "J": ("STRATA_PF_FUSED_KQ", "0"),
        "L": ("STRATA_L2_PF", "0")}   # (MOCK_SWITCH_OFF / _SERVER: the arm's change undone - a removed key back at P3's value)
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
  $M/engines/engine-r26p0217s2/gcumock-eng 600 > /dev/null 2>&1 < /dev/null & echo $! >> $M/fake.pids; echo $! > $M/kerr-engine.pid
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
mkdir -p $M/engines/engine-r26p0217s2; cp /bin/sleep $M/engines/engine-r26p0217s2/gcumock-eng
echo '{"plan": "confirm0213 (mock)", "main": ["think-s1", "code-s1", "W3-s1", "R1-s1", "R4-s1", "R4-s2"], "requests": []}' > $M/reqplan.json
# (no stored reference: the gate takes P3H's exact7 in each gap - the exact7 stub answers for p3r / p3c as for any label)
# (a bad P3 file: the fork off - the PIN / CONFIG FAIL case); an edited client copy
$P -I -B -c "import json, sys; c = json.load(open(sys.argv[1])); c['env']['STRATA_GR_FORK'] = '0'; json.dump(c, open(sys.argv[2], 'w'), indent=2)" $P3REAL $M/p3-forkoff.json
{ cat $GD/prompt_client.py; echo "# edited (mock)"; } > $M/client-edited.py
RV() { $PY -c "import importlib.util as u; s = u.spec_from_file_location('r', '$GD/gatep3cu_rules.py'); m = u.module_from_spec(s); s.loader.exec_module(m); print(m.$1)"; }
NEXTL=$(RV NEXT_LINE); PROML=$(RV PROMPTS_LINE); DECL=$(RV DECODE_LINE); NOSPL=$(RV NOSPEED_LINE)
CLEAR='{"repos": {"Qwen/Qwen4-Flash": {"kind": "Flash", "access": {"private": false, "gated": "manual"}, "weights": {"model-00001.safetensors": 1}}}, "polls": 3, "last_poll": "mock"}'
WN="WITHIN NOISE"

# ---------------------------------------------------------------- the driver scenarios
F=0; NCHK=0
chk() { NCHK=$((NCHK + 1)); if eval "$2"; then echo "  ok   $1"; else echo "  FAIL $1"; F=1; fi; }
O=$M/out
setup() {   # a clean mock state (the watch state CLEAR, no gap open, no hold, no hooks left; the part before's verdict there)
  [ -s $M/lockpid ] && kill $(cat $M/lockpid) 2> /dev/null
  for fp in $(cat $M/fake.pids 2> /dev/null); do kill $fp 2> /dev/null; done
  rm -f $M/pg4.log $M/lockpid $M/hold $M/engine-env.json $M/leftover $M/nvsmi.count $M/wdg.log $M/gatep3cu-priority-done $M/driver.pid
  rm -f $M/fake.pids $M/*-engine.pid $M/kernel_error $M/vmswap.kB $M/memav.GB $M/paid-env-*.txt $M/vmstat $M/swapused.MB
  rm -rf $M/logs $M/slogs $M/rb-cache $O; mkdir -p $M/logs $M/slogs
  find $M/prof -name 'gcu[1-9]*' -delete
  echo "$CLEAR" > $M/state.json; echo '[]' > $M/ww.json
  echo "CU-cN PX: EXACT, WITHIN NOISE AT DECODE (mock: the part before)" > $M/prev-verdict.txt
}
run() {   # run NAME PART [VAR=VALUE ...]: the driver in mock mode -> $M/NAME.out, rc in RC
  local n=$1 pt=$2; shift 2
  env "$@" timeout 900 bash $GD/gap-gatep3cu.sh $pt --mock > $M/$n.out 2>&1; RC=$?
  rm -rf $M/out-$n; cp -r $O $M/out-$n 2> /dev/null
  echo "--- scenario $n ($pt): driver rc $RC"
}
bgrun() {   # bgrun NAME PART WAITFILE PATTERN [VAR=VALUE ...]: the driver in the background; TERM once PATTERN shows in WAITFILE
  local n=$1 pt=$2 wf=$3 pat=$4 i; shift 4
  env "$@" bash $GD/gap-gatep3cu.sh $pt --mock > $M/$n.out 2>&1 & local dp=$!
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
starts() { grep -oE 'server gcu[1-9][0-9]+-[A-Za-z0-9]+ ' $O/summary.txt | sed -E 's/^server gcu[1-9][0-9]+-//; s/ $//' | tr '\n' ','; }
DRV=$GD/gap-gatep3cu.sh
PYF="$GD/gatep3cu_rules.py $GD/make_configsp3cu.py $GD/sr_client.py"

# U: a bad argument runs nothing - the check itself and its place (the first command); the shell rules
sed -n '1,/^case "\$#:/p' $DRV > $M/argcheck.sh; echo 'echo PAST-THE-CHECK' >> $M/argcheck.sh
chk "U bad arguments (none, --mock alone, c10, c0, v1, c1 --bogus, c1 --mock extra): exit 2, nothing after the check; c5 --mock passes it" "for a in '' '--mock' 'c10' 'c0' 'v1' 'c1 --bogus' 'c1 --mock extra'; do bash $M/argcheck.sh \$a > $M/U.out 2>&1; [ \$? = 2 ] && ! grep -q PAST $M/U.out && grep -q 'nothing run' $M/U.out || exit 1; done; bash $M/argcheck.sh c5 --mock > $M/U.out 2>&1; grep -q PAST $M/U.out"
chk "U the check is the driver's first command (only set / exec / WS= before it)" "[ -z \"\$(sed -n '1,/^case \"\$#:/p' $DRV | grep -vE '^#|^\$|^set -u -o pipefail\$|^exec 8>&- 9>&-|^WS=|^case ')\" ]"
chk "U no cd command in the shell scripts (driver, starter), no os.chdir in the Python files, no /tmp path in any" "! grep -nE '(^[[:space:]]*|[;&|(][[:space:]]*)cd [\$/A-Za-z~]' $DRV $GD/gate-start.sh && ! grep -n 'os.chdir' $PYF && ! grep -nE '[ =\"]/tmp/' $DRV $PYF $GD/gate-start.sh"
chk "U every alert is a critical 'Strata gaps' notify-send; no pgrep -f / pkill in the driver or starter; every background child of the driver closes fd 8 / 9" "! grep -nE 'notify-send' $DRV $GD/gate-start.sh | grep -v -- '-a \"Strata gaps\" -u critical' | grep -v 'NOTIFY:-notify-send' && ! grep -nE 'pgrep -f|pkill' $DRV $GD/gate-start.sh && [ -z \"\$(grep -nE '[^&]& (WGP|KGP|RWP|JP|WDG)=' $DRV | grep -v '8>&- 9>&-')\" ] && grep -q '^exec 8>&- 9>&-' $DRV && grep -q '^exec 8>&- 9>&-' $GD/gate-start.sh"
chk "U the client copy is 2B's reviewed client byte for byte; the window rule is gate 2B's current one (KARL_NIGHT_1123 among its overrides), verbatim" "cmp -s $GD/prompt_client.py $WS/work/r25/gate-0216s2b/prompt_client.py && $PY -c \"import sys; a = open('$WS/work/r25/gate-0216s2b/gate0216s2b_rules.py').read(); b = open('$GD/gatep3cu_rules.py').read(); w0 = a.index('# (Karl 11-19 22:30'); w1 = a.index('# ----', w0); sys.exit(0 if a[w0:w1] in b and 'KARL_NIGHT_1123' in a[w0:w1] else 1)\""

# ---- c9 (PL, decode, the L2_PF line): the whole EXACT path
setup; sleep 0 & wait $!; echo $! > $M/driver.pid   # (a stale pid file: a dead pid)
run A9 c9 MOCK_SELFTEST=1 MOCK_PUSHOUT_AT=-P1
chk "A9 exit 0, result DONE, a stale pid file taken over and gone at the exit" "[ $RC = 0 ] && grep -q '^DONE (measurements only, nothing switched' $O/result.txt && [ ! -e $M/driver.pid ]"
chk "A9 verdict (PL = P3): 'CU-c9 PL: EXACT, WITHIN NOISE AT DECODE' / EXACTNESS EXACT vs P3H's exact7 in this gap / DECODE WITHIN NOISE at each slope / WORK / PROMPTS NOT MEASURED / RESULTS ONLY; no ADOPTABLE anywhere" "[[ \"\$(V)\" == 'CU-c9 PL: EXACT, WITHIN NOISE AT DECODE'* ]] && [[ \"\$(VN 2)\" == \"EXACTNESS EXACT - exact7 7/7 vs P3H's exact7 in this gap\"* ]] && [ \"\$(VN 3)\" = 'DECODE $WN (2.30 within noise, 3.03 within noise, 4.20 within noise)' ] && [[ \"\$(VN 4)\" == 'WORK PER REQUEST (INFO'* ]] && [ \"\$(VN 5)\" = \"$PROML\" ] && [ \"\$(VN 6)\" = \"$NEXTL\" ] && ! grep -q ADOPTABLE $O/verdict.txt $O/decision.txt"
chk "A9 before begin: the window (69 min), the rules' selftest, CONFIG CHECK OK (part c9), the 5 pin gates, CLIENT OK, the request plan, rules.txt, the window again (59 min); prev_first PASS on c9; no stored-reference check" "b=\$(line_of $O/summary.txt 'mock port_gap4: gap open'); for p in 'the working window: a 69-min run' 'gatep3cu selftest: [0-9]* checks, 0 failure' 'CONFIG CHECK OK: part c9' 'CLIENT OK' 'rules frozen' 'the working window: a 59-min run'; do x=\$(line_of $O/summary.txt \"\$p\"); [ -n \"\$x\" ] && [ \$x -lt \$b ] || exit 1; done; for k in pins pins_p3 pins_p3h pins_arm pins_armh cfg client_ok reqplan prev_first; do grep -q \"^\$k PASS\" $O/gates.txt || exit 1; done; ! grep -q '^e7ref_ok' $O/gates.txt"
chk "A9 port_gap4 begin once, end once; the gap closed; the order: P3H's exact7 (p3r, the reference), then PLH's against it (l3cu vs p3r), then the 8 decode starts P1 L2 L3 P4 P5 L6 L7 P8; no control run" "[ \$(nbeg) = 1 ] && [ \$(nend) = 1 ] && [ ! -e $M/lockpid ] && a=\$(line_of $O/summary.txt 'exact7 gcu9[0-9]*-p3r (P3H.json against c13') && b=\$(line_of $O/summary.txt 'exact7 gcu9[0-9]*-l3cu (PLH.json against gcu9[0-9]*-p3r') && c=\$(line_of $O/summary.txt 'server gcu9[0-9]*-P1 ') && [ \$a -lt \$b ] && [ \$b -lt \$c ] && [ \"\$(starts)\" = 'P1,L2,L3,P4,P5,L6,L7,P8,' ] && ! grep -q 'exact7 gcu[1-9][0-9]*-p3c ' $O/summary.txt"
chk "A9 exactness gates: e7_ref PASS, e7_arm PASS (7/7, MATCHED), env_p3r_e7 / env_l3cu_e7 PASS, guards PASS, acted_e7 PASS (the L2_PF line in 7 of 7 items), speed_part ran" "grep -q '^e7_ref PASS ' $O/gates.txt && grep -q '^e7_arm PASS exact7 gcu9[0-9]*-l3cu: 7/7, slots MATCHED' $O/gates.txt && grep -q '^env_p3r_e7 PASS' $O/gates.txt && grep -q '^env_l3cu_e7 PASS' $O/gates.txt && grep -q '^guards PASS' $O/gates.txt && grep -q '^acted_e7 PASS ACTED: the L2_PF line in 7 of 7 items' $O/gates.txt && grep -q '^speed_part INFO ran: ' $O/gates.txt"
chk "A9 every start's env, armenv and fetch start line PASS: 8 starts = 24 gates; no void / foreign / fatal / rc / swap / mem / timeout; PL's dump holds L2_PF 1 and the fork 1, P3's L2_PF 0" "[ \$(grep -cE '^(env|fenv|line)_[PL][1-8] PASS' $O/gates.txt) = 24 ] && ! grep -qE '^(void|foreign|fatal|rc|swap|mem|timeout)_' $O/gates.txt && grep -q '\"STRATA_L2_PF\": \"1\"' $O/englog/L2.env.json && grep -q '\"STRATA_GR_FORK\": \"1\"' $O/englog/L2.env.json && grep -q '\"STRATA_L2_PF\": \"0\"' $O/englog/P1.env.json"
chk "A9 after the gap: 8 sl_ PASS (5/5, the fork ON, the L2_PF line on the PL starts, none on P3's), startlines_all 8 of 8; lossless_P / _X, cont_P / _X, lost_answers PASS; the admissions PASS - after port_gap4.sh end" "[ \$(grep -cE '^sl_[PL][1-8] PASS 5/5 wanted lines' $O/gates.txt) = 8 ] && grep -q '^sl_L2 PASS .*the fork ON.*the L2_PF line present' $O/gates.txt && grep -q '^sl_P1 PASS .*the L2_PF line absent' $O/gates.txt && grep -q 'START LINES AND THE PART.S KEYS ON EVERY COUNTED START: PASS - startlines_all: 8 of 8' $O/decision.txt && for k in lossless_P lossless_X cont_P cont_X lost_answers; do grep -q \"^\$k PASS\" $O/gates.txt || exit 1; done; grep -q '^FETCH ADMISSIONS .*: PASS - admits: every counted decode start admitted' $O/decision.txt && [ \$(line_of $O/summary.txt 'port_gap4.sh end: the daily back') -lt \$(line_of $O/summary.txt 'gate lossless_P PASS') ]"
chk "A9 the standing swap rule: P1's one push-out burst is logged only (info_swap_P1 INFO, no swap_P1); every test server got PAID_SEARCH_KIND=test and no run id (8 servers); nothing to NOTES / ntfy / alert (mock)" "grep -q '^info_swap_P1 INFO .*first swap-out episode' $O/gates.txt && ! grep -q '^swap_P1' $O/gates.txt && for f in $M/paid-env-gcu*.txt; do grep -qx 'PAID_SEARCH_KIND=test' \$f && ! grep -q 'PAID_SEARCH_RUN' \$f || exit 1; done; [ \$(ls $M/paid-env-gcu*.txt | wc -l) = 8 ] && grep -q 'mock: would add to NOTES.md' $O/summary.txt && grep -q 'would send the ntfy note: catch-up gate CU-c9 done' $O/summary.txt && ! [ $WS/logs/r26/gatep3cu-c9 -nt $STAMP ]"
setup; run F9 c9 MOCK_DEC_L=0.97
chk "F9 PL 3 % faster per window, exact: 'CU-c9 PL: EXACT, FASTER AT EVERY SLOPE (2.3 / 3.03 / 4.2) (results only: nothing adopted)', DECODE FASTER" "[ \"\$(V)\" = 'CU-c9 PL: EXACT, FASTER AT EVERY SLOPE (2.3 / 3.03 / 4.2) (results only: nothing adopted)' ] && [[ \"\$(VN 3)\" == 'DECODE FASTER'* ]]"
setup; run S4 c4 MOCK_DEC_Q=1.03
chk "S4 (c4) PQ 3 % slower: 'CU-c4 PQ: EXACT, SLOWER AT DECODE'; prev_first PASS" "[ \"\$(V)\" = 'CU-c4 PQ: EXACT, SLOWER AT DECODE' ] && grep -q '^prev_first PASS gate CU-c3 wrote its verdict' $O/gates.txt"
setup; run AC1 c1 MOCK_ACC_F=1.07
chk "AC1 (c1) PF's acceptance +7 %: the acceptance guard -> 'CU-c1 NOT DECIDED (decode)'; c1 has no prev_first" "[[ \"\$(V)\" == 'CU-c1 NOT DECIDED (decode)'* ]] && ! grep -q '^prev_first' $O/gates.txt"
# ---- exactness: the reference in the gap, the control, the speed part only after EXACT
setup; run NE5 c5 MOCK_E7_u3cu=6 MOCK_DEC_U=0.97
chk "NE5 (c5) PU 6/7 against P3H's exact7 at matched slots, P3H's control 7/7: 'CU-c5 PU: NOT EXACT - goes through NLL + KL first (no speed part)'; the order p3r, u3cu, p3c; speed_part skipped; NO server start; SPEED NOT MEASURED; exit 0" "[ $RC = 0 ] && [ \"\$(V)\" = 'CU-c5 PU: NOT EXACT - goes through NLL + KL first (no speed part)' ] && grep -q '^e7_ctl PASS' $O/gates.txt && grep -q '^speed_part INFO skipped: ' $O/gates.txt && ! grep -q 'server gcu' $O/summary.txt && [ \"\$(VN 3)\" = \"$NOSPL\" ] && [ \$(line_of $O/summary.txt 'exact7 gcu5[0-9]*-p3r ') -lt \$(line_of $O/summary.txt 'exact7 gcu5[0-9]*-u3cu ') ] && [ \$(line_of $O/summary.txt 'exact7 gcu5[0-9]*-u3cu ') -lt \$(line_of $O/summary.txt 'exact7 gcu5[0-9]*-p3c ') ] && [ \$(nend) = 1 ] && grep -q 'P3H repeated its own reference 7/7 in this gap' $O/decision.txt"
setup; run ND5 c5 MOCK_E7_u3cu=6 MOCK_E7_p3c=6
chk "ND5 (c5) PU 6/7 and P3H's control 6/7 too: 'CU-c5 NOT DECIDED (exactness ...)' and a FLAG (P3H did not repeat itself); no server start" "[[ \"\$(V)\" == 'CU-c5 NOT DECIDED (exactness'* ]] && grep -q 'FLAG exact7: P3H did not repeat its own exact7 in this gap' $O/decision.txt && ! grep -q 'server gcu' $O/summary.txt"
setup; run SD4 c4 MOCK_E7SLOTS_q3cu=DIFFER
chk "SD4 (c4) PQ's slots not MATCHED: no control, exactness NOT DECIDED (the slot-pin rule), no speed part" "[[ \"\$(V)\" == 'CU-c4 NOT DECIDED (exactness'* ]] && ! grep -q 'exact7 gcu[1-9][0-9]*-p3c ' $O/summary.txt && ! grep -q 'server gcu' $O/summary.txt"
setup; run RF1 c1 MOCK_ENVCLI_BAD=P3H.json
chk "RF1 (c1) the reference's CLI engines not as configured (envcli on P3H): e7_ref NOT-DECIDED, the arm's exact7 not run, no speed part -> 'CU-c1 FAIL (env_p3r_e7 ...)'" "[[ \"\$(V)\" == 'CU-c1 FAIL (env_p3r_e7'* ]] && grep -q '^e7_ref NOT-DECIDED ' $O/gates.txt && ! grep -q 'exact7 gcu1[0-9]*-f3cu' $O/summary.txt && ! grep -q 'server gcu' $O/summary.txt && grep -q '^speed_part INFO skipped' $O/gates.txt"
setup; run RT4 c4 MOCK_LIMIT_S=6 MOCK_E7_SLEEP_AT=p3r MOCK_E7_SLEEP_S=20
chk "RT4 (c4) P3H's exact7 past its limit: timeout_e7p3r FAIL, e7_ref NOT-DECIDED, no arm exact7, no speed part -> NOT DECIDED" "grep -q '^timeout_e7p3r FAIL' $O/gates.txt && grep -q '^e7_ref NOT-DECIDED' $O/gates.txt && ! grep -q 'exact7 gcu4[0-9]*-q3cu' $O/summary.txt && ! grep -q 'server gcu' $O/summary.txt && [[ \"\$(V)\" == 'CU-c4 NOT DECIDED ('* ]]"
setup; run EV4 c4 MOCK_ENVCLI_BAD=PQH.json
chk "EV4 (c4) PQH's CLI engines not as configured (envcli): env_q3cu_e7 FAIL -> 'CU-c4 FAIL (env_q3cu_e7 ...)'; no speed part" "[[ \"\$(V)\" == 'CU-c4 FAIL (env_q3cu_e7'* ]] && ! grep -q 'server gcu' $O/summary.txt"
setup; run K7 c4 MOCK_KERR_E7=p3r
chk "K7 a kernel error during P3H's (the reference's) exact7: exit 3, no decode start, kstop during e7p3r, NOT DECIDED (stopped)" "[ $RC = 3 ] && ! grep -q 'server gcu' $O/summary.txt && grep -q 'kstop INFO a kernel-error marker seen during e7p3r' $O/gates.txt && [[ \"\$(V)\" == 'CU-c4 NOT DECIDED (stopped'* ]]"
# ---- the start checks and the after-gap checks (decode)
setup; run NL9 c9 MOCK_NOL2_AT=-L3 MOCK_DEC_L=0.97
chk "NL9 (c9) L3's start without the L2_PF line: sl_L3 FAIL -> 'CU-c9 FAIL (startlines_all)' naming it, though faster" "[[ \"\$(V)\" == 'CU-c9 FAIL (startlines_all'* ]] && grep -q '(L3)' $O/decision.txt"
setup; run NLE9 c9 MOCK_NOL2_E7=1
chk "NLE9 (c9) no L2_PF line in PL's exact7 items: acted_e7 FAIL -> 'CU-c9 FAIL (acted_e7)'" "[[ \"\$(V)\" == 'CU-c9 FAIL (acted_e7)'* ]]"
setup; run AD4 c4 MOCK_NOADM_AT=Q6 MOCK_DEC_Q=0.97
chk "AD4 (c4) Q6 admitted nothing (the fetch tier unexercised): 'CU-c4 NOT DECIDED (admits)'" "[[ \"\$(V)\" == 'CU-c4 NOT DECIDED (admits'* ]]"
setup; run CM5 c5 MOCK_CONT_MISS=1
chk "CM5 (c5) a continuation that did not resume on both arms: 'CU-c5 FAIL (cont_P, cont_X)'" "[[ \"\$(V)\" == 'CU-c5 FAIL (cont_P, cont_X)'* ]]"
setup; run SW1 c1 MOCK_SWITCH_OFF=F
chk "SW1 (c1) PF's engines with STRATA_LFUSE 0 behind the config (a new key): env_ FAIL on its 4 starts -> 'CU-c1 FAIL (env_F...)'" "[[ \"\$(V)\" == 'CU-c1 FAIL (env_F'* ]] && [ \$(grep -cE '^env_F[2367] FAIL' $O/gates.txt) = 4 ]"
setup; run SV1 c1 MOCK_SWITCH_SERVER=F
chk "SV1 (c1) LFUSE 0 in PF's server processes only: armenv catches it - fenv_ FAIL (server STRATA_LFUSE=0, want 1) -> 'CU-c1 FAIL (fenv_F...)'" "[[ \"\$(V)\" == 'CU-c1 FAIL (fenv_F'* ]] && grep -q 'server STRATA_LFUSE=0 (want 1)' $O/gates.txt"
setup; run GU4 c4 MOCK_GUARDS=6
chk "GU4 (c4) the patch guards say 6: 'CU-c4 FAIL (guards)'" "[[ \"\$(V)\" == 'CU-c4 FAIL (guards)'* ]]"
setup; run LS9 c9 MOCK_LOSSY=PL.json
chk "LS9 (c9) PL's config not lossless: 'CU-c9 FAIL (lossless_X)'; lossless_P PASS" "[[ \"\$(V)\" == 'CU-c9 FAIL (lossless_X)'* ]] && grep -q '^lossless_P PASS' $O/gates.txt"
setup; run FT5 c5 MOCK_FATAL_AT=-P1 MOCK_LOST_AT=-U6
chk "FT5 (c5) an engine restart on P1 and #3961's lost-answer line on U6: 'CU-c5 FAIL (...)' naming fatal_P1 and lost_answers (2D's F3 form: the REQUIRED failures are listed before the start gates')" "[[ \"\$(V)\" == 'CU-c5 FAIL ('* ]] && [[ \"\$(V)\" == *fatal_P1* ]] && [[ \"\$(V)\" == *lost_answers* ]]"
setup; run V4 c4 MOCK_SWAP_AT=-Q2 MOCK_SWAPIN_AT=-P5 MOCK_MEMLOW_AT=-Q7
chk "V4 (c4; the standing swap rule, the 12 GB floor) VmSwap during Q2, a swap-in streak during P5, MemAvailable 9 GB during Q7: swap_Q2 / swap_P5 / mem_Q7 FAIL, the starts left out -> NOT DECIDED" "grep -q '^swap_Q2 FAIL' $O/gates.txt && grep -q '^swap_P5 FAIL' $O/gates.txt && grep -q '^mem_Q7 FAIL' $O/gates.txt && [[ \"\$(V)\" == 'CU-c4 NOT DECIDED ('* ]]"
setup; run NT9 c9 MOCK_LIMIT_S=6 MOCK_SLEEP_AT=-L6 MOCK_SLEEP_S=20 MOCK_FAIL_AT=-P4
chk "NT9 (c9) L6 past its limit (6 s here) and P4's server never served: timeout_L6 / rc_P4 FAIL, no line_P4, NOT DECIDED, exit 0" "[ $RC = 0 ] && grep -q '^timeout_L6 FAIL' $O/gates.txt && grep -q '^rc_P4 FAIL' $O/gates.txt && ! grep -q '^line_P4' $O/gates.txt && [[ \"\$(V)\" == 'CU-c9 NOT DECIDED ('* ]]"
setup; run DL9 c9 GCU_MAX_MIN=0
chk "DL9 (c9) a 0-min deadline: the gap opens and closes, every step skipped -> NOT DECIDED, end once" "[ $RC = 0 ] && [ \$(nbeg) = 1 ] && [ \$(nend) = 1 ] && ! grep -q 'server gcu' $O/summary.txt && [[ \"\$(V)\" == 'CU-c9 NOT DECIDED ('* ]]"
setup; run DR9 c9 GCU_MAX_MIN=33
chk "DR9 (c9) a 33-min deadline: the reference's 5 + the arm's 5 + the decode's 24 do not fit -> P3H's exact7 skipped, e7_ref NOT-DECIDED, no speed part, NOT DECIDED (exactness)" "grep -q 'skipped exact7 gcu9[0-9]*-p3r' $O/summary.txt && grep -q '^e7_ref NOT-DECIDED' $O/gates.txt && ! grep -q 'server gcu' $O/summary.txt && [[ \"\$(V)\" == 'CU-c9 NOT DECIDED ('*'exactness'* ]]"
setup; run DR9b c9 GCU_MAX_MIN=35
chk "DR9b (c9) a 35-min deadline: both exact7 runs (34 min needed) and the 8 decode starts run" "grep -q '^e7_ref PASS' $O/gates.txt && grep -q '^e7_arm PASS' $O/gates.txt && [ \"\$(starts)\" = 'P1,L2,L3,P4,P5,L6,L7,P8,' ]"
setup; run WD9 c9 MOCK_WDG_S=2 MOCK_SLEEP_AT=-P1 MOCK_SLEEP_S=4
chk "WD9 the watchdog: still open past its (mock) time -> its one line; the gap still ends normally" "grep -q 'mock watchdog: the gap is still open' $M/wdg.log && [ $RC = 0 ] && [ \$(nend) = 1 ]"

# ---- the prompt parts (c2 c3 c6 c7 c8): the short / cold 16k rows
setup; run P3 c3
chk "P3 (c3) PS = P3: 'CU-c3 PS: EXACT, WITHIN NOISE AT SHORT, COLD 16K' / EXACTNESS EXACT / SHORT WITHIN NOISE | COLD 16K WITHIN NOISE / NEEDLES / DECODE NOT MEASURED / RESULTS ONLY" "[[ \"\$(V)\" == 'CU-c3 PS: EXACT, WITHIN NOISE AT SHORT, COLD 16K'* ]] && [[ \"\$(VN 2)\" == 'EXACTNESS EXACT'* ]] && [[ \"\$(VN 3)\" == 'SHORT WITHIN NOISE | COLD 16K WITHIN NOISE'* ]] && [ \"\$(VN 5)\" = \"$DECL\" ] && [ \"\$(VN 6)\" = \"$NEXTL\" ]"
chk "P3 (c3) the order: p3r, s3cu, 8 cold 16k starts (P S / S P / P S / S P), then 6 short (P S / S P / P S); acted_e7_info INFO; promptplan PASS; 14 starts x env / fenv / line PASS" "[ \$(line_of $O/summary.txt 'exact7 gcu3[0-9]*-p3r ') -lt \$(line_of $O/summary.txt 'exact7 gcu3[0-9]*-s3cu ') ] && [ \"\$(starts)\" = 'c16P1,c16S1,c16S2,c16P2,c16P3,c16S3,c16S4,c16P4,sP1,sS1,sS2,sP2,sP3,sS3,' ] && grep -q '^acted_e7_info INFO ' $O/gates.txt && grep -q '^promptplan PASS' $O/gates.txt && [ \$(grep -cE '^(env|fenv|line)_(c16|s)[PS][1-4] PASS' $O/gates.txt) = 42 ]"
setup; run FS3 c3 MOCK_SH_S=1.25
chk "FS3 (c3) PS's short prompts 25 % faster to read, cold 16K level, exact: 'CU-c3 PS: EXACT, FASTER AT SHORT (COLD 16K WITHIN NOISE) (results only: nothing adopted)'" "[ \"\$(V)\" = 'CU-c3 PS: EXACT, FASTER AT SHORT (COLD 16K WITHIN NOISE) (results only: nothing adopted)' ]"
setup; run FC2 c2 MOCK_CP_C=1.08
chk "FC2 (c2, the symmetric prompt rule) PC 8 % faster at cold 16K, short level: 'CU-c2 PC: EXACT, FASTER AT COLD 16K (SHORT WITHIN NOISE) ...'; PC's dump has both PLE keys 1" "[[ \"\$(V)\" == 'CU-c2 PC: EXACT, FASTER AT COLD 16K (SHORT WITHIN NOISE)'* ]] && grep -q '\"STRATA_PLE_COMPACT\": \"1\"' $O/englog/c16C1.env.json && grep -q '\"STRATA_PLE_COPY_STREAM\": \"1\"' $O/englog/c16C1.env.json"
setup; run XC3 c3 MOCK_SH_S=1.25 MOCK_CP_S=0.95
chk "XC3 (c3) PS faster at short but 5 % slower at cold 16K: 'CU-c3 PS: EXACT, SLOWER AT COLD 16K'" "[[ \"\$(V)\" == 'CU-c3 PS: EXACT, SLOWER AT COLD 16K'* ]]"
setup; run NE6 c6 MOCK_E7_k3cu=5
chk "NE6 (c6) PK 5/7 (the control 7/7): 'CU-c6 PK: NOT EXACT - goes through NLL + KL first (no speed part)'; no prompt start" "[ \"\$(V)\" = 'CU-c6 PK: NOT EXACT - goes through NLL + KL first (no speed part)' ] && ! grep -q 'server gcu' $O/summary.txt"
setup; run SW6 c6 MOCK_SWITCH_OFF=K
chk "SW6 (c6) PK's engines with STRATA_NO_KQ512 set behind the config (the removed key back): env_ FAIL on its 7 starts -> 'CU-c6 FAIL (env_...)'" "[[ \"\$(V)\" == 'CU-c6 FAIL (env_'* ]] && [ \$(grep -cE '^env_(c16|s)K[1-4] FAIL' $O/gates.txt) = 7 ]"
setup; run NW3 c3 MOCK_SH_S=1.25 MOCK_WRONG_AT=sS2
chk "NW3 (c3) PS faster and exact, but sS2 answers its codes wrong: 'EXACT, FASTER AS MEASURED - but a FLAG on PS'" "[[ \"\$(V)\" == 'CU-c3 PS: EXACT, FASTER AS MEASURED - but a FLAG on PS'* ]]"
setup; run DR3 c3 GCU_MAX_MIN=37
chk "DR3 (c3) a 37-min deadline: 5 + 5 + the prompt part's 28 do not fit -> the reference skipped, no prompt start, NOT DECIDED" "grep -q 'skipped exact7 gcu3[0-9]*-p3r' $O/summary.txt && ! grep -q 'server gcu' $O/summary.txt && [[ \"\$(V)\" == 'CU-c3 NOT DECIDED ('* ]]"
setup; run HP3 c3 MOCK_PRIO_AT=c16S2
chk "HP3 (c3) the priority rule during the cold start c16S2: no short start, exit 8, NOT DECIDED (stopped)" "[ $RC = 8 ] && ! grep -q 'server gcu3[0-9]*-sP1 ' $O/summary.txt && [[ \"\$(V)\" == 'CU-c3 NOT DECIDED (sto'* ]]"

# ---- the window (gate 2B's rule; Karl's 11-23 night window: until 06:30 Tue 11-24)
NIGHT="[{\"day\": \"2026-11-23\", \"mode\": \"until\", \"start\": $(date -d '2026-11-23 20:03' +%s), \"end\": $(date -d '2026-11-24 06:30' +%s), \"why\": \"Karl 11-23 20:00: open night until 06:30 Tue 11-24 (mock)\"}]"
setup; echo "$NIGHT" > $M/ww.json; run WN9 c9 MOCK_NOW="2026-11-24 05:22"
chk "WN9 (c9, the night window) Tue 05:22: 10 + 59 min would end 06:31, past 06:30 -> busy (exit 1, 'outside the working window'), no begin" "[ $RC = 1 ] && [ \$(nbeg) = 0 ] && grep -q 'outside the working window' $O/result.txt"
setup; echo "$NIGHT" > $M/ww.json; run WN9b c9 MOCK_NOW="2026-11-24 05:21"
chk "WN9b (c9, the night window) Tue 05:21: 69 min end 06:30 -> the gap runs (begin once, end once), the window line names Karl's window" "[ $RC = 0 ] && [ \$(nbeg) = 1 ] && [ \$(nend) = 1 ] && grep -q 'inside a window Karl opened' $O/summary.txt"
setup; echo "$NIGHT" > $M/ww.json; run WN2 c2 MOCK_NOW="2026-11-24 05:17"
chk "WN2 (c2, a prompt part, the night window) Tue 05:17: 10 + 64 = 74 min would end 06:31 -> busy, no begin" "[ $RC = 1 ] && [ \$(nbeg) = 0 ] && grep -q 'outside the working window' $O/result.txt"
setup; run WW c9 MOCK_NOW="2026-11-18 16:52"
chk "WW (c9) Wed 16:52 (69 min would end 18:01, past 18:00): busy (exit 1), no begin" "[ $RC = 1 ] && [ \$(nbeg) = 0 ] && grep -q 'outside the working window' $O/result.txt"
setup; run WE c9 MOCK_NOW="2026-11-21 10:00"
chk "WE Saturday: busy, no begin" "[ $RC = 1 ] && [ \$(nbeg) = 0 ] && grep -q 'not inside 07:00-18:00 of a weekday' $O/result.txt"
setup; run WB c9 MOCK_BEGIN_NOW="2026-11-18 17:10"
chk "WB the window closed while begin waited (PG_MAY_START said no): busy, no lock, the hold lifted, 8080 untouched" "[ $RC = 1 ] && [ \$(nbeg) = 1 ] && [ \$(nend) = 0 ] && [ ! -e $M/lockpid ] && [ ! -e $M/hold ] && grep -q 'it closed while port_gap4.sh begin waited' $O/result.txt"

# ---- the refusals
setup; rm -f $M/prev-verdict.txt; run PV c4
chk "PV (c4) before CU-c3's verdict exists: a hard refusal (exit 6, one at a time), prev_first FAIL, no begin" "[ $RC = 6 ] && [ \$(nbeg) = 0 ] && grep -q 'CU-c4 runs after CU-c3 (one at a time, in order)' $O/result.txt && grep -q '^prev_first FAIL' $O/gates.txt"
setup; run CL c9 MOCK_CLIENT_FILE=$M/client-edited.py
chk "CL the prompt client is not 2B's reviewed client: a hard refusal (exit 6), no begin" "[ $RC = 6 ] && [ \$(nbeg) = 0 ] && grep -q 'not gate 2B.s reviewed client' $O/result.txt"
setup; run PS c9 MOCK_P_SHA=111111111111
chk "PS another binary than P3's (111111111111 vs abcdefabcdef in the mock): a hard refusal, no begin" "[ $RC = 6 ] && [ \$(nbeg) = 0 ] && grep -q 'not abcdefabcdef: P3 names engine-r26p0217s2' $O/result.txt"
setup; run B3 c9 MOCK_P3=$M/p3-forkoff.json
chk "B3 a P3 file that is not make_p3.py's output (the fork off): a hard refusal (exit 6), the pins FAIL naming STRATA_GR_FORK, no begin" "[ $RC = 6 ] && [ \$(nbeg) = 0 ] && grep -qE \"the gate's configs do not check out|the port's pins are not\" $O/result.txt && grep -q '^pins FAIL p3-forkoff.json.*STRATA_GR_FORK=0 (want 1' $O/gates.txt"
setup; run PM c9 MOCK_P_MISSING=1
chk "PM the engine missing: exit 6, no begin" "[ $RC = 6 ] && [ \$(nbeg) = 0 ] && grep -q 'engine-r26p0217s2/strata is missing' $O/result.txt"
setup; run MQ c9 MOCK_MMQ_ON=1
chk "MQ a build with an MMQ line: exit 6, no begin" "[ $RC = 6 ] && [ \$(nbeg) = 0 ] && grep -q 'not v0.2.17.s default no-MMQ build.*names STRATA_MMQ' $O/result.txt"
setup; run B8 c9 MOCK_BUILD8_FAIL=1
chk "B8 the configure log without 8-row windows: exit 6, no begin" "[ $RC = 6 ] && [ \$(nbeg) = 0 ] && grep -q 'does not say 8-row windows' $O/result.txt"
setup; run K c9 MOCK_BUILD_ACTIVE=1
chk "K a build unit active: exit 1 (busy), no begin" "[ $RC = 1 ] && [ \$(nbeg) = 0 ] && grep -q 'a build unit .* is still active' $O/result.txt"
setup; sleep 600 > /dev/null 2>&1 < /dev/null & SP=$!; echo $SP > $M/lockpid; run J c9; kill $SP 2> /dev/null; rm -f $M/lockpid
chk "J another gap holds the lock: exit 1 (busy), no begin" "[ $RC = 1 ] && [ \$(nbeg) = 0 ] && grep -q 'another gap holds the test lock' $O/result.txt"
setup; echo "phase 4 gap: another gap's work (since now)" > $M/hold; run HF c9
chk "HF the research queue held by someone else: busy, no begin" "[ $RC = 1 ] && [ \$(nbeg) = 0 ] && grep -q 'research queue is held by someone else' $O/result.txt"
setup; mkdir -p $O; echo keep > $O/marker; bash -c 'exec -a gap-gatep3cu-fake sleep 600' > /dev/null 2>&1 < /dev/null & FP=$!; sleep 0.3; echo $FP > $M/driver.pid
run I c4; kill $FP 2> /dev/null
chk "I a second instance (another part) exits 9 and touches nothing" "[ $RC = 9 ] && [ -s $M/out-I/marker ] && [ \"\$(cat $M/driver.pid)\" = $FP ] && [ \$(nbeg) = 0 ] && grep -q 'another gap-gatep3cu.sh (pid $FP) is running' $M/I.out"
rm -f $M/driver.pid
FIND='{"repos": {"unsloth/Qwen4-Flash-GGUF": {"kind": "Flash", "access": {"private": false, "gated": false}, "weights": {"a.gguf": 1}}}}'
setup; echo "$FIND" > $M/state.json; run H c9
chk "H the priority hold before the gap: exit 8, no begin" "[ $RC = 8 ] && [ \$(nbeg) = 0 ] && grep -q '^HELD by the priority rule' $O/result.txt"
setup; run HP c9 MOCK_PRIO_AT=L3
chk "HP the priority rule finds open weights during the decode start L3: no later start, the gap ends cleanly, exit 8, NOT DECIDED (stopped)" "[ $RC = 8 ] && ! grep -q 'server gcu9[0-9]*-P4 ' $O/summary.txt && [ \$(nend) = 1 ] && grep -q '^STOPPED by the priority rule' $O/result.txt && [[ \"\$(V)\" == 'CU-c9 NOT DECIDED (stopped'* ]]"
setup; run KE c9 MOCK_KERR_AT=-L3
chk "KE a kernel error during the decode start L3: the engine killed at once, exit 3, no later start, the daily back, the marker kept, NOT DECIDED (stopped)" "[ $RC = 3 ] && ! alive $M/kerr-engine.pid && [ -e $M/out-KE/kerr.seen ] && ! grep -q 'server gcu9[0-9]*-P4 ' $O/summary.txt && [ \$(nend) = 1 ] && [ -e $M/kernel_error ] && [[ \"\$(V)\" == 'CU-c9 NOT DECIDED (stopped'* ]]"
setup; run KA c9 MOCK_KFAIL_AT=gcu-after
chk "KA the kernel check after the daily came back fails: end once, the CPU checks and decide ran, exit 3, NOT DECIDED (stopped)" "[ $RC = 3 ] && [ \$(nend) = 1 ] && grep -q '^KERNEL ERROR after the gap' $O/result.txt && [[ \"\$(V)\" == 'CU-c9 NOT DECIDED (stopped'* ]]"
setup; run N c9 MOCK_ENGINES_LEFT=1
chk "N engines left after 8080 stopped: exit 5, the gap closed, nothing measured" "[ $RC = 5 ] && [ \$(nbeg) = 1 ] && [ \$(nend) = 1 ] && grep -q '^not run: engines still running after 8080 stopped' $O/result.txt && ! grep -q 'server gcu' $O/summary.txt && ! grep -q 'exact7 gcu' $O/summary.txt"
setup; run K2 c9 MOCK_END_FAIL=1
chk "K2 port_gap4.sh end fails: exit 4, an alert, the decision written" "[ $RC = 4 ] && grep -q '^port_gap4.sh end FAILED' $O/result.txt && [ -s $O/decision.txt ] && grep -q 'would alert: catch-up gate CU-c9: 8080 not back' $O/summary.txt"
setup; bgrun T c9 $O/summary.txt 'server gcu9[0-9]+-P1 ' MOCK_SLEEP_AT=-P1 MOCK_SLEEP_S=4
chk "T a signal during a server run: exit 7, INTERRUPTED, the gap may still be open, no end, 8080's state named" "[ $RC = 7 ] && grep -q '^INTERRUPTED: the gap may still be open (tmp/port-gap.lockpid): close it with work/r22/port_gap4.sh end; 8080 is' $O/result.txt && [ \$(nend) = 0 ] && [ ! -e $M/driver.pid ]"
setup; rm -f $M/prev-verdict.txt; run P1 c1
chk "P1 c1 needs no verdict before it: it runs (exit 0) without a prev_first gate" "[ $RC = 0 ] && [ \$(nbeg) = 1 ] && ! grep -q '^prev_first' $O/gates.txt"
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
cat > $ST/drv2.sh <<'EOF'
#!/bin/bash
# stub driver for the chain: its result in result-PART.txt; MODE done | window@PART (that part: busy, outside the working window) |
# fail@PART (that part: exit 6) | busy@PART (that part: busy, a lock); records every part it was given, in order
ST=__ST__
p=$1; echo "$p" >> $ST/argslog; R=$ST/result-$p.txt
case $(cat $ST/mode) in
  "window@$p") echo "not started (busy): outside the working window: a 69-min run from Tue 05:40 ends 06:49 (mock)" > $R; exit 1;;
  "fail@$p") echo "REFUSED (hard): mock" > $R; exit 6;;
  "busy@$p") echo "not started (busy): another gap holds the test lock (mock)" > $R; exit 1;;
  *) echo "DONE (measurements only, nothing switched) mock $p" > $R; exit 0;;
esac
EOF
sed -i "s|__ST__|$ST|" $ST/drv.sh $ST/drv2.sh
printf '#!/bin/bash\necho "$*" >> %s/notify.log\n' $ST > $ST/notify.sh; chmod +x $ST/drv.sh $ST/drv2.sh $ST/notify.sh
sha() { sha256sum "$1" | cut -c1-12; }
srun() {   # srun NAME PART MODE [VAR=VALUE ...] [-- STARTER ARGS...]: the starter with its test overrides -> rc in RC
  local n=$1 pt=$2 mode=$3; shift 3
  local ev=() xa=()
  while [ $# -gt 0 ]; do [ "$1" = -- ] && { shift; xa=("$@"); break; }; ev+=("$1"); shift; done
  rm -f $ST/count $ST/args $ST/argslog $ST/result*.txt $ST/notify.log $ST/starter*.log; echo "$mode" > $ST/mode; rm -rf $ST/copies
  env GTS_DRIVER=${SDRV:-$ST/drv.sh} GTS_READY=$ST/drv.ready GTS_BUILD_UNITS="gcu-mock-no-such-unit gcu-mock-no-such-unit2" GTS_LOCKPID=$M/lockpid \
      GTS_LOG=$ST/starter-%PART%.log GTS_COPIES=$ST/copies GTS_RESULT=${SRES:-$ST/result.txt} GTS_POLL_S=1 GTS_RETRY_S=1 GTS_SETTLE_S=0 GTS_NOTIFY=$ST/notify.sh \
      "${ev[@]}" timeout 120 bash $GD/gate-start.sh $pt "${xa[@]}" > $ST/$n.out 2>&1; RC=$?
  cat $ST/starter-*.log > $ST/$n.log 2> /dev/null
  echo "--- starter $n: rc $RC"
}
ready() { echo "reviewed by mock: part ${1:-c1}; sha256 $(sha ${SDRV:-$ST/drv.sh}), rules $(sha $GD/gatep3cu_rules.py), mkcfg $(sha $GD/make_configsp3cu.py), client $(sha $GD/prompt_client.py), mkid $(sha $WS/work/r26/gate-0217id/make_configs0217id.py), mk2b $(sha $WS/work/r25/gate-0216s2b/make_configs0216s2b.py), rules2b $(sha $WS/work/r25/gate-0216s2b/gate0216s2b_rules.py), rules2d $(sha $WS/work/r25/gate-0216s2d/gate0216s2d_rules.py), switch $(sha $WS/work/r23/switch-gap/switch_rules.py), ru $(sha $WS/work/r23/port0211_rules.py), g17 $(sha $WS/work/r22/g17_rules.py), sq $(sha $WS/work/r23/sampled-qwen/sq.py), r24 $(sha $WS/work/r24/gaps/r24_rules.py), br $(sha $WS/work/r23/basalt_rules.py), cr $(sha $WS/work/r23/confirm-0213/confirm0213_rules.py), dclient $(sha $WS/work/r23/confirm-0213/confirm_client.py), s2a $(sha $WS/results/r25/port0216/r25-port0216-s2.json), s2 $(sha $S2REAL), p3 $(sha $P3REAL), mkp3f $(sha $WS/work/r26/gate-0217p3f/make_configs0217p3f.py), mkp3 $(sha $WS/work/r26/p3/make_p3.py), s1plan $(sha $WS/results/r25/gate-0216s1/coldplan.json), starter $(sha $GD/gate-start.sh)" > $ST/drv.ready; }
setup; rm -f $ST/drv.ready; srun S0 c1 busy1
chk "S0 no .ready -> exit 6, an alert, no try" "[ $RC = 6 ] && grep -q 'catch-up gate CU-c1 not started' $ST/notify.log && [ ! -e $ST/count ]"
setup; ready; srun SA c10 busy1
chk "SA a bad part (c10) -> exit 2, nothing started" "[ $RC = 2 ] && [ ! -e $ST/count ] && grep -q 'nothing started' $ST/SA.out"
setup; ready; srun SB c1 busy1 -- --chain-until 6:30
chk "SB a bad chain time (6:30, not HH:MM) -> exit 2, nothing started" "[ $RC = 2 ] && [ ! -e $ST/count ]"
setup; ready c1; srun SP c2 busy1
chk "SP a .ready for part c1 used for c2 -> exit 6, no try" "[ $RC = 6 ] && [ ! -e $ST/count ]"
for key in client p3 mkp3f mkp3 rules2d mkid cr dclient s2a starter; do
  setup; ready; sed -i "s/, $key [0-9a-f]*//" $ST/drv.ready; srun S1$key c1 busy1
  chk "S1$key a .ready without the $key sha -> exit 6, no try" "[ $RC = 6 ] && [ ! -e $ST/count ]"
done
setup; ready c3; sleep 600 > /dev/null 2>&1 < /dev/null & SP=$!; echo $SP > $M/lockpid; ( sleep 3; kill $SP; rm -f $M/lockpid ) & srun S2 c3 busy1
chk "S2 (c3) waited for the open gap to close, busy once, then done: 2 tries, exit 0, the driver given 'c3', no chain" "[ $RC = 0 ] && [ \$(cat $ST/count) = 2 ] && grep -q 'a gap open: yes' $ST/S2.log && [ \$(ls $ST/copies | wc -l) = 2 ] && [ \"\$(cat $ST/args)\" = c3 ] && ls $ST/copies | grep -q '^gap-gatep3cu-c3-'"
setup; ready; srun S3 c1 hold
chk "S3 the priority hold is final: 1 try, exit 8" "[ $RC = 8 ] && [ \$(cat $ST/count) = 1 ] && grep -q 'priority rule (final' $ST/S3.log"
setup; ready; srun S4 c1 busy GTS_RETRY_FOR_S=4
chk "S4 busy past the retry window: exit 1, an alert, more than 1 try" "[ $RC = 1 ] && [ \$(cat $ST/count) -ge 2 ] && grep -q 'stayed busy' $ST/notify.log"
setup; ready; srun S5 c1 noresult
chk "S5 the driver ended without a result line: exit 3, an alert, no retry" "[ $RC = 3 ] && [ \$(cat $ST/count) = 1 ] && grep -q 'without a result' $ST/notify.log"
setup; ready; srun S7 c1 engines
chk "S7 engines left after 8080 stopped (exit 5): an alert, no retry" "[ $RC = 5 ] && [ \$(cat $ST/count) = 1 ] && grep -q 'catch-up gate CU-c1 not run' $ST/notify.log"
setup; ready; srun S8 c1 other
chk "S8 another driver instance (exit 9): an alert, no retry" "[ $RC = 9 ] && [ \$(cat $ST/count) = 1 ] && grep -q 'another catch-up gate driver' $ST/notify.log"
setup; ready; srun S9 c1 busy1 GTS_TEST_CORRUPT_SNAPSHOT=1
chk "S9 a snapshot that is not the reviewed file: exit 6, no try" "[ $RC = 6 ] && [ ! -e $ST/count ] && grep -q 'snapshot is not the reviewed file' $ST/notify.log"
setup; ready; cp $ST/drv.sh $ST/drv.sh.keep; echo "edited" >> $ST/drv.sh; srun S6 c1 busy1; cp $ST/drv.sh.keep $ST/drv.sh
chk "S6 a driver edited after its review -> exit 6, no try" "[ $RC = 6 ] && [ ! -e $ST/count ]"
# ---- the night chain (c7 -> c8 -> c9 here; one .ready naming the parts)
SDRV=$ST/drv2.sh; SRES=$ST/result-%PART%.txt
setup; ready "c7, part c8, part c9"; srun C1 c7 done -- --chain-until 23:59
chk "C1 the chain from c7: c7, c8, c9 each done in turn (the driver given each part), exit 0, 'the chain is complete'" "[ $RC = 0 ] && [ \"\$(tr '\n' ' ' < $ST/argslog)\" = 'c7 c8 c9 ' ] && grep -q 'the chain is complete: c9 done' $ST/C1.log && grep -q '(chain) next: c8' $ST/C1.log"
setup; ready "c7, part c8, part c9"; srun C2 c7 window@c8 -- --chain-until 23:59
chk "C2 the chain stops when the next part does not fit the window (c8 'outside the working window'): c7 then c8 once, no retry, no c9, exit 0, no alert" "[ $RC = 0 ] && [ \"\$(tr '\n' ' ' < $ST/argslog)\" = 'c7 c8 ' ] && grep -q 'the chain ends: c8 does not fit the window now' $ST/C2.log && [ ! -s $ST/notify.log ]"
setup; ready "c7, part c8, part c9"; srun C3 c7 fail@c8 -- --chain-until 23:59
chk "C3 a part that ends otherwise (c8 exit 6) stops the chain with its exit: c7 c8, no c9, exit 6" "[ $RC = 6 ] && [ \"\$(tr '\n' ' ' < $ST/argslog)\" = 'c7 c8 ' ] && grep -q 'the chain stops here' $ST/C3.log"
setup; ready "c7, part c8, part c9"; srun C4 c7 busy@c8 GTS_NOW_END=$(( $(date +%s) + 4 )) -- --chain-until 23:59
chk "C4 a busy part (a lock) in a chain whose end is near: retried while a try still starts before the end, then the chain ends (exit 0), no c9, no alert" "[ $RC = 0 ] && [ \$(grep -c '^c8\$' $ST/argslog) -ge 1 ] && ! grep -q '^c9\$' $ST/argslog && grep -qE 'the chain ends: (c8 was busy and its next try would be past|23:59 has passed before c8)' $ST/C4.log && [ ! -s $ST/notify.log ]"
setup; ready "c7, part c8, part c9"; srun C5 c7 done GTS_NOW_END=$(( $(date +%s) - 1 )) -- --chain-until 23:59
chk "C5 the chain's end already passed: nothing started, exit 0" "[ $RC = 0 ] && [ ! -s $ST/argslog ] && grep -qE 'the chain ends' $ST/C5.log"
setup; ready "c7, part c8"; srun C6 c7 done -- --chain-until 23:59
chk "C6 a .ready that does not name c9: the chain runs c7 c8, then refuses c9 (exit 6, an alert)" "[ $RC = 6 ] && [ \"\$(tr '\n' ' ' < $ST/argslog)\" = 'c7 c8 ' ] && grep -q 'catch-up gate CU-c9 not started' $ST/notify.log"
unset SDRV SRES
setup

echo "--- A9 decision.txt (first 16 lines, cut)"; head -16 $M/out-A9/decision.txt | cut -c1-300
echo "--- F9 verdict.txt"; cut -c1-300 $M/out-F9/verdict.txt
echo "--- FC2 verdict.txt"; cut -c1-300 $M/out-FC2/verdict.txt
echo "--- NE5 verdict.txt"; cut -c1-400 $M/out-NE5/verdict.txt
echo "gap-mock-test: $NCHK checks, $([ $F = 0 ] && echo 'ALL CHECKS PASSED' || echo 'FAILED')"
exit $F
