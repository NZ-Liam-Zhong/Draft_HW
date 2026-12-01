# Job f7cfc14 (owner: fixer f7c, rss-fix-l4j) -- FINAL film-material exporter A/B on ONE scene: egoinfinity__6899141aafdd41e298a1194e814aa69e
Runner: bash
Timeout: 195
Result: self
Success: gsutil -q stat gs://rss-frozen1000-sync/jobpool/out/f7c/f7cfc14/RESULT.md
Est.: 1 Isaac slot (GPU), 2 robosimstudio exports + 2 isaac_check + 6 level1, 30-130 min, ~3 cores. Toolkit pinned: both exporter arms + isaac_check carried in fcpkg.tgz (md5-checked); level1/isaac/robosimstudio = live, md5s recorded in RESULT.md. Writes only ~/rss/pool/f7cfc14/. Re-runnable from scratch.
## Setup
mkdir -p ~/rss/pool/f7cfc14 && gsutil -q cp gs://rss-frozen1000-sync/jobpool/inputs/f7c/fcjob.sh ~/rss/pool/f7cfc14/fcjob.sh && echo "dcb6f5ed32c7f965d14a9dc4b2a1044f  /home/test/rss/pool/f7cfc14/fcjob.sh" | md5sum -c
## Run
bash ~/rss/pool/f7cfc14/fcjob.sh f7cfc14 egoinfinity__6899141aafdd41e298a1194e814aa69e f76cdd4eab7418fcaeb9a8ee97c7452f 3 RSS_SOFT_UNCAP=off RSS_FR_REST_BEND=flat
## Output
Uploaded by the script to gs://rss-frozen1000-sync/jobpool/out/f7c/f7cfc14/: RESULT.md (first line '# f7cfc14 DONE|FAILED'), out.tgz.
