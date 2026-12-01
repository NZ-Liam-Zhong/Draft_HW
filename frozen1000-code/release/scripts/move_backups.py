"""move_backups.py S [--apply] : move .pre_*/.bak_*/.new_tmp folders out of Usable_Scenes_1278 (rename only); one BACKUP_MOVE row each."""
import csv, datetime, os, re, sys, fcntl
S = sys.argv[1]; APPLY = '--apply' in sys.argv
N = '/mnt/nas/Finished_Scenes/Usable_Scenes_1278'; B = '/mnt/nas/Finished_Scenes/Usable_Backups_1278'; LOG = f'{N}/RELEASE_LOG.tsv'
if os.environ.get('MB_CYCLE_LOCK_HELD') != '1':
    l1 = open(f'{S}/.cycle.lock', 'w'); fcntl.flock(l1, fcntl.LOCK_EX)
l2 = open(f'{S}/.release.lock', 'w'); fcntl.flock(l2, fcntl.LOCK_EX)
import os as _osh
import sys as _sys_nv, os as _os_nv; _sys_nv.path.insert(0, _os_nv.path.dirname(_os_nv.path.abspath(__file__))); import nasverify as _nv; _nv.install(globals())  # server-side (O_DIRECT) verify of NAS writes, coordinator 2026-11-21
if _osh.path.exists('/tmp/claude-1001/-/c7cbb294-f4ea-48b2-8784-be09b3873a5b/scratchpad/release/HOLD_ALL'): print('HOLD_ALL: deploy window, no NAS writes'); raise SystemExit(3)
man = {r[0] for r in csv.reader(open(f'{N}/MANIFEST.csv')) if r}
frozen = {r['scene_id'] for r in csv.DictReader(open(f'{N}/FROZEN1000_PATHS.csv')) if r['path'].startswith(N + '/')}
idx = {'FROZEN1000_PATHS.csv', 'MANIFEST.csv', 'MOVE_LOG.tsv', 'REMOVED.csv', 'RELEASE_LOG.tsv'}
ents = sorted(os.listdir(N)); moves, scenes, other, idxf = [], [], [], []
for e in ents:
    p = f'{N}/{e}'
    if os.path.isdir(p) and (re.search(r'\.(pre_[A-Za-z0-9_]+|bak_[A-Za-z0-9_]+)$', e) or e.endswith('.new_tmp')): moves.append(e)
    elif os.path.isdir(p) and e in man: scenes.append(e)
    elif os.path.isfile(p) and (e in idx or any(e.startswith(x) for x in idx)): idxf.append(e)
    else: other.append(e)
print(f'entries {len(ents)} | backup/tmp dirs {len(moves)} | scene dirs (in MANIFEST) {len(scenes)} | index files {len(idxf)} | other {len(other)}')
print('frozen in Usable:', len(frozen), '| frozen rows whose folder missing:', [x for x in frozen if not os.path.isdir(f"{N}/{x}")][:5])
print('scene dirs not frozen (usable extras):', len(set(scenes) - frozen)); print('OTHER:', other[:30])
if APPLY:
    os.makedirs(B, exist_ok=True); rowsout = []
    for e in moves:
        dst = f'{B}/{e}'; k = 2
        while os.path.exists(dst): dst = f'{B}/{e}.m{k}'; k += 1
        os.rename(f'{N}/{e}', dst)
        rowsout.append([datetime.datetime.now().astimezone().isoformat(timespec='seconds'), e, 'BACKUP_MOVE', 'folder renamed out of Usable', f'{N}/{e}', dst])
    lo = open(LOG, newline='').read(); open(LOG + '.tmp_release', 'w', newline='').write(lo + ''.join('\t'.join(r) + '\n' for r in rowsout)); os.replace(LOG + '.tmp_release', LOG)
    print('moved', len(rowsout))
