"""drop_note.py S SCENE_NAME : remove SOFT_MOTION_NOTE.md (top level or isaac/) from a released Usable folder; log NOTE_DROP."""
import datetime, hashlib, os, sys, fcntl
S, name = sys.argv[1], sys.argv[2]
N = '/mnt/nas/Finished_Scenes/Usable_Scenes_1278'; LOG = f'{N}/RELEASE_LOG.tsv'
if os.environ.get('RELEASE_LOCK_HELD') != '1':
    _LK = open(f'{S}/.release.lock', 'w'); fcntl.flock(_LK, fcntl.LOCK_EX)
    import os as _osh
    if _osh.path.exists('/tmp/claude-1001/-/c7cbb294-f4ea-48b2-8784-be09b3873a5b/scratchpad/release/HOLD_ALL'): print('HOLD_ALL: deploy window, no NAS writes'); raise SystemExit(3)
d = f'{N}/{name}'; gone = []
for rel in ('SOFT_MOTION_NOTE.md', 'isaac/SOFT_MOTION_NOTE.md', 'twin/SOFT_MOTION_NOTE.md'):
    p = f'{d}/{rel}'
    if os.path.isfile(p):
        h = hashlib.sha256(open(p, 'rb').read()).hexdigest(); os.remove(p); gone.append(f'{rel}:{h}->-')
if gone:
    row = [datetime.datetime.now().astimezone().isoformat(timespec='seconds'), name, 'NOTE_DROP', 'removed stale SOFT_MOTION_NOTE.md (status CSV: drop at release)', ';'.join(gone), 'backup keeps it']
    lo = open(LOG, newline='').read()
    with open(LOG + '.tmp_release', 'w', newline='') as f: f.write(lo + '\t'.join(row) + '\n')
    os.replace(LOG + '.tmp_release', LOG)
    print('NOTE_DROP', name, gone)
