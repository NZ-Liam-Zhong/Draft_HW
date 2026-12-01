"""fr_skinsurface: run the film exporter unchanged except for cloths/bags a twin re-skinned for display only
(film_visual.apply_clear_film_skin: handle.triangles emptied, a 1e-6 marker point_radius, handle.surface = seams).
Those still simulate as shells (entity + Newton model keep every triangle), so they are exported as SURFACE
deformables from the entity's own mesh (entity.surface() faces) instead of a visual-only snapshot.
019fd5ca seg_2: all 9 sleeves were visual-only, so clear_sleeve had no prim. Usage: python -m fr_skinsurface <args>."""
import sys
import numpy as np
from rss_isaac_export import usd_export as ue
from rss_isaac_export.__main__ import main

_orig = ue._Exporter._deformable_kind

def _kind(self, h, spec, parts):
    k = _orig(self, h, spec, parts)
    cls = type(spec).__name__ if spec is not None else ""
    if k != "particles" or not ("Bag" in cls or "Cloth" in cls):
        return k
    if float(getattr(h, "point_radius", 0.0) or 0.0) >= 1e-4 or getattr(h, "surface", None) is None:
        return k
    try:
        ent = self.sim[spec.name].entity
        verts, faces = ent.surface()[:2]
        faces = np.asarray(faces, np.int64).reshape(-1, 3)
    except Exception as e:  # noqa: BLE001
        self.notes.append(f"fr_skinsurface: {getattr(spec, 'name', '?')}: no entity mesh ({e}); left as is")
        return k
    if len(verts) != len(np.asarray(parts).reshape(-1)) or not faces.size:
        self.notes.append(f"fr_skinsurface: {spec.name}: entity mesh {len(verts)} pts != {len(np.asarray(parts).reshape(-1))} particles; left as is")
        return k
    h.triangles = faces; h.point_radius = 0.0; h.surface = None
    self.notes.append(f"fr_skinsurface: {spec.name} ({cls}) display-skinned; exported as a surface deformable ({len(faces)} triangles from the entity)")
    return "surface"

ue._Exporter._deformable_kind = _kind

if __name__ == "__main__":
    sys.exit(main())
