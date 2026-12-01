import csv
from collections import Counter
rows = list(csv.DictReader(open('/home/test/Desktop/doability_l1_flagged389_results.csv')))
att = [r for r in rows if r['held'] == 'True' or r['blocked_calls'] not in ('0', '')]
ok = [r for r in rows if r not in att]
print('results', len(rows), 'cost $%.1f' % sum(float(r['cost_usd'] or 0) for r in rows))
print('verdicts (excluding attention):', dict(Counter(r['verdict'] for r in ok)))
print('attention (held / blocked):', [(r['scene'], r['vm'], r['verdict'], 'held=' + r['held'], 'blocked=' + r['blocked_calls']) for r in att])
print('by VM:', dict(Counter(r['vm'] for r in rows)))
