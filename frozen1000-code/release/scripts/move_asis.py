"""move_asis.py S SID : move a verified, unedited rss/<sid> into Usable_Scenes_1278 unchanged (server-side copy; original kept as .pre_move backup)."""
import csv, datetime, io, json, os, shutil, sys, fcntl
import sys as _sys_nv, os as _os_nv; _sys_nv.path.insert(0, _os_nv.path.dirname(_os_nv.path.abspath(__file__))); import nasverify as _nv; _nv.install(globals())  # server-side (O_DIRECT) verify of NAS writes, coordinator 2026-11-21
S, sid = sys.argv[1], sys.argv[2]
N = '/mnt/nas/Finished_Scenes/Usable_Scenes_1278'; LOG = f'{N}/RELEASE_LOG.tsv'; BAK = '.bak_release1112'
_LK = open(f'{S}/.release.lock', 'w'); fcntl.flock(_LK, fcntl.LOCK_EX)
import os as _osh
if _osh.path.exists('/tmp/claude-1001/-/c7cbb294-f4ea-48b2-8784-be09b3873a5b/scratchpad/release/HOLD_ALL'): print('HOLD_ALL: deploy window, no NAS writes'); raise SystemExit(3)
def die(m): print('ABORT MOVE', sid, m); sys.exit(2)
if any((sid.split('__', 1)[-1]).startswith(_p) or sid.startswith(_p) for _p in (open('/tmp/claude-1001/-/c7cbb294-f4ea-48b2-8784-be09b3873a5b/scratchpad/release/block_prefix.txt').read().split() if os.path.exists('/tmp/claude-1001/-/c7cbb294-f4ea-48b2-8784-be09b3873a5b/scratchpad/release/block_prefix.txt') else [])): die('blocked: do-not-release list')
src = f'/mnt/nas/Finished_Scenes/rss/{sid}'; tgt = f'{N}/{sid}'; tmp = tgt + '.new_tmp'; bak = src + '.pre_move_20261113'
if not os.path.isdir(src): die('source missing')
for x in (tgt, tmp, bak):
    if os.path.exists(x): die('exists: ' + x)
fp = f'{N}/FROZEN1000_PATHS.csv'; rows = list(csv.reader(io.StringIO(open(fp, newline='').read()))); c = {k: i for i, k in enumerate(rows[0])}
hit = [r for r in rows[1:] if r and r[c['scene_id']] == sid]
if len(hit) != 1 or hit[0][c['path']] != src or hit[0][c['in_usable_folder']] != 'False': die('FROZEN row not as expected')
counted = set(json.load(open(os.path.expanduser('~/Desktop/counted.json')))['counted'])
if hit[0][c['frozen_id']] not in counted: die('not counted')
man = list(csv.reader(io.StringIO(open(f'{N}/MANIFEST.csv', newline='').read())))
if any(x and x[0] == sid for x in man[1:]): die('already in MANIFEST')
def _j(rel):
    q = f'{src}/{rel}'; return json.load(open(q)) if os.path.exists(q) else {}
ic = _j('isaac/isaac_check.json')
if ic.get('ok') is not True: die('isaac_check not ok')
task = _j('twin/task.json').get('instruction') or ''
if not task: die('no instruction')
pre_ = sid.split('__')[0]
osrc = {'openaoe': 'Open-AoE', 'reka': 'Reka', 'caryx': 'CaryX', 'holoassist': 'HoloAssist'}.get(pre_, '')
if not osrc:
    ns = (_j('twin/job.json').get('nas_source') or '').lower().split('/')
    osrc = next(({'caryx': 'CaryX', 'openaoe': 'Open-AoE', 'holoassist': 'HoloAssist'}[x] for x in ns if x in ('caryx', 'openaoe', 'holoassist')), 'unknown')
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
nf = 0
for dp, dn, fn in os.walk(src):
    rel = os.path.relpath(dp, src); od = tmp if rel == '.' else f'{tmp}/{rel}'; os.makedirs(od, exist_ok=True)
    for f in fn: sscopy(f'{dp}/{f}', f'{od}/{f}'); nf += 1
os.rename(tmp, tgt); os.rename(src, bak)
for q in (fp, f'{N}/MANIFEST.csv', f'{N}/MOVE_LOG.tsv'):
    if not os.path.exists(q + BAK): shutil.copy2(q, q + BAK)
def save(p, rws):
    o = io.StringIO(); csv.writer(o, lineterminator='\r\n').writerows(rws)
    with open(p + '.tmp_release', 'w', newline='') as f: f.write(o.getvalue())
    os.replace(p + '.tmp_release', p)
r = hit[0]; r[c['path']] = tgt; r[c['in_usable_folder']] = 'True'; r[c['exists']] = 'True'
r[c['fix']] = 'MOVED AS-IS 2026-11-13: verified no edit; L1 GOAL VALID; isaac export ' + (ic.get('tolerance') or '?')
save(fp, rows)
mh = man[0]; nm = {'scene_id': sid, 'cohort': 'rss', 'source_path': f'rss/{sid}', 'original_source': osrc, 'status': 'usable', 'isaac_tolerance': ic.get('tolerance') or 'strict', 'task': task}
man.append([nm[k] for k in mh]); save(f'{N}/MANIFEST.csv', man)
ml = open(f'{N}/MOVE_LOG.tsv', newline='').read(); nl = '\r\n' if '\r\n' in ml else '\n'
with open(f'{N}/MOVE_LOG.tsv.tmp_release', 'w', newline='') as f: f.write(ml + ('' if ml.endswith(nl) else nl) + f'{src}\t{tgt}' + nl)
os.replace(f'{N}/MOVE_LOG.tsv.tmp_release', f'{N}/MOVE_LOG.tsv')
row = [datetime.datetime.now().astimezone().isoformat(timespec='seconds'), sid, 'MOVE', f'none (moved as-is, {nf} files)', '-', bak]
lo = open(LOG, newline='').read()
with open(LOG + '.tmp_release', 'w', newline='') as f: f.write(lo + '\t'.join(row) + '\n')
os.replace(LOG + '.tmp_release', LOG)
with open(f'{S}/released.txt', 'a') as f: f.write(sid + '\n')
import subprocess as _sp
_sp.run(['python3', '-I', '/tmp/claude-1001/-/c7cbb294-f4ea-48b2-8784-be09b3873a5b/scratchpad/release/scripts/drop_note.py', '/tmp/claude-1001/-/c7cbb294-f4ea-48b2-8784-be09b3873a5b/scratchpad/release', sid], env=dict(os.environ, RELEASE_LOCK_HELD='1'))
print('MOVED', sid, nf, 'files; backup', bak)
