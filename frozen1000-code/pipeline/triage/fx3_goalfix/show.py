import json,sys,csv
L={x['sid']:x for x in csv.DictReader(open('LABELS_v3.tsv'),delimiter='\t')}
S={x['sid']:x for x in csv.DictReader(open('STATUS_v3.tsv'),delimiter='\t')}
for sid in open(sys.argv[1]).read().split():
    t=json.load(open(f'v3/{sid}/task.json'))
    print('=====',sid, L[sid]['cause_class'])
    print('INSTR:',(t.get('instruction') or '')[:500])
    for i,c in enumerate(t['success']['checks']): print(' CORE',i,json.dumps(c)[:330])
    print(' NOTMOD',t.get('not_modelled'), 'DETAIL',len(t.get('detail_checks',[])))
    s=S.get(sid,{})
    print(' STATUS',{k:str(v)[:400] for k,v in s.items() if k in('core_fail_class','core_fail_detail','failing','errors','core_x_y') or 'fail' in k})
