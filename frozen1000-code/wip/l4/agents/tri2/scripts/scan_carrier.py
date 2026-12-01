import json,glob,os,sys
out=[]
for p in sorted(glob.glob(os.path.expanduser('~/rss/agents/tri2/work/l1all/*.json'))):
    try: r=json.load(open(p))
    except Exception: continue
    mv=r.get('bodies_moved_over_20mm_after_settle') or []
    car=[b for b in mv if b.startswith('/root/Mechanisms/') and b.endswith('/carrier')]
    if car:
        rest=[b for b in mv if b not in car]
        out.append((os.path.basename(p)[:-5], len(car), len(rest), r.get('checks_pass'), r.get('stable'), r.get('pass')))
n=len(glob.glob(os.path.expanduser('~/rss/agents/tri2/work/l1all/*.json')))
print('scanned',n,'with carrier motion',len(out))
for o in out: print(*o, 'FLIPS' if (o[2]==0 and o[3] is True) else '')
