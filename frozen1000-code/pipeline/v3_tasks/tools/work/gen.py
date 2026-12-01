import json,re,math,os,copy
W='/tmp/claude-1001/-/0b030740-fe43-4f0f-942e-9f3271f6eedf/scratchpad/rewrite/'
D=json.load(open(W+'work/all.json'))
def R(a,b): return list(range(a,b+1))
def J(x): return json.dumps(x,sort_keys=True)
def mk(m,args,op,val,**kw):
    c={'measure':m,'args':args,'op':op,'value':val,'hold_s':1.0,'holds_at_start':False}; c.update(kw); return c
def CNT(checks,idxs,minv,rel=None,extra=None,slots=False):
    cs=[checks[i] for i in idxs]
    ar0=cs[0]['args']; m0=cs[0]['measure']
    if m0=='mechanism_state':
        args={'mechanisms':[c['args']['a'] for c in cs],'state':cs[0]['value']}
    else:
        bs={J({k:v for k,v in c['args'].items() if k!='a'}) for c in cs}
        if len(bs)==1:
            args={'items':[c['args']['a'] for c in cs],'region':{k:v for k,v in ar0.items() if k!='a'} if set(ar0)-{'a','b'} else ar0.get('b'),'rel':m0}
        else:
            args={'pairs':[[c['args']['a'],c['args'].get('b')] for c in cs],'rel':m0+(cs[0]['op']+str(cs[0]['value']))}
    if extra: args.update(extra)
    return mk('NEEDS_MEASURE:count',args,'>=',minv)
# manual specs: core idx, proc idx, cnt list [(idxs,min,extra)], add list, labels, miss, note, mod
M={
'GX011493_8c8f5c3d24e4':dict(core=[0,1,2]),
'GX011507_26a25e1d2475':dict(core=[0,2,3],lab=['wipe']),
'GX011507_331773a504db':dict(core=[0],add=[mk('containment',{'a':'watch_case_1','b':'plastic_pouch_1'},'>=',0.9)],lab=['wipe','pouch_fold']),
'GX011509_2c7910712a1d':dict(core=[0,1,2],add=[mk('upright',{'a':'metal_cup_1'},'<=',-0.9)],note='orig upright>=0.95 check had wrong sign for "inverted"; demoted'),
'GX011513_4d69ed717893':dict(core=[0,1,2],lab=['wrap']),
'GX011514_28c8f7a4a2f1':dict(cnt=[(R(0,2),3,None)],lab=['wipe']),
'GX011514_ebad87155ecd':dict(cnt=[([0,2,4],3,{'upright_min':0.9,'slots':['stack_01_cup_3','stack_02_cup_3','stack_04_cup_3']})],lab=['wipe'],note='any 3 cups upright on any stack top; slots are video-specific'),
'GX011518_1d947b13970d':dict(core=[2],cnt=[([3,4],2,None)]),
'GX011518_d9789c1899c9':dict(core=[1]),
'GX011520_9d508057fc3f':dict(cnt=[([0,3],2,{'upright_max':-0.9})],lab=['wrap','wipe']),
'GX011520_eab970b069cf':dict(cnt=[([0,2],2,{'upright_min':0.9})],lab=['wrap','wipe']),
'GX011522_5b32d4906ab5':dict(core=[0,1],add=[mk('upright',{'a':'flask_1'},'>=',0.9)],lab=['wipe','sanding','air_blow']),
'GX011523_470273d709c7':dict(core=[0,1]),
'GX011526_83140aaf8abb':dict(core=[2,3],add=[mk('distance',{'a':'adhesive_pad','b':'bottle'},'<=',0.1),mk('upright',{'a':'bottle'},'>=',0.9)],lab=['adhesion','peel'],note='pad-on-bottle distance 0.1 is a meaning tolerance (bond not modelled)'),
'GX011539_904425ed5352':dict(cnt=[(R(0,5),6,None)]),
'GX011566_faf9b88ebaad':dict(core=[0,2],proc=[1],note='jigsaw-on-bench is holds_at_start but explicitly named (return); lever change gates'),
'GX011567_857f83a8b3a9':dict(core=[0,2,4,6],cnt=[([1,3,5,7],4,None)]),
'GX011587_6676c1ea21bf':dict(cnt=[(R(0,4),5,None)],lab=['stamp'],note='press cycling has no check name (PROCESS not expressible)'),
'GX011603_c4c0e498b527':dict(core=[0],lab=['punch_effect']),
'GX014850_72af91923557':dict(core=[0],cnt=[(R(1,10),10,None)],lab=['wrap']),
'GX015697_8fe147ec2de3':dict(proc=[0],lab=['flap_fold'],nocore=True),
'GX015699_8211947d119a':dict(core=[0]),
'GX020815_e2f47be53cf4':dict(add=[mk('NEEDS_MEASURE:on',{'a':'eraser','b':'workbench'},'>=',0.5)],proc=[1],lab=['erase','marking']),
'GX020817_9579b9b8607c':dict(proc=[0],lab=['piping','wipe'],nocore=True),
'raw_198e54086200':dict(cnt=[([4,9,14],3,None),([3,8,13],3,{'rel':'encircles'}),([1,6,11],3,None)],lab=['band_tension']),
'raw_1ffd39acc0d3':dict(core=[0,1,2],note='removal proxied by height>=0.02 over desk'),
'raw_264c2e8cc7bc':dict(core=[0,1]),
'raw_2cfc8bb3043a':dict(lab=['tape_tear','flap_fold'],nocore=True),
'raw_2e8000cd4348':dict(core=[0],add=[mk('NEEDS_MEASURE:unmoved',{'items':'NEEDS_NAME:power_supply internal components'},'==',True)],miss='"without detaching any component" needs component names',attn=True),
'raw_3696cdb0f993':dict(core=[3,8,13],lab=['film_peel']),
'raw_4036c3800a98':dict(core=[3,2]),
'raw_471825a757fe':dict(cnt=[(R(0,5),6,None)],lab=['scrape']),
'raw_48e72efe8c0d':dict(core=[1]),
'raw_5ac3ff9a33f1':dict(core=[0,3,6,9],cnt=[([1,4,7,10],4,None)]),
'raw_6006659a86c0':dict(core=[12],cnt=[(R(0,11),12,None)],lab=['flap_fold']),
'raw_6dd48be2ef98':dict(core=[2,4],lab=['label_adhesion','seal']),
'raw_6fd0f90be95e':dict(core=[0,1,2,3,4],add=[mk('upright',{'a':'part_1'},'>=',0.9)],mod={3:0.9,4:0.9}),
'raw_81aae0002258':dict(core=[12,13],cnt=[(R(0,5),6,None),(R(6,10),5,None)]),
'raw_88898040dccf':dict(cnt=[([8,10],2,None),([3,7],2,{'rel':'encircles'}),([1,5],2,None)],lab=['band_tension']),
'raw_990fd64250aa':dict(core=[12],cnt=[(R(0,11),12,None)]),
'raw_a5aacca77759':dict(core=R(0,4)),
'raw_a743ea96231a':dict(core=[0,1],lab=['flap_fold']),
'raw_a8fdc5aba051':dict(core=[0,1,2]),
'raw_ac3c97c87c74':dict(core=[7],cnt=[(R(0,6),7,None)]),
'raw_b1c4600e17c0':dict(core=R(0,6),mod={6:0.9}),
'raw_bc3a366a2867':dict(core=[0,1],addthr=True,note='clip ends mid-action; remaining screws added per instruction'),
'raw_d99d2ae245c9':dict(core=[0,1,5,6,7,8]),
'raw_deab87c6f924':dict(cnt=[([0,1],2,{'upright_min':0.9,'slots':['target_slot_1','target_slot_2']})],lab=['wipe']),
'raw_df2bca5499d8':dict(core=[0,1,2],cnt=[([3,4,5],3,None)]),
'raw_e5d9d54cffa8':dict(add=[mk('containment',{'a':'bracket_01','b':'ziplock_bag'},'>=',0.9),mk('NEEDS_MEASURE:count',{'items':['fastener_01','fastener_02'],'region':'ziplock_bag','rel':'containment'},'>=',2)],lab=['zip_seal']),
'raw_ec7c401367d4':dict(core=[0,1,2]),
'raw_f04b0513754a':dict(core=[0,1,3,6],cnt=[([4,5],2,{'rel':'containment','region':'tool_case'})],note='tool-in-case proxied by distance originally; count of containment in tool_case'),
}
# ---- video families
FR=re.compile(r'^(leg_)?frame')
def vauto(sid,t,flag):
    cs=t['success']['checks']; ti={}
    for i,c in enumerate(cs):
        m=c['measure']; ar=c.get('args',{}); a=ar.get('a'); b=ar.get('b'); h0=c.get('holds_at_start')
        if m=='mechanism_state':
            if 'sequence' in ar or 'min_presses' in ar: ti[i]='P'
            elif re.search(r'(key|button|touchscreen|sleep_control|energy)',a or '') and c['value']=='released': ti[i]='P'
            elif h0: ti[i]='D'
            else: ti[i]='C'
        elif m=='joint_position': ti[i]='C' if (h0 and flag.get('close')) else 'D'
        elif m=='distance':
            if isinstance(b,str) and ((FR.match(a or '') and (b.startswith('seat') or FR.match(b))) or (a=='seat' and FR.match(b))): ti[i]='C'
            else: ti[i]='D'
        elif m=='containment': ti[i]='G'
        else: ti[i]='D'
    return ti
V={}  # per-scene overrides: dict idx->tier, flags
def v(sid,close=False,ov=None,**kw): V[sid]=dict(close=close,ov=ov or {},**kw)
for s in ['Video_00ae8e400efd','Video_045c047f50ce','Video_16889155b7e2','Video_206a839b8614','Video_23e272c66dca','Video_2850684ffccd','Video_2bcd9d92b6c9','Video_31dcbe1a97ee','Video_6c04ec793c86','Video_6ecb5d893dde','Video_8256a6813d4b','Video_8424706877e3','Video_8bc3521c5a3f','Video_96e0ff4daf70','Video_a0b9a4aead96','Video_a43307171cc1','Video_abcbb42d2a14','Video_acddec63918a']: v(s,close=True)
for s in ['Video_02f8502001d5','Video_0892'+'3159b4a5','Video_09d957aefeb4']: pass
V['Video_0892'+'3159b4a5']=dict(close=True,ov={4:'C'})
V['Video_00ae8e400efd']['ov']={}
V['Video_045c047f50ce']['ov']={2:'D'}
V['Video_23e272c66dca']['ov']={2:'C'}
V['Video_2bcd9d92b6c9']['ov']={15:'D'}
V['Video_6e83cc115e8b']=dict(close=False,ov={2:'D'})
V['Video_6ecb5d893dde']['ov']={1:'C'}
V['Video_8256a6813d4b']['ov']={6:'D'}
V['Video_a0b9a4aead96']['ov']={6:'D',7:'D'}
V['Video_acddec63918a']['ov']={6:'D'}
V['Video_32d34e799efd']=dict(close=False,ov={1:'C'})
V['Video_244f1081cd78']=dict(close=False,ov={},miss='close tray/cover not checked')
V['Video_671ef2195d99']=dict(close=False,ov={2:'C',3:'C',1:'D'})
V['Video_09d957aefeb4']=dict(close=False,ov={0:'D',3:'P'},add=[mk('containment',{'a':'spare_relay','b':'red_tool_chest'},'>=',0.95)],lab=['power_down'])
V['Video_2b1607e9a15e']=dict(close=False,ov={10:'D'})
V['Video_206a839b8614']['ov']={5:'P'}; V['Video_206a839b8614']['add']=[mk('mechanism_state',{'a':'cover_latch'},'==','snapped')]
V['Video_0f45226c0138']=dict(close=False,ov={4:'D'})
V['Video_10a092ceb61e']=dict(close=False,ov={5:'C'})
V['Video_10f7f435b7d0']=dict(close=False,ov={13:'D',14:'D',15:'D'})
V['Video_1d279fb8728f']=dict(close=False,ov={6:'C'})
V['Video_21f111ab931f']=dict(close=False,ov={8:'C',9:'C'})
V['Video_2fbea545d965']=dict(close=False,ov={i:'D' for i in range(17,30)})
V['Video_5753252c28fb']=dict(close=False,ov={})
V['Video_51e5b95167c5']=dict(close=False,ov={8:'C'})
V['Video_5af7b8b701da']=dict(close=False,ov={},cntx=[([6,7,8,9],4,'distance>')])
V['Video_61340888f4ac']=dict(close=False,ov=dict((i,'D') for i in range(5,24,2)))
V['Video_626e54576806']=dict(close=False,ov={9:'C',10:'C',11:'D',12:'D'},mod={9:0.9,10:0.9})
V['Video_6721f76629e8']=dict(close=False,ov={0:'C'})
V['Video_803b6d61aa2a']=dict(close=False,ov={5:'C'})
V['Video_8e0ce819f1da']=dict(close=False,ov={5:'C'})
V['Video_a629d7a5bd9f']=dict(close=False,ov={7:'C',8:'C'})
V['Video_1d279fb8728f']['ov']={6:'C'}
V['Video_3c3f6195b0a0']=dict(close=False,ov={})
V['Video_ba0295fc0962']=dict(close=False,ov={})
V['Video_a43307171cc1']['ov']={}
LABV={'printer':['power_state'],'power':['power_state']}
def build(sid):
    t=D[sid]['task']; cs=t['success']['checks']; out=copy.deepcopy(t)
    core=[];det=[];proc=[];lab=[];miss=[];note=''
    m=M.get(sid)
    if m:
        ti={}
        for i in m.get('core',[]): ti[i]='C'
        for i in m.get('proc',[]): proc.append(cs[i]); ti[i]='P'
        modv=m.get('mod',{})
        for i in m.get('core',[]):
            c=copy.deepcopy(cs[i]); 
            if i in modv: c['value']=modv[i]
            core.append(c)
        used=set(ti)
        for idxs,mn,ex in m.get('cnt',[]):
            ex=dict(ex or {}); 
            c=CNT(cs,idxs,mn,extra=None)
            if ex.get('rel')=='encircles':
                c['args']['rel']='encircles'; ex.pop('rel')
            if 'region' in ex:
                c['args']['region']=ex.pop('region'); c['args'].pop('pairs',None); c['args']['items']=[cs[i]['args']['a'] for i in idxs]
            if 'rel' in ex: c['args']['rel']=ex.pop('rel')
            c['args'].update(ex)
            if 'items' not in c['args'] and 'pairs' in c['args'] and ex.get('slots') is not None: pass
            core.append(c)
            for i in idxs:
                d=copy.deepcopy(cs[i]); d['interim_named']=True; det.append(d); used.add(i)
        core+= m.get('add',[])
        if m.get('addthr'):
            core+= [mk('mechanism_state',{'a':'thread_2'},'==','loose'),mk('mechanism_state',{'a':'thread_3'},'==','loose')]
        for i,c in enumerate(cs):
            if i not in used: det.append(c)
        lab=m.get('lab',[]); note=m.get('note',''); 
        if m.get('miss'): miss.append(m['miss'])
        nocore=m.get('nocore',False); attn=m.get('attn',False)
    else:
        f=V.get(sid) or dict(close=False,ov={})
        ti=vauto(sid,t,f); ti.update(f.get('ov',{}))
        modv=f.get('mod',{})
        groups={}
        for i,x in ti.items():
            if x=='G':
                k=J({kk:vv for kk,vv in cs[i]['args'].items() if kk!='a'})
                groups.setdefault(k,[]).append(i)
        for i,x in ti.items():
            c=copy.deepcopy(cs[i])
            if i in modv: c['value']=modv[i]
            if x=='C': core.append(c)
            elif x=='P': proc.append(c)
            elif x=='D': det.append(c)
        for k,ix in groups.items():
            if len(ix)==1: core.append(copy.deepcopy(cs[ix[0]]))
            else:
                N=len(ix); mn=N if N<=4 else math.ceil(0.9*N)
                core.append(CNT(cs,ix,mn))
                for i in ix:
                    d=copy.deepcopy(cs[i]); d['interim_named']=True; det.append(d)
        for idxs,mn,rel in f.get('cntx',[]):
            c=CNT(cs,idxs,mn)
            core.append(c)
        for i in [j for j in range(len(cs))]: pass
        core+=f.get('add',[])
        lab=f.get('lab',[]); 
        if any(re.search('printer|copier',t['instruction'].lower()) for _ in [0]) and any(c['measure']=='mechanism_state' and 'sequence' in c.get('args',{}) for c in cs): lab=lab+['power_state']
        if f.get('miss'): miss.append(f['miss'])
        nocore=False; attn=False; note=''
        # cntx idxs: remove from core (they were D already)
    out['success']=copy.deepcopy(t['success']); out['success']['checks']=core
    out['detail_checks']=det; out['level2_checks_v3']=proc; out['not_modelled']=lab
    out['rubric']='v3'
    if note: out['v3_notes']=note
    return out,dict(nocore=(nocore or not core),miss=miss,attn=attn,lab=lab,note=note)
os.makedirs(W+'out',exist_ok=True)
rows=[]
for sid in D:
    o,info=build(sid)
    p=W+'out/egoinfinity__'+sid; os.makedirs(p,exist_ok=True)
    json.dump(o,open(p+'/task.json','w'),indent=1)
    rows.append('\t'.join(['egoinfinity__'+sid,str(len(o['success']['checks'])),str(len(o['detail_checks'])),str(len(o['level2_checks_v3'])),','.join(info['lab']),'NO_CORE' if info['nocore'] else ';'.join(info['miss']),info['note']]))
open(W+'out/batch_03_changes.tsv','w').write('\n'.join(rows)+'\n')
print(len(rows))
