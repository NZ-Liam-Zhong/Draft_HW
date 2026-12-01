# Job pk_0ebed (owner: tri4)
Runner: bash
Result: self
Timeout: 180
Purpose: isaac_pack (tri4 triage, eval_2 0ebed0ea goal_invalid): fixer1zb a1 ring-in-bag goal re-draped in Isaac on staged bundle be259790; a = seals at L1, b/c = seal checks at L2 (11-13 ruling, f36866f8); L1 x2 on best; live graders carried.
Est.: 1 job, up to 3 Isaac slots, <= 180 min.
## Setup
mkdir -p ~/rss/pool/tri4_pk_0ebed && cd ~/rss/pool/tri4_pk_0ebed && gsutil -q cp gs://rss-frozen1000-sync/jobpool/inputs/tri4/pk_0ebed/pk_0ebed.tgz . && echo "95698df27c95f5841368d490d8885e0d  pk_0ebed.tgz" | md5sum -c - && tar xzf pk_0ebed.tgz
## Run
bash ~/rss/pool/tri4_pk_0ebed/pk_0ebed/run_pkv2.sh pk_0ebed
## Output
gs://rss-frozen1000-sync/jobpool/out/tri4/pk_0ebed/ RESULT.md (first line '# pk_0ebed DONE|FAILED'), summary.txt, out.tgz (uploaded by the run script). Paths: only ~/rss/pool/tri4_pk_0ebed/.
