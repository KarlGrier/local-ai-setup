"""plus_budget.py - deep research+ (2026-11-11, staged): the settings file, prices, the spending ledger, availability
and the report's cost line. Standard library only: strata-proxy's Claude route (tools/plus_route.py), the research
runner (LDR's venv) and Jan's MCP server (python3 -I) all import it.

Settings: plus/plus.json (PLUS_CONFIG overrides; tests only). Prices: plus/pricing.json (the settings' pricing_file).

Ledger (<ledger_dir>, file-locked: <ledger_dir>/ledger.lock, so concurrent calls and processes never overspend):
  ledger-YYYY-MM.jsonl   one JSON line per Claude call (time, job id, site / class, model, usage numbers, cost);
                         no prompt or answer content, no headers, no key. The month is the calendar month in local
                         time; a call is booked in the month it ended.
  inflight.json          reservations of calls still running: each call reserves its worst case before it is sent
                         (all input at the dearest input rate it can be billed at + max_tokens of output) and settles
                         to its real cost after. Settled + reserved never passes the run cap or the month cap.
                         A reservation whose process died is charged in full (its cost is unknown).
  runs/<job>.json        per-run counters the proxy keeps: calls that fell back to local Qwen (by reason), sticky
                         fallbacks (lead stays local / the whole run stays local), dropped thinking blocks.

The key file is never opened here: availability looks at its size only (stat).
"""
from __future__ import annotations

import fcntl
import json
import math
import os
import threading
import time
from contextlib import contextmanager
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path

WS = Path("/home/USER/ai/deep-research")
DEFAULT_CONFIG = WS / "plus" / "plus.json"
KEY_MIN_BYTES = 20                       # a key file shorter than this does not hold a key (empty / a newline)

DEFAULTS: dict = {
    "model": "claude-opus-5-5",
    "key_file": "/home/USER/.config/deep-research/anthropic.key",
    "base_url": "https://api.anthropic.com",
    "run_cap_usd": 10.0,
    "month_cap_usd": 50.0,
    "min_start_usd": 0.5,
    "research_share": 1.0,
    "cache_ttl": "5m",
    "pricing_file": "pricing.json",
    "ledger_dir": str(WS / "plus" / "ledger"),
    "run_state_file": str(WS / "run" / "plus-run.json"),
    "min_sdk": "2.8.0",
    "sites": {},
    "lead_group": ["lead_turn", "lead_wrapup", "lead_synth"],
    "effort": {"default": "medium", "map": {"minimal": "low", "none": "low", "off": "low"}},
    "max_tokens": {"cap": 64000, "floor": 8000, "min": {"lead_turn": 32000, "lead_wrapup": 32000}},
    "retries": 3,
    "retry_wait_cap_s": 20.0,
    "connect_timeout_s": 20.0,
    "read_timeout_s": 600.0,
    "call_deadline_s": 1800.0,
    "inflight_wait_s": 600.0,
    "keepalive_s": 10.0,
    "thinking_replay": "store",
    "store_max_mb": 256,
    "estimate": {"ascii_chars_per_token": 2.0, "non_ascii_tokens_per_char": 2.0, "per_message_tokens": 12,
                 "overhead_tokens": 2000, "replayed_turn_margin": 1.15},
}
EFFORTS = ("low", "medium", "high", "xhigh", "max")
CACHE_MODES = ("head+auto", "head", "system+auto", "system", "auto", "none")


class ConfigError(Exception):
    pass


def config_path() -> Path:
    return Path(os.environ.get("PLUS_CONFIG") or DEFAULT_CONFIG)


def _merge(base: dict, over: dict) -> dict:
    out = dict(base)
    for k, v in over.items():
        if k.startswith("_"):
            continue
        out[k] = _merge(base[k], v) if isinstance(v, dict) and isinstance(base.get(k), dict) else v
    return out


def load_config(path: str | Path | None = None) -> dict:
    """The settings, with defaults for what the file leaves out and paths resolved against the file's folder.
    Raises ConfigError for a missing or bad file (deep research+ is then unavailable)."""
    p = Path(path) if path else config_path()
    try:
        raw = json.loads(p.read_text(encoding="utf-8"))
    except (OSError, ValueError) as e:
        raise ConfigError(f"deep research+ settings {p} cannot be read ({type(e).__name__})") from None
    if not isinstance(raw, dict):
        raise ConfigError(f"deep research+ settings {p} are not a JSON object")
    cfg = _merge(DEFAULTS, raw)
    for k in ("pricing_file", "ledger_dir", "run_state_file", "key_file"):
        v = Path(os.path.expanduser(str(cfg[k])))
        cfg[k] = str(v if v.is_absolute() else (p.parent / v))
    cfg["_path"] = str(p)
    for k in ("run_cap_usd", "month_cap_usd", "min_start_usd", "research_share"):
        try:
            cfg[k] = float(cfg[k])
        except (TypeError, ValueError):
            raise ConfigError(f"{p}: {k} must be a number") from None
    if cfg["run_cap_usd"] <= 0 or cfg["month_cap_usd"] <= 0:
        raise ConfigError(f"{p}: run_cap_usd and month_cap_usd must be > 0")
    if not 0.0 < cfg["research_share"] <= 1.0:
        raise ConfigError(f"{p}: research_share must be in (0, 1]")
    if cfg["cache_ttl"] not in ("5m", "1h"):
        raise ConfigError(f"{p}: cache_ttl must be '5m' or '1h'")
    sites = {}
    for site, spec in (cfg["sites"] or {}).items():
        if site.startswith("_"):
            continue
        spec = {"to": spec} if isinstance(spec, str) else dict(spec or {})
        if spec.get("to") not in ("claude", "local"):
            raise ConfigError(f"{p}: sites.{site}.to must be 'claude' or 'local'")
        if spec.get("effort") is not None and spec["effort"] not in EFFORTS:
            raise ConfigError(f"{p}: sites.{site}.effort {spec['effort']!r} is not one of {', '.join(EFFORTS)}")
        spec.setdefault("cache", "none")
        if spec["cache"] not in CACHE_MODES:
            raise ConfigError(f"{p}: sites.{site}.cache must be one of {', '.join(CACHE_MODES)}")
        sites[site] = spec
    cfg["sites"] = sites
    eff = cfg["effort"]
    if eff.get("default") is not None and eff["default"] not in EFFORTS:
        raise ConfigError(f"{p}: effort.default {eff['default']!r} is not one of {', '.join(EFFORTS)}")
    for k, v in (eff.get("map") or {}).items():
        if v not in EFFORTS:
            raise ConfigError(f"{p}: effort.map {k}={v!r} is not one of {', '.join(EFFORTS)}")
    mt = cfg["max_tokens"]
    if not (1 <= int(mt["floor"]) <= int(mt["cap"]) <= 128_000):
        raise ConfigError(f"{p}: max_tokens needs 1 <= floor <= cap <= 128000")
    return cfg


# ======================================================================================================== prices
@dataclass(frozen=True)
class Rates:
    model: str
    input: float
    output: float
    cache_write_5m: float
    cache_write_1h: float
    cache_read: float
    checked: str = ""

    def write_rate(self, ttl: str) -> float:
        return self.cache_write_1h if ttl == "1h" else self.cache_write_5m


def load_rates(cfg: dict, model: str | None = None) -> Rates:
    model = model or cfg["model"]
    try:
        d = json.loads(Path(cfg["pricing_file"]).read_text(encoding="utf-8"))
        m = d[model]
        return Rates(model, float(m["input"]), float(m["output"]), float(m["cache_write_5m"]),
                     float(m["cache_write_1h"]), float(m["cache_read"]), str(m.get("checked") or ""))
    except (OSError, ValueError, KeyError, TypeError) as e:
        raise ConfigError(f"no prices for {model} in {cfg['pricing_file']} ({type(e).__name__})") from None


USAGE_KEYS = ("input_tokens", "output_tokens", "cache_creation_input_tokens", "cache_read_input_tokens",
              "cache_write_5m", "cache_write_1h")


def split_writes(u: dict, ttl: str) -> tuple[int, int]:
    """Cache-write tokens as (5m, 1h): the API's breakdown where given, the rest at the request's TTL."""
    cw = int(u.get("cache_creation_input_tokens") or 0)
    w5, w1 = int(u.get("cache_write_5m") or 0), int(u.get("cache_write_1h") or 0)
    rest = cw - w5 - w1
    if rest > 0:
        if ttl == "1h":
            w1 += rest
        else:
            w5 += rest
    return w5, w1


def price(u: dict, r: Rates, ttl: str) -> float:
    """USD for one response's usage: uncached input, 5m / 1h cache writes, cache reads and output at their rates."""
    w5, w1 = split_writes(u, ttl)
    return (int(u.get("input_tokens") or 0) * r.input + w5 * r.cache_write_5m + w1 * r.cache_write_1h
            + int(u.get("cache_read_input_tokens") or 0) * r.cache_read
            + int(u.get("output_tokens") or 0) * r.output) / 1e6


def input_rate(r: Rates, ttl: str, cached: bool) -> float:
    """The dearest rate an input token of this request can be billed at ($/MTok): a cache write when it has
    breakpoints, else plain input."""
    return max(r.input, r.write_rate(ttl)) if cached else r.input


def worst_case(est_in: int, max_tokens: int, r: Rates, ttl: str, cached: bool) -> float:
    return (est_in * input_rate(r, ttl, cached) + max_tokens * r.output) / 1e6


# ======================================================================================================== months
def month_key(t: float | None = None) -> str:
    """The calendar month (local time) of t: 'YYYY-MM'."""
    return datetime.fromtimestamp(time.time() if t is None else t).strftime("%Y-%m")


def prev_month(key: str) -> str:
    y, m = (int(x) for x in key.split("-"))
    return f"{y - 1}-12" if m == 1 else f"{y}-{m - 1:02d}"


def _pid_alive(pid) -> bool:
    try:
        os.kill(int(pid), 0)
        return True
    except ProcessLookupError:
        return False
    except (PermissionError, ValueError, TypeError, OverflowError):
        return True


# ======================================================================================================== ledger
class Ledger:
    """The money of every deep research+ call (see the module docstring). Every method takes the lock."""

    def __init__(self, directory: str | Path, clock=time.time):
        self.dir = Path(directory)
        self.clock = clock
        self.tlock = threading.RLock()
        self.pid = os.getpid()
        self._n = 0

    # ---- files
    def _month_file(self, key: str) -> Path:
        return self.dir / f"ledger-{key}.jsonl"

    def _stats_file(self, job: str) -> Path:
        safe = "".join(c if c.isalnum() or c in "-_." else "_" for c in job)[:120] or "_"
        return self.dir / "runs" / f"{safe}.json"

    @contextmanager
    def locked(self):
        with self.tlock:
            self.dir.mkdir(parents=True, exist_ok=True)
            fd = os.open(self.dir / "ledger.lock", os.O_RDWR | os.O_CREAT, 0o600)
            try:
                fcntl.flock(fd, fcntl.LOCK_EX)
                yield
            finally:
                fcntl.flock(fd, fcntl.LOCK_UN)
                os.close(fd)

    def _read_lines(self, key: str) -> list[dict]:
        out = []
        try:
            with open(self._month_file(key), encoding="utf-8") as f:
                for line in f:
                    try:
                        d = json.loads(line)
                    except ValueError:
                        continue
                    if isinstance(d, dict):
                        out.append(d)
        except OSError:
            pass
        return out

    def _append(self, line: dict) -> None:
        p = self._month_file(line["month"])
        p.parent.mkdir(parents=True, exist_ok=True)
        fd = os.open(p, os.O_WRONLY | os.O_CREAT | os.O_APPEND, 0o600)
        try:
            os.write(fd, (json.dumps(line, sort_keys=True) + "\n").encode())
        finally:
            os.close(fd)

    def _inflight(self) -> dict:
        try:
            d = json.loads((self.dir / "inflight.json").read_text(encoding="utf-8"))
            return d if isinstance(d, dict) else {}
        except (OSError, ValueError):
            return {}

    def _save_inflight(self, d: dict) -> None:
        tmp = self.dir / f"inflight.json.tmp{self.pid}"
        tmp.write_text(json.dumps(d, sort_keys=True), encoding="utf-8")
        os.replace(tmp, self.dir / "inflight.json")

    def _reap(self, infl: dict) -> dict:
        """Reservations of processes that died: charged in full (what they cost is unknown)."""
        changed = False
        for rid, r in list(infl.items()):
            if int(r.get("pid") or 0) == self.pid or _pid_alive(r.get("pid")):
                continue
            del infl[rid]
            changed = True
            now = self.clock()
            self._append({"t": round(now, 3), "month": month_key(now), "job": r.get("job"), "site": r.get("site"),
                          "model": r.get("model"), "event": "stale_reservation", "cost_usd": float(r.get("usd") or 0),
                          "estimated": True, "res": rid})
        if changed:
            self._save_inflight(infl)
        return infl

    # ---- sums
    def _settled(self, job: str | None, key: str) -> tuple[float, float]:
        """(the job's settled USD over this and the previous month, this month's settled USD)."""
        month = sum(float(l.get("cost_usd") or 0) for l in self._read_lines(key))
        run = 0.0
        if job:
            for k in (prev_month(key), key):
                run += sum(float(l.get("cost_usd") or 0) for l in self._read_lines(k) if l.get("job") == job)
        return run, month

    def reserve(self, job: str, site: str, model: str, in_cost: float, out_price: float, want_mt: int,
                floor_mt: int, run_cap: float, month_cap: float, research_cap: float | None = None) -> dict:
        """Reserve the worst case of one call, lowering max_tokens to what still fits (not below the floor).
        in_cost: USD of the estimated input at its dearest rate; out_price: USD per output token.
        Returns {'ok': id, 'max_tokens': n, 'usd': x, 'lowered': bool} | {'wait': info} (fits once running calls
        settle) | {'refuse': info} (cannot fit: info['cap'] = run / month / research)."""
        with self.locked():
            infl = self._reap(self._inflight())
            key = month_key(self.clock())
            run_s, month_s = self._settled(job, key)
            run_i = sum(float(r["usd"]) for r in infl.values() if r.get("job") == job)
            month_i = sum(float(r["usd"]) for r in infl.values())
            caps = [("run", run_cap, run_s, run_i), ("month", month_cap, month_s, month_i)]
            if research_cap is not None and research_cap < run_cap:
                caps.insert(0, ("research", research_cap, run_s, run_i))
            room_now = min(c - s - i for _, c, s, i in caps)
            room_settled = min(c - s for _, c, s, _ in caps)
            need_floor = min(floor_mt, want_mt)

            def fits(room: float) -> int:
                if out_price <= 0:
                    return want_mt if room >= in_cost else -1
                return min(want_mt, int(math.floor((room - in_cost) / out_price + 1e-9)))
            mt = fits(room_now)
            if mt >= need_floor:
                usd = in_cost + mt * out_price
                self._n += 1
                rid = f"{self.pid}-{int(self.clock() * 1000)}-{self._n}"
                infl[rid] = {"pid": self.pid, "job": job, "site": site, "model": model, "usd": round(usd, 6),
                             "t": round(self.clock(), 3)}
                self._save_inflight(infl)
                return {"ok": rid, "max_tokens": mt, "usd": usd, "lowered": mt < want_mt}
            binding = min(caps, key=lambda c: c[1] - c[2])
            info = {"cap": binding[0], "cap_usd": binding[1], "spent_usd": round(binding[2], 6),
                    "inflight_usd": round(binding[3], 6), "need_usd": round(in_cost + need_floor * out_price, 6)}
            if fits(room_settled) >= need_floor and month_i > 0:
                return {"wait": info}
            return {"refuse": info}

    def settle(self, rid: str | None, line: dict) -> dict:
        """Book one Claude call (its real cost, or the charge for an unknown one) and drop its reservation."""
        with self.locked():
            infl = self._inflight()
            if rid and rid in infl:
                del infl[rid]
                self._save_inflight(infl)
            now = self.clock()
            line = {**line, "t": round(now, 3), "month": month_key(now), "pid": self.pid, "res": rid}
            line["cost_usd"] = round(float(line.get("cost_usd") or 0.0), 6)
            self._append(line)
            return line

    def exposure(self, job: str) -> tuple[float, float]:
        """(settled + reserved for the run, settled + reserved for this month), read atomically."""
        with self.locked():
            infl = self._inflight()
            key = month_key(self.clock())
            run_s, month_s = self._settled(job, key)
            return (run_s + sum(float(r["usd"]) for r in infl.values() if r.get("job") == job),
                    month_s + sum(float(r["usd"]) for r in infl.values()))

    def release(self, rid: str | None) -> None:
        """Drop a reservation of a call that was never sent (nothing to book)."""
        if not rid:
            return
        with self.locked():
            infl = self._inflight()
            if infl.pop(rid, None) is not None:
                self._save_inflight(infl)

    # ---- per-run counters (fallbacks, sticky state)
    def stats(self, job: str) -> dict:
        try:
            d = json.loads(self._stats_file(job).read_text(encoding="utf-8"))
            return d if isinstance(d, dict) else {}
        except (OSError, ValueError):
            return {}

    def update_stats(self, job: str, fn) -> dict:
        with self.locked():
            d = self.stats(job)
            d.setdefault("job", job)
            d.setdefault("fallbacks", {})
            d.setdefault("fallback_sites", {})
            d.setdefault("sticky", {"run": None, "lead": None})
            fn(d)
            d["updated"] = round(self.clock(), 3)
            p = self._stats_file(job)
            p.parent.mkdir(parents=True, exist_ok=True)
            tmp = p.with_name(p.name + f".tmp{self.pid}")
            tmp.write_text(json.dumps(d, indent=1, sort_keys=True), encoding="utf-8")
            os.replace(tmp, p)
            return d

    # ---- summaries
    def run_summary(self, job: str) -> dict:
        with self.locked():
            key = month_key(self.clock())
            lines = [l for k in (prev_month(key), key) for l in self._read_lines(k) if l.get("job") == job]
            infl = sum(float(r["usd"]) for r in self._inflight().values() if r.get("job") == job)
        tk = {k: 0 for k in ("input_tokens", "output_tokens", "cache_creation_input_tokens", "cache_read_input_tokens")}
        for l in lines:
            for k in tk:
                tk[k] += int((l.get("usage") or {}).get(k) or 0)
        prompt = tk["input_tokens"] + tk["cache_creation_input_tokens"] + tk["cache_read_input_tokens"]
        return {"usd": round(sum(float(l.get("cost_usd") or 0) for l in lines), 6),
                "estimated_usd": round(sum(float(l.get("cost_usd") or 0) for l in lines if l.get("estimated")), 6),
                "calls_ok": sum(1 for l in lines if l.get("event") == "ok"),
                "calls": sum(1 for l in lines if l.get("event") != "stale_reservation"),
                "tokens": tk, "cache_read_share": (tk["cache_read_input_tokens"] / prompt) if prompt else None,
                "inflight_usd": round(infl, 6), "models": sorted({l.get("model") for l in lines if l.get("model")})}

    def month_summary(self, key: str | None = None) -> dict:
        with self.locked():
            key = key or month_key(self.clock())
            self._reap(self._inflight())
            lines = self._read_lines(key)
            infl = sum(float(r["usd"]) for r in self._inflight().values())
        return {"month": key, "usd": round(sum(float(l.get("cost_usd") or 0) for l in lines), 6),
                "calls": sum(1 for l in lines if l.get("event") == "ok"), "inflight_usd": round(infl, 6)}


# ======================================================================================================== availability
def key_status(path: str | Path) -> tuple[bool, str]:
    """Whether the key file can hold a key, by stat() only: the file is never opened here."""
    try:
        st = os.stat(path)
    except FileNotFoundError:
        return False, "no Anthropic API key is set up (the key file is missing)"
    except OSError as e:
        return False, f"the Anthropic API key file cannot be checked ({type(e).__name__})"
    import stat as _stat
    if not _stat.S_ISREG(st.st_mode):
        return False, "the Anthropic API key file is not a regular file"
    if st.st_size == 0:
        return False, "no Anthropic API key is set up (the key file is empty)"
    if st.st_size < KEY_MIN_BYTES:
        return False, "the Anthropic API key file does not hold a key"
    return True, ""


def availability(cfg: dict | None = None) -> tuple[bool, str, dict]:
    """(ok, why not, numbers) for starting a deep research+ job: settings and prices readable, a key in the key
    file, and at least min_start_usd left of this month's cap."""
    try:
        cfg = cfg or load_config()
        load_rates(cfg)
    except ConfigError as e:
        return False, f"deep research+ is not set up ({e})", {}
    ok, why = key_status(cfg["key_file"])
    if not ok:
        return False, why, {}
    m = Ledger(cfg["ledger_dir"]).month_summary()
    left = cfg["month_cap_usd"] - m["usd"] - m["inflight_usd"]
    info = {"month": m["month"], "month_usd": m["usd"], "month_cap_usd": cfg["month_cap_usd"], "left_usd": left}
    if left < cfg["min_start_usd"]:
        return False, (f"this month's API budget is used up (${m['usd']:.2f} of ${cfg['month_cap_usd']:.2f} spent in "
                       f"{m['month']})"), info
    return True, "", info


# ======================================================================================================== parts
PART_GROUPS = (("lead", "lead_"), ("report", "report_"), ("checks", ("verify_", "check_", "engine_dirs")),
               ("reading", ("sub_", "extract", "tried_list", "agent_other", "other")))


def parts_label(cfg: dict) -> dict:
    """Which parts of the research the settings send to Claude: {'claude': ['lead', 'report'], 'local': [...]}
    (a part counts as Claude when any of its sites is)."""
    sites = cfg.get("sites") or {}
    out = {"claude": [], "local": []}
    for name, prefixes in PART_GROUPS:
        pre = (prefixes,) if isinstance(prefixes, str) else prefixes
        mine = [s for s in sites if s.startswith(pre)]
        on = any(sites[s].get("to") == "claude" for s in mine)
        out["claude" if on else "local"].append(name)
    return out


def parts_text(parts: dict, model: str) -> str:
    """'lead + report on claude-opus-5-5; checks + reading on local Qwen'"""
    c, l = " + ".join(parts.get("claude") or []), " + ".join(parts.get("local") or [])
    return (f"{c or 'nothing'} on {model}" + (f"; {l} on local Qwen" if l else ""))


# ======================================================================================================== run state
def write_run_state(path: str | Path, job: dict, cfg: dict, pid: int | None = None) -> dict:
    """The runner's run/plus-run.json for a running deep research+ job (mode 600: it holds the question, which the
    proxy needs to tell the lead's history compaction from a subagent's)."""
    st = {"job_id": job["id"], "model": job.get("plus_model") or cfg["model"],
          "run_cap_usd": float(job.get("plus_run_cap_usd") or cfg["run_cap_usd"]),
          "month_cap_usd": float(cfg["month_cap_usd"]), "research_share": float(cfg["research_share"]),
          "question": job.get("question") or "", "config": cfg.get("_path") or str(config_path()),
          "parts": parts_label(cfg),
          "writer_pid": pid or os.getpid(), "written": round(time.time(), 3)}
    p = Path(path)
    p.parent.mkdir(parents=True, exist_ok=True)
    tmp = p.with_name(p.name + ".tmp")
    fd = os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    with os.fdopen(fd, "w", encoding="utf-8") as f:
        json.dump(st, f, ensure_ascii=False)
    os.replace(tmp, p)
    return st


def read_run_state(path: str | Path) -> dict | None:
    try:
        d = json.loads(Path(path).read_text(encoding="utf-8"))
        return d if isinstance(d, dict) and d.get("job_id") else None
    except (OSError, ValueError):
        return None


def clear_run_state(path: str | Path) -> bool:
    try:
        os.unlink(path)
        return True
    except FileNotFoundError:
        return False


# ======================================================================================================== cost line
def _usd(x: float) -> str:
    return f"${x:.2f}"


def cost_summary(job: dict, cfg: dict | None = None) -> dict:
    """What the cost line says, as numbers (also stored in job.json)."""
    if job.get("mode") != "plus":
        return {"mode": job.get("mode") or "deep", "api_usd": 0.0}
    try:
        cfg = cfg or load_config()
    except ConfigError:
        cfg = dict(DEFAULTS)
    led = Ledger(cfg["ledger_dir"])
    run = led.run_summary(job["id"])
    st = led.stats(job["id"])
    month = led.month_summary()
    model = job.get("plus_model") or st.get("model") or cfg["model"]
    return {"mode": "plus", "model": model, "parts": job.get("plus_parts") or parts_label(cfg),
            "run_usd": run["usd"], "run_cap_usd": float(job.get("plus_run_cap_usd") or cfg["run_cap_usd"]),
            "estimated_usd": run["estimated_usd"], "claude_calls": run["calls_ok"],
            "cache_read_share": run["cache_read_share"], "fallbacks": dict(st.get("fallbacks") or {}),
            "sticky": st.get("sticky") or {}, "month": month["month"], "month_usd": month["usd"],
            "month_cap_usd": float(cfg["month_cap_usd"]), "unavailable": job.get("plus_unavailable")}


def cost_line(job: dict, cfg: dict | None = None, summary: dict | None = None) -> str:
    """The report's cost line, e.g. 'Cost: deep research+ (lead + report on claude-opus-5-5; checks + reading on local
    Qwen): $1.23 of $10.00 for this run (37 Claude calls, cache reads 81 %; 2 fell back to local Qwen: run cap); this
    month $8.40 of $50.00'."""
    s = summary or cost_summary(job, cfg)
    if s["mode"] != "plus":
        return "Cost: local only, $0.00 API"
    month = f"this month {_usd(s['month_usd'])} of {_usd(s['month_cap_usd'])}"
    if s.get("unavailable") and not s["claude_calls"] and not s["run_usd"]:
        return (f"Cost: deep research+ was asked, but the Claude route was not available ({s['unavailable']}): this "
                f"run used local Qwen only, $0.00 API; {month}")
    fb = s["fallbacks"]
    n_fb = sum(int(v) for v in fb.values())
    if not n_fb:
        fbt = "none fell back to local Qwen"
    elif len(fb) == 1:
        fbt = f"{n_fb} fell back to local Qwen: {next(iter(fb))}"
    else:
        fbt = f"{n_fb} fell back to local Qwen: " + ", ".join(f"{k} {v}" for k, v in
                                                             sorted(fb.items(), key=lambda kv: -int(kv[1])))
    share = s["cache_read_share"]
    cr = f"cache reads {round(share * 100)} %" if share is not None else "cache reads -"
    calls = f"{s['claude_calls']} Claude call{'' if s['claude_calls'] == 1 else 's'}"
    est = (f"; {_usd(s['estimated_usd'])} of it charged at the worst case for calls whose usage is unknown"
           if s.get("estimated_usd") else "")
    return (f"Cost: deep research+ ({parts_text(s['parts'], s['model'])}): {_usd(s['run_usd'])} of "
            f"{_usd(s['run_cap_usd'])} for this run ({calls}, {cr}; {fbt}{est}); {month}")
