import csv, json, os, re, sys, hashlib
S = sys.argv[1]; N = '/mnt/nas/Finished_Scenes/Usable_Scenes_1278'
counted = set(json.load(open(os.path.expanduser('~/Desktop/counted.json')))['counted'])
_pr = list(csv.DictReader(open(f'{N}/FROZEN1000_PATHS.csv'))); paths = {r['scene_id']: r for r in _pr}; paths_fid = {r['frozen_id']: r for r in _pr}
man = {r['scene_id']: r for r in csv.DictReader(open(f'{N}/MANIFEST.csv'))}
vm = json.load(open(f'{S}/vm_manifest.json'))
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
SKIP_REVIEW = ('GX011212', 'raw_81aae0002258')
EXCL = {'twin/twin_info.json', 'twin/MUJOCO_LOG.TXT'}
def sha(p):
    h = hashlib.sha256()
    with open(p, 'rb') as f:
        for b in iter(lambda: f.read(1 << 20), b''): h.update(b)
    return h.hexdigest()
out = {}
_rel = set(open(f'{S}/released.txt').read().split()) if os.path.exists(f'{S}/released.txt') else set()
def _one(sid, out):
    r = {'issues': []}
    if _blocked(sid): r['issues'].append('blocked: do-not-release list')
    _ti = _token_issue(sid, open(f'{S}/meta/{sid}/VERIFY.json').read() if os.path.exists(f'{S}/meta/{sid}/VERIFY.json') else '')
    if _ti: r['issues'].append(_ti)
    if os.path.exists(f'{S}/meta/{sid}/HOLD'): r['issues'].append('HOLD file in fixes_staged')
    _dp = f'{S}/meta/{sid}/DIFF.patch'
    if os.path.exists(_dp) and os.path.getsize(_dp) == 0:
        _ag = (json.load(open(f'{S}/meta/{sid}/VERIFY.json')).get('agent') if os.path.exists(f'{S}/meta/{sid}/VERIFY.json') else None) or 'unknown fixer'
        r['issues'].append(f'DIFF.patch is EMPTY (0 bytes); {_ag} must regenerate it (diff -u a/<path> b/<path>) after staging')
    if any(k in sid for k in SKIP_REVIEW): r['issues'].append('under review (user skip list)')
    if os.path.exists(f'{S}/hard_hold.txt') and sid in set(open(f'{S}/hard_hold.txt').read().split()): r['issues'].append('hard hold: wait for coordinator (fleet doab_eval stamped measure)')
    if sid in set(open(f'{S}/manual_hold.txt').read().split()):
        _v = json.load(open(f'{S}/meta/{sid}/VERIFY.json')); _l = (_v.get('after') or {}).get('level1') or {}
        _acc = os.path.getsize(f'{S}/meta/{sid}/ACCEPTED') if os.path.exists(f'{S}/meta/{sid}/ACCEPTED') else 0
        _ok_old = _l.get('pass') is True and _l.get('failing') == []
        _t = _v.get('level1') or {}
        _ok_new = (_t.get('pass') is True and _t.get('stable') is True and _t.get('joint_breaks') == [] and isinstance(_t.get('checks'), list)
                   and len(_t['checks']) > 0 and all(c.get('pass') is True for c in _t['checks']) and (_v.get('start') or {}).get('start_agreement') is True)
        _la = _v.get('L1_after') or {}
        _ok_l1a = (_v.get('verdict') == 'PASS' and _la.get('pass') is True and _la.get('stable') is True and _la.get('failing') == []
                   and _la.get('joint_breaks', []) == [] and (_v.get('start_after') or {}).get('start_agreement') is True)
        if not (_acc > 0 and (_ok_old or _ok_new or _ok_l1a)):
            r['issues'].append('held: needs VERIFY after.level1 pass with no failing + non-empty ACCEPTED')
    v = json.load(open(f'{S}/meta/{sid}/VERIFY.json'))
    if v.get('verdict') != 'PASS': r['issues'].append(f"VERIFY verdict {v.get('verdict')}")
    if not os.path.exists(f'{S}/meta/{sid}/ACCEPTED'): r['issues'].append('no ACCEPTED marker')
    p = paths.get(sid) or paths_fid.get(sid)
    if not p: r['issues'].append('not in FROZEN1000_PATHS')
    elif p['frozen_id'] not in counted: r['issues'].append('frozen_id not in counted.json')
    d = f'{N}/{sid}'; r['mode'] = 'fix'
    _evalsrc = p and re.fullmatch(r'eval_\d+', p['frozen_cohort'] or '') and p['path'] == f"/mnt/nas/Finished_Scenes/{p['frozen_cohort']}/{p['frozen_id']}"
    _rsssrc = p and p['path'] == f'/mnt/nas/Finished_Scenes/rss/{sid}'
    if not os.path.isdir(d) and p and p['in_usable_folder'] == 'False' and (_evalsrc or _rsssrc) and os.path.isdir(p['path']):
        r['mode'] = 'movefix'; d = p['path']; r['source'] = d; r['frozen_id'] = p['frozen_id']
        if _rsssrc: r['target_name'], r['cohort'], r['source_rel'] = sid, 'rss', f'rss/{sid}'
        else: r['target_name'], r['cohort'], r['source_rel'] = f"{p['frozen_cohort']}__{p['frozen_id']}", p['frozen_cohort'], f"{p['frozen_cohort']}/{p['frozen_id']}"
        if r['target_name'] in man: r['issues'].append('movefix but already in MANIFEST.csv')
        if _rsssrc and sid.split('__')[0] not in ('openaoe', 'reka', 'caryx', 'holoassist'):
            _jj = f"{p['path']}/twin/job.json"
            _ns = (json.load(open(_jj)).get('nas_source') or '').lower().split('/') if os.path.exists(_jj) else []
            if not sid.startswith('egoinfinity__GX') and not any(x in ('caryx', 'openaoe', 'holoassist') for x in _ns) and sid not in (open(f'{S}/osrc_unknown_ok.txt').read().split() if os.path.exists(f'{S}/osrc_unknown_ok.txt') else []): r['issues'].append('movefix: original_source ambiguous for prefix')
        if os.path.exists(f"{N}/{r['target_name']}") or os.path.exists(f"{N}/{r['target_name']}.pre_fix_20261112") or os.path.exists(f"{N}/{r['target_name']}.new_tmp"): r['issues'].append('movefix: target/backup/tmp exists in Usable')
    else:
        if sid not in man: r['issues'].append('not in MANIFEST.csv')
        if not os.path.isdir(d): r['issues'].append('shipped folder missing')
    for suf in (os.environ.get('RELEASE_TAG', '.pre_fix_20261112'), '.new_tmp'):
        if os.path.exists(d + suf): r['issues'].append(f'{suf} already exists')
    _vv = json.load(open(f'{S}/meta/{sid}/VERIFY.json')) if os.path.exists(f'{S}/meta/{sid}/VERIFY.json') else {}
    _src = vm.get(sid, {})
    if _vv.get('agent') == 'fixer2':
        r['root'] = 'fixes2'; _src = _src.get('fixes2') or {}
        _b = _vv.get('base_twin_scene_sha256'); _np = f'{d}/twin/scene.py'
        if not _b or not os.path.exists(_np) or sha(_np) != _b: r['issues'].append('fixer2 base_twin_scene_sha256 != current NAS twin/scene.py')
    sh, st = _src.get('shipped'), _src.get('staged')
    if _vv.get('agent') != 'fixer2' and _vv.get('base_twin_scene_sha256'):
        _np = f'{d}/twin/scene.py'
        if not os.path.exists(_np) or sha(_np) != _vv['base_twin_scene_sha256']: r['issues'].append('VERIFY base_twin_scene_sha256 != current NAS twin/scene.py')
    if _vv.get('staged_twin_scene_sha256') and st and st.get('twin/scene.py', [None])[0] != _vv['staged_twin_scene_sha256']:
        r['issues'].append('VM staged twin/scene.py != VERIFY staged_twin_scene_sha256 (VM staging is not the accepted version)')
    if sh is None or st is None:
        r['issues'].append('staged/shipped copy not found under rss-fix-l4h:~/rss/fixes/<sid>'); r['changed'] = []; r['files'] = {}; out[sid] = r; print(sid, r['issues'], flush=True); return
    ch = sorted(f for f in st if f not in EXCL and (f not in sh or sh[f][0] != st[f][0]))
    r['changed'] = ch
    diffp = [re.sub(r'^.*?(^|/)staged/', '', l.split()[1]) for l in open(f'{S}/meta/{sid}/DIFF.patch') if l.startswith('+++ ')] if os.path.exists(f'{S}/meta/{sid}/DIFF.patch') else []
    textch = [f for f in ch if f.startswith('twin/')]
    waive = set(open(f'{S}/diff_waive.txt').read().split()) if os.path.exists(f'{S}/diff_waive.txt') else set()
    if sid in waive and set(diffp) <= set(textch): pass
    elif os.path.exists(f'{S}/meta/{sid}/VERIFY.json') and json.load(open(f'{S}/meta/{sid}/VERIFY.json')).get('changed_twin_files') and \
         {('twin/' + x.split('twin/', 1)[-1]) if not x.startswith('twin/') else x for x in [(_y.get('path') if isinstance(_y, dict) else _y) for _y in json.load(open(f'{S}/meta/{sid}/VERIFY.json'))['changed_twin_files']] if x} == set(textch) and set(diffp) <= set(textch): pass
    elif set(diffp) <= set(textch) and all(re.search(r'\.md$|\.pre_|\.bak_', f) for f in set(textch) - set(diffp)): pass
    elif sorted(textch) != sorted(diffp): r['issues'].append(f'twin changes {textch} != DIFF.patch {diffp}')
    files = {}
    if os.path.isdir(d):
        for f in ch:
            np_ = f'{d}/{f}'
            old = sha(np_) if os.path.exists(np_) else None
            files[f] = {'nas_old': old, 'vm_shipped': sh.get(f, [None])[0], 'new': st[f][0], 'size': st[f][1]}
            if old != files[f]['vm_shipped']:
                if f in ('isaac/isaac_check.json', 'isaac/grain_check.json', 'isaac/validation.json', 'isaac/roundtrip.json'): r.setdefault('notes', []).append(f'{f}: NAS report differs from VM shipped (re-measured); replaced by staged')
                elif f == 'twin/scene.py' and _vv.get('base_twin_scene_sha256') and old == _vv.get('base_twin_scene_sha256'): r.setdefault('notes', []).append('twin/scene.py: VM shipped is stale; VERIFY base_twin_scene_sha256 == live NAS (second fix)')
                else: r['issues'].append(f'NAS {f} sha != VM shipped copy')
    r['files'] = files
    if 'isaac/scene.usda' in r.get('changed', []) and 'isaac/isaac_check.json' not in r.get('changed', []):
        r['issues'].append('isaac/scene.usda re-exported but no fresh isaac/isaac_check.json staged (stale checks would remain)')
    _filmrel = any(l.split('\t')[1] == sid and l.split('\t')[2].startswith('FILM') for l in open(f'{N}/RELEASE_LOG.tsv').read().splitlines()[1:] if l.count('\t') >= 2)
    _filmacc = os.path.exists(f'{S}/film_acc_live.txt') and sid in set(open(f'{S}/film_acc_live.txt').read().split())
    if (_filmrel or _filmacc) and any(f.startswith('isaac/') for f in r.get('changed', [])):
        r['issues'].append('fix changes isaac/ on a scene with a film ' + ('release' if _filmrel else 'ACCEPTED output') + ': hold for FIX+FILM')
    out[sid] = r
    print(sid, 'OK' if not r['issues'] else r['issues'], ch, flush=True)
for sid in open(f'{S}/accepted_ids.txt').read().split():
    if sid in _rel: continue
    try: _one(sid, out)
    except Exception as e:
        out[sid] = {'issues': [f'precheck error: {type(e).__name__}: {e}'], 'changed': [], 'files': {}}; print(sid, out[sid]['issues'], flush=True)
json.dump(out, open(f'{S}/precheck.json', 'w'), indent=1)
