#!/bin/bash
# fixer1ap: pack.sh SID TAG GOAL [CFG] [extra args]: isaac_pack.py (copy of shared isaac_pack_new.py 31400aa0) on SID/acc_bundle/isaac -> SID/TAG (pack-session L1)
export OMNI_KIT_ACCEPT_EULA=YES
cd ~/rss/fixes1ap; s=$1; t=$2; g=$3; c=$4; shift 4 2>/dev/null
CF=""; [ -n "$c" ] && [ "$c" != - ] && CF="--cfg $c"
flock ~/rss/fixes1ap/isaac.lock timeout 2400 ~/rss/isaac/bin/python ~/rss/fixes1ap/isaac_pack.py --bundle $s/acc_bundle/isaac --twin $s/twin --goal $g --out $s/$t --doab ~/rss/isaac_doab $CF "$@" > $s/$t.log 2>&1
python3 - $s/$t <<"PY"
import json,sys
d=sys.argv[1]
try: r=json.load(open(d+"/pack_result.json"))
except Exception as e: print(d,"NO pack_result",e); sys.exit()
print(d,"gate",json.dumps(r.get("gate"))[:600]); l=r.get("level1"); print(d,"L1",json.dumps(l)[:600])
PY
