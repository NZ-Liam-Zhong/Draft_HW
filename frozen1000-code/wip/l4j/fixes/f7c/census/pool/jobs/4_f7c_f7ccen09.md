# Job f7ccen09 (owner: fixer f7c, rss-fix-l4j) -- fed-pin census: build ~34 twins (list part_09 in cenpkg.tgz) with the LIVE robosimstudio, list every fed pin's body mass and stiffness
Runner: bash
Timeout: 300
Result: self
Success: gsutil -q stat gs://rss-frozen1000-sync/jobpool/out/f7c/f7ccen09/RESULT.md
Est.: ~34 RSS scene builds (no Isaac), 1-5 min each, ~2 cores. Writes only ~/rss/pool/f7ccen09/; reads the live robosimstudio, never modifies it. Re-runnable from scratch.
## Setup
mkdir -p ~/rss/pool/f7ccen09 && gsutil -q cp gs://rss-frozen1000-sync/jobpool/inputs/f7c/cenjob.sh ~/rss/pool/f7ccen09/cenjob.sh && echo "3c37be5c834e8a568abe734202b60d41  /home/test/rss/pool/f7ccen09/cenjob.sh" | md5sum -c
## Run
bash ~/rss/pool/f7ccen09/cenjob.sh f7ccen09 part_09
## Output
Uploaded by the script to gs://rss-frozen1000-sync/jobpool/out/f7c/f7ccen09/: RESULT.md (first line '# f7ccen09 DONE|FAILED'), out.tgz (res/<sid>.json).
