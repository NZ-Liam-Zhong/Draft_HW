import sys,re,os,json
from lib5 import *
sid=sys.argv[1]; kw=sys.argv[2]
p=resolve(sid); t=''
for f in ['isaac/manifest.json','twin/task.json','twin/scene.py','doab/task_rss.json']:
    q=p+'/'+f
    if os.path.exists(q): t+=open(q,errors='ignore').read()
s=sorted(set(x for x in re.findall(r'[A-Za-z0-9_]+',t) if re.search(kw,x,re.I) and len(x)<60))
print(sid[-22:],':',' '.join(s[:60]))
