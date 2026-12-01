#!/bin/bash
cd ~/rss/filmtest/patch_eval
until grep -q PUSHDONE pushin_d678.txt 2>/dev/null; do sleep 30; done
[ -f exp/cap0.5/egoinfinity__26d5f0149cbb4564b69b189133dd4c96/scene.usda ] || ~/rss/isaac/bin/python.real mkcap.py exp/patched/egoinfinity__26d5f0149cbb4564b69b189133dd4c96 0.5 exp/cap0.5/egoinfinity__26d5f0149cbb4564b69b189133dd4c96
PI_BAG=work_bag PI_CASE=/root/Robots/Root/base PI_INWARD=0,1 ./go_pushin.sh egoinfinity__26d5f0149cbb4564b69b189133dd4c96 pushin_lip.py start_26d5.json 26d5
