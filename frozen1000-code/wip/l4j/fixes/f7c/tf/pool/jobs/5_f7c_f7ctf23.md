# Job f7ctf23 (owner: fixer f7c, rss-fix-l4j) -- tape-film iteration A/B on ONE scene: reka__0b49f28c-00a8-49e3-96a8-28704adacf1a__t0060
Runner: bash
Timeout: 240
Result: self
Success: gsutil -q stat gs://rss-frozen1000-sync/jobpool/out/f7c/f7ctf23/RESULT.md
Est.: 1 Isaac slot (GPU), 2 exports + 2 isaac_check + 2-4 level1 + stick rig tests, 30-150 min, ~3 cores. Writes only ~/rss/pool/f7ctf23/; carries both exporter arms + rig + mech_runtime in the pkg; reads live ~/rss/isaac, ~/rss/robosimstudio, ~/rss/isaac_doab/level1.py (md5s recorded, never refused).
## Setup
mkdir -p ~/rss/pool/f7ctf23 && gsutil -q cp gs://rss-frozen1000-sync/jobpool/inputs/f7c/tfjob.sh ~/rss/pool/f7ctf23/tfjob.sh && echo "15902f1d9c997d0d712d781d508bcb69  /home/test/rss/pool/f7ctf23/tfjob.sh" | md5sum -c
## Run
bash ~/rss/pool/f7ctf23/tfjob.sh f7ctf23 reka__0b49f28c-00a8-49e3-96a8-28704adacf1a__t0060 6ed9e162ff3415c5f8b7b020ef87ed28 RSS_SOFT_X=default
## Output
Uploaded by the script to gs://rss-frozen1000-sync/jobpool/out/f7c/f7ctf23/: RESULT.md (first line '# f7ctf23 DONE|FAILED'), out.tgz.
