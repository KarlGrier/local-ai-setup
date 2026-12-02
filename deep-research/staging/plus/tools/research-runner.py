#!/usr/bin/env python3
"""research-runner.py - runs the deep-research jobs that Jan (tools/research-mcp.py) queues (2026-10-17).

Runs as the systemd user service deep-research-runner.service. One job at a time, in the order they were asked;
everything is on disk (jobs/<id>/job.json), so jobs survive a restart of the runner, LDR or the PC.

  start      Strata on demand (strata-compare's strata-ensure.sh: "Starting Strata..."), LDR + strata-proxy + LDR's
             SearXNG (run-ldr.sh start), the job's settings for the deep patch (run/next-research.json: research
             time, files, seed), then LDR's /api/start_research. Not while a test holds strata-compare's measurement
             lock, and not during the night pause (a queued job waits).
  run        pause / resume / cancel / yield / night pause go to the proxy gate through run/research-control.json:
             the gate holds the research between model calls and stops the research clock (run/research-clock.json).
  finish     the deep report (results/deep-runs/research-<rid>/report.md) is copied to reports/<date>-<slug>.md with
             a header, plus an .html copy; a desktop notification. Failures notify too.
  interrupt  if LDR is gone while a job runs (the PC was off, LDR restarted), the job continues as a new run seeded
             from the earlier runs' evidence and notes, with the research time that is left.
  memory     MemAvailable below 12 GB stops the research (the standing floor since 2026-10-19 evening; 16 / 20 before) and reports the lowest value.
  paid run   (10-29, item 7) run/paid-run.json {"kind": "research", "run": <job id>} while a job's research is in LDR, so
             the paid-search budget counts LDR's searches as that research (tools/ldr_runfiles.py); removed at the end.
  stamps     LDR is restarted when a run/ldr.* stamp does not fit the job - since 10-29 also run/ldr.modelprofile
             (LDR_MODEL_PROFILE, default flash-next; the profile's name and file hash).
  plus       (2026-11-11, staged) a deep research+ job (mode "plus", from Jan's research_plus) runs as a deep job, and
             while its research runs, run/plus-run.json (job id, model, caps; tools/plus_budget.py) tells strata-proxy
             to send the sites plus/plus.json names (the lead, the report) to the Anthropic API; removed at the end.
             Not available (no key, month cap reached, the proxy without the Claude route): the job runs local only
             and its report says so. Every report (quick, deep, deep research+) gets a cost line.

Settings: research.conf (read every few seconds). Log: logs/research-runner.log.
"""
from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import sys
import time
import traceback
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
if "/home/USER/ai/deep-research/tools" not in sys.path:      # a staged copy still finds research_common & co.
    sys.path.insert(1, "/home/USER/ai/deep-research/tools")
import research_common as rc  # noqa: E402
import ldr_runfiles as rf  # noqa: E402  (10-29: run/ldr.modelprofile and run/paid-run.json)
import plus_budget as pb  # noqa: E402  (11-11: deep research+ - run/plus-run.json, the ledger, the cost line)

import requests  # noqa: E402  (LDR's venv)

WS = rc.WS
LDR = "http://127.0.0.1:5000"
STRATA = "http://127.0.0.1:8080"
CREDS = WS / "run" / "ldr-credentials"
LOG = WS / "logs" / "research-runner.log"
ENSURE = rc.SC / "configs" / "usability" / "bin" / "strata-ensure.sh"
MODE_FILE = WS / "run" / "proxy-mode.json"
RUN_DIR = WS / "run"               # the ldr.* stamps run-ldr.sh writes, and run/paid-run.json
# 10-29: the model profile LDR must run with for Jan's jobs (run-ldr.sh gets the same LDR_MODEL_PROFILE from this
# process's environment); a different run/ldr.modelprofile restarts LDR like the other stamps (ldr_restart_reasons)
WANT_MODEL_PROFILE = os.environ.get("LDR_MODEL_PROFILE") or rf.DEFAULT_PROFILE


def _model_profile():
    """10-29 (C3b): the model profile run-ldr.sh starts LDR with (profiles/<LDR_MODEL_PROFILE or flash-next>.env),
    read by the deep package's loader (deep/modelprofile.py, loaded from its file: stdlib only). A missing or bad file
    leaves today's values (its defaults) and says so on stderr."""
    import importlib.util
    name = "deep_modelprofile"
    mp = sys.modules.get(name)
    if mp is None:
        spec = importlib.util.spec_from_file_location(
            name, WS / ".venv/lib/python3.12/site-packages/local_deep_research/deep/modelprofile.py")
        mp = importlib.util.module_from_spec(spec)
        sys.modules[name] = mp
        spec.loader.exec_module(mp)
    res = mp.resolve(profile=str(mp.profile_file(os.environ.get("LDR_MODEL_PROFILE"))))
    mp.warn(res)
    return res.values


_MP = _model_profile()
# the deep profile (README "Thinking effort"). 2026-10-20, the user after the phase 3 replays: medium for the agent,
# extraction and report writing; the citation check stays xhigh (agent and extraction through the proxy mode file,
# report and citation check through LDR's environment at start - run_ldr, checked against run/ldr.efforts).
# 10-29: from the model profile's LDR_JOB_*_EFFORT (flash-next: medium, medium, medium, xhigh)
DEEP_EFFORTS = {"agent_effort": _MP["job_agent_effort"], "extract_effort": _MP["job_extract_effort"]}
DEEP_LDR_EFFORTS = {"LDR_DEEP_REPORT_EFFORT": _MP["job_report_effort"], "LDR_DEEP_VERIFY_EFFORT": _MP["job_verify_effort"]}
# what run-ldr.sh writes to run/ldr.efforts for those ("default" for an empty one, as run-ldr.sh writes it)
DEEP_LDR_EFFORTS_FILE = (f"report={DEEP_LDR_EFFORTS['LDR_DEEP_REPORT_EFFORT'] or 'default'} "
                         f"verify={DEEP_LDR_EFFORTS['LDR_DEEP_VERIFY_EFFORT'] or 'default'}")
# Quick jobs (mode "quick", 2026-10-18): plain LDR's quick summary (the baseline profile, Strata's default effort) - the
# setup that answered the hard checkable set 10/10 in 1-2 min each. Stopped if it runs longer than this (the model
# profile's LDR_QUICK_CAP_S, 15 min for flash-next).
QUICK_CAP_S = _MP["quick_cap_s"]
# the search fallback after SearXNG (patch 0005: Exa, then Tavily) is on when either key file exists; only their
# existence is checked here
FALLBACK_KEYS = [Path.home() / ".config" / "deep-research" / n for n in ("exa.key", "tavily.key")]


def fallback_keys() -> bool:
    return any(k.is_file() for k in FALLBACK_KEYS)


PROXY_STATUS = "http://127.0.0.1:8090/_research/status"


def proxy_plus_status() -> tuple[bool, str]:
    """2026-11-11: whether the running strata-proxy has a usable Claude route (deep research+)."""
    try:
        st = requests.get(PROXY_STATUS, timeout=5, proxies={"http": None, "https": None}).json().get("plus")
    except (requests.RequestException, ValueError, AttributeError):
        return False, "the research proxy does not answer"
    if not st:
        return False, "the research proxy runs without the deep research+ route (it needs a restart)"
    if st.get("config_error"):
        return False, "the deep research+ settings cannot be read"
    if not st.get("sdk"):
        return False, "the research proxy has no usable Anthropic SDK"
    return True, ""


def plus_state_path() -> Path:
    try:
        return Path(pb.load_config()["run_state_file"])
    except pb.ConfigError:
        return Path(pb.DEFAULTS["run_state_file"])


MEM_FLOOR_GB = 12.0                # the user, 2026-10-19 evening (16 that morning, 20 before)
# Strata's chat cache (C*18t: 12 GiB) fills up during every report stage and can only be emptied by a restart; with
# it full, MemAvailable sits at ~20-21 GB. Below this the runner restarts Strata (same config) between model calls,
# when nobody else is using it, instead of letting the research run into the floor (16 GB since 2026-10-19; was 20).
MEM_RELIEF_GB = 20.0             # the user, 10-19 evening: 20 until proposal A is in (phase 4); 18 earlier on 10-19 (o08 dipped to 16.7 after an 18 trigger), 22 before
MEM_RELIEF_DS_GB = 13.0          # the user, 10-24: when DeepSeek is the model on 8080 (its RAM store keeps MemAvailable at ~14-17 GB by design); Qwen keeps 20
RELIEF_COOLDOWN_S = 600
_relief = [0.0, MEM_RELIEF_GB]   # (when asked, the trigger for the model on 8080)


def relief_gb() -> float:
    """the relief-restart trigger for the model 8080 serves: 13 GB for DeepSeek, 20 for Qwen (asked at most once a minute;
    the last answer while Strata does not answer)"""
    if time.time() - _relief[0] > 60:
        _relief[0] = time.time()
        try:
            ids = [m.get("id", "") for m in requests.get(f"{STRATA}/v1/models", timeout=3).json().get("data", [])]
            _relief[1] = MEM_RELIEF_DS_GB if any("deepseek" in i.lower() for i in ids) else MEM_RELIEF_GB
        except Exception:
            pass
    return _relief[1]
TICK_S = 3.0


def log(msg: str) -> None:
    LOG.parent.mkdir(parents=True, exist_ok=True)
    with open(LOG, "a") as f:
        f.write(f"{datetime.now().strftime('%Y-%m-%dT%H:%M:%S')} {msg}\n")


def notify(title: str, body: str, urgency: str = "normal") -> None:
    try:
        subprocess.run(["notify-send", "-a", "Deep research", "-i", "system-search", "-u", urgency, title, body],
                       capture_output=True, timeout=10)
    except (OSError, subprocess.SubprocessError):
        pass


def avail_gb() -> float:
    for line in open("/proc/meminfo"):
        if line.startswith("MemAvailable"):
            return int(line.split()[1]) / 1048576
    return 0.0


def clean_env() -> dict:
    """No proxy variables (Jan's offline proxy must not reach LDR, SearXNG or Strata)."""
    return {k: v for k, v in os.environ.items() if not k.lower().endswith("_proxy")}


# -- LDR ------------------------------------------------------------------------------------------------------------
class LDRClient:
    def __init__(self):
        self.s = None
        self.csrf = None

    def login(self) -> None:
        d = json.loads(CREDS.read_text())
        s = requests.Session()
        s.trust_env = False
        tok = s.get(f"{LDR}/auth/csrf-token", timeout=10).json()["csrf_token"]
        r = s.post(f"{LDR}/auth/login", data={"username": d["username"], "password": d["password"], "csrf_token": tok},
                   timeout=120, allow_redirects=False)
        if r.status_code != 302:
            raise RuntimeError(f"LDR login failed: HTTP {r.status_code}")
        self.csrf = s.get(f"{LDR}/auth/csrf-token", timeout=10).json()["csrf_token"]
        self.s = s

    def api(self, method: str, path: str, **kw):
        for attempt in range(2):
            if self.s is None:
                self.login()
            try:
                r = self.s.request(method, f"{LDR}{path}", headers={"X-CSRFToken": self.csrf},
                                   timeout=kw.pop("timeout", 60), **kw)
            except requests.RequestException:
                self.s = None
                if attempt:
                    raise
                continue
            if r.status_code in (401, 403) and attempt == 0:
                self.s = None
                continue
            return r
        raise RuntimeError("unreachable")


def ldr_pid() -> int | None:
    try:
        pid = int((WS / "run" / "ldr.pid").read_text().strip())
        os.kill(pid, 0)
        return pid
    except (OSError, ValueError):
        return None


# 2026-11-04 (staged: staging/ldr-study/MEMORY.md): ldr-web keeps the memory of its biggest transient peak (0.3 GB fresh,
# 1.0-2.6 GB after one deep research, 4.2-4.7 GB on a long-lived LDR), which shrinks Strata's room before a relief
# restart. The bench gives every question a fresh LDR since 11-01; a Jan job gets one too when the running LDR is above
# this RSS (a fresh, idle LDR is ~0.3 GB). LDR_FRESH_RSS_GB=0 turns it off.
FRESH_RSS_GB = float(os.environ.get("LDR_FRESH_RSS_GB", "1.0") or 0)


def ldr_rss_gb(pid: int | None = None) -> float | None:
    """ldr-web's resident memory (VmRSS) in GB, read from /proc; None when it is not running."""
    pid = pid if pid is not None else ldr_pid()
    if not pid:
        return None
    try:
        for line in Path(f"/proc/{pid}/status").read_text().splitlines():
            if line.startswith("VmRSS:"):
                return int(line.split()[1]) / 1024 / 1024
    except (OSError, ValueError, IndexError):
        return None
    return None


def ldr_memory_reasons(limit_gb: float = FRESH_RSS_GB, pid: int | None = None) -> list[str]:
    """['LDR holds X GB (fresh LDR above Y GB)'] when the running LDR should be restarted before a job, else []."""
    if not limit_gb or limit_gb <= 0:
        return []
    rss = ldr_rss_gb(pid)
    if rss is None or rss < limit_gb:
        return []
    return [f"LDR holds {rss:.1f} GB (a fresh LDR for every job above {limit_gb:g} GB)"]


def ldr_up() -> bool:
    try:
        return requests.get(f"{LDR}/auth/login", timeout=5).status_code == 200
    except requests.RequestException:
        return False


def strata_idle_for_us() -> tuple[bool, str]:
    """Strata may be restarted: no other client used it within the yield window (the gate's view)."""
    c = rc.read_clock()
    last = float(c.get("last_foreign") or 0)
    window = max(5.0, float(rc.settings()["yield_minutes"])) * 60
    if last and time.time() - last < window:
        return False, f"another client used Strata {(time.time() - last) / 60:.0f} min ago"
    return True, ""


def restart_strata(reason: str) -> bool:
    """Free Strata's chat cache: hold research at the gate, wait for the call in progress, stop Strata, start it again
    (strata-ensure.sh), release. Same config (C*18t); takes ~15 s plus the wait."""
    ctl = json.loads(rc.CONTROL_FILE.read_text()) if rc.CONTROL_FILE.exists() else {}
    ctl.update(pause=True, reason=reason)
    rc.CONTROL_FILE.write_text(json.dumps(ctl))
    try:
        r = requests.get("http://127.0.0.1:8090/_research/wait-idle?timeout=900", timeout=960,
                         proxies={"http": None, "https": None})
        if not r.json().get("idle"):
            log(f"restart_strata: a research call is still running after 15 min; not restarting")
            return False
    except (requests.RequestException, ValueError):
        pass                                       # no proxy: nothing of ours can be running
    stop = subprocess.run([str(rc.SC / "run-strata.sh"), "stop"], cwd=rc.SC, env={**clean_env(), "STRATA_PORT": "8080"},
                          capture_output=True, text=True, timeout=180)
    for _ in range(60):                            # the old server must be gone, or strata-ensure.sh says "busy"
        if subprocess.run(["pgrep", "-f", r"(^|/)llama-server( |$)|strata --serve"], capture_output=True).returncode:
            break
        time.sleep(1)
    start = subprocess.run([str(ENSURE), "Deep research"], env=clean_env(), capture_output=True, text=True, timeout=600)
    log(f"restart_strata ({reason}): stop rc {stop.returncode}, start rc {start.returncode}, "
        f"MemAvailable now {avail_gb():.1f} GB")
    return start.returncode == 0


# 2026-11-04 (Karl): LDR_DEEP_FIX for Jan's deep jobs, and the run/ldr.items name run-ldr.sh gives it ("fix:<list>")
# 2026-11-09 (Karl, after Phase 5: "make the final setup the daily deep-research mode"): Jan's deep jobs run Phase 5's
# final arm (queue-plan-p5-holdout.json p5final): setup + critic + the code tool + the six fixes + read + claims + steps;
# report medium / citation check xhigh as before. run-ldr.sh stamps it "setup critic code fixes read claims fix:steps".
# 2026-11-10 12:2x (Karl's condition met: "Re-enable it only after LIVE checks pass with no false marks on all three
# (o01, o04, o05)"): the version check is ON again with fixes 1110 + 1110b (checks.py 1b31d1420a80; model config
# keys are not settings). Live checks 11-10 12:05-12:16: o01 10 marks on 4 names (all judged true), o04 0, o05 0
# (results/bench2/fixes/version-fix-1110b). Off again: cp research-runner.py.before-versionon1110b back.
JOB_DEEP_FIX = "all,read,claims,steps"
JOB_DEEP_ITEMS = ["code", "fixes", "read", "claims", "fix:steps"]


def run_ldr(cmd: str, profile: str = "deep") -> tuple[int, str]:
    env = clean_env()
    env["LDR_PROFILE"] = profile
    if fallback_keys():                        # 2026-10-19: Jan's research gets the Exa/Tavily fallback once a key exists
        env["LDR_SEARCH_FALLBACK"] = "1"
    else:
        env.pop("LDR_SEARCH_FALLBACK", None)
    env["LDR_RESEARCH_S2"] = "1"               # Semantic Scholar's own engine for Jan's research (no key; filters off)
    if profile == "baseline":                  # 2026-10-19: quick answers (the only jobs in this profile) stay quick:
        env["LDR_QUICK_LIMITS"] = "1"          # no subtopic agents, at most 12 agent cycles (run-ldr.sh)
    else:
        env.pop("LDR_QUICK_LIMITS", None)
    for k, v in DEEP_LDR_EFFORTS.items():      # 2026-10-20: report medium, citation check xhigh (deep profile only)
        if profile == "deep":
            env[k] = v
        else:
            env.pop(k, None)
    env["LDR_DEEP_VERIFY_MAX_CLAIMS"] = str(int(rc.settings()["verify_max_claims"]))
    # 2026-10-23 (the user, after the phase 4 grading): Jan's deep research runs with the setup profile + the setup check
    # and the critic's "Check these" list; not the two-source verifier (it added nothing in the grading)
    env.pop("LDR_DEEP_VERIFY2", None)
    if profile == "deep":
        env["LDR_DEEP_SETUP_PROFILE"] = str(WS / "user-setup.md")
        env["LDR_DEEP_CRITIC"] = "1"
        # 2026-11-04 (Karl): the subagent step fix (LDR patch 0008, item "steps") for Jan's deep research too, from the
        # same install as the bench's; "steps" alone switches none of the six fixes (checks.fix_on / fixes_on);
        # run-ldr.sh stamps it "fix:steps" in run/ldr.items
        env["LDR_DEEP_FIX"] = JOB_DEEP_FIX
        env["LDR_DEEP_CODE"] = "1"             # 2026-11-09: the read-only code tool, as the final arm
    else:
        env.pop("LDR_DEEP_SETUP_PROFILE", None)
        env.pop("LDR_DEEP_CRITIC", None)
        env.pop("LDR_DEEP_FIX", None)
        env.pop("LDR_DEEP_CODE", None)
    for k in ("LDR_DEEP_TRIED", "LDR_DEEP_NOTYET"):   # 2026-11-09: not in the final arm; a stray value must not leak in
        env.pop(k, None)
    r = subprocess.run([str(WS / "run-ldr.sh"), cmd], cwd=WS, env=env, capture_output=True, text=True,
                       timeout=300)
    return r.returncode, (r.stdout + r.stderr).strip()


def ldr_restart_reasons(want: str, quick: bool, run_dir: Path = RUN_DIR) -> list[str]:
    """Why the running LDR does not fit this job ([] = it fits), from the stamps run-ldr.sh wrote when it started LDR:
    the LDR profile, search fallback, Semantic Scholar, quick limits, report / citation-check efforts, phase 4 items
    (the checks start() made inline before 10-29) and, 10-29, the model profile (run/ldr.modelprofile; none = an LDR
    from before C3 = flash-next). A missing ldr.profile raises, as before."""
    def stamp(name: str, default: str) -> str:
        p = run_dir / name
        return p.read_text().strip() if p.exists() else default

    why = []
    have = (run_dir / "ldr.profile").read_text().strip()
    if have != want:
        why.append(f"profile {have} -> {want}")
    fb_want = "on" if fallback_keys() else "off"
    if stamp("ldr.fallback", "off") != fb_want:
        why.append(f"search fallback {stamp('ldr.fallback', 'off')} -> {fb_want}")
    if stamp("ldr.s2", "off") != "on":
        why.append(f"Semantic Scholar {stamp('ldr.s2', 'off')} -> on")
    ql_want = "on" if quick else "off"
    if stamp("ldr.quicklimits", "off") != ql_want:
        why.append(f"quick limits {stamp('ldr.quicklimits', 'off')} -> {ql_want}")
    if not quick and stamp("ldr.efforts", "") != DEEP_LDR_EFFORTS_FILE:
        why.append(f"efforts {stamp('ldr.efforts', '') or '?'} -> {DEEP_LDR_EFFORTS_FILE}")
    it_f = run_dir / "ldr.items"           # phase 4 items: setup + critic for deep jobs since 10-23 (run_ldr)
    items_have = sorted(it_f.read_text().split()) if it_f.exists() else []
    items_want = sorted(["critic", "setup"] + JOB_DEEP_ITEMS) if want == "deep" else ["off"]   # 11-04: + fix:steps
    if items_have != items_want:
        why.append(f"items {' '.join(items_have) or '?'} -> {' '.join(items_want)}")
    mp = rf.modelprofile_mismatch(WANT_MODEL_PROFILE, run_dir)
    if mp:
        why.append(mp)
    return why


# -- the runner -------------------------------------------------------------------------------------------------------
class Runner:
    def __init__(self):
        self.ldr = LDRClient()
        self.last_activity = time.time()
        self.min_avail = None
        self.last_save = 0.0
        self.last_relief = 0.0
        self.rebase_at = None             # tells the proxy gate to re-base its foreign-request count (after a restart)
        self.ev_offset = {}               # research id -> bytes of its evidence file already scanned (milestones)
        self.paid_err = ""                # the last run/paid-run.json error logged (each one once)
        self.plus_err = ""                # the last run/plus-run.json error logged (each one once)

    # 10-29 (item 7's paid-search budget): whose LDR searches these are
    def paid_run(self, jid: str | None) -> None:
        """run/paid-run.json = {"kind": "research", "run": <job id>} while a Jan job's research is in LDR (written only
        when it changed); with jid None, our own file is removed, and a stale one (its writer died) - a measurement's
        live file is kept. Never raises: an error is logged once."""
        try:
            if jid:
                rf.paid_run_write("research", jid, "research-runner", RUN_DIR, only_if_changed=True)
            else:
                rf.paid_run_clear(RUN_DIR, pid=os.getpid())
            self.paid_err = ""
        except (OSError, ValueError) as e:
            why = e.strerror if isinstance(e, OSError) and e.strerror else e     # no temp file name: one line per error
            msg = f"run/paid-run.json ({'write ' + jid if jid else 'clear'}): {type(e).__name__}: {why}"
            if msg != self.paid_err:
                self.paid_err = msg
                log(msg)

    # 11-11 (deep research+): the proxy's run state follows the job
    def plus_state(self, job: dict | None) -> None:
        """run/plus-run.json while a deep research+ job's research runs (written when missing or another job's /
        another runner's), removed otherwise. Never raises: an error is logged once."""
        try:
            path = plus_state_path()
            want = bool(job and job.get("mode") == "plus" and job.get("plus_model") and not job.get("plus_unavailable")
                        and job.get("state") in ("running", "paused"))
            have = pb.read_run_state(path)
            if want:
                if not have or have.get("job_id") != job["id"] or have.get("writer_pid") != os.getpid():
                    pb.write_run_state(path, job, pb.load_config(), os.getpid())
            elif have is not None or path.exists():
                pb.clear_run_state(path)
            self.plus_err = ""
        except (OSError, ValueError, pb.ConfigError) as e:
            msg = f"run/plus-run.json: {type(e).__name__}"
            if msg != self.plus_err:
                self.plus_err = msg
                log(msg)

    def plus_prepare(self, job: dict) -> None:
        """At the start of a deep research+ job: can it use Claude? Yes -> its model, cap and parts are fixed for
        the whole job (one model for the main agent) and run/plus-run.json is written; no -> it runs local only and
        its report says why."""
        jid = job["id"]
        if job.get("plus_model") and not job.get("plus_unavailable"):
            ok, why = proxy_plus_status()                 # a continuation keeps the job's model and cap
            if not ok:
                self.update(jid, plus_unavailable=why)
                log(f"{jid}: deep research+ continues local only: {why}")
                return
            pb.write_run_state(plus_state_path(), job, pb.load_config(), os.getpid())
            return
        if job.get("plus_unavailable"):
            return
        try:
            cfg = pb.load_config()
            ok, why, _ = pb.availability(cfg)
        except pb.ConfigError as e:
            cfg, ok, why = None, False, str(e)
        if ok:
            ok, why = proxy_plus_status()
        if not ok:
            self.update(jid, plus_unavailable=why)
            log(f"{jid}: deep research+ not available ({why}): the job runs on local Qwen only")
            notify("Deep research+ runs local only", f"{job['question'][:120]}\n{why}")
            return
        job = self.update(jid, plus_model=cfg["model"], plus_run_cap_usd=cfg["run_cap_usd"],
                          plus_parts=pb.parts_label(cfg))
        pb.write_run_state(cfg["run_state_file"], job, cfg, os.getpid())
        log(f"{jid}: deep research+ on {cfg['model']} ({pb.parts_text(job['plus_parts'], cfg['model'])}), run cap "
            f"${cfg['run_cap_usd']:.2f}")

    # control file for the proxy gate
    def write_control(self, job: dict | None, s: dict) -> None:
        night = rc.is_night(s=s)
        # a quick job is short and was just asked for in a chat: it does not yield to that chat
        ym = 0 if job and job.get("mode") == "quick" else s["yield_minutes"]
        ctl = {"yield_minutes": ym, "job": job["id"] if job else None, "updated": round(time.time(), 1),
               "rebase_at": self.rebase_at}
        if job and job.get("cancel_requested"):
            ctl["abort"] = True
        elif job and job.get("user_paused"):
            ctl.update(pause=True, reason="you paused it")
        elif job and night:
            ctl.update(pause=True, reason=f"night pause (resumes at {rc.night_end_text(s)})")
        tmp = rc.CONTROL_FILE.with_suffix(".tmp")
        rc.RUN.mkdir(parents=True, exist_ok=True)
        tmp.write_text(json.dumps(ctl))
        os.replace(tmp, rc.CONTROL_FILE)

    def update(self, job_id: str, **changes) -> dict:
        with rc.jobs_lock():
            job = rc.load_job(job_id) or {}
            hist = job.setdefault("history", [])
            if "state" in changes and changes["state"] != job.get("state"):
                hist.append({"t": round(time.time(), 1), "state": changes["state"], "note": changes.get("note", "")})
            job.update(changes)
            rc.save_job(job)
            return job

    def loop(self) -> None:
        log(f"runner started (pid {os.getpid()})")
        while True:
            try:
                self.tick()
            except Exception:  # noqa: BLE001 - keep running; the log has the details
                log("tick failed:\n" + traceback.format_exc())
                time.sleep(10)
            time.sleep(TICK_S)

    def tick(self) -> None:
        s = rc.settings()
        jobs = rc.all_jobs()
        active = next((j for j in jobs if j.get("state") in rc.ACTIVE), None)
        self.write_control(active, s)
        # 10-29: the paid-search run file follows the job: kept while its research runs or is held, removed after
        # (also after a runner restart mid-job: rewritten with this pid; "starting": start() writes it itself)
        self.paid_run(active["id"] if active and active.get("state") in ("running", "paused") else None)
        self.plus_state(active)                         # 11-11: deep research+ (run/plus-run.json follows the job)
        if active:
            self.last_activity = time.time()
            self.watch(active, s)
            return
        if rc.bench_running():                         # a measurement owns LDR: no job starts, LDR is not stopped
            self.last_activity = time.time()
            # the same memory relief as for jobs: Strata restarted between model calls before the floor
            av = avail_gb()
            if MEM_FLOOR_GB <= av < relief_gb() and time.time() - self.last_relief > RELIEF_COOLDOWN_S:
                ok, why = strata_idle_for_us()
                if ok:
                    self.last_relief = time.time()
                    log(f"measurement run: MemAvailable {av:.1f} GB - restarting Strata to free its chat cache")
                    restart_strata(f"freeing memory (MemAvailable {av:.1f} GB): Strata restart")
                    self.rebase_at = time.time()
                    self.write_control(None, s)
            for j in jobs:
                if j.get("state") == "queued" and not j.get("cancel_requested"):
                    self.note_wait(j, "waiting: a measurement run is using LDR")
            return
        queued = [j for j in jobs if j.get("state") == "queued" and not j.get("user_paused")]
        for j in jobs:                                    # a queued job cancelled before it started
            if j.get("state") == "queued" and j.get("cancel_requested"):
                self.update(j["id"], state="cancelled", note="cancelled before it started", finished=time.time())
        queued = [j for j in queued if not j.get("cancel_requested")]
        queued.sort(key=lambda j: j.get("mode") != "quick")       # quick answers go before queued deep research
        if queued:
            self.last_activity = time.time()
            nxt = queued[0]
            if rc.is_night(s=s):
                self.note_wait(nxt, f"waiting: night pause until {rc.night_end_text(s)}")
                return
            lock = rc.test_lock_held()
            if lock:
                self.note_wait(nxt, f"waiting: a test holds the GPUs ({lock})")
                return
            self.start(nxt, s)
            return
        # nothing to do: stop LDR after a while - but not one that someone else (the measurement queue) started within
        # that time: the queue starts LDR before its run takes the bench lock (10-19 08:00: stopped 1 s after its start)
        idle_s = s["ldr_idle_stop_minutes"] * 60
        try:
            ldr_age = time.time() - (WS / "run" / "ldr.pid").stat().st_mtime
        except OSError:
            ldr_age = idle_s + 1
        if time.time() - self.last_activity > idle_s and ldr_age > idle_s and ldr_pid():
            code, out = run_ldr("stop")
            # SearXNG 8889 / 8890 are their own user services since 10-21 (the user): never stopped here (stage 1's
            # "not yet" check ran with every search failing after this stop took 8889 down at 08:29)
            log(f"idle {s['ldr_idle_stop_minutes']:g} min: LDR and strata-proxy stopped; SearXNG keeps running ({out[-200:]})")
            self.last_activity = time.time()

    def note_wait(self, job: dict, note: str) -> None:
        if job.get("note") != note:
            self.update(job["id"], note=note)
            log(f"{job['id']}: {note}")

    # -- start (also a seeded continuation after an interruption) ----------------------------------------------------
    def start(self, job: dict, s: dict) -> None:
        jid = job["id"]
        quick = job.get("mode") == "quick"
        want = "baseline" if quick else "deep"
        seeded = bool(job.get("runs")) and not quick
        budget_s = QUICK_CAP_S if quick else float(job.get("budget_minutes") or s["default_budget_minutes"]) * 60
        used = 0.0 if quick else float(job.get("research_used_s") or 0.0)
        left = max(0.0, budget_s - used)
        self.update(jid, state="starting", note="starting Strata" if not seeded else "continuing after an interruption")
        log(f"{jid}: start ({'seeded continuation, ' if seeded else ''}research time left {left / 60:.0f} min)")
        # Strata on demand (a notification "Starting Strata..." when it was down)
        r = subprocess.run([str(ENSURE), "Deep research"], env=clean_env(), capture_output=True, text=True, timeout=600)   # 2 x 3-min waits + a stale-server stop (strata-ensure 10-18)
        if r.returncode != 0:
            why = (r.stderr or r.stdout).strip().splitlines()[-1:] or ["Strata did not start"]
            self.update(jid, state="queued", note=f"waiting: {why[0][:200]}")
            log(f"{jid}: Strata not ready: {why}")
            time.sleep(60)
            return
        if avail_gb() < MEM_FLOOR_GB + 2:
            ok, why = strata_idle_for_us()
            if ok and time.time() - self.last_relief > RELIEF_COOLDOWN_S:
                self.last_relief = time.time()
                self.update(jid, note=f"restarting Strata to free memory (MemAvailable {avail_gb():.1f} GB)")
                restart_strata("freeing memory before the research starts (Strata restart)")
                self.rebase_at = time.time()
        if avail_gb() < MEM_FLOOR_GB + 2:
            self.update(jid, state="queued", note=f"waiting: MemAvailable {avail_gb():.1f} GB")
            time.sleep(60)
            return
        # 10-21 (the user): the search services answer before a research starts. LDR searches with SearXNG 8889 - a
        # run without it would write its report from the model alone - so the job waits; 8890 / 8888 are warnings.
        probs = rc.searxng_problems()
        for p, why in sorted(probs.items()):
            log(f"{jid}: {'not starting: ' if p == 8889 else 'warning: '}{why}")
        if 8889 in probs:
            self.update(jid, state="queued", note=f"waiting: {probs[8889]}")
            time.sleep(60)
            return
        self.update(jid, note="starting LDR")
        if not ldr_up() or not ldr_pid():
            code, out = run_ldr("start", want)
            if code != 0 or not ldr_up():
                self.update(jid, state="queued", note=f"waiting: LDR did not start ({out[-200:]})")
                log(f"{jid}: run-ldr start failed: {out[-500:]}")
                time.sleep(60)
                return
            self.ldr.s = None
        have = (RUN_DIR / "ldr.profile").read_text().strip()
        # the stamps (profile, fallback, S2, quick limits, efforts, phase 4 items; 10-29: + the model profile)
        why = ldr_restart_reasons(want, quick, RUN_DIR) + ldr_memory_reasons()
        if why:
            # left in the other profile (by a measurement, or a quick / deep job): restart LDR in this job's profile
            code, out = run_ldr("stop")
            code, out = run_ldr("start", want)
            if code != 0 or not ldr_up() or (RUN_DIR / "ldr.profile").read_text().strip() != want:
                self.update(jid, state="queued", note=f"waiting: LDR did not start in the {want} profile ({out[-160:]})")
                time.sleep(60)
                return
            self.ldr.s = None
            if have == want and all(w.startswith("LDR holds ") for w in why):
                log(f"{jid}: LDR restarted fresh in the {want} profile ({'; '.join(why)})")
            else:
                log(f"{jid}: LDR was in the {have} profile; restarted in the {want} profile ({'; '.join(why)})")
        MODE_FILE.write_text(json.dumps({} if quick else DEEP_EFFORTS))     # quick: pass-through (Strata's default)
        seed_dirs = [r["out_dir"] for r in job.get("runs", []) if r.get("out_dir") and Path(r["out_dir"]).exists()]
        if quick:
            seed_dirs = []
        else:
            nxt = {"job_id": jid, "question": job["question"], "budget_s": round(left), "files": job.get("files", []),
                   "seed_dirs": seed_dirs, "written": time.time()}
            rc.NEXT_FILE.write_text(json.dumps(nxt, ensure_ascii=False))
        # 11-11: deep research+ - the Claude route's run state before LDR's first model call (removed by tick() when
        # the job is not running: a failed start, the end)
        if job.get("mode") == "plus":
            self.plus_prepare(job)
        # 10-29 (item 7): LDR's searches from here on are this job's (run/paid-run.json; removed again if the start
        # fails, and by tick() when the job ends)
        self.paid_run(jid)
        try:
            resp = self.ldr.api("POST", "/api/start_research", json={"query": job["question"], "mode": "quick"},
                                timeout=120)
        except BaseException:
            self.paid_run(None)
            raise
        if resp.status_code != 200:
            self.paid_run(None)
            self.update(jid, state="queued", note=f"waiting: LDR refused the start (HTTP {resp.status_code})")
            log(f"{jid}: start_research HTTP {resp.status_code}: {resp.text[:300]}")
            time.sleep(60)
            return
        rid = resp.json().get("research_id")
        run = {"research_id": rid, "started": time.time(), "paused_at_start": rc.paused_total(), "ldr_pid": ldr_pid(),
               "out_dir": str(WS / "results" / ("quick-runs" if quick else "deep-runs") / f"research-{rid}"),
               "seeded_from": seed_dirs,
               "budget_s": round(left), "log_line0": sum(1 for _ in open(rc.CALL_LOG)) if rc.CALL_LOG.exists() else 0}
        runs = list(job.get("runs", [])) + [run]
        self.update(jid, state="running", note="researching", runs=runs, started=job.get("started") or time.time())
        self.min_avail = avail_gb()
        log(f"{jid}: {'quick answer' if quick else 'research'} {rid} started "
            f"({'cap' if quick else 'budget'} {left / 60:.0f} min, seeds {len(seed_dirs)})")

    # -- watch the running job -----------------------------------------------------------------------------------------
    def watch(self, job: dict, s: dict) -> None:
        jid = job["id"]
        if job.get("state") == "starting":            # the runner died while starting it: start again
            self.update(jid, state="queued", note="restarting the start")
            return
        run = job["runs"][-1]
        rid = run["research_id"]
        now = time.time()
        # research time used so far (the clock stops while the gate is closed)
        used_run = max(0.0, (now - run["started"]) - (rc.paused_total(now) - run.get("paused_at_start", 0.0)))
        prev = sum(r.get("used_s", 0.0) for r in job["runs"][:-1])
        # interrupted? (LDR is not the process that ran it)
        pid = ldr_pid()
        if pid is None or pid != run.get("ldr_pid") or not ldr_up():
            run["used_s"] = round(min(used_run, run.get("budget_s", used_run)), 1)
            run["ended"] = now
            run["status"] = "interrupted"
            runs = job["runs"][:-1] + [run]
            if job.get("cancel_requested"):
                self.update(jid, state="cancelled", note="cancelled", runs=runs, finished=now)
                return
            self.update(jid, state="queued", note="interrupted (LDR or the PC stopped): continues from its evidence",
                        runs=runs, research_used_s=round(prev + run["used_s"], 1))
            log(f"{jid}: run {rid} interrupted (LDR pid {pid}, was {run.get('ldr_pid')}); requeued as a seeded run")
            notify("Research interrupted", f"{job['question'][:120]}\nIt continues from what it found so far.")
            return
        # memory: restart Strata (frees its chat cache) before the floor is reached; stop the research at the floor
        av = avail_gb()
        self.min_avail = min(self.min_avail or av, av)
        if MEM_FLOOR_GB <= av < relief_gb() and time.time() - self.last_relief > RELIEF_COOLDOWN_S \
                and not job.get("cancel_requested"):
            ok, why = strata_idle_for_us()
            if ok:
                self.last_relief = time.time()
                self.update(jid, note=f"restarting Strata to free memory (MemAvailable {av:.1f} GB)")
                restart_strata(f"freeing memory (MemAvailable {av:.1f} GB): Strata restart")
                self.rebase_at = time.time()
                self.write_control(job, s)
                return
        if av < MEM_FLOOR_GB and not job.get("cancel_requested"):
            log(f"{jid}: MemAvailable {av:.1f} GB < {MEM_FLOOR_GB}: terminating research {rid}")
            self.ldr.api("POST", f"/api/terminate/{rid}")
            self.update(jid, cancel_requested=True, stop_reason=f"memory floor: MemAvailable fell to {av:.1f} GB")
            notify("Research stopped", f"MemAvailable fell to {av:.1f} GB (floor {MEM_FLOOR_GB:g} GB).", "critical")
            return
        if job.get("mode") == "quick" and used_run > QUICK_CAP_S and not job.get("cancel_requested"):
            log(f"{jid}: quick answer still running after {QUICK_CAP_S // 60} min: terminating {rid}")
            self.ldr.api("POST", f"/api/terminate/{rid}")
            self.update(jid, cancel_requested=True, stop_reason=f"the quick answer took over {QUICK_CAP_S // 60} min")
            return
        # 10-21 (the user): a research whose web searches mostly fail stops and is marked FAILED with the reason - it
        # must not write a report from the model's own knowledge (research_common.search_health, patch 0005 part 2)
        if not job.get("cancel_requested"):
            h = rc.search_health(run["started"])
            if h["bad"]:
                why = f"FAILED: {h['reason']} - stopped so that no report is written from the model's own knowledge"
                log(f"{jid}: {why}; terminating {rid}")
                self.ldr.api("POST", f"/api/terminate/{rid}")
                self.update(jid, cancel_requested=True, search_failed=True, stop_reason=why)
                return
        # LDR's view
        try:
            st = self.ldr.api("GET", f"/api/research/{rid}/status").json()
        except (requests.RequestException, ValueError, RuntimeError) as e:
            log(f"{jid}: status poll failed: {e}")
            return
        status = st.get("status")
        clock = rc.read_clock()
        gate = clock.get("reason")
        if job.get("cancel_requested") and not job.get("terminate_sent"):
            self.ldr.api("POST", f"/api/terminate/{rid}")
            self.update(jid, terminate_sent=time.time(), note="cancelling")
            log(f"{jid}: terminate sent for {rid}")
            return
        state = "paused" if (job.get("user_paused") or (rc.is_night(s=s))) else "running"
        note = gate and f"held: {gate}" or ("researching" if status == "in_progress" else str(status))
        changes = {"progress": st.get("progress"), "ldr_status": status, "gate": gate, "note": note,
                   "research_used_s": round(prev + min(used_run, run.get("budget_s", used_run)), 1)}
        if state != job.get("state") and status == "in_progress":
            changes["state"] = state
        if now - self.last_save > 15 or "state" in changes:
            self.last_save = now
            self.update(jid, **changes)
        if status == "in_progress" and job.get("mode") != "quick":
            self.milestones(job, run)
        if status in ("completed",):
            self.finish(job, run, ok=True)
        elif status in ("failed", "error", "suspended", "cancelled", "terminated"):
            if job.get("cancel_requested"):
                run.update(ended=now, status=status, used_s=round(used_run, 1))
                sf = bool(job.get("search_failed"))
                self.update(jid, state="failed" if sf else "cancelled", note=job.get("stop_reason") or "cancelled",
                            runs=job["runs"][:-1] + [run], finished=now, min_avail_gb=round(self.min_avail or av, 1))
                rmsg = job.get("stop_reason") or "cancelled"
                notify("Research FAILED" if sf else "Research stopped", f"{job['question'][:120]}\n{rmsg}",
                       "critical" if sf else "normal")
                log(f"{jid}: {status} after cancel ({rmsg})")
            else:
                self.finish(job, run, ok=False, why=f"LDR status {status}: {str(st.get('error') or st.get('message') or '')[:200]}")

    # -- milestones (2026-10-19): a notification when the research ends and the report starts, and when the report is
    # written and its citation check starts (finished / failed already notify) -------------------------------------
    def milestones(self, job: dict, run: dict) -> None:
        jid, rid = job["id"], run["research_id"]
        seen = dict(job.get("milestones_seen") or {})
        out = Path(run["out_dir"])
        key_report, key_check = f"{rid}:report", f"{rid}:check"
        if key_report not in seen:
            ev = out / "evidence.jsonl"
            try:
                with open(ev, "rb") as f:
                    f.seek(self.ev_offset.get(rid, 0))
                    chunk = f.read()
                    self.ev_offset[rid] = f.tell()
            except OSError:
                chunk = b""
            if b'"kind": "lead_answer"' in chunk:
                seen[key_report] = time.time()
                used = float(job.get("research_used_s") or 0)
                notify("Research: writing the report",
                       f"{job['question'][:120]}\nThe research is done ({rc.fmt_minutes(used)}); the report is being written.")
                log(f"{jid}: milestone - research done, report started")
        if key_check not in seen and (out / "report-unverified.md").exists() and not (out / "report.md").exists():
            seen[key_check] = time.time()
            notify("Research: checking citations",
                   f"{job['question'][:120]}\nThe report is written; its citations are being checked.")
            log(f"{jid}: milestone - report written, citation check started")
        if seen != (job.get("milestones_seen") or {}):
            self.update(jid, milestones_seen=seen)

    # -- report -------------------------------------------------------------------------------------------------------------
    def finish(self, job: dict, run: dict, ok: bool, why: str = "") -> None:
        jid = job["id"]
        now = time.time()
        out = Path(run["out_dir"])
        # 10-21 (the user): searches mostly failed (also when LDR finished before the stop) -> FAILED, no report handed
        # out: it would be written from the model's own knowledge. The file stays in the run folder.
        h = rc.search_health(run["started"], final=True)
        if h["bad"] or job.get("search_failed"):
            why = job.get("stop_reason") or f"FAILED: {h['reason']} - no report is given, it would come from the model's own knowledge"
            run.update(ended=now, status="failed", search_health=h)
            self.update(jid, state="failed", note=why, runs=job["runs"][:-1] + [run], finished=now, search_failed=True)
            notify("Research FAILED", f"{job['question'][:120]}\n{why}", "critical")
            log(f"{jid}: {why}")
            return
        if job.get("mode") == "quick":                 # plain LDR: its own answer with sources, through the API
            try:
                rep = self.ldr.api("GET", f"/api/report/{run['research_id']}")
                content = rep.json().get("content") if rep.status_code == 200 else None
            except (requests.RequestException, ValueError, RuntimeError, AttributeError) as e:
                content, why = None, why or f"report fetch failed: {e}"
            if content:
                out.mkdir(parents=True, exist_ok=True)
                (out / "report.md").write_text(content, encoding="utf-8")
        src = out / "report.md" if (out / "report.md").exists() else out / "report-unverified.md"
        run.update(ended=now, status="completed" if ok else "failed")
        runs = job["runs"][:-1] + [run]
        tooltags = count_tooltags(runs)
        if not src.exists():
            self.update(jid, state="failed", note=why or "no report was written", runs=runs, finished=now,
                        tooltags=tooltags, cost=job_cost(job))
            notify("Research failed", f"{job['question'][:120]}\n{why or 'no report was written'}", "critical")
            log(f"{jid}: failed: {why or 'no report'}")
            return
        md_path, html_path = write_report(job, runs, src, ok, why, tooltags)
        self.update(jid, state="finished" if ok else "failed", note="report ready" if ok else why, runs=runs,
                    finished=now, report_md=str(md_path), report_html=str(html_path), tooltags=tooltags,
                    min_avail_gb=round(self.min_avail or avail_gb(), 1), cost=job_cost(job))
        notify(("Quick answer ready" if job.get("mode") == "quick" else
                "Deep research+ finished" if job.get("mode") == "plus" else "Research finished") if ok else "Research ended early",
               f"{job['question'][:120]}\nReport: {md_path.name}")
        log(f"{jid}: {'finished' if ok else 'failed with a partial report'}: {md_path}")


def job_cost(job: dict) -> dict:
    """11-11: the job's API cost as numbers (job.json "cost"; the report's cost line says the same)."""
    try:
        return pb.cost_summary(job)
    except Exception as e:  # noqa: BLE001 - a cost record must never fail a finished job
        return {"mode": job.get("mode") or "deep", "error": type(e).__name__}


def cost_line(job: dict) -> str:
    try:
        return pb.cost_line(job)
    except Exception as e:  # noqa: BLE001
        return f"Cost: not known ({type(e).__name__})"


def count_tooltags(runs: list[dict]) -> dict:
    """Answers cut off (or broken) by tool-call text in prose, from strata-proxy's log, per kind."""
    out: dict[str, int] = {}
    if not rc.CALL_LOG.exists():
        return out
    spans = [(r.get("started", 0), r.get("ended") or time.time()) for r in runs]
    with open(rc.CALL_LOG, encoding="utf-8") as f:
        for line in f:
            if '"tooltag"' not in line:
                continue
            try:
                rec = json.loads(line)
            except ValueError:
                continue
            t = rec.get("t0") or 0
            if any(a <= t <= b for a, b in spans):
                k = (rec.get("tooltag") or {}).get("kind", "?")
                out[k] = out.get(k, 0) + 1
    return out


def slugify(text: str, n: int = 50) -> str:
    return re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")[:n].strip("-") or "research"


HTML_CSS = """body{font:16px/1.55 system-ui,-apple-system,"Segoe UI",sans-serif;max-width:52rem;margin:2rem auto;padding:0 1rem;
color:#1d1d1f;background:#fff}h1,h2,h3{line-height:1.25}h1{font-size:1.6rem}h2{margin-top:2rem;border-bottom:1px solid #ddd}
table{border-collapse:collapse;margin:1rem 0;font-size:.92rem}th,td{border:1px solid #ccc;padding:.3rem .5rem;vertical-align:top}
code,pre{background:#f4f4f4;border-radius:4px}pre{padding:.6rem;overflow:auto}a{color:#0b57d0;word-break:break-word}
blockquote{border-left:3px solid #ccc;margin-left:0;padding-left:1rem;color:#444}.meta{color:#555;font-size:.9rem}
@media (prefers-color-scheme:dark){body{background:#111;color:#e6e6e6}th,td{border-color:#444}code,pre{background:#222}a{color:#8ab4f8}h2{border-color:#333}}"""


def write_report(job: dict, runs: list[dict], src: Path, ok: bool, why: str, tooltags: dict) -> tuple[Path, Path]:
    import markdown  # LDR's venv

    rc.REPORTS.mkdir(parents=True, exist_ok=True)
    day = datetime.fromtimestamp(job.get("created", time.time())).strftime("%Y-%m-%d")
    base = rc.REPORTS / f"{day}-{slugify(job['question'])}"
    if base.with_suffix(".md").exists() and job.get("report_md") != str(base.with_suffix(".md")):
        base = rc.REPORTS / f"{day}-{slugify(job['question'])}-{job['id'][-6:]}"
    body = src.read_text(encoding="utf-8")
    used = sum(r.get("used_s", 0.0) for r in runs[:-1]) + max(0.0, (runs[-1].get("ended", time.time()) - runs[-1]["started"])
                                                            - (rc.paused_total() - runs[-1].get("paused_at_start", 0.0)))
    wall = (runs[-1].get("ended") or time.time()) - runs[0]["started"]
    asked = datetime.fromtimestamp(job['created']).strftime('%Y-%m-%d %H:%M')
    if job.get("mode") == "quick":
        head = [f"# {job['question']}", "",
                f"*Quick answer on Strata (plain LDR quick summary), asked {asked}, finished "
                f"{datetime.now().strftime('%Y-%m-%d %H:%M')}; took about {rc.fmt_minutes(used)} "
                f"(wall clock {rc.fmt_minutes(wall)}, pauses not counted). For a full report, ask for deep research.*", ""]
    elif job.get("mode") == "plus":                    # 11-11: deep research+
        on = (pb.parts_text(job["plus_parts"], job.get("plus_model") or "Claude") if job.get("plus_parts")
              and not job.get("plus_unavailable") else "Claude not available: local Qwen only")
        head = [f"# {job['question']}", "",
                f"*Deep research+ (LDR deep profile; {on}), asked {asked}, "
                f"finished {datetime.now().strftime('%Y-%m-%d %H:%M')}. Research budget {rc.fmt_minutes(float(job.get('budget_minutes', 0)) * 60)}; "
                f"model time incl. report about {rc.fmt_minutes(used)} (wall clock {rc.fmt_minutes(wall)}, pauses not counted).*", ""]
    else:
        head = [f"# {job['question']}", "",
                f"*Deep research on Strata (LDR {'deep profile'}), asked {asked}, "
                f"finished {datetime.now().strftime('%Y-%m-%d %H:%M')}. Research budget {rc.fmt_minutes(float(job.get('budget_minutes', 0)) * 60)}; "
                f"model time incl. report about {rc.fmt_minutes(used)} (wall clock {rc.fmt_minutes(wall)}, pauses not counted).*", ""]
    head.append(f"*{cost_line(job)}*\n")          # 11-11: every report says what it cost
    if len(runs) > 1:
        head.append(f"*Ran in {len(runs)} parts: it was interrupted and continued from the evidence it had saved.*\n")
    if job.get("files"):
        head.append("*Your files: " + ", ".join(Path(f).name for f in job["files"]) + "*\n")
    if not ok:
        head.append(f"> **This research ended early** ({why}). What follows is the report written from what it had.\n")
    if tooltags:
        head.append(f"*Answers cut by tool-call text in prose during this research: {sum(tooltags.values())} "
                    f"({', '.join(f'{k} {v}' for k, v in tooltags.items())}).*\n")
    # the deep report starts with its own title line; keep everything else
    lines = body.splitlines()
    if lines and lines[0].startswith("# "):
        lines = lines[1:]
    md = "\n".join(head) + "\n" + "\n".join(lines).lstrip("\n") + "\n"
    md_path = base.with_suffix(".md")
    md_path.write_text(md, encoding="utf-8")
    html_body = markdown.markdown(md, extensions=["tables", "fenced_code", "sane_lists", "toc"])
    title = job["question"][:120].replace("<", "&lt;")
    html = (f"<!doctype html><html lang=\"en\"><head><meta charset=\"utf-8\"><meta name=\"viewport\" "
            f"content=\"width=device-width,initial-scale=1\"><title>{title}</title><style>{HTML_CSS}</style></head>"
            f"<body>{html_body}</body></html>\n")
    html_path = base.with_suffix(".html")
    html_path.write_text(html, encoding="utf-8")
    shutil.copy2(src, rc.JOBS / job["id"] / src.name)
    return md_path, html_path


if __name__ == "__main__":
    Runner().loop()
