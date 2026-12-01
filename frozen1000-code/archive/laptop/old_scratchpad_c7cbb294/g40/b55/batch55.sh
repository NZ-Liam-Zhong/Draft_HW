#!/bin/bash
# batch55.sh <list.txt>: full-quality gallery renders of released scenes, one long-lived process, at most 2 renders at once.
#  RSS twin (twin/scene.py): ctl up + compare (path tracer from the clip camera, beside the first video frame) -> out/rss/<sid>.png
#  eval package (scene.usda): Isaac RTX render (isaac_render.py), plain + relit -> out/eval/<sid>{,__relit}.png
#    (falls back to a /World-only wrapper when a saved Kit /Render graph breaks Replicator)
# Waits for gs://rss-frozen1000-sync/gallery_src2/_ready/<sid>; results -> gs://.../gallery_out/{rss,eval}/, status -> gallery_out/b55_status/<sid>
L=$1; H=~/g55; B=gs://rss-frozen1000-sync; LOG=$H/batch55.log; TW=~/rss/robosimstudio/examples/live/twins
rm -f $H/slot*.busy; mkdir -p $H/src $H/out/rss $H/out/eval $H/tmp; export OMNI_KIT_ACCEPT_EULA=YES PYTHONFAULTHANDLER=1 PYTHON=$HOME/rss/robosimstudio/.venv/bin/python
say() { echo "$(date -u +%FT%TZ) $*" >> $LOG; }
status() { echo "$2" | gsutil -q cp - $B/gallery_out/b55_status/$1; say "$1 $2"; }
one() {
  s=$1; k=$2; t0=$(date +%s)
  gsutil -q stat $B/gallery_out/b55_status/$s && { say "$s already has a status, skipped"; return; }
  for w in $(seq 1 720); do gsutil -q stat $B/gallery_src2/_ready/$s && break; sleep 30; done
  mkdir -p $H/src/$s; gsutil -q -m rsync -r $B/gallery_src2/$s $H/src/$s || { status $s "FAIL pull"; return; }
  if [ -f $H/src/$s/twin/scene.py ]; then
    P=$((8890+k)); T=$TW/${s}__g55; rm -rf $T; cp -r $H/src/$s/twin $T; chmod +x $T/ctl; cd $T
    for a in 1 2 3 4 5; do rm -rf run; timeout 1500 ./ctl up --port $P --timeout 1200 > run_up.log 2>&1; u=$?; [ $u -eq 0 ] && break
      timeout 60 ./ctl quit >/dev/null 2>&1; pkill -f "[s]erve --port $P " 2>/dev/null; sleep 5; done
    timeout 600 ./ctl status --wait >> run_up.log 2>&1
    REF=(); ls ref/*.jpg >/dev/null 2>&1 || { [ -f $H/src/$s/ref0.jpg ] && REF=(--ref $H/src/$s/ref0.jpg); }  # rebuilt twins without ref/: source first frame
    timeout 900 ./ctl compare "${REF[@]}" > run_compare.log 2>&1; c=$?
    for w in $(seq 1 60); do ls run/cmp_*_beside.png >/dev/null 2>&1 && break; timeout 120 ./ctl status --wait >> run_compare.log 2>&1; sleep 20; done
    timeout 120 ./ctl quit >> run_up.log 2>&1; pkill -f "[s]erve --port $P " 2>/dev/null
    img=$(ls -t run/cmp_*_beside.png 2>/dev/null | head -1)
    if [ -n "$img" ]; then cp $img $H/out/rss/$s.png; gsutil -q cp $img $B/gallery_out/rss/$s.png && status $s "ok rss $(( $(date +%s)-t0 ))s"
    else status $s "FAIL rss compare (up=$u compare=$c; see $T/run_*.log)"; fi
  elif [ -f $H/src/$s/scene.usda ]; then
    O=$H/tmp/$s; rm -rf $O; mkdir -p $O
    for usd in scene.usda render_wrap.usda; do
      [ $usd = render_wrap.usda ] && $PYTHON $H/wrap.py $H/src/$s >> $O/wrap.log 2>&1
      printf "%s\t%s\t0\n%s\t%s__relit\t1\n" $H/src/$s/$usd $s $H/src/$s/$usd $s > $O/jobs.tsv
      timeout 1800 ~/rss/isaac/bin/python.real $H/isaac_render.py $O/jobs.tsv $O > $O/render_$usd.out 2>&1
      [ -f $O/${s}__relit.png ] && break
    done
    if [ -f $O/${s}__relit.png ]; then cp $O/*.png $H/out/eval/; gsutil -q cp $O/*.png $B/gallery_out/eval/ && status $s "ok eval $(( $(date +%s)-t0 ))s"
    else status $s "FAIL eval render: $(grep -h '"ok": false' $O/isaac_render_log.jsonl | tail -1 | grep -o '"error": "[^"]*' | cut -c11-160)"; fi
  else status $s "FAIL no twin/scene.py or scene.usda in the released folder"; fi
}
say "batch start $(wc -l < $L) scenes"
i=0
while read s; do
  while [ $(jobs -rp | wc -l) -ge 2 ]; do sleep 10; done
  while [ $(nvidia-smi --query-gpu=memory.used --format=csv,noheader,nounits | head -1) -gt 17000 ]; do sleep 30; done  # back off near full
  k=0; [ -f $H/slot0.busy ] && k=1; touch $H/slot$k.busy
  ( one $s $k; rm -f $H/slot$k.busy ) &
  i=$((i+1)); sleep 20
done < $L
wait
say "BATCH_DONE"
