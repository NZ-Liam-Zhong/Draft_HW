import json,sys
for p in sys.argv[1:]:
    try: r=json.load(open(p))
    except Exception as e: print(p,'NO RESULT',e); continue
    print(p.split('/runs/')[-1][:70], {k:r.get(k) for k in ('pass','checks_pass','stable','finite')}, 'unmeas=',len(r.get('unmeasurable') or []), 'moved=',str(r.get('bodies_moved_over_20mm_after_settle'))[:150])
    for c in r.get('checks',[]):
        if not c.get('pass'):
            ch=c['check']; print('   FAIL',ch['measure'],json.dumps(ch['args'])[:160],ch['op'],ch['value'],'->',c.get('value'),str(c.get('detail') or c.get('error') or '')[:200])
