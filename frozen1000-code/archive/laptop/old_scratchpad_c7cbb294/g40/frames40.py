"""First source frame for the eval rows of the 40 missing gallery scenes that are not yet in eval_frames.json (same recipe as eval_frames.py, known NAS paths only)."""
import json, os, io, zipfile, subprocess
G = "/tmp/claude-1001/-/c7cbb294-f4ea-48b2-8784-be09b3873a5b/scratchpad/gallery"; OUT = G + "/eval_frames"
srs = json.load(open('/home/test/rss_real2sim_pipeline/queue/sim_ready_sources.json'))
E = json.load(open(G + "/eval_frames.json"))
DS = ('openaoe', 'holoassist', 'caryx', 'reka')
def dataset(p):
    parts = p.lower().split('/'); return next((d for d in DS if d in parts), 'runtime')
ids = [l.strip() for l in open(G + "/../m40.txt") if l.startswith("eval")]
for sid in ids:
    if sid in E: continue
    i = sid.split("__", 1)[1]; out = f"{OUT}/{sid}.jpg"; rec = dict(id=sid)
    src = ('/mnt/nas/' + srs[i]) if i in srs else (f"/mnt/nas/Finished_Scenes/sim_ready/{i}/source/{i.split('_')[0]}.MP4" if i.startswith("GX") else None)
    if src: rec['dataset'] = dataset(src); rec['source'] = src
    try:
        if src and src.lower().endswith('.r3d'):
            z = zipfile.ZipFile(src); from PIL import Image
            Image.open(io.BytesIO(z.read('rgbd/0.jpg'))).convert('RGB').save(out, quality=90); rec['how'] = 'r3d frame 0'
        elif src and os.path.exists(src):
            subprocess.run(['nice', '-n', '19', 'ffmpeg', '-loglevel', 'error', '-y', '-i', src, '-frames:v', '1', '-q:v', '3', out], check=True, timeout=300)
            rec['how'] = 'mp4 frame 0 (start of recording)' if not src.endswith('raw_video.mp4') else 'segment clip frame 0'
        else:
            rec['how'] = 'not found'
    except Exception as e:
        rec['how'] = f'error {type(e).__name__}'
    rec['frame'] = out if os.path.exists(out) else None
    E[sid] = rec; print(sid, rec['how'], rec.get('dataset'), flush=True)
json.dump(E, open(G + "/eval_frames.json", "w"), indent=1)
