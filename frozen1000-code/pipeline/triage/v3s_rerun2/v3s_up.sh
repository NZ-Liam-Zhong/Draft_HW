#!/bin/bash
cd /mnt/nas/Finished_Scenes/Usable_Scenes_1278
ssh rss-fix-l4f.asia-southeast1-c.domino-514406 'rm -rf /tmp/v3s_stage/nas; mkdir -p /tmp/v3s_stage/nas'
tar -c --exclude='isaac.pre_softfix' --exclude='*.mp4' --exclude='twin/run/*.png' --exclude='twin/run/*.jpg' --exclude='twin/run/*/*.png' --exclude='twin/run/*/*.jpg' -T <(sed 's#$#/isaac#' /tmp/v3s_restage.txt; sed 's#$#/twin#' /tmp/v3s_restage.txt) | ssh rss-fix-l4f.asia-southeast1-c.domino-514406 'tar -x -C /tmp/v3s_stage/nas'
echo done > /tmp/v3s_tar.done
