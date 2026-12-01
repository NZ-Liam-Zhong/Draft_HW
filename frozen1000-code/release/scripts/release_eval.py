"""release_eval.py S FID : release a retrofitted eval package (fixes_staged/<fid>/{shipped,staged}) into Usable as eval_N__<fid>."""
import csv, datetime, hashlib, io, json, os, re, shutil, subprocess, sys, fcntl
S, fid = sys.argv[1], sys.argv[2]
STAGE = fid
import re as _re
_m = _re.fullmatch(r'eval_\d+__(.+)', fid)
if _m: fid = _m.group(1)
N = '/mnt/nas/Finished_Scenes/Usable_Scenes_1278'; LOG = f'{N}/RELEASE_LOG.tsv'; BAK = '.bak_release1112'; TAG = os.environ.get('RELEASE_TAG', '.pre_fix_20261112')
GS = f'gs://rss-frozen1000-sync/fixes_staged/{STAGE}'
_LK = open(f'{S}/.release.lock', 'w'); fcntl.flock(_LK, fcntl.LOCK_EX)
import os as _osh
if _osh.path.exists('/tmp/claude-1001/-/c7cbb294-f4ea-48b2-8784-be09b3873a5b/scratchpad/release/HOLD_ALL'): print('HOLD_ALL: deploy window, no NAS writes'); raise SystemExit(3)
env = dict(os.environ, CLOUDSDK_STORAGE_PROCESS_COUNT='1', CLOUDSDK_STORAGE_THREAD_COUNT='4')
def die(m): print('ABORT EVAL', fid, m); sys.exit(2)
if any(fid.startswith(p) for p in (open(f'{S}/block_prefix.txt').read().split() if os.path.exists(f'{S}/block_prefix.txt') else [])): die('blocked')
if subprocess.run(['gcloud', 'storage', 'ls', f'{GS}/HOLD'], capture_output=True, env=env).returncode == 0: die('HOLD file present')
if fid.startswith('2243fac5'): die('2243fac5: rebuild replaces eval package (coordinator)')
def sha(p):
    h = hashlib.sha256()
    with open(p, 'rb') as f:
        for b in iter(lambda: f.read(1 << 20), b''): h.update(b)
    return h.hexdigest()
import sys as _sys_nv, os as _os_nv; _sys_nv.path.insert(0, _os_nv.path.dirname(_os_nv.path.abspath(__file__))); import nasverify as _nv; _nv.install(globals())  # server-side (O_DIRECT) verify of NAS writes, coordinator 2026-11-21
def gcat(p):
    r = subprocess.run(['nice', '-n', '19', 'gcloud', 'storage', 'cat', p], capture_output=True, text=True, env=env)
    if r.returncode: die('cannot read ' + p)
    return r.stdout
def tree(d):
    o = {}
    for dp, dn, fn in os.walk(d):
        for f in fn: p = os.path.join(dp, f); o[os.path.relpath(p, d)] = sha(p)
    return o
# --- index row + paths
fp = f'{N}/FROZEN1000_PATHS.csv'; rows = list(csv.reader(io.StringIO(open(fp, newline='').read()))); c = {k: i for i, k in enumerate(rows[0])}
hit = [r for r in rows[1:] if r and r[c['frozen_id']] == fid]
if len(hit) != 1: die('FROZEN row count != 1')
row = hit[0]; cohort = row[c['frozen_cohort']]
if not re.fullmatch(r'eval_\d+', cohort): die('cohort not eval_N: ' + cohort)
name = f'{cohort}__{fid}'
INPLACE = row[c['path']] == f'{N}/{name}' and row[c['in_usable_folder']] == 'True'
src = f'{N}/{name}' if INPLACE else f'/mnt/nas/Finished_Scenes/{cohort}/{fid}'
if row[c['path']] != src or row[c['scene_id']] != name or (not INPLACE and row[c['in_usable_folder']] != 'False'): die('FROZEN row not as expected')
if fid not in set(json.load(open(os.path.expanduser('~/Desktop/counted.json')))['counted']): die('not counted')
tgt, tmp, bak = f'{N}/{name}', f'{N}/{name}.new_tmp', f'{N}/{name}{TAG}'
for alt in [f'egoinfinity__{fid}', fid] + [f'eval_{k}__{fid}' for k in range(1, 6)]:
    if INPLACE and alt == name: continue
    if os.path.exists(f'{N}/{alt}'): die('duplicate/target exists: ' + alt)
for x in (tmp, bak):
    if os.path.exists(x): die('exists ' + x)
if not os.path.isdir(src): die('source missing')
man = list(csv.reader(io.StringIO(open(f'{N}/MANIFEST.csv', newline='').read())))
_mi = [i for i, x in enumerate(man) if i and x and x[0] == name]
if INPLACE and len(_mi) != 1: die('in-place but MANIFEST row count != 1')
if not INPLACE and _mi: die('already in MANIFEST')
# --- gates
def _tokchk(x, vtext):
    tf = '/tmp/claude-1001/-/c7cbb294-f4ea-48b2-8784-be09b3873a5b/scratchpad/release/require_token.txt'
    if not os.path.exists(tf): return
    core = x.split('__', 1)[-1]
    for l in open(tf).read().splitlines():
        if l.strip():
            pfx, tok = l.split()
            if (core.startswith(pfx) or x.startswith(pfx)) and tok not in vtext: die(f'needs export after {tok}')
_tokchk(fid, gcat(f'{GS}/VERIFY.json'))
v = json.loads(gcat(f'{GS}/VERIFY.json')); l1 = v.get('L1_after') or {}; sa = v.get('start_after') or {}
if v.get('verdict') != 'PASS' or l1.get('pass') is not True or l1.get('stable') is not True or l1.get('failing') != []: die('VERIFY/L1 not clean PASS')
if sa.get('start_agreement') is not True: die('start agreement not true')
if v.get('checks_cover_all_native_predicates') is not True: die('not all native predicates covered')
if not gcat(f'{GS}/ACCEPTED').strip(): die('ACCEPTED empty')
bs = json.loads(gcat(f'{GS}/staged/BENCHMARK_STATUS.json'))
if bs.get('status') != 'ready': die('BENCHMARK_STATUS not ready')
_phys_ok = bs.get('review_json_measured_physics_passed') is True
if not _phys_ok and v.get('requal_method') == 'requal_native':
    _rq = bs.get('requalification') or {}
    _oq = json.loads(subprocess.run(['nice', '-n', '19', 'gcloud', 'storage', 'cat', f'{GS}/results/overlap_q.json'], capture_output=True, text=True, env=env).stdout or '{}')
    _phys_ok = (bs.get('benchmark_physics_valid') in (True, 'True', 'true') and _rq.get('rest_stable') is True
                and isinstance(_rq.get('rest_worst_motion_m'), (int, float)) and _rq['rest_worst_motion_m'] < 0.001
                and 'dynamic_penetrating_pairs' in _oq and not _oq['dynamic_penetrating_pairs'])
if not _phys_ok: die('physics gate not met (review_json or requal_native + clean overlap_q)')
t = json.loads(gcat(f'{GS}/staged/doab/task_rss.json')); chk = (t.get('success') or {}).get('checks') or []
if not chk or any('measure' not in k or 'voter' in str(k.get('measure', '')).lower() or k.get('kind') == 'voter' for k in chk): die('a check is unmeasured/voter')
m_ = re.match(r'(\d+)/(\d+)', str(l1.get('checks', '')))
if not m_ or int(m_.group(1)) != int(m_.group(2)) or int(m_.group(2)) != len(chk): die(f"L1 {l1.get('checks')} != {len(chk)} task checks")
# --- stage locally; shipped must equal NAS source
st = f'{S}/eval_stage/{fid}'; shutil.rmtree(st, ignore_errors=True); os.makedirs(st)
r = subprocess.run(['nice', '-n', '19', 'gcloud', 'storage', 'cp', '-r', '-q', f'{GS}/shipped', f'{GS}/staged', st + '/'], env=env, capture_output=True, text=True)
if r.returncode: die('download failed')
sh, sg, nas = tree(f'{st}/shipped'), tree(f'{st}/staged'), tree(src)
bad = [k for k in sh if nas.get(k) != sh[k]]
if bad: die(f'shipped != NAS source for {bad[:5]}')
gone = [k for k in sh if k not in sg]
if gone: die(f'staged deletes {gone[:5]}')
changed = sorted(k for k in sg if sh.get(k) != sg[k])
if bs.get('review_json_measured_physics_passed') is not True and 'scene.usda' in changed: die('requal_native physics gate requires scene.usda unchanged vs shipped')
nas_only = sorted(k for k in nas if k not in sh)
task = json.loads(open(f'{st}/staged/task_definition.json').read()).get('task') or ''
if not task: die('no task text')
mrow = {x[0]: x for x in man[1:] if x}
osrc = 'Runtime Data Set' if fid.startswith('GX') else (mrow.get(f'egoinfinity__{fid}', [None, None, None, None])[3] or 'unknown')
# --- NAS: copy, overlay, verify, swap
def sscopy(a, b):
    with open(a, 'rb') as fi, open(b, 'wb') as fo:
        n = os.fstat(fi.fileno()).st_size; off = 0
        while off < n:
            k = os.copy_file_range(fi.fileno(), fo.fileno(), n - off)
            if k == 0: break
            off += k
    if os.path.getsize(a) != os.path.getsize(b):
        shutil.copyfile(b if a == b else a, b)  # copy_file_range came up short on CIFS: plain copy
        if os.path.getsize(a) != os.path.getsize(b): raise IOError('size mismatch after fallback ' + b)
    shutil.copystat(a, b)
for dp, dn, fn in os.walk(src):
    rel = os.path.relpath(dp, src); od = tmp if rel == '.' else f'{tmp}/{rel}'; os.makedirs(od, exist_ok=True)
    for f in fn: sscopy(f'{dp}/{f}', f'{od}/{f}')
for k in changed:
    os.makedirs(os.path.dirname(f'{tmp}/{k}'), exist_ok=True); shutil.copyfile(f'{st}/staged/{k}', f'{tmp}/{k}')
    if sha(f'{tmp}/{k}') != sg[k]: die(f'write mismatch {k} (tmp left)')
os.rename(src, bak); os.rename(tmp, tgt)
for q in (fp, f'{N}/MANIFEST.csv', f'{N}/MOVE_LOG.tsv'):
    if not os.path.exists(q + BAK): shutil.copy2(q, q + BAK)
def save(p, rws):
    o = io.StringIO(); csv.writer(o, lineterminator='\r\n').writerows(rws)
    with open(p + '.tmp_release', 'w', newline='') as f: f.write(o.getvalue())
    os.replace(p + '.tmp_release', p)
row[c['path']] = tgt; row[c['exists']] = 'True'; row[c['in_usable_folder']] = 'True'
row[c['fix']] = 'RETROFIT 2026-11-13: measured checks replace voter-only/unmeasured predicates (user decision); L1 GOAL VALID'
save(fp, rows)
mh = man[0]
if INPLACE:
    _r = man[_mi[0]]; _r[mh.index('status')] = 'usable'; save(f'{N}/MANIFEST.csv', man)
else:
    nm = {'scene_id': name, 'cohort': cohort, 'source_path': f'{cohort}/{fid}', 'original_source': osrc, 'status': 'usable', 'isaac_tolerance': '', 'task': task}
    man.append([nm[k] for k in mh]); save(f'{N}/MANIFEST.csv', man)
if INPLACE: ml = None
else: ml = open(f'{N}/MOVE_LOG.tsv', newline='').read(); nl = '\r\n' if '\r\n' in ml else '\n'
if ml is not None:
    nl = '\r\n' if '\r\n' in ml else '\n'
    with open(f'{N}/MOVE_LOG.tsv.tmp_release', 'w', newline='') as f: f.write(ml + ('' if ml.endswith(nl) else nl) + f'{src}\t{tgt}' + nl)
    os.replace(f'{N}/MOVE_LOG.tsv.tmp_release', f'{N}/MOVE_LOG.tsv')
lr = [datetime.datetime.now().astimezone().isoformat(timespec='seconds'), name, ('E-RETROFIT' if INPLACE else 'E-RETROFIT+MOVE'), ','.join(changed),
      ';'.join(f"{k}:{sh.get(k, '-')}->{sg[k]}" for k in changed), bak]
lo = open(LOG, newline='').read()
with open(LOG + '.tmp_release', 'w', newline='') as f: f.write(lo + '\t'.join(lr) + '\n')
os.replace(LOG + '.tmp_release', LOG)
with open(f'{S}/released.txt', 'a') as f: f.write(fid + '\n')
import subprocess as _sp
_sp.run(['python3', '-I', f'{S}/scripts/drop_note.py', S, name], env=dict(os.environ, RELEASE_LOCK_HELD='1'))
print('RELEASED EVAL', name, len(changed), 'changed', changed[:6], '| nas-only kept:', nas_only[:4], '| source', osrc)
