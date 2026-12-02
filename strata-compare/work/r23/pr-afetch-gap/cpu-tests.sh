#!/bin/bash
# cpu-tests.sh MODE - upstream's tests that need no GPU, on the PR branch (worktree strata-pr-afetch), the way the v0.2.13 switch
# gap's C1 ran them before its gap (work/r23/switch-gap/gap-switch0213.sh, "C1's CPU parts"). Run it ONLY under
# work/r23/nogap-run.sh (nice 19; frozen while a gap is open). 8080 keeps serving; nothing here can reach a GPU or a model.
#   serve   the server's Python suite (python -m unittest discover -v -s serve -t TREE -p 'test_*.py', node first on PATH,
#           TMPDIR in the output folder) and node --check serve/web/app.js -> results/r23/pr-afetch/cpu/{servetests.txt,
#           node-check.txt}; judged by pr_rules.py servetests / nodecheck (switch_rules.py's rules: only test_hip_ordinal known)
#   ctest   the registered ctest entries of build-tests whose program carries no CUDA runtime (pr_rules.py ctestsplit), with
#           CUDA_VISIBLE_DEVICES empty -> results/r23/pr-afetch/cpu/ctest/{names.txt,ctest.log,junit.xml,counts.json}
set -u
WS=/home/USER/ai-speed-testing/strata-compare; PD=$WS/work/r23/pr-afetch-gap; TREE=$WS/strata-pr-afetch; BT=$TREE/build-tests
O=$WS/results/r23/pr-afetch/cpu; P=$WS/.venv/bin/python; NODE_DIR=/home/USER/.unsloth/node/bin
G=$O/gates.txt; mkdir -p $O $O/tmp $O/ctest
pr() { nice -n 19 $P -I -B $PD/pr_rules.py "$@" 8>&- 9>&- < /dev/null; }
case ${1:-} in
  serve)
    echo "$(date '+%F %T') serve: the server suite of $TREE at $(git -C $TREE rev-parse HEAD)" >> $O/log.txt
    ( cd $O && TMPDIR=$O/tmp PYTHONDONTWRITEBYTECODE=1 PATH=$NODE_DIR:$PATH timeout 2400 nice -n 19 $P -B -m unittest discover -v \
        -s $TREE/serve -t $TREE -p 'test_*.py' > $O/servetests.txt 2>&1 < /dev/null 8>&- 9>&- )
    echo "unittest rc $?" >> $O/log.txt
    { $NODE_DIR/node --check $TREE/serve/web/app.js 8>&- 9>&- < /dev/null; echo "rc $?"; } > $O/node-check.txt 2>&1
    pr servetests $O/servetests.txt --gate servetests --gates $G | tee -a $O/log.txt
    pr nodecheck $O/servetests.txt $O/node-check.txt --gate node --gates $G | tee -a $O/log.txt;;
  ctest)
    D=$O/ctest
    echo "$(date '+%F %T') ctest: the CPU entries of $BT at $(git -C $TREE rev-parse HEAD)" >> $O/log.txt
    pr ctestsplit $BT --out-cpu $D/names.txt --out-gpu $D/gpu-names.txt --json-out $D/entries.json --gate ctestsplit --gates $G | tee -a $O/log.txt
    re=$(paste -sd'|' $D/names.txt)
    env CUDA_VISIBLE_DEVICES= timeout --kill-after=30 3600 nice -n 19 ctest --test-dir $BT -R "^($re)\$" --timeout 600 --no-tests=error \
      --output-junit $D/junit.xml 8>&- 9>&- < /dev/null > $D/ctest.log 2>&1
    echo "ctest rc $?" >> $O/log.txt
    pr parity $D --names $D/names.txt --label cpu --gate cpu_tests --gates $G | tee -a $O/log.txt;;
  *) sed -n 2,10p "$0"; exit 2;;
esac
