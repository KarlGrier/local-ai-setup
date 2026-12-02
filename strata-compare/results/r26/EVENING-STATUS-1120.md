# Evening 11-20 (18:35-22:15): status for Karl

**GPU work stopped at 22:10, a clean point.**
- The daily (P028x, engine-r23afetch) serves on 8080 and answered a short request ("ready", finish stop).
- Nothing else is on either GPU: only the daily's engine, plus its CPU picture reader.
- Every gap's kernel check was ok. Nothing was switched or adopted.
- The window rule took one narrow addition, reviewed CLEAN: it accepts exactly this evening's window, and a run must end by 00:45.

## Finished tonight
| step | result | file |
|---|---|---|
| **NLL calibration** (18:40-20:07) | CALIBRATED by the gate's rules. Three findings: (1) the lossy negative control has a LOWER mean NLL than the reference (KL 0.15, 13 % top-1 changed), so it fails only through one document - KL sees it plainly; (2) the daily = the reference in this form; (3) the fork-off builds score 0.004-0.008 nats/token below the fork-on reference | results/r26/NLL-CAL-RESULT-1120.md |
| **NLL candidate** (21:25-22:08) | CAND PASS. The port with the fork on = the daily's arithmetic exactly (KL 0); fork off = stock v0.2.17 exactly. The fork's own paired effect, +0.0040 nats/token (90 % -0.0016..+0.0095), is the size of a known rounding-level change (POS -0.0040) | same file, last section |
| **2D part 6, --short-read 16 v 64** (20:31-21:05) | NOT DECIDED (a gate bug: the 8-token follow-up never on plan). The served data say NOT EXACT at every length; TTFT +5-24 % slower at 24-32 new tokens, 5-25 % faster at 48-64. Not adoptable; a threshold near 40 would keep only the gains (a new arm, not exact) | results/r26/GATE-0217-2D-V6-RESULT-1120.md |
| **The picture A/B** (21:08-21:24) | own CPU reader: 2.48 s first word / CER 1.9 % at ~1,000 tokens; 5.96 s / CER 0.1 % (1,028 of 1,036 digit fields) at ~2,000. The daily's mtmd: 6.48 s / 1.2 % | results/r26/PIC-AB-RESULT-1120.md |
| **The tool-call rule** | merged into the live 2C gate after review, with a LOST cross-checked by the daily's parser and Jan tools recorded by name only; today's run re-decided PASS in every part | results/r26/gate-0217s2c/redecide-1120.txt |
| **Desk notes** | concurrency PARKED (IDEAS-COVERED + BACKLOG Z); the GPU-busy check in the Qwen4 kit; the helper value at normal priority (BACKLOG AA; the 11-20 helper gap had already measured ~9.7 %) | - |

## Waiting on Karl
1. **The fork / NLL rule.** On tonight's data the fork passes the proposed circularity rule: its paired effect is the size of
   STRATA_GR_V3=0's. Also: is a one-document negative control enough, or should a KL condition join the NLL rule (finding 1)?
2. **Spurious tool calls:** pooled across builds, or the judged build with a paired per-request test?
3. **POOL_DEP:** adopt under the looser form (exact, +0.6 % decode)?
4. **The picture budget:** ~1,000 (2.5 s) or ~2,000 (6.0 s, near-perfect small text) for GUI screenshots?

## Next, and the days left on the port
If the fork comes back on (P2 + STRATA_GR_FORK=1, plus POOL_DEP if adopted), in order:
1. the sampled-distribution test on v0.2.17;
2. q2n on stock v0.2.17 and the q4 shape programs on v0.2.17 (the Qwen4 base);
3. the final served-config speed comparison against the daily (gate 2B's form);
4. the switch proposal.

**About 2 working days** (Monday-Tuesday) if nothing fails, 3 if a gate needs a fix.

Measured and drafted with Claude Code.
