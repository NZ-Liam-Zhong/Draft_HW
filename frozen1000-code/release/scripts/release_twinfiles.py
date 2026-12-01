"""release_twinfiles.py S SID : release changed twin files from fixes_staged/<sid>/staged_twin; base proven by applying DIFF.patch to the live NAS file."""
import datetime, hashlib, json, os, re, shutil, subprocess, sys, fcntl, tempfile
S, sid = sys.argv[1], sys.argv[2]
STAGE = sys.argv[3] if len(sys.argv) > 3 else sid
N = '/mnt/nas/Finished_Scenes/Usable_Scenes_1278'; LOG = f'{N}/RELEASE_LOG.tsv'; GS = f'gs://rss-frozen1000-sync/fixes_staged/{STAGE}'
_LK = open(f'{S}/.release.lock', 'w'); fcntl.flock(_LK, fcntl.LOCK_EX)
import os as _osh
if _osh.path.exists('/tmp/claude-1001/-/c7cbb294-f4ea-48b2-8784-be09b3873a5b/scratchpad/release/HOLD_ALL'): print('HOLD_ALL: deploy window, no NAS writes'); raise SystemExit(3)
def _twinrel(p):
    parts = p.split('/')
    for i, x in enumerate(parts):
        if x.startswith('twin') or x == 'staged_twin': return 'twin/' + '/'.join(parts[i+1:])
    return None
def die(m): print('ABORT TWINFILES', sid, m); sys.exit(2)
sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest()
import sys as _sys_nv, os as _os_nv; _sys_nv.path.insert(0, _os_nv.path.dirname(_os_nv.path.abspath(__file__))); import nasverify as _nv; _nv.install(globals())  # server-side (O_DIRECT) verify of NAS writes, coordinator 2026-11-21
d = f'{N}/{sid}'
if not os.path.isdir(d): die('scene not in Usable')
bl = open(f'{S}/block_prefix.txt').read().split() if os.path.exists(f'{S}/block_prefix.txt') else []
if any(sid.startswith(p) or sid.split('__', 1)[-1].startswith(p) for p in bl): die('blocked')
if subprocess.run(['gcloud', 'storage', 'ls', f'{GS}/HOLD'], capture_output=True).returncode == 0: die('HOLD')
st = tempfile.mkdtemp(prefix='tf_', dir=f'{S}')
EV = subprocess.run(['gcloud', 'storage', 'ls', f'{GS}/staged_twin/'], capture_output=True).returncode != 0
SRC = 'staged' if EV else 'staged_twin'; PFX = '' if EV else 'twin/'
if subprocess.run(['gcloud', 'storage', 'cp', '-r', '-q', f'{GS}/{SRC}', f'{GS}/VERIFY.json', f'{GS}/ACCEPTED', f'{GS}/DIFF.patch', st + '/'], capture_output=True).returncode: die('download')
v = json.load(open(f'{st}/VERIFY.json'))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import l2only as _l2
L2ONLY = False
if v.get('verdict') != 'PASS' and os.path.exists(f'{st}/{SRC}/task.json'):
    _r = _l2.check(v, json.load(open(f'{st}/{SRC}/task.json')))
    if _r is None: L2ONLY = True
if (v.get('verdict') != 'PASS' and not L2ONLY) or not open(f'{st}/ACCEPTED').read().strip(): die('VERIFY/ACCEPTED')
_su = f'{d}/scene.usda' if EV else f'{d}/isaac/scene.usda'
if v.get('scene_usda_md5') and hashlib.md5(open(_su, 'rb').read()).hexdigest() != v['scene_usda_md5']: die('NAS scene.usda md5 != VERIFY.scene_usda_md5')
txt = open(f'{st}/DIFF.patch').read()
if os.path.exists(f'{st}/DIFF.patch') and os.path.getsize(f'{st}/DIFF.patch') == 0: die('DIFF.patch is EMPTY (0 bytes): fixer must regenerate it')
chunks = re.split(r'(?m)^(?=--- )', txt); files = []
for ch in chunks:
    m = re.search(r'(?m)^\+\+\+ (\S+)', ch)
    if not m: continue
    _p = m.group(1)
    if EV:
        rel = _p.split('staged/', 1)[-1] if 'staged/' in _p else _p.split(f'{sid}/', 1)[-1]
        rel = re.sub(r'^(b/|a/)', '', rel)
    else:
        rel = _twinrel(_p)
    if not rel or not os.path.exists(f"{st}/{SRC}/{rel[len(PFX):]}"): die(f'DIFF entry {_p} not a staged file')
    _create = re.search(r'(?m)^--- /dev/null', ch) or re.search(r'(?m)^@@ -0,0 ', ch)
    if not os.path.exists(f'{d}/{rel}') and not _create: die(f'{rel} not on NAS')
    if os.path.exists(f'{d}/{rel}') and _create: die(f'{rel} exists on NAS but DIFF hunk is a file creation')
    cp = f'{st}/base_{len(files)}'
    if _create: open(cp, 'w').close()  # new file created by the fix
    else: shutil.copyfile(f'{d}/{rel}', cp)
    pf = f'{st}/chunk_{len(files)}.patch'; open(pf, 'w').write(ch)
    out = f'{st}/patched_{len(files)}'
    r = subprocess.run(['patch', '-s', '-o', out, cp, pf], capture_output=True, text=True)
    if r.returncode or sha(out) != sha(f"{st}/{SRC}/{rel[len(PFX):]}"): die(f'{rel}: DIFF applied to live NAS file != staged (base mismatch)')
    files.append(rel)
if not files: die('no files in DIFF')
if not EV:
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import integrity as _ig  # USER-approved integrity gate 2026-11-20
    for _x in ('goal_used.json', 'results'): subprocess.run(['gcloud', 'storage', 'cp', '-r', '-q', f'{GS}/{_x}', st + '/'], capture_output=True)  # separately: a missing goal_used.json must not drop results
    _igb = _ig.route_check(sid, d, f'{st}/{SRC}/task.json', f'{st}/goal_used.json', f'{st}/results', None)
    if _igb: die('INTEGRITY: ' + '; '.join(_igb)[:500])
if 'twin/twin_info.json' in files:  # coordinator 2026-11-20 (fxq2): a pose-map cache is valid only for the exact released scene.py + manifest
    _sh1 = lambda b: hashlib.sha1(b).hexdigest()
    _ti = json.load(open(f'{st}/{SRC}/twin_info.json'))
    _sp, _mf = _sh1(open(f'{d}/twin/scene.py', 'rb').read()), _sh1(open(f'{d}/isaac/manifest.json', 'rb').read())
    if _ti.get('scene_py_sha1') != _sp: die(f"twin_info scene_py_sha1 {str(_ti.get('scene_py_sha1'))[:8]} != NAS scene.py {_sp[:8]}")
    if _ti.get('key_sha1') != _sh1((_sp + _mf).encode()): die(f"twin_info key_sha1 {str(_ti.get('key_sha1'))[:8]} != sha1(sha1(scene.py)+sha1(manifest)) of the release")
    _deg = [r for r in _ig.results_under(f'{st}/results') if 'name_map_degraded' in json.dumps(r)]
    if not os.path.isdir(f'{st}/results') or not _ig.results_under(f'{st}/results'): die('twin_info: no staged L1 results to show the cache is used')
    if _deg: die(f'twin_info: {len(_deg)} staged L1 result(s) report name_map_degraded')
for f in ([] if EV else os.listdir(f'{st}/staged_twin')):
    p = f'{st}/staged_twin/{f}'; rel = f'twin/{f}'
    if os.path.isfile(p) and rel not in files and os.path.exists(f'{d}/{rel}') and sha(p) != sha(f'{d}/{rel}') and f not in ('twin_info.json', 'MUJOCO_LOG.TXT'): die(f'{rel} differs but not in DIFF')
TAG = next(t for t in ('.pre_fix_20261112', '.pre_fix2_20261113', '.pre_fix3_20261114') if not os.path.exists(d + t))
for dp, dn, fn in os.walk(d):
    rel = os.path.relpath(dp, d); od = d + TAG if rel == '.' else f'{d}{TAG}/{rel}'; os.makedirs(od, exist_ok=True)
    for f in fn:
        shutil.copyfile(f'{dp}/{f}', f'{od}/{f}'); shutil.copystat(f'{dp}/{f}', f'{od}/{f}')
        if os.path.getsize(f'{dp}/{f}') != os.path.getsize(f'{od}/{f}'): die('backup size mismatch')
out = []
for rel in files:
    o = sha(f'{d}/{rel}') if os.path.exists(f'{d}/{rel}') else '-'; os.makedirs(os.path.dirname(f'{d}/{rel}'), exist_ok=True); shutil.copyfile(f'{st}/{SRC}/{rel[len(PFX):]}', f'{d}/{rel}.tmp_release'); os.replace(f'{d}/{rel}.tmp_release', f'{d}/{rel}')
    n = sha(f'{d}/{rel}')
    if n != sha(f'{st}/{SRC}/{rel[len(PFX):]}'): die('write mismatch ' + rel)
    out.append(f'{rel}:{o}->{n}')
cat = os.environ.get('RELEASE_CAT') or ('E-FILES' if EV else 'TWINFILES')
if L2ONLY: cat += ' L2_ONLY'
row = [datetime.datetime.now().astimezone().isoformat(timespec='seconds'), sid, cat, ','.join(files), ';'.join(out), d + TAG]
lo = open(LOG, newline='').read(); open(LOG + '.tmp_release', 'w', newline='').write(lo + '\t'.join(row) + '\n'); os.replace(LOG + '.tmp_release', LOG)
with open(f'{S}/released.txt', 'a') as f: f.write(sid + '\n')
shutil.rmtree(st, ignore_errors=True)
print('RELEASED TWINFILES', sid, files)
