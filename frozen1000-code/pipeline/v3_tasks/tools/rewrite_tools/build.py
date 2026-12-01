import json,os,re,sys,shutil
N='/mnt/nas/Finished_Scenes/Usable_Scenes_1278/'
R='/tmp/claude-1001/-/0b030740-fe43-4f0f-942e-9f3271f6eedf/scratchpad/rewrite/'
MARGIN=0.15
NOTE='generic (user 2026-11-28)'
STATIC_RE=re.compile(r'table|desk|floor|counter|shelf|bench|cabinet|wall|ground|room',re.I)
def things_twin(m):
    th={}
    for k,v in m['body_poses_xyz_xyzw'].items():
        p=k.split('/')
        if len(p)<4: continue
        kind,name=p[2],p[3]
        if 'arm' in name or 'yam' in name: continue
        th.setdefault((kind,name),[]).append(v[2])
    return {(k,n):min(z) for (k,n),z in th.items()}
def plan_twin(d):
    m=json.load(open(N+d+'/isaac/manifest.json'))
    th=things_twin(m)
    # drop fixture-like Robots/ roots sitting at the floor (static chassis/frames)
    items={n:z for (k,n),z in th.items() if not (k=='Robots' and z<=0.02)}
    if not items: return None,'no movable things in manifest'
    kinds={n:k for (k,n) in th}
    return items,kinds
def plan_eval(d):
    i=json.load(open(N+d+'/doab/doab_info.json'))
    objs=i.get('objects') or {}
    defs=i.get('deformable_subjects') or {}
    items={}
    for n,o in objs.items():
        if STATIC_RE.search(n): continue
        z=(o.get('world_origin') or [None]*3)[2]
        if z is None: continue
        nm=defs.get(n) or o.get('body_prim')
        if nm: items[nm]=z
    if not items: return None,'no object start poses in doab_info'
    return items,{}
def plan_native(d):
    import gzip
    ev=json.load(gzip.open(N+d+'/measured_evidence/initial.json.gz'))
    td=json.load(open(N+d+'/task_definition.json'))
    inv=(ev.get('native_inventory') or {}).get('bodies') or {}
    pose=ev.get('authored_initial_poses') or {}
    items={}
    for nm,b in (td.get('native_object_bindings') or {}).items():
        bp=b.get('body_paths') or []
        if not bp or not all((inv.get(p) or {}).get('dynamic') for p in bp): continue
        zs=[(pose.get(p) or (inv.get(p) or {}).get('authored_pose') or {}).get('pos',[0,0,None])[2] for p in bp]
        if any(z is None for z in zs): continue
        items[nm]=min(zs)
    if not items: return None,'no dynamic bound objects with start poses'
    return items,{}
def build(sid):
    d=sid if os.path.isdir(N+sid) else 'egoinfinity__'+sid
    if not os.path.isdir(N+d): return None,'scene dir not on NAS'
    try:
        if os.path.exists(N+d+'/isaac/manifest.json'): items,kinds=plan_twin(d)
        elif os.path.exists(N+d+'/doab/doab_info.json'): items,kinds=plan_eval(d)
        elif os.path.exists(N+d+'/measured_evidence/initial.json.gz'): items,kinds=plan_native(d)
        else: return None,'no manifest / doab_info / measured_evidence'
    except Exception as e: return None,'read error '+str(e)[:60]
    if items is None: return None,kinds
    # floor-level things: cables / rods / bristles are dropped from the group; anything else floor-level -> skip scene
    rodish=lambda n:kinds.get(n)=='Rods' or re.search(r'cable|wire|hose|cord|bristle|edge_body|string|rope|tie_|lace|thread',n,re.I)
    ref=sorted(z for n,z in items.items() if not rodish(n)) or sorted(items.values())
    zs=ref[len(ref)//2]
    if zs<0.35: return None,f'floor-level scene (median start z {zs:.2f}): no work surface above the floor'
    low=[n for n,z in items.items() if z<zs-0.25]
    low=[n for n in low if rodish(n)]  # cables on the floor are dropped; other lower things are lower shelves / racks: kept (T follows the lowest)
    excl=len(low)
    for n in low: del items[n]
    zmin=min(items.values())
    T=round(zmin-MARGIN,3)
    if T<0.10: return None,f'floor-level things (min start z {zmin:.2f}): surface not distinguishable from floor'
    sub={"measure":"height","args":{"frame":"world"},"op":">=","value":T}
    args={"check":sub,"statistic":"fraction"}
    names=sorted(items)
    if len(names)>80 and not excl and not any(n.startswith('/World') for n in names):
        args["match"]="*"  # large groups: every dynamic body (statics are not counted by the grader)
    else: args["items"]=names
    chk={"measure":"count","args":args,"op":">=","value":1.0,"units":"fraction","hold_s":1.0,"holds_at_start":True,
         "name":"no_object_off_surface","note":NOTE+f": fraction of scene objects whose origin is still above world z {T} m (lowest start z {zmin:.3f} minus {MARGIN} m margin) == 1.0; nothing fell off the work surface",
         "tier":"CORE"}
    return chk,None
if __name__=='__main__':
    apply=len(sys.argv)>1 and sys.argv[1]=='apply'
    stat={'added':0,'already':0}; und={}
    if apply and not os.path.exists(R+'v3_pre_offtable'): shutil.copytree(R+'v3',R+'v3_pre_offtable')
    for sid in sorted(os.listdir(R+'v3')):
        f=R+'v3/'+sid+'/task.json'
        raw=open(f).read(); t=json.loads(raw)
        if any(c.get('name')=='no_object_off_surface' for c in t['success']['checks']): stat['already']+=1; continue
        chk,why=build(sid)
        if chk is None: und[sid]=why; continue
        if apply:
            t['success']['checks'].append(chk)
            open(f,'w').write(json.dumps(t,indent=1,ensure_ascii=False))
        stat['added']+=1
    print(stat,len(und))
    json.dump(und,open('/tmp/offt/undetermined.json','w'),indent=1)
