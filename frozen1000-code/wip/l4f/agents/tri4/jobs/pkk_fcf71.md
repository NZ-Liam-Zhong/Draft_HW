# Job pkk_fcf71 (owner: tri4)
Runner: bash
Result: self
Timeout: 120
Purpose: fcf71dbd: re-pack layout goal on the KIT export (601e8a58, toolkit 6355aa7e: film E 8e7, joint friction effort) - the kit L1 failed 8/10 with the goal packed on the older film-out bundle 476967a4
Est.: 1 job, up to 3 Isaac slots, <= 120 min.
## Setup
mkdir -p ~/rss/pool/tri4_pkk_fcf71 && cd ~/rss/pool/tri4_pkk_fcf71 && gsutil -q cp gs://rss-frozen1000-sync/jobpool/inputs/tri4/pkk_fcf71/pkk_fcf71.tgz . && echo "84bc737b651d996519a337f239084d92  pkk_fcf71.tgz" | md5sum -c - && tar xzf pkk_fcf71.tgz
## Run
bash ~/rss/pool/tri4_pkk_fcf71/pkk_fcf71/run_pkv2.sh pkk_fcf71
## Output
gs://rss-frozen1000-sync/jobpool/out/tri4/pkk_fcf71/ RESULT.md (first line '# pkk_fcf71 DONE|FAILED'), summary.txt, out.tgz (uploaded by the run script). Paths: only ~/rss/pool/tri4_pkk_fcf71/.
