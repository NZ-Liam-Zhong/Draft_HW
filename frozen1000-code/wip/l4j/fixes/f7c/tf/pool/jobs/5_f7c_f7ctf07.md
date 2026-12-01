# Job f7ctf07 (owner: fixer f7c, rss-fix-l4j) -- tape-film iteration A/B on ONE scene: openaoe__raw_019fd5b1-d047-4cb1-8ab7-539b5f27d7f9_seg_2__t0265
Runner: bash
Timeout: 240
Result: self
Success: gsutil -q stat gs://rss-frozen1000-sync/jobpool/out/f7c/f7ctf07/RESULT.md
Est.: 1 Isaac slot (GPU), 2 exports + 2 isaac_check + 2-4 level1 + stick rig tests, 30-150 min, ~3 cores. Writes only ~/rss/pool/f7ctf07/; carries both exporter arms + rig + mech_runtime in the pkg; reads live ~/rss/isaac, ~/rss/robosimstudio, ~/rss/isaac_doab/level1.py (md5s recorded, never refused).
## Setup
mkdir -p ~/rss/pool/f7ctf07 && gsutil -q cp gs://rss-frozen1000-sync/jobpool/inputs/f7c/tfjob.sh ~/rss/pool/f7ctf07/tfjob.sh && echo "15902f1d9c997d0d712d781d508bcb69  /home/test/rss/pool/f7ctf07/tfjob.sh" | md5sum -c
## Run
bash ~/rss/pool/f7ctf07/tfjob.sh f7ctf07 openaoe__raw_019fd5b1-d047-4cb1-8ab7-539b5f27d7f9_seg_2__t0265 6ed9e162ff3415c5f8b7b020ef87ed28 RSS_SOFT_X=default
## Output
Uploaded by the script to gs://rss-frozen1000-sync/jobpool/out/f7c/f7ctf07/: RESULT.md (first line '# f7ctf07 DONE|FAILED'), out.tgz.
