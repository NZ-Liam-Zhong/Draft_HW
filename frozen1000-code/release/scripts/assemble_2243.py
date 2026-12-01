import csv, datetime, hashlib, io, json, os, shutil, subprocess, sys, fcntl
S = sys.argv[1]; sid = 'egoinfinity__2243fac5e9504ab19699adf036ee6e56'; fid = '2243fac5e9504ab19699adf036ee6e56'
N = '/mnt/nas/Finished_Scenes/Usable_Scenes_1278'; LOG = f'{N}/RELEASE_LOG.tsv'
F = f'gs://rss-frozen1000-sync/fixes_staged/{sid}'; O = f'gs://rss-frozen1000-sync/film_reexport/out/{sid}'
lk = open(f'{S}/.release.lock', 'w'); fcntl.flock(lk, fcntl.LOCK_EX)
import os as _osh
if _osh.path.exists('/tmp/claude-1001/-/c7cbb294-f4ea-48b2-8784-be09b3873a5b/scratchpad/release/HOLD_ALL'): print('HOLD_ALL: deploy window, no NAS writes'); raise SystemExit(3)
def die(m): print('ABORT ASSEMBLE', m); sys.exit(2)
sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest()
md5 = lambda p: hashlib.md5(open(p, 'rb').read()).hexdigest()
tgt = f'{N}/{sid}'; tmp = tgt + '.new_tmp'
if os.path.exists(tgt) or os.path.exists(tmp): die('target exists')
for k in range(1, 6):
    if os.path.exists(f'{N}/eval_{k}__{fid}'): die('eval package in Usable (would need supersede)')
st = f'{S}/assemble/{fid}'; shutil.rmtree(st, ignore_errors=True); os.makedirs(st)
def cp(*a):
    if subprocess.run(['gcloud', 'storage', 'cp', '-r', '-q', *a, st + '/'], capture_output=True).returncode: die('download ' + str(a))
cp(f'{F}/staged_twin', f'{F}/VERIFY.json', f'{F}/ACCEPTED', f'{F}/goal_used.json', f'{F}/results')
os.makedirs(f'{st}/film', exist_ok=True)
if subprocess.run(['gcloud', 'storage', 'cp', '-r', '-q', f'{O}/isaac', f'{O}/VERIFY.json', f'{O}/ACCEPTED', f'{st}/film/'], capture_output=True).returncode: die('film download (ACCEPTED missing?)')
if subprocess.run(['gcloud', 'storage', 'ls', f'{O}/HOLD'], capture_output=True).returncode == 0: die('film HOLD present')
fv = json.load(open(f'{st}/VERIFY.json')); ov = json.load(open(f'{st}/film/VERIFY.json'))
if fv.get('verdict') != 'PASS' or not open(f'{st}/ACCEPTED').read().strip(): die('fix VERIFY/ACCEPTED')
if ov.get('verdict') != 'PASS' or not open(f'{st}/film/ACCEPTED').read().strip(): die('film VERIFY/ACCEPTED')
pipes = ['cf4c0f97'] + open(f'{S}/film_pipe_ok.txt').read().split()
if not any(p in json.dumps(ov.get('export_settings') or {}) for p in pipes): die('film pipe not approved')
tsha = sha(f'{st}/staged_twin/scene.py')
if not tsha.startswith('c5ce453f') or ov.get('base_twin_scene_sha256') != tsha: die(f'twin scene.py {tsha[:8]} != film base {str(ov.get("base_twin_scene_sha256"))[:8]}')
if md5(f'{st}/film/isaac/scene.usda') != fv.get('scene_usda_md5'): die('film scene.usda md5 != goal VERIFY scene_usda_md5')
if fv.get('L1_after', {}).get('pass') is not True and (fv.get('level1') or {}).get('verdict_line') != 'GOAL VALID': die('goal L1 not valid')
gj = json.load(open(f'{st}/goal_used.json')); need = set()
def walk(x):
    if isinstance(x, dict): [walk(y) for y in x.values()]
    elif isinstance(x, list): [walk(y) for y in x]
    elif isinstance(x, str) and x.endswith('.npy'): need.add(x)
walk(gj)
npys = {}
for n in need:
    if '/' in n: die('non-local npy ' + n)
    hit = [os.path.join(dp, n) for dp, dn, fn in os.walk(st) if n in fn and '/film/' not in dp]
    if not hit: die('missing npy ' + n)
    npys[n] = hit[0]
l1 = next((os.path.join(dp, 'level1_result.json') for dp, dn, fn in os.walk(f'{st}/results') if 'level1_result.json' in fn), None)
# build tmp
shutil.copytree(f'{st}/staged_twin', f'{tmp}/twin'); shutil.copytree(f'{st}/film/isaac', f'{tmp}/isaac')
os.makedirs(f'{tmp}/level1/doability/level1', exist_ok=True)
shutil.copyfile(f'{st}/goal_used.json', f'{tmp}/level1/doability/goal.json')
for n, p in npys.items(): shutil.copyfile(p, f'{tmp}/level1/doability/{n}')
if l1: shutil.copyfile(l1, f'{tmp}/level1/doability/level1/level1_result.json')
shutil.copyfile(f'{st}/VERIFY.json', f'{tmp}/VERIFY.json')
if sha(f'{tmp}/twin/scene.py') != tsha or md5(f'{tmp}/isaac/scene.usda') != fv['scene_usda_md5']: die('tmp verify mismatch (tmp left)')
os.rename(tmp, tgt)
# MANIFEST row
mp = f'{N}/MANIFEST.csv'; M = list(csv.reader(io.StringIO(open(mp, newline='').read())))
if any(r and r[0] == sid for r in M[1:]): die('already in MANIFEST (folder placed)')
task = json.load(open(f'{tgt}/twin/task.json')).get('instruction') or ''
ic = f'{tgt}/isaac/isaac_check.json'; tol = (json.load(open(ic)).get('tolerance') if os.path.exists(ic) else None) or 'strict'
mh = M[0]; nm = {'scene_id': sid, 'cohort': 'rss', 'source_path': f'fixes_staged/{sid}+film_reexport/out/{sid}', 'original_source': 'unknown', 'status': 'usable', 'isaac_tolerance': tol, 'task': task}
M.append([nm[k] for k in mh]); o = io.StringIO(); csv.writer(o, lineterminator='\r\n').writerows(M)
open(mp + '.tmp_release', 'w', newline='').write(o.getvalue()); os.replace(mp + '.tmp_release', mp)
row = [datetime.datetime.now().astimezone().isoformat(timespec='seconds'), sid, 'REBUILD (assembled: fixer twin + film isaac + goal)', f'all (new folder)', f'twin/scene.py:-->{tsha};isaac/scene.usda md5 {fv["scene_usda_md5"]};goal md5 {md5(f"{tgt}/level1/doability/goal.json")}', '-']
lo = open(LOG, newline='').read(); open(LOG + '.tmp_release', 'w', newline='').write(lo + '\t'.join(row) + '\n'); os.replace(LOG + '.tmp_release', LOG)
print('ASSEMBLED', sid, 'npys', sorted(npys))
