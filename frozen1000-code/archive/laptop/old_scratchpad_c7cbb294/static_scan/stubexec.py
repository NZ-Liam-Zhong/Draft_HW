"""Execute a twin's scene.py against a STUB robosimstudio (records constructor calls; nothing is built or simulated).

    python3 -I stubexec.py <local_twin_copy_dir> <out.json>

Every rss.<ctor>(...) call and every scene.add(x) is recorded with its kwargs (numbers/strings/tuples kept,
anything computed from stubs becomes None). Writes are blocked outside the out file.
"""
import builtins, dataclasses, importlib.abc, importlib.machinery, json, math, os, sys, types

TWIN, OUT = sys.argv[1], sys.argv[2]
RECS = []
ADDS = []


class S:
    """Universal stub value."""
    def __init__(self, *a, **k): pass
    def __getattr__(self, n):
        if n.startswith('__') and n.endswith('__'):
            raise AttributeError(n)
        return S()
    def __call__(self, *a, **k): return S()
    def __getitem__(self, k): return S()
    def __setitem__(self, k, v): pass
    def __iter__(self): return iter(())
    def __len__(self): return 0
    def __bool__(self): return True
    def __float__(self): return 0.0
    def __int__(self): return 0
    def __index__(self): return 0
    def __contains__(self, x): return False
    def __hash__(self): return id(self)
    def __eq__(self, o): return self is o
    def __lt__(self, o): return False
    __le__ = __gt__ = __ge__ = __lt__
    def __enter__(self): return self
    def __exit__(self, *a): return False
    def __str__(self): return 'stub'
    def __format__(self, spec): return 'stub'
    def __array__(self, *a, **k):
        import numpy as np
        return np.zeros(3)


def _bin(self, *a): return S()
for _n in ['add', 'sub', 'mul', 'truediv', 'floordiv', 'mod', 'pow', 'matmul', 'and', 'or', 'xor', 'lshift', 'rshift']:
    setattr(S, f'__{_n}__', _bin); setattr(S, f'__r{_n}__', _bin)
S.__neg__ = S.__pos__ = S.__abs__ = lambda self: S()
S.__round__ = lambda self, *a: 0.0


def clean(v, depth=0):
    if depth > 4:
        return None
    if isinstance(v, bool) or v is None:
        return v
    if isinstance(v, (int, float)):
        return float(v) if math.isfinite(v) else None
    if isinstance(v, str):
        return v
    if hasattr(v, '__fspath__'):
        return os.fspath(v)
    if isinstance(v, (list, tuple)):
        return [clean(x, depth + 1) for x in v][:64]
    if isinstance(v, dict):
        return {str(k): clean(x, depth + 1) for k, x in list(v.items())[:64]}
    try:
        import numpy as np
        if isinstance(v, np.ndarray) and v.size <= 64:
            return [clean(x, depth + 1) for x in v.tolist()]
        if isinstance(v, np.generic):
            return clean(v.item(), depth + 1)
    except Exception:
        pass
    if isinstance(v, Rec):
        return {'__rec__': v._ctor, 'name': clean(v._kw.get('name'))}
    if dataclasses.is_dataclass(v) and not isinstance(v, type):
        try:
            return {'__dc__': type(v).__name__, **{f.name: clean(getattr(v, f.name, None), depth + 1)
                                                   for f in dataclasses.fields(v)}}
        except Exception:
            return None
    return None


class Rec(S):
    _ctor = 'rec'
    def __init__(self, *a, **k):
        object.__setattr__(self, '_args', a)
        object.__setattr__(self, '_kw', k)
        RECS.append(self)
    def __getattr__(self, n):
        if n.startswith('__') and n.endswith('__'):
            raise AttributeError(n)
        kw = object.__getattribute__(self, '_kw')
        if n in kw:
            return kw[n]
        if n == 'add':
            return _scene_add
        return S()
    def __setattr__(self, n, v):
        try:
            object.__getattribute__(self, '_kw')[n] = v
        except Exception:
            object.__setattr__(self, n, v)


def _scene_add(*items, **k):
    for x in items:
        ADDS.append(x)
    return items[0] if items else S()


_classes = {}


class RecMeta(type):
    def __getattr__(cls, n):
        if n.startswith('__') and n.endswith('__'):
            raise AttributeError(n)
        return S()


def make_ctor(name):
    if name in _classes:
        return _classes[name]
    cls = RecMeta(name, (Rec,), {'_ctor': name})
    _classes[name] = cls
    return cls


class StubModule(types.ModuleType):
    def __getattr__(self, n):
        if n.startswith('__') and n.endswith('__'):
            raise AttributeError(n)
        if n.isupper():  # constants such as MUJOCO_500HZ, LAB, GENERIC
            return S()
        return make_ctor(n)


STUB_PREFIXES = ('robosimstudio', 'newton', 'warp', 'mujoco', 'pxr', 'torch', 'omni', 'isaacsim', 'trimesh',
                 'scipy', 'cv2', 'PIL', 'open3d', 'shapely', 'skimage', 'matplotlib', 'jax')


class Finder(importlib.abc.MetaPathFinder, importlib.abc.Loader):
    def __init__(self, fallback=False):
        self.fallback = fallback
    def find_spec(self, fullname, path, target=None):
        if self.fallback or fullname.split('.')[0] in STUB_PREFIXES:
            return importlib.machinery.ModuleSpec(fullname, self, is_package=True)
        return None
    def create_module(self, spec):
        m = StubModule(spec.name)
        m.__path__ = []
        return m
    def exec_module(self, module):
        pass


sys.meta_path.insert(0, Finder())
sys.meta_path.append(Finder(fallback=True))

_orig_replace = dataclasses.replace


def tolerant_replace(obj, **ch):
    if dataclasses.is_dataclass(obj) and not isinstance(obj, type):
        try:
            return _orig_replace(obj, **ch)
        except Exception:
            pass
    if isinstance(obj, Rec):
        kw = dict(object.__getattribute__(obj, '_kw')); kw.update(ch)
        return type(obj)(*object.__getattribute__(obj, '_args'), **kw)
    return S()


dataclasses.replace = tolerant_replace

_open = builtins.open


def safe_open(file, mode='r', *a, **k):
    if any(c in mode for c in 'wax+') and os.path.abspath(str(file)) != os.path.abspath(OUT):
        import io
        return io.BytesIO() if 'b' in mode else io.StringIO()  # writes go nowhere
    return _open(file, mode, *a, **k)


builtins.open = safe_open
import io as _io
_io.open = safe_open
_osopen = os.open
def _safe_osopen(path, flags, *a, **k):
    if flags & (os.O_WRONLY | os.O_RDWR | os.O_CREAT | os.O_APPEND | os.O_TRUNC):
        raise PermissionError('stubexec: writes blocked')
    return _osopen(path, flags, *a, **k)
os.open = _safe_osopen
for _fn in ('mkdir', 'makedirs', 'remove', 'unlink', 'rename', 'replace', 'rmdir'):
    setattr(os, _fn, lambda *a, **k: None)

sys.path.insert(0, TWIN)
os.chdir(TWIN)
err = None
g = {'__name__': '__main__', '__file__': os.path.join(TWIN, 'scene.py')}
try:
    code = compile(_open(os.path.join(TWIN, 'scene.py')).read(), os.path.join(TWIN, 'scene.py'), 'exec')
    exec(code, g)
except SystemExit:
    pass
except BaseException as e:  # noqa
    err = f'{type(e).__name__}: {str(e)[:200]}'

out = {'error': err, 'recs': [], 'adds': []}
for r in RECS:
    try:
        out['recs'].append({'ctor': r._ctor, 'args': clean(list(r._args)),
                            'kw': {k: clean(v) for k, v in r._kw.items()}})
    except Exception:
        pass
for x in ADDS:
    try:
        if isinstance(x, Rec):
            continue
        d = {'cls': type(x).__name__, 'module': getattr(type(x), '__module__', '')}
        try:
            d['fields'] = {k: clean(v) for k, v in vars(x).items()}
        except Exception:
            d['fields'] = {}
        out['adds'].append(d)
    except Exception:
        pass
with _open(OUT, 'w') as f:  # the only write (local scratch)
    json.dump(out, f)
