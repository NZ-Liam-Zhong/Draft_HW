#!/bin/bash
E=~/rss/filmtest/patch_eval; cd $E; export OMNI_KIT_ACCEPT_EULA=YES DOAB_NO_WARM=1 DOAB_SLOT_HELD=1
one() { S=$1; P=$2
  for V in base patched cap0.5; do [ -f exp/$V/$S/scene.usda ] || continue
    timeout 900 ~/rss/isaac/bin/python bag_test.py --bundle exp/$V/$S --twin twins/$S --pairs "$P" --mode inflate_rest --out bag/$V/${S}_inflate_rest.json > bag/$V/${S}_inflate_rest.log 2>&1
    python3 -c "
import json;r=json.load(open('bag/$V/${S}_inflate_rest.json'))
for k,x in r['pairs'].items():
    e=x.get('end') or {}; s0=x.get('start') or {}; tb=x.get('trace_bottom') or []
    print('$V', '$S'[:24], k, x.get('verdict'), 'h',x.get('item_height_m'), 'start bottom/filmmin/max', s0.get('item_bottom'), s0.get('film_under_min'), s0.get('film_under_max'), '-> end', e.get('item_bottom'), e.get('film_under_min'), e.get('film_under_max'), r.get('error','')[:200])"
  done; }
one egoinfinity__d678405760db4f82855fd276fce34f86 plastic_box_1:plastic_bag_1 > inflr_d678.txt 2>&1 &
one egoinfinity__26d5f0149cbb4564b69b189133dd4c96 ring_box:work_bag > inflr_26d5.txt 2>&1 &
one egoinfinity__cb12f671cc7a4be5b1c1e3b33fde2d6d wallet_16:packaging_bag_10 > inflr_cb12.txt 2>&1 &
wait
