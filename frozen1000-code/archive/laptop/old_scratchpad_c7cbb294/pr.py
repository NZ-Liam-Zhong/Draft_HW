import json,sys,math
d=json.load(open(sys.argv[1]))
c=[x for x in d['commands'] if x.get('cmd')=='press']
print(len(c))
for x in c[:200:8]: print(x['t'], x.get('force_n'), x.get('travel_m'), x.get('reached'))
mv=[x for x in d['commands'] if x.get('cmd')=='move_to' and 6<x['t']<120]
for x in mv[:6:]: print('mv',x['t'],x['pos'],x['quat'],x.get('tcp'))
