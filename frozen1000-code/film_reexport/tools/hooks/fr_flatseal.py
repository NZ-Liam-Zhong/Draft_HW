"""fr_flatseal: run the film exporter unchanged except that, for the seals named in FR_FLATSEAL (comma list), each
closed-state FixedJoint's mated pose (top strip relative to bottom strip) is captured from the bag's FLAT mouth, i.e.
its particles as built (model.particle_q, the exporter's own rest shape) instead of the settled state. The strips
themselves stay where the settled bag puts them; only the pose the seal re-closes to changes.
Coordinator 2026-11-14 22:20Z, d69e00640c: seal_05's strip was captured from pouch_05 lying on the supply pile
(gaps 0.6/3.3/4.1 mm vs 0-1.3 mm for the other seals). Usage: FR_FLATSEAL=seal_05 python -m fr_flatseal <args>."""
import json, os
import numpy as np
from rss_isaac_export import usd_export as ue
from rss_isaac_export.__main__ import main

NAMES = {s for s in os.environ.get("FR_FLATSEAL", "").split(",") if s}
_orig = ue._Exporter._seal

def _frame(tops, bots, npts):
    n = np.mean([t.mean(0) - b.mean(0) for t, b in zip(tops, bots)], axis=0); n = n / max(np.linalg.norm(n), 1e-12)
    spread = np.concatenate(tops) - np.concatenate(tops).mean(0); spread = spread - np.outer(spread @ n, n)
    across = np.linalg.svd(spread, full_matrices=False)[2][0]
    if npts > 1 and float(np.dot(tops[-1].mean(0) - tops[0].mean(0), across)) < 0.0:
        across = -across
    return np.stack([np.cross(across, n), across, n], axis=1)

def _seal(self, m, scope, bag, local_of, pq):
    _orig(self, m, scope, bag, local_of, pq)
    if m.spec.name not in NAMES:
        return
    from pxr import Gf
    rest = np.asarray(self._np("particle_q"), float)
    pts = list(m.points)
    tops = [rest[np.asarray(p.a_nodes)] for p in pts]; bots = [rest[np.asarray(p.b_nodes)] for p in pts]
    rot = _frame(tops, bots, len(pts))
    rels, log = [], []
    for k, (t, b) in enumerate(zip(tops, bots)):
        rp = (t.mean(0) - b.mean(0)) @ rot
        j = self.stage.GetPrimAtPath(f"{scope}/closed_{k}")
        old = j.GetAttribute("physics:localPos0").Get()
        j.GetAttribute("physics:localPos0").Set(Gf.Vec3f(*map(float, rp)))
        j.GetAttribute("physics:localRot0").Set(Gf.Quatf(1.0, 0.0, 0.0, 0.0))
        rels.append({"p": [float(v) for v in rp], "q": [0.0, 0.0, 0.0, 1.0]})
        log.append(f"{k}: settled {[round(float(v) * 1e3, 2) for v in old]} mm -> flat {[round(float(v) * 1e3, 2) for v in rp]} mm")
    d = self.mechanism_descriptors[-1]
    for k, pp in enumerate(d["params"].get("points", [])):
        pp["rel_pose"] = rels[k]
    d["params"]["rel_pose"] = rels[0]
    d["params"]["mated_capture"] = "flat mouth (bag as built, model.particle_q) via fr_flatseal"
    self.stage.GetPrimAtPath(scope).SetCustomDataByKey("rss:mechanism", json.dumps(d))
    self.notes.append(f"fr_flatseal: seal {m.spec.name!r} mated pose from the flat mouth: " + "; ".join(log))

ue._Exporter._seal = _seal

if __name__ == "__main__":
    raise SystemExit(main())
