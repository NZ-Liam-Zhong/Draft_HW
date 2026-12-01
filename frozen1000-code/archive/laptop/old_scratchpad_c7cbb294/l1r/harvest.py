import json, os, subprocess, sys
from pathlib import Path
B = Path.home() / "rss/fixes/E_pkgs"
for sid in sys.argv[1:]:
    p = B / sid; o = {"scene": sid}
    try: r = json.loads((p / "requalify.json").read_text())
    except Exception as e: o["err"] = "no requalify.json"; print("H" + json.dumps(o)); continue
    d = json.loads((p / "task_definition.json").read_text()); sc = d.get("success_conditions", {}) or {}
    voter = sorted({c.get("predicate") for c in sc.get("voter_checked_clauses", []) or [] if c.get("predicate")})
    deform = sorted({x.split("(")[0] for x in r.get("not_converted", []) if "deformable argument" in x})
    o["unmodelled"] = " ".join([f"voter:{v}" for v in voter] + [f"deformable:{x}" for x in deform])
    o["n"] = r.get("n_numeric_checks", ""); o["l1"] = r.get("l1"); o["rv"] = r.get("verdict"); o["why"] = r.get("why"); o["goal"] = r.get("goal")
    md = p / "doability/DOABILITY_L1.md"
    o["md"] = md.read_text()[:6000] if md.exists() else ""
    ar = p / "doability/agent_result.json"
    o["cost"] = json.loads(ar.read_text()).get("cost_usd") if ar.exists() else 0
    lg = p / "doability/logs/agent.jsonl"
    if lg.exists():
        b = subprocess.run([sys.executable, str(Path.home() / "rss/blocked_calls.py"), str(lg)], capture_output=True, text=True)
        try: o["blocked"] = json.loads(b.stdout).get("blocked")
        except Exception: o["blocked"] = "?"
    else: o["blocked"] = 0
    print("H" + json.dumps(o))
