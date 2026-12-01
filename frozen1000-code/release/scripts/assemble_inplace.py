"""assemble_inplace.py S SID : Usable/<sid> + ACCEPTED film isaac + accepted goal (+twin files) -> swapped in one rename (full backup)."""
import datetime, hashlib, json, os, re, shutil, subprocess, sys, fcntl, tempfile
S, sid = sys.argv[1], sys.argv[2]
NOGOAL = '--no-goal' in sys.argv
ISTAGED = '--isaac-staged' in sys.argv
_pos = [a for a in sys.argv[1:] if not a.startswith('--')]
STAGE = _pos[2] if len(_pos) > 2 else sid
N = '/mnt/nas/Finished_Scenes/Usable_Scenes_1278'; LOG = f'{N}/RELEASE_LOG.tsv'
F = f'gs://rss-frozen1000-sync/fixes_staged/{STAGE}'; O = f'gs://rss-frozen1000-sync/film_reexport/out/{sid}'
lk = open(f'{S}/.release.lock', 'w'); fcntl.flock(lk, fcntl.LOCK_EX)
import os as _osh
if _osh.path.exists('/tmp/claude-1001/-/c7cbb294-f4ea-48b2-8784-be09b3873a5b/scratchpad/release/HOLD_ALL'): print('HOLD_ALL: deploy window, no NAS writes'); raise SystemExit(3)
KIT = False
if len(_pos) <= 2:  # no STAGE given: a fixer-kit bundle in out/<sid>/ names its fixes_staged dir in VERIFY 'base'
    _ov0 = json.loads(subprocess.run(['gcloud', 'storage', 'cat', f'{O}/VERIFY.json'], capture_output=True, text=True).stdout or '{}'); _ob = str(_ov0.get('base') or '')
    if _ov0.get('base_fixes_staged_dir') and _ov0.get('bundle_scene_usda_md5'): _ob = 'fixes_staged/' + str(_ov0['base_fixes_staged_dir'])  # film kit 67b29ec7 fields
    if 'fixes_staged/' in _ob and (_ov0.get('scene_usda_md5') or _ov0.get('bundle_scene_usda_md5')):  # kit bundles only (plain film overlays have neither)
        _ks = _ob.split('fixes_staged/', 1)[1].strip('/').split('/')[0]
        if _ks: STAGE = _ks; F = f'gs://rss-frozen1000-sync/fixes_staged/{STAGE}'; KIT = True
        if KIT and subprocess.run(['gcloud', 'storage', 'ls', f'{F}/goal_used.json'], capture_output=True).returncode != 0: NOGOAL = True
def _twinrel(p):
    parts = p.split('/')
    for i, x in enumerate(parts):
        if x.startswith('twin') or x == 'staged_twin': return 'twin/' + '/'.join(parts[i+1:])
    return None
def die(m): print('HOLD PAIR', sid, m); sys.exit(2)
sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest(); md5 = lambda p: hashlib.md5(open(p, 'rb').read()).hexdigest()
import sys as _sys_nv, os as _os_nv; _sys_nv.path.insert(0, _os_nv.path.dirname(_os_nv.path.abspath(__file__))); import nasverify as _nv; _nv.install(globals())  # server-side (O_DIRECT) verify of NAS writes, coordinator 2026-11-21
d = f'{N}/{sid}'; tmp = d + '.new_tmp'
if not os.path.isdir(d) or os.path.exists(tmp): die('scene missing or tmp exists')
TAG = next(t for t in ('.pre_pair_20261114', '.pre_pair2_20261114', '.pre_pair3_20261114') if not os.path.exists(d + t))
gls = lambda p: subprocess.run(['gcloud', 'storage', 'ls', p], capture_output=True).returncode == 0
if gls(f'{F}/HOLD') or (not ISTAGED and gls(f'{O}/HOLD')): die('HOLD present')
st = tempfile.mkdtemp(prefix='ap_', dir=S)
def get(*a, dest=st):
    os.makedirs(dest, exist_ok=True); return subprocess.run(['gcloud', 'storage', 'cp', '-r', '-q', *a, dest + '/'], capture_output=True).returncode == 0
if not get(f'{F}/VERIFY.json', f'{F}/ACCEPTED'): die('fix download (ACCEPTED missing?)')
if not NOGOAL and not get(f'{F}/goal_used.json'): die('goal_used.json missing')
get(f'{F}/results'); get(f'{F}/DIFF.patch'); get(f'{F}/staged_twin')
for x in subprocess.run(['gcloud', 'storage', 'ls', f'{F}/'], capture_output=True, text=True).stdout.split():
    if x.endswith('.npy'): get(x)
if ISTAGED:
    if not get(f'{F}/staged_isaac', dest=f'{st}/film'): die('staged_isaac download')
    os.rename(f'{st}/film/staged_isaac', f'{st}/film/isaac')
elif not get(f'{O}/isaac', f'{O}/VERIFY.json', f'{O}/ACCEPTED', dest=f'{st}/film'): die('film download')
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import safeguard as _sg
fv = json.load(open(f'{st}/VERIFY.json')); ov = {} if ISTAGED else json.load(open(f'{st}/film/VERIFY.json'))
if fv.get('verdict') != 'PASS' or not open(f'{st}/ACCEPTED').read().strip(): die('goal VERIFY/ACCEPTED')
if _sg.check(sid, STAGE if STAGE != sid else None, fv): die(_sg.check(sid, STAGE if STAGE != sid else None, fv))
if not ISTAGED and (ov.get('verdict') != 'PASS' or not open(f'{st}/film/ACCEPTED').read().strip()): die('film VERIFY/ACCEPTED')
if not ISTAGED:
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)));
    import l1bug as _l1bug
    _lb = _l1bug.check(sid, open(f'{st}/film/ACCEPTED').read(), ov)
    L1BUG_PENDING = _lb  # decided after goal files are known (standing rule: fixer evidence a-d)
else:
    L1BUG_PENDING = None
if not ISTAGED and not any(p in json.dumps(ov.get('export_settings') or {}) for p in ['cf4c0f97'] + open(f'{S}/film_pipe_ok.txt').read().split()): die('film pipe not approved')
if not ISTAGED:
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)));
    import pipecheck as _pc
    if _pc.check(ov.get('export_settings')): die(_pc.check(ov.get('export_settings')))
fmd5 = md5(f'{st}/film/isaac/scene.usda')
if STAGE.endswith('__moduli') and os.path.exists(f'{S}/moduli_pause'):  # coordinator 2026-11-17: pause holds OLD-kit moduli only; kit v11 bundles may release
    _k = ov.get('kit') if isinstance(ov.get('kit'), dict) else {}; _l = ov.get('level1') if isinstance(ov.get('level1'), dict) else {}; _rp = _l.get('repeats')
    _v11 = (str(_k.get('md5', '')).startswith(tuple(open(f'{S}/kit_v11_required').read().split() or ['e2a158e8'])) and str(_l.get('invocation', '')).startswith('orch l1direct')
            and isinstance(_rp, list) and len(_rp) >= 3 and all(isinstance(x, dict) and x.get('pass') is True for x in _rp))
    if not _v11: die('moduli rollout paused for old-kit bundles (needs a kit_v11_required (e2a158e8) publish): release/moduli_pause')
if not ISTAGED and isinstance(ov.get('kit'), dict) and os.path.exists(f'{S}/kit_v11_required'):  # coordinator: after deploy window 1 only kit v11 is accepted
    _req = open(f'{S}/kit_v11_required').read().split() or ['93d1bf99']
    if not str(ov['kit'].get('md5', '')).startswith(tuple(_req)): die(f"kit {str(ov['kit'].get('md5'))[:8]} is not the required toolkit {_req[0][:8]} (v11 LATEST)")
    import kitcut as _kc; _kcm = _kc.check(ov['kit'].get('md5'), open(f'{st}/film/ACCEPTED').read(), ov)
    if _kcm: die(_kcm)
    _reps = (ov.get('level1') or {}).get('repeats') if isinstance(ov.get('level1'), dict) else None
    if not isinstance(_reps, list) or len(_reps) < 3: die(f'kit v11 needs VERIFY level1.repeats with 3 runs (got {len(_reps) if isinstance(_reps, list) else None})')
    if not all(isinstance(r, dict) and r.get('pass') is True for r in _reps): die('kit v11 level1.repeats: not all runs PASS')
    if not str((ov.get('level1') or {}).get('invocation', '')).startswith('orch l1direct'): die('kit v11: level1.invocation does not start with \'orch l1direct\'')
if not ISTAGED:  # coordinator 2026-11-20: no-kit film bundles need a per-sid+md5 allowlist entry
    import nokit as _nk; _nkm = _nk.check(S, sid, ov, fmd5)
    if _nkm: die(_nkm)
_bm = (ov.get('scene_usda_md5') or ov.get('bundle_scene_usda_md5')) if not ISTAGED else None
if _bm and _bm != fmd5: die(f"film VERIFY bundle scene_usda_md5 {_bm[:8]} != bundle {fmd5[:8]}")
if ISTAGED:
    _filmrel = any(l.split('\t')[1] == sid and l.split('\t')[2].startswith('FILM') for l in open(LOG).read().splitlines()[1:] if l.count('\t') >= 2)
    if _filmrel and md5(f'{d}/isaac/scene.usda') != fmd5: die('scene has a FILM release and staged_isaac differs: needs FIX+FILM (film re-export from fixed twin)')
_frg = str(((ov.get('export_settings') or {}).get('env') or {}).get('FR_L1_GOAL', '') or ov.get('FR_L1_GOAL') or '').rstrip('/')
_fg = ov.get('fr_l1_goal') if isinstance(ov.get('fr_l1_goal'), dict) else {}; _lw = ov.get('l1_with_fixer_goal') if isinstance(ov.get('l1_with_fixer_goal'), dict) else {}
_kit_goal_ok = (not ISTAGED and not NOGOAL and bool(_fg.get('md5')) and os.path.exists(f'{st}/goal_used.json') and _fg['md5'] == md5(f'{st}/goal_used.json')
                and _lw.get('goal_md5') == _fg['md5'] and _lw.get('bundle_scene_usda_md5') == fmd5 and ((_lw.get('result') or {}).get('reexport') or {}).get('pass') is True)
_film_goal_ok = _kit_goal_ok or (not ISTAGED and (_frg == f'{F}/goal_used.json' or _frg.endswith(f'fixes_staged/{STAGE}/goal_used.json'))
                 and ((ov.get('level1') or {}).get('reexport') or {}).get('pass') is True)
if (ISTAGED and fv.get('scene_usda_md5') and fv['scene_usda_md5'] != fmd5) or (not NOGOAL and fv.get('scene_usda_md5') != fmd5 and not _film_goal_ok): die(f'goal VERIFY scene_usda_md5 {str(fv.get("scene_usda_md5"))[:8]} != film {fmd5[:8]}')
twin_sp = f'{st}/staged_twin/scene.py' if os.path.exists(f'{st}/staged_twin/scene.py') else f'{d}/twin/scene.py'
if not ISTAGED and ov.get('base_twin_scene_sha256') != sha(twin_sp): die('film base != twin scene.py')
files = []
if os.path.exists(f'{st}/DIFF.patch'):
    pass  # empty DIFF ok only if no staged twin file differs from NAS (checked below)
    for ch in re.split(r'(?m)^(?=--- )', open(f'{st}/DIFF.patch').read()):
        m = re.search(r'(?m)^\+\+\+ (\S+)', ch)
        if not m: continue
        if '/isaac/' in '/' + m.group(1): continue  # isaac/ replaced wholesale (film out or staged_isaac)
        if m.group(1).split('/')[-1] in ('goal_used.json',): continue  # handled by the goal step
        rel = _twinrel(m.group(1))
        if not rel: die('DIFF entry not a twin path ' + m.group(1))
        sp = f'{st}/staged_twin/{rel[5:]}'
        if not os.path.exists(sp): die('DIFF file not staged ' + rel)
        if os.path.exists(f'{d}/{rel}') and sha(f'{d}/{rel}') == sha(sp): continue  # already live on NAS (earlier release of the same fix): nothing to patch or write
        b = f'{st}/b{len(files)}'
        if os.path.exists(f'{d}/{rel}'): shutil.copyfile(f'{d}/{rel}', b)
        elif re.search(r'(?m)^--- /dev/null', ch) or re.search(r'(?m)^@@ -0,0 ', ch): open(b, 'w').close()  # new file created by the fix
        else: die(f'{rel}: not on NAS and DIFF hunk is not a file creation')
        pf = f'{st}/p{len(files)}'; open(pf, 'w').write(ch); o = f'{st}/o{len(files)}'
        if subprocess.run(['patch', '-s', '-o', o, b, pf], capture_output=True).returncode or sha(o) != sha(sp): die(f'{rel}: base mismatch')
        files.append(rel)
extra = []
for _x in [(_y.get('path') if isinstance(_y, dict) else _y) for _y in (fv.get('changed_files') or fv.get('changed_twin_files') or [])]:
    if not _x: continue
    _r = _twinrel(_x) if 'twin' in _x else None
    if not _r or _r in files or _r.split('/')[-1] in ('twin_info.json', 'MUJOCO_LOG.TXT'): continue
    _sp = f'{st}/staged_twin/{_r[5:]}'
    if not os.path.exists(_sp): die('changed_files entry not staged ' + _x)
    if os.path.exists(f'{d}/{_r}') and sha(f'{d}/{_r}') == sha(_sp): continue  # already live on NAS: nothing to write
    if os.path.exists(f'{d}/{_r}') and _r.endswith(('.py', '.json', '.md')): die(f'{_r} is a text file changed but not in DIFF.patch')
    extra.append(_r)
if os.path.isdir(f'{st}/staged_twin'):
    for f in os.listdir(f'{st}/staged_twin'):
        sp = f'{st}/staged_twin/{f}'
        if os.path.isfile(sp) and f'twin/{f}' not in files and f'twin/{f}' not in extra and f not in ('twin_info.json', 'MUJOCO_LOG.TXT'):
            if not os.path.exists(f'{d}/twin/{f}') or sha(sp) != sha(f'{d}/twin/{f}'): die(f'staged twin/{f} differs from NAS but is not in DIFF.patch (refuse: fix the DIFF)')
need = set(); GOAL_REPLACE = []
if NOGOAL: goal_json = None
def walk(x):
    if isinstance(x, dict): [walk(y) for y in x.values()]
    elif isinstance(x, list): [walk(y) for y in x]
    elif isinstance(x, str) and x.endswith('.npy'): need.add(x)
npys = {}
if not NOGOAL: walk(json.load(open(f'{st}/goal_used.json')))
for n in need:
    h = [os.path.join(dp, n) for dp, dn, fn in os.walk(st) if n in fn and '/film' not in dp]
    if '/' in n or not h: die('goal npy missing ' + n)
    npys[n] = h[0]
_c = [os.path.join(dp, 'level1_result.json') for dp, dn, fn in os.walk(f'{st}/results') if 'level1_result.json' in fn] if os.path.isdir(f'{st}/results') else []
l1 = next((c for c in _c if '/after/' in c), _c[0] if _c else None)
if not NOGOAL and (not l1 or json.load(open(l1)).get('pass') is not True): die('goal level1_result not pass')
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import integrity as _ig  # USER-approved integrity gate 2026-11-20
_igb = _ig.route_check(sid, d, f'{st}/staged_twin/task.json', None if NOGOAL else f'{st}/goal_used.json', f'{st}/results', f'{st}/film/isaac/manifest.json')
if _igb: die('INTEGRITY: ' + '; '.join(_igb)[:500])
if L1BUG_PENDING:
    _miss = ['no goal (pair route without goal)'] if NOGOAL else _l1bug.fixer_evidence(fv, fmd5, f'{st}/goal_used.json', npys)
    if _miss: die(L1BUG_PENDING + ' | fixer evidence short: ' + '; '.join(_miss))
    _L1X = True
def _l1x_record():  # only after a successful pair release
    if not L1BUG_PENDING: return
    _xf = f'{S}/l1bug_exempt.txt'
    with open(_xf, 'a') as _f: _f.write(f'{sid}\t{F}/VERIFY.json\t{datetime.datetime.utcnow().strftime("%Y-%m-%dT%H:%MZ")}\n')
    with open(f'{S}/HOLD_NOTES.txt', 'a') as _f: _f.write(f'{datetime.datetime.utcnow().strftime("%Y-%m-%dT%H:%M:%SZ")} L1BUG EXEMPT {sid} (standing rule a-d met): evidence {F}/VERIFY.json; bundle {fmd5[:8]}; goal + {len(npys)} npy md5 = staged\n')
for rel in ([] if NOGOAL else ['level1/doability/goal.json'] + [f'level1/doability/{n}' for n in npys]):
    if os.path.exists(f'{d}/{rel}'):
        # coordinator 2026-11-15: a kit bundle may replace the existing goal only if (a) new goal == out/ VERIFY FR_L1_GOAL,
        # (b) its L1 PASS ran on exactly this bundle (out/ VERIFY scene_usda_md5 == bundle, level1.reexport.pass), (c) base = ACCEPTED fixes_staged dir.
        _src_rel = f'{st}/goal_used.json' if rel.endswith('goal.json') else npys.get(rel.split('/')[-1])
        if _src_rel and sha(_src_rel) == sha(f'{d}/{rel}'): continue  # identical file already on NAS: no replacement
        _kg_a = _frg.endswith(f'fixes_staged/{STAGE}/goal_used.json') or _kit_goal_ok
        _kg_b = _bm == fmd5 and (((ov.get('level1') or {}).get('reexport') or {}).get('pass') is True or _kit_goal_ok)
        _kg_c = KIT and open(f'{st}/ACCEPTED').read().strip() != ''
        # per-case coordinator OK (2026-11-16): kitgoal_once must name this scene id; no standing switch
        _kg_armed = os.path.exists(f'{S}/kitgoal_once') and sid in open(f'{S}/kitgoal_once').read().split()
        if not (_kg_a and _kg_b and _kg_c): die(f'{rel} exists (second goal: handle by hand; kit replace a={_kg_a} b={_kg_b} c={_kg_c})')
        if not _kg_armed: die(f'{rel} exists: GOAL_REPLACE needs coordinator OK (a-c met; arm kitgoal_once with {sid})')
        GOAL_REPLACE.append(rel)
def cp(a, b):
    shutil.copyfile(a, b); shutil.copystat(a, b)
    if os.path.getsize(a) != os.path.getsize(b): die('copy size ' + b)
DELTA = os.path.exists(f'{S}/delta_on') or os.environ.get('RELEASE_DELTA') == '1'
if GOAL_REPLACE:
    DELTA = True  # the old goal is backed up through the delta backup
    _ko = [x for x in open(f'{S}/kitgoal_once').read().split() if x != sid]  # one-shot per scene: consume only this sid
    open(f'{S}/kitgoal_once.used_{sid}', 'w').write(sid + '\n')
    if _ko: open(f'{S}/kitgoal_once.tmp', 'w').write('\n'.join(_ko) + '\n'); os.replace(f'{S}/kitgoal_once.tmp', f'{S}/kitgoal_once')
    else: os.rename(f'{S}/kitgoal_once', f'{S}/kitgoal_once.emptied_{sid}')
    _old_goal_sha = {r_: sha(f'{d}/{r_}') for r_ in GOAL_REPLACE}
if not DELTA and os.path.exists(f'{S}/delta_once'):  # one-shot test trigger, consumed under the release lock
    os.rename(f'{S}/delta_once', f'{S}/delta_once.used_{sid}'); DELTA = True
_dsum = None
if DELTA:  # delta release: only differing files are written; replaced/removed files moved into the delta backup
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import delta as _delta
    _ov = {}
    for dp, dn, fn in os.walk(f'{st}/film/isaac'):
        for f in fn: _ov['isaac/' + os.path.relpath(os.path.join(dp, f), f'{st}/film/isaac')] = os.path.join(dp, f)
    for rel in files + extra: _ov[rel] = f'{st}/staged_twin/{rel[5:]}'
    if not NOGOAL:
        _ov['level1/doability/goal.json'] = f'{st}/goal_used.json'
        for n, p in npys.items(): _ov[f'level1/doability/{n}'] = p
        _ov['level1/doability/level1/level1_result.json'] = l1
    _pl = _delta.plan(d, _ov, remove_under=('isaac',))
    _delta.apply(d, _ov, d + TAG, _pl, 'PAIR', die); _dsum = _delta.summary(_pl)
    if md5(f'{d}/isaac/scene.usda') != fmd5: die('post-delta verify scene.usda')
else:
    for dp, dn, fn in os.walk(d):
        rel = os.path.relpath(dp, d)
        if rel == 'isaac' or rel.startswith('isaac/'): continue
        od = tmp if rel == '.' else f'{tmp}/{rel}'; os.makedirs(od, exist_ok=True)
        for f in fn: cp(f'{dp}/{f}', f'{od}/{f}')
    shutil.copytree(f'{st}/film/isaac', f'{tmp}/isaac')
    for rel in files + extra:
        os.makedirs(os.path.dirname(f'{tmp}/{rel}'), exist_ok=True); shutil.copyfile(f'{st}/staged_twin/{rel[5:]}', f'{tmp}/{rel}')
    if not NOGOAL:
        os.makedirs(f'{tmp}/level1/doability/level1', exist_ok=True)
        shutil.copyfile(f'{st}/goal_used.json', f'{tmp}/level1/doability/goal.json')
        for n, p in npys.items(): shutil.copyfile(p, f'{tmp}/level1/doability/{n}')
        shutil.copyfile(l1, f'{tmp}/level1/doability/level1/level1_result.json')
    if md5(f'{tmp}/isaac/scene.usda') != fmd5: die('tmp verify (tmp left)')
    os.rename(d, d + TAG); os.rename(tmp, d)
row = [datetime.datetime.now().astimezone().isoformat(timespec='seconds'), sid, ('FIX (twin+staged isaac, bucket)' if ISTAGED else 'FIX+FILM (twin+isaac)') if NOGOAL else 'FILM+GOAL (pair)', ','.join(files + extra + ['isaac/*'] + ([] if NOGOAL else ['level1/doability/*'])), f'isaac/scene.usda md5 {fmd5}' + ('' if NOGOAL else f';goal md5 {md5(d + "/level1/doability/goal.json")}') + (f' [{_dsum}]' if _dsum else ''), d + TAG]
_rows = ['\t'.join(row)]
if GOAL_REPLACE:
    _rows.append('\t'.join([row[0], sid, 'GOAL_REPLACED', f'kit bundle goal replaced (FR_L1_GOAL {STAGE}; L1 pass on {fmd5[:8]})',
                            ';'.join(f'{r_}:{_old_goal_sha[r_]}->{sha(d + "/" + r_)}' for r_ in GOAL_REPLACE), d + TAG]))
lo = open(LOG, newline='').read(); open(LOG + '.tmp_release', 'w', newline='').write(lo + '\n'.join(_rows) + '\n'); os.replace(LOG + '.tmp_release', LOG)
if not ISTAGED: open(f'{S}/released_film.txt', 'a').write(sid + '\n')
open(f'{S}/released.txt', 'a').write(sid + '\n')
_wf = f'{S}/pair_wait.json'
if os.path.exists(_wf):
    _w = json.load(open(_wf)); _w.pop(sid, None); json.dump(_w, open(_wf, 'w'))
if not NOGOAL: open(f'{S}/released_goal.txt', 'a').write(sid + '\n')
if not ISTAGED: os.makedirs(f'{S}/film_acc', exist_ok=True); open(f'{S}/film_acc/{sid}', 'w').write(open(f'{st}/film/ACCEPTED').read())
if STAGE.endswith('__moduli'):  # standing rule (coordinator 2026-11-17): every moduli release gets an l1rs re-score row
    try:
        _I = '/tmp/claude-1001/-/c7cbb294-f4ea-48b2-8784-be09b3873a5b/scratchpad/l1rs/inject.tsv'
        with open(_I + '.lock', 'w') as _il:
            fcntl.flock(_il, fcntl.LOCK_EX)
            with open(_I, 'a') as _f: _f.write(f'{sid}\tmoduli kit v11 release (bundle {fmd5[:8]}; auto, release route): re-score on the released bundle\n')
    except Exception as _e: print('WARN inject row not written:', _e)
import subprocess as _spx; _spx.Popen(['nice','-n','19','python3','-I','/tmp/claude-1001/-/c7cbb294-f4ea-48b2-8784-be09b3873a5b/scratchpad/release/scripts/release_index.py','/tmp/claude-1001/-/c7cbb294-f4ea-48b2-8784-be09b3873a5b/scratchpad/release','--sid',sid], stdout=open('/tmp/claude-1001/-/c7cbb294-f4ea-48b2-8784-be09b3873a5b/scratchpad/release/release_index_hook.log','a'), start_new_session=True)  # release index (l2op), append-only
_l1x_record(); shutil.rmtree(st, ignore_errors=True); print('RELEASED PAIR', sid, 'film', fmd5[:8], 'goal +', len(npys), 'npy', files)
