#!/usr/bin/python3 -I
"""workwin.py - Karl's working hours (2026-11-13), the one place gap starters and Claude ask "may work start now?".

Rules (local time):
  - Weekdays Mon-Fri: active 07:00-18:00 (desk work + gaps). 18:00-07:00 paused: no new gaps, no new desk work.
  - Saturday/Sunday: paused all day unless Karl opened a window by message ("resume until 4 PM", "resume until I say
    stop") or pressed "Run GPU work tonight".
  - Any message from Karl overrides the day ("pause today", "pause now", "run until 8 tonight").
  - "Run GPU work tonight" (the icon) = a NIGHT window: only reviewed + ready gaps, back to back, until 07:00; no desk
    work.
  - A gap may start only if it will finish (its worst-case minutes) before the window ends. A running step may finish.
  - Pause research / Resume research (app menu) keep working on their own (port_gap4 waits on them).

State: /home/USER/ai-speed-testing/strata-compare/tmp/work-window.json = a list of overrides
  {"day": "YYYY-MM-DD", "mode": "until" | "open" | "pause" | "night", "start": epoch, "end": epoch-or-null, "why": text}
  The newest override whose [start, end) contains now wins; otherwise the default rule for the day applies.
  (11-16 fix) An override with no end ("open", "until I say stop") ends where the next override begins: any later
  override (a pause, a night window, a new window) is the "stop", so an old open window can never come back after a
  later override has run out (before: Sat's open window came back on Mon after its pause ended).

Commands:
  status                      one line: work/gaps allowed now, until when, and why
  may-start MINUTES [--gpu]   exit 0 if a gap of MINUTES may start now (it ends before the window), else 2 + reason
  desk-ok                     exit 0 if desk work may start now (not in a night window, not paused), else 2
  set until HH:MM [WHY]       open a window from now until HH:MM today (or tomorrow if HH:MM is already past)
  set open [WHY]              open a window from now with no end ("until I say stop")
  set pause [WHY]             pause from now for the rest of the day (the default rule comes back tomorrow)
  set night [WHY]             a night window for ready GPU work only, from now until 07:00 next morning
  clear                       drop today's overrides (back to the default rule; an older open window stays ended)
  selftest
"""
import datetime as dt, json, os, sys, tempfile

STATE = "/home/USER/ai-speed-testing/strata-compare/tmp/work-window.json"
DAY_START, DAY_END = dt.time(7, 0), dt.time(18, 0)


def now():
    t = os.environ.get("WORKWIN_NOW")          # tests only: "YYYY-MM-DD HH:MM"
    return dt.datetime.strptime(t, "%Y-%m-%d %H:%M") if t else dt.datetime.now().replace(microsecond=0)


def load(path=None):
    try:
        with open(path or os.environ.get("WORKWIN_STATE", STATE), encoding="utf-8") as f:
            v = json.load(f)
        return v if isinstance(v, list) else []
    except (OSError, ValueError):
        return []


def save(items, path=None):
    p = path or os.environ.get("WORKWIN_STATE", STATE)
    os.makedirs(os.path.dirname(p), exist_ok=True)
    fd, tmp = tempfile.mkstemp(dir=os.path.dirname(p), prefix=".work-window.")
    with os.fdopen(fd, "w", encoding="utf-8") as f:
        json.dump(items[-50:], f, indent=1)
    os.replace(tmp, p)


def window(t, items):
    """(kind, end) for time t: kind in work / night / paused; end = datetime or None (open)."""
    ts = t.timestamp()
    starts = sorted(o.get("start", 0) for o in items)

    def end_of(o):                 # (11-16) an open-ended override ends at the next override's start
        if o.get("end") is not None:
            return o["end"]
        later = [x for x in starts if x > o.get("start", 0)]
        return later[0] if later else None
    live = [o for o in items if o.get("start", 0) <= ts and (end_of(o) is None or ts < end_of(o))]
    if live:
        o = max(live, key=lambda o: o.get("start", 0))
        end = dt.datetime.fromtimestamp(end_of(o)) if end_of(o) is not None else None
        kind = {"until": "work", "open": "work", "night": "night", "pause": "paused"}.get(o.get("mode"), "paused")
        return kind, end, o.get("why") or o.get("mode")
    if t.weekday() < 5 and DAY_START <= t.time() < DAY_END:
        return "work", dt.datetime.combine(t.date(), DAY_END), "weekday hours 07:00-18:00"
    if t.weekday() < 5:
        nxt = t.date() if t.time() < DAY_START else t.date() + dt.timedelta(days=1)
        return "paused", None, "weekday pause 18:00-07:00 (resumes %s 07:00)" % nxt.strftime("%a")
    return "paused", None, "weekend: paused unless Karl opens a window"


def may_start(minutes, t, items):
    kind, end, why = window(t, items)
    if kind == "paused":
        return False, "paused: %s" % why
    if end is not None and t + dt.timedelta(minutes=minutes) > end:
        return False, "a %d-min gap would end after the window (%s, until %s)" % (minutes, why, end.strftime("%a %H:%M"))
    return True, "%s window (%s)%s" % (kind, why, "" if end is None else ", until " + end.strftime("%a %H:%M"))


def cmd_set(mode, arg, why, t, items):
    s = t.timestamp()
    if mode == "until":
        hh, mm = map(int, arg.split(":"))
        e = dt.datetime.combine(t.date(), dt.time(hh, mm))
        if e <= t:
            e += dt.timedelta(days=1)
        end = e.timestamp()
    elif mode == "open":
        end = None
    elif mode == "pause":
        end = dt.datetime.combine(t.date() + dt.timedelta(days=1), dt.time(0, 0)).timestamp()
        if t.weekday() < 5 or t.weekday() == 6:     # a weekday pause lasts the day; the next day's rule then applies
            pass
    elif mode == "night":
        end = dt.datetime.combine(t.date() + (dt.timedelta(days=1) if t.time() >= DAY_START else dt.timedelta()),
                                  DAY_START).timestamp()
    else:
        raise SystemExit("usage: set until HH:MM | open | pause | night [WHY]")
    items.append({"day": t.strftime("%Y-%m-%d"), "mode": mode, "start": s, "end": end, "why": why or mode})
    return items


def cmd_clear(t, items):
    """drop today's overrides (back to the default rule). (review 11-16) An older open-ended override is ended first - at
    the next override's start, or now if it is still live - so dropping today's can never bring it back."""
    day = t.strftime("%Y-%m-%d")
    starts = sorted(o.get("start", 0) for o in items)
    out = []
    for o in items:
        if o.get("day") == day:
            continue
        if o.get("end") is None:
            later = [x for x in starts if x > o.get("start", 0)]
            o = dict(o, end=later[0] if later else t.timestamp())
        out.append(o)
    return out


def selftest():
    bad = 0
    def chk(name, cond):
        nonlocal bad
        if not cond:
            bad += 1; print("FAIL", name)
    f = lambda s: dt.datetime.strptime(s, "%Y-%m-%d %H:%M")
    # 2026-11-13 is a Friday, 11-14 Saturday, 11-16 Monday
    chk("weekday 10:00 work", window(f("2026-11-13 10:00"), [])[0] == "work")
    chk("weekday 18:30 paused", window(f("2026-11-13 18:30"), [])[0] == "paused")
    chk("weekday 06:59 paused", window(f("2026-11-16 06:59"), [])[0] == "paused")
    chk("saturday 10:00 paused", window(f("2026-11-14 10:00"), [])[0] == "paused")
    chk("40-min gap at 17:30 refused", not may_start(40, f("2026-11-13 17:30"), [])[0])
    chk("40-min gap at 17:10 ok (ends 17:50)", may_start(40, f("2026-11-13 17:10"), [])[0])
    chk("40-min gap at 17:20 refused", not may_start(41, f("2026-11-13 17:20"), [])[0])
    chk("40-min gap at 17:00 ok", may_start(40, f("2026-11-13 17:00"), [])[0])
    it = cmd_set("until", "16:00", "resume until 4 PM", f("2026-11-14 09:00"), [])
    chk("sat window 15:00 work", window(f("2026-11-14 15:00"), it)[0] == "work")
    chk("sat window 16:00 ended", window(f("2026-11-14 16:00"), it)[0] == "paused")
    chk("sat 70-min gap at 15:00 refused", not may_start(70, f("2026-11-14 15:00"), it)[0])
    it = cmd_set("pause", "", "pause now", f("2026-11-13 11:00"), [])
    chk("weekday pause now", window(f("2026-11-13 12:00"), it)[0] == "paused")
    chk("weekday pause ends next day", window(f("2026-11-16 08:00"), it)[0] == "work")
    it = cmd_set("night", "", "Run GPU work tonight", f("2026-11-13 21:00"), [])
    chk("night window 23:00", window(f("2026-11-13 23:00"), it)[0] == "night")
    chk("night 80-min gap at 05:30 ok", may_start(80, f("2026-11-14 05:30"), it)[0])
    chk("night 100-min gap at 05:30 refused", not may_start(100, f("2026-11-14 05:30"), it)[0])
    chk("night ends 07:00 (sat -> paused)", window(f("2026-11-14 07:00"), it)[0] == "paused")
    it = cmd_set("until", "20:00", "run until 8 tonight", f("2026-11-13 17:00"), [])
    chk("run until 8: 60-min gap at 18:30 ok", may_start(60, f("2026-11-13 18:30"), it)[0])
    it = cmd_set("open", "", "resume until I say stop", f("2026-11-15 10:00"), [])
    chk("open window sunday 22:00", window(f("2026-11-15 22:00"), it)[0] == "work")
    it = cmd_set("pause", "", "stop", f("2026-11-15 22:30"), it)
    chk("pause after open", window(f("2026-11-15 22:40"), it)[0] == "paused")
    # (11-16) the bug: an open window, then a pause that runs out at midnight -> the open window must NOT come back
    chk("open window stays ended after the pause runs out (Mon 18:30 paused)",
        window(f("2026-11-16 18:30"), it)[0] == "paused")
    chk("... and Mon 10:00 is the weekday rule (work until 18:00)",
        window(f("2026-11-16 10:00"), it)[:2] == ("work", f("2026-11-16 18:00")))
    it2 = cmd_set("open", "", "Sat window", f("2026-11-14 16:08"), [])
    it2 = cmd_set("pause", "", "item done", f("2026-11-14 16:49"), it2)
    it2 = cmd_set("open", "", "Sat evening item", f("2026-11-14 20:39"), it2)
    it2 = cmd_set("pause", "", "evening item done", f("2026-11-14 21:41"), it2)
    it2 = cmd_set("night", "", "Run GPU work tonight", f("2026-11-15 23:18"), it2)
    chk("11-14/15 replay: Sat 17:00 paused", window(f("2026-11-14 17:00"), it2)[0] == "paused")
    chk("11-14/15 replay: Sun 12:00 paused (weekend)", window(f("2026-11-15 12:00"), it2)[0] == "paused")
    chk("11-14/15 replay: Sun 23:30 night", window(f("2026-11-15 23:30"), it2)[0] == "night")
    chk("11-14/15 replay: Mon 07:34 work until 18:00", window(f("2026-11-16 07:34"), it2)[:2] == ("work", f("2026-11-16 18:00")))
    chk("11-14/15 replay: Mon 18:30 paused", window(f("2026-11-16 18:30"), it2)[0] == "paused")
    # (review 11-16) clear must not bring an old open window back; a night window ends an open one
    it3 = cmd_set("open", "", "Sat open", f("2026-11-14 10:00"), [])
    it3 = cmd_set("pause", "", "pause now", f("2026-11-16 11:00"), it3)
    it3 = cmd_clear(f("2026-11-16 11:30"), it3)
    chk("clear after a pause that ended an old open window: Mon 19:00 paused", window(f("2026-11-16 19:00"), it3)[0] == "paused")
    chk("... and a 600-min gap at Mon 12:00 is refused (the weekday window ends 18:00)", not may_start(600, f("2026-11-16 12:00"), it3)[0])
    it4 = cmd_clear(f("2026-11-16 09:00"), cmd_set("open", "", "Sun open", f("2026-11-15 10:00"), []))
    chk("clear while an older open window is still live ends it (back to the default rule): Mon 19:00 paused",
        window(f("2026-11-16 19:00"), it4)[0] == "paused")
    it5 = cmd_set("open", "", "Fri open", f("2026-11-13 10:00"), [])
    it5 = cmd_set("night", "", "Run GPU work tonight", f("2026-11-13 21:00"), it5)
    chk("night window during an open one: Fri 23:00 night", window(f("2026-11-13 23:00"), it5)[0] == "night")
    chk("... Sat 08:00 paused (the open window ended at the night window's start)", window(f("2026-11-14 08:00"), it5)[0] == "paused")
    chk("an open window with nothing after it stays open (until I say stop)",
        window(f("2026-11-20 03:00"), cmd_set("open", "", "x", f("2026-11-19 10:00"), []))[0] == "work")
    print("workwin selftest: %d failure(s)" % bad)
    return 1 if bad else 0


def main(a):
    if not a:
        print(__doc__); return 2
    t, items = now(), load()
    if a[0] == "status":
        kind, end, why = window(t, items)
        print("%s: %s%s (%s)" % (t.strftime("%a %H:%M"), {"work": "WORK (desk + gaps)", "night": "NIGHT (ready gaps only)",
              "paused": "PAUSED"}[kind], "" if end is None else " until " + end.strftime("%a %H:%M"), why)); return 0
    if a[0] == "may-start" and len(a) >= 2:
        ok, why = may_start(int(float(a[1])), t, items)
        print(("ok: " if ok else "wait: ") + why); return 0 if ok else 2
    if a[0] == "desk-ok":
        kind, end, why = window(t, items)
        print(("ok: " if kind == "work" else "wait: ") + why); return 0 if kind == "work" else 2
    if a[0] == "set" and len(a) >= 2:
        mode = a[1]; arg = a[2] if mode == "until" and len(a) >= 3 else ""
        why = " ".join(a[3:] if mode == "until" else a[2:])
        save(cmd_set(mode, arg, why, t, items)); return main(["status"])
    if a[0] == "clear":
        save(cmd_clear(t, items)); return main(["status"])
    if a[0] == "selftest":
        return selftest()
    print(__doc__); return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
