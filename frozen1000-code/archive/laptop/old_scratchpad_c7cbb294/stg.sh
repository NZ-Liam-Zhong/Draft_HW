#!/bin/bash
# stg.sh FID NASMD5 GOALNAME FIXTEXT : requal (overlap-audit or native) + estage with ACCEPTED (fixer2c)
F=$1; M=$2; G=$3; X=$4; D=~/rss/fixes2/E/$F; cd ~/rss/fixes2
python3 tools/cover.py $D/staged --write | tail -2 | grep -q written || { echo "UNCOVERED $F"; python3 tools/cover.py $D/staged | tail -1; exit 1; }
AUD=$(python3 -c "import json,hashlib;print(json.load(open('$D/staged/overlap_audit.json')).get('scene_sha256')==hashlib.sha256(open('$D/staged/scene.usda','rb').read()).hexdigest())" 2>/dev/null)
if [ -z "$NOREQ" ]; then if [ "$AUD" = True ]; then python3 tools/requal.py $F | cut -c1-120; [ -f $D/overlap_q.json ] && cp $D/overlap_q.json $D/after/; else python3 tools/requal_native.py $F ${SC:+--scene-changed} | cut -c1-120; fi; fi
python3 -c "import json,sys;b=json.load(open('$D/staged/BENCHMARK_STATUS.json'));sys.exit(not (b['status']=='ready' and 'fixer2' in str(b.get('labelled_by')) and 'requalification' in b))" || { echo "NOT READY $F"; exit 1; }
L=$(python3 -c "import json;print(json.load(open('$D/after/summary.json'))['level1']['checks'])")
python3 tools/estage.py $F $F ${SC:+--scene-changed} --nas /mnt/nas/Finished_Scenes/Usable_Scenes_1278/$F --nas-md5 $M --goal $D/$G \
  --accept "E-format retrofit${SC:+ + per-scene scene fix}: Level 1 $L stable on scripted goal, start stable+agreeing, rest 5 s stable" --fix "$X" 2>&1 | tail -1 | cut -c1-400
