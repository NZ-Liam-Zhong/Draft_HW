"""Census of every RSS scene on the NAS for the paper (2026-11-06): attempts, outcomes, gates, repairs, cost."""
import json, os, re, glob, collections, statistics as st
NAS = "/mnt/nas/Finished_Scenes/rss/"
rows = []
def J(p):
    try: return json.load(open(p))
    except Exception: return None
for area, base in (("main", NAS), ("_incomplete", NAS + "_incomplete/"), ("_quarantine_quota", NAS + "_quarantine_quota/"), ("_dropped", NAS + "_dropped_isaacfail_20261109/")):
    for s in sorted(os.listdir(base)):
        d = base + s
        if s.startswith("_") or not os.path.isdir(d): continue
        sj = J(d + "/status.json") or {}
        ic = J(d + "/isaac/isaac_check.json") or {}
        gc = J(d + "/isaac/grain_check.json")
        rt = J(d + "/isaac/roundtrip.json")
        va = J(d + "/isaac/validation.json")
        att = sj.get("attempts") or []
        modes = [a.get("mode") for a in att]
        tok = None
        lp = d + "/logs/agent.jsonl"
        if os.path.exists(lp):
            t = open(lp, errors="replace").read()
            us = re.findall(r'"usage":\{"input_tokens":(\d+),"cached_input_tokens":(\d+),"output_tokens":(\d+)', t)
            if us:
                tok = [sum(int(u[i]) for u in us) for i in range(3)]
        rows.append(dict(
            scene=s, area=area, host=(sj.get("host") or ""), source=s.split("__")[0], agent=sj.get("agent"), model=sj.get("model"),
            started=sj.get("started_at"), total_s=sj.get("total_seconds"), agent_s=(sj.get("agent_run") or {}).get("seconds"),
            outcome=sj.get("outcome"), modes=modes, n_attempts=max(1, len(att)) if sj else None,
            has_task=os.path.exists(d + "/twin/task.json"),
            isaac_ok=ic.get("ok"), tol=ic.get("tolerance"), finite=ic.get("finite"),
            grain_ok=None if not gc or not gc.get("grains") else gc.get("ok"),
            roundtrip_ok=None if rt is None else rt.get("ok"), valid_ok=None if va is None else va.get("ok"),
            retrofit=os.path.exists(d + "/RETROFIT.md"), retrofit_nochange=os.path.exists(d + "/RETROFIT.md") and "no change" in open(d + "/RETROFIT.md", errors="replace").read()[:200],
            softfix=os.path.exists(d + "/isaac/SOFTFIX.md"), cloth_note=os.path.exists(d + "/CLOTH_NOTE.md"),
            repaired_on_c=os.path.exists(d + "/REPAIR.md"), handfix=os.path.exists(d + "/HANDFIX.md"),
            hand_reviewed=os.path.exists(d + "/RETROFIT.md") and "hand review" in open(d + "/RETROFIT.md", errors="replace").read().lower(),
            n_soft=len(ic.get("deformables") or []), tokens=tok))
json.dump(rows, open("/tmp/claude-1001/-/c7cbb294-f4ea-48b2-8784-be09b3873a5b/scratchpad/paper/census2.json", "w"), indent=0)
print(len(rows), "scenes")
