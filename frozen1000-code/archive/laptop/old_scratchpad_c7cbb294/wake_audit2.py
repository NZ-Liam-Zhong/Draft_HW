import json,os,collections
F='/mnt/nas/Finished_Scenes/rss/'
o=json.load(open('wake_audit.json'))
res=[]
for r in o:
    if 'wake_sleep' not in r['cats'] or r['scene'].startswith('eval_'): continue
    p=F+r['scene']
    try: j=json.load(open(p+'/isaac/isaac_latch_test.json')); t='pass' if j.get('all_ok') else 'FAIL:'+','.join(k for k,v in j.get('results',{}).items() if not v.get('ok'))
    except FileNotFoundError: t='none'
    except Exception as e: t='err'
    lr=os.path.exists(p+'/latch_retrofit.json'); 
    try: ij=json.load(open(p+'/isaac/isaac_check.json')); iso='strict' if ij.get('strict_ok') else ('relaxed' if ij.get('ok') else 'FAIL')
    except Exception: iso='?'
    r.update(isaac_latch_test=t,retrofitted=lr,isaac=iso); res.append(r)
    print(r['scene'][:50],r['feedback'],r['latch_in_scene'],t,lr,iso,flush=True)
json.dump(res,open('wake_audit2.json','w'),indent=1)
