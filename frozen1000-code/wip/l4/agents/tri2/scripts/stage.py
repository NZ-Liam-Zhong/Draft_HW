#!/usr/bin/env python3
"""stage.py <sid> <after_run> [--extra run ...] [--isaac DIR] [--goal FILE] [--npy F ...] [--usd-export-md5 X] [--note TEXT] [--upload]
Builds work/stage/<sid>__tri2 in the fixes_staged release format (copy of fixer4e layout) from runs/<sid>/ and
optionally uploads it to gs://rss-frozen1000-sync/fixes_staged/<sid>__tri2/."""
import argparse, hashlib, json, os, shutil, subprocess, datetime

A = argparse.ArgumentParser()
A.add_argument('sid'); A.add_argument('after')
A.add_argument('--extra', nargs='*', default=[]); A.add_argument('--isaac')
A.add_argument('--goal', default='goal_staged.json'); A.add_argument('--npy', nargs='*', default=[])
A.add_argument('--usd-export-md5'); A.add_argument('--note', required=True); A.add_argument('--upload', action='store_true')
a = A.parse_args()
T = os.path.expanduser('~/rss/agents/tri2'); R = f'{T}/runs/{a.sid}'; TK = os.path.expanduser('~/rss/isaac_doab')
name = f'{a.sid}__tri2'; O = f'{T}/work/stage/{name}'
shutil.rmtree(O, ignore_errors=True); os.makedirs(O)

def md5(p, n=8):
    return hashlib.md5(open(p, 'rb').read()).hexdigest()[:n] if os.path.exists(p) else None

def l1sum(run):
    d = json.load(open(f'{R}/{run}/level1/level1_result.json'))
    ck = d['checks']
    fmt = lambda c: f"{c['check']['measure']}({','.join(str(v) for v in c['check']['args'].values() if isinstance(v, str))}) -> {c.get('value')}"
    return {'run': run, 'bundle': os.path.basename(d['bundle']), 'twin': os.path.basename(d['twin']),
            'verdict_line': 'GOAL VALID' if d['pass'] else 'GOAL NOT VALID', 'pass': d['pass'], 'stable': d['stable'],
            'checks': f"{sum(bool(c.get('pass')) for c in ck)}/{len(ck)}",
            'failing': [fmt(c) for c in ck if not c.get('pass')], 'passing': [fmt(c) for c in ck if c.get('pass')],
            'joint_breaks': d['joint_breaks'], 'moved': d['bodies_moved_over_20mm_after_settle'],
            'unmeasurable': d.get('unmeasurable', []), 'name_map_issues': d.get('name_map_issues', {}),
            'run_utc': datetime.datetime.utcfromtimestamp(os.path.getmtime(f'{R}/{run}/level1/level1_result.json')).strftime('%Y-%m-%dT%H:%MZ')}

def stsum(run):
    p = f'{R}/{run}/start/measure_start.json'
    if not os.path.exists(p): return None
    s = json.load(open(p))
    return {'stable': s['stable'], 'joint_breaks': s['joint_breaks'], 'moved': s['bodies_moved_over_20mm_after_settle'],
            'goal_checks_holding_at_start': f"{sum(bool(c.get('pass')) for c in s['checks'])}/{len(s['checks'])}"}

after = l1sum(a.after)
assert after['pass'] and after['stable'], f'after run not PASS: {after}'
# files
shutil.copy(f'{R}/FIX.md', f'{O}/FIX.md')
import re
open(f'{O}/DIFF.patch','w').write(re.sub(r'(?m)^\+\+\+ (twin_fix|staged_twin_tmp|twin)/', '+++ staged_twin/', open(f'{R}/staged_twin_tmp.DIFF.patch').read()))
shutil.copytree(f'{R}/staged_twin_tmp', f'{O}/staged_twin')
if os.path.exists(f'{R}/ops.json'): shutil.copy(f'{R}/ops.json', f'{O}/check_ops.json')
shutil.copy(f'{R}/{a.goal}', f'{O}/goal_used.json'); goal_files = ['goal_used.json']
for n in a.npy:
    shutil.copy(f'{R}/{n}', f'{O}/{os.path.basename(n)}'); goal_files.append(os.path.basename(n))
for run in [a.after] + a.extra:
    for f in ('level1/level1_result.json', 'start/measure_start.json'):
        src = f'{R}/{run}/{f}'
        if os.path.exists(src):
            dst = f"{O}/results/{'after' if run == a.after else run}/{f}"
            os.makedirs(os.path.dirname(dst), exist_ok=True); shutil.copy(src, dst)
changed = [f'staged_twin/{f}' for f in sorted(os.listdir(f'{O}/staged_twin'))]
V = {'scene': a.sid, 'rss_scene_id': a.sid, 'agent': 'tri2', 'schema': 'm34-verify/1-compatible'}
if a.isaac:
    shutil.copytree(f'{R}/{a.isaac}', f'{O}/staged_isaac', symlinks=False)
    changed.append('staged_isaac/scene.usda')
    ic = json.load(open(f'{O}/staged_isaac/isaac_check.json')) if os.path.exists(f'{O}/staged_isaac/isaac_check.json') else {}
    V['isaac_check'] = {'ok': ic.get('ok', ic.get('mechanisms_ok')), 'tolerance': ic.get('tolerance')}
    V['scene_usda_md5'] = md5(f'{O}/staged_isaac/scene.usda', 32)
else:
    V['scene_usda_md5'] = md5(f'{R}/isaac/scene.usda', 32)
V['base_scene_usda_md5'] = md5(f'{R}/isaac/scene.usda', 32)
V['base_twin_scene_sha256'] = hashlib.sha256(open(f'{R}/twin/scene.py', 'rb').read()).hexdigest()
V['base_twin_task_md5'] = md5(f'{R}/twin/task.json', 32)
V['scene_changed'] = V['scene_usda_md5'] != V['base_scene_usda_md5'] or os.path.exists(f'{O}/staged_twin/scene.py')
V['changed_files'] = changed; V['goal_files'] = goal_files
V['level1'] = after; V['L1_after'] = after; V['start_after'] = stsum(a.after)
V['extra_evidence'] = {r: {'level1': l1sum(r), 'start': stsum(r)} for r in a.extra}
lib = {'doab_eval': md5(f'{TK}/doab_eval.py'), 'level1': md5(f'{TK}/level1.py'),
       'measure_start': md5(f'{TK}/measure_start.py'), 'twin_info': md5(f'{TK}/twin_info.py')}
if a.usd_export_md5: lib['usd_export'] = a.usd_export_md5
V['library_md5'] = lib
V['evaluator'] = {'doab_eval_md5': lib['doab_eval'], 'level1_md5': lib['level1'], 'measure_start_md5': lib['measure_start']}
V['how'] = V['note'] = a.note
V['verdict'] = 'PASS'
json.dump(V, open(f'{O}/VERIFY.json', 'w'), indent=1)
ts = datetime.datetime.utcnow().strftime('%Y-%m-%dT%H:%MZ')
open(f'{O}/ACCEPTED', 'w').write(f"ACCEPTED {ts} tri2: {a.note}; L1 {after['checks']} stable ({after['run']}, bundle {after['bundle']})\n")
print(name, after['checks'], after['run'], 'changed', changed)
if a.upload:
    U = f'gs://rss-frozen1000-sync/fixes_staged/{name}'
    os.rename(f'{O}/ACCEPTED', f'{O}.ACCEPTED')
    subprocess.check_call(['gsutil', '-q', '-m', 'cp', '-r', f'{O}/*', f'{U}/'])
    subprocess.check_call(['gsutil', '-q', 'cp', f'{O}.ACCEPTED', f'{U}/ACCEPTED'])  # marker last
    os.rename(f'{O}.ACCEPTED', f'{O}/ACCEPTED')
    print('uploaded', U)
