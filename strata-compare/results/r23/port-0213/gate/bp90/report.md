# Basalt PR #90 check: Basalt's community-1 prompts on our builds

Prompts: Basalt b2fe96bf30 data/bench/*.ids (identical ids with our tokenizer + template). Decode: conv 1200 tokens T 0.6, struct 8192 T 0, prose 1200 T 0.6, top_p 0.95, top_k 20, min_p 0, no penalties, thinking off; prefill 16,676 / 66,617 tokens with 4 random ids after "Document:\n". Our KV is int8 (P021m's --kv int8, as Basalt's preset). Rates are the engine's (prompt_n / prompt_ms; generated / decode ms), as Basalt's.

PR #90 row (RTX 5080 on PCIe 4.0 x16, 9950X3D, 64 GB, Basalt b2fe96bf30): prefill 16K 4,876.9 / 64K 4,961.0 tok/s, decode blend 186.8 tok/s. Ours: RTX 5080 on PCIe 5.0 x16 + RTX 4060 Ti (P021m holds experts on both cards; Basalt runs Blackwell only), 96 GB DDR5-6000.

Cells: mean (min-max, spread over the passes) and the difference from the PR row.

## cold (a fresh engine per measurement, Basalt's method; 3 passes)

| build | conv | struct | prose | blend | 16K prompt | 64K prompt | 16K wall | 64K wall |
|---|---|---|---|---|---|---|---|---|
| the daily (P028x test form, the fetch build) | 154.9 (152.0-156.7, 3.0 %) | 233.3 (230.4-239.2, 3.8 %) | 145.4 (141.2-150.1, 6.1 %) | 206.1 (204.1-209.1, 2.4 %) +10.3 % | 3,963.3 (3,931.1-3,995.6, 1.6 %) -18.7 % | 4,567.3 (4,566.3-4,567.8, 0.0 %) -7.9 % | 3,927.3 (3,895.5-3,959.3, 1.6 %) | 4,550.0 (4,548.9-4,550.7, 0.0 %) |
| | tokens: conv [1149, 974, 1056], struct [7230, 7230, 7230], prose [1200, 1200, 1153]; finish: conv stop, struct stop, prose length/stop ||||||||
| the v0.2.13 port (P0213x-af2's test form) | 156.9 (153.6-160.5, 4.4 %) | 231.0 (229.4-232.3, 1.3 %) | 144.2 (143.8-144.9, 0.8 %) | 204.6 (202.5-205.9, 1.6 %) +9.5 % | 3,983.3 (3,977.0-3,986.5, 0.2 %) -18.3 % | 4,548.2 (4,543.4-4,553.1, 0.2 %) -8.3 % | 3,946.1 (3,939.6-3,949.5, 0.2 %) | 4,530.7 (4,525.7-4,535.9, 0.2 %) |
| | tokens: conv [1159, 1111, 1074], struct [7230, 7230, 7230], prose [1200, 1095, 1200]; finish: conv stop, struct stop, prose length/stop ||||||||

## warm (one engine; passes 2-4 - pass 1 below)

| build | conv | struct | prose | blend | 16K prompt | 64K prompt | 16K wall | 64K wall |
|---|---|---|---|---|---|---|---|---|
| the daily (P028x test form, the fetch build) | (no data) |||||||| 
| the v0.2.13 port (P0213x-af2's test form) | (no data) |||||||| 

## checks

- every prompt had the expected token count, no prefill reused more than the 6-token lead-in, every random-id draw round-tripped

## against the go-further rule

- the daily (P028x test form, the fetch build), cold: 16K prompt -18.7 %, 64K prompt -7.9 %, decode blend +10.3 % - PROMPT MORE THAN 15 % BEHIND
- the v0.2.13 port (P0213x-af2's test form), cold: 16K prompt -18.3 %, 64K prompt -8.3 %, decode blend +9.5 % - PROMPT MORE THAN 15 % BEHIND
- the row gives only the blend (struct is about three quarters of its tokens), so conv / prose are judged against our own struct rate and the blend, not against Basalt's per-fixture numbers
