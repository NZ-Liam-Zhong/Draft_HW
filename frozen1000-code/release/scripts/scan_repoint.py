"""scan_repoint.py S : GO when every L1 result row for egoinfinity__<fid> says GOAL VALID."""
import csv, glob, json, os, sys
S = sys.argv[1]
done = set(open(f'{S}/released.txt').read().split())
_N = '/mnt/nas/Finished_Scenes/Usable_Scenes_1278'
ids = sorted(r['frozen_id'] for r in csv.DictReader(open(f'{_N}/FROZEN1000_PATHS.csv')) if r['scene_id'].startswith('eval_')
             and (os.path.isdir(f"{_N}/egoinfinity__{r['frozen_id']}") or os.path.isdir(f"/mnt/nas/Finished_Scenes/rss/egoinfinity__{r['frozen_id']}")))
res = {}
for f in sorted(glob.glob(os.path.expanduser('~/Desktop/*l1*results*.csv'))):
    try: rows = list(csv.DictReader(open(f)))
    except Exception: continue
    for r in rows:
        sc = r.get('scene', '')
        if sc.startswith('egoinfinity__'):
            v = (r.get('corrected_verdict') or r.get('verdict') or '').strip()
            res.setdefault(sc[len('egoinfinity__'):], []).append((os.path.basename(f), v))
_l1s = {}
try:
    for _r in csv.DictReader(open(os.path.expanduser('~/Desktop/frozen1000_L1_STATUS.csv'))): _l1s[_r['id']] = _r.get('l1_verdict', '')
except Exception: pass
_hold = set(open(f'{S}/repoint_hold.txt').read().split()) if os.path.exists(f'{S}/repoint_hold.txt') else set()
for fid in ids:
    if fid in done: continue
    if fid in _hold: print('  REPOINT', fid, 'HOLD: repoint_hold (waiting for rebuild)'); continue
    res[fid] = [(f_, 'GOAL VALID' if v_ == 'new_verdict=True' and _l1s.get(fid) == 'VALID' else v_) for f_, v_ in res.get(fid, [])]
    rr = res.get(fid, [])
    vs = {v for _, v in rr}
    if not rr: print('  REPOINT', fid, 'waiting: no L1 result for egoinfinity__' + fid)
    elif vs == {'GOAL VALID'}: print(f'REPOINT_GO {fid}')
    else: print('  REPOINT', fid, 'HOLD: L1 results', rr)
