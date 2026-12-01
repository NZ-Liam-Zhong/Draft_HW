"""add_keep.py S SID [SID...]: packaging fix (coordinator-approved 2026-11-18): add an empty twin/run/.keep so twin/run/ exists
(scene.py writes run/build_stack.txt; empty dirs were dropped). Strictly additive (refuses if the file exists), delta backup,
one 'PACKAGING (twin/run/.keep)' RELEASE_LOG row per scene, under the release lock + HOLD_ALL guard."""
import datetime, fcntl, os, sys, tempfile
import sys as _sys_nv, os as _os_nv; _sys_nv.path.insert(0, _os_nv.path.dirname(_os_nv.path.abspath(__file__))); import nasverify as _nv; _nv.install(globals())  # server-side (O_DIRECT) verify of NAS writes, coordinator 2026-11-21
S = sys.argv[1]; N = '/mnt/nas/Finished_Scenes/Usable_Scenes_1278'; LOG = f'{N}/RELEASE_LOG.tsv'
lk = open(f'{S}/.release.lock', 'w'); fcntl.flock(lk, fcntl.LOCK_EX)
if os.path.exists(f'{S}/HOLD_ALL'): print('HOLD_ALL: deploy window, no NAS writes'); raise SystemExit(3)
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import delta as _delta
empty = tempfile.NamedTemporaryFile(dir=S, prefix='keep_', delete=False); empty.close()
for sid in sys.argv[2:]:
    d = f'{N}/{sid}'
    if not os.path.isdir(f'{d}/twin'): print(sid, 'HELD: no twin/'); continue
    if os.path.exists(f'{d}/twin/run/.keep'): print(sid, 'HELD: twin/run/.keep exists'); continue
    ov = {'twin/run/.keep': empty.name}; pl = _delta.plan(d, ov)
    if pl['replaced'] or pl['removed']: print(sid, 'HELD: not additive'); continue
    tag = next(t for t in ('.pre_keep_20261118', '.pre_keep2_20261118') if not os.path.exists(d + t))
    _delta.apply(d, ov, d + tag, pl, 'PACKAGING', lambda m: (_ for _ in ()).throw(SystemExit(m)))
    row = [datetime.datetime.now().astimezone().isoformat(timespec='seconds'), sid, 'PACKAGING (twin/run/.keep)',
           'twin/run/.keep', 'empty file so twin/run/ exists (scene.py writes run/build_stack.txt); coordinator OK 2026-11-18', d + tag]
    lo = open(LOG, newline='').read(); open(LOG + '.tmp_release', 'w', newline='').write(lo + '\t'.join(row) + '\n'); os.replace(LOG + '.tmp_release', LOG)
    print(sid, 'ADDED twin/run/.keep')
os.remove(empty.name)
