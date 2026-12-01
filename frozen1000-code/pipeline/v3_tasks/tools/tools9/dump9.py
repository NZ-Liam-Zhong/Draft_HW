import json,sys,os
R='/mnt/nas/Finished_Scenes/Usable_Scenes_1278/'
B='/tmp/claude-1001/-/0b030740-fe43-4f0f-942e-9f3271f6eedf/scratchpad/rewrite/batch_09'
def ck(c):
    a=c.get('args',{})
    return "%s(%s)%s%s%s"%(c.get('measure'),",".join("%s=%s"%(k,v) for k,v in a.items()),c.get('op',''),c.get('value',''),' H0' if c.get('holds_at_start') else '')
def resolve(s):
    for c in (R+s,R+'egoinfinity__'+s.split('__',1)[-1],'/mnt/nas/Finished_Scenes/Restored_Frozen1000_20261111/'+s,'/mnt/nas/Finished_Scenes/Restored_Frozen1000_20261111/eval_2__'+s.split('__',1)[-1]):
        if os.path.isdir(c): return c
    return R+s
for s in open(B).read().split('\n'):
    if not s: continue
    p=resolve(s)
    print('###',s,'' if p==R+s else 'ALIAS '+p)
    if os.path.exists(p+'/twin/task.json'):
        d=json.load(open(p+'/twin/task.json'))
        print('INS:',d.get('instruction'))
        print('KEYS:',[k for k in d if k not in('phases','objects','initial_state','final_state')])
        for c in d.get('success',{}).get('checks',[]): print('  C',ck(c))
        for k in d:
            if k!='success' and isinstance(d[k],list) and d[k] and isinstance(d[k][0],dict) and 'measure' in d[k][0]:
                for c in d[k]: print('  ',k,ck(c))
    elif os.path.exists(p+'/doab/task_rss.json'):
        d=json.load(open(p+'/doab/task_rss.json'))
        print('INS:',d.get('instruction'),'| KEYS',list(d))
        for c in d.get('success',{}).get('checks',[]): print('  C',ck(c))
    else:
        d=json.load(open(p+'/task_definition.json'))
        print('INS:',d.get('task'))
        for g in d.get('success_conditions',{}).get('all_scene_predicates',[]): print('  P',g['predicate'],g['args'])
        print('  FINAL:',d.get('original_final_success_conditions'))
