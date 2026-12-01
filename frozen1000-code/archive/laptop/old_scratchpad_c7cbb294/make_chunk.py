import json, re, sys, csv
k = sys.argv[1]
log = "/home/test/rss_real2sim_pipeline/queue/cut_newtasks.log"
ok = {json.loads(l)["scene_id"] for l in open(log) if l.startswith("{") and '"status": "ok"' in l}
queued = {r["scene_id"] for r in csv.DictReader(open("/home/test/rss_real2sim_pipeline/queue/queue.csv"))}
def sid(s): return re.sub(r"[^A-Za-z0-9_-]", "_", f"{s['clip_id'].replace(':', '__')}__t{int(s['t0']):04d}")
chunk = [s for s in json.load(open("segments_new_tasks.json")) if sid(s) in ok and sid(s) not in queued]
json.dump(chunk, open(f"segments_chunk{k}.json", "w"), indent=1, ensure_ascii=False)
open(f"chunk{k}_ids.txt", "w").write(",".join(sid(s) for s in chunk))
print(len(chunk), f"in chunk {k}")
