# Job band3_019fea1c (owner: fixer f7e, rss-fix-l4k) -- band pre-strain + rod solid-overlap filter: Level 1 NEW only (prototype usd_export 0ae92e8a), ONE scene: openaoe__raw_019fea1c-16b7-4ad1-b3ca-f66d73b84b2f_seg_1__t0123
Runner: bash
Timeout: 180
Result: self
Success: gsutil -q stat gs://rss-frozen1000-sync/jobpool/out/f7e/band3_019fea1c/RESULT.md
Est.: 1 Isaac slot, 1 run, 15-60 min, ~2-3 cores. Writes only ~/rss/pool/band3_019fea1c/; reads the live toolkit (expects shared usd_export md5 c3dacc18, else FAILED without running). Re-runnable from scratch.
## Setup
mkdir -p ~/rss/pool/band3_019fea1c
gsutil -q cp gs://rss-frozen1000-sync/jobpool/inputs/f7e/f7ejob.sh ~/rss/pool/band3_019fea1c/f7ejob.sh
## Run
bash ~/rss/pool/band3_019fea1c/f7ejob.sh band3_019fea1c band3 openaoe__raw_019fea1c-16b7-4ad1-b3ca-f66d73b84b2f_seg_1__t0123 9d64ecb8e0437cedc470e5d9e89aeca7
## Output
Uploaded by the script to gs://rss-frozen1000-sync/jobpool/out/f7e/band3_019fea1c/: RESULT.md (first line '# band3_019fea1c DONE|FAILED'), job.log, run.out, band_out.tgz.
