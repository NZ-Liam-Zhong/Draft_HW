import json, glob, sys
L = [l.split() for l in open("cmp_list.txt") if l.strip()] + [["paper", "openaoe__raw_019fe12e-2bd4-44aa-a927-bd1cd995f4f2_seg_3__t0000"], ["paper", "egoinfinity__GX011187_3a3f68cfc2e6"], ["paper", "openaoe__raw_019fd6be-f4e2-43f6-a215-82a189196bc9_seg_1__t0000"]]
L = list({s: [g, s] for g, s in L}.values())
full = {}
for f in ("full_l4i.jsonl", "full_l4g.jsonl", "full_l4h.jsonl", "full_l4h2.jsonl", "full_l4h3.jsonl"):
    try:
        for l in open(f):
            r = json.loads(l)
            valid = "EXTRACT_FAILED" not in str(r.get("unmatched"))
            if valid: full[r["sid"]] = (r, f)
    except FileNotFoundError: pass
pre = {}
for f in ("precheck_remaining_i.jsonl", "precheck_redo.jsonl", "precheck_redo2.jsonl"):
    for l in open(f):
        r = json.loads(l)
        if r.get("error") or "EXTRACT_FAILED" in str(r.get("unmatched")): continue
        pre[r["sid"]] = r
rows = []
for g, s in L:
    if s in full:
        r, f = full[s]
        rows.append(dict(grp=g, sid=s, how="full L1 old vs crease-on (" + f[5:8] + ")", sheets=r["sheets"],
                         creased=r["creased"], old_pass=r["old"].get("p") if isinstance(r["old"], dict) else r["old"],
                         on_pass=r["on"].get("p") if isinstance(r["on"], dict) else r["on"], verdict=r["verdict"]))
    elif s in pre:
        r = pre[s]
        rows.append(dict(grp=g, sid=s, how="precheck (no sim)", sheets=r["sheets"], creased=r["creased"],
                         verdict="identical by construction (no hinge yields)" if not r["creased"] else "NEEDS FULL L1"))
    elif "019fe12e" in s:
        rows.append(dict(grp=g, sid=s, how="not comparable", sheets=15, verdict="INCOMPLETE: deployed level1 9df9422c (no crease) hangs >25 min after app ready on 3 runs / 2 VMs; pre-existing, reported to evaluator 2; 1zb judges on its real re-export"))
    else:
        rows.append(dict(grp=g, sid=s, how="MISSING", verdict="MISSING"))
json.dump(rows, open("crease_comparison.json", "w"), indent=1)
from collections import Counter
print(Counter(r["verdict"].split(" (")[0] for r in rows), Counter(r["grp"] for r in rows))
print("creasing scenes:", sum(1 for r in rows if r.get("creased")))
for r in rows:
    if r["verdict"] not in ("same", "identical by construction (no hinge yields)"): print(r)
