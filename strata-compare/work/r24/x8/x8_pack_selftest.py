#!/usr/bin/env python3
"""x8_pack_selftest.py - the packer's codec on synthetic edge cases (no model reads): random wide-spread exponents (many
escapes per block and tile), zeros, subnormals, inf/nan, both row lengths. Exit 0 iff every case round-trips exactly
and every decoder invariant holds."""
import os
import sys

import numpy as np

sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from x8_pack import decode, encode  # noqa: E402

rng = np.random.default_rng(1113)
cases = {}
for ne0, ne1 in ((10240, 3), (320, 7)):
    n = ne0 * ne1
    cases[f"uniform_bits_{ne0}"] = (rng.integers(0, 1 << 16, n, dtype=np.uint32).astype(np.uint16), ne0)
    cases[f"zeros_{ne0}"] = (np.zeros(n, np.uint16), ne0)
    x = rng.standard_normal(n).astype(np.float32) * np.exp2(rng.integers(-30, 30, n)).astype(np.float32)
    cases[f"wide_normal_{ne0}"] = ((x.view(np.uint32) >> 16).astype(np.uint16), ne0)
    s = rng.integers(0, 1 << 16, n, dtype=np.uint32).astype(np.uint16) & 0x807F      # exponent 0: subnormals / zeros
    s[::5] |= 0x3F80                                                                   # mixed with 1.0-ish normals
    cases[f"subnormal_mix_{ne0}"] = (s, ne0)
    f = rng.integers(0, 1 << 16, n, dtype=np.uint32).astype(np.uint16)
    f[::7] = 0x7F80; f[1::11] = 0xFF80; f[2::13] = 0x7FC1                              # +inf, -inf, nan
    cases[f"inf_nan_{ne0}"] = (f, ne0)
    t = (rng.standard_normal(n).astype(np.float32).view(np.uint32) >> 16).astype(np.uint16)
    cases[f"typical_{ne0}"] = (t, ne0)
ok_all = True
for name, (u, ne0) in cases.items():
    planes, tile, n_esc, max_tile = encode(u, ne0)
    u2, checks = decode(planes, u.size, tile)
    ok = bool(np.array_equal(u2, u)) and all(checks.values())
    ok_all &= ok
    print(f"{name:22s} n {u.size:7d} escapes {n_esc:7d} max/tile {max_tile:4d} exact {np.array_equal(u2, u)} {checks}")
print("SELFTEST", "PASS" if ok_all else "FAIL")
sys.exit(0 if ok_all else 1)
