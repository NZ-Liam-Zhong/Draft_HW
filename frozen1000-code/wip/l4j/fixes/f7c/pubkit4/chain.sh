#!/bin/bash
for S in egoinfinity__raw_3696cdb0f993 openaoe__raw_019fd9b5-c183-4da9-849d-b200dca44619_seg_2; do
  bash /home/test/rss/fixes/f7c/pubkit4/publish_fix.sh $S /home/test/rss/fixes/f7c/ts/src/$S/twin /home/test/rss/fixes/f7c/ts/stage/$S/goal_used.json $S > /home/test/rss/fixes/f7c/pubkit4/pub_${S:0:20}.log 2>&1; echo "$S rc=$?" >> /home/test/rss/fixes/f7c/pubkit4/chain.out
done
