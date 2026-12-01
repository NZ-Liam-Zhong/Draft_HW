"""How many new, distinct 20-90 s episodes do the Open-AoE long clips hold? Reads each clip's action annotation
(known path, no directory walk), keeps every episode that scores > 0, and calls one new when its object set overlaps
< 0.5 (Jaccard) with every segment already cut and every new one kept so far in the same family."""
import json, sys, time
from pathlib import Path
sys.path.insert(0, "/home/test/rss_real2sim_pipeline/queue")
from segment_openaoe import load, episodes, score
NAS = Path("/run/user/1001/gvfs/smb-share:server=10.0.0.47,share=data")
S = Path(__file__).parent
clusters = [c for c in json.load(open(S / "novel_clusters.json")) if c["dataset"] == "openaoe"]
old = json.load(open(S / "segments_openaoe.json"))
kept = {}  # family -> list of object sets
for s in old: kept.setdefault(s["family"], []).append(set(s["objects"]))
def jac(a, b): return len(a & b) / max(1, len(a | b))
out, n_clips, n_eps, t_start = [], 0, 0, time.time()
for ci, c in enumerate(clusters):
    for clip_id, dur, rel in c["clips"]:
        ann = NAS / rel / "ego_annotation" / "ego_action_annotation.json"
        try: ents = load(ann)
        except Exception: continue
        n_clips += 1
        for ep in episodes(ents, 20, 90):
            sc = score(ep, 20, 90)
            if sc <= 0: continue
            n_eps += 1
            objs = set().union(*(e["objects"] for e in ep)) - {""}
            if not objs or any(jac(objs, k) >= 0.5 for k in kept.get(c["family"], [])): continue
            kept.setdefault(c["family"], []).append(objs)
            out.append({"clip_id": clip_id, "rel": rel, "family": c["family"], "material": c["material"],
                        "task_cluster": ci, "t0": ep[0]["t0"], "t1": ep[-1]["t1"], "score": round(sc, 2),
                        "objects": sorted(objs)[:12],
                        "actions": [f"{e['t0'] - ep[0]['t0']:.0f}s {e['text']}" for e in ep],
                        "clip_description_zh": c["desc"]})
    if ci % 20 == 0:
        print(f"[{ci+1}/{len(clusters)}] clips {n_clips} episodes {n_eps} new {len(out)} {time.time()-t_start:.0f}s", flush=True)
json.dump(out, open(S / "segments_openaoe_new.json", "w"), indent=1, ensure_ascii=False)
import collections
print(f"DONE clips read {n_clips}, qualifying episodes {n_eps}, new distinct {len(out)}")
print(collections.Counter(o["family"] for o in out).most_common())
print(collections.Counter(o["material"] for o in out))
