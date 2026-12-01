# Job pkv_fcf71 (owner: tri4)
Runner: bash
Result: self
Timeout: 200
Purpose: L1 triage: isaac_pack a1 bag goal sweep (tent clearance/drape, 4 variants) for egoinfinity__fcf71dbd on the live film-out bundle 476967a4 + L1 x2 on the first passing; live graders carried (level1 91b54a6f, doab_eval f4912395).
Est.: 1 job, up to 3 Isaac slots, <= 200 min.
## Setup
mkdir -p ~/rss/pool/tri4_pkv_fcf71 && cd ~/rss/pool/tri4_pkv_fcf71 && gsutil -q cp gs://rss-frozen1000-sync/jobpool/inputs/tri4/pkv_fcf71/pkv_fcf71.tgz . && echo "51449f80aac9c0239a0276b081575ec3  pkv_fcf71.tgz" | md5sum -c - && tar xzf pkv_fcf71.tgz
## Run
bash ~/rss/pool/tri4_pkv_fcf71/pkv_fcf71/run_pkv.sh pkv_fcf71
## Output
gs://rss-frozen1000-sync/jobpool/out/tri4/pkv_fcf71/ RESULT.md (first line '# pkv_fcf71 DONE|FAILED'), summary.txt, out.tgz (uploaded by the run script). Paths: only ~/rss/pool/tri4_pkv_fcf71/.
