# Job t6pk_d5d7a (owner tri6, rss-fix-l4f)
Purpose: isaac_pack (carried d60145c7) + LIVE level1 x2 on openaoe__raw_019ff5d7-e834-4e56-8401-5878b5e226b9_seg_2 (packed-sleeve goal dev test, live film bundle, no export)
Est.: 1 Isaac slot, 10-60 min.
Runner: bash
Result: self
Timeout: 150
## Setup
mkdir -p ~/rss/pool/tri6_t6pk_d5d7a && cd ~/rss/pool/tri6_t6pk_d5d7a && rm -rf t6pk_d5d7a && gsutil -q cp gs://rss-frozen1000-sync/jobpool/inputs/tri6/t6pk_d5d7a/t6pk_d5d7a.tgz . && echo "eeb340fbdb434631420c0e7c08d0d248  t6pk_d5d7a.tgz" | md5sum -c && tar xzf t6pk_d5d7a.tgz && rm t6pk_d5d7a.tgz
## Run
cd ~/rss/pool/tri6_t6pk_d5d7a/t6pk_d5d7a && bash packjob.sh t6pk_d5d7a 2
## Output
self (out.tgz + RESULT.md uploaded by packjob.sh to gs://rss-frozen1000-sync/jobpool/out/tri6/t6pk_d5d7a/)
