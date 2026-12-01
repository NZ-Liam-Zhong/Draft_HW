"""Failing-then-passing test for containment b_set on a bag container (fc14daef: ONE film 'mailers' = mailer_01..11,
coincident at rest). Offline: the real verify_test bundle (scene.usda dc981a16) + twin, poses edited in the USD
stage in memory, doab_eval's static USD read (no sim). Usage: <isaac python> t_bset.py <toolkit dir> <bundle> <twin>
States:  S0 rest (crafts lie on the stack)
         S1 mailer_02 lifted 30 mm and folded shut over craft_02 (far half over the near half, gap craft + 3 mm)
         S2 mailer_02 lifted 30 mm (flat), craft_02 lying ON it, mailer_03 lifted over the craft (sandwiched
            between two different mailers, inside neither)"""
import sys, json, numpy as np
sys.path.insert(0, sys.argv[1]); import doab_eval as de
from pxr import Usd, UsdGeom, Gf, Sdf
B, T = sys.argv[2], sys.argv[3]
man = json.load(open(B + '/manifest.json')); ps = man['particle_sets']['mailers']
info = de.load_twin_info(T, bundle=B)
def mk(st):
    # harness only: without Kit the PhysX deformable schema is not registered, so the stage scan cannot see the film;
    # register it as level1's live stage does (body prim == points prim for this export)
    sc = de.Scene(B, T, st, twin_info=info, physx=None, manifest=man)
    sc.deformables.setdefault('/root/Deformables/mailers', '/root/Deformables/mailers')
    return sc
def scene(state):
    lay = Sdf.Layer.FindOrOpen(B + '/scene.usda'); lay.Reload(True)  # fresh: edits of the last state discarded
    st = Usd.Stage.Open(lay)
    mp = st.GetPrimAtPath('/root/Deformables/mailers'); pa = mp.GetAttribute('points')
    P = np.array(pa.Get(), float); cr = st.GetPrimAtPath('/root/Objects/craft_02')
    m2, m3 = ps['mailer_02'], ps['mailer_03']
    th = 0.0
    if state != 'S0':
        P[m2] += [0, 0, 0.03]
        c2 = P[m2].mean(0)
        x = UsdGeom.Xformable(cr); M = x.ComputeLocalToWorldTransform(0); cur = np.array(M.ExtractTranslation())
        th = TH
        if state == 'S1':
            # the mailer is an unfolded flat sheet at rest: FOLD it about its y mid-line (the far half laid over the
            # near half, craft thickness + 3 mm above it) -> a closed pocket; craft_02 centred in the folded half
            q = P[m2]; ymid = (q[:, 1].min() + q[:, 1].max()) / 2; far = np.array(m2)[q[:, 1] > ymid]
            P[far, 1] = 2 * ymid - P[far, 1]; P[far, 2] += th + 0.003
            q = P[m2]; near = np.setdiff1d(np.array(m2), far); near = P[near]  # the unfolded (bottom) half
            tgt = [(q[:, 0].min() + q[:, 0].max()) / 2, (q[:, 1].min() + ymid) / 2, near[:, 2].max() + 0.0015 + th / 2]
        else:
            tgt = [c2[0], c2[1], P[m2][:, 2].max() + 0.0005 + th / 2]
            P[m3] += [0, 0, (P[m2][:, 2].max() + 0.0005 + th + 0.001) - P[m3][:, 2].min()]
        pa.Set([Gf.Vec3f(*map(float, p)) for p in P])
        d = np.array(tgt) - CEN_OFF - cur  # move so the collision centre lands on tgt
        ops = x.GetOrderedXformOps(); t = [o for o in ops if o.GetOpType() == UsdGeom.XformOp.TypeTranslate][0]
        t.Set(Gf.Vec3d(*(np.array(t.Get()) + d)))
    return mk(st)
# craft thickness / centre offset from the rest stage
s = mk(Usd.Stage.Open(B + '/scene.usda'))
lo, hi = s.aabb('craft_02')[:2]; TH = float(hi[2] - lo[2]); cen = (np.array(lo) + np.array(hi)) / 2
org = np.array(UsdGeom.Xformable(s.stage.GetPrimAtPath('/root/Objects/craft_02')).ComputeLocalToWorldTransform(0).ExtractTranslation())
CEN_OFF = cen - org; BOT = 0.0
print('craft_02 thickness %.4f m, centre-origin %s' % (TH, CEN_OFF.round(4)))
want = {('S0', None): None, ('S1', 'mailer_02'): 1.0, ('S1', 'mailer_05'): 0.0, ('S2', None): None,
        ('S2', 'mailer_02'): 0.0, ('S2', 'mailer_03'): 0.0, ('S1', None): None, ('S0', 'mailer_02'): 0.0, ('S0', 'mailer_99'): 'UNMEAS'}
ok = True
for (stn, bs), w in want.items():
    sc = scene(stn); chk = {'measure': 'containment', 'args': {'a': 'craft_02', 'b': 'mailers', **({'b_set': bs} if bs else {})},
                           'op': '>=', 'value': 0.95}
    r = sc.measure(chk)  # the evaluator's full path (arg gate included), as level1 calls it
    v, det = r.get('value'), r.get('detail') or {}
    err = det.get('unmeasurable', '')[:110] or None
    good = (w is None) or (v is None and w == 'UNMEAS' and bool(err)) or (v is not None and w != 'UNMEAS' and abs(v - w) < 1e-6)
    ok &= good
    print(stn, bs, 'value', None if v is None else round(float(v), 4), 'want', w, 'OK' if good else 'BAD', err or {k: det.get(k) for k in ('box', 'centre')})
print('RESULT', 'PASS' if ok else 'FAIL')
