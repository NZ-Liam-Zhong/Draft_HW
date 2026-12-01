"""release_film.py S SID : replace a shipped scene's whole isaac/ folder with the accepted film re-export."""
import datetime, hashlib, json, os, shutil, subprocess, sys

import fcntl as _fcntl
_LK = open('/tmp/claude-1001/-/c7cbb294-f4ea-48b2-8784-be09b3873a5b/scratchpad/release/.release.lock', 'w'); _fcntl.flock(_LK, _fcntl.LOCK_EX)  # serialize all release scripts
import os as _osh
if _osh.path.exists('/tmp/claude-1001/-/c7cbb294-f4ea-48b2-8784-be09b3873a5b/scratchpad/release/HOLD_ALL'): print('HOLD_ALL: deploy window, no NAS writes'); raise SystemExit(3)
def atomic_append(path, text):
    old = open(path, newline='').read() if os.path.exists(path) else ''
    with open(path + '.tmp_release', 'w', newline='') as f_: f_.write(old + text)
    os.replace(path + '.tmp_release', path)

S, sid = sys.argv[1], sys.argv[2]
N = '/mnt/nas/Finished_Scenes/Usable_Scenes_1278'; GS = f'gs://rss-frozen1000-sync/film_reexport/out/{sid}'
LOG = f'{N}/RELEASE_LOG.tsv'
env = dict(os.environ, CLOUDSDK_STORAGE_PROCESS_COUNT='1', CLOUDSDK_STORAGE_THREAD_COUNT='4')
def die(m): print('ABORT FILM', sid, m); sys.exit(2)
if any((sid.split('__', 1)[-1]).startswith(_p) or sid.startswith(_p) for _p in (open('/tmp/claude-1001/-/c7cbb294-f4ea-48b2-8784-be09b3873a5b/scratchpad/release/block_prefix.txt').read().split() if os.path.exists('/tmp/claude-1001/-/c7cbb294-f4ea-48b2-8784-be09b3873a5b/scratchpad/release/block_prefix.txt') else [])): die('blocked: do-not-release list')
def sha(p):
    h = hashlib.sha256()
    with open(p, 'rb') as f:
        for b in iter(lambda: f.read(1 << 20), b''): h.update(b)
    return h.hexdigest()
import sys as _sys_nv, os as _os_nv; _sys_nv.path.insert(0, _os_nv.path.dirname(_os_nv.path.abspath(__file__))); import nasverify as _nv; _nv.install(globals())  # server-side (O_DIRECT) verify of NAS writes, coordinator 2026-11-21
import csv
counted = set(json.load(open(os.path.expanduser('~/Desktop/counted.json')))['counted'])
paths = {r['scene_id']: r for r in csv.DictReader(open(f'{N}/FROZEN1000_PATHS.csv'))}
if sid not in paths or paths[sid]['frozen_id'] not in counted: die('not in counted / FROZEN1000_PATHS')
d = f'{N}/{sid}'
if not os.path.isdir(f'{d}/isaac'): die('shipped folder or isaac/ missing')
tag = next(t_ for t_ in ('.pre_fix_20261112', '.pre_film_20261113', '.pre_film_rebase_20261113', '.pre_film_rebase2_20261113') if not os.path.exists(d + t_))
REBASE = '--rebase' in sys.argv
_h = subprocess.run(['gcloud', 'storage', 'ls', f'{GS}/HOLD'], capture_output=True, env=env)
if _h.returncode == 0: die('HOLD file present')
_acc = subprocess.run(['gcloud', 'storage', 'cat', f'{GS}/ACCEPTED'], capture_output=True, text=True, env=env)
if _acc.returncode != 0 or not _acc.stdout.strip(): die('no/empty ACCEPTED')
if os.path.exists(f'{S}/film_acc/{sid}') and open(f'{S}/film_acc/{sid}').read() == _acc.stdout: die('this ACCEPTED was already released (duplicate run)')
_ver = json.loads(subprocess.run(['gcloud', 'storage', 'cat', f'{GS}/VERIFY.json'], capture_output=True, text=True, env=env).stdout or '{}')
if _ver.get('verdict') != 'PASS': die('VERIFY not PASS')
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import pipecheck as _pc
if _pc.check(_ver.get('export_settings')): die(_pc.check(_ver.get('export_settings')))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import l1bug as _l1bug
_lb = _l1bug.check(sid, _acc.stdout, _ver)
if _lb: die(_lb)
if _ver.get('fix_plus_film_of'):  # 2026-11-20 coordinator (019ff5e2): a re-export of the RELEASED twin (empty DIFF, same goal) is isaac-only and ships here
    _rf = str(_ver['fix_plus_film_of']); _hm = lambda p: hashlib.md5(open(p, 'rb').read()).hexdigest()
    if not _rf.startswith('released:'): die('FIX+FILM bundle: release via the pair route with its fixes_staged staging, not isaac-only')
    if _rf.split(':', 1)[1] != _hm(f'{d}/twin/scene.py'): die('released-twin re-export: NAS twin/scene.py != ' + _rf[9:17])
    if _ver.get('diff_patch_changed_files') != []: die('released-twin re-export: DIFF changes files')
    if ((_ver.get('fr_l1_goal') or {}).get('md5') or '') != (_hm(f'{d}/level1/doability/goal.json') if os.path.exists(f'{d}/level1/doability/goal.json') else None): die('released-twin re-export: L1 goal != NAS goal')
    _req = open(f'{S}/kit_v11_required').read().split(); _k = _ver.get('kit') if isinstance(_ver.get('kit'), dict) else {}; _l = _ver.get('level1') if isinstance(_ver.get('level1'), dict) else {}
    if not str(_k.get('md5', '')).startswith(tuple(_req)): die(f"kit {str(_k.get('md5'))[:8]} not in kit_v11_required")
    import kitcut as _kc; _kcm = _kc.check(_k.get('md5'), _acc.stdout, _ver)
    if _kcm: die(_kcm)
    _rp = _l.get('repeats')
    if not (isinstance(_rp, list) and len(_rp) >= 3 and all(isinstance(x, dict) and x.get('pass') is True for x in _rp) and str(_l.get('invocation', '')).startswith('orch l1direct')): die('kit: needs 3 PASS orch l1direct repeats')
import safeguard as _sg
if _sg.check(sid): die(_sg.check(sid))
if REBASE and not any(t in json.dumps(_ver.get('export_settings') or {}) for t in ['cf4c0f97'] + open('/tmp/claude-1001/-/c7cbb294-f4ea-48b2-8784-be09b3873a5b/scratchpad/release/film_pipe_ok.txt').read().split()): die('rebase: export base not cf4c0f97')
bak, tmp = d + tag, d + '.new_tmp'
if os.path.exists(bak) or os.path.exists(tmp): die('backup/tmp exists')
st = f'{S}/film_stage/{sid}'; shutil.rmtree(st, ignore_errors=True); os.makedirs(st)
r = subprocess.run(['nice', '-n', '19', 'gcloud', 'storage', 'cp', '-r', '-q', f'{GS}/isaac', st + '/'], env=env, capture_output=True, text=True)
if r.returncode or not os.path.isfile(f'{st}/isaac/scene.usda'): die('download failed')
new = {}
for dp, dn, fn in os.walk(f'{st}/isaac'):
    for f in fn:
        p = os.path.join(dp, f); new[os.path.relpath(p, st)] = sha(p)
old = {}
for dp, dn, fn in os.walk(f'{d}/isaac'):
    for f in fn:
        p = os.path.join(dp, f); old[os.path.relpath(p, d)] = sha(p)
def sscopy(src, dst):
    with open(src, 'rb') as fi, open(dst, 'wb') as fo:
        n = os.fstat(fi.fileno()).st_size; off = 0
        while off < n:
            k = os.copy_file_range(fi.fileno(), fo.fileno(), n - off)
            if k == 0: break
            off += k
    if os.path.getsize(dst) != os.path.getsize(src):
        shutil.copyfile(src if dst == dst else dst, dst)  # copy_file_range came up short on CIFS: plain copy
        if os.path.getsize(dst) != os.path.getsize(src): raise IOError('size mismatch after fallback ' + dst)
    shutil.copystat(src, dst)
DELTA = os.path.exists(f'{S}/delta_on') or os.environ.get('RELEASE_DELTA') == '1'
if not DELTA and os.path.exists(f'{S}/delta_once'):  # one-shot test trigger, consumed under the release lock
    os.rename(f'{S}/delta_once', f'{S}/delta_once.used_{sid}'); DELTA = True
if DELTA:  # delta release: only differing files are written; replaced/removed files moved into the delta backup
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import delta as _delta
    _ov = {rel: f'{st}/{rel}' for rel in new}; _pl = _delta.plan(d, _ov, remove_under=('isaac',))
    _delta.apply(d, _ov, bak, _pl, 'FILM', die); _dsum = _delta.summary(_pl)
else:
    _dsum = None
    for dp, dn, fn in os.walk(d):
        rel = os.path.relpath(dp, d)
        if rel == 'isaac' or rel.startswith('isaac/'): continue
        od = tmp if rel == '.' else f'{tmp}/{rel}'; os.makedirs(od, exist_ok=True)
        for f in fn: sscopy(f'{dp}/{f}', f'{od}/{f}')
    for rel in new:
        os.makedirs(os.path.dirname(f'{tmp}/{rel}'), exist_ok=True); shutil.copyfile(f'{st}/{rel}', f'{tmp}/{rel}')
    for rel, h in new.items():
        if sha(f'{tmp}/{rel}') != h: die(f'NAS write mismatch {rel} (tmp left)')
    os.rename(d, bak); os.rename(tmp, d)
ch = sorted(set(old) | set(new))
row = [datetime.datetime.now().astimezone().isoformat(timespec='seconds'), sid, 'FILM (rebase ee429802)' if REBASE else 'FILM', f'isaac/ replaced ({len(old)} -> {len(new)} files)' + (f' [{_dsum}]' if _dsum else ''),
       ';'.join(f"{k}:{old.get(k, '-')}->{new.get(k, '-')}" for k in ch if old.get(k) != new.get(k)), bak]
atomic_append(LOG, '\t'.join(row) + '\n')
with open(f'{S}/released_film.txt', 'a') as f: f.write(sid + '\n')
os.makedirs(f'{S}/film_acc', exist_ok=True); open(f'{S}/film_acc/{sid}', 'w').write(_acc.stdout)
_fpc = ((_ver.get('level1') or {}).get('false_pass_correction'))
if _fpc or sid.split('__')[-1][:8] in ('0ead91b2', '5c4a7756'):
    import io as _io
    fp = f'{N}/FROZEN1000_PATHS.csv'; rws = list(csv.reader(_io.StringIO(open(fp, newline='').read()))); cc = {k: i for i, k in enumerate(rws[0])}
    note = 'Level 1 needs a new goal on the film export'
    for r_ in rws[1:]:
        if r_ and r_[cc['scene_id']] == sid and note not in r_[cc['fix']]:
            r_[cc['fix']] = (r_[cc['fix']] + ' | ' if r_[cc['fix']] else '') + note
            o_ = _io.StringIO(); csv.writer(o_, lineterminator='\r\n').writerows(rws)
            open(fp + '.tmp_release', 'w', newline='').write(o_.getvalue()); os.replace(fp + '.tmp_release', fp)
            print('FROZEN note added:', sid)
import subprocess as _sp
_sp.run(['python3', '-I', '/tmp/claude-1001/-/c7cbb294-f4ea-48b2-8784-be09b3873a5b/scratchpad/release/scripts/drop_note.py', '/tmp/claude-1001/-/c7cbb294-f4ea-48b2-8784-be09b3873a5b/scratchpad/release', sid], env=dict(os.environ, RELEASE_LOCK_HELD='1'))
import subprocess as _spx; _spx.Popen(['nice','-n','19','python3','-I','/tmp/claude-1001/-/c7cbb294-f4ea-48b2-8784-be09b3873a5b/scratchpad/release/scripts/release_index.py','/tmp/claude-1001/-/c7cbb294-f4ea-48b2-8784-be09b3873a5b/scratchpad/release','--sid',sid], stdout=open('/tmp/claude-1001/-/c7cbb294-f4ea-48b2-8784-be09b3873a5b/scratchpad/release/release_index_hook.log','a'), start_new_session=True)  # release index (l2op), append-only
print('RELEASED FILM', sid, len(new), 'isaac files; backup', bak)
