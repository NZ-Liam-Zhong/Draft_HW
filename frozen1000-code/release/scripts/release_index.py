"""release_index.py S [--sid SID ...] : release index for l2op (coordinator 2026-11-17).
Row per benchmark scene: sid <TAB> released isaac/scene.usda md5 (32 hex) <TAB> release utc <TAB> source (RELEASE_LOG | VERIFY | hashed | U).
Full build: md5 from my own records where exact (assemble_inplace/assemble_move rows carry the full scene.usda md5 and no later
scene-changing row exists); otherwise hash the NAS file sequentially (timeout 60 s -> U). With --sid: append fresh rows for those sids
(called after a release/rollback). Local file S/release_scene_md5.tsv is append-only; last row per sid wins; uploaded to gs."""
import csv, datetime, os, re, subprocess, sys
import sys as _sys_nv, os as _os_nv; _sys_nv.path.insert(0, _os_nv.path.dirname(_os_nv.path.abspath(__file__))); import nasverify as _nv; _nv.install(globals())  # server-side (O_DIRECT) verify of NAS writes, coordinator 2026-11-21
S = sys.argv[1]; N = '/mnt/nas/Finished_Scenes/Usable_Scenes_1278'; LOG = f'{N}/RELEASE_LOG.tsv'
OUT = f'{S}/release_scene_md5.tsv'; GS = 'gs://rss-frozen1000-sync/scratch/coordinator/release_scene_md5.tsv'
SCENE_TYPES = ('FILM', 'FIX', 'ASSEMBLE', 'REBUILD', 'E-RETROFIT', 'MOVE', 'REPOINT', 'ROLLBACK', 'SUPERSEDE', 'USDA_PATCH')
def utc(ts):
    try: return datetime.datetime.fromisoformat(ts).astimezone(datetime.timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')
    except Exception: return '-'
def usda_path(d):
    for p in (f'{d}/isaac/scene.usda', f'{d}/scene.usda'):
        if os.path.isfile(p): return p
    return None
def hash_nas(p):
    r = subprocess.run(['timeout', '60', 'nice', '-n', '19', 'md5sum', p], capture_output=True, text=True)
    return r.stdout.split()[0] if r.returncode == 0 and r.stdout else None
fr = list(csv.DictReader(open(f'{N}/FROZEN1000_PATHS.csv')))
rows = [l.split('\t') for l in open(LOG).read().splitlines()[1:]]
last = {}
for r in rows:
    if len(r) < 3 or not r[2].startswith(SCENE_TYPES): continue
    last[r[1]] = r
only = set(a for a in sys.argv[2:] if not a.startswith('--'))
out = []; cnt = {'RELEASE_LOG': 0, 'hashed': 0, 'U': 0, 'missing': 0}
for x in fr:
    d = x['path'].rstrip('/'); name = os.path.basename(d); sid = x['scene_id']
    if only and sid not in only and name not in only: continue
    r = last.get(name); md5 = None; src = None; ts = utc(r[0]) if r else '-'
    if r and r[2].startswith(('FILM+GOAL', 'FIX+FILM', 'FIX (twin+staged', 'ASSEMBLE')) and not only:
        m = re.search(r'isaac/scene\.usda md5 ([0-9a-f]{32})', '\t'.join(r[3:5]))
        if m: md5, src = m.group(1), 'RELEASE_LOG'
    if not md5:
        p = usda_path(d)
        if not p: cnt['missing'] += 1; out.append((sid, '-', ts, 'U')); continue
        md5 = hash_nas(p); src = 'hashed' if md5 else 'U'
        if not md5: md5 = '-'
    cnt[src] += 1; out.append((sid, md5, ts, src))
new = not os.path.exists(OUT)
with open(OUT, 'a') as f:
    if new: f.write('sid\tscene_usda_md5\trelease_utc\tsource\n')
    for o in out: f.write('\t'.join(o) + '\n')
H = 'rss-fix-l4f.asia-southeast1-c.domino-514406'
up = subprocess.run(f"scp -q -o BatchMode=yes {OUT} {H}:/tmp/release_scene_md5.tsv && ssh -o BatchMode=yes {H} 'gcloud storage cp -q /tmp/release_scene_md5.tsv {GS} && rm -f /tmp/release_scene_md5.tsv'", shell=True, capture_output=True, text=True)
print('rows', len(out), cnt, 'upload', 'ok' if up.returncode == 0 else 'FAILED ' + up.stderr[-200:])
