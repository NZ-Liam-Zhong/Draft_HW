#!/bin/bash
# fixer1ap: l1ap.sh SID GOALDIR OUT [N=3] [START=1]: standalone Release-O level1 on SID/acc_bundle/isaac (film out) xN -> SID/OUT, OUT2, OUT3
export OMNI_KIT_ACCEPT_EULA=YES
cd ~/rss/fixes1ap; s=$1; gd=$2; o=$3; n=${4:-3}; st=${5:-1}
for i in $(seq $st $n); do k=$([ $i = 1 ] && echo "" || echo $i)
  flock ~/rss/fixes1ap/isaac.lock timeout 2400 ~/rss/isaac/bin/python ~/rss/isaac_doab/level1.py --bundle $s/acc_bundle/isaac --twin $s/${TWIN:-twin} --goal $gd/goal.json --out $s/$o$k > $s/$o$k.log 2>&1
  python3 - $s/$o$k/level1_result.json <<"PY"
import json,sys
try: r=json.load(open(sys.argv[1]))
except Exception as e: print(sys.argv[1],"NO RESULT",e); sys.exit()
CK=r["checks"]; print(sys.argv[1],"pass",r["pass"],"stable",r["stable"],"%d/%d"%(sum(1 for c in CK if c["pass"]),len(CK)),"jb",r["joint_breaks"],"moved",r["bodies_moved_over_20mm_after_settle"],"FAIL",[(c["check"]["measure"],c["check"]["args"],c["value"]) for c in CK if not c["pass"]])
PY
done
