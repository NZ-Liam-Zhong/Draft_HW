# Job f7ctf14r (owner: fixer f7c, rss-fix-l4j) -- tape-film iteration A/B on ONE scene: openaoe__raw_019feb95-354e-4a98-94d3-a0ebcebf02b2_seg_1__t0275
Runner: bash
Timeout: 240
Result: self
Success: gsutil -q stat gs://rss-frozen1000-sync/jobpool/out/f7c/f7ctf14r/RESULT.md
Est.: 1 Isaac slot (GPU), 2 exports + 2 isaac_check + 2-4 level1 + stick rig tests, 30-150 min, ~3 cores. Writes only ~/rss/pool/f7ctf14r/; carries both exporter arms + rig + mech_runtime in the pkg; reads live ~/rss/isaac, ~/rss/robosimstudio, ~/rss/isaac_doab/level1.py (md5s recorded, never refused).
## Setup
mkdir -p ~/rss/pool/f7ctf14r && gsutil -q cp gs://rss-frozen1000-sync/jobpool/inputs/f7c/tfjob.sh ~/rss/pool/f7ctf14r/tfjob.sh && echo "15902f1d9c997d0d712d781d508bcb69  /home/test/rss/pool/f7ctf14r/tfjob.sh" | md5sum -c
## Run
bash ~/rss/pool/f7ctf14r/tfjob.sh f7ctf14r openaoe__raw_019feb95-354e-4a98-94d3-a0ebcebf02b2_seg_1__t0275 6ed9e162ff3415c5f8b7b020ef87ed28 RSS_SOFT_X=default RSS_FR_REST_BEND=flat
## Output
Uploaded by the script to gs://rss-frozen1000-sync/jobpool/out/f7c/f7ctf14r/: RESULT.md (first line '# f7ctf14r DONE|FAILED'), out.tgz.
