#!/bin/bash
# waits for both GX011068 exports (exp_long PIDs 521763/521764), then posts pool job l1g68
cd ~/rss/fx7d/gx1415
while kill -0 521763 2>/dev/null || kill -0 521764 2>/dev/null; do sleep 120; done
if [ -f cmp/egoinfinity__GX011068_773772c0fb18/exp_base/manifest.json ] && [ -f cmp/egoinfinity__GX011068_773772c0fb18/exp_dev/manifest.json ]; then
  ./pool/post.sh l1g68 "egoinfinity__GX011068_773772c0fb18:exp_base egoinfinity__GX011068_773772c0fb18:exp_dev"; echo POSTED
else echo "EXPORT_MISSING base=$(ls cmp/egoinfinity__GX011068_773772c0fb18/exp_base/manifest.json 2>&1) dev=$(ls cmp/egoinfinity__GX011068_773772c0fb18/exp_dev/manifest.json 2>&1)"; fi
