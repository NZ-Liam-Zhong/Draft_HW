# Job pkc_0ebed (owner: tri4)
Runner: bash
Result: self
Timeout: 120
Purpose: diagnostic isaac_pack (tri4, eval_2 0ebed0ea): grid goal, gate failed in pkb (ring-in-bag 0.0 for all 7); same packs with --l1-even-if-gate-fails to get the evaluator's containment details.
Est.: 1 job, up to 3 Isaac slots, <= 120 min.
## Setup
mkdir -p ~/rss/pool/tri4_pkc_0ebed && cd ~/rss/pool/tri4_pkc_0ebed && gsutil -q cp gs://rss-frozen1000-sync/jobpool/inputs/tri4/pkc_0ebed/pkc_0ebed.tgz . && echo "e12d35e97cd15d01995bb581ec6c7eee  pkc_0ebed.tgz" | md5sum -c - && tar xzf pkc_0ebed.tgz
## Run
bash ~/rss/pool/tri4_pkc_0ebed/pkc_0ebed/run_pkv2.sh pkc_0ebed
## Output
gs://rss-frozen1000-sync/jobpool/out/tri4/pkc_0ebed/ RESULT.md (first line '# pkc_0ebed DONE|FAILED'), summary.txt, out.tgz (uploaded by the run script). Paths: only ~/rss/pool/tri4_pkc_0ebed/.
