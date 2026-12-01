#!/bin/bash
# settle_guard.sh <export.log> : SuperDex divergence guard for the export's RSS settle (2026-11-20 expfix, fxpipe 019ff5e2).
# A NaN linear solve in the settle ("Linear solver didn't converge ... |r|=-nan", "superdex[Zero Preconditioner") still
# exits 0 and writes a bundle whose start is broken (019ff5e2 with the 11-16 dynamic mirrors: 284 NaN lines -> L1 0/3).
# Prints "nan=<n> zero_precond=<m>"; exit 1 = diverged settle (n+m > 0), 0 = clean. A missing log counts as clean.
n=0; z=0
if [ -f "$1" ]; then n=$(grep -cE 'r\|=-?nan' "$1"); z=$(grep -cF 'Zero Preconditioner' "$1"); fi
echo "nan=$n zero_precond=$z"; [ $((n + z)) -eq 0 ]
