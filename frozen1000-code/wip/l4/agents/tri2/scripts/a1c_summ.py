import json,glob,os,re
rows=[];status={}
for f in sorted(glob.glob('probe/*.txt')):
    sid=os.path.basename(f)[:-4]; t=open(f,errors='replace').read()
    pins=[json.loads(l[8:]) for l in t.splitlines() if l.startswith('A1C_PIN ')]
    if 'A1C_DONE' in t: status[sid]='ok'
    else:
        e=re.findall(r'^\w*(?:Error|Exception)\b.*$',t,re.M); status[sid]='FAIL '+(e[-1][:100] if e else 'running/timeout')
    for p in pins: p['sid']=sid; rows.append(p)
json.dump({'rows':rows,'status':status},open('probe_summary.json','w'))
for s,v in status.items():
    if v!='ok': print(s,v)
print('scenes ok',sum(v=='ok' for v in status.values()),'of',len(status),'fed pins',len(rows))
for p in rows:
    light=p['mass']<0.010; soft=p['k']<500
    if light: print(('LIGHT+SOFT ' if soft else 'light      ')+f"{p['sid'][:50]:50s} {p['mech'][:24]:24s} {p['body'][:24]:24s} m={p['mass']*1000:.2f}g k={p['k']:.4g} n={p['alive']}/{p['n']} K={p['K']:.4g}")
