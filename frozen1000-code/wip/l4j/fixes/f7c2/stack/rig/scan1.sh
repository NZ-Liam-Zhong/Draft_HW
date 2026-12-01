cd ~/rss/robosimstudio
run(){ env T=0.3 "$@" timeout 900 .venv/bin/python -P ~/rss/fixes/f7c2/stack/rig/sc.py 2>&1 | grep "^t=0.300\|Error" | tail -1| sed "s/^/$* : /"; }
for n in 3 6 9 12; do for q in P1Q3 EXPERIMENTAL_P1Q7 EXPERIMENTAL_P1Q16; do for sh in 0.0031 0.0013; do
 run R=0.0005 N=$n CET=$q CTET=$q SHIFT=$sh; done; done; done
echo SCANEND
