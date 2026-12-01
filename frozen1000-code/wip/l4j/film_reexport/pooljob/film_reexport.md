# Film re-export pool job template (owner film @ rss-fix-l4j)
One job = ONE scene, mode crease|volbind (more modes later: screw, film-fix). Re-runnable from scratch (Spot preemption):
filmjob.sh wipes ~/rss/pool/<jobid>/ and restarts (it writes ONLY there: work/, tk/, job.log, RESULT.md; live runtime is read-only); a re-run of the same job re-uses its own claim and first restores the
previous ACCEPTED bundle from film_reexport/out_prev/<sid>/ if a preempted run left out/<sid> without it. Final only when RESULT.md is uploaded.
## Pieces (gs://rss-frozen1000-sync/jobpool/inputs/film/toolkit/)
- filmtk_<md5>.tgz: pinned film pipe (film_reexport/pipe, patched usd_export) + runners (film_reexport/tools: fr_scene/fr_one/crease_one/
  volbind_one, hooks, bag/latch tests). MANIFEST_<md5>.txt: expected shared usd_export/isaac_check md5 + md5 per file. LATEST = current.
  Rebuilt (build_tk.sh --upload) after every usd_export deploy/rebase; old queued jobs then FAIL fast on the md5 check (re-post them).
- filmjob.sh <jobid> <sid> <mode> <tk_md5>: checks the runtime (Isaac, robosimstudio venv, isaac_doab/level1.py), md5-verifies the toolkit
  (cache ~/rss/pool/filmtk/<md5>/), refuses to run if the VM's shared usd_export != MANIFEST shared_usd_export, unpacks into the job dir
  (paths rewritten to it), fetches the LIVE paired-goal hold list film_reexport/tools_dist/wait_<mode>.txt (held -> SKIPPED, never replaces
  a paired bundle), takes the per-scene claim film_reexport/claims_<mode>/<sid> (create-only, shared with the l4j fleets; foreign claim <4 h
  -> SKIPPED), runs tools/<mode>_one.sh (keeps out_prev, restores the previous ACCEPTED on FAIL, writes out/<sid>/CREASE|VOLBIND).
  Infra failure (no new marker) -> claim released, RESULT FAILED (re-post the job).
- film_queue.sh [-p 5] [-t md5] <mode> SID...|- : writes queue/<p>_film_<mode>_<sid tail>_<md5[:6]>.md, skipping done/claimed/queued sids.
- build_tk.sh [--upload]: build from ~/rss/film_reexport on l4j.
## Job file (bash-runnable since 21:5xZ; 'Runner: bash', 'Result: self')
Setup: mkdir -p ~/rss/pool/<jobid>
       gsutil cp gs://rss-frozen1000-sync/jobpool/inputs/film/toolkit/filmjob_<fjmd5>.sh ~/rss/pool/<jobid>/filmjob.sh
       cd ~/rss/pool/<jobid> && echo "<fjmd5>  filmjob.sh" | md5sum -c -
Run:   bash ~/rss/pool/<jobid>/filmjob.sh <jobid> <sid> <mode> <tk_md5>      (foreground, always exit 0, writes RESULT.md itself)
Output: jobpool/out/film/<jobid>/ RESULT.md (first line '# <jobid> DONE|FAILED|SKIPPED'), job.log, logs.tgz, line.json.
Bundles + marker go to film_reexport/out/<sid>/ exactly as on the fleet (release agent reads them there).
## Runner notes
1 Isaac slot per job, needs >= 6 GB free GPU, ~2 cores, ~3 GB disk (deleted at the end; FILMJOB_KEEP=1 keeps it). 30-90 min.
SKIPPED is a normal success (scene claimed elsewhere / held / already done).
