# Job pkx_fcf71 (owner: tri4)
Runner: bash
Result: self
Timeout: 240
Purpose: L1 triage: isaac_pack a1 bag goal for egoinfinity__fcf71dbd, packages moved off the finished packages in the bin, seals at L1 vs L2 (precedent), live bundle 476967a4 + L1 x2; live graders carried.
Est.: 1 job, up to 3 Isaac slots, <= 240 min.
## Setup
mkdir -p ~/rss/pool/tri4_pkx_fcf71 && cd ~/rss/pool/tri4_pkx_fcf71 && gsutil -q cp gs://rss-frozen1000-sync/jobpool/inputs/tri4/pkx_fcf71/pkx_fcf71.tgz . && echo "9ea24baee0895859846595f12fa7ba20  pkx_fcf71.tgz" | md5sum -c - && tar xzf pkx_fcf71.tgz
## Run
bash ~/rss/pool/tri4_pkx_fcf71/pkx_fcf71/run_pkv2.sh pkx_fcf71
## Output
gs://rss-frozen1000-sync/jobpool/out/tri4/pkx_fcf71/ RESULT.md (first line '# pkx_fcf71 DONE|FAILED'), summary.txt, out.tgz (uploaded by the run script). Paths: only ~/rss/pool/tri4_pkx_fcf71/.
