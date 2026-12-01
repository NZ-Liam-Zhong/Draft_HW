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
