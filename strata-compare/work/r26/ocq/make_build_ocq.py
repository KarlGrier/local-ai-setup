#!/usr/bin/env python3
"""make_build_ocq.py [--check] - 2026-11-30 (Karl 11-30 item 2, backlog AC: "OWN_CPU_QUANT=ON (exactness, then speed)"; his 11-23
rule: "It must be bit-exact against the current pool (fixtures + twin replay), and our CPU-pool patches must carry over. If it
isn't exact, it goes under the NLL + KL rule.").

Writes the two OWN_CPU_QUANT=ON build scripts from the reviewed, already-run OFF scripts (read-only), by counted replacements only:
  results/r26/port/build-r26p0217.sh    -> results/r26/port/build-r26p0217ocq.sh    (P3's served engine, ON: engine-r26p0217s2-ocq)
  results/r26/port/build-r26p0217rr.sh  -> results/r26/port/build-r26p0217rrocq.sh  (the record/replay diag engine, ON:
                                                                                     engine-r26p0217rr-ocq, never served)
Every replacement must match exactly the stated number of times, else nothing is written (exit 1). The same branches, heads,
worktrees and CMake options as the OFF builds, except -DSTRATA_OWN_CPU_QUANT=ON; new build trees, engine folders and log / ctest
folders only (each checked absent before writing, so the scripts' `rm -rf $W/$d` can only remove a tree they made). A new check
after configure: CMakeCache.txt must say STRATA_OWN_CPU_QUANT:BOOL=ON. --check: build both in memory and compare with the files on
disk (exit 0 same, 1 differs / missing); writes nothing. Run with: .venv/bin/python -I -B make_build_ocq.py [--check]
"""
import os
import sys

WS = "/home/USER/ai-speed-testing/strata-compare"
P = WS + "/results/r26/port"
HEAD = """# {name} MODE - 2026-11-30 (Karl 11-30 item 2: backlog AC, OWN_CPU_QUANT=ON on P3, exactness then speed): a copy of
# {src} WRITTEN BY work/r26/ocq/make_build_ocq.py (counted replacements; never edit this file, re-run the generator)
# with -DSTRATA_OWN_CPU_QUANT=ON (the CPU expert pool on the Strata quant layer, engine/src/quant, instead of ggml-cpu's type
# traits) and nothing else changed in the recipe: the same branch, head and worktree as the OFF build ({br}), its own build trees
# ({bd}, {bt}), engine folder ({eng}) and log / ctest folder ({out}). A new check after configure: CMakeCache.txt must say
# STRATA_OWN_CPU_QUANT:BOOL=ON. Run it ONLY under work/r23/nogap-run.sh, as a user unit, one build at a time. Nothing served,
# installed or started. The plan: results/r26/OCQ-PLAN-1130.md.
# --- the original's header:
"""
CACHE_CHECK = ("  grep -q '^STRATA_OWN_CPU_QUANT:BOOL=ON$' $W/$d/CMakeCache.txt || "
               "{ echo \"$d: CMakeCache.txt does not say STRATA_OWN_CPU_QUANT:BOOL=ON\"; return 1; }   # (ocq, 11-30)\n")
WIN_CHECK = ("  grep -q 'windows hold up to 8 rows' $LGD/$d-configure.log || "
             "{ echo \"$d-configure.log does not say 8-row windows\"; return 1; }\n")
SRC_OFF = "STRATA_OWN_CPU_QUANT=OFF (the ggml-cpu pool"
SRC_ON = "STRATA_OWN_CPU_QUANT=ON (the Strata quant layer pool, 11-30 ocq build; the OFF build's words were: the ggml-cpu pool"

JOBS = [
    dict(src="build-r26p0217.sh", dst="build-r26p0217ocq.sh", br="r26-port0217 (worktree strata-r26p0217)",
         usage=("sed -n 2,19p \"$0\"", 19),
         reps=[
             ("E=${PORT_ENGINE:-$WS/engine-r26p0217s2}", "E=${PORT_ENGINE:-$WS/engine-r26p0217s2-ocq}", 1),
             ("O=$WS/results/r26/port0217;", "O=$WS/results/r26/port0217ocq;", 1),
             ("BD=build-r26; BT_D=build-r26-tests\n", "BD=build-r26-ocq; BT_D=build-r26-ocq-tests\n", 1),
             ("LG=$LGD/build-r26p0217-memguard.log", "LG=$LGD/build-r26p0217ocq-memguard.log", 1),
             ("-DSTRATA_OWN_CPU_QUANT=OFF \\\n", "-DSTRATA_OWN_CPU_QUANT=ON \\\n", 1),
             (WIN_CHECK, WIN_CHECK + CACHE_CHECK, 1),
             (SRC_OFF, SRC_ON, 1),
         ],
         new_paths=[WS + "/strata-r26p0217/build-r26-ocq", WS + "/strata-r26p0217/build-r26-ocq-tests",
                    WS + "/engine-r26p0217s2-ocq", WS + "/results/r26/port0217ocq"],
         bd="strata-r26p0217/build-r26-ocq", bt="build-r26-ocq-tests", eng="engine-r26p0217s2-ocq",
         out="results/r26/port0217ocq/"),
    dict(src="build-r26p0217rr.sh", dst="build-r26p0217rrocq.sh", br="r26-port0217-rr (worktree strata-r26p0217rr)",
         usage=("sed -n 2,28p \"$0\"", 28),
         reps=[
             ("E=${PORT_ENGINE:-$WS/engine-r26p0217rr}", "E=${PORT_ENGINE:-$WS/engine-r26p0217rr-ocq}", 1),
             ("O=$WS/results/r26/port0217rr;", "O=$WS/results/r26/port0217rrocq;", 1),
             ("BD=build-rr; BT_D=build-rr-tests\n", "BD=build-rr-ocq; BT_D=build-rr-ocq-tests\n", 1),
             ("LG=$LGD/build-r26p0217rr-memguard.log", "LG=$LGD/build-r26p0217rrocq-memguard.log", 1),
             ("-DSTRATA_OWN_CPU_QUANT=OFF \\\n", "-DSTRATA_OWN_CPU_QUANT=ON \\\n", 1),
             (WIN_CHECK, WIN_CHECK + CACHE_CHECK, 1),
             (SRC_OFF, SRC_ON, 1),
         ],
         new_paths=[WS + "/strata-r26p0217rr/build-rr-ocq", WS + "/strata-r26p0217rr/build-rr-ocq-tests",
                    WS + "/engine-r26p0217rr-ocq", WS + "/results/r26/port0217rrocq"],
         bd="strata-r26p0217rr/build-rr-ocq", bt="build-rr-ocq-tests", eng="engine-r26p0217rr-ocq",
         out="results/r26/port0217rrocq/"),
]


def build(job):
    with open(os.path.join(P, job["src"])) as fh:
        t = fh.read()
    errs = []
    for old, new, n in job["reps"]:
        c = t.count(old)
        if c != n:
            errs.append("%s: %r found %d times, want %d" % (job["src"], old[:70], c, n))
        else:
            t = t.replace(old, new)
    head = HEAD.format(name=job["dst"], src="results/r26/port/" + job["src"], br=job["br"], bd=job["bd"], bt=job["bt"],
                       eng=job["eng"], out=job["out"])
    nl = head.count("\n")
    u_old, u_n = job["usage"]
    if t.count(u_old) != 1:
        errs.append("%s: usage line %r found %d times" % (job["src"], u_old, t.count(u_old)))
    else:
        t = t.replace(u_old, "sed -n 2,%dp \"$0\"" % (u_n + nl))
    if not t.startswith("#!/bin/bash\n"):
        errs.append("%s: no #!/bin/bash first line" % job["src"])
    t = "#!/bin/bash\n" + head + t[len("#!/bin/bash\n"):]
    # what must NOT remain: the OFF switch on the cmake line, the OFF folders
    for bad in ("-DSTRATA_OWN_CPU_QUANT=OFF \\\n", "BD=build-r26;", "BD=build-rr;", "results/r26/port0217;", "results/r26/port0217rr;",
                "engine-r26p0217s2}", "engine-r26p0217rr}"):
        if bad in t:
            errs.append("%s: %r still present" % (job["dst"], bad))
    if t.count("-DSTRATA_OWN_CPU_QUANT=ON \\\n") != 1 or t.count(CACHE_CHECK) != 1:
        errs.append("%s: the ON switch / cache check not exactly once" % job["dst"])
    return t, errs


def main():
    check = sys.argv[1:] == ["--check"]
    if sys.argv[1:] not in ([], ["--check"]):
        print(__doc__)
        return 2
    outs, errs = [], []
    for job in JOBS:
        t, e = build(job)
        errs += e
        outs.append((job, t))
    if errs:
        print("\n".join(errs))
        return 1
    rc = 0
    for job, t in outs:
        dst = os.path.join(P, job["dst"])
        if check:
            same = os.path.exists(dst) and open(dst).read() == t
            print("%s: %s" % (job["dst"], "same" if same else "DIFFERS or missing"))
            rc |= 0 if same else 1
            continue
        if os.path.exists(dst):
            print("%s exists: not overwritten (compare with --check)" % dst)
            return 1
        present = [p for p in job["new_paths"] if os.path.exists(p)]
        if present:
            print("refused: already present %s" % present)
            return 1
        tmp = dst + ".new"
        with open(tmp, "w") as fh:
            fh.write(t)
        os.chmod(tmp, os.stat(os.path.join(P, job["src"])).st_mode & 0o7777)
        os.replace(tmp, dst)
        print("wrote %s (%d lines)" % (dst, t.count("\n")))
    return rc


if __name__ == "__main__":
    sys.exit(main())
