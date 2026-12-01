# Job l1dev3_b (owner: fixer f7d, rss-fix-l4k)
Purpose: GX011415 wheel-friction exporter comparison: level1 on 2 pre-exported bundle(s) (no export step).
Est.: 1 Isaac slot, 2 run(s) x 5-20 min. Load ~2-3 cores.
## Setup (writes only under ~/rss/pool/l1dev3_b/)
mkdir -p ~/rss/pool && cd ~/rss/pool && gsutil cp gs://rss-frozen1000-sync/jobpool/inputs/f7d/l1dev3_b/l1dev3_b.tgz . && md5sum l1dev3_b.tgz   # expect 25548379401f17d29e5e1c85af45b5df
tar xzf l1dev3_b.tgz && rm l1dev3_b.tgz && chmod +x l1dev3_b/run_l1.sh
## Expected live toolkit
~/rss/isaac_doab/level1.py md5 38e81019... (run_l1.sh checks and prints "STOP: ..." otherwise: put that line in RESULT.md, FAILED_ prefix; do not patch). ~/rss/isaac/bin/python present. Reads, never modifies, the live toolkit.
## Run
cd ~/rss/pool/l1dev3_b && nohup ./run_l1.sh > run.out 2>&1 &
Sequential. Done when run.out ends with L1DONE.
## Output -> gs://rss-frozen1000-sync/jobpool/out/f7d/l1dev3_b/
cd ~/rss/pool/l1dev3_b && tar czf out.tgz run.out out && gsutil cp out.tgz gs://rss-frozen1000-sync/jobpool/out/f7d/l1dev3_b/out.tgz
RESULT.md: run.out lines, runtime, host, input md5. Success marker: RESULT.md.
