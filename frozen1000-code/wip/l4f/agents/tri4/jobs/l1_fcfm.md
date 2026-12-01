# Job l1_fcfm (owner: tri4)
Runner: bash
Result: self
Timeout: 60
Purpose: fcf71dbd: standalone live L1 x2 of the two pkm goals (rings carried in cases) on kit export 601e8a58
Est.: 1 job, up to 3 Isaac slots, <= 60 min.
## Setup
mkdir -p ~/rss/pool/tri4_l1_fcfm && cd ~/rss/pool/tri4_l1_fcfm && gsutil -q cp gs://rss-frozen1000-sync/jobpool/inputs/tri4/l1_fcfm/l1_fcfm.tgz . && echo "def5c809a4b7f8db83fa27f01a588969  l1_fcfm.tgz" | md5sum -c - && tar xzf l1_fcfm.tgz
## Run
bash ~/rss/pool/tri4_l1_fcfm/l1_fcfm/run_l1.sh l1_fcfm
## Output
gs://rss-frozen1000-sync/jobpool/out/tri4/l1_fcfm/ RESULT.md (first line '# l1_fcfm DONE|FAILED'), summary.txt, out.tgz (uploaded by the run script). Paths: only ~/rss/pool/tri4_l1_fcfm/.
