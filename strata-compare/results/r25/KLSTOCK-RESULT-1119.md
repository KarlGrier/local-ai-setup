# Stock v0.2.16 does not show the port's text-loss shift; our STRATA_GR_FORK does (2026-11-19, Karl's stage-1 item 3)

**The gap:** work/r25/klstock-1119/gap-klstock.sh (reviewed, then re-reviewed CLEAN WITH LOWS; .ready fced5e12220f), 10:34-11:03.
8080 was down 27 min; the kernel check after is ok, and the daily (153ce47d3ef0) is back. Nothing switched.
- Port_gap4 logged a one-off push-out ("348 MB swapped out while P028x started").

**The method:** the stage-1 KL check (work/r22/pf_yardstick.py long40; work/r22/kernel_rule3.py against gap 8's references
ref / unfused / cpushare). Every arm used the stage-1 gate's ST args.

| arm | engine | env | KL mean | KL p90 | rows KL > 1 | top-1 changed | NLL (vs ref 4.1273) | rule |
|---|---|---|---|---|---|---|---|---|
| bound | | | <= 0.401 | <= 0.403 | <= 4 | <= 5 | <= +0.086 | |
| unfused (ref) | P021n | | 0.162 | 0.366 | 3 | 5 | 4.2055 (+0.078) | |
| cpushare (ref) | P021n | CPU share 0.4 | 0.365 | 0.215 | 3 | 5 | 4.0883 (-0.039) | |
| **S16E** | stock v0.2.16, built like the port | the port's env minus our 5 switches | 0.112 | 0.281 | 1 | 3 | **4.1292 (+0.002)** | **PASS** |
| S16D | stock v0.2.16, default CMake options | CUDA only (upstream defaults) | 0.243 | 0.826 | 4 | 6 | 4.1865 (+0.059) | FAIL (p90, top-1) |
| S13D | stock v0.2.13, default build | CUDA only (upstream defaults) | 0.508 | 0.967 | 4 | 5 | 3.9398 (-0.188) | FAIL (mean, p90) |
| p215 (stage 1) | the port | the port's env | 0.100 | 0.188 | 1 | 3 | **4.3132 (+0.186)** | FAIL (NLL) |

**The answer:**
- Run with the port's settings, upstream's prompt kernels on v0.2.16 pass every part of the rule. NLL is +0.002.
- At upstream's own defaults (S16D) the text loss is also inside the bound (+0.059). Its p90 and top-1 count fail only
  because those defaults (own CPU quant, the new defaults) are not the reference's settings; that is distance from our
  reference, not loss.
- **So there is no upstream issue to draft.** The +0.186 NLL shift is ours. It sits between S16E and p215, which differ
  only in:
  - our 34 stage-1 commits;
  - our five env switches: STRATA_GR_FORK, STRATA_ROUTER_Q8K, STRATA_COST_GATE, STRATA_DRAFT_CUM, STRATA_SPEC_EXACT;
  - the chat-cache server flags (unused by the CLI yardstick).

**The prime suspect is STRATA_GR_FORK.**
- It is the fork of the hyper-connection read (fused_gr_read_multi), called from verify.cpp and mtp.cpp.
- On v0.1.39 it needed its own scratch because batched PLE wrote into xn_ (2adf76d02), and v0.2.16 rewrote that batched
  code.
- STRATA_ROUTER_Q8K only writes the CPU pool's rows, and the yardstick runs every prompt expert on the GPU. The other
  three switches are decode-only.
- Gap 8's reference ran with all five on.

## The diagnostic gap: STRATA_GR_FORK alone carries the shift

**The gap:** work/r25/kldiag-1119/gap-kldiag.sh (review CLEAN WITH LOWS; .ready 1ed42ef18808), 11:11-11:39. 8080 was down
27 min; the kernel check after is ok, and the daily is back. No prompt reused a cached token in any arm. Three arms of the
port's own engine (engine-r25p0216 9e4ace6cd6d3), each from the stage-1 gate's PH config:

| arm | env | KL mean | KL p90 | rows > 1 | top-1 changed | NLL | rule |
|---|---|---|---|---|---|---|---|
| PSW0 | all five of our switches off | 0.112368 | 0.280592 | 1 | 3 | 4.1292 (+0.002) | PASS |
| **PF0** | **only STRATA_GR_FORK=0** | 0.112368 | 0.280592 | 1 | 3 | **4.1292 (+0.002)** | **PASS** |
| PQ0 | only STRATA_ROUTER_Q8K=0 (fork on) | 0.100351 | 0.188334 | 1 | 3 | 4.3132 (+0.186) | FAIL (NLL) |
| p215 (stage 1) | the port's env (fork on) | 0.100351 | 0.188334 | 1 | 3 | 4.3132 (+0.186) | FAIL (NLL) |
| S16E (stock) | stock v0.2.16, the port's env minus our switches | 0.112368 | 0.280592 | 1 | 3 | 4.1292 (+0.002) | PASS |

- **Byte-compared:** with the fork off, the port's 40 first-token logit files are identical to stock v0.2.16's (S16E:
  0 of 40 differ) and to PSW0's. With it on, PQ0's 40 files are identical to stage 1's p215. So the other four switches
  do not move these logits, and the fork moves all of the shift.
- **The fork passed this same check on the v0.2.13 port** (results/r23/port-0213/gate/kl3-p213.txt: NLL 4.1034, -0.024,
  GR_FORK=1).
- **Our four fork commits are identical in both ports** apart from paths (a79076cf0 / 2adf76d02 / fec862ff6 / 0e50659ec vs
  r23's b9c481a5c / b90809a09 / 8845ede61 / 1f0a6eef7), and upstream's fused_gr.cu changed only for HIP since v0.2.13.
- So something upstream changed between v0.2.13 and v0.2.16 around the read no longer suits the fork. The likeliest places
  are the read's callers: verify.cpp's grouped read with the fork's two scratch slots, mtp.cpp's calls on xn_, or how the
  prompt's last rows now reach the read. Not found yet.
- **The daily is not affected:** P028x (v0.2.8 + fork) was checked on its own base, and gap 8's reference ran with the
  fork on P021n.
- **What the fork is worth:** decode +2.3 / +2.7 % when adopted (round 11 B.1).

**For stage 2:**
- The port runs with STRATA_GR_FORK=0. On the prompt path that is bit-for-bit stock v0.2.16.
- Decode is measured again without the fork. Stage 1's "at least as fast" included it.
- The fork goes back on only after a fix passes kernel_rule3 again. Finding the cause is a desk task, then one KL arm.

## 11-20 00:23-00:42: the fork on with our v2 prompt kernels (kldiag2)

**The gap:** work/r25/kldiag2-1119/ (review CLEAN WITH LOWS). 8080 was down 19 min; the kernel check after is ok. Two arms
of the stage-2 engine (engine-r25p0216s2), each from gate 2A's P2H config:

| arm | env | NLL | rule | logits vs stage 1's p215 |
|---|---|---|---|---|
| P2F | the fork on, v2 on | 4.3132 (+0.186) | FAIL (NLL) | **0 of 40 differ** |
| P2FN | the fork on, v2 off (the control) | 4.3132 (+0.186) | FAIL (NLL) | 0 of 40 differ |
| P2H (gate 2A) | the fork off, v2 on | 4.1292 (+0.002) | PASS | (= stock S16E byte for byte) |

**What this shows:**
- **The fork is broken on v0.2.16 whichever prompt kernels run.** With it on, the logits are the same bytes as stage 1's,
  with v2 or without.
- So it is deterministic, not a race or a layout side effect.

**Ruled out at the desk:**
- the fork's source and every header it includes: identical between the v0.2.13 and v0.2.16 ports, apart from one
  HIP-only line;
- fused_gr.cu's compile flags: the same (-O3, sm_89 + sm_120);
- the call arguments, the scratch sizes, the arena zeroing, the token groups, the head read's Q8 branch and HC_UPMIX;
- the Q8-image consumers (q8_attn / q8_ffn / q8_head all checked);
- the weight loading: no change since v0.2.13;
- the prompt loan: expert slots, not the verifier's arena.

gr_parity (the fork against upstream's read on the GPU) passes in gate 2A. So the kernel agrees in isolation, and the
break is in its integration on v0.2.16.

**The next step:** a diagnostic "shadow" switch on its own branch, never served:
- with the fork on, it runs upstream's read beside it at every call site (layer, half, head, the drafter);
- it logs the first place their outputs differ beyond rounding;
- then one short long40 run.

The fork stays off in stage 2 until a fix passes kernel_rule3.

## 11-20 09:59-10:09: the shadow switch says the fork is rounding-level; the NLL rule fails on high-NLL rows

**The gap:** work/r25/gate-0216fk/ (review CLEAN WITH LOWS). 8080 was down ~10 min; the kernel check after is ok.
- The engine: engine-r25p0216fk (diagnostic branch r25-port0216-fk, never served) with STRATA_GR_FORK=1 +
  STRATA_GR_FORK_SHADOW=1.
- The shadow's own GPU selftest: 69 checks, 0 failures, including its must-fail control.

**The shadow:** upstream's read was run beside the fork at every fork call site and compared.
- **NO DIVERGENCE in 3,880 fork reads** (40 windows x 97 reads: 48 layers x 2 halves + the head). For mixed, max rel
  1.25e-06 (max abs 7.6e-06); for inject, 5.3e-07. They differ at the bit level everywhere, as a different summation order
  should, and never beyond rounding.
- **The fork's scratch counters were 0 before and after every read.** No foreign writer of the fork scratch; the xn_
  overrun hunch is not it.
- **The shadow did not perturb the run:** FK's 40 logit files are byte-identical to kldiag2's P2F (the same NLL +0.186).

**So the fork's reads are rounding-level on v0.2.16, and the kernel_rule3 failure is the NLL check:**
- KL to the reference: the fork 0.100 mean / 0.188 p90, against stock v0.2.16's 0.112 / 0.281. The fork is CLOSER to the
  reference, which itself ran with the fork, on P021n.
- NLL: +6.62 nats over 36 rows against stock (mean +0.184), spread over several rows whose true next token is very
  unlikely for every build:

| row | fork | stock | ref |
|---|---|---|---|
| 32k-28672 | 11.63 | 9.51 | 12.38 |
| ldrsyn20k-7680 | 1.93 | 0.21 | 0.65 |
| tf-long28k-21504 | 7.33 | 6.42 | 6.07 |
| ldrsyn20k-9728 | 11.78 | 10.95 | 11.49 |
| tf-long64k-17408 | 14.23 | 13.42 | 11.22 |
| 32k-12288 | 1.45 | 1.06 | 2.50 |

- On rows like these, the log of a tiny probability swings by nats with rounding. Example: on 32k-28672 the fork is nearer
  the reference than stock is.

**The q2n check:** stock v0.2.16 fails prefill_fused_iq_test_q2n at q4_mid with the same message and the same numbers as
the port (the model vs FP32 rel RMS 1.947e-02). It is upstream's threshold at the synthetic q4 shape, not a port defect.

**For Karl (the rule is his; the fork stays off meanwhile):**
- The fork is worth ~3 % decode (gate 2B).
- A more robust text check would average this noise out: the text NLL over thousands of tokens (the 10-26 yardstick's
  "text NLL over the base" form), not 36 first-token rows. Run fork on vs off on v0.2.16 / v0.2.17 and judge it by the
  rounding band.
- Options:
  - (a) keep kernel_rule3 as it is: the fork stays off;
  - (b) add the long-text NLL check, and let the fork come back if it and every other rule pass;
  - (c) another form of your choosing.

Measured and drafted with Claude Code.
