"""Add the cut eval rebuild clips to queue.csv, ahead of every row (backup first), and write d_ids/c_ids (3:1)."""
import csv, json, shutil, sys, time
from pathlib import Path
E = Path('/tmp/claude-1001/-/c7cbb294-f4ea-48b2-8784-be09b3873a5b/scratchpad/evalrebuild')
Q = Path('/home/test/rss_real2sim_pipeline/queue/queue.csv')
OUT = Path('/mnt/nas/Finished_Scenes/rss/_sources/egoinfinity')
order = [l.strip() for l in open('/tmp/claude-1001/-/c7cbb294-f4ea-48b2-8784-be09b3873a5b/scratchpad/eval_rebuild_ids.txt') if l.strip()]
segs = {}
for sid in order:
    f = OUT / sid / 'segment.json'
    if f.exists():
        segs[sid] = json.loads(f.read_text())
rows = list(csv.DictReader(open(Q)))
fields = list(rows[0].keys())
have = {r['scene_id'] for r in rows}
new = []
for sid in order:
    if sid not in segs or sid in have:
        continue
    s = segs[sid]
    new.append({**{f: '' for f in fields}, 'scene_id': sid, 'clip_id': s['clip_id'], 'dataset': 'egoinfinity',
                'family': s.get('family', ''), 'duration_s': f"{s['duration_s']:.1f}",
                'source': f'Finished_Scenes/rss/_sources/egoinfinity/{sid}/clip.mp4', 'copy_kind': 'segment',
                'material': 'flexible', 'diversity_round': '1', 'status': 'queued'})
if '--dry-run' in sys.argv:
    print(len(new), 'would be added'); sys.exit()
bak = Q.with_name(f'queue.before_eval_rebuild.csv')
if not bak.exists():
    shutil.copy2(Q, bak)
tmp = Q.with_name('queue.csv.tmp_evalrebuild')
w = csv.DictWriter(open(tmp, 'w', newline=''), fieldnames=fields)
w.writeheader(); w.writerows(new + rows)
del w
tmp.replace(Q)
print(len(new), 'added; queue rows now', len(new) + len(rows))
inq = {r['scene_id'] for r in new} | have
ids = [s for s in order if s in inq]
d = [s for s in ids if order.index(s) % 4 != 3]
c = [s for s in ids if order.index(s) % 4 == 3]
(E / 'd_ids.txt').write_text(''.join(x + '\n' for x in d))
(E / 'c_ids.txt').write_text(''.join(x + '\n' for x in c))
print('queued rebuilds: D', len(d), 'C', len(c))
