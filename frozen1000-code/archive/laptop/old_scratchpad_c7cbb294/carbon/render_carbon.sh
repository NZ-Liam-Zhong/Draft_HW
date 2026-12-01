#!/bin/bash
# render_carbon.sh <twin_name> <port>: full RTX page, clip-camera compare + 3 extra views, then quit.
# (No PXR_WORK_THREAD_LIMIT, by rule.)
T=~/rss/robosimstudio/examples/live/twins/$1; P=$2
cd $T || exit 2
export OMNI_KIT_ACCEPT_EULA=YES TMPDIR=/ephemeral/tmp
mkdir -p /ephemeral/tmp run/final
s=$(date +%s)
timeout 1500 ./ctl up --port $P --timeout 1200 > run/final/up.log 2>&1; u=$?
timeout 300 ./ctl status --wait >> run/final/up.log 2>&1
timeout 900 ./ctl compare --out run/final/cmp.png --note "final RTX render for results page" > run/final/compare.log 2>&1; c=$?
timeout 600 ./ctl snapshot --out run/final/view_34.png --size 1600x900 > run/final/snap.log 2>&1
# scene centre from the live objects (world metres), for the extra views
C=$(timeout 300 ./ctl eval 'import numpy as _n
pts=[]
for b in getattr(sim,"bodies",[]) or []:
    try: pts.append(_n.asarray(b.position(),float)[:3])
    except Exception: pass
if not pts:
    try: pts=[_n.asarray(p,float)[:3] for p in scene.positions().values()]
    except Exception: pts=[]
c=_n.mean(pts,0) if pts else _n.array([0.,0.,0.8])
print("CENTRE %.3f,%.3f,%.3f %d"%(c[0],c[1],c[2],len(pts)))' 2>&1 | grep -o 'CENTRE [^ ]* [0-9]*' | tail -1)
echo "$C" > run/final/centre.txt
xyz=$(echo $C | awk '{print $2}'); [ -z "$xyz" ] && xyz=0,0,0.8
IFS=, read cx cy cz <<< "$xyz"
top="$cx,$cy,$(python3 -c "print(round($cz+1.4,3))")"; top_eye="$(python3 -c "print(round($cx-0.05,3))"),$cy,$(python3 -c "print(round($cz+1.4,3))")"
side_eye="$(python3 -c "print(round($cx+1.0,3))"),$(python3 -c "print(round($cy-0.9,3))"),$(python3 -c "print(round($cz+0.35,3))")"
timeout 600 ./ctl snapshot --eye "$top_eye" --look-at "$xyz" --out run/final/view_top.png --size 1600x900 >> run/final/snap.log 2>&1
timeout 600 ./ctl snapshot --eye "$side_eye" --look-at "$xyz" --out run/final/view_side.png --size 1600x900 >> run/final/snap.log 2>&1
timeout 120 ./ctl quit >> run/final/up.log 2>&1
echo "RESULT $1 up=$u compare=$c centre=[$C] secs=$(( $(date +%s)-s )) files=$(ls run/final/*.png 2>/dev/null | xargs -n1 basename | tr '\n' ' ')"
