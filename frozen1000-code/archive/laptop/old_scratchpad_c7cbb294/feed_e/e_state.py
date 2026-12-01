"""E side (as rss): JSON state of the Claude runners for feed_e.sh. Queues: A=queue_claude_e.csv, B=queue_claude_e2.csv."""
import json, os, subprocess, sys, csv, glob
H = os.path.expanduser("~/rss"); RUN = H + "/runner"
sys.path.insert(0, H + "/rss_real2sim_pipeline/runner")
QS = {"A": RUN + "/queue_claude_e.csv", "B": RUN + "/queue_claude_e2.csv"}
ps = subprocess.run(["ps", "-eo", "pid,args"], capture_output=True, text=True).stdout.splitlines()
def runner_slots(q):
    for l in ps:
        if "runner.py" in l and "--queue " + q + " " in l + " ":
            a = l.split(); g = a[a.index("--gpus") + 1].split(","); p = int(a[a.index("--per-gpu") + 1])
            return int(a[0]), len(g) * p
    return None, 0
def cost_of(st):
    return float((st.get("claude_usage") or {}).get("cost_usd") or 0)
out = {"queues": {}, "results": {}}
for k, q in QS.items():
    pid, slots = runner_slots(q)
    rows = [r["scene_id"] for r in csv.DictReader(open(q))] if os.path.exists(q) else []
    running, waiting, done = [], [], []
    for s in rows:
        res = f"{H}/results/{s}__claude"
        if os.path.exists(res + "/status.json"): done.append(s)
        elif os.path.isdir(res): running.append(s)
        elif os.path.exists(f"{H}/sources/{s}/job.json"): waiting.append(s)
    out["queues"][k] = {"pid": pid, "slots": slots, "rows": len(rows), "running": running, "waiting": waiting, "done": len(done)}
for p in glob.glob(H + "/results/*__claude"):
    n = os.path.basename(p)
    try:
        st = json.load(open(p + "/status.json"))
        i = st.get("isaac") or {}
        ok = i.get("isaac_check_ok") is True and (st.get("verdict") or {}).get("class") == "pass"
        out["results"][n] = {"done": True, "cost": cost_of(st), "pass": ok, "tol": (st.get("verdict") or {}).get("tolerance")}
    except (OSError, ValueError):
        live = 0.0
        try:
            import runner  # noqa
            live = runner.claude_usage_total(__import__("pathlib").Path(f"{RUN}/logs/{n}/agent.jsonl"))["cost_usd"]
        except Exception:
            pass
        out["results"][n] = {"done": False, "cost": live}
st = os.statvfs(H + "/results/"); out["disk_free_gb"] = round(st.f_bavail * st.f_frsize / 1e9, 1)
print(json.dumps(out))
