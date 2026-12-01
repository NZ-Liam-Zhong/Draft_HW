# K=2 cards, N=1 (two triangles), find largest cell L that holds, per R and element type, aligned and shifted
cd ~/rss/robosimstudio
for q in P1Q1 P1Q3 P1Q6 EXPERIMENTAL_P1Q7 EXPERIMENTAL_P1Q12 EXPERIMENTAL_P1Q16; do for R in 0.0005 0.001; do for sh in 0 0.37; do
 line="$q R=$R shiftfrac=$sh :"
 for f in 3 4 5 6 8 10 12 16 20 24 32; do L=$(python3 -c "print($f*$R)"); S=$(python3 -c "print($sh*$L/$f*2)")
  out=$(env T=0.3 K=2 N=1 L=$L R=$R CET=$q CTET=$q SHIFT=$S PITCH=$(python3 -c "print(3.4*$R)") timeout 120 .venv/bin/python -P ~/rss/fixes/f7c2/stack/rig/sc.py 2>&1 | grep "^t=0.300" | tail -1)
  gap=$(echo "$out" | python3 -c "import sys,re;v=re.findall(r'[-\d.]+',sys.stdin.read().split('[')[1].split(']')[0]) if '[' in (s:=sys.stdin.read() if False else '') else None" 2>/dev/null)
  g=$(echo "$out" | sed 's/.*\[\(.*\)\].*/\1/' | awk '{printf "%.2f", $2-$1}')
  line="$line L/R=$f:$g"
 done; echo "$line"; done; done; done
echo SCANEND
