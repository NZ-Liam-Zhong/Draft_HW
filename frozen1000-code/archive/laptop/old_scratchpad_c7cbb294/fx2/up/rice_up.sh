#!/bin/bash
cd /mnt/nas/00_READY/single_arm_workflows-2026-10-13/A_yes/pouring_filling_scooping/caryx/
for pair in 01a8c42dec46485ebcf424e7726480b7:EM1-0816 07fba252ada945b8bdc406e6baaeb4d8:EM1-0867 08dbb2f20681410fbbb36beb44f3ab73:EM1-0948 11ce18cdb8a4490cb3422dc2f4a5d7b9:EM1-0966 14be285883214deb90247d3cda36956c:EM1-0941 6e9caff270a641bd9271594f3c88bbd3:EM1-0669; do
  id=${pair%%:*}; f=${pair##*:}
  nice -n 19 gsutil -o "GSUtil:parallel_process_count=1" -q cp $f.r3d gs://rss-frozen1000-sync/to_gcp/m34_src/$id/$f.r3d && echo "up $id"
done; echo RICE_UP_DONE
