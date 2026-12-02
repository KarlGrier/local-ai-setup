# Methods: resampling units and the adjusted metric's slope (Karl 11-17, from Astra 6.2)

Karl 11-17: "Resample by start, request or session, not by window, and check the adjusted metric's slope on held-out
gaps."

## 1. Resampling units

**Windows are not independent.** Within a request they share the text, the drafter's state, the cache and the
placement. Within a start they share the sampled continuation. Any interval must resample the unit that was
independently drawn:

| analysis | unit used | status |
|---|---|---|
| speed comparisons (the speed rule, adj_tok_s and its guards) | starts | correct: every statistic is per start |
| X12 (cost-gate feature) | requests, split chronologically into train / test halves | correct |
| BV sizing (work/day-1117/bv/bv_size.py) | now a 95 % interval from 2,000 bootstrap resamples of whole requests (start, request) | added 11-17 |
| X11 predictor recall, X11 bound / realistic model, C1, X10 | point estimates summed over windows / layer-steps of 26 (slice) or 275 (capture) requests | no interval yet. Before an X11 stage-2 decision rests on them, add a bootstrap over requests (B1's sessions for the corpus) |
| B1 pool-cost fit (C1) | a least-squares fit over 4.5 M pool runs | the slope is robust, but its standard error is not a window-level one; refit per request if it ever decides something |

The rule from here on: report an interval only from a resample of starts, requests or sessions (whichever was drawn
independently). A window-level count is a size, not a sample size.

## 2. The adjusted metric's slope on held-out gaps

- **Already checked** (BASE-DRIFT-1117.md):
  - the fixed slope 3.03 ms per committed token per window comes from 17 base starts in 5 gaps;
  - leaving one gap out at a time gives slopes of 2.97-3.18, and the held-out gap's residuals stay within +-0.6 %;
  - fitting per gap on 4 starts is too unstable (2.3-4.2), which is why the slope is fixed.
- **From now on, after every gap whose comparisons use adj_tok_s** (a desk step, before its verdict is reported):
  1. Take that gap's base starts as held out. Predict each one's ms per window from the fixed slope, anchored at the
     17-start intercept, and report the mean and spread of the residuals.
  2. Report the gap's own pooled fit (decision.txt already prints it as "this comparison's own fit").
  3. If the held-out residuals move by more than 2 x 0.29 % on average, or the pooled fit is outside 2.0-4.5, say so
     beside the verdict. The adjusted verdict then counts only with Karl's OK, and the priors are refitted on all base
     starts so far.
- **Why it matters:** Astra notes that the 3.03 ms regression across starts mixes two effects. It is the cost of the
  wider windows that come with higher acceptance, and not the cost of an accepted token within a window (about 3 ms per
  extra offered row in B1). The adjuster is valid only for switches that leave drafting unchanged, which the two guards
  check.
