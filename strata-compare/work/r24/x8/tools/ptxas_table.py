#!/usr/bin/env python3
"""ptxas_table.py PTXAS_LOG CUFILT OUT - r24 X8: the ptxas -v lines (sm_120) of the served fork kernels and the X8
kernels, demangled, as one table: registers, spill stores/loads, stack, smem, cmem, and the register-limited blocks per
SM on a 12.0 card (64 K registers, 1536 threads, 32 blocks, registers allocated per warp in units of 256). The test
binary prints the runtime occupancy (cudaOccupancyMaxActiveBlocksPerMultiprocessor) too."""
import re
import subprocess
import sys

log, cufilt, out = sys.argv[1:4]
recs, cur = [], None
for line in open(log, errors="replace"):
    m = re.search(r"Compiling entry function '([^']+)' for 'sm_(\d+)'", line)
    if m:
        cur = dict(mangled=m.group(1), sm=m.group(2))
        recs.append(cur)
        continue
    if cur is None:
        continue
    m = re.search(r"(\d+) bytes stack frame, (\d+) bytes spill stores, (\d+) bytes spill loads", line)
    if m:
        cur.update(stack=int(m.group(1)), spill_st=int(m.group(2)), spill_ld=int(m.group(3)))
        continue
    m = re.search(r"Used (\d+) registers", line)
    if m:
        cur["regs"] = int(m.group(1))
        s = re.search(r"(\d+) bytes smem", line)
        c = re.search(r"(\d+) bytes cmem\[0\]", line)
        cur["smem"] = int(s.group(1)) if s else 0
        cur["cmem"] = int(c.group(1)) if c else 0
names = subprocess.run([cufilt], input="\n".join(r["mangled"] for r in recs), capture_output=True, text=True,
                       check=True).stdout.splitlines()
for r, n in zip(recs, names):
    r["name"] = n
keep = [r for r in recs if ("fk::gr_down_split_kernel" in r["name"] or "fk::gr_up_fork_kernel" in r["name"] or
                            "x8::down_kernel" in r["name"] or "x8::up_kernel" in r["name"] or "x8t::" in r["name"])]


def threads_of(name):
    return 288 if ("down" in name and "x8t::" not in name) else 256


def reg_blocks(regs, threads):
    warps = (threads + 31) // 32
    per_warp = ((regs * 32 + 255) // 256) * 256
    by_regs = 65536 // (per_warp * warps) if per_warp else 32
    return min(by_regs, 1536 // threads, 32)


with open(out, "w") as f:
    f.write("# ptxas -v, sm_120 (CUDA 13.3), the X8 kernels (x8_packed_gr.cu); the served fork kernels come from the linked engine object: build/res-usage.txt\n")
    f.write(f"{'kernel':<58} {'regs':>4} {'spill st/ld':>11} {'stack':>5} {'smem':>6} {'cmem':>5} {'thr':>4} {'blk/SM*':>7}\n")
    for r in sorted(keep, key=lambda r: (("x8t::" in r["name"]), ("x8::" in r["name"]), r["name"])):
        if "regs" not in r:
            continue
        thr = threads_of(r["name"])
        short = re.sub(r"strata::kernels::(\(anonymous namespace\)|<unnamed>)::", "", r["name"])
        short = short.replace("strata::kernels::", "").replace("(anonymous namespace)::", "")
        f.write(f"{short[:58]:<58} {r['regs']:>4} {r.get('spill_st', 0):>5}/{r.get('spill_ld', 0):<5} {r.get('stack', 0):>5} "
                f"{r['smem']:>6} {r['cmem']:>5} {thr:>4} {reg_blocks(r['regs'], thr):>7}\n")
    f.write("* register/thread-limited blocks per SM (smem never limits these); the grids are 80 blocks (down, 288 threads)"
            " and 160 blocks (up, 256 threads) on 84 SMs\n")
print(f"{len(keep)} kernels -> {out}")
