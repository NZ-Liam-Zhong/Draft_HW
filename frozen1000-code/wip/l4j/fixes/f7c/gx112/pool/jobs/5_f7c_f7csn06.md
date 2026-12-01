# Job f7csn06 (owner: fixer f7c, rss-fix-l4j) -- tape-snap exporter A/B on ONE scene with snaps on articulation links: egoinfinity__2f9dfa7f797c4b9693235500961307e6
Runner: bash
Timeout: 240
Result: self
Success: gsutil -q stat gs://rss-frozen1000-sync/jobpool/out/f7c/f7csn06/RESULT.md
Est.: 1 Isaac slot (GPU), 2 exports + 2 isaac_check + 2 level1, 30-120 min, ~3 cores. Writes only ~/rss/pool/f7csn06/; carries both exporter arms (film pipe 05fb206e vs 05fb206e + tape snap 33063551) in the pkg; reads live ~/rss/isaac, ~/rss/robosimstudio, ~/rss/isaac_doab/level1.py (md5s recorded, never refused).
## Setup
mkdir -p ~/rss/pool/f7csn06 && gsutil -q cp gs://rss-frozen1000-sync/jobpool/inputs/f7c/sjob.sh ~/rss/pool/f7csn06/sjob.sh && echo "fa4d5d2fe8dd31b9b8aa0fdadeba7e53  /home/test/rss/pool/f7csn06/sjob.sh" | md5sum -c
## Run
bash ~/rss/pool/f7csn06/sjob.sh f7csn06 egoinfinity__2f9dfa7f797c4b9693235500961307e6 191019338748763cbced2466dcfee630
## Output
Uploaded by the script to gs://rss-frozen1000-sync/jobpool/out/f7c/f7csn06/: RESULT.md (first line '# f7csn06 DONE|FAILED'), out.tgz.
