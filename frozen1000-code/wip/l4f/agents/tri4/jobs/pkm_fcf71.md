# Job pkm_fcf71 (owner: tri4)
Runner: bash
Result: self
Timeout: 120
Purpose: fcf71dbd: re-pack on kit export 601e8a58 with rings carried inside their cases (previous packs left each ring UNDER its case floor; check passed only on the 1 mm tolerance)
Est.: 1 job, up to 3 Isaac slots, <= 120 min.
## Setup
mkdir -p ~/rss/pool/tri4_pkm_fcf71 && cd ~/rss/pool/tri4_pkm_fcf71 && gsutil -q cp gs://rss-frozen1000-sync/jobpool/inputs/tri4/pkm_fcf71/pkm_fcf71.tgz . && echo "212c5bec5166c82f8d8df2d1a1f3ab34  pkm_fcf71.tgz" | md5sum -c - && tar xzf pkm_fcf71.tgz
## Run
bash ~/rss/pool/tri4_pkm_fcf71/pkm_fcf71/run_pkv2.sh pkm_fcf71
## Output
gs://rss-frozen1000-sync/jobpool/out/tri4/pkm_fcf71/ RESULT.md (first line '# pkm_fcf71 DONE|FAILED'), summary.txt, out.tgz (uploaded by the run script). Paths: only ~/rss/pool/tri4_pkm_fcf71/.
