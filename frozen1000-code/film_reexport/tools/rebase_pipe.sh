#!/bin/bash
# rebase_pipe.sh: rebuild ~/rss/film_reexport/pipe = current shared rss_isaac_export + soft_contact.patch; atomic swap
cd ~/rss/film_reexport || exit 1
B=$(md5sum ~/rss/rss_real2sim_pipeline/rss_isaac_export/usd_export.py | cut -c1-8)
rm -rf pipe_new && mkdir pipe_new && cp -r ~/rss/rss_real2sim_pipeline/rss_isaac_export pipe_new/ && rm -rf pipe_new/rss_isaac_export/__pycache__
(cd pipe_new && patch -p1 -s < ../tools/soft_contact.patch) || { echo "PATCH FAILED on base $B"; exit 1; }
rm -rf pipe_old && mv pipe pipe_old && mv pipe_new pipe
echo "rebased on $B -> patched $(md5sum pipe/rss_isaac_export/usd_export.py | cut -c1-8)"
