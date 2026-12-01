"""fr_pocketsets: run the film exporter (rss_isaac_export) unchanged, adding named particle sets for multi-pocket bag
entities (entity.bag_grids = list of dict(name, top, bottom, indices), e.g. mailer_group.StackedMailers: 11 disconnected
sewn mailers in one shell). Requested by tri3 via the coordinator 2026-11-15T05:21Z for egoinfinity__fc14daef.
Sets per pocket P (P = bag_grids[k]['name'], e.g. mailer_01):
  P                       all particles of that pocket
  P/top/lip_tip_row       top[-1]  (free row of the lip, as fr_bagsets' flap_tip)
  P/top/fold_landing_row  top[nx - lip_rows] where nx = last sewn-mouth row (= bottom.shape[0]-1) and lip_rows =
                          top.shape[0]-1-nx: the top-layer row the lip tip lands on when the lip is folded flat back about
                          the mouth row (mirror image of the lip about the fold line; pure geometry, no tuning).
plus entity-level top/lip_tip_row and top/fold_landing_row for entity.top (the uppermost pocket, component 1).
Only manifest.json changes (no geometry / physics); a set the twin already defines is kept.
Usage: python -m fr_pocketsets <args>."""
import sys
import numpy as np
from rss_isaac_export import usd_export as ue
from rss_isaac_export.__main__ import main

_orig = ue._Exporter._particle_sets_manifest


def _rows(top, bottom):
    top = np.asarray(top); nx = np.asarray(bottom).shape[0] - 1
    lip_rows = top.shape[0] - 1 - nx
    if lip_rows < 1 or nx - lip_rows < 0:
        return None
    return top[-1], top[nx - lip_rows]


def _with_pocket_sets(self):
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
        grids = getattr(ent, "bag_grids", None)
        if not grids:
            continue
        parts = np.asarray(ent.particles).reshape(-1)
        local_of = {int(g): i for i, g in enumerate(np.asarray(got[1]).reshape(-1))}

        def loc(vs):
            return [local_of[int(parts[int(v)])] for v in np.asarray(vs).reshape(-1) if int(parts[int(v)]) in local_of]

        sets = []
        for g in grids:
            p = str(g["name"]); sets.append((p, g["indices"]))
            r = _rows(g["top"], g["bottom"])
            if r is not None:
                sets += [(f"{p}/top/lip_tip_row", r[0]), (f"{p}/top/fold_landing_row", r[1])]
        if getattr(ent, "top", None) is not None and getattr(ent, "bottom", None) is not None:
            r = _rows(ent.top, ent.bottom)
            if r is not None:
                sets += [("top/lip_tip_row", r[0]), ("top/fold_landing_row", r[1])]
        for set_name, vs in sets:
            vtx = loc(vs)
            if vtx and set_name not in out.get(name, {}):
                out.setdefault(name, {})[set_name] = vtx; added.append(f"{name}/{set_name}:{len(vtx)}")
    if added:
        self.notes.append(f"fr_pocketsets: pocket particle sets added {added}")
    return out


ue._Exporter._particle_sets_manifest = _with_pocket_sets

if __name__ == "__main__":
    sys.exit(main())
