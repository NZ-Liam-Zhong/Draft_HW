# Job pk_fcf71 (owner: tri4)
Runner: bash
Result: self
Timeout: 240
Purpose: L1 triage (frozen-1000): a1 packed-bag goal for egoinfinity__fcf71dbdd2ef4d87811873388324f9e9 draped in Isaac (isaac_pack, fixer1c tool) on the live film-out bundle + standalone Level 1 x2; live graders carried (level1 91b54a6f, doab_eval f4912395).
Est.: 1 job, up to 3 Isaac slots (pack + 2 L1 in parallel), 60-150 min.
## Setup
mkdir -p ~/rss/pool/tri4_pk_fcf71 && cd ~/rss/pool/tri4_pk_fcf71 && gsutil -q cp gs://rss-frozen1000-sync/jobpool/inputs/tri4/pk_fcf71/pk_fcf71.tgz . && echo "3ff87d8b6b93eccc6906007a789ebd36  pk_fcf71.tgz" | md5sum -c - && tar xzf pk_fcf71.tgz
## Run
bash ~/rss/pool/tri4_pk_fcf71/pk_fcf71/run_pk.sh pk_fcf71
## Output
gs://rss-frozen1000-sync/jobpool/out/tri4/pk_fcf71/ RESULT.md (first line '# pk_fcf71 DONE|FAILED'), summary.txt, out.tgz (uploaded by run_pk.sh). Paths: only ~/rss/pool/tri4_pk_fcf71/.
