# Job rp_fcf71 (owner: tri4)
Runner: bash
Result: self
Timeout: 90
Purpose: fcf71dbd: minimal repro (one bag/one case) of film vertices passing into the closed case in live L1 on kit export 601e8a58 (requested by film agent via coordinator 22:56Z)
Est.: 1 job, up to 3 Isaac slots, <= 90 min.
## Setup
mkdir -p ~/rss/pool/tri4_rp_fcf71 && cd ~/rss/pool/tri4_rp_fcf71 && gsutil -q cp gs://rss-frozen1000-sync/jobpool/inputs/tri4/rp_fcf71/rp_fcf71.tgz . && echo "c981c8ad62cb71a49c3b57ae91dd6752  rp_fcf71.tgz" | md5sum -c - && tar xzf rp_fcf71.tgz
## Run
bash ~/rss/pool/tri4_rp_fcf71/rp_fcf71/run_rp.sh rp_fcf71
## Output
gs://rss-frozen1000-sync/jobpool/out/tri4/rp_fcf71/ RESULT.md (first line '# rp_fcf71 DONE|FAILED'), summary.txt, out.tgz (uploaded by the run script). Paths: only ~/rss/pool/tri4_rp_fcf71/.
