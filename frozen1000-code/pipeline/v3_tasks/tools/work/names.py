import json,os,re,sys
W='/tmp/claude-1001/-/0b030740-fe43-4f0f-942e-9f3271f6eedf/scratchpad/rewrite/'
N='/mnt/nas/Finished_Scenes/Usable_Scenes_1278/'
os.makedirs(W+'work/txt',exist_ok=True)
for s in sorted(os.listdir(W+'out')):
    if not s.startswith('egoinfinity__'): continue
    f=W+'work/txt/'+s
    if os.path.exists(f): continue
    t=''
    for p in ('twin/scene.py','isaac/manifest.json','twin/task.json','twin/doab/task_rss.json'):
        try: t+=open(N+s+'/'+p,errors='ignore').read()
        except Exception: pass
    open(f,'w').write(t)
print('cached')
