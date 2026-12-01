# Job f7cts07 (owner: fixer f7c, rss-fix-l4j) -- tape->stick exporter A/B on ONE scene: openaoe__raw_019fd5b1-d047-4cb1-8ab7-539b5f27d7f9_seg_2__t0265
Runner: bash
Timeout: 150
Result: self
Success: gsutil -q stat gs://rss-frozen1000-sync/jobpool/out/f7c/f7cts07/RESULT.md
Est.: 1 Isaac slot (GPU), 2 robosimstudio exports + 2 isaac_check + 2-4 level1 + peel tests, 20-90 min, ~3 cores. Writes only ~/rss/pool/f7cts07/; reads the live toolkit (~/rss/isaac, ~/rss/robosimstudio, ~/rss/isaac_doab), never modifies it. Re-runnable from scratch.
## Setup
mkdir -p ~/rss/pool/f7cts07 && gsutil -q cp gs://rss-frozen1000-sync/jobpool/inputs/f7c/tsjob.sh ~/rss/pool/f7cts07/tsjob.sh && echo "4589e1efca026ca216f53ad22db0eb67  /home/test/rss/pool/f7cts07/tsjob.sh" | md5sum -c
## Run
bash ~/rss/pool/f7cts07/tsjob.sh f7cts07 openaoe__raw_019fd5b1-d047-4cb1-8ab7-539b5f27d7f9_seg_2__t0265 ba746272a6885cd3a41ea12d8c6d72f5 RSS_SOFT_X=default
## Output
Uploaded by the script to gs://rss-frozen1000-sync/jobpool/out/f7c/f7cts07/: RESULT.md (first line '# f7cts07 DONE|FAILED'), out.tgz.
