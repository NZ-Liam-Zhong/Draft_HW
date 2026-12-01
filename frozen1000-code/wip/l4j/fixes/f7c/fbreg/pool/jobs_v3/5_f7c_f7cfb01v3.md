# Job f7cfb01v3 (owner: fixer f7c, rss-fix-l4j) -- fed-pin hand-back (robosimstudio bridge) regression A/B on ONE scene: egoinfinity__d83963276d2b08c5d14b0f77d9c0d831
Runner: bash
Timeout: 150
Result: self
Success: gsutil -q stat gs://rss-frozen1000-sync/jobpool/out/f7c/f7cfb01v3/RESULT.md
Est.: robosimstudio RSS run x2 (~5 min); if the twin has fed pins: 2 exports + 2 isaac_check + 2 level1 (1 Isaac slot), 20-60 min, ~3 cores. Writes only ~/rss/pool/f7cfb01v3/; reads the live toolkit, never modifies it; carries the staged robosimstudio. Re-runnable from scratch.
## Setup
mkdir -p ~/rss/pool/f7cfb01v3 && gsutil -q cp gs://rss-frozen1000-sync/jobpool/inputs/f7c/fbjob.sh ~/rss/pool/f7cfb01v3/fbjob.sh && echo "c316a8c5619635974803178247e20268  /home/test/rss/pool/f7cfb01v3/fbjob.sh" | md5sum -c
## Run
bash ~/rss/pool/f7cfb01v3/fbjob.sh f7cfb01v3 egoinfinity__2cfa0172868f43e2835c8770ec261d40 d83963276d2b08c5d14b0f77d9c0d831 RSS_SOFT_CAP=0.5
## Output
Uploaded by the script to gs://rss-frozen1000-sync/jobpool/out/f7c/f7cfb01v3/: RESULT.md (first line '# f7cfb01v3 DONE|FAILED'), out.tgz.
