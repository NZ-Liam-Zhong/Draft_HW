import sys, json, glob
from pathlib import Path
sys.path.insert(0, '/tmp/rsstest'); import runner as R
R.log = lambda m: print('LOG', m)
for st in sorted(glob.glob(sys.argv[1] + '/*/status.json')):
    d = Path(st).parent; s = json.load(open(st)); s2 = json.loads(json.dumps(s)); R.record_failure_category(s2, d)
    i = s.get('isaac') or {}
    bad = i.get('isaac_check_ok') is False or i.get('grain_check_ok') is False or not i
    if s2.get('failure_category') is None and bad:
        print('NONE but bad:', d.name, (s2.get('verdict') or {}).get('class'), s.get('outcome'), list(i)[:4])
