import json
R={}
cur=None
for l in open('res/all.txt'):
    if l.startswith('@@'): cur=l.split()[1]; continue
    try: r=json.loads(l)
    except: continue
    if 'sid' in r: r['job']=cur; R.setdefault(r['sid'],[]).append(r)
def best(rows):
    ok=[r for r in rows if not r.get('host_avoided')]
    return ok[-1] if ok else rows[-1]
B={s:best(v) for s,v in R.items()}
json.dump(B,open('res/best.json','w'))
