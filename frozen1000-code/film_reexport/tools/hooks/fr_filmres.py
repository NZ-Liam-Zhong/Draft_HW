"""fr_filmres: run the film exporter (rss_isaac_export) unchanged except that the SIMULATION mesh of selected film
sheets is split finer (the exporter's own conforming uniform_split, the --cloth-sim-edge path), per entity instead of
scene-wide. Requested by the coordinator 2026-11-15T15:31Z (fg1: ties land in 15 mm film-vertex gaps of the pouch
films in 39fc7ea2 / b0d62d1d / raw_81aae000 and edge ties slip through).
Why: PhysX's surface deformable meets a rigid shape at its vertices, so a capsule of radius r passes a film whose
triangle centroids lie farther than r + the film's rest offset from every vertex. For an edge s the centroid is
s / sqrt(3) from its vertices -> the film holds the capsule when s <= sqrt(3) (r + rest_offset). This is geometry of
the twin's own items (rod radius, the bag's 1 mm SuperDex stand-off), not a tuned number.
The split keeps the original vertices (attachments, pinned sets, particle-set indices unchanged) and maps rest and
state exactly; material (E, h, rho_A) unchanged; bending keeps its calibration (valid 4-12 mm meshes).
Env:
  FR_FILMRES_EDGE   target median sim edge [m] (required, e.g. 0.0045)
  FR_FILMRES_MATCH  regex on the deformable prim path (default: all surface deformables)
Usage: FR_EXPORT_MOD=fr_filmres python -m fr_filmres <args>."""
import os
import re
import sys

from rss_isaac_export import usd_export as ue
from rss_isaac_export.__main__ import main

_orig = ue._Exporter._surface_deformable
_EDGE = float(os.environ.get("FR_FILMRES_EDGE", "0") or 0)
_MATCH = re.compile(os.environ.get("FR_FILMRES_MATCH", ".*"))


def _surface_deformable(self, path, h, parts, pq, rest, spec):
    if _EDGE <= 0 or not _MATCH.search(str(path)):
        return _orig(self, path, h, parts, pq, rest, spec)
    old = self.opts.cloth_sim_edge_m
    object.__setattr__(self.opts, "cloth_sim_edge_m", _EDGE)
    try:
        ok = _orig(self, path, h, parts, pq, rest, spec)
    finally:
        object.__setattr__(self.opts, "cloth_sim_edge_m", old)
    self.counts["fr_filmres_sheets"] += 1
    self.notes.append(f"fr_filmres: {path} sim mesh split to target edge {_EDGE * 1000:.2f} mm")
    return ok


ue._Exporter._surface_deformable = _surface_deformable

if __name__ == "__main__":
    if _EDGE <= 0:
        sys.exit("fr_filmres: FR_FILMRES_EDGE not set")
    sys.exit(main())
