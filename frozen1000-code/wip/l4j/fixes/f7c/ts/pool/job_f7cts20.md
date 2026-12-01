# Job f7cts20 (owner: fixer f7c, rss-fix-l4j) -- tape->stick exporter A/B on ONE scene: openaoe__raw_019ff5e2-831c-44ef-a2a6-ad20c283f816_seg_2
Runner: bash
Timeout: 150
Result: self
Success: gsutil -q stat gs://rss-frozen1000-sync/jobpool/out/f7c/f7cts20/RESULT.md
Est.: 1 Isaac slot (GPU), 2 robosimstudio exports + 2 isaac_check + 2-4 level1 + peel tests, 20-90 min, ~3 cores. Writes only ~/rss/pool/f7cts20/; reads the live toolkit (~/rss/isaac, ~/rss/robosimstudio, ~/rss/isaac_doab), never modifies it. Re-runnable from scratch.
## Setup
mkdir -p ~/rss/pool/f7cts20 && gsutil -q cp gs://rss-frozen1000-sync/jobpool/inputs/f7c/tsjob.sh ~/rss/pool/f7cts20/tsjob.sh && echo "4589e1efca026ca216f53ad22db0eb67  /home/test/rss/pool/f7cts20/tsjob.sh" | md5sum -c
## Run
bash ~/rss/pool/f7cts20/tsjob.sh f7cts20 openaoe__raw_019ff5e2-831c-44ef-a2a6-ad20c283f816_seg_2 ba746272a6885cd3a41ea12d8c6d72f5 FR_TWIN_URL=gs://rss-frozen1000-sync/film_reexport/fixer1q/openaoe__raw_019ff5e2-831c-44ef-a2a6-ad20c283f816_seg_2/twin FR_EXPORT_MOD=fr_loosetape RSS_FR_REST_BEND=auto
## Output
Uploaded by the script to gs://rss-frozen1000-sync/jobpool/out/f7c/f7cts20/: RESULT.md (first line '# f7cts20 DONE|FAILED'), out.tgz.
