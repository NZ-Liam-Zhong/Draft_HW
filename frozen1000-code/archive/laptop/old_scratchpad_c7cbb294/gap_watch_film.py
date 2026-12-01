"""level2gap film re-run watcher (rss-fix-l4j): every 15 min, for each film scene whose re-export became ACCEPTED,
re-queue (remove done/ + claims/) every op of that scene that ran on the OLD bundle (result tagged pre_film_bundle, or
a film scene result without film_export) and PASSED, so it is re-run on the shipped export (coordinator 2026-11-13).
Records gs://.../level2gap/status/film_reruns.json."""
import json, subprocess, time
Q = "gs://rss-frozen1000-sync/level2gap"
B = "gs://rss-frozen1000-sync"


def sh(c, inp=None):
    return subprocess.run(c, input=inp, capture_output=True, text=True)


done_log = {}
try:
    done_log = json.loads(sh(["gcloud", "storage", "cat", f"{Q}/status/film_reruns.json"]).stdout or "{}")
except Exception:
    done_log = {}
while True:
    films = set(sh(["gcloud", "storage", "cat", f"{Q}/film_scenes.txt"]).stdout.split())
    acc = {u.rstrip("/").rsplit("/", 2)[-2] for u in sh(["gcloud", "storage", "ls", f"{B}/film_reexport/out/*/ACCEPTED"]).stdout.split()}
    done = [u for u in sh(["gcloud", "storage", "ls", f"{Q}/done/"]).stdout.split() if u.strip()]
    changed = False
    for u in done:
        key = u.rstrip("/").rsplit("/", 1)[-1]
        sid = key.rsplit("__g", 1)[0]
        if sid not in films or sid not in acc or key in done_log:
            continue
        try:
            r = json.loads(sh(["gcloud", "storage", "cat", u]).stdout)
        except Exception:
            continue
        old = r.get("pre_film_bundle") or not r.get("film_export")
        if old and (r.get("pass_strict") or r.get("pass_relaxed")):
            sh(["gcloud", "storage", "rm", "-q", u, f"{Q}/claims/{key}"])
            done_log[key] = {"t": time.strftime("%Y-%m-%dT%H:%MZ", time.gmtime()), "was": "pass on old bundle"}
            changed = True
        elif old:
            done_log[key] = {"t": time.strftime("%Y-%m-%dT%H:%MZ", time.gmtime()), "was": "fail on old bundle (kept)"}
            changed = True
    if changed:
        sh(["gcloud", "storage", "cp", "-", f"{Q}/status/film_reruns.json"], json.dumps(done_log, indent=1))
    time.sleep(900)
