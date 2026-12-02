#!/usr/bin/env python3
"""X14 fixture: >= 2,000 real routed experts sampled whole from the served Qwen3.8-Flash-Next GSQ-RCO IQ3_S GGUF.

One sequential pass over shard 1 (reads sorted by file offset), streamed straight into the output chunk files
(nothing held in RAM beyond one tensor slab), MemAvailable checked before and during (floor 12 GiB: pause, then
abort), each output file fdatasync'ed and dropped from the page cache, and every GGUF range read dropped with
posix_fadvise(DONTNEED) right after it is copied.

Selection:
  * per-layer weight = the CPU-served routed entries per layer measured in results/r12/p0-profile.md (P0PROF,
    LDR 20,421 + decode 5,022 windows, pooled window-weighted): the only per-layer CPU split on file. The daily's
    profile pack (results/qwen4/PROFILE-PACK-daily-1111.md) gives the CPU share (9.4 %) and the per-layer formats,
    not a per-layer split.
  * experts per layer = MIN_PER_LAYER + the rest of TOTAL by largest remainder on that weight;
  * within a layer, experts drawn (seeded) from those OUTSIDE the daily's start-up GPU caches: rank >= 7,885 in the
    served --expert-profile (main 4,585 + helper 3,300 slots), i.e. the experts the CPU/PCIe tier serves.
Blob layout = the engine's native blob: gate rows | up rows | down rows (native_fmt: up_off = n_ff*gu_row,
down_off = 2*up_off), each blob 4 KiB-aligned inside its chunk file.

usage: extract_fixture.py OUT_DIR      (no other inputs; all paths below are fixed)
"""
import hashlib
import os
import random
import re
import struct
import sys
import time

W = "/home/USER/ai-speed-testing/strata-compare"
GGUF = W + "/models/ISTA-GSQ-RCO/IQ3_S/Qwen3.8-Flash-Next-GSQ-RCO-IQ3_S-00001-of-00002.gguf"
PACK_TXT = W + "/bringup/out/r20a/pack/native_experts.txt"          # the served pack (read only): cross-check
PROFILE = W + "/strata-cstar18/data/expert-profile.bin"              # the served --expert-profile (read only)
R12 = W + "/results/r12/p0-profile.md"
N_LAYER, N_EXPERT, N_EMBD, N_FF = 48, 512, 2560, 640
CACHED_RANKS = 4585 + 3300          # the daily: main GPU slots + helper GPU slots, filled from the profile in order
TOTAL, MIN_PER_LAYER, SEED = 2048, 20, 1113
CHUNK_LIMIT = 1 << 30               # chunk files <= 1 GiB (a FAT32 stick takes files < 4 GiB)
ALIGN = 4096
MEM_FLOOR = 12 << 30                # MemAvailable floor (bytes)

# ggml types: (block size, bytes per block)
TYPES = {18: ("IQ3_XXS", 256, 98), 20: ("IQ4_NL", 32, 18), 21: ("IQ3_S", 256, 110), 22: ("IQ2_S", 256, 82),
         23: ("IQ4_XS", 256, 136), 42: ("Q2_0", 64, 18)}


def row_bytes(t, n):
    _, bs, bb = TYPES[t]
    assert n % bs == 0
    return n // bs * bb


def mem_available():
    with open("/proc/meminfo") as f:
        for line in f:
            if line.startswith("MemAvailable:"):
                return int(line.split()[1]) * 1024
    return 0


def wait_mem(log):
    t0 = time.time()
    while True:
        m = mem_available()
        if m >= MEM_FLOOR:
            return m
        if time.time() - t0 > 600:
            log(f"ABORT: MemAvailable {m / 2**30:.1f} GiB < 12 GiB for 10 min")
            sys.exit(3)
        log(f"pause: MemAvailable {m / 2**30:.1f} GiB < 12 GiB")
        time.sleep(15)


def read_gguf_tensors(path):
    """name -> (type, dims, absolute offset), from the GGUF header only."""
    with open(path, "rb") as f:
        def rd(fmt):
            n = struct.calcsize(fmt)
            return struct.unpack(fmt, f.read(n))

        def rstr():
            (n,) = rd("<Q")
            return f.read(n).decode("utf-8", "replace")
        scal = {0: "<B", 1: "<b", 2: "<H", 3: "<h", 4: "<I", 5: "<i", 6: "<f", 7: "<?", 10: "<Q", 11: "<q", 12: "<d"}

        def rval(t):
            if t in scal:
                return rd(scal[t])[0]
            if t == 8:
                return rstr()
            if t == 9:
                (et,) = rd("<I")
                (n,) = rd("<Q")
                return [rval(et) for _ in range(n)]
            raise ValueError(f"gguf value type {t}")
        magic = f.read(4)
        if magic != b"GGUF":
            raise SystemExit(f"{path}: not GGUF")
        (ver,) = rd("<I")
        n_t, n_kv = rd("<QQ")
        kv = {}
        for _ in range(n_kv):
            k = rstr()
            (t,) = rd("<I")
            kv[k] = rval(t)
        infos = []
        for _ in range(n_t):
            name = rstr()
            (nd,) = rd("<I")
            dims = list(rd("<%dQ" % nd))
            (t,) = rd("<I")
            (off,) = rd("<Q")
            infos.append((name, t, dims, off))
        align = int(kv.get("general.alignment", 32))
        pos = f.tell()
        data0 = (pos + align - 1) // align * align
    return {n: (t, d, data0 + o) for n, t, d, o in infos}, ver


def r12_weights():
    """Per-layer CPU entries per window from P0PROF's two tables, pooled by their window counts."""
    txt = open(R12).read()
    secs = re.findall(r"^(LDR|decode): (\d+) windows;.*?\n\| layer .*?\n\|---.*?\n((?:\| \d+ \|.*\n)+)", txt, re.M)
    if len(secs) < 2:
        raise SystemExit("r12 tables not found")
    acc, nw = [0.0] * N_LAYER, 0
    srcs = []
    for name, w, rows in secs[:2]:
        w = int(w)
        nw += w
        srcs.append(f"{name} {w} windows")
        for line in rows.strip().splitlines():
            c = [x.strip() for x in line.strip("|").split("|")]
            acc[int(c[0])] += float(c[4]) * w
    return [a / nw for a in acc], ", ".join(srcs)


def profile_ranks():
    b = open(PROFILE, "rb").read()
    if b[:4] != b"STRP":
        raise SystemExit("profile: no STRP")
    ver, nl, ne, slots, n = struct.unpack_from("<5I", b, 4)
    assert (ver, nl, ne) == (1, N_LAYER, N_EXPERT)
    rank = {}
    for i in range(n):
        l, e = struct.unpack_from("<HH", b, 24 + 4 * i)
        rank[(l, e)] = i
    return rank, hashlib.sha256(b).hexdigest()


def main():
    out = os.path.abspath(sys.argv[1])
    fx = os.path.join(out, "fixture")
    os.makedirs(fx, exist_ok=True)
    logf = open(os.path.join(os.path.dirname(out.rstrip("/")), "x14-build", "logs", "extract.log"), "a")

    def log(s):
        line = time.strftime("%F %T ") + s
        print(line, flush=True)
        logf.write(line + "\n")
        logf.flush()
    m0 = wait_mem(log)
    log(f"start: MemAvailable {m0 / 2**30:.1f} GiB")

    tens, gver = read_gguf_tensors(GGUF)
    lay = []
    for l in range(N_LAYER):
        g = tens[f"blk.{l}.ffn_gate_exps.weight"]
        u = tens[f"blk.{l}.ffn_up_exps.weight"]
        d = tens[f"blk.{l}.ffn_down_exps.weight"]
        assert g[0] == u[0] and g[1] == [N_EMBD, N_FF, N_EXPERT] and u[1] == g[1] and d[1] == [N_FF, N_EMBD, N_EXPERT], (l, g, u, d)
        gr, dr = row_bytes(g[0], N_EMBD), row_bytes(d[0], N_FF)
        lay.append(dict(gu=g[0], dt=d[0], gu_row=gr, d_row=dr, gate=g[2], up=u[2], down=d[2],
                        gslab=N_FF * gr, dslab=N_EMBD * dr, blob=2 * N_FF * gr + N_EMBD * dr))
    # cross-check against the served pack's native_experts.txt (types, blob size, GGUF offsets)
    nchk = 0
    for line in open(PACK_TXT):
        if line.startswith("#") or not line.strip():
            continue
        c = line.split()
        l = int(c[0])
        L = lay[l]
        assert (int(c[1]), int(c[2]), int(c[4]), int(c[5]), int(c[6]), int(c[7])) == \
            (L["gu"], L["dt"], L["blob"], L["gate"], L["up"], L["down"]), ("pack mismatch", l)
        nchk += 1
    assert nchk == N_LAYER
    log(f"GGUF v{gver}: 48 layers' expert tensors found; types/blob sizes/offsets equal the served pack's native_experts.txt")

    w, wsrc = r12_weights()
    rank, prof_sha = profile_ranks()
    noncached = [[e for e in range(N_EXPERT) if rank[(l, e)] >= CACHED_RANKS] for l in range(N_LAYER)]
    rest = TOTAL - MIN_PER_LAYER * N_LAYER
    tw = sum(w)
    quota = [rest * x / tw for x in w]
    n_l = [MIN_PER_LAYER + int(q) for q in quota]
    left = TOTAL - sum(n_l)
    for l in sorted(range(N_LAYER), key=lambda i: -(quota[i] - int(quota[i])))[:left]:
        n_l[l] += 1
    assert sum(n_l) == TOTAL
    rng = random.Random(SEED)
    picks = []
    for l in range(N_LAYER):
        pool = noncached[l]
        assert len(pool) >= n_l[l]
        for e in sorted(rng.sample(pool, n_l[l])):
            picks.append((l, e))
    # assign chunk files and offsets (layer order, so a chunk holds neighbouring layers)
    entries, chunk, coff = [], 0, 0
    for (l, e) in picks:
        b = lay[l]["blob"]
        if coff + b > CHUNK_LIMIT:
            chunk, coff = chunk + 1, 0
        entries.append(dict(l=l, e=e, file=f"experts-{chunk:02d}.bin", off=coff, bytes=b, rank=rank[(l, e)]))
        coff = (coff + b + ALIGN - 1) // ALIGN * ALIGN
    files = sorted({x["file"] for x in entries})
    fsize = {f: 0 for f in files}
    for x in entries:
        fsize[x["file"]] = max(fsize[x["file"]], (x["off"] + x["bytes"] + ALIGN - 1) // ALIGN * ALIGN)
    total_bytes = sum(x["bytes"] for x in entries)
    log(f"selection: {len(entries)} experts, {total_bytes / 2**30:.3f} GiB of weights in {len(files)} chunk files")
    if "--dry" in sys.argv:
        for l in range(N_LAYER):
            log(f"  layer {l:2d} {TYPES[lay[l]['gu']][0]}/{TYPES[lay[l]['dt']][0]} weight {w[l]:.3f} non-cached {len(noncached[l])} picked {n_l[l]}")
        fmts = {}
        for x in entries:
            k = f"{TYPES[lay[x['l']]['gu']][0]}/{TYPES[lay[x['l']]['dt']][0]}"
            fmts.setdefault(k, [0, 0, 0.0])
            fmts[k][0] += 1
            fmts[k][1] += x["bytes"]
        for l in range(N_LAYER):
            k = f"{TYPES[lay[l]['gu']][0]}/{TYPES[lay[l]['dt']][0]}"
            fmts[k][2] += w[l] / tw
        for k, v in sorted(fmts.items()):
            log(f"  format {k}: {v[0]} experts, {v[1] / 2**20:.0f} MiB, CPU-served share {100 * v[2]:.1f} %")
        log(f"  sizes: {fsize}")
        return

    # the reads, sorted by GGUF offset: one sequential pass over shard 1
    reads = []
    for x in entries:
        L = lay[x["l"]]
        e = x["e"]
        reads.append((L["gate"] + e * L["gslab"], L["gslab"], x["file"], x["off"]))
        reads.append((L["up"] + e * L["gslab"], L["gslab"], x["file"], x["off"] + L["gslab"]))
        reads.append((L["down"] + e * L["dslab"], L["dslab"], x["file"], x["off"] + 2 * L["gslab"]))
    reads.sort()
    fds = {}
    for f in files:
        p = os.path.join(fx, f)
        fd = os.open(p, os.O_RDWR | os.O_CREAT | os.O_TRUNC, 0o644)
        os.ftruncate(fd, fsize[f])
        fds[f] = fd
    src = os.open(GGUF, os.O_RDONLY)
    done, since_sync, t0 = 0, 0, time.time()
    for (so, n, f, do) in reads:
        buf = os.pread(src, n, so)
        assert len(buf) == n
        os.posix_fadvise(src, so, n, os.POSIX_FADV_DONTNEED)
        assert os.pwrite(fds[f], buf, do) == n
        done += n
        since_sync += n
        if since_sync >= (256 << 20):
            for fd in fds.values():
                os.fdatasync(fd)
                os.posix_fadvise(fd, 0, 0, os.POSIX_FADV_DONTNEED)
            since_sync = 0
            m = wait_mem(log)
            log(f"  {done / 2**30:.2f} GiB copied, MemAvailable {m / 2**30:.1f} GiB")
    os.close(src)
    for fd in fds.values():
        os.fdatasync(fd)
        os.posix_fadvise(fd, 0, 0, os.POSIX_FADV_DONTNEED)
        os.close(fd)
    # drop the whole shard from the page cache too (ranges were dropped as read; this catches readahead)
    src = os.open(GGUF, os.O_RDONLY)
    os.posix_fadvise(src, 0, 0, os.POSIX_FADV_DONTNEED)
    os.close(src)
    log(f"copied {done / 2**30:.3f} GiB in {time.time() - t0:.1f} s; GGUF + chunk pages dropped (DONTNEED)")

    # hashes (re-read the chunks once, dropping their pages after)
    fsha = {}
    for f in files:
        h = hashlib.sha256()
        fd = os.open(os.path.join(fx, f), os.O_RDONLY)
        pos = 0
        while True:
            b = os.pread(fd, 64 << 20, pos)
            if not b:
                break
            h.update(b)
            pos += len(b)
        os.posix_fadvise(fd, 0, 0, os.POSIX_FADV_DONTNEED)
        os.close(fd)
        fsha[f] = h.hexdigest()
    # manifest (the binary reads it; text, one record per line)
    fmt_name = lambda l: f"{TYPES[lay[l]['gu']][0]}/{TYPES[lay[l]['dt']][0]}"
    with open(os.path.join(fx, "manifest.tsv"), "w") as m:
        m.write("# x14 fixture v1: real routed experts of Qwen3.8-Flash-Next-GSQ-RCO-IQ3_S (ISTA-DASLab GGUF), shard 1 of 2\n")
        m.write(f"# source {os.path.basename(GGUF)} ({os.path.getsize(GGUF)} bytes); blob = gate rows | up rows | down rows\n")
        m.write(f"# expert profile sha256 {prof_sha}; CPU-served = rank >= {CACHED_RANKS} (main 4585 + helper 3300 slots)\n")
        m.write(f"# per-layer weight = CPU entries per window, {R12.replace(W + '/', '')} ({wsrc}, pooled)\n")
        m.write(f"# selection: {TOTAL} experts, {MIN_PER_LAYER} per layer + the rest by weight, seed {SEED}\n")
        m.write("geometry\t2560\t640\t512\t48\n")
        for f in files:
            m.write(f"file\t{f}\t{fsize[f]}\t{fsha[f]}\n")
        for l in range(N_LAYER):
            L = lay[l]
            m.write(f"layer\t{l}\t{L['gu']}\t{L['dt']}\t{L['blob']}\t{w[l]:.4f}\t{512 - len(noncached[l])}\t{n_l[l]}\t{fmt_name(l)}\n")
        for i, x in enumerate(entries):
            m.write(f"expert\t{i}\t{x['l']}\t{x['e']}\t{x['file']}\t{x['off']}\t{x['bytes']}\t{x['rank']}\n")
    log(f"manifest written: {len(files)} files, {len(entries)} experts")
    for f in files:
        log(f"  {f} {fsize[f]} {fsha[f]}")
    log(f"end: MemAvailable {mem_available() / 2**30:.1f} GiB")


if __name__ == "__main__":
    main()
