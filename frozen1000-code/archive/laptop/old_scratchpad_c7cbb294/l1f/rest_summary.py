import csv
from collections import Counter
R = list(csv.DictReader(open('/home/test/Desktop/doability_l1_rest_results.csv')))
last = {}
for r in R: last[r['scene']] = r
rest = {l.split(',')[0] for l in open('/home/test/Desktop/doability_l1_rest.csv').read().split('\n')[1:] if l}
X = [r for r in last.values() if r['scene'] not in rest]
R = [r for r in last.values() if r['scene'] in rest]
print('outside rest list (priority runs):', len(X))
att = [r for r in R if r['held'] == 'True' or r['blocked_calls'] not in ('0', '', 'False')]
ev = [r for r in R if r['scene'].startswith('eval_')]
print('scenes', len(R), 'eval', len(ev), 'cost $%.0f' % sum(float(r['cost_usd'] or 0) for r in R))
print('verdicts', dict(Counter(r['verdict'] for r in R if r not in att)))
print('attention', [(r['scene'], r['vm'], r['verdict'], r['held'], r['blocked_calls']) for r in att])
print('toolkit_suspect', dict(Counter(r['verdict'] for r in R if r['toolkit_suspect'] == '1')))
print('corrected', dict(Counter(r['corrected_verdict'] for r in R if r['corrected_verdict'])))
um = [r for r in ev if r['unmodelled_mechanisms'] not in ('', 'none')]
print('eval with unmodelled mechanisms', len(um), 'of', len(ev), '; voter-only', sum('voter:' in r['unmodelled_mechanisms'] for r in ev))
