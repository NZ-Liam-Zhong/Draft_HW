#!/bin/bash
# upload (b)/ask eval packages from the NAS to gs://rss-frozen1000-sync/to_gcp/e_triage/<scene>/ (one at a time, low priority)
for s in $(cat b_list.txt); do
  gsutil -q ls gs://rss-frozen1000-sync/to_gcp/e_triage/$s/scene.usda >/dev/null 2>&1 && { echo "skip $s"; continue; }
  nice -n 19 gsutil -o "GSUtil:parallel_process_count=1" -o "GSUtil:parallel_thread_count=2" -q -m rsync -r /mnt/nas/Finished_Scenes/Usable_Scenes_1278/$s gs://rss-frozen1000-sync/to_gcp/e_triage/$s && echo "up $s"
done
echo UPLOAD_DONE
