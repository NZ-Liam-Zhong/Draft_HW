"""stale_base_sweep.py: ACCEPTED film outputs that carry a catch (snap between links of one articulation) but no
counts.mechanism_catches were exported on an exporter older than ee429802 -> print them (to hold + re-export)."""
import json, subprocess, sys
ls = subprocess.run(["gsutil", "ls", "gs://rss-frozen1000-sync/film_reexport/out/*/ACCEPTED"], capture_output=True, text=True).stdout.split()
stale = []
for p in ls:
    s = p.split("/")[-2]
    m = json.loads(subprocess.run(["gsutil", "cat", f"gs://rss-frozen1000-sync/film_reexport/out/{s}/isaac/manifest.json"],
                                  capture_output=True, text=True).stdout or "{}")
    catch = [d["name"] for d in m.get("mechanisms") or [] if d.get("type") == "snap" and len([b for b in d.get("bodies") or [] if b]) == 2
             and d["bodies"][0].startswith("/root/Robots/") and d["bodies"][0].split("/")[:4] == d["bodies"][1].split("/")[:4]]
    if catch and not (m.get("counts") or {}).get("mechanism_catches"):
        stale.append(s)
print("\n".join(stale))
