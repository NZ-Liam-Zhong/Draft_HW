"""Source frames (eval_frames.json) and task text (task_all.json) for the 34 restored gallery rows; same recipe as frames40.py."""
import json, os, io, zipfile, subprocess
from PIL import Image
G = "/tmp/claude-1001/-/c7cbb294-f4ea-48b2-8784-be09b3873a5b/scratchpad/gallery"; OUT = G + "/eval_frames"
srs = json.load(open('/home/test/rss_real2sim_pipeline/queue/sim_ready_sources.json'))
E = json.load(open(G + "/eval_frames.json")); T = json.load(open(G + "/task_all.json"))
DS = ('openaoe', 'holoassist', 'caryx', 'reka')
def dataset(p):
    parts = p.lower().split('/'); return next((d for d in DS if d in parts), 'runtime')
for line in open(G + "/../g40/jobs34.tsv"):
    sid, fmt, path = line.rstrip("\n").split("\t")
    if fmt == "rss":
        T.setdefault(sid, json.load(open(path + "/twin/task.json")).get("instruction", "")); continue
    t = json.load(open(path + "/task_definition.json")).get("task") or ""
    if t: T[sid] = t
    if (E.get(sid) or {}).get("frame"): continue
    i = sid.split("__", 1)[1]; out = f"{OUT}/{sid}.jpg"; rec = dict(id=sid)
    gx = f"/mnt/nas/Finished_Scenes/sim_ready/{i}/source/{i.split('_')[0]}.MP4" if i.startswith("GX") else None
    src = ('/mnt/nas/' + srs[i]) if i in srs else gx
    if src: rec['dataset'] = dataset(src); rec['source'] = src
    try:
        if src and src.lower().endswith('.r3d'):
            z = zipfile.ZipFile(src); Image.open(io.BytesIO(z.read('rgbd/0.jpg'))).convert('RGB').save(out, quality=90); rec['how'] = 'r3d frame 0'
        elif src and os.path.exists(src):
            subprocess.run(['nice', '-n', '19', 'ffmpeg', '-loglevel', 'error', '-y', '-i', src, '-frames:v', '1', '-q:v', '3', out], check=True, timeout=300)
            rec['how'] = 'segment clip frame 0' if src.endswith('raw_video.mp4') else 'mp4 frame 0 (start of recording)'
        else:
            rec['how'] = 'not found'
    except Exception as e:
        rec['how'] = f'error {type(e).__name__}'
    rec['frame'] = out if os.path.exists(out) else None
    E[sid] = rec; print(sid, rec['how'], rec.get('dataset'), flush=True)
json.dump(E, open(G + "/eval_frames.json", "w"), indent=1); json.dump(T, open(G + "/task_all.json", "w"))
