#!/bin/bash
# User-approved 2026-11-06: pack each fixloop* folder (last changed 1-3 Nov, unused) into one tar under
# /autodl-fs/data/archive/fixloop_20261106/, verify the entry count, then remove the folder. Frees ~49k file slots.
cd /autodl-fs/data || exit 1
A=archive/fixloop_20261106; mkdir -p $A
for d in fixloop-gold fixloop-diag2 fixloop-diag3 fixloop-diag4 fixloop-diag5 fixloop-diag6 fixloop-test fixloop-archtest fixloop; do
  [ -d "$d" ] || continue
  n2=$(find "$d" | wc -l)
  echo "$(date -u +%T) $d: packing $n2 entries"
  tar -cf "$A/$d.tar" "$d" 2> "$A/$d.tar.err" || { echo "$(date -u +%T) $d: tar FAILED, folder kept"; continue; }
  n1=$(tar -tf "$A/$d.tar" | wc -l)
  if [ "$n1" = "$n2" ]; then rm -rf -- "$d"; echo "$(date -u +%T) $d: archived ($n1 entries, $(du -h "$A/$d.tar" | cut -f1)) and removed; free $(df -i . | tail -1 | awk '{print $4}')"
  else echo "$(date -u +%T) $d: COUNT MISMATCH tar=$n1 find=$n2, folder kept"; fi
done
echo "$(date -u +%T) done"
