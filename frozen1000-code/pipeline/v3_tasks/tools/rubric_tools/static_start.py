import json,math,sys
from pathlib import Path
B=Path('/mnt/nas/Finished_Scenes/Usable_Scenes_1278')
scenes=['openaoe__raw_019ff582-3b33-41cf-a554-8af1e6d74009_seg_1__t0000','openaoe__raw_019ff5e9-ff56-4360-96a5-670c544f2f42_seg_1__t0000',
'eval_2__GX011519_24339eb3df01','openaoe__raw_019fd55c-05f0-4447-9d8f-6bd5c9a4c041_seg_2__t0000','openaoe__raw_019ff59e-953c-4dcc-83ee-732f60b95f2d_seg_1__t0160',
'openaoe__raw_019ff06f-5c70-4715-b42f-20f31d4dfb4a_seg_2__t0029','openaoe__raw_019ff587-6976-441c-84f0-a190ddad8ae4_seg_1__t0000','eval_2__1f6dace3620f43c8ad486ff72d380197',
'openaoe__raw_019fe71c-3f9c-401f-9d1d-a0f5d75daec6_seg_3__t0000']
for s in scenes:
    m=json.load(open(B/s/'isaac/manifest.json')); t=json.load(open(B/s/'twin/task.json'))
    bp=m['body_poses_xyz_xyzw']
    def pos(name):
        c=[k for k in bp if k.split('/')[-1]==name or f'/{name}/' in k+'/']
        c=sorted(c,key=len)
        return (bp[c[0]][:3],bp[c[0]][3:],c[0]) if c else (None,None,None)
    ms=m.get('mechanism_states_at_export')
    print('##',s[:50])
    for i,c in enumerate(t['success']['checks']):
        a=c['args'].get('a'); b=c['args'].get('b'); v=None
        if c['measure']=='distance' and isinstance(b,str):
            pa,_,ka=pos(a); pb,_,kb=pos(b)
            if pa and pb: v=round(math.dist(pa,pb),4)
            else: v=f'nopose a={ka} b={kb}'
        elif c['measure']=='height':
            pa,_,ka=pos(a); v=round(pa[2],4) if pa else 'nopose'
        elif c['measure']=='upright':
            _,q,ka=pos(a)
            if q: x,y,z,w=q; v=round(1-2*(x*x+y*y),4)
        elif c['measure']=='mechanism_state':
            v=(ms or {}).get(a) if isinstance(ms,dict) else ms
        print(f" L1.{i} {c['measure']} {a}->{b} {c['op']} {c['value']} start={v}")
