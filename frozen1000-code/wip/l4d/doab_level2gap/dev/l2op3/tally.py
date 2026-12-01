# tally.py: strict/relaxed pass counts of level2gap done/ + status of requeued ids (run on a VM)
import json, subprocess, sys, collections
Q = "gs://rss-frozen1000-sync/level2gap"
done = [u for u in subprocess.run(["gcloud", "storage", "ls", f"{Q}/done/"], capture_output=True, text=True).stdout.split() if u.strip()]
recs = {}
import concurrent.futures as cf
def get(u):
    r = subprocess.run(["gcloud", "storage", "cat", u], capture_output=True, text=True)
    try: return u.rsplit("/", 1)[1], json.loads(r.stdout or "{}")
    except Exception: return u.rsplit("/", 1)[1], {}
with cf.ThreadPoolExecutor(24) as ex:
    for k, j in ex.map(get, done): recs[k] = j
ps = sum(bool(j.get("pass_strict")) for j in recs.values())
pr = sum(bool(j.get("pass_relaxed")) for j in recs.values())
q = subprocess.run(["gcloud", "storage", "cat", f"{Q}/queue.tsv"], capture_output=True, text=True).stdout
nq = len([l for l in q.splitlines() if l.strip()])
lab = collections.Counter(j.get("failure_label") for j in recs.values() if not j.get("pass_strict"))
print(json.dumps({"queue": nq, "done": len(recs), "pass_strict": ps, "pass_relaxed": pr, "fail_labels": lab.most_common(12)}))
for f in sys.argv[1:]:
    ids = [l.strip() for l in open(f) if l.strip()]
    d = [i for i in ids if i in recs]
    print(f, "n", len(ids), "done", len(d), "strict", sum(bool(recs[i].get("pass_strict")) for i in d),
          "pending", [i for i in ids if i not in recs][:30])
    for i in d:
        print("  ", i, "S" if recs[i].get("pass_strict") else "-", recs[i].get("failure_label"))
