def world_aabb(world, path):
    """World AABB of any prim (a collider prim's own transform and scale included). world.bbox(<collider path>)
    combines the collider's self-relative bound with its BODY pose, which drops the collider's local offset/scale
    (019fea70: the desk's extent came out wrong)."""
    from pxr import Usd, UsdGeom
    prim = world._stage.GetPrimAtPath(world.paths.get(path, path))
    cache = UsdGeom.BBoxCache(Usd.TimeCode.Default(), [UsdGeom.Tokens.default_, UsdGeom.Tokens.guide])
    r = cache.ComputeWorldBound(prim).ComputeAlignedRange()
    return tuple(r.GetMin()), tuple(r.GetMax())


# -------------------------------------------------------------------------------------------------- edge push
def _support_under(world, path, lo, hi):
    """Largest-footprint collider under the part's centre (desk, counter), with its world AABB, or None."""
    ctr = (0.5 * (lo[0] + hi[0]), 0.5 * (lo[1] + hi[1]))
    hits = world.overlap((ctr[0], ctr[1], float(lo[2]) - 0.003), (0.004, 0.004, 0.002), ignore=("/World/Doab", path))
    best = None
    for h in hits or ():
        try:
            slo, shi = world_aabb(world, h)
        except Exception:  # noqa: BLE001
            continue
        area = (shi[0] - slo[0]) * (shi[1] - slo[1])
        if best is None or area > best[0]:
            best = (area, h, slo, shi)
    return best


def _pts_box(world, obj):
    """Current simulated world AABB of a part from its collision points (lo, hi)."""
    import numpy as np
    pts = np.asarray(world.points(obj))
    return tuple(float(v) for v in pts.min(0)), tuple(float(v) for v in pts.max(0))


