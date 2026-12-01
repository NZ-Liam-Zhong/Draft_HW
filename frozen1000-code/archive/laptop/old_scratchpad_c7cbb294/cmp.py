import json,sys
for f in sys.argv[1:]:
  d=json.load(open(f))
  print(f.split('/root_')[1][:6], 'moved', {k:v for k,v in d['moved_m'].items() if v>0.002})
  print(' phone start/end', d['initial_poses']['phone'], d['final_poses']['phone'])
  m=d['mechanisms_end']['mechanisms']
  for k,v in m.items(): print(' ',k,v['state'],[e.get('event') for e in v['events']], {x:v.get(x) for x in ('axial_m',)})
  print(' msgs', [x[:200] for x in d['messages'] if 'GAPNODE' in x or 'twist' in x][:12])
