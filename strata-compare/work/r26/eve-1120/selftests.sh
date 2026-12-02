set -u
/home/USER/ai-speed-testing/strata-compare/.venv/bin/python -I -B -c "
import importlib.util,datetime as dt
spec=importlib.util.spec_from_file_location('r2b','/home/USER/ai-speed-testing/strata-compare/work/r25/gate-0216s2b/gate0216s2b_rules.py'); m=importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
ok,line=m.window_ok(60); print('2B window_ok(60) now:',ok,line[:200])
ok,line=m.window_ok(400); print('2B window_ok(400) now:',ok,line[:160])
"
/home/USER/ai-speed-testing/strata-compare/.venv/bin/python -I -B /home/USER/ai-speed-testing/strata-compare/work/r25/gate-0216s2b/gate0216s2b_rules.py selftest /home/USER/ai-speed-testing/strata-compare/work/r26/eve-1120/st-2b > /home/USER/ai-speed-testing/strata-compare/work/r26/eve-1120/st-2b.log 2>&1; tail -1 /home/USER/ai-speed-testing/strata-compare/work/r26/eve-1120/st-2b.log
/home/USER/ai-speed-testing/strata-compare/.venv/bin/python -I -B /home/USER/ai-speed-testing/strata-compare/work/r26/gate-0217s2d-v6stage/gate0217s2d_rules.py selftest /home/USER/ai-speed-testing/strata-compare/work/r26/eve-1120/st-2d > /home/USER/ai-speed-testing/strata-compare/work/r26/eve-1120/st-2d.log 2>&1; tail -1 /home/USER/ai-speed-testing/strata-compare/work/r26/eve-1120/st-2d.log
/home/USER/ai-speed-testing/strata-compare/.venv/bin/python -I -B /home/USER/ai-speed-testing/strata-compare/work/r26/gate-0217s2c-rulestage/gate0217s2c_rules.py selftest /home/USER/ai-speed-testing/strata-compare/work/r26/eve-1120/st-2c > /home/USER/ai-speed-testing/strata-compare/work/r26/eve-1120/st-2c.log 2>&1; tail -1 /home/USER/ai-speed-testing/strata-compare/work/r26/eve-1120/st-2c.log
/home/USER/ai-speed-testing/strata-compare/.venv/bin/python -I -B /home/USER/ai-speed-testing/strata-compare/work/r26/gate-nll/gatenll_rules.py selftest /home/USER/ai-speed-testing/strata-compare/work/r26/eve-1120/st-nll > /home/USER/ai-speed-testing/strata-compare/work/r26/eve-1120/st-nll.log 2>&1; tail -1 /home/USER/ai-speed-testing/strata-compare/work/r26/eve-1120/st-nll.log
