# Job pky_00be8 (owner: tri4)
Runner: bash
Result: self
Timeout: 200
Purpose: L1 triage: isaac_pack re-pack (no-seal, release_settle) of egoinfinity__00be8c5b on the kit v7 verify bundle run_20261115T190218Z + L1 x2; live graders carried.
Est.: 1 job, up to 3 Isaac slots, <= 200 min.
## Setup
mkdir -p ~/rss/pool/tri4_pky_00be8 && cd ~/rss/pool/tri4_pky_00be8 && gsutil -q cp gs://rss-frozen1000-sync/jobpool/inputs/tri4/pky_00be8/pky_00be8.tgz . && echo "0ee1d409f05485f9b51fb7461d249453  pky_00be8.tgz" | md5sum -c - && tar xzf pky_00be8.tgz
## Run
bash ~/rss/pool/tri4_pky_00be8/pky_00be8/run_pkv2.sh pky_00be8
## Output
gs://rss-frozen1000-sync/jobpool/out/tri4/pky_00be8/ RESULT.md (first line '# pky_00be8 DONE|FAILED'), summary.txt, out.tgz (uploaded by the run script). Paths: only ~/rss/pool/tri4_pky_00be8/.
