import json,glob,re,os,sys,collections
SUP=re.compile(r'table|bench|desk|counter|worktop|floor|ground|shelf|cabinet_top|surface|tabletop|mat\b|desktop',re.I)
def blk(step):
    b=re.findall(r"\('(start|goal|self):([^']*)', (\d+)\)",step); return [(w,p,int(n)) for w,p,n in b]
def bucket(o,po,P,mech):
    v=po['verdict']; st=po['step']; d=P.get('diag',{}); ext=d.get('ext_mm') or []
    h=min(ext) if ext else None
    if v=='GRASP_FAIL':
        if 'jaw_too_wide' in st: return 'TOOL','wide_object','narrow width '+re.search(r'(\d+) mm',st).group(1)+' mm > 226 mm max jaw'
        if st.startswith('attached'):
            if "'<world>'" in st: return 'SCENE?','fixed_to_world','task moves a body jointed to world: '+st[:90]
            return 'TOOL','articulated_or_tethered','object jointed to other parts (lift %s): %s'%(re.search(r'lift (\S+)',st).group(1),st[40:120])
        if st.startswith('approach_blocked'): return 'TOOL','approach_blocked',st[:80]
        B=blk(st); tot=sum(n for _,_,n in B) or 1
        sup=sum(n for w,p,n in B if SUP.search(p.split('/')[-1]) or '/Static/' in p and SUP.search(p))
        rob=sum(n for w,p,n in B if '/Robots/' in p)
        goal=sum(n for w,p,n in B if w!='start')
        if h is not None and h<=10 and sup>0: return 'TOOL','thin_flat_on_support','h=%.0f mm, ext %s, support %d%% of collisions'%(h,'x'.join('%.0f'%x for x in ext),100*sup//tot)
        if h is not None and h<=10: return 'TOOL','thin_flat_packed','h=%.0f mm, neighbours block (%s)'%(h,B[0][1].split('/')[-1] if B else '')
        if rob/tot>0.5: return 'TOOL','in_fixture_slot','enclosed by fixture %s (%d%%), ext %s'%(B[0][1].split('/')[-2] if B else '',100*rob//tot,'x'.join('%.0f'%x for x in ext))
        if goal/tot>0.5: return 'TOOL','goal_pose_collides','%d%% of rejects at goal pose'%(100*goal//tot)
        return 'TOOL','packed_neighbours','ext %s, top blockers %s'%('x'.join('%.0f'%x for x in ext),[p.split('/')[-1] for _,p,_ in B[:2]])
    if v=='CARRY_FAIL':
        if 'no_path' in st:
            np_=P.get('no_path','')
            if 'no Level 1 goal pose' in np_: return 'TOOL','no_goal_spot',np_[:100]
            return 'TOOL','no_transit_path','RRT failed, ext %s'%('x'.join('%.0f'%x for x in ext))
        if h is not None and h<=8: return 'TOOL','thin_pinch_slips','h=%.0f mm, %s'%(h,st[9:50])
        return 'UNSURE','lift_slip','ext %s, %s, grip peak %s N'%('x'.join('%.0f'%x for x in ext),st[9:50],P.get('gf'))
    if v=='GUARD_FAIL':
        if 'closed on' in st and 'm/s' in st: return 'TOOL','finger_close_speed',st[st.find('at '):st.find('while')]
        if 'palm' in st: return 'TOOL','palm_touch',st[:90]
        return 'TOOL','push_force',st[:90]
    if v=='OPERATE_FAIL':
        if 'push face blocked' in st: return 'TOOL','joint_no_pinch_hook',st[:80]
        if 'place it first' in st: return 'TOOL','operate_order',st[:80]
        return 'UNSURE','operate_other',st[:90]
    if v=='PLACE_FAIL':
        if mech: return 'TOOL','mechanism_after_place',mech[:110]
        pl=P.get('placed')
        return 'UNSURE','place_checks','%s; placed xy_err %s dz %s'%(st[:50],pl and pl.get('xy_err'),pl and pl.get('dz'))
    return 'UNSURE',v,st[:80]
out=[]
for f in sorted(glob.glob(sys.argv[1]+'/*.sum.json')):
    sid=os.path.basename(f)[:-9]; S=json.load(open(f))
    try: L=json.load(open(f.replace('.sum.','.log.')))
    except Exception: L={'messages':[]}
    P=collections.defaultdict(dict); mech=''
    for m in L.get('messages',[]):
        m=str(m)
        if not m.startswith('PLANNER '): continue
        try:p=json.loads(m[8:])
        except Exception: continue
        o=p.get('object'); s=p.get('status')
        if s=='grasp_diag': P[o]['diag']=p
        if s=='placed': P[o]['placed']=p
        if s=='no_path': P[o]['no_path']=p.get('detail','')
        if s=='mechanism_failed': mech=(p.get('prim_status','')+' '+p.get('detail',''))
    fails=[(o,po) for o,po in S.get('per_object',{}).items() if po['verdict'] not in('DOABLE','NOT_RUN')]
    if not fails: continue
    nobj=len(S['per_object']); nd=sum(1 for po in S['per_object'].values() if po['verdict']=='DOABLE')
    cs=[bucket(o,po,P[o],mech)+(o,po['verdict']) for o,po in fails]
    cnt=collections.Counter(c[1] for c in cs)
    up=[c for c in cs if c[1]!='place_checks'] or cs
    pc=collections.Counter(c[1] for c in up).most_common(1)[0][0]
    o0=[c for c in up if c[1]==pc][0]
    if any(c[1]=='place_checks' for c in cs) and up is not cs: cnt['place_checks(downstream)']=cnt.pop('place_checks')
    out.append((sid,nobj,nd,len(fails),o0[3],o0[4],o0[0],o0[1],o0[2],';'.join('%s:%d'%kv for kv in cnt.most_common())))
print('sid\tn_obj\tn_doable\tn_fail\tfirst_obj\tverdict\tclass\tcause\tevidence\tall_fail_causes')
for r in out: print('\t'.join(map(str,r)))
