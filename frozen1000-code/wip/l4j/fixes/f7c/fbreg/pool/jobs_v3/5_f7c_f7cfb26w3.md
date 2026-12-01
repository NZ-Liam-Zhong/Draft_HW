# Job f7cfb26w3 (owner: fixer f7c, rss-fix-l4j) -- fed-pin hand-back (robosimstudio bridge) regression A/B on ONE scene: egoinfinity__ef6fe8dfa0c04050be327ac10634ea4d
Runner: bash
Timeout: 150
Result: self
Success: gsutil -q stat gs://rss-frozen1000-sync/jobpool/out/f7c/f7cfb26w3/RESULT.md
Est.: robosimstudio RSS run x2 (~5 min); if the twin has fed pins: 2 exports + 2 isaac_check + 2 level1 (1 Isaac slot), 20-60 min, ~3 cores. Writes only ~/rss/pool/f7cfb26w3/; reads the live toolkit, never modifies it; carries the staged robosimstudio. Re-runnable from scratch.
## Setup
mkdir -p ~/rss/pool/f7cfb26w3 && gsutil -q cp gs://rss-frozen1000-sync/jobpool/inputs/f7c/fbjob.sh ~/rss/pool/f7cfb26w3/fbjob.sh && echo "c316a8c5619635974803178247e20268  /home/test/rss/pool/f7cfb26w3/fbjob.sh" | md5sum -c
## Run
bash ~/rss/pool/f7cfb26w3/fbjob.sh f7cfb26w3 egoinfinity__ef6fe8dfa0c04050be327ac10634ea4d d83963276d2b08c5d14b0f77d9c0d831 FR_TWIN_URL=gs://rss-frozen1000-sync/scratch/f7c/tri2_feedback/staged_twin/twin
## Output
Uploaded by the script to gs://rss-frozen1000-sync/jobpool/out/f7c/f7cfb26w3/: RESULT.md (first line '# f7cfb26w3 DONE|FAILED'), out.tgz.
