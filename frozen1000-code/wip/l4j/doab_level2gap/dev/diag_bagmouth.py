# diag_bagmouth.py: no motion. For each film bag in $DIAG_BAGS (comma list): is the sim point set indexed like the
# stage mesh (rest triangles)? boundary loop (= mouth of a pouch) from the triangles, mouth centre / inward
# direction / width / top-layer height now; nearest seal mechanism strips; layer gap at the mouth.
import json as _json
import os as _os
import sys as _sys
import numpy as _np
_sys.path[:0] = [_os.path.expanduser("~/rss/isaac_doab/level2"), _os.path.expanduser("~/rss/l2gap_dev/code")]
import mech_prims as MP  # noqa: E402

out = {}
for bag in [b for b in _os.environ.get("DIAG_BAGS", "").split(",") if b]:
    try:
        out[bag] = MP.bag_mouth(world, bag)  # noqa: F821
    except Exception as exc:  # noqa: BLE001
        import traceback
        out[bag] = {"error": repr(exc), "tb": traceback.format_exc()[-600:]}
log("DIAGMOUTH " + _json.dumps(out, default=lambda x: _np.round(_np.asarray(x, float), 4).tolist()))  # noqa: F821
