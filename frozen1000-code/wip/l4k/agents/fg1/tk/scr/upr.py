import sys, json, numpy as np
from pxr import Usd, UsdGeom
st = Usd.Stage.Open(sys.argv[1]); gdir = sys.argv[2]
g = json.load(open(gdir + '/goal.json'))
for b, v in g['deformable_points'].items():
    p = st.GetPrimAtPath('/root/Deformables/' + b)
    m = [c for c in Usd.PrimRange(p) if c.IsA(UsdGeom.Mesh)][0]
    xf = np.array(UsdGeom.Xformable(m).ComputeLocalToWorldTransform(0))
    pts = np.array(UsdGeom.Mesh(m).GetPointsAttr().Get()); ref = pts @ xf[:3, :3] + xf[3, :3]
    rest = m.GetAttribute('omniphysics:restShapePoints').Get()
    cur = np.load(gdir + '/' + v['file'])
    proj = (ref - ref.mean(0)) @ np.array([1.0, 0, 0]); lo, hi = np.quantile(proj, [.1, .9])
    vv = cur[proj >= hi].mean(0) - cur[proj <= lo].mean(0)
    out = {'n': len(ref), 'upright': round(float(vv[2] / np.linalg.norm(vv)), 3), 'mouth_dir': np.round(vv / np.linalg.norm(vv), 3).tolist()}
    if rest is not None:
        R = np.array(rest); pr = (R - R.mean(0)); out['rest_ext'] = np.round(np.ptp(R, 0), 3).tolist(); out['start_ext'] = np.round(np.ptp(ref, 0), 3).tolist()
        out['rest_corr_x'] = round(float(np.corrcoef(pr[:, 0], proj)[0, 1]), 3); out['rest_corr_y'] = round(float(np.corrcoef(pr[:, 1], proj)[0, 1]), 3)
    print(b, out)
