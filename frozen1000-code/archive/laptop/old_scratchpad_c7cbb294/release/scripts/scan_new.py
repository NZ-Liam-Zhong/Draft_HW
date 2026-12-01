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
for d in gls('gs://rss-frozen1000-sync/rebuilt_missing/'):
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
print('FILM candidates:')
fc = {r['scene']: r for r in csv.DictReader(open(os.path.expanduser('~/Desktop/frozen1000_film_reexport_status.csv')))}
for d in gls('gs://rss-frozen1000-sync/film_reexport/out/'):
    _pair = False
    sid = d.rstrip('/').split('/')[-1]
    rebase = False
    if sid in done_f:
        acc = gcat(d + 'ACCEPTED')
        prev = open(f'{S}/film_acc/{sid}').read() if os.path.exists(f'{S}/film_acc/{sid}') else None
        if acc is None or acc == prev: continue
        rebase = True
    if _blocked(sid): print(' ', sid, 'BLOCKED: do-not-release list'); continue
    r = fc.get(sid); g = []
    names = set(x[len(d):] for x in gls(d, r=True) if x.startswith(d) and not x.endswith('/') and not x.endswith(':'))
    if 'HOLD' in names: g.append('HOLD file present')
    if 'ACCEPTED' not in names: g.append('no ACCEPTED')
    if 'VERIFY.json' not in names: g.append('no VERIFY.json')
    if not {'isaac/manifest.json', 'isaac/scene.usda'} <= names: g.append('no complete isaac/ folder')
    _fixrel = any(l.split('\t')[1] == sid and l.split('\t')[2] not in ('FILM', 'MOVE', 'NOTE_DROP', 'REPOINT') and not l.split('\t')[2].startswith('FILM') for l in open(f'{N}/RELEASE_LOG.tsv').read().splitlines()[1:] if l.count('\t') >= 2)
    _fixacc = os.path.exists(f'{S}/accepted_markers.txt') and any(x.strip().split('/')[-2] == sid for x in open(f'{S}/accepted_markers.txt') if x.strip())
    if _fixrel or _fixacc:
        import hashlib as _hl
        _fv = json.loads(gcat(d + 'VERIFY.json') or '{}') if 'VERIFY.json' in names else {}
        if _fixrel:
            _p = f'{N}/{sid}/twin/scene.py'; _cur = _hl.sha256(open(_p, 'rb').read()).hexdigest() if os.path.exists(_p) else None; _src = 'NAS (released fix)'
        else:
            _t = subprocess.run(['nice', '-n', '19', 'gcloud', 'storage', 'cat', f'gs://rss-frozen1000-sync/fixes_staged/{sid}/staged_twin/scene.py'], capture_output=True, env=env)
            _cur = _hl.sha256(_t.stdout).hexdigest() if _t.returncode == 0 else None; _src = 'fixes_staged staged_twin (accepted fix)'
            if _cur is None and subprocess.run(['gcloud', 'storage', 'ls', f'gs://rss-frozen1000-sync/fixes_staged/{sid}/staged_twin/'], capture_output=True, env=env).returncode != 0:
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
    print(' ', sid, 'HOLD: ' + '; '.join(g) if g else 'GATES OK')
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
