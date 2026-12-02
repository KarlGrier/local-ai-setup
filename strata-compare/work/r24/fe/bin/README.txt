work/r24/fe/bin - gap FE's pinned test binaries (11-17 night), from branch r24-fe d95b5532a2c422339cf81df03379c50b7300acc4,
build dir strata-r24fe/build-fe-tests (the build-r24fe.sh tests configuration):
  fetch_early_test   tests/cuda/fetch_early_test.cu (exit 0 = 0 failures, 1 = failures, 77 = no GPU)
  qsa_rows_bench     src/kernels/qsa_rows_bench.cpp, EXCLUDE_FROM_ALL target, built 11-17 23:00 (--rows: bit parity + timing)
SHA256SUMS holds both; r24_rules.py PINS fetest / qsa16k..qsa200k name the first 12 hex digits.

11-18 (Karl): qsa_rows_bench is NOT to be run again without a bounds fix (its dense window's ids go below cell 0 at
ctx < 32768 -> Xid 31 in gap FE, 11-18 00:45). QSA_ROWS is dropped from this round (results/BACKLOG-1027.md section U).
