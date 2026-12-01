# inbox 17:36Z (A): plan steps created ONLY by the generic no_object_off_surface count check; verdict change if excluded.
import json,glob,os,sys
from collections import Counter
def L(f):
    try: return json.load(open(f))
    except Exception: return None
def offidx(sid):
    t=L(f't/{sid}/task.json') or {}
    cs=(t.get('success') or {}).get('checks') or []
    return {i for i,c in enumerate(cs) if c.get('name')=='no_object_off_surface'}
def is_off(step,offi):
    dv=step.get('derive') or []
    sig=bool(dv) and all(x.get('measure')=='height' and (x.get('args') or {}).get('frame')=='world' and 'from_count' in x for x in dv)
    return sig or step.get('check_index') in offi, sig, step.get('check_index') in offi
def label(vs,mode):
    c=Counter(vs)
    if c['NOT_DOABLE']: return 'NOT_DOABLE'
    if mode=='v9':
        if c['NOT_RUN'] or c['NOT_RUN_SOFT']: return 'NOT_RUN'
        return 'DOABLE' if sum(c.values()) else 'NO_STEPS'
    if c['NOT_RUN']: return 'NOT_RUN'
    if c['NOT_RUN_SOFT']: return 'NOT_RUN_SOFT_ONLY'
    if c['DOABLE_PATH']: return 'DOABLE_PATH'
    return 'DOABLE_GRASP' if sum(c.values()) else 'NO_STEPS'
def norm9(v): return 'NOT_DOABLE' if v not in ('DOABLE','NOT_RUN','NOT_RUN_SOFT') else v
sids=sorted(set(os.listdir('r'))|set(os.listdir('/tmp/l2op_s1419/sel')))
T=Counter(); CH=Counter()
print('sid\tsteps\toff_only_steps\toff_sig\toff_name\tv9_label\tv9_label_excl\tfinal_label\tfinal_label_excl\toff_objs_ND\toff_objs')
for sid in sids:
    v9=L(f'r/{sid}/fgrip/fgrip_summary.json')
    c2=L(f'r/{sid}/carry2/fgrip_summary.json') or L(f'/tmp/l2op_s1419/sel/{sid}/fgrip_summary.json')
    base=c2 or v9
    if not base or not base.get('plan'): continue
    offi=offidx(sid); steps=base['plan'].get('steps') or []
    objsteps={}
    ns=nsig=nname=0
    for s in steps:
        o,sg,nm=is_off(s,offi); ns+=o; nsig+=sg; nname+=nm
        objsteps.setdefault(s.get('object'),[]).append(o)
    offobj={k for k,v in objsteps.items() if all(v)}
    T['scenes']+=1; T['steps']+=len(steps); T['off_only_steps']+=ns; T['sig']+=nsig; T['name']+=nname
    T['scenes_with_off']+=bool(offobj)
    p9={k:norm9(v.get('verdict')) for k,v in ((v9 or {}).get('per_object') or {}).items()}
    l9=label(p9.values(),'v9') if v9 else ''; l9x=label([v for k,v in p9.items() if k not in offobj],'v9') if v9 else ''
    lf=lfx=''; ndoff=0
    if c2:
        pf={k:('DOABLE_GRASP' if p9.get(k)=='DOABLE' else v.get('verdict')) for k,v in (c2.get('per_object') or {}).items()}
        lf=label(pf.values(),'f'); lfx=label([v for k,v in pf.items() if k not in offobj],'f')
        ndoff=sum(1 for k in offobj if pf.get(k)=='NOT_DOABLE')
        T['off_obj_ND']+=ndoff; T['off_obj_all']+=len(offobj)
        T['carry_objs']+=len(pf)
    if l9!=l9x: CH[f'v9 {l9}->{l9x}']+=1
    if lf!=lfx: CH[f'final {lf}->{lfx}']+=1
    print(f"{sid}\t{len(steps)}\t{ns}\t{nsig}\t{nname}\t{l9}\t{l9x}\t{lf}\t{lfx}\t{ndoff}\t{','.join(sorted(map(str,offobj)))[:300]}")
print('#totals',dict(T),file=sys.stderr); print('#changes',dict(CH.most_common()),file=sys.stderr)
