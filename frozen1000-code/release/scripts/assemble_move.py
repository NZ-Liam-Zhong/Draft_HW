"""assemble_move.py S SID : rss/<sid> + accepted fix (twin files [+goal]) + ACCEPTED film isaac -> Usable/<sid> in one atomic rename."""
import csv, datetime, hashlib, io, json, os, re, shutil, subprocess, sys, fcntl, tempfile
S, sid = sys.argv[1], sys.argv[2]
ISTAGED = '--isaac-staged' in sys.argv
SHIPPED = '--isaac-shipped' in sys.argv  # coordinator 2026-11-15: task-only fix on the unchanged shipped bundle (rss/<sid>/isaac kept as is)
if SHIPPED: ISTAGED = True  # no film checks; fix VERIFY scene_usda_md5 must equal the shipped scene.usda (checked below)
_pos = [a for a in sys.argv[1:] if not a.startswith('--')]
STAGE = _pos[2] if len(_pos) > 2 else sid
N = '/mnt/nas/Finished_Scenes/Usable_Scenes_1278'; LOG = f'{N}/RELEASE_LOG.tsv'; BAK = '.bak_release1112'
F = f'gs://rss-frozen1000-sync/fixes_staged/{STAGE}'; O = f'gs://rss-frozen1000-sync/film_reexport/out/{sid}'
lk = open(f'{S}/.release.lock', 'w'); fcntl.flock(lk, fcntl.LOCK_EX)
import os as _osh
if _osh.path.exists('/tmp/claude-1001/-/c7cbb294-f4ea-48b2-8784-be09b3873a5b/scratchpad/release/HOLD_ALL'): print('HOLD_ALL: deploy window, no NAS writes'); raise SystemExit(3)
def _twinrel(p):
    parts = p.split('/')
    for i, x in enumerate(parts):
        if x.startswith('twin') or x == 'staged_twin': return 'twin/' + '/'.join(parts[i+1:])
    return None
def die(m): print('HOLD ASSEMBLE', sid, m); sys.exit(2)
sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest(); md5 = lambda p: hashlib.md5(open(p, 'rb').read()).hexdigest()
import sys as _sys_nv, os as _os_nv; _sys_nv.path.insert(0, _os_nv.path.dirname(_os_nv.path.abspath(__file__))); import nasverify as _nv; _nv.install(globals())  # server-side (O_DIRECT) verify of NAS writes, coordinator 2026-11-21
src = f'/mnt/nas/Finished_Scenes/rss/{sid}'; tgt = f'{N}/{sid}'; tmp = tgt + '.new_tmp'; bak = src + '.pre_move_20261113'
if not os.path.isdir(src): die('rss source missing')
for x in (tgt, tmp, bak):
    if os.path.exists(x): die('exists ' + x)
fp = f'{N}/FROZEN1000_PATHS.csv'; P = list(csv.reader(io.StringIO(open(fp, newline='').read()))); c = {k: i for i, k in enumerate(P[0])}
hit = [r for r in P[1:] if r and r[c['scene_id']] == sid]
if len(hit) != 1 or hit[0][c['path']] != src: die('FROZEN row not rss/<sid>')
gls = lambda p: subprocess.run(['gcloud', 'storage', 'ls', p], capture_output=True).returncode == 0
if gls(f'{F}/HOLD') or (not ISTAGED and gls(f'{O}/HOLD')): die('HOLD present')
if not gls(f'{F}/ACCEPTED'): die('fix not ACCEPTED')
if not ISTAGED and not gls(f'{O}/ACCEPTED'): die('film out not ACCEPTED')
st = tempfile.mkdtemp(prefix='am_', dir=S)
def get(*a, dest=st):
    os.makedirs(dest, exist_ok=True)
    return subprocess.run(['gcloud', 'storage', 'cp', '-r', '-q', *a, dest + '/'], capture_output=True).returncode == 0
if not get(f'{F}/staged_twin', f'{F}/VERIFY.json', f'{F}/ACCEPTED', f'{F}/DIFF.patch'): die('fix download')
get(f'{F}/goal_used.json'); get(f'{F}/results')
for x in subprocess.run(['gcloud', 'storage', 'ls', f'{F}/'], capture_output=True, text=True).stdout.split():
    if x.endswith('.npy'): get(x)
if SHIPPED:
    if not os.path.isfile(f'{src}/isaac/scene.usda'): die('shipped isaac missing')
    shutil.copytree(f'{src}/isaac', f'{st}/film/isaac')
elif ISTAGED:
    if not get(f'{F}/staged_isaac', dest=f'{st}/film'): die('staged_isaac download')
    os.rename(f'{st}/film/staged_isaac', f'{st}/film/isaac')
elif not get(f'{O}/isaac', f'{O}/VERIFY.json', f'{O}/ACCEPTED', dest=f'{st}/film'): die('film download')
fv = json.load(open(f'{st}/VERIFY.json')); ov = {} if ISTAGED else json.load(open(f'{st}/film/VERIFY.json'))
if fv.get('verdict') != 'PASS' or not open(f'{st}/ACCEPTED').read().strip(): die('fix VERIFY/ACCEPTED')
if not ISTAGED and (ov.get('verdict') != 'PASS' or not open(f'{st}/film/ACCEPTED').read().strip()): die('film VERIFY/ACCEPTED')
if not ISTAGED and not any(p in json.dumps(ov.get('export_settings') or {}) for p in ['cf4c0f97'] + open(f'{S}/film_pipe_ok.txt').read().split()): die('film pipe not approved')
if not ISTAGED:
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)));
    import pipecheck as _pc
    if _pc.check(ov.get('export_settings')): die(_pc.check(ov.get('export_settings')))
tsha = sha(f'{st}/staged_twin/scene.py' if os.path.exists(f'{st}/staged_twin/scene.py') else f'{src}/twin/scene.py')  # fix may leave scene.py as shipped
if not ISTAGED:  # same film-bundle holds as the other routes
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import l1bug as _l1bug, safeguard as _sg
    _lb = _l1bug.check(sid, open(f'{st}/film/ACCEPTED').read(), ov)
    if _lb: die(_lb)
    if _sg.check(sid, STAGE if STAGE != sid else None, fv): die(_sg.check(sid, STAGE if STAGE != sid else None, fv))
if not ISTAGED and ov.get('base_twin_scene_sha256') != tsha: die(f'film base {str(ov.get("base_twin_scene_sha256"))[:8]} != staged twin scene.py {tsha[:8]}')
fmd5 = md5(f'{st}/film/isaac/scene.usda')
if (ISTAGED and fv.get('scene_usda_md5') != fmd5) or (fv.get('scene_usda_md5') and fv['scene_usda_md5'] != fmd5): die(f'goal/fix VERIFY scene_usda_md5 != film {fmd5[:8]}')
# twin files: prove base by applying DIFF to the rss source
files = []
if os.path.exists(f'{st}/DIFF.patch') and os.path.getsize(f'{st}/DIFF.patch') == 0: die('DIFF.patch is EMPTY (0 bytes): fixer must regenerate it')
for ch in re.split(r'(?m)^(?=--- )', open(f'{st}/DIFF.patch').read()):
    m = re.search(r'(?m)^\+\+\+ (\S+)', ch)
    if not m: continue
    rel = _twinrel(m.group(1))
    if not rel: die('DIFF entry not a twin path ' + m.group(1))
    if rel.split('/')[-1] in ('twin_info.json', 'MUJOCO_LOG.TXT'): continue
    sp = f'{st}/staged_twin/{rel[5:]}'
    if not os.path.exists(sp): die('DIFF file not staged ' + rel)
    if os.path.exists(f'{src}/{rel}'):
        b = f'{st}/b{len(files)}'; shutil.copyfile(f'{src}/{rel}', b); pf = f'{st}/p{len(files)}'; open(pf, 'w').write(ch); o = f'{st}/o{len(files)}'
        if subprocess.run(['patch', '-s', '-o', o, b, pf], capture_output=True).returncode or sha(o) != sha(sp): die(f'{rel}: DIFF on rss source != staged (base mismatch)')
    files.append(rel)
for f in os.listdir(f'{st}/staged_twin'):
    p = f'{st}/staged_twin/{f}'
    if os.path.isfile(p) and f'twin/{f}' not in files and f'twin/{f}' not in [(_y.get('path') if isinstance(_y, dict) else _y) for _y in (fv.get('changed_files') or [])] and os.path.exists(f'{src}/twin/{f}') and sha(p) != sha(f'{src}/twin/{f}') and f not in ('twin_info.json', 'MUJOCO_LOG.TXT'): die(f'twin/{f} differs but not in DIFF')
extra = []
for x in [(_y.get('path') if isinstance(_y, dict) else _y) for _y in (fv.get('changed_files') or [])]:
    if x.startswith('twin/') and x not in files:
        sp = f'{st}/staged_twin/{x[5:]}'
        if not os.path.exists(sp): die('changed_files entry not staged ' + x)
        if os.path.exists(f'{src}/{x}') and sha(f'{src}/{x}') != sha(sp) and not x.endswith(('.md',)): die(f'{x} exists in rss and differs but is not in DIFF (unverified overwrite)')
        extra.append(x)
# goal
goal = os.path.exists(f'{st}/goal_used.json'); npys = {}; l1 = None
if goal:
    need = set()
    def walk(x):
        if isinstance(x, dict): [walk(y) for y in x.values()]
        elif isinstance(x, list): [walk(y) for y in x]
        elif isinstance(x, str) and x.endswith('.npy'): need.add(x)
    walk(json.load(open(f'{st}/goal_used.json')))
    for n in need:
        hitp = [os.path.join(dp, n) for dp, dn, fn in os.walk(st) if n in fn and '/film' not in dp]
        if '/' in n or not hitp: die('goal npy missing ' + n)
        npys[n] = hitp[0]
    l1 = next((os.path.join(dp, 'level1_result.json') for dp, dn, fn in os.walk(f'{st}/results') if 'level1_result.json' in fn), None) if os.path.isdir(f'{st}/results') else None
    if not l1 or json.load(open(l1)).get('pass') is not True: die('goal level1_result not pass')
# build complete tmp in Usable
def sscopy(a, b):
    shutil.copyfile(a, b); shutil.copystat(a, b)
    if os.path.getsize(a) != os.path.getsize(b): die('copy size mismatch ' + b)
for dp, dn, fn in os.walk(src):
    rel = os.path.relpath(dp, src)
    if rel == 'isaac' or rel.startswith('isaac/'): continue
    od = tmp if rel == '.' else f'{tmp}/{rel}'; os.makedirs(od, exist_ok=True)
    for f in fn: sscopy(f'{dp}/{f}', f'{od}/{f}')
shutil.copytree(f'{st}/film/isaac', f'{tmp}/isaac')
for rel in files + extra:
    os.makedirs(os.path.dirname(f'{tmp}/{rel}'), exist_ok=True); shutil.copyfile(f'{st}/staged_twin/{rel[5:]}', f'{tmp}/{rel}')
if goal:
    os.makedirs(f'{tmp}/level1/doability/level1', exist_ok=True)
    shutil.copyfile(f'{st}/goal_used.json', f'{tmp}/level1/doability/goal.json')
    for n, p in npys.items(): shutil.copyfile(p, f'{tmp}/level1/doability/{n}')
    shutil.copyfile(l1, f'{tmp}/level1/doability/level1/level1_result.json')
if sha(f'{tmp}/twin/scene.py') != tsha or md5(f'{tmp}/isaac/scene.usda') != fmd5: die('tmp verify mismatch (tmp left)')
for sn in ('SOFT_MOTION_NOTE.md',):
    if os.path.exists(f'{tmp}/{sn}'): os.remove(f'{tmp}/{sn}')
# atomic move: original -> backup, complete tmp -> Usable
os.rename(src, bak); os.rename(tmp, tgt)
for q in (fp, f'{N}/MANIFEST.csv', f'{N}/MOVE_LOG.tsv'):
    if not os.path.exists(q + BAK): shutil.copy2(q, q + BAK)
def save(p, rws):
    o = io.StringIO(); csv.writer(o, lineterminator='\r\n').writerows(rws)
    open(p + '.tmp_release', 'w', newline='').write(o.getvalue()); os.replace(p + '.tmp_release', p)
r = hit[0]; r[c['path']] = tgt; r[c['exists']] = 'True'; r[c['in_usable_folder']] = 'True'; r[c['fix']] = 'ASSEMBLED+MOVED 2026-11-14: accepted fix + film + goal'
save(fp, P)
M = list(csv.reader(io.StringIO(open(f'{N}/MANIFEST.csv', newline='').read()))); mh = M[0]
if not any(x and x[0] == sid for x in M[1:]):
    ic = f'{tgt}/isaac/isaac_check.json'; tol = (json.load(open(ic)).get('tolerance') if os.path.exists(ic) else None) or 'strict'
    osrc = {'openaoe': 'Open-AoE', 'reka': 'Reka', 'caryx': 'CaryX', 'holoassist': 'HoloAssist'}.get(sid.split('__')[0], 'Runtime Data Set' if sid.startswith('egoinfinity__GX') else 'unknown')
    nm = {'scene_id': sid, 'cohort': 'rss', 'source_path': f'rss/{sid}', 'original_source': osrc, 'status': 'usable', 'isaac_tolerance': tol, 'task': json.load(open(f'{tgt}/twin/task.json')).get('instruction') or ''}
    M.append([nm[k] for k in mh]); save(f'{N}/MANIFEST.csv', M)
ml = open(f'{N}/MOVE_LOG.tsv', newline='').read(); nl = '\r\n' if '\r\n' in ml else '\n'
open(f'{N}/MOVE_LOG.tsv.tmp_release', 'w', newline='').write(ml + ('' if ml.endswith(nl) else nl) + f'{src}\t{tgt}' + nl); os.replace(f'{N}/MOVE_LOG.tsv.tmp_release', f'{N}/MOVE_LOG.tsv')
row = [datetime.datetime.now().astimezone().isoformat(timespec='seconds'), sid, 'ASSEMBLE+MOVE (fix' + ('+shipped isaac' if SHIPPED else '+staged isaac' if ISTAGED else '+film') + ('+goal)' if goal else ')'), ','.join(files + extra) + (',isaac/*,level1/doability/*' if goal else ',isaac/*'), f'twin/scene.py:{tsha};isaac/scene.usda md5 {fmd5}', bak]
lo = open(LOG, newline='').read(); open(LOG + '.tmp_release', 'w', newline='').write(lo + '\t'.join(row) + '\n'); os.replace(LOG + '.tmp_release', LOG)
open(f'{S}/released.txt', 'a').write(sid + '\n'); shutil.rmtree(st, ignore_errors=True)
import subprocess as _spx; _spx.Popen(['nice','-n','19','python3','-I','/tmp/claude-1001/-/c7cbb294-f4ea-48b2-8784-be09b3873a5b/scratchpad/release/scripts/release_index.py','/tmp/claude-1001/-/c7cbb294-f4ea-48b2-8784-be09b3873a5b/scratchpad/release','--sid',sid], stdout=open('/tmp/claude-1001/-/c7cbb294-f4ea-48b2-8784-be09b3873a5b/scratchpad/release/release_index_hook.log','a'), start_new_session=True)  # release index (l2op), append-only
print('ASSEMBLED+MOVED', sid, files, 'goal' if goal else 'no-goal')
