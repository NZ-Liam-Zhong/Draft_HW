import json,sys,collections
d=json.load(open('all.json'))
ks=list(d)
a,b=int(sys.argv[1]),int(sys.argv[2])
for i,s in enumerate(ks[a:b],a):
    t=d[s]['task']
    print('##',i,s.replace('egoinfinity__',''),'|',t['instruction'])
    g=collections.OrderedDict()
    for j,c in enumerate(t['success']['checks']):
        ar=dict(c.get('args',{})); aa=ar.pop('a',None)
        k=(c['measure'],json.dumps(ar,separators=(',',':'))[:70],c.get('op'),c.get('value'),'H0' if c.get('holds_at_start') else '')
        g.setdefault(k,[]).append((j,aa))
    for k,v in g.items():
        print('  ',v[0][0] if len(v)==1 else '%d-%d'%(v[0][0],v[-1][0]),k[0],','.join(str(x[1]) for x in v)[:90],k[1],k[2],k[3],k[4])
