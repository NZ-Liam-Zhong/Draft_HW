"""ring_axis.py STAGED AXES.json : GX011078 upright checks -> per-container signed local_axis (fixer2h; comp_conv PCA-axis
precedent). Axis = the container's axis of revolution in its body frame (revaxis.py: the direction whose cross-sections of the
visual mesh are most circular; plain PCA picks a diameter for the squat cups), signed narrow end -> lid."""
import json, sys
from pathlib import Path
S = Path(sys.argv[1]); tr = json.loads((S / "doab/task_rss.json").read_text()); AX = json.load(open(sys.argv[2]))
for c in tr["success"]["checks"]:
    if c.get("measure") != "upright" or not c.get("ring_fixer2"): continue
    i = str(int(c["args"]["a"].split("/")[2].split("_")[1])); c["args"]["local_axis"] = AX[i]; c["axis_fixer2h"] = True
    c["source"] = ("fixer2h: a container seated in a ring stands within ~11 deg of vertical, measured on its own axis of revolution "
                   "(body frame, signed narrow end -> lid; comp_conv per-part-axis precedent). Was body +z, but every container's axis "
                   "is tilted in its body frame (tubes 5/7/8 near +x, cup 3 near +x+y, cups 2/4 and tube 6 26-37 deg off +z).")
    print(c["pred_args"][0], AX[i])
(S / "doab/task_rss.json").write_text(json.dumps(tr, indent=1))
