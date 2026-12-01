#!/bin/bash
# one queue process (no pgrep waits): after batch1, run batch2 then run2 retries
cd ~/rss/fixes1c
until grep -q ALLPILOTS batch1.out 2>/dev/null; do sleep 20; done
cp isaac_pack_new.py isaac_pack.py
./pilots3.sh run1 egoinfinity__de811901812446d685fbd988bdc8b2f3 egoinfinity__2243fac5e9504ab19699adf036ee6e56 > batch2.out 2>&1
./pilots3.sh run2 egoinfinity__0953fb97671041ea9812240ea6561265 egoinfinity__449cf5695ec648e19bddc96c6adde6a2 > batch3.out 2>&1
echo QUEUE_DONE
