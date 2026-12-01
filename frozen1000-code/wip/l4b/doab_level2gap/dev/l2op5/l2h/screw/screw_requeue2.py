#!/usr/bin/env python3
"""L2h 2026-11-14 (replaces L2g screw_requeue.py, per fixer 1zb): the 25 b6 screw-provisional jobs re-run only when
BOTH (1) mech_runtime on this VM is no longer b6e9b150 (the post-v2 runtime is deployed fleet-wide) AND (2) the
scene's to_gcp Isaac bundle is a post-split export (scene.usda has `def PhysicsJoint "seated_1"`). Scenes are requeued
one by one as their bundle lands. Polls every 20 min. Per requeued job: back up done/<id> to backup/screw_b6/<id>,
insert into queue.tsv after the articulated block (generation-matched), then remove done/<id> and claims/<id>."""
import hashlib, json, os, subprocess, time, tempfile
Q = "gs://rss-frozen1000-sync/level2gap"
BUN = "gs://rss-frozen1000-sync/to_gcp/doability"
BAD = "b6e9b150"
RT = os.path.expanduser("~/rss/isaac_doab/level2/mech_runtime.py")
LIST = os.path.expanduser("~/rss/doab_level2gap/dev/l2op3/screw_provisional.tsv")
AFTER = "openaoe__raw_019fe629-d25d-47b9-8360-29b9b658bca0_seg_3__t0090\t0"
MARK = 'def PhysicsJoint "seated_1"'
def sh(c): return subprocess.run(c, capture_output=True, text=True)
def md5(): return hashlib.md5(open(RT, "rb").read()).hexdigest()[:8]
def log(**k): print(json.dumps(dict(t=time.strftime("%H:%M:%SZ", time.gmtime()), **k)), flush=True)
ids = [l.split("\t")[0] for l in open(LIST).read().splitlines()[1:] if l.strip()]
todo = {i: i.rsplit("__g", 1)[0] for i in ids}
split_ok = set()
log(start=True, n=len(todo))
while todo:
    cur = md5()
    if cur != BAD:
        for s in sorted(set(todo.values()) - split_ok):
            r = sh(["bash", "-c", f"gcloud storage cat {BUN}/{s}/isaac/scene.usda | grep -c '{MARK}'"])
            if r.stdout.strip() not in ("", "0"):
                split_ok.add(s)
        ready = [i for i, s in todo.items() if s in split_ok]
        if ready:
            for i in ready:
                sh(["gcloud", "storage", "cp", f"{Q}/done/{i}", f"{Q}/backup/screw_b6/{i}"])
            for attempt in range(10):
                gen = sh(["gcloud", "storage", "objects", "describe", f"{Q}/queue.tsv", "--format=value(generation)"]).stdout.strip()
                lines = sh(["gcloud", "storage", "cat", f"{Q}/queue.tsv"]).stdout.splitlines()
                add = [f"{i.rsplit('__g', 1)[0]}\t{i.rsplit('__g', 1)[1]}" for i in ready]
                add = [l for l in add if l not in set(lines)]
                pos = lines.index(AFTER) + 1 if AFTER in lines else len(lines)
                with tempfile.NamedTemporaryFile("w", delete=False) as f:
                    f.write("\n".join(lines[:pos] + add + lines[pos:]) + "\n")
                if sh(["gcloud", "storage", "cp", f"--if-generation-match={gen}", f.name, f"{Q}/queue.tsv"]).returncode == 0:
                    break
                time.sleep(20)
            else:
                log(error="queue write failed", ready=ready); time.sleep(1200); continue
            for i in ready:
                sh(["gcloud", "storage", "rm", f"{Q}/done/{i}"]); sh(["gcloud", "storage", "rm", f"{Q}/claims/{i}"])
                todo.pop(i)
            log(runtime=cur, requeued=ready, left=len(todo))
    time.sleep(1200)
log(done=True)
