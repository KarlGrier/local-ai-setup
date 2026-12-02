# X14: i7 expert-kernel benchmark

This folder tests one question: can the second PC (the i7) compute the model's CPU experts fast enough to be worth a
separate network experiment? It runs the served Strata engine's own CPU expert code (the pool and the kernels of the
daily build, branch r23-adaptfetch f381bfdf5) on 2,048 real experts of Qwen3.8-Flash-Next GSQ-RCO IQ3_S, AVX2 only,
the way a remote CPU worker would: the token rows arrive already quantized, then gate/up, SwiGLU, hidden quantization
and down. Nothing here talks to the network.

## Run it (one line)

Copy the folder to the i7 (USB stick or home network), open a Linux terminal or a WSL (Ubuntu) window, and run:

```sh
cd ~/x14-i7bench && sh run.sh
```

If the folder is still on the stick, copy it into your home folder in the same line first. Under WSL a stick that
Windows shows as drive D: is `/mnt/d`; under Linux it is under `/media/<your name>/<stick name>`:

```sh
cp -r /mnt/d/x14-i7bench ~/ && cd ~/x14-i7bench && sh run.sh
```

It takes about 2-4 minutes. It writes `x14-result-YYYYMMDD-HHMMSS.txt` into the folder. Bring that one file back.

## What it needs

- An x86-64 CPU with AVX2, FMA and F16C (any Intel Core 12th-14th gen has them). The program checks this first.
- Linux (any kernel from 3.2 on) or WSL 2 on Windows 10/11. Nothing to install: `x14bench` is one static program.
  No root, no network, no downloads.
- Free memory: the experts stay in RAM (4.2 GB). The run wants MemAvailable of at least about 6.4 GiB (6.9 GB) and stops
  with a message if there is less.
- Disk: 4.18 GB for the folder. Every file is under 1.1 GB, so a FAT32 stick works.
- Close heavy programs while it runs. On Windows, set the power plan to the best-performance one.

## What it does

1. **Preflight (no timing).** Prints the ISA path (which engine kernel each format takes on this CPU), then checks every
   format against a float64 reference built from ggml's own dequantization (gate/up rows, down rows, and the whole
   expert), and runs every job type once through the engine's pool and compares it bit for bit with direct kernel
   calls. If anything fails, it stops before timing.
2. **Load.** Reads the 4 expert files into RAM, checks their sha256 against `fixture/manifest.tsv` (a bad copy stops the
   run), touches every page, and tries to lock them in RAM. Nothing is read from disk or USB after this.
3. **Timing.** Per CPU config, 3,000 warm-up jobs, then 63,000 timed jobs (6 job types x 7 formats x 1,500 each, in one
   random order that is the same for every config), with a 200 us pause between jobs. A job is 1, 2 or 3 different
   experts of one layer, each with 1 or 2 token rows. Its time runs from the call until every output is written.
   An expert is never reused by the next job, and at least 212 MiB of other experts are read between two uses of one.
   The timed part is checked for page faults, swap traffic and expert pages that left RAM; each config says CLEAN or
   NOT CLEAN.

CPU configs (explicit CPU lists, printed with their affinity masks in the result file):

| name | threads | where |
|---|---|---|
| P8 | 8 | one thread on each P-core (the submitting thread works too, plus 7 pool workers) |
| C20 | 20 | one thread on each physical core (8 P + 12 E) |
| P16s | 16 | both hardware threads of the 8 P-cores (optional arm) |
| L28 | 28 | every logical CPU (optional arm) |

The P/E cores are found when it runs (CPUID core type on each CPU, checked against Linux's own lists). **Under WSL the
P-only arms (P8, P16s) are reported as UNAVAILABLE**: Windows moves WSL's virtual CPUs between cores, so which one is a
P-core cannot be verified. C20 and L28 still run there, marked "not verified". For the P8 numbers, boot Linux natively
(an Ubuntu live USB is enough) and run the same line.

## The result file

- build: the program's sha256, what it was built from, and the fixture's sha256s
- machine: CPU, P/E cores and how they were verified, RAM, WSL or not
- ISA path, format coverage (all 7 gate-up/down formats of this model) and the correctness table
- per config: the CPU layout, the fault/swap check, and p50/p90/p99 latency per job type and format, with the
  effective expert bandwidth (unique expert weight bytes in a job / its latency)
- WEIGHTED rows: the formats mixed by how much of each the CPU actually serves (per-layer CPU-served counts measured on
  the main PC, in `fixture/manifest.tsv`); "per-layer equal" rows for comparison
- **PASS LINES**: pass = the weighted median single-expert job (1 row) is at most about 102 us (about 20 GB/s). The p99
  is printed beside it, separately. A pass means "worth a separate network experiment", nothing more.
- a tsv block at the end for scripts

## Options

`sh run.sh` passes options on to `x14bench`:

- `--configs P8,C20` - run only these configs (default `P8,C20,P16s,L28`)
- `--samples 1500` - timed jobs per job type and format
- `--gap-us 200` - pause between jobs (0 = back to back)
- `--thp on` - transparent huge pages for the experts (default off: 4 KiB pages, as the engine's arena)
- `--mem-floor-gib 2` - how much MemAvailable must be left after loading
- `--preflight-only` - correctness and ISA path only, no timing (loads only 21 experts; add `--full-load` to load and
  check all of them)

## Folder

| item | what |
|---|---|
| `x14bench` | the benchmark, static x86-64, AVX2 only (sha256 `da9e962cfd78397024223de701a1f8c7574a8491cb2744c80d3376f65fc4a193`) |
| `run.sh` | the one-line runner |
| `fixture/` | `experts-00.bin` .. `experts-03.bin` (2,048 whole experts, 3.88 GiB) and `manifest.tsv` |
| `src/` | the sources, build and test scripts it was made with, and this PC's preflight result (`preflight-buildpc-20261113.txt`) |
| `SHA256SUMS` | `sha256sum -c SHA256SUMS` checks the copy (optional: the program checks the experts itself) |

Measured size: 4,177,478,439 bytes = 4.18 GB = 3.9 GiB (`du -sb`, 23 files), almost all of it `fixture/`.

**AVX2 only, checked.** No AVX-512 file of the engine is compiled in (their four entry points are stubs that would
stop the program), ggml is built with `-mavx2 -mfma -mf16c -mbmi2` and nothing wider, and glibc's AVX-512/EVEX string
functions are replaced by jumps to their AVX2 versions (`src/glibc_evex_shim.S`). `objdump` of the whole binary finds
0 EVEX instructions and no zmm, k-mask or xmm/ymm16-31 register (`src/check_isa.py`). The engine's AVX-VNNI kernels
(VEX-encoded, which the i7 has) are used where the CPU reports AVX-VNNI, as the engine does.
