# Job sm1 (owner: v3e, laptop)
Runner: bash
Result: self
Needs: gpu
Timeout: 240
Purpose: grader v3 LIVE re-grade of eval-package scenes (no isaac/+twin bundle; flat scene.usda + doab/ files) with v3 tasks: negative control, goal-settle, L1 x1 on the settled goal. Live toolkit of the host (md5s recorded in RESULT.md). Dry/offline sim only.
Est.: 1 job, 2 scenes x 3 Isaac runs, ~30-60 min.
## Setup
mkdir -p ~/rss/pool/v3e_sm1 && cd ~/rss/pool/v3e_sm1 && gsutil -q cp gs://rss-frozen1000-sync/jobpool/inputs/v3e/tk/v3e_tk.tgz . && echo "5b89f9be0b4d6da32e487785e605c802  v3e_tk.tgz" | md5sum -c - && tar xzf v3e_tk.tgz
## Run
bash ~/rss/pool/v3e_sm1/run_eval.sh sm1 eval_1__0620b475aaf7430fa3159cd207313e77 eval_1__08de7af01bc34bdaa46cb6bc0b5fe7b4
## Output
gs://rss-frozen1000-sync/jobpool/out/v3e/sm1/ RESULT.md (first line '# sm1 DONE|FAILED'), summary.jsonl, out.tgz. Paths: only ~/rss/pool/v3e_sm1/.
