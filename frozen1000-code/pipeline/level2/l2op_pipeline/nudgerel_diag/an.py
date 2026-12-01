#!/usr/bin/env python3
# Nudge-release analysis (inbox 22:49Z). Reproduces each nudge target from the trial seed (robust_routine: default_rng(seed),
# per object in task_objects order: u=normal(3), d=uniform(2,5 mm), ax=normal(3), ang=uniform(2,5 deg)).
# For each FAILING trial (baseline pass, after fail): culprit = object with largest after_settle_2s displacement.
#   moved_during_hold: culprit already off target at end of the 0.4 s servo (nudge_achieved dp > target d + 3 mm or drot > target+5 deg)
#   moved_after_release: culprit at target at end of hold, then moves > 5 mm / 5 deg more during the 2 s settle
#   no_big_move: no object moved > 5 mm / 5 deg beyond the hold (check flipped by a small move)
# Also: target z (lift) of culprit, and relative target offset culprit vs other task objects (weld shear during the hold).
import json, sys, os, glob, numpy as np
sel = {l.split('\t')[0]: l.rstrip('\n').split('\t') for l in open(sys.argv[1])}
mpm = set(x.strip() for x in open('/tmp/l2op_wait/mpm_exclude.txt') if x.strip())
rows = []; out = open(sys.argv[2], 'w')
out.write('sid\trobust\ttrial\tkind\tculprit\tcls\thold_dp_mm\tsettle_dp_mm\tsettle_drot\ttarget_d_mm\ttarget_dz_mm\tmax_rel_target_mm\tn_obj\tseed_ok\n')
for sid, (s, rv, l1) in sel.items():
    if any(m in sid for m in mpm): continue
    for f in sorted(glob.glob(f'rj/{sid}/*/robust.json')):
        R = json.load(open(f)); tr = R.get('trial', os.path.basename(os.path.dirname(f)))
        if R.get('baseline_pass') is not True or R.get('after_pass') is not False: continue
        A = R.get('after_settle_2s') or {}
        if not A: continue
        kind = tr[0]
        H = R.get('nudge_achieved') or {}
        T = R.get('nudge_target') or {}
        names = list((R.get('task_objects') or A).keys())
        tz = {}; tvec = {}; seed_ok = ''
        if kind == 'n':
            rng = np.random.default_rng(int(tr[1:])); ok = True
            for nm in names:
                u = rng.normal(size=3); u /= np.linalg.norm(u); d = rng.uniform(0.002, 0.005)
                rng.normal(size=3); rng.uniform(2.0, 5.0)
                tvec[nm] = u * d * 1000; tz[nm] = u[2] * d * 1000
                if nm in T and abs(T[nm]['d_mm'] - round(d * 1000, 2)) > 0.02: ok = False
            seed_ok = str(ok)
        def grow(nm):
            a = A[nm]; h = H.get(nm, {'dp_mm': 0, 'drot_deg': 0})
            return max(a['dp_mm'] - h['dp_mm'], (a['drot_deg'] - h['drot_deg']) * 1.0)
        cul = max(A, key=lambda nm: A[nm]['dp_mm'] + A[nm]['drot_deg'])
        a = A[cul]; h = H.get(cul, {'dp_mm': 0.0, 'drot_deg': 0.0}); t = T.get(cul, {'d_mm': 0, 'rot_deg': 0})
        if kind == 'n' and (h['dp_mm'] > t['d_mm'] + 3 or h['drot_deg'] > t['rot_deg'] + 5):
            cls = 'moved_during_hold'
        elif a['dp_mm'] - h['dp_mm'] > 5 or a['drot_deg'] - h['drot_deg'] > 5:
            cls = 'moved_after_release' if kind == 'n' else 'moved_in_shake'
        else:
            cls = 'no_big_move'
        rel = max((np.linalg.norm(tvec[cul] - tvec[o]) for o in tvec if o != cul), default=0.0) if tvec else 0.0
        out.write(f"{sid}\t{rv}\t{tr}\t{kind}\t{cul}\t{cls}\t{h['dp_mm']}\t{a['dp_mm']}\t{a['drot_deg']}\t{t.get('d_mm','')}\t"
                  f"{round(tz.get(cul, 0.0), 2) if tz else ''}\t{round(float(rel), 2)}\t{len(names)}\t{seed_ok}\n")
out.close()
