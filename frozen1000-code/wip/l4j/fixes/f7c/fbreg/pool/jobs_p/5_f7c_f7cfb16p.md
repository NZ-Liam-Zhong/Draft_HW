# Job f7cfb16p (owner: fixer f7c, rss-fix-l4j) -- fed-pin hand-back (robosimstudio bridge) regression A/B on ONE scene: openaoe__raw_019feeb8-bb5f-461d-9e37-d5142da6923a_seg_1__t0235
Runner: bash
Timeout: 150
Result: self
Success: gsutil -q stat gs://rss-frozen1000-sync/jobpool/out/f7c/f7cfb16p/RESULT.md
Est.: robosimstudio RSS run x2 (~5 min); if the twin has fed pins: 2 exports + 2 isaac_check + 2 level1 (1 Isaac slot), 20-60 min, ~3 cores. Writes only ~/rss/pool/f7cfb16p/; reads the live toolkit, never modifies it; carries the staged robosimstudio. Re-runnable from scratch.
## Setup
mkdir -p ~/rss/pool/f7cfb16p && gsutil -q cp gs://rss-frozen1000-sync/jobpool/inputs/f7c/fbjob.sh ~/rss/pool/f7cfb16p/fbjob.sh && echo "2a767c9dbbd096c77ba329b42b63bab4  /home/test/rss/pool/f7cfb16p/fbjob.sh" | md5sum -c
## Run
bash ~/rss/pool/f7cfb16p/fbjob.sh f7cfb16p openaoe__raw_019feeb8-bb5f-461d-9e37-d5142da6923a_seg_1__t0235 9fb5c143595f9dd68a0ed3d6bb17dc2b RSS_SOFT_UNCAP=off
## Output
Uploaded by the script to gs://rss-frozen1000-sync/jobpool/out/f7c/f7cfb16p/: RESULT.md (first line '# f7cfb16p DONE|FAILED'), out.tgz.
