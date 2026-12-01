import json,math,glob,os,sys
for mf in sorted(glob.glob('/autodl-fs/data/rss/hosts/*/results/*/isaac/manifest.json')):
    s=open(mf).read()
    if '"type": "seal"' not in s: continue
    j=json.loads(s); d=os.path.dirname(mf)
    try: ic=json.load(open(d+'/isaac_check.json'))
    except Exception: ic={}
    mech={m['name']:m for m in ic.get('mechanisms',[]) or []}
    drift={}
    for v,p in ic.get('seal_strip_drift',[]) or []:
        n=p.split('/')[3]; drift[n]=max(drift.get(n,0),v)
    print('==',mf.split('/')[5],mf.split('/')[7][13:25],'ok=',ic.get('ok'),'mech_ok=',ic.get('mechanisms_ok'))
    for m in j['mechanisms']:
        if m['type']!='seal': continue
        pts=m['params'].get('points',[])
        g=[round(math.dist(p['rel_pose']['p'],[0,0,0])*1000,1) for p in pts]
        ang=[round(2*math.acos(min(1,abs(p['rel_pose']['q'][3])))*57.3,1) for p in pts]
        im=mech.get(m['name'],{})
        print('  %-14s %-6s gaps=%s ang=%s nodes=%s hold=%s strip=%s drift=%s ok=%s rm=%s rr=%s %s'%(m['name'],m['initial_state'],g,ang,[p.get('nodes') for p in pts],m['params'].get('hold_n_per_m'),m['params'].get('strip'),round(drift.get(m['name'],0)*1000,1),im.get('ok'),im.get('rest_relative_motion_m'),im.get('rest_relative_rotation_rad'),m['params'].get('bag')))
