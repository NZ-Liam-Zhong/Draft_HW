"""One-off (2026-11-13): after the cloth-kind fix, (1) remove done/ + claims/ of ops whose checks touch a film object
(they ran ungated with bags treated as rigid), (2) list the scenes to re-author. Usage: film_requeue.py FIXLIST.json"""
import json, subprocess, sys
from pathlib import Path
Q = "gs://rss-frozen1000-sync/level2gap"
ROOT = Path.home() / "rss/doab_level2gap"
fixed = json.loads(Path(sys.argv[1]).read_text())
done = {u.rstrip("/").rsplit("/", 1)[-1] for u in subprocess.run(["gcloud", "storage", "ls", f"{Q}/done/"],
        capture_output=True, text=True).stdout.split()}
req = []
for sid, films in fixed.items():
    fa = json.loads((ROOT / sid / "graph/facts.json").read_text())
    films = set(films)
    for k, g in enumerate(fa["strict_groups"]):
        key = f"{sid}__g{k}"
        if key not in done:
            continue
        if any(isinstance((fa["checks"][i].get("args") or {}).get(x), str) and (fa["checks"][i].get("args") or {}).get(x) in films for i in g for x in ("a", "b")):
            subprocess.run(["gcloud", "storage", "rm", "-q", f"{Q}/done/{key}", f"{Q}/claims/{key}"], capture_output=True)
            req.append(key)
print(json.dumps({"requeued": req}))
