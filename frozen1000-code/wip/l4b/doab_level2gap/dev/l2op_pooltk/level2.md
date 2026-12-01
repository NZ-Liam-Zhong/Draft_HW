# Level 2 pool job template (owner l2op @ l4b)
One job = one scene (all its queued groups from level2gap/queue.tsv) or one scene-group. Re-runnable from scratch
(Spot preemption): the job script wipes ~/rss/pool/<jobid>/work/ and starts again; outputs are only final on RESULT.md.

## Pieces (gs://rss-frozen1000-sync/jobpool/inputs/l2op/toolkit/)
- l2tk_<md5>.tgz : pinned LIVE Level 2 toolkit, built from fleet code by build_tk.sh (isaac_doab/level2, level2gap incl. _pylib,
  isaac_doab/*.py evaluator, ~/rss/{op_start,l2op_common,group_ops,rescore_loose}.py, gap_src/graph-as-policy without .git).
  MANIFEST_<md5>.txt = md5 of every file; LATEST = current tarball name + md5 (rebuilt after every L2/L1 toolkit deploy).
- l2job.sh  : the job. Checks the VM runtime (Isaac, robosimstudio venv, rss_real2sim_pipeline), fetches + md5-verifies the
  toolkit (in ~/rss/pool/<jobid>/work/tk/, per job), builds a private HOME (symlinks to the real one, toolkit files hard-linked, md5
  re-checked) so the run uses exactly the toolkit and never touches the VM's live code, fetches level2gap/graphs/<sid>/,
  runs run_gap.py <sid> <k> --graph ... --repeats 2 --record per group (LEVEL2GAP_ROOT/LIVE inside the job dir; Isaac slots
  via the normal /tmp/isaac_slot_* flock), uploads outputs, optionally publishes like the fleet worker.
- l2_queue.sh : SIDs -> queue files.  l2_queue.sh [-p 7] [-t md5] [--no-publish] SID[:K] ...  (or '-' for stdin lines)
- build_tk.sh : rebuild the toolkit tarball from the live fleet code of the VM it runs on (--upload).
Per-scene inputs are NOT copied: run_gap.py fetches twin + bundle from to_gcp/doability/<sid>, L1 goal from
from_gcp/doability_level1/<sid>, film re-exports from film_reexport/out (as on the fleet). The graph must be authored
(level2gap/graphs/<sid>/workflow.json); unauthored scenes fail fast with RESULT.md 'FAILED: no authored graph'.

## Job file (written by l2_queue.sh) - queue/<prio>_l2op_l2_<sid>_<gK|all>_<md5[:6]>.md
Header lines (bash Spot runners): Runner: bash / Result: self / Timeout: 30+120*groups minutes (l2_queue.sh writes them).
Setup: gsutil cp gs://rss-frozen1000-sync/jobpool/inputs/l2op/toolkit/l2job.sh ~/rss/pool/<jobid>/l2job.sh
Run:   bash ~/rss/pool/<jobid>/l2job.sh <jobid> <sid> <K|all> <toolkit_md5> <publish 1|0>
Output (uploaded by the script): jobpool/out/l2op/<jobid>/ RESULT.md (first line '# <jobid> DONE' or 'FAILED'),
  <sid>__g<K>.result.json, <sid>__g<K>.mp4, logs.tgz, job.log.
Publish=1: level2gap/done/<sid>__g<K> + from_gcp/doability_level2gap/<sid>__g<K>/ + from_gcp/videos/ (same as batch_gap run),
  never replacing a strict done/ result with a non-strict one. The tally (tally_l2g.py) then counts it like a fleet run.

## Runner notes
Isaac slots per job: 1 (groups sequential). Respect POOL.md load rules. Disk: ~2-6 GB per job while running (live twin copy);
the script deletes the private HOME and twin copy at the end (L2JOB_KEEP=1 keeps them).
