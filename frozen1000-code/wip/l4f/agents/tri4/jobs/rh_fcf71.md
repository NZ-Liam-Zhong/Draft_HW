# Job rh_fcf71 (owner: tri4)
Runner: bash
Result: self
Timeout: 90
Purpose: fcf71dbd drooping-lid check: end-state case hinge angle vs lower limit (level1 unchanged, wrapper records joint_position)
Est.: 1 job, up to 3 Isaac slots, <= 90 min.
## Setup
mkdir -p ~/rss/pool/tri4_rh_fcf71 && cd ~/rss/pool/tri4_rh_fcf71 && gsutil -q cp gs://rss-frozen1000-sync/jobpool/inputs/tri4/rh_fcf71/rh_fcf71.tgz . && echo "6542181270aba93c58e71d4446f8ae6a  rh_fcf71.tgz" | md5sum -c - && tar xzf rh_fcf71.tgz
## Run
bash ~/rss/pool/tri4_rh_fcf71/rh_fcf71/run_rh.sh rh_fcf71
## Output
gs://rss-frozen1000-sync/jobpool/out/tri4/rh_fcf71/ RESULT.md (first line '# rh_fcf71 DONE|FAILED'), summary.txt, out.tgz (uploaded by the run script). Paths: only ~/rss/pool/tri4_rh_fcf71/.
