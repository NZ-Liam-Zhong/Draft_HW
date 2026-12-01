"""provisional.py S --add SID [SID ...] --reason R --owner O | --enforce-only : Usable/L1_PROVISIONAL.csv (sid, reason, owner, since) and the
L1_STATUS.csv note column (verdict untouched). USER-approved 2026-11-20. Release lock + HOLD_ALL guard, tmp + os.replace, RELEASE_LOG row.
enforce(rows, header_idx) is also called by l1status_sync.py and flip_valid.py so the note is never overwritten while a sid is listed."""
import csv, datetime, fcntl, io, os, sys
import sys as _sys_nv, os as _os_nv; _sys_nv.path.insert(0, _os_nv.path.dirname(_os_nv.path.abspath(__file__))); import nasverify as _nv; _nv.install(globals())  # server-side (O_DIRECT) verify of NAS writes, coordinator 2026-11-21
U = '/mnt/nas/Finished_Scenes/Usable_Scenes_1278'; P = f'{U}/L1_PROVISIONAL.csv'; HDR = ['sid', 'reason', 'owner', 'since']
def listed():
    return {r['sid']: r for r in csv.DictReader(open(P, newline=''))} if os.path.exists(P) else {}
def enforce(rows, c):
    pv = listed(); n = 0
    for r in rows[1:]:
        if r and r[c['scene_id']] in pv:
            want = 'PROVISIONAL: ' + pv[r[c['scene_id']]]['reason']
            if r[c['note']] != want: r[c['note']] = want; n += 1
    return n
def _w(path, text): open(path + '.tmp_release', 'w', newline='').write(text); os.replace(path + '.tmp_release', path)
if __name__ == '__main__':
    S = sys.argv[1]; a = sys.argv[2:]
    lk = open(f'{S}/.release.lock', 'w'); fcntl.flock(lk, fcntl.LOCK_EX)
    if os.path.exists(f'{S}/HOLD_ALL'): print('HOLD_ALL'); sys.exit(3)
    now = datetime.datetime.now(datetime.timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')
    if '--add' in a:
        sids = a[a.index('--add') + 1:a.index('--reason')]; reason = a[a.index('--reason') + 1]; owner = a[a.index('--owner') + 1]
        st = list(csv.reader(open(f'{U}/L1_STATUS.csv', newline=''))); ids = {r[0] for r in st[1:] if r}
        miss = [s for s in sids if s not in ids]
        if miss: print('not in L1_STATUS:', miss); sys.exit(2)
        cur = listed()
        for s in sids: cur[s] = {'sid': s, 'reason': reason, 'owner': owner, 'since': cur.get(s, {}).get('since') or now}
        o = io.StringIO(); w = csv.DictWriter(o, HDR, lineterminator='\n'); w.writeheader(); [w.writerow(cur[k]) for k in sorted(cur)]; _w(P, o.getvalue())
        lg = f'{U}/RELEASE_LOG.tsv'; lo = open(lg, newline='').read()
        _w(lg, lo + ''.join('\t'.join([datetime.datetime.now().astimezone().isoformat(timespec='seconds'), s, 'LABEL (L1 PROVISIONAL)', 'L1_PROVISIONAL.csv,L1_STATUS.csv note', f'verdict kept VALID; note PROVISIONAL: {reason}; owner {owner}', '-']) + '\n' for s in sids))
    st = list(csv.reader(open(f'{U}/L1_STATUS.csv', newline=''))); c = {k: i for i, k in enumerate(st[0])}
    n = enforce(st, c)
    o = io.StringIO(); csv.writer(o, lineterminator='\n').writerows(st); _w(f'{U}/L1_STATUS.csv', o.getvalue())
    open(f'{S}/HOLD_NOTES.txt', 'a').write(f'{now} PROVISIONAL: {len(listed())} listed; L1_STATUS notes set {n}\n'); print('provisional listed', len(listed()), 'notes set', n)
