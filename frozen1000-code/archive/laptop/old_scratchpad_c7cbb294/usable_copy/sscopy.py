"""Server-side copy of the usable scenes on the NAS (SMB copychunk via copy_file_range): data stays on the NAS.
Usage: python3 sscopy.py pairs_clean.txt  (lines: <source rel path>\t<dest scene id>). Skips files already copied with the same size.
Excludes *.pre_* and _* entries at any level (backups, quarantines)."""
import os, sys, fnmatch
from concurrent.futures import ThreadPoolExecutor
F = '/mnt/nas/Finished_Scenes'; D = F + '/Usable_Scenes_1278'
def skip(n): return fnmatch.fnmatch(n, '*.pre_*') or n.startswith('_')
def cfile(s, d):
    n = os.path.getsize(s)
    if os.path.exists(d) and os.path.getsize(d) == n: return
    with open(s, 'rb') as fi, open(d, 'wb') as fo:
        off = 0
        while off < n:
            k = os.copy_file_range(fi.fileno(), fo.fileno(), n - off)
            if k == 0: break
            off += k
    if off != n: raise IOError(f'short copy {s}')
def scene(pair):
    src, sid = pair
    try:
        for root, dirs, files in os.walk(f'{F}/{src}'):
            dirs[:] = [x for x in dirs if not skip(x)]
            rel = os.path.relpath(root, f'{F}/{src}'); out = os.path.join(D, sid, rel)
            os.makedirs(out, exist_ok=True)
            for f in files:
                if not skip(f) and not os.path.islink(os.path.join(root, f)): cfile(os.path.join(root, f), os.path.join(out, f))
        return f'ok {sid}'
    except Exception as e:
        return f'FAIL {sid} {e!r}'[:300]
pairs = [l.rstrip('\n').split('\t') for l in open(sys.argv[1]) if l.strip()]
with ThreadPoolExecutor(8) as ex:
    for r in ex.map(scene, pairs): print(r, flush=True)
