"""Prepare the 35 eval scenes the old packager never certified (no soft parts made rigid; its own validation failed:
task definition, scene/mechanism physics) for RSS rebuilds (user-approved 2026-11-09) -> intake35.json."""
import json
from pathlib import Path
S = Path('/tmp/claude-1001/-/c7cbb294-f4ea-48b2-8784-be09b3873a5b/scratchpad'); FS = Path('/mnt/nas/Finished_Scenes')
src = json.load(open(S / 'evalfix/rigid35_src.json'))
out = []
for x in src:
    ev, h = x['eval'], x['id']; d = FS / ev / h
    tp = d / 'original/current_task/task.json'
    if not tp.exists(): tp = d / 'original/native_package/task.json'
    t = json.load(open(tp))
    lt = d / 'original/current_task/legacy_task_specification.json'
    legacy = json.load(open(lt)) if lt.exists() else {}
    try: m = json.load(open(d / 'original/package_manifest.json'))
    except Exception: m = {}
    val = {k: m.get(k) for k in ('native_task_definition_valid', 'scene_physics_valid', 'mechanism_physics_valid',
                                 'benchmark_physics_valid') if k in m}
    soft = json.load(open(d / 'BENCHMARK_STATUS.json')).get('soft_objects', '')
    out.append({'eval': ev, 'id': h, 'scene_id': 'egoinfinity__' + h, 'task': t.get('task', ''),
                'observed': t.get('reason', ''), 'success': t.get('success_criteria', ''),
                'anchor': t.get('anchor_time_s'), 'end': t.get('end_time_s'),
                'objects': [{k: o.get(k) for k in ('id', 'description', 'role', 'count', 'physics_type', 'physical_behavior')}
                            for o in t.get('objects', [])],
                'legacy_task': legacy.get('task_description', ''), 'rigid_fallback': [], 'conversion': [],
                'validation': val, 'soft_label': soft, 'source_via': x['via'], 'source': x['source']})
json.dump({'ok': out, 'missing': []}, open(S / 'evalrebuild/intake35.json', 'w'), indent=1, ensure_ascii=False)
print(len(out), 'prepared; no anchor/end:', [r['id'] for r in out if r['anchor'] is None or r['end'] is None])
