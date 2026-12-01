#!/usr/bin/env python3
"""stage.py <res_dir> <sid> <jobid> <base> <how> [--twin]: build staging/<sid>__tri6/ from a tri6 re-verify job (l1job.sh) result.
Writes ACCEPTED, VERIFY.json, FIX.md, goal_used.json (+ goal .npy), results/{level1,level1_run2,start}/, results/run_md5/. No upload."""
import json, os, shutil, sys, time, glob
res, sid, job, base, how = sys.argv[1:6]
B = 'gs://rss-frozen1000-sync'
out = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'staging', f'{sid}__tri6')
shutil.rmtree(out, ignore_errors=True); os.makedirs(out + '/results')
md5 = {}
for line in open(f'{res}/input_md5.txt'):
    h, p = line.split(None, 1); md5[p.strip()] = h
tk = {}
for line in open(f'{res}/toolkit_md5.txt'):
    h, p = line.split(None, 1); tk[os.path.basename(p.strip())] = h
goal_files = {os.path.basename(p): h for p, h in md5.items() if p.startswith('goal/')}
goal_files['goal_used.json'] = goal_files.pop('goal.json')
src_job = os.path.join(os.path.dirname(os.path.abspath(__file__)), job, job)
shutil.copy(f'{src_job}/goal/goal.json', f'{out}/goal_used.json')
for f in glob.glob(f'{src_job}/goal/*.npy'):
    shutil.copy(f, out)
runs = sorted(glob.glob(f'{res}/level1_*/level1_result.json'))
R = [json.load(open(r)) for r in runs]
st = json.load(open(f'{res}/start/measure_start.json'))
for i, r in enumerate(runs):
    d = f'{out}/results/level1' + ('' if i == 0 else f'_run{i+1}'); os.makedirs(d); shutil.copy(r, d)
os.makedirs(f'{out}/results/start'); shutil.copy(f'{res}/start/measure_start.json', f'{out}/results/start/')
os.makedirs(f'{out}/results/run_md5'); [shutil.copy(f'{res}/{f}', f'{out}/results/run_md5/') for f in ('input_md5.txt', 'toolkit_md5.txt', 'rc.txt')]
def summ(r):
    ch = r.get('checks', [])
    return {'pass': r.get('pass'), 'checks_pass': r.get('checks_pass'), 'stable': r.get('stable'), 'deformable_goal_ok': r.get('deformable_goal_ok'),
            'checks': f"{sum(1 for c in ch if c.get('pass'))}/{len(ch)}", 'failing': [c['check'] for c in ch if not c.get('pass')],
            'joint_breaks': r.get('joint_breaks'), 'unmeasurable': r.get('unmeasurable'), 'error': r.get('error')}
hold = [c for c in st.get('checks', []) if c.get('pass')]
usda = md5.get('bundle/scene.usda')
ok = all(r.get('pass') and r.get('stable') for r in R) and len(R) >= 2 and not (st.get('checks_pass'))
V = {'scene': sid, 'agent': 'tri6', 'schema': 'm34-verify/1-compatible', 'date': time.strftime('%Y-%m-%dT%H:%MZ', time.gmtime()),
     'base': base, 'scene_usda_md5': usda, 'scene_changed': False, 'changed_files': [],
     'other_input_md5': {p: h for p, h in md5.items() if not p.startswith('goal/') and p != 'bundle/scene.usda'},
     'goal_md5': goal_files['goal_used.json'], 'goal_files': goal_files,
     'goal_files_md5_source': f'md5sum in the run\'s own dir ({B}/jobpool/out/tri6/{job}/out.tgz input_md5.txt; goal/goal.json staged as goal_used.json)',
     'level1': dict(summ(R[0]), verdict_line='GOAL VALID' if ok else 'NOT VALID', run=job, runs=len(R), all_runs=[summ(r) for r in R]),
     'start': {'stable': st.get('stable'), 'checks_pass_at_start': st.get('checks_pass'),
               'goal_checks_holding_at_start': f"{len(hold)}/{len(st.get('checks', []))}"},
     'evaluator': {'level1_md5': tk.get('level1.py'), 'doab_eval_md5': tk.get('doab_eval.py'), 'measure_start_md5': tk.get('measure_start.py'),
                   'note': 'LIVE toolkit on the pool runner (rss-pool-*), md5s recorded in results/run_md5/toolkit_md5.txt'},
     'job': {'id': job, 'out': f'{B}/jobpool/out/tri6/{job}/'}, 'how': how, 'verdict': 'PASS' if ok else 'FAIL'}
V['L1_after'] = V['level1']
json.dump(V, open(f'{out}/VERIFY.json', 'w'), indent=1)
open(f'{out}/FIX.md', 'w').write(f"# {sid} (tri6, {V['date']})\n{how}\n\nBase: {base}\nscene.usda md5 {usda}; goal_used.json md5 {V['goal_md5']}.\n"
    f"L1 (live level1 {tk.get('level1.py','?')[:8]} / doab_eval {tk.get('doab_eval.py','?')[:8]}), job {job}: "
    + '; '.join(f"run {i+1} {summ(r)['checks']} pass={r.get('pass')} stable={r.get('stable')}" for i, r in enumerate(R))
    + f". Start: {V['start']['goal_checks_holding_at_start']} checks hold, checks_pass={st.get('checks_pass')}, stable={st.get('stable')}.\n")
open(f'{out}/DIFF.patch', 'w').write('')
if ok:
    open(f'{out}/ACCEPTED', 'w').write(f"ACCEPTED {V['date']} tri6: {how.split('; ')[0].split(': ')[0]}; L1 {summ(R[0])['checks']} stable x{len(R)} on live level1 {tk.get('level1.py','')[:8]} doab_eval {tk.get('doab_eval.py','')[:8]} (job {job})\n")
print(out, V['verdict'], V['level1']['checks'], V['start'])
