#!/usr/bin/env python3
"""Build open_list: candidates minus owned. usage: openlist.py <candidates.txt|-> out.tsv
candidates: one sid per line (frozen-1000 minus usable); if '-', use stale queue rows not resolved."""
import csv,re,sys,hashlib
SRC=('egoinfinity','caryx','openaoe','reka','holoassist','eval_1','eval_2','eval_3')
def core(s):
    s=s.strip().rstrip('/').split('/')[-1]
    s=re.sub(r'\.(tri\d|lock|md)$','',s)
    s=re.sub(r'__(tri\d+|f7[a-z0-9]*|fg\d+|fixer\w+)$','',s)
    p=s.split('__',1)
    if p[0] in SRC and len(p)>1: s=p[1]
    return s
q={core(r['id']):r for r in csv.DictReader(open('frozen1000_fix_queue.csv'))}
own={}
def add(c,o):
    own.setdefault(c,set()).add(o)
for l in open('staged.txt'):
    n=l.strip().rstrip('/').split('/')[-1]; m=re.search(r'__((tri|f7|fg)\w*)$',n)
    add(core(re.sub(r'__((tri|f7|fg)\w*)$','',n)),'staged'+(':'+m.group(1) if m else ''))
for l in open('tclaims.txt'):
    n=l.strip().split('/')[-1]; a=n.rsplit('.',1); add(core(a[0]),'claim:'+a[1])
FIX={'claims_f7c','claims_l1g','claims_crease','claims_screw','claims_selfcoll','claims_volbind','claims_kit','claims_livefull'}
for l in open('fclaims.txt'):
    d,p=l.split(); 
    if d in FIX: add(core(p),'film:'+d[7:])
pool=open('pool.txt').read()
LIVE={'898c69ae':'f7e','GX011574':'f7e','GX011519':'f7d','GX011526':'f7c','b1c4600e':'tri1','1ddaa':'tri1','ea83fcee':'user','45889e3c':'user','GX011139':'user','8e0ce819':'user','GX011151':'user'}
def live(c):
    return [v for k,v in LIVE.items() if c.startswith(k)]
cands=[]
if sys.argv[1]=='-':
    cands=[k for k,r in q.items() if not r['claimed_by'].startswith('resolved')]
else:
    cands=[core(l) for l in open(sys.argv[1]) if l.strip()]
w=open(sys.argv[2],'w'); w.write('sid\tclass_hint\towner\tparity\n'); n=[0,0,0]
for c in cands:
    r=q.get(c,{}); o=set(own.get(c,()))
    o.update('live:'+v for v in live(c))
    if len(c)>=8 and c[:8] in pool and not c.startswith('raw_'): o.add('pool')
    elif c.startswith('raw_') and c[4:12] in pool: o.add('pool?')
    par='even:tri3' if int(hashlib.md5(c.encode()).hexdigest(),16)%2==0 else 'odd:tri2'
    w.write(f"{c}\t{r.get('failure_class','')}\t{','.join(sorted(o))}\t{par if not o else ''}\n")
    n[0]+=1; n[1]+=bool(o); n[2]+=(not o and par.startswith('even'))
print('cands',n[0],'owned',n[1],'unowned_even',n[2])
