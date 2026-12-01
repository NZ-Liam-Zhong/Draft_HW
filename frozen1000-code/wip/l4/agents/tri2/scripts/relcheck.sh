#!/bin/bash
# relcheck.sh <sid> [stagedir...]: compare released bundle / last L1 goal with staged fix
B=gs://rss-frozen1000-sync; S=$1; shift
b64(){ echo $1 | base64 -d | xxd -p; }
u=$(gsutil ls -L $B/to_gcp/doability/$S/isaac/scene.usda 2>/dev/null | awk '/md5/{print $3}'); echo "released scene.usda $( [ -n "$u" ] && b64 $u)"
t=$(gsutil ls -L $B/to_gcp/doability/$S/twin/task.json 2>/dev/null | awk '/md5/{print $3}'); echo "released task.json $( [ -n "$t" ] && b64 $t)"
echo "last L1 goal $(gsutil cat $B/from_gcp/doability_level1/$S/doability/goal.json 2>/dev/null | md5sum | cut -c1-32)"
for d in "$@"; do echo "-- $d"; gsutil ls -l $B/fixes_staged/$d/ACCEPTED | head -1
 for f in goal_used.json staged_twin/task.json; do echo "  $f $(gsutil cat $B/fixes_staged/$d/$f 2>/dev/null | md5sum | cut -c1-32)"; done
 su=$(gsutil ls -L $B/fixes_staged/$d/staged_isaac/scene.usda 2>/dev/null | awk '/md5/{print $3}'); echo "  staged_isaac $( [ -n "$su" ] && b64 $su)"
 gsutil cat $B/fixes_staged/$d/VERIFY.json 2>/dev/null | python3 -c "import json,sys;d=json.load(sys.stdin);print('  VERIFY',{k:str(d.get(k))[:150] for k in ('scene_usda','scene_usda_md5','level1','verdict')})"
done
