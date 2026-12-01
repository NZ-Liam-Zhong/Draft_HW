"""fr_loosetape: run the film exporter unchanged except that a tape/label built stuck=False (contact adhesion) gets no
exported particle-body bonds. Contact adhesion makes bonds wherever the sheet presses a body during the export settle;
in Isaac those become permanent VtxXform attachments (no peel), so a label the twin starts loose was welded beside the
device (019ff5e2: 6 vertices bonded to red_device, label-device distance stuck at 47 mm). Usage: python -m fr_loosetape"""
import sys
import numpy as np
from rss_isaac_export import usd_export as ue
from rss_isaac_export.__main__ import main

_orig = ue._Exporter._np_cached

def _np(self, key, *a, **k):
    arr = _orig(self, key, *a, **k)
    if key != "attachment_particle_body_enabled" or arr is None:
        return arr
    loose, names = set(), []
    try:
        for name in self.sim.names():
            ent = getattr(self.sim[name], "entity", None)
            spec = getattr(ent, "spec", None)
            if spec is not None and type(spec).__name__.lower().find("tape") >= 0 and getattr(spec, "stuck", True) is False:
                loose |= set(map(int, np.asarray(ent.particles).reshape(-1))); names.append(name)
    except Exception:  # noqa: BLE001
        return arr
    if not loose:
        return arr
    p = _orig(self, "attachment_particle_body_particle")
    arr = np.array(arr, copy=True)
    m = np.isin(np.asarray(p), list(loose)) & arr.astype(bool)
    if m.any():
        arr[m] = False
        note = f"fr_loosetape: {int(m.sum())} contact-adhesion bond(s) of stuck=False tape {names} not exported (starts loose)"
        if note not in self.notes:
            self.notes.append(note)
    return arr

ue._Exporter._np_cached = _np

if __name__ == "__main__":
    sys.exit(main())
