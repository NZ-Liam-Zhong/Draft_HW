"""Print, as JSON, the frozen1000_L1_STATUS rows (and fix-queue fields) that recon/build.py computes for the given
frozen IDs, without writing anything. Used by feeder3 so its direct row updates equal what a rebuild produces.
    python3 status_rows.py ID [ID ...]"""
import json, os, sys
BUILD = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'recon', 'build.py')
BUILD = os.path.abspath(BUILD)
want = set(sys.argv[1:])
g = {'__name__': 'l1x_status_rows', '__file__': BUILD}
sys.argv = [BUILD]
exec(compile(open(BUILD).read(), BUILD, 'exec'), g)
out = []
for r in g['rows']:
    if r['id'] not in want:
        continue
    q = r['l1_verdict'] == 'NOT_VALID' and r['owner_now'] == 'unassigned' and not r['next_action'].startswith('DEFERRED')
    d = {k: v for k, v in r.items() if not k.startswith('_')}
    d['_queue'] = q
    if q:
        d['_family'] = r['_fam']
        d['_qdet'] = (('[STALE: scene changed after L1, re-run first] ' if r['_scene_stale'] else
                       ('[STALE: evaluator re-score pending] ' if r['stale'] == 'y' else '')) + r['failure_detail'])[:240]
        d['_effort'] = g['effort'](r)
    out.append(d)
print(json.dumps(out))
