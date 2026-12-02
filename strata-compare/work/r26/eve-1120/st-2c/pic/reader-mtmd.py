#!/home/USER/ai-speed-testing/strata-compare/.venv/bin/python -I
import struct, sys
args = sys.argv[1:]
mt = int(args[args.index("--max-tokens") + 1]) if "--max-tokens" in args else 300
scale = float(1.0)
print("READY 4096 mtmd", flush=True)
for line in sys.stdin:
    p = line.split()
    if not p or p[0] == "QUIT":
        break
    nx, ny = 4, 3
    n = nx * ny
    with open(p[2], "wb") as f:
        f.write(struct.pack("<5i", 0x31455653, n, nx, ny, 8))
        f.write(struct.pack(f"<{n * 8}f", *[(i % 7 + 1) * scale + (0.001 if "mtmd" == "own" else 0.0) for i in range(n * 8)]))
    print(f"OK {n} {nx} {ny} {120 if 'mtmd' == 'own' else 150}", flush=True)
