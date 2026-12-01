"""release_goal.py S SID : add an accepted Level 1 goal (goal-only fix) to a released scene. Requires NAS isaac/ == film out isaac/."""
import datetime, hashlib, json, os, shutil, subprocess, sys, fcntl
S, sid = sys.argv[1], sys.argv[2]
_pos = [a for a in sys.argv[1:] if not a.startswith('--')]
STAGE = _pos[2] if len(_pos) > 2 else sid
REPLACE_GOAL = '--replace-goal' in sys.argv
N = '/mnt/nas/Finished_Scenes/Usable_Scenes_1278'; LOG = f'{N}/RELEASE_LOG.tsv'; TAG = '.pre_goal_20261113'
GS = f'gs://rss-frozen1000-sync/fixes_staged/{STAGE}'; FO = f'gs://rss-frozen1000-sync/film_reexport/out/{sid}/isaac'
_LK = open(f'{S}/.release.lock', 'w'); fcntl.flock(_LK, fcntl.LOCK_EX)
import os as _osh
if _osh.path.exists('/tmp/claude-1001/-/c7cbb294-f4ea-48b2-8784-be09b3873a5b/scratchpad/release/HOLD_ALL'): print('HOLD_ALL: deploy window, no NAS writes'); raise SystemExit(3)
def die(m): print('ABORT GOAL', sid, m); sys.exit(2)
def sha(p):
    h = hashlib.sha256()
    with open(p, 'rb') as f:
        for b in iter(lambda: f.read(1 << 20), b''): h.update(b)
    return h.hexdigest()
import sys as _sys_nv, os as _os_nv; _sys_nv.path.insert(0, _os_nv.path.dirname(_os_nv.path.abspath(__file__))); import nasverify as _nv; _nv.install(globals())  # server-side (O_DIRECT) verify of NAS writes, coordinator 2026-11-21
def tree(d):
    o = {}
    for dp, dn, fn in os.walk(d):
        for f in fn: p = os.path.join(dp, f); o[os.path.relpath(p, d)] = sha(p)
    return o
d = f'{N}/{sid}'
_bl = [x for x in open(f'{S}/block_prefix.txt').read().split() if sid.startswith(x) or sid.split('__', 1)[-1].startswith(x)]  # 2026-11-21: goal route honours block_prefix too
if _bl:
    _ex = f'{S}/goal_block_exception.txt'; _el = open(_ex).read().split() if os.path.exists(_ex) else []
    if sid not in _el: die(f'blocked (block_prefix {_bl[0]}); a one-time coordinator exception goes in goal_block_exception.txt')
    open(_ex, 'w').write(''.join(x + '\n' for x in _el if x != sid))  # one-time: consumed
    open(f'{S}/HOLD_NOTES.txt', 'a').write(f"{datetime.datetime.utcnow().strftime('%Y-%m-%dT%H:%M:%SZ')} GOAL-ROUTE BLOCK EXCEPTION consumed for {sid} (coordinator one-time; block_prefix {_bl[0]} stays for film/pair)\n")
if not os.path.isdir(d): die('scene not in Usable')
if os.path.exists(d + TAG):
    if REPLACE_GOAL and not os.path.exists(d + '.pre_goal2_20261114'): TAG = '.pre_goal2_20261114'
    else: die('goal backup exists')
st = f'{S}/goal_stage/{sid}'; shutil.rmtree(st, ignore_errors=True); os.makedirs(st)
r = subprocess.run(['nice', '-n', '19', 'gcloud', 'storage', 'cp', '-r', '-q', f'{GS}/ACCEPTED', f'{GS}/VERIFY.json', f'{GS}/goal_used.json', f'{GS}/results', st + '/'], capture_output=True, text=True)
_ls = subprocess.run(['gcloud', 'storage', 'ls', f'{GS}/'], capture_output=True, text=True).stdout.split()
_npys_root = [x for x in _ls if x.endswith('.npy')]
if _npys_root: subprocess.run(['nice', '-n', '19', 'gcloud', 'storage', 'cp', '-q', *_npys_root, st + '/'], capture_output=True)
for _d in [x for x in _ls if x.rstrip('/').split('/')[-1].startswith('goal_') and x.endswith('/')]:
    subprocess.run(['nice', '-n', '19', 'gcloud', 'storage', 'cp', '-r', '-q', _d.rstrip('/'), st + '/'], capture_output=True)
if r.returncode: die('download failed')
if not open(f'{st}/ACCEPTED').read().strip(): die('ACCEPTED empty')
v = json.load(open(f'{st}/VERIFY.json'))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import l2only as _l2
_tk = f'{N}/{sid}/twin/task.json'
L2ONLY = v.get('verdict') != 'PASS' and os.path.exists(_tk) and _l2.check(v, json.load(open(_tk))) is None
if v.get('verdict') != 'PASS' and not L2ONLY: die('VERIFY not PASS')
_md5 = v.get('scene_usda_md5') or v.get('released_scene_usda_md5')
if _md5:
    if hashlib.md5(open(f'{d}/isaac/scene.usda', 'rb').read()).hexdigest() != _md5: die(f'NAS isaac/scene.usda md5 != VERIFY.scene_usda_md5 {_md5[:8]} (release the matching FILM first)')
else:
    r = subprocess.run(['nice', '-n', '19', 'gcloud', 'storage', 'cp', '-r', '-q', FO, st + '/film/'], capture_output=True, text=True)
    if r.returncode: die('no scene_usda_md5 and film isaac download failed')
    if tree(f'{st}/film/isaac') != tree(f'{d}/isaac'): die('NAS isaac/ != film export the goal was validated on')
l1 = None
_c = [os.path.join(dp, 'level1_result.json') for dp, dn, fn in os.walk(f'{st}/results') if 'level1_result.json' in fn]
l1 = next((c for c in _c if '/after/' in c), _c[0] if _c else None)
if not l1: die('no level1_result.json under results/')
res = json.load(open(l1))
if L2ONLY:
    if _l2.check(v, json.load(open(_tk)), res) is not None: die('L2-only evidence: ' + str(_l2.check(v, json.load(open(_tk)), res)))
elif res.get('pass') is not True or res.get('stable') is not True: die('level1_result not pass+stable')
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import integrity as _ig  # USER-approved integrity gate 2026-11-20
_igb = _ig.route_check(sid, d, None, f'{st}/goal_used.json', f'{st}/results', None)
if _igb: die('INTEGRITY: ' + '; '.join(_igb)[:500])
new = {'level1/doability/goal.json': f'{st}/goal_used.json', 'level1/doability/level1/level1_result.json': l1}
# deformable_points .npy files resolve against the goal file's own directory: ship them beside goal.json
_gj = json.load(open(f'{st}/goal_used.json'))
_need = set()
def _walk(x):
    if isinstance(x, dict): [ _walk(y) for y in x.values() ]
    elif isinstance(x, list): [ _walk(y) for y in x ]
    elif isinstance(x, str) and x.endswith('.npy'): _need.add(x)
_walk(_gj)
for _n in sorted(_need):
    if '/' in _n or '..' in _n: die(f'goal references non-local npy path {_n}')
    _src = None
    for dp, dn, fn in os.walk(st):
        if _n in fn: _src = os.path.join(dp, _n); break
    if not _src: die(f'goal npy {_n} not found in staged dir')
    new[f'level1/doability/{_n}'] = _src
for rel in new:
    if os.path.exists(f'{d}/{rel}') and not REPLACE_GOAL: die(f'{rel} already exists (would overwrite)')
# full backup (server-side copy), then add files
def sscopy(a, b):
    with open(a, 'rb') as x, open(b, 'wb') as y:
        n = os.fstat(x.fileno()).st_size; off = 0
        while off < n:
            k = os.copy_file_range(x.fileno(), y.fileno(), n - off)
            if k == 0: break
            off += k
    shutil.copystat(a, b)
for dp, dn, fn in os.walk(d):
    rel = os.path.relpath(dp, d); od = d + TAG if rel == '.' else f'{d}{TAG}/{rel}'; os.makedirs(od, exist_ok=True)
    for f in fn: sscopy(f'{dp}/{f}', f'{od}/{f}')
out = []
for rel, src in new.items():
    _old = sha(f'{d}/{rel}') if os.path.exists(f'{d}/{rel}') else ''
    os.makedirs(os.path.dirname(f'{d}/{rel}'), exist_ok=True); shutil.copyfile(src, f'{d}/{rel}')
    h = sha(f'{d}/{rel}')
    if h != sha(src): die('write mismatch ' + rel)
    out.append(f'{rel}:{_old}->{h}')
row = [datetime.datetime.now().astimezone().isoformat(timespec='seconds'), sid, 'GOAL (replaces shipped goal)' if REPLACE_GOAL else 'GOAL', ','.join(new), ';'.join(out), d + TAG]
if L2ONLY: row[2] += ' L2_ONLY'
lo = open(LOG, newline='').read()
with open(LOG + '.tmp_release', 'w', newline='') as f: f.write(lo + '\t'.join(row) + '\n')
os.replace(LOG + '.tmp_release', LOG)
print('RELEASED GOAL', sid, f"L1 {res.get('checks')}")
