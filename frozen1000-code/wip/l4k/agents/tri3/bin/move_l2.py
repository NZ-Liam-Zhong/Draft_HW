#!/usr/bin/env python3
"""move_l2.py <task_in> <task_out> <idx,idx|all> <note>: move success.checks[idx] UNCHANGED to task['level2_checks_tri3']"""
import json, sys
src, dst, idx, note = sys.argv[1:5]
t = json.load(open(src)); ch = t['success']['checks']
ids = list(range(len(ch))) if idx == 'all' else [int(i) for i in idx.split(',')]
moved = [{"predicate": f"success.checks[{i}]", "clause": (t['success'].get('description') or ''), "check": ch[i],
          "note": f"moved UNCHANGED from Level 1 success.checks[{i}] by tri3: {note}"} for i in ids]
t['success']['checks'] = [c for i, c in enumerate(ch) if i not in ids]
t.setdefault('level2_checks_tri3', []).extend(moved)
json.dump(t, open(dst, 'w'), indent=2); open(dst, 'a').write('\n')
print('kept', len(t['success']['checks']), 'moved', ids)
