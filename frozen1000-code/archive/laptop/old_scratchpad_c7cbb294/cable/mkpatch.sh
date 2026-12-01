#!/bin/bash
# mkpatch.sh: the library and exporter patches, work/ against ref/ (the shared checkout as of ref/SNAPSHOT_TIME),
# with the latch patches' paths (a/robosimstudio/..., a/rss_real2sim_pipeline/rss_isaac_export/...)
S=/tmp/claude-1001/-/c7cbb294-f4ea-48b2-8784-be09b3873a5b/scratchpad/cable; P=$S/patches; mkdir -p $P; cd $S
lib() { for d in robosimstudio robosimstudio_materials; do
  (cd $S && diff -ruN -x __pycache__ ref/$d work/$d) | sed -e "s#^--- ref/$d/#--- a/robosimstudio/$d/#" -e "s#^+++ work/$d/#+++ b/robosimstudio/$d/#" -e 's#^\(---\|+++\) \([^\t]*\)\t.*#\1 \2#'; done; }
exp() { (cd $S && diff -ruN -x __pycache__ ref/rss_isaac_export work/rss_isaac_export) | sed -e "s#^--- ref/rss_isaac_export/#--- a/rss_real2sim_pipeline/rss_isaac_export/#" -e "s#^+++ work/rss_isaac_export/#+++ b/rss_real2sim_pipeline/rss_isaac_export/#" -e 's#^\(---\|+++\) \([^\t]*\)\t.*#\1 \2#'; }
lib | grep -v '^diff -ruN' > $P/08_cable_library.patch
exp | grep -v '^diff -ruN' > $P/09_cable_exporter.patch
wc -l $P/*.patch; grep '^+++ ' $P/*.patch
