mkdir -p ~/rss/pool/crease_y__GX020815_e2f47be53cf4_1aa097
gsutil cp gs://rss-frozen1000-sync/jobpool/inputs/film/toolkit/filmjob_2d300bfde29c8aa6967912b7c69145e8.sh ~/rss/pool/crease_y__GX020815_e2f47be53cf4_1aa097/filmjob.sh
cd ~/rss/pool/crease_y__GX020815_e2f47be53cf4_1aa097 && echo "2d300bfde29c8aa6967912b7c69145e8  filmjob.sh" | md5sum -c -
bash ~/rss/pool/crease_y__GX020815_e2f47be53cf4_1aa097/filmjob.sh crease_y__GX020815_e2f47be53cf4_1aa097 egoinfinity__GX020815_e2f47be53cf4 crease 1aa0970634a95bce4fce2223a674f9ea
