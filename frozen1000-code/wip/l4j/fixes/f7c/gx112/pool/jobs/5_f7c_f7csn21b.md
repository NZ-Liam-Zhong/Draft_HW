# Job f7csn21b (owner: fixer f7c, rss-fix-l4j) -- tape-snap exporter A/B on ONE scene with snaps on articulation links: egoinfinity__GX011112_7a6367ded0f4
Runner: bash
Timeout: 240
Result: self
Success: gsutil -q stat gs://rss-frozen1000-sync/jobpool/out/f7c/f7csn21b/RESULT.md
Est.: 1 Isaac slot (GPU), 2 exports + 2 isaac_check + 2 level1, 30-120 min, ~3 cores. Writes only ~/rss/pool/f7csn21b/; carries both exporter arms (film pipe 05fb206e vs 05fb206e + tape snap d0c795b6) in the pkg; reads live ~/rss/isaac, ~/rss/robosimstudio, ~/rss/isaac_doab/level1.py (md5s recorded, never refused).
## Setup
mkdir -p ~/rss/pool/f7csn21b && gsutil -q cp gs://rss-frozen1000-sync/jobpool/inputs/f7c/sjob2.sh ~/rss/pool/f7csn21b/sjob2.sh && echo "8967f7b4344f5fad5d3cf861fda1f818  /home/test/rss/pool/f7csn21b/sjob2.sh" | md5sum -c
## Run
bash ~/rss/pool/f7csn21b/sjob2.sh f7csn21b egoinfinity__GX011112_7a6367ded0f4 1a7175285c31bb65eb5d945be995ec35
## Output
Uploaded by the script to gs://rss-frozen1000-sync/jobpool/out/f7c/f7csn21b/: RESULT.md (first line '# f7csn21b DONE|FAILED'), out.tgz.
