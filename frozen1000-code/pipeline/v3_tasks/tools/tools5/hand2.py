from lib5 import *
import json
rows=[]
def run(sid,fn):
    k,d=load(sid); orig=d.get('success',{}).get('checks',[]) if k!='native' else []
    rows.append(fn(sid,k,d,orig))
A=lambda c:c['args']['a']
def s15510(sid,k,d,o):
    cs=F(o,'containment')
    cyl=[cs[0],cs[1]]; rect=cs[2:6]
    core=[CNT([A(c) for c in cyl],'stack on base /World/asset_0008',2,basis='stacked chain',interim=cyl),CNT([A(c) for c in rect],'stack beside the cylinders (table region /World/asset_0009)',4,basis='stacked chain',interim=rect)]
    return emit(sid,k,d,o,core,nm=['wipe'],notes='wipe not modelled; two stacks counted (stacking height checks duplicate -> DETAIL); cylinder/rect grouping inferred from check order (0001,0002 on base; 0003-0006 on table) - verify',attn='grouping of 6 devices inferred from check order; verify')
run('eval_2__15510f072a47473988de82a990ecdfe2',s15510)
def s20747(sid,k,d,o):
    cs=F(o,'containment'); return emit(sid,k,d,o,[CNT([A(c) for c in cs],'basket /World/asset_0001',8,interim=cs)],notes='8 boxes counted into basket (all 8 named)')
run('eval_2__20747e7463e2441aa249ae5845497259',s20747)
def sgx78(sid,k,d,o):
    cs=F(o,'containment'); return emit(sid,k,d,o,[CNT([A(c) for c in cs],'any ring holder on rack /World/asset_0001',7,interim=cs)],notes='7 containers counted into ring holders (any ring); upright 0.98 per item is DETAIL (not named)')
run('eval_2__GX011078_21016b50',sgx78)
def s662(sid,k,d,o):
    cs=F(o,'containment'); return emit(sid,k,d,o,[cs[0]],notes='camera inside bowl = region check kept; NOTE region xy +-0.035 is narrow vs a camera - consider widening to bowl cavity; bowl on table/height/upright 0.996 are DETAIL')
run('eval_3__662fb48387a44766bf42ca7018cf382c',s662)
def sgx70(sid,k,d,o):
    cs=F(o,'containment'); parts=cs[:12]; box=cs[12]
    return emit(sid,k,d,o,[CNT([A(c) for c in parts],'box /World/asset_0012',12,interim=parts),box],notes='12 parts counted into destination box; box on concrete floor region kept as the named "adjust box on floor" outcome; in-hand inspection PROCESS (no check)',attn='"adjust the destination box" is vague; box-on-floor region used')
run('eval_3__GX011070_e78fc0e1',sgx70)
def sgx74(sid,k,d,o):
    cs=F(o,'containment'); 
    core=[CNT([A(c) for c in cs],'bowl feeder /World/asset_0006',9,interim=cs,note='pour: >=90% of 10 pins'),
          N(nm_('on'),'==',True,a='/World/asset_0079/authored/base_link',b='NEEDS_NAME:box_stack (unbound in released package)',min_footprint_overlap=0.5)]
    return emit(sid,k,d,o,core,missing='return box onto stack: target box_stack has no bound prim (NEEDS_NAME)',notes='pins >=90% in feeder; wooden box (asset_0079) back on stack needs the stack target',attn='NEEDS_NAME:box_stack; box-empty clause not measurable without count of pins in box')
run('eval_3__GX011574_5ebbae78be99',sgx74)
def s1e6(sid,k,d,o):
    cs=F(o,'containment')
    return emit(sid,k,d,o,[cs[0]],notes='instruction ambiguous: camera is picked up (no destination named) and the bowl position adjusted; only bowl-stays-on-tabletop gates; camera-off-table / not-in-bowl checks -> DETAIL',attn='AMBIGUOUS instruction (pick up camera, adjust bowl); camera end state unspecified',missing='camera pick-up end state unspecified')
run('eval_4__1e6e342c37f84ad78dd43d06a4c76fa0',s1e6)
def s59(sid,k,d,o):
    cs=F(o,'containment',a='cloth_mesh')
    return emit(sid,k,d,o,cs,nm=['wipe/clean effect'],notes='chips-off-table checks kept as DETAIL (wipe effect not modelled); towel resting on table kept CORE (named clause); may already hold at start - verify negative control',attn='only CORE is the towel clause (near NO_CORE)')
run('eval_4__59e0c36bd6e74323b53a47de65138f4d',s59)
def s5586(sid,k,d,o):
    cs=F(o,'containment'); up=F(o,'upright')[0]
    return emit(sid,k,d,o,[cs[0],setv(up,value=0.906)],notes='bottle on plate region + upright (tilt<=25deg, loosened from 5deg); plate on table/heights DETAIL')
run('eval_4__a5586b51c2fe41ad8962f7042e333049',s5586)
def se17(sid,k,d,o):
    return emit(sid,k,d,o,[F(o,'containment')[0]],notes='camera on plate region; plate on table + heights DETAIL')
run('eval_4__e17f906fdb374a94a84498b7c8b6d92c',se17)
def s343(sid,k,d,o):
    cs=F(o,'containment'); items=[A(c) for c in cs]
    core=[CNT(items,'/World/scene_0/asset_yellow_bin_1/base_link (bin cavity, any compartment)',3,interim=cs,note='released region is a tiny pocket at bin origin (FLAG-W): respell as whole-bin cavity'),
          CNT(items,'upright',3,basis='upright>=0.906',note='"arrange them upright": tilt<=25deg')]
    return emit(sid,k,d,o,core,notes='3 parts counted in bin, 3 upright; next-to distance DETAIL (video).')
run('eval_4__raw_343c4d385157',s343)
def s830(sid,k,d,o):
    cs=F(o,'containment'); cart=[c for c in cs if 'ink_cartridge' in A(c)]; jar=F(o,'containment',a='plastic_jar')[0]; jup=F(o,'upright',a='plastic_jar')[0]
    core=[CNT([A(c) for c in cart],'plastic jar /World/scene_0/asset_plastic_jar/base_link',15,interim=cart,note='"until space filled": >=90% of 16'),jar,setv(jup,value=0.906)]
    return emit(sid,k,d,o,core,notes='cartridges counted in jar (>=15/16); jar on table + jar upright (25deg); cartridge uprights/jar height DETAIL')
run('eval_4__raw_830e9248a4ce',s830)
def sb8(sid,k,d,o):
    cs=F(o,'containment')
    return emit(sid,k,d,o,[CNT([A(c) for c in cs],'shipping box /World/scene_0/asset_shipping_box/base_link',7,interim=cs)],notes='7 fan boxes in shipping box; "aligned row along top inner wall" spacing/straightness = DETAIL (distance chain); wall-side placement not separately measurable (NEEDS_MEASURE:side_of if required)')
run('eval_4__raw_b8f1b53fb677',sb8)
def s0eb(sid,k,d,o):
    core=[CNT(['ring_%d'%i for i in range(1,8)],'own bag (bag_i)',7,basis='ring inside paired bag, any ring-bag assignment',note='one ring per bag'),
          CNT(['bag_%d'%i for i in range(1,8)],'output_bin',7)]
    r=emit(sid,k,d,[],core,nm=['seal'],notes='seal not modelled; 7 rings in 7 bags and 7 bags in left bin counted; native package, no stored checks; resolved via Restored_Frozen1000 (not in Usable_Scenes_1278)')
    return r
run('eval (removed from NAS)__0ebed0ea016d4819a9b14222c9d2e3db',s0eb)
json.dump(rows,open('hand2_rows.json','w')); print(len(rows))
