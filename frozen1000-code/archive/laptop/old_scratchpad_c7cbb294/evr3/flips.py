#!/usr/bin/env python3
"""flips.py <collected.tsv: vm scene new_pass> -> flips vs the results CSVs' effective verdicts.

Effective old verdict: corrected_verdict when set, else verdict; GOAL VALID == pass. Prints TSV rows
direction scene vm old new to stdout; counts to stderr."""
import csv
import sys

rows = {}
for f in ("doability_l1_flagged389_results.csv", "doability_l1_rest_results.csv"):
    for r in csv.DictReader(open(f"/home/test/Desktop/{f}")):
        rows[r["scene"]] = (f, r)
new = {}
for line in open(sys.argv[1]):
    p = line.split()
    if len(p) >= 3:
        new[p[1]] = (p[0], p[2])
cnt = {}
for s, (vm, nv) in sorted(new.items()):
    if s not in rows or nv not in ("True", "False"):
        cnt["unscored"] = cnt.get("unscored", 0) + 1
        continue
    f, r = rows[s]
    old = (r.get("corrected_verdict") or r["verdict"]).strip()
    old_pass = old.startswith("GOAL VALID") or old.startswith("new_verdict=True")
    if old.startswith("new_verdict=False"):
        old_pass = False
    new_pass = nv == "True"
    d = "same" if old_pass == new_pass else ("T->F" if old_pass else "F->T")
    cnt[d] = cnt.get(d, 0) + 1
    if d != "same":
        print(f"{d}\t{s}\t{vm}\t{old[:60]}\t{nv}\t{f}")
print(cnt, file=sys.stderr)
