"""nasverify.py - server-side verification of NAS writes (coordinator 2026-11-21, gbk finding).
/mnt/nas is CIFS soft,cache=strict: a normal read after a write can be served from the client page cache even when the server never
received the data (11-18 Wi-Fi drop -> 3 empty goal.json files that passed their post-write sha check).
 - sha256(p) / md5(p): for paths under /mnt/nas, read with O_DIRECT (uncached, from the server); elsewhere a normal read.
 - verify(p, expected_sha256): fsync + server-side sha; raise IOError on mismatch.
 - install(globals()): in a route script, rebind its path-based sha/md5 helpers to the server-side ones and wrap os.replace so that
   every regular file renamed onto /mnt/nas is fsynced and its server-side bytes equal the client's view before and after the rename."""
import hashlib, mmap, os
NAS = '/mnt/nas/'
def _direct_iter(p, bs=4 << 20):
    fd = os.open(p, os.O_RDONLY | os.O_DIRECT); buf = mmap.mmap(-1, bs)
    try:
        while True:
            n = os.readv(fd, [buf])
            if n <= 0: break
            yield buf[:n]
    finally:
        os.close(fd); buf.close()
def _hash(p, algo):
    h = hashlib.new(algo)
    if os.path.abspath(p).startswith(NAS):
        for b in _direct_iter(p): h.update(b)
    else:
        with open(p, 'rb') as f:
            for b in iter(lambda: f.read(1 << 20), b''): h.update(b)
    return h.hexdigest()
def sha256(p): return _hash(p, 'sha256')
def md5(p): return _hash(p, 'md5')
def cached_sha256(p):
    h = hashlib.sha256()
    with open(p, 'rb') as f:
        for b in iter(lambda: f.read(1 << 20), b''): h.update(b)
    return h.hexdigest()
def fsync(p):
    fd = os.open(p, os.O_RDONLY)
    try: os.fsync(fd)
    finally: os.close(fd)
def verify(p, expected_sha256=None):
    fsync(p); s = sha256(p)
    want = expected_sha256 or cached_sha256(p)
    if s != want: raise IOError(f'NAS server-side verify FAILED for {p}: server {s[:12]} != expected {want[:12]}')
    return s
_real_replace = os.replace
def _replace(src, dst, *a, **k):
    if isinstance(src, str) and isinstance(dst, str) and os.path.isfile(src) and os.path.abspath(dst).startswith(NAS):
        want = cached_sha256(src); verify(src, want); _real_replace(src, dst, *a, **k); verify(dst, want); return None
    return _real_replace(src, dst, *a, **k)
def install(g):
    for name, fn in (('sha', sha256), ('md5', md5)):
        old = g.get(name)
        if callable(old):
            try: is_path = old.__code__.co_varnames[:1] in (('p',), ('path',), ('x',), ('f',))
            except Exception: is_path = False
            if is_path: g[name] = fn
    os.replace = _replace
