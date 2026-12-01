"""Which of the updated 1,000 need wake/sleep, liquid or cutting/knots, and is the wake/sleep state actually built? (2026-11-11)"""
import csv, json, os, re, collections
D='/home/test/Desktop/'; F='/mnt/nas/Finished_Scenes/'
sel=[l.strip() for l in open('gallery/frozen2_selection.csv') if l.strip() and l.strip()!='scene_id']
task={}
fz=json.load(open(D+'frozen-1000-20261110.json'))
for s in fz['scenes']:
    c=s['cohort']; k=s['scene_id'] if c=='rss' else f"{c}__{s['scene_id']}"
    task[k]=s.get('task','')
for r in csv.DictReader(open(D+'frozen1000_replacements.csv')):
    k=r['replacement_scene_id'] if r['cohort']=='rss' else f"{r['cohort']}__{r['replacement_scene_id']}"
    task[k]=r['task']
for r in csv.DictReader(open(D+'frozen1000_rss_swaps.csv')):
    if r['rss_scene']: task[r['rss_scene']]=r['rss_task']
fb={}
for r in csv.DictReader(open(D+'scene-maker-feedback-20261106.csv')):
    k=r['scene_id'] if r['cohort']=='rss' else f"{r['cohort']}__{r['scene_id']}"
    fb.setdefault(k,set()).add(r['category'])
def path(k):
    if k.startswith('eval_'):
        c,i=k.split('__',1); return F+c+'/'+i
    return F+'rss/'+k
def rd(p):
    try: return open(p,errors='ignore').read()
    except Exception: return ''
WAKE=re.compile(r'\b(wake|waking|sleep|power (?:it )?(?:on|off)|turn(?:s|ing)? (?:it |the \w+ )?(?:on|off)|switch(?:es|ing)? (?:it |the \w+ )?(?:on|off)|power button)\b',re.I)
LIQ=re.compile(r'\b(pour|water|liquid|rinse|wash|spray|wipe|soap|detergent|fill(?:s|ing)? .*?(?:cup|glass|bottle|kettle)|coffee|tea\b|milk|juice)\b',re.I)
CUT=re.compile(r'\b(cut|cutting|slice|trim|knot|tie|tying|thread|sew|scissors)\b',re.I)
out=[]
for k in sel:
    t=task.get(k,'')
    if not t:
        t=rd(path(k)+'/twin/task.json')[:3000] or rd(path(k)+'/task_definition.json')[:3000]
    cats=set()
    if WAKE.search(t) or 'screen' in fb.get(k,()): cats.add('wake_sleep')
    if 'liquid' in fb.get(k,()): cats.add('liquid')
    if 'cutting_knots' in fb.get(k,()): cats.add('cutting_knots')
    if not cats: continue
    p=path(k); row=dict(scene=k,cats='+'.join(sorted(cats)),feedback='+'.join(sorted(fb.get(k,()))),task=t[:300])
    if 'wake_sleep' in cats:
        sp=rd(p+'/twin/scene.py'); tj=rd(p+'/twin/task.json')
        lt=rd(p+'/isaac/isaac_latch_test.json')
        row['latch_in_scene']='rss.latch(' in sp
        row['mechanism_state_check']='mechanism_state' in tj
        row['latch_runtime_in_isaac']=os.path.exists(p+'/isaac/rss_latch_runtime.py')
        try: j=json.loads(lt); row['isaac_latch_test']='pass' if (j.get('ok') or j.get('passed')) else 'FAIL'
        except Exception: row['isaac_latch_test']='none'
        if k.startswith('eval_'):
            # eval packages are not our twins: look for any state logic in the package
            small=' '.join(rd(os.path.join(p,f))[:200000] for f in os.listdir(p) if f.endswith(('.json','.py','.md'))) if os.path.isdir(p) else ''
            row['eval_pkg_mentions']=','.join(w for w in ('latch','awake','asleep','sleep','wake','power_state','display') if w in small.lower())
    out.append(row); print(row['scene'], row['cats'], {x:row.get(x) for x in ('latch_in_scene','mechanism_state_check','latch_runtime_in_isaac','isaac_latch_test','eval_pkg_mentions')}, flush=True)
json.dump(out,open('wake_audit.json','w'),indent=1)
