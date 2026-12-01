# Job fric4_019febea (owner: fixer f7e, rss-fix-l4k) -- 898c69ae soft-on-support friction stick v4 (final code): Level 1 old (live) / new (dev exporter+evaluator) / old2 (repeat), ONE scene: openaoe__raw_019febea-0bcf-4eaf-843b-cf4ce3d08b1a_seg_3__t0249
Runner: bash
Timeout: 720
Result: self
Success: gsutil -q stat gs://rss-frozen1000-sync/jobpool/out/f7e/fric4_019febea/RESULT.md
Est.: 1 Isaac slot, 3 sequential runs, 1-6 h, ~2-3 cores. Writes only ~/rss/pool/fric4_019febea/; reads the live toolkit (expects live usd_export 77febf09, doab_eval 6cb7a08e, level1 a4b32b18, mech_runtime 10991b7b, else FAILED with STOP without running). Re-runnable from scratch.
## Setup
mkdir -p ~/rss/pool/fric4_019febea
gsutil -q cp gs://rss-frozen1000-sync/jobpool/inputs/f7e/f7ejob.sh ~/rss/pool/fric4_019febea/f7ejob.sh
## Run
bash ~/rss/pool/fric4_019febea/f7ejob.sh fric4_019febea fric4 openaoe__raw_019febea-0bcf-4eaf-843b-cf4ce3d08b1a_seg_3__t0249 dad1fa7a3737422f52c037db6dfa6c9b
## Output
Uploaded by the script to gs://rss-frozen1000-sync/jobpool/out/f7e/fric4_019febea/: RESULT.md (first line '# fric4_019febea DONE|FAILED'), job.log, run.out, fric_out.tgz.
