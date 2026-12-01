import json,glob,re,collections
rows=[]
for f in sorted(glob.glob('done/*')):
    r=json.load(open(f)); d=str(r.get('detail') or '')
    m=re.search(r"no free spot satisfying (\w+) (\S+) (\S+) \((.*?)\) among (\d+) candidates(.*)",d)
    dbg=re.findall(r"\('(pred|hit|mate_hit|mate_err)'",d)
    meas=m.group(1) if m else 'NOMATCH'
    rows.append((f.split('/')[-1],meas,m.group(2)+m.group(3) if m else '',collections.Counter(dbg),r.get('failure_label'),len(d)))
c=collections.Counter((x[1],tuple(sorted(x[3].items()))) for x in rows)
for k,v in c.most_common(): print(v,k)
