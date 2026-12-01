#!/bin/bash
# copy one usable scene: $1 = source path (relative to Finished_Scenes), $2 = flat scene id
cd /mnt/nas/Finished_Scenes || exit 1
rsync -a --exclude='*.pre_*' --exclude='_*' "$1/" "/mnt/nas/Finished_Scenes/Usable_Scenes_1278/$2/" && echo "ok $2" || echo "FAIL $2"
