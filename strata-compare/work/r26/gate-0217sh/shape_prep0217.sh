#!/bin/bash
# shape_prep0217.sh [STEP...] - r26 (written 2026-11-23 at the desk by work/r26/gate-0217sh/scratch/make_gate0217sh.py from the
# reviewed work/r25/gate-0216s2s/shape_prep0216.sh, every change counted there): THE DESK PREP of gate 2C-shapes on v0.2.17
# (the Qwen4 shape checks; work/r26/gate-0217sh/gap-shape0217.sh). Changed from r25: the tree r26-port0217 (strata-r26p0217);
# the step stock (the THREE stock v0.2.17 builds of the q2n confirmation, build-stock0217.sh); the synthetic files REUSED when
# byte-identical to r25's (q4geo_synth.py is the same file, 2f1513ec3267, and numpy the same); the packs are this tree's
# (iq_pack.py changed since r25: only its exit-with-parent hook) in models/q4geo/pack0217-<shape>-4l; qsa_rows_bench never
# listed. CPU and disk only, no GPU, nothing served or switched. Run it ONLY under work/r23/nogap-run.sh (nice 19; frozen while
# a gap is open), as a user unit - NOT started by Claude: RUN-ORDER.txt lists each step and each build as its own unit, in the
# order to run, one at a time (each build also waits while any other build runs on the PC: the 12 GB MemAvailable floor).
# Steps (default: dry; "all" = headers synth pack build stock guard lists record, in that order; each one can be run alone and
# skips what is already done and checked):
#   dry      prints the plan (file sizes from q4geo_synth.py's own layout), the disk check and every command; writes only
#            work/r26/gate-0217sh/{q4geo-commands.txt (as planned), scratch/}; no lock, no GPU, nothing else
#   headers  geo/<shape>_4l.hpp per shape (q4geo_synth.py --header; replaced only when the text changes)
#   synth    models/q4geo/<shape>-4l.gguf per shape: 4 layers, the real tokenizer (ISTA shard 1), --small-ple, --exact-bf16,
#            recipe fused-iq, seed 1; written to .part and renamed; its size must equal the plan's; REFUSES when free disk
#            would drop under 150 GB. (r26) A file already there is KEPT when its size = the plan and its sha256 = r25's
#            record (results/r25/gate-0216s2s-prep/synth-<shape>.sha256: the same generator file, numpy, recipe and seed)
#   pack     models/q4geo/pack0217-<shape>-4l (terminal/tools/iq_pack.py --compat-bf16, the pinned gguf-py as r23) + the neutral
#            expert profile setup writes for another shape (terminal/strata_control/setup_config.py, unchanged)
#   build    the SEVEN builds, one after another: geo flash_next / q4_mid / q4_big / q4_deep (full shapes: strata + GEO_TESTS),
#            then geofile q4_mid-4l / q4_big-4l / q4_deep-4l (strata + patch_guard_test); a build done at HEAD is skipped
#   stock    (r26) the THREE stock v0.2.17 test builds (build-stock0217.sh q4_mid / q4_big / q4_deep: prefill_fused_iq_test only,
#            each after the port's build of that shape); a build done at the tag is skipped
#   guard    patch_guard_test, GPUs hidden (CUDA_VISIBLE_DEVICES=): each 4-layer build and each full-shape build on its synthetic
#            file; build-flash_next on ISTA shard 1 + the MTP draft layer (the served pair)
#   lists    the registered ctest entries of the GEO_TESTS programs per build (ctest --show-only: a listing, nothing runs;
#            qsa_rows_bench never among them); per stock build its q2n entry (--require prefill_fused_iq_test_q2n)
#   record   results/r26/gate-0217sh-prep/READY.json (what the gap's preflight verifies; the stock test programs among it) + builds.txt
# Why these generator flags: r23's (shape_prep.sh's header, unchanged): --small-ple (a 1.6M-row PLE table, the PLE on, no
# 30-46 GB sparse hole), fused-iq (IQ3_S gate/up + IQ4_NL down: PREFILL_V2's guard needs IQ4_NL down), --exact-bf16.
# Outputs: models/q4geo/ (deleted after the gate, Karl's OK), work/r26/gate-0217sh/geo/ and q4geo-commands.txt (kept),
# results/r26/gate-0217sh-prep/ (logs, the build records geo-*.txt / geofile-*.txt, patch_guard_test, lists, READY.json),
# strata-r26p0217/build-{flash_next,q4_*} (build trees, untracked; deleted after the gate), engine-r26p0217-q4_* (engine copies),
# (r26) strata-v0217stock/build-q4_* (the stock test trees, ~50 MB each; deleted after the gate).
# Exit 0 = the steps asked for passed; 1 = a step failed or refused (the log says which); 2 = usage.
set -u -o pipefail
exec 8>&- 9>&-                      # no inherited lock descriptor reaches a child (this script holds none)
WS=/home/USER/ai-speed-testing/strata-compare
SG=$WS/work/r26/gate-0217sh; W=$WS/strata-r26p0217; BR=r26-port0217
SW=$WS/strata-v0217stock; STOCK_TAG=v0.2.17; STOCKB=$SG/build-stock0217.sh; R25PREP=$WS/results/r25/gate-0216s2s-prep; R25CMDS=$WS/work/r25/gate-0216s2s/q4geo-commands.txt   # (stock; r25's synth record)
P=$WS/.venv/bin/python; RULES=$SG/shape_rules0217.py
SYN=$W/terminal/tools/q4geo_synth.py; PACKER=$W/terminal/tools/iq_pack.py; GGPY=$WS/strata/third_party/llama.cpp/gguf-py
SETUPCFG=$W/terminal/strata_control/setup_config.py; GEOTREE=$W/engine/include/strata/core/geometries
ISTA1=$WS/models/ISTA-GSQ-RCO/IQ3_S/Qwen3.8-Flash-Next-GSQ-RCO-IQ3_S-00001-of-00002.gguf
MTPRT=$WS/strata-v0115/mtp/rt; SHIPPED=$WS/strata-cstar18/data/expert-profile.bin; R20TOK=$WS/bringup/out/r20a/pack/tokenizer
MOD=$WS/models/q4geo; GEO=$SG/geo; PR=$WS/results/r26/gate-0217sh-prep; RES=$PR
BUILD=$SG/build-shapes0217.sh; CMDS=$SG/q4geo-commands.txt; SCR=$SG/scratch
SHAPES="q4_mid q4_big q4_deep"; LAYERS=4; RECIPE=${SG_RECIPE:-fused-iq}; SEED=1; FLOOR=150; MARGIN_GB=8
export SG_RECIPE=$RECIPE
case $RECIPE in fused-iq|ud-q4k) ;; *) echo "SG_RECIPE must be fused-iq or ud-q4k"; exit 2;; esac
STEPS=${*:-dry}
[ "$STEPS" = all ] && STEPS="headers synth pack build stock guard lists record"
for s in $STEPS; do case $s in dry|headers|synth|pack|build|stock|guard|lists|record) ;; *) sed -n '2,/^set -u -o pipefail/p' "$0" | grep '^#'; exit 2;; esac; done
DRY=0; [ "$STEPS" = dry ] && DRY=1
if [ $DRY = 1 ]; then LOG=$SCR/prep-dry.log; mkdir -p $SCR; else LOG=$PR/prep.log; mkdir -p $PR; fi
say() { echo "=== $(date '+%F %T') $*" | tee -a $LOG; }
py() { nice -n 19 $P -I -B "$@" 8>&- 9>&- < /dev/null; }
rules() { py $RULES "$@"; }
FAILED=0
fail() { say "FAIL: $*"; FAILED=1; }
synth_cmd() {   # synth_cmd SHAPE OUT: the generator command (one line, absolute paths)
  echo "nice -n 19 $P -I -B $SYN --shape $1 --layers $LAYERS --recipe $RECIPE --seed $SEED --exact-bf16 --small-ple --tokenizer-from $ISTA1 --label ${1}_${LAYERS}l --out $2"
}
header_cmd() { echo "nice -n 19 $P -I -B $SYN --shape $1 --layers $LAYERS --label ${1}_${LAYERS}l --header $2"; }
pack_cmd() { echo "env PYTHONDONTWRITEBYTECODE=1 STRATA_GGUF_PY=$GGPY nice -n 19 $P -I -B $PACKER --gguf $MOD/$1-${LAYERS}l.gguf --out $MOD/pack0217-$1-${LAYERS}l --compat-bf16"; }
profile_cmd() { echo "nice -n 19 $P -I -B $RULES profile $MOD/$1-${LAYERS}l.gguf $MOD/pack0217-$1-${LAYERS}l --shipped $SHIPPED"; }
plan_bytes() { nice -n 19 $P -I -B -c "import json, sys; print(next(r['$2'] for r in json.load(open(sys.argv[1])) if r['shape'] == '$1'))" $SCR/plan.json; }
head_now() { git -C $W rev-parse HEAD; }
pre() {   # the tree and the inputs
  [ "$(git -C $W rev-parse --abbrev-ref HEAD)" = $BR ] || { fail "$W is not on $BR"; return 1; }
  [ -z "$(git -C $W status --porcelain --untracked-files=no)" ] || { fail "$W is dirty"; return 1; }
  local f; for f in $SYN $PACKER $SETUPCFG $ISTA1 $SHIPPED $GGPY/gguf/__init__.py $RULES $MTPRT $BUILD; do
    [ -e $f ] || { fail "missing: $f"; return 1; }; done
  [ -e $STOCKB ] || { fail "missing: $STOCKB"; return 1; }
  [ "$(git -C $SW rev-parse HEAD 2> /dev/null)" = "$(git -C $W rev-parse "$STOCK_TAG^{commit}")" ] || { fail "$SW is not at $STOCK_TAG"; return 1; }
  [ -z "$(git -C $SW status --porcelain --untracked-files=no)" ] || { fail "$SW is dirty"; return 1; }
}
stock_head() { git -C $SW rev-parse HEAD; }
reuse_ok() {   # reuse_ok SHAPE FILE: r25's record of the same file (the same generator sha, numpy and recipe line) and its sha256 now
  local r=$R25PREP/synth-$1.sha256 g n
  [ -s $r ] && [ -s $R25CMDS ] || return 1
  g=$(sha256sum $SYN | cut -c1-16); n=$(nice -n 19 $P -I -B -c 'import numpy; print(numpy.__version__)')
  grep -q "q4geo_synth.py sha256 $g" $R25CMDS && grep -q "numpy $n " $R25CMDS && grep -q "^# recipe $RECIPE, $LAYERS layers, seed $SEED, --exact-bf16 --small-ple" $R25CMDS || return 1
  [ "$(sha256sum $2 | cut -d' ' -f1)" = "$(grep -oE 'sha256 [0-9a-f]{64}' $r | cut -d' ' -f2)" ]
}
write_cmds() {   # the commands file (kept after cleanup): $1 = "planned" or "run"
  local s
  { echo "# q4geo synthetic models of the v0.2.17 port's gate 2C-shapes (r26, 11-23; r23's shape gap form; the files byte-identical to r25's are reused) - the EXACT commands that make them,"
    echo "# kept after the files are deleted (Karl 11-09: \"Keep the generator script and its exact command so they can be remade\"). Written by work/r26/gate-0217sh/shape_prep0217.sh ($1, $(date '+%F %T'))."
    echo "# tree: $W at $(head_now) (branch $BR); generator terminal/tools/q4geo_synth.py sha256 $(sha256sum $SYN | cut -c1-16); packer terminal/tools/iq_pack.py sha256 $(sha256sum $PACKER | cut -c1-16)"
    echo "# python $(nice -n 19 $P -I -B -c 'import sys, numpy; print(sys.version.split()[0], "numpy", numpy.__version__)') (the bytes follow numpy's default_rng(seed): same numpy -> same file)"
    echo "# tokenizer: $ISTA1 ($(stat -c %s $ISTA1) bytes); gguf-py for the packer: $GGPY (llama.cpp $(git -C $WS/strata/third_party/llama.cpp rev-parse --short HEAD 2> /dev/null))"
    echo "# recipe $RECIPE, $LAYERS layers, seed $SEED, --exact-bf16 --small-ple (why: shape_prep.sh's header). The prep writes OUT.part and renames it."
    echo "# Run the lines below from any directory (absolute paths); the headers are kept in $GEO."
    for s in $SHAPES; do
      echo; echo "## $s"
      header_cmd $s $GEO/${s}_${LAYERS}l.hpp
      synth_cmd $s $MOD/$s-${LAYERS}l.gguf
      pack_cmd $s
      profile_cmd $s
      echo "$BUILD geo $s      # under work/r23/nogap-run.sh (the full shape)"
      echo "$BUILD geofile $s-${LAYERS}l $GEO/${s}_${LAYERS}l.hpp      # under work/r23/nogap-run.sh"
      [ -s $SCR/plan.json ] && echo "# plan: $(plan_bytes $s bytes) bytes ($(plan_bytes $s allocated_bytes) allocated; the PLE table is a hole)"
      [ -s $PR/synth-$s.sha256 ] && echo "# written: $(cat $PR/synth-$s.sha256)"
    done
    echo; echo "## the reference row's build"; echo "$BUILD geo flash_next      # under work/r23/nogap-run.sh"
    echo; echo "## the stock v0.2.17 builds (the q2n confirmation)"; for s in $SHAPES; do echo "$STOCKB $s      # under work/r23/nogap-run.sh, after geo $s"; done
  } > $CMDS.tmp && mv $CMDS.tmp $CMDS
}
do_plan() {   # the sizes from the generator's own layout (nothing written but scratch/plan.json) and the disk check
  local need=0 s b have
  mkdir -p $SCR
  rules plan --shapes ${SHAPES// /,} --layers $LAYERS --recipe $RECIPE --tokenizer-from $ISTA1 --small-ple --json $SCR/plan.json | tee -a $LOG \
    || { fail "the size plan failed"; return 1; }
  for s in $SHAPES; do
    b=$(plan_bytes $s allocated_bytes)
    have=0; [ -f $MOD/$s-${LAYERS}l.gguf ] && [ "$(stat -c %s $MOD/$s-${LAYERS}l.gguf)" = "$(plan_bytes $s bytes)" ] && have=1
    [ $have = 0 ] && need=$(( need + b ))
  done
  # + the packs (~0.3-0.6 GB each), three 4-layer build dirs (~0.7 GB each), build-flash_next (~1.3 GB), 3 engine copies (0.22 GB each)
  rules disk --path $WS/models --need-gb $(( need / 1000000000 + MARGIN_GB )) --floor $FLOOR | tee -a $LOG
  [ ${PIPESTATUS[0]} = 0 ] || { fail "disk: free space would drop under $FLOOR GB - nothing written"; return 1; }
}
step_dry() {
  say "DRY RUN: nothing is written outside $SG; no lock, no GPU"
  pre || return 1
  do_plan || return 1
  write_cmds planned
  say "commands file (as planned): $CMDS"
  local s
  for s in $SHAPES; do
    say "would run ($s):"; header_cmd $s $GEO/${s}_${LAYERS}l.hpp | tee -a $LOG; synth_cmd $s $MOD/$s-${LAYERS}l.gguf.part | tee -a $LOG
    pack_cmd $s | tee -a $LOG; profile_cmd $s | tee -a $LOG
    echo "$BUILD geofile $s-${LAYERS}l $GEO/${s}_${LAYERS}l.hpp" | tee -a $LOG
    echo "CUDA_VISIBLE_DEVICES= $W/build-$s-${LAYERS}l/patch_guard_test $MOD/$s-${LAYERS}l.gguf" | tee -a $LOG
  done
  echo "$BUILD geo flash_next" | tee -a $LOG
  echo "CUDA_VISIBLE_DEVICES= $W/build-flash_next/patch_guard_test $ISTA1 $MTPRT" | tee -a $LOG
  for s in $SHAPES; do echo "$BUILD geo $s" | tee -a $LOG; echo "CUDA_VISIBLE_DEVICES= $W/build-$s/patch_guard_test $MOD/$s-${LAYERS}l.gguf" | tee -a $LOG; done
  for s in $SHAPES; do echo "$STOCKB $s" | tee -a $LOG; done
  say "build order (one at a time; RUN-ORDER.txt): geo flash_next, geo q4_mid, geo q4_big, geo q4_deep, geofile q4_mid-4l, geofile q4_big-4l, geofile q4_deep-4l, stock q4_mid, stock q4_big, stock q4_deep"
}
step_headers() {
  local s h t
  mkdir -p $GEO
  for s in $SHAPES; do
    h=$GEO/${s}_${LAYERS}l.hpp; t=$PR/hdr-$s.tmp.hpp
    eval "$(header_cmd $s $t)" >> $LOG 2>&1 || { fail "header $s"; continue; }
    if [ -f $h ] && cmp -s $h $t; then rm -f $t; say "header $s: $h unchanged"
    else mv $t $h; say "header $s: $h written ($(grep -cE '^\s+g\.' $h) fields)"; fi
    # information: the fields beside the tree's own full-shape header (only n_layers should differ)
    say "  vs engine/include/strata/core/geometries/$s.hpp: $(diff <(grep -oE 'g\.[a-z_]+ = [0-9]+' $GEOTREE/$s.hpp | sort) \
        <(grep -oE 'g\.[a-z_]+ = [0-9]+' $h | sort) | grep -E '^[<>]' | tr '\n' ' ' | cut -c1-200)"
  done
}
step_synth() {
  local s out b rc t0
  mkdir -p $MOD
  do_plan || return 1
  for s in $SHAPES; do
    out=$MOD/$s-${LAYERS}l.gguf; b=$(plan_bytes $s bytes)
    if [ -f $out ] && [ "$(stat -c %s $out)" = "$b" ] && [ -s $PR/synth-$s.sha256 ]; then say "synth $s: $out already there ($b bytes)"; continue; fi
    if [ -f $out ] && [ "$(stat -c %s $out)" = "$b" ] && reuse_ok $s $out; then   # (r26) the same generator, numpy and recipe: r25's bytes
      echo "$(stat -c %s $out) bytes, sha256 $(grep -oE 'sha256 [0-9a-f]{64}' $R25PREP/synth-$s.sha256 | cut -d' ' -f2), $(du -B1 $out | cut -f1) allocated, reused: byte-identical to r25's record ($(date '+%F %T'))" > $PR/synth-$s.sha256
      say "synth $s: $out REUSED (its sha256 = r25's record; q4geo_synth.py and numpy the same)"; continue
    fi
    rm -f $out $out.part
    say "synth $s -> $out ($(( b / 1000000 )) MB planned)"
    t0=$(date +%s)
    eval "$(synth_cmd $s $out.part)" >> $LOG 2>&1; rc=$?
    if [ $rc != 0 ] || [ ! -f $out.part ]; then fail "synth $s: rc $rc"; rm -f $out.part; continue; fi
    [ "$(stat -c %s $out.part)" = "$b" ] && say "  size $b bytes = the plan" || say "  NOTE: size $(stat -c %s $out.part) bytes, the plan said $b (the disk check used the plan)"
    mv $out.part $out
    echo "$(stat -c %s $out) bytes, sha256 $(sha256sum $out | cut -d' ' -f1), $(du -B1 $out | cut -f1) allocated, $(( $(date +%s) - t0 )) s ($(date '+%F %T'))" > $PR/synth-$s.sha256
    say "  $(cat $PR/synth-$s.sha256)"
    rules disk --path $WS/models --need-gb 0 --floor $FLOOR | tee -a $LOG || { fail "free disk under $FLOOR GB after $s - stopping"; return 1; }
  done
  write_cmds run
}
step_pack() {
  local s g pk rc
  for s in $SHAPES; do
    g=$MOD/$s-${LAYERS}l.gguf; pk=$MOD/pack0217-$s-${LAYERS}l
    [ -f $g ] || { fail "pack $s: no $g (run synth first)"; continue; }
    if [ -s $pk/native_experts.txt ] && [ -s $pk/index.txt ] && [ -s $pk/tokenizer/vocab.json ]; then say "pack $s: $pk already there"
    else
      rm -rf $pk; mkdir -p $pk
      say "pack $s -> $pk"
      eval "$(pack_cmd $s)" > $PR/pack-$s.log 2>&1; rc=$?
      if [ $rc != 0 ] || [ ! -s $pk/native_experts.txt ] || [ ! -s $pk/index.txt ] || [ ! -s $pk/tokenizer/vocab.json ]; then
        fail "pack $s: rc $rc ($(tail -2 $PR/pack-$s.log | tr '\n' ' ' | cut -c1-200))"; continue
      fi
      say "  rc 0: $(grep -E '^index.txt:|compat-bf16:|conversions.json:' $PR/pack-$s.log | tr '\n' ' ' | cut -c1-240)"
    fi
    # every conversion exact (--exact-bf16), information
    nice -n 19 $P -I -B -c "import json, sys; c = json.load(open(sys.argv[1])); t = c.get('tensors', c if isinstance(c, list) else []); \
print('  conversions: %d, inexact: %d' % (len(t), sum(1 for x in t if isinstance(x, dict) and not x.get('exact', True))))" $pk/conversions.json 2>&1 | tee -a $LOG
    if ls $pk/expert-profile-*.bin > /dev/null 2>&1; then say "  profile: $(ls $pk/expert-profile-*.bin)"
    else eval "$(profile_cmd $s)" 2>&1 | tee -a $LOG; [ ${PIPESTATUS[0]} = 0 ] || fail "profile $s"; fi
    diff -rq $pk/tokenizer $R20TOK > /dev/null 2>&1 && say "  tokenizer = P028x's (bringup/out/r20a/pack/tokenizer)" \
      || say "  (info) the tokenizer folder differs from bringup/out/r20a/pack/tokenizer: $(diff -rq $pk/tokenizer $R20TOK 2>&1 | head -2 | tr '\n' ' ' | cut -c1-160)"
  done
}
step_build() {   # the SEVEN builds, strictly one after another (build-shapes0217.sh also waits while any other build runs)
  local s rc r
  for s in flash_next $SHAPES; do
    r=$RES/geo-$s.txt
    if grep -q "build rc 0" $r 2> /dev/null && grep -q "$(head_now)" $r && { [ $s = flash_next ] || [ -x $WS/engine-r26p0217-$s/strata ]; }; then
      say "build geo $s: done at HEAD ($r)"; continue; fi
    say "build geo $s ($([ $s = flash_next ] && echo 'the reference row' || echo 'the full shape'))"
    $BUILD geo $s 8>&- 9>&- < /dev/null >> $LOG 2>&1; rc=$?
    [ $rc = 0 ] && say "  rc 0: $(grep '^INFO' $r 2> /dev/null || cut -c1-12 $WS/engine-r26p0217-$s/SHA256)" || fail "build geo $s rc $rc ($r)"
  done
  for s in $SHAPES; do
    [ -f $GEO/${s}_${LAYERS}l.hpp ] || { fail "build $s-${LAYERS}l: no header (run headers first)"; continue; }
    r=$RES/geofile-$s-${LAYERS}l.txt
    if [ -x $WS/engine-r26p0217-$s-${LAYERS}l/strata ] && grep -q "build rc 0" $r 2> /dev/null && grep -q "$(head_now)" $r; then
      say "build geofile $s-${LAYERS}l: done at HEAD ($r)"; continue; fi
    say "build geofile $s-${LAYERS}l"
    $BUILD geofile $s-${LAYERS}l $GEO/${s}_${LAYERS}l.hpp 8>&- 9>&- < /dev/null >> $LOG 2>&1; rc=$?
    [ $rc = 0 ] && say "  rc 0: $(cut -c1-12 $WS/engine-r26p0217-$s-${LAYERS}l/SHA256)" || fail "build geofile $s-${LAYERS}l rc $rc ($r)"
  done
}
step_stock() {   # (the q2n confirmation) the THREE stock v0.2.17 builds, one after another (the build script also waits)
  local s rc r
  for s in $SHAPES; do
    r=$RES/stock-$s.txt
    if head -1 $r 2> /dev/null | grep -q "build rc 0" && head -1 $r | grep -q "$(stock_head)" && [ -x $SW/build-$s/prefill_fused_iq_test ]; then
      say "build stock $s: done at $STOCK_TAG ($r)"; continue; fi
    say "build stock $s (stock $STOCK_TAG, prefill_fused_iq_test only)"
    $STOCKB $s 8>&- 9>&- < /dev/null >> $LOG 2>&1; rc=$?
    [ $rc = 0 ] && say "  rc 0: $SW/build-$s/prefill_fused_iq_test" || fail "build stock $s rc $rc ($r)"
  done
}
pgt() {   # pgt LABEL BUILD FILE [MTP]: patch_guard_test, no GPU visible
  local out=$PR/pgt-$1.txt rc
  [ -x $2/patch_guard_test ] || { fail "pgt $1: no $2/patch_guard_test"; return 1; }
  env CUDA_VISIBLE_DEVICES= timeout 120 nice -n 19 $2/patch_guard_test "${@:3}" 8>&- 9>&- < /dev/null > $out 2>&1; rc=$?
  if [ $rc = 0 ] && grep -q '^patch_guard_test: 0 failures' $out; then say "patch_guard_test $1: PASS ($(grep '^real header' $out))"
  else fail "patch_guard_test $1: rc $rc ($(grep -E 'FAIL|failures' $out | head -3 | tr '\n' ' ' | cut -c1-200))"; fi
  grep -E '^strata patch guard' $out | sed 's/^/    /' | cut -c1-260 | tee -a $LOG > /dev/null
}
step_guard() {
  local s
  for s in $SHAPES; do
    pgt $s-${LAYERS}l $W/build-$s-${LAYERS}l $MOD/$s-${LAYERS}l.gguf
    pgt $s-full $W/build-$s $MOD/$s-${LAYERS}l.gguf
  done
  pgt flash_next $W/build-flash_next $ISTA1 $MTPRT
}
step_lists() {
  local b
  for b in flash_next $SHAPES; do
    rules ctestlist $W/build-$b --out $PR/names-$b.txt 2>&1 | tee -a $LOG
    [ ${PIPESTATUS[0]} = 0 ] || fail "ctestlist build-$b"
  done
  for b in $SHAPES; do   # (the q2n confirmation) the stock build must register the q2n entry
    rules ctestlist $SW/build-$b --out $PR/names-stock-$b.txt --require prefill_fused_iq_test_q2n 2>&1 | tee -a $LOG
    [ ${PIPESTATUS[0]} = 0 ] || fail "ctestlist stock build-$b (no prefill_fused_iq_test_q2n entry)"
  done
}
step_record() {
  local s l
  { l=$(head -1 $RES/geo-flash_next.txt 2> /dev/null); echo "flash_next=$(echo "$l" | grep -oE 'build rc [0-9]+' || echo 'not built')"
    for s in $SHAPES; do
      echo "$s=full shape $(head -1 $RES/geo-$s.txt 2> /dev/null | grep -oE 'build rc [0-9]+' || echo 'not built'), 4-layer $(head -1 $RES/geofile-$s-${LAYERS}l.txt 2> /dev/null | grep -oE 'build rc [0-9]+' || echo 'not built'), stock $(head -1 $RES/stock-$s.txt 2> /dev/null | grep -oE 'build rc [0-9]+' || echo 'not built')"
    done; } > $PR/builds.txt
  cat $PR/builds.txt | tee -a $LOG
  for l in $RES/geo-flash_next.txt $RES/geo-q4_mid.txt $RES/geo-q4_big.txt $RES/geo-q4_deep.txt $RES/geofile-q4_mid-${LAYERS}l.txt \
           $RES/geofile-q4_big-${LAYERS}l.txt $RES/geofile-q4_deep-${LAYERS}l.txt; do
    head -1 $l 2> /dev/null | grep -q "build rc 0" && head -1 $l | grep -q "$(head_now)" || fail "$l: not a clean build at HEAD $(head_now | cut -c1-12)"
  done
  for s in flash_next $SHAPES; do [ -s $PR/names-$s.txt ] || fail "no ctest list for build-$s (run lists)"; done
  for s in $SHAPES; do
    l=$RES/stock-$s.txt
    head -1 $l 2> /dev/null | grep -q "build rc 0" && head -1 $l | grep -q "$(stock_head)" || fail "$l: not a clean stock build at $STOCK_TAG"
    grep -qx prefill_fused_iq_test_q2n $PR/names-stock-$s.txt 2> /dev/null || fail "no q2n entry in the stock build-$s (run lists)"
    [ "$(tail -1 $PR/q2n-entry-$s.txt 2> /dev/null)" = "SAME entry (args and environment)" ] || fail "the stock build-$s's q2n entry is not the port's ($PR/q2n-entry-$s.txt)"
  done
  for s in $SHAPES; do
    [ -s $PR/pgt-$s-${LAYERS}l.txt ] || { fail "no patch_guard_test record for $s-${LAYERS}l (run guard)"; continue; }
    if grep -q '^patch_guard_test: 0 failures' $PR/pgt-$s-${LAYERS}l.txt; then continue; fi
    # with SG_RECIPE=ud-q4k the real-header check fails by design (PREFILL_V2's guard: no IQ3_XXS / IQ4_NL experts): information there
    if [ $RECIPE = ud-q4k ]; then say "  (info) patch_guard_test $s-${LAYERS}l: $(grep '^real header' $PR/pgt-$s-${LAYERS}l.txt) - expected with ud-q4k"
    else fail "patch_guard_test $s-${LAYERS}l did not pass (run guard)"; fi
  done
  rules record --out $PR/READY.json 2>&1 | tee -a $LOG
  [ ${PIPESTATUS[0]} = 0 ] || { fail "record"; rm -f $PR/READY.json; return 1; }
  [ $FAILED = 0 ] || { say "READY.json removed: a step above failed"; rm -f $PR/READY.json; return 1; }
  write_cmds run
  say "READY: $PR/READY.json (the gap's preflight verifies it)"
}

say "shape_prep0217.sh $STEPS (recipe $RECIPE, $LAYERS layers; tree $(head_now | cut -c1-12))"
[ $DRY = 1 ] || pre || exit 1
for s in $STEPS; do
  step_$s || true
done
say "shape_prep0217.sh $STEPS: $([ $FAILED = 0 ] && echo OK || echo 'FAILED (see above)')"
exit $FAILED
