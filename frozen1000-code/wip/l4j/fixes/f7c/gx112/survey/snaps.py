# snaps.py MANIFEST_DIR : scenes with snap mechanisms on articulation links; flags tape-carrier snaps (other body = rigid side of a stick)
import json, os, sys
root = sys.argv[1]; rows = []
for sid in sorted(os.listdir(root)):
    f = os.path.join(root, sid, 'manifest.json')
    try: m = json.load(open(f))
    except Exception: continue
    arts = m.get('articulations') or []
    mechs = m.get('mechanisms') or []
    carriers = {d['bodies'][1] for d in mechs if d.get('type') == 'stick' and len(d.get('bodies', [])) == 2}
    link = lambda p: any(p.startswith(r + '/') for r in arts)
    snaps = [d for d in mechs if d.get('type') == 'snap' and any(link(b) for b in d.get('bodies', []))]
    if not snaps: continue
    tape = [d['name'] for d in snaps if any(b in carriers and not link(b) for b in d['bodies']) and any(link(b) for b in d['bodies'])]
    catch = [d['name'] for d in snaps if all(link(b) for b in d['bodies'])]
    rows.append((sid, len(snaps), len(catch), tape))
for r in rows: print(r[0], 'snaps_on_links', r[1], 'catch', r[2], 'tape', ','.join(r[3]) or '-')
print('TOTAL', len(rows), 'scenes; with tape-carrier snaps:', sum(1 for r in rows if r[3]))
