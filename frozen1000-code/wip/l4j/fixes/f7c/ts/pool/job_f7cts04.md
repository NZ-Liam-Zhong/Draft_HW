# Job f7cts04 (owner: fixer f7c, rss-fix-l4j) -- tape->stick exporter A/B on ONE scene: egoinfinity__GX011457_0be4ff013d04
Runner: bash
Timeout: 150
Result: self
Success: gsutil -q stat gs://rss-frozen1000-sync/jobpool/out/f7c/f7cts04/RESULT.md
Est.: 1 Isaac slot (GPU), 2 robosimstudio exports + 2 isaac_check + 2-4 level1 + peel tests, 20-90 min, ~3 cores. Writes only ~/rss/pool/f7cts04/; reads the live toolkit (~/rss/isaac, ~/rss/robosimstudio, ~/rss/isaac_doab), never modifies it. Re-runnable from scratch.
## Setup
mkdir -p ~/rss/pool/f7cts04 && gsutil -q cp gs://rss-frozen1000-sync/jobpool/inputs/f7c/tsjob.sh ~/rss/pool/f7cts04/tsjob.sh && echo "4589e1efca026ca216f53ad22db0eb67  /home/test/rss/pool/f7cts04/tsjob.sh" | md5sum -c
## Run
bash ~/rss/pool/f7cts04/tsjob.sh f7cts04 egoinfinity__GX011457_0be4ff013d04 ba746272a6885cd3a41ea12d8c6d72f5 
## Output
Uploaded by the script to gs://rss-frozen1000-sync/jobpool/out/f7c/f7cts04/: RESULT.md (first line '# f7cts04 DONE|FAILED'), out.tgz.
