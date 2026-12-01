"""Batch55 integration: pull the landed renders + current task text, fold them into gallery/renders (+manifest, relit.txt,
task_all.json), write renders/overleaf_b55.csv and pkg_frozen1000_b55.csv (scene_id,image for the current 1000), and
prune overleaf3/ (move tiles of scenes no longer in the 1000 to overleaf3_dropped/, drop stale tiles of re-rendered scenes)
so overleaf_pkg3.py rebuilds only what changed. Prints counts; writes b55/integrate55_result.json."""
import csv, json, os, shutil, subprocess, glob
S = "/tmp/claude-1001/-/c7cbb294-f4ea-48b2-8784-be09b3873a5b/scratchpad"; G = S + "/gallery"; X = S + "/g40/b55"; R = G + "/renders"
B = "gs://rss-frozen1000-sync"; env = dict(os.environ, CLOUDSDK_STORAGE_PROCESS_COUNT="1", CLOUDSDK_STORAGE_THREAD_COUNT="4")
sh = lambda *a: subprocess.run(list(a), capture_output=True, text=True, env=env)
want = [l.strip() for f in ("/list55.txt", "/list_tex44.txt") for l in open(X + f) if l.strip()]
os.makedirs(X + "/out/rss", exist_ok=True); os.makedirs(X + "/out/eval", exist_ok=True)
st = {}
for s in want:
    o = sh("gsutil", "cat", f"{B}/gallery_out/b55_status/{s}").stdout.strip(); st[s] = o or "no status"
sh("nice", "-n", "19", "gsutil", "-q", "-m", "rsync", f"{B}/gallery_out/rss", X + "/out/rss")
sh("nice", "-n", "19", "gsutil", "-q", "-m", "rsync", f"{B}/gallery_out/eval", X + "/out/eval")
T = json.load(open(G + "/task_all.json")); relit = [l.strip() for l in open(G + "/relit.txt") if l.strip()]
man = list(csv.reader(open(R + "/manifest.csv"))); head, body = man[0], man[1:]
new = {}; fails = {}
for s in want:
    if not st[s].startswith("ok"):
        fails[s] = st[s]; continue
    kind = st[s].split()[1]
    if kind == "rss":
        shutil.copyfile(f"{X}/out/rss/{s}.png", f"{R}/rss/{s}.png")
        new[s] = [s, "eval" if s.startswith("eval_") else s.split("__")[0], f"{R}/rss/{s}.png", "rendered_rss", "0"]
        if s in relit: relit.remove(s)
        tj = sh("gsutil", "cat", f"{B}/gallery_src2/{s}/twin/task.json").stdout
        try: t = json.loads(tj).get("instruction") or ""
        except Exception: t = ""
    else:
        for n in (s, s + "__relit"):
            if os.path.exists(f"{X}/out/eval/{n}.png"): shutil.copyfile(f"{X}/out/eval/{n}.png", f"{R}/eval/{n}.png")
        new[s] = [s, "eval", f"{R}/eval/{s}__relit.png", "eval_relit", "1"]
        if s not in relit: relit.append(s)
        tj = sh("gsutil", "cat", f"{B}/gallery_src2/{s}/task_definition.json").stdout
        try: t = json.loads(tj).get("task") or ""
        except Exception: t = ""
    if t: T[s] = t
body = [r for r in body if r[0] not in new] + list(new.values())
with open(R + "/manifest.csv", "w", newline="") as f: csv.writer(f).writerows([head] + body)
open(G + "/relit.txt", "w").write("\n".join(relit) + "\n"); json.dump(T, open(G + "/task_all.json", "w"))
with open(R + "/overleaf_b55.csv", "w", newline="") as f:
    w = csv.writer(f); w.writerow(["scene_id", "image"]); w.writerows([[r[0], r[2]] for r in new.values()])
# current 1000 + image per scene
sel = [r["scene_id"] for r in csv.DictReader(open(S + "/g40/FROZEN1000_PATHS.csv"))]
img = {r[0]: r[2] for r in body}
with open(G + "/pkg_frozen1000_b55.csv", "w", newline="") as f:
    w = csv.writer(f); w.writerow(["scene_id", "image"]); w.writerows([[s, img[s]] for s in sel if s in img])
# prune overleaf3 tiles
O = G + "/overleaf3/supp_renders"; D = G + "/overleaf3_dropped"; os.makedirs(D, exist_ok=True)
gaps = {r["scene_id"]: r["gallery_status"] for r in csv.DictReader(open("/home/test/Desktop/frozen1000_gallery_gaps.csv"))}
add13 = [s for s, g in gaps.items() if g.startswith("already rendered")]
dropped, stale = [], []
for p in glob.glob(O + "/*/*.jpg"):
    s = os.path.basename(p)[:-4]
    if s not in set(sel):
        shutil.move(p, f"{D}/{os.path.basename(os.path.dirname(p))}__{os.path.basename(p)}"); dropped.append(s)
    elif s in new or s in add13:
        os.remove(p); stale.append(s)
res = dict(rendered=len(new), failed=fails, dropped_tiles=len(dropped), stale_tiles_removed=len(stale),
           selection=len(sel), selection_with_image=sum(1 for s in sel if s in img), new_ids=list(new), add13=add13)
json.dump(res, open(X + "/integrate55_result.json", "w"), indent=1)
print({k: v for k, v in res.items() if k not in ("new_ids", "add13")})
