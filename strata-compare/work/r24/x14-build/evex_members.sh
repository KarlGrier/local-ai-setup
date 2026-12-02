#!/bin/bash
# list archive members of libc.a / libm.a with zmm / k-mask / xmm16-31 register use (EVEX-only registers)
for a in /usr/lib/x86_64-linux-gnu/libc.a /usr/lib/x86_64-linux-gnu/libm.a; do
  objdump -d "$a" 2>/dev/null | awk -v A="$a" '
    /:     file format/ {m=$1; next}
    /zmm|%k[0-7]|[xy]mm(1[6-9]|2[0-9]|3[01])/ {c[m]++}
    END {n=0; for (k in c) {n++}; print A": members with EVEX-register use: " n; for (k in c) print "   " k, c[k]}'
done
