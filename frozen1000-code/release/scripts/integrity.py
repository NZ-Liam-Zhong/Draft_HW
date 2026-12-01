"""integrity.py - release integrity gate (USER-approved 2026-11-20, relayed by coordinator). Blocking, stricter only.
check(sid, staged_task, released_task, goal, l1_results) -> list of problems ([] = OK):
 (a) staged task has a level2_checks* entry not present in the released task (a check moved to L2), unless sid+check is in
     S/l2_move_allow.txt ('<sid> <measure>:<args.a>  # reason'; seeded from HANDOVER.md USER decisions only);
 (b) an L1 mechanism_state check expects a state the goal's 'mechanisms' does not set (a mechanism already in that state at export,
     isaac/manifest.json mechanisms[].initial_state, needs no goal entry);
 (c) an L1 result shows a joint break on a mechanism whose state is checked in L1.
CLI (read-only sweep of released scenes): python3 integrity.py S --sweep [sid ...]"""
import json, os, re, sys
ALLOW = os.environ.get('INTEGRITY_ALLOW') or os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'l2_move_allow.txt')
def _ident(e):
    c = e.get('check') if isinstance(e, dict) and isinstance(e.get('check'), dict) else e
    if not isinstance(c, dict): return str(e)[:60]
    a = (c.get('args') or {}).get('a') if isinstance(c.get('args'), dict) else None
    return f"{c.get('measure')}:{a}"
def l2_entries(task):
    out = []
    for k, v in (task or {}).items():
        if k.startswith('level2_checks') and isinstance(v, list):
            for e in v:  # {predicate, clause, checks:[...], note} entries are read through checks[] (l2tri 2026-11-20)
                if isinstance(e, dict) and isinstance(e.get('checks'), list) and not isinstance(e.get('check'), dict): out += [(k, _ident(c)) for c in e['checks']]
                else: out.append((k, _ident(e)))
    return out
def allow():
    s = set()
    if os.path.exists(ALLOW):
        for l in open(ALLOW):
            f = l.split('#', 1)[0].split()
            if len(f) >= 2: s.add((f[0], f[1]))
    return s
def l1_checks(task):
    s = (task or {}).get('success')
    return (s.get('checks') if isinstance(s, dict) else s) or []
def breaks(res):
    out = []
    for b in (res or {}).get('joint_breaks') or []:
        out.append(b.get('jointPath') or b.get('path') or json.dumps(b) if isinstance(b, dict) else str(b))
    return out
def init_states(manifest):
    out = {}
    for m in (manifest or {}).get('mechanisms') or [] if isinstance(manifest, dict) else []:
        if isinstance(m, dict) and m.get('name'): out[m['name']] = m.get('initial_state')
    return out
def check(sid, staged_task, released_task, goal, l1_results, sweep=False, init=None):
    bad = []; al = allow()
    rel = set(i for _, i in l2_entries(released_task)) if not sweep else set()
    for k, i in l2_entries(staged_task):
        if i not in rel and (sid, i) not in al: bad.append(f'(a) {k}: {i} at Level 2 ' + ('(not user-approved)' if sweep else 'not in the released task (moved to L2 without a user-approved entry)'))
    mech = [(c.get('args') or {}).get('a') for c in l1_checks(staged_task) if isinstance(c, dict) and c.get('measure') == 'mechanism_state']
    for c in l1_checks(staged_task):
        if not (isinstance(c, dict) and c.get('measure') == 'mechanism_state'): continue
        a = (c.get('args') or {}).get('a'); want = c.get('value')
        gm = (goal or {}).get('mechanisms') if isinstance(goal, dict) else None
        if (init or {}).get(a) == want and c.get('op', '==') == '==': continue  # already in that state at export: no goal entry needed
        if goal is None: bad.append(f'(b) mechanism_state {a}: no goal to check')
        elif not isinstance(gm, dict) or a not in gm: bad.append(f'(b) mechanism_state {a} == {want!r}: goal mechanisms does not set {a}')
        elif c.get('op', '==') == '==' and gm[a] != want: bad.append(f'(b) mechanism_state {a} == {want!r}: goal sets {gm[a]!r}')
    for n, r in enumerate(l1_results or []):
        for p in breaks(r):
            for a in mech:
                if a and f'/{a}/' in p + '/': bad.append(f'(c) L1 result #{n + 1}: joint break {p} on L1-checked mechanism {a}')
    return sorted(set(bad))
def results_under(d):
    out = []
    for dp, dn, fn in os.walk(d):
        if 'level1_result.json' in fn:
            try: out.append(json.load(open(os.path.join(dp, 'level1_result.json'))))
            except Exception: pass
    return out
def jload(p):
    try: return json.load(open(p))
    except Exception: return None
if __name__ == '__main__' and '--sweep' in sys.argv:
    import csv
    S = sys.argv[1]; U = '/mnt/nas/Finished_Scenes/Usable_Scenes_1278'; only = [a for a in sys.argv[2:] if not a.startswith('--')]
    rows = [r for r in csv.DictReader(open(f'{U}/L1_STATUS.csv')) if r['l1_verdict'] in ('VALID', 'L2_ONLY')]
    n = 0
    for r in rows:
        sid = r['scene_id']
        if only and sid not in only: continue
        d = f'{U}/{sid}'; t = jload(f'{d}/twin/task.json'); g = jload(f'{d}/level1/doability/goal.json')
        res = results_under(f'{d}/level1/doability/level1') if os.path.isdir(f'{d}/level1/doability/level1') else []
        b = check(sid, t, None, g, res, sweep=True, init=init_states(jload(f'{d}/isaac/manifest.json'))); n += 1
        for x in b: print(f'{sid}\t{r["l1_verdict"]}\t{x}', flush=True)
    print(f'# swept {n}', file=sys.stderr)
def route_check(sid, d, staged_task=None, goal=None, results_dir=None, manifest=None):
    """for the release routes: d = NAS scene dir; staged_task/goal/manifest = paths or None (None -> NAS copy); results_dir = staged results."""
    rel = jload(f'{d}/twin/task.json')
    stg = jload(staged_task) if staged_task and os.path.exists(staged_task) else rel
    g = jload(goal) if goal and os.path.exists(goal) else jload(f'{d}/level1/doability/goal.json')
    man = jload(manifest) if manifest and os.path.exists(manifest) else jload(f'{d}/isaac/manifest.json')
    res = results_under(results_dir) if results_dir and os.path.isdir(results_dir) else []
    if stg is None: return ['no task.json readable']
    return check(sid, stg, rel, g, res, init=init_states(man))
