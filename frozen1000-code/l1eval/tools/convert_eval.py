"""Convert EgoInfinity native eval task_definition.json -> RSS task_rss.json + doab_info.json.

Thresholds quoted from /home/test/EgoInfinity-v14:
  tools/native_goal_state.py:419   Upright: tilt_deg(body +Z vs world +Z) <= Thresholds.settle_rotation_deg
  egoinfinity/config.py:42         settle_rotation_deg = 5.0  -> cos(5 deg) = 0.99619
  egoinfinity/config.py:39         settle_seconds = 1.5 (final-state window)
  egoinfinity/config.py:38         penetration_m = 0.003 (OnTop |base - surface| bound, Inside contact bound)
  tools/native_goal_state.py:428-429 OnTop: upward contact + subject XY hull inside recipient XY hull + |base-floor|<=0.003
  tools/native_goal_state.py:430-436 Inside: cavity sections at floor+0.005..0.025, subject hull inside cavity, base < floor+0.005
  egoinfinity/templates.py:13-14,97,106  template tolerances ON_TOP_BELOW=0.01, ON_TOP_ABOVE=0.02, INSIDE_BELOW_FLOOR=0.015
  egoinfinity/sim/worker.py:30     STEP = 1/120 (physics step used by native_physics_pilot.py:352)
RSS containment tests the body ORIGIN against an axis-aligned box offset from the frame prim's
world origin (robosimstudio/assetlib/vocabulary/regions.py:39-73), so regions are given as
world-axis offsets from the frame body's origin.
"""
import json, math, sys
from pathlib import Path
import numpy as np
from pxr import Usd, UsdGeom, UsdPhysics, Gf

PEN = 0.003
COS_UP = round(math.cos(math.radians(5.0)), 5)


def _world_mesh_strict(stage, body_path, any_mesh=False):
    prim = stage.GetPrimAtPath(body_path)
    cache = UsdGeom.XformCache()
    body = cache.GetLocalToWorldTransform(prim)
    V, F = [], []
    for p in Usd.PrimRange(prim):
        if not p.IsA(UsdGeom.Mesh) or (not any_mesh and UsdGeom.Imageable(p).ComputeVisibility() == 'invisible'):
            continue
        if not any_mesh and p.HasAPI(UsdPhysics.CollisionAPI) and 'collision' in p.GetName():
            continue
        m = UsdGeom.Mesh(p)
        T = cache.GetLocalToWorldTransform(p)
        pts = m.GetPointsAttr().Get()
        off = len(V)
        V.extend([list(T.Transform(Gf.Vec3d(*v))) for v in pts])
        idx = list(m.GetFaceVertexIndicesAttr().Get()); s = 0
        for c in m.GetFaceVertexCountsAttr().Get():
            for j in range(1, c - 1):
                F.append([off + idx[s], off + idx[s + j], off + idx[s + j + 1]])
            s += c
    origin = np.array(body.ExtractTranslation())
    rot = Gf.Matrix4d(body).ExtractRotationQuat()
    return np.asarray(V), np.asarray(F), origin, rot



def world_mesh(stage, body_path):
    """fix-VM (2026-11-12): visual meshes as before; a body with none (only collision/invisible meshes) uses those."""
    V, F, o, r = _world_mesh_strict(stage, body_path)
    return (V, F, o, r) if len(V) else _world_mesh_strict(stage, body_path, any_mesh=True)


def _world_mesh_any(stage, body_path):
    return _world_mesh_strict(stage, body_path, any_mesh=True)


def ray_z(v, f, xy):  # same as native_goal_state.ray_z
    t = v[f]; a = t[:, 0, :2]; u = t[:, 1, :2] - a; w = t[:, 2, :2] - a; d = np.asarray(xy) - a
    det = u[:, 0] * w[:, 1] - u[:, 1] * w[:, 0]; ok = np.abs(det) > 1e-15
    s = np.divide(d[:, 0] * w[:, 1] - d[:, 1] * w[:, 0], det, out=np.zeros(len(det)), where=ok)
    r = np.divide(u[:, 0] * d[:, 1] - u[:, 1] * d[:, 0], det, out=np.zeros(len(det)), where=ok)
    ok &= (s >= -1e-10) & (r >= -1e-10) & (s + r <= 1 + 1e-10)
    return sorted(set(float(z) for z in (t[:, 0, 2] + s * (t[:, 1, 2] - t[:, 0, 2]) + r * (t[:, 2, 2] - t[:, 0, 2]))[ok]))


def cavity_extent(v, f, centre, floor, rim):
    """Inner half-extents along world +-x/+-y from centre: march outward until a ray from
    above hits surface higher than floor+0.015 (i.e. the wall)."""
    z = floor + 0.015
    out = {}
    for name, d in (('+x', (1, 0)), ('-x', (-1, 0)), ('+y', (0, 1)), ('-y', (0, -1))):
        r = 0.0
        while r < 0.5:
            r += 0.002
            hits = ray_z(v, f, centre + r * np.array(d))
            if not hits or hits[-1] > z:
                break
        out[name] = r - 0.002
    return out


def resting_heights(v, origin):
    lo, hi = v.min(0), v.max(0)
    # origin-to-bbox-face distances (body may rest on any face for a box-like object)
    dz_authored = origin[2] - lo[2]
    half = (hi - lo) / 2
    centre = (hi + lo) / 2
    return dz_authored, float(min(half)), float(np.linalg.norm(origin - centre) + max(half)), lo, hi



def _open_checks(stage, B, opens):
    """fix-VM extension (2026-11-12): Open(x) -> joint_position >= lower + min(90 deg, half the range) for every
    revolute joint under x's asset root whose range is not degenerate (fixed flaps are skipped)."""
    out = []
    for p in opens:
        obj = p["args"][0]; root = (B.get(obj) or {}).get("asset_root")
        if not root:
            continue
        for q in Usd.PrimRange(stage.GetPrimAtPath(root)):
            if not q.IsA(UsdPhysics.RevoluteJoint):
                continue
            j = UsdPhysics.RevoluteJoint(q); lo, hi = j.GetLowerLimitAttr().Get(), j.GetUpperLimitAttr().Get()
            if lo is None or hi is None or hi - lo < 5.0:
                continue
            thr = math.radians(lo + min(90.0, 0.5 * (hi - lo)))
            out.append({"measure": "joint_position", "args": {"a": obj, "joint": str(q.GetPath())}, "op": ">=",
                        "value": round(thr, 4), "units": "rad", "hold_s": 1.0, "predicate": "Open", "pred_args": [obj],
                        "source": f"Open: revolute {q.GetName()} at least halfway open (capped 90 deg) of [{lo:.1f}, {hi:.1f}] deg"})
    return out

def main(scene_dir, out_dir):
    scene_dir = Path(scene_dir); out = Path(out_dir); out.mkdir(parents=True, exist_ok=True)
    d = json.loads((scene_dir / 'task_definition.json').read_text())
    stage = Usd.Stage.Open(str(scene_dir / 'scene.usda'))
    B = d['native_object_bindings']
    B = {k: v for k, v in B.items() if v and v.get('body_paths')}  # fix-VM copy: skip bodiless (deformable) bindings
    body = {k: v['body_paths'][0] for k, v in B.items()}
    geo = {}
    def g(name):
        if name not in geo:
            geo[name] = world_mesh(stage, body[name])
        return geo[name]
    preds = d['success_conditions']['all_scene_predicates']
    seen = set(); uniq = []
    preds = [dict(p["condition"], negate=True) if p.get("predicate") == "Not" and isinstance(p.get("condition"), dict) else p
             for p in preds]  # fix-VM copy (2026-11-12): Not(P) -> P negated
    opens = [p for p in preds if p.get("predicate") == "Open"]
    preds = [p for p in preds if p.get("predicate") != "Open" and p.get("args")]
    skipped = [p for p in preds if any(x not in body for x in p['args'])]  # fix-VM copy: deformable args
    preds = [p for p in preds if p not in skipped]
    for p in preds:
        key = (p['predicate'], tuple(p['args']))
        if key not in seen:
            seen.add(key); uniq.append(p)
    checks = []; notes = []; regions = {}
    for p in uniq:
        P = p['predicate']; a = p['args'][0]; ap = body[a].split('/')[2]
        if P == 'Upright':
            checks.append({'measure': 'upright', 'args': {'a': body[a]}, 'op': '>=', 'value': COS_UP, 'hold_s': 1.0,
                           'source': 'native_goal_state.py:419 tilt<=5deg (config.py:42)', 'predicate': P, 'pred_args': p['args']})
            continue
        b = p['args'][1]
        av, af, ao, _ = g(a); bv, bf, bo, _ = g(b)
        dz_auth, rmin, rmax, alo, ahi = resting_heights(av, ao)
        a_half_xy = float(min((ahi - alo)[:2]) / 2)
        bc = (bv.min(0)[:2] + bv.max(0)[:2]) / 2
        hits = ray_z(bv, bf, bc)
        surf = hits[-1] if hits else float(bv[:, 2].max())
        rim = float(bv[:, 2].max())
        # which resting height band to use for the subject origin
        upright_req = any(q['predicate'] == 'Upright' and q['args'][0] == a for q in uniq)
        dynamic_subject = a in [q['args'][0] for q in uniq if q['predicate'] in ('Inside', 'OnTop')] and B[a] is not None
        if upright_req or b in ('table', 'table_1', 'glass_table'):
            lo_h, hi_h = dz_auth, dz_auth  # subject keeps authored (upright) orientation
        else:
            lo_h, hi_h = rmin, rmax
        if P == 'Inside':
            ext = cavity_extent(bv, bf, bc, surf, rim)
            shrink = a_half_xy
            xy = [bc[0] - bo[0] - (ext['-x'] - shrink), bc[1] - bo[1] - (ext['-y'] - shrink),
                  bc[0] - bo[0] + (ext['+x'] - shrink), bc[1] - bo[1] + (ext['+y'] - shrink)]
            zr = [surf - bo[2] + lo_h - 0.005, min(rim - bo[2] + hi_h, surf - bo[2] + hi_h + 0.01)]
            src = 'native_goal_state.py:430-436 (cavity at floor+0.005..0.025, base<floor+0.005); templates.py:97'
            reg_note = {'cavity_floor_world_z': surf, 'rim_world_z': rim, 'cavity_half_extents_m': ext,
                        'xy_shrunk_by_subject_min_half_xy_m': shrink}
        else:  # OnTop
            xmin, ymin = bv.min(0)[:2]; xmax, ymax = bv.max(0)[:2]
            shrink = a_half_xy if b not in ('table', 'table_1', 'glass_table') else 0.0
            xy = [xmin - bo[0] + shrink, ymin - bo[1] + shrink, xmax - bo[0] - shrink, ymax - bo[1] - shrink]
            zr = [surf - bo[2] + lo_h - 0.01, surf - bo[2] + hi_h + 0.02]
            src = 'native_goal_state.py:428-429 (hull-in-hull, |base-surface|<=0.003, upward contact); band tol templates.py:13'
            reg_note = {'support_surface_world_z_at_centre': surf, 'support_top_world_z': rim}
        region = {'frame': body[b], 'xy_ranges': [round(x, 4) for x in xy], 'z_range': [round(z, 4) for z in zr],
                  'convention': 'world-axis offsets [x0,y0,x1,y1] / [z0,z1] from frame body origin (RSS region_bounds)'}
        neg = bool(p.get('negate'))
        checks.append({'measure': 'containment', 'args': {'a': body[a], 'b': region}, 'op': '<' if neg else '>=',
                       'value': 0.5 if neg else 1.0, 'hold_s': 1.0, 'source': src + (' NEGATED (Not)' if neg else ''),
                       'predicate': ('Not' + P) if neg else P, 'pred_args': p['args']})
        if P == 'OnTop' and not p.get('negate'):
            checks.append({'measure': 'height', 'args': {'a': body[a]}, 'op': '>=',
                           'value': round(surf + lo_h - 0.01, 4), 'hold_s': 1.0,
                           'source': 'OnTop base not below support surface (absolute world z at authored support pose)',
                           'predicate': P, 'pred_args': p['args']})
        regions[f'{P}({a},{b})'] = dict(reg_note, subject_origin_above_base_authored_m=dz_auth,
                                        subject_rest_band_m=[lo_h, hi_h], frame_origin_world=bo.tolist())
    checks += _open_checks(stage, B, opens)
    task = {'task': d['task'], 'source': 'task_definition.json success_conditions.all_scene_predicates (conjunction ALL)',
            'success': {'checks': checks},
            'not_converted': [f"{p['predicate']}{tuple(p['args'])}: deformable argument (no rigid body)" for p in skipped] + ['robot not touching/supporting subject (retained_source_final_clause; embodiment-dependent)',
                              'eval requires positive upward contact impulse subject->recipient (native_goal_state.py:426-429)']}
    (out / 'task_rss.json').write_text(json.dumps(task, indent=2))
    cams = [str(p.GetPath()) for p in stage.Traverse() if p.IsA(UsdGeom.Camera)]
    phys = [str(p.GetPath()) for p in stage.Traverse() if p.IsA(UsdPhysics.Scene)]
    tsp = None
    for ph in phys:
        a = stage.GetPrimAtPath(ph).GetAttribute('physxScene:timeStepsPerSecond')
        if a and a.HasAuthoredValue(): tsp = a.Get()
    info = {'scene': scene_dir.name, 'stage_file': 'scene.usda (sublayers original/native_package/scene.usdz)',
            'stage_nas_path': str(scene_dir / 'scene.usda'),
            'up_axis': UsdGeom.GetStageUpAxis(stage), 'meters_per_unit': UsdGeom.GetStageMetersPerUnit(stage),
            'objects': {k: {'asset_root': v['asset_root'], 'body_prim': v['body_paths'][0],
                            'prim_name': v['body_paths'][0].split('/')[2],
                            'world_origin': [round(x, 4) for x in g(k)[2].tolist()] if k in geo else None} for k, v in B.items()},
            'task_objects': sorted({x for p in uniq for x in p['args']}),
            'physics_scene': phys, 'physics_timeStepsPerSecond_declared': tsp,
            'physics_step_used_by_eval_pipeline': '1/120 s (egoinfinity/sim/worker.py:30), PROBE_STEP 1/1000 first steps',
            'gravity': [0, 0, -9.81], 'cameras': cams, 'region_geometry': regions}
    (out / 'doab_info.json').write_text(json.dumps(info, indent=2, default=float))
    print(json.dumps({'checks': [(c['measure'], c['args'].get('b', {}).get('xy_ranges') if isinstance(c['args'].get('b'), dict) else None,
                                  c['args'].get('b', {}).get('z_range') if isinstance(c['args'].get('b'), dict) else None, c['value']) for c in checks],
                      'regions': regions, 'cams': cams, 'tsp': tsp}, indent=1, default=float))


if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2])
