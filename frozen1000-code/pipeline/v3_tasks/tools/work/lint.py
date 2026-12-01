import json,os,re
W='/tmp/claude-1001/-/0b030740-fe43-4f0f-942e-9f3271f6eedf/scratchpad/rewrite/'
bad=[];nm={};miss=[]
def strs(x):
    if isinstance(x,str): yield x
    elif isinstance(x,list):
        for y in x: yield from strs(y)
    elif isinstance(x,dict):
        for k,y in x.items():
            if k in('a','b','joint','items','slots','pairs','mechanisms','region'): yield from strs(y)
for s in sorted(os.listdir(W+'out')):
    if not s.startswith('egoinfinity__'): continue
    try: o=json.load(open(W+'out/'+s+'/task.json'))
    except Exception as e: bad.append((s,'json',str(e)));continue
    allc=o['success']['checks']+o['detail_checks']+o['level2_checks_v3']
    for c in allc:
        if not c.get('measure'): bad.append((s,'nomeasure'))
    for c in o['success']['checks']:
        if c['args'].get('history') or 'sequence' in c['args'] or 'min_presses' in c['args']: bad.append((s,'history core'))
    tf=W+'work/txt/'+s
    if os.path.exists(tf):
        txt=open(tf).read()
        for c in o['success']['checks']:
            for n in strs(c['args']):
                if n.startswith('NEEDS_NAME'): nm.setdefault(s,[]).append(n); continue
                if n not in txt: nm.setdefault(s,[]).append('MISSING:'+n)
    else: miss.append(s)
print('bad',bad); print('no text cache',len(miss)); print('name problems',json.dumps(nm,indent=0))
