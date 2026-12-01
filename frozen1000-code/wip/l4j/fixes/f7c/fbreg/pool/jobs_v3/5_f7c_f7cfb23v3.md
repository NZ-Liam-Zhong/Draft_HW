# Job f7cfb23v3 (owner: fixer f7c, rss-fix-l4j) -- fed-pin hand-back (robosimstudio bridge) regression A/B on ONE scene: reka__0b49f28c-00a8-49e3-96a8-28704adacf1a__t0060
Runner: bash
Timeout: 150
Result: self
Success: gsutil -q stat gs://rss-frozen1000-sync/jobpool/out/f7c/f7cfb23v3/RESULT.md
Est.: robosimstudio RSS run x2 (~5 min); if the twin has fed pins: 2 exports + 2 isaac_check + 2 level1 (1 Isaac slot), 20-60 min, ~3 cores. Writes only ~/rss/pool/f7cfb23v3/; reads the live toolkit, never modifies it; carries the staged robosimstudio. Re-runnable from scratch.
## Setup
mkdir -p ~/rss/pool/f7cfb23v3 && gsutil -q cp gs://rss-frozen1000-sync/jobpool/inputs/f7c/fbjob.sh ~/rss/pool/f7cfb23v3/fbjob.sh && echo "c316a8c5619635974803178247e20268  /home/test/rss/pool/f7cfb23v3/fbjob.sh" | md5sum -c
## Run
bash ~/rss/pool/f7cfb23v3/fbjob.sh f7cfb23v3 reka__0b49f28c-00a8-49e3-96a8-28704adacf1a__t0060 d83963276d2b08c5d14b0f77d9c0d831 RSS_SOFT_X=default
## Output
Uploaded by the script to gs://rss-frozen1000-sync/jobpool/out/f7c/f7cfb23v3/: RESULT.md (first line '# f7cfb23v3 DONE|FAILED'), out.tgz.
