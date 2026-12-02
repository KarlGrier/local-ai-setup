#!/bin/bash
# test_identity.sh - r26 switch prep (2026-11-23): the engine-identity checks after apply_identity_edits.py, tested without
# touching 8080, a gap or any unit (run it under work/r23/nogap-run.sh). Each edited function runs on fake configs in
# scratch/identity/ that name the REAL engines (their sha256 is read, nothing is started):
#   port_gap4.sh   bash -n; SERVED_KNOWN + served_want (end's rule) on configs naming engine-r26p0217s2 (f078f2684360),
#                  engine-r23afetch (153ce47d3ef0), engine-r22p028x (f4c4f654fb24) and engine-r25p0216s2 (not served: refused)
#   boot-resume.sh want_default on the same four (known -> its sha; else unknown-<sha>), bash -n
#   dayone.py      parses; its driver template COMMON (placeholders filled with dummies) passes bash -n and its preflight
#                  accepts SERVED_P3_SHA beside the two old ones
#   served-afetch  bash -n; KNOWN has the three
#   qwenpath.py    the tag watch's served build worked out for P3 (served_config pointed at configs/P028x.json.p3-1123):
#                  the engine's build folder strata-r26p0217/build-r26, the reader's strata-r25p0216/build-vision, the server
#                  root strata-r26p0217/terminal; nothing missing (read only: git, ninja -t, file reads)
set -u
WS=/home/USER/ai-speed-testing/strata-compare; D=$WS/work/r26/switch-p3; T=$D/scratch/identity; PY=$WS/.venv/bin/python
BR=/home/USER/ai/deep-research/staging/post7d/boot-resume.sh
rm -rf $T; mkdir -p $T
F=0; N=0
chk() { N=$((N + 1)); if eval "$2"; then echo "  ok   $1"; else echo "  FAIL $1"; F=1; fi; }
for e in r26p0217s2 r23afetch r22p028x r25p0216s2; do
  mkdir -p $T/$e/configs; echo "{\"exe\": \"$WS/engine-$e/strata\"}" > $T/$e/configs/P028x.json
done
# port_gap4.sh: its SERVED_KNOWN line and served_want, as end uses them
eval "$(grep -E '^SERVED_KNOWN=|^served_want\(\)' $WS/work/r22/port_gap4.sh)"
pg() { local SC=$T/$1 w; w=$(served_want); case " $SERVED_KNOWN " in *" ${w:-none} "*) echo "known $w";; *) echo "refused $w";; esac; }
chk "port_gap4.sh: bash -n" "bash -n $WS/work/r22/port_gap4.sh"
chk "port_gap4.sh end: P3's engine (f078f2684360) known" "[ \"\$(pg r26p0217s2)\" = 'known f078f2684360' ]"
chk "port_gap4.sh end: today's fetch build (153ce47d3ef0) and P028x's engine (f4c4f654fb24) still known (the rollback)" "[ \"\$(pg r23afetch)\" = 'known 153ce47d3ef0' ] && [ \"\$(pg r22p028x)\" = 'known f4c4f654fb24' ]"
chk "port_gap4.sh end: a non-served engine (engine-r25p0216s2) refused" "[[ \"\$(pg r25p0216s2)\" == refused* ]]"
chk "port_gap4.sh: the gate drivers' check (^SERVED_KNOWN=\"...153ce47d3ef0) still matches" "grep -qE '^SERVED_KNOWN=\"[^\"]*153ce47d3ef0' $WS/work/r22/port_gap4.sh"
# boot-resume.sh: want_default
eval "$(grep -E '^want_default\(\)' $BR)"
br() { local SC=$T/$1; want_default; }
chk "boot-resume.sh: bash -n" "bash -n $BR"
chk "boot-resume.sh want_default: f078f2684360 / 153ce47d3ef0 / f4c4f654fb24 known, engine-r25p0216s2 unknown-" "[ \"\$(br r26p0217s2)\" = f078f2684360 ] && [ \"\$(br r23afetch)\" = 153ce47d3ef0 ] && [ \"\$(br r22p028x)\" = f4c4f654fb24 ] && [[ \"\$(br r25p0216s2)\" == unknown-* ]]"
# dayone.py: it parses, its driver template passes bash -n and accepts the three
chk "dayone.py parses" "$PY -I -B -c \"import ast; ast.parse(open('$WS/work/qwen4-kit/dayone.py').read())\""
$PY -I -B - $WS/work/qwen4-kit/dayone.py $T/dayone-common.sh <<'EOF'
import ast, re, sys
src = open(sys.argv[1]).read()
for n in ast.parse(src).body:
    if isinstance(n, ast.Assign) and any(getattr(t, "id", None) == "COMMON" for t in n.targets):
        s = ast.literal_eval(n.value)
        break
open(sys.argv[2], "w").write(re.sub(r"@@[A-Z_0-9]+@@", "dummy", s))
EOF
chk "dayone.py's driver template COMMON: bash -n with its placeholders filled" "bash -n $T/dayone-common.sh"
chk "dayone.py's preflight accepts P028X_SHA, SERVED_AF_SHA and SERVED_P3_SHA=f078f2684360" "grep -q '^SERVED_P3_SHA=f078f2684360' $T/dayone-common.sh && grep -q '= \$SERVED_P3_SHA \]' $T/dayone-common.sh && grep -q '= \$SERVED_AF_SHA \]' $T/dayone-common.sh"
# served-afetch.sh
chk "served-afetch.sh: bash -n, KNOWN has the three" "bash -n $WS/work/r23/afetch-adopt/served-afetch.sh && grep -q '^KNOWN=\"f4c4f654fb24 153ce47d3ef0 f078f2684360\"' $WS/work/r23/afetch-adopt/served-afetch.sh"
# qwenpath.py: the served build worked out for P3
$PY -I -B - <<'EOF' > $T/qwenpath-p3.txt 2>&1
import json, sys
from pathlib import Path
sys.path.insert(0, "/home/USER/ai-speed-testing/strata-compare/work/r22")
import qwenpath as q
p = Path("/home/USER/ai-speed-testing/strata-compare/configs/P028x.json.p3-1123")
q.served_config = lambda: (p, json.loads(p.read_text()))
s = q.served()
print("builds", s["builds"]); print("missing", s["missing"]); print("server_root", s["server_root"])
print("engine_files", len(s["engine"]), "server_modules", len(s["server"]), "cmake", len(s["cmake"]))
EOF
chk "qwenpath.py on P3: the engine build strata-r26p0217/build-r26 and the reader build strata-r25p0216/build-vision found, nothing missing, the server root strata-r26p0217/terminal" "grep -q \"^builds \['strata-r26p0217/build-r26', 'strata-r25p0216/build-vision'\]\" $T/qwenpath-p3.txt && grep -q '^missing \[\]' $T/qwenpath-p3.txt && grep -q '^server_root /home/USER/ai-speed-testing/strata-compare/strata-r26p0217/terminal$' $T/qwenpath-p3.txt"
cat $T/qwenpath-p3.txt | sed 's/^/    /'
echo "test_identity: $N checks, $([ $F = 0 ] && echo 'ALL CHECKS PASSED' || echo 'SOME CHECKS FAILED')"
exit $F
