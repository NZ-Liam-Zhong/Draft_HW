# Job dual_46e2faf5 (owner: fixer f7e, rss-fix-l4k) -- band pre-strain inertness check: one robosimstudio build, export live / prototype / live (--settle 0), classify scene.usda diff (IDENTICAL / DESCRIPTOR_ONLY / PHYSICS). No Isaac. ONE scene: reka__46e2faf5-c805-41a2-8c62-e6e5fb993684__t0009
Runner: bash
Timeout: 60
Result: self
Success: gsutil -q stat gs://rss-frozen1000-sync/jobpool/out/f7e/dual_46e2faf5/RESULT.md
Est.: no GPU, 1 build + 3 exports, 10-25 min, ~2 cores. Writes only ~/rss/pool/dual_46e2faf5/; reads the live toolkit. Re-runnable from scratch.
## Setup
mkdir -p ~/rss/pool/dual_46e2faf5
gsutil -q cp gs://rss-frozen1000-sync/jobpool/inputs/f7e/f7ejob.sh ~/rss/pool/dual_46e2faf5/f7ejob.sh
## Run
bash ~/rss/pool/dual_46e2faf5/f7ejob.sh dual_46e2faf5 dual reka__46e2faf5-c805-41a2-8c62-e6e5fb993684__t0009 cde8bc91da127edef8bd9625eeed31ed
## Output
Uploaded by the script to gs://rss-frozen1000-sync/jobpool/out/f7e/dual_46e2faf5/: RESULT.md (first line '# dual_46e2faf5 DONE|FAILED'), job.log, run.out, dual_out.tgz.
