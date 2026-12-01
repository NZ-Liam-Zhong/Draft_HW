#!/bin/bash
# fe12_new.sh: 019fe12e crease candidate (proto_crease e967b220) export + gates only; stops before measure_start/L1 (pose-map build > fixv's 1500 s cap).
# Baseline gates = the shipped bundle's own isaac_check.json / roundtrip.json (copied to base_gates/).
cd ~/rss/fixes; C=f1z/cmp7/openaoe__raw_019fe12e-2bd4-44aa-a927-bd1cd995f4f2_seg_3__t0000
mkdir -p $C/base_gates; cp $C/isaac/isaac_check.json $C/isaac/roundtrip.json $C/isaac/validation.json $C/base_gates/ 2>/dev/null
rm -rf $C/old $C/new; mkdir -p $C/new/shipped $C/new/staged; cp -a $C/isaac $C/twin $C/new/shipped/; cp -a $C/twin $C/new/staged/
export FIX_PYPATH=$HOME/rss/fixes/f1z/proto_crease
setsid nice -n 5 python3 fixv.py run $C/new after --reexport --goal $PWD/$C/goal.json > $C/new.out 2>&1 &
P=$!; sleep 5; G=$(ps -o pgid= -p $P | tr -d " ")
until [ -f $C/new/after/reexport.json ] || ! kill -0 $P 2>/dev/null; do sleep 20; done
sleep 5
for p in $(ps -eo pid,pgid | awk -v g=$G '$2==g{print $1}'); do a=$(tr "\0" " " < /proc/$p/cmdline 2>/dev/null); case "$a" in *f1z/cmp7/openaoe__raw_019fe12e*) kill $p;; esac; done
grep -B30 "rss:crease:yieldAngle" $C/new/staged/isaac/scene.usda | grep -E "def Mesh |rss:crease" > $C/crease_attrs.txt
python3 -c "import json;m=json.load(open('$C/new/staged/isaac/manifest.json'));print('counts.creasing_sheets', (m.get('counts') or {}).get('creasing_sheets'))" >> $C/crease_attrs.txt 2>&1
echo "new $(cat $C/new/after/reexport.json | python3 -c 'import json,sys;j=json.load(sys.stdin);print({k:v for k,v in j.items() if k.endswith("_ok")})')" > $C/gates.txt
for f in isaac_check roundtrip validation; do echo "base $f ok=$(python3 -c "import json;j=json.load(open('$C/base_gates/$f.json'));print(j.get('ok', j.get('valid')))" 2>&1)"; done >> $C/gates.txt
touch $C/done_gates
