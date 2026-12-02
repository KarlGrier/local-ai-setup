#!/usr/bin/env python3
"""verbatim_check.py HEADER FUSED_GR_CU - r24 X8: every '// ---- chunk: fused_gr.cu A-B' section between '==== VERBATIM
BEGIN ====' and '==== VERBATIM END ====' of HEADER must be exactly lines A-B of FUSED_GR_CU ('// ---- glue' sections are
the namespace lines around them and are not checked). Exit 0 iff all chunks match."""
import re
import sys

hdr, src = sys.argv[1], sys.argv[2]
h = open(hdr).read().splitlines()
s = open(src).read().splitlines()
b = next(i for i, x in enumerate(h) if "==== VERBATIM BEGIN ====" in x)
e = next(i for i, x in enumerate(h) if "==== VERBATIM END ====" in x)
chunks, cur = [], None
for line in h[b + 1:e]:
    m = re.match(r"// ---- chunk: fused_gr\.cu (\d+)-(\d+)", line)
    if m:
        cur = (int(m.group(1)), int(m.group(2)), [])
        chunks.append(cur)
        continue
    if line.startswith("// ---- glue"):
        cur = None
        continue
    if cur is not None:
        cur[2].append(line)
ok = True
for a, z, body in chunks:
    want = s[a - 1:z]
    same = body == want
    ok &= same
    print(f"fused_gr.cu {a}-{z}: {len(body)} lines {'verbatim' if same else 'DIFFERENT'}")
    if not same:
        for i, (p, q) in enumerate(zip(body, want)):
            if p != q:
                print(f"   first difference at line {a + i}:\n   header: {p}\n   source: {q}")
                break
        else:
            print(f"   length {len(body)} vs {len(want)}")
print("VERBATIM:", "all chunks match" if ok and chunks else "MISMATCH")
sys.exit(0 if ok and chunks else 1)
