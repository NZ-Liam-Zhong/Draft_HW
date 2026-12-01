import json, sys, glob, collections
for D in sys.argv[1:]:
    S = D + "/staged"
    try: t = json.load(open(S + "/task_definition.json")); tr = json.load(open(S + "/doab/task_rss.json"))
    except Exception as e: print(D.split("/")[-1][:16], "ERR", e); continue
    sc = t["success_conditions"]; v = sc.get("voter_checked_clauses", [])
    cov = tr.get("native_coverage_fixer2") or {}
    vp = collections.Counter(x["predicate"] for x in v)
    nc = tr.get("not_converted") or []
    ms = {}
    try: r = json.load(open(D + "/after/start/measure_start.json")); ms = f"start stable {r.get('stable')} pass {sum(1 for c in r['checks'] if c.get('pass'))}/{len(r['checks'])}"
    except Exception: ms = "no start"
    goals = [g.split('/')[-1] for g in glob.glob(D + "/goal*.json") + glob.glob(S + "/doab/goal*.json") + glob.glob(S + "/doability/goal*.json")]
    print(D.split("/")[-1][:16], "checks", len(tr["success"]["checks"]), "| voters", dict(vp), "| cov", len(cov), "| not_conv", collections.Counter((str(x.get("predicate") or x.get("reason") or x) if isinstance(x, dict) else str(x))[:40] for x in nc) if nc else 0, "|", ms, "| goals", goals)
