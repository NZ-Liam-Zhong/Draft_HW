# Job f7cfc17 (owner: fixer f7c, rss-fix-l4j) -- FINAL film-material exporter A/B on ONE scene: egoinfinity__b0d62d1d5d9e4c649f0a8d58043c6084
Runner: bash
Timeout: 105
Result: self
Success: gsutil -q stat gs://rss-frozen1000-sync/jobpool/out/f7c/f7cfc17/RESULT.md
Est.: 1 Isaac slot (GPU), 2 robosimstudio exports + 2 isaac_check + 2 level1, 30-70 min, ~3 cores. Toolkit pinned: both exporter arms + isaac_check carried in fcpkg.tgz (md5-checked); level1/isaac/robosimstudio = live, md5s recorded in RESULT.md. Writes only ~/rss/pool/f7cfc17/. Re-runnable from scratch.
## Setup
mkdir -p ~/rss/pool/f7cfc17 && gsutil -q cp gs://rss-frozen1000-sync/jobpool/inputs/f7c/fcjob.sh ~/rss/pool/f7cfc17/fcjob.sh && echo "dcb6f5ed32c7f965d14a9dc4b2a1044f  /home/test/rss/pool/f7cfc17/fcjob.sh" | md5sum -c
## Run
bash ~/rss/pool/f7cfc17/fcjob.sh f7cfc17 egoinfinity__b0d62d1d5d9e4c649f0a8d58043c6084 f76cdd4eab7418fcaeb9a8ee97c7452f 1 RSS_FR_REST_BEND=flat
## Output
Uploaded by the script to gs://rss-frozen1000-sync/jobpool/out/f7c/f7cfc17/: RESULT.md (first line '# f7cfc17 DONE|FAILED'), out.tgz.
