"""assemble_inplace.py S SID : Usable/<sid> + ACCEPTED film isaac + accepted goal (+twin files) -> swapped in one rename (full backup)."""
import datetime, hashlib, json, os, re, shutil, subprocess, sys, fcntl, tempfile
S, sid = sys.argv[1], sys.argv[2]
NOGOAL = '--no-goal' in sys.argv
ISTAGED = '--isaac-staged' in sys.argv
_pos = [a for a in sys.argv[1:] if not a.startswith('--')]
STAGE = _pos[2] if len(_pos) > 2 else sid
N = '/mnt/nas/Finished_Scenes/Usable_Scenes_1278'; LOG = f'{N}/RELEASE_LOG.tsv'
F = f'gs://rss-frozen1000-sync/fixes_staged/{STAGE}'; O = f'gs://rss-frozen1000-sync/film_reexport/out/{sid}'
lk = open(f'{S}/.release.lock', 'w'); fcntl.flock(lk, fcntl.LOCK_EX)
def _twinrel(p):
    parts = p.split('/')
    for i, x in enumerate(parts):
        if x.startswith('twin'): return 'twin/' + '/'.join(parts[i+1:])
    return None
def die(m): print('HOLD PAIR', sid, m); sys.exit(2)
sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest(); md5 = lambda p: hashlib.md5(open(p, 'rb').read()).hexdigest()
d = f'{N}/{sid}'; tmp = d + '.new_tmp'
if not os.path.isdir(d) or os.path.exists(tmp): die('scene missing or tmp exists')
TAG = next(t for t in ('.pre_pair_20261114', '.pre_pair2_20261114', '.pre_pair3_20261114') if not os.path.exists(d + t))
gls = lambda p: subprocess.run(['gcloud', 'storage', 'ls', p], capture_output=True).returncode == 0
if gls(f'{F}/HOLD') or (not ISTAGED and gls(f'{O}/HOLD')): die('HOLD present')
st = tempfile.mkdtemp(prefix='ap_', dir=S)
def get(*a, dest=st):
    os.makedirs(dest, exist_ok=True); return subprocess.run(['gcloud', 'storage', 'cp', '-r', '-q', *a, dest + '/'], capture_output=True).returncode == 0
if not get(f'{F}/VERIFY.json', f'{F}/ACCEPTED'): die('fix download (ACCEPTED missing?)')
if not NOGOAL and not get(f'{F}/goal_used.json'): die('goal_used.json missing')
get(f'{F}/results'); get(f'{F}/DIFF.patch'); get(f'{F}/staged_twin')
for x in subprocess.run(['gcloud', 'storage', 'ls', f'{F}/'], capture_output=True, text=True).stdout.split():
    if x.endswith('.npy'): get(x)
if ISTAGED:
    if not get(f'{F}/staged_isaac', dest=f'{st}/film'): die('staged_isaac download')
    os.rename(f'{st}/film/staged_isaac', f'{st}/film/isaac')
elif not get(f'{O}/isaac', f'{O}/VERIFY.json', f'{O}/ACCEPTED', dest=f'{st}/film'): die('film download')
fv = json.load(open(f'{st}/VERIFY.json')); ov = {} if ISTAGED else json.load(open(f'{st}/film/VERIFY.json'))
if fv.get('verdict') != 'PASS' or not open(f'{st}/ACCEPTED').read().strip(): die('goal VERIFY/ACCEPTED')
if not ISTAGED and (ov.get('verdict') != 'PASS' or not open(f'{st}/film/ACCEPTED').read().strip()): die('film VERIFY/ACCEPTED')
if not ISTAGED and not any(p in json.dumps(ov.get('export_settings') or {}) for p in ['cf4c0f97'] + open(f'{S}/film_pipe_ok.txt').read().split()): die('film pipe not approved')
fmd5 = md5(f'{st}/film/isaac/scene.usda')
if ISTAGED:
    _filmrel = any(l.split('\t')[1] == sid and l.split('\t')[2].startswith('FILM') for l in open(LOG).read().splitlines()[1:] if l.count('\t') >= 2)
    if _filmrel and md5(f'{d}/isaac/scene.usda') != fmd5: die('scene has a FILM release and staged_isaac differs: needs FIX+FILM (film re-export from fixed twin)')
_film_goal_ok = (not ISTAGED and str(((ov.get('export_settings') or {}).get('env') or {}).get('FR_L1_GOAL', '')).rstrip('/') == f'{F}/goal_used.json'
                 and ((ov.get('level1') or {}).get('reexport') or {}).get('pass') is True)
if (ISTAGED and fv.get('scene_usda_md5') and fv['scene_usda_md5'] != fmd5) or (not NOGOAL and fv.get('scene_usda_md5') != fmd5 and not _film_goal_ok): die(f'goal VERIFY scene_usda_md5 {str(fv.get("scene_usda_md5"))[:8]} != film {fmd5[:8]}')
twin_sp = f'{st}/staged_twin/scene.py' if os.path.exists(f'{st}/staged_twin/scene.py') else f'{d}/twin/scene.py'
if not ISTAGED and ov.get('base_twin_scene_sha256') != sha(twin_sp): die('film base != twin scene.py')
files = []
if os.path.exists(f'{st}/DIFF.patch'):
    pass  # empty DIFF ok only if no staged twin file differs from NAS (checked below)
    for ch in re.split(r'(?m)^(?=--- )', open(f'{st}/DIFF.patch').read()):
        m = re.search(r'(?m)^\+\+\+ (\S+)', ch)
        if not m: continue
        if '/isaac/' in '/' + m.group(1): continue  # isaac/ replaced wholesale (film out or staged_isaac)
        if m.group(1).split('/')[-1] in ('goal_used.json',): continue  # handled by the goal step
        rel = _twinrel(m.group(1))
        if not rel: die('DIFF entry not a twin path ' + m.group(1))
        sp = f'{st}/staged_twin/{rel[5:]}'
        if not os.path.exists(sp): die('DIFF file not staged ' + rel)
        b = f'{st}/b{len(files)}'; shutil.copyfile(f'{d}/{rel}', b); pf = f'{st}/p{len(files)}'; open(pf, 'w').write(ch); o = f'{st}/o{len(files)}'
        if subprocess.run(['patch', '-s', '-o', o, b, pf], capture_output=True).returncode or sha(o) != sha(sp): die(f'{rel}: base mismatch')
        files.append(rel)
extra = []
for _x in [(_y.get('path') if isinstance(_y, dict) else _y) for _y in (fv.get('changed_files') or fv.get('changed_twin_files') or [])]:
    if not _x: continue
    _r = _twinrel(_x) if 'twin' in _x else None
    if not _r or _r in files or _r.split('/')[-1] in ('twin_info.json', 'MUJOCO_LOG.TXT'): continue
    _sp = f'{st}/staged_twin/{_r[5:]}'
    if not os.path.exists(_sp): die('changed_files entry not staged ' + _x)
    if os.path.exists(f'{d}/{_r}') and _r.endswith(('.py', '.json', '.md')): die(f'{_r} is a text file changed but not in DIFF.patch')
    extra.append(_r)
if os.path.isdir(f'{st}/staged_twin'):
    for f in os.listdir(f'{st}/staged_twin'):
        sp = f'{st}/staged_twin/{f}'
        if os.path.isfile(sp) and f'twin/{f}' not in files and f'twin/{f}' not in extra and f not in ('twin_info.json', 'MUJOCO_LOG.TXT'):
            if not os.path.exists(f'{d}/twin/{f}') or sha(sp) != sha(f'{d}/twin/{f}'): die(f'staged twin/{f} differs from NAS but is not in DIFF.patch (refuse: fix the DIFF)')
need = set()
if NOGOAL: goal_json = None
def walk(x):
    if isinstance(x, dict): [walk(y) for y in x.values()]
    elif isinstance(x, list): [walk(y) for y in x]
    elif isinstance(x, str) and x.endswith('.npy'): need.add(x)
npys = {}
if not NOGOAL: walk(json.load(open(f'{st}/goal_used.json')))
for n in need:
    h = [os.path.join(dp, n) for dp, dn, fn in os.walk(st) if n in fn and '/film' not in dp]
    if '/' in n or not h: die('goal npy missing ' + n)
    npys[n] = h[0]
_c = [os.path.join(dp, 'level1_result.json') for dp, dn, fn in os.walk(f'{st}/results') if 'level1_result.json' in fn] if os.path.isdir(f'{st}/results') else []
l1 = next((c for c in _c if '/after/' in c), _c[0] if _c else None)
if not NOGOAL and (not l1 or json.load(open(l1)).get('pass') is not True): die('goal level1_result not pass')
for rel in ([] if NOGOAL else ['level1/doability/goal.json'] + [f'level1/doability/{n}' for n in npys]):
    if os.path.exists(f'{d}/{rel}'): die(f'{rel} exists (second goal: handle by hand)')
def cp(a, b):
    shutil.copyfile(a, b); shutil.copystat(a, b)
    if os.path.getsize(a) != os.path.getsize(b): die('copy size ' + b)
for dp, dn, fn in os.walk(d):
    rel = os.path.relpath(dp, d)
    if rel == 'isaac' or rel.startswith('isaac/'): continue
    od = tmp if rel == '.' else f'{tmp}/{rel}'; os.makedirs(od, exist_ok=True)
    for f in fn: cp(f'{dp}/{f}', f'{od}/{f}')
shutil.copytree(f'{st}/film/isaac', f'{tmp}/isaac')
for rel in files + extra:
    os.makedirs(os.path.dirname(f'{tmp}/{rel}'), exist_ok=True); shutil.copyfile(f'{st}/staged_twin/{rel[5:]}', f'{tmp}/{rel}')
if not NOGOAL:
    os.makedirs(f'{tmp}/level1/doability/level1', exist_ok=True)
    shutil.copyfile(f'{st}/goal_used.json', f'{tmp}/level1/doability/goal.json')
    for n, p in npys.items(): shutil.copyfile(p, f'{tmp}/level1/doability/{n}')
    shutil.copyfile(l1, f'{tmp}/level1/doability/level1/level1_result.json')
if md5(f'{tmp}/isaac/scene.usda') != fmd5: die('tmp verify (tmp left)')
os.rename(d, d + TAG); os.rename(tmp, d)
row = [datetime.datetime.now().astimezone().isoformat(timespec='seconds'), sid, ('FIX (twin+staged isaac, bucket)' if ISTAGED else 'FIX+FILM (twin+isaac)') if NOGOAL else 'FILM+GOAL (pair)', ','.join(files + extra + ['isaac/*'] + ([] if NOGOAL else ['level1/doability/*'])), f'isaac/scene.usda md5 {fmd5}' + ('' if NOGOAL else f';goal md5 {md5(d + "/level1/doability/goal.json")}'), d + TAG]
lo = open(LOG, newline='').read(); open(LOG + '.tmp_release', 'w', newline='').write(lo + '\t'.join(row) + '\n'); os.replace(LOG + '.tmp_release', LOG)
if not ISTAGED: open(f'{S}/released_film.txt', 'a').write(sid + '\n')
open(f'{S}/released.txt', 'a').write(sid + '\n')
_wf = f'{S}/pair_wait.json'
if os.path.exists(_wf):
    _w = json.load(open(_wf)); _w.pop(sid, None); json.dump(_w, open(_wf, 'w'))
if not NOGOAL: open(f'{S}/released_goal.txt', 'a').write(sid + '\n')
if not ISTAGED: os.makedirs(f'{S}/film_acc', exist_ok=True); open(f'{S}/film_acc/{sid}', 'w').write(open(f'{st}/film/ACCEPTED').read())
shutil.rmtree(st, ignore_errors=True); print('RELEASED PAIR', sid, 'film', fmd5[:8], 'goal +', len(npys), 'npy', files)
