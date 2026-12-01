# Job pkw_fcf71 (owner: tri4)
Runner: bash
Result: self
Timeout: 240
Purpose: L1 triage: isaac_pack a1 bag goal for egoinfinity__fcf71dbd (box centred, release_settle, f36866f8 recipe), seals at L1 vs seal checks moved to L2 (seal precedent), on live bundle 476967a4 + L1 x2; live graders carried.
Est.: 1 job, up to 3 Isaac slots, <= 240 min.
## Setup
mkdir -p ~/rss/pool/tri4_pkw_fcf71 && cd ~/rss/pool/tri4_pkw_fcf71 && gsutil -q cp gs://rss-frozen1000-sync/jobpool/inputs/tri4/pkw_fcf71/pkw_fcf71.tgz . && echo "99e9e880ae07794f35c3e0f2867aab0d  pkw_fcf71.tgz" | md5sum -c - && tar xzf pkw_fcf71.tgz
## Run
bash ~/rss/pool/tri4_pkw_fcf71/pkw_fcf71/run_pkv2.sh pkw_fcf71
## Output
gs://rss-frozen1000-sync/jobpool/out/tri4/pkw_fcf71/ RESULT.md (first line '# pkw_fcf71 DONE|FAILED'), summary.txt, out.tgz (uploaded by the run script). Paths: only ~/rss/pool/tri4_pkw_fcf71/.
