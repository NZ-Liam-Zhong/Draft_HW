import json, os, collections
B = "/mnt/nas/Finished_Scenes/"
out = {}
for d in ("eval_1", "eval_2", "eval_3", "eval_4"):
    m = json.load(open(B + d + "/manifest.json"))
    scenes = m.get("scenes") or []
    tiers = m.get("tiers"); fams = m.get("families")
    rs = collections.Counter(); folders = [x for x in os.listdir(B + d) if os.path.isdir(B + d + "/" + x)]
    fam_c = collections.Counter(); tier_c = collections.Counter()
    for f in folders:
        try: rv = json.load(open(f"{B}{d}/{f}/review.json"))
        except Exception: rs["no review.json"] += 1; continue
        rs[rv.get("status")] += 1
    for x in scenes:
        fam_c[x.get("family")] += 1; tier_c[x.get("tier")] += 1
    out[d] = dict(count=m.get("count"), folders=len(folders), created=m.get("created"), selection=m.get("selection"),
                  checks_passed=m.get("checks_passed"), checks_pending=m.get("checks_pending"),
                  review_status=dict(rs), tiers=tiers if tiers else dict(tier_c), families=fams if fams else dict(fam_c))
json.dump(out, open("/tmp/claude-1001/-/c7cbb294-f4ea-48b2-8784-be09b3873a5b/scratchpad/paper/eval_stats.json", "w"), indent=1)
for d, v in out.items():
    print(d, v["count"], v["folders"], v["created"], v["review_status"])
    print("   passed:", v["checks_passed"]); print("   pending:", v["checks_pending"])
    print("   tiers:", json.dumps(v["tiers"])[:300]); print("   families:", json.dumps(v["families"])[:300])
    print("   selection:", (v["selection"] or "")[:300])
