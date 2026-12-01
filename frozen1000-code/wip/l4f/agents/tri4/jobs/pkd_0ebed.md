# Job pkd_0ebed (owner: tri4)
Runner: bash
Result: self
Timeout: 150
Purpose: isaac_pack (tri4, eval_2 0ebed0ea): TWIN FIX test - bags refined to cells 16x20 (rings passed through 8 mm film cells), local export 3ce03648 (filmtk 6355aa7e pipe), seal checks at L2; 2 heights; L1 x2 on best; live graders.
Est.: 1 job, up to 3 Isaac slots, <= 150 min.
## Setup
mkdir -p ~/rss/pool/tri4_pkd_0ebed && cd ~/rss/pool/tri4_pkd_0ebed && gsutil -q cp gs://rss-frozen1000-sync/jobpool/inputs/tri4/pkd_0ebed/pkd_0ebed.tgz . && echo "30db7170a8449315c115b6120d90eb73  pkd_0ebed.tgz" | md5sum -c - && tar xzf pkd_0ebed.tgz
## Run
bash ~/rss/pool/tri4_pkd_0ebed/pkd_0ebed/run_pkv2.sh pkd_0ebed
## Output
gs://rss-frozen1000-sync/jobpool/out/tri4/pkd_0ebed/ RESULT.md (first line '# pkd_0ebed DONE|FAILED'), summary.txt, out.tgz (uploaded by the run script). Paths: only ~/rss/pool/tri4_pkd_0ebed/.
