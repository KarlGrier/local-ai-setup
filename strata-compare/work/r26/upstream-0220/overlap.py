#!/usr/bin/env python3
"""Desk estimate: where our 39 commits (v0.2.17..r26-port0217) and upstream (v0.2.17..v0.2.20) touch the same lines.

Both diffs are taken against v0.2.17 with -U0, so every hunk's old-side range is in v0.2.17 coordinates.  For each file
changed on both sides it reports overlapping hunks (old ranges intersect), adjacent ones (within ADJ lines: a likely
textual conflict) and near ones (within NEAR lines: read when re-fitting), then maps each of our hunks to the port commit(s)
that touched those lines (git log -L would be slow; we use per-commit -U0 diffs placed by blame of the port tree instead:
git blame --porcelain on the port's file for the new-side lines of the hunk).  Read-only: git diff / git log / git blame.
"""
import collections
import re
import subprocess
import sys

REPO = "/home/USER/ai-speed-testing/strata-compare/strata"
BASE, UP, PORT = "v0.2.17", "v0.2.20", "r26-port0217"
ADJ, NEAR = 3, 30


def git(*a):
    return subprocess.run(["git", "-C", REPO, *a], check=True, capture_output=True, text=True, errors="replace").stdout


def hunks(a, b, paths=None):
    out = collections.defaultdict(list)   # file -> [(old_start, old_len, new_start, new_len, added, removed)]
    args = ["diff", "-U0", "--no-color", "--no-renames", a, b]
    if paths:
        args += ["--", *paths]
    cur = None
    h = None
    for line in git(*args).splitlines():
        if line.startswith("diff --git "):
            cur = line.split(" b/", 1)[1]
            h = None
        elif line.startswith("@@"):
            m = re.match(r"@@ -(\d+)(?:,(\d+))? \+(\d+)(?:,(\d+))? @@", line)
            os_, ol, ns, nl = int(m[1]), int(m[2] or 1), int(m[3]), int(m[4] or 1)
            h = [os_, ol, ns, nl, 0, 0]
            out[cur].append(h)
        elif h is not None and line.startswith("+") and not line.startswith("+++"):
            h[4] += 1
        elif h is not None and line.startswith("-") and not line.startswith("---"):
            h[5] += 1
    return out


def old_span(h):
    s, l = h[0], h[1]
    return (s, s + max(l, 1) - 1) if l > 0 else (s, s)   # l == 0: a pure insertion after line s


def gap(a, b):
    (a0, a1), (b0, b1) = a, b
    if a1 < b0:
        return b0 - a1
    if b1 < a0:
        return a0 - b1
    return 0


def blame_commits(path, ns, nl):
    if nl <= 0:
        return set()
    try:
        txt = git("blame", "--porcelain", "-L", f"{ns},{ns + nl - 1}", PORT, "--", path)
    except subprocess.CalledProcessError:
        return set()
    shas = set()
    for line in txt.splitlines():
        m = re.match(r"^([0-9a-f]{40}) \d+ \d+", line)
        if m:
            shas.add(m[1][:9])
    return shas


def main():
    ours = hunks(BASE, PORT)
    files = sorted(ours)
    up = hunks(BASE, UP, files)
    port_shas = {s[:9]: n + 1 for n, s in enumerate(git("rev-list", "--reverse", f"{BASE}..{PORT}").split())}
    subj = {l.split(" ", 1)[0][:9]: l.split(" ", 1)[1] for l in git("log", "--format=%H %s", f"{BASE}..{PORT}").splitlines()}
    print(f"files changed by our {len(port_shas)} commits: {len(files)}; also changed upstream {BASE}..{UP}: "
          f"{sum(1 for f in files if f in up)}")
    by_commit = collections.defaultdict(lambda: collections.Counter())
    rows = []
    for f in files:
        uh = up.get(f, [])
        up_lines = sum(h[4] + h[5] for h in uh)
        cls = collections.Counter()
        for h in ours[f]:
            sp = old_span(h)
            d = min((gap(sp, old_span(u)) for u in uh), default=None)
            k = "none" if d is None or d > NEAR else ("overlap" if d == 0 else ("adjacent" if d <= ADJ else "near"))
            cls[k] += 1
            for c in blame_commits(f, h[2], h[3]) or {"(removal only)"}:
                if c in port_shas or c == "(removal only)":
                    by_commit[c][k] += 1
        rows.append((f, len(ours[f]), up_lines, cls))
    print("\nper file (our hunks; upstream changed lines in that file; our hunks by distance to the nearest upstream hunk):")
    for f, n, ul, cls in rows:
        if ul == 0:
            continue
        print(f"  {f}: ours {n} hunks, upstream {ul} lines | overlap {cls['overlap']} adjacent {cls['adjacent']} "
              f"near {cls['near']} clear {cls['none']}")
    untouched = [f for f, n, ul, cls in rows if ul == 0]
    print(f"\nfiles of ours upstream did not touch: {len(untouched)}")
    print("\nper port commit (our hunks by distance; a commit's hunk is counted by blame of its lines in the port tree):")
    for c, n in sorted(port_shas.items(), key=lambda x: x[1]):
        k = by_commit.get(c, collections.Counter())
        print(f"  {n:2d} {c} ov {k['overlap']:2d} adj {k['adjacent']:2d} near {k['near']:2d} clear {k['none']:3d}  {subj.get(c, '')[:90]}")
    if by_commit.get("(removal only)"):
        print("  (hunks that only remove lines: " + str(dict(by_commit["(removal only)"])) + ")")


if __name__ == "__main__":
    sys.exit(main())


def detail():
    """The overlapping / adjacent pairs: our hunk's v0.2.17 span, the upstream hunk's span and its first changed lines."""
    ours = hunks(BASE, PORT)
    up = hunks(BASE, UP, sorted(ours))
    updiff = {}
    for f in sorted(ours):
        for h in ours[f]:
            sp = old_span(h)
            for u in up.get(f, []):
                g = gap(sp, old_span(u))
                if g <= ADJ:
                    if f not in updiff:
                        updiff[f] = git("diff", "-U0", "--no-color", BASE, UP, "--", f).splitlines()
                    lines, take = [], False
                    for l in updiff[f]:
                        if l.startswith("@@"):
                            m = re.match(r"@@ -(\d+)(?:,(\d+))?", l)
                            take = int(m[1]) == u[0]
                            continue
                        if take and (l.startswith("+") or l.startswith("-")) and not l.startswith(("+++", "---")):
                            lines.append(l[:150])
                        if len(lines) >= 4:
                            break
                    c = blame_commits(f, h[2], h[3])
                    print(f"{f}: ours v0.2.17:{sp[0]}-{sp[1]} (+{h[4]}/-{h[5]}, {','.join(sorted(c)) or 'removal'}) "
                          f"{'OVERLAP' if g == 0 else 'adjacent ' + str(g)} upstream v0.2.17:{old_span(u)[0]}-{old_span(u)[1]} (+{u[4]}/-{u[5]})")
                    for l in lines:
                        print("      " + l)
