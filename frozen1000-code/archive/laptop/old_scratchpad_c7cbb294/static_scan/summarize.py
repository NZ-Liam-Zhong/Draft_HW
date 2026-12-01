"""Summary markdown for the frozen-1000 static scan."""
import collections, csv, sys
from pathlib import Path

CSV = Path(sys.argv[1]) if len(sys.argv) > 1 else Path.home() / 'Desktop' / 'frozen1000_static_scan.csv'
OUT = Path(sys.argv[2]) if len(sys.argv) > 2 else Path.home() / 'Desktop' / 'frozen1000_static_scan_summary.md'
FLAGS = ['film_bag', 'film_into', 'folded_sheet', 'static_mech', 'aabb_concave', 'cavity_in_notes',
         'zero_margin_region', 'region_overlap', 'held_goal', 'device_logic', 'missing_mech_names']
HEUR = {'film_bag': 'exact (manifest cloth list)', 'film_into': 'exact on task.json names',
        'folded_sheet': 'exact (rest-mesh dihedral from scene.usda, as filmtest/check_fold.py)',
        'static_mech': 'exact (manifest), "in floor" sub-tag heuristic', 'aabb_concave': 'heuristic (name / OBJ solidity<0.75)',
        'cavity_in_notes': 'heuristic (notes text)', 'zero_margin_region': 'heuristic (origin model)',
        'region_overlap': 'heuristic (scene.py footprints)', 'held_goal': 'heuristic (text keywords)',
        'device_logic': 'semi-exact', 'missing_mech_names': 'exact'}
KNOWN = {'film_bag': ['cb12f671', '36c262', '26d5f'], 'film_into': ['cb12f671', '36c262', '26d5f'],
         'static_mech': ['Video_ed2a305838d7', 'Video_a0b9a4aead96'], 'aabb_concave': ['GX011603_c4c0e498b527'],
         'device_logic': ['45889e3c'], 'cavity_in_notes': ['58def560', 'd7a6ec07', 'EM1-1451'],
         'zero_margin_region': ['GX011133_b4e4e51e327b'], 'region_overlap': ['e1461cff'],
         'held_goal': ['019ff587']}

rows = list(csv.DictReader(open(CSV)))
ok = [r for r in rows if r['status'] == 'ok']
st = collections.Counter(r['status'] if r['status'] in ('ok', 'missing') else 'error/other' for r in rows)
fmt = collections.Counter(r['format'] for r in ok)
L = []
L.append('# Frozen-1000 static defect scan\n')
L.append('Static scan only: no simulation, no GPU, no API calls. It reads task.json, scene.py (run against a stub '
         'robosimstudio that records constructor calls), the Isaac manifest.json and, for scenes with surface '
         'deformables, scene.usda (rest-mesh creases).\n')
L.append(f'- Rows: {len(rows)}; scanned {len(ok)} ({fmt.get("rss", 0)} RSS twins, {fmt.get("eval", 0)} eval-native); '
         f'missing {st.get("missing", 0)}; errors {st.get("error/other", 0)}.')
stub_err = sum(1 for r in ok if r.get('stub_error'))
L.append(f'- scene.py stub run raised before finishing on {stub_err} of {fmt.get("rss", 0)} RSS twins. Their '
         'constructor records are partial, and regex fallbacks cover regions and cavities.')
L.append('- Eval-native scenes (task_definition.json, no RSS twin) get only the two film flags. Every other flag is '
         '`unknown` for them.\n')
L.append('## Counts per flag\n')
L.append('| flag | flagged (1) | unknown | of scanned | method |')
L.append('|---|---:|---:|---:|---|')
for f in FLAGS:
    c = collections.Counter(r[f] for r in ok)
    L.append(f'| {f} | {c.get("1", 0)} | {c.get("unknown", 0)} | {len(ok)} | {HEUR[f]} |')
sub = {
    'film_bag with >=1 bag-like sheet (bag/sleeve/pouch/mailer/packet/...)': sum(1 for r in ok if r['film_bag'] == '1' and int(r['n_baglike'] or 0) > 0),
    'folded_sheet: total folded sheets with flat rest bend': sum(int(r['n_folded_flat'] or 0) for r in ok),
    'static_mech SUSPECT (parent=/root, rel_pose near origin = the Video_ed2a/a0b9 bug)': sum(1 for r in ok if r.get('static_mech_suspect') == '1'),
    'aabb_concave where the part is named in a task check': sum(1 for r in ok if r['aabb_concave'] == '1' and r.get('aabb_task_part') == '1'),
    'twins with extra step/observer .py logic (not flagged on its own)': sum(1 for r in ok if r.get('device_py_weak')),
}
L.append('\nSub-counts:\n')
for k, v in sub.items():
    L.append(f'- {k}: {v}')
anyf = [r for r in ok if any(r[f] == '1' for f in FLAGS if f != 'film_bag')]
L.append(f'\nScenes with at least one flag other than film_bag: **{len(anyf)}**. '
         f'With any flag: {sum(1 for r in ok if any(r[f] == "1" for f in FLAGS))}.\n')
cc = collections.Counter(r['cohort'] for r in anyf)
L.append('By cohort (any non-film_bag flag / scanned): ' + ', '.join(
    f'{k} {cc[k]}/{sum(1 for r in ok if r["cohort"] == k)}' for k in sorted({r["cohort"] for r in ok})) + '\n')

L.append('## Overlaps (scenes flagged on both)\n')
L.append('| | ' + ' | '.join(f[:10] for f in FLAGS) + ' |')
L.append('|---|' + '---:|' * len(FLAGS))
for f in FLAGS:
    L.append(f'| {f} | ' + ' | '.join(str(sum(1 for r in ok if r[f] == '1' and r[g] == '1')) for g in FLAGS) + ' |')
nflag = collections.Counter(sum(r[f] == '1' for f in FLAGS if f != 'film_bag') for r in ok)
L.append('\nNumber of non-film_bag flags per scene: ' + ', '.join(f'{k}: {nflag[k]}' for k in sorted(nflag)) + '\n')
top = sorted(ok, key=lambda r: -sum(r[f] == '1' for f in FLAGS if f != 'film_bag'))[:10]
L.append('Most-flagged scenes:\n')
for r in top:
    L.append(f'- `{r["scene_id"]}`: ' + ', '.join(f for f in FLAGS if r[f] == '1'))

L.append('\n## Sanity check against the known failures from the 100-scene Isaac sample\n')
L.append('| flag | known case | scene | flagged |')
L.append('|---|---|---|---|')
hit = tot = 0
for f, keys in KNOWN.items():
    for k in keys:
        ms = [r for r in rows if k in r['scene_id']]
        v = any(r.get(f) == '1' for r in ms)
        tot += 1; hit += v
        L.append(f'| {f} | {k} | {", ".join(r["scene_id"] for r in ms)[:70]} | {"yes" if v else "NO"} |')
L.append(f'\n**Hit rate: {hit}/{tot}.** film_into is listed separately from film_bag for the three film scenes. '
         '019ff587 has four segments in the benchmark, and the known case is seg_3__t0000.\n')

L.append('## Top examples per flag\n')
for f in FLAGS:
    ex = [r for r in ok if r[f] == '1']
    if not ex:
        continue
    L.append(f'### {f} ({len(ex)})\n')
    if f == 'film_bag':
        ex.sort(key=lambda r: -int(r['n_baglike'] or 0))
    for r in ex[:6]:
        d = [p for p in r['detail'].split(' | ') if p.startswith(f + ':')]
        L.append(f'- `{r["scene_id"]}`: {d[0][len(f) + 2:][:260] if d else ""}')
    L.append('')

L.append('## Caveats\n')
L.append('''- **Exact or near-exact.** These read the exported data directly:
  - film_bag and film_into: the manifest `cloth` list and task.json names.
  - folded_sheet: the rest-mesh dihedral, plus whether `restBendAngles` is authored (same logic as filmtest/check_fold.py).
  - static_mech: a snap/join/screw whose parent is `/root` or has no body pose. The "rel_pose near origin" sub-tag guesses whether the pose was left un-composed.
  - missing_mech_names: task mechanism_state names missing from the manifest mechanisms.
- **film_bag counts every surface deformable**, including paper sheets, tissues and cloths. `n_baglike` (name match) is the narrower set of bags, sleeves, pouches, mailers and packets.
- **device_logic** combines three signals: an rss mechanism constructor not exported, a custom device-like class added to the scene, or an extra twin .py file with step/observer/mechanism_state logic. The last signal can over-flag twins that ship read-only evaluators.
- **aabb_concave** is heuristic. It flags an aabb/box/boundingCube collider when the name looks like a container, or when the OBJ mesh solidity (volume / convex-hull volume) is below 0.75. USD assets are judged by name only. Only scene.py collider= is read; scene.usda approximations were not scanned.
- **cavity_in_notes** is heuristic. It flags an object-target containment with no RegionSpec or cavity whose notes mention a cavity/region/bounds with numbers, or a target under 3 cm when its size is known from box/slab/cylinder dimensions. Height is unknown for USD/OBJ assets.
- **zero_margin_region** is heuristic.
  - It assumes asset bodies have their origin at the base and box/cylinder primitives at the centre.
  - For work-surface regions, it compares the resting origin (support top plus origin height) with z_lo.
  - For object-frame regions, it flags base-origin objects when z_lo is in [-0.5, 6] mm, because the container floor height is unknown.
  - The xy-margin part is not implemented.
- **region_overlap** is heuristic. Footprints come from scene.py (box/slab half, paper size, cylinder radius, otherwise a 1 cm point). Fixtures (slab/static) are skipped. Regions on moving frames are skipped. The check flags overlap above 10% of the smaller area at a z inside the region.
- **held_goal** is heuristic. It flags a height check with op > or >= and holds_at_start false on an object that has no containment, when final_state or notes say held, lifted, raised or in the air for that object. Height-only candidates with no such text are not flagged.
- **Partial stub runs.** On about 22% of RSS twins the stub run of scene.py stopped part-way, usually because numpy received stubbed values or a local helper had an unexpected signature. Objects defined after that point are invisible to aabb_concave, zero_margin, region_overlap and device_logic, so these counts are lower bounds there. `stub_error` in the CSV names those twins.
- **static_mech** counts every snap/join/screw on a static parent (29). Only the 5 SUSPECT ones show the known exporter bug signature: parent /root with an un-composed rel_pose near the origin. The rest have a world-like rel_pose, or a static non-root parent prim, and are lower risk.
- **Missing rows** are NEEDS FIX rows with no folder. Eval-native scenes only get the film flags.
''')
OUT.write_text('\n'.join(L))
print('\n'.join(L[:40]))
