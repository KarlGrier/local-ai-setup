# Proposal for Karl: switch the daily (8080) from P028x to P3, the port on Strata v0.2.17 (2026-11-23)

**Every gate passed. The switch is speed-neutral; the gains are a current upstream base, better pictures and the Qwen4 day-one base.**
Nothing switches without your OK.

## What would be served
**P3** = results/r26/port0217/r26-port0217-p3.json on engine-r26p0217s2 (f078f2684360 = Strata v0.2.17 + our 39 commits):
- our hyper-connection fork ON;
- STRATA_POOL_DEP=1 (adopted 11-21);
- the v2 prompt kernels; the strict undeclared-call rule;
- every other new v0.2.17 default pinned off; --short-read 64;
- the port's own CPU picture reader at ~2,000 tokens.

**Rollback:** today's P028x (engine-r23afetch 153ce47d3ef0), kept on disk as the switch's backup, one command away.

## The gates
| gate | result | file (results/r26/) |
|---|---|---|
| identity v stock v0.2.17 + carry-over from v0.2.16 | PASS: exact7 7/7, long40 0/40 differ | IDENTITY-0217-RESULT-1120.md |
| rollback fixtures, rule (c) exact | PASS, all three conditions (twins byte-identical, 644 natural rejections; the broken rollback caught) | GATE-0217FX-RESULT-1120.md |
| long-text NLL + KL (the fork), with your 1.10 KL tolerance (the rule change reviewed CLEAN; rules 4ea084c22319, selftest 47/0) | CALIBRATED; CAND PASS. The port + fork = the daily's arithmetic bit for bit (KL 0). The fork's own effect 0.0132 is inside the band 0.0147. NEG at 10.3x the band | NLL-CAL-RESULT-1120.md, gate-nll-redecide-1123.txt |
| sampled distribution on P3 | PASS: D2 10.14 <= the daily's noise bound 11.35 | GATE-0217P3S-RESULT-1123.md |
| serve suite, tools, guard, pins, keep=1, pictures (2C-serve on P3) | PASS in every part | GATE-0217P3C-RESULT-1123.md |
| spurious / lost tool calls, your paired rule | PASS: 354 pairs, port-only 16 v daily-only 13, p 0.356, power 94 %; no confirmed lost call | GATE-0217P3C-RESULT-1123.md |
| Qwen4 shapes | PASS at all four; q2n = upstream's (stock fails identically) | GATE-0217SH-RESULT-1123.md |
| **the final speed comparison, both exactly as served** | **P3 AT LEAST AS FAST IN EVERY PART** (all within noise): decode -0.65 % raw (noise 1.61 %); cold 16K / 128K / 200K -0.4 / +0.5 / +0.5 %; warm and short level; 24K / 32K / 45K finite | GATE-0217P3F-RESULT-1123.md |
| upstream v0.2.18-v0.2.20 | no blocker (the NaN fix's kernels are not in our trees) | UPSTREAM-0220-DESK-1123.md |

**Speed note:** decode was judged on raw tok/s, because the window-width guard tripped. The raw reading resolves ~3.7 %; the adjusted
reading is within noise at every slope too.

## What you gain
- **A current base:** v0.2.17 instead of a v0.2.8 port. Upstream's fixes since then, and the base for the v0.2.20 catch-up you
  planned (price the knobs on P3 first, then rebase).
- **Pictures:**
  - the own reader at 2,000 tokens reads small text almost perfectly (CER 0.1 % v mtmd's 1.2 %), at about the same time to first word
    (6.0 s v 6.5 s);
  - it uses half mtmd's memory.
- **The Qwen4 day-one base,** with its shape checks done.
- **The same speed and the same arithmetic as today's daily** (fork on).

## The switch itself (on your OK; about half a day of prep, each part reviewed)
1. **A one-command switch script** in the served-afetch.sh form (`served-p3.sh p3 | p028x`).
   - It waits for a quiet boundary as every gap does (the research queue held, a running chat finished).
   - It keeps configs/P028x.json as `.before-p3-<date>` and starts 8080 on P3.
   - `p028x` is the one-command rollback.
2. **The engine-identity checks learn P3's engine** (f078f2684360), as on 11-09: port_gap4.sh end, dayone.py's 8080 preflight, the
   deep-research boot-resume check, tagwatch's served-build path (now r26-port0217).
3. **A post-switch check:**
   - 8080's health and a short answer;
   - the start lines (the fork on, v2);
   - the model guard;
   - one picture;
   - a tool call through Jan's / DS Harness's shape;
   - the kernel check.
   Then the daily serves P3.

## Open items (after the switch, as you decided)
- **The catch-up:** price the existing knobs on P3 first, then rebase onto v0.2.20.
- **OWN_CPU_QUANT=ON this round:** bit-exact v the current pool, or the NLL + KL rule.
- **Spill-guard entries:** upstream kernels only.
- **The --short-read 40 arm,** under the NLL + KL rule.

Measured and drafted with Claude Code.
