import json,os,re,math,sys,collections
N='/mnt/nas/Finished_Scenes/Usable_Scenes_1278/'
V3='/home/test/rewrite/v3/'
EXCL=re.compile(r'line|tape|mark|stripe|carton|decal|mat\b|rug',re.I)
FLOORY=re.compile(r'floor|ground',re.I)
FRAME=re.compile(r'frame is the floor|floor frame|floor-based|floor/work|floor-work|z=0 is the floor|floor at z=?0',re.I)
def floor_z(sid):
    p=N+sid+'/twin/scene.py'
    if not os.path.exists(p): return None,'no scene.py'
    t=open(p).read()
    consts={}
    for m in re.finditer(r'^([A-Za-z_]\w*)\s*=\s*([-0-9.+*/() \w]+?)\s*(?:#.*)?$',t,re.M):
        try: consts[m.group(1)]=eval(m.group(2),{'__builtins__':{},'math':math},dict(consts))
        except Exception: pass
    best=None
    for m in re.finditer(r"rss\.(?:slab|box)\((.*?)\)\s*\)?\s*$|rss\.(?:slab|box)\(.*",t,re.M):
        line=m.group(0)
        n=re.search(r"name=['\"]([^'\"]+)['\"]",line)
        if not n or not FLOORY.search(n.group(1)) or EXCL.search(n.group(1)): continue
        h=re.search(r"half=\(([^)]*)\)",line); a=re.search(r"at=\(([^)]*)\)",line)
        if not h or not a: continue
        try:
            hh=[eval(x,{'__builtins__':{},'math':math},dict(consts)) for x in h.group(1).split(',')]
            aa=[eval(x,{'__builtins__':{},'math':math},dict(consts)) for x in a.group(1).split(',')]
        except Exception: continue
        if len(hh)<3 or len(aa)<3: continue
        area=hh[0]*hh[1]
        if best is None or area>best[0]: best=(area,aa[2]+hh[2],n.group(1))
    if not best:
        for m in re.finditer(r"\w+\(\s*['\"]([^'\"]+)['\"]\s*,\s*\(([^()]*)\)\s*,\s*\(([^()]*)\)",t):
            nm=m.group(1)
            if not FLOORY.search(nm) or EXCL.search(nm): continue
            try:
                aa=[eval(x,{'__builtins__':{},'math':math},dict(consts)) for x in m.group(2).split(',')]
                hh=[eval(x,{'__builtins__':{},'math':math},dict(consts)) for x in m.group(3).split(',')]
            except Exception: continue
            if len(hh)<3 or len(aa)<3: continue
            if best is None or hh[0]*hh[1]>best[0]: best=(hh[0]*hh[1],aa[2]+hh[2],nm)
    if best: return best[1],'prim:'+best[2]
    if FRAME.search(t[:1500]): return 0.0,'frame-doc'
    cm=re.search(r"cell\s*=\s*['\"](\w+)['\"]",t)
    if cm: return 0.0,'cell-preset:'+cm.group(1)
    return None,'no floor prim'
def starts(sid):
    p=N+sid+'/isaac/manifest.json'
    if not os.path.exists(p): return {}
    return json.load(open(p))['body_poses_xyz_xyzw']
def start_z(b,name):
    zs=[v[2] for k,v in b.items() if k.rsplit('/',1)[-1]==name]
    if not zs: zs=[v[2] for k,v in b.items() if name in k.split('/')]
    return min(zs) if zs else None
def refs(o,acc):
    if isinstance(o,dict):
        for k,v in o.items():
            if k in('a','b','target','container','surface') and isinstance(v,str): acc.add(('r',v,k))
            elif k=='items' and isinstance(v,list): [acc.add(('r',x,k)) for x in v if isinstance(x,str)]
            else: refs(v,acc)
    elif isinstance(o,list):
        for v in o: refs(v,acc)
def star_check(t,fz,b):
    why=[]
    for k,v in b.items():
        if re.search(r'/Robots/(yam|.*arm)|yam_bimanual',k): continue
        if v[2]-fz<0.15: why.append(f'{k} z={v[2]-fz:.2f}')
    for c in t['success']['checks']:
        if c.get('tier')=='CORE' and c.get('measure')=='height' and c.get('op') in('<','<=') and c.get('value',9)<fz+0.3: why.append('CORE low goal')
    return why
def analyze(sid,t,fz,b):
    chk=[c for c in t['success']['checks'] if c.get('name')=='no_object_off_surface'][0]
    if 'items' not in chk['args']:
        return chk,None,star_check(t,fz,b)
    items=chk['args']['items']
    sz={n:start_z(b,n) for n in items}
    excl={}
    for n,z in sz.items():
        if z is None: excl[n]='no start pose'
        elif z-fz<0.15: excl[n]=f'starts near floor z={z-fz:.2f}'
    # CORE goal references
    core=[c for c in t['success']['checks'] if c.get('tier')=='CORE' and c.get('name')!='no_object_off_surface']
    changed=True
    while changed:
        changed=False
        for c in core:
            m=c['measure']; a=c.get('args',{})
            if not isinstance(a.get('a'),str) or not isinstance(a.get('b',''),str): continue
            if m=='height' and a.get('a') in items and c.get('op') in('<','<=','==') and c.get('value') is not None and c['value']<fz+0.3 and a['a'] not in excl:
                excl[a['a']]='CORE height low goal'; changed=True
            if m in('on','containment','encircles') and a.get('b') in excl and a.get('a') in items and a['a'] not in excl:
                excl[a['a']]=f"CORE {m} {a['b']} (floor-resting)"; changed=True
            if m=='on' and a.get('b') in('floor','ground') and a.get('a') in items and a['a'] not in excl:
                excl[a['a']]='CORE on floor'; changed=True
    for c in t['success']['checks']:
        if c.get('name')=='no_object_off_surface': continue
        a=c.get('args',{}); inner=a.get('check') if c.get('measure')=='count' and isinstance(a.get('check'),dict) else None
        hc=inner if inner else (c if c.get('measure')=='height' else None)
        if not hc or hc.get('measure')!='height' or hc.get('op') not in('<','<=') or not isinstance(hc.get('value'),(int,float)): continue
        tg=a.get('items') if inner else [a.get('a')]
        for n in (tg or []):
            if isinstance(n,str) and n in items and n not in excl and sz.get(n) is not None and hc['value']<sz[n]-0.02:
                excl[n]=f"task check requires lowering below start (height {hc['op']} {hc['value']})"
    gp=N+sid+'/level1/doability/goal.json'
    if os.path.exists(gp):
        try: poses=json.load(open(gp)).get('poses',{})
        except Exception: poses={}
        for n in items:
            if n in poses and n not in excl and poses[n][2]<=fz+0.03+0.01: excl[n]='released goal pose is on the floor'
    keep=[n for n in items if n not in excl]
    return chk,keep,excl
def main(apply):
    rep=[];skipped=[];changed=[];allexcl=0;empty=[]
    for sid in sorted(os.listdir(V3)):
        f=V3+sid+'/task.json'; t=json.load(open(f))
        ch=[c for c in t['success']['checks'] if c.get('name')=='no_object_off_surface']
        if not ch: continue
        fz,src=floor_z(sid)
        if fz is None: skipped.append((sid,src)); continue
        b=starts(sid)
        chk,keep,excl=analyze(sid,t,fz,b)
        if keep is None:
            if excl: skipped.append((sid,'match=* with floor-level objects: '+'; '.join(excl[:2]))); continue
            keep=['*']; excl={}
        thr=round(fz+0.03,3)
        if not keep:
            empty.append(sid)
            new=None
        else: new=dict(chk); new['args']=dict(chk['args']); 
        rep.append((sid,fz,src,len(chk['args'].get('items',['*'])),len(keep),excl))
        if apply:
            checks=t['success']['checks']
            if not keep: checks[:]=[c for c in checks if c is not ch[0]]
            else:
                new['args']['check']={"measure":"height","args":{"frame":"world"},"op":">=","value":thr}
                if keep==['*']: new['args']['match']='*'
                else: new['args']['items']=keep
                new['note']=(f"generic (user 2026-11-28, v2): fraction of scene objects whose origin is still above the floor (world z {thr} m = floor z {round(fz,3)} + 0.03) == 1.0; nothing ended up on the floor. Excludes objects that start on/near the floor or that a CORE check places on/near the floor or in a floor-resting container.")
                new['name']='no_object_off_surface'
                i=checks.index(ch[0]); checks[i]=new
            json.dump(t,open(f,'w'),indent=1,ensure_ascii=False)
        changed.append(sid)
    return rep,skipped,changed,empty
ORIGCOMPACT={};ORIGINDENT={}

if __name__=="__main__":
    apply=len(sys.argv)>1 and sys.argv[1]=='apply'
    rep,sk,ch,em=main(apply)
    print('with check',len(rep)+len(sk),'skipped',len(sk),'processed',len(rep),'emptied',len(em))
    for r in rep:
        if r[0] in sys.argv[2:] or any(k in r[0] for k in sys.argv[2:]): print(r)
    json.dump({'skipped':sk,'changed':ch,'emptied':em,'rep':[[r[0],r[1],r[2],r[3],r[4],r[5]] for r in rep]},open('/tmp/offtable2_rep.json','w'))
    print(collections.Counter(s for _,s in sk))
