# Job t6rv_e77b (owner tri6, rss-fix-l4f)
Purpose: Level 1 x2 + measure_start of eval_1__e77b8baf86e146188f6bf05daa75271f: re-verify of the ACCEPTED staged goal on the LIVE toolkit (md5s recorded, never refused).
Est.: 1 Isaac slot, 10-60 min.
Runner: bash
Result: self
Timeout: 120
## Setup
mkdir -p ~/rss/pool/tri6_t6rv_e77b && cd ~/rss/pool/tri6_t6rv_e77b && rm -rf t6rv_e77b && gsutil -q cp gs://rss-frozen1000-sync/jobpool/inputs/tri6/t6rv_e77b/t6rv_e77b.tgz . && echo "ef6679acd549afbce7bbe253aa8d0248  t6rv_e77b.tgz" | md5sum -c && tar xzf t6rv_e77b.tgz && rm t6rv_e77b.tgz
## Run
cd ~/rss/pool/tri6_t6rv_e77b/t6rv_e77b && bash l1job.sh t6rv_e77b 2
## Output
self (out.tgz + RESULT.md uploaded by l1job.sh to gs://rss-frozen1000-sync/jobpool/out/tri6/t6rv_e77b/)
