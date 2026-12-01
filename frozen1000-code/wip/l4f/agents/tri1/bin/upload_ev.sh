#!/bin/bash
# upload_ev.sh <sid> <outname>: copy L1 evidence to gs://rss-frozen1000-sync/scratch/tri1/<sid>/<outname>/
R=/tmp/tri1/runs/$1; O=$R/$2; G=gs://rss-frozen1000-sync/scratch/tri1/$1/$2
python3 - "$R" "$O" > $O/evidence.json <<'PY'
import json,sys,hashlib,os
R,O=sys.argv[1:3]; a=json.load(open(R+'/assembled.json'))
md=lambda p: hashlib.md5(open(p,'rb').read()).hexdigest() if p and os.path.exists(p) else None
r=json.load(open(O+'/level1_result.json'))
print(json.dumps({'assembled':a,'scene_usda_md5':md(a['bundle']+'/scene.usda'),'task_md5':md((a.get('twin') or '')+'/task.json') or md(a.get('task')),
 'goal_md5':md(a['goal']),'doab_eval_md5':md(os.path.expanduser('~/rss/isaac_doab/doab_eval.py')),'level1_md5':md(os.path.expanduser('~/rss/isaac_doab/level1.py')),
 'pass':r['pass'],'stable':r['stable'],'checks':f"{sum(c['pass'] for c in r['checks'])}/{len(r['checks'])}"},indent=1))
PY
gsutil -q cp $O/level1_result.json $O/evidence.json $G/
