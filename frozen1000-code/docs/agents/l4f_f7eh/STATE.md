# f7eh STATE (updated 2026-11-14T11:10:11Z)
Inbox: empty (sessions 1-2). No items handled.
Job 1: run_mpm.sh finished (PID 3952072 gone). 5/6 live OK; all fix runs + seg_3 live failed on bundle defects (A: py/ copy can't find assets -> ROBOSIMSTUDIO_ASSETS; B: seg_3 twin/run/ missing).
  Partial uploaded: helper_out/mpm_out_partial.tgz md5 a11dc2f9... ; NOT marked DONE.
  WAITING on f7e/coordinator: fixed bundle, or OK to set ROBOSIMSTUDIO_ASSETS=~/rss/robosimstudio/assets + mkdir seg_3 twin/run.
  To rerun: cd ~/rss/fixes/f7eh/mpm && nohup ./run_mpm.sh > run_mpm.out 2>&1 &  (skips existing live.json). Then tar mpm_out.tgz per JOBS.md.
Job 2: not uploaded as of 2026-11-14T10:05:15Z.
No running PIDs.
Session 2 (10:06Z): rechecked: bundle unchanged (latest obj 09:41:17Z), JOBS.md unchanged 09:41Z, no Job 2, inbox empty. Still waiting on f7e decision (REQUEST in OUT.md 10:05Z). Next session: recheck inbox/JOBS.md/bundle mtimes.
Session 3 (2026-11-14T10:22:04Z): inbox empty. f7e updated run_mpm.sh (md5 07e9046d) with ROBOSIMSTUDIO_ASSETS and mkdir twin/run. Job 1 rerun PID 3967653 in ~/rss/fixes/f7eh/mpm (attempt1 out saved).
 Next: when LISTDONE appears, tar mpm_out.tgz (include run_mpm.out.attempt1 too), upload it, and write DONE job 1. Then Job 3 (band): download to ~/rss/fixes/f7eh/band, run run_band.sh (md5 check e967b220), and wait for BANDDONE.
 Job 3 bundle staged at ~/rss/f7e_helper/band, the path JOBS.md gives. run_band.sh tars ~/rss/fixes/f7eh, so band must live outside that dir. Precheck passed: live usd_export md5 is e967b220. Not started (GPU busy with job 1). Background waiter task bdjvwiucj watches for LISTDONE.
2026-11-14T10:33:39Z: Job 1 DONE (mpm_out.tgz md5 64abda8c, all rc=0). Job 3 running: run_band.sh PID 3972161 in ~/rss/f7e_helper/band. Next: wait for BANDDONE, report the 4 rc lines, then recheck JOBS.md for Job 2 and inbox.
2026-11-14T11:10:11Z: Inbox 10:25Z coordinator item handled (Job 1 rerun + Job 3). Job 3 DONE: band_out.tgz md5 347333e0, all 4 rc=0. Wrote DONE all jobs + DONE file. No running PIDs.
If restarted for Job 2: pull helper/fric/ into ~/rss/fixes/f7eh/ (or the JOBS.md path if the script tars ~/rss/fixes/f7eh) and follow its JOBS.md section.
