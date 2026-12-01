import json,sys,os
R='/mnt/nas/Finished_Scenes/Usable_Scenes_1278/'
OUT='/tmp/claude-1001/-/0b030740-fe43-4f0f-942e-9f3271f6eedf/scratchpad/rewrite/out/'
KW={'auto'}
bad=0;nn=0;nm={};core_n=0;det_n=0;pro_n=0;nonecore=[];names=[]
for sid in [l.strip() for l in open('batch_04') if l.strip()]:
    try:t=json.load(open(OUT+sid+'/task.json'))
    except Exception as e:print(sid,'BADJSON',e);bad+=1;continue
    core=t['success']['checks']
    txt=''
    for f in('twin/scene.py','isaac/manifest.json','twin/task.json','doab/task_rss.json','task_definition.json'):
        try:txt+=open(R+sid+'/'+f).read()
        except:pass
    msgs=[]
    if not core:nonecore.append(sid)
    core_n+=len(core);det_n+=len(t['detail_checks']);pro_n+=len(t['level2_checks_v3'])
    for tier,l in(('core',core),('detail',t['detail_checks']),('proc',t['level2_checks_v3'])):
        for c in l:
            m=c.get('measure')
            if not m:msgs.append(tier+' no measure');continue
            if m.startswith('NEEDS_MEASURE'):nm[m]=nm.get(m,0)+1;continue
            a=c.get('args',{})
            if tier=='core' and (a.get('history') or 'min_presses' in a):msgs.append('core history')
            for k in('a','b','joint'):
                v=a.get(k)
                if isinstance(v,str) and v not in KW and not v.startswith('NEEDS_NAME') and v not in txt:msgs.append(f'{tier} name? {v}')
                if isinstance(v,str) and v.startswith('NEEDS_NAME'):names.append(sid)
    if msgs:bad+=1;print(sid[:30],sorted(set(msgs)))
print('scenes',len(open('batch_04').read().split()),'issues',bad,'core/detail/proc',core_n,det_n,pro_n)
print('NO_CORE',nonecore);print('NEEDS_MEASURE',sorted(nm.items(),key=lambda x:-x[1]))
