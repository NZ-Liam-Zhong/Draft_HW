import json,sys,hashlib
s=sys.argv[1]
d=json.load(open(f'{s}/ev/robust_summary.json'))
print(s, d['verdict'], 'task md5 used', d['level1']['grader_md5'].get('task.json'), 'current', hashlib.md5(open(f'{s}/task.json','rb').read()).hexdigest())
for m in d['level1']['margins']:
    a=json.dumps(m['args'])[:150]
    print(' ', m['i'], m['measure'], m.get('tier'), a, m['op'], m['threshold'], 'val', m['value'], m['pass'])
for t in d.get('trials',[]) if isinstance(d.get('trials'),list) else d.get('trials',{}).values():
    if isinstance(t,dict): print('  trial', t.get('trial'), t.get('pass'), [ (x['i'],x['value'],x['pass']) for x in t.get('margins',[]) if not x['pass']][:8])
