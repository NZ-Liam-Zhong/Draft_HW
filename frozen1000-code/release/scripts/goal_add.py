"""goal_add.py S PLAN.tsv [--apply]: batch goal ADD from lastgoal_map (prepared 2026-11-18; runs ONLY after the user's OK via the coordinator).
For each plan row (sid, goal_url, goal_md5, npy names): under the release lock, re-check the gates (NAS has no level1/doability/goal.json;
NAS isaac/scene.usda md5 == the validated bundle md5; downloaded goal md5 == goal_md5; every referenced npy present), then write the goal +
npy via a delta backup (adds only, nothing replaced or removed) and log one ('GOAL_ADD (lastgoal, eval package additive)' if row.get('target') else 'GOAL_ADD (lastgoal)') RELEASE_LOG row. Without --apply: dry-run."""
import csv, datetime, fcntl, hashlib, json, os, re, shutil, subprocess, sys, tempfile
S, PLAN = sys.argv[1], sys.argv[2]; APPLY = '--apply' in sys.argv
N = '/mnt/nas/Finished_Scenes/Usable_Scenes_1278'; LOG = f'{N}/RELEASE_LOG.tsv'
lk = open(f'{S}/.release.lock', 'w'); fcntl.flock(lk, fcntl.LOCK_EX)
if os.path.exists(f'{S}/HOLD_ALL'): print('HOLD_ALL: deploy window, no NAS writes'); raise SystemExit(3)
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import delta as _delta
md5 = lambda p: hashlib.md5(open(p, 'rb').read()).hexdigest()
import sys as _sys_nv, os as _os_nv; _sys_nv.path.insert(0, _os_nv.path.dirname(_os_nv.path.abspath(__file__))); import nasverify as _nv; _nv.install(globals())  # server-side (O_DIRECT) verify of NAS writes, coordinator 2026-11-21
fr = {r['scene_id']: r['path'].rstrip('/') for r in csv.DictReader(open(f'{N}/FROZEN1000_PATHS.csv'))}
res = {'added': 0, 'held': 0}; out = []
for row in csv.DictReader(open(PLAN), delimiter='\t'):
    sid = row['sid']; d = fr.get(sid) or f'{N}/{sid}'; why = None
    if row.get('plan') != 'ADD': continue
    _bl = open(f'{S}/block_prefix.txt').read().split(); _hh = open(f'{S}/hard_hold.txt').read().split() if os.path.exists(f'{S}/hard_hold.txt') else []
    _core = sid.split('__', 1)[-1]
    if any(sid.startswith(x) or _core.startswith(x) for x in _bl): why = 'block_prefix (do-not-release)'
    elif sid in _hh or _core in _hh: why = 'hard_hold (wait for coordinator)'
    _tgt = row.get('target') or 'level1/doability/goal.json'; _gdir = os.path.dirname(_tgt)  # eval packages: doab/<source basename>
    _names = [n for n in row['npy'].split(';') if n]
    if not why and any(os.path.exists(f'{d}/{t}') for t in [_tgt] + [f'{_gdir}/{n}' for n in _names]): why = 'target exists (strictly additive: no overwrite)'
    _usda = f'{d}/isaac/scene.usda' if os.path.isfile(f'{d}/isaac/scene.usda') else f'{d}/scene.usda'
    if not why and md5(_usda) != row['bundle_md5']: why = 'NAS usda changed since plan'
    st = tempfile.mkdtemp(prefix='ga_', dir=S)
    if not why:
        base = row['goal_url'].rsplit('/', 1)[0]; names = [n for n in row['npy'].split(';') if n]
        if subprocess.run(['gcloud', 'storage', 'cp', '-q', row['goal_url']] + [f'{base}/{n}' for n in names] + [st + '/'], capture_output=True).returncode: why = 'download failed'
        elif md5(f"{st}/{row['goal_url'].rsplit('/', 1)[1]}") != row['goal_md5']: why = 'goal md5 mismatch'
        elif any(not os.path.exists(f'{st}/{n}') for n in names): why = 'npy missing'
    if why: res['held'] += 1; out.append(f'{sid}\tHELD\t{why}'); shutil.rmtree(st, ignore_errors=True); continue
    ov = {_tgt: f"{st}/{row['goal_url'].rsplit('/', 1)[1]}"}
    for n in _names: ov[f'{_gdir}/{n}'] = f'{st}/{n}'
    pl = _delta.plan(d, ov)
    if pl['replaced'] or pl['removed']: res['held'] += 1; out.append(f'{sid}\tHELD\twould replace {pl["replaced"]}'); shutil.rmtree(st, ignore_errors=True); continue
    if APPLY:
        tag = next(t for t in ('.pre_goaladd_20261118', '.pre_goaladd2_20261118') if not os.path.exists(d + t))
        _delta.apply(d, ov, d + tag, pl, 'GOAL_ADD', lambda m: (_ for _ in ()).throw(SystemExit(m)))
        r_ = [datetime.datetime.now().astimezone().isoformat(timespec='seconds'), os.path.basename(d), ('GOAL_ADD (lastgoal, eval package additive)' if row.get('target') else 'GOAL_ADD (lastgoal)'), ','.join(sorted(ov)),
              f"goal md5 {row['goal_md5']} from {row['goal_url']}; validated on bundle {row['bundle_md5'][:8]}", d + tag]
        lo = open(LOG, newline='').read(); open(LOG + '.tmp_release', 'w', newline='').write(lo + '\t'.join(r_) + '\n'); os.replace(LOG + '.tmp_release', LOG)
    res['added'] += 1; out.append(f"{sid}\t{'ADDED' if APPLY else 'WOULD_ADD'}\t{len(ov)} file(s)"); shutil.rmtree(st, ignore_errors=True)
open(f'{S}/batch_l1status/goal_add_result{"" if APPLY else "_dryrun"}.tsv', 'w').write('\n'.join(out) + '\n')
print(('APPLIED ' if APPLY else 'DRY-RUN ') + str(res))
