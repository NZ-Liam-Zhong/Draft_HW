# Job f7ctf20r (owner: fixer f7c, rss-fix-l4j) -- tape-film iteration A/B on ONE scene: openaoe__raw_019ff5e2-831c-44ef-a2a6-ad20c283f816_seg_2
Runner: bash
Timeout: 240
Result: self
Success: gsutil -q stat gs://rss-frozen1000-sync/jobpool/out/f7c/f7ctf20r/RESULT.md
Est.: 1 Isaac slot (GPU), 2 exports + 2 isaac_check + 2-4 level1 + stick rig tests, 30-150 min, ~3 cores. Writes only ~/rss/pool/f7ctf20r/; carries both exporter arms + rig + mech_runtime in the pkg; reads live ~/rss/isaac, ~/rss/robosimstudio, ~/rss/isaac_doab/level1.py (md5s recorded, never refused).
## Setup
mkdir -p ~/rss/pool/f7ctf20r && gsutil -q cp gs://rss-frozen1000-sync/jobpool/inputs/f7c/tfjob.sh ~/rss/pool/f7ctf20r/tfjob.sh && echo "15902f1d9c997d0d712d781d508bcb69  /home/test/rss/pool/f7ctf20r/tfjob.sh" | md5sum -c
## Run
bash ~/rss/pool/f7ctf20r/tfjob.sh f7ctf20r openaoe__raw_019ff5e2-831c-44ef-a2a6-ad20c283f816_seg_2 6ed9e162ff3415c5f8b7b020ef87ed28 FR_TWIN_URL=gs://rss-frozen1000-sync/film_reexport/fixer1q/openaoe__raw_019ff5e2-831c-44ef-a2a6-ad20c283f816_seg_2/twin FR_EXPORT_MOD=fr_loosetape RSS_FR_REST_BEND=auto
## Output
Uploaded by the script to gs://rss-frozen1000-sync/jobpool/out/f7c/f7ctf20r/: RESULT.md (first line '# f7ctf20r DONE|FAILED'), out.tgz.
