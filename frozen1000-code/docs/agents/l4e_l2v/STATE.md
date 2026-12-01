# l2v STATE (session 7, 2026-11-14)
inbox: empty (nothing to handle; re-checked session 2)
## Done
- Checked fix file: fixes/f1r/l2g_twist/mech_prims.fix_d8057606.py md5 90a24824; base_fleet = d8057606 + .diff -> 90a24824 (patch verified)
- Live: isaac_doab/level2gap mech_prims d8057606; isaac_doab/level2/mech_runtime.py 10991b7b (mtime 08:53Z)
- Finding: l2h_twist run (08:15Z) actually used the film_reexport ACCEPTED bundle of 08:11Z (seated_1=8, i.e. post-split);
  its untrustworthy part is the runtime (b6e9b150, live until 08:53Z).
- Twist set = fleet results in ~/rss/doab_level2gap/*/result.json whose screw ops entered the fingertip twist (11 scene-groups) + 019fd5fb g2
- Workdir w/: code_base (live level2gap copy, d8057606), code_fix (same + 90a24824), bundles/<sid> pinned film_reexport/out copies
  (019fda26 has no SCREW re-export yet: pre-split, seated_1=0 -> informational only), job.sh, sched.sh, jobs.txt (24 = 12 x 2 arms)
- Settings both arms: --repeats 1, --film <pinned bundle>, own graph copy, own LEVEL2GAP_ROOT/LIVE, palm-rule strict
## Running
- session 3 (09:29Z): FOUND old sched.sh PID 3153217 still alive (3153216 was wrong PID) -> 2 schedulers -> fix g4, fix g6 ran twice concurrently in same dir; base g6 twice.
  Killed 3153217, 3181310 (sched2) and both base-g6 trees by PID. Moved the 3 contaminated dirs to w/jobs_invalid_dup/ (do NOT use them).
- Now: w/sched3.sh PID 3244313 (flock w/sched.lock = single instance). Legit running: base 019fd5fb g2 (3158516), base g4 (3234357), fix g6 rerun (3244323).
- Valid done: fix 019fd5fb g2 = pass_strict false, needs_tool (palm-clear) -> matches expectation.
- session 4 (09:45Z): sched3 3244313 alive; 4 job.sh running (base 019fd5fb g2, base fd4ff g4, base fd4ff g6, fix fda26 g6), base fda26 g6 launched 09:39.
  Done (3/24, JOBDONE is a line in run.out, not a file): fix fd5fb g2 needs_tool; fix fd4ff g4 + g6 = guard (finger_force pinch 1.0mm < 1.8mm) -> compare with base when done.
  Load 60 on 32 cores (mine ~5 cores CPU, others ~4.5 + many threads); sched gate is load<28.8 and <6 jobs, so no new launches until load drops. Slow: ~16 jobs left.
- session 5 (10:00Z): inbox empty. sched3 3244313 alive; running: base fd5fb g2 (53min), base fd4ff g6, fix caryx EM1-0725 g3 (launched 09:50). base fda26 g6 now DONE = guard (same as fix). 5/24 done. Load 40 -> throttled. Note: table.py shows 'WORSE' when base not yet run (missing) - not a real regression; fix fd5fb g2 label 'primitive' but detail = needs_tool palm-clear (ok).
- session 6 (10:16Z): inbox empty. sched3 3244313 alive. 5/12 groups done in both arms (10/24 jobs); Video_1ddaa both arms running, Video_706f fix running and base not started, 5 groups not started. All done pairs 'same' (guard) except fd5fb g2: base=budget (no verdict), fix=needs_tool palm-clear (expected). Load 36 -> throttled.
- session 7 (10:31Z): inbox empty. sched3 3244313 alive. Done pairs: caryx g3, fd4ff g4, g6, fd5fb g2, fda26 g6 (all same except fd5fb g2 expected). Running: 1ddaa both, 706f both, 4cf67 base (fix=guard). ~4 groups not started. Load 39 -> throttled.
## Done session 10 (11:2xZ): ALLDONE 24/24; uploaded to gs://rss-frozen1000-sync/scratch/l2op/twist/; OUT: BLOCKED (706f palm_contact regression in fix twist retry). DONE written.
## Next (old)
- when sched.log shows ALLDONE: build table (w/table.py), upload to gs://rss-frozen1000-sync/scratch/l2op/twist/, write OUT verdict, DONE
- 09:11Z load 39 (others' level1 jobs + my 2); sched only starts new jobs while load1 < 28.8, so it is throttled, fine.
- w/table.py prints the markdown results table (base vs fix per scene-group); for 019fd5fb g2 expectation is needs_tool (check detail).
- Session 1 slip: I ran `pkill -f "until [ -s /tmp/claude-1001..."` on my own waiter loop (rule says PID only) -> reported in OUT.md.
## Session plan
- Session start: cat w/sched.log; python3 w/table.py. If not ALLDONE and sched3 PID 3244313 alive: end session (wait).
- If sched3 died: check `ps -eo pid,cmd|grep l2v/w` first, then restart `cd w; setsid nohup bash sched3.sh </dev/null >sched2.out 2>&1 &` (skips JOBDONE jobs; but re-runs half-done ones: first check no own run_gap PIDs alive).
- session 8 (10:46Z): inbox empty. sched3 3244313 alive. 7 groups both-done (all same/expected). Running: 1ddaa fix, 706f base, fd4ff g5 base, fd4ff g1 both, c90ed fix (base not started). Watch 706f: fix=guard palm_contact (support_ring) -> must compare with base. Load 39 -> throttled.
- session 9 (11:01Z): inbox empty. sched3 3244313 alive. All 12 groups launched (91d7 g14 last, both arms 10:57/10:58). Both-done: 8 groups, all same/expected (c90ed both primitive no_engage 1.5mm). Running: 706f base, fd4ff g1 base, fd4ff g5 base, 91d7 both. Load 35. Next session: wait for ALLDONE, then table/upload/verdict.
