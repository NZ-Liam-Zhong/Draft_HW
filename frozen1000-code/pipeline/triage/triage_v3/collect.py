import json, subprocess, collections, sys
GS = "gs://rss-frozen1000-sync/jobpool/out/v3t"
R = {}
ls = subprocess.run(["gcloud", "storage", "ls", GS + "/*/summary.jsonl"], capture_output=True, text=True).stdout.split()
for u in sorted(ls, key=lambda u: ({'s':0,'b':1,'r':2,'g':3}[u.split('/')[-2][0]], u)):
    for line in subprocess.run(["gcloud", "storage", "cat", u], capture_output=True, text=True).stdout.splitlines():
        try: d = json.loads(line)
        except Exception: continue
        if "sid" in d and not (d["sid"] in R and "fetch_error" in d): R[d["sid"]] = d
sids = [l.strip() for l in open("sids.txt") if l.strip()]
for s in sids:
    if s not in R and s in open("missing.txt").read().split("\n"):
        R[s] = {"sid": s, "fetch_error": "no staged bundle (to_gcp/doability) and no released goal/bundle on NAS"}
def fmt(c): return f"{c[0]}({c[1]})={c[2]}"
rows = []; cnt = collections.Counter(); pat = collections.Counter(); causes = {}
for s in sids:
    d = R.get(s)
    if d is None: cnt["PENDING"] += 1; continue
    errs = [str(x)[:120].replace("\n", " ").replace("\t", " ") for x in (d.get("fetch_error"), d.get("neg_error"), d.get("settle_errors"), d.get("l1_error")) if x]
    unm = d.get("unmeasurable") or []
    if unm: errs.append("unmeasurable:" + ";".join(str(u[1]) for u in unm)[:150])
    neg_hit = bool(d.get("neg_already_passing")) or d.get("neg_conj") is True
    negp = [fmt(c) for c in d.get("neg_checks") or [] if c[3] is True]
    fails = [fmt(c) for c in d.get("checks") or [] if c[3] is not True]
    if "fetch_error" in d or d.get("neg_error") or d.get("l1_error") or unm or d.get("settle_ok") is False: cause = "unmeasurable/error"
    elif d.get("core_n") == 0: cause = "no core"
    elif neg_hit: cause = "neg-control hit"
    elif d.get("stable") is False or (d.get("breaks") not in (None, 0, [], False)): cause = "physics unstable"
    elif d.get("l1_pass") is not True: cause = "core not reached"
    else: cause = "READY-candidate"
    cnt[cause] += 1
    if cause != "READY-candidate":
        for c in d.get("checks") or []:
            if c[3] is not True: pat[c[0]] += 1
    rows.append([s, ";".join(negp) or ("-" if not errs else "?"), d.get("settle_ok"), d.get("l1_pass"),
                 f"{d.get('core_pass')}/{d.get('core_n')}", "; ".join(fails), d.get("stable"), d.get("breaks"), " | ".join(errs), cause,
                 ";".join(map(str, d.get("neg_already_passing") or []))])
    causes[s] = cause
H = ["sid", "neg_control_core_pass_at_start", "settle_ok", "L1_v3_pass", "core_x/y", "failing_core_checks_values", "stable", "breaks", "errors", "cause", "neg_already_passing_idx"]
open("TRIAGE.tsv", "w").write("\t".join(H) + "\n" + "\n".join("\t".join(str(x) for x in r) for r in rows) + "\n")
tot = sum(cnt.values())
md = [f"# TRIAGE v3 (grader v3 CANDIDATE, L1 x1 on settled goal)\n", f"Scenes: {tot} (pending {cnt['PENDING']})\n", "| cause | n |", "|---|---|"]
md += [f"| {k} | {v} |" for k, v in cnt.most_common()]
md += ["", "## Top failing check patterns (measure, count of non-READY scenes with a failing core check of that measure)", ""]
md += [f"- {k}: {v}" for k, v in pat.most_common(15)]
open("TRIAGE.md", "w").write("\n".join(md) + "\n")
print("\n".join(md))
