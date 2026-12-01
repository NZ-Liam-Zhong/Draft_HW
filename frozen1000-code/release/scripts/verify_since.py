"""verify_since.py S [--since 2026-11-11] [--only SID ...] : READ-ONLY server-side (O_DIRECT) verification of every file a release route
wrote since --since (coordinator 2026-11-21, gbk CIFS cache finding). Expected content per (scene, file) = the LATEST record among:
RELEASE_LOG detail tokens 'rel:old->new' / 'rel:new' (sha256 or md5, full or prefix), 'isaac/scene.usda md5 X', 'goal md5 X' (target =
files column), and DELTA_BACKUP.json plans (new_sha256; removed -> must be absent) of complete delta backups. A ROLLBACK row drops the
scene's earlier expectations. Output TSV: sid, rel, expected, server_value, status (OK / MISMATCH / MISSING / ZERO_BYTES / PRESENT_BUT_REMOVED)."""
import csv, json, os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import nasverify as nv
S = sys.argv[1]; SINCE = sys.argv[sys.argv.index('--since') + 1] if '--since' in sys.argv else '2026-11-11'
ONLY = set(sys.argv[sys.argv.index('--only') + 1:]) if '--only' in sys.argv else None
N = '/mnt/nas/Finished_Scenes/Usable_Scenes_1278'
rows = [r for r in csv.reader(open(f'{N}/RELEASE_LOG.tsv', newline=''), delimiter='\t')][1:]
exp = {}  # (sid, rel) -> (t, kind, value)   kind: sha256|md5|absent
HEX = r'([0-9a-f]{8,64})'
def put(sid, rel, t, v):
    if v is None: exp[(sid, rel)] = (t, 'absent', ''); return
    exp[(sid, rel)] = (t, 'sha256' if len(v) == 64 else 'md5' if len(v) == 32 else ('prefix'), v)
for r in rows:
    if len(r) < 6 or r[0][:10] < SINCE: continue
    t, sid, kind, files, det, bak = r[:6]
    if ONLY and sid not in ONLY: continue
    if kind.startswith(('BACKUP_MOVE', 'LABEL', 'NOTE', 'RULE_NOTE', 'VERIFIED_NOOP', 'GOAL_REPLACED (note)')): continue
    if kind.startswith('SUPERSEDE'):  # package moved out to Superseded_*: nothing expected in Usable any more
        for k in [k for k in exp if k[0] == sid]: del exp[k]
        continue
    if kind.startswith('ROLLBACK'):
        for k in [k for k in exp if k[0] == sid]: del exp[k]
        continue
    # a row supersedes everything earlier in the folders it touched; its own records (tokens, its own delta plan) then re-add expectations
    tops = set(x.strip().split('/')[0] for x in re.split(r'[,;]', files) if '/' in x) | ({'isaac'} if 'isaac/' in files or 'isaac/' in det else set())
    for k in [k for k in exp if k[0] == sid and k[1].split('/')[0] in tops]: del exp[k]
    for m in re.finditer(r'([A-Za-z0-9_./-]+\.[A-Za-z0-9]+):(?:' + HEX + r'|-|)?->' + HEX, det): put(sid, m.group(1), t, m.group(3))
    for m in re.finditer(r'(?:^|;)\s*([A-Za-z0-9_./-]+\.[A-Za-z0-9]+):' + HEX + r'(?=;|$)', det): put(sid, m.group(1), t, m.group(2))
    m = re.search(r'isaac/scene\.usda md5 ([0-9a-f]{32})', det)
    if m: put(sid, 'isaac/scene.usda', t, m.group(1))
    m = re.search(r'goal md5 ([0-9a-f]{32})', det)
    if m:
        tg = next((f for f in files.split(',') if f.endswith(('goal.json', 'goal_c0.json')) or '/goal' in f), None) or 'level1/doability/goal.json'
        put(sid, tg.strip(), t, m.group(1))
    db = None
    if bak.startswith('/mnt/nas'):
        for cand in (bak, '/mnt/nas/Finished_Scenes/Usable_Backups_1278/' + os.path.basename(bak.rstrip('/'))):  # backups moved by BACKUP_MOVE
            if os.path.exists(os.path.join(cand, 'DELTA_BACKUP.json')): db = os.path.join(cand, 'DELTA_BACKUP.json'); break
    if db and os.path.exists(db):
        try: j = json.load(open(db))
        except Exception: j = {}
        import datetime as _dt
        def _u(x):
            try: return _dt.datetime.fromisoformat(x.replace('Z', '+00:00')).timestamp()
            except Exception: return None
        _same = _u(j.get('created', '')) is not None and _u(t) is not None and abs(_u(j['created']) - _u(t)) < 1800  # backup names were reused: only this row's own plan
        if j.get('status') == 'complete' and _same:
            pl = j
            for rel, h in (pl.get('new_sha256') or {}).items(): put(sid, rel, t, h)
            for rel in pl.get('removed') or []: put(sid, rel, t, None)
out = open(f'{S}/verify_since_{SINCE}.tsv', 'w'); out.write('sid\trel\texpected\tserver\tstatus\n'); bad = 0; n = 0
for (sid, rel), (t, kind, v) in sorted(exp.items()):
    p = f'{N}/{sid}/{rel}'; n += 1
    if kind == 'absent':
        st = 'PRESENT_BUT_REMOVED' if os.path.exists(p) else 'OK'; sv = ''
    elif not os.path.exists(p): st, sv = 'MISSING', ''
    else:
        try:
            sv = nv.sha256(p) if kind == 'sha256' or (kind == 'prefix') else nv.md5(p)
            if kind == 'prefix' and not sv.startswith(v): sv = nv.md5(p)
        except OSError as e: st, sv = 'READ_ERROR', str(e)[:60]
        else:
            size = sum(len(b) for b in nv._direct_iter(p)) if not sv.startswith(v) else None
            st = 'OK' if sv.startswith(v) else ('ZERO_BYTES' if size == 0 else 'MISMATCH')
    if st != 'OK': bad += 1
    out.write(f'{sid}\t{rel}\t{v[:16]}\t{sv[:16]}\t{st}\n'); out.flush()
print(f'verified {n} files written since {SINCE}: {bad} not OK -> {S}/verify_since_{SINCE}.tsv')
