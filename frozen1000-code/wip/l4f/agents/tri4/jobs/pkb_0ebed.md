# Job pkb_0ebed (owner: tri4)
Runner: bash
Result: self
Timeout: 180
Purpose: isaac_pack (tri4 triage, eval_2 0ebed0ea): a1 bags overlapped (pk_0ebed: tent 1.1 mm from the neighbour ring) -> 3x3 grid layout in the output bin; seals at L1 (a,d) vs L2 (b,c); 2 heights; L1 x2 on best; live graders.
Est.: 1 job, up to 3 Isaac slots, <= 180 min.
## Setup
mkdir -p ~/rss/pool/tri4_pkb_0ebed && cd ~/rss/pool/tri4_pkb_0ebed && gsutil -q cp gs://rss-frozen1000-sync/jobpool/inputs/tri4/pkb_0ebed/pkb_0ebed.tgz . && echo "f274e6c4f06854bc43870cf0f10690cb  pkb_0ebed.tgz" | md5sum -c - && tar xzf pkb_0ebed.tgz
## Run
bash ~/rss/pool/tri4_pkb_0ebed/pkb_0ebed/run_pkv2.sh pkb_0ebed
## Output
gs://rss-frozen1000-sync/jobpool/out/tri4/pkb_0ebed/ RESULT.md (first line '# pkb_0ebed DONE|FAILED'), summary.txt, out.tgz (uploaded by the run script). Paths: only ~/rss/pool/tri4_pkb_0ebed/.
