#!/usr/bin/env python3
"""make_kldiag2.py SRC DST - writes gap-kldiag2.sh from the reviewed gap-kldiag.sh (11-19 night, the fork hunt)."""
import sys

src, dst = sys.argv[1:3]
s = open(src).read()


def rep(a, b, n=1):
    global s
    c = s.count(a)
    assert c == n, (c, a[:80])
    s = s.replace(a, b)


i = s.index("set -u -o pipefail")
s = '''#!/bin/bash
# gap-kldiag2.sh [--dry-run] - (11-19 night, Karl's item 4: what broke our hyper-connection fork on v0.2.16) does the fork
# break the long40 text check also with OUR v2 prompt kernels on? The v0.2.13 port passed kernel_rule3 with the fork on AND
# v2 on (results/r23/port-0213/gate/kl3-p213.txt); v0.2.16 failed with the fork on and v2 off (stage 1's p215 / kldiag's
# PQ0); gate 2A passed with v2 on and the fork off (P2 = stock bytes). Two arms of the stage-2 engine (engine-r25p0216s2)
# through the same yardstick (work/r22/pf_yardstick.py run CONFIG DIR --set long40), each from gate 2A's P2H config:
#   P2F    P2's env with STRATA_GR_FORK=1 (v2 on): PASS -> the break depends on which prompt kernels ran (a buffer the
#          prompt path shares with the fork); FAIL -> the fork itself is broken on v0.2.16
#   P2FN   P2's env with STRATA_GR_FORK=1 and STRATA_PREFILL_V2=0: the control (should reproduce p215's +0.186)
# After the gap (CPU): kernel_rule2 + kernel_rule3 against gap 8's references, with 2A's P2H (p216h), stage 1's p215 and
# stock S16E beside them, and a byte compare of each arm's logits with p215. Measurements only, nothing switches.
# The safety parts are gap-kldiag.sh's (reviewed 11-19), with the window check of gate 2B's rules (Karl's 11-19 22:30 open
# night counts; any other override keeps weekday 07:00-18:00).
# Output: results/r25/kldiag2-1119/.
''' + s[i:]
rep("GRULES=$WS/work/r25/gate-0216s1/gate0216s1_rules.py", "GRULES=$WS/work/r25/gate-0216s2b/gate0216s2b_rules.py")
rep("GO=$WS/results/r25/gate-0216s1; ST=$GO/configs/ST.json; PH=$GO/configs/PH.json; Y8=$WS/results/r22/gap8/pfy; P215=$GO/pfy/p215\n"
    "S16E=$WS/results/r25/klstock-1119/pfy/s16e",
    "GO=$WS/results/r25/gate-0216s1; G2A=$WS/results/r25/gate-0216s2a; PH=$G2A/configs/P2H.json; Y8=$WS/results/r22/gap8/pfy; "
    "P215=$GO/pfy/p215\nS16E=$WS/results/r25/klstock-1119/pfy/s16e; P216H=$G2A/pfy/p216")
rep("O=$WS/results/r25/kldiag-1119; CF=$O/configs; Y=$O/pfy; S=$O/summary.txt; PIDF=$WS/tmp/kldiag.pid",
    "O=$WS/results/r25/kldiag2-1119; CF=$O/configs; Y=$O/pfy; S=$O/summary.txt; PIDF=$WS/tmp/kldiag2.pid")
rep('ARMS="PSW0 PF0 PQ0"', 'ARMS="P2F P2FN"')
rep("WORST=$(( (3 * (ARM_LIM_S + 30) + 59) / 60 + 20 ))", "WORST=$(( (2 * (ARM_LIM_S + 30) + 59) / 60 + 20 ))")
rep('ENGS="$WS/engine-r25p0216/strata"', 'ENGS="$WS/engine-r25p0216s2/strata"')
rep('"kldiag gap: 8080 NOT back"', '"kldiag2 gap: 8080 NOT back"')
rep("kldiag-after", "kldiag2-after")
rep("kldiag-pre", "kldiag2-pre")
rep("kldiag-$lc", "kldiag2-$lc", 2)
rep('refuse "another gap-kldiag.sh runs', 'refuse "another gap-kldiag2.sh runs')
rep("the port's engine with our switches off, on long40", "the fork on with v2 on / off, on long40")
rep('say "gap-kldiag.sh $(', 'say "gap-kldiag2.sh $(')
rep("for u in build-v0216stockdef build-v0216stock build-r25p0216 gate0216s1 klstock; do",
    "for u in build-r25p0216s2 build-r25p0216s2t build-r25p0216rr build-r25p0216rr-tests gate0216s2a gate0216s2b klstock kldiag; do")
rep("for e in engine-r25p0216; do", "for e in engine-r25p0216s2; do")
rep('''[ "$(cut -c1-12 $WS/engine-r25p0216/SHA256)" = 9e4ace6cd6d3 ] || refuse "engine-r25p0216 is not stage 1's engine (9e4ace6cd6d3)"''',
    '''[ "$(cut -c1-12 $WS/engine-r25p0216s2/SHA256)" = f2a94d8c83a9 ] || refuse "engine-r25p0216s2 is not stage 2's engine (f2a94d8c83a9)"
[ -f $P216H/index.json ] || refuse "gate 2A's P2H long40 run is missing ($P216H)"''')
rep('''[ -f $ST ] && [ -f $PH ] || refuse "the stage-1 gate's ST / PH config is missing"''',
    '''[ -f $PH ] || refuse "gate 2A's P2H config is missing ($PH)"''')
a = s.index("$P -I - $PH $ST $CF $WS <<'EOF'")
b = s.index("EOF\n", a) + 4
s = s[:a] + '''$P -I - $PH $CF $WS <<'EOF' | tee -a $S || refuse "the arm configs could not be made"
import json, sys
ph, cf, ws = sys.argv[1:4]
c = json.load(open(ph))
assert c["exe"] == f"{ws}/engine-r25p0216s2/strata", c["exe"]
assert c["env"].get("STRATA_GR_FORK") == "0" and c["env"].get("STRATA_PREFILL_V2") == "1", "P2H is not gate 2A's (fork 0, v2 1)"
def arm(name, env, what):
    d = json.loads(json.dumps(c)); d["env"] = env
    d["log"] = f"{ws}/results/r25/kldiag2-1119/engine-{name}.log"
    d["_comment_kldiag2"] = f"gap-kldiag2.sh arm {name} (11-19 night): gate 2A's P2H config, {what}"
    json.dump(d, open(f"{cf}/{name}.json", "w"), indent=2)
    print(f"config {name}: engine-r25p0216s2, {len(env)} env keys, GR_FORK={env.get('STRATA_GR_FORK')} PREFILL_V2={env.get('STRATA_PREFILL_V2')}")
e = dict(c["env"]); e["STRATA_GR_FORK"] = "1"; arm("P2F", e, "STRATA_GR_FORK=1 (v2 on)")
e = dict(c["env"]); e["STRATA_GR_FORK"] = "1"; e["STRATA_PREFILL_V2"] = "0"; arm("P2FN", e, "STRATA_GR_FORK=1 and STRATA_PREFILL_V2=0 (the control)")
EOF
''' + s[b:]
rep("[ -e $Y/s16e ] || ln -s $S16E $Y/s16e\n", "[ -e $Y/s16e ] || ln -s $S16E $Y/s16e\n[ -e $Y/p216h ] || ln -s $P216H $Y/p216h\n")
rep("cands=$(for a in psw0 pf0 pq0; do [ -f $Y/$a/index.json ] && printf '%s,' $a; done)p215,s16e",
    "cands=$(for a in p2f p2fn; do [ -f $Y/$a/index.json ] && printf '%s,' $a; done)p216h,p215,s16e")
rep("grep -E '^(psw0|pf0|pq0|p215|s16e) '", "grep -E '^(p2f|p2fn|p216h|p215|s16e) '")
rep("--cands psw0,pf0,pq0,p215,s16e", "--cands p2f,p2fn,p216h,p215,s16e")
rep("cat $O/kl3.txt | tee -a $S", '''cat $O/kl3.txt | tee -a $S
for a in p2f p2fn; do
  [ -f $Y/$a/index.json ] || continue
  nd=0; nf=0; for f in $Y/$a/first.*; do nf=$((nf+1)); cmp -s $f $P215/$(basename $f) || nd=$((nd+1)); done
  say "bytes: $a vs stage 1's p215: $nd of $nf first-token logit files differ"
done''')
rep("3 arms + their kills + begin / end / checks; 76 at 1080", "2 arms + their kills + begin / end / checks; 57 at 1080")
rep('$WORST min must end before 18:00 on a weekday)', '$WORST min must end inside the window: weekday 07:00-18:00 or Karl\'s 11-19 open night)')
rep('"kldiag (11-19): the port\'s engine with our switches off on long40, measurements only"',
    '"kldiag2 (11-20 night, the fork hunt): the fork on with v2 on / off on long40, measurements only"')
rep("#          prompt path shares with the fork); FAIL -> the fork itself is broken on v0.2.16",
    "#          prompt path shares with the fork: v2's math is bit-identical (2A), so a PASS here points at a layout / ordering\n"
    "#          side effect - its group scratch is 64 bytes larger - not the kernels); FAIL -> the fork itself is broken on v0.2.16")
open(dst, "w").write(s)
print("ok")
