#!/usr/bin/env python3
"""assemble.py <staged_dirname> <sid> : build /tmp/tri1/runs/<sid>/{fx,twin,bundle} from the bucket; print the L1 command."""
import sys, os, json, subprocess, hashlib, glob
B = 'gs://rss-frozen1000-sync'
d, sid = sys.argv[1], sys.argv[2]
R = f'/tmp/tri1/runs/{sid}'; os.makedirs(R, exist_ok=True)
L = open('/tmp/tri1/bucket_ls.txt').read().split('\n')
def sh(c):
    import re
    m = re.findall(r' (/tmp/tri1/\S+)$', c)
    if m and 'rsync' in c: os.makedirs(m[0], exist_ok=True)
    subprocess.run(c, shell=True, check=False)
def md5(p): return hashlib.md5(open(p, 'rb').read()).hexdigest() if os.path.exists(p) else None
def has(prefix): return any(l.startswith(prefix) for l in L)
fx = f'{R}/fx'
if not os.path.isdir(fx):
    sh(f"gsutil -m -q rsync -r -x '^(shipped|results|_superseded.*)/.*' {B}/fixes_staged/{d} {fx}")
V = json.load(open(f'{fx}/VERIFY.json')) if os.path.exists(f'{fx}/VERIFY.json') else {}
out = {'sid': sid, 'staged': d}
if os.path.exists(f'{fx}/staged/doab/task_rss.json'):
    out.update(mode='pkg', bundle=f'{fx}/staged', task=f'{fx}/staged/doab/task_rss.json', info=f'{fx}/staged/doab/doab_info.json')
else:
    tw = f'{R}/twin'
    if not os.path.isdir(tw):
        src = None
        for p in (f'film_reexport/src/{sid}/twin', f'to_gcp/doability/{sid}/twin'):
            if has(f'{B}/{p}/'): src = p; break
        if src: sh(f"gsutil -m -q rsync -r -x '^run/.*' {B}/{src} {tw}")
        out['twin_src'] = src
        if os.path.isdir(f'{fx}/staged_twin'): sh(f'cp -r {fx}/staged_twin/. {tw}/')
    bd = f'{R}/bundle'
    if os.path.isdir(f'{fx}/staged_isaac'): bd = f'{fx}/staged_isaac'
    elif not os.path.isdir(bd):
        for p in (f'film_reexport/out/{sid}/isaac', f'film_reexport/src/{sid}/isaac', f'to_gcp/doability/{sid}/isaac'):
            if has(f'{B}/{p}/'): sh(f'gsutil -m -q rsync -r {B}/{p} {bd}'); out['bundle_src'] = p; break
    out.update(mode='twin', bundle=bd, twin=tw)
g = V.get('goal') if V.get('goal') and os.path.exists(f"{fx}/{V.get('goal')}") else 'goal_used.json'
out['goal'] = f'{fx}/{g}' if os.path.exists(f'{fx}/{g}') else None
out['usda_md5'] = md5(out['bundle'] + '/scene.usda'); out['verify_usda_md5'] = V.get('scene_usda_md5')
json.dump(out, open(f'{R}/assembled.json', 'w'), indent=1)
print(json.dumps(out))
