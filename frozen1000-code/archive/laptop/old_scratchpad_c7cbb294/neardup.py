import csv, json, collections, random
from pathlib import Path
R = Path.home() / "rss"; S = R / "sources"
rows = list(csv.DictReader(open(R / "rss_real2sim_pipeline/queue/queue.csv")))
def desc(sid):
    for n in ("job.json", "job.json.hold"):
        p = S / sid / n
        if p.exists(): return json.loads(p.read_text()).get("work_description", "")
    return None
by = collections.defaultdict(list)
for r in rows: by[(r["material"], r["cluster"])].append(r)
fam = collections.Counter(); shown = 0
random.seed(3)
keys = [k for k, v in by.items() if any(int(r["diversity_round"]) not in (1, 1001) and desc(r["scene_id"]) for r in v)]
for r in rows:
    if int(r["diversity_round"]) not in (1, 1001): fam[r["family"]] += 1
print("near-duplicates by family:", fam.most_common(12))
print("clusters with near-dups on host:", len(keys))
for k in random.sample(keys, min(8, len(keys))):
    v = by[k]; first = [r for r in v if int(r["diversity_round"]) in (1, 1001)]
    dups = [r for r in v if int(r["diversity_round"]) not in (1, 1001)]
    print(f"\n== cluster {k[1]} family={v[0]['family']} size={len(v)}")
    for r in first[:1]: print("  BUILT:", r["scene_id"][:40], "|", (desc(r["scene_id"]) or "?")[:150].replace("\n", " "))
    for r in [d for d in dups if desc(d["scene_id"])][:3]: print("  DUP:  ", r["scene_id"][:40], "|", desc(r["scene_id"])[:150].replace("\n", " "))
