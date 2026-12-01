# Job f7ctf06r (owner: fixer f7c, rss-fix-l4j) -- tape-film iteration A/B on ONE scene: egoinfinity__raw_7543ceeac700
Runner: bash
Timeout: 240
Result: self
Success: gsutil -q stat gs://rss-frozen1000-sync/jobpool/out/f7c/f7ctf06r/RESULT.md
Est.: 1 Isaac slot (GPU), 2 exports + 2 isaac_check + 2-4 level1 + stick rig tests, 30-150 min, ~3 cores. Writes only ~/rss/pool/f7ctf06r/; carries both exporter arms + rig + mech_runtime in the pkg; reads live ~/rss/isaac, ~/rss/robosimstudio, ~/rss/isaac_doab/level1.py (md5s recorded, never refused).
## Setup
mkdir -p ~/rss/pool/f7ctf06r && gsutil -q cp gs://rss-frozen1000-sync/jobpool/inputs/f7c/tfjob.sh ~/rss/pool/f7ctf06r/tfjob.sh && echo "15902f1d9c997d0d712d781d508bcb69  /home/test/rss/pool/f7ctf06r/tfjob.sh" | md5sum -c
## Run
bash ~/rss/pool/f7ctf06r/tfjob.sh f7ctf06r egoinfinity__raw_7543ceeac700 6ed9e162ff3415c5f8b7b020ef87ed28 
## Output
Uploaded by the script to gs://rss-frozen1000-sync/jobpool/out/f7c/f7ctf06r/: RESULT.md (first line '# f7ctf06r DONE|FAILED'), out.tgz.
