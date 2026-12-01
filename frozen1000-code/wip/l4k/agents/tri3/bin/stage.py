#!/usr/bin/env python3
"""stage.py <sid> <jobid> <base> <how> [--twin-changed task.json,scene.py] [--l2]  -> builds work/<sid>/stage_tri3/ and uploads to fixes_staged/<sid>__tri3/"""
import json, sys, os, hashlib, shutil, subprocess, glob, datetime, argparse
ap = argparse.ArgumentParser(); ap.add_argument('sid'); ap.add_argument('job'); ap.add_argument('base'); ap.add_argument('how')
ap.add_argument('--twin-changed', default=''); ap.add_argument('--dry', action='store_true'); ap.add_argument('--fixmd', default=''); ap.add_argument('--l2only', action='store_true')
a = ap.parse_args()
W = f'/home/test/rss/agents/tri3/work/{a.sid}'; R = f'{W}/res_{a.job}'
log = [l.split() for l in open('/home/test/rss/agents/tri3/work/jobs.log') if f' {a.job} ' in l][-1]
tag = log[2]
# the run's inputs: re-extract the exact tgz that was posted
J = a.job; T = f'/tmp/tri3_jobs/{J}/{J}'
assert os.path.isdir(T), T
md5 = lambda p: hashlib.md5(open(p, 'rb').read()).hexdigest()
inp = dict(l.split()[::-1] for l in open(f'{R}/input_md5.txt'))  # path -> md5 as computed in the run dir
# verify local copy == run's inputs
for p, m in inp.items():
    assert md5(f'{T}/{p}') == m, (p, 'local copy differs from run dir')
l1 = json.load(open(f'{R}/level1/level1_result.json')); st = json.load(open(f'{R}/start/measure_start.json'))
assert l1['stable'] is True and (l1['pass'] is True or (a.l2only and l1.get('checks') == [] and l1.get('checks_pass') is None)), 'L1 not passing'
tk = {l.split()[1].split('/')[-1]: l.split()[0] for l in open(f'{R}/toolkit_md5.txt')}
assert tk['level1.py'].startswith('91b54a6f') and tk['doab_eval.py'].startswith('3bd43550'), tk
pkg = os.path.isdir(f'{T}/pkg')
usda = 'pkg/scene.usda' if pkg else 'isaac/scene.usda'; task = 'pkg/doab/task_rss.json' if pkg else 'twin/task.json'
goal_files = sorted(['goal.json'] + [os.path.basename(p) for p in glob.glob(f'{T}/*.npy')])
O = f'{W}/stage_tri3'; shutil.rmtree(O, ignore_errors=True); os.makedirs(f'{O}/results/level1'); os.makedirs(f'{O}/results/start')
shutil.copy(f'{T}/goal.json', f'{O}/goal_used.json')
for g in [x for x in goal_files if x != 'goal.json']: shutil.copy(f'{T}/{g}', f'{O}/{g}')
shutil.copy(f'{R}/level1/level1_result.json', f'{O}/results/level1/'); shutil.copy(f'{R}/start/measure_start.json', f'{O}/results/start/')
changed = [x for x in a.twin_changed.split(',') if x]
if changed:
    os.makedirs(f'{O}/staged_twin')
    for f in changed: shutil.copy(f'{T}/{"pkg/doab" if pkg else "twin"}/{f}', f'{O}/staged_twin/{f}')
def summ(d):
    ch = d.get('checks', [])
    return {"verdict_line": "GOAL VALID" if d.get('pass') else "NOT VALID", "pass": d.get('pass'), "checks_pass": d.get('checks_pass'), "stable": d.get('stable'),
            "deformable_goal_ok": d.get('deformable_goal_ok'), "checks": f"{sum(1 for c in ch if c.get('pass') is True)}/{len(ch)}",
            "failing": [c.get('check') for c in ch if c.get('pass') is not True], "joint_breaks": d.get('joint_breaks'),
            "moved": d.get('bodies_moved_over_20mm_after_settle'), "unmeasurable": d.get('unmeasurable')}
now = datetime.datetime.utcnow().strftime('%Y-%m-%dT%H:%MZ')
host = open(f'/home/test/rss/agents/tri3/work/jobs.log').read()  # noqa
v = {"scene": a.sid, "rss_scene_id": a.sid, "agent": "tri3", "schema": "m34-verify/1-compatible", "date": now,
     "base": a.base, "scene_usda_md5": inp[usda], "twin_task_md5": inp[task], "scene_changed": False,
     "changed_files": [f'staged_twin/{f}' for f in changed], "goal_md5": inp['goal.json'],
     "goal_files": {g: inp[g] for g in goal_files}, "goal_files_md5_source": f"md5sum in the run's own dir (jobpool/out/tri3/{J}/out.tgz input_md5.txt)",
     "level1": dict(summ(l1), run=J, bundle=('pkg' if pkg else 'isaac'), twin=('pkg/doab' if pkg else 'twin')), 
     "start": {"stable": st.get('stable'), "agrees": [c.get('agrees_with_holds_at_start') for c in st.get('checks', [])],
               "goal_checks_holding_at_start": f"{sum(1 for c in st.get('checks', []) if c.get('pass') is True)}/{len(st.get('checks', []))}"},
     "evaluator": {"level1_md5": tk['level1.py'][:8], "doab_eval_md5": tk['doab_eval.py'][:8], "measure_start_md5": tk.get('measure_start.py', '')[:8], "twin_info_md5": tk.get('twin_info.py', '')[:8]},
     "job": {"id": J, "input_tgz_md5": log[4], "out": f"gs://rss-frozen1000-sync/jobpool/out/tri3/{J}/"},
     "how": a.how, "verdict": ("L2-ONLY (no Level 1 checks; goal stable; level1 reports pass=false/checks_pass=null by design for 0 checks)" if a.l2only else "PASS")}
v["L1_after"] = v["level1"]
json.dump(v, open(f'{O}/VERIFY.json', 'w'), indent=1)
open(f'{O}/ACCEPTED', 'w').write(f"ACCEPTED {now} tri3: {a.how}; L1 {v['level1']['checks']} stable (job {J}, live level1 {tk['level1.py'][:8]} doab_eval {tk['doab_eval.py'][:8]}, scene.usda {inp[usda][:8]})\n")
open(f'{O}/FIX.md', 'w').write(f"# {a.sid}: tri3 {now}\n{a.how}\n\n{a.fixmd}\n\nBase: {a.base}\nVerified: job {J} (L1 + measure_start, live graders), see VERIFY.json.\n")
print(open(f'{O}/ACCEPTED').read())
if not a.dry:
    subprocess.check_call(['gsutil', '-q', '-m', 'cp', '-r', f'{O}/*', f'gs://rss-frozen1000-sync/fixes_staged/{a.sid}__tri3/'])
    print('uploaded', f'gs://rss-frozen1000-sync/fixes_staged/{a.sid}__tri3/')
