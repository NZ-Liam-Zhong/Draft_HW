"""level2gap fleet watcher (runs on rss-fix-l4j, writes only gs://.../level2gap/status/*):
every 15 min: batch_gap.py status -> status/latest.json + status/history.jsonl (done, passes, labels, cost, milestones);
once doab_eval.py on this VM is no longer 53025162 (the evaluator's seal-state release): re-queue every start_trivial
result (remove its done/ + claims/ markers) so it is re-run and re-checked, and record which ones in
status/start_trivial_requeue.json (the rows that come back start_trivial again are the real start-state defects)."""
import hashlib, json, subprocess, time
from pathlib import Path
Q = "gs://rss-frozen1000-sync/level2gap"
PY = str(Path.home() / "rss/robosimstudio/.venv/bin/python")
BG = str(Path.home() / "rss/isaac_doab/level2gap/batch_gap.py")
EVAL = Path.home() / "rss/isaac_doab/doab_eval.py"


def sh(c, inp=None):
    return subprocess.run(c, input=inp, capture_output=True, text=True)


requeued = sh(["gcloud", "storage", "ls", f"{Q}/status/start_trivial_requeue.json"]).returncode == 0
while True:
    r = sh([PY, BG, "status"])
    try:
        st = json.loads(r.stdout[r.stdout.index("{"):])
    except Exception:
        st = {"error": (r.stdout + r.stderr)[-300:]}
    st["t"] = time.strftime("%Y-%m-%dT%H:%MZ", time.gmtime())
    st["doab_eval_md5"] = hashlib.md5(EVAL.read_bytes()).hexdigest()[:8]
    if st.get("jobs"):
        st["progress_pct"] = round(100.0 * st.get("done", 0) / st["jobs"], 1)
    sh(["gcloud", "storage", "cp", "-", f"{Q}/status/latest.json"], json.dumps(st, indent=1))
    hist = sh(["gcloud", "storage", "cat", f"{Q}/status/history.jsonl"]).stdout
    sh(["gcloud", "storage", "cp", "-", f"{Q}/status/history.jsonl"], hist + json.dumps(st) + "\n")
    if not requeued and st["doab_eval_md5"] != "53025162":
        rows = [ln.split("\t") for ln in sh(["gcloud", "storage", "cat", f"{Q}/start_trivial.tsv"]).stdout.splitlines() if ln.strip()]
        keys = [f"{r_[0]}__g{r_[1]}" for r_ in rows if len(r_) >= 2]
        for k in keys:
            sh(["gcloud", "storage", "rm", "-q", f"{Q}/done/{k}", f"{Q}/claims/{k}"])
        sh(["gcloud", "storage", "cp", "-", f"{Q}/status/start_trivial_requeue.json"],
           json.dumps({"t": st["t"], "doab_eval_md5": st["doab_eval_md5"], "requeued": keys}, indent=1))
        requeued = True
    time.sleep(900)
