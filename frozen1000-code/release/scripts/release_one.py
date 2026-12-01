"""release_one.py S SID : release one accepted fix to the NAS (laptop-side)."""
import csv, datetime, hashlib, json, os, shutil, subprocess, sys, tarfile

import fcntl as _fcntl
_LK = open('/tmp/claude-1001/-/c7cbb294-f4ea-48b2-8784-be09b3873a5b/scratchpad/release/.release.lock', 'w'); _fcntl.flock(_LK, _fcntl.LOCK_EX)  # serialize all release scripts
import os as _osh
if _osh.path.exists('/tmp/claude-1001/-/c7cbb294-f4ea-48b2-8784-be09b3873a5b/scratchpad/release/HOLD_ALL'): print('HOLD_ALL: deploy window, no NAS writes'); raise SystemExit(3)
def atomic_append(path, text):
    old = open(path, newline='').read() if os.path.exists(path) else ''
    with open(path + '.tmp_release', 'w', newline='') as f_: f_.write(old + text)
    os.replace(path + '.tmp_release', path)

S, sid = sys.argv[1], sys.argv[2]
N = '/mnt/nas/Finished_Scenes/Usable_Scenes_1278'
TAG = os.environ.get('RELEASE_TAG', '.pre_fix_20261112')
LOG = f'{N}/RELEASE_LOG.tsv'
pre = json.load(open(f'{S}/precheck.json'))[sid]
vm = json.load(open(f'{S}/vm_manifest.json'))[sid]
ROOT = json.load(open(f'{S}/precheck.json'))[sid].get('root', 'fixes')
if ROOT == 'fixes2': vm = vm['fixes2']
assert not pre['issues'], pre['issues']
changed = pre['changed']
def sha(p):
    h = hashlib.sha256()
    with open(p, 'rb') as f:
        for b in iter(lambda: f.read(1 << 20), b''): h.update(b)
    return h.hexdigest()
import sys as _sys_nv, os as _os_nv; _sys_nv.path.insert(0, _os_nv.path.dirname(_os_nv.path.abspath(__file__))); import nasverify as _nv; _nv.install(globals())  # server-side (O_DIRECT) verify of NAS writes, coordinator 2026-11-21
def die(msg):
    print('ABORT', sid, msg); sys.exit(2)
if any((sid.split('__', 1)[-1]).startswith(_p) or sid.startswith(_p) for _p in (open('/tmp/claude-1001/-/c7cbb294-f4ea-48b2-8784-be09b3873a5b/scratchpad/release/block_prefix.txt').read().split() if os.path.exists('/tmp/claude-1001/-/c7cbb294-f4ea-48b2-8784-be09b3873a5b/scratchpad/release/block_prefix.txt') else [])): die('blocked: do-not-release list')
mode = pre.get('mode', 'fix')
tname = pre.get('target_name', sid)
d, bak, tmp = (pre['source'] if mode == 'movefix' else f'{N}/{sid}'), f'{N}/{tname}{TAG}', f'{N}/{tname}.new_tmp'
final = f'{N}/{tname}'
if not os.path.isdir(d): die('source folder missing')
if mode == 'movefix' and os.path.exists(final): die('movefix target already exists')
if os.path.exists(bak) or os.path.exists(tmp): die('backup/tmp already exists')
# 1. pull exactly the changed files from the staged verified copy on the VM
st = f'{S}/stage/{sid}'; shutil.rmtree(st, ignore_errors=True); os.makedirs(st)
tarp = f'{S}/stage/{sid}.tar'
cmd = ['gcloud', 'compute', 'ssh', 'rss-fix-l4h', '--project', 'domino-514406', '--zone', 'asia-southeast1-c',
       '--command', 'tar -C ~/rss/%s/%s/staged -cf - %s' % (ROOT, sid, ' '.join(changed))]
with open(tarp, 'wb') as fo:
    subprocess.run(['nice', '-n', '19'] + cmd, stdout=fo, stderr=subprocess.DEVNULL, check=True, timeout=900)
with tarfile.open(tarp) as t:
    names = sorted(m.name for m in t.getmembers() if m.isfile())
    if names != sorted(changed): die(f'tar members {names} != {changed}')
    for m in t.getmembers():
        if m.name.startswith('/') or '..' in m.name.split('/') or not (m.isfile() or m.isdir()): die(f'unsafe tar member {m.name}')
    t.extractall(st)
os.remove(tarp)
for f in changed:
    if sha(f'{st}/{f}') != vm['staged'][f][0]: die(f'local staged {f} sha mismatch vs VM staged')
# re-check NAS old hashes right before touching it
for f in changed:
    p = f'{d}/{f}'; old = sha(p) if os.path.exists(p) else None
    if old != pre['files'][f]['nas_old']: die(f'NAS {f} changed since precheck')
# 2. server-side copy shipped -> .new_tmp (scene folder only)
def sscopy(src, dst):
    with open(src, 'rb') as fi, open(dst, 'wb') as fo:
        n = os.fstat(fi.fileno()).st_size; off = 0
        while off < n:
            k = os.copy_file_range(fi.fileno(), fo.fileno(), n - off)
            if k == 0: break
            off += k
    if os.path.getsize(dst) != os.path.getsize(src):
        shutil.copyfile(src if dst == dst else dst, dst)  # copy_file_range came up short on CIFS: plain copy
        if os.path.getsize(dst) != os.path.getsize(src): raise IOError('size mismatch after fallback ' + dst)
    shutil.copystat(src, dst)
if mode == 'movefix':  # derive index fields BEFORE touching the NAS
    def _pick(rel): return f'{st}/{rel}' if rel in changed else f'{d}/{rel}'
    tol = json.load(open(_pick('isaac/isaac_check.json'))).get('tolerance', '') if os.path.exists(_pick('isaac/isaac_check.json')) else ''
    task = ''
    if os.path.exists(_pick('twin/task.json')): task = json.load(open(_pick('twin/task.json'))).get('instruction') or ''
    if not task: die('movefix: cannot read task instruction from twin/task.json')
    pre_ = sid.split('__')[0]
    osrc = {'openaoe': 'Open-AoE', 'reka': 'Reka', 'caryx': 'CaryX', 'holoassist': 'HoloAssist'}.get(pre_, '')
    if not osrc and os.path.exists(_pick('twin/job.json')):
        src_ = (json.load(open(_pick('twin/job.json'))).get('nas_source') or '').lower().split('/')
        osrc = next(({'caryx': 'CaryX', 'openaoe': 'Open-AoE', 'holoassist': 'HoloAssist'}[x] for x in src_ if x in ('caryx', 'openaoe', 'holoassist')), '')
    if not osrc and sid.startswith('egoinfinity__GX'): osrc = 'Runtime Data Set'
    if not osrc: osrc = 'unknown'
nfiles = 0
for dp, dn, fn in os.walk(d):
    rel = os.path.relpath(dp, d); od = tmp if rel == '.' else f'{tmp}/{rel}'
    os.makedirs(od, exist_ok=True)
    for f in fn:
        sscopy(f'{dp}/{f}', f'{od}/{f}'); nfiles += 1
for f in changed:
    os.makedirs(os.path.dirname(f'{tmp}/{f}'), exist_ok=True)
    shutil.copyfile(f'{st}/{f}', f'{tmp}/{f}')
    if sha(f'{tmp}/{f}') != vm['staged'][f][0]: die(f'.new_tmp {f} sha mismatch after write (tmp left in place)')
# 3. swap: shipped -> backup, new_tmp -> shipped
os.rename(d, bak)
os.rename(tmp, final)
for f in changed:
    if sha(f'{final}/{f}') != vm['staged'][f][0]: die(f'final {f} sha mismatch')
# 4. log
cat = {r['scene_id']: r['category'] for r in csv.DictReader(open(os.path.expanduser('~/Desktop/frozen1000_fixes_status.csv')))}[sid]
if mode == 'movefix': cat = cat + '+MOVE'
row = [datetime.datetime.now().astimezone().isoformat(timespec='seconds'), tname, cat, ','.join(changed),
       ';'.join(f"{f}:{pre['files'][f]['nas_old'] or '-'}->{vm['staged'][f][0]}" for f in changed), bak]
if mode == 'movefix':
    import io
    BAKX = '.bak_release1112'
    for p_ in (f'{N}/FROZEN1000_PATHS.csv', f'{N}/MANIFEST.csv', f'{N}/MOVE_LOG.tsv'):
        if not os.path.exists(p_ + BAKX): shutil.copy2(p_, p_ + BAKX)
    def _load(p_):
        raw = open(p_, newline='').read(); return list(csv.reader(io.StringIO(raw)))
    def _save(p_, rows):
        o = io.StringIO(); csv.writer(o, lineterminator='\r\n').writerows(rows)
        with open(p_ + '.tmp_release', 'w', newline='') as f_: f_.write(o.getvalue())
        os.replace(p_ + '.tmp_release', p_)
    prows = _load(f'{N}/FROZEN1000_PATHS.csv'); col = {k: i for i, k in enumerate(prows[0])}
    hit = [r_ for r_ in prows[1:] if r_ and r_[col['frozen_id']] == pre['frozen_id']]
    if len(hit) != 1: die('movefix: FROZEN row count != 1 AFTER move (folder moved; fix index by hand)')
    hit[0][col['path']] = final; hit[0][col['exists']] = 'True'; hit[0][col['in_usable_folder']] = 'True'
    hit[0][col['fix']] = 'FIXED+MOVED 2026-11-13: accepted fix released into Usable_Scenes_1278'
    mrows = _load(f'{N}/MANIFEST.csv'); mh = mrows[0]
    nm = {'scene_id': tname, 'cohort': pre['cohort'], 'source_path': pre['source_rel'], 'original_source': osrc, 'status': 'usable', 'isaac_tolerance': tol, 'task': task}
    mrows.append([nm[k] for k in mh])
    _save(f'{N}/FROZEN1000_PATHS.csv', prows); _save(f'{N}/MANIFEST.csv', mrows)
    raw = open(f'{N}/MOVE_LOG.tsv', newline='').read(); nl = '\r\n' if '\r\n' in raw else '\n'
    atomic_append(f'{N}/MOVE_LOG.tsv', ('' if raw.endswith(nl) else nl) + f'{d}\t{final}' + nl)
new = not os.path.exists(LOG)
atomic_append(LOG, ('time\tscene_id\tfix_type\tfiles_changed\tsha256_old_to_new\tbackup_path\n' if new else '') + '\t'.join(row) + '\n')
with open(f'{S}/released.txt', 'a') as fo: fo.write(sid + '\n')
import subprocess as _sp
_sp.run(['python3', '-I', '/tmp/claude-1001/-/c7cbb294-f4ea-48b2-8784-be09b3873a5b/scratchpad/release/scripts/drop_note.py', '/tmp/claude-1001/-/c7cbb294-f4ea-48b2-8784-be09b3873a5b/scratchpad/release', tname], env=dict(os.environ, RELEASE_LOCK_HELD='1'))
print('RELEASED', sid, nfiles, 'files copied server-side,', len(changed), 'replaced')
