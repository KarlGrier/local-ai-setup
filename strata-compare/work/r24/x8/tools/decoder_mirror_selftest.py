#!/usr/bin/env python3
"""decoder_mirror_selftest.py - the device-decoder mirror on synthetic tensors with dense escapes (up to 8 a lane, hundreds
a tile, both row lengths) packed by x8_pack.encode, plus two negative controls that must FAIL (a decoder without the
step-0 escapes, and one with a 1-bit lane prefix). No model reads. Exit 0 iff every case passes and both controls fail."""
import os
import sys

import numpy as np

sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.dirname(HERE))
from decoder_mirror import mirror  # noqa: E402
from x8_pack import PLANES, encode, pad  # noqa: E402

rng = np.random.default_rng(20261113)
cases = {}
for ne0, ne1 in ((10240, 4), (320, 9)):
    n = ne0 * ne1
    cases[f"uniform_bits_{ne0}"] = rng.integers(0, 1 << 16, n, dtype=np.uint32).astype(np.uint16), ne0, ne1
    x = rng.standard_normal(n).astype(np.float32) * np.exp2(rng.integers(-40, 40, n)).astype(np.float32)
    cases[f"wide_{ne0}"] = (x.view(np.uint32) >> 16).astype(np.uint16), ne0, ne1
    y = (rng.standard_normal(n).astype(np.float32).view(np.uint32) >> 16).astype(np.uint16)
    y[rng.integers(0, n, n // 50)] = 0x0001                                            # sparse subnormals: escapes
    cases[f"sparse_{ne0}"] = y, ne0, ne1
ok = True
ctrl = {"no_before": 0, "one_ballot": 0}
for name, (u, ne0, ne1) in cases.items():
    planes, tile, n_esc, _ = encode(u, ne0)
    region, offs, pos = bytearray(), {}, 0
    for p in PLANES:
        offs[p] = len(region)
        region += planes[p] + bytes(pad(len(planes[p])) - len(planes[p]))
    t = dict(ne0=ne0, ne1=ne1, n_esc=n_esc, tile=tile, **offs)
    out, used = mirror(bytes(region), t, 0)
    good = bool(np.array_equal(out, u)) and used == n_esc
    ok &= good
    for b in ctrl:
        try:
            o2, _ = mirror(bytes(region), t, 0, broken=b)
            ctrl[b] += int(not np.array_equal(o2, u))
        except IndexError:
            ctrl[b] += 1
    print(f"{name:18s} escapes {n_esc:7d}: mirror {'exact' if good else 'WRONG'}")
print(f"negative controls caught: {ctrl} of {len(cases)} cases each (the 320 rows have no step 1, so no_before can only show on 10240 rows)")
good_ctrl = ctrl["no_before"] >= 1 and ctrl["one_ballot"] >= 1
print("MIRROR SELFTEST", "PASS" if ok and good_ctrl else "FAIL")
sys.exit(0 if ok and good_ctrl else 1)
