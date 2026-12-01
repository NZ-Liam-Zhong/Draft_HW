import json,sys,types
from pathlib import Path
E=Path('/tmp/claude-1001/-/c7cbb294-f4ea-48b2-8784-be09b3873a5b/scratchpad/evalrebuild'); sys.path.insert(0,str(E))
m=types.ModuleType('egoinfinity_intake');m.FFMPEG='';m.check_clip=None;sys.modules['egoinfinity_intake']=m
from cut_eval import brief, split_soft_rigid
OUT=Path('/mnt/nas/Finished_Scenes/rss/_sources/egoinfinity')
D=Path(sys.argv[1]); D.mkdir(exist_ok=True)
for r in json.load(open(E/'intake.json'))['ok']:
    sid=r['scene_id']; seg=OUT/sid/'segment.json'
    if not seg.exists(): print('noseg',sid); continue
    s=json.loads(seg.read_text())
    (D/f'{sid}.md').write_text(brief(r,float(s['t0']),float(s['t1'])))
    so,ri=split_soft_rigid(r)
    print(sid,len(so),len(ri))
