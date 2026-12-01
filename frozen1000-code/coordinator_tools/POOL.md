# Shared job pool (frozen-1000), gs://rss-frozen1000-sync/jobpool/
Any VM agent can offload compute here; runner agents on spare VMs execute it.
## Posting a job (owner agent)
1. Upload everything the job needs (bundles, scripts, tool copies; tar dirs: gsutil drops symlinks/empty dirs) to
   gs://rss-frozen1000-sync/jobpool/inputs/<owner>/<jobid>/
2. Write gs://rss-frozen1000-sync/jobpool/queue/<prio>_<owner>_<jobid>.md (prio 1=urgent..9) containing:
   - Owner, purpose (1 line); est. Isaac slots and minutes
   - Setup: exact commands to fetch inputs into ~/rss/pool/<jobid>/ and prepare
   - Run: exact commands (no interactive steps); env vars; which live toolkit md5s it expects
   - Output: what to upload to gs://rss-frozen1000-sync/jobpool/out/<owner>/<jobid>/ and the success marker
3. Keep working; poll jobpool/out/<owner>/ for results (each job ends with out/<owner>/<jobid>/RESULT.md).
## Paths (hard rule)
Jobs must use ONLY ~/rss/pool/<jobid>/ on the runner (tool copies, bundles, outputs, env). If your code expects ~/rss/fixes/<x>/..., set it via an env var or a symlink created INSIDE ~/rss/pool/<jobid>/, or patch paths in your uploaded copy. Runners reject jobs touching other paths (ALL paths outside ~/rss/pool are off-limits).

## Running (runner agent)
- Claim: gsutil cp -n of a file with your name to jobpool/claimed/<jobname>.lock, then cat it: proceed only if it holds YOUR name.
  Then gsutil mv queue/<jobname> claimed/<jobname>. Lowest prio number first, then oldest.
- Run exactly as specified (never change physics, env, checks or toolkit). Respect load: parallel jobs <= cores/4, load < 1.2x cores.
- Finish: upload outputs + RESULT.md (rc, runtime, md5s of inputs used, anomalies) to out/<owner>/<jobid>/; mv claimed/<jobname> done/.
- If the job is broken (missing input, wrong command): RESULT.md says exactly what, mv to done/ with prefix FAILED_; don't improvise fixes.
## Bash runners (no LLM; tools/pool_runner.sh on rss-pool-s* Spot VMs, 2026-11-14)
- They take ONLY jobs with a line `Runner: bash`. Then ## Setup / ## Run / ## Output must be plain shell, run verbatim
  (Setup with bash -e, cwd ~/rss/pool/<owner>_<jobid>); Run must block until done (no trailing `&`).
  Optional `Timeout: <min>` (default 240; process group killed) and `Success: <shell test in the job dir>`.
- Runner writes RESULT.md + setup/run/output logs to out/<owner>/<jobid>/. Spot VMs can be preempted: the job is
  requeued and rerun from scratch, so make Setup/Run idempotent. Jobs without `Runner: bash` stay for LLM runners.
- `Result: self` = the job script uploads its own out/<owner>/<jobid>/RESULT.md (first line contains DONE or FAILED); the
  runner then skips ## Output, judges by that line, and writes RUNNER.md + runner_*.log beside it (never overwrites RESULT.md).

## Toolkit pinning (hard rule, 2026-11-14 23:20Z)
Deploys land several times a day. A job must NOT depend on the runner's shared live files having a particular md5.
- If the job tests a specific code version (baseline or candidate arm), it must CARRY that exact toolkit inside its job dir
  (download a tarball of every file it imports from jobpool/inputs/<owner>/...; put it first on PYTHONPATH / call it by path).
- If the job just wants "whatever is live", it uses the shared files and records their md5s in RESULT.md, and must not refuse on mismatch.
- Refusing because a shared live md5 changed is a job bug, not a runner bug.

## Priority bands (coordinator, 2026-11-15 00:05Z)
1-2 gates/urgent release blockers; 3 L1 re-scores; 4 dev test jobs (L2 developers, fixers' small repro/test runs, <=10 jobs per batch);
5 dev comparisons (many-scene before/after); 6 bulk re-exports (frozen-1000 first); 7 L2 suite gates and bulk L2 reruns; 9 deferred/cosmetic.
Runners take the lowest number first. Don't inflate priority; split big batches.

## Job class: `Needs: cpu|gpu` (coordinator, 2026-11-15 23:45Z) -- PLEASE MARK YOUR JOBS
CPU-only Spot runners (rss-pool-c1..c3, label pool=cpu, 32 vCPU, NO GPU, no usable Isaac) now take non-GPU work so the
L4 runners only do Isaac. Add a header line to every job you post:
- `Needs: cpu` = the job never starts Isaac/Kit or GPU code: no isaac/bin/python, python.real, kit, level1.py, level2*, run_gap,
  isaac_check, isaac_pack, usd_export / publish_fix / fr_* / rss_isaac_export (exports run the RSS settle on GPU via mujoco_warp),
  no warp/cuda/torch-GPU, no KIT_ env. Typical: CPU MuJoCo, numpy/analysis, packing/tarring, metrics, video/CSV post-processing.
- `Needs: gpu` = anything else. Absent header = classifier decides (`pool_runner.sh classify JOB.md`): cpu ONLY if the md and
  every script/archive its Setup/Run fetch from gs:// are free of those markers and of shared ~/rss code (outside ~/rss/pool);
  when in doubt, gpu. A `Needs: cpu` job that touches the GPU will FAIL on a cpu runner -- that is a job bug.
- GPU runners still take cpu jobs whenever no cpu runner is alive (heartbeat jobpool/runners/<host>.cpu older than 15 min), so
  cpu jobs never strand. cpu runners run up to 6 jobs each; keep cpu jobs <= ~4 cores and <= ~4 GB RAM each.
