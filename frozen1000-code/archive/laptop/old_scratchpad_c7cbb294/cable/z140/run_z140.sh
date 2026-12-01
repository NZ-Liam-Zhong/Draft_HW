#!/bin/bash
# run_z140.sh <gpu> <variants...>: export + gates (deployed shared code, export_e.sh) per z140 variant, in turn
g=$1; shift; Z=/home/rss/rss/dev/cable/z140
for v in "$@"; do bash /home/rss/rss/runner/export_e.sh $Z/$v/twin $Z/$v/isaac $g > $Z/$v.export.log 2>&1; done
echo done > $Z/done_$g
