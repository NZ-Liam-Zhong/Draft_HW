#!/usr/bin/env python3
"""Set measured seal break_force [N per point] in the 5 sealed-bag twins (seal_prep/src/<sid>/twin/scene.py).
Usage: seal_apply.py values.tsv [--write]
values.tsv: sid_prefix<TAB>break_force_N_per_point  (one value per scene; every rss.seal(...) in that scene.py gets it)
Without --write: prints the diff only. With --write: keeps scene.py.pre_seal backup.
NOTE: rss.seal break_force is the pull [N] at which ONE of `points` points peels. Convert f7c's measurement
(e.g. peel N per mm of mouth width) to per-point = peel_N_per_m * mouth_width_m / points before filling the TSV."""
import re, sys, glob, difflib, shutil, os
R=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))+'/src'
vals=dict(l.split('\t')[:2] for l in open(sys.argv[1]).read().split('\n') if l.strip() and not l.startswith('#'))
for pre,v in vals.items():
    v=float(v); assert 0<v<200, v
    fs=glob.glob(f'{R}/*{pre}*/twin/scene.py'); assert len(fs)==1, (pre,fs)
    f=fs[0]; old=open(f).read()
    new,n=re.subn(r'(rss\.seal\((?:[^()]|\([^()]*\))*?break_force\s*=\s*)[0-9.]+', lambda m:m.group(1)+repr(v), old)
    assert n>=1, f'no break_force in {f}'
    print(f'## {pre}: {n} seal call(s) -> break_force={v}')
    sys.stdout.writelines(difflib.unified_diff(old.splitlines(1),new.splitlines(1),f,f+' (new)'))
    if '--write' in sys.argv:
        if not os.path.exists(f+'.pre_seal'): shutil.copy2(f,f+'.pre_seal')
        open(f,'w').write(new)
