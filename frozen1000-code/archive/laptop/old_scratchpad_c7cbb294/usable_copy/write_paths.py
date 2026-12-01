"""After the move: write move logs where consumers look, and the frozen-1000 path map (2026-11-11)."""
import json, csv, os
S = '/tmp/claude-1001/-/c7cbb294-f4ea-48b2-8784-be09b3873a5b/scratchpad/usable_copy'
F = '/mnt/nas/Finished_Scenes'; D = F + '/Usable_Scenes_1278'
moves = [l.rstrip('\n').split('\t') for l in open(S + '/MOVE_LOG.tsv') if l.strip()]
hdr = 'old_path\tnew_path\n'
open(D + '/MOVE_LOG.tsv', 'w').write(hdr + ''.join(f'{a}\t{b}\n' for a, b in moves))
note = ('These scenes were MOVED (not copied) on 2026-11-11 to /mnt/nas/Finished_Scenes/Usable_Scenes_1278/.\n'
        'MOVED_SCENES.tsv in this folder maps each old path to its new path. Scenes still here were not moved:\n'
        'they are not usable, not ready, or were removed for a missing mechanism / failing soft object (see '
        'Usable_Scenes_1278/REMOVED.csv).\n')
for c in ['rss', 'eval_1', 'eval_2', 'eval_3', 'eval_4']:
    sub = [(a, b) for a, b in moves if a.startswith(f'{F}/{c}/')]
    open(f'{F}/{c}/MOVED_SCENES.tsv', 'w').write(hdr + ''.join(f'{a}\t{b}\n' for a, b in sub))
    open(f'{F}/{c}/MOVED_README.txt', 'w').write(note)
newpath = {a: b for a, b in moves}
# frozen-1000 path map
fz = {s['scene_id']: s for s in json.load(open('/home/test/Desktop/frozen-1000-20261110.json'))['scenes']}
counted = json.load(open('/home/test/Desktop/counted.json'))['counted']
st = {r[0]: r for r in json.load(open(S + '/counted_status.json'))}
repl = {}
for r in csv.DictReader(open('/home/test/Desktop/frozen1000_replacements.csv')):
    k = r['replaces']; repl[k] = r['replacement_scene_id']
    if k.startswith('eval'): repl[k.split('__')[-1]] = r['replacement_scene_id']
sw = {r['frozen_entry']: r['rss_scene'] for r in csv.DictReader(open('/home/test/Desktop/frozen1000_rss_swaps.csv'))}
un = {r['scene_id']: r for r in csv.DictReader(open('/home/test/Desktop/frozen1000_20_unfixed.csv'))}
def where(sid):
    """sid is rss id or <cohort>__<id>; return current absolute path."""
    if '__' in sid and sid.split('__')[0] in ('eval_1', 'eval_2', 'eval_3', 'eval_4'):
        old = f"{F}/{sid.split('__')[0]}/{sid.split('__', 1)[1]}"
    else:
        old = f'{F}/rss/{sid}'
    return newpath.get(old, old)
out = []
for i in counted:
    _, coh, _, s = st[i]
    if s == 'ok':
        sid = i if coh == 'rss' else f'{coh}__{i}'; fix = ''
    elif i in sw:
        sid = sw[i]; fix = 'RSS rebuild (frozen1000_rss_swaps.csv): ' + s
    else:
        sid = i if coh == 'rss' else f'{coh}__{i}'
        fix = 'NEEDS FIX: ' + (un[i]['problem'] if i in un else s)
    p = where(sid)
    out.append(dict(frozen_id=i, frozen_cohort=coh, scene_id=sid, path=p, exists=os.path.isdir(p), in_usable_folder=p.startswith(D + '/'), fix=fix))
with open('/home/test/Desktop/frozen1000_paths.csv', 'w', newline='') as f:
    w = csv.DictWriter(f, fieldnames=list(out[0])); w.writeheader(); w.writerows(out)
import shutil; shutil.copy('/home/test/Desktop/frozen1000_paths.csv', D + '/FROZEN1000_PATHS.csv')
import collections as C
print(C.Counter((o['in_usable_folder'], o['exists'], o['fix'].split(':')[0]) for o in out))
