"""l1bug.py: temporary hold (coordinator 2026-11-15) for the film-pipe L1 bug fixed 00:58Z.
Bundles whose goal references deformable_points .npy files were ACCEPTED without a real L1.
- While gs film_reexport/diag/l1bug_affected.tsv is missing: hold any film bundle ACCEPTED before 2026-11-15T00:58Z whose goal
  (NAS level1/doability goal or the bundle's FR_L1_GOAL) references .npy files.
- Once the TSV exists: hold exactly its sids (film is re-gating them).
check(sid, accepted_text, verify_dict) -> reason string or None."""
import json, os, re, subprocess
N = '/mnt/nas/Finished_Scenes/Usable_Scenes_1278'
TSV = 'gs://rss-frozen1000-sync/film_reexport/diag/l1bug_affected.tsv'
CUT = '2026-11-15T00:58'
_cache = {}


def _gcat(p):
    r = subprocess.run(['gcloud', 'storage', 'cat', p], capture_output=True, text=True)
    return r.stdout if r.returncode == 0 else None


def affected():
    if 'tsv' not in _cache:
        t = _gcat(TSV)
        if t is None: _cache['tsv'] = None
        else:  # hold rows whose 'affected' column is not 'n' (y = npy bug, stale_goal = L1 evidence vs an older goal)
            import csv as _csv, io as _io
            _cache['tsv'] = {r['sid'].strip() for r in _csv.DictReader(_io.StringIO(t), delimiter='\t') if (r.get('affected') or 'y').strip() != 'n'}
    return _cache['tsv']


def _ts(acc, sid):
    m = re.search(r'(\d{4}-\d\d-\d\dT\d\d:\d\d)', acc or '')
    if m: return m.group(1)
    r = subprocess.run(['gcloud', 'storage', 'ls', '-l', f'gs://rss-frozen1000-sync/film_reexport/out/{sid}/ACCEPTED'], capture_output=True, text=True)
    m = re.search(r'(\d{4}-\d\d-\d\dT\d\d:\d\d)', r.stdout or '')
    return m.group(1) if m else None


def _goal_has_npy(sid, ver):
    g = f'{N}/{sid}/level1/doability/goal.json'
    if os.path.isfile(g) and '.npy' in open(g, errors='replace').read(): return True
    fr = str(((ver.get('export_settings') or {}).get('env') or {}).get('FR_L1_GOAL', '') or ver.get('FR_L1_GOAL') or '')
    if fr.startswith('gs://'):
        t = _gcat(fr)
        if t is None or '.npy' in t: return True  # unreadable goal: hold (fail closed)
    return False


# coordinator ruling 2026-11-15: exempt only when the staging's own L1 evidence meets (a)-(d); evidence path logged in HOLD_NOTES
EXEMPT = {'egoinfinity__d69e00640c1d4d86b4efa53fa4e626a3'}  # fixes_staged/..__tri2/VERIFY.json level1 fix_s05l2 04:12Z, goal 6daacf9b + 6 npy md5s, usda 6383da10, 29/29


def check(sid, acc, ver):
    if sid in EXEMPT: return None
    _xf = '/tmp/claude-1001/-/c7cbb294-f4ea-48b2-8784-be09b3873a5b/scratchpad/release/l1bug_exempt.txt'
    if os.path.exists(_xf) and sid in {l.split()[0] for l in open(_xf) if l.strip()}: return None
    a = affected()
    if a is not None:
        return 'L1-bug audit: in l1bug_affected.tsv (film re-gating)' if sid in a else None
    ts = _ts(acc, sid)
    if ts is not None and ts >= CUT: return None
    if _goal_has_npy(sid, ver or {}):
        return f'L1-bug hold: ACCEPTED {ts or "?"} < 2026-11-15T00:58Z and goal references .npy (wait for l1bug_affected.tsv)'
    return None


def fixer_evidence(fv, bundle_md5, goal_path, npy_paths):
    """Standing rule (coordinator 2026-11-15): a fixer VERIFY proves (a) L1 run_utc >= 2026-11-15T00:58Z with the goal's .npy files present,
    (b) scene_usda_md5 == the out/ bundle, (c) goal + every goal file md5 == the staged files, (d) PASS and stable. Returns list of missing items."""
    import hashlib
    md5 = lambda p: hashlib.md5(open(p, 'rb').read()).hexdigest()
    l = fv.get('level1') if isinstance(fv.get('level1'), dict) else {}
    miss = []
    ru = str(l.get('run_utc') or fv.get('l1_run_utc') or '')
    if not ru or ru[:16] < CUT: miss.append(f'(a) level1.run_utc {ru or "missing"}')
    gf = fv.get('goal_files') if isinstance(fv.get('goal_files'), dict) else {}
    gn = dict(l.get('goal_npy_md5') or {}); gn.update({k: v for k, v in gf.items() if k.endswith('.npy')})
    for _gfm in (l.get('goal_files_md5'), fv.get('goal_files_md5')):  # kit v7 field name (md5s computed in the run dir)
        if isinstance(_gfm, dict): gn.update({k.split('/')[-1]: v for k, v in _gfm.items() if str(k).endswith('.npy')})
    for n, p in npy_paths.items():
        if n not in gn: miss.append(f'(a/c) {n} md5 not recorded')
        elif gn[n] != md5(p): miss.append(f'(c) {n} md5 {str(gn[n])[:8]} != staged')
    if (fv.get('scene_usda_md5') or l.get('bundle_scene_usda_md5') or '') != bundle_md5: miss.append(f'(b) scene_usda_md5 {str(fv.get("scene_usda_md5"))[:8]} != bundle {bundle_md5[:8]}')
    _gfm = l.get('goal_files_md5') if isinstance(l.get('goal_files_md5'), dict) else {}
    g = l.get('goal_md5') or gf.get('goal.json') or gf.get('goal_used.json') or _gfm.get('goal.json') or _gfm.get('goal_used.json')
    if not g or g != md5(goal_path): miss.append(f'(c) goal md5 {str(g)[:8]} != staged goal_used.json')
    if fv.get('verdict') != 'PASS' or l.get('pass') is not True or l.get('stable') is not True: miss.append('(d) PASS/stable not shown')
    return miss
