import csv, json, glob, collections, sys, os
rows = []; cnt = collections.Counter(); cls_cnt = collections.Counter()
for f in sorted(glob.glob(os.path.expanduser("~/rss/fixes/E_pkgs/eval_*/requalify.json"))):
    r = json.load(open(f)); pkg = r["pkg"]
    if r.get("l1") != "NOT_APPLICABLE": continue
    d = json.load(open(os.path.join(os.path.dirname(f), "task_definition.json")))
    sc = d.get("success_conditions", {})
    voter = sorted({c.get("predicate") for c in sc.get("voter_checked_clauses", []) or [] if c.get("predicate")})
    nc = r.get("not_converted", [])
    deform = sorted({x.split("(")[0] for x in nc if "deformable argument" in x})
    numeric = [s for s in (r.get("start") or [])]
    reasons = []
    if r.get("n_numeric_checks", 0) == 0:
        if voter: reasons.append("voter-only")
        if deform: reasons.append("deformable-predicate")
        if not voter and not deform: reasons.append("no-predicates")
    else:
        reasons.append("numeric-true-at-start")
    for x in reasons: cls_cnt[x] += 1
    for v in voter: cnt[f"voter:{v}"] += 1
    for x in deform: cnt[f"deformable:{x}"] += 1
    if "numeric-true-at-start" in reasons:
        for s in numeric: cnt[f"true-at-start:{s[0]}"] += 1
    rows.append({"pkg": pkg, "reason_class": "+".join(reasons), "voter_predicates": " ".join(voter),
                 "deformable_predicates": " ".join(deform),
                 "numeric_checks_true_at_start": " ; ".join(f"{s[0]}({','.join(s[1] or [])}) {s[2]}={s[3]}" for s in numeric),
                 "task": (d.get("task") if isinstance(d.get("task"), str) else json.dumps(d.get("task")))[:160]})
w = csv.DictWriter(sys.stdout, fieldnames=list(rows[0].keys())); w.writeheader(); w.writerows(rows)
w2 = csv.writer(sys.stdout); w2.writerow([]); w2.writerow(["COUNT", "by reason class (a package may have several)"])
for k, v in cls_cnt.most_common(): w2.writerow([k, v])
w2.writerow(["COUNT", "by predicate type (packages)"])
for k, v in cnt.most_common(): w2.writerow([k, v])
