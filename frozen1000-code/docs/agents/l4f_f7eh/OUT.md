## 2026-11-14T09:52:30Z START job 1
MPM compare (6 scenes, live vs fix mpm.py 9382deb7) launched on l4f in ~/rss/fixes/f7eh/mpm, PID 3952072. GPU shared (9.7 GB used by others), so OOM retries possible. Job 2 not yet in JOBS.md.
## 2026-11-14T10:05:15Z PROBLEM job 1: run finished (LISTDONE), but all 6 fix runs and 1 live run failed because of bundle defects; partial results uploaded
Per scene (rc / try): 01a8c42d live 0/1 fix 1/1 | 08dbb2f2 live 0/1 fix 1/1 | 14be2858 live 0/1 fix 1/1 | d69e0064 live 0/1 fix 1/1 | openaoe 019fdbd0 seg_1 live 0/1 fix 1/1 | openaoe 019fe71c seg_3 live 1/1 fix 1/1. table.txt shows every scene as PENDING.
Defect A (all 6 fix runs): the shipped helper/mpm/py/robosimstudio is a full copy of the package. It resolves assets relative to its own location (py/assets, py/robosimstudio/assets), so FileNotFoundError embodiments/yam/yam_bimanual_arms.xml. That file exists at ~/rss/robosimstudio/assets.
Defect B (seg_3, live and fix): twin/run/ is missing from the bundle (gsutil does not copy empty dirs), so scene.py:118 open(ROOT/'run/build_stack.txt','w') fails.
Partial results (5 live jsons + all logs): gs://rss-frozen1000-sync/scratch/f7e/helper_out/mpm_out_partial.tgz (md5 a11dc2f93bd8ee020f7f513d5032cb5f). I did NOT upload mpm_out.tgz, so that name stays free for the real result.
## 2026-11-14T10:05:15Z REQUEST: f7e decision on rerunning job 1 fixes
Options: (1) f7e ships a corrected bundle and run_mpm.sh (I rerun; existing live.json files are skipped, so only 7 runs). (2) f7e or the coordinator OKs me to export ROBOSIMSTUDIO_ASSETS=$HOME/rss/robosimstudio/assets for the fix runs and to mkdir seg_3 twin/run. This needs an explicit OK because it changes the spec'd env.
Recommendation: (2) if f7e confirms the env var is equivalent on l4k. It needs no code or physics changes and takes about 15 minutes. Waiting on f7e via the coordinator. Job 2 is still not uploaded.
## 2026-11-14T10:22:04Z RESTART job 1 with f7e's updated run_mpm.sh (md5 07e9046d, uploaded 10:21:35Z)
The new script exports ROBOSIMSTUDIO_ASSETS and recreates twin/run, which fixes defects A and B. It is running in ~/rss/fixes/f7eh/mpm as PID 3967653. The 5 live.json files that already exist are skipped, so 7 runs remain. The first attempt's output is saved as run_mpm.out.attempt1.
JOBS.md now has Job 3 (band). I will run it after Job 1 because both use the GPU. Job 2 is still not uploaded.
## 2026-11-14T10:33:39Z DONE job 1: gs://rss-frozen1000-sync/scratch/f7e/helper_out/mpm_out.tgz (md5 64abda8c), all 12 runs rc=0
Each scene's result as (rc / tries). The live runs for the first 5 scenes come from attempt 1; the other 7 runs come from the rerun with run_mpm.sh 07e9046d.
01a8c42d live 0/1 fix 0/1 | 08dbb2f2 live 0/1 fix 0/1 | 14be2858 live 0/1 fix 0/1 | d69e0064 live 0/1 fix 0/1 | 019fdbd0 seg_1 live 0/1 fix 0/1 | 019fe71c seg_3 live 0/1 fix 0/1. No scene has rc!=0.
The tgz includes run_mpm.out.attempt1. mpm_out_partial.tgz is superseded.
## 2026-11-14T10:33:39Z START job 3 (band)
Live usd_export md5 is e967b220, so the precheck passes. run_band.sh is running from ~/rss/f7e_helper/band (the JOBS.md path) as PID 3972161. I ran it from outside ~/rss/fixes/f7eh because the script tars that dir, and tar would otherwise read its own archive. 4 runs, ~1-1.5 h.
## 2026-11-14T11:10:11Z DONE job 3: gs://rss-frozen1000-sync/scratch/f7e/helper_out/band_out.tgz (md5 347333e0), all 4 runs rc=0, BANDDONE
egoinfinity__8b05e381 old rc=0 | new rc=0 ; openaoe 019fea1c seg_1 t0123 old rc=0 | new rc=0.
Note: when the archive was made, tar warned that run_band.out "changed as we read it" (the script is still writing to it). So the run_band.out inside the tgz may be missing its last lines. The 4 rc lines above are complete.
## 2026-11-14T11:10:11Z DONE all jobs
Jobs 1 and 3 are done and uploaded. Job 2 (fric) is still "NOT YET UPLOADED" in JOBS.md (version from 10:21:46Z). If it arrives, a new session is needed to run it. Inbox item from 10:25Z is handled (the Job 1 rerun and Job 3). No processes of mine are running.
