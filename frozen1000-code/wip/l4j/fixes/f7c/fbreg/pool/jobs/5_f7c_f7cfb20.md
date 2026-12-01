# Job f7cfb20 (owner: fixer f7c, rss-fix-l4j) -- fed-pin hand-back (robosimstudio bridge) regression A/B on ONE scene: openaoe__raw_019ff5e2-831c-44ef-a2a6-ad20c283f816_seg_2
Runner: bash
Timeout: 150
Result: self
Success: gsutil -q stat gs://rss-frozen1000-sync/jobpool/out/f7c/f7cfb20/RESULT.md
Est.: robosimstudio RSS run x2 (~5 min); if the twin has fed pins: 2 exports + 2 isaac_check + 2 level1 (1 Isaac slot), 20-60 min, ~3 cores. Writes only ~/rss/pool/f7cfb20/; reads the live toolkit, never modifies it; carries the staged robosimstudio. Re-runnable from scratch.
## Setup
mkdir -p ~/rss/pool/f7cfb20 && gsutil -q cp gs://rss-frozen1000-sync/jobpool/inputs/f7c/fbjob.sh ~/rss/pool/f7cfb20/fbjob.sh && echo "2a767c9dbbd096c77ba329b42b63bab4  /home/test/rss/pool/f7cfb20/fbjob.sh" | md5sum -c
## Run
bash ~/rss/pool/f7cfb20/fbjob.sh f7cfb20 openaoe__raw_019ff5e2-831c-44ef-a2a6-ad20c283f816_seg_2 4e2e1f8ee75a5b29bf86b2f9d06574bc FR_TWIN_URL=gs://rss-frozen1000-sync/film_reexport/fixer1q/openaoe__raw_019ff5e2-831c-44ef-a2a6-ad20c283f816_seg_2/twin FR_EXPORT_MOD=fr_loosetape RSS_FR_REST_BEND=auto
## Output
Uploaded by the script to gs://rss-frozen1000-sync/jobpool/out/f7c/f7cfb20/: RESULT.md (first line '# f7cfb20 DONE|FAILED'), out.tgz.
