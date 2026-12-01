# Job f7cfb27v3 (owner: fixer f7c, rss-fix-l4j) -- fed-pin hand-back (robosimstudio bridge) regression A/B on ONE scene: openaoe__raw_019ff06f-5c70-4715-b42f-20f31d4dfb4a_seg_3__t0000
Runner: bash
Timeout: 150
Result: self
Success: gsutil -q stat gs://rss-frozen1000-sync/jobpool/out/f7c/f7cfb27v3/RESULT.md
Est.: robosimstudio RSS run x2 (~5 min); if the twin has fed pins: 2 exports + 2 isaac_check + 2 level1 (1 Isaac slot), 20-60 min, ~3 cores. Writes only ~/rss/pool/f7cfb27v3/; reads the live toolkit, never modifies it; carries the staged robosimstudio. Re-runnable from scratch.
## Setup
mkdir -p ~/rss/pool/f7cfb27v3 && gsutil -q cp gs://rss-frozen1000-sync/jobpool/inputs/f7c/fbjob.sh ~/rss/pool/f7cfb27v3/fbjob.sh && echo "c316a8c5619635974803178247e20268  /home/test/rss/pool/f7cfb27v3/fbjob.sh" | md5sum -c
## Run
bash ~/rss/pool/f7cfb27v3/fbjob.sh f7cfb27v3 openaoe__raw_019ff06f-5c70-4715-b42f-20f31d4dfb4a_seg_3__t0000 d83963276d2b08c5d14b0f77d9c0d831 
## Output
Uploaded by the script to gs://rss-frozen1000-sync/jobpool/out/f7c/f7cfb27v3/: RESULT.md (first line '# f7cfb27v3 DONE|FAILED'), out.tgz.
