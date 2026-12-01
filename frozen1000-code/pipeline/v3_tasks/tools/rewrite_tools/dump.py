import json,sys,os,re
R='/mnt/nas/Finished_Scenes/Usable_Scenes_1278/'
def load(sid):
    p=R+sid+'/twin/task.json'
    t=json.load(open(p)); src='twin'
    if not t.get('success',{}).get('checks') and os.path.exists(R+sid+'/doab/task_rss.json'):
        t2=json.load(open(R+sid+'/doab/task_rss.json')); 
        if t2.get('success',{}).get('checks'): t=t2; src='doab'
    return t,src
def cs(c):
    a=c.get('args',{}); 
    s=' '.join(f"{k}={json.dumps(v) if not isinstance(v,str) else v}" for k,v in a.items())
    return f"{c.get('measure')} [{s}] {c.get('op')} {c.get('value')}"+(' HAS' if c.get('holds_at_start') else '')
for sid in sys.argv[1:]:
    t,src=load(sid)
    print('='*8,sid.replace('egoinfinity__',''),src)
    print('INSTR:',t.get('instruction'))
    print('INIT:',' | '.join(t.get('initial_state',[]))[:500])
    print('OBJ:',','.join(o['name'] for o in t.get('objects',[]))[:500])
    ch=t.get('success',{}).get('checks',[])
    print('CHECKS',len(ch))
    import itertools
    key=lambda c: re.sub(r'\d+','#',cs(c))
    i=0
    for k,g in itertools.groupby(enumerate(ch),key=lambda x:key(x[1])):
        g=list(g)
        if len(g)>2: print(f'{g[0][0]}-{g[-1][0]} (x{len(g)})',cs(g[0][1]),'...',cs(g[-1][1])[:80])
        else:
            for j,c in g:print(j,cs(c))
    print('NOTES:',str(t.get('notes'))[:350].replace('\n',' '))
