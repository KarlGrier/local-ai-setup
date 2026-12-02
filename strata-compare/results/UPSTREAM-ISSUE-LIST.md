# Upstream issue list (candidates; nothing is posted without Karl's typed OK per item)

| # | Priority | Item | Evidence | Status |
|---|---|---|---|---|
| U1 | low | STRATA_SPEC_COST stacked on the cost gate + cumulative draft stopping: SPEC_COST overrides the window size (generate.cpp:16966 at v0.2.8+31 f381bfdf5) while the draft-stopping logic still decides the chain stop (mtp:1792-1795), so stale chain_rows / filler rows are verified with a stale q - a possible distribution error. Found by code reading, not reproduced. Check whether upstream's own COST_GATE / DRAFT_CUM combination (if any) has the same stacking, and reproduce with the sampled-distribution test before drafting. | results/r24/A0/DESK-A0.md (answer 5) | candidate (Karl 11-13: add, low priority) |
