# Job pk_00be8 (owner: tri4)
Runner: bash
Result: self
Timeout: 240
Purpose: L1 triage (frozen-1000): a1 packed-bag goal for egoinfinity__00be8c5b61e74e00a2a598187f1d63e3 draped in Isaac (isaac_pack, fixer1c tool) on the live film-out bundle + standalone Level 1 x2; live graders carried (level1 91b54a6f, doab_eval f4912395).
Est.: 1 job, up to 3 Isaac slots (pack + 2 L1 in parallel), 60-150 min.
## Setup
mkdir -p ~/rss/pool/tri4_pk_00be8 && cd ~/rss/pool/tri4_pk_00be8 && gsutil -q cp gs://rss-frozen1000-sync/jobpool/inputs/tri4/pk_00be8/pk_00be8.tgz . && echo "c3beabc9a1196bdccaf0882a95407f85  pk_00be8.tgz" | md5sum -c - && tar xzf pk_00be8.tgz
## Run
bash ~/rss/pool/tri4_pk_00be8/pk_00be8/run_pk.sh pk_00be8
## Output
gs://rss-frozen1000-sync/jobpool/out/tri4/pk_00be8/ RESULT.md (first line '# pk_00be8 DONE|FAILED'), summary.txt, out.tgz (uploaded by run_pk.sh). Paths: only ~/rss/pool/tri4_pk_00be8/.
