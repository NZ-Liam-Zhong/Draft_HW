#!/bin/bash
# views_carbon.sh <twin> <port>: full RTX page, three extra views aimed at the median of the object positions.
T=~/rss/robosimstudio/examples/live/twins/$1; P=$2
cd $T || exit 2
export OMNI_KIT_ACCEPT_EULA=YES TMPDIR=/ephemeral/tmp
F=run/final; s=$(date +%s)
timeout 1500 ./ctl up --port $P --timeout 1200 > $F/up2.log 2>&1
timeout 300 ./ctl status --wait > $F/status2.log 2>&1
read cx cy cz r <<< $(python3 - $F/status2.log <<'PY'
import re, sys, statistics as st
pts = []
for l in open(sys.argv[1]):
    m = re.match(r"\s*positions\.(\S+):\s*([-\d.e]+),\s*([-\d.e]+),\s*([-\d.e]+)", l)
    if m and not m.group(1).startswith(("yam", "robot", "room", "wall", "floor", "back_wall")):
        pts.append(tuple(float(v) for v in m.groups()[1:]))
if not pts: print("0 0 0.8 0.6"); sys.exit()
c = [st.median(p[i] for p in pts) for i in range(3)]
# radius: 80th percentile horizontal distance from the centre, clamped
d = sorted(((p[0]-c[0])**2 + (p[1]-c[1])**2) ** .5 for p in pts)
r = min(max(d[int(.8 * (len(d) - 1))], 0.25), 0.9)
print(f"{c[0]:.3f} {c[1]:.3f} {c[2]:.3f} {r:.3f}")
PY
)
L="$cx,$cy,$cz"
e(){ python3 -c "print(','.join(f'{v:.3f}' for v in ($1)))"; }
TOP=$(e "$cx-0.02,$cy,$cz+2.2*$r+0.5"); A=$(e "$cx+1.7*$r+0.35,$cy-1.6*$r-0.35,$cz+1.1*$r+0.3"); B=$(e "$cx-1.7*$r-0.35,$cy+1.6*$r+0.35,$cz+1.1*$r+0.3")
for v in "top $TOP" "oblique_a $A" "oblique_b $B"; do set -- $v
  timeout 600 ./ctl snapshot --eye="$2" --look-at="$L" --out $F/view_$1.png --size 1600x900 >> $F/snap2.log 2>&1 || echo "snap $1 failed" >> $F/snap2.log; done
timeout 120 ./ctl quit >> $F/up2.log 2>&1
echo "VIEWS $1 centre=$L r=$r n_ok=$(ls $F/view_top.png $F/view_oblique_*.png 2>/dev/null | wc -l) secs=$(( $(date +%s)-s ))"
