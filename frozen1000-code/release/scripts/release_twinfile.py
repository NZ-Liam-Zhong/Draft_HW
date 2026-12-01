"""release_twinfile.py S SID : replace twin/scene.py from fixes_staged/<sid>/staged_twin with identity checks + full backup."""
import datetime, hashlib, json, os, shutil, subprocess, sys, fcntl
S, sid = sys.argv[1], sys.argv[2]
N = '/mnt/nas/Finished_Scenes/Usable_Scenes_1278'; LOG = f'{N}/RELEASE_LOG.tsv'; TAG = '.pre_twin_20261113'
GS = f'gs://rss-frozen1000-sync/fixes_staged/{sid}'
_LK = open(f'{S}/.release.lock', 'w'); fcntl.flock(_LK, fcntl.LOCK_EX)
import os as _osh
if _osh.path.exists('/tmp/claude-1001/-/c7cbb294-f4ea-48b2-8784-be09b3873a5b/scratchpad/release/HOLD_ALL'): print('HOLD_ALL: deploy window, no NAS writes'); raise SystemExit(3)
def die(m): print('ABORT TWIN', sid, m); sys.exit(2)
sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest()
import sys as _sys_nv, os as _os_nv; _sys_nv.path.insert(0, _os_nv.path.dirname(_os_nv.path.abspath(__file__))); import nasverify as _nv; _nv.install(globals())  # server-side (O_DIRECT) verify of NAS writes, coordinator 2026-11-21
d = f'{N}/{sid}'
if not os.path.isdir(d) or os.path.exists(d + TAG): die('missing scene or backup exists')
st = f'{S}/twin_stage/{sid}'; shutil.rmtree(st, ignore_errors=True); os.makedirs(st)
if subprocess.run(['gcloud', 'storage', 'cp', '-r', '-q', f'{GS}/staged_twin', f'{GS}/VERIFY.json', f'{GS}/ACCEPTED', f'{GS}/DIFF.patch', st + '/'], capture_output=True).returncode: die('download failed')
v = json.load(open(f'{st}/VERIFY.json'))
if v.get('verdict') != 'PASS' or not open(f'{st}/ACCEPTED').read().strip(): die('VERIFY/ACCEPTED')
diffs = [l.split()[1] for l in open(f'{st}/DIFF.patch') if l.startswith('+++ ')]
if [x.split('/')[-1] for x in diffs] != ['scene.py']: die(f'DIFF not scene.py-only: {diffs}')
if sha(f'{d}/twin/scene.py') != v.get('base_twin_scene_sha256'): die('NAS scene.py != VERIFY base')
if sha(f'{st}/staged_twin/scene.py') != v.get('staged_twin_scene_sha256'): die('staged scene.py != VERIFY staged sha')
for f in os.listdir(f'{st}/staged_twin'):
    if f != 'scene.py' and os.path.exists(f'{d}/twin/{f}') and sha(f'{d}/twin/{f}') != sha(f'{st}/staged_twin/{f}'): die(f'staged twin/{f} differs from NAS but DIFF lists only scene.py')
def sscopy(a, b):
    shutil.copyfile(a, b); shutil.copystat(a, b)
    if os.path.getsize(a) != os.path.getsize(b): die('backup size mismatch ' + b)
for dp, dn, fn in os.walk(d):
    rel = os.path.relpath(dp, d); od = d + TAG if rel == '.' else f'{d}{TAG}/{rel}'; os.makedirs(od, exist_ok=True)
    for f in fn: sscopy(f'{dp}/{f}', f'{od}/{f}')
old = sha(f'{d}/twin/scene.py')
shutil.copyfile(f'{st}/staged_twin/scene.py', f'{d}/twin/scene.py.tmp_release'); os.replace(f'{d}/twin/scene.py.tmp_release', f'{d}/twin/scene.py')
new = sha(f'{d}/twin/scene.py')
if new != v['staged_twin_scene_sha256']: die('write mismatch')
row = [datetime.datetime.now().astimezone().isoformat(timespec='seconds'), sid, 'TWIN (sewn bag, user decision)', 'twin/scene.py', f'twin/scene.py:{old}->{new}', d + TAG]
lo = open(LOG, newline='').read()
with open(LOG + '.tmp_release', 'w', newline='') as f: f.write(lo + '\t'.join(row) + '\n')
os.replace(LOG + '.tmp_release', LOG)
print('RELEASED TWIN', sid, old[:8], '->', new[:8])
