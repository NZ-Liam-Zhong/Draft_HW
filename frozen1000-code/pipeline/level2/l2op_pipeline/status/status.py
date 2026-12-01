# STATUS.tsv: one row per sid (all 1000). usage: status.py <r dir> <infl.tsv> <rerun list>   (s1434)
import json,os,sys,re,glob,collections as C
R,INF,RR=sys.argv[1:4]
def j(p):
    try: return json.load(open(p))
    except Exception: return None
def rd(p):
    try: return open(p).read()
    except Exception: return ''
mpm=open('/tmp/l2op_wait/mpm_exclude.txt').read().split()
sc5=set(open('/tmp/l2op_s1378/scene5.txt').read().split())
rr=set(open(RR).read().split()); rq=set(open('/tmp/l2op_s1423/rq.txt').read().split())
src_ref=set(open('/tmp/l2op_s1423/src_refused.txt').read().split())
inf={l.split('\t')[0]:l.rstrip('\n').split('\t') for l in open(INF) if not l.startswith('sid')}
sids=sorted(os.listdir('t'))
def prec(p):
    if not p or not p.get('objects'): return ''
    mm=[];dg=[]
    for o in p['objects'].values():
        for k,v in (o.get('dirs') or {}).items():
            lp=v.get('largest_pass'); lp=0.0 if lp is None else lp
            (mm if v.get('unit')=='mm' else dg).append(lp)
    m=min(mm) if mm else None; g=min(dg) if dg else None
    cls='tight' if (m is not None and m<5) or (g is not None and g<5) else ('moderate' if (m is not None and m<10) or (g is not None and g<10) else 'loose')
    return f"{cls}({'' if m is None else m}mm/{'' if g is None else g}deg)"
def fcheck(fc):
    return ';'.join(re.sub(r"\{'measure': '(\w+)'.*?'(?:b|a)': '([^']+)'.*",r'\1:\2',k)[:60] for k in list(fc)[:3])
out=[]; S=C.Counter()
for sid in sids:
    d=f'{R}/{sid}/'; top=rd(d+'RESULT.md').split('\n')[0]
    r=j(d+'robust/robust_summary.json'); f=j(d+'fgrip/fgrip_summary.json')
    c2=j(d+'carry2/fgrip_summary.json') or j(f'/tmp/l2op_s1419/sel/{sid}/fgrip_summary.json')
    issue=[]; nxt=[]
    # L1 / robust
    if r:
        l1=r.get('level1') or {}; lp=l1.get('level1_pass')
        L1='PASS' if lp is True else ('FAIL' if lp is False else 'none')
        rob=f"{r.get('verdict')} {r.get('pass_frac')}"; pr=prec(r.get('precision'))
        if lp is False: nxt.append('coordinator: goal/task review (L1 FAIL)'); issue.append('L1 FAIL ' + (fcheck(r.get('failing_checks') or {}) or ('control fails' if not l1.get('pass') else f"trials {l1.get('trials_frac')}")))
    else:
        m=re.search(r'^\S+\t(\S+)\t(.*)$',rd(d+'robust/RESULT.md'),re.M)
        rob=(m.group(1)+' '+m.group(2)[:60]) if m else ('FAILED' if 'FAILED' in rd(d+'robust/RESULT.md')[:200] else 'MISSING')
        L1='NOT_RUN'; pr=''
    fv=(f or {}).get('verdict') or ('FAILED' if 'FAILED' in rd(d+'fgrip/RESULT.md')[:200] else 'MISSING')
    cv=(c2 or {}).get('verdict','')
    i=inf.get(sid)
    if i and i[7]: lab=i[8]          # carry2 final label with off-surface-only objects excluded
    elif i: lab={'DOABLE':'DOABLE_GRASP'}.get(i[6],i[6])
    else: lab={'DOABLE':'DOABLE_GRASP'}.get(fv,fv)
    if lab=='NO_STEPS': lab='NO_CARRY_STEP'
    if i and int(i[2])>0 and (i[7]!=i[8] or i[5]!=i[6]): issue.append(f'off-surface-only steps {i[2]}/{i[1]} excluded (was {i[7] or i[5]})')
    if any(x in sid for x in mpm): lab='NEWTON_MPM_PENDING'; issue=[]; nxt=['not graded in Isaac (user 11-29)']
    elif '0ebed0ea' in sid: lab='REMOVED'; issue=[]; nxt=['removed from NAS (release index)']
    elif sid in ('898c69aef4b543dd83b519b8462f6d53','raw_7543ceeac700'): lab='SID_MISNAMED'; issue=['v3 task dir name lacks eval_* prefix -> combined job cannot fetch source']; nxt=['l2op: requeue under the eval_* sid (needs v3 task under that name: coordinator/rewrite_v3)']
    elif sid in sc5: lab='SCENE_WORLD_JOINTED'; nxt.append('scene owner: task bodies jointed to <world>')
    elif fv=='LEVEL2_ONLY': lab='LEVEL2_ONLY'
    if sid in rr: lab+=' (prov.)'; nxt.append('l2op: carry2 rerun cry2_offx_*_4834d0 queued 11-29 17:4xZ')
    if lab in ('NEWTON_MPM_PENDING','REMOVED','SID_MISNAMED'): pass
    elif sid in rq and 'cmb_all2' not in top: nxt.append('l2op: combined rerun cmb_all2_*_291a7e in flight')
    elif sid in src_ref and not r: issue.append('source refused (release not synced)'); nxt.append('coordinator: sync release to bucket, then l2op requeue')
    elif 'FAILED' in top and not (f and r): issue.append('combined job FAILED: '+('fgrip ' if not f else '')+('robust' if not r else '')); nxt.append('l2op: check/requeue')
    if not top and sid not in rq and lab not in ('NEWTON_MPM_PENDING','REMOVED','SID_MISNAMED'): issue.append('no combined result'); nxt.append('l2op: queue')
    if lab.startswith('NOT_DOABLE') and not c2 and sid not in rr: nxt.append('l2op: carry2 (nd3) at cmball2 drain')
    S[lab.replace(' (prov.)','')]+=1
    out.append([sid,L1,rob,pr,fv,cv,lab,' | '.join(issue),' | '.join(nxt)])
print('sid\tL1\trobust\tprecision\tfgrip\tcarry2\tscene_label\topen_issue\towner_next_step')
for o in out: print('\t'.join(map(str,o)))
sys.stderr.write(f"rows {len(out)}\nscene_label {S.most_common()}\nL1 {C.Counter(o[1] for o in out).most_common()}\n")
