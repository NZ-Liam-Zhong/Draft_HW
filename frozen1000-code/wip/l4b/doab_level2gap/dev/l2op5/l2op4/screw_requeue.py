#!/usr/bin/env python3
"""L2g 2026-11-14 (coordinator): the 25 screw-provisional passes (mech_runtime b6e9b150 wind-out bug) re-run
automatically once a different mech_runtime is live on this VM (deployed fleet-wide via shared_deploy).
Polls every 10 min. On trigger: back up done/<id> to backup/screw_b6/<id>, remove done/<id> and claims/<id>,
insert the jobs into queue.tsv after the articulated-requeue block (generation-matched write; retried)."""
import hashlib, json, os, subprocess, sys, time, tempfile
Q = "gs://rss-frozen1000-sync/level2gap"
BAD = "b6e9b150"
RT = os.path.expanduser("~/rss/isaac_doab/level2/mech_runtime.py")
LIST = os.path.expanduser("~/rss/doab_level2gap/dev/l2op3/screw_provisional.tsv")
AFTER = "openaoe__raw_019fe629-d25d-47b9-8360-29b9b658bca0_seg_3__t0090\t0"
def sh(c, inp=None): return subprocess.run(c, input=inp, capture_output=True, text=True)
def md5(): return hashlib.md5(open(RT, "rb").read()).hexdigest()[:8]
while True:
    cur = md5()
    if cur != BAD:
        break
    time.sleep(600)
time.sleep(120)   # let the deploy finish on every VM
ids = [l.split("\t")[0] for l in open(LIST).read().splitlines()[1:] if l.strip()]
jobs = [(i.rsplit("__g", 1)[0], int(i.rsplit("__g", 1)[1])) for i in ids]
print(json.dumps({"trigger": cur, "n": len(jobs), "t": time.strftime("%H:%M:%SZ", time.gmtime())}), flush=True)
for i in ids:
    sh(["gcloud", "storage", "cp", f"{Q}/done/{i}", f"{Q}/backup/screw_b6/{i}"])
for attempt in range(10):
    r = sh(["gcloud", "storage", "objects", "describe", f"{Q}/queue.tsv", "--format=value(generation)"])
    gen = r.stdout.strip()
    txt = sh(["gcloud", "storage", "cat", f"{Q}/queue.tsv"]).stdout
    lines = txt.splitlines()
    have = set(lines)
    new = [f"{s}\t{k}" for s, k in jobs]
    # keep each job once: drop old occurrences of these jobs is NOT done (append-only spirit): only add missing ones
    add = [l for l in new if l not in have]
    pos = lines.index(AFTER) + 1 if AFTER in lines else len(lines)
    out = lines[:pos] + add + lines[pos:]
    with tempfile.NamedTemporaryFile("w", delete=False) as f:
        f.write("\n".join(out) + "\n")
    w = sh(["gcloud", "storage", "cp", f"--if-generation-match={gen}", f.name, f"{Q}/queue.tsv"])
    if w.returncode == 0:
        print(json.dumps({"queue_added": len(add), "already_queued": len(new) - len(add)}), flush=True)
        break
    time.sleep(20)
for i in ids:   # done/claim last, so a worker only picks the job up once it is in the queue
    sh(["gcloud", "storage", "rm", f"{Q}/done/{i}"])
    sh(["gcloud", "storage", "rm", f"{Q}/claims/{i}"])
print(json.dumps({"requeued": ids}), flush=True)
