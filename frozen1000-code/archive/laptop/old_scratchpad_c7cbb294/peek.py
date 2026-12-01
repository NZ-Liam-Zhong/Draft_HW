import json,sys
d=json.load(open(sys.argv[1]))
if isinstance(d,dict):
  for k,v in d.items():
    s=json.dumps(v); print(k, len(s), s[:int(sys.argv[2]) if len(sys.argv)>2 else 400])
else: print(type(d), len(d), json.dumps(d)[:800])
