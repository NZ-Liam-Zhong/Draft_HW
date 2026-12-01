"""release_eval_usdapatch.py S FID STAGE BASE_MD5 NEW_MD5 [--apply] : narrow eval-package route (coordinator 2026-11-21, GX011574 fxq2).
Moves an eval package from Finished_Scenes/<cohort>/<fid> into Usable as <cohort>__<fid> with: the staged scene.usda (start-overlap
rigid lift), doab/task_rss.json + doab/doab_info.json, goal_used.json as doab/goal_c0.json (eval convention), BENCHMARK_STATUS requalified.
Gates (NOTE.md of the staging): 1 base usda md5 == BASE and staged == NEW; 2 diff = only xformOp:translate:fixloopAgent z +0.005 /
xformOpOrder lines inside asset_0079..0143 base_link (one translate line may change 0.001 -> 0.006); 3 overlap_q 2 mm on the result
(scene_sha256 == staged usda) has 0 dynamic penetrating pairs; 4 precheck rc 0; 5 L1 x3 all checks pass + stable; integrity gate.
Requal (eval rule, release_eval requal_native): rest stable + finite + 0 breaks + worst motion < 1 mm + clean overlap_q -> ready.
Writes: package copy + overlay, original renamed to <name>.pre_fix_20261121 in Usable (full backup), FROZEN1000_PATHS / MANIFEST /
MOVE_LOG / RELEASE_LOG rows, release lock + HOLD_ALL guard."""
import csv, datetime, fcntl, hashlib, io, json, os, re, shutil, subprocess, sys
S, fid, STAGE, BASE, NEW = sys.argv[1:6]; APPLY = '--apply' in sys.argv
N = '/mnt/nas/Finished_Scenes/Usable_Scenes_1278'; LOG = f'{N}/RELEASE_LOG.tsv'; GS = f'gs://rss-frozen1000-sync/fixes_staged/{STAGE}'; TAG = '.pre_fix_20261121'
lk = open(f'{S}/.release.lock', 'w'); fcntl.flock(lk, fcntl.LOCK_EX)
if os.path.exists(f'{S}/HOLD_ALL'): print('HOLD_ALL: deploy window, no NAS writes'); raise SystemExit(3)
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import integrity as _ig, release_usdapatch_lib as _ul
def die(m): print('HOLD EVAL_USDA', fid, m); sys.exit(2)
md5 = lambda p: hashlib.md5(open(p, 'rb').read()).hexdigest(); sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest()
import sys as _sys_nv, os as _os_nv; _sys_nv.path.insert(0, _os_nv.path.dirname(_os_nv.path.abspath(__file__))); import nasverify as _nv; _nv.install(globals())  # server-side (O_DIRECT) verify of NAS writes, coordinator 2026-11-21
if any(fid.startswith(p) or STAGE.split('__', 1)[-1].startswith(p) for p in open(f'{S}/block_prefix.txt').read().split()): die('on block_prefix')
if subprocess.run(['gcloud', 'storage', 'ls', f'{GS}/HOLD'], capture_output=True).returncode == 0: die('HOLD file present')
fp = f'{N}/FROZEN1000_PATHS.csv'; rows = list(csv.reader(io.StringIO(open(fp, newline='').read()))); c = {k: i for i, k in enumerate(rows[0])}
hit = [r for r in rows[1:] if r and r[c['frozen_id']] == fid]
if len(hit) != 1: die('FROZEN row count != 1')
row = hit[0]; cohort = row[c['frozen_cohort']]; name = f'{cohort}__{fid}'; src = f'/mnt/nas/Finished_Scenes/{cohort}/{fid}'
if row[c['path']] != src or row[c['in_usable_folder']] != 'False' or row[c['scene_id']] != name: die('FROZEN row not as expected (not an outside-Usable eval package)')
if fid not in set(json.load(open(os.path.expanduser('~/Desktop/counted.json')))['counted']): die('not counted')
tgt, tmp, bak = f'{N}/{name}', f'{N}/{name}.new_tmp', f'{N}/{name}{TAG}'
for x in (tgt, tmp, bak, f'{N}/egoinfinity__{fid}'):
    if os.path.exists(x): die('exists ' + x)
man = list(csv.reader(io.StringIO(open(f'{N}/MANIFEST.csv', newline='').read())))
if any(x and x[0] == name for x in man[1:]): die('already in MANIFEST')
st = f'{S}/eval_stage/{STAGE}'; shutil.rmtree(st, ignore_errors=True); os.makedirs(st)
for x in ('ACCEPTED', 'VERIFY.json', 'goal_used.json', 'scene.usda', 'staged', 'results'):
    if subprocess.run(['gcloud', 'storage', 'cp', '-r', '-q', f'{GS}/{x}', st + '/'], capture_output=True).returncode: die('download ' + x)
if not open(f'{st}/ACCEPTED').read().strip(): die('ACCEPTED empty')
v = json.load(open(f'{st}/VERIFY.json'))
if v.get('verdict') != 'PASS': die('VERIFY not PASS')
# gate 1
if md5(f'{src}/scene.usda') != BASE and not md5(f'{src}/scene.usda').startswith(BASE): die(f'NAS package scene.usda {md5(src + "/scene.usda")[:8]} != base {BASE[:8]}')
if not md5(f'{st}/scene.usda').startswith(NEW): die(f'staged scene.usda {md5(st + "/scene.usda")[:8]} != {NEW[:8]}')
# gate 2
a, b = open(f'{src}/scene.usda').read().splitlines(), open(f'{st}/scene.usda').read().splitlines(); pa, pb = _ul.prim_of_lines(a), _ul.prim_of_lines(b)
ADD_T = 'double3 xformOp:translate:fixloopAgent = (0, 0, 0.005)'; ADD_O = 'uniform token[] xformOpOrder = ["xformOp:translate:fixloopAgent"]'
def okprim(p):
    m = re.search(r'/asset_0(\d{3})/.*base_link$', p); return bool(m) and 79 <= int(m.group(1)) <= 143
bad = []; nadd = nchg = 0
for i1, i2, j1, j2 in _ul.hunks(f'{src}/scene.usda', f'{st}/scene.usda'):
    rem, add = a[i1:i2], b[j1:j2]; where = {pa[i] for i in range(i1, i2)} | {pb[j] for j in range(j1, j2)}
    if not all(okprim(w) for w in where): bad.append(f'change outside asset_0079..0143 base_link: {sorted(where)[:2]}'); continue
    if rem:
        _tz = lambda x: (lambda m: tuple(float(t) for t in m.groups()) if m else None)(re.fullmatch(r'double3 xformOp:translate:fixloopAgent = \(([-\d.e]+), ([-\d.e]+), ([-\d.e]+)\)', x.strip()))
        _o, _n = (_tz(rem[0]), _tz(add[0])) if len(rem) == 1 and len(add) == 1 else (None, None)
        if _o and _n and '/asset_0079/' in pb[j1] and _o[:2] == _n[:2] and abs((_n[2] - _o[2]) - 0.005) < 1e-6: nchg += 1; continue  # box: z +5 mm (0.001 -> 0.006)
        bad.append(f'changed/removed lines not allowed: {[x.strip()[:60] for x in rem[:2]]}'); continue
    for x in add:
        if x.strip() in (ADD_T, ADD_O): nadd += 1
        else: bad.append(f'unexpected added line: {x.strip()[:80]}')
if nchg != 1 or nadd != 128: bad.append(f'expected 1 changed + 128 added lines, got {nchg} + {nadd}')
if bad: die('diff: ' + '; '.join(bad[:4]))
# gate 3
oq = json.load(open(f'{st}/results/requal/overlap_q.json'))
if oq.get('scene_sha256') != sha(f'{st}/scene.usda'): die('overlap_q was not run on the staged scene.usda')
if oq.get('dynamic_penetrating_pairs') or 'dynamic_penetrating_pairs' not in oq or float(oq.get('tol_m', 0)) != 0.002: die('overlap_q 2 mm: dynamic penetrating pairs')
# gate 4
pc = json.load(open(f'{st}/results/requal/precheck.json'))
if pc.get('rc') != 0 or 'PASS' not in open(f'{st}/results/requal/precheck.txt').read(): die('precheck not PASS')
# gate 5
task = json.load(open(f'{st}/staged/doab/task_rss.json')); nchk = len(_ig.l1_checks(task))
runs = [json.load(open(f'{st}/results/after/level1/{r}/level1_result.json')) for r in ('r1', 'r2', 'r3')]
for k, r in enumerate(runs):
    ck = r.get('checks') or []
    if not (r.get('pass') is True and r.get('stable') is True and len(ck) == nchk and all(x.get('pass') is True for x in ck) and not r.get('joint_breaks')): die(f'L1 run r{k + 1} not {nchk}/{nchk} stable')
# integrity gate
_b = _ig.check(name, task, task, json.load(open(f'{st}/goal_used.json')), runs)
if _b: die('INTEGRITY: ' + '; '.join(_b)[:400])
# requal (eval rule): rest stable + finite + 0 breaks + worst motion < 1 mm + clean overlap_q
ms = json.load(open(f'{st}/results/requal/measure_start.json')); wm = max([x.get('m', 1) for x in ms.get('worst_motion_after_settle') or [{'m': 1}]])
if not (ms.get('stable') is True and ms.get('finite') is True and not ms.get('joint_breaks') and wm < 0.001): die(f'requal rest not clean (worst {wm})')
bs = json.load(open(f'{src}/BENCHMARK_STATUS.json'))
now = datetime.datetime.now(datetime.timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')
bs_new = dict(bs, status='ready', reason=f'requalified {now[:10]} (requal_native evidence, fxq2, on scene.usda {NEW[:8]}): rest 5 s stable/finite/0 breaks, worst motion {wm} m; overlap_q 2 mm 0 dynamic penetrating pairs',
              format='packaged (older format), requalified', benchmark_physics_valid=True,
              requalification={'method': 'requal_native', 'qualified': True, 'by': STAGE, 'utc': now, 'scene_usda_md5': md5(f'{st}/scene.usda'), 'rest_stable': True, 'rest_worst_motion_m': wm,
                               'overlap_q': {'tol_m': 0.002, 'dynamic_penetrating_pairs': 0, 'scene_sha256': oq['scene_sha256']}, 'precheck': 'v0.7 PASS', 'level1': f'{nchk}/{nchk} x3 stable',
                               'previous': {'status': bs.get('status'), 'reason': bs.get('reason')}})
print(f'{name}: all gates OK (diff 1 changed + 128 added; overlap 0; precheck PASS; L1 {nchk}/{nchk} x3; requal worst {wm})')
if not APPLY: print('DRY-RUN OK'); sys.exit(0)
def sscopy(x, y):
    shutil.copyfile(x, y); shutil.copystat(x, y)
    if os.path.getsize(x) != os.path.getsize(y): raise IOError('size mismatch ' + y)
for dp, dn, fn in os.walk(src):
    rel = os.path.relpath(dp, src); od = tmp if rel == '.' else f'{tmp}/{rel}'; os.makedirs(od, exist_ok=True)
    for f in fn: sscopy(f'{dp}/{f}', f'{od}/{f}')
ov = {'scene.usda': f'{st}/scene.usda', 'doab/task_rss.json': f'{st}/staged/doab/task_rss.json', 'doab/doab_info.json': f'{st}/staged/doab/doab_info.json',
      'doab/goal_c0.json': f'{st}/goal_used.json', 'doab/level1_result.json': f'{st}/results/after/level1/r1/level1_result.json'}
open(f'{st}/BENCHMARK_STATUS.json', 'w').write(json.dumps(bs_new, indent=1) + '\n'); ov['BENCHMARK_STATUS.json'] = f'{st}/BENCHMARK_STATUS.json'
out = []
for k, p in ov.items():
    old = md5(f'{tmp}/{k}') if os.path.exists(f'{tmp}/{k}') else '-'
    os.makedirs(os.path.dirname(f'{tmp}/{k}'), exist_ok=True); shutil.copyfile(p, f'{tmp}/{k}')
    if md5(f'{tmp}/{k}') != md5(p): die(f'write mismatch {k} (tmp left)')
    out.append(f'{k}:{old[:8]}->{md5(p)[:8]}')
os.rename(src, bak); os.rename(tmp, tgt)
def save(p, rws):
    o = io.StringIO(); csv.writer(o, lineterminator='\r\n').writerows(rws)
    open(p + '.tmp_release', 'w', newline='').write(o.getvalue()); os.replace(p + '.tmp_release', p)
row[c['path']] = tgt; row[c['exists']] = 'True'; row[c['in_usable_folder']] = 'True'
row[c['fix']] = f'EVAL USDA-PATCH {now[:10]} (fxq2 start-overlap lift) + doab + goal; requalified (requal_native); L1 {nchk}/{nchk} x3'
save(fp, rows)
mh = man[0]; tdef = json.load(open(f'{tgt}/task_definition.json')).get('task') or ''
nm = {'scene_id': name, 'cohort': cohort, 'source_path': f'{cohort}/{fid}', 'original_source': 'Runtime Data Set' if fid.startswith('GX') else 'unknown', 'status': 'usable', 'isaac_tolerance': '', 'task': tdef}
man.append([nm.get(k, '') for k in mh]); save(f'{N}/MANIFEST.csv', man)
ml = open(f'{N}/MOVE_LOG.tsv', newline='').read(); nl = '\r\n' if '\r\n' in ml else '\n'
open(f'{N}/MOVE_LOG.tsv.tmp_release', 'w', newline='').write(ml + ('' if ml.endswith(nl) else nl) + f'{src}\t{tgt}' + nl); os.replace(f'{N}/MOVE_LOG.tsv.tmp_release', f'{N}/MOVE_LOG.tsv')
lr = [datetime.datetime.now().astimezone().isoformat(timespec='seconds'), name, 'E-USDA_PATCH+MOVE (requal)', ','.join(ov), ';'.join(out) + f'; original package kept as {bak}', bak]
lo = open(LOG, newline='').read(); open(LOG + '.tmp_release', 'w', newline='').write(lo + '\t'.join(lr) + '\n'); os.replace(LOG + '.tmp_release', LOG)
open(f'{S}/released.txt', 'a').write(fid + '\n')
print('RELEASED EVAL_USDA', name, out)
