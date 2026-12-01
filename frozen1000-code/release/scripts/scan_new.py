"""scan_new.py S : gate rebuilt_missing and film_reexport candidates; prints GO lines the cycle acts on."""
import csv, json, os, subprocess, sys
S = sys.argv[1]; N = '/mnt/nas/Finished_Scenes/Usable_Scenes_1278'
env = dict(os.environ, CLOUDSDK_STORAGE_PROCESS_COUNT='1', CLOUDSDK_STORAGE_THREAD_COUNT='4')
def gls(p, r=False):
    x = subprocess.run(['nice', '-n', '19', 'gcloud', 'storage', 'ls'] + (['-r'] if r else []) + [p], capture_output=True, text=True, env=env)
    return [l.strip() for l in x.stdout.splitlines() if l.strip()]
def gcat(p):
    x = subprocess.run(['nice', '-n', '19', 'gcloud', 'storage', 'cat', p], capture_output=True, text=True, env=env)
    return x.stdout if x.returncode == 0 else None
def _blocked(x):
    import os as _o
    if not _o.path.exists('/tmp/claude-1001/-/c7cbb294-f4ea-48b2-8784-be09b3873a5b/scratchpad/release/block_prefix.txt'): return False
    ps = open('/tmp/claude-1001/-/c7cbb294-f4ea-48b2-8784-be09b3873a5b/scratchpad/release/block_prefix.txt').read().split()
    core = x.split('__', 1)[-1]
    return any(core.startswith(p) or x.startswith(p) for p in ps)
def _token_issue(x, vtext):
    import os as _o
    if not _o.path.exists('/tmp/claude-1001/-/c7cbb294-f4ea-48b2-8784-be09b3873a5b/scratchpad/release/require_token.txt'): return None
    core = x.split('__', 1)[-1]
    for l in open('/tmp/claude-1001/-/c7cbb294-f4ea-48b2-8784-be09b3873a5b/scratchpad/release/require_token.txt').read().splitlines():
        if not l.strip(): continue
        pfx, tok = l.split()
        if (core.startswith(pfx) or x.startswith(pfx)) and tok not in (vtext or ''): return f'needs export after {tok} (VERIFY lacks {tok})'
    return None
done_r = set(open(f'{S}/released_rebuilds.txt').read().split()); done_f = set(open(f'{S}/released_film.txt').read().split())
print('REBUILD candidates:')
_ONLY = set(open(os.environ['SCAN_ONLY']).read().split()) if os.environ.get('SCAN_ONLY') else None
for d in ([] if _ONLY is not None else gls('gs://rss-frozen1000-sync/rebuilt_missing/')):
    fid = d.rstrip('/').split('/')[-1]
    if fid in done_r: continue
    if _blocked(fid): print(' ', fid, 'BLOCKED: do-not-release list'); continue
    if os.path.exists(f'{S}/rebuild_skip.txt') and fid in set(open(f'{S}/rebuild_skip.txt').read().split()): print(' ', fid, 'SKIP: released via fixes_staged instead (coordinator)'); continue
    t = gcat(d + 'VERIFY.json'); g = []
    if gcat(d + 'HOLD') is not None: print(' ', fid, 'HOLD file present'); continue
    if not t: print(' ', fid, 'no VERIFY.json yet'); continue
    if _token_issue(fid, t): print(' ', fid, 'HOLD:', _token_issue(fid, t)); continue
    v = json.loads(t)
    if (v.get('level1') or {}).get('verdict_line') != 'GOAL VALID': g.append(f"L1 {(v.get('level1') or {}).get('verdict_line')}")
    if (v.get('isaac_rest_check') or {}).get('verdict') != 'pass': g.append('isaac rest not pass')
    if not v.get('mechanism_required_present') or v.get('mechanism_not_modelled_reported'): g.append('mechanism not modelled')
    print(' ', fid, 'HOLD: ' + '; '.join(g) if g else 'GATES OK')
    if not g: print(f'REBUILD_GO {fid}')
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import l1bug as _l1bug
print('FILM candidates:')
fc = {r['scene']: r for r in csv.DictReader(open(os.path.expanduser('~/Desktop/frozen1000_film_reexport_status.csv')))}
# release order (coordinator 2026-11-14): 1 frozen scene NOT_VALID / outside Usable, 2 has an ACCEPTED fixes_staged item,
# 3 film re-export (CSV priority 1>2>3), 4 everything else. Ordering only; gates unchanged.
def _rank_tables():
    bad = set()
    try:
        _st = {}
        for _x in csv.DictReader(open(os.path.expanduser('~/Desktop/frozen1000_L1_STATUS.csv'))):
            _st[(_x.get('nas_path') or '').rstrip('/').split('/')[-1]] = [_x.get('l1_verdict'), _x.get('l1_run_utc') or '', _x.get('in_usable'), _x['id']]
        try:  # l1rs flips newer than the scene's l1_run_utc override the CSV verdict
            for _l in sorted(open('/tmp/claude-1001/-/c7cbb294-f4ea-48b2-8784-be09b3873a5b/scratchpad/l1rs/flips.tsv')):
                _f = _l.rstrip('\n').split('\t')
                if len(_f) >= 4 and _f[1] in _st and _f[0] > _st[_f[1]][1]: _st[_f[1]][0] = _f[3]
        except Exception: pass
        for _sid, (_v, _u, _iu, _id) in _st.items():
            if _v != 'VALID' or _iu == 'n': bad.add(_id); bad.add(_sid)
    except Exception: pass
    acc = set()
    try:
        import re as _re
        for _l in open(f'{S}/accepted_markers.txt'):
            _n = _l.strip().split('/')[-2] if _l.strip() else ''
            _n = _re.sub(r'__(tri\d+|fixer\w*|rope_\w+|eval\w*)$', '', _n); acc.add(_n)
    except Exception: pass
    return bad, acc
_BAD, _ACC = _rank_tables()
def _prio(d):
    sid = d.rstrip('/').split('/')[-1]; core = sid.split('__', 1)[-1]
    _r = fc.get(sid) or {}
    try: p = int((_r.get('priority(1=film_into,2=folded,3=rest)') or '9').strip() or 9)
    except ValueError: p = 9
    if sid in _BAD or core in _BAD: return (1, p)
    if sid in _ACC or core in _ACC: return (2, p)
    if p < 9: return (3, p)
    return (4, p)
for d in sorted(gls('gs://rss-frozen1000-sync/film_reexport/out/'), key=_prio):  # prio-1 first (stable sort keeps listing order within a prio)
    _pair = False
    sid = d.rstrip('/').split('/')[-1]
    if _ONLY is not None and sid not in _ONLY: continue
    rebase = False
    if sid in done_f:
        acc = gcat(d + 'ACCEPTED')
        prev = open(f'{S}/film_acc/{sid}').read() if os.path.exists(f'{S}/film_acc/{sid}') else None
        if acc is None or acc == prev: continue
        rebase = True
    if _blocked(sid): print(' ', sid, 'BLOCKED: do-not-release list'); continue
    r = fc.get(sid); g = []
    # fixer-kit bundle: out/<sid>/VERIFY.json 'base' names an ACCEPTED fixes_staged dir -> pair route with that staging
    _kitstage = None
    _kv = json.loads(gcat(d + 'VERIFY.json') or '{}')
    _kb = str(_kv.get('base') or '')
    if _kv.get('base_fixes_staged_dir') and _kv.get('bundle_scene_usda_md5'): _kb = 'fixes_staged/' + str(_kv['base_fixes_staged_dir'])  # film kit 67b29ec7
    if 'fixes_staged/' in _kb and (_kv.get('scene_usda_md5') or _kv.get('bundle_scene_usda_md5')):  # kit bundles record scene_usda_md5; plain film overlays (90 on 11-15) do not
        _ks = _kb.split('fixes_staged/', 1)[1].strip('/').split('/')[0]
        if _ks and subprocess.run(['gcloud', 'storage', 'ls', f'gs://rss-frozen1000-sync/fixes_staged/{_ks}/ACCEPTED'], capture_output=True, env=env).returncode == 0: _kitstage = _ks
    if _kitstage:  # kit bundles: status.json is authoritative (collector CSV may be stale)
        _st = json.loads(gcat(d + 'status.json') or '{}')
        if _st.get('scene') == sid:
            r = {'export': 'ok' if _st.get('export_ok') else f"FAIL(exit {_st.get('export_exit')})",
                 'regression?': '; '.join(_st.get('regression') or []) or ('false-pass correction' if _st.get('l1_false_pass_correction') else 'no')}
    if r is None and (gcat(d + 'SCREW') or '').startswith('ACCEPTED'):
        # screw/clamp batch is outside the collector queue: same row derivation as collect.sh, from the bundle's status.json
        _st = json.loads(gcat(d + 'status.json') or '{}')
        if _st.get('scene') == sid:
            r = {'export': 'ok' if _st.get('export_ok') else f"FAIL(exit {_st.get('export_exit')})",
                 'regression?': '; '.join(_st.get('regression') or []) or ('false-pass correction' if _st.get('l1_false_pass_correction') else 'no')}
    names = set(x[len(d):] for x in gls(d, r=True) if x.startswith(d) and not x.endswith('/') and not x.endswith(':'))
    if 'HOLD' in names: g.append('HOLD file present')
    if 'ACCEPTED' not in names: g.append('no ACCEPTED')
    if 'VERIFY.json' not in names: g.append('no VERIFY.json')
    if not {'isaac/manifest.json', 'isaac/scene.usda'} <= names: g.append('no complete isaac/ folder')
    _fixrel = any(l.split('\t')[1] == sid and l.split('\t')[2] not in ('FILM', 'MOVE', 'NOTE_DROP', 'REPOINT') and not l.split('\t')[2].startswith('FILM') for l in open(f'{N}/RELEASE_LOG.tsv').read().splitlines()[1:] if l.count('\t') >= 2)
    _fixacc = os.path.exists(f'{S}/accepted_markers.txt') and any(x.strip().split('/')[-2] == sid for x in open(f'{S}/accepted_markers.txt') if x.strip())
    if _fixrel or _fixacc or _kitstage:
        import hashlib as _hl
        _fv = json.loads(gcat(d + 'VERIFY.json') or '{}') if 'VERIFY.json' in names else {}
        if _fixrel and not _kitstage:
            _p = f'{N}/{sid}/twin/scene.py'; _cur = _hl.sha256(open(_p, 'rb').read()).hexdigest() if os.path.exists(_p) else None; _src = 'NAS (released fix)'
        else:
            _t = subprocess.run(['nice', '-n', '19', 'gcloud', 'storage', 'cat', f'gs://rss-frozen1000-sync/fixes_staged/{_kitstage or sid}/staged_twin/scene.py'], capture_output=True, env=env)
            _cur = _hl.sha256(_t.stdout).hexdigest() if _t.returncode == 0 else None; _src = 'fixes_staged staged_twin (accepted fix)'
            if _cur is None and subprocess.run(['gcloud', 'storage', 'ls', f'gs://rss-frozen1000-sync/fixes_staged/{_kitstage or sid}/staged_twin/'], capture_output=True, env=env).returncode != 0:
                _p = f'{N}/{sid}/twin/scene.py'; _cur = _hl.sha256(open(_p, 'rb').read()).hexdigest() if os.path.exists(_p) else None; _src = 'NAS twin (accepted fix is goal-only, no staged_twin)'
        _b = _fv.get('base_twin_scene_sha256')
        if not _cur: g.append(f'film vs fix: cannot hash current fixed scene.py ({_src})')
        elif _b != _cur:
            g.append(f'film stale vs fix (base_twin_scene_sha256={str(_b)[:12]} != {_src} {_cur[:12]})')
            open(f'{S}/film_stale.txt', 'a').write(sid + '\n')
    if not r: g.append('not in film status CSV')
    else:
        if r['export'] != 'ok': g.append(f"export {r['export']}")
        _pair = False
        if r['regression?'] == 'false-pass correction' and 'VERIFY.json' in names and not (json.loads(gcat(d + 'VERIFY.json') or '{}').get('regression') or []):
            _pair = True
        elif r['regression?'] != 'no': g.append(f"regression? = {r['regression?']!r}")
    if _token_issue(sid, gcat(d + 'VERIFY.json') if 'VERIFY.json' in names else ''): g.append(_token_issue(sid, gcat(d + 'VERIFY.json') if 'VERIFY.json' in names else ''))
    if 'VERIFY.json' in names:
        v = json.loads(gcat(d + 'VERIFY.json') or '{}')
        if rebase and not any(t in json.dumps(v.get('export_settings') or {}) for t in ['cf4c0f97'] + open('/tmp/claude-1001/-/c7cbb294-f4ea-48b2-8784-be09b3873a5b/scratchpad/release/film_pipe_ok.txt').read().split()): g.append('rebase: VERIFY export base is not cf4c0f97')
        if v.get('verdict') != 'PASS': g.append(f"VERIFY verdict {v.get('verdict')!r} (expected 'PASS'; check schema by hand)")
        import pipecheck as _pc
        if _pc.check(v.get('export_settings')): g.append(_pc.check(v.get('export_settings')))
    _lb = _l1bug.check(sid, gcat(d + 'ACCEPTED'), json.loads(gcat(d + 'VERIFY.json') or '{}')) if 'VERIFY.json' in names else None
    if _lb: g.append(_lb)
    if _kv.get('fix_plus_film_of') and not _kitstage: g.append(f"FIX+FILM bundle (fix_plus_film_of={str(_kv['fix_plus_film_of'])[:40]}) without a linked ACCEPTED staging: release via pair route with its staging")
    import safeguard as _sg
    _sgr = _sg.check(sid, _kitstage)
    if _sgr: g.append(_sgr)
    print(' ', sid, 'HOLD: ' + '; '.join(g) if g else 'GATES OK')
    if not g and _kitstage: print(f'PAIR_GO {sid}  # kit stage {_kitstage}'); continue
    if not g and r and _pair:
        _drop = dict(l.split()[:2] for l in open(f'{S}/pair_drop.txt') if l.strip()) if os.path.exists(f'{S}/pair_drop.txt') else {}
        if sid in _drop and _drop[sid] in json.dumps(json.loads(gcat(d + 'VERIFY.json') or '{}')):
            print(' ', sid, 'HOLD: pair parked (coordinator) until a new film export arrives'); continue
        _gacc = subprocess.run(['gcloud', 'storage', 'ls', f'gs://rss-frozen1000-sync/fixes_staged/{sid}/ACCEPTED'], capture_output=True, env=env).returncode == 0
        _ghas = subprocess.run(['gcloud', 'storage', 'ls', f'gs://rss-frozen1000-sync/fixes_staged/{sid}/goal_used.json'], capture_output=True, env=env).returncode == 0
        import time as _tm
        _wf = f'{S}/pair_wait.json'; _w = json.load(open(_wf)) if os.path.exists(_wf) else {}
        if _gacc and _ghas: print(f'PAIR_GO {sid}'); _w.pop(sid, None)
        else:
            _w.setdefault(sid, _tm.time()); print(' ', sid, 'HOLD: false-pass film waits for replacement goal (ACCEPTED goal_used.json)')
        json.dump(_w, open(_wf, 'w'))
    elif not g: print(f'FILM_GO {sid}' + (' rebase' if rebase else ''))
