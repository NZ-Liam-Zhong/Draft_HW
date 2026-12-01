import json,sys
d=json.load(open('/tmp/claude-1001/-/0b030740-fe43-4f0f-942e-9f3271f6eedf/scratchpad/rewrite/work/all.json'))
ks=list(d)
a,b=int(sys.argv[1]),int(sys.argv[2])
for s in ks[a:b]:
    t=d[s]['task']
    print('##',s.replace('egoinfinity__',''),'|',t['instruction'])
    print(' obj:',','.join(o['name']+('/'+o['role'][:3]) for o in t.get('objects',[]))[:260])
    for c in t['success']['checks']:
        ar=c.get('args',{})
        print('  -',c['measure'],json.dumps(ar,separators=(',',':'))[:100],c.get('op'),c.get('value'),'H0' if c.get('holds_at_start') else '')
    print(' extra keys:',[k for k in t if k not in('scene_id','clip_id','instruction','phases','objects','initial_state','final_state','success','notes')])
