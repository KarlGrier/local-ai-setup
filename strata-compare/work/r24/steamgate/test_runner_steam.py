"""test_runner_steam.py SANDBOX - Claude 2026-11-13: research-runner.py's restart_strata with the "Close Steam first" gate.

The REAL file is imported (nothing of it runs at import: its loop is under __main__). Every outside effect is patched
before restart_strata is called: subprocess.run passes through ONLY the steam-guard call (to the real
bringup/lib/steam-guard.sh, whose pgrep is the fake one on PATH that test_steamgate.sh set up: SANDBOX/steam-procs says
whether "Steam" runs); every other command (run-strata.sh stop, pgrep -f, strata-ensure.sh) is recorded and NOT run; the
control file is a sandbox file; the proxy's wait-idle is a stub; log() is captured. Nothing is stopped or started, and
the runner's run/research-control.json and logs are not touched. Run with the LDR venv: python -I -B.
"""
import importlib.util
import json
import subprocess
import sys
from pathlib import Path

SB = Path(sys.argv[1])
PROCS = SB / "steam-procs"
RR = "/home/USER/ai/deep-research/tools/research-runner.py"
REFUSAL = ("Close Steam first: Steam is running. Quit it (Steam > Exit; it stays in the tray when its window closes), "
           "then try again. No model is started while Steam runs.")

spec = importlib.util.spec_from_file_location("research_runner_under_test", RR)
rr = importlib.util.module_from_spec(spec)
spec.loader.exec_module(rr)

real_run = subprocess.run
calls: list[str] = []
logs: list[str] = []
on_wait = []          # things to do while the proxy's wait-idle "waits"


def fake_run(args, *a, **kw):
    if list(args[:2]) == ["/bin/bash", str(rr.STEAM_GUARD)]:
        calls.append("guard")
        return real_run(args, *a, **kw)
    calls.append(" ".join(map(str, args)))
    return subprocess.CompletedProcess(args, 1 if args[0] == "pgrep" else 0, "", "")


class Idle:
    def json(self):
        return {"idle": True}


def fake_get(*a, **kw):
    for f in on_wait:
        f()
    return Idle()


rr.subprocess.run = fake_run
rr.requests.get = fake_get
rr.log = logs.append
rr.avail_gb = lambda: 30.0
CTL = SB / "research-control.json"
rr.rc.CONTROL_FILE = CTL

passed = failed = 0


def ok(name, cond):
    global passed, failed
    if cond:
        passed += 1
        print(f"ok   {name}")
    else:
        failed += 1
        print(f"FAIL {name}  calls={calls} logs={logs}")


def reset():
    calls.clear(); logs.clear(); on_wait.clear()
    CTL.unlink(missing_ok=True)


# R1 Steam running: not restarted, nothing stopped, the control file not written, the refusal logged
reset(); PROCS.write_text("steam\n")
r = rr.restart_strata("test: freeing memory")
ok("R1 Steam running: restart_strata False, only the guard ran, no hold written, logged",
   r is False and calls == ["guard"] and not CTL.exists() and any(f"not restarting - {REFUSAL}" in m for m in logs))

# R2 Steam not running: unchanged - hold, wait, stop, the old server gone, strata-ensure "Deep research"
reset(); PROCS.unlink(missing_ok=True)
r = rr.restart_strata("test: freeing memory")
ok("R2 Steam not running: unchanged - True, stop + pgrep + ensure (recorded, not run), the hold written",
   r is True and calls[:2] == ["guard", "guard"] and calls[2].endswith("/run-strata.sh stop")
   and calls[3].startswith("pgrep -f") and calls[4].endswith("/strata-ensure.sh Deep research")
   and json.loads(CTL.read_text()).get("pause") is True)

# R3 Steam opened during the wait for the call in progress: not restarted (nothing stopped)
reset(); on_wait.append(lambda: PROCS.write_text("steamwebhelper\n"))
r = rr.restart_strata("test: freeing memory")
ok("R3 Steam opened during the wait: False, nothing stopped (the next tick rewrites the control)",
   r is False and calls == ["guard", "guard"] and not any("run-strata" in c for c in calls))

# R4 the guard file missing or failing: goes on (fail-open, as strata-ensure's other gates)
reset(); PROCS.write_text("steam\n"); keep = rr.STEAM_GUARD; rr.STEAM_GUARD = SB / "no-such-guard.sh"
ok("R4 the guard file missing: steam_refusal() is '' (goes on)", rr.steam_refusal() == "")
rr.STEAM_GUARD = keep; PROCS.unlink(missing_ok=True)

print(f"passed {passed}, failed {failed}")
sys.exit(1 if failed else 0)
