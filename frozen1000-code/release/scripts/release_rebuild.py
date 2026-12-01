"""release_rebuild.py S FID : release one rebuilt missing scene into Usable_Scenes_1278 as eval_N__<fid>."""
import csv, datetime, hashlib, io, json, os, re, shutil, subprocess, sys

import fcntl as _fcntl
_LK = open('/tmp/claude-1001/-/c7cbb294-f4ea-48b2-8784-be09b3873a5b/scratchpad/release/.release.lock', 'w'); _fcntl.flock(_LK, _fcntl.LOCK_EX)  # serialize all release scripts
import os as _osh
if _osh.path.exists('/tmp/claude-1001/-/c7cbb294-f4ea-48b2-8784-be09b3873a5b/scratchpad/release/HOLD_ALL'): print('HOLD_ALL: deploy window, no NAS writes'); raise SystemExit(3)
def atomic_append(path, text):
    old = open(path, newline='').read() if os.path.exists(path) else ''
    with open(path + '.tmp_release', 'w', newline='') as f_: f_.write(old + text)
    os.replace(path + '.tmp_release', path)

S, fid = sys.argv[1], sys.argv[2]
FRZ = sys.argv[sys.argv.index('--frozen-id') + 1] if '--frozen-id' in sys.argv else fid
FROMFIX = '--from-fix' in sys.argv
PLACE = '--place-only' in sys.argv
REPLACE = '--replace' in sys.argv
NOMECH = '--no-mechanism-task' in sys.argv or '--mech-confirmed' in sys.argv
OVL = sys.argv[sys.argv.index('--overlay') + 1] if '--overlay' in sys.argv else None
FIXTEXT = sys.argv[sys.argv.index('--fixtext') + 1] if '--fixtext' in sys.argv else 'REBUILT 2026-11-13: RSS twin from source clip, mechanism modelled'
N = '/mnt/nas/Finished_Scenes/Usable_Scenes_1278'; GS = f'gs://rss-frozen1000-sync/rebuilt_missing/{fid}'
if '--from-fix' in sys.argv: GS = f'gs://rss-frozen1000-sync/fixes_staged/{fid}'
TAG = '.pre_fix_20261112'; LOG = f'{N}/RELEASE_LOG.tsv'; BAK = '.bak_release1112'
env = dict(os.environ, CLOUDSDK_STORAGE_PROCESS_COUNT='1', CLOUDSDK_STORAGE_THREAD_COUNT='4')
def die(m): print('ABORT REBUILD', fid, m); sys.exit(2)
if any((fid.split('__', 1)[-1]).startswith(_p) or fid.startswith(_p) for _p in (open('/tmp/claude-1001/-/c7cbb294-f4ea-48b2-8784-be09b3873a5b/scratchpad/release/block_prefix.txt').read().split() if os.path.exists('/tmp/claude-1001/-/c7cbb294-f4ea-48b2-8784-be09b3873a5b/scratchpad/release/block_prefix.txt') else [])): die('blocked: do-not-release list')
def sha(p):
    h = hashlib.sha256()
    with open(p, 'rb') as f:
        for b in iter(lambda: f.read(1 << 20), b''): h.update(b)
    return h.hexdigest()
import sys as _sys_nv, os as _os_nv; _sys_nv.path.insert(0, _os_nv.path.dirname(_os_nv.path.abspath(__file__))); import nasverify as _nv; _nv.install(globals())  # server-side (O_DIRECT) verify of NAS writes, coordinator 2026-11-21
def gcat(p):
    r = subprocess.run(['nice', '-n', '19', 'gcloud', 'storage', 'cat', p], capture_output=True, text=True, env=env)
    if r.returncode: die(f'cannot read {p}')
    return r.stdout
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
v = json.loads(gcat(f'{GS}/VERIFY.json')); job = json.loads(gcat(f'{GS}/' + ('staged_twin' if FROMFIX else 'twin') + '/job.json'))
if FROMFIX:
    if v.get('verdict') != 'PASS' or (v.get('level1') or {}).get('verdict_line') != 'GOAL VALID': die('from-fix: VERIFY not PASS / GOAL VALID')
    if (v.get('level1') or {}).get('joint_breaks') != [] or not (v.get('level1') or {}).get('stable'): die('from-fix: L1 unstable or joint breaks')
    if not (v.get('isaac_check') or {}).get('ok'): die('from-fix: isaac_check not ok')
    if not (v.get('start_after') or {}).get('start_agreement'): die('from-fix: start agreement not true')
    if not gcat(f'{GS}/ACCEPTED').strip(): die('from-fix: ACCEPTED empty')
    v['task_kept'] = True
elif OVL:
    FS = f'gs://rss-frozen1000-sync/fixes_staged/{OVL}'
    fv = json.loads(gcat(f'{FS}/VERIFY.json'))
    if fv.get('verdict', 'PASS' if (fv.get('start_after') or {}).get('start_agreement') else None) != 'PASS': die('overlay VERIFY not PASS')
    if not gcat(f'{FS}/ACCEPTED').strip(): die('overlay ACCEPTED empty')
    if not (fv.get('reexport_after') or {}).get('isaac_check_ok'): die('overlay isaac_check not ok')
    if not (fv.get('start_after') or {}).get('start_agreement'): die('overlay start agreement not true')
else:
    if (v.get('level1') or {}).get('verdict_line') != 'GOAL VALID': die('L1 not GOAL VALID')
    if (v.get('isaac_rest_check') or {}).get('verdict') != 'pass': die('isaac rest not pass')
    if v.get('mechanism_not_modelled_reported'): die('mechanism not modelled (reported)')
    if not v.get('mechanism_required_present') and not NOMECH:
        _tj = gcat(f'{GS}/twin/task.json')
        if 'mechanism_state' in _tj: die('mechanism_required_present null but task has mechanism_state checks')
        NOMECH = True
if not v.get('task_kept'): die('task not kept')
counted = set(json.load(open(os.path.expanduser('~/Desktop/counted.json')))['counted'])
if FRZ not in counted: die('frozen_id not in counted.json')
TN = sys.argv[sys.argv.index('--target-name') + 1] if '--target-name' in sys.argv else None
if PLACE:
    pkg = fid if fid.startswith('egoinfinity__') else f'egoinfinity__{fid}'; cohort = 'rss'
elif TN:
    pkg = TN; cohort = sys.argv[sys.argv.index('--cohort') + 1]
    _fr = [r for r in csv.DictReader(open(f'{N}/FROZEN1000_PATHS.csv')) if r['frozen_id'] == FRZ]
    if len(_fr) != 1 or _fr[0]['scene_id'] != TN or _fr[0]['frozen_cohort'] != cohort: die('target-name/cohort do not match FROZEN row')
    if (job.get('m34') or {}).get('frozen_scene_id') != TN: die('job.json m34.frozen_scene_id != target name')
else:
    pkg = (job.get('m34') or {}).get('pkg', '')
    m = re.fullmatch(r'(eval_\d+)__' + re.escape(fid), pkg)
    if not m: die(f'cannot derive eval_N name from job.json m34.pkg={pkg!r}')
    cohort = m.group(1)
    miss = [r for r in csv.DictReader(open(os.path.expanduser('~/Desktop/frozen1000_missing34_status.csv'))) if r['scene'].endswith('__' + fid)]
    if len(miss) != 1 or os.path.basename(miss[0]['location']) != pkg: die('eval_N name does not match missing34 restored location')
src = job.get('nas_source', '')
osrc = {'caryx': 'CaryX', 'openaoe': 'Open-AoE', 'holoassist': 'HoloAssist'}.get(next((p for p in src.lower().split('/') if p in ('caryx', 'openaoe', 'holoassist')), ''), '')
if not osrc and fid.startswith('GX'): osrc = 'Runtime Data Set'
if not osrc:
    _mr = {r[0]: r for r in csv.reader(open(f'{N}/MANIFEST.csv')) if r}
    for _k in [f'eval_{k}__{fid}' for k in range(1, 6)] + [fid, f'egoinfinity__{fid}']:
        if _k in _mr and _mr[_k][3] not in ('', 'original_source'): osrc = _mr[_k][3]; break
if not osrc: osrc = 'unknown'
instr = v.get('instruction') or (json.loads(gcat(f'{GS}/staged_twin/task.json')).get('instruction') if FROMFIX else '') or ''
if not instr: die('no instruction in VERIFY')
target, tmp = f'{N}/{pkg}', f'{N}/{pkg}.new_tmp'
_frz_path = next((r['path'] for r in csv.DictReader(open(f'{N}/FROZEN1000_PATHS.csv')) if r['frozen_id'] == FRZ), '')
for alt in [f'egoinfinity__{fid}', fid] + [f'eval_{k}__{fid}' for k in range(1, 6)]:
    if alt != pkg and os.path.exists(f'{N}/{alt}') and not (PLACE and f'{N}/{alt}' == _frz_path): die(f'duplicate: {alt} already in Usable for this id')
if os.path.exists(tmp): die('.new_tmp exists')
paths_f, man_f = f'{N}/FROZEN1000_PATHS.csv', f'{N}/MANIFEST.csv'
def load(p):
    raw = open(p, newline='').read(); return raw, list(csv.reader(io.StringIO(raw)))
praw, prows = load(paths_f); mraw, mrows = load(man_f)
ph = prows[0]; pi = [i for i, r in enumerate(prows) if r and r[0] == FRZ]
if len(pi) != 1: die('FROZEN1000_PATHS row count != 1')
_inman = any(r and r[0] == pkg for r in mrows)
if _inman and not REPLACE: die('MANIFEST already has row for ' + pkg)
if REPLACE and (not _inman or not os.path.isdir(target)): die('replace: target folder/MANIFEST row missing')
if os.path.exists(target) and not REPLACE: die('target exists (use --replace)')
# --- stage locally (gcloud verifies crc32c)
st = f'{S}/rebuild_stage/{fid}'; shutil.rmtree(st, ignore_errors=True); os.makedirs(st)
if FROMFIX:
    r = subprocess.run(['nice', '-n', '19', 'gcloud', 'storage', 'cp', '-r', '-q', f'{GS}/staged_twin', f'{GS}/staged_isaac', f'{GS}/VERIFY.json', f'{GS}/FIX.md', st + '/'], env=env, capture_output=True, text=True)
    if r.returncode: die('download failed: ' + r.stderr[-300:])
    os.rename(f'{st}/staged_twin', f'{st}/twin'); os.rename(f'{st}/staged_isaac', f'{st}/isaac')
    for junk in ('twin/.page_port',):
        if os.path.exists(f'{st}/{junk}'): os.remove(f'{st}/{junk}')
else:
    r = subprocess.run(['nice', '-n', '19', 'gcloud', 'storage', 'cp', '-r', '-q', f'{GS}/*', st + '/'], env=env, capture_output=True, text=True)
    if r.returncode: die('download failed: ' + r.stderr[-300:])
local = {}
for dp, dn, fn in os.walk(st):
    for f in fn:
        p = os.path.join(dp, f); local[os.path.relpath(p, st)] = sha(p)
nobj = None if FROMFIX else len([l for l in subprocess.run(['gcloud', 'storage', 'ls', '-r', GS + '/'], capture_output=True, text=True, env=env).stdout.splitlines() if l.strip() and not l.endswith('/') and not l.endswith(':')])
if nobj is not None and nobj != len(local): die(f'local file count {len(local)} != bucket objects {nobj}')
if OVL:
    vmm = json.load(open(f'{S}/vm_manifest.json')).get(OVL) or {}
    vsh, vst = vmm.get('shipped'), vmm.get('staged')
    if not vsh or not vst: die('overlay: VM shipped/staged manifest missing (run vm_manifest for it)')
    for f in ('twin/scene.py', 'twin/task.json'):
        if local.get(f) != vsh.get(f, [None])[0]: die(f'overlay base mismatch: rebuilt {f} != fixer shipped')
    ov = f'{S}/rebuild_stage/{fid}.overlay'; shutil.rmtree(ov, ignore_errors=True); os.makedirs(ov)
    r = subprocess.run(['nice', '-n', '19', 'gcloud', 'storage', 'cp', '-r', '-q', f'{FS}/staged_twin', f'{FS}/staged_isaac', ov + '/'], env=env, capture_output=True, text=True)
    if r.returncode: die('overlay download failed')
    for f in ('scene.py', 'task.json'):
        shutil.copyfile(f'{ov}/staged_twin/{f}', f'{st}/twin/{f}')
    shutil.rmtree(f'{st}/isaac'); shutil.copytree(f'{ov}/staged_isaac', f'{st}/isaac')
    local = {}
    for dp, dn, fn in os.walk(st):
        for f in fn:
            p = os.path.join(dp, f); local[os.path.relpath(p, st)] = sha(p)
    for rel, h in local.items():
        if rel.startswith('isaac/') or rel in ('twin/scene.py', 'twin/task.json'):
            if vst.get(rel, [None])[0] != h: die(f'overlay {rel} != VM staged hash')
    for rel in vst:
        if rel.startswith('isaac/') and rel not in local: die(f'overlay missing {rel} present in VM staged')
# --- write .new_tmp, verify, swap
for rel in local:
    os.makedirs(os.path.dirname(f'{tmp}/{rel}'), exist_ok=True); shutil.copyfile(f'{st}/{rel}', f'{tmp}/{rel}')
for rel, h in local.items():
    if sha(f'{tmp}/{rel}') != h: die(f'NAS write mismatch {rel} (tmp left)')
backup = '-'
if os.path.exists(target):
    backup = target + ('.pre_rebuild_20261114' if REPLACE else TAG)
    if os.path.exists(backup): die('backup already exists')
    os.rename(target, backup)
os.rename(tmp, target)
# --- index CSVs (backup once, then edit one row / add one row)
for p, raw in ((paths_f, praw), (man_f, mraw)):
    if not os.path.exists(p + BAK): shutil.copy2(p, p + BAK)
row = prows[pi[0]]; old_row = list(row); col = {k: i for i, k in enumerate(ph)}
if not PLACE:
    row[col['scene_id']] = pkg; row[col['frozen_cohort']] = cohort; row[col['path']] = target; row[col['exists']] = 'True'; row[col['in_usable_folder']] = 'True'
row[col['fix']] = FIXTEXT
mh = mrows[0]; newm = {'scene_id': pkg, 'cohort': cohort, 'source_path': (f'fixes_staged/{fid}' if FROMFIX else f'rebuilt_missing/{fid}'), 'original_source': osrc,
                       'status': 'usable', 'isaac_tolerance': (json.load(open(f'{target}/isaac/isaac_check.json')).get('tolerance') or 'strict') if os.path.exists(f'{target}/isaac/isaac_check.json') else 'strict', 'task': instr}
if not REPLACE: mrows.append([newm[k] for k in mh])
def save(p, rows):
    o = io.StringIO(); csv.writer(o, lineterminator='\r\n').writerows(rows)
    with open(p + '.tmp_release', 'w', newline='') as f: f.write(o.getvalue())
    os.replace(p + '.tmp_release', p)
save(man_f, mrows)
if not PLACE: save(paths_f, prows)
key = ['twin/task.json', 'twin/scene.py', 'isaac/scene.usda']
rowl = [datetime.datetime.now().astimezone().isoformat(timespec='seconds'), pkg, 'REBUILD',
        f'all ({len(local)} files, new folder)', ';'.join(f'{k}:-->{local[k]}' for k in key if k in local), backup]
atomic_append(LOG, '\t'.join(rowl) + '\n')
with open(f'{S}/released_rebuilds.txt', 'a') as f: f.write(fid + '\n')
import subprocess as _sp
_sp.run(['python3', '-I', '/tmp/claude-1001/-/c7cbb294-f4ea-48b2-8784-be09b3873a5b/scratchpad/release/scripts/drop_note.py', '/tmp/claude-1001/-/c7cbb294-f4ea-48b2-8784-be09b3873a5b/scratchpad/release', pkg], env=dict(os.environ, RELEASE_LOCK_HELD='1'))
print('RELEASED REBUILD', fid, '->', target, len(local), 'files; paths row', old_row[3], '->', target, '; manifest +1', osrc)
