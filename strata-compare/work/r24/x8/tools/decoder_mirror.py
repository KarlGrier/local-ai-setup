#!/usr/bin/env python3
"""decoder_mirror.py MANIFEST - r24 X8 desk check (CPU only): a numpy mirror of the CUDA decoder in src/x8_format.cuh,
operation for operation - x8::load's raw chunk {sm 0-3, sm 4-7, offset word, base}, unpack() / pair_bf16()'s SWAR with
__byte_perm's semantics and uint32 wrap-around, esc_bits(), excl_prefix()'s four ballots, down_chunk()'s lane map
(tile = row x 512-value slice, two warp steps of 32 lanes x 8 values, 'before' = the step-0 escapes) and up_row()'s
(tile = a 320-value row: 32 lanes x 8 values, then 8 lanes x 8), and patch()'s in-order walk - applied to every value of
every packed tensor in the pack file. The rebuilt BF16 bytes of each tensor must have the CRC32 the manifest recorded for
the GGUF's original bytes (so the GGUF is not read again). Reads only the pack file (each region once, then DONTNEED).
Exit 0 iff all 290 tensors match. Run through work/r23/nogap-run.sh."""
import os
import sys
import time
import zlib

import numpy as np

U32 = np.uint32
M32 = 0xFFFFFFFF


def byte_perm(x, y, s):
    """CUDA __byte_perm(x, y, s): result byte n = byte (s >> 4n) & 7 of the 8 bytes {x bytes 0-3, y bytes 4-7}."""
    out = np.zeros_like(x)
    for n in range(4):
        sel = (s >> (4 * n)) & 7
        src = x if sel < 4 else y
        out |= ((src >> U32(8 * (sel & 3))) & U32(0xFF)) << U32(8 * n)
    return out


def pair_bf16(sbytes, ssel, o, osel, H):
    zero = np.zeros_like(sbytes)
    sb = byte_perm(sbytes, zero, ssel)
    ob = byte_perm(o, zero, osel)
    d = (ob & U32(0x0000000F)) | ((ob >> U32(4)) & U32(0x000F0000))
    e = H - d                                                     # uint32: wraps like the device's 32-bit subtraction
    return (sb & U32(0x007F007F)) | ((sb << U32(8)) & U32(0x80008000)) | (e << U32(7))


def unpack(rx, ry, rz, rw):
    H = rw * U32(0x00010001)
    return [pair_bf16(rx, 0x4140, rz, 0x4040, H), pair_bf16(rx, 0x4342, rz, 0x4141, H),
            pair_bf16(ry, 0x4140, rz, 0x4242, H), pair_bf16(ry, 0x4342, rz, 0x4343, H)]


def esc_bits(o):
    t = o & (o >> U32(1))
    t &= t >> U32(2)
    return t & U32(0x11111111)


def popc(x):
    x = x.astype(np.uint64)
    c = np.zeros(x.shape, np.int64)
    while True:
        nz = x != 0
        if not nz.any():
            return c
        c += (x & 1).astype(np.int64)
        x >>= np.uint64(1)


def excl_prefix(c):
    """c: (warps, 32) escape counts (0..8). The four-ballot exclusive prefix over lanes: sum_b popc(ballot_b & lt) << b."""
    p = np.zeros_like(c)
    for b in range(4):
        bit = (c >> b) & 1
        p += (np.cumsum(bit, axis=1) - bit) << b
    return p


def set_exp(wv, half, e):
    sh = 7 + 16 * half
    return (int(wv) & (~(0xFF << sh) & M32)) | (int(e) << sh)


def mirror(region, t, base_off, broken=None):
    """Rebuild tensor t's BF16 values from its pack region exactly as the device decoder does (broken: negative controls
    for the self-test only - 'no_before' drops the step-0 escapes, 'one_ballot' uses a 1-bit prefix)."""
    ne0, ne1 = t["ne0"], t["ne1"]
    n = ne0 * ne1
    rel = lambda k: t[k] - base_off
    sm = np.frombuffer(region, np.uint8, n, rel("sm"))
    off = np.frombuffer(region, "<u4", n // 8, rel("off")).astype(U32)
    hdr = np.frombuffer(region, np.uint8, n // 32, rel("hdr"))
    patch = np.frombuffer(region, np.uint8, t["n_esc"], rel("patch")) if t["n_esc"] else np.zeros(0, np.uint8)
    idx = np.frombuffer(region, "<u4", n // t["tile"], rel("idx")).astype(np.int64)
    smw = sm.view("<u4").astype(U32)
    rx, ry, rz = smw[0::2], smw[1::2], off                       # chunk c = values 8c .. 8c + 7
    rw = np.repeat(hdr.astype(U32), 4)                            # chunk c's block = c // 4
    words = unpack(rx, ry, rz, rw)                                # 4 x (n / 8) pair words
    t_esc = esc_bits(rz)
    cnt = popc(t_esc)
    r0 = np.full(n // 8, -1, np.int64)
    if ne0 == 10240:            # down_chunk: warp step (row, slice, j) = 32 consecutive chunks
        steps = cnt.reshape(-1, 32)                                # step = (rb * 20 + s) * 2 + j
        pre = excl_prefix(steps) if broken != 'one_ballot' else (np.cumsum(steps > 0, axis=1) - (steps > 0))
        tot = steps.sum(axis=1)
        st = np.arange(steps.shape[0])
        tile = st // 2
        before = np.where(st % 2 == 1, tot[st - 1 + (st % 2 == 0)], 0)   # j = 1: the step-0 total of the same tile
        if broken == 'no_before':
            before = before * 0
        r0 = (idx[tile][:, None] + before[:, None] + pre).reshape(-1)
    elif ne0 == 320:            # up_row: warp = row; 40 chunks a row: lanes 0-31 (a), then lanes 0-7 (b)
        c = cnt.reshape(-1, 40)
        ca = c[:, :32]
        cb = np.zeros_like(ca)
        cb[:, :8] = c[:, 32:]
        ra = idx[:, None] + excl_prefix(ca)
        rb = idx[:, None] + ca.sum(axis=1)[:, None] + excl_prefix(cb)
        r0 = np.concatenate([ra, rb[:, :8]], axis=1).reshape(-1)
    else:
        raise ValueError(ne0)
    used = 0
    for ch in np.nonzero(t_esc)[0]:                               # patch(): the escaped nibbles in order
        r = int(r0[ch])
        tb = int(t_esc[ch])
        for m in range(8):
            if tb & (1 << (4 * m)):
                p = m >> 1
                words[p][ch] = set_exp(words[p][ch], m & 1, patch[r])
                r += 1
                used += 1
    out = np.empty(n, np.uint16)
    for p in range(4):
        out[2 * p::8] = (words[p] & U32(0xFFFF)).astype(np.uint16)
        out[2 * p + 1::8] = (words[p] >> U32(16)).astype(np.uint16)
    return out, used


def main():
    man = sys.argv[1]
    rows, pack = [], None
    cols = None
    for line in open(man):
        line = line.rstrip("\n")
        if line.startswith("# pack"):
            pack = line.split("\t")[1]
            continue
        if line.startswith("#"):
            continue
        if line.startswith("name\t"):
            cols = line.split("\t")
            continue
        v = dict(zip(cols, line.split("\t")))
        if v["pack_off"] == "-":
            continue
        for k in ("ne0", "ne1", "pack_off", "pack_bytes", "sm", "off", "hdr", "patch", "idx", "n_esc", "tile"):
            v[k] = int(v[k])
        rows.append(v)
    t0 = time.time()
    fd = os.open(pack, os.O_RDONLY)
    ok_n, bad, esc_used, values = 0, [], 0, 0
    for i, t in enumerate(sorted(rows, key=lambda r: r["pack_off"])):
        region = os.pread(fd, t["pack_bytes"], t["pack_off"])
        os.posix_fadvise(fd, t["pack_off"], t["pack_bytes"], os.POSIX_FADV_DONTNEED)
        out, used = mirror(region, t, t["pack_off"])
        crc = f"{zlib.crc32(out.astype('<u2').tobytes()):08x}"
        good = crc == t["crc_orig"] and used == t["n_esc"]
        ok_n += good
        esc_used += used
        values += out.size
        if not good:
            bad.append((t["name"], crc, t["crc_orig"], used, t["n_esc"]))
        if i % 48 == 0:
            print(f"{time.strftime('%T')} {i + 1}/{len(rows)} {t['name']}: {'ok' if good else 'MISMATCH'}", flush=True)
    os.close(fd)
    print(f"device-decoder mirror: {ok_n} of {len(rows)} tensors rebuild the GGUF's bytes (CRC32 as the manifest), "
          f"{values:,} values, {esc_used:,} escapes patched; {time.time() - t0:.1f} s", flush=True)
    for b in bad[:20]:
        print("  MISMATCH", b, flush=True)
    print("MIRROR:", "PASS" if not bad and ok_n == 290 else "FAIL", flush=True)
    return 0 if not bad and ok_n == 290 else 1


if __name__ == "__main__":
    sys.exit(main())
