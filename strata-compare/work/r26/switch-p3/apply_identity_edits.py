#!/usr/bin/env python3
"""apply_identity_edits.py - r26 switch prep (2026-11-23): THE ENGINE-IDENTITY CHECKS LEARN P3's ENGINE f078f2684360
(engine-r26p0217s2, P3 = results/r26/port0217/r26-port0217-p3.json), as on 11-09 for the fetch build. Each change ADDS the
sha to a list of accepted served builds; the old two (f4c4f654fb24 P028x's engine-r22p028x, 153ce47d3ef0 the fetch build
engine-r23afetch, today's daily) stay accepted for the rollback. Each check still wants "the engine configs/P028x.json
names", so before the switch nothing changes (configs/P028x.json names 153ce47d3ef0); the new sha only matters once P3 is
in place. Every edit is counted (it must apply exactly once), every file's sha256 is asserted first, a .before-p3 copy is
kept (cp -p), and the new file replaces the old by rename (a new inode: a running bash keeps reading the old one; the mode
kept, +x included).

  apply_identity_edits.py check     what it would change (nothing written)
  apply_identity_edits.py apply     writes the four files (refuses when a file is not the sha it was written for, or a
                                    .before-p3 copy is already there and differs from the file - run once)
  apply_identity_edits.py undo      puts the four .before-p3 copies back (rename; the edited files kept as .p3-edited)
"""
import hashlib
import os
import shutil
import sys
from pathlib import Path

WS = Path("/home/USER/ai-speed-testing/strata-compare")
DR = Path("/home/USER/ai/deep-research")
P3_SHA = "f078f2684360"
NOTE = "11-23 (Karl approved P3 as the daily; the switch by work/r26/switch-p3/served-p3.sh)"

EDITS = {
    WS / "work/r22/port_gap4.sh": ("18456d4f1599", [
        ('SERVED_KNOWN="f4c4f654fb24 153ce47d3ef0"\n',
         f'# {NOTE}: + P3\'s engine-r26p0217s2 {P3_SHA}\n'
         f'# (r26-port0217 = v0.2.17 + 39); the two above stay accepted for the rollback (served-p3.sh p028x)\n'
         f'SERVED_KNOWN="f4c4f654fb24 153ce47d3ef0 {P3_SHA}"\n'),
    ]),
    WS / "work/qwen4-kit/dayone.py": ("6b910059fa46", [
        ("SERVED_AF_SHA=153ce47d3ef0   # 11-09 (Karl: ADAPT_FETCH=2 daily): 8080 may run P028x on the fetch build engine-r23afetch\n",
         "SERVED_AF_SHA=153ce47d3ef0   # 11-09 (Karl: ADAPT_FETCH=2 daily): 8080 may run P028x on the fetch build engine-r23afetch\n"
         f"SERVED_P3_SHA={P3_SHA}   # {NOTE}: 8080 may run P3 (engine-r26p0217s2)\n"),
        ('        strata|strata-host) [ "$(sha12 /proc/$p/exe 2> /dev/null)" = $P028X_SHA ] || [ "$(sha12 /proc/$p/exe 2> /dev/null)" = $SERVED_AF_SHA ] \\\n',
         '        strata|strata-host) [ "$(sha12 /proc/$p/exe 2> /dev/null)" = $P028X_SHA ] || [ "$(sha12 /proc/$p/exe 2> /dev/null)" = $SERVED_AF_SHA ] \\\n'
         '          || [ "$(sha12 /proc/$p/exe 2> /dev/null)" = $SERVED_P3_SHA ] \\\n'),
    ]),
    DR / "staging/post7d/boot-resume.sh": ("b1e367eb6ed8", [
        ('case " f4c4f654fb24 153ce47d3ef0 " in *" $s "*) echo "$s";; *) echo "unknown-$s";; esac; }\n',
         f'case " f4c4f654fb24 153ce47d3ef0 {P3_SHA} " in *" $s "*) echo "$s";; *) echo "unknown-$s";; esac; }}\n'),
        ("# must be a known served build (P028x's engine-r22p028x f4c4f654fb24, or the fetch build engine-r23afetch 153ce47d3ef0)\n",
         "# must be a known served build (P028x's engine-r22p028x f4c4f654fb24, or the fetch build engine-r23afetch 153ce47d3ef0)\n"
         f"# {NOTE}: or P3's engine-r26p0217s2 {P3_SHA}; the two above stay accepted for the rollback\n"),
    ]),
    WS / "work/r23/afetch-adopt/served-afetch.sh": ("033be80e3986", [
        ('KNOWN="f4c4f654fb24 153ce47d3ef0"   # P028x\'s engine-r22p028x, the fetch build engine-r23afetch\n',
         f'KNOWN="f4c4f654fb24 153ce47d3ef0 {P3_SHA}"   # P028x\'s engine-r22p028x, the fetch build engine-r23afetch, P3\'s engine-r26p0217s2 ({NOTE})\n'),
    ]),
}


def sha12(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()[:12]


def plan():
    out, bad = {}, []
    for f, (want, eds) in EDITS.items():
        if not f.exists():
            bad.append(f"{f}: missing")
            continue
        got = sha12(f)
        t = f.read_text()
        if got != want:
            if all(t.count(new) == 1 for _, new in eds) and f.with_name(f.name + ".before-p3").exists():
                out[f] = None              # already applied
                continue
            bad.append(f"{f}: sha {got}, not the {want} these edits were written for")
            continue
        for old, new in eds:
            if t.count(old) != 1:
                bad.append(f"{f}: an edit applies {t.count(old)} times, not once: {old[:80]!r}")
                break
            t = t.replace(old, new)
        else:
            out[f] = t
    return out, bad


def main(argv):
    cmd = argv[0] if argv else "check"
    if cmd == "undo":
        for f in EDITS:
            b = f.with_name(f.name + ".before-p3")
            if b.exists():
                shutil.copy2(f, f.with_name(f.name + ".p3-edited"))
                os.replace(b, f)
                print(f"undone: {f} <- {b.name} (the edited file kept as {f.name}.p3-edited)")
        return 0
    out, bad = plan()
    for x in bad:
        print("REFUSED: " + x)
    if bad:
        return 1
    for f, t in out.items():
        if t is None:
            print(f"{f}: already applied ({sha12(f)})")
            continue
        n = sum(1 for _ in EDITS[f][1])
        print(f"{f}: {EDITS[f][0]} -> {hashlib.sha256(t.encode()).hexdigest()[:12]} ({n} counted edit(s))")
    if cmd != "apply":
        print("check: nothing written")
        return 0
    for f, t in out.items():
        if t is None:
            continue
        b = f.with_name(f.name + ".before-p3")
        if b.exists():
            print(f"REFUSED: {b} exists already")
            return 1
        shutil.copy2(f, b)                       # (cp -p)
        tmp = f.with_name(f.name + ".p3-new")
        tmp.write_text(t)
        os.chmod(tmp, f.stat().st_mode & 0o7777)
        os.replace(tmp, f)                       # a new inode: a running reader keeps the old one
        print(f"applied: {f} (backup {b.name}, mode {oct(f.stat().st_mode & 0o777)})")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
