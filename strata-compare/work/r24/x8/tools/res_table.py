#!/usr/bin/env python3
"""res_table.py CUOBJDUMP CUFILT BINARY OUT - r24 X8: registers / stack / shared / local of the served fork kernels (from
the linked engine object) and the X8 kernels, side by side, from `cuobjdump -res-usage -arch sm_120` of the test binary,
with the register/thread-limited blocks per SM on a 12.0 card (64 K registers, 1536 threads, 32 blocks; registers
allocated per warp in units of 256) and the waves of each grid on 84 SMs. The run prints the runtime occupancy too."""
import re
import subprocess
import sys

cuobjdump, cufilt, binary, out = sys.argv[1:5]
raw = subprocess.run([cuobjdump, "-res-usage", "-arch", "sm_120", binary], capture_output=True, text=True, check=True).stdout
dem = subprocess.run([cufilt], input=raw, capture_output=True, text=True, check=True).stdout.splitlines()
res, name = {}, None
for line in dem:
    m = re.search(r"Function (.+):\s*$", line)
    if m:
        name = m.group(1)
        continue
    m = re.search(r"REG:(\d+) STACK:(\d+) SHARED:(\d+) LOCAL:(\d+)", line)
    if m and name:
        k = re.search(r"(fk::gr_down_split_kernel|fk::gr_up_fork_kernel|x8::down_kernel|x8::up_kernel)<\(int\)(\d)>", name)
        if k:
            kind = ("fork" if k.group(1).startswith("fk") else "x8", "down" if "down" in k.group(1) else "up", int(k.group(2)))
            res[kind] = tuple(int(x) for x in m.groups())
        name = None


def blocks(regs, threads):
    per_warp = ((regs * 32 + 255) // 256) * 256
    return min(65536 // (per_warp * ((threads + 31) // 32)), 1536 // threads, 32)


rows = ["# sm_120 resources (cuobjdump -res-usage of bin/x8_gputest): served fork kernels (ref/fused_gr.cu.o, linked unchanged)"
        " vs X8 kernels; blk/SM = register/thread-limited blocks per SM; waves = grid / (blk/SM x 84 SMs)",
        f"{'kernel':<10} {'threads':>7} {'grid':>4} | {'fork REG':>8} {'stack':>5} {'smem':>6} {'local':>5} {'blk/SM':>6} {'waves':>5}"
        f" | {'x8 REG':>6} {'stack':>5} {'smem':>6} {'local':>5} {'blk/SM':>6} {'waves':>5}"]
ok = True
for part, ts, thr, grid in (("down", range(1, 5), 288, 80), ("up", range(1, 9), 256, 160)):
    for t in ts:
        f, x = res.get(("fork", part, t)), res.get(("x8", part, t))
        if not f or not x:
            ok = False
            rows.append(f"{part}<{t}>: missing ({'fork' if not f else 'x8'})")
            continue
        bf, bx = blocks(f[0], thr), blocks(x[0], thr)
        rows.append(f"{part + '<' + str(t) + '>':<10} {thr:>7} {grid:>4} | {f[0]:>8} {f[1]:>5} {f[2]:>6} {f[3]:>5} {bf:>6} "
                    f"{grid / (bf * 84):>5.2f} | {x[0]:>6} {x[1]:>5} {x[2]:>6} {x[3]:>5} {bx:>6} {grid / (bx * 84):>5.2f}")
open(out, "w").write("\n".join(rows) + "\n")
print("\n".join(rows))
sys.exit(0 if ok else 1)
