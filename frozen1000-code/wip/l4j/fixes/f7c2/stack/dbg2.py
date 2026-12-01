import sys, os, gc
import robosimstudio
print('rss from', robosimstudio.__file__, flush=True)
os.environ.setdefault('PROBE_STEPS','1')
exec(open(os.path.expanduser('~/rss/fixes/f7c2/stack/dl/probe.py')).read())
from robosimstudio.engines.superdex.bridge import SuperdexBridge
bs=[o for o in gc.get_objects() if isinstance(o, SuperdexBridge)]
print('bridges', len(bs))
for b in bs:
    print('recipe', {k:v for k,v in b.recipe.items() if k not in ('actors',)} if isinstance(b.recipe, dict) else b.recipe)
    for a in getattr(b,'actors',[]) or []:
        print(' actor', a.get('name'), a.get('start'), a.get('count'))
print('pipeline', type(sim.pipeline), [type(x).__name__ for x in getattr(sim.pipeline,'stages',[]) or []])
