import json,glob,re,collections
num=r"np\.float64\(([-\d.e]+)\)"
out=collections.Counter(); ex=collections.defaultdict(list)
for f in sorted(glob.glob('done/*')):
    d=str(json.load(open(f)).get('detail') or '')
    m=re.search(r"containment (\S+) (\S+) \((.*?)\).*?target box \[(.*?)\]\.\.\[(.*?)\]",d)
    if not m: continue
    lo=[float(x) for x in re.findall(num,m.group(4))]; hi=[float(x) for x in re.findall(num,m.group(5))]
    ps=[[float(x) for x in re.findall(num,s)] for s in re.findall(r"\('pred', \[(.*?)\]\)",d)]
    if not ps: k='nopred'
    else:
        p=ps[0]; inxy=all(lo[i]-1e-3<=p[i]<=hi[i]+1e-3 for i in (0,1))
        dz=p[2]-hi[2]
        k=('xy_in' if inxy else 'xy_out')+('/above%.0fcm'%(dz*100) if dz>0 else ('/below' if p[2]<lo[2] else '/zin'))
        k=k if 'above' not in k else k.split('/')[0]+('/above<3cm' if dz<0.03 else '/above>=3cm')
    out[k]+=1; ex[k].append(f.split('/')[-1][:40]+' '+m.group(3))
for k,v in out.most_common(): print(v,k,ex[k][:4])
