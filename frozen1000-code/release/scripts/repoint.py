"""repoint.py S FID : point a frozen ID's FROZEN1000_PATHS row at the existing Usable/egoinfinity__<fid> RSS rebuild (no file moves)."""
import csv, datetime, io, json, os, shutil, sys, fcntl
import sys as _sys_nv, os as _os_nv; _sys_nv.path.insert(0, _os_nv.path.dirname(_os_nv.path.abspath(__file__))); import nasverify as _nv; _nv.install(globals())  # server-side (O_DIRECT) verify of NAS writes, coordinator 2026-11-21
S, fid = sys.argv[1], sys.argv[2]
N = '/mnt/nas/Finished_Scenes/Usable_Scenes_1278'; LOG = f'{N}/RELEASE_LOG.tsv'; BAK = '.bak_release1112'
_LK = open(f'{S}/.release.lock', 'w'); fcntl.flock(_LK, fcntl.LOCK_EX)
import os as _osh
if _osh.path.exists('/tmp/claude-1001/-/c7cbb294-f4ea-48b2-8784-be09b3873a5b/scratchpad/release/HOLD_ALL'): print('HOLD_ALL: deploy window, no NAS writes'); raise SystemExit(3)
def die(m): print('ABORT REPOINT', fid, m); sys.exit(2)
if any((fid.split('__', 1)[-1]).startswith(_p) or fid.startswith(_p) for _p in (open('/tmp/claude-1001/-/c7cbb294-f4ea-48b2-8784-be09b3873a5b/scratchpad/release/block_prefix.txt').read().split() if os.path.exists('/tmp/claude-1001/-/c7cbb294-f4ea-48b2-8784-be09b3873a5b/scratchpad/release/block_prefix.txt') else [])): die('blocked: do-not-release list')
FIXT = 'RSS rebuild with modelled mechanisms replaces eval package (benchmark ID kept)'
tgt_name = f'egoinfinity__{fid}'; tgt = f'{N}/{tgt_name}'; rsrc = f'/mnt/nas/Finished_Scenes/rss/{tgt_name}'
MOVE = not os.path.isdir(tgt)
if MOVE and not os.path.isdir(rsrc): die('RSS rebuild folder in neither Usable nor rss/')
if MOVE and (os.path.exists(tgt + '.new_tmp') or os.path.exists(rsrc + '.pre_move_20261113')): die('tmp/backup exists')
man_rows = list(csv.reader(io.StringIO(open(f'{N}/MANIFEST.csv', newline='').read())))
in_man = any(x and x[0] == tgt_name for x in man_rows[1:])
if not MOVE and not in_man: die('in Usable but not in MANIFEST (inconsistent)')
if MOVE and in_man: die('in MANIFEST but folder not in Usable (inconsistent)')
if MOVE:
    src_ = rsrc
    def _j(rel):
        q = f'{src_}/{rel}'; return json.load(open(q)) if os.path.exists(q) else {}
    task = _j('twin/task.json').get('instruction') or ''
    if not task: die('no task instruction in rss copy')
    tol = _j('isaac/isaac_check.json').get('tolerance') or ''
    if not tol: die('no isaac tolerance in rss copy')
    ns = (_j('twin/job.json').get('nas_source') or '').lower().split('/')
    osrc = next(({'caryx': 'CaryX', 'openaoe': 'Open-AoE', 'holoassist': 'HoloAssist'}[x] for x in ns if x in ('caryx', 'openaoe', 'holoassist')), 'unknown')
_fr = [x for x in csv.DictReader(open(f'{N}/FROZEN1000_PATHS.csv')) if x['frozen_id'] == fid]
if len(_fr) != 1: die('FROZEN row count != 1')
_old = _fr[0]['scene_id']; SUPER = None
for k in range(1, 6):
    e = f'eval_{k}__{fid}'
    if os.path.exists(f'{N}/{e}'):
        if e == _old and _fr[0]['path'] == f'{N}/{e}': SUPER = e
        else: die(f'{e} exists in Usable but is not the FROZEN row path (inconsistent)')
SDIR = '/mnt/nas/Finished_Scenes/Superseded_Eval_20261113'
if SUPER and os.path.exists(f'{SDIR}/{SUPER}'): die('superseded target already exists')
p = f'{N}/FROZEN1000_PATHS.csv'
raw = open(p, newline='').read(); rows = list(csv.reader(io.StringIO(raw))); c = {k: i for i, k in enumerate(rows[0])}
hit = [r for r in rows[1:] if r and r[c['frozen_id']] == fid]
if len(hit) != 1: die('FROZEN row count != 1')
r = hit[0]; old = list(r)
if any(x and x[c['scene_id']] == tgt_name for x in rows[1:] if x is not r): die('another FROZEN row already uses ' + tgt_name)
if not os.path.exists(p + BAK): shutil.copy2(p, p + BAK)
if MOVE:
    def sscopy(a, b):
        with open(a, 'rb') as fi, open(b, 'wb') as fo:
            n = os.fstat(fi.fileno()).st_size; off = 0
            while off < n:
                k = os.copy_file_range(fi.fileno(), fo.fileno(), n - off)
                if k == 0: break
                off += k
        if os.path.getsize(a) != os.path.getsize(b):
            shutil.copyfile(a, b)  # copy_file_range came up short on CIFS: plain copy
            if os.path.getsize(a) != os.path.getsize(b): die('size mismatch after fallback ' + b)
        shutil.copystat(a, b)
    tmp = tgt + '.new_tmp'; nf = 0
    for dp, dn, fn in os.walk(rsrc):
        rel = os.path.relpath(dp, rsrc); od = tmp if rel == '.' else f'{tmp}/{rel}'; os.makedirs(od, exist_ok=True)
        for f in fn: sscopy(f'{dp}/{f}', f'{od}/{f}'); nf += 1
    os.rename(tmp, tgt); os.rename(rsrc, rsrc + '.pre_move_20261113')
    for q in (f'{N}/MANIFEST.csv', f'{N}/MOVE_LOG.tsv'):
        if not os.path.exists(q + BAK): shutil.copy2(q, q + BAK)
    mh = man_rows[0]; nm = {'scene_id': tgt_name, 'cohort': 'rss', 'source_path': f'rss/{tgt_name}', 'original_source': osrc, 'status': 'usable', 'isaac_tolerance': tol, 'task': task}
    man_rows.append([nm[k] for k in mh])
    o2 = io.StringIO(); csv.writer(o2, lineterminator='\r\n').writerows(man_rows)
    with open(f'{N}/MANIFEST.csv.tmp_release', 'w', newline='') as f: f.write(o2.getvalue())
    os.replace(f'{N}/MANIFEST.csv.tmp_release', f'{N}/MANIFEST.csv')
    ml = open(f'{N}/MOVE_LOG.tsv', newline='').read(); nl = '\r\n' if '\r\n' in ml else '\n'
    with open(f'{N}/MOVE_LOG.tsv.tmp_release', 'w', newline='') as f: f.write(ml + ('' if ml.endswith(nl) else nl) + f'{rsrc}\t{tgt}' + nl)
    os.replace(f'{N}/MOVE_LOG.tsv.tmp_release', f'{N}/MOVE_LOG.tsv')
r[c['scene_id']] = tgt_name; r[c['path']] = tgt; r[c['exists']] = 'True'; r[c['in_usable_folder']] = 'True'
r[c['fix']] = FIXT
o = io.StringIO(); csv.writer(o, lineterminator='\r\n').writerows(rows)
with open(p + '.tmp_release', 'w', newline='') as f: f.write(o.getvalue())
os.replace(p + '.tmp_release', p)
row = [datetime.datetime.now().astimezone().isoformat(timespec='seconds'), tgt_name, 'REPOINT', 'none (index only)',
       f"FROZEN1000_PATHS {fid}: {old[c['scene_id']]} @ {old[c['path']]} -> {tgt_name}", f"fallback kept: {old[c['path']]}" + (f'; moved from {rsrc}, backup {rsrc}.pre_move_20261113' if MOVE else '')]
lo = open(LOG, newline='').read()
with open(LOG + '.tmp_release', 'w', newline='') as f: f.write(lo + '\t'.join(row) + '\n')
os.replace(LOG + '.tmp_release', LOG)
if SUPER:
    # RSS copy is in Usable and FROZEN now points to it: move the superseded eval package out (never zero folders)
    if not os.path.isdir(tgt): die('RSS copy missing at supersede time (abort before moving eval package)')
    os.makedirs(SDIR, exist_ok=True)
    os.rename(f'{N}/{SUPER}', f'{SDIR}/{SUPER}')
    for q in (f'{N}/MANIFEST.csv', f'{N}/MOVE_LOG.tsv'):
        if not os.path.exists(q + BAK): shutil.copy2(q, q + BAK)
    mr = list(csv.reader(io.StringIO(open(f'{N}/MANIFEST.csv', newline='').read()))); mh = mr[0]
    hits = [x for x in mr[1:] if x and x[0] == SUPER]
    for x in hits: x[mh.index('status')] = f'superseded (benchmark ID \u2192 {tgt_name})'
    o3 = io.StringIO(); csv.writer(o3, lineterminator='\r\n').writerows(mr)
    with open(f'{N}/MANIFEST.csv.tmp_release', 'w', newline='') as f: f.write(o3.getvalue())
    os.replace(f'{N}/MANIFEST.csv.tmp_release', f'{N}/MANIFEST.csv')
    ml = open(f'{N}/MOVE_LOG.tsv', newline='').read(); nl = '\r\n' if '\r\n' in ml else '\n'
    with open(f'{N}/MOVE_LOG.tsv.tmp_release', 'w', newline='') as f: f.write(ml + ('' if ml.endswith(nl) else nl) + f'{N}/{SUPER}\t{SDIR}/{SUPER}' + nl)
    os.replace(f'{N}/MOVE_LOG.tsv.tmp_release', f'{N}/MOVE_LOG.tsv')
    lo = open(LOG, newline='').read()
    sr = [datetime.datetime.now().astimezone().isoformat(timespec='seconds'), SUPER, 'SUPERSEDE', 'folder moved out of Usable (fallback kept)', f'MANIFEST status -> superseded; {len(hits)} row(s)', f'{SDIR}/{SUPER}']
    with open(LOG + '.tmp_release', 'w', newline='') as f: f.write(lo + '\t'.join(sr) + '\n')
    os.replace(LOG + '.tmp_release', LOG)
    print('SUPERSEDED', SUPER, '->', f'{SDIR}/{SUPER}')
with open(f'{S}/released.txt', 'a') as f: f.write(fid + '\n')
import subprocess as _sp
_sp.run(['python3', '-I', '/tmp/claude-1001/-/c7cbb294-f4ea-48b2-8784-be09b3873a5b/scratchpad/release/scripts/drop_note.py', '/tmp/claude-1001/-/c7cbb294-f4ea-48b2-8784-be09b3873a5b/scratchpad/release', tgt_name], env=dict(os.environ, RELEASE_LOCK_HELD='1'))
print('REPOINTED', fid, '->', tgt_name)
