import json,os,copy,re
R='/mnt/nas/Finished_Scenes/Usable_Scenes_1278/'
OUT='/tmp/claude-1001/-/0b030740-fe43-4f0f-942e-9f3271f6eedf/scratchpad/rewrite/out/'
def resolve(s):
    for c in (R+s,R+'egoinfinity__'+s.split('__',1)[-1],'/mnt/nas/Finished_Scenes/Restored_Frozen1000_20261111/'+s,'/mnt/nas/Finished_Scenes/Restored_Frozen1000_20261111/eval_2__'+s.split('__',1)[-1]):
        if os.path.isdir(c): return c
    raise SystemExit('no dir '+s)
def load(s):
    p=resolve(s)
    if os.path.exists(p+'/twin/task.json'): return 'twin',json.load(open(p+'/twin/task.json'))
    if os.path.exists(p+'/doab/task_rss.json'): return 'doab',json.load(open(p+'/doab/task_rss.json'))
    return 'native',json.load(open(p+'/task_definition.json'))
def nm_(m): return 'NEEDS_MEASURE:'+m
def N(measure,op,value,**args):
    return {'measure':measure,'args':args,'op':op,'value':value}
def CNT(items,within,mn,basis='containment',interim=None,**kw):
    c={'measure':nm_('count'),'args':dict(items=items,within=within,basis=basis,**kw),'op':'>=','value':mn}
    if interim: c['interim_permutation_tolerant']=interim
    return c
def F(orig,m=None,a=None,b=None,op=None,h0=None):
    r=[]
    for c in orig:
        if m and c.get('measure')!=m: continue
        ar=c.get('args',{})
        if a is not None and a not in str(ar.get('a','')): continue
        if b is not None and b not in str(ar.get('b','')): continue
        if op and c.get('op')!=op: continue
        if h0 is not None and bool(c.get('holds_at_start'))!=h0: continue
        r.append(c)
    return r
def setv(c,value=None,op=None,**args):
    c=copy.deepcopy(c)
    if value is not None: c['value']=value
    if op: c['op']=op
    c.setdefault('args',{}).update(args)
    return c
def ids(lst):
    s=set()
    for c in lst:
        s.add(id(c))
        for i in c.get('interim_permutation_tolerant',[]) if isinstance(c,dict) else []: s.add(id(i))
    return s
def emit(sid,kind,d,orig,core,proc=(),nmc=(),nm=(),detail_extra=(),missing='',notes='',cons=(),attn=''):
    """orig: original checks list. core/proc/nmc: lists of checks (orig objects or new). Leftover orig -> DETAIL."""
    used=ids(list(core))|ids(list(proc))|ids(list(nmc))|ids(list(cons))
    detail=[c for c in orig if id(c) not in used]+list(detail_extra)
    # embed interim originals consumed by CNT but also used elsewhere is fine
    o=copy.deepcopy(d) if kind!='native' else {}
    if kind=='native':
        o={'scene_id':sid,'instruction':d.get('task'),'source':'task_definition.json (native package; no measure checks stored)','success':{'description':d.get('task')}}
    o.setdefault('success',{})
    o['success']['checks']=copy.deepcopy(list(core))
    o['detail_checks']=copy.deepcopy(detail)
    o['level2_checks_v3']=copy.deepcopy(list(proc))
    o['not_modelled']=list(nm)
    o['not_modelled_checks']=copy.deepcopy(list(nmc))
    o['rubric']='v3'
    if notes: o['v3_notes']=notes
    if attn: o['v3_attention']=attn
    if 'instruction' not in o or not o['instruction']: o['instruction']=d.get('task') or d.get('instruction')
    os.makedirs(OUT+sid,exist_ok=True)
    json.dump(o,open(OUT+sid+'/task.json','w'),indent=1)
    row=[sid,len(core),len(detail),len(proc),','.join(nm),missing,(attn+' | ' if attn else '')+notes]
    return row
