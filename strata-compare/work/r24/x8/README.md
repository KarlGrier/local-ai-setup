# X8 prototype: the packed BF16 hyper-connection read (r24, 2026-11-13)

This is X8 from `results/r24/PLAN-EXPERIMENTAL-1113.md`, built at the desk. Nothing here has run on a GPU.
- **The packer** (`x8_pack.py`) stores the GGUF's 290 BF16 HC tensors in X1's lossless 4-bit exponent-offset form.
- **One fused CUDA kernel pair** (`src/x8_packed_gr.cu`): the served GR_FORK down and up kernels, line for line. The
  only change is how the weights are read: from the packed planes, with each BF16 value rebuilt in registers inside
  the read.
- **A standalone GPU test** (`bin/x8_gputest`) checks the packed read against the served HC read. It runs only in a
  gap, on the RTX 5080.

## How the gap runs it

Run it inside a gap, on its own:
- 8080 stopped, the gap driver holding `tmp/gpu-test.lock` (the binary checks this and refuses otherwise);
- no other scored measurement at the same time (it reads 2.3 GB from disk, hashes it and holds it in host memory until
  the upload).

One command line:

```
/home/USER/ai-speed-testing/strata-compare/work/r24/x8/bin/x8_gputest --manifest /home/USER/ai-speed-testing/strata-compare/work/r24/x8/pack/x8_manifest.tsv --out /home/USER/ai-speed-testing/strata-compare/work/r24/x8/results/x8-gap-$(date +%m%d-%H%M%S).txt 8>&- 9>&-
```

- **Run time:** about 1 minute; about 2 minutes worst case.
  - Reading and checking the inputs takes ~5-15 s: 0.99 GB of pack plus 1.28 GB of GGUF ranges, with CRC32 and sha256,
    all before the CUDA context is created.
  - The GPU part takes ~20-40 s: (a) ~0.1 s, (b) 3,104 read pairs ~1 s, (c) 100 + 2 x 40 interleaved rounds of
    16 graphs of 96 reads.
  - `--rounds N` (4-400, default 100) scales (c).
- **Output:**
  - one text file, `--out`. It refuses to overwrite an existing file. The same text goes to stdout.
  - **The result line** is always the last line, in one stable format:
    `X8 RESULT: PASS|FAIL|ERROR|REFUSED (exit N)`, optionally followed by `; ` and a one-line note. What it prints:

    | outcome | line |
    |---|---|
    | pass | `X8 RESULT: PASS (exit 0); the timing is information for the X8 grade` |
    | fail | `X8 RESULT: FAIL (exit 1); the timing is information for the X8 grade` |
    | error or refusal | `X8 RESULT: ERROR (exit 2); <reason>` or `X8 RESULT: REFUSED (exit 3); <reason>` (the reason also on the line above) |
    | an `exit()` inside the served object or the x8 read | `X8 RESULT: ERROR (exit 2); early exit inside the served object or the x8 read` |

    The last case covers the served object's own argument and launch checks, which call `exit(1)` after a message on
    stderr. An atexit guard turns them into this line and exit 2, so exit 1 always means a real equality FAIL with
    its result line.
  - **The timing summary** is machine-readable, `X8 TIMING` lines just before the end:

    ```
    X8 TIMING kind=full T=<1..8> rounds=100 served_us_med= served_us_mean= packed_us_med= packed_us_mean= ratio_med= ratio_ci95_lo= ratio_ci95_hi=
    X8 TIMING kind=full T=1-8 weights=equal rounds=100 served_us_mean= packed_us_mean= ratio_med= ratio_ci95_lo= ratio_ci95_hi=
    ```

    - Times are in us per read; a window has 96 reads.
    - `ratio` = packed / served, paired by round; its median and the 95 % percentile-bootstrap interval are over the
      rounds (2,000 resamples, fixed seed).
    - The `T=1-8 weights=equal` line: per round, the sum over the 8 widths of the packed time divided by the sum of the
      served time, i.e. every width weighted equally. Its `*_us_mean` values are the plain means over the widths.
    - A width-histogram weighting can be built from the per-width lines (use the means).
    - `kind=down` and `kind=up` lines follow, from the attribution rounds (40 rounds each).
- **Exit code:**

  | code | meaning |
  |---|---|
  | 0 | PASS: every equality check passed |
  | 1 | FAIL: an equality check failed |
  | 2 | ERROR: CUDA, I/O, a CRC mismatch or bad input |
  | 3 | REFUSED: see below |

- **It refuses (exit 3) before any CUDA call** when:
  - `/home/USER/ai-speed-testing/strata-compare/tmp/gpu-test.lock` is not held by another process, i.e. it is not
    running inside a gap.
    - The check is read-only: an flock or POSIX lock on that inode in `/proc/locks`, waiters not counted. The binary
      never takes the lock.
    - `--i-hold-the-lock` skips it. That flag is for the gap driver only, and only if its locking is not visible there.
  - MemAvailable is below the 12 GiB floor; before loading it must also cover the 2.3 GB of inputs plus 512 MiB, and it
    is checked again after loading;
  - the RTX 5080 is not found exactly once;
  - any compute process is on the 5080, or any graphics process other than Xorg's context (Xorg is always there,
    15 MiB);
  - more than 512 MiB of the 5080's VRAM is in use.
    - This is NVML v2's `used`, without `reserved`; both values are printed.
    - If `nvmlDeviceGetMemoryInfo_v2` is missing, v1's `used` (reserved included) is used, and the line says so.
- **Only the 5080 is used.**
  - It sets `CUDA_VISIBLE_DEVICES` to the 5080's UUID.
  - It then requires exactly one CUDA device: an RTX 5080, sm_120, at the PCI bus NVML reported.
  - It never touches the 4060 Ti.
- **Environment:** it sets `STRATA_GR_FORK=1`, the served form, and unsets `STRATA_HC_PERSIST`, `STRATA_HC_Q8`,
  `STRATA_HC_REQ8`, `STRATA_QFUSE`, `STRATA_GR_V3`, `STRATA_HC_SPLIT`, `STRATA_GR_FAST` and `CUDA_LAUNCH_BLOCKING`.
- **Self-identification:** the result file records the binary's sha256, the build id (the sha256 prefixes of every
  source) and the pack's sha256.

## What PASS means

PASS = bit equality at every claimed width and shape. Timing is information for the X8 grade, not part of PASS.

- **(a) Weight round trip on the GPU.**
  - Covers every value of all 290 packed tensors: 639,631,360 values.
  - Each value is rebuilt by the read's own decoder and lane maps and compared bitwise with the GGUF's BF16:
    - the down read's map for 10240-long rows (one warp per 512-value tile);
    - the up read's map for 320-long rows.
  - The escapes it patches must equal the pack's count, 81,670.
- **(b) Output equality against the served HC read.**
  - The reference is the engine's own `fused_gr_read_multi` with `STRATA_GR_FORK=1` (see "Reference" below).
  - It is compared with `x8::read_multi` at widths 1-8 on every real shape:
    - the 96 per-layer reads (48 layers x attention/FFN half): packed down/up, BF16 inject;
    - the final mixer (`output_hc_*`, no inject).
  - Each shape runs with the pending write off and on, and with two activation seeds: 3,104 read pairs.
  - Every output float is compared bitwise: R_out, inject_out, lo, rs and mixed.
  - The served outputs must also be non-trivial in **every (width, shape) pair**: 776 pairs, not summed. Each of a
    pair's 4 cases needs no non-finite float, and a non-zero lo and mixed. The smallest non-zero share is printed.
- **Chained graphs.** After the timed rounds, each width's two state chains (8 x 103 x 96 reads each) must be
  bitwise equal.

## What it times, (c)

**Setup:**
- One decode window's 96 per-layer reads are one CUDA graph per width (1-8) and per read:
  - pending write on;
  - the verifier's inject ping-pong;
  - the 48 layers' real tensors, so the weights come cold from DRAM, not L2.
- 100 interleaved rounds: the order alternates per round and width, and the widths rotate. CUDA events go around each
  graph.
- Then down-only and up-only graphs (40 rounds each). They are built from the very kernel launches, with the same
  parameters, that a captured read made.

**Reported:**
- us per read: median, p10/p90, mean +- sd and min.
- The paired packed/served ratio, with a 95 % bootstrap interval.
- The saving per window: 96 reads.
- SM/memory clocks, temperature, power and clock-event reasons before and after.
- Each kernel's registers, spills, static smem, blocks per SM, occupancy and waves, at runtime.

**Included in the packed read's time:** indexing, the patch path and its scratch. Its scratch is the fork's own
26,368 floats, and nothing else. No BF16 matrix is written anywhere: this is the fused design, not a rebuild-then-multiply.

## Reference: the served code, as built

- The test links `ref/fused_gr.cu.o` unchanged: sha256 `f3990dd36a2c`.
  - This is the A0 engine build's object of `src/kernels/cuda/fused_gr.cu`, branch r24-diag fb31f7447.
  - That file and every kernel header are unchanged since the served f381bfdf5.
  - It is the `libstrata_kernels.a` member linked into `engine-r24diag/strata`.
- `build/sass-compare.txt`: the 12 fork kernels' sm_120 SASS in the binary (instructions and encodings) is
  byte-identical to the object's.
- Why link and not include:
  - A probe (`build/solo/`) compiled the unchanged source alone with these flags, and it reproduces the object
    exactly.
  - The same source compiled into one TU with other kernels gets different register allocation
    (`build/solo/ptxas.include-attempt.log`).
- Per-kernel fork handles for attribution and attributes come from the kernel nodes of a captured served read.
- All sources come from git's object store (`git archive` of branch r24-diag into `ref-src/`). The strata-r24diag
  working tree is in use by another session and is not read.

## Files

| file | what |
|---|---|
| `x8_pack.py` | the packer + CPU round trip (run through nogap-run; reads each GGUF tensor once, then DONTNEED) |
| `x8_pack_selftest.py` | the codec on synthetic edge cases: zeros, subnormals, inf/nan, dense escapes |
| `pack/x8_pack.bin`, `pack/x8_manifest.tsv`, `pack/pack_summary.json`, `pack/pack.log` | the packed form (one pooled allocation), its manifest (offsets, CRC32 of the originals and of each pack region, escapes), totals |
| `src/x8_packed_gr.hpp` / `src/x8_packed_gr.cu` | the packed read's API and kernels (plus the round-trip kernels) |
| `src/x8_format.cuh` | the device decoder, plus the fork's geometry and helpers copied verbatim (checked by `tools/verbatim_check.py`) |
| `src/x8_gputest.cu` | the test harness |
| `ref/fused_gr.cu.o` (+ `.flags`) | the served object, linked unchanged |
| `build.sh` | the build: nogap-run, nice 19, CUDA 13.3, sm_120, the engine's flags for fused_gr.cu, `-Xptxas -v` |
| `tools/decoder_mirror.py` (+ `_selftest.py`) | a numpy mirror of the device decoder, operation for operation, run on the whole pack: all 290 tensors give the GGUF's CRC32 |
| `build/` | `ptxas-kernels.txt`, `res-usage.txt` (fork vs X8 side by side), `sass-compare.txt`, `kernel-diff.txt` (fork vs X8 source), `SHA256SUMS`, logs |

**Rebuild:**

```
bash /home/USER/ai-speed-testing/strata-compare/work/r23/nogap-run.sh /home/USER/ai-speed-testing/strata-compare/work/r24/x8/build/build.log bash /home/USER/ai-speed-testing/strata-compare/work/r24/x8/build.sh
```

**Repack:**

```
bash /home/USER/ai-speed-testing/strata-compare/work/r23/nogap-run.sh /home/USER/ai-speed-testing/strata-compare/work/r24/x8/pack/pack.log /home/USER/ai-speed-testing/strata-compare/.venv/bin/python -I -B /home/USER/ai-speed-testing/strata-compare/work/r24/x8/x8_pack.py /home/USER/ai-speed-testing/strata-compare/models/ISTA-GSQ-RCO/IQ3_S/Qwen3.8-Flash-Next-GSQ-RCO-IQ3_S-00001-of-00002.gguf /home/USER/ai-speed-testing/strata-compare/work/r24/x8/pack /home/USER/ai-speed-testing/strata-compare/results/r24/X1/scan.json
```

The packer replaces the pack, so the manifest's sha256 changes; rebuild afterwards so SHA256SUMS follows.
