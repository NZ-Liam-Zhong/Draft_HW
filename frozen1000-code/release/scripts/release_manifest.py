"""release_manifest.py S SID STAGE OLD_MD5 NEW_MD5 USDA_MD5 [--apply]: "manifest" route (proposed 2026-11-20 for fc14daef; coordinator OK needed).
Replaces ONLY isaac/manifest.json with the staged one when the change is purely additive under particle_sets.
Gates: ACCEPTED non-empty + VERIFY verdict PASS; NAS isaac/manifest.json md5 == OLD_MD5 (the base); NAS isaac/scene.usda md5 == USDA_MD5
(untouched); staged manifest md5 == NEW_MD5; structural diff old->new = only keys ADDED under /particle_sets (nothing removed or changed).
Write: delta backup (the old manifest kept), one 'MANIFEST (particle_sets added)' RELEASE_LOG row with old->new md5. Release lock + HOLD_ALL guard."""
import datetime, fcntl, hashlib, json, os, subprocess, sys, tempfile
S, sid, stage, OLD, NEW, USDA = sys.argv[1:7]; APPLY = '--apply' in sys.argv
N = '/mnt/nas/Finished_Scenes/Usable_Scenes_1278'; LOG = f'{N}/RELEASE_LOG.tsv'; F = f'gs://rss-frozen1000-sync/fixes_staged/{stage}'
lk = open(f'{S}/.release.lock', 'w'); fcntl.flock(lk, fcntl.LOCK_EX)
if os.path.exists(f'{S}/HOLD_ALL'): print('HOLD_ALL: deploy window, no NAS writes'); raise SystemExit(3)
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import delta as _delta
def die(m): print('HOLD MANIFEST', sid, m); sys.exit(2)
md5 = lambda b: hashlib.md5(b).hexdigest()
import sys as _sys_nv, os as _os_nv; _sys_nv.path.insert(0, _os_nv.path.dirname(_os_nv.path.abspath(__file__))); import nasverify as _nv; _nv.install(globals())  # server-side (O_DIRECT) verify of NAS writes, coordinator 2026-11-21
cat = lambda p: subprocess.run(['gcloud', 'storage', 'cat', p], capture_output=True)
d = f'{N}/{sid}'; acc = cat(f'{F}/ACCEPTED'); ver = cat(f'{F}/VERIFY.json'); man = cat(f'{F}/isaac/manifest.json')
if acc.returncode or not acc.stdout.strip(): die('ACCEPTED missing or empty')
try: v = json.loads(ver.stdout or b'{}')
except Exception: die('VERIFY.json unreadable')
if v.get('verdict') != 'PASS': die(f"VERIFY verdict {v.get('verdict')!r} != PASS")
if man.returncode: die('staged isaac/manifest.json missing')
ob = open(f'{d}/isaac/manifest.json', 'rb').read()
if not md5(ob).startswith(OLD): die(f'NAS manifest {md5(ob)[:8]} != base {OLD[:8]}')
if not md5(open(f'{d}/isaac/scene.usda', 'rb').read()).startswith(USDA): die('NAS scene.usda changed')
if not md5(man.stdout).startswith(NEW): die(f'staged manifest {md5(man.stdout)[:8]} != {NEW[:8]}')
def diff(a, b, p=''):
    if isinstance(a, dict) and isinstance(b, dict):
        out = []
        for k in set(a) | set(b):
            if k not in a: out.append(('added', f'{p}/{k}'))
            elif k not in b: out.append(('REMOVED', f'{p}/{k}'))
            else: out += diff(a[k], b[k], f'{p}/{k}')
        return out
    return [] if a == b else [('CHANGED', p)]
dd = diff(json.loads(ob), json.loads(man.stdout))
bad = [x for x in dd if x[0] != 'added' or not x[1].startswith('/particle_sets/')]
if not dd or bad: die(f'not a pure particle_sets addition: {bad[:5] or "no change"}')
print(f"{sid}: manifest {OLD[:8]} -> {NEW[:8]}: adds {[x[1] for x in dd]}")
if not APPLY: print('DRY-RUN OK'); sys.exit(0)
t = tempfile.NamedTemporaryFile(dir=S, prefix='man_', delete=False); t.write(man.stdout); t.close()
ov = {'isaac/manifest.json': t.name}; pl = _delta.plan(d, ov)
tag = next(x for x in ('.pre_manifest_20261120', '.pre_manifest2_20261120') if not os.path.exists(d + x))
_delta.apply(d, ov, d + tag, pl, 'MANIFEST', die); os.remove(t.name)
row = [datetime.datetime.now().astimezone().isoformat(timespec='seconds'), sid, 'MANIFEST (particle_sets added)', 'isaac/manifest.json',
       f'isaac/manifest.json md5 {md5(ob)}->{md5(man.stdout)}; adds {",".join(x[1] for x in dd)}; scene.usda {USDA[:8]} untouched', d + tag]
lo = open(LOG, newline='').read(); open(LOG + '.tmp_release', 'w', newline='').write(lo + '\t'.join(row) + '\n'); os.replace(LOG + '.tmp_release', LOG)
print('RELEASED MANIFEST', sid)
