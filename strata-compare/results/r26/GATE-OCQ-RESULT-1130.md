# OWN_CPU_QUANT=ON on P3's base: OCQ EXACT, bit-exact against the current pool (2026-11-30)

**Karl's rule (11-23):** "It must be bit-exact against the current pool (fixtures + twin replay), and our CPU-pool patches must
carry over. If it isn't exact, it goes under the NLL + KL rule." Plan: results/r26/OCQ-PLAN-1130.md. Gate: work/r26/gate-ocq/
(generated from the reviewed fixtures gate; review FINDINGS -> fixed -> re-review CLEAN; selftest 71/0, mock 66/66).

**Run 2: 09:05-09:24, 8080 down 16 min, kernel check after ok. Nothing switched.**

| condition | result |
|---|---|
| 1. the natural replay of RECL through both pools, OFF vs ON | **byte-identical**: 5,689 rows in 1,442 windows (every row's pick, the top-8 logits at %.9g, the full row's FNV-1a hash) |
| 2. the twin: the changed-rejected-rows fixture FX through both pools, FXoff vs FXon | **byte-identical**: 5,700 rows in 1,449 windows |
| 3. the negative control: OFF vs CTLmt (STRATA_IQ_MT_MIN=1, a rounding-level change inside the CPU pool) | **differs on all 5,689 rows**, first at request 0 window 0 row 0: the comparison does see a CPU-pool rounding change |
| premise: determinism | OFF = OFFrep, ON = ONrep, both byte-identical |
| INFO: CTLmt vs ONmt (every group on the multi-row kernels) | byte-identical |

- **The engines** (record / replay diag builds, never served): OFF = engine-r26p0217rr dc9a58817ebb (-DSTRATA_OWN_CPU_QUANT=OFF,
  the ggml-cpu pool); ON = engine-r26p0217rr-ocq 1916cdf4eb7a (the same branch, head and tree, ON: the Strata quant layer).
  Each binary holds only its own pool's start string (checked).
- **The form:** P2's test form, the fixtures' frozen form, P3's STRATA_POOL_DEP=1, the served rule (STRATA_IQ_MT_MIN unset) except
  the control arms. The fork stays off: a drafting switch outside the CPU pool; the replay fixes the windows.
- **Our CPU-pool patches carry over:** none of our 39 commits sits in OFF-only code; STRATA_IQ_MT_MIN and STRATA_POOL_DEP are read
  the same way in both builds. The ON engine's CPU ctest: 171 pass / 7 skip / 1 fail (cuda_spill_guard, failing on the OFF build
  too); quant_parity, pool_determinism (with and without POOL_DEP), the i-quant parity tests and kq512_parity pass.
- **What the gate cannot see** (the review): `--mtp-q4` (P3 does not use it; the replay skips the drafter), opt-in paths tied to the
  ggml-cpu flavour (STRATA_CPU_IQ_ALL_EXACT1, STRATA_KQ256), P3's fork (off in every arm), prompts longer than the 6 requests.
- **Run 1** (08:37-08:53) had the same data (5,437 + 5,448 rows byte-identical, the control seen, determinism both sides) but was
  NOT AVAILABLE by a gate bug of mine: the GPU watch took every ON arm's own engine for a foreign GPU user (ours() knew only the
  OFF engine's folder). Fixed in the generator (ours() and our_exe_pids() take both folders; the mock's ON fakes now run from the
  ON folder; a swap scenario on an ON arm added). Its outputs: results/r26/gate-ocq-prev-1130-090542/.

**Next (Karl's order):** the speed comparison of P3 on the ON engine (engine-r26p0217s2-ocq 02bb6c6da19f) against P3 as served,
in every part (decode, cold and warm prompts, short prompts), then the report to Karl - before the switch-acted traces and
DEQUANT_SIDE. On P3's base, ON brings only v0.2.17's quant layer; the v0.2.19 / v0.2.20 CPU kernels (ZMM dots, dot_x4, SIMD
quantize_q8_K) and #7075 come with the rebase.
