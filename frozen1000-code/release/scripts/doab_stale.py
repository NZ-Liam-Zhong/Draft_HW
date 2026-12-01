"""doab_stale.py S [--apply] : move stale doability/ out of released eval packages (backup kept)."""
import datetime, os, sys, fcntl
S = sys.argv[1]; APPLY = '--apply' in sys.argv
N = '/mnt/nas/Finished_Scenes/Usable_Scenes_1278'; LOG = f'{N}/RELEASE_LOG.tsv'; SD = '/mnt/nas/Finished_Scenes/Superseded_Eval_20261113'
_LK = open(f'{S}/.release.lock', 'w'); fcntl.flock(_LK, fcntl.LOCK_EX)
import os as _osh
if _osh.path.exists('/tmp/claude-1001/-/c7cbb294-f4ea-48b2-8784-be09b3873a5b/scratchpad/release/HOLD_ALL'): print('HOLD_ALL: deploy window, no NAS writes'); raise SystemExit(3)
rows = [l.split('\t') for l in open(LOG).read().splitlines()[1:]]
latest = {}
for r in rows:
    if r[2].startswith('E-RETROFIT'): latest[r[1]] = r
moved = []
for name, r in sorted(latest.items()):
    d = f'{N}/{name}/doability'
    if not os.path.isdir(d): continue
    wrote = [x for x in r[3].split(',') if x.startswith('doability/')]
    if wrote: print('SKIP (release wrote doability/)', name); continue
    t_rel = datetime.datetime.fromisoformat(r[0]).timestamp()
    mt = [os.path.getmtime(os.path.join(dp, f)) for dp, dn, fn in os.walk(d) for f in fn]
    if not mt or max(mt) >= t_rel: print('SKIP (doability/ not older than release)', name); continue
    dest = f'{SD}/{name}/doability_stale'
    if os.path.exists(dest): print('SKIP (backup exists)', name); continue
    print(('MOVE ' if APPLY else 'WOULD MOVE '), name, len(mt), 'files, newest', datetime.datetime.fromtimestamp(max(mt)).isoformat(timespec='minutes'))
    if APPLY:
        os.makedirs(os.path.dirname(dest), exist_ok=True); os.rename(d, dest)
        row = [datetime.datetime.now().astimezone().isoformat(timespec='seconds'), name, 'DOABILITY_STALE', 'doability/ moved out (pre-release, stale)', f'{len(mt)} files', dest]
        lo = open(LOG, newline='').read()
        with open(LOG + '.tmp_release', 'w', newline='') as f: f.write(lo + '\t'.join(row) + '\n')
        os.replace(LOG + '.tmp_release', LOG); moved.append(name)
print('moved', len(moved))
