import hashlib, json, os, sys
root = os.path.expanduser('~/rss/fixes')
def tree(d):
    out = {}
    if not os.path.isdir(d): return None
    for dp, dn, fn in os.walk(d):
        dn[:] = [x for x in dn if x != '__pycache__']
        for f in fn:
            if f.endswith('.pyc'): continue
            p = os.path.join(dp, f); r = os.path.relpath(p, d)
            h = hashlib.sha256()
            with open(p, 'rb') as fh:
                for b in iter(lambda: fh.read(1 << 20), b''): h.update(b)
            out[r] = [h.hexdigest(), os.path.getsize(p)]
    return out
res = {}
for sid in sys.stdin.read().split():
    d = os.path.join(root, sid)
    res[sid] = {'shipped': tree(os.path.join(d, 'shipped')), 'staged': tree(os.path.join(d, 'staged'))}
    d2 = os.path.join(os.path.expanduser('~/rss/fixes2'), sid)
    if os.path.isdir(d2): res[sid]['fixes2'] = {'shipped': tree(os.path.join(d2, 'shipped')), 'staged': tree(os.path.join(d2, 'staged'))}
json.dump(res, sys.stdout)
