import json, sys
from pathlib import Path
H = Path.home(); sys.path.insert(0, str(H / "rss/rss_real2sim_pipeline/runner"))
import runner
br = json.load(open(H / "rss/m34/briefs.json"))
tot = 0; rows = []
for b in br:
    n = f"egoinfinity__{b}__claude"; jl = H / "rss/runner/logs" / n / "agent.jsonl"
    if jl.exists():
        c = (runner.claude_usage_total(jl) or {}).get("cost_usd") or 0; tot += c; rows.append((b[:8], round(c, 2)))
l1 = 0
for d in (H / "rss/doab_level1").glob("egoinfinity__*"):
    if d.name.split("__", 1)[1].split(".prev")[0] in br and (d / "result.json").exists():
        l1 += sum(r.get("cost_usd") or 0 for r in json.load(open(d / "result.json")).get("agent_runs") or [])
print("builds+repairs (all sessions incl. in-flight):", round(tot, 2), rows)
print("level1 (finished runs incl. superseded):", round(l1, 2), "TOTAL", round(tot + l1, 2))
