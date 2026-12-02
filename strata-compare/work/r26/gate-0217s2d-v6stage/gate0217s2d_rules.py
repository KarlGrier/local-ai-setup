#!/usr/bin/env python3
"""gate0217s2d_rules.py - r26 (written 2026-11-20 at the desk, NOT RUN on gate data; only its selftest ran, on stored and
synthetic data; v6 added 11-20 afternoon by scratch/v6/edit_rules.py, every edit counted): GATE 2D-v17, v0.2.17'S NEW DEFAULTS ONE AT A TIME (results/r25/STAGE2-PLAN-1119.md 2D item 3, Karl 11-20:
"each must be bit-exact on our setup, the 2D method"; results/r26/GATE-0217-2C-2D.md). Six gaps, each ONE ARM judged ON ITS
OWN against P2 (results/r26/port0217/r26-port0217-s2.json on engine-r26p0217s2 f078f2684360: every v0.2.17 default pinned off),
each later part refused until the earlier part's verdict exists:
  2D-v17-1 (v1)  PL = P2 with STRATA_L2_PF=1         (P2 pins 0)  a DECODE default   tag letter L
  2D-v17-2 (v2)  PQ = P2 with STRATA_Q80_ROWS1=1     (P2 pins 0)  a DECODE default   tag letter Q
  2D-v17-3 (v3)  PE = P2 with STRATA_EXP_MODE=8      (P2 pins 0)  a DECODE default   tag letter E
  2D-v17-4 (v4)  PD = P2 with STRATA_POOL_DEP=1      (P2 pins 0)  a DECODE default   tag letter D
  2D-v17-5 (v5)  PS = P2 without STRATA_PREFILL_CPU_SHARE / _MAX / _AUTO: the link-aware CPU prompt share   tag letter S
  2D-v17-6 (v6)  PR = P2 with the engine argument --short-read 16 (P2 pins 64)  the FOLLOW-UP read  tag letter R  (Karl 11-20:
                 "--short-read: yes, price it as the sixth 2D part ... measure time to first token on short follow-ups (8-512
                 new tokens) at a long cached context, plus exactness")
The values are v0.2.17's own defaults (engine/src/core/nv_defaults.cpp:68 / 70 / 72 - the sm_120 table, which does not apply on
the 5080 + 4060 Ti anyway: generate.cpp:4333 wants equal compute capabilities, and STRATA_DEFAULTS=026 leaves it out -;
engine/src/kernels/cpu/pool.cpp:854: on unless "0"). The driver: work/r26/gate-0217s2d-v6stage/gap-gate0217s2d.sh PART (started by
gate-start.sh PART); the configs: make_configs0217s2d.py; the prompt client: prompt_client.py (gate 2B's reviewed client, byte
for byte); the decode client: work/r23/confirm-0213/confirm_client.py (the seeded six). Built from the reviewed gate 2D
(work/r25/gate-0216s2d/: its machinery, its exact7 against a reference with the P2 control, its verdict form and its STRICT
"faster" rule, its cold method) and gate 2B (work/r25/gate-0216s2b/: its decode 4 v 4 on the seeded six with the
acceptance-adjusted metric and its guards, the verdict at slopes 2.3 / 3.03 / 4.2, and its short-prompt part). Written down
BEFORE any run; the driver freezes this text (and the sha256 of every file the gap runs) into the gate's rules.txt before the gap
opens; `decide` flags a later change. NOTHING SWITCHES: 8080 stays the daily (P028x); adoption is Karl's call.

WHAT EACH SWITCH DOES (read 11-20 in the port's source, strata-r26p0217 at 351f41343):
  STRATA_L2_PF (core/verify.cpp:1531-1581; read once, atoi, 0 = off) - while a decode / verify window's graph waits for the CPU
    experts' rows, a low-priority side stream pulls the NEXT layer's dense weights into L2 with prefetch hints. "The hints read
    and write nothing: the window's values are the same bits" (its comment). Only a window of one group, not a batch window,
    not under the stage profiler and not the all-resident graph (our windows: the doorbell graph with CPU / PCIe experts, so it
    acts). It prints, once a process, "strata: STRATA_L2_PF=1: next-layer dense-weight L2 prefetch while the window waits for
    CPU experts (largest layer N MiB)" - the proof it engaged (sl_ and acted_e7).
  STRATA_Q80_ROWS1 (kernels/cuda/native_mmvq.cu:1384 q8_0_rows1; static, "1".. on) - the one-row-per-block Q8_0 dense matvec
    ("each row keeps its own partial sums: the two-row kernel's bits", nv_defaults.cpp) on a device of class 3 (the 12.0 card;
    the 4060 Ti is not class 3). This pack has ONE Q8_0 dense tensor (the GGUF header, read 11-20: blk.47.ffn_down_shexp.weight;
    the pack index keeps it Q8_0), so it can act on one matvec per token at most: a speed change within noise is expected. It
    prints no line: the proof is the engine's environment (armenv / envcli).
  STRATA_EXP_MODE (kernels/cuda/iq_kernels.cu:6190 exp_mode; static atoi; a value >= 0 is used on every card) - the grouped
    native experts' kernel layout: 0 = kExpModeDefault (the CUDA layout, v0.2.16's on both cards), 8 = the mode-8 kernel (the
    group's activations in shared memory with SwiGLU + q8_1 fused). Upstream: "exact against the CUDA layout on UD-Q4_K_XL"
    (nv_defaults.cpp) and "bitwise equal" on P100 / P40; but its own parity test says "mode 8 and the CUDA layout differ in
    summation order" on gfx1151 (native_grouped_parity.cpp:394). Our pack is IQ3_XXS / IQ3_S / IQ2_S / IQ4_XS gate/up and IQ4_NL
    down: THIS GATE MEASURES WHETHER IT IS BIT-EXACT HERE. No line: the proof is the environment.
  STRATA_POOL_DEP (kernels/cpu/pool.cpp:854; on unless "0"; =0 takes v0.2.16's two-phase batch, pool.cpp:1458) - the CPU
    pool's per-expert dependency queue: the same per-expert work in another order of starting ("0.1.63: bit-exact, window
    -2.9 %", its comment). No line: the proof is the environment.
  THE LINK-AWARE CPU PROMPT SHARE (prefill/prefill.cpp:489 link_rule_env / link_rule_on, :3794 arm_cpu_share;
    include/strata/prefill/share_rules.hpp link_rule) - it applies to the DEFAULT-ARMED share only: arm_cpu_share arms the
    default when STRATA_PREFILL_CPU_SHARE is unset (cpu_share_explicit() == -2), and cpu_share_max() / cpu_share_nt() take the
    link rule's limit / expert width only while STRATA_PREFILL_CPU_SHARE_MAX / _NT are unset. P2 sets STRATA_PREFILL_CPU_SHARE=0.4
    and _MAX=1792 (and _AUTO=0), so the rule is inert in P2; the arm removes the three keys (v0.2.17's default form). That
    changes what the CPU does to prompt chunks below the limit: P2 = a FIXED share 0.4 of the experts the card lacks, on chunks
    under 1,792 tokens; PS = the MEASURED share (`auto`: each layer's CPU and GPU times decide how many experts the CPU takes -
    "no measured time then changes which experts the CPU takes" only with --draft-costs, which these configs do not pass) on
    chunks up to the link rule's limit (3,072 at least; F = the missing experts' bytes / the link; a fast link keeps 3,072
    and the pool's own 8-token experts), and chunks between 1,792 and the limit move from the fused (streamed) kernels to the
    staged entry ("strata: prompt kernels: chunks of N tokens or more run ... the fused kernels" names N). It prints "prefill:
    CPU share rule: the card's link reads ..." and "prefill: the CPU share is ON by default for prompt chunks up to N tokens
    (... answers can differ slightly from 0.1.40.3, mean KL ~0.004 below 1024 tokens, ~0.011 at 1-3K)" at the start of every
    engine process (the proof, sl_ / acted_e7). THE EXACTNESS, SAID PLAINLY (the code's own expectation, no rule invented here):
    a row the CPU computes (kq512 / kq256 / the per-token dot) is not the GPU kernels' bits, and the arm moves rows between them
    (and the share is measured, so even a repeat of the arm may move different rows): bits MAY CHANGE AT ROUNDING LEVEL wherever
    a prompt chunk is below the limit - exact7's prompt items (x-p2000's 2,048-token chunk: P2 streams it, PS stages it with the
    share; the short items' 256-token chunks: both share, 0.4 fixed v measured). Karl's rule for 2D is BIT-EXACT: exact7 7/7 is
    required; a difference is NOT EXACT and the arm NOT ADOPTABLE; no rounding-level (KL) rule is applied - that would be a new
    rule, Karl's call.
  --short-read (program/generate.cpp, read 11-20: windows_ok(a, b) - "b - a > req_short_read" -> batched; the cuts {reread_to,
    root_at, message_at, turn_at, n - 1}: a request's fresh tokens are read in PARTS, cut at the last <|im_start|> (turn_at, a
    checkpoint there) and before the last token, "each part below is decided on its own") - a part of at most N fresh tokens
    goes through the decode (verify) windows, a longer one is read batched (the staged fused entry on this build: "shorter
    chunks run 48 on the staged fused entry"). P2 pins 64 (v0.2.16's value here). v0.2.17's default for a CUDA 12.0 card with
    every layer fused-only and the staged entry on is 16 (include/strata/prefill/staged_fo_rule.hpp:47 kSm120ShortRead; its
    BW-12 numbers: "a piece of 17 to 64 tokens reads in about 125-175 ms batched whatever its length, while the windows cost
    about 6.5 ms a token"). THE ARM SETS --short-read 16 EXPLICITLY: generate.cpp resolves the default silently (no line
    prints o.short_read), so no start line can show it resolved to 16 here; by the code's inputs it does (every layer on the
    staged fused entry - the start line -; device 0 = the 5080, cc 12.0; STRATA_SM120_PERF unset), and 16 is then the value
    whichever card is current when generate.cpp asks. --serve only: the CLI (exact7) never reads it, so exact7 must stay 7/7.
    WHERE IT ACTS: a fresh part of 17-64 tokens moves from the windows (P2) to the batched read (PR); <= 16 and > 64 take the
    same path on both arms. THE EXACTNESS, SAID PLAINLY: the windows and the batched kernels are different kernels, so the
    17-64-token parts' K/V rows (and so the first token) may differ in bits; this gate reports EXACT / NOT EXACT per length and
    invents no rounding-level rule (Karl's long-text NLL check, being built, will be the rounding-level judge).

THE BUILDS AND THE REFERENCES (before the gap; a failure is a hard refusal unless noted):
  build_p2 / build8 / buildopts  engine-r26p0217s2 = its SHA256 file = strata-r26p0217/build-r26/strata, SOURCE "v0.2.17 + 39
             commits (branch r26-port0217 HEAD)", 39 commits on v0.2.17, the tree clean, its configure log's 8-row windows, no
             STRATA_MMQ, STRATA_OWN_CPU_QUANT=OFF; AND the binary's sha = the reference's engine_sha (f078f2684360)
  cfg        make_configs0217s2d.py make + check (P2 = 2B's P2 recipe on r26's file, P2H = the identity gate's P2H, THE ONLY CHANGE)
  pins / pins_p2 / pins_p2h   PINS3 (the identity gate's: 2A's 27 + v0.2.17's eight, and the 4 keys) on r26-port0217-s2.json,
             P2.json and P2H.json
  pins_arm / pins_armh        PINS3 on the arm's served and CLI configs with the part's one exception (v1-v4: the key at the
             default's value; v5: the three share keys unset - STRATA_PREFILL_CPU_SHARE_AUTO is one of PINS3's eight; v6: the
             engine argument --short-read 16 in place of P2's 64)
  client_ok  prompt_client.py = gate 2B's reviewed client (sha256 0df9e38709ce) byte for byte
  e7ref_ok   the identity gate's exact7 reference results/r26/gate-0217id/e7ref.json (g17id11201025-p217a): its engine_sha = this
             binary; its config_sha = the sha256 of the identity gate's stored configs/P2H.json; this gate's P2H = that stored
             config (the log and the comment apart); each of its 7 stored outputs hashes to its recorded value now
  reqplan    (v1-v4) confirm0213_rules.py plan: the seeded six (a refusal if not made)
  promptplan (v5) the 16k cold text = stage 1's stored plan (results/r25/gate-0216s1/coldplan.json); 12 short prompts, 8
             counted, each under 1,024 tokens and its own text; the follow-ups 4, 3 counted (2B's check, for 16k)
  srplan     (v6) sr_client.py's plan: the 16k and 128k cold texts = stage 1's stored plan; 24 follow-ups (8 lengths x 3
             rounds, 16 counted); EVERY planned user turn exactly L tokens and the assistant header 7 by the reference tokenizer
             of the port's tree (terminal/tools/strata_tokenizer.py with the pack's tokenizer files: the server's own)
  prev_first (v2-v6) the part before wrote its verdict (results/r26/gate-0217s2d-v{N-1}/verdict.txt): one at a time, in order
STEP 1 EXACT7 at pin 2500 on the arm's CLI form (XH; bringup/lib/exact7.sh REF=g17id11201025-p217a, port0211_rules.py e7gate),
  every item's engine checked as it starts (envcli --mode e7 --kill: env_LABEL_e7) - gate 2D's / 2A's machinery:
  e7_arm     the arm vs the reference: PASS = 7/7 identical with slots MATCHED; FAIL = fewer at MATCHED slots; slots not MATCHED
             = NOT DECIDED (the 10-22 slot-pin rule); a run whose items did not all write an output (rc_e7LABEL) or that was
             left out = NOT DECIDED
  e7_ctl     ONLY WHEN e7_arm FAILED at matched slots after a clean run: P2H again vs the same reference in this gap. PASS = the
             reference reproduces today, so the difference is the switch's -> NOT EXACT; FAIL = it does not -> NOT DECIDED (a
             FLAG); not run (the deadline) -> NOT DECIDED
  guards     "strata patch guards: 7 checked, 0 off" in the arm's x-math (REQUIRED)
  acted_e7   (REQUIRED for v1 and v5; v2-v4 print no line, their proof is envcli) v1: the L2_PF line in at least one of the
             arm's 7 items' logs (which items lack it: INFO); v5: "the CPU share is ON by default" AND "CPU share rule:" in each
             of x-p2000 / x-32k / x-112k (the limit they name: INFO)
STEP 2, v1-v4: DECODE, P2 vs the arm - GATE 2B'S DECODE, UNCHANGED IN METHOD (Karl 11-20: "decode 4 v 4 against P2 on the seeded
  six with the acceptance-adjusted metric and its guards, the verdict at slopes 2.3 / 3.03 / 4.2"): 8 fresh test servers
  P1 X2 X3 P4 P5 X6 X7 P8 (the letter the arm, the digit the start's place), each confirm_client.py --set main (the seeded six:
  think-s1, code-s1, W3-s1, R1-s1, R4-s1, R4-s2). Per start t = generated / windows and m = generated ms / windows over its
  engine runs (r24_rules.py start_stats); adjusted time = m - SLOPE x (t - P2's mean t); adjusted tok/s = 1000 x P2's mean t /
  the mean adjusted time; noise = max(the larger half-range, 2 SE of the difference from the pooled per-start sd - at least the
  fit's 0.29 % -, the 0.3 % floor) (r24's ADJ). THE TWO GUARDS (r24's): (1) acceptance - mean tokens per window beyond 2 SE with
  the per-start sd at least 3.15 % -> NOT DECIDED; (2) the window-width mix at equal acceptance beyond 2 SE with sd at least
  0.33 % -> JUDGED ON RAW tok/s (the speed rule with a 1.6 % floor). Each slope's word: BETTER / WITHIN NOISE / SLOWER.
  THE STRICT "FASTER" RULE (gate 2D's form, copied: faster beyond noise on EVERY measured axis - 2D asked prompt tok/s AND TTFT
  at both sizes; here the axes are the three slopes):
    FASTER        BETTER at 2.3, 3.03 AND 4.2 (judged raw: raw BETTER), both guards ok
    SLOWER        SLOWER at every slope (judged raw: raw SLOWER)
    WITHIN NOISE  no slope SLOWER and not all BETTER
    NOT DECIDED   SLOWER at some slopes only (the verdict depends on the slope: Karl 11-18, it must hold for every slope), the
                  acceptance guard tripped, or fewer than 4 counted starts a side
  (INFO) whether the looser form would hold (no slope SLOWER and BETTER at 3.03), and r24's net FLAG (adjusted BETTER at 3.03
  with the implied net at the arm's own acceptance not positive).
  admits (REQUIRED, judged in decide as 2B's admits_P2) every counted decode start's "fetch: N admissions in W windows" lines
  sum to N > 0 (both arms); cont_P / cont_X (REQUIRED) the answer_room continuations in each arm's decode starts: >= 1, all resumed
  (work/r22/gap9_verdicts.py cont; 2B's cont_P). WORK PER REQUEST (INFO, 2B's).
STEP 2, v5: THE SHORT-PROMPT ROWS AND COLD 16K, P2 vs PS (the share acts on prompt chunks below its limit):
  SHORT - GATE 2B'S SHORT PART, UNCHANGED IN METHOD: 6 fresh test servers (3 passes, P S / S P / P S), each 12 cold prompts of
    ~300 / 500 / 700 / 900 tokens (prompt_client.py --short: round 0 uncounted, rounds 1-2 counted = 8); the 11-07 amendment
    (the chat-cache save before each new conversation excluded from both numbers); per start the mean net TTFT of its 8 counted
    prompts and its engine prompt tok/s; noise = 2B's rel_noise with its 2 % floor; the arms' summed prompt tokens within 2 %.
  COLD 16K - GATE 2D'S COLD METHOD AT 16K: 8 fresh test servers, 4 passes in turned order (P then S on odd passes, S then P on
    even), each the 16k cold prompt (stage 1's text and needle) then 2B's 4 follow-ups (INFO); per start the engine's prompt
    tok/s and the client's TTFT; 2B's counting; noise with the 1 % floor; token counts within 2 %. Its chunks are above the
    share's limit (P2's 1,792; PS's link-rule limit, >= 3,072), so the share should not act there: it is the "not slower" row.
  Each row: FASTER = TTFT below P2's beyond noise AND prompt tok/s above beyond noise (gate 2D's strict form, both measures);
  SLOWER = either beyond noise the wrong way (named); WITHIN NOISE otherwise; NOT DECIDED = fewer than 2 counted starts a side,
  or the work differs. THE v5 SPEED RULE (designed here; an open question for Karl): FASTER = SHORT FASTER and COLD 16K FASTER
  or WITHIN NOISE; SLOWER = either row SLOWER.
  NEEDLES (INFO, 2B's / 2D's): every answer checked (the short prompts' codes, the cold code, the follow-ups); the arm wrong
  more often than P2 -> a FLAG. WARM 16K (INFO, 2D's): the follow-ups' TTFT and 2B's read-count rule (a re-read is a FLAG).
STEP 2, v6: THE FOLLOW-UPS, P2 vs PR (the --short-read part; designed here, Karl 11-20). 16 fresh test servers, 4 passes in
  turned order at each size (pass k: f16 P R, f128 P R on odd passes, R P on even), each sr_client.py --size 16k / 128k: stage
  1's cold prompt (the same text, body and record), then 24 FOLLOW-UPS THAT EACH BRANCH FROM THAT CACHED CONTEXT (the cold user
  message + one new user message): each reuses the cold prompt's own turn checkpoint (P0 - 7 tokens) and reads a user turn of
  EXACTLY L tokens (the part --short-read decides on) + the 7-token assistant header (6 through the windows on both arms, the
  last one the first decode window); L = 8, 16, 24, 32, 48, 64, 128, 512; round 0 uncounted (each length's first use), rounds
  1-2 counted; every follow-up asks logprobs (the top 20). A row's context never holds another row's tokens.
  ON PLAN (every counted row): reused = P0 - 7, read = L + 7, prompt = P0 + L - else the row is left out of that length (named).
  TTFT per start and length = the mean of its 2 counted rows (the client's clock, net of a save before it - none expected);
  noise = 2B's rel_noise with 2B's warm floor (3 %); each length at each size: BETTER (PR's TTFT below P2's beyond noise) /
  SLOWER / WITHIN NOISE; NOT DECIDED with fewer than 3 counted starts a side.
  THE v6 SPEED RULE (the brief's; L2 of the review 11-20): FASTER = BETTER at 24, 32, 48 AND 64 tokens (where it acts) at
  both sizes AND no length SLOWER; SLOWER = a length WHERE IT ACTS slower (named); a SLOWER at 8 / 16 / 128 / 512 (the same
  path on both arms: the in-run noise control) is a tripped control -> NOT DECIDED, never SLOWER; NOT DECIDED also = a length not
  decided (named); else WITHIN NOISE. The headline marks the same-path cells "(same path)".
  THE PER-LENGTH EXACTNESS (the direct check on the path it changes) - S1 of the review 11-20: the SERVED P2 does not repeat
  across fresh starts (the seeded six on v1-v4: up to 4 distinct outputs of one request over 4 P2 starts at identical slots -
  in-run timing: the adaptive tier, the fetch admissions, the PCIe picks), so the served LP comparison cannot decide; it stays
  as INFO (below). THE DECIDING SET IS FROZEN, beside the served starts, at 16k only: the fixtures gate's FX freeze
  (results/r26/gate-0217fx/configs/FX.json: P2 + --expert-cache 2500 --pcie-frac 0 --adapt-swaps 0 + STRATA_ADAPT_FETCH=0;
  NOT its test settings - no STRATA_IQ_MT_MIN, no window record / replay), the configs P2F (--short-read 64) and PRF (16), two
  starts each (x16P1 x16R1 x16R2 x16P2), the same sr_client.py follow-ups; per length and counted round the first token's
  logprobs entry (its token, its logprob and the top 20 with theirs - the engine's LP line, 6 decimals: generate.cpp
  emit_lp_line) as the fingerprint fp1:
    - P2F's two starts identical fp1 at every length and round, AND the same expert-cache slot count ("expert cache N slots")
      in every frozen start - else NOT DECIDED (the frozen form does not repeat);
    - PRF = P2F at 8 / 16 / 128 / 512 (the same path on both) - else NOT DECIDED;
    - at 24 / 32 / 48 / 64: a PRF start != P2F -> NOT EXACT at that length;
    - PRF = P2F at 24-64 -> EXACT only if THE NEGATIVE CONTROL (one start of PNF = P2F at --short-read 0: every part batched,
      x16N1 - run in the gap ONLY in this case, `fzneed`) differs from P2F at 8 or 16 (the probe tells the windows from the
      batched read); the control the same at 8 and 16, or not run -> NOT DECIDED.
  EXACT here means no difference in what the engine records (6 decimals of the top-20 logprobs), not a bitwise compare of the
  logits. THE SERVED SET'S per-length LP comparison (P2's 4 starts as its own control, PR's 4 equal -> "EXACT"): INFO only.
  v6's EXACTNESS = exact7 (7/7 required, as every part) AND the frozen set EXACT at every length; NOT EXACT = exact7 NOT EXACT
  or a frozen length NOT EXACT -> NOT ADOPTABLE under 2D's bit-exact rule, the TTFT numbers INFO, "awaits the long-text NLL
  rule" said.
  NEEDLES (INFO): every follow-up's answer (code / colour / place); the arm wrong more often than P2 -> a FLAG.
START LINES ON EVERY COUNTED START (REQUIRED via startlines_all; 2B's rule + the arm): all five of port0211's wanted lines (the
  v2 line among them), none of the unwanted, the fork 0 and v2 1 in the engine's and the server's environment as it served
  (armenv --dump); AND the part's keys in that environment (engine and server) as the start's arm has them (P: P2's pins; the
  arm: its value, or unset for v5's three); v1: the L2_PF line on every arm start, none on a P2 start; v5: the default-share and
  the share-rule lines on every PS start, no default-share line on a P2 start; v6: the engine's own argv (armenv --dump) has
  --short-read 16 on a PR start and 64 on a P2 start (the "staged fused entry" start line: INFO); the frozen set (S1): 64 on a
  P2F start, 16 on a PRF start, 0 on the control PNF's.
AFTER THE GAP (CPU): lost_answers (#3961's line in no counted start's server log), lossless_P / lossless_X (patchtest.sh lossless
  on each arm's config and its counted starts' engine-log slices) - REQUIRED; v6 (S1): lossless_FP / lossless_FR / lossless_FN
  the same on each frozen config that served (a FAIL = FAIL; the frozen slices are not in lossless_P / _X).

START GATES (every server start, every CLI job; 2D's rule): env_TAG (port0211_rules.py envcheck --ngpu 2 --pins on a served
start; envcli on a CLI job), fenv_TAG (this file's armenv: one engine of the binary's sha, the fetch / instrumentation / fork /
v2 / v0.2.17 / share keys as configured in the engine and its server, the parent's --config), line_TAG (the fetch=2 start line - v6's frozen starts x16*: fzline, NO fetch=2 line, the freeze;
only when the start served), fatal_TAG: a FAIL = FAIL (named). foreign_ / void_ / swap_ (THE STANDING SWAP RULE, Karl 10-26 /
10-27, as work/ds41/tune/tunearm.sh applies it: an engine of this gate with VmSwap > 0, or swap-ins in 5 samples in a row (2 s
apart) while swap use is not falling adding up to >= 4 MB, or swap-outs in 5 samples in a row adding up to >= 4 MB after the
step's first swap-out episode (a new episode after >= 30 s without swap-outs; the first one is logged only, info_swap_TAG) /
rc_ / timeout_ / mem_ (MemAvailable < 12 GB on 2 polls in a row): the start or run is LEFT OUT -> NOT DECIDED where it was
needed (named). THE KERNEL-ERROR STOP as 2D: every gate inside the stop's window or of the step it names is "seen at the stop"
(NOT DECIDED, stopped first), never a FAIL reason.

THE EXACTNESS VERDICT: EXACT = e7_arm PASS (7/7 at matched slots). NOT EXACT = e7_arm FAIL at matched slots with e7_ctl PASS.
Otherwise NOT DECIDED (named). THE BASIS, named in the result text: exact7's seven items (four short prompts with their decode,
x-p2000 / x-32k / x-112k: the prompt path, K/V streaming past 32,768 cells, and their decode) at pin 2500; long40 is not part
of this gate (Karl 11-20: exact7 + the guards).

THE RESULT (verdict.txt, six lines; decision.txt / .json; result-line.txt). Line 1, in this order:
  2D-v17-N FAIL (named)                      a REQUIRED check or a start gate failed (the measurement may not be the arm's)
  2D-v17-N ARM: NOT ADOPTABLE - NOT EXACT    the exactness was decided NOT EXACT (also when other parts are not decided)
  2D-v17-N ARM: NOT ADOPTABLE - SLOWER ...   the speed SLOWER (named)
  2D-v17-N NOT DECIDED (named)               a REQUIRED check, the exactness or the speed not decided, a start left out, a stop
  2D-v17-N ARM: ADOPTABLE - EXACT, FASTER ...   every REQUIRED check passed, EXACT, FASTER, no FLAG on the arm (a PROPOSAL:
                                             Karl decides, nothing switches)
  2D-v17-N ARM: NOT ADOPTABLE - WITHIN NOISE ... / AS MEASURED - a FLAG ...   otherwise
  Lines 2-6: EXACTNESS (the verdict, exact7 and its basis) / DECODE (v1-v4: the decision and the word at each slope) or SHORT
  and COLD 16K (v5) or TTFT (v6: the word at each length and size) / WORK (v1-v4, INFO) or NEEDLES (v5, INFO) or THE TTFT
  NUMBERS (v6, INFO) / PROMPTS NOT MEASURED (v1-v4) or DECODE NOT MEASURED (v5, v6) / NOTHING SWITCHES. Before any switch the final port-vs-daily comparison runs on exactly the config that would be served (Karl
  11-19); the defaults together are left to it.

Subcommands (the driver calls them; Python: .venv/bin/python -I -B, nice 19):
  pins CONFIG [--part P] / armenv EXE CONFIG --sha S [--dump F] [--mock-env F] / client FILE / refs P2H --sha S
  promptplan OUT / srplan OUT / window MINUTES / acted PROF LABEL --part P / e7outs PROF LABEL / startlines STARTLOG [SERVERLOG...] --env F
  --letter L --part P / decode OUTDIR --part P / prompts OUTDIR --part P / sread OUTDIR --part P / rules OUT / decide OUTDIR --part P / selftest
  (every gate subcommand also takes --gate --gates)
"""
from __future__ import annotations

import argparse
import contextlib
import datetime as dt
import hashlib
import importlib.util
import io
import json
import os
import re
import shutil
import statistics as stt
import subprocess
import sys
from pathlib import Path

sys.dont_write_bytecode = True
WS = Path("/home/USER/ai-speed-testing/strata-compare")
GD = WS / "work/r26/gate-0217s2d-v6stage"
RU = WS / "work/r23/port0211_rules.py"
SWR = WS / "work/r23/switch-gap/switch_rules.py"
R24 = WS / "work/r24/gaps/r24_rules.py"
MK = GD / "make_configs0217s2d.py"
PC = GD / "prompt_client.py"
PC_2B = WS / "work/r25/gate-0216s2b/prompt_client.py"
PC_2B_SHA12 = "0df9e38709ce"      # (gate 2B's .ready: "client 0df9e38709ce" - the reviewed client)
RULES_2B = WS / "work/r25/gate-0216s2b/gate0216s2b_rules.py"
RULES_2D = WS / "work/r25/gate-0216s2d/gate0216s2d_rules.py"
WORKWIN = WS / "work/r24/schedule/workwin.py"
SRC_S2A = WS / "results/r25/port0216/r25-port0216-s2.json"
S2 = WS / "results/r26/port0217/r26-port0217-s2.json"
S1_COLDPLAN = WS / "results/r25/gate-0216s1/coldplan.json"
GID = WS / "results/r26/gate-0217id"
E7REF = GID / "e7ref.json"
P2H_ID = GID / "configs/P2H.json"
S2B_OUT = WS / "results/r25/gate-0216s2b"   # (the selftest: 2B's stored gate, its decode / short / cold records)
PROF = WS / "bringup/out/logs/prof"
SRC = WS / "strata-r26p0217/engine"
SRC_FILES = [SRC / "src/core/nv_defaults.cpp", SRC / "src/core/verify.cpp", SRC / "src/kernels/cuda/native_mmvq.cu",
             SRC / "src/kernels/cuda/iq_kernels.cu", SRC / "src/kernels/cpu/pool.cpp", SRC / "src/prefill/prefill.cpp",
             SRC / "include/strata/prefill/share_rules.hpp", SRC / "include/strata/prefill/staged_fo_rule.hpp",
             SRC / "src/program/generate.cpp"]
B_SHA = "153ce47d3ef0"
ENGINE_SHA = "f078f2684360"       # engine-r26p0217s2 (the binary the identity gate's reference was taken on)
PARTS = ("v1", "v2", "v3", "v4", "v5", "v6")
DECODE_PARTS = ("v1", "v2", "v3", "v4")
GATE_NAME = {p: f"2D-v17-{p[1]}" for p in PARTS}
LETTER = {"v1": "L", "v2": "Q", "v3": "E", "v4": "D", "v5": "S", "v6": "R"}
ARMNAME = {"v1": "PL", "v2": "PQ", "v3": "PE", "v4": "PD", "v5": "PS", "v6": "PR"}
XLABEL = {"v1": "l217", "v2": "q217", "v3": "e217", "v4": "d217", "v5": "s217", "v6": "r217"}   # the arm's exact7 label suffix
CTL_LABEL = "p217c"                                                               # the P2 control's (only when needed)
SHARE_KEYS = ("STRATA_PREFILL_CPU_SHARE", "STRATA_PREFILL_CPU_SHARE_MAX", "STRATA_PREFILL_CPU_SHARE_AUTO")
CHANGE = {"v1": {"STRATA_L2_PF": "1"}, "v2": {"STRATA_Q80_ROWS1": "1"}, "v3": {"STRATA_EXP_MODE": "8"},
          "v4": {"STRATA_POOL_DEP": "1"}, "v5": {k: None for k in SHARE_KEYS}, "v6": {}}   # None: unset on the arm
BASE_VAL = {"v1": {"STRATA_L2_PF": "0"}, "v2": {"STRATA_Q80_ROWS1": "0"}, "v3": {"STRATA_EXP_MODE": "0"},
            "v4": {"STRATA_POOL_DEP": "0"},
            "v5": {"STRATA_PREFILL_CPU_SHARE": "0.4", "STRATA_PREFILL_CPU_SHARE_MAX": "1792", "STRATA_PREFILL_CPU_SHARE_AUTO": "0"},
            "v6": {}}
ARG_CHANGE = {"v6": {"--short-read": "16"}}   # (v6: an engine argument, not an env key; P2 pins 64: ARG_PINS)
SRC_CLIENT = GD / "sr_client.py"              # (v6's follow-up client; its sha in the .ready, "srclient")
NEW_PINS = {"STRATA_KV_HOST_DMA": "0", "STRATA_MTP_BATCH_F16": "0", "STRATA_WINDOW_WARM": "0",
            "STRATA_TOOL_MARKUP_RETRY": "0", "STRATA_OOMD_PACER": "0"}   # (stage 1's, unchanged)
S2_PINS = {"STRATA_PREFILL_V2": "1", "STRATA_GR_FORK": "0"}           # (stage 2: v2 on, the fork off)
V0217_ENV = {"STRATA_L2_PF": "0", "STRATA_Q80_ROWS1": "0", "STRATA_EXP_MODE": "0", "STRATA_POOL_DEP": "0",
             "STRATA_PREFILL_CPU_SHARE_AUTO": "0", "STRATA_SPLIT_CPU_SHARE": "0", "STRATA_NO_KQ512": "1"}   # (PINS3's eight)
ARG_PINS = {"--conversation-spill-mib": "0", "--short-read": "64"}
KEYS = {"drafting": "mtp", "user_args": ["--kv-resident", "32768"], "tool_markup_retry": False,
        "undeclared_tool_calls": "call"}
FETCH_KEYS = ("STRATA_ADAPT_FETCH", "STRATA_ADAPT_FETCH_VERIFY", "STRATA_ADAPT_CHECKRES", "STRATA_ADAPT_FETCH_MIN",
              "STRATA_ADAPT_FETCH_MARGIN")
INSTR = ("STRATA_DEBUG", "STRATA_DECODE_TIMING", "STRATA_SPEC_DEPTH")
ARMENV_KEYS = (FETCH_KEYS + INSTR + tuple(S2_PINS) + tuple(V0217_ENV)
               + tuple(k for k in SHARE_KEYS if k not in V0217_ENV))   # as configured in the engine and its server
L2PF_LINE = "STRATA_L2_PF=1: next-layer dense-weight L2 prefetch"
SHARE_DEFAULT_LINE = "the CPU share is ON by default for prompt chunks up to"
SHARE_RULE_LINE = "CPU share rule: the card's link reads"
SHARE_LIMIT_RE = re.compile(r"the CPU share is ON by default for prompt chunks up to (\d+) tokens")
PK_RE = re.compile(r"prompt kernels: chunks of (\d+) tokens or more")
E7_ITEMS = ("x-math", "s-math", "x-code", "s-code", "x-p2000", "x-32k", "x-112k")
E7_PROMPT_ITEMS = ("x-p2000", "x-32k", "x-112k")
OUTPUT_RE = re.compile(r"^output\s*:", re.M)
R_ADM = re.compile(r"strata serve: fetch: (\d+) admissions in (\d+) windows")                         # (r24_rules.py's)
SLOPES = (2.3, 3.03, 4.2)
WORD = {"BETTER": "BETTER", "WITHIN NOISE": "WITHIN NOISE", "WORSE": "SLOWER"}   # (r24's words: WORSE = the arm slower)
CP_SIZE = "16k"
CP_PASSES = 4            # (gate 2D's 4 v 4)
SH_PASSES = 3            # (gate 2B's short part: 3 passes)
MIN_DEC = 4
MIN_COLD = 2
MIN_SHORT = 2
COLD_FLOOR = 0.010
SHORT_FLOOR = 0.020      # (2B's)
TOK_MATCH = 0.02
SHORT_N = 8
WARM_N = 3
WARM_READ_MARGIN = 64
PARK_JUDGE_MS = 20.0
REQUIRED = ["build_p2", "build8", "buildopts", "cfg", "pins", "pins_p2", "pins_p2h", "pins_arm", "pins_armh", "client_ok",
            "e7ref_ok", "guards", "lost_answers", "lossless_P", "lossless_X"]
REQUIRED_DEC = ["reqplan", "cont_P", "cont_X"]
REQUIRED_V5 = ["promptplan"]
REQUIRED_V6 = ["srplan", "pins_p2f", "pins_prf", "pins_pnf"]   # (S1: the frozen configs' pins, the freeze named)
SR_SIZES = ("16k", "128k")
SRZ = {"16k": "16", "128k": "128"}
SR_LENGTHS = (8, 16, 24, 32, 48, 64, 128, 512)
SR_ACTS = (24, 32, 48, 64)    # 17-64 fresh tokens: through the windows on P2 (--short-read 64), batched on PR (16)
SR_PASSES = 4
SR_COUNTED_ROUNDS = (1, 2)
MIN_SR = 3                    # counted starts a side for a length's decision (of 4)
SR_FLOOR = 0.030              # (2B's WARM_FLOOR: sub-second TTFTs)
SR_HEADER = 7
SR_LINE = ("DECODE NOT MEASURED: --short-read decides only how a request's fresh text is read (generate.cpp windows_ok); exact7's "
           "items and a cold prompt are read batched on both arms; the follow-ups' TTFT is the measure")
SR_NLL = "awaits the long-text NLL rule (Karl's, being built: the rounding-level judge)"
SR_LP_NOTE = "the first token's logprobs as the engine records them: the top 20, 6 decimals; P2's own starts the control"
FZ_ORDER = (("x16P1", "P"), ("x16R1", "R"), ("x16R2", "R"), ("x16P2", "P"))   # (S1) the frozen set at 16k: P2F / PRF
FZ_CTL = ("x16N1", "N")                                                        # (S1) the negative control PNF (--short-read 0)
FZ_SIZE = "16k"
FZ_SR = {"P": "64", "R": "16", "N": "0"}                                       # (each frozen letter's --short-read)
FZ_CFG = {"P": "P2F", "R": "PRF", "N": "PNF"}
FREEZE_ARGS = {"--expert-cache": "2500", "--pcie-frac": "0", "--adapt-swaps": "0"}
FREEZE_ENV = {"STRATA_ADAPT_FETCH": "0"}
SLOT_RE = re.compile(r"strata generate: expert cache (\d+) slots")
FETCH2_RE = re.compile(r"^strata serve: STRATA_ADAPT_FETCH=2: the PCIe share takes", re.M)
SR_SAME = tuple(L for L in SR_LENGTHS if L not in SR_ACTS)                     # (8, 16, 128, 512: the same path on both arms)
ACTED_PARTS = ("v1", "v5")
EXACT_KEYS = ("e7_arm", "e7_ctl")   # judged by exactness(), not as checks
START_FAIL = ("env_", "fenv_", "line_", "fatal_")
START_VOID = ("foreign_", "void_", "swap_", "rc_", "timeout_", "mem_")
NO_ENGINE_RE = re.compile(r"no engine \S+ started in job")
STOP_KEYS = ("kstop", "kfail")
INFO_KEYS = ["kstop", "gapend", "window", "priority_override", "lock_sweep", "e7_arm_info", "acted_e7_info", "reqplan_info"]
NEXT_LINE = ("NOTHING SWITCHES: 2D-v17 measures one v0.2.17 default against P2; adoption is Karl's call, and before any switch "
             "the final port-vs-daily comparison runs on exactly the config that would be served (Karl 11-19)")
EXACT_BASIS = ("exactness = exact7's seven items at pin 2500 vs the identity gate's reference (bit-exact required, Karl 11-20); "
               "no long40")
SHARE_PLAIN = ("the share moves prompt rows between the CPU and the GPU (and a 1,792-3,071-token chunk from the fused kernels "
               "to the staged entry), measured each run: its code expects rounding-level differences (mean KL ~0.004 below "
               "1,024 tokens, ~0.011 at 1-3K: prefill.cpp's own line); Karl's 2D rule is bit-exact, no rounding-level rule "
               "is applied here")
PROMPTS_LINE = ("PROMPTS NOT MEASURED: a decode default (Karl 11-20: decode 4 v 4); its prompt side goes to the final "
                "served-config comparison")
DECODE_LINE = ("DECODE NOT MEASURED: the share is on the prompt path only (prefill.cpp); the follow-ups (read through the decode "
               "windows) are INFO")
GATE_TAG_RE = re.compile(r" \[g17d[1-6] \d\d-\d\d \d\d:\d\d(?::\d\d)?\]$")
RULE_FILES = [GD / "gap-gate0217s2d.sh", GD / "gate0217s2d_rules.py", MK, PC, GD / "gate-start.sh", PC_2B, RULES_2B, RULES_2D,
              WS / "work/r25/gate-0216s2b/make_configs0216s2b.py", WS / "work/r26/gate-0217id/make_configs0217id.py",
              SWR, RU, WS / "work/r22/g17_rules.py", R24, WS / "work/r23/afetch-gap/afetch_rules.py",
              WS / "work/r23/basalt_rules.py", WS / "work/r23/basalt_fix_rules.py", WS / "work/r23/sampled-qwen/sq.py",
              WS / "work/r23/confirm-0213/confirm0213_rules.py", WS / "work/r23/confirm-0213/confirm_client.py",
              WS / "bringup/lib/exact7.sh", WS / "bringup/lib/run.sh", WS / "bringup/lib/with_server.sh",
              WS / "bringup/lib/srv.sh", WS / "bringup/lib/guard.py", WS / "bringup/lib/kcheck.sh", WS / "bringup/lib/p0_table.py",
              WS / "bringup/patchtest.sh", WS / "work/r22/gap9_verdicts.py", WS / "work/r22/port_gap4.sh", WORKWIN,
              WS / "results/r26/port/build-r26p0217.sh", SRC_S2A, S2, S1_COLDPLAN, E7REF, P2H_ID, GD / "sr_client.py",
              WS / "strata-r26p0217/terminal/tools/strata_tokenizer.py"] + SRC_FILES
_M = {}


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def ru():
    """port0211_rules.py (it imports g17_rules.py): lost / BASE_PRESENT / BASE_ABSENT"""
    if "ru" not in _M:
        _M["ru"] = load("port0211_rules_g17d", RU)
    return _M["ru"]


def swr():
    if "swr" not in _M:
        _M["swr"] = load("switch_rules_g17d", SWR)
    return _M["swr"]


def r24():
    """work/r24/gaps/r24_rules.py: ADJ, beyond, guard, own_slope, start_stats (2B's use) - read-only"""
    if "r24" not in _M:
        _M["r24"] = load("r24_rules_g17d", R24)
    return _M["r24"]


def mk():
    if "mk" not in _M:
        _M["mk"] = load("make_configs0217s2d_g17d", MK)
    return _M["mk"]


def pc():
    if "pc" not in _M:
        _M["pc"] = load("prompt_client_g17d", PC)
    return _M["pc"]


def pins3():
    return dict(swr().port_pins(), **NEW_PINS, **S2_PINS, **V0217_ENV)


def sha(p, n=None):
    h = hashlib.sha256(Path(p).read_bytes()).hexdigest()
    return h[:n] if n else h


def gate(a, status, detail):
    if getattr(a, "gates", None) and getattr(a, "gate", None):
        with open(a.gates, "a") as f:
            f.write(f"{a.gate} {status} {detail}\n")


def read_gates(o):
    g = {}
    p = Path(o) / "gates.txt"
    for line in p.read_text(errors="replace").splitlines() if p.exists() else []:
        k, _, rest = line.partition(" ")
        s, _, det = rest.partition(" ")
        if k:
            g[k] = (s, GATE_TAG_RE.sub("", det))   # the last line of a gate counts
    return g


def read_jsonl(p):
    out = []
    for x in Path(p).read_text(errors="replace").splitlines() if Path(p).exists() else []:
        x = x.strip()
        if x:
            try:
                out.append(json.loads(x))
            except ValueError:
                pass
    return out


def is_info(k):
    return k in INFO_KEYS or k.startswith(("skip_", "start_", "pcie_", "info", "priority_")) or k.endswith("_info")


def tup(g):
    return {k: (v if isinstance(v, tuple) else (v, "")) for k, v in g.items()}


def start_counts(g, tag):
    """(counts, why): a start counts when its env check PASSED and none of its start gates FAILed (2B's)"""
    st = lambda k: (g.get(k) or ("", ""))[0]   # noqa: E731
    bad = [f"{p}{tag}" for p in START_FAIL + START_VOID if st(f"{p}{tag}") == "FAIL"]
    if bad:
        return False, ", ".join(bad) + " FAIL"
    if st(f"env_{tag}") != "PASS":
        return False, f"env_{tag} {st(f'env_{tag}') or 'not written'}"
    return True, "ok"


mean = lambda v: sum(v) / len(v)   # noqa: E731


def want_env(part, letter):
    """the part's keys as a start of LETTER has them (P: P2's pins; the arm: its change, None = unset)"""
    return dict(BASE_VAL[part]) if letter == "P" else dict(CHANGE[part])


# ------------------------------------------------------------------------------------------------ before the gap
def frozen_pin_problems(c, letter):
    """(S1) [problems] of a frozen config (P2F / PRF / PNF) beyond PINS3: THE NAMED EXCEPTION - STRATA_ADAPT_FETCH=0 (the served
    form's 2 is not a PINS3 pin; the freeze turns it off) - and the freeze's arguments, and its --short-read"""
    e, a = c.get("env", {}), [str(x) for x in c.get("args", [])]
    arg = lambda k: [a[i + 1] for i, x in enumerate(a[:-1]) if x == k]   # noqa: E731
    bad = [f"{k}={e.get(k, 'unset')} (want {v}: the freeze)" for k, v in FREEZE_ENV.items() if e.get(k) != v]
    bad += [f"{k} {arg(k) or 'unset'} (want [{v!r}]: the freeze)" for k, v in FREEZE_ARGS.items() if arg(k) != [v]]
    return bad


def pin_problems(c, part=None):
    """([key problems], [pin problems], count) of a config against KEYS and PINS3; PART: the arm's exception (v1-v4: the key
    at the default's value; v5: the three share keys unset - _AUTO is a PINS3 pin, the other two are P2's own keys)"""
    e = c.get("env", {})
    want = pins3()
    unset = []
    if part and part in CHANGE:
        for k, v in CHANGE[part].items():
            if v is None:
                want.pop(k, None)
                unset.append(k)
            else:
                want[k] = v
    kb = [f"{k}={c.get(k)!r} (want {v!r})" for k, v in KEYS.items() if c.get(k) != v]   # (the keys first: the line is cut)
    pb = [f"{k}={e.get(k, 'unset')} (want {v})" for k, v in want.items() if e.get(k) != v]
    pb += [f"{k}={e[k]} (want unset: the arm's change)" for k in unset if k in e]
    args = [str(x) for x in c.get("args", [])]
    for k, v in ARG_PINS.items():
        v = ARG_CHANGE.get(part or "", {}).get(k, v)   # (v6's arm: --short-read 16)
        v = FZ_SR[part[2:]] if (part or "").startswith("fz") and k == "--short-read" else v   # (S1: a frozen config's own value)
        got = [args[i + 1] if i + 1 < len(args) else None for i, x in enumerate(args) if x == k]
        if got != [v]:
            pb.append(f"{k} {got[0] if len(got) == 1 else ('unset' if not got else got)} (want {v})")
    return kb, pb, len(want) + len(unset) + len(ARG_PINS)


def cmd_pins(a):
    c = json.loads(Path(a.config).read_text())
    part = getattr(a, "part", None)
    if getattr(a, "frozen", None):   # (S1) a frozen config: PINS3 with its --short-read, + the named freeze exception
        kb, pb, npin = pin_problems(c, "fz" + a.frozen)
        pb += frozen_pin_problems(c, a.frozen)
        bad = kb + pb
        line = (f"{Path(a.config).name}: " + (f"all {npin} pins and all {len(KEYS)} keys (the frozen set: --short-read {FZ_SR[a.frozen]}; "
                "THE NAMED EXCEPTION: STRATA_ADAPT_FETCH=0 and --expert-cache 2500 --pcie-frac 0 --adapt-swaps 0 - the fixtures gate's FX freeze)"
                if not bad else f"{len(bad)} problem(s) (the frozen set, --short-read {FZ_SR[a.frozen]}): " + "; ".join(bad)))
        print(line + (" -> PASS" if not bad else " -> FAIL"))
        gate(a, "FAIL" if bad else "PASS", line[:600])
        return 0
    kb, pb, npin = pin_problems(c, part)
    bad = kb + pb
    nkey = len(KEYS)
    ex = (" (" + ", ".join([f"{k}={v if v is not None else 'unset'}" for k, v in CHANGE[part].items()]
                           + [f"{k} {v}" for k, v in ARG_CHANGE.get(part, {}).items()]) + ": the arm's one change)" if part else "")
    line = f"{Path(a.config).name}: " + (f"all {npin} pins and all {nkey} keys{ex}" if not bad else
                                          f"{len(pb)} of {npin} pins and {len(kb)} of {nkey} keys missing or wrong{ex}: " + "; ".join(bad))
    print(line + (" -> PASS" if not bad else " -> FAIL"))
    gate(a, "FAIL" if bad else "PASS", line[:600])
    return 0


def proc_env(pid):
    env = {}
    for kv in Path(f"/proc/{pid}/environ").read_bytes().split(b"\0"):
        if b"=" in kv:
            k, _, v = kv.partition(b"=")
            env[k.decode(errors="replace")] = v.decode(errors="replace")
    argv = [x.decode(errors="replace") for x in Path(f"/proc/{pid}/cmdline").read_bytes().split(b"\0") if x]
    st = Path(f"/proc/{pid}/stat").read_text()
    ppid = st.rsplit(")", 1)[1].split()[1]
    return env, argv, ppid


def armenv_problems(procs, cfg_path, cfg, want_sha):
    """procs: [(pid, env, sha12, parent_argv, parent_env[, engine_argv])] - gate 2D's armenv (the v0.2.17 and share keys among
    the keys); v6: the engine's own argv, when read, has the config's --short-read value"""
    bad = []
    if len(procs) != 1:
        bad.append(f"{len(procs)} running engine(s) of {cfg['exe']} (want exactly 1: this arm's)")
    want = {k: v for k, v in cfg.get("env", {}).items() if k in ARMENV_KEYS}
    sr_want = [str(x) for x in cfg.get("args", [])]
    sr_want = [sr_want[i + 1] for i, x in enumerate(sr_want[:-1]) if x == "--short-read"]
    for pid, env, sha12, pargv, penv, *more in procs:
        eargv = more[0] if more else []
        if eargv:
            got = [eargv[i + 1] for i, x in enumerate(eargv[:-1]) if x == "--short-read"]
            if got != sr_want:
                bad.append(f"pid {pid}: the engine's --short-read {got or 'unset'} (want {sr_want or 'unset'}: the config's)")
        if sha12 != want_sha:
            bad.append(f"pid {pid}: binary sha256 {sha12} is not {want_sha}")
        for where, e in (("engine", env), ("server", penv)):
            bad += [f"{where} {k}={e.get(k, 'unset')} (want {v})" for k, v in want.items() if e.get(k) != v]
            bad += [f"{where} {k}={e[k]} set behind the config" for k in ARMENV_KEYS if k not in want and k in e]
        if cfg.get("server") not in pargv:
            bad.append(f"pid {pid}: its parent is not {cfg.get('server')}")
        if "--config" not in pargv or pargv[pargv.index("--config") + 1:pargv.index("--config") + 2] != [str(cfg_path)]:
            bad.append(f"pid {pid}: its parent's --config is not {cfg_path}")
    return bad


def cmd_armenv(a):
    cfg_path = os.path.abspath(a.config)
    cfg = json.loads(Path(cfg_path).read_text())
    exe = os.path.realpath(a.exe)
    procs = []
    if a.mock_env:
        for p in json.loads(Path(a.mock_env).read_text())["procs"]:
            procs.append((p.get("pid", "mock"), p.get("env", {}), p.get("sha12"), p.get("parent_argv", []), p.get("parent_env", {}),
                          p.get("argv", [])))
    else:
        for d in Path("/proc").iterdir():
            if not d.name.isdigit():
                continue
            try:
                if os.readlink(d / "exe") != exe:
                    continue
                env, argv, ppid = proc_env(d.name)
                penv, pargv, _ = proc_env(ppid)
                procs.append((d.name, env, sha(d / "exe", 12), pargv, penv, argv))
            except (OSError, ValueError, IndexError):
                continue
    if getattr(a, "dump", None):   # (the engine's environment as it serves - the start-line check reads the keys from it)
        keep = lambda e: {k: v for k, v in e.items() if k.startswith("STRATA_") or k == "CUDA_VISIBLE_DEVICES"}   # noqa: E731
        Path(a.dump).write_text(json.dumps({"config": cfg_path, "exe": exe, "procs": [
            {"pid": p, "sha12": s, "engine": keep(e), "server": keep(pe), "argv": (mo[0] if mo else [])}
            for p, e, s, _pa, pe, *mo in procs]}, indent=1) + "\n")
    bad = armenv_problems(procs, cfg_path, cfg, a.sha)
    e = cfg.get("env", {})
    v17 = ", ".join(f"{k.replace('STRATA_', '')}={e.get(k, 'unset')}" for k in ("STRATA_L2_PF", "STRATA_Q80_ROWS1", "STRATA_EXP_MODE",
                                                                                "STRATA_POOL_DEP") + SHARE_KEYS)
    sra = [str(x) for x in cfg.get("args", [])]
    v17 += "".join(f", --short-read {sra[i + 1]}" for i, x in enumerate(sra[:-1]) if x == "--short-read")
    line = (f"ARM ENV OK: 1 engine, binary {a.sha}, the fetch / instrumentation / fork / v2 / v0.2.17 / share keys as configured "
            f"in the engine and its server ({v17}; STRATA_GR_FORK={e.get('STRATA_GR_FORK', 'unset')}, STRATA_PREFILL_V2="
            f"{e.get('STRATA_PREFILL_V2', 'unset')}), the parent server.py names the config" if not bad else
            "ARM ENV FAILED - this start is not the arm: " + "; ".join(bad))
    print(line)
    gate(a, "PASS" if not bad else "FAIL", line[:400])
    return 0 if not bad else 1


def client_state(path):
    """(ok, line): this gate's prompt client = gate 2B's reviewed client, byte for byte (2D's)"""
    try:
        mine, theirs = Path(path).read_bytes(), PC_2B.read_bytes()
    except OSError as e:
        return False, f"CLIENT FAILED: {type(e).__name__}"
    s = hashlib.sha256(mine).hexdigest()[:12]
    bad = []
    if s != PC_2B_SHA12:
        bad.append(f"its sha256 {s} is not 2B's reviewed {PC_2B_SHA12}")
    if mine != theirs:
        bad.append("it differs from work/r25/gate-0216s2b/prompt_client.py now")
    return not bad, (f"CLIENT OK: prompt_client.py = gate 2B's reviewed client byte for byte (sha256 {s})" if not bad else
                     "CLIENT FAILED: " + "; ".join(bad))


def cmd_client(a):
    ok, line = client_state(a.file)
    print(line)
    gate(a, "PASS" if ok else "FAIL", line[:300])
    return 0 if ok else 1


def e7_hash(prof, label, item):
    """(2A's) the sha256 (16 hex) of an exact7 item's output line"""
    t = (Path(prof) / f"{label}-{item}.out").read_text(errors="replace")
    m = re.search(r"^output\s*:\s*(.*)$", t, re.M)
    return hashlib.sha256((m.group(1) if m else "").encode()).hexdigest()[:16]


def refs_state(p2h, want_sha, e7ref=E7REF, p2h_ref=P2H_ID, prof=PROF):
    """((ok, line), label): the identity gate's exact7 reference, intact and of this binary and this config (2D's refs_state,
    its exact7 half: no long40 here)"""
    bad = []
    try:
        r = json.loads(Path(e7ref).read_text())
    except (OSError, ValueError) as e:
        r = {}
        bad.append(f"{e7ref} cannot be read ({type(e).__name__})")
    lab = r.get("label")
    if r:
        if r.get("engine_sha") != want_sha:
            bad.append(f"its engine_sha {r.get('engine_sha')} is not this binary's {want_sha}")
        try:
            if r.get("config_sha") != sha(p2h_ref, 16):
                bad.append(f"its config_sha {r.get('config_sha')} is not the identity gate's stored P2H.json's ({sha(p2h_ref, 16)})")
            mine, theirs = json.loads(Path(p2h).read_text()), json.loads(Path(p2h_ref).read_text())
            d = sorted(k for k in set(mine) | set(theirs) if k not in ("log", "_comment") and mine.get(k) != theirs.get(k))
            if d:
                bad.append(f"this gate's P2H differs from the config the reference ran ({Path(p2h_ref).name}) in {d}")
        except (OSError, ValueError) as e:
            bad.append(f"the P2H configs cannot be read ({type(e).__name__})")
        items = r.get("items") or {}
        if sorted(items) != sorted(E7_ITEMS):
            bad.append(f"its items are {sorted(items)}")
        for it in E7_ITEMS:
            try:
                h = e7_hash(prof, lab, it)
            except OSError:
                bad.append(f"{lab}-{it}.out is not stored")
                continue
            if h != items.get(it):
                bad.append(f"{lab}-{it}.out hashes to {h}, not the recorded {items.get(it)}")
    return (not bad, f"E7REF OK: the identity gate's exact7 reference {lab} (engine {r.get('engine_sha')}, config "
            f"{r.get('config_sha')} = its stored P2H.json = this gate's P2H apart from the log and the comment); its 7 stored "
            "outputs hash as recorded" if not bad else "E7REF FAILED: " + "; ".join(bad)), lab


def cmd_refs(a):
    paths = [Path(x) for x in a.paths.split(":")] if a.paths else []
    (ok, line), lab = refs_state(a.p2h, a.sha, *paths)
    print(line)
    gate(a, "PASS" if ok else "FAIL", line[:500])
    if a.label_out and lab:
        Path(a.label_out).write_text(lab + "\n")
    return 0 if ok else 1


def promptplan_state(out=None):
    """(ok, line): gate 2B's prompt-plan check for what v5 runs: the 16k cold text (stage 1's stored plan), the short set (12,
    8 counted, each under 1,024 tokens, each its own text) and the follow-ups (4, 3 counted)"""
    p = pc().plan()
    if out:
        Path(out).write_text(json.dumps(p, indent=1) + "\n")
    bad = []
    try:
        s1 = json.loads(S1_COLDPLAN.read_text())
        if any(s1["sizes"][CP_SIZE].get(k) != p["sizes"][CP_SIZE].get(k) for k in ("text_sha256", "lines", "seed", "needle")):
            bad.append("the 16k cold text differs from stage 1's stored plan")
    except (OSError, ValueError, KeyError) as e:
        bad.append(f"stage 1's stored plan {S1_COLDPLAN} cannot be read ({type(e).__name__})")
    sh = p["short"]
    if len(sh) != 12 or sum(x["counted"] for x in sh) != SHORT_N or len({x["text_sha256"] for x in sh}) != 12:
        bad.append(f"the short set is not 12 distinct prompts with {SHORT_N} counted")
    big = [x["name"] for x in sh if x["est_tokens"] >= 1024 or abs(x["est_tokens"] / x["target_tokens"] - 1) > 0.15]
    if big:
        bad.append(f"short prompts off their size or not under 1,024 tokens: {big}")
    if len(p["warm"]) != 4 or sum(x["counted"] for x in p["warm"]) != WARM_N:
        bad.append(f"the follow-ups are not 4 with {WARM_N} counted")
    line = (f"PROMPT PLAN OK: the 16k cold text is stage 1's (sha256 {p['sizes'][CP_SIZE]['text_sha256'][:12]} = "
            f"results/r25/gate-0216s1/coldplan.json); {len(p['warm'])} follow-ups ({WARM_N} counted); 12 short prompts ({SHORT_N} "
            f"counted), est. {min(x['est_tokens'] for x in sh)}-{max(x['est_tokens'] for x in sh)} tokens"
            if not bad else "PROMPT PLAN FAILED: " + "; ".join(bad))
    return not bad, line


def src():
    if "src" not in _M:
        _M["src"] = load("sr_client_g17d6", SRC_CLIENT)
    return _M["src"]


def srplan_state(out=None, tok=True):
    """(ok, line): v6's plan - the 16k / 128k cold texts = stage 1's stored plan; 24 follow-ups (8 lengths x 3 rounds, 16
    counted, rounds 1-2); every planned user turn exactly L tokens and the header 7 by the port tree's reference tokenizer"""
    C = src()
    p = C.plan()
    if out:
        Path(out).write_text(json.dumps(p, indent=1) + "\n")
    bad = []
    try:
        s1 = json.loads(S1_COLDPLAN.read_text())
        for z in SR_SIZES:
            if any(s1["sizes"][z].get(k) != p["sizes"][z].get(k) for k in ("text_sha256", "lines", "seed", "needle")):
                bad.append(f"the {z} cold text differs from stage 1's stored plan")
    except (OSError, ValueError, KeyError) as e:
        bad.append(f"stage 1's stored plan {S1_COLDPLAN} cannot be read ({type(e).__name__})")
    fl = p["follow"]
    if (tuple(p["lengths"]) != SR_LENGTHS or len(fl) != 3 * len(SR_LENGTHS) or sum(x["counted"] for x in fl) != 2 * len(SR_LENGTHS)
            or {x["round"] for x in fl if x["counted"]} != set(SR_COUNTED_ROUNDS) or p.get("header") != SR_HEADER):
        bad.append("the follow-ups are not the 8 lengths x 3 rounds (rounds 1-2 counted) with the 7-token header")
    if tok:
        try:
            bad += C.tok_problems(C.load_tok())
        except Exception as e:  # noqa: BLE001
            bad.append(f"the reference tokenizer could not count the plan ({type(e).__name__}: {str(e)[:120]})")
    line = (f"SR PLAN OK: the 16k / 128k cold texts are stage 1's ({', '.join(p['sizes'][z]['text_sha256'][:12] for z in SR_SIZES)}); "
            f"{len(fl)} follow-ups ({sum(x['counted'] for x in fl)} counted) at {', '.join(map(str, SR_LENGTHS))} tokens"
            + ("; every user turn exactly L tokens and the header 7 by the reference tokenizer" if tok else "; (tokens not counted)")
            if not bad else "SR PLAN FAILED: " + "; ".join(bad))
    return not bad, line


def cmd_srplan(a):
    ok, line = srplan_state(a.out)
    print(line)
    gate(a, "PASS" if ok else "FAIL", line[:400])
    return 0 if ok else 1


def cmd_promptplan(a):
    ok, line = promptplan_state(a.out)
    print(line)
    gate(a, "PASS" if ok else "FAIL", line[:400])
    return 0 if ok else 1


# ------------------------------------------------------------------------------------------------ the working window
# (copied VERBATIM from work/r25/gate-0216s2b/gate0216s2b_rules.py: the comment block, KARL_NIGHT_1119, window_ok, cmd_window)
# (Karl 11-19 22:30, "Open night tonight ... This overrides the 18:00 pause tonight, desk work included"): the one override
# that may stand in for the weekday clause - recorded by `workwin.py set until 07:00 "Karl 11-19 22:30: open night ..."`.
# Any other override (a scoped window, an open-ended one, the night icon) keeps the weekday clause (re-review SHOULD, 11-19).
KARL_NIGHT_1119 = "ok: work window (Karl 11-19 22:30: open night"
# (Karl 11-20 18:35, "Usage has reset. Karl is away until about 1 AM, so this message opens an evening window: now until 00:45
# tonight ... GPU work is allowed for the whole window"): the second such override, recorded by `workwin.py set until 00:45
# "Karl 11-20 18:35: evening window ..."`; the run must still end inside it (may-start). Nothing else is accepted.
KARL_EVENING_1120 = "ok: work window (Karl 11-20 18:35: evening window"


def window_ok(minutes, now=None, ww_env=None):
    """(ok, line): Karl's working window (workwin.py may-start MINUTES) AND the whole run inside 07:00-18:00 of a weekday -
    or inside the one window Karl opened on 11-19 at 22:30 ("open night ... overrides the 18:00 pause": KARL_NIGHT_1119; the
    run must still end inside it, which may-start checks). No other override stands in for the weekday clause."""
    t = now or dt.datetime.now().replace(microsecond=0)
    env = dict(os.environ, **(ww_env or {}))
    try:
        r = subprocess.run(["/usr/bin/python3", "-I", "-B", str(WORKWIN), "may-start", str(int(minutes))], capture_output=True,
                           text=True, env=env, timeout=30)
        wr, wout = r.returncode, (r.stdout + r.stderr).strip().splitlines()[-1:] or [""]
    except (OSError, subprocess.SubprocessError) as e:
        wr, wout = 2, [f"workwin.py could not run ({type(e).__name__})"]
    end = t + dt.timedelta(minutes=minutes)
    day_ok = (t.weekday() < 5 and t.time() >= dt.time(7, 0) and end.date() == t.date() and end.time() <= dt.time(18, 0))
    karl_window = wr == 0 and (wout[0].startswith(KARL_NIGHT_1119) or wout[0].startswith(KARL_EVENING_1120))   # (Karl 11-19 22:30) ONLY that night's window (re-review SHOULD)
    day_ok = day_ok or karl_window
    why = []
    if wr != 0:
        why.append(f"workwin.py: {wout[0][:160]}")
    if not day_ok:
        why.append(f"{t:%a %H:%M} + {int(minutes)} min ends {end:%a %H:%M}: not inside 07:00-18:00 of a weekday")
    line = ((f"the working window: a {int(minutes)}-min run from {t:%a %H:%M} ends {end:%H:%M}, inside a window Karl opened "
             f"({wout[0][:140]})" if karl_window else
             f"the working window: a {int(minutes)}-min run from {t:%a %H:%M} ends {end:%H:%M}, inside 07:00-18:00 of a weekday "
             f"and Karl's window ({wout[0][:120]})") if not why else "outside the working window: " + "; ".join(why))
    return not why, line


def cmd_window(a):
    now = None
    if os.environ.get("G2B_NOW"):          # (tests and the mock only)
        now = dt.datetime.strptime(os.environ["G2B_NOW"], "%Y-%m-%d %H:%M")
    ok, line = window_ok(a.minutes, now)
    print(line)
    gate(a, "INFO", line[:300])
    return 0 if ok else 2


# ------------------------------------------------------------------------------------------------ step 1 (exact7)
def e7_outs(prof, label):
    miss = []
    for it in E7_ITEMS:
        try:
            ok = bool(OUTPUT_RE.search((Path(prof) / f"{label}-{it}.out").read_text(errors="replace")))
        except OSError:
            ok = False
        if not ok:
            miss.append(it)
    return miss


def cmd_e7outs(a):
    miss = e7_outs(a.prof, a.label)
    line = (f"exact7 {a.label}: every item wrote its output" if not miss else
            f"exact7 {a.label}: item {', '.join(miss)} wrote no output (no 'output :' line) - the run is left out, its pairs "
            "not judged")
    print(line)
    if miss:
        gate(a, "FAIL", line[:300])
    return 1 if miss else 0


def acted_state(prof, label, part):
    """(state, line): acted_e7 - the switch engaged in the arm's exact7 items (the docstring's step 1). v2-v4: INFO (no line)"""
    errs = {}
    for it in E7_ITEMS:
        p = Path(prof) / f"{label}-{it}.err"
        errs[it] = p.read_text(errors="replace") if p.exists() else ""
    if part == "v1":
        have = [it for it in E7_ITEMS if L2PF_LINE in errs[it]]
        if not have:
            return "FAIL", f"NOT ACTED: no '{L2PF_LINE}' line in any of the 7 items' logs"
        miss = [it for it in E7_ITEMS if it not in have]
        return "PASS", (f"ACTED: the L2_PF line in {len(have)} of 7 items" + (f" (not in {', '.join(miss)}: INFO)" if miss else ""))
    if part == "v5":
        bad, lim, pk = [], [], []
        for it in E7_PROMPT_ITEMS:
            t = errs[it]
            if SHARE_DEFAULT_LINE not in t:
                bad.append(f"{it}: no '{SHARE_DEFAULT_LINE}' line (the default share not armed)")
            if SHARE_RULE_LINE not in t:
                bad.append(f"{it}: no '{SHARE_RULE_LINE}' line (the link rule did not run)")
            lim += SHARE_LIMIT_RE.findall(t)
            pk += PK_RE.findall(t)
        if bad:
            return "FAIL", "NOT ACTED: " + "; ".join(bad)
        return "PASS", (f"ACTED: the default share armed and the link rule ran in x-p2000 / x-32k / x-112k (the share's limit "
                        f"{'/'.join(sorted(set(lim)))} tokens; 'chunks of N tokens or more run ... the fused kernels': "
                        f"{'/'.join(sorted(set(pk))) or '-'}; P2's 1,792)")
    if part == "v6":
        return "INFO", ("--short-read is read in --serve only (the CLI form never reads it, so exact7 runs P2's path): the proof is "
                        "the engine's argv on every served start (armenv / sl_)")
    return "INFO", (f"{CHANGE[part]} prints no line of its own: the proof is the engine's environment (envcli on every item, "
                    "armenv on every served start)")


def cmd_acted(a):
    st, line = acted_state(a.prof, a.label, a.part)
    print(line)
    gate(a, st, line[:400])
    return 0


# ------------------------------------------------------------------------------------------------ start lines (2B's + the arm)
def startlines_state(texts, env_dump):
    """(ok, line): (gate 2B's / 2D's, verbatim) all five wanted lines (v2's among them), none of the unwanted, the fork off in
    the engine's environment"""
    txt = "".join(texts)
    want, nogo = list(ru().BASE_PRESENT), list(ru().BASE_ABSENT)
    miss = [x for x in want if x not in txt]
    found = [x for x in nogo if x in txt]
    fork = []
    try:
        d = json.loads(Path(env_dump).read_text()) if env_dump else None
    except (OSError, ValueError):
        d = None
    if not d or len(d.get("procs") or []) != 1:
        fork.append("no environment record of exactly one engine (armenv --dump)")
    else:
        p = d["procs"][0]
        for where in ("engine", "server"):
            e = p.get(where) or {}
            if e.get("STRATA_GR_FORK") != "0":
                fork.append(f"{where} STRATA_GR_FORK={e.get('STRATA_GR_FORK', 'unset')} (want 0: the fork OFF)")
            if e.get("STRATA_PREFILL_V2") != "1":
                fork.append(f"{where} STRATA_PREFILL_V2={e.get('STRATA_PREFILL_V2', 'unset')} (want 1)")
    line = (f"{len(want) - len(miss)}/{len(want)} wanted lines (the v2 kernels' line required)"
            + (f" (missing: {'; '.join(miss)})" if miss else "")
            + (f"; UNWANTED: {'; '.join(found)}" if found else "; none of the unwanted lines")
            + ("; the fork OFF and v2 on in the engine's environment as it served (STRATA_GR_FORK=0, STRATA_PREFILL_V2=1, "
               "engine and server; v0.2.17 prints no line for the fork)" if not fork else "; " + "; ".join(fork)))
    return bool(txt) and not miss and not found and not fork, (line if txt else "no start log")


def arm_lines_state(texts, env_dump, letter, part):
    """(ok, line): 2D-v17's part of sl_TAG - the part's keys as LETTER's arm has them in the dumped environment (engine and
    server); v1: the L2_PF line on an arm start, none on P2's; v5: the default-share and share-rule lines on a PS start, no
    default-share line on P2's"""
    txt = "".join(texts)
    bad = []
    try:
        d = json.loads(Path(env_dump).read_text()) if env_dump else None
    except (OSError, ValueError):
        d = None
    if d and len(d.get("procs") or []) == 1:
        p = d["procs"][0]
        for where in ("engine", "server"):
            e = p.get(where) or {}
            for k, v in want_env(part, letter).items():
                if e.get(k) != v:
                    bad.append(f"{where} {k}={e.get(k, 'unset')} (want {v if v is not None else 'unset'})")
    else:
        bad.append("no environment record of exactly one engine (armenv --dump)")
    arm = letter != "P"
    info = ""
    if part == "v1":
        if arm and L2PF_LINE not in txt:
            bad.append(f"no '{L2PF_LINE}' line: the prefetch did not engage")
        if not arm and L2PF_LINE in txt:
            bad.append("an L2_PF line on a P2 start (P2 pins it 0)")
        info = "; the L2_PF line " + ("present" if arm else "absent") if not bad else ""
    if part == "v5":
        lim = SHARE_LIMIT_RE.findall(txt)
        if arm and (SHARE_DEFAULT_LINE not in txt or SHARE_RULE_LINE not in txt):
            bad.append("no default-share / share-rule line: the link-aware share did not arm"
                       + ("" if SHARE_DEFAULT_LINE in txt else " (no default-share line)")
                       + ("" if SHARE_RULE_LINE in txt else " (no share-rule line)"))
        if not arm and SHARE_DEFAULT_LINE in txt:
            bad.append("a default-share line on a P2 start (P2's explicit share 0.4 must not be the default one)")
        info = ("; the default share armed (its limit " + "/".join(sorted(set(lim))) + " tokens) and the link rule ran"
                if arm else "; P2's explicit share (no default-share line)") if not bad else ""
    if part == "v6":
        want = FZ_SR.get(letter, ARG_CHANGE["v6"]["--short-read"]) if letter in ("P", "N") else ARG_CHANGE["v6"]["--short-read"]
        ea = ((d or {}).get("procs") or [{}])[0].get("argv") or []
        got = [ea[i + 1] for i, x in enumerate(ea[:-1]) if x == "--short-read"]
        if got != [want]:
            bad.append(f"the engine's argv has --short-read {got or 'unset'} (want {want}: {dict(P='P2 / P2F', R='PR / PRF', N='PNF').get(letter, letter)})")
        stg = re.search(r"shorter chunks run (\d+) on the staged fused entry", txt)
        info = (f"; the engine's --short-read {want}; " + (f"the start line: shorter chunks run {stg.group(1)} on the staged fused entry"
                                                           if stg else "no 'staged fused entry' start line (INFO)")) if not bad else ""
    keys = ", ".join(f"{k}={v if v is not None else 'unset'}" for k, v in want_env(part, letter).items()) or "no env key of the part's"
    return not bad, ((f"{keys} in the engine and the server" + info) if not bad else "; ".join(bad))


def cmd_startlines(a):
    texts = []
    for f in [a.startlog] + list(a.serverlog or []):
        try:
            texts.append(Path(f).read_text(errors="replace"))
        except OSError:
            pass
    ok1, line1 = startlines_state(texts, a.env)
    ok2, line2 = arm_lines_state(texts, a.env, a.letter, a.part)
    ok = ok1 and ok2
    line = f"{line1}; {line2}"
    print(line + (" -> PASS" if ok else " -> FAIL"))
    gate(a, "PASS" if ok else "FAIL", line[:600])
    return 0


# ------------------------------------------------------------------------------------------------ the starts of a part
def dec_order(part):
    """(2B's order, the arm's letter for 2B's P and P2 for 2B's B) P1 X2 X3 P4 P5 X6 X7 P8"""
    x = LETTER[part]
    return [f"{'P' if k in (1, 4, 5, 8) else x}{k}" for k in range(1, 9)]


def dec_tags(part):
    o = dec_order(part)
    return [t for t in o if t[0] == "P"], [t for t in o if t[0] != "P"]


def cold_order(part):
    """(2D's form at 16k) per pass: P2 then the arm (odd passes) / the arm then P2 (even)"""
    x = LETTER[part]
    return [(f"c16{arm}{k}", CP_SIZE, arm) for k in range(1, CP_PASSES + 1) for arm in (("P", x) if k % 2 else (x, "P"))]


def short_order(part):
    """(2B's form) pass 1 P2 S, pass 2 S P2, pass 3 P2 S"""
    x = LETTER[part]
    return [(f"s{arm}{k}", arm) for k in range(1, SH_PASSES + 1) for arm in (("P", x) if k % 2 else (x, "P"))]


def sr_order(part):
    """(v6) per pass k: f16 then f128, P2 then PR on odd passes, PR then P2 on even (the 4 passes of each size turned)"""
    x = LETTER[part]
    return [(f"f{SRZ[z]}{arm}{k}", z, arm) for k in range(1, SR_PASSES + 1) for z in SR_SIZES
            for arm in (("P", x) if k % 2 else (x, "P"))]


def all_tags(part):
    if part in DECODE_PARTS:
        return dec_order(part)
    if part == "v6":   # (S1) the served follow-up starts, the frozen set, the negative control (when it ran)
        return [t for t, _, _ in sr_order(part)] + [t for t, _ in FZ_ORDER] + [FZ_CTL[0]]
    return [t for t, _, _ in cold_order(part)] + [t for t, _ in short_order(part)]


def counted(o, g, part, stop_tags=()):
    """the starts that served (an engine-log slice) and count (start gates clean), not named by a kernel stop"""
    return [t for t in all_tags(part) if (Path(o) / "englog" / f"{t}.englog").exists() and start_counts(g, t)[0] and t not in stop_tags]


def startlines_all(o, g, part, stop_tags=()):
    """(PASS / FAIL / NOT-DECIDED, line): every counted start's sl_TAG (both arms) - 2D's"""
    gs = tup(g)
    cp = counted(o, gs, part, stop_tags)
    if not cp:
        return "NOT-DECIDED", "startlines_all: no counted start"
    miss = [t for t in cp if f"sl_{t}" not in gs]
    bad = [t for t in cp if f"sl_{t}" in gs and gs[f"sl_{t}"][0] != "PASS"]
    if bad:
        return "FAIL", f"startlines_all: {len(bad)} of {len(cp)} counted starts fail ({', '.join(bad)}) - first: {gs['sl_' + bad[0]][1][:260]}"
    if miss:
        return "NOT-DECIDED", f"startlines_all: {len(miss)} of {len(cp)} counted starts were not checked ({', '.join(miss)})"
    return "PASS", (f"startlines_all: {len(cp)} of {len(cp)} counted starts - 5/5 wanted lines, none unwanted, the fork off and v2 "
                    f"on, the part's keys as each arm's" + (" (the L2_PF line on every PL start, none on P2's)" if part == "v1" else
                                                            " (the link-aware share armed on every PS start, P2's explicit share on P2's)"
                                                            if part == "v5" else
                                                            " (--short-read 16 in every PR / PRF engine's argv, 64 in every P2 / P2F engine's, 0 in PNF's)"
                                                            if part == "v6" else ""))


# ------------------------------------------------------------------------------------------------ step 2, v1-v4: decode (2B's)
def dec_rows(o, g, tags):
    """(2B's) [{tag, tok_s, tpw, msw, width}] of the counted decode starts (r24 start_stats on OUTDIR/req/TAG/engine.out),
    [left out]"""
    R = r24()
    rows, left = [], []
    for t in tags:
        ok, why = start_counts(g, t)
        st = R.start_stats(str(o), t) if ok else None
        if not st or not st.get("windows") or not st.get("gen_ms") or not st.get("gen"):
            left.append(f"{t} ({why if not ok else 'no engine stats'})")
            continue
        rows.append({"tag": t, "tok_s": st["tok_s"], "tpw": st["gen"] / st["windows"], "msw": st["gen_ms"] / st["windows"],
                     "width": 1.0 + st["drafts"] / st["windows"]})
    return rows, left


def adj_at(B, X, slope):
    """(2B's, verbatim) r24 compare_adjusted's adjusted part at SLOPE: (verdict, change of adjusted tok/s, noise, base, arm)"""
    R = r24()
    A = R.ADJ
    t0 = mean([r["tpw"] for r in B])
    ab = [r["msw"] - slope * (r["tpw"] - t0) for r in B]
    ax = [r["msw"] - slope * (r["tpw"] - t0) for r in X]
    _d, ch_ms, half = R.beyond(ab, ax, A["floor_adj"])
    _g, _c, se = R.guard(ab, ax, A["sd_adj"])
    noise = max(half, se)
    v = ("BETTER" if ch_ms < 0 else "WORSE") if abs(ch_ms) > noise else "WITHIN NOISE"
    tb, tx = 1000 * t0 / mean(ab), 1000 * t0 / mean(ax)
    return {"slope": slope, "verdict": v, "word": WORD[v], "change": tx / tb - 1.0, "change_ms": ch_ms, "noise": noise,
            "base": tb, "arm": tx, "ref_tpw": t0}


def decode_line(o, g=None, part="v1", btags=None, xtags=None, bname="P2", xname=None):
    """(decision, [lines], data) - the docstring's step 2 (v1-v4): 2B's decode_line with the strict FASTER rule. BTAGS / XTAGS
    (the selftest reads 2B's stored gate with B / P2 as the two arms)"""
    R = r24()
    A = R.ADJ
    g = read_gates(o) if g is None else g
    gs = tup(g)
    bt, xt = dec_tags(part) if btags is None else (btags, xtags)
    xname = xname or ARMNAME.get(part, "the arm")
    B, lb = dec_rows(o, gs, bt)
    X, lx = dec_rows(o, gs, xt)
    lo = lb + lx
    head = (f"DECODE (gate 2B's method: the adjusted metric, 4 v 4 on the seeded six, the verdict at slopes 2.3 / 3.03 / 4.2; "
            f"{bname} vs {xname}; FASTER = beyond noise at every slope)")
    if len(B) < MIN_DEC or len(X) < MIN_DEC:
        return "NOT DECIDED", [f"{head}: NOT DECIDED - {len(B)} {bname} / {len(X)} {xname} counted starts (want {MIN_DEC} a side); "
                               f"left out: {', '.join(lo) or 'none'}"], {"n": (len(B), len(X)), "left": lo, "per_slope": []}
    rb, rx = [r["tok_s"] for r in B], [r["tok_s"] for r in X]
    r_d, r_ch, r_noise = R.beyond(rb, rx, A["floor_raw"])
    r_v = ("BETTER" if r_ch > 0 else "WORSE") if r_d else "WITHIN NOISE"
    t0 = mean([r["tpw"] for r in B])
    a_d, a_ch, a_thr = R.guard([r["tpw"] for r in B], [r["tpw"] for r in X], A["sd_tpw"])
    g1 = (f"tokens/window {t0:.3f} v {mean([r['tpw'] for r in X]):.3f} ({100 * a_ch:+.2f} %, limit {100 * a_thr:.2f} %) "
          f"{'DIFFERS' if a_d else 'ok'}")
    wa = lambda r: r["width"] - A["wslope"] * (r["tpw"] - t0)   # noqa: E731
    w_d, w_ch, w_thr = R.guard([wa(r) for r in B], [wa(r) for r in X], A["sd_wres"])
    g2 = (f"mean window width (1 + drafts / windows) {mean([r['width'] for r in B]):.3f} v {mean([r['width'] for r in X]):.3f}, "
          f"at equal acceptance {100 * w_ch:+.2f} % (limit {100 * w_thr:.2f} %) {'DIFFERS' if w_d else 'ok'}")
    per = [adj_at(B, X, s) for s in SLOPES]
    own = R.own_slope(B, X)
    at = {p["slope"]: p for p in per}
    net = at[3.03]["change"] + A["elast"] * a_ch
    slopes_txt = "; ".join(f"slope {p['slope']:.2f}: {p['base']:.2f} -> {p['arm']:.2f} ({100 * p['change']:+.2f} %, noise "
                           f"{100 * p['noise']:.2f} %) {p['word']}" for p in per)
    raw_txt = f"raw tok/s {mean(rb):.2f} -> {mean(rx):.2f} ({100 * r_ch:+.2f} %, noise {100 * r_noise:.2f} %) {WORD[r_v]}"
    flag = ("FLAG: adjusted BETTER but the net is not positive (an acceptance loss the guard did not catch would cancel it)"
            if at[3.03]["verdict"] == "BETTER" and net <= 0 and not (a_d or w_d) else "")
    vs = [p["verdict"] for p in per]
    loose = None
    if a_d:
        dv, judged = "NOT DECIDED", ("the acceptance guard tripped - these starts' acceptance differs beyond its noise; raw "
                                     "tok/s from them carries that luck and decides nothing")
    elif w_d:
        dv = {"BETTER": "FASTER", "WORSE": "SLOWER"}.get(r_v, "WITHIN NOISE")
        judged = "JUDGED ON RAW tok/s: the window-width guard tripped (the 4 v 4 raw method resolves about 3.7 %)"
    elif all(v == "WORSE" for v in vs):
        dv, judged = "SLOWER", "judged on the acceptance-adjusted time (both guards ok); SLOWER at every slope 2.3 / 3.03 / 4.2"
    elif any(v == "WORSE" for v in vs):
        dv, judged = "NOT DECIDED", ("the verdict depends on the slope: " + ", ".join(f"{p['slope']:.2f} {p['word']}" for p in per)
                                     + " - Karl 11-18: it must hold for every slope in 2.3-4.2")
    elif all(v == "BETTER" for v in vs):
        dv, judged = "FASTER", "judged on the acceptance-adjusted time (both guards ok); BETTER beyond noise at every slope 2.3 / 3.03 / 4.2"
    else:
        dv, judged = "WITHIN NOISE", ("judged on the acceptance-adjusted time (both guards ok); not SLOWER at any slope, not BETTER "
                                      f"at every slope ({', '.join(p['word'] for p in per)}): the strict rule wants all three")
    if not (a_d or w_d):
        loose = (not any(v == "WORSE" for v in vs)) and at[3.03]["verdict"] == "BETTER"
    lines = [f"{head}: {dv} - {judged}",
             f"  adjusted (at {bname}'s {t0:.3f} tokens/window): {slopes_txt}; this comparison's own pooled slope "
             + (f"{own:.2f}" if own is not None else "not computable") + " (a read-out)"
             + (f"; (info) the looser form (not slower at any slope, BETTER at 3.03) {'holds' if loose else 'does not hold'}"
                if loose is not None else ""),
             f"  {raw_txt}; guards: {g1}; {g2}; implied net at {xname}'s own acceptance (slope 3.03) {100 * net:+.2f} %"
             + (f" - {flag}" if flag else ""),
             "  starts: " + ", ".join(f"{r['tag']} {r['tok_s']:.2f} tok/s, {r['tpw']:.3f} tok/window, {r['msw']:.3f} ms/window, "
                                      f"width {r['width']:.3f}" for r in B + X) + (f"; left out: {', '.join(lo)}" if lo else "")]
    return dv, lines, {"per_slope": per, "raw": {"verdict": r_v, "word": WORD[r_v], "change": r_ch, "noise": r_noise}, "guards":
                       {"acceptance": g1, "width": g2, "tripped": [n for n, d in (("acceptance", a_d), ("width", w_d)) if d]},
                       "own_slope": own, "net": net, "flag": flag, "n": (len(B), len(X)), "left": lo, "loose": loose,
                       "starts": {r["tag"]: r for r in B + X}}


def slope_words(dd):
    return ", ".join(f"{p['slope']:.2f} {p['word'].lower()}" for p in dd.get("per_slope") or []) or "no slopes"


def cmd_decode(a):
    _, lines, _ = decode_line(a.outdir, part=a.part)
    print("\n".join(lines))
    return 0


def englog_text(o, tag):
    p = Path(o) / "englog" / f"{tag}.englog"
    return p.read_text(errors="replace") if p.exists() else ""


def admissions(o, g, part):
    """(PASS / NOT-DECIDED, line): 2B's admits_P2 on both arms - every counted decode start's 'fetch: N admissions in W
    windows' lines sum to N > 0; the two arms' admissions per window and their ratio as INFO"""
    gs = tup(g)
    bt, xt = dec_tags(part)
    per = {}
    for t in bt + xt:
        if not start_counts(gs, t)[0]:
            continue
        m = R_ADM.findall(englog_text(o, t))
        per[t] = (sum(int(a) for a, _ in m), sum(int(w) for _, w in m))
    zero = [t for t, (a, _) in per.items() if a == 0]
    rate = lambda d: (sum(a for a, _ in d.values()) / max(1, sum(w for _, w in d.values()))) if d else None   # noqa: E731
    rb, rx = rate({t: v for t, v in per.items() if t in bt}), rate({t: v for t, v in per.items() if t in xt})
    an = ARMNAME[part]
    info = (f"admissions per window P2 {rb:.3f} v {an} {rx:.3f}" + (f" ({an} / P2 {rx / rb:.2f}, INFO)" if rb else " (INFO)")
            if rb is not None and rx is not None else "admissions per window: not both arms counted")
    txt = "; ".join(f"{t} {a} in {w} windows" for t, (a, w) in per.items())
    if not per:
        return "NOT-DECIDED", f"admits: no counted decode start; {info}"
    if zero:
        return "NOT-DECIDED", f"admits: {', '.join(zero)} admitted nothing (the fetch tier unexercised); {info}; {txt}"
    return "PASS", f"admits: every counted decode start admitted (the fetch tier exercised, both arms); {info}; {txt}"


def work_line(o, g, part):
    """INFO (2B's): per seeded request, P2's and the arm's mean completion tokens, engine passes, continuation share and
    thinking limit, over the counted decode starts"""
    gs = tup(g)
    bt, xt = dec_tags(part)
    agg = {}
    for arm, tags in (("P", bt), ("X", xt)):
        for t in tags:
            if not start_counts(gs, t)[0]:
                continue
            for r in read_jsonl(Path(o) / "req" / t / "rec.jsonl"):
                d = agg.setdefault(r.get("name"), {}).setdefault(arm, {"tok": [], "runs": [], "cont": [], "lim": set()})
                if r.get("completion_tokens") is not None:
                    d["tok"].append(r["completion_tokens"])
                if r.get("eng_runs_seen") is not None:
                    d["runs"].append(r["eng_runs_seen"])
                d["cont"].append(bool(r.get("continuation")))
                d["lim"].add(r.get("think_limit"))
    an = ARMNAME[part]
    if not agg:
        return f"WORK PER REQUEST (INFO, P2 v {an}): no counted decode start's records"
    m = lambda v: f"{sum(v) / len(v):.0f}" if v else "-"   # noqa: E731
    f = lambda v: f"{sum(v) / len(v):.2f}" if v else "-"   # noqa: E731
    j = lambda s: "/".join(str(v) for v in sorted(s, key=str)) or "-"   # noqa: E731
    parts = []
    for n, d in agg.items():
        b, x = d.get("P", {}), d.get("X", {})
        parts.append(f"{n}: tokens {m(b.get('tok', []))} v {m(x.get('tok', []))}, passes {f(b.get('runs', []))} v "
                     f"{f(x.get('runs', []))}, continued {f(b.get('cont', []))} v {f(x.get('cont', []))}, think limit "
                     f"{j(b.get('lim', set()))} v {j(x.get('lim', set()))}")
    return f"WORK PER REQUEST (INFO, P2 v {an}, means over the counted starts): " + "; ".join(parts)


# ------------------------------------------------------------------------------------------------ step 2, v5: cold 16k (2D's), short (2B's)
def rel_noise(b, x, floor):
    """(2B's) max(the larger half-range relative to mean(B), 2 SE of the difference from the pooled per-start sd, FLOOR)"""
    R = r24()
    mb = sum(b) / len(b)
    half = max((max(b) - min(b)) / 2 / mb, (max(x) - min(x)) / 2 / mb)
    _g, _c, se = R.guard(b, x, 0.0)
    return max(half, se, floor)


def cold_rec(recs):
    """(2B's) the cold record: the first one of class cold"""
    for r in recs:
        if r.get("class", "cold") == "cold":
            return r
    return None


def cold_16k(o, g, part, base="P", x=None, passes=CP_PASSES, an=None):
    """(gate 2D's cold_size at 16k: FASTER / WITHIN NOISE / SLOWER / NOT DECIDED, line, data). BASE / X / PASSES: the tag
    letters (the selftest reads 2B's stored gate with base B, arm P, 3 passes)"""
    x = x or LETTER[part]
    an = an or ARMNAME.get(part, x)
    rows, left = {}, []
    for arm in (base, x):
        rows[arm] = []
        for k in range(1, passes + 1):
            t = f"c16{arm}{k}"
            ok, why = start_counts(g, t)
            rec = cold_rec(read_jsonl(Path(o) / "cold" / t / "rec.jsonl")) if ok else None
            if not ok:
                left.append(f"{t} ({why})")
            elif not rec or rec.get("finish") == "error" or not rec.get("prompt_tok_s") or rec.get("ttft_s") is None:
                left.append(f"{t} (no answer / stats line / TTFT)")
            elif not rec.get("cold"):
                left.append(f"{t} (not cold: {(rec.get('eng') or {}).get('reused')} tokens reused)")
            else:
                rows[arm].append(rec)
    B, X = rows[base], rows[x]
    bn = "P2" if base == "P" else base
    head = f"COLD 16K (a fresh server's first prompt, {bn} vs {an}; gate 2D's method; its chunks are above the share's limit)"
    if len(B) < MIN_COLD or len(X) < MIN_COLD:
        return "NOT DECIDED", f"{head}: NOT DECIDED - {len(B)} {bn} / {len(X)} {an} counted starts (want {MIN_COLD} a side); left out: {', '.join(left) or 'none'}", {}
    tb, tx = [r["eng"]["prompt"] for r in B], [r["eng"]["prompt"] for r in X]
    if abs(mean(tx) / mean(tb) - 1) > TOK_MATCH:
        return "NOT DECIDED", f"{head}: NOT DECIDED - not the same work: prompt tokens {bn} {mean(tb):.0f} vs {an} {mean(tx):.0f}", {}
    rb, rx = [r["prompt_tok_s"] for r in B], [r["prompt_tok_s"] for r in X]
    fb, fx = [r["ttft_s"] for r in B], [r["ttft_s"] for r in X]
    rc, rn = mean(rx) / mean(rb) - 1, rel_noise(rb, rx, COLD_FLOOR)
    fc, fn = mean(fx) / mean(fb) - 1, rel_noise(fb, fx, COLD_FLOOR)
    slow = [w for w, d in (("prompt tok/s", rc < -rn), ("TTFT", fc > fn)) if d]
    fast = rc > rn and fc < -fn
    v = "SLOWER" if slow else "FASTER" if fast else "WITHIN NOISE"
    why = (f" ({', '.join(slow)} beyond noise)" if slow else " (prompt tok/s and TTFT both beyond noise)" if fast else
           (f" (faster beyond noise in {'prompt tok/s' if rc > rn else 'TTFT'} only: FASTER needs both)" if (rc > rn or fc < -fn) else ""))
    wrong = [r for r in B + X if not r.get("answer_ok")]
    line = (f"{head}: {v}{why} - prompt tok/s (engine) {bn} {mean(rb):,.0f} -> {an} {mean(rx):,.0f} ({100 * rc:+.2f} %, noise "
            f"{100 * rn:.2f} %); TTFT {bn} {mean(fb):.2f} -> {an} {mean(fx):.2f} s ({100 * fc:+.2f} %, noise {100 * fn:.2f} %); "
            f"{len(B)} v {len(X)} starts, {mean(tb):,.0f} prompt tokens" + (f"; left out: {', '.join(left)}" if left else "")
            + (f"; (info) the needle answer wrong in {len(wrong)} start(s)" if wrong else "; (info) every needle answer right"))
    return v, line, {"rate": rc, "rate_noise": rn, "ttft": fc, "ttft_noise": fn, "n": (len(B), len(X)), "left": left}


def short_part(o, g, part, base="P", x=None, passes=SH_PASSES, an=None):
    """(verdict, line, data, save line, save flag) - gate 2B's short part with the strict FASTER level: FASTER = TTFT below AND
    prompt tok/s above beyond noise; SLOWER = either the wrong way; else WITHIN NOISE"""
    x = x or LETTER[part]
    an = an or ARMNAME.get(part, x)
    bn = "P2" if base == "P" else base
    g = tup(g)
    order = [(f"s{arm}{k}", arm) for k in range(1, passes + 1) for arm in ((base, x) if k % 2 else (x, base))]
    rows, left, parks, first, persize = {base: [], x: []}, [], {base: [], x: []}, {base: [], x: []}, {base: {}, x: {}}
    for t, arm in order:
        ok, why = start_counts(g, t)
        if not ok:
            left.append(f"{t} ({why})")
            continue
        recs = [r for r in read_jsonl(Path(o) / "short" / t / "rec.jsonl") if r.get("class") == "short"]
        cnt = [r for r in recs if r.get("counted")]
        good = [r for r in cnt if r.get("finish") != "error" and r.get("eng") and r.get("ttft_s") is not None]
        if len(good) < SHORT_N:
            left.append(f"{t} ({len(good)} of {SHORT_N} counted short prompts answered with a stats line and a TTFT)")
            continue
        notcold = [r["name"] for r in good if not r.get("cold")]
        if notcold:
            left.append(f"{t} (not cold: {', '.join(notcold)})")
            continue
        pk = [(r.get("park_ms") or 0) for r in good]
        ms = sum(r["eng"]["read_ms"] for r in good) - sum(pk)
        net = [r["ttft_s"] - p / 1000.0 for r, p in zip(good, pk)]
        if ms <= 0 or min(net) <= 0:
            left.append(f"{t} (a save longer than its prompt's time)")
            continue
        rows[arm].append({"tag": t, "ttft": mean(net), "rate": 1000.0 * sum(r["eng"]["read"] for r in good) / ms,
                          "tokens": sum(r["eng"]["prompt"] for r in good)})
        parks[arm] += pk
        for r, n_ in zip(good, net):
            persize[arm].setdefault(r.get("target_tokens"), []).append(n_)
        first[arm] += [r["ttft_s"] - (r.get("park_ms") or 0) / 1000.0 for r in recs if not r.get("counted") and r.get("ttft_s") is not None]
    B, X = rows[base], rows[x]
    head = f"SHORT (cold prompts of ~300-900 tokens: the CPU share's chunks; {bn} vs {an}; gate 2B's method; the save excluded)"
    med = lambda v: stt.median(v) if v else None   # noqa: E731
    sv = (f"THE SAVE BEFORE A SHORT PROMPT (11-07 amendment: excluded from both short numbers; INFO here): median {bn} "
          + (f"{med(parks[base]):.0f}" if parks[base] else "-") + f" ms v {an} " + (f"{med(parks[x]):.0f}" if parks[x] else "-")
          + f" ms over {len(parks[base])} / {len(parks[x])} counted prompts")
    sflag = ""
    big = [a for a in (base, x) if parks[a] and med(parks[a]) >= PARK_JUDGE_MS]
    if big:
        sflag = (f"the short prompts' save is {PARK_JUDGE_MS:.0f} ms or more on {', '.join(bn if a == base else an for a in big)} "
                 "(g17's save rule would judge it against its stored band - not done here: for review)")
        sv += " - at or above g17's 20-ms judging floor: for review (FLAG)"
    else:
        sv += f" - below g17's {PARK_JUDGE_MS:.0f}-ms judging floor (INFO only)"
    data = {"n": (len(B), len(X)), "left": left}
    if len(B) < MIN_SHORT or len(X) < MIN_SHORT:
        return "NOT DECIDED", (f"{head}: NOT DECIDED - {len(B)} {bn} / {len(X)} {an} counted starts (want {MIN_SHORT} a side); left "
                               f"out: {', '.join(left) or 'none'}"), data, sv, sflag
    tb, tx = [r["tokens"] for r in B], [r["tokens"] for r in X]
    if abs(mean(tx) / mean(tb) - 1) > TOK_MATCH:
        return "NOT DECIDED", f"{head}: NOT DECIDED - not the same work: prompt tokens {bn} {mean(tb):.0f} vs {an} {mean(tx):.0f}", data, sv, sflag
    fb, fx = [r["ttft"] for r in B], [r["ttft"] for r in X]
    rb, rx = [r["rate"] for r in B], [r["rate"] for r in X]
    fc, fn = mean(fx) / mean(fb) - 1, rel_noise(fb, fx, SHORT_FLOOR)
    rc, rn = mean(rx) / mean(rb) - 1, rel_noise(rb, rx, SHORT_FLOOR)
    slow = [w for w, d in (("TTFT", fc > fn), ("prompt tok/s", rc < -rn)) if d]
    fast = fc < -fn and rc > rn
    v = "SLOWER" if slow else "FASTER" if fast else "WITHIN NOISE"
    why = (f" ({', '.join(slow)} beyond noise)" if slow else " (TTFT and prompt tok/s both beyond noise)" if fast else
           (f" (faster beyond noise in {'TTFT' if fc < -fn else 'prompt tok/s'} only: FASTER needs both)" if (fc < -fn or rc > rn) else ""))
    sizes = sorted(set(persize[base]) & set(persize[x]), key=str)
    ps = "; ".join(f"{s}: {1000 * mean(persize[base][s]):.0f} v {1000 * mean(persize[x][s]):.0f} ms" for s in sizes)
    fu = (f"; (info) the warm-up round (uncounted: each size's first use) TTFT {bn} {1000 * mean(first[base]):.0f} v {an} "
          f"{1000 * mean(first[x]):.0f} ms" if first[base] and first[x] else "")
    line = (f"{head}: {v}{why} - TTFT (net of the save) {bn} {1000 * mean(fb):.1f} -> {an} {1000 * mean(fx):.1f} ms ({100 * fc:+.2f} %, "
            f"noise {100 * fn:.2f} %); prompt tok/s (engine, net of the save) {bn} {mean(rb):,.0f} -> {an} {mean(rx):,.0f} "
            f"({100 * rc:+.2f} %, noise {100 * rn:.2f} %); {len(B)} v {len(X)} starts x {SHORT_N} prompts ({mean(tb):,.0f} prompt "
            f"tokens a start); (info) per size, mean TTFT {bn} v {an}: {ps}" + (f"; left out: {', '.join(left)}" if left else "") + fu)
    data.update({"ttft": fc, "ttft_noise": fn, "rate": rc, "rate_noise": rn})
    return v, line, data, sv, sflag


def cmd_prompts(a):
    g = read_gates(a.outdir)
    print(cold_16k(a.outdir, tup(g), a.part)[1])
    v, line, _, sv, _ = short_part(a.outdir, g, a.part)
    print(line)
    print(sv)
    return 0


def warm_read(r):
    """(2B's) (read, bound): a follow-up's engine read count and the read-count rule's bound = (its prompt tokens - the previous
    request's prompt tokens) + 64; bound None: no previous prompt (then the client's own flag decides)"""
    e = r.get("eng") or {}
    if r.get("prev_prompt") is None or e.get("prompt") is None:
        return e.get("read"), None
    return e.get("read"), e["prompt"] - r["prev_prompt"] + WARM_READ_MARGIN


def warm_info(o, g, part):
    """(INFO line, flags) - 2D's warm_info at 16k: the 3 counted follow-ups' TTFT per arm, 2B's read-count rule on every
    answered one; a re-read is a FLAG naming the start (on either arm)"""
    gs = tup(g)
    x = LETTER[part]
    an = ARMNAME[part]
    tt, rr = {"P": [], x: []}, {"P": [], x: []}
    for t, _s, arm in cold_order(part):
        if not start_counts(gs, t)[0]:
            continue
        ws = [r for r in read_jsonl(Path(o) / "cold" / t / "rec.jsonl") if r.get("class") == "warm"]
        ans = [r for r in ws if r.get("finish") != "error" and r.get("eng") and r.get("ttft_s") is not None]
        for r in ans:
            rd, bd = warm_read(r)
            if (bd is None and not r.get("warm")) or (bd is not None and rd is not None and rd > bd):
                rr[arm].append(f"{t} {str(r.get('name', '?')).rsplit('-', 1)[-1]} read {rd} > {bd}")
        good = [r["ttft_s"] for r in ans if r.get("counted")]
        if len(good) == WARM_N:
            tt[arm].append(mean(good))
    line = (f"WARM 16K (INFO: a follow-up reads through the decode windows): TTFT of the 3 counted follow-ups P2 "
            + (f"{mean(tt['P']):.3f}" if tt["P"] else "-") + f" v {an} " + (f"{mean(tt[x]):.3f}" if tt[x] else "-")
            + f" s over {len(tt['P'])} / {len(tt[x])} starts; re-reads: " + ("; ".join(rr["P"] + rr[x]) or "none"))
    flags = [f"warm 16k: follow-up re-read defect on {nm}: a follow-up must read only the last answer + the new message - "
             f"{'; '.join(rr[arm])[:240]}" for arm, nm in (("P", "P2"), (x, an)) if rr[arm]]
    return line, flags


def needles(o, g, part):
    """(2B's / 2D's form) (line, short line, counts, flag): every answer checked, per arm, over the counted starts (v5)"""
    gs = tup(g)
    x = LETTER[part]
    an = ARMNAME[part]
    cnt = {a: {"cold": [0, 0], "warm": [0, 0], "short": [0, 0]} for a in ("P", x)}
    wrong = []
    for t, _s, arm in cold_order(part):
        if not start_counts(gs, t)[0]:
            continue
        for r in read_jsonl(Path(o) / "cold" / t / "rec.jsonl"):
            k = r.get("class", "cold")
            if k not in ("cold", "warm") or r.get("finish") == "error" or not r.get("eng"):
                continue
            cnt[arm][k][1] += 1
            cnt[arm][k][0] += bool(r.get("answer_ok"))
            if not r.get("answer_ok"):
                wrong.append(f"{t} {r.get('name')} ({str(r.get('content', ''))[:24]!r})")
    for t, arm in short_order(part):
        if not start_counts(gs, t)[0]:
            continue
        for r in read_jsonl(Path(o) / "short" / t / "rec.jsonl"):
            if r.get("finish") == "error" or not r.get("eng"):
                continue
            cnt[arm]["short"][1] += 1
            cnt[arm]["short"][0] += bool(r.get("answer_ok"))
            if not r.get("answer_ok"):
                wrong.append(f"{t} {r.get('name')} ({str(r.get('content', ''))[:24]!r})")
    f = lambda a, k: f"{cnt[a][k][0]}/{cnt[a][k][1]}"   # noqa: E731
    short = (f"NEEDLES short P2 {f('P', 'short')}, {an} {f(x, 'short')}; cold P2 {f('P', 'cold')}, {an} {f(x, 'cold')}; warm P2 "
             f"{f('P', 'warm')}, {an} {f(x, 'warm')} (INFO)")
    line = (f"NEEDLES (INFO, as 2B: the short prompts' codes, the cold code, the follow-ups' code / line / colour / place): short P2 "
            f"{f('P', 'short')} v {an} {f(x, 'short')}; cold P2 {f('P', 'cold')} v {an} {f(x, 'cold')}; warm follow-ups P2 "
            f"{f('P', 'warm')} v {an} {f(x, 'warm')} right"
            + (f"; wrong: {'; '.join(wrong[:8])}" + (f" (+{len(wrong) - 8} more)" if len(wrong) > 8 else "") if wrong else ""))
    wb = sum(c[1] - c[0] for c in cnt["P"].values())
    wx = sum(c[1] - c[0] for c in cnt[x].values())
    flag = f"{an} answered {wx} check(s) wrong, P2 {wb} (the needle answers are INFO; see the NEEDLES line)" if wx > wb else ""
    return line, short, cnt, flag


# ------------------------------------------------------------------------------------------------ step 2, v6: the follow-ups
def sr_rows(o, g, part):
    """(rows, left, offplan, warm, answers): rows[(size, L)][arm] = [{tag, ttft, fp1 {round: fp}, fpn {round: fp}, read}] of
    the counted starts whose 2 counted rows of that length answered on plan; left: the starts left out (named); offplan: the rows
    not on plan; warm: (size, L, arm) -> the uncounted round-0 TTFTs (INFO); answers: arm -> [right, all]"""
    gs = tup(g)
    x = LETTER[part]
    rows = {(z, L): {"P": [], x: []} for z in SR_SIZES for L in SR_LENGTHS}
    left, offplan, warm, answers, short = [], [], {}, {"P": [0, 0], x: [0, 0]}, []
    for t, z, arm in sr_order(part):
        ok, why = start_counts(gs, t)
        if not ok:
            left.append(f"{t} ({why})")
            continue
        recs = read_jsonl(Path(o) / "sr" / t / "rec.jsonl")
        c = cold_rec(recs)
        if not c or c.get("finish") == "error" or not c.get("eng") or c.get("ttft_s") is None:
            left.append(f"{t} (the cold prompt not answered: nothing cached)")
            continue
        fr = [r for r in recs if r.get("class") == "sr"]
        for r in fr:
            if r.get("finish") != "error" and r.get("eng"):
                answers[arm][1] += 1
                answers[arm][0] += bool(r.get("answer_ok"))
        for L in SR_LENGTHS:
            mine = [r for r in fr if r.get("L") == L]
            cnt = [r for r in mine if r.get("counted") and r.get("round") in SR_COUNTED_ROUNDS]
            good = [r for r in cnt if r.get("finish") != "error" and r.get("eng") and r.get("ttft_s") is not None and r.get("fp1")]
            off = [r for r in good if not r.get("on_plan")]
            for r in off:
                e = r.get("eng") or {}
                offplan.append((arm, f"{t} L{L} r{r.get('round')} ({e.get('reused')} reused + {e.get('read')} read, want "
                                     f"{r.get('want_reused')} + {r.get('want_read')})"))
            if len(good) < len(SR_COUNTED_ROUNDS) or off:
                short.append(f"{t} L{L}")
                continue
            pk = [(r.get("park_ms") or 0) for r in good]
            rows[(z, L)][arm].append({"tag": t, "ttft": mean([r["ttft_s"] - p / 1000.0 for r, p in zip(good, pk)]),
                                      "fp1": {r["round"]: r["fp1"] for r in good}, "fpn": {r["round"]: r.get("fpn") for r in good},
                                      "read": mean([r["eng"]["read"] for r in good]), "park": max(pk)})
            u = [r["ttft_s"] for r in mine if not r.get("counted") and r.get("ttft_s") is not None]
            if u:
                warm.setdefault((z, L, arm), []).extend(u)
    return rows, left, offplan, warm, answers, short


def sr_speed(cell, x):
    """(word, data) of one length at one size: BETTER / SLOWER / WITHIN NOISE / NOT DECIDED (2B's rel_noise, the 3 % floor)"""
    B, X = [s["ttft"] for s in cell["P"]], [s["ttft"] for s in cell[x]]
    if len(B) < MIN_SR or len(X) < MIN_SR:
        return "NOT DECIDED", {"n": (len(B), len(X))}
    if abs(mean([s["read"] for s in cell[x]]) / mean([s["read"] for s in cell["P"]]) - 1) > 1e-9:
        return "NOT DECIDED", {"n": (len(B), len(X)), "work": "differs"}
    fc, fn = mean(X) / mean(B) - 1, rel_noise(B, X, SR_FLOOR)
    w = "BETTER" if fc < -fn else "SLOWER" if fc > fn else "WITHIN NOISE"
    return w, {"n": (len(B), len(X)), "p2_ms": 1000 * mean(B), "arm_ms": 1000 * mean(X), "change": fc, "noise": fn}


def sr_same(cell, x, key):
    """(EXACT / NOT EXACT / NOT DECIDED, why) of one length at one size by the fingerprint KEY (fp1 / fpn), per counted round:
    P2's counted starts all the same (the control), then PR's all = P2's"""
    P, X = cell["P"], cell[x]
    if len(P) < MIN_SR or len(X) < MIN_SR:
        return "NOT DECIDED", f"{len(P)} P2 / {len(X)} arm counted starts (want {MIN_SR} a side)"
    out, why = [], []
    for r in SR_COUNTED_ROUNDS:
        fp, fx = [s[key].get(r) for s in P], [s[key].get(r) for s in X]
        if None in fp or None in fx:
            out.append("NOT DECIDED")
            why.append(f"r{r}: a fingerprint missing")
        elif len(set(fp)) != 1:
            out.append("NOT DECIDED")
            why.append(f"r{r}: P2's own {len(P)} starts differ ({len(set(fp))} fingerprints: the served path does not repeat here)")
        elif all(v == fp[0] for v in fx):
            out.append("EXACT")
        else:
            out.append("NOT EXACT")
            why.append(f"r{r}: {sum(v != fp[0] for v in fx)} of {len(fx)} arm starts differ from P2's (P2's {len(P)} the same)")
    v = "NOT EXACT" if "NOT EXACT" in out else "NOT DECIDED" if "NOT DECIDED" in out else "EXACT"
    return v, "; ".join(why)


def sread_part(o, g, part):
    """(speed verdict, exactness of the lengths, {L: exactness}, lines, data, flags) - the docstring's v6 step 2"""
    x, an = LETTER[part], ARMNAME[part]
    rows, left, offp, warm, answers, short = sr_rows(o, g, part)
    offplan = [t_ for _a, t_ in offp]
    words, ex_cell, exn_cell, data = {}, {}, {}, {}
    for z in SR_SIZES:
        for L in SR_LENGTHS:
            words[(z, L)], data[f"{z}-{L}"] = sr_speed(rows[(z, L)], x)
            ex_cell[(z, L)] = sr_same(rows[(z, L)], x, "fp1")
            exn_cell[(z, L)] = sr_same(rows[(z, L)], x, "fpn")
            data[f"{z}-{L}"].update({"word": words[(z, L)], "exact": ex_cell[(z, L)][0], "exact_reply": exn_cell[(z, L)][0]})
    ex_len = {}
    for L in SR_LENGTHS:
        vs = [ex_cell[(z, L)][0] for z in SR_SIZES]
        ex_len[L] = "NOT EXACT" if "NOT EXACT" in vs else "NOT DECIDED" if "NOT DECIDED" in vs else "EXACT"
    ex_rows = ("NOT EXACT" if "NOT EXACT" in ex_len.values() else "NOT DECIDED" if "NOT DECIDED" in ex_len.values() else "EXACT")
    slow = [f"{L} AT {z.upper()}" for z in SR_SIZES for L in SR_ACTS if words[(z, L)] == "SLOWER"]   # (L2: where it acts only)
    trip = [f"{L} at {z} (the same path SLOWER: the noise control tripped)" for z in SR_SIZES for L in SR_SAME if words[(z, L)] == "SLOWER"]
    nd = [f"{L} at {z}" for z in SR_SIZES for L in SR_LENGTHS if words[(z, L)] == "NOT DECIDED"] + trip
    acts = all(words[(z, L)] == "BETTER" for z in SR_SIZES for L in SR_ACTS)
    # (L2) a SLOWER on the same path = the in-run noise control tripped: the comparison cannot be trusted at any length
    sv = "NOT DECIDED" if trip else "SLOWER" if slow else "NOT DECIDED" if nd else "FASTER" if acts else "WITHIN NOISE"
    ab = {"BETTER": "better", "SLOWER": "SLOWER", "WITHIN NOISE": "wn", "NOT DECIDED": "nd"}
    wtxt = " | ".join(f"{z.upper()}: " + ", ".join(f"{L} {ab[words[(z, L)]]}" + ("" if L in SR_ACTS else " (same path)")
                                                    for L in SR_LENGTHS) for z in SR_SIZES)
    ms = lambda z, L: (f"{data[f'{z}-{L}']['p2_ms']:.0f}->{data[f'{z}-{L}']['arm_ms']:.0f}" if "p2_ms" in data[f"{z}-{L}"] else "-")   # noqa: E731
    ntxt = " | ".join(f"{z.upper()} " + ", ".join(f"{L}: {ms(z, L)}" for L in SR_LENGTHS) for z in SR_SIZES)
    head = (f"TTFT ON THE FOLLOW-UPS (P2 v {an}: a user turn of L tokens branching from a cached 16K / 128K context, 4 v 4 "
            f"starts a size, 2 counted rows a start and length; the 2B warm floor 3 %; where it acts: {', '.join(map(str, SR_ACTS))})")
    why = (f" (not decided: {', '.join(nd)})" if trip else f" (SLOWER at {', '.join(slow)})" if slow else f" (not decided: {', '.join(nd)})" if nd else
           " (BETTER beyond noise at 24-64 tokens at both sizes, no length slower)" if sv == "FASTER" else
           " (not BETTER at every length where it acts, none SLOWER)")
    det = []
    for z in SR_SIZES:
        for L in SR_LENGTHS:
            dd = data[f"{z}-{L}"]
            det.append(f"  {z} L{L} ({'acts' if L in SR_ACTS else 'same path'}): {words[(z, L)]}"
                       + (f" - TTFT P2 {dd['p2_ms']:.1f} -> {an} {dd['arm_ms']:.1f} ms ({100 * dd['change']:+.2f} %, noise "
                          f"{100 * dd['noise']:.2f} %), {dd['n'][0]} v {dd['n'][1]} starts" if "p2_ms" in dd else f" - {dd['n'][0]} v {dd['n'][1]} starts")
                       + f"; first token {ex_cell[(z, L)][0]}" + (f" ({ex_cell[(z, L)][1]})" if ex_cell[(z, L)][1] else "")
                       + f"; whole reply (INFO) {exn_cell[(z, L)][0]}"
                       + (f"; (info) round 0 (uncounted) TTFT P2 {1000 * mean(warm[(z, L, 'P')]):.0f} v {an} "
                          f"{1000 * mean(warm[(z, L, x)]):.0f} ms" if warm.get((z, L, "P")) and warm.get((z, L, x)) else ""))
    lines = [f"{head}: {sv}{why}" + (f"; left out: {', '.join(left)}" if left else "")
             + (f"; rows OFF PLAN (left out of their length): {'; '.join(offplan[:6])}" + (f" (+{len(offplan) - 6} more)" if len(offplan) > 6 else "")
                if offplan else "") + (f"; rows not answered on plan: {', '.join(short[:8])}" if short else "")] + det
    exl = ("PER FOLLOW-UP LENGTH (" + SR_LP_NOTE + "; 16K / 128K): "
           + ", ".join(f"{L} {ex_len[L]}" for L in SR_LENGTHS))
    nb = {a: f"{answers[a][0]}/{answers[a][1]}" for a in answers}
    flags = []
    wb, wx = answers["P"][1] - answers["P"][0], answers[x][1] - answers[x][0]
    if wx > wb:
        flags.append(f"{an} answered {wx} follow-up check(s) wrong, P2 {wb} (the needle answers are INFO)")
    for a_, nm_ in (("P", "P2"), (x, an)):   # (the arm's own rows off plan: a FLAG on the arm - its cache or its read differs)
        oa = [t_ for b_, t_ in offp if b_ == a_]
        if oa:
            flags.append(f"{nm_}: follow-up rows off plan (the planned part was not what the engine read): {'; '.join(oa[:3])}")
    info = f"TTFT ms P2->{an} (INFO, the counted rows' means): {ntxt}; NEEDLES P2 {nb['P']}, {an} {nb[x]}"
    data.update({"left": left, "offplan": offplan, "answers": answers, "by_length": ex_len, "speed": sv, "slow": slow, "nd": nd})
    return sv, ex_rows, ex_len, lines, info, wtxt, exl, data, flags


def fz_rows(o, g, tags):
    """(S1) {tag: {"fp": {(L, round): fp1}, "slots": N or None}} of the counted frozen starts whose every counted row answered on
    plan with a fingerprint, [left out (named)]"""
    gs = tup(g)
    out, left = {}, []
    for t in tags:
        if not (Path(o) / "englog" / f"{t}.englog").exists():
            continue
        ok, why = start_counts(gs, t)
        if not ok:
            left.append(f"{t} ({why})")
            continue
        recs = read_jsonl(Path(o) / "sr" / t / "rec.jsonl")
        c = cold_rec(recs)
        cnt = [r for r in recs if r.get("class") == "sr" and r.get("counted") and r.get("round") in SR_COUNTED_ROUNDS]
        good = [r for r in cnt if r.get("finish") != "error" and r.get("eng") and r.get("fp1") and r.get("on_plan")]
        if not c or c.get("finish") == "error" or len(good) != len(SR_LENGTHS) * len(SR_COUNTED_ROUNDS):
            left.append(f"{t} ({len(good)} of {len(SR_LENGTHS) * len(SR_COUNTED_ROUNDS)} counted rows answered on plan)")
            continue
        m = tuple(int(x) for x in SLOT_RE.findall(englog_text(o, t)))   # (every slot line of the slice: one per start in FX's)
        out[t] = {"fp": {(r["L"], r["round"]): r["fp1"] for r in good}, "slots": m or None}
    return out, left


def frozen_state(o, g, part):
    """(S1) (EXACT / NOT EXACT / NOT DECIDED, {L: verdict}, [lines], need_control) - the docstring's frozen-set rule"""
    tags = [t for t, _ in FZ_ORDER] + [FZ_CTL[0]]
    rows, left = fz_rows(o, g, tags)
    P = [t for t, a in FZ_ORDER if a == "P" and t in rows]
    R = [t for t, a in FZ_ORDER if a == "R" and t in rows]
    ctl = rows.get(FZ_CTL[0])
    keys = [(L, r) for L in SR_LENGTHS for r in SR_COUNTED_ROUNDS]
    per = {L: "NOT DECIDED" for L in SR_LENGTHS}
    head = "THE FROZEN SET (16K, the FX freeze: P2F x 2, PRF x 2, the negative control PNF when needed)"
    lft = f"; left out: {', '.join(left)}" if left else ""
    if len(P) < 2 or len(R) < 2:
        return "NOT DECIDED", per, [f"{head}: NOT DECIDED - {len(P)} P2F / {len(R)} PRF counted starts (want 2 a side){lft}"], False
    slots = {t: rows[t]["slots"] for t in P + R + ([FZ_CTL[0]] if ctl else [])}
    if None in slots.values() or len(set(slots.values())) != 1:
        return "NOT DECIDED", per, [f"{head}: NOT DECIDED - the expert-cache slot counts are not the same in every frozen start "
                                    f"({', '.join(f'{t} {list(s) if s else None}' for t, s in slots.items())}){lft}"], False
    p0 = rows[P[0]]["fp"]
    diffp = [f"L{L} r{r}" for L, r in keys if rows[P[1]]["fp"].get((L, r)) != p0.get((L, r))]
    if diffp:
        return "NOT DECIDED", per, [f"{head}: NOT DECIDED - P2F's own two starts differ ({', '.join(diffp[:8])}): the frozen form "
                                    f"does not repeat{lft}"], False
    diff = {L: [f"{t} r{r}" for t in R for r in SR_COUNTED_ROUNDS if rows[t]["fp"].get((L, r)) != p0.get((L, r))] for L in SR_LENGTHS}
    same_bad = [f"L{L} ({', '.join(diff[L])})" for L in SR_SAME if diff[L]]
    if same_bad:
        return "NOT DECIDED", per, [f"{head}: NOT DECIDED - PRF differs from P2F where both read the same path: {'; '.join(same_bad)} "
                                    f"(slots {list(list(slots.values())[0])}){lft}"], False
    for L in SR_SAME:
        per[L] = "EXACT"
    ne = [L for L in SR_ACTS if diff[L]]
    if ne:
        for L in SR_ACTS:
            per[L] = "NOT EXACT" if L in ne else "EXACT"
        return "NOT EXACT", per, [f"{head}: NOT EXACT at {', '.join(map(str, ne))} - PRF's first-token logprobs differ from P2F's "
                                  f"({'; '.join(f'L{L}: {diff[L][0]}' for L in ne)}); P2F repeats (2 of 2), the same path equal at "
                                  f"8 / 16 / 128 / 512, slots {list(list(slots.values())[0])} in every start{lft}"], False
    if not ctl:
        return "NOT DECIDED", per, [f"{head}: NOT DECIDED - PRF = P2F at every length (24-64 too): EXACT needs the negative control "
                                    f"(PNF, --short-read 0) to differ from P2F at 8 / 16, and it did not run{lft}"], True
    cd = [f"L{L} r{r}" for L in (8, 16) for r in SR_COUNTED_ROUNDS if ctl["fp"].get((L, r)) != p0.get((L, r))]
    if not cd:
        return "NOT DECIDED", per, [f"{head}: NOT DECIDED - the negative control (--short-read 0: 8 / 16 batched) reads 8 / 16 like "
                                    "P2F (the windows): the probe cannot tell the windows from the batched read, so PRF = P2F at "
                                    f"24-64 proves nothing{lft}"], False
    for L in SR_ACTS:
        per[L] = "EXACT"
    return "EXACT", per, [f"{head}: EXACT - PRF = P2F at every length and round (2 v 2 starts); P2F repeats; slots "
                          f"{list(list(slots.values())[0])} in every start; the negative control differs at {', '.join(cd)} (the probe "
                          f"sees a path change){lft}"], False


def cmd_fzneed(a):
    """(S1, the driver in the gap) prints "yes" when v6's frozen verdict waits on the negative control, else "no" """
    _v, _p, _l, need = frozen_state(a.outdir, read_gates(a.outdir), "v6")
    print("yes" if need else "no")
    return 0


def cmd_fzline(a):
    """(S1) a frozen start's line_ gate in place of the served fetch=2 line: no 'STRATA_ADAPT_FETCH=2' start line (the freeze
    turns the fetch tier off; armenv checks the key itself)"""
    t = Path(a.englog).read_text(errors="replace") if Path(a.englog).exists() else ""
    n2 = len(FETCH2_RE.findall(t))
    ok = bool(t) and n2 == 0
    line = f"{Path(a.englog).name}: " + ("no 'STRATA_ADAPT_FETCH=2' start line (the frozen form: the fetch tier off)" if ok else
                                         ("no engine log slice" if not t else f"{n2} 'STRATA_ADAPT_FETCH=2' start line(s): not the frozen form"))
    print(f"{line} -> {'PASS' if ok else 'FAIL'}")
    gate(a, "PASS" if ok else "FAIL", line[:300])
    return 0


def cmd_sread(a):
    g = read_gates(a.outdir)
    sv, exr, exl_, lines, info, wtxt, exl, _d, flags = sread_part(a.outdir, g, a.part)
    print("\n".join(lines))
    print(f"TTFT {sv} | {wtxt}")
    print(exl)
    print(info)
    for f in flags:
        print(f"FLAG {f}")
    return 0


# ------------------------------------------------------------------------------------------------ the exactness verdict
def exactness(g, part):
    """(EXACT / NOT EXACT / NOT DECIDED, line, [not exact], [not decided], [flags]) - the docstring's rule (2D's exact7 half)"""
    st = lambda k: g.get(k, ("MISSING", ""))[0]   # noqa: E731
    de = lambda k: g.get(k, ("", ""))[1]          # noqa: E731
    ne, nd, fl = [], [], []
    e7 = st("e7_arm")
    if e7 == "PASS":
        part_ok = f"exact7 7/7 vs the identity gate's reference ({de('e7_arm')[:80]})"
    else:
        part_ok = ""
        if e7 == "FAIL" and "slots MATCHED" in de("e7_arm"):
            c = st("e7_ctl")
            if c == "PASS":
                ne.append(f"exact7: {de('e7_arm')[:100]}; P2 reproduced the reference 7/7 in this gap (e7_ctl PASS)")
            elif c == "FAIL":
                nd.append(f"exact7 (the arm {de('e7_arm')[:80]}, but P2 did not reproduce the reference either: {de('e7_ctl')[:80]})")
                fl.append(f"exact7: P2 did not reproduce the identity gate's reference in this gap ({de('e7_ctl')[:120]})")
            else:
                nd.append(f"exact7 (the arm {de('e7_arm')[:80]}; the P2 control did not run: {c})")
        elif e7 == "FAIL":
            nd.append(f"exact7 (slots not MATCHED: {de('e7_arm')[:100]} - exact7 compares only at MATCHED slots)")
        else:
            nd.append(f"exact7 ({e7}: the arm's run not done or left out)")
    v = "NOT EXACT" if ne else "NOT DECIDED" if nd else "EXACT"
    line = (v + (f" - {'; '.join(ne)}" if ne else "") + (f"{' - ' if not ne else '; '}not decided: {'; '.join(nd)}" if nd else "")
            + (f" - {part_ok}" if v == "EXACT" else "") + (f" [{SHARE_PLAIN}]" if part == "v5" else ""))
    return v, line, ne, nd, fl


# ------------------------------------------------------------------------------------------------ the rules text
def rules_text():
    shas = "\n".join(f"  {p.relative_to(WS)} {sha(p, 16) if p.exists() else 'MISSING'}" for p in RULE_FILES)
    return (__doc__.strip() + "\n\nThe files this gate runs, imports or reads as configs, references and switch sources (sha256, "
            "first 16 hex, at the freeze):\n" + shas + "\n")


def cmd_rules(a):
    t = rules_text()
    Path(a.out).write_text(t)
    print(f"rules frozen: {a.out} sha {hashlib.sha256(t.encode()).hexdigest()[:12]}")
    return 0


# ------------------------------------------------------------------------------------------------ the decision
def gate_lines(o):
    p = Path(o) / "gates.txt"
    out = []
    for i, line in enumerate(p.read_text(errors="replace").splitlines() if p.exists() else []):
        k, _, rest = line.partition(" ")
        st, _, det = rest.partition(" ")
        out.append((i, k, st, det))
    return out


def gate_tag(k):
    """the step a gate belongs to: fatal_P1 -> P1, env_l217_e7 -> e7l217, sl_sS2 -> sS2 (2D's)"""
    t = k.split("_", 1)[1] if "_" in k else k
    return "e7" + t[:-3] if t.endswith("_e7") else t


def stop_scope(o, g):
    if g.get("kfail", ("", ""))[0] != "FAIL":
        return None
    gl = gate_lines(o)
    first = min((i for i, k, _, _ in gl if k in STOP_KEYS), default=None)
    gapend = min((i for i, k, _, _ in gl if k == "gapend" and (first is None or i > first)), default=len(gl))
    tags = set()
    for _, k, _, det in gl:
        m = re.search(r"during (\S+)", det) if k == "kstop" else re.search(r"after (\S+)", det) if k == "kfail" else None
        if m:
            tags.add(m.group(1).rstrip(".,;)"))
    last = {k: i for i, k, _, _ in gl}
    return first, tags, last, gapend


def required(part):
    return (REQUIRED + (REQUIRED_DEC if part in DECODE_PARTS else REQUIRED_V6 if part == "v6" else REQUIRED_V5)
            + (["acted_e7"] if part in ACTED_PARTS else [])
            + (["prev_first"] if part != "v1" else []))


def decide(o, part):
    """-> (checks, names, lines, result line, json, verdict lines)"""
    o = Path(o)
    g = read_gates(o)
    s = lambda k: g.get(k, ("MISSING", ""))[0]   # noqa: E731
    reasons, missing, flags = [], [], []
    gn, an, x = GATE_NAME[part], ARMNAME[part], LETTER[part]
    rp = o / "rules.txt"
    rsha = hashlib.sha256(rp.read_bytes()).hexdigest()[:12] if rp.exists() else "missing"
    if not rp.exists() or rp.read_text() != rules_text():
        flags.append(f"the rule text (or a file it names) differs from the one frozen at the gap's start (rules.txt {rsha})")
    pp = o / "part.txt"
    if pp.exists() and pp.read_text().strip() != part:
        flags.append(f"part.txt says {pp.read_text().strip()!r}, decide was asked for {part!r}")
    sc = stop_scope(o, g)
    seen_stop = []

    def at_stop(k):
        if not sc:
            return False
        i = sc[2].get(k, -1)
        return ((sc[0] is not None and sc[0] <= i < sc[3])
                or (k.startswith(START_FAIL + START_VOID) and gate_tag(k) in sc[1] and i < sc[3]))
    req = required(part)
    for k in req:
        if s(k) == "MISSING":
            missing.append(k)
        elif s(k) != "PASS" and at_stop(k):
            seen_stop.append(f"{k} {s(k)}")
        elif s(k) != "PASS" and NO_ENGINE_RE.search(g[k][1]):
            missing.append(f"{k} (left out: {g[k][1][:100]})")
        elif s(k) in ("NOT-DECIDED", "SKIP", "NOTRUN"):
            missing.append(f"{k} ({s(k)}: {g[k][1][:140]})")
        elif s(k) != "PASS":
            reasons.append((k, f"{k}: {s(k)} {g[k][1]}".strip()[:300]))
    for k in sorted(g):
        if is_info(k) or k in req or k in EXACT_KEYS or k.startswith("sl_"):
            continue
        bad = (k.startswith(START_FAIL) and s(k) != "PASS") or (k.startswith(START_VOID) and s(k) == "FAIL")
        if bad and at_stop(k):
            seen_stop.append(f"{k} {s(k)}")
        elif k.startswith("line_") and s(k) != "PASS" and f"env_{gate_tag(k)}" not in g:
            missing.append(f"{k} (left out: the start never served - no env check ran)")
        elif k.startswith(START_FAIL) and s(k) != "PASS" and NO_ENGINE_RE.search(g[k][1]):
            missing.append(f"{k} (left out: {g[k][1][:100]})")
        elif k.startswith(START_FAIL) and s(k) != "PASS":
            reasons.append((k, f"{k}: {g[k][0]} {g[k][1]}"[:300]))
        elif k.startswith(START_VOID) and s(k) == "FAIL":
            missing.append(f"{k} (left out: {g[k][1][:120]})")
    for k in sorted(g):   # (S1) v6's frozen lossless checks: a FAIL = FAIL (only the frozen configs that served write one)
        if k.startswith("lossless_F") and s(k) == "FAIL" and not at_stop(k):
            reasons.append((k, f"{k}: {s(k)} {g[k][1]}"[:300]))
    stopped = []
    if s("kfail") == "FAIL":
        stopped.append(f"a kernel error / kernel check failure stopped the gap ({g['kfail'][1][:160]}"
                       + (f"; {g['kstop'][1][:100]}" if "kstop" in g else "") + ")"
                       + (f"; seen at the stop (not judged as the arm's): {', '.join(seen_stop)}" if seen_stop else ""))
    if s("priority") == "FAIL":
        stopped.append(f"the priority rule stopped the gap ({g['priority'][1][:160]})")
    if s("kcheck_after") == "FAIL":
        stopped.append(f"the kernel check after the gap failed ({g['kcheck_after'][1][:160]}); kwatch not cleared")
    for k, (s_, d_) in sorted(g.items()):
        if k.startswith("priority_") and k != "priority_override" and s_ == "INFO":
            flags.append(f"the priority check could not read the watch state ({k}): {d_[:120]}")
    stags = tuple(sc[1]) if sc else ()
    slv, sll = startlines_all(o, g, part, stags)
    if slv == "FAIL":
        reasons.append(("startlines_all", sll[:300]))
    elif slv != "PASS":
        missing.append(f"startlines_all ({sll[:140]})")
    gx = dict(g)
    for k in EXACT_KEYS:
        if k in gx and at_stop(k):
            seen_stop.append(f"{k} {s(k)}")
            gx.pop(k)
    ex, exl, ex_ne, ex_nd, ex_fl = exactness(gx, part)
    flags += ex_fl
    arm_flags = []
    ne_txt = ""
    if part in DECODE_PARTS:
        adv, adl = admissions(o, g, part)
        if adv != "PASS":
            missing.append(f"admits ({adl[:140]})")
        sv, sl_lines, sd = decode_line(o, g, part)
        speed_rows = {"decode": sv}
        if sd.get("flag"):
            flags.append(f"decode: {sd['flag']}")
            arm_flags.append(sd["flag"])
        v_speed = f"DECODE {sv} ({slope_words(sd)})"
        info_line = work_line(o, g, part)
        v_info = info_line[:200] + ("..." if len(info_line) > 200 else "")
        v_notm = PROMPTS_LINE
        speed_ok = sv == "FASTER"
        speed_slow = ["DECODE"] if sv == "SLOWER" else []
        speed_nd = ["decode"] if sv == "NOT DECIDED" else []
        speed_wn = ["DECODE"] if sv == "WITHIN NOISE" else []
        detail = sl_lines + [f"FETCH ADMISSIONS (each counted decode start must admit, both arms): {adv} - {adl}"[:900],
                              f"  (info) {info_line}"[:1600]]
        res_speed = {"decode": {"verdict": sv, **{k: v for k, v in sd.items() if k != "starts"}}}
        fast_txt = "FASTER AT EVERY SLOPE (2.3 / 3.03 / 4.2)"
    elif part == "v6":
        sv, exr_served, exlen_served, srl, sinfo, wtxt, exl6, sd, sfl = sread_part(o, g, part)
        exr, exlen, fzl, _need = frozen_state(o, g, part)   # (S1) the frozen set decides; the served LP is INFO
        flags += sfl
        arm_flags += [f for f in sfl if f.startswith(an)]
        e7v = ex
        ne_len = [str(L) for L, v in exlen.items() if v == "NOT EXACT"]
        nd_len = [str(L) for L, v in exlen.items() if v == "NOT DECIDED"]
        exl6 = ("FROZEN 16K (P2F v PRF, the FX freeze): " + ", ".join(f"{L} {v}" for L, v in exlen.items()) + "; the served set's LP (INFO): "
                + ", ".join(f"{L} {v}" for L, v in exlen_served.items()))
        ex = "NOT EXACT" if (e7v == "NOT EXACT" or exr == "NOT EXACT") else "NOT DECIDED" if (e7v == "NOT DECIDED" or exr == "NOT DECIDED") else "EXACT"
        ne_txt = (" (" + "; ".join(([f"at the follow-ups of {', '.join(ne_len)} tokens"] if ne_len else []) + (["exact7"] if e7v == "NOT EXACT" else []))
                  + f") - the TTFT numbers are INFO; {SR_NLL}")
        exl = (f"{ex} - exact7 part: {exl}"[:170] + f"; {exl6}" + (f"; not decided: the follow-ups of {', '.join(nd_len)} tokens" if nd_len else "")
               + ("; NOT EXACT = not adoptable under 2D's bit-exact rule (no rounding-level rule here: " + SR_NLL + ")" if ex == "NOT EXACT" else ""))
        speed_rows = {"follow-ups": sv}
        v_speed = f"TTFT {sv} | {wtxt}"
        v_info = sinfo[:700]
        v_notm = SR_LINE
        speed_ok = sv == "FASTER"
        speed_slow = [f"THE FOLLOW-UPS OF {', '.join(sd['slow'])}"] if sv == "SLOWER" else []
        speed_nd = ["follow-ups"] if sv == "NOT DECIDED" else []
        speed_wn = ["THE FOLLOW-UPS"] if sv == "WITHIN NOISE" else []
        detail = srl + fzl + [f"  (info) the served set's per-length LP check (P2's 4 starts its own control): {exr_served}"]
        res_speed = {"followups": sd, "frozen": {"verdict": exr, "by_length": exlen, "line": fzl[0]}}
        fast_txt = "FASTER ON THE 17-64-TOKEN FOLLOW-UPS (NO LENGTH SLOWER)"
    else:
        cv, cl_, cd = cold_16k(o, tup(g), part)
        shv, shl, shd, shsave, shflag = short_part(o, g, part)
        wl, wfl = warm_info(o, g, part)
        nl, nshort, ncnt, nflag = needles(o, g, part)
        flags += wfl
        arm_flags += [f for f in wfl if f" on {an}:" in f]
        if shflag:
            flags.append(f"short: {shflag}")
        if nflag:
            flags.append(f"needles: {nflag}")
            arm_flags.append(nflag)
        speed_rows = {"short": shv, "cold 16k": cv}
        v_speed = f"SHORT {shv} | COLD 16K {cv}"
        v_info = nshort
        v_notm = DECODE_LINE
        speed_ok = shv == "FASTER" and cv in ("FASTER", "WITHIN NOISE")
        speed_slow = [n.upper() for n, v in speed_rows.items() if v == "SLOWER"]
        speed_nd = [n for n, v in speed_rows.items() if v == "NOT DECIDED"]
        speed_wn = ["SHORT"] if shv == "WITHIN NOISE" else []
        detail = [shl, f"  {shsave}", cl_, wl, nl]
        res_speed = {"short": {"verdict": shv, **shd, "save": shsave}, "cold16k": {"verdict": cv, **cd}, "needles": ncnt}
        fast_txt = "FASTER AT THE SHORT PROMPTS (COLD 16K NOT SLOWER)"
    checks = "FAIL" if reasons else "INCOMPLETE" if (missing or stopped) else "PASS"
    names = ([k for k, _ in reasons] if checks == "FAIL" else
             (["stopped"] if stopped else []) + [m.split(" (")[0] for m in missing] if checks == "INCOMPLETE" else [])
    nd_all = list(dict.fromkeys(names + (["exactness"] if ex == "NOT DECIDED" else []) + speed_nd)) if checks != "FAIL" else []
    if checks == "FAIL":
        nd_ = [m_.split(" (")[0] for m_ in missing] + (["exactness"] if ex == "NOT DECIDED" else []) + speed_nd
        stage = (f"{gn} FAIL ({', '.join(dict.fromkeys(names))})" + (" - and the gap was STOPPED" if stopped else "")
                 + (f"; also not decided: {', '.join(dict.fromkeys(nd_))}" if nd_ else ""))
        adopt = "NO (a check failed)"
    elif ex == "NOT EXACT":
        rest = [n_ for n_ in nd_all if n_ != "exactness"]
        stage = f"{gn} {an}: NOT ADOPTABLE - NOT EXACT{ne_txt}" + (f" - and not decided: {', '.join(rest)}" if rest else "")
        adopt = "NO (not exact)"
    elif speed_slow:
        stage = f"{gn} {an}: NOT ADOPTABLE - SLOWER AT {', '.join(speed_slow)}" + (f" - and not decided: {', '.join(nd_all)}" if nd_all else "")
        adopt = "NO (slower)"
    elif nd_all:
        stage = f"{gn} NOT DECIDED ({', '.join(nd_all)})"
        adopt = "NOT DECIDED"
    elif speed_ok and not arm_flags:
        stage = f"{gn} {an}: ADOPTABLE - EXACT, {fast_txt} (a proposal: Karl decides; nothing switches)"
        adopt = "YES (a proposal)"
    elif speed_ok:
        stage = f"{gn} {an}: NOT ADOPTABLE AS MEASURED - EXACT and FASTER, but a FLAG on {an}: {arm_flags[0][:120]}"
        adopt = "NO (a FLAG on the arm: for review)"
    else:
        stage = (f"{gn} {an}: NOT ADOPTABLE - WITHIN NOISE AT {', '.join(speed_wn) or 'THE MEASURED ROWS'} (EXACT; the strict rule "
                 "wants faster beyond noise)")
        adopt = "NO (within noise)"
    ch = ", ".join([f"{k}={v if v is not None else 'unset'}" for k, v in CHANGE[part].items()]
                   + [f"the engine argument {k} {v}" for k, v in ARG_CHANGE.get(part, {}).items()])
    v_ex = f"EXACTNESS {exl}"[:900] + f" | {EXACT_BASIS}"
    head = [f"v0.2.17 PORT GATE {gn} (work/r26/gate-0217s2d-v6stage/gap-gate0217s2d.sh {part}; rules gate0217s2d_rules.py, frozen {rsha}): "
            f"{an} = P2 with {ch} (the only change) vs P2 (r26-port0217-s2.json on engine-r26p0217s2); one arm on its own - "
            "nothing switches",
            f"VERDICT: {stage}",
            f"ADOPTABLE: {adopt}",
            v_ex] + detail + [v_notm, f"START LINES AND THE PART'S KEYS ON EVERY COUNTED START: {slv} - {sll[:400]}"]
    head += [f"STOPPED: {z}; the daily was brought back (see result.txt)" for z in stopped]
    body = [f"{gn} CHECKS (the build / config / pin / reference checks, the start gates, the start lines, lossless, lost answers"
            + (", the admissions and continuations" if part in DECODE_PARTS else "") + f"): {checks}"]
    body += [f"  - {r}" for _, r in reasons] + [f"  - not run / not decided / left out: {m_}" for m_ in missing]
    for k in INFO_KEYS:
        if k in g:
            body.append(f"  (info) {k}: {g[k][0]} {g[k][1]}"[:700])
    for k in ("e7_arm", "e7_ctl", "guards", "acted_e7", "admits", "cont_P", "cont_X"):
        if k in g:
            body.append(f"  ({'exactness' if k.startswith(('e7', 'guards', 'acted')) else 'decode'}) {k}: {g[k][0]} {g[k][1]}"[:600])
    for k in sorted(g):
        if k.startswith(("pcie_", "skip_", "info_swap_")):
            body.append(f"  (info) {k}: {g[k][1][:160]}")
    body += [f"FLAG {f}" for f in flags]
    body.append("NOT COVERED here: the defaults together (each is judged alone against P2), the other side of each (decode for "
                "the share, prompts for the decode defaults), long40 - all go to the final port-vs-daily comparison on exactly "
                "the served config (Karl 11-19); KV host DMA / KV prefetch (2D on v0.2.16) and the other pinned defaults.")
    nxt_part = f"2D-v17-{int(part[1]) + 1}" if part != "v6" else None
    nxt = ("Karl decides whether to adopt it; then the final port-vs-daily comparison on exactly the served config (Karl 11-19)"
           if adopt.startswith("YES") else (f"{nxt_part} is next on its own .ready" if nxt_part else
                                            "2D-v17 is complete: the verdicts of the six go to Karl") + "; Karl decides")
    body.append(f"NEXT: {nxt}. Nothing switches (8080 stays the daily); every line here is a measurement reported to Karl.")
    rl = f"{stage} | EXACTNESS {ex} | {v_speed} | {v_info}"
    res = {"rules_sha": rsha, "part": part, "gate": gn, "arm": an, "change": dict(CHANGE[part], **ARG_CHANGE.get(part, {})),
           "verdict": stage, "adoptable": adopt,
           "checks": checks, "names": names, "reasons": [r for _, r in reasons], "missing": missing, "stopped": stopped,
           "seen_at_the_stop": seen_stop, "exactness": {"verdict": ex, "line": exl, "not_exact": ex_ne, "not_decided": ex_nd},
           "speed": speed_rows, **res_speed, "startlines": {"verdict": slv, "why": sll}, "flags": flags, "result_line": rl}
    verdict = [stage, f"EXACTNESS {exl}"[:760] + f" | {EXACT_BASIS}", v_speed, v_info, v_notm, NEXT_LINE]
    return checks, names, head + body, rl, res, verdict


def cmd_decide(a):
    o = Path(a.outdir)
    checks, names, lines, rl, res, verdict = decide(o, a.part)
    txt = "\n".join(lines) + "\n"
    (o / "decision.txt").write_text(txt)
    (o / "decision.json").write_text(json.dumps(res, indent=1, default=str) + "\n")
    (o / "verdict.txt").write_text("\n".join(verdict) + "\n")
    (o / "result-line.txt").write_text(rl + "\n")
    if not a.quiet:
        print(txt, end="")
    return 0


# ------------------------------------------------------------------------------------------------ selftest
def fake_start(o, tag, tpw, f=1.0, wd=0.0, runs=6, slope_true=3.03, delta=0.0):
    """(2B's) stage 1's synthetic decode start in the real stats-line form (OUTDIR/req/TAG/engine.out)"""
    p = Path(o, "req", tag)
    p.mkdir(parents=True, exist_ok=True)
    lines = []
    for k in range(runs):
        w = 400 + 7 * k
        gen = round(tpw * w)
        msw = (10.38 + slope_true * gen / w) * f + delta
        width = 4.3745 + 0.832 * (gen / w - 3.5118) + wd
        dr = round((width - 1) * w)
        lines.append(f"strata serve: prompt 137 tokens = 0 reused + 137 read in 500 ms (274.0 tok/s), {gen} generated in "
                     f"{round(msw * w)} ms (160.0 tok/s), drafts accepted {gen - w} of {dr}, 1 checkpoints, {w} windows, "
                     f"{dr / w:.2f} drafts per window")
    (p / "engine.out").write_text("\n".join(lines) + "\n")


def client_start(o, sub, tag, size=None, short=False, **fs):
    """(2B's) a start's records made by THE REAL CLIENT (prompt_client.run) against its fake server: OUTDIR/SUB/TAG"""
    C = pc()
    d = Path(o, sub, tag)
    d.mkdir(parents=True, exist_ok=True)
    el = d.parent / f"{tag}.elog"
    el.write_text("")
    with contextlib.redirect_stdout(io.StringIO()):
        rc = C.run("http://127.0.0.1:1", str(d), size, "m", str(el), 0, post=C.FakeServer(str(el), **fs), wait_s=1, settle_s=0,
                   short=short)
    return rc


def selftest(scratch):
    root = Path(scratch)
    shutil.rmtree(root, ignore_errors=True)
    root.mkdir(parents=True)
    R = r24()
    fails, n = [], [0]

    def check(name, cond, txt=""):
        n[0] += 1
        print(f"{'ok  ' if cond else 'FAIL'} {name}")
        if not cond:
            fails.append(name)
            print("     " + str(txt).replace("\n", "\n     ")[:2000])

    def quiet(fn, *x, **kw):
        with contextlib.redirect_stdout(io.StringIO()):
            return fn(*x, **kw)
    gf = root / "g.txt"

    def ns(**kw):
        return argparse.Namespace(gate="t", gates=str(gf), **kw)

    def last():
        return gf.read_text().splitlines()[-1] if gf.exists() else ""
    # 1. GATE 2B'S REAL STORED GATE (results/r25/gate-0216s2b) through this file's copies of its rules: the same numbers
    g2b = read_gates(S2B_OUT)
    dv, dl, dd = decode_line(S2B_OUT, g2b, "v1", ("B1", "B4", "B5", "B8"), ("P2", "P3", "P6", "P7"), "B", "P2")
    ps = {round(p["slope"], 2): p for p in dd.get("per_slope", [])}
    check("2B's stored decode (B = the daily vs P2, results/r25/gate-0216s2b) -> SLOWER at every slope: 166.89 -> 161.46 / "
          "161.84 / 162.45 (-3.25 / -3.02 / -2.66 %), raw 166.89 -> 163.46 (2B's published numbers)",
          dv == "SLOWER" and f"{ps[2.3]['base']:.2f}" == "166.89" and f"{ps[2.3]['arm']:.2f}" == "161.46"
          and f"{ps[3.03]['arm']:.2f}" == "161.84" and f"{ps[4.2]['arm']:.2f}" == "162.45"
          and [ps[x_]["word"] for x_ in (2.3, 3.03, 4.2)] == ["SLOWER"] * 3 and "raw tok/s 166.89 -> 163.46" in dl[2], dl[:3])
    shv, shl, _sd, _ss, _sf = short_part(S2B_OUT, g2b, "v5", "B", "P", SH_PASSES, "P2")
    check("2B's stored short prompts (B vs P2): TTFT 434.2 -> 431.6 ms (-0.6 %) -> WITHIN NOISE (2B: at least as fast; not FASTER)",
          shv == "WITHIN NOISE" and "434.2 -> P2 431.6 ms" in shl, shl[:400])
    cv, cln, cd = cold_16k(S2B_OUT, tup(g2b), "v5", "B", "P", 3, "P2")
    check("2B's stored cold 16K (B vs P2, 3 v 3): 4,326 -> 4,423 tok/s (+2.23 %), TTFT 3.74 -> 3.66 s - 2B's numbers through "
          "2D's cold rule (the 2-measure FASTER)", "B 4,326 -> P2 4,423 (+2.23 %" in cln and "TTFT B 3.74 -> P2 3.66 s" in cln
          and cv in ("FASTER", "WITHIN NOISE"), cln[:400])
    # 2. r24: the adjusted part at slope 3.03 = r24_rules.compare_adjusted on GBAL's stored starts (2B's check)
    gb = WS / "results/r24/gaps/GBAL"
    tb, tx = ["FB1", "FB2", "FB3", "FB4"], ["FL1", "FL2", "FL3", "FL4"]
    gg = {f"env_{t}": "PASS" for t in tb + tx}
    ref = R.compare_adjusted(str(gb), gg, {"metric": "adj_tok_s", "base_tags": tb, "arm_tags": tx}, 4)
    B, _ = dec_rows(gb, tup(gg), tb)
    X, _ = dec_rows(gb, tup(gg), tx)
    mine = adj_at(B, X, 3.03)
    check(f"GBAL FB vs FL (stored): adjusted {mine['base']:.3f} -> {mine['arm']:.3f} = r24's compare_adjusted",
          abs(mine["base"] - ref["adjusted"]["base"]) < 1e-9 and abs(mine["arm"] - ref["adjusted"]["arm"]) < 1e-9
          and abs(mine["noise"] - ref["adjusted"]["noise"]) < 1e-12 and mine["verdict"] == ref["adjusted"]["verdict"], (mine, ref.get("adjusted")))
    # 3. the decode line on synthetic starts: the strict FASTER rule
    bt, xt = dec_tags("v1")
    check("the decode order: P1 L2 L3 P4 P5 L6 L7 P8 (2B's order, P2 for B and the arm for P)", dec_order("v1") == ["P1", "L2", "L3", "P4", "P5", "L6", "L7", "P8"]
          and bt == ["P1", "P4", "P5", "P8"] and dec_order("v4")[1] == "D2", dec_order("v1"))

    def dec_dir(name, b_args, x_args, left=(), part="v1"):
        o = root / name
        b_, x_ = dec_tags(part)
        for i, t in enumerate(b_):
            fake_start(o, t, **b_args[i])
        for i, t in enumerate(x_):
            fake_start(o, t, **x_args[i])
        g = {f"env_{t}": ("PASS", "") for t in b_ + x_}
        for t in left:
            g[f"swap_{t}"] = ("FAIL", "synthetic")
        return o, g
    eq = [dict(tpw=x_) for x_ in (3.50, 3.52, 3.48, 3.51)]
    o, g = dec_dir("d-same", eq, eq)
    dv, dl, dd = decode_line(o, g, "v1")
    check("decode: the arm = P2 -> WITHIN NOISE at every slope (not FASTER)", dv == "WITHIN NOISE"
          and [p["word"] for p in dd["per_slope"]] == ["WITHIN NOISE"] * 3, dl)
    o, g = dec_dir("d-fast", eq, [dict(x_, f=0.98) for x_ in eq])
    dv, dl, dd = decode_line(o, g, "v1")
    check("decode: the arm 2 % faster per window -> FASTER (BETTER at every slope), the looser form holds (INFO)", dv == "FASTER"
          and all(p["word"] == "BETTER" for p in dd["per_slope"]) and dd["loose"] is True and "looser form" in dl[1], dl)
    o, g = dec_dir("d-slow", eq, [dict(x_, f=1.02) for x_ in eq])
    dv, dl, dd = decode_line(o, g, "v1")
    check("decode: the arm 2 % slower -> SLOWER at every slope", dv == "SLOWER" and all(p["word"] == "SLOWER" for p in dd["per_slope"]), dl)
    bb = [dict(tpw=3.50)] * 4
    o, g = dec_dir("d-slope", bb, [dict(tpw=3.55, delta=0.07)] * 4)
    dv, dl, dd = decode_line(o, g, "v1")
    check("decode: SLOWER at 2.3, not at 3.03 / 4.2 -> NOT DECIDED (the verdict depends on the slope)",
          dv == "NOT DECIDED" and "depends on the slope" in dl[0] and dd["per_slope"][0]["word"] == "SLOWER", dl)
    o, g = dec_dir("d-part", bb, [dict(tpw=3.55, delta=-0.06)] * 4)
    dv, dl, dd = decode_line(o, g, "v1")
    words = [p["word"] for p in dd["per_slope"]]
    check("decode: BETTER at some slopes only, none SLOWER -> WITHIN NOISE (the strict rule wants all three)",
          dv == "WITHIN NOISE" and "SLOWER" not in words and "BETTER" in words and words != ["BETTER"] * 3, (words, dl[0]))
    o, g = dec_dir("d-acc", eq, [dict(tpw=x_ * 1.06) for x_ in (3.50, 3.52, 3.48, 3.51)])
    dv, dl, dd = decode_line(o, g, "v1")
    check("decode: the arm's acceptance +6 % -> NOT DECIDED (the acceptance guard)", dv == "NOT DECIDED" and "acceptance guard tripped" in dl[0], dl)
    o, g = dec_dir("d-width", eq, [dict(x_, wd=0.05, f=0.95) for x_ in eq])
    dv, dl, dd = decode_line(o, g, "v1")
    check("decode: the width mix beyond its guard -> JUDGED ON RAW tok/s (5 % faster: FASTER)", "JUDGED ON RAW" in dl[0] and dv == "FASTER", dl)
    o, g = dec_dir("d-left", eq, eq, left=("L6",))
    dv, dl, dd = decode_line(o, g, "v1")
    check("decode: one arm start left out (swap_L6) -> NOT DECIDED (3 of 4), named", dv == "NOT DECIDED" and "L6 (swap_L6 FAIL)" in dl[0], dl)
    # 4. the configs and the pins (the real s2 files, read only; every part's configs made into scratch)
    for p_ in PARTS:
        cf = root / f"configs-{p_}"
        rc_ = quiet(mk().cmd_make, argparse.Namespace(outdir=str(cf), part=p_, log_dir=str(root / "logs"), src_s2a=None, src_s2=None,
                                                      no_sha=True, gate=None, gates=None))
        quiet(cmd_pins, ns(config=str(cf / "P2.json"), part=None))
        ok1 = last().startswith("t PASS")
        quiet(cmd_pins, ns(config=str(cf / "P2H.json"), part=None))
        ok2 = last().startswith("t PASS")
        quiet(cmd_pins, ns(config=str(cf / f"{ARMNAME[p_]}.json"), part=p_))
        ok3 = last().startswith("t PASS")
        quiet(cmd_pins, ns(config=str(cf / f"{ARMNAME[p_]}H.json"), part=p_))
        ok4 = last().startswith("t PASS")
        quiet(cmd_pins, ns(config=str(cf / f"{ARMNAME[p_]}.json"), part=None))
        no5 = last().startswith("t FAIL")
        check(f"configs {p_}: make + check OK; P2 / P2H carry PINS3; {ARMNAME[p_]} / {ARMNAME[p_]}H carry them with the part's "
              f"one exception; the arm without --part -> FAIL", rc_ == 0 and ok1 and ok2 and ok3 and ok4 and no5, last())
    quiet(cmd_pins, ns(config=str(S2), part=None))
    check("pins: r26-port0217-s2.json carries every PINS3 pin and key -> PASS", last().startswith("t PASS"), last())
    cf = root / "configs-v5"
    ps_ = json.loads((cf / "PS.json").read_text())
    check("v5's arm: no STRATA_PREFILL_CPU_SHARE / _MAX / _AUTO; P2 has 0.4 / 1792 / 0", not any(k in ps_["env"] for k in SHARE_KEYS)
          and [json.loads((cf / "P2.json").read_text())["env"].get(k) for k in SHARE_KEYS] == ["0.4", "1792", "0"], ps_["env"].keys())
    bad = dict(ps_, env=dict(ps_["env"], STRATA_PREFILL_CPU_SHARE_MAX="1792"))
    (root / "ps-max.json").write_text(json.dumps(bad))
    quiet(cmd_pins, ns(config=str(root / "ps-max.json"), part="v5"))
    check("pins (v5): the explicit MAX left on the arm (the link rule would not take its limit) -> FAIL naming it",
          last().startswith("t FAIL") and "STRATA_PREFILL_CPU_SHARE_MAX=1792 (want unset" in last(), last())
    cf1 = root / "configs-v1"
    arm = json.loads((cf1 / "PL.json").read_text())
    arm["env"]["STRATA_EXP_MODE"] = "8"
    (cf1 / "PL.json").write_text(json.dumps(arm, indent=1) + "\n")
    rcx = quiet(mk().cmd_check, argparse.Namespace(outdir=str(cf1), no_sha=True, gate=None, gates=None))
    check("configs: a second v0.2.17 key changed on v1's arm -> CONFIG CHECK FAILED (the only change)", rcx == 1)
    # 5. armenv on fake /proc readings
    cf3 = root / "configs-v3"
    pe = json.loads((cf3 / "PE.json").read_text())
    me = root / "mock-env.json"

    def armenv_rc(penv, eenv=None, cfgn="PE.json", dump=None):
        c_ = json.loads((cf3 / cfgn).read_text())
        me.write_text(json.dumps({"procs": [{"pid": 7, "env": eenv or c_["env"], "sha12": "abcdefabcdef", "parent_env": penv,
                                             "parent_argv": ["python", c_["server"], "--config", str(cf3 / cfgn)]}]}))
        return quiet(cmd_armenv, argparse.Namespace(exe="/x/strata", config=str(cf3 / cfgn), sha="abcdefabcdef", dump=dump,
                                                    mock_env=str(me), gate=None, gates=None))
    dump = root / "PE.env.json"
    rc0 = armenv_rc(dict(pe["env"]), dump=str(dump))
    rc1 = armenv_rc(dict(pe["env"], STRATA_EXP_MODE="0"))
    p2e = json.loads((cf3 / "P2.json").read_text())["env"]
    rc2 = armenv_rc(dict(p2e, STRATA_PREFILL_CPU_SHARE="auto"), eenv=dict(p2e), cfgn="P2.json")
    check("armenv: PE as configured -> 0 (the dump has EXP_MODE 8); its server with EXP_MODE 0 -> 1; a share key behind P2's "
          "config -> 1", rc0 == 0 and rc1 == 1 and rc2 == 1 and json.loads(dump.read_text())["procs"][0]["server"]["STRATA_EXP_MODE"] == "8")
    # 6. the start lines (synthetic), per part and letter
    five = "".join(x_ + "\n" for x_ in ru().BASE_PRESENT)

    def envdump(name, env):
        p = root / f"{name}.env.json"
        p.write_text(json.dumps({"procs": [{"pid": 1, "sha12": "x", "engine": env, "server": env}]}))
        return str(p)
    base_env = dict(STRATA_GR_FORK="0", STRATA_PREFILL_V2="1")
    dP1 = envdump("p-v1", dict(base_env, STRATA_L2_PF="0"))
    dL = envdump("l-v1", dict(base_env, STRATA_L2_PF="1"))
    l2 = f"strata: {L2PF_LINE} while the window waits for CPU experts (largest layer 12.0 MiB)\n"
    r = [arm_lines_state([five + l2], dL, "L", "v1")[0], arm_lines_state([five], dL, "L", "v1")[0],
         arm_lines_state([five + l2], dP1, "P", "v1")[0], arm_lines_state([five], dP1, "P", "v1")[0],
         arm_lines_state([five + l2], dP1, "L", "v1")[0]]
    check("startlines v1: PL with the L2_PF line ok; PL without it not; P2 with it not; P2 without it ok; PL's env with L2_PF=0 not",
          r == [True, False, False, True, False], r)
    sh_def = f"prefill: {SHARE_DEFAULT_LINE} 3072 tokens (the idle CPU ...)\n"
    sh_rule = f"prefill: {SHARE_RULE_LINE} 52.1 GB/s and 20000 of 24576 experts are not on it ...\n"
    dS = envdump("s-v5", dict(base_env))
    dP5 = envdump("p-v5", dict(base_env, STRATA_PREFILL_CPU_SHARE="0.4", STRATA_PREFILL_CPU_SHARE_MAX="1792", STRATA_PREFILL_CPU_SHARE_AUTO="0"))
    r = [arm_lines_state([five + sh_def + sh_rule], dS, "S", "v5"), arm_lines_state([five + sh_def], dS, "S", "v5"),
         arm_lines_state([five], dP5, "P", "v5"), arm_lines_state([five + sh_def], dP5, "P", "v5"),
         arm_lines_state([five + sh_def + sh_rule], dP5, "S", "v5")]
    check("startlines v5: PS with both share lines ok (its limit 3072 named); without the rule line not; P2 with no default line "
          "ok; P2 with one not; PS's env with the explicit share not",
          [x_[0] for x_ in r] == [True, False, True, False, False] and "its limit 3072 tokens" in r[0][1], r)
    ok_, l_ = startlines_state([five], dS)
    ok2_, l2_ = startlines_state([five.replace("v2 kernels", "vX kernels")], dS)
    check("startlines: 2B's rule - all five + the fork off from the dump -> ok; without the v2 line -> not", ok_ and not ok2_ and "missing" in l2_, l2_)
    # 7. the window rule (gate 2B's cases on the verbatim rule) and its source
    wst = root / "ww.json"
    wst.write_text("[]")
    cases = [("2026-11-20 09:00", 105, True), ("2026-11-20 16:20", 105, False), ("2026-11-21 10:00", 105, False),
             ("2026-11-20 06:30", 30, False), ("2026-11-20 16:15", 105, True), ("2026-11-20 16:25", 95, True)]
    res_w = [window_ok(m, dt.datetime.strptime(t_, "%Y-%m-%d %H:%M"), {"WORKWIN_NOW": t_, "WORKWIN_STATE": str(wst)})[0] for t_, m, _ in cases]
    check("window: Fri 09:00 +105 ok; Fri 16:20 +105 no; Sat no; 06:30 no; Fri 16:15 +105 ok; Fri 16:25 +95 ok", res_w == [x_ for _, _, x_ in cases], res_w)
    a2b = RULES_2B.read_text()
    w0 = a2b.index("# (Karl 11-19 22:30")
    w1 = a2b.index("# ----", w0)
    check("window: gate 2B's comment block, KARL_NIGHT_1119, window_ok and cmd_window, VERBATIM in this file",
          a2b[w0:w1] in Path(__file__).read_text(), a2b[w0:w0 + 80])
    # 8. the client, the references, the plans (the real files)
    okc, lc = client_state(PC)
    check("client: prompt_client.py = 2B's reviewed client byte for byte (0df9e38709ce)", okc, lc)
    (ok_r, lr), lab = refs_state(root / "configs-v1" / "P2H.json", ENGINE_SHA)
    (ok_r2, lr2), _ = refs_state(root / "configs-v1" / "P2H.json", "000000000000")
    pbad = json.loads((root / "configs-v2" / "P2H.json").read_text())
    pbad["args"] = [x_ if x_ != "131072" else "262144" for x_ in pbad["args"]]
    (root / "p2h-bad.json").write_text(json.dumps(pbad))
    (ok_r3, lr3), _ = refs_state(root / "p2h-bad.json", ENGINE_SHA)
    check("refs: the identity gate's real e7ref.json + its 7 stored outputs + its stored P2H = this gate's P2H -> OK (label "
          "g17id11201025-p217a); another binary -> FAILED; a P2H at another context -> FAILED naming args",
          ok_r and lab == "g17id11201025-p217a" and not ok_r2 and "engine_sha" in lr2 and not ok_r3 and "['args']" in lr3, (lr, lr2, lr3))
    okp, lp = promptplan_state(root / "promptplan.json")
    check("promptplan (v5): the 16k text = stage 1's, 12 short prompts (8 counted), 4 follow-ups (3 counted)", okp and "PROMPT PLAN OK" in lp, lp)
    # 9. acted_e7 on the identity gate's real stored exact7 logs (P2H: no switch acted) and synthetic arm logs
    st1, l1 = acted_state(PROF, "g17id11201025-p217a", "v1")
    st5, l5 = acted_state(PROF, "g17id11201025-p217a", "v5")
    st3, _ = acted_state(PROF, "g17id11201025-p217a", "v3")
    check("acted on the reference's real logs (P2H): v1 NOT ACTED (no L2_PF line), v5 NOT ACTED (P2's explicit share: no default "
          "line), v3 INFO (no line of its own)", st1 == "FAIL" and st5 == "FAIL" and "no 'the CPU share is ON by default" in l5 and st3 == "INFO", (l1, l5))
    fp = root / "prof"
    fp.mkdir()
    for it in E7_ITEMS:
        (fp / f"lab-{it}.err").write_text(("strata: prompt kernels: chunks of 3072 tokens or more run 48 of 48 layers on the fused "
                                           "kernels; shorter chunks run 48 on the staged fused entry.\n" + sh_def + sh_rule)
                                          + (l2 if it in ("x-math", "x-32k") else ""))
    st1b, l1b = acted_state(fp, "lab", "v1")
    st5b, l5b = acted_state(fp, "lab", "v5")
    check("acted (synthetic arm logs): v1 ACTED in 2 of 7 (the rest named INFO); v5 ACTED, the limit 3072 and the fused-kernel "
          "floor 3072 named", st1b == "PASS" and "2 of 7" in l1b and st5b == "PASS" and "limit 3072 tokens" in l5b and "3072; P2's 1,792" in l5b, (l1b, l5b))
    # 10. the prompt parts (v5) on records made by THE REAL CLIENT (prompt_client.run against its fake server)

    def pdir(name, cold_fs=None, short_fs=None, extra_gates=None):
        o = root / name
        g = {}
        for t, s_, arm in cold_order("v5"):
            fs = dict((cold_fs or (lambda a_, k_: {}))(arm, int(t[-1])))
            client_start(o, "cold", t, size=s_, **fs)
            g[f"env_{t}"] = ("PASS", "")
        for t, arm in short_order("v5"):
            fs = dict((short_fs or (lambda a_, k_: {}))(arm, int(t[-1])))
            client_start(o, "short", t, short=True, **fs)
            g[f"env_{t}"] = ("PASS", "")
        g.update(extra_gates or {})
        return o, g
    jit = lambda k: 1.0 + 0.002 * (k - 2)   # noqa: E731   (the pass-to-pass jitter of stage 1's mock)
    o, g = pdir("p-same", cold_fs=lambda a, k: {"rate": 4400 * jit(k)}, short_fs=lambda a, k: {"short_rate": 2500 * jit(k), "park_ms": 5})
    cv, cl_, _ = cold_16k(o, tup(g), "v5")
    sv_, sl_, _sd, ss_, sf_ = short_part(o, g, "v5")
    check("v5 prompts (the real client's records): PS = P2 -> COLD 16K WITHIN NOISE, SHORT WITHIN NOISE; 4 v 4 cold, 3 v 3 short",
          cv == "WITHIN NOISE" and sv_ == "WITHIN NOISE" and "4 v 4 starts" in cl_ and "3 v 3 starts x 8 prompts" in sl_, (cl_[:200], sl_[:300]))
    o, g = pdir("p-sfast", cold_fs=lambda a, k: {"rate": 4400 * jit(k)},
                short_fs=lambda a, k: {"short_rate": 2500 * jit(k) * (1.25 if a == "S" else 1.0), "park_ms": 5})
    sv_, sl_, *_ = short_part(o, g, "v5")
    check("v5 short: PS's short prompts 25 % faster to read -> SHORT FASTER (TTFT and prompt tok/s both beyond noise)",
          sv_ == "FASTER" and "both beyond noise" in sl_, sl_[:400])
    o, g = pdir("p-sslow", short_fs=lambda a, k: {"short_rate": 2500 * jit(k) * (0.8 if a == "S" else 1.0), "park_ms": 5})
    sv_, sl_, *_ = short_part(o, g, "v5")
    check("v5 short: PS 20 % slower -> SHORT SLOWER (named)", sv_ == "SLOWER" and "beyond noise" in sl_, sl_[:300])
    o, g = pdir("p-cslow", cold_fs=lambda a, k: {"rate": 4400 * jit(k) * (0.95 if a == "S" else 1.0)})
    cv, cl_, _ = cold_16k(o, tup(g), "v5")
    check("v5 cold 16K: PS 5 % slower -> COLD 16K SLOWER", cv == "SLOWER", cl_[:300])
    # 11. exactness
    ex = lambda gg_: exactness(tup(gg_), "v1")[0]   # noqa: E731
    e_pass = {"e7_arm": ("PASS", "7/7 identical, slots MATCHED")}
    e_ne = {"e7_arm": ("FAIL", "6/7 identical (x-112k differs), slots MATCHED"), "e7_ctl": ("PASS", "7/7 identical, slots MATCHED")}
    e_cf = {"e7_arm": ("FAIL", "6/7 identical, slots MATCHED"), "e7_ctl": ("FAIL", "6/7, slots MATCHED")}
    e_nc = {"e7_arm": ("FAIL", "6/7 identical, slots MATCHED")}
    e_sl = {"e7_arm": ("FAIL", "5/7 identical, slots NOT MATCHED")}
    check("exactness: 7/7 EXACT; 6/7 + control 7/7 NOT EXACT; control fails NOT DECIDED (FLAG); control not run NOT DECIDED; slots "
          "not matched NOT DECIDED; nothing NOT DECIDED",
          [ex(e_pass), ex(e_ne), ex(e_cf), ex(e_nc), ex(e_sl), ex({})] == ["EXACT", "NOT EXACT", "NOT DECIDED", "NOT DECIDED", "NOT DECIDED", "NOT DECIDED"]
          and exactness(tup(e_cf), "v1")[4] and SHARE_PLAIN in exactness(tup(e_pass), "v5")[1])
    # 12. decide on synthetic gates, both kinds of part
    rq = {p_: required(p_) for p_ in PARTS}

    def mk_dir(name, part, gates=None, drop=(), extra=(), dec=None, prompts=None, adm_off=None):
        d = root / name
        (d / "englog").mkdir(parents=True)
        gg_ = {k: ("PASS", "synthetic") for k in rq[part]}
        gg_["acted_e7_info"] = ("INFO", "x")
        gg_.update(e_pass)
        for t in all_tags(part):
            (d / "englog" / f"{t}.englog").write_text(five + ("" if t == adm_off else "strata serve: fetch: 12 admissions in 400 windows\n"))
            gg_[f"env_{t}"] = ("PASS", "")
            gg_[f"fenv_{t}"] = ("PASS", "")
            gg_[f"sl_{t}"] = ("PASS", "synthetic")
        if part in DECODE_PARTS:
            b_, x_ = dec_tags(part)
            for i, t in enumerate(b_):
                fake_start(d, t, **eq[i])
            for i, t in enumerate(x_):
                fake_start(d, t, **(dict(eq[i], f=dec) if dec else eq[i]))
        else:
            for t, s_, arm in cold_order(part):
                client_start(d, "cold", t, size=s_, rate=4400 * jit(int(t[-1])))
            for t, arm in short_order(part):
                client_start(d, "short", t, short=True, short_rate=2500 * jit(int(t[-1])) * (prompts if (prompts and arm == "S") else 1.0), park_ms=5)
        gg_.update(gates or {})
        for k in drop:
            gg_.pop(k, None)
        (d / "gates.txt").write_text("".join(f"{k} {v[0]} {v[1]} [g17d{part[1]} 11-20 10:00]\n" for k, v in gg_.items()) + "".join(x_ + "\n" for x_ in extra))
        (d / "rules.txt").write_text(rules_text())
        (d / "part.txt").write_text(part + "\n")
        return d

    def run(d, part):
        quiet(cmd_decide, argparse.Namespace(outdir=str(d), part=part, quiet=True))
        return (d / "verdict.txt").read_text(), (d / "decision.txt").read_text(), json.loads((d / "decision.json").read_text())
    v, t, j = run(mk_dir("dec-fast", "v1", dec=0.98), "v1")
    check("decide v1: EXACT + decode FASTER at every slope -> '2D-v17-1 PL: ADOPTABLE - EXACT, FASTER AT EVERY SLOPE ...', 6 lines",
          v.splitlines()[0].startswith("2D-v17-1 PL: ADOPTABLE - EXACT, FASTER AT EVERY SLOPE") and len(v.splitlines()) == 6
          and v.splitlines()[2].startswith("DECODE FASTER (2.30 better") and v.splitlines()[4] == PROMPTS_LINE and v.splitlines()[5] == NEXT_LINE, v)
    v, t, j = run(mk_dir("dec-same", "v2"), "v2")
    check("decide v2: EXACT + decode within noise -> NOT ADOPTABLE - WITHIN NOISE AT DECODE", v.splitlines()[0].startswith("2D-v17-2 PQ: NOT ADOPTABLE - WITHIN NOISE AT DECODE"), v)
    v, t, j = run(mk_dir("dec-slow", "v3", dec=1.02), "v3")
    check("decide v3: decode SLOWER -> NOT ADOPTABLE - SLOWER AT DECODE", v.splitlines()[0].startswith("2D-v17-3 PE: NOT ADOPTABLE - SLOWER AT DECODE"), v)
    v, t, j = run(mk_dir("dec-ne", "v3", gates=e_ne, dec=0.98), "v3")
    check("decide v3: exact7 6/7 with the control 7/7 -> NOT ADOPTABLE - NOT EXACT (even when faster)", v.splitlines()[0] == "2D-v17-3 PE: NOT ADOPTABLE - NOT EXACT"
          and j["adoptable"] == "NO (not exact)", v)
    v, t, j = run(mk_dir("dec-prev", "v4", drop=("prev_first",), dec=0.98), "v4")
    check("decide v4: prev_first missing -> NOT DECIDED (prev_first)", v.splitlines()[0].startswith("2D-v17-4 NOT DECIDED (prev_first"), v)
    v, t, j = run(mk_dir("dec-adm", "v2", dec=0.98, adm_off="Q6"), "v2")
    check("decide v2: an arm start that admitted nothing (no fetch line in Q6's slice) -> NOT DECIDED (admits), named",
          v.splitlines()[0].startswith("2D-v17-2 NOT DECIDED (admits") and "Q6 admitted nothing" in t, v)
    v, t, j = run(mk_dir("dec-cont", "v4", gates={"cont_X": ("FAIL", "continuations: 3 hits, 1 misses")}, dec=0.98), "v4")
    check("decide v4: cont_X FAIL -> 2D-v17-4 FAIL (cont_X)", v.splitlines()[0].startswith("2D-v17-4 FAIL (cont_X"), v)
    v, t, j = run(mk_dir("dec-acted", "v1", gates={"acted_e7": ("FAIL", "NOT ACTED: no L2_PF line")}, dec=0.98), "v1")
    check("decide v1: acted_e7 FAIL -> FAIL (acted_e7)", v.splitlines()[0].startswith("2D-v17-1 FAIL (acted_e7"), v)
    v, t, j = run(mk_dir("dec-sl", "v1", gates={"sl_L3": ("FAIL", "no L2_PF line")}, dec=0.98), "v1")
    check("decide v1: one arm start without the L2_PF line -> FAIL (startlines_all names L3)", v.splitlines()[0].startswith("2D-v17-1 FAIL (startlines_all")
          and "(L3)" in t, v)
    v, t, j = run(mk_dir("dec-void", "v2", gates={"swap_Q6": ("FAIL", "VmSwap > 0")}, dec=0.98), "v2")
    check("decide v2: an arm start left out (the swap rule) -> NOT DECIDED (swap_Q6, decode)", v.splitlines()[0].startswith("2D-v17-2 NOT DECIDED (swap_Q6")
          and "decode" in v.splitlines()[0], v)
    v, t, j = run(mk_dir("dec-kstop", "v3", drop=("guards",), extra=["kstop INFO a kernel-error marker seen during e7e217 [g17d3 11-20 10:30:02]",
                                                                  "kfail FAIL after e7e217 [g17d3 11-20 10:30]"]), "v3")
    check("decide v3: a kernel error during the arm's exact7 -> NOT DECIDED (stopped, ...), never a FAIL", v.splitlines()[0].startswith("2D-v17-3 NOT DECIDED (stopped")
          and j["checks"] == "INCOMPLETE", v)
    v, t, j = run(mk_dir("s-fast", "v5", prompts=1.25), "v5")
    check("decide v5: EXACT + SHORT FASTER + COLD 16K within noise -> ADOPTABLE - EXACT, FASTER AT THE SHORT PROMPTS (the "
          "exactness line says the share's plain fact)", v.splitlines()[0].startswith("2D-v17-5 PS: ADOPTABLE - EXACT, FASTER AT THE SHORT PROMPTS")
          and v.splitlines()[2].startswith("SHORT FASTER | COLD 16K WITHIN NOISE") and "no rounding-level rule" in v.splitlines()[1]
          and v.splitlines()[4] == DECODE_LINE, v)
    v, t, j = run(mk_dir("s-ne", "v5", gates=e_ne, prompts=1.25), "v5")
    check("decide v5: exact7 differs (the control 7/7) -> NOT ADOPTABLE - NOT EXACT", v.splitlines()[0] == "2D-v17-5 PS: NOT ADOPTABLE - NOT EXACT", v)
    v, t, j = run(mk_dir("s-same", "v5"), "v5")
    check("decide v5: SHORT within noise -> NOT ADOPTABLE - WITHIN NOISE AT SHORT", v.splitlines()[0].startswith("2D-v17-5 PS: NOT ADOPTABLE - WITHIN NOISE AT SHORT"), v)
    v, t, j = run(mk_dir("s-pp", "v5", gates={"promptplan": ("FAIL", "PROMPT PLAN FAILED: x")}), "v5")
    check("decide v5: promptplan FAIL -> FAIL (promptplan)", v.splitlines()[0].startswith("2D-v17-5 FAIL (promptplan"), v)
    d = mk_dir("rules", "v1", dec=0.98)
    (d / "rules.txt").write_text("edited\n")
    v, t, j = run(d, "v1")
    check("decide: an edited rules.txt -> FLAG", "FLAG the rule text" in t, t[-400:])
    rt = rules_text()
    check("rules.txt: the five parts, the switches' code, the strict rule, the v5 plain statement, the switch sources' sha lines",
          all(f"2D-v17-{i} (v{i})" in rt for i in range(1, 6)) and "WHAT EACH SWITCH DOES" in rt and "THE STRICT \"FASTER\" RULE" in rt
          and "THE EXACTNESS, SAID PLAINLY" in rt and "strata-r26p0217/engine/src/prefill/prefill.cpp " in rt
          and "work/r26/gate-0217s2d-v6stage/gap-gate0217s2d.sh " in rt and "MISSING" not in rt.split("at the freeze):")[1].replace(
              "work/r26/gate-0217s2d-v6stage/gap-gate0217s2d.sh MISSING", "").replace("work/r26/gate-0217s2d-v6stage/gate-start.sh MISSING", ""), rt[-1600:])
    # 13. v6 (--short-read): its configs, armenv's argv, the start lines, acted, the plan (the reference tokenizer), the follow-ups
    # on records made by THE REAL sr_client.py against its fake server (the speed rule, the exactness per length), decide
    cf6 = root / "configs-v6"
    pr_, p2_ = json.loads((cf6 / "PR.json").read_text()), json.loads((cf6 / "P2.json").read_text())
    a6, b6 = [str(x_) for x_ in pr_["args"]], [str(x_) for x_ in p2_["args"]]
    i6 = a6.index("--short-read") + 1
    check("v6's arm PR: --short-read 16 (P2 64); every other argument and the whole env P2's",
          a6[i6] == "16" and b6[b6.index("--short-read") + 1] == "64" and pr_["env"] == p2_["env"]
          and a6[:i6] + a6[i6 + 1:] == b6[:i6] + b6[i6 + 1:], (a6[i6 - 1:i6 + 1], b6[i6 - 1:i6 + 1]))
    (cf6 / "PR.json").write_text(json.dumps(dict(pr_, env=dict(pr_["env"], STRATA_L2_PF="1")), indent=1) + "\n")
    rcx6 = quiet(mk().cmd_check, argparse.Namespace(outdir=str(cf6), no_sha=True, gate=None, gates=None))
    (cf6 / "PR.json").write_text(json.dumps(dict(pr_, args=mk().set_arg(a6, "--short-read", "24")), indent=1) + "\n")
    rcy6 = quiet(mk().cmd_check, argparse.Namespace(outdir=str(cf6), no_sha=True, gate=None, gates=None))
    (cf6 / "PR.json").write_text(json.dumps(pr_, indent=1) + "\n")
    rcz6 = quiet(mk().cmd_check, argparse.Namespace(outdir=str(cf6), no_sha=True, gate=None, gates=None))
    check("configs v6: an env key changed on PR -> CONFIG CHECK FAILED; PR's --short-read 24 -> FAILED; restored -> OK",
          rcx6 == 1 and rcy6 == 1 and rcz6 == 0, (rcx6, rcy6, rcz6))
    me6 = root / "mock-env6.json"

    def armenv6(argv, cfgn="PR.json"):
        c_ = json.loads((cf6 / cfgn).read_text())
        me6.write_text(json.dumps({"procs": [{"pid": 8, "env": c_["env"], "sha12": "abcdefabcdef", "parent_env": c_["env"], "argv": argv,
                                              "parent_argv": ["python", c_["server"], "--config", str(cf6 / cfgn)]}]}))
        dmp = root / f"armenv6-{len(argv)}.json"
        rc_ = quiet(cmd_armenv, argparse.Namespace(exe="/x/strata", config=str(cf6 / cfgn), sha="abcdefabcdef", dump=str(dmp),
                                                   mock_env=str(me6), gate=None, gates=None))
        return rc_, json.loads(dmp.read_text())
    r1_, d1_ = armenv6(["/x/strata", "--serve"] + a6)
    r2_, _d2 = armenv6(["/x/strata", "--serve"] + b6)
    r3_, _d3 = armenv6([])
    r4_, _d4 = armenv6(["/x/strata", "--serve"] + b6, "P2.json")
    check("armenv (v6): PR's engine argv with --short-read 16 -> 0 (the argv dumped); PR's config with an engine at 64 -> 1; no argv "
          "read -> 0 (not judged there; sl_ wants it); P2 at 64 -> 0", r1_ == 0 and r2_ == 1 and r3_ == 0 and r4_ == 0
          and "16" in d1_["procs"][0]["argv"], (r1_, r2_, r3_, r4_))
    stg = ("strata: prompt kernels: chunks of 1792 tokens or more run 48 of 48 layers on the fused kernels; shorter chunks run 48 on "
           "the staged fused entry.\n")

    def envdump6(name, argv):
        p = root / f"{name}.env.json"
        p.write_text(json.dumps({"procs": [{"pid": 1, "sha12": "x", "engine": base_env, "server": base_env, "argv": argv}]}))
        return str(p)
    dR, dP6, dN = envdump6("r-v6", ["x", "--short-read", "16"]), envdump6("p-v6", ["x", "--short-read", "64"]), envdump6("n-v6", [])
    r = [arm_lines_state([five + stg], dR, "R", "v6"), arm_lines_state([five + stg], dP6, "P", "v6"), arm_lines_state([five + stg], dP6, "R", "v6"),
         arm_lines_state([five + stg], dR, "P", "v6"), arm_lines_state([five], dN, "R", "v6")]
    check("startlines v6: PR's engine at 16 ok (the staged-entry start line named, INFO); P2's at 64 ok; a PR start at 64 not; a P2 "
          "start at 16 not; no argv in the dump not", [x_[0] for x_ in r] == [True, True, False, False, False]
          and "shorter chunks run 48 on the staged fused entry" in r[0][1], r)
    st6, l6 = acted_state(PROF, "g17id11201025-p217a", "v6")
    check("acted (v6): INFO - --serve only, the proof is the engine's argv", st6 == "INFO" and "--serve only" in l6, l6)
    oks, ls = srplan_state(root / "srplan.json")
    check("srplan (v6): the 16k / 128k cold texts = stage 1's; 24 follow-ups (16 counted); every planned user turn exactly L tokens "
          "and the header 7 by the port tree's reference tokenizer", oks and "exactly L tokens" in ls, ls)
    sj = lambda k: 1.0 + 0.002 * (k - 2)   # noqa: E731
    # (S1) the frozen set's default fake: P2F 64, PRF 16, PNF 0 - the control's batched 8 / 16 move the logprob (a path change shows)
    fzdef = lambda a, k: {"short_read": int(FZ_SR[a]), "win_ms": 6.5 * sj(k), "batch_ms": 100 * sj(k), "perturb": a == "N"}   # noqa: E731

    def srdir(name, fs_of, gates=None, fz_of=None, ctl=True):
        """the served starts (sr_order) and the frozen set (FZ_ORDER, + the control when CTL) by THE REAL sr_client.py"""
        o = root / name
        g = {}
        C6 = src()
        starts = [(t, z, arm, fs_of(arm, int(t[-1]), z)) for t, z, arm in sr_order("v6")]
        starts += [(t, FZ_SIZE, a, (fz_of or fzdef)(a, int(t[-1]))) for t, a in list(FZ_ORDER) + ([FZ_CTL] if ctl else [])]
        for t, z, arm, fs in starts:
            d = o / "sr" / t
            d.mkdir(parents=True, exist_ok=True)
            el = d.parent / f"{t}.elog"
            el.write_text("")
            with contextlib.redirect_stdout(io.StringIO()):
                C6.run("http://127.0.0.1:1", str(d), z, "m", str(el), 0, post=C6.SrFakeServer(str(el), **fs), wait_s=1, settle_s=0)
            g[f"env_{t}"] = ("PASS", "")
        g.update(gates or {})
        return o, g

    def fzlogs(o, slots=None):
        """the englog slices the frozen rule reads (the expert-cache slot line), for every frozen start that has records"""
        (o / "englog").mkdir(parents=True, exist_ok=True)
        for t, _a in list(FZ_ORDER) + [FZ_CTL]:
            if (o / "sr" / t / "rec.jsonl").exists():
                (o / "englog" / f"{t}.englog").write_text(five + f"strata generate: expert cache {(slots or {}).get(t, 3238)} slots, 6.20 GiB of VRAM; policy is\n")
    fast6 = lambda a, k, z: {"short_read": 16 if a == "R" else 64, "win_ms": 6.5 * sj(k), "batch_ms": 100 * sj(k)}   # noqa: E731
    same6 = lambda a, k, z: {"short_read": 64, "win_ms": 6.5 * sj(k), "batch_ms": 100 * sj(k)}   # noqa: E731
    check("the v6 order: per pass f16 then f128, P R on odd passes, R P on even (16 starts); then the frozen set x16P1 x16R1 x16R2 "
          "x16P2 and the control x16N1 (21 tags)",
          [t for t, _, _ in sr_order("v6")][:8] == ["f16P1", "f16R1", "f128P1", "f128R1", "f16R2", "f16P2", "f128R2", "f128P2"]
          and len(all_tags("v6")) == 21 and all_tags("v6")[16:] == ["x16P1", "x16R1", "x16R2", "x16P2", "x16N1"], all_tags("v6"))
    o, g = srdir("sr-same", same6)
    sv6, exr6, exlen6, srl6, *_r = sread_part(o, g, "v6")
    check("v6 follow-ups (the real client's records): PR = P2 -> WITHIN NOISE, every length EXACT at both sizes (the served LP: "
          "INFO), 4 v 4 starts", sv6 == "WITHIN NOISE" and exr6 == "EXACT" and set(exlen6.values()) == {"EXACT"} and "4 v 4 starts" in srl6[1], srl6[:3])
    o, g = srdir("sr-fast", fast6)
    sv6, exr6, exlen6, srl6, sinfo6, wt6, *_r = sread_part(o, g, "v6")
    check("v6: PR reads 24-64 batched (faster), the same logprobs -> FASTER (BETTER at 24-64 at both sizes, 8 / 16 / 128 / 512 "
          "within noise); L2: the same-path cells marked '(same path)' in the headline", sv6 == "FASTER" and exr6 == "EXACT"
          and "16k L8 (same path): WITHIN NOISE" in "\n".join(srl6) and "16k L24 (acts): BETTER" in "\n".join(srl6)
          and wt6.startswith("16K: 8 wn (same path), 16 wn (same path), 24 better, 32 better, 48 better, 64 better, 128 wn (same path), 512 wn (same path)"), wt6)
    o, g = srdir("sr-ne", lambda a, k, z: dict(fast6(a, k, z), perturb=(a == "R")))
    sv6, exr6, exlen6, srl6, *_r = sread_part(o, g, "v6")
    check("v6 (served, INFO): PR's batched 24-64 rows move the first logprob (P2's 4 the same) -> NOT EXACT at exactly 24 / 32 / 48 / "
          "64, EXACT at 8 / 16 / 128 / 512; the speed still FASTER", exr6 == "NOT EXACT" and sv6 == "FASTER"
          and [L for L, v in exlen6.items() if v == "NOT EXACT"] == [24, 32, 48, 64]
          and [L for L, v in exlen6.items() if v == "EXACT"] == [8, 16, 128, 512], exlen6)
    o, g = srdir("sr-jit", lambda a, k, z: dict(fast6(a, k, z), lp_jitter=1e-4, seed=k + (10 if a == "R" else 0)))
    sv6, exr6, exlen6, srl6, *_r = sread_part(o, g, "v6")
    check("v6 (served, INFO): P2's own starts differ (the served path not repeating, S1's finding) -> every length NOT DECIDED",
          exr6 == "NOT DECIDED" and set(exlen6.values()) == {"NOT DECIDED"} and "P2's own 4 starts differ" in "\n".join(srl6), srl6[1:3])
    o, g = srdir("sr-slow", lambda a, k, z: dict(fast6(a, k, z), batch_ms=400 * sj(k)))
    sv6, exr6, exlen6, srl6, sinfo6, *_r = sread_part(o, g, "v6")
    check("v6: a batched read of 400 ms (both arms: 128 / 512 the same path, equal) -> PR slower where it acts: SLOWER, the lengths "
          "named (24 / 32 / 48 at both sizes; 64 within noise)", sv6 == "SLOWER"
          and "SLOWER at 24 AT 16K, 32 AT 16K, 48 AT 16K, 24 AT 128K, 32 AT 128K, 48 AT 128K)" in srl6[0], srl6[0][:400])
    o, g = srdir("sr-sslow", lambda a, k, z: dict(fast6(a, k, z), batch_tok=0.2 if a == "R" else 0.05))
    sv6, exr6, exlen6, srl6, sinfo6, *_r = sread_part(o, g, "v6")
    check("v6 (L2): PR slower on the same path (128 / 512; faster at 24-64) -> NOT DECIDED (the noise control tripped), never SLOWER",
          sv6 == "NOT DECIDED" and "128 at 16k (the same path SLOWER: the noise control tripped)" in srl6[0], srl6[0][:400])
    o, g = srdir("sr-allslow", lambda a, k, z: dict(fast6(a, k, z), batch_ms=400 * sj(k), ttft_add=0.05 if a == "R" else 0.0))
    sv6, *_r6 = sread_part(o, g, "v6")
    check("v6 (L2): PR slower at every length (24-48 AND the same path) -> NOT DECIDED: the tripped control outranks SLOWER",
          sv6 == "NOT DECIDED", sv6)
    o, g = srdir("sr-off", lambda a, k, z: dict(fast6(a, k, z), offplan=(a == "R")))
    sv6, exr6, exlen6, srl6, sinfo6, wt6, el6, sd6, sf6 = sread_part(o, g, "v6")
    check("v6: PR's follow-ups off plan (one token more read) -> every length NOT DECIDED (speed and exactness), the rows named, a FLAG",
          sv6 == "NOT DECIDED" and exr6 == "NOT DECIDED" and "OFF PLAN" in srl6[0] and any(f_.startswith("PR: follow-up rows off plan") for f_ in sf6), srl6[0][:300])
    o, g = srdir("sr-left", fast6, gates={"swap_f16R2": ("FAIL", "VmSwap > 0")})
    sv6, exr6, exlen6, srl6, *_r = sread_part(o, g, "v6")
    check("v6: one PR start left out (swap_f16R2) -> 3 v 4 at 16k still decides (FASTER, EXACT), the start named",
          sv6 == "FASTER" and exr6 == "EXACT" and "f16R2 (swap_f16R2 FAIL)" in srl6[0], srl6[0][:300])
    # (S1) the frozen set's rule on records made by THE REAL sr_client.py (16k, the FX freeze's three configs)

    def fzcase(name, fz_of=None, ctl=True, slots=None, gates=None):
        o, g = srdir(name, fast6, gates=gates, fz_of=fz_of, ctl=ctl)
        fzlogs(o, slots)
        for t, _a in list(FZ_ORDER) + [FZ_CTL]:
            g.setdefault(f"env_{t}", ("PASS", ""))
        (o / "gates.txt").write_text("".join(f"{k} {v[0]} {v[1]} [g17d6 11-20 10:00]\n" for k, v in g.items()))   # (fzneed reads it)
        return frozen_state(o, g, "v6"), o, g
    (fv, fper, fl, fneed), o, g = fzcase("fz-exact")
    check("frozen: PRF = P2F at every length, P2F repeats, slots the same, the control differs at 8 / 16 -> EXACT at every length",
          fv == "EXACT" and set(fper.values()) == {"EXACT"} and not fneed and "the negative control differs at L8 r1" in fl[0], fl)
    (fv, fper, fl, fneed), o, g = fzcase("fz-noctl", ctl=False)
    out_ = io.StringIO()
    with contextlib.redirect_stdout(out_):
        cmd_fzneed(argparse.Namespace(outdir=str(o)))
    check("frozen: PRF = P2F at 24-64 and no control yet -> NOT DECIDED, need_control; fzneed prints 'yes'", fv == "NOT DECIDED"
          and fneed and out_.getvalue().strip() == "yes" and "it did not run" in fl[0], (fl, out_.getvalue()))
    (fv, fper, fl, fneed), o, g = fzcase("fz-ctlsame", fz_of=lambda a, k: dict(fzdef(a, k), perturb=False))
    check("frozen: the control reads 8 / 16 like P2F (the probe blind to the path) -> NOT DECIDED, named", fv == "NOT DECIDED"
          and "cannot tell the windows from the batched read" in fl[0], fl)
    (fv, fper, fl, fneed), o, g = fzcase("fz-ne", fz_of=lambda a, k: dict(fzdef(a, k), perturb=a in ("R", "N")), ctl=False)
    out_ = io.StringIO()
    with contextlib.redirect_stdout(out_):
        cmd_fzneed(argparse.Namespace(outdir=str(o)))
    check("frozen: PRF's batched 24-64 differ from P2F (P2F repeats, the same path equal) -> NOT EXACT at exactly 24 / 32 / 48 / 64; "
          "no control needed (fzneed 'no')", fv == "NOT EXACT" and [L for L, v in fper.items() if v == "NOT EXACT"] == [24, 32, 48, 64]
          and [L for L, v in fper.items() if v == "EXACT"] == [8, 16, 128, 512] and out_.getvalue().strip() == "no", (fl, fper))
    (fv, fper, fl, fneed), o, g = fzcase("fz-jit", fz_of=lambda a, k: dict(fzdef(a, k), lp_jitter=1e-4 if a == "P" else 0.0, seed=k))
    check("frozen: P2F's own two starts differ -> NOT DECIDED (the frozen form does not repeat)", fv == "NOT DECIDED"
          and "P2F's own two starts differ" in fl[0], fl)
    (fv, fper, fl, fneed), o, g = fzcase("fz-same", fz_of=lambda a, k: dict(fzdef(a, k), lp_jitter=1e-4 if a == "R" else 0.0, seed=k))
    check("frozen: PRF differs from P2F on the same path (8 / 16 / 128 / 512) -> NOT DECIDED, named", fv == "NOT DECIDED"
          and "where both read the same path" in fl[0], fl)
    (fv, fper, fl, fneed), o, g = fzcase("fz-slots", slots={"x16R2": 3300})
    check("frozen: one frozen start with another slot count (3300 v 3238) -> NOT DECIDED, the counts named", fv == "NOT DECIDED"
          and "x16R2 [3300]" in fl[0], fl)
    (fv, fper, fl, fneed), o, g = fzcase("fz-left", gates={"swap_x16P2": ("FAIL", "VmSwap > 0")})
    check("frozen: a P2F start left out (the swap rule) -> NOT DECIDED (1 P2F of 2), named", fv == "NOT DECIDED"
          and "1 P2F / 2 PRF" in fl[0] and "x16P2 (swap_x16P2 FAIL)" in fl[0], fl)
    # (S1) the frozen configs: P2F / PRF / PNF, their pins with the named exception, the only changes; fzline
    f2, fr, fn = (json.loads((cf6 / f"{n}.json").read_text()) for n in ("P2F", "PRF", "PNF"))
    fa = [str(x) for x in f2["args"]]
    check("configs v6 (S1): P2F = P2 + --expert-cache 2500 --pcie-frac 0 --adapt-swaps 0 + STRATA_ADAPT_FETCH=0; PRF / PNF = P2F at "
          "--short-read 16 / 0", fa[fa.index("--expert-cache") + 1] == "2500" and fa[-4:] == ["--pcie-frac", "0", "--adapt-swaps", "0"]
          and f2["env"]["STRATA_ADAPT_FETCH"] == "0" and {k: v for k, v in f2["env"].items() if k != "STRATA_ADAPT_FETCH"}
          == {k: v for k, v in p2_["env"].items() if k != "STRATA_ADAPT_FETCH"} and mk().set_arg(fr["args"], "--short-read", "64") == fa
          and mk().set_arg(fn["args"], "--short-read", "64") == fa and fr["env"] == f2["env"] == fn["env"], (fa[-6:], f2["env"].get("STRATA_ADAPT_FETCH")))
    pz = []
    for nm_, l_ in (("P2F", "P"), ("PRF", "R"), ("PNF", "N")):
        quiet(cmd_pins, ns(config=str(cf6 / f"{nm_}.json"), part=None, frozen=l_))
        pz.append(last().split(" ")[1])
    (root / "p2f-fetch2.json").write_text(json.dumps(dict(f2, env=dict(f2["env"], STRATA_ADAPT_FETCH="2"))))
    quiet(cmd_pins, ns(config=str(root / "p2f-fetch2.json"), part=None, frozen="P"))
    bad_fz = last()
    quiet(cmd_pins, ns(config=str(cf6 / "PRF.json"), part=None, frozen="P"))
    bad_sr = last()
    check("pins --frozen (S1): P2F / PRF / PNF PASS (PINS3 + the named exception STRATA_ADAPT_FETCH=0 and the freeze's args); a P2F "
          "at ADAPT_FETCH 2 -> FAIL naming the freeze; PRF checked as P2F (--short-read 16 v 64) -> FAIL", pz == ["PASS"] * 3
          and " FAIL " in bad_fz and "STRATA_ADAPT_FETCH=2 (want 0: the freeze)" in bad_fz and " FAIL " in bad_sr, (pz, bad_fz, bad_sr))
    (cf6 / "PRF.json").write_text(json.dumps(dict(fr, env=dict(fr["env"], STRATA_L2_PF="1")), indent=1) + "\n")
    rcq6 = quiet(mk().cmd_check, argparse.Namespace(outdir=str(cf6), no_sha=True, gate=None, gates=None))
    (cf6 / "PRF.json").write_text(json.dumps(dict(fr, args=fa), indent=1) + "\n")
    rcw6 = quiet(mk().cmd_check, argparse.Namespace(outdir=str(cf6), no_sha=True, gate=None, gates=None))
    (cf6 / "PRF.json").write_text(json.dumps(fr, indent=1) + "\n")
    rcv6 = quiet(mk().cmd_check, argparse.Namespace(outdir=str(cf6), no_sha=True, gate=None, gates=None))
    check("configs v6 (S1): PRF with a second change (an env key) -> CONFIG CHECK FAILED; PRF at P2F's --short-read 64 -> FAILED; "
          "restored -> OK", rcq6 == 1 and rcw6 == 1 and rcv6 == 0, (rcq6, rcw6, rcv6))
    dN = envdump6("n0-v6", ["x", "--short-read", "0"])
    r = [arm_lines_state([five + stg], dN, "N", "v6"), arm_lines_state([five + stg], dP6, "N", "v6")]
    check("startlines v6 (S1): the control PNF's engine at 0 ok; at 64 not", [x_[0] for x_ in r] == [True, False], r)
    fe = root / "fz.englog"
    fe.write_text(five + "strata generate: expert cache 3238 slots\n")
    quiet(cmd_fzline, ns(englog=str(fe)))
    l1 = last()
    fe.write_text(five + "strata serve: STRATA_ADAPT_FETCH=2: the PCIe share takes each layer's most-routed misses\n")
    quiet(cmd_fzline, ns(englog=str(fe)))
    check("fzline (S1): a frozen slice without the fetch=2 start line -> PASS; with it -> FAIL", l1.startswith("t PASS")
          and last().startswith("t FAIL"), (l1, last()))

    def mk6(name, fs_of, gates=None, drop=(), fz_of=None, ctl=True, slots=None):
        d = root / name
        srdir(name, fs_of, fz_of=fz_of, ctl=ctl)
        (d / "englog").mkdir(parents=True, exist_ok=True)
        gg_ = {k: ("PASS", "synthetic") for k in required("v6")}
        gg_["acted_e7_info"] = ("INFO", "x")
        gg_.update(e_pass)
        for t in all_tags("v6"):
            if not (d / "sr" / t / "rec.jsonl").exists():
                continue
            (d / "englog" / f"{t}.englog").write_text(five)
            gg_[f"env_{t}"] = ("PASS", "")
            gg_[f"fenv_{t}"] = ("PASS", "")
            gg_[f"sl_{t}"] = ("PASS", "synthetic")
        fzlogs(d, slots)
        gg_.update(gates or {})
        for k in drop:
            gg_.pop(k, None)
        (d / "gates.txt").write_text("".join(f"{k} {v[0]} {v[1]} [g17d6 11-20 10:00]\n" for k, v in gg_.items()))
        (d / "rules.txt").write_text(rules_text())
        (d / "part.txt").write_text("v6\n")
        return d
    v, t, j = run(mk6("d6-fast", fast6), "v6")
    vl = v.splitlines()
    check("decide v6: exact7 7/7, the frozen set EXACT at every length (the control differs), 24-64 BETTER at both sizes -> '2D-v17-6 "
          "PR: ADOPTABLE - EXACT, FASTER ON THE 17-64-TOKEN FOLLOW-UPS (NO LENGTH SLOWER) ...'; 6 lines; line 3 the words with the "
          "same-path marks; line 5 the not-measured line",
          vl[0].startswith("2D-v17-6 PR: ADOPTABLE - EXACT, FASTER ON THE 17-64-TOKEN FOLLOW-UPS (NO LENGTH SLOWER)") and len(vl) == 6
          and vl[2].startswith("TTFT FASTER | 16K: 8 wn (same path), 16 wn (same path), 24 better, 32 better, 48 better, 64 better, 128 wn (same path), 512 wn (same path) | 128K:")
          and "FROZEN 16K (P2F v PRF, the FX freeze): 8 EXACT, 16 EXACT, 24 EXACT" in vl[1] and vl[4] == SR_LINE and vl[5] == NEXT_LINE
          and j["adoptable"] == "YES (a proposal)" and "THE FROZEN SET (16K" in t, v)
    v, t, j = run(mk6("d6-ne", lambda a, k, z: dict(fast6(a, k, z), perturb=(a == "R")), fz_of=lambda a, k: dict(fzdef(a, k), perturb=a in ("R", "N")), ctl=False), "v6")
    vl = v.splitlines()
    check("decide v6: the frozen 24-64 rows NOT EXACT (P2F repeats) -> '2D-v17-6 PR: NOT ADOPTABLE - NOT EXACT (at the follow-ups of "
          "24, 32, 48, 64 tokens) - the TTFT numbers are INFO; awaits the long-text NLL rule ...'; the TTFT words still on line 3",
          vl[0] == f"2D-v17-6 PR: NOT ADOPTABLE - NOT EXACT (at the follow-ups of 24, 32, 48, 64 tokens) - the TTFT numbers are INFO; {SR_NLL}"
          and "24 NOT EXACT" in vl[1] and "8 EXACT" in vl[1] and "long-text NLL" in vl[1] and vl[2].startswith("TTFT FASTER")
          and j["adoptable"] == "NO (not exact)", v)
    v, t, j = run(mk6("d6-fzne", fast6, fz_of=lambda a, k: dict(fzdef(a, k), perturb=a in ("R", "N")), ctl=False), "v6")
    check("decide v6 (S1): the served LP equal (INFO) but the frozen PRF differs at 24-64 -> NOT ADOPTABLE - NOT EXACT (the frozen set "
          "decides)", v.splitlines()[0].startswith("2D-v17-6 PR: NOT ADOPTABLE - NOT EXACT (at the follow-ups of 24, 32, 48, 64 tokens)")
          and "the served set's LP (INFO): 8 EXACT" in v.splitlines()[1], v)
    v, t, j = run(mk6("d6-e7", fast6, gates=e_ne), "v6")
    check("decide v6: exact7 6/7 (the control 7/7), the follow-ups exact -> NOT ADOPTABLE - NOT EXACT (exact7)",
          v.splitlines()[0] == f"2D-v17-6 PR: NOT ADOPTABLE - NOT EXACT (exact7) - the TTFT numbers are INFO; {SR_NLL}", v)
    v, t, j = run(mk6("d6-same", same6), "v6")
    check("decide v6: PR = P2 -> NOT ADOPTABLE - WITHIN NOISE AT THE FOLLOW-UPS", v.splitlines()[0].startswith(
        "2D-v17-6 PR: NOT ADOPTABLE - WITHIN NOISE AT THE FOLLOW-UPS"), v)
    v, t, j = run(mk6("d6-jit", lambda a, k, z: dict(fast6(a, k, z), lp_jitter=1e-4, seed=k + (10 if a == "R" else 0))), "v6")
    check("decide v6 (S1): the served P2 does not repeat (INFO) but the frozen set decides -> still ADOPTABLE (the served LP is INFO)",
          v.splitlines()[0].startswith("2D-v17-6 PR: ADOPTABLE - EXACT"), v)
    v, t, j = run(mk6("d6-fzjit", fast6, fz_of=lambda a, k: dict(fzdef(a, k), lp_jitter=1e-4 if a == "P" else 0.0, seed=k)), "v6")
    check("decide v6 (S1): the frozen P2F does not repeat -> NOT DECIDED (exactness)", v.splitlines()[0].startswith("2D-v17-6 NOT DECIDED (exactness"), v)
    v, t, j = run(mk6("d6-noctl", fast6, ctl=False), "v6")
    check("decide v6 (S1): PRF = P2F at 24-64 and the control never ran (the deadline) -> NOT DECIDED (exactness)",
          v.splitlines()[0].startswith("2D-v17-6 NOT DECIDED (exactness"), v)
    v, t, j = run(mk6("d6-slow", lambda a, k, z: dict(fast6(a, k, z), batch_ms=400 * sj(k))), "v6")
    check("decide v6: slower where it acts (24 / 32 / 48) -> NOT ADOPTABLE - SLOWER AT THE FOLLOW-UPS OF 24 AT 16K, ...",
          v.splitlines()[0].startswith("2D-v17-6 PR: NOT ADOPTABLE - SLOWER AT THE FOLLOW-UPS OF 24 AT 16K, 32 AT 16K, 48 AT 16K"), v)
    v, t, j = run(mk6("d6-sslow", lambda a, k, z: dict(fast6(a, k, z), batch_tok=0.2 if a == "R" else 0.05)), "v6")
    check("decide v6 (L2): slower only on the same path (128 / 512) -> NOT DECIDED (follow-ups), the tripped control named",
          v.splitlines()[0].startswith("2D-v17-6 NOT DECIDED (follow-ups") and "the noise control tripped" in t, v)
    v, t, j = run(mk6("d6-plan", fast6, gates={"srplan": ("FAIL", "SR PLAN FAILED: x")}), "v6")
    check("decide v6: srplan FAIL -> 2D-v17-6 FAIL (srplan)", v.splitlines()[0].startswith("2D-v17-6 FAIL (srplan"), v)
    v, t, j = run(mk6("d6-pinf", fast6, gates={"pins_prf": ("FAIL", "PRF.json: 1 problem(s)")}), "v6")
    check("decide v6 (S1): a frozen config's pins FAIL -> 2D-v17-6 FAIL (pins_prf)", v.splitlines()[0].startswith("2D-v17-6 FAIL (pins_prf"), v)
    v, t, j = run(mk6("d6-prev", fast6, drop=("prev_first",)), "v6")
    check("decide v6: prev_first missing (v5's verdict) -> NOT DECIDED (prev_first)", v.splitlines()[0].startswith("2D-v17-6 NOT DECIDED (prev_first"), v)
    v, t, j = run(mk6("d6-sl", fast6, gates={"sl_f128R3": ("FAIL", "the engine's argv has --short-read ['64'] (want 16: PR)")}), "v6")
    check("decide v6: one PR start whose engine ran at 64 -> FAIL (startlines_all names f128R3)",
          v.splitlines()[0].startswith("2D-v17-6 FAIL (startlines_all") and "(f128R3)" in t, v)
    v, t, j = run(mk6("d6-lossf", fast6, gates={"lossless_FR": ("FAIL", "PRF.json: a lossy line")}), "v6")
    check("decide v6 (S1): the frozen PRF's lossless check FAIL -> 2D-v17-6 FAIL (lossless_FR)",
          v.splitlines()[0].startswith("2D-v17-6 FAIL (lossless_FR"), v)
    rt6 = rules_text()
    check("rules.txt (v6): the sixth part, --short-read's code, the v6 step and its frozen set (S1), sr_client.py's and generate.cpp's "
          "sha lines", "2D-v17-6 (v6)" in rt6 and "--short-read (program/generate.cpp" in rt6 and "STEP 2, v6: THE FOLLOW-UPS" in rt6
          and "THE DECIDING SET IS FROZEN" in rt6 and "work/r26/gate-0217s2d-v6stage/sr_client.py " in rt6
          and "strata-r26p0217/engine/src/program/generate.cpp " in rt6, rt6[-900:])
    print(f"gate0217s2d selftest: {n[0]} checks, {len(fails)} failure(s)")
    return 1 if fails else 0


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    sp = ap.add_subparsers(dest="cmd", required=True)

    def sub(name, *pos):
        p = sp.add_parser(name)
        for x in pos:
            p.add_argument(x)
        p.add_argument("--gate")
        p.add_argument("--gates")
        return p
    p = sub("pins", "config")
    p.add_argument("--part", choices=PARTS)
    p.add_argument("--frozen", choices=("P", "R", "N"))   # (S1: a frozen config of v6 - P2F / PRF / PNF)
    sub("fzline", "englog")
    p = sp.add_parser("fzneed")
    p.add_argument("outdir")
    p = sub("armenv", "exe", "config")
    p.add_argument("--sha", required=True)
    p.add_argument("--dump")
    p.add_argument("--mock-env")
    sub("client", "file")
    p = sub("refs", "p2h")
    p.add_argument("--sha", required=True)
    p.add_argument("--paths", help="E7REF:P2H_REF:PROF (the mock only)")
    p.add_argument("--label-out")
    sub("promptplan", "out")
    sub("srplan", "out")
    p = sub("window")
    p.add_argument("minutes", type=int)
    p = sub("acted", "prof", "label")
    p.add_argument("--part", required=True, choices=PARTS)
    sub("e7outs", "prof", "label")
    p = sub("startlines", "startlog")
    p.add_argument("serverlog", nargs="*")
    p.add_argument("--env")
    p.add_argument("--letter", required=True)
    p.add_argument("--part", required=True, choices=PARTS)
    for nm in ("decode", "prompts", "sread"):
        p = sp.add_parser(nm)
        p.add_argument("outdir")
        p.add_argument("--part", required=True, choices=PARTS)
    sp.add_parser("rules").add_argument("out")
    p = sp.add_parser("decide")
    p.add_argument("outdir")
    p.add_argument("--part", required=True, choices=PARTS)
    p.add_argument("--quiet", action="store_true")
    sp.add_parser("selftest").add_argument("scratch")
    a = ap.parse_args()
    if a.cmd == "selftest":
        return selftest(a.scratch)
    return {"pins": cmd_pins, "armenv": cmd_armenv, "client": cmd_client, "refs": cmd_refs, "promptplan": cmd_promptplan,
            "srplan": cmd_srplan, "sread": cmd_sread, "fzneed": cmd_fzneed, "fzline": cmd_fzline,
            "window": cmd_window, "acted": cmd_acted, "e7outs": cmd_e7outs, "startlines": cmd_startlines, "decode": cmd_decode,
            "prompts": cmd_prompts, "rules": cmd_rules, "decide": cmd_decide}[a.cmd](a)


if __name__ == "__main__":
    sys.exit(main())
