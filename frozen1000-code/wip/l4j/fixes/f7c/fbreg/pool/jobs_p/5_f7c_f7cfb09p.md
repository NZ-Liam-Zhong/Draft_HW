# Job f7cfb09p (owner: fixer f7c, rss-fix-l4j) -- fed-pin hand-back (robosimstudio bridge) regression A/B on ONE scene: openaoe__raw_019fd754-7b1e-4095-8904-234dfba0150c_seg_2
Runner: bash
Timeout: 150
Result: self
Success: gsutil -q stat gs://rss-frozen1000-sync/jobpool/out/f7c/f7cfb09p/RESULT.md
Est.: robosimstudio RSS run x2 (~5 min); if the twin has fed pins: 2 exports + 2 isaac_check + 2 level1 (1 Isaac slot), 20-60 min, ~3 cores. Writes only ~/rss/pool/f7cfb09p/; reads the live toolkit, never modifies it; carries the staged robosimstudio. Re-runnable from scratch.
## Setup
mkdir -p ~/rss/pool/f7cfb09p && gsutil -q cp gs://rss-frozen1000-sync/jobpool/inputs/f7c/fbjob.sh ~/rss/pool/f7cfb09p/fbjob.sh && echo "2a767c9dbbd096c77ba329b42b63bab4  /home/test/rss/pool/f7cfb09p/fbjob.sh" | md5sum -c
## Run
bash ~/rss/pool/f7cfb09p/fbjob.sh f7cfb09p openaoe__raw_019fd754-7b1e-4095-8904-234dfba0150c_seg_2 9fb5c143595f9dd68a0ed3d6bb17dc2b RSS_SOFT_X=default
## Output
Uploaded by the script to gs://rss-frozen1000-sync/jobpool/out/f7c/f7cfb09p/: RESULT.md (first line '# f7cfb09p DONE|FAILED'), out.tgz.
