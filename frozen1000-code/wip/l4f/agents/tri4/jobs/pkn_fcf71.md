# Job pkn_fcf71 (owner: tri4)
Runner: bash
Result: self
Timeout: 120
Purpose: fcf71dbd: re-pack on kit export 601e8a58, rings carried, bag_1 8 mm off the bin back wall; drape 4/5 s, settle 3-6/4-8 s; best gets L1 x2
Est.: 1 job, up to 3 Isaac slots, <= 120 min.
## Setup
mkdir -p ~/rss/pool/tri4_pkn_fcf71 && cd ~/rss/pool/tri4_pkn_fcf71 && gsutil -q cp gs://rss-frozen1000-sync/jobpool/inputs/tri4/pkn_fcf71/pkn_fcf71.tgz . && echo "de89fd3a1c740d7a4bbc2349a5023d37  pkn_fcf71.tgz" | md5sum -c - && tar xzf pkn_fcf71.tgz
## Run
bash ~/rss/pool/tri4_pkn_fcf71/pkn_fcf71/run_pkv2.sh pkn_fcf71
## Output
gs://rss-frozen1000-sync/jobpool/out/tri4/pkn_fcf71/ RESULT.md (first line '# pkn_fcf71 DONE|FAILED'), summary.txt, out.tgz (uploaded by the run script). Paths: only ~/rss/pool/tri4_pkn_fcf71/.
