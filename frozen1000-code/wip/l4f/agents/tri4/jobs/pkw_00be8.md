# Job pkw_00be8 (owner: tri4)
Runner: bash
Result: self
Timeout: 240
Purpose: L1 triage: isaac_pack a1 bag goal for egoinfinity__00be8c5b with release_settle (f36866f8 recipe), seals at L1 vs seal checks moved to L2 (seal precedent), on live bundle 6f326862 + L1 x2 on the first passing; live graders carried.
Est.: 1 job, up to 3 Isaac slots, <= 240 min.
## Setup
mkdir -p ~/rss/pool/tri4_pkw_00be8 && cd ~/rss/pool/tri4_pkw_00be8 && gsutil -q cp gs://rss-frozen1000-sync/jobpool/inputs/tri4/pkw_00be8/pkw_00be8.tgz . && echo "47b70b615bf0f3f47584e4159723f24b  pkw_00be8.tgz" | md5sum -c - && tar xzf pkw_00be8.tgz
## Run
bash ~/rss/pool/tri4_pkw_00be8/pkw_00be8/run_pkv2.sh pkw_00be8
## Output
gs://rss-frozen1000-sync/jobpool/out/tri4/pkw_00be8/ RESULT.md (first line '# pkw_00be8 DONE|FAILED'), summary.txt, out.tgz (uploaded by the run script). Paths: only ~/rss/pool/tri4_pkw_00be8/.
