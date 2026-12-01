# Job f7csn05 (owner: fixer f7c, rss-fix-l4j) -- tape-snap exporter A/B on ONE scene with snaps on articulation links: egoinfinity__2e22c742133f4828a66e53838d0c9179
Runner: bash
Timeout: 240
Result: self
Success: gsutil -q stat gs://rss-frozen1000-sync/jobpool/out/f7c/f7csn05/RESULT.md
Est.: 1 Isaac slot (GPU), 2 exports + 2 isaac_check + 2 level1, 30-120 min, ~3 cores. Writes only ~/rss/pool/f7csn05/; carries both exporter arms (film pipe 05fb206e vs 05fb206e + tape snap 33063551) in the pkg; reads live ~/rss/isaac, ~/rss/robosimstudio, ~/rss/isaac_doab/level1.py (md5s recorded, never refused).
## Setup
mkdir -p ~/rss/pool/f7csn05 && gsutil -q cp gs://rss-frozen1000-sync/jobpool/inputs/f7c/sjob.sh ~/rss/pool/f7csn05/sjob.sh && echo "fa4d5d2fe8dd31b9b8aa0fdadeba7e53  /home/test/rss/pool/f7csn05/sjob.sh" | md5sum -c
## Run
bash ~/rss/pool/f7csn05/sjob.sh f7csn05 egoinfinity__2e22c742133f4828a66e53838d0c9179 191019338748763cbced2466dcfee630
## Output
Uploaded by the script to gs://rss-frozen1000-sync/jobpool/out/f7c/f7csn05/: RESULT.md (first line '# f7csn05 DONE|FAILED'), out.tgz.
