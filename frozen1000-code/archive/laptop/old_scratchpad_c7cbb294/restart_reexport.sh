#!/bin/bash
for p in $(pgrep -f '[x]args -P 3 -I{} bash /ephemeral/reexport_one.sh'); do kill $p; done
for p in $(pgrep -f '[r]eexport_one.sh'); do pkill -P $p; kill $p; done
sleep 3
P=~/rss/rss_real2sim_pipeline/rss_isaac_export/usd_export.py
cp $P.bak_names1111 $P && python3 /ephemeral/patch_names2.py $P && python3 -c "import ast;ast.parse(open('$P').read());print('syntax ok')"
rm -f /ephemeral/reexport_results.txt
cd /ephemeral && nohup setsid bash -c "xargs -P 3 -I{} bash /ephemeral/reexport_one.sh {} < /ephemeral/meta35.txt > /ephemeral/reexport_results.txt 2>&1" > /dev/null 2>&1 < /dev/null &
echo restarted
