import sys, json, glob, collections
from pathlib import Path
sys.path.insert(0, '/tmp/rsstest'); import runner as R
R.log = lambda m: print('LOG', m)
cnt = collections.Counter(); ex = {}
for st in sorted(glob.glob(sys.argv[1] + '/*/status.json')):
    d = Path(st).parent; s = json.load(open(st)); s2 = json.loads(json.dumps(s))
    R.record_failure_category(s2, d)
    fc = s2.get('failure_category'); cnt[fc] += 1
    ex.setdefault(fc, []).append(d.name)
    if d.name.startswith(tuple(sys.argv[2:])):
        print(d.name, '->', fc, s2.get('failure_categories') or (s2.get('verdict') or {}).get('failure_categories'),
              '| why:', (s2.get('verdict') or {}).get('why'), '| class', (s2.get('verdict') or {}).get('class'))
print(dict(cnt))
for k, v in ex.items():
    print(k, v[:3])
