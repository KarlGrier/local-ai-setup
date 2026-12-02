#!/usr/bin/env python3
"""X14: prove a binary has no AVX-512 code. objdump -d -w of every executable section; an instruction is EVEX when its first
byte after legacy prefixes is 0x62 (in 64-bit mode 0x62 is always the EVEX prefix), and any use of zmm, the k mask registers
or xmm16-31 / ymm16-31 (EVEX-only registers) is counted too. Prints counts per symbol and exits 1 if any is found.
usage: check_isa.py BINARY"""
import re, subprocess, sys
LEG = {0x66, 0x67, 0xF2, 0xF3, 0xF0, 0x2E, 0x36, 0x3E, 0x26, 0x64, 0x65}
reg = re.compile(r"%zmm\d+|%k[0-7]\b|%[xy]mm(1[6-9]|2\d|3[01])\b|\{evex\}")
out = subprocess.run(["objdump", "-d", "-w", "--no-show-raw-insn" if False else "-w", sys.argv[1]], capture_output=True, text=True).stdout
sym, n_ins, hits = "?", 0, {}
vex_vnni = 0
for line in out.splitlines():
    m = re.match(r"^[0-9a-f]+ <(.+)>:$", line)
    if m:
        sym = m.group(1); continue
    m = re.match(r"^\s*[0-9a-f]+:\t((?:[0-9a-f]{2} )+)\s*\t?(.*)$", line)
    if not m:
        continue
    n_ins += 1
    bs = [int(x, 16) for x in m.group(1).split()]
    asm = m.group(2)
    i = 0
    while i < len(bs) and bs[i] in LEG:
        i += 1
    evex = i < len(bs) and bs[i] == 0x62
    if evex or reg.search(asm):
        hits.setdefault(sym, []).append(asm.strip())
    if "{vex}" in asm and "vpdp" in asm:
        vex_vnni += 1
print(f"{sys.argv[1]}: {n_ins} instructions disassembled; EVEX / AVX-512-register instructions: {sum(len(v) for v in hits.values())}")
print(f"VEX-encoded AVX-VNNI instructions ({{vex}} vpdp*, allowed: not AVX-512): {vex_vnni}")
for s, v in sorted(hits.items(), key=lambda kv: -len(kv[1]))[:60]:
    print(f"  {len(v):5d}  {s}   e.g. {v[0]}")
sys.exit(1 if hits else 0)
