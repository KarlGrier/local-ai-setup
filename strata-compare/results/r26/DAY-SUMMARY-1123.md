# Monday 11-23: summary for Karl

**Your switch approval is prepared.** The switch P028x -> P3 runs **Tuesday morning at a quiet moment**, then the post-switch check;
you get the results. Nothing switched today. The daily (P028x) served between gaps, and every kernel check was ok.

## Results today
| step | result | file (results/r26/) |
|---|---|---|
| the fork through the KL condition (record) | PASS: the fork's own effect = stock's distance | NLL-CAL-RESULT-1120.md |
| the second NLL / KL calibration point (IQ_MT_MIN=1) | measured: KL 0.0133 | NLL-CAL-RESULT-1120.md |
| the NLL + KL rule at your 1.10 tolerance (desk redecide) | CALIBRATED, CAND PASS; NEG 10.3x the band | gate-nll-redecide-1123.txt |
| upstream v0.2.18-v0.2.20 desk check | no blocker | UPSTREAM-0220-DESK-1123.md |
| 2C-serve on P3 | PASS in every part | GATE-0217P3C-RESULT-1123.md |
| tool calls, your paired rule (354 pairs) | PASS: p 0.356, power 94 % | GATE-0217P3C-RESULT-1123.md |
| the sampled distribution on P3 | PASS | GATE-0217P3S-RESULT-1123.md |
| the Qwen4 shapes | PASS at all four; q2n = upstream's | GATE-0217SH-RESULT-1123.md |
| **the final speed comparison** | **P3 AT LEAST AS FAST IN EVERY PART** (within noise) | GATE-0217P3F-RESULT-1123.md |
| the switch proposal | approved 15:30 | SWITCH-PROPOSAL-P3-1123.md |

## Ready for Tuesday (each reviewed)
- **The switch (work/r26/switch-p3/):**
  - `served-p3.sh p3`, with the rollback `served-p3.sh p028x`;
  - the engine checks already accept P3's engine (harmless before the switch);
  - post-switch-check.sh;
  - **opencode-lan-check.ps1 for you to run on your Windows PC** (OpenCode's shape through the LAN gateway 8460, which only that
    PC can reach; it reads the key from your own copy);
  - the settings diff (0 unexpected differences);
  - the DeepSeek setup recorded (22 files) and verified after.
- **The decode watch (work/r26/decode-watch/):** three verdicts (decode within cells, decode overall, acceptance) against P028x's
  history; one alert if any is lower beyond noise.
  - Its floors are wide: real-session decode varies +-5-11 %, so it catches only larger drops. The final comparison (-0.65 %, noise
    1.61 %) stays the precise measure.
  - Installed right after the switch; it stops itself after 5 working days.

## Slips today (logged)
- Two helpers ran a few tiny commands outside nogap-run during gaps, between measured starts.
- One helper applied the four engine-identity edits before their review (harmless; reviewed CLEAN after).

Measured and drafted with Claude Code.
