# Job pkf_0ebed (owner: tri4)
Runner: bash
Result: self
Timeout: 90
Purpose: 0ebed0ea: isaac_pack on refined-bag twin with rings centred in bags (goalC), drape 3/5 s, settle 6-12 s, L1 even if gate fails
Est.: 1 job, up to 3 Isaac slots, <= 90 min.
## Setup
mkdir -p ~/rss/pool/tri4_pkf_0ebed && cd ~/rss/pool/tri4_pkf_0ebed && gsutil -q cp gs://rss-frozen1000-sync/jobpool/inputs/tri4/pkf_0ebed/pkf_0ebed.tgz . && echo "e3ec5a2eee66131bdaa3d6d6a28fc18f  pkf_0ebed.tgz" | md5sum -c - && tar xzf pkf_0ebed.tgz
## Run
bash ~/rss/pool/tri4_pkf_0ebed/pkf_0ebed/run_pkv2.sh pkf_0ebed
## Output
gs://rss-frozen1000-sync/jobpool/out/tri4/pkf_0ebed/ RESULT.md (first line '# pkf_0ebed DONE|FAILED'), summary.txt, out.tgz (uploaded by the run script). Paths: only ~/rss/pool/tri4_pkf_0ebed/.
