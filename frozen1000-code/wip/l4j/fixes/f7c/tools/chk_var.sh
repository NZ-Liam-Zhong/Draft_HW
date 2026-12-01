#!/bin/bash
# fx7c: chk_var.sh SRC_BUNDLE OUTROOT LABEL 'SPEC' -- vary a bundle, run the production isaac_check, print deformable peaks. Dev only.
SRC=$1; OR=$2; L=$3; SPEC=$4; B=$OR/$L/isaac; mkdir -p $OR/$L
~/rss/isaac/bin/python ~/rss/fixes/f7c/tools/vary.py $SRC $B "$SPEC" > $OR/$L/vary.log 2>&1 || { echo "VARYFAIL $L"; tail -3 $OR/$L/vary.log; exit 1; }
OMNI_KIT_ACCEPT_EULA=YES timeout 1500 ~/rss/isaac/bin/python ~/rss/rss_real2sim_pipeline/rss_isaac_export/isaac_check.py $B --gpu 0 > $OR/$L/check.log 2>&1
python3 - $B $L <<'P'
import json,sys
d=json.load(open(sys.argv[1]+"/isaac_check.json"))
pk=[(x["prim"].split("/")[-1], round(1000*(x.get("peak_point_motion_m") or 0),1)) for x in d["deformables"]]
print("CHK", sys.argv[2], "ok", d["ok"], "strict", d.get("strict_ok"), "rigid_over", d["n_bodies_over_rest_tol"], "maxdrift_mm", round(1000*(d["max_rest_drift_m"] or 0),1), "worst", d.get("worst_drift"), "soft_peaks_mm", pk)
P
