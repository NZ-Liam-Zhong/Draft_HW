#!/bin/bash
# re-upload the source of scenes whose fix was RELEASED to the NAS after the first upload (the NAS folder now holds the
# fixed twin + isaac); writes src/<sid>/BASE. Throttled: called with xargs -P 2, nice 19, process_count 1.
S=$1; P=/mnt/nas/Finished_Scenes/Usable_Scenes_1278/$S; D=gs://rss-frozen1000-sync/film_reexport/src/$S
gsutil -q rm -r $D/ > /dev/null 2>&1
gsutil -q -o "GSUtil:parallel_process_count=1" -o "GSUtil:parallel_thread_count=4" -m cp -r "$P/isaac" "$P/twin" $D/ || { echo "$S FAIL"; exit 1; }
echo "released NAS fix ($(grep -P "\t$S\t" /mnt/nas/Finished_Scenes/Usable_Scenes_1278/RELEASE_LOG.tsv | tail -1 | cut -f1,3))" | gsutil -q cp - $D/BASE
echo ok | gsutil -q cp - $D/UPLOADED; echo "$S reuploaded"
