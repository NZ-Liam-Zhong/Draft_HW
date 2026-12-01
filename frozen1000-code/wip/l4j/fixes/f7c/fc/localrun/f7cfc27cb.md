# Job f7cfc27cb (owner: fixer f7c, rss-fix-l4j) -- FINAL film-material exporter A/B REPEAT x3 on ONE scene: egoinfinity__84d6a129f48e4aea8a256564a738e8db
Runner: bash
Timeout: 180
Result: self
Success: gsutil -q stat gs://rss-frozen1000-sync/jobpool/out/f7c/f7cfc27cb/RESULT.md
Est.: 1 Isaac slot (GPU), 2 robosimstudio exports + 2 isaac_check + 2 level1, 30-70 min, ~3 cores. Toolkit pinned: both exporter arms + isaac_check carried in fcpkg.tgz (md5-checked); level1/isaac/robosimstudio = live, md5s recorded in RESULT.md. Writes only ~/rss/pool/f7cfc27cb/. Re-runnable from scratch.
## Setup
mkdir -p ~/rss/pool/f7cfc27cb && gsutil -q cp gs://rss-frozen1000-sync/jobpool/inputs/f7c/fcjob.sh ~/rss/pool/f7cfc27cb/fcjob.sh && echo "dcb6f5ed32c7f965d14a9dc4b2a1044f  /home/test/rss/pool/f7cfc27cb/fcjob.sh" | md5sum -c
## Run
bash ~/rss/pool/f7cfc27cb/fcjob.sh f7cfc27cb egoinfinity__84d6a129f48e4aea8a256564a738e8db f76cdd4eab7418fcaeb9a8ee97c7452f 0 RSS_SOFT_UNCAP=off
## Output
Uploaded by the script to gs://rss-frozen1000-sync/jobpool/out/f7c/f7cfc27cb/: RESULT.md (first line '# f7cfc27cb DONE|FAILED'), out.tgz.
