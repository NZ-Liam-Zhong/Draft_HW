# Job f7cfc13s (owner: fixer f7c, rss-fix-l4j) -- FINAL film-material exporter A/B on ONE scene (f7c seal test twin, 14.4 N/point): egoinfinity__61ffc4dcfbd04a80abf9dcec07e0b89e
Runner: bash
Timeout: 105
Result: self
Success: gsutil -q stat gs://rss-frozen1000-sync/jobpool/out/f7c/f7cfc13s/RESULT.md
Est.: 1 Isaac slot (GPU), 2 robosimstudio exports + 2 isaac_check + 2 level1, 30-70 min, ~3 cores. Toolkit pinned: both exporter arms + isaac_check carried in fcpkg.tgz (md5-checked); level1/isaac/robosimstudio = live, md5s recorded in RESULT.md. Writes only ~/rss/pool/f7cfc13s/. Re-runnable from scratch.
## Setup
mkdir -p ~/rss/pool/f7cfc13s && gsutil -q cp gs://rss-frozen1000-sync/jobpool/inputs/f7c/fcjob.sh ~/rss/pool/f7cfc13s/fcjob.sh && echo "dcb6f5ed32c7f965d14a9dc4b2a1044f  /home/test/rss/pool/f7cfc13s/fcjob.sh" | md5sum -c
## Run
bash ~/rss/pool/f7cfc13s/fcjob.sh f7cfc13s egoinfinity__61ffc4dcfbd04a80abf9dcec07e0b89e f76cdd4eab7418fcaeb9a8ee97c7452f 3 RSS_FR_REST_BEND=auto FR_TWIN_URL=gs://rss-frozen1000-sync/scratch/f7c/test_twins/egoinfinity__61ffc4dcfbd04a80abf9dcec07e0b89e/twin
## Output
Uploaded by the script to gs://rss-frozen1000-sync/jobpool/out/f7c/f7cfc13s/: RESULT.md (first line '# f7cfc13s DONE|FAILED'), out.tgz.
