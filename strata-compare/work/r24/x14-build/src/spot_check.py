import os, sys, random, hashlib
sys.path.insert(0, '/home/USER/ai-speed-testing/strata-compare/work/r24/x14-build/src')
import extract_fixture as X
fx = '/home/USER/ai-speed-testing/strata-compare/work/r24/x14-i7bench/fixture'
tens, _ = X.read_gguf_tensors(X.GGUF)
ex = [l.rstrip('\n').split('\t') for l in open(fx + '/manifest.tsv') if l.startswith('expert\t')]
rng = random.Random(7)
src = os.open(X.GGUF, os.O_RDONLY)
ok = 0
for rec in rng.sample(ex, 6) + [ex[0], ex[-1]]:
    _, i, l, e, f, off, nb, rk = rec
    l, e, off, nb = int(l), int(e), int(off), int(nb)
    g = tens[f'blk.{l}.ffn_gate_exps.weight']; u = tens[f'blk.{l}.ffn_up_exps.weight']; d = tens[f'blk.{l}.ffn_down_exps.weight']
    gs = 640 * X.row_bytes(g[0], 2560); ds = 2560 * X.row_bytes(d[0], 640)
    want = os.pread(src, gs, g[2] + e * gs) + os.pread(src, gs, u[2] + e * gs) + os.pread(src, ds, d[2] + e * ds)
    fd = os.open(fx + '/' + f, os.O_RDONLY); got = os.pread(fd, nb, off); os.posix_fadvise(fd, 0, 0, os.POSIX_FADV_DONTNEED); os.close(fd)
    ok += want == got
    print(i, l, e, len(want), nb, want == got)
os.posix_fadvise(src, 0, 0, os.POSIX_FADV_DONTNEED); os.close(src)
print('spot check', ok, 'of 8 equal')
