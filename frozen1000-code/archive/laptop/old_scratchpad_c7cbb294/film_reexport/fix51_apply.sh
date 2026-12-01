#!/bin/bash
# fix51_apply.sh <sid> <type> <fix_time> <from> <sha> <state>: make the film source the released fixed twin
S=$1; T=$2; FT=$3; FROM=$4; SHA=$5; ST=$6; P=/mnt/nas/Finished_Scenes/Usable_Scenes_1278/$S; D=gs://rss-frozen1000-sync/film_reexport/src/$S
if [ "$FROM" = NAS ]; then
  if [ "$ST" = DIFF ]; then
    gsutil -q rm -r $D/ > /dev/null 2>&1
    gsutil -q -o "GSUtil:parallel_process_count=1" -o "GSUtil:parallel_thread_count=4" -m cp -r "$P/isaac" "$P/twin" $D/ || { echo "$S upload FAIL"; exit 1; }
    echo ok | gsutil -q cp - $D/UPLOADED
  fi
  echo "released NAS fix ($FT $T) twin_sha256=$SHA" | gsutil -q cp - $D/BASE
fi
gsutil -q -m rm -r gs://rss-frozen1000-sync/film_reexport/out/$S/ > /dev/null 2>&1
echo "$S $FROM $ST requeued"
