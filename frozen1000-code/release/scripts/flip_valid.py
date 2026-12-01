"""flip_valid.py S SID REASON: after a coordinator-approved release, set the L1_STATUS.csv row VALID and move L1_NOT_VALID.txt to Usable_Backups_1278. Release lock + HOLD_ALL guard; tmp + os.replace."""
import csv, datetime, fcntl, io, os, sys
import sys as _sys_nv, os as _os_nv; _sys_nv.path.insert(0, _os_nv.path.dirname(_os_nv.path.abspath(__file__))); import nasverify as _nv; _nv.install(globals())  # server-side (O_DIRECT) verify of NAS writes, coordinator 2026-11-21
S, sid, reason = sys.argv[1:4]; U = '/mnt/nas/Finished_Scenes/Usable_Scenes_1278'; B = '/mnt/nas/Finished_Scenes/Usable_Backups_1278'
lk = open(f'{S}/.release.lock', 'w'); fcntl.flock(lk, fcntl.LOCK_EX)
if os.path.exists(f'{S}/HOLD_ALL'): print('HOLD_ALL'); sys.exit(3)
p = f'{U}/L1_STATUS.csv'; rows = list(csv.reader(open(p, newline=''))); hit = [r for r in rows[1:] if r[0] == sid]
if len(hit) != 1: print('row count', len(hit)); sys.exit(2)
now = datetime.datetime.now(datetime.timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')
_old = hit[0][2]; hit[0][2:6] = ['VALID', now, reason, 'coordinator flip after release']
open('/tmp/claude-1001/-/c7cbb294-f4ea-48b2-8784-be09b3873a5b/scratchpad/l1rs/flips.tsv', 'a').write(f'{now}\t{sid}\t{_old}\tVALID\t\tmanual\n')  # source=manual (coordinator 2026-11-20)
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import provisional as _pv; _pv.enforce(rows, {k: i for i, k in enumerate(rows[0])})
o = io.StringIO(); csv.writer(o, lineterminator='\n').writerows(rows); open(p + '.tmp_flip', 'w', newline='').write(o.getvalue()); os.replace(p + '.tmp_flip', p)
m = f'{U}/{sid}/L1_NOT_VALID.txt'
if os.path.exists(m): os.replace(m, f'{B}/{sid}.L1_NOT_VALID_{now[:10].replace("-","")}.txt')
open(f'{S}/HOLD_NOTES.txt', 'a').write(f'{now} FLIP VALID {sid}: {reason}; marker moved to Usable_Backups_1278\n'); print('FLIPPED', sid)
