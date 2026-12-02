/home/USER/ai-speed-testing/strata-compare/.venv/bin/python -I -B -c "
import importlib.util
spec=importlib.util.spec_from_file_location('r2b','/home/USER/ai-speed-testing/strata-compare/work/r25/gate-0216s2b/gate0216s2b_rules.py'); m=importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
print('60:', m.window_ok(60)[0], '| 900:', m.window_ok(900)[0])"
/home/USER/ai-speed-testing/strata-compare/.venv/bin/python -I -B /home/USER/ai-speed-testing/strata-compare/work/r25/gate-0216s2b/gate0216s2b_rules.py selftest /home/USER/ai-speed-testing/strata-compare/work/r26/eve-1120/st-2b-night > /home/USER/ai-speed-testing/strata-compare/work/r26/eve-1120/st-2b-night.log 2>&1; tail -1 /home/USER/ai-speed-testing/strata-compare/work/r26/eve-1120/st-2b-night.log
