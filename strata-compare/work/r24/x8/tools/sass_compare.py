#!/usr/bin/env python3
"""sass_compare.py CUOBJDUMP ENGINE_OBJ TEST_BINARY OUT - r24 X8: proves the test's reference read is the served
code as built. The test binary includes strata-r24diag's fused_gr.cu unchanged; this compares the sm_120 SASS
(instructions AND their encodings) of the 12 fork kernels (gr_down_split_kernel<1..4>, gr_up_fork_kernel<1..8>) in the
test binary with the engine build's own object (strata-r24diag/build/.../fused_gr.cu.o, the served recipe). Only the
anonymous-namespace tag in symbol names may differ (it is derived from the translation unit). Exit 0 iff all 12 are
byte-identical."""
import re
import subprocess
import sys

cuobjdump, obj, binary, out = sys.argv[1:5]
KEY = re.compile(r"2fk(20gr_down_split_kernel|17gr_up_fork_kernel)ILi(\d)EE")
ANON = re.compile(r"_GLOBAL__N__[0-9a-f]+_\d+_\w+?_cu_[0-9a-f]+")


def kernels(path):
    txt = subprocess.run([cuobjdump, "-sass", "-arch", "sm_120", path], capture_output=True, text=True, check=True).stdout
    res, cur = {}, None
    for line in txt.splitlines():
        m = re.match(r"\s*Function : (\S+)", line)
        if m:
            k = KEY.search(m.group(1))
            cur = None
            if k:
                cur = ("down" if "down" in k.group(1) else "up", int(k.group(2)))
                res[cur] = []
            continue
        if cur is None:
            continue
        s = line.strip()
        if not s or s.startswith(".") or s.startswith("...."):
            continue
        s = re.sub(r"^/\*[0-9a-f]{4,}\*/\s*", "", s)       # the address
        s = ANON.sub("ANON", s)
        s = re.sub(r"\s+", " ", s)
        res[cur].append(s)
    return res


a, b = kernels(obj), kernels(binary)
want = [("down", t) for t in range(1, 5)] + [("up", t) for t in range(1, 9)]
ok = True
lines = ["# sm_120 SASS of the fork kernels: engine build object vs the X8 test binary (instructions + encodings)",
         f"# engine object: {obj}", f"# test binary:   {binary}"]
for k in want:
    x, y = a.get(k), b.get(k)
    if x is None or y is None:
        ok = False
        lines.append(f"{k[0]}<{k[1]}>: MISSING in {'the engine object' if x is None else 'the test binary'}")
        continue
    if x == y:
        n_ins = sum(1 for s in x if not s.startswith("/*"))
        lines.append(f"fork {k[0]}<{k[1]}>: identical ({n_ins} instructions, {len(x)} SASS lines)")
    else:
        ok = False
        i = next((i for i, (p, q) in enumerate(zip(x, y)) if p != q), min(len(x), len(y)))
        lines.append(f"fork {k[0]}<{k[1]}>: DIFFERENT at line {i}: engine '{x[i] if i < len(x) else '<end>'}' "
                     f"vs test '{y[i] if i < len(y) else '<end>'}' ({len(x)} vs {len(y)} lines)")
lines.append("RESULT: " + ("all 12 fork kernels byte-identical" if ok else "NOT identical"))
open(out, "w").write("\n".join(lines) + "\n")
print("\n".join(lines))
sys.exit(0 if ok else 1)
