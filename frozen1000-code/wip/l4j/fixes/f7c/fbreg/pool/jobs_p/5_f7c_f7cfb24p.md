# Job f7cfb24p (owner: fixer f7c, rss-fix-l4j) -- fed-pin hand-back (robosimstudio bridge) regression A/B on ONE scene: reka__76c672b0-412d-4b36-ab5e-28b985c542ea__t0370
Runner: bash
Timeout: 150
Result: self
Success: gsutil -q stat gs://rss-frozen1000-sync/jobpool/out/f7c/f7cfb24p/RESULT.md
Est.: robosimstudio RSS run x2 (~5 min); if the twin has fed pins: 2 exports + 2 isaac_check + 2 level1 (1 Isaac slot), 20-60 min, ~3 cores. Writes only ~/rss/pool/f7cfb24p/; reads the live toolkit, never modifies it; carries the staged robosimstudio. Re-runnable from scratch.
## Setup
mkdir -p ~/rss/pool/f7cfb24p && gsutil -q cp gs://rss-frozen1000-sync/jobpool/inputs/f7c/fbjob.sh ~/rss/pool/f7cfb24p/fbjob.sh && echo "2a767c9dbbd096c77ba329b42b63bab4  /home/test/rss/pool/f7cfb24p/fbjob.sh" | md5sum -c
## Run
bash ~/rss/pool/f7cfb24p/fbjob.sh f7cfb24p reka__76c672b0-412d-4b36-ab5e-28b985c542ea__t0370 9fb5c143595f9dd68a0ed3d6bb17dc2b RSS_SOFT_X=default
## Output
Uploaded by the script to gs://rss-frozen1000-sync/jobpool/out/f7c/f7cfb24p/: RESULT.md (first line '# f7cfb24p DONE|FAILED'), out.tgz.
