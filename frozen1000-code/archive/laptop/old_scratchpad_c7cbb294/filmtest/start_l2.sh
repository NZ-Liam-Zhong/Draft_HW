#!/bin/bash
cd ~/rss/filmtest/patch_eval
for p in $(pgrep -f "until .*isaac_check.json"); do kill $p; done
ls exp/*/egoinfinity__6dd5c6df40c84704a5e9c39e1d07c382/ exp/*/egoinfinity__d678405760db4f82855fd276fce34f86/scene.usda exp/*/egoinfinity__26d5f0149cbb4564b69b189133dd4c96/scene.usda | head -20
nohup ./pe_l2.sh > /dev/null 2>&1 &
echo started
