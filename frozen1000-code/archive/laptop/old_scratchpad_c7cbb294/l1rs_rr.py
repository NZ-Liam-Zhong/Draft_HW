import json, os, sys
BUILD = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'recon', 'build.py'))
g = {'__name__': 'l1rs_rr', '__file__': BUILD}; sys.argv = [BUILD]
exec(compile(open(BUILD).read(), BUILD, 'exec'), g)
print(json.dumps([dict(id=r['id'], cur=r.get('_cur'), rr=r.get('_rr'), v=r['l1_verdict'], sr=r['stale_reason'], owner=r['owner_now'], na=r['next_action'][:100]) for r in g['rows'] if r.get('_rr')]))
