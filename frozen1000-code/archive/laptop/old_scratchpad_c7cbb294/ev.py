import json,sys
d=json.load(open(sys.argv[1]))
for key in ('mechanisms_start','mechanisms_end'):
  print(key)
  for k,v in d[key]['mechanisms'].items(): print(' ',k,v['state'],[(e.get('t'),e.get('event')) for e in v['events'] if 'reframe' not in e['event']])
c=d['commands']
print(len(c)); 
for x in c[:3]: print(x)
print([ (x['t'],x.get('cmd') or x.get('issue')) for x in c if x.get('cmd') in ('press',) ][:5])
