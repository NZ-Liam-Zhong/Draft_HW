"""(2026-11-09) What each never-certified eval's old package found about itself (result.json history), in object names,
appended to its brief (previous_attempts.md) under '## What the old package's own checks found'."""
import json, sys
from pathlib import Path
FS = Path('/mnt/nas/Finished_Scenes'); OUT = FS / 'rss/_sources/egoinfinity'
E = Path(__file__).parent
HEAD = "\n## What the old package's own checks found (its build history; use it to avoid the same problems)\n"


def names(d):
    try:
        b = json.load(open(d / 'task_definition.json')).get('native_object_bindings') or {}
    except Exception:
        b = {}
    return {v.get('asset_root'): k for k, v in b.items() if isinstance(v, dict) and v.get('asset_root')}


def nm(path, amap):
    for root, n in amap.items():
        if path.startswith(root + '/') or path == root:
            return n
    return path.split('/authored')[0].split('/')[-1]


def findings(d):
    amap = names(d)
    try:
        h = json.load(open(d / 'result.json')).get('history', [])
    except Exception:
        return []
    out, codes = [], []
    for st in h:
        s = st.get('step')
        if s == 'physics' and st.get('passed') is False:
            codes += [c for c in st.get('codes', []) if c not in codes]
        for f in st.get('filtered', []) or []:
            out.append(f"- {nm(f.get('a',''), amap)} and {nm(f.get('b',''), amap)} started {1000*float(f.get('depth_m') or 0):.0f} mm "
                       f"inside each other ({f.get('reason') or 'not separated'}): lay them apart, touching only where they touch in the video.")
        for k, what in (('floating_dropped', 'was floating and got dropped'), ('large_static', 'was made static because it was large'),
                        ('sunk_seated', 'had sunk into its support and was re-seated')):
            for x in st.get(k) or []:
                out.append(f"- {nm(str(x), amap)} {what}: place it resting on its real support.")
        if st.get('reason') and s not in ('physics',):
            out.append(f"- step {s}: {str(st['reason'])[:200]}")
    if codes:
        out.insert(0, f"- its physics checks failed with: {', '.join(codes)} (e.g. settle_translation = things kept moving "
                      "after the settle; penetration = parts overlapping): make every object rest where it is placed.")
    return out[:15]


rows = json.load(open(E / 'intake35.json'))['ok']
n = 0
for r in rows:
    d = FS / r['eval'] / r['id']; p = OUT / r['scene_id'] / 'previous_attempts.md'
    if not p.exists():
        continue
    t = p.read_text()
    if HEAD.strip() in t:
        continue
    f = findings(d)
    add = HEAD + ("\n".join(f) if f else "- nothing beyond the failed flags above (the task definition was the main problem).") + "\n"
    p.write_text(t + add); n += 1
    print(r['scene_id'], len(f))
print('updated', n)
