#!/home/USER/ai-speed-testing/strata-compare/.venv/bin/python -IB
# the NLL gate's mock engine (selftest and --mock only): the --serve stdin protocol, STRATA_LOGPOS rows in the engine's format.
# NLL per row = a fixed function of (document, position, token) + MOCK_SHIFT (per arm env) + doc-level noise from the arm's env;
# STRATA_ROUTE_TAIL_SKIP > 0 adds MOCK_TAIL_LOSS and prints the engine's tail-skip line; MOCK_DIE_DOC=k ends inside document k.
import math, os, sys, random, hashlib
env = os.environ
out = open(env["STRATA_LOGPOS"], "a")
K = int(env.get("STRATA_LOGPOS_TOPK", "0"))
arm = env.get("STRATA_GR_FORK", "") + env.get("STRATA_GR_V3", "") + env.get("STRATA_ROUTE_TAIL_SKIP", "") + env.get("STRATA_SPEC_EXACT", "") + env.get("CUDA_MODULE_LOADING", "")
shift = float(env.get("MOCK_SHIFT", "0"))
tail = int(env.get("STRATA_ROUTE_TAIL_SKIP", "0") or 0)
if tail > 0:
    shift += float(env.get("MOCK_TAIL_LOSS", "0.4"))
import time
time.sleep(float(env.get("MOCK_READY_S", "1.0")))   # (the real engine loads ~12 s before READY: the env watch sees it start)
print("READY 4912 stop hold holdb", flush=True)
docn, skipped = 0, 0
for line in sys.stdin:
    if line.startswith("QUIT"):
        break
    if not line.startswith("GEN "):
        continue
    docn += 1
    ids = [int(x) for x in line.split()[2].split(",")]
    kf = env.get("MOCK_KERR_FILE")
    if kf and env.get("MOCK_KERR_DOC") == str(docn) and not os.path.exists(kf):
        open(kf, "w").write("Xid 79 (mock): inside a document\n")
        import time
        time.sleep(120)
    if env.get("MOCK_DIE_DOC") == str(docn):
        sys.exit(3)
    seed = int(hashlib.sha256((arm + "|" + str(ids[0]) + "|" + str(len(ids))).encode()).hexdigest()[:8], 16)
    rng = random.Random(seed)
    dshift = rng.gauss(0, float(env.get("MOCK_DOC_SD", "0.02")))
    if env.get("MOCK_OUTLIER_DOC") == str(docn):
        dshift += float(env.get("MOCK_OUTLIER", "1.0"))
    for t in range(len(ids) - 1):
        tg = ids[t + 1]
        base = 0.2 + ((tg * 31 + t * 7) % 97) / 30.0
        nll = max(1e-6, base + shift + dshift + rng.gauss(0, 0.05))
        lp = -nll
        am = tg if nll < 1.0 else (tg + 1) % 248320
        lam = lp if am == tg else -0.5
        tops = [f"{am}:{lam:.6f}"] + ([f"{tg}:{lp:.6f}"] if am != tg else []) + [f"{(tg + 2 + j) % 248320}:{-3.0 - j * 0.1:.6f}" for j in range(max(0, K - 2))]
        out.write(f"{t}\t{tg}\t{lp:.9f}\t{am}\t{lam:.9f}\t{int(am == tg)}\t-20.0\t{lp:.9f}\t" + "\t".join(tops[:min(K, 4)]) + "\n")
    out.flush()
    if tail > 0:
        skipped += 10 * len(ids)
        print(f"strata serve: route tail skip: {skipped} missed experts skipped ({skipped} entries) since the start", file=sys.stderr, flush=True)
    print(f"strata serve: prompt {len(ids)} tokens = 0 reused + {len(ids)} read in 10 ms (100.0 tok/s), 1 generated", file=sys.stderr, flush=True)
    print("DONE 1 mock", flush=True)
