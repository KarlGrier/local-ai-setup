"""check_testrun.py - what the 0007 test run (testrun.sh: results/fetchfix-1130-s4/, staging/fetchfix/testrun-capture/) shows:
the run's end state, the [FETCH-FIX] events by kind, fetch-guard / error counts, and where the archive label shows up (the
model calls' inputs in the capture, the run's report). COUNTS AND LABEL DATES ONLY - no page text, no URL.
Usage: python3 -I -B check_testrun.py
"""
import collections
import json
import os
import re
import sys

WS = "/home/USER/ai/deep-research"
TAG = sys.argv[1] if len(sys.argv) > 1 else "fetchfix-1130-s4"
RUN = os.path.join(WS, "results", TAG)
CAP = os.path.join(WS, "staging", "fetchfix", "testrun-capture" if TAG == "fetchfix-1130-s4" else "capture-" + TAG)
LABEL = re.compile(r"\[Archived copy from (\d{4}-\d{2}-\d{2}), not the live page; prices, stock and dates may be out of date\]")
KINDS = (("archived copy used", r"\[FETCH-FIX\] archived (copy|PDF) from"), ("no archived copy", r"\[FETCH-FIX\] no archived copy"),
         ("archived copy too old", r"\[FETCH-FIX\] the archived copy of .* days old"),
         ("archive not used (other)", r"\[FETCH-FIX\] (archived copy of .* (not read|not decoded|HTTP)|archived PDF for .* not used|archive lookup)"),
         ("no lookup (private / credentials)", r"\[FETCH-FIX\] no archive lookup"),
         ("text / JSON read", r"\[FETCH-FIX\] .* read as text"), ("429 / 503 retried", r"\[FETCH-FIX\] HTTP \d+: try"),
         ("Retry-After too long", r"\[FETCH-FIX\] HTTP \d+ asks for a longer wait"),
         ("PDF 403 -> browser agent", r"\[FETCH-FIX\] PDF 403 with LDR's agent string"))


def main():
    if not os.path.isdir(RUN):
        print(f"no run folder {RUN}")
        return 1
    s = json.load(open(os.path.join(RUN, "summary.json"))) if os.path.exists(os.path.join(RUN, "summary.json")) else {}
    print("run:", {k: s.get(k) for k in ("final_status", "wall_s", "llm_calls", "report_chars", "min_avail_gb") if k in s})
    for f in ("faulted.json", "search-failed.json", "bench-fail.json", "search-trip.json"):
        if os.path.exists(os.path.join(RUN, f)):
            print("  !", f, "present")
    logs = json.load(open(os.path.join(RUN, "research-logs.json"))) if os.path.exists(os.path.join(RUN, "research-logs.json")) else []
    msgs = [(x.get("log_type"), x.get("message") or "") for x in logs]
    c = collections.Counter()
    for _, m in msgs:
        for name, rx in KINDS:
            if re.search(rx, m):
                c[name] += 1
    print("research log lines:", len(msgs), "| types", dict(collections.Counter(t for t, _ in msgs).most_common(6)))
    print("[FETCH-FIX] events:", dict(c) or "none", "| all [FETCH-FIX] lines:", sum("[FETCH-FIX]" in m for _, m in msgs))
    print("fetches started:", sum("Fetching content from" in m for _, m in msgs), "| [FETCH-GUARD] lines:",
          sum("[FETCH-GUARD]" in m for _, m in msgs), "| Traceback in messages:", sum("Traceback" in m for _, m in msgs))
    ages = collections.Counter(re.search(r"\((\d+) days old\)", m).group(1) for _, m in msgs
                               if re.search(r"\[FETCH-FIX\] archived (copy|PDF) from .*\((\d+) days old\)", m))
    print("archived copies used, age in days:", dict(ages) or "none")
    fetch_logs = [m for _, m in msgs if m.startswith("[FETCH] mode=")]
    with_label = sum(1 for m in fetch_logs if LABEL.search(m.split("[FETCH] summary returned", 1)[-1]))
    print(f"[FETCH] extraction blocks: {len(fetch_logs)}; summaries that carry the label: {with_label}")
    # the capture: every model call's input / output
    files = [os.path.join(dp, f) for dp, _, fs in os.walk(CAP) for f in fs] if os.path.isdir(CAP) else []
    calls_with, dates = 0, collections.Counter()
    for p in files:
        try:
            t = open(p, encoding="utf-8", errors="replace").read()
        except OSError:
            continue
        found = LABEL.findall(t)
        if found:
            calls_with += 1
            dates.update(found)
    print(f"capture: {len(files)} files; files whose text carries the label: {calls_with}; label dates: {dict(dates) or 'none'}")
    for name in ("report.md", os.path.join("deep", "report.md")):
        p = os.path.join(RUN, name)
        if os.path.exists(p):
            t = open(p, encoding="utf-8", errors="replace").read()
            print(f"{name}: {len(t)} chars; the label {len(LABEL.findall(t))}x; 'archived' {t.lower().count('archived')}x")
    return 0


if __name__ == "__main__":
    sys.exit(main())
