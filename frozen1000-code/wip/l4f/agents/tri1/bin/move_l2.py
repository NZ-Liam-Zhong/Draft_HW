#!/usr/bin/env python3
"""move_l2.py task.json "<idx,idx>" "<predicate>" "<clause>" "<reason>": move success.checks[idx] to level2_checks_tri1 (unchanged)."""
import json, sys
p, idx, pred, clause, why = sys.argv[1:6]
t = json.load(open(p)); idx = sorted(int(i) for i in idx.split(','))
cs = t['success']['checks']; moved = [cs[i] for i in idx]
t['success']['checks'] = [c for i, c in enumerate(cs) if i not in idx]
L2 = t.setdefault('level2_checks_tri1', [])
for c in moved:
    c = dict(c); c['level2_tri1'] = 'moved from Level 1 unchanged: ' + why
    L2.append({'predicate': pred, 'clause': clause, 'check': c,
               'note': 'certified at Level 2, never dropped; precedent: held/history/event clauses go to Level 2 unchanged (tri1 2026-11-14)'})
t.setdefault('native_coverage_tri1', {})[clause] = f'Level 2: level2_checks_tri1[{pred}] ({len(moved)} checks, unchanged); the other clauses stay at Level 1'
json.dump(t, open(p, 'w'), indent=2)
print('moved', len(moved), 'left', len(t['success']['checks']))
