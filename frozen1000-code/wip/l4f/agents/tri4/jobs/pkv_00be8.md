# Job pkv_00be8 (owner: tri4)
Runner: bash
Result: self
Timeout: 200
Purpose: L1 triage: isaac_pack a1 bag goal sweep (tent clearance/drape, 4 variants) for egoinfinity__00be8c5b on the live film-out bundle 6f326862 + L1 x2 on the first passing; live graders carried (level1 91b54a6f, doab_eval f4912395).
Est.: 1 job, up to 3 Isaac slots, <= 200 min.
## Setup
mkdir -p ~/rss/pool/tri4_pkv_00be8 && cd ~/rss/pool/tri4_pkv_00be8 && gsutil -q cp gs://rss-frozen1000-sync/jobpool/inputs/tri4/pkv_00be8/pkv_00be8.tgz . && echo "7187e082955a772c8ba83b630d56d5dd  pkv_00be8.tgz" | md5sum -c - && tar xzf pkv_00be8.tgz
## Run
bash ~/rss/pool/tri4_pkv_00be8/pkv_00be8/run_pkv.sh pkv_00be8
## Output
gs://rss-frozen1000-sync/jobpool/out/tri4/pkv_00be8/ RESULT.md (first line '# pkv_00be8 DONE|FAILED'), summary.txt, out.tgz (uploaded by the run script). Paths: only ~/rss/pool/tri4_pkv_00be8/.
