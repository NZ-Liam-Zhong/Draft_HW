# dbg.py TWIN : print shell params as given to SuperDex, then card z for a few steps
import sys, os
import robosimstudio, robosimstudio.engines.superdex.bridge as B
print('rss from', robosimstudio.__file__, flush=True)
orig = B.__dict__.get('_contact_params')
import inspect
cls = [c for c in vars(B).values() if inspect.isclass(c) and hasattr(c, 'build_shell')][0]
ob = cls.build_shell
def bs(self, record, defaults=None):
    from robosimstudio.engines.superdex.bridge import actor_geometry
    g = actor_geometry(self.model, {**record, "kind": "shell"})
    print('SHELL', record.get('name'), 'count', g.count, 'tris', len(g.tris), {k: v for k, v in g.params.items() if k not in ('welds',)}, flush=True)
    return ob(self, record, defaults) if defaults is not None else ob(self, record)
cls.build_shell = bs
sys.argv = [sys.argv[0]] + sys.argv[1:]
exec(open(os.path.expanduser('~/rss/fixes/f7c2/stack/dl/probe.py')).read())
