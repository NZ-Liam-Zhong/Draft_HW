"""fr_bagsets: run the film exporter (rss_isaac_export) unchanged, adding two named particle sets per bag entity to the
manifest's particle_sets: "flap_tip" = EntityBag.top[-1] (the lip's free row) and "closed_end" = EntityBag.top[0] (the sewn
closed end), as the coordinator's triage (2026-11-12) maps doab_eval's flap_tip_centroid / closed_end_centroid.
Only manifest.json changes (no geometry / physics); a set the twin already defines is kept. Usage: python -m fr_bagsets <args>."""
import sys
import numpy as np
from rss_isaac_export import usd_export as ue
from rss_isaac_export.__main__ import main

_orig = ue._Exporter._particle_sets_manifest

def _with_bag_sets(self):
    out = _orig(self)
    paths = getattr(self, "deformable_paths", {})
    try:
        names = list(self.sim.names())
    except Exception:  # noqa: BLE001
        return out
    added = []
    for name in names:
        got = paths.get(name)
        if got is None:
            continue
        try:
            ent = self.sim[name].entity
        except Exception:  # noqa: BLE001
            continue
        top = getattr(ent, "top", None)
        if top is None or np.asarray(top).ndim != 2 or not np.asarray(top).size:
            continue
        top = np.asarray(top); parts = np.asarray(ent.particles).reshape(-1)
        local_of = {int(g): i for i, g in enumerate(np.asarray(got[1]).reshape(-1))}
        for set_name, row in (("flap_tip", top[-1]), ("closed_end", top[0])):
            vtx = [local_of[int(parts[int(v)])] for v in row if int(parts[int(v)]) in local_of]
            if vtx and set_name not in out.get(name, {}):
                out.setdefault(name, {})[set_name] = vtx; added.append(f"{name}/{set_name}")
    if added:
        self.notes.append(f"fr_bagsets: bag particle sets added {added} (flap_tip = top[-1], closed_end = top[0])")
    return out

ue._Exporter._particle_sets_manifest = _with_bag_sets

if __name__ == "__main__":
    sys.exit(main())
