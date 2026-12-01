#!/bin/bash
# tape_peel.sh SCENE_DIR(old|new bundle parent) : peel + shear tests of every tape stick (stick_test.py) with the private
# mech_runtime (opening law) and the deployed one. Old exports have no stick (plain weld): reported as such.
F=~/rss/fixes/f7b; D=$1; B=$D/staged/isaac; PY=~/rss/isaac/bin/python
export OMNI_KIT_ACCEPT_EULA=YES ACCEPT_EULA=Y
names=$(python3 -c "
import json;m=json.load(open('$B/manifest.json'));print(' '.join(d['name'] for d in m.get('mechanisms',[]) if d.get('type')=='stick' and (d.get('params') or {}).get('peel_law')))")
[ -z "$names" ] && { echo "NOSTICK $D"; python3 -c "
import json;m=json.load(open('$B/manifest.json'));print('mechanisms', [d.get('name') for d in m.get('mechanisms',[]) if d.get('type')=='stick'])"; exit 0; }
for n in $names; do
  for rt in priv dep; do
    R=$F/tapeproto/level2; [ $rt = dep ] && R=~/rss/isaac_doab/level2
    timeout 900 $PY ~/rss/isaac_doab/level2/stick_test.py --bundle $B --stick $n --rt $R --out $D/peel_${n}_$rt.json > $D/peel_${n}_$rt.log 2>&1
    timeout 900 $PY ~/rss/isaac_doab/level2/stick_test.py --bundle $B --stick $n --rt $R --peel-up 0 --peel-back 0.005 --out $D/shear_${n}_$rt.json > $D/shear_${n}_$rt.log 2>&1
    echo "$n $rt peel: $(tail -1 $D/peel_${n}_$rt.log | cut -c1-300)"; echo "$n $rt shear: $(tail -1 $D/shear_${n}_$rt.log | cut -c1-300)"
  done
done
