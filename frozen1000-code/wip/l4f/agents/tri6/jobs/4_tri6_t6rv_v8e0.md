# Job t6rv_v8e0 (owner tri6, rss-fix-l4f)
Purpose: Level 1 x2 + measure_start (LIVE toolkit) of egoinfinity__Video_8e0ce819f1da: from_gcp 82deg goal on the film LIVE bundle (out/, scene.usda 2ad97de3) - screw seated re-check with live grader
Est.: 1 Isaac slot, 10-60 min.
Runner: bash
Result: self
Timeout: 150
## Setup
mkdir -p ~/rss/pool/tri6_t6rv_v8e0 && cd ~/rss/pool/tri6_t6rv_v8e0 && rm -rf t6rv_v8e0 && gsutil -q cp gs://rss-frozen1000-sync/jobpool/inputs/tri6/t6rv_v8e0/t6rv_v8e0.tgz . && echo "e4edc411fd64aaba5318973cdbeb3f90  t6rv_v8e0.tgz" | md5sum -c && tar xzf t6rv_v8e0.tgz && rm t6rv_v8e0.tgz
## Run
cd ~/rss/pool/tri6_t6rv_v8e0/t6rv_v8e0 && bash l1job.sh t6rv_v8e0 2
## Output
self (out.tgz + RESULT.md uploaded by l1job.sh to gs://rss-frozen1000-sync/jobpool/out/tri6/t6rv_v8e0/)
