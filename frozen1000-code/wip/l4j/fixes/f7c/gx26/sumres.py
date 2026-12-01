import json,sys,glob,os
for f in sorted(glob.glob('res/*/level1_result.json')):
  r=json.load(open(f));L=f.split('/')[1]
  cs=r['checks'];n=sum(1 for c in cs if c['pass']);print(L,f"{n}/{len(cs)}",'stable',r.get('stable'),'wall',r.get('sim_wall_s'))
  for c in cs:
    if c['check']['measure']=='containment' and c['check']['args']['a']=='release_liner':
      print('   liner frac',c['value'],c['detail'].get('f7c_pts'))
