"""Prepare the 124 eval soft-part rebuilds: source, window, task, rigid-fallback list -> intake.json (no cutting)."""
import json, csv, re, sys, subprocess
from pathlib import Path
S = Path('/tmp/claude-1001/-/c7cbb294-f4ea-48b2-8784-be09b3873a5b/scratchpad')
FS = Path('/mnt/nas/Finished_Scenes')
found = json.load(open(S/'evalinfo/found1.json'))
src_lines = {l.split()[0]: l.split()[1:] for l in open(S/'evalinfo/simready_src.txt')}
for i, v in src_lines.items():
    if i not in found and v and v[0].lower().endswith('.mp4'):
        found[i] = ('sim_ready_dir', f'Finished_Scenes/sim_ready/{i}/source/{v[0]}')
found.setdefault('GX011070_e78fc0e1', ('filename_match', '00_READY/1005/GX011070.MP4'))
out, missing = [], []
for line in open(S/'eval_broken_soft.txt'):
    ev, h = line.split()
    d = FS/ev/h
    tp = d/'original/current_task/task.json'
    if not tp.exists(): tp = d/'original/native_package/task.json'
    t = json.load(open(tp))
    lt = d/'original/current_task/legacy_task_specification.json'
    legacy = json.load(open(lt)) if lt.exists() else {}
    td = json.load(open(d/'task_definition.json'))
    res = json.load(open(d/'result.json'))
    rigid, conv = [], []
    for st in res.get('history', []):
        if st.get('step') == 'rigid_fallback':
            rigid += [o for o in st.get('objects', []) if o not in rigid]
        if st.get('step') == 'deformable_conversion':
            conv.append(st.get('reason') or st.get('result'))
    rec = {'eval': ev, 'id': h, 'scene_id': 'egoinfinity__' + h, 'task': t.get('task', ''),
           'observed': t.get('reason', ''), 'success': t.get('success_criteria', ''),
           'anchor': t.get('anchor_time_s'), 'end': t.get('end_time_s'),
           'objects': [{k: o.get(k) for k in ('id', 'description', 'role', 'count', 'physics_type', 'physical_behavior')}
                       for o in t.get('objects', [])],
           'legacy_task': legacy.get('task_description', ''), 'task_file': str(tp.relative_to(d)), 'rigid_fallback': rigid, 'conversion': conv, 'td_keys': list(td.keys())[:20]}
    if h in found:
        rec['source_via'], rec['source'] = found[h]
        out.append(rec)
    else:
        missing.append(rec)
json.dump({'ok': out, 'missing': missing}, open(S/'evalrebuild/intake.json', 'w'), indent=1, ensure_ascii=False)
print(len(out), 'with source;', len(missing), 'missing:', [m['id'] for m in missing])
print('no rigid_fallback step:', [r['id'] for r in out if not r['rigid_fallback']])
print('no anchor/end:', [r['id'] for r in out if r['anchor'] is None or r['end'] is None])
