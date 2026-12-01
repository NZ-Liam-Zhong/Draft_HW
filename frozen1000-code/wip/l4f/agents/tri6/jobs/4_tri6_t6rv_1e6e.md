# Job t6rv_1e6e (owner tri6, rss-fix-l4f)
Purpose: Level 1 x2 + measure_start of eval_4__1e6e342c37f84ad78dd43d06a4c76fa0: re-verify of the ACCEPTED staged goal on the LIVE toolkit (md5s recorded, never refused).
Est.: 1 Isaac slot, 10-60 min.
Runner: bash
Result: self
Timeout: 120
## Setup
mkdir -p ~/rss/pool/tri6_t6rv_1e6e && cd ~/rss/pool/tri6_t6rv_1e6e && rm -rf t6rv_1e6e && gsutil -q cp gs://rss-frozen1000-sync/jobpool/inputs/tri6/t6rv_1e6e/t6rv_1e6e.tgz . && echo "1e29e8dbf0cd5e5c8d40e84fd0f6d7a8  t6rv_1e6e.tgz" | md5sum -c && tar xzf t6rv_1e6e.tgz && rm t6rv_1e6e.tgz
## Run
cd ~/rss/pool/tri6_t6rv_1e6e/t6rv_1e6e && bash l1job.sh t6rv_1e6e 2
## Output
self (out.tgz + RESULT.md uploaded by l1job.sh to gs://rss-frozen1000-sync/jobpool/out/tri6/t6rv_1e6e/)
