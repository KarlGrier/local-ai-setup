#!/usr/bin/env python3
"""x8_pack.py GGUF OUT_DIR X1_SCAN_JSON - r24 X8 (Karl's engine-speed round, 2026-11-13): the packer.

Packs every BF16 hyper-connection tensor of the GGUF (290: hc_{attn,ffn}_{down,up,inject} of 48 layers +
output_hc_{down,up}) into X1's lossless k=4 exponent-offset form, in the physical layout the served GR_FORK kernels read
(row-major, ne0 contiguous; 32-value blocks along ne0), and checks on the CPU that every original BF16 value is rebuilt
exactly from the planes as written. Run it only through work/r23/nogap-run.sh (nice 19). CPU only, no GPU.

Reads: the GGUF header (tools/gguf_reader.py, a byte copy of strata-r24diag/tools/gguf_reader.py), then each HC tensor's
bytes ONCE, in file-offset order, with os.pread; each range is dropped from the page cache right after its read
(posix_fadvise DONTNEED on exactly that range). The 97 F32 HC norms are read the same way, only for their CRC32 (the GPU
test uses them as w_norm). The pack file is written with periodic fdatasync + DONTNEED, so it does not sit in the page
cache either.

Format per tensor (X1's k=4 scheme, max-anchored base; every plane padded to 256 B; planes in this order):
  sm     1 B / value: sign in bit 7, the 7 mantissa bits in bits 0-6 (verbatim)
  off    4 bits / value: d = base - exponent, 0..14 direct, 15 = escape; value v in bits 4 (v % 2) of byte v / 2, i.e.
         little-endian nibbles (a u32 word holds values 8w..8w+7, value 8w+m in bits 4m..4m+3)
  hdr    1 B / 32-value block: base = the block's largest exponent
  patch  1 B / escaped value: its exponent byte, in value order
  idx    u32 (LE) / tile: the escapes before the tile (tile = 512 values on 10240-long rows, the row on 320-long rows)
Decode: exponent = base - d, or (d == 15) patch[idx[tile] + rank of the value among its tile's escapes];
bf16 = (sm & 0x80) << 8 | exponent << 7 | (sm & 0x7f).

Writes OUT_DIR/x8_pack.bin (the planes, tensor after tensor, each tensor 256-B aligned: the file is the one pooled
device allocation the GPU test uploads), OUT_DIR/x8_manifest.tsv (per tensor: role, shape, GGUF offset, CRC32 of the
original bytes, plane offsets in the pack, CRC32 of the tensor's pack region, escapes, tile) and OUT_DIR/pack_summary.json
(totals, the X1 cross-check, the CPU round-trip result). Exit 0 only if every value of every tensor round-trips exactly,
every invariant the GPU decoder relies on holds, and every tensor's packed size and escape count equal X1's scan.
"""
import hashlib
import json
import os
import sys
import time
import zlib

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "tools"))
sys.dont_write_bytecode = True
from gguf_reader import GGUFFile  # noqa: E402  (byte copy of the repo's header reader; no .pyc written)

BLK, ESC, ALIGN = 32, 15, 256
PLANES = ("sm", "off", "hdr", "patch", "idx")
FLUSH = 128 << 20            # fdatasync + DONTNEED the pack file every 128 MiB written
MEM_FLOOR_KB = 12 * 1024 * 1024


def pad(n):
    return (n + ALIGN - 1) // ALIGN * ALIGN


def memavail_kb():
    with open("/proc/meminfo") as f:
        for line in f:
            if line.startswith("MemAvailable:"):
                return int(line.split()[1])
    raise RuntimeError("no MemAvailable in /proc/meminfo")


def read_drop(fd, off, n):
    buf = os.pread(fd, n, off)
    if len(buf) != n:
        raise IOError(f"short read at {off}: {len(buf)} of {n}")
    os.posix_fadvise(fd, off, n, os.POSIX_FADV_DONTNEED)
    return buf


def role_of(name):
    if name.startswith("output_hc_"):
        return {"output_hc_down.weight": "out_down", "output_hc_up.weight": "out_up",
                "output_hc_norm.weight": "out_norm"}[name]
    for r in ("down", "up", "inject", "norm"):
        if name.endswith(f"_{r}.weight"):
            return r
    raise ValueError(f"unknown HC tensor role: {name}")


def encode(u, ne0):
    """u: uint16 BF16 bits, row-major (ne0 contiguous). Returns the unpadded planes, the tile length, the escapes."""
    e = ((u >> 7) & 0xFF).astype(np.int16)
    eb = e.reshape(-1, BLK)
    base = eb.max(axis=1)                                         # the block's largest exponent
    d = base[:, None] - eb                                        # >= 0
    esc = (d > ESC - 1).reshape(-1)
    code = np.where(esc, ESC, d.reshape(-1)).astype(np.uint8)
    sm = (((u >> 8) & 0x80) | (u & 0x7F)).astype(np.uint8)
    off = (code[0::2] | (code[1::2] << 4)).astype(np.uint8)       # value 2m: low nibble of byte m
    hdr = base.astype(np.uint8)
    patch = e[esc].astype(np.uint8)                               # value order
    tile = 512 if ne0 % 512 == 0 else ne0
    per_tile = esc.reshape(-1, tile).sum(axis=1, dtype=np.int64)
    idx = np.zeros(per_tile.size, dtype="<u4")
    idx[1:] = np.cumsum(per_tile)[:-1]
    planes = dict(sm=sm.tobytes(), off=off.tobytes(), hdr=hdr.tobytes(), patch=patch.tobytes(), idx=idx.tobytes())
    return planes, tile, int(esc.sum()), int(per_tile.max())


def decode(planes, n, tile):
    """An independent decoder that reads only the plane bytes (the GPU kernel's rule). Returns (u16 bits, checks)."""
    sm = np.frombuffer(planes["sm"], np.uint8, n)
    ob = np.frombuffer(planes["off"], np.uint8, n // 2)
    code = np.empty(n, np.uint8)
    code[0::2] = ob & 0x0F
    code[1::2] = ob >> 4
    hdr = np.frombuffer(planes["hdr"], np.uint8, n // BLK).astype(np.int16)
    base = np.repeat(hdr, BLK)
    esc = code == ESC
    e = base - code.astype(np.int16)
    npatch = len(planes["patch"])
    idx = np.frombuffer(planes["idx"], "<u4", n // tile).astype(np.int64)
    escm = esc.reshape(-1, tile)
    rank = np.cumsum(escm, axis=1, dtype=np.int64) - 1            # an escape's rank among its tile's escapes
    pos = (idx[:, None] + rank)[escm]                              # its patch index, value order
    ok_pos = bool(pos.size == npatch and (pos.size == 0 or (pos.min() >= 0 and pos.max() < npatch)) and
                  np.array_equal(pos, np.arange(npatch)))
    patch = np.frombuffer(planes["patch"], np.uint8, npatch)
    if pos.size:
        e[esc] = patch[np.clip(pos, 0, max(npatch - 1, 0))].astype(np.int16)
    checks = dict(
        patch_positions_ok=ok_pos,
        # the GPU decoder's SWAR subtraction (base - d in two 16-bit lanes) never borrows: a direct exponent is >= 0 ...
        direct_exponents_nonneg=bool((e[~esc] >= 0).all()) if (~esc).any() else True,
        # ... and an escape (d = 15, exponent replaced afterwards) only occurs where base >= 15
        escape_base_ge_15=bool((base[esc] >= ESC).all()) if esc.any() else True,
        idx_monotone=bool((np.diff(idx) >= 0).all()) if idx.size > 1 else True,
    )
    u2 = (((sm & 0x80).astype(np.uint16) << 8) | ((e.astype(np.uint16) & 0xFF) << 7) | (sm & 0x7F).astype(np.uint16))
    return u2, checks


def main():
    if len(sys.argv) != 4:
        print(__doc__.split("\n\n")[0])
        return 2
    gguf_path, out_dir, x1_json = sys.argv[1], sys.argv[2], sys.argv[3]
    t_start = time.time()
    ma = memavail_kb()
    print(f"{time.strftime('%F %T')} x8_pack: MemAvailable {ma // 1024} MiB", flush=True)
    if ma < MEM_FLOOR_KB + (2 << 20):      # the 12 GiB floor + 2 GiB for this process
        print("x8_pack: MemAvailable under 14 GiB - not starting", flush=True)
        return 3
    x1 = json.load(open(x1_json))["tensors"]
    g = GGUFFile(gguf_path)
    gsize = os.path.getsize(gguf_path)
    hc = [t for t in g.tensors if "hc_" in t.name]
    bf = sorted([t for t in hc if t.type_name == "BF16"], key=lambda t: t.offset)
    f32 = sorted([t for t in hc if t.type_name == "F32"], key=lambda t: t.offset)
    other = [t.name for t in hc if t.type_name not in ("BF16", "F32")]
    if len(bf) != 290 or len(f32) != 97 or other:
        print(f"x8_pack: unexpected HC tensor set: {len(bf)} BF16, {len(f32)} F32, other {other}", flush=True)
        return 1
    os.makedirs(out_dir, exist_ok=True)
    pack_path = os.path.join(out_dir, "x8_pack.bin")
    part = pack_path + ".part"
    fd = os.open(gguf_path, os.O_RDONLY)
    os.posix_fadvise(fd, 0, 0, os.POSIX_FADV_SEQUENTIAL)
    pfd = os.open(part, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o644)
    sha = hashlib.sha256()
    pos = 0
    since_flush = 0
    rows = []
    totals = {}
    bad = []
    n_values = 0
    min_ma = ma
    for i, t in enumerate(bf):
        ne0, ne1 = t.shape[0], (t.shape[1] if len(t.shape) > 1 else 1)
        n = t.elements
        nbytes = n * 2
        if len(t.shape) != 2 or ne0 % BLK or ne0 not in (10240, 320) or (ne0 == 10240 and ne0 % 512):
            print(f"x8_pack: {t.name}: shape {t.shape} not handled", flush=True)
            return 1
        abs_off = g.data_start + t.offset
        raw = read_drop(fd, abs_off, nbytes)
        crc_orig = zlib.crc32(raw)
        u = np.frombuffer(raw, dtype="<u2")
        planes, tile, n_esc, max_tile = encode(u, ne0)
        u2, checks = decode(planes, n, tile)
        exact = bool(np.array_equal(u2, u))
        n_values += n
        # the tensor's region in the pack: its planes, each padded to 256 B
        offs = {}
        region = bytearray()
        for p in PLANES:
            offs[p] = pos + len(region)
            b = planes[p]
            region += b
            region += bytes(pad(len(b)) - len(b))
        region = bytes(region)
        crc_pack = zlib.crc32(region)
        w = os.write(pfd, region)
        if w != len(region):
            print(f"x8_pack: short write for {t.name}", flush=True)
            return 1
        sha.update(region)
        tensor_off = pos
        pos += len(region)
        since_flush += len(region)
        if since_flush >= FLUSH:
            os.fdatasync(pfd)
            os.posix_fadvise(pfd, 0, pos, os.POSIX_FADV_DONTNEED)
            since_flush = 0
        # X1 cross-check: the same k=4 max-anchored codec must give X1's escapes and padded total
        x = x1.get(t.name, {}).get("k4_max", {})
        x1_ok = (x.get("escapes") == n_esc and x.get("total") == len(region) and
                 x1[t.name]["offset"] == t.offset and x1[t.name]["bytes"] == nbytes)
        role = role_of(t.name)
        ok = exact and x1_ok and all(checks.values())
        if not ok:
            bad.append(dict(name=t.name, exact=exact, x1_ok=x1_ok, **checks))
        tt = totals.setdefault(role, dict(tensors=0, values=0, bf16_bytes=0, packed_bytes=0, escapes=0,
                                          blocks=0, blocks_with_escape=0, max_escapes_per_tile=0,
                                          **{f"plane_{p}": 0 for p in PLANES}))
        codes = np.empty(n, np.uint8)
        ob = np.frombuffer(planes["off"], np.uint8, n // 2)
        codes[0::2] = ob & 0x0F
        codes[1::2] = ob >> 4
        esc_blocks = int((codes.reshape(-1, BLK) == ESC).any(axis=1).sum())
        tt["tensors"] += 1
        tt["values"] += n
        tt["bf16_bytes"] += nbytes
        tt["packed_bytes"] += len(region)
        tt["escapes"] += n_esc
        tt["blocks"] += n // BLK
        tt["blocks_with_escape"] += esc_blocks
        tt["max_escapes_per_tile"] = max(tt["max_escapes_per_tile"], max_tile)
        for p in PLANES:
            tt[f"plane_{p}"] += pad(len(planes[p]))
        rows.append([t.name, role, ne0, ne1, abs_off, nbytes, f"{crc_orig:08x}", tensor_off, len(region),
                     f"{crc_pack:08x}", offs["sm"], offs["off"], offs["hdr"], offs["patch"], offs["idx"], n_esc, tile])
        del raw, u, u2, planes, region, codes
        if i % 24 == 0 or i == len(bf) - 1:
            ma = memavail_kb()
            min_ma = min(min_ma, ma)
            print(f"{time.strftime('%T')} {i + 1}/{len(bf)} {t.name}: exact {exact}, escapes {n_esc}, "
                  f"x1 {x1_ok}, MemAvailable {ma // 1024} MiB", flush=True)
            if ma < MEM_FLOOR_KB:
                print("x8_pack: MemAvailable under the 12 GiB floor - stopping", flush=True)
                os.close(pfd)
                os.unlink(part)
                return 3
    os.fdatasync(pfd)
    os.posix_fadvise(pfd, 0, pos, os.POSIX_FADV_DONTNEED)
    os.close(pfd)
    # the F32 norms: CRC32 only (the GPU test reads them from the GGUF as w_norm)
    for t in f32:
        nbytes = t.elements * 4
        abs_off = g.data_start + t.offset
        raw = read_drop(fd, abs_off, nbytes)
        rows.append([t.name, role_of(t.name), t.shape[0], 1, abs_off, nbytes, f"{zlib.crc32(raw):08x}",
                     "-", "-", "-", "-", "-", "-", "-", "-", "-", "-"])
        del raw
    os.close(fd)
    os.rename(part, pack_path)
    sha_hex = sha.hexdigest()
    cols = ["name", "role", "ne0", "ne1", "gguf_off", "bytes", "crc_orig", "pack_off", "pack_bytes", "crc_pack",
            "sm", "off", "hdr", "patch", "idx", "n_esc", "tile"]
    man = os.path.join(out_dir, "x8_manifest.tsv")
    with open(man + ".part", "w") as f:
        f.write("# x8 manifest v1 (r24 X8, 2026-11-13): X1 k=4 exponent-offset pack; offsets are absolute bytes\n")
        f.write(f"# gguf\t{gguf_path}\t{gsize}\n")
        f.write(f"# pack\t{pack_path}\t{pos}\t{sha_hex}\n")
        f.write("\t".join(cols) + "\n")
        for r in rows:
            f.write("\t".join(str(c) for c in r) + "\n")
    os.rename(man + ".part", man)
    all_bf16 = sum(v["bf16_bytes"] for v in totals.values())
    all_pk = sum(v["packed_bytes"] for v in totals.values())
    du = [v for k, v in totals.items() if k in ("down", "up")]
    summary = dict(
        gguf=gguf_path, gguf_size=gsize, pack=pack_path, pack_bytes=pos, pack_sha256=sha_hex,
        tensors_bf16=len(bf), tensors_f32_norms=len(f32), values=n_values,
        roundtrip_exact_all=not bad, failures=bad,
        bf16_bytes=all_bf16, packed_bytes=all_pk, packed_pct=round(all_pk / all_bf16 * 100, 3),
        x1_k4_total_expected=986071808, x1_k4_total_match=all_pk == 986071808,
        down_up_192=dict(bf16_bytes=sum(v["bf16_bytes"] for v in du), packed_bytes=sum(v["packed_bytes"] for v in du)),
        by_role=totals, min_memavailable_mib=min_ma // 1024, seconds=round(time.time() - t_start, 1))
    with open(os.path.join(out_dir, "pack_summary.json"), "w") as f:
        json.dump(summary, f, indent=1)
    print(f"{time.strftime('%T')} done: {len(bf)} tensors, {n_values:,} values, round trip "
          f"{'EXACT on every value' if not bad else 'FAILED on ' + str(len(bad)) + ' tensors'}; packed {all_pk:,} B "
          f"of {all_bf16:,} ({all_pk / all_bf16 * 100:.2f} %), X1 total match {all_pk == 986071808}; "
          f"pack sha256 {sha_hex[:12]}; {summary['seconds']} s", flush=True)
    return 0 if not bad and all_pk == 986071808 else 1


if __name__ == "__main__":
    sys.exit(main())
