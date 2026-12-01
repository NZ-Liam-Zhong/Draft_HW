# Job pkz_00be8 (owner: tri4)
Runner: bash
Result: self
Timeout: 200
Purpose: L1 triage: isaac_pack re-pack of egoinfinity__00be8c5b with a longer release settle (6-10 s), no-seal (L2 precedent), bundle 6f326862 + L1 x2; live graders carried.
Est.: 1 job, up to 3 Isaac slots, <= 200 min.
## Setup
mkdir -p ~/rss/pool/tri4_pkz_00be8 && cd ~/rss/pool/tri4_pkz_00be8 && gsutil -q cp gs://rss-frozen1000-sync/jobpool/inputs/tri4/pkz_00be8/pkz_00be8.tgz . && echo "e81275be152b215047b34f1db7621453  pkz_00be8.tgz" | md5sum -c - && tar xzf pkz_00be8.tgz
## Run
bash ~/rss/pool/tri4_pkz_00be8/pkz_00be8/run_pkv2.sh pkz_00be8
## Output
gs://rss-frozen1000-sync/jobpool/out/tri4/pkz_00be8/ RESULT.md (first line '# pkz_00be8 DONE|FAILED'), summary.txt, out.tgz (uploaded by the run script). Paths: only ~/rss/pool/tri4_pkz_00be8/.
