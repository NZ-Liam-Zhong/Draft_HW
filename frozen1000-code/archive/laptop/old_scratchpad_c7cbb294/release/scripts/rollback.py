"""rollback.py S NAME : undo one release (never deletes). NAME = Usable folder name as in RELEASE_LOG."""
import csv, datetime, io, os, shutil, sys, fcntl
S, name = sys.argv[1], sys.argv[2]
N = '/mnt/nas/Finished_Scenes/Usable_Scenes_1278'; LOG = f'{N}/RELEASE_LOG.tsv'; BAKX = '.bak_release1112'
RB = '/mnt/nas/Finished_Scenes/Rolledback_20261113'; TS = datetime.datetime.now().strftime('%Y%m%dT%H%M')
_LK = open(f'{S}/.release.lock', 'w'); fcntl.flock(_LK, fcntl.LOCK_EX)
def die(m): print('ABORT ROLLBACK', name, m); sys.exit(2)
rows = [l.split('\t') for l in open(LOG).read().splitlines()[1:]]
rel = [r for r in rows if r[1] == name and r[2] not in ('NOTE_DROP', 'SUPERSEDED', 'ROLLBACK', 'BACKUP_MOVE', 'RULE_NOTE')]
if not rel: die('no release row')
last = rel[-1]; kind = last[2]; bak = last[5]
_bm = {}
for r in rows:
    if len(r) > 5 and r[2] == 'BACKUP_MOVE': _bm[r[4]] = r[5]
if bak not in ('-', '') and not os.path.exists(bak) and bak in _bm: bak = _bm[bak]
elif bak not in ('-', '') and not os.path.exists(bak) and os.path.exists('/mnt/nas/Finished_Scenes/Usable_Backups_1278/' + os.path.basename(bak)):
    bak = '/mnt/nas/Finished_Scenes/Usable_Backups_1278/' + os.path.basename(bak)
DRY = '--dry-run' in sys.argv
cur = f'{N}/{name}'
if not os.path.isdir(cur): die('current folder missing')
if DRY: print('DRY-RUN rollback', name, kind, '| released copy would park at', RB, '| restore from', bak, '| exists:', os.path.isdir(bak)); sys.exit(0)
os.makedirs(RB, exist_ok=True)
park = f'{RB}/{name}.released_{TS}'
if os.path.exists(park): die('park target exists')
def load(p): return list(csv.reader(io.StringIO(open(p, newline='').read())))
def save(p, rws):
    o = io.StringIO(); csv.writer(o, lineterminator='\r\n').writerows(rws)
    with open(p + '.tmp_release', 'w', newline='') as f: f.write(o.getvalue())
    os.replace(p + '.tmp_release', p)
fp = f'{N}/FROZEN1000_PATHS.csv'; mp = f'{N}/MANIFEST.csv'
P, P0 = load(fp), load(fp + BAKX); c = {k: i for i, k in enumerate(P[0])}
M, M0 = load(mp), load(mp + BAKX)
cur_row = [r for r in P[1:] if r and r[c['path']] == cur]
if len(cur_row) != 1: die('FROZEN row for current path != 1')
fid = cur_row[0][c['frozen_id']]; orig = [r for r in P0[1:] if r and r[c['frozen_id']] == fid]
if len(orig) != 1: die('pre-release FROZEN row not found')
in_place = os.path.basename(bak).startswith(name + '.pre_') and orig[0][c['path']] == cur
# 1. park the released version, 2. restore the previous version (if any)
os.rename(cur, park)
if in_place:
    os.rename(bak, cur)
elif bak not in ('-', '') and os.path.isdir(bak):
    dest = orig[0][c['path']]
    if os.path.exists(dest): die('original path occupied; released copy parked at ' + park)
    os.rename(bak, dest)
# 3. indexes back to pre-release rows for this ID
for i, r in enumerate(P):
    if r and i and r[c['frozen_id']] == fid: P[i] = list(orig[0])
save(fp, P)
mh = M[0]; m0 = {r[0]: r for r in M0[1:] if r}
M = [M[0]] + [r for r in M[1:] if r and (r[0] != name or name in m0)]
M = [M[0]] + [(list(m0[r[0]]) if r[0] == name and name in m0 else r) for r in M[1:]]
save(mp, M)
row = [datetime.datetime.now().astimezone().isoformat(timespec='seconds'), name, 'ROLLBACK', f'undo {kind} of {last[0]}', 'released copy parked: ' + park, bak]
lo = open(LOG, newline='').read()
with open(LOG + '.tmp_release', 'w', newline='') as f: f.write(lo + '\t'.join(row) + '\n')
os.replace(LOG + '.tmp_release', LOG)
print('ROLLED BACK', name, kind, '| released copy at', park, '| restored', 'in place' if in_place else (orig[0][c['path']]))
