# Job band3_1873b5fd (owner: fixer f7e, rss-fix-l4k) -- band pre-strain + rod solid-overlap filter: Level 1 NEW only (prototype usd_export 0ae92e8a), ONE scene: egoinfinity__1873b5fd929d47f2923727e2fd7c3625
Runner: bash
Timeout: 180
Result: self
Success: gsutil -q stat gs://rss-frozen1000-sync/jobpool/out/f7e/band3_1873b5fd/RESULT.md
Est.: 1 Isaac slot, 1 run, 15-60 min, ~2-3 cores. Writes only ~/rss/pool/band3_1873b5fd/; reads the live toolkit (expects shared usd_export md5 c3dacc18, else FAILED without running). Re-runnable from scratch.
## Setup
mkdir -p ~/rss/pool/band3_1873b5fd
gsutil -q cp gs://rss-frozen1000-sync/jobpool/inputs/f7e/f7ejob.sh ~/rss/pool/band3_1873b5fd/f7ejob.sh
## Run
bash ~/rss/pool/band3_1873b5fd/f7ejob.sh band3_1873b5fd band3 egoinfinity__1873b5fd929d47f2923727e2fd7c3625 9d64ecb8e0437cedc470e5d9e89aeca7
## Output
Uploaded by the script to gs://rss-frozen1000-sync/jobpool/out/f7e/band3_1873b5fd/: RESULT.md (first line '# band3_1873b5fd DONE|FAILED'), job.log, run.out, band_out.tgz.
