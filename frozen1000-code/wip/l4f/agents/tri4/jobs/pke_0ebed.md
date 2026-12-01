# Job pke_0ebed (owner: tri4)
Runner: bash
Result: self
Timeout: 150
Purpose: isaac_pack (tri4, eval_2 0ebed0ea): refined-bag twin test, release settle 6-12 s (pkd: 4/7, not settled at 6 s), drape 3/5 s; L1 even if gate fails (evaluator detail); live graders.
Est.: 1 job, up to 3 Isaac slots, <= 150 min.
## Setup
mkdir -p ~/rss/pool/tri4_pke_0ebed && cd ~/rss/pool/tri4_pke_0ebed && gsutil -q cp gs://rss-frozen1000-sync/jobpool/inputs/tri4/pke_0ebed/pke_0ebed.tgz . && echo "76ec7e16d4fed89d36251026f6633992  pke_0ebed.tgz" | md5sum -c - && tar xzf pke_0ebed.tgz
## Run
bash ~/rss/pool/tri4_pke_0ebed/pke_0ebed/run_pkv2.sh pke_0ebed
## Output
gs://rss-frozen1000-sync/jobpool/out/tri4/pke_0ebed/ RESULT.md (first line '# pke_0ebed DONE|FAILED'), summary.txt, out.tgz (uploaded by the run script). Paths: only ~/rss/pool/tri4_pke_0ebed/.
