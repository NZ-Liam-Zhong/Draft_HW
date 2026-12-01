import json,os,copy
R='/mnt/nas/Finished_Scenes/Usable_Scenes_1278/'
def pred2chk(p):
    a=p['args'];n=p['predicate']
    if n=='Inside': c={"measure":"containment","args":{"a":a[0],"b":a[1]},"op":">=","value":0.95}
    elif n=='OnTop': c={"measure":"NEEDS_MEASURE:on","args":{"a":a[0],"b":a[1],"min_footprint_overlap":0.5},"op":"==","value":True,"note":"native OnTop predicate: supported, >=50% footprint"}
    elif n=='Upright': c={"measure":"upright","args":{"a":a[0]},"op":">=","value":0.9,"units":"fraction"}
    else: c={"measure":"NEEDS_MEASURE:"+n,"args":{"a":a}}
    c['hold_s']=1.0; c['predicate']=n; c['pred_args']=a; return c
def load(sid):
    p=R+sid
    if os.path.exists(p+'/twin/task.json'):
        t=json.load(open(p+'/twin/task.json'))
        if t.get('success',{}).get('checks'): return t,'twin'
    if os.path.exists(p+'/doab/task_rss.json'):
        t=json.load(open(p+'/doab/task_rss.json'))
        if t.get('success',{}).get('checks'):
            t.setdefault('instruction',t.get('task')); t.setdefault('scene_id',sid); return t,'doab'
    d=json.load(open(p+'/task_definition.json'))
    ch=[pred2chk(x) for x in d['success_conditions'].get('all_scene_predicates',[])]
    t={'scene_id':sid,'instruction':d.get('task'),'success':{'checks':ch},'source':'task_definition.json predicates'}
    return t,'pred'
def cs(c):
    a=c.get('args',{})
    if c.get('pred_args'): nm=c.get('predicate','')+str(c['pred_args'])
    else: nm=' '.join(f"{k}={v if isinstance(v,str) else json.dumps(v)[:60]}" for k,v in a.items())
    return f"{c.get('measure')} {nm} {c.get('op')} {c.get('value')}"
if __name__=='__main__':
    import sys
    for sid in sys.argv[1:]:
        t,src=load(sid)
        print('=====',sid.split('__')[1][:8],src); print('INS:',t.get('instruction'))
        if src=='twin': print('OBJ:',','.join(o['name'] for o in t.get('objects',[]))[:300])
        import re,itertools
        ch=t['success']['checks'];key=lambda x:re.sub(r'\d+','#',cs(x[1]))
        for k,g in itertools.groupby(enumerate(ch),key=key):
            g=list(g)
            if len(g)>2: print(f'{g[0][0]}-{g[-1][0]} x{len(g)}',cs(g[0][1])[:120],'..',cs(g[-1][1])[:70])
            else:
                for i,c in g: print(i,cs(c)[:130])
