# Job f7cfc20e (owner: fixer f7c, rss-fix-l4j) -- FINAL film-material exporter A/B CHECK-ONLY repeat (20c: new arm Device thrown 1.7 m, earlier 20: old arm 0.2 m -> check variance) on ONE scene, REBASED on tape deploy (old film pipe 68b518aa, new faeb6dd5): openaoe__raw_019ff5d7-e834-4e56-8401-5878b5e226b9_seg_2
Runner: bash
Timeout: 75
Result: self
Success: gsutil -q stat gs://rss-frozen1000-sync/jobpool/out/f7c/f7cfc20e/RESULT.md
Est.: 1 Isaac slot (GPU), 2 robosimstudio exports + 2 isaac_check + 2 level1, 30-70 min, ~3 cores. Toolkit pinned: both exporter arms + isaac_check carried in fcpkg.tgz (md5-checked); level1/isaac/robosimstudio = live, md5s recorded in RESULT.md. Writes only ~/rss/pool/f7cfc20e/. Re-runnable from scratch.
## Setup
mkdir -p ~/rss/pool/f7cfc20e && gsutil -q cp gs://rss-frozen1000-sync/jobpool/inputs/f7c/fcjob2.sh ~/rss/pool/f7cfc20e/fcjob2.sh && echo "a1393d323cce2a944f23b4fe1b012bf0  /home/test/rss/pool/f7cfc20e/fcjob2.sh" | md5sum -c
## Run
bash ~/rss/pool/f7cfc20e/fcjob2.sh f7cfc20e openaoe__raw_019ff5d7-e834-4e56-8401-5878b5e226b9_seg_2 14c21ea66ad17d86e859b6ac9375a002 0 RSS_FR_REST_BEND=flat
## Output
Uploaded by the script to gs://rss-frozen1000-sync/jobpool/out/f7c/f7cfc20e/: RESULT.md (first line '# f7cfc20e DONE|FAILED'), out.tgz.
