# Job f7cfb26r1 (owner: fixer f7c, rss-fix-l4j) -- fed-pin hand-back (robosimstudio bridge) regression A/B on ONE scene: egoinfinity__ef6fe8dfa0c04050be327ac10634ea4d
Runner: bash
Timeout: 150
Result: self
Success: gsutil -q stat gs://rss-frozen1000-sync/jobpool/out/f7c/f7cfb26r1/RESULT.md
Est.: robosimstudio RSS run x2 (~5 min); if the twin has fed pins: 2 exports + 2 isaac_check + 2 level1 (1 Isaac slot), 20-60 min, ~3 cores. Writes only ~/rss/pool/f7cfb26r1/; reads the live toolkit, never modifies it; carries the staged robosimstudio. Re-runnable from scratch.
## Setup
mkdir -p ~/rss/pool/f7cfb26r1 && gsutil -q cp gs://rss-frozen1000-sync/jobpool/inputs/f7c/fbjob.sh ~/rss/pool/f7cfb26r1/fbjob.sh && echo "2a767c9dbbd096c77ba329b42b63bab4  /home/test/rss/pool/f7cfb26r1/fbjob.sh" | md5sum -c
## Run
bash ~/rss/pool/f7cfb26r1/fbjob.sh f7cfb26r1 egoinfinity__ef6fe8dfa0c04050be327ac10634ea4d 9fb5c143595f9dd68a0ed3d6bb17dc2b FR_TWIN_URL=gs://rss-frozen1000-sync/scratch/f7c/tri2_feedback/staged_twin/twin
## Output
Uploaded by the script to gs://rss-frozen1000-sync/jobpool/out/f7c/f7cfb26r1/: RESULT.md (first line '# f7cfb26r1 DONE|FAILED'), out.tgz.
