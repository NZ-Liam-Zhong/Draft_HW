import json,sys,os,re,glob
J=sys.argv[1]
rows=[]
for f in sorted(glob.glob(J+'/*.sum.json')):
    sid=os.path.basename(f)[:-9]
    S=json.load(open(f))
    try: L=json.load(open(J+'/'+sid+'.log.json'))
    except Exception: L={'messages':[]}
    diag={}; extl={}
    for m in L.get('messages',[]):
        m=str(m)
        if m.startswith('PLANNER '):
            try: p=json.loads(m[8:])
            except Exception: continue
            if p.get('status')=='grasp_diag': diag[p['object']]=p
        mm=re.match(r'planner: (\S+): \d+ collision points, body extent \[([^\]]*)\] colliders (.*)',m)
        if mm: extl[mm.group(1)]=( [float(x) for x in mm.group(2).split(',')], mm.group(3))
    for o,po in S.get('per_object',{}).items():
        if po['verdict']=='DOABLE': continue
        d=diag.get(o,{}); e=extl.get(o,([None]*3,''))
        ext=d.get('ext_mm') or [x*1000 if x else None for x in e[0]]
        blk=re.findall(r"\('start:([^']*)', (\d+)\)",po['step'])
        rows.append([sid[-40:],o,po.get('kind'),po['verdict'],po['step'][:160].replace('\t',' '),
          ' '.join('%.0f'%x for x in ext if x is not None),d.get('gap_mm',''),json.dumps(d.get('rej',''))[:120],json.dumps(d.get('cand_kinds',''))[:60],e[1][:40],
          ';'.join('%s:%s'%(b.split('/')[-1],n) for b,n in blk[:4])])
for r in rows: print('\t'.join(map(str,r)))
