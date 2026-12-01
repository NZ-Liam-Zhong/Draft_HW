# Frozen-1000 coordinator handover (written 2026-11-14 ~08:45Z by the outgoing coordinator)

You are the new COORDINATOR for the frozen-1000 benchmark work. The previous coordinator session got too long, and its
per-turn cost was burning the user's Claude Code plan. **Keep this session small and cheap:**
- Delegate heavy work to VM agents (on the API keys), not to local subagents.
- Don't re-arm routine monitors. One quiet watch exits only when something needs you.
- Read agent reports with short `tail` calls. Never cat big logs or transcripts.
- Reply to the user briefly.
- If this session itself gets long, write a new HANDOVER and ask the user to switch again.

Memory notes (auto-loaded) hold the user's standing rules; read MEMORY.md, especially doability-overnight-20261112.md.

## Goal
- **Level 1:** all 1000 frozen scenes (~/Desktop/counted.json) are VALID at Level 1: the goal state is valid in Isaac.
- **Usable:** all 1000 are released in the NAS folder /mnt/nas/Finished_Scenes/Usable_Scenes_1278.
- **Level 2:** a contact-only floating gripper shows each operation.
- **Gallery:** done earlier.

## Numbers at handover (08:28Z)
- **Level 1:** 877 VALID, 122 NOT_VALID, 1 NOT_RUN (~/Desktop/frozen1000_L1_STATUS.csv).
- **Re-scores:** 247 done since ~19:00Z, 63 flipped to VALID.
- **Usable:** 993/1000. The 7 outside:
  - GX011116 and raw_7543: crease deploy, then L1.
  - 0ebed0ea: hull-measure fix (Release Q) plus film fix.
  - 898c69ae: static-friction stick, user-approved option (b), built by f7e.
  - GX011574: MPM proxy-rewind fix from f7e.
  - 019fea70: Level 2 grip.
  - ea83fcee: after release, by user decision.
- **Level 2:** ~904 done; 112 strict real + ~22–26 screw-provisional. Those re-run when runtime 10991b7b deploys and the screw scenes are re-exported.

## User rules (non-negotiable; also in memory)
- **Modelling:** mechanisms and materials must be MODELLED. No proxies, rigid stand-ins, or dropped or relaxed checks. Minor goal/region tweaks that keep intent are OK.
- **Deploys:** tested bug fixes deploy without asking. Library and exporter changes need a comparison on affected scenes, plus a one-paragraph plain summary for the user. New mechanisms or task changes go to the user.
- **Precedents:**
  - held, history and event clauses go to Level 2 (moved unchanged into level2_checks_*);
  - seals that won't close go to L2;
  - film folds go to L2;
  - bag rest as-built counts as flat;
  - capacity: check the source; if it fits in reality, it's a geometry fix;
  - round-trip tasks are released labelled.
- **Process:**
  - never pkill or kill broadly (kill by PID, own paths only);
  - never read or print credentials;
  - no git commits unless asked;
  - don't switch gcloud accounts;
  - NAS and production changes only via the release route;
  - stop idle GPU VMs (ask before creating);
  - keep heavy compute off the laptop;
  - **don't launder denied permissions** (if an agent reports a denial, tell the user).
- **API agents:** the user approved VM agents on the API keys with NO spending cap ("use the APIs as needed; speed up").

## How things run now
### Things that run by themselves (no Claude needed)
- **L1 re-score service:** laptop `python3 orch.py` in /tmp/claude-1001/-/c7cbb294-f4ea-48b2-8784-be09b3873a5b/scratchpad/l1rs/ (STATE.md there).
  - Request a targeted re-score: append `sid<TAB>reason` to inject.tsv. The sid is the scene_id column of /mnt/nas/Finished_Scenes/Usable_Scenes_1278/FROZEN1000_PATHS.csv.
  - Release rows are picked up automatically.
- **Release loop:** loop5 is RUNNING until 20:00Z. The backup move is DONE (805 folders to Usable_Backups_1278; rollback.py updated; each cycle now moves new backups out).
  - Then the release agent does the BACKUP MOVE: rename all .pre_*/.bak_*/.new_tmp folders out of Usable into /mnt/nas/Finished_Scenes/Usable_Backups_1278, log BACKUP_MOVE rows, update rollback.py.
  - Then it restarts the loop until 20:00Z (user approved both).
  - Full procedure: state/STATE_release.md.
- **Film fleet workers** on several VMs (bulk screw/clamp re-export, 45/187 at 08:40Z; ETA 16–18Z).

### VM agents (headless Claude on the API keys, no cap)
- **Tools** (scratchpad/vmagent/; copies in ~/rss_coordinator/tools/):
  - `agentctl.sh start|send|out|stat|stop`;
  - `quiet_watch.sh`;
  - registry agents.tsv.
- **Each agent's files:** VM ~/rss/agents/NAME/: PROMPT.md, STATE.md, inbox.md (you append), OUT.md (they report), DONE, STOP.
- **Requests:** agents can't ssh to other VMs or deploy. They write `## <UTC> REQUEST: ...` in OUT.md, and you relay to the deploy owner.

| name | VM | key | role |
|---|---|---|---|
| f7e | l4k | k1 | MPM proxy-rewind fix for GX011574 (comparison then deploy request); 898c69ae static-friction stick (user-approved (b)); band pre-strain |
| f7d | l4k | k1 | volume bind-pose fix: exporter half c0e190c0 to the deploy owner (merge with f7e's _volume_deformable edit); level1 half = Release R (evaluator); rescaled-13 re-export list; then DONE |
| l2op | l4b | k2 | Level 2 operator: 019fea70 g1, screw twist fix 90a24824, screwdriver/allen key on 1ddaa, articulated fix, moved groups, volume_bind_pose in level2.py |
| film | l4j | k2 | film re-export pipeline + bulk screw/clamp batch; open items in its STATE §7 |

- **Start one:** write PROMPT.md on the VM (brief plus "read STATE first"), then `agentctl.sh start VM NAME KEYNO`.
- **Talk to one:** `agentctl.sh send VM NAME "msg"`.
- **Read reports:** `agentctl.sh out VM NAME 30`.
- **Gotcha:** the agentctl start ssh can hang; it's wrapped in timeout 30, and the agent keeps running.

### Laptop-only roles (they need the NAS or run shared_deploy, which must run FROM THE LAPTOP)
The old session's local subagents end when it closes. **Respawn these three as your own local subagents** from their state files (keep them lean):
1. **Release agent:** state/STATE_release.md.
   - Owns NAS releases, the loop, the backup move and the gates.
   - Also: nas_upload.sh (film agent's NAS→bucket copy of 114 non-film screw twins, 69 done) runs on the laptop; let it finish (log scratchpad/film_reexport/nas_upload.log).
   - A laptop "Desktop collector loop" (PID 2541856) from the film agent can be stopped once the film VM agent moves it.
2. **Deploy owner (fixer 1zb):** state/STATE_1zb.md.
   - Deploys via scratchpad/deploy/shared_deploy.py (laptop only).
   - Queue: crease exporter e967b220 (after Q), runtime 10991b7b (in Q), tape→stick, _soft_join collision filter (84d6a129), volbind exporter c0e190c0, MPM rewind and band (f7e), film mapping (f7c), screw recess/bit colliders.
   - RULE: every exporter deploy names who re-exports the affected scenes (the film agent's pipeline does it).
3. **Evaluator:** state/STATE_evaluator.md.
   - Release Q gate on l4i: result ~09:05Z.
   - Deploy order on pass: L2 mech_prims, runtime + exporter, then doab_eval and level1, then injects (0ebed0ea, 61ffc4dc, crease scenes).
   - Release R = volbind level1 38e81019, after Q.
   - Gates on l4i: `touch ~/rss/doab_level2gap/HOLD` there first (Level 2 runs on l4i with cap 2, user-approved).

### Moving next to a VM agent
- **Fixer 7c** (film-material mapping fix: real SuperDex E/nu/h, 64 solver iterations for shells, bending calibrated; rest shape opt-in).
- State: state/STATE_7c.md.
- Start it on l4g as `f7c` with key k1 or k2.
- About 14 parked scenes wait on this fix: bec580c8, 39fc7ea2, b9f27076, 6dd5c6df, 45867f5c, 00be8c5b, 6899141a, 0ebed0ea, 77a9ce61, d678405, 61ffc4dc, cb12f671, b0d62d1d, GX011507_26a25, 91ab9c25, raw_88898040, 019ff5d7.

## Monitoring
- **One background watch:** `bash scratchpad/vmagent/quiet_watch.sh` with run_in_background.
  - It is silent while healthy and EXITS with a reason on: a re-score stall or problem, the release loop down, an agent REQUEST/DECISION/DONE/LOOP STOPPED, or a VM overloaded, unreachable or full.
  - Handle the reason, then relaunch it.
  - No other monitors.
- **VMs:**
  - l4, l4b (zone a, 16 cores); l4d–l4k (zone c, 32 cores).
  - l4m is STOPPED. Start it with gcloud from the laptop; its external IP changes, so update ~/.ssh/config HostName, then redeploy drift (OWNERS.md lists it).
  - ssh: `ssh -o BatchMode=yes rss-fix-<vm>.asia-southeast1-<a|c>.domino-514406`.

## Open decisions and notes for the user
- **Pending user items:** none.
- **Recent coordinator calls the user may overrule:**
  - GX011128 pads at 9 mm;
  - EM1-0114 g9 length-pinch accepted;
  - round-trips released labelled;
  - screw passes treated as provisional;
  - screwdriver library extension (recess/bit colliders);
  - release loop extended to 20:00Z.
- **After-release list (user):** ea83fcee (soft-to-soft snap), 45889e3c drill, GX011587 punch press (L1 goal released + valid, kept by user 11-15; L2 press mechanism still deferred), GX011139, 8e0ce819 pivot screw, GX011151 (coil flaps).
- **Lesson:** deploying an exporter fix does nothing until affected scenes are RE-EXPORTED and RELEASED. Always assign that.

## Update 08:55Z (after handover was written)
- **Release Q PASSED and the crease is DEPLOYED.**
  - usd_export e967b220, crease.py 9ee9c714, crease_runtime.py 4309f358, level1 a7e271c4, level2 bb1f303d.
  - l4m is not updated, because it is stopped.
- **Owners needed now:**
  - Re-export plus L1 for GX011116 and raw_7543 (2 of the 7 outside Usable). GX011116 needs settle-0 and the erect-box goal, per scratchpad/fx6/STATE_6b.md (gen1116.py).
  - The 14 creasing scenes need re-export by the film pipe (the crease comparison list is in fixer 7b's evidence fx7b/evidence/crease_comparison.json).
  - Fixer 6b was local and has stopped. Start a VM agent (for example on l4h) from scratchpad/fx6/STATE_6b.md for GX011116 and raw_7543.
- **Crease user summary** (already given to the user): folds bent past the yield angle now hold; 71 scenes checked, none worse.

## Update 2026-11-14 ~09:15Z (coordinator 2)
- New VM agents: f7c@l4g k1 (film mapping), tri1@l4h k2 + tri2@l4 k1 (L1 triage of the 116 non-VALID, lists in gs://rss-frozen1000-sync/scratch/triage/),
  l2v@l4e k2 (re-test mech_prims 90a24824; it was deployed ungated by mistake and REVERTED to d8057606).
- Pending: f7e will REQUEST HELPER on l4f (job bundle in gs .../scratch/f7e/helper/) -> start helper agent on l4f.
  film agent pre-exports the 17 film-parked scenes with f7c's candidate (staging only).
- Live now: usd_export e967b220 (crease), mech_runtime 10991b7b. 898c69ae: user approved option 1 (support friction), sequenced after GX011574 + band.
- Old scratchpad lean copy: ~/rss_coordinator/old_scratchpad_c7cbb294/ (services still run from the original /tmp path).
- 2026-11-14 ~19:10Z: release loop window extended by the user to 2026-11-15T06:00Z. quiet_watch.sh is now STREAMING (run it via the Monitor tool,
  30-min expiry, re-arm each time; repeats deduped per hour; also flags WAITING/idle). Agents told never to idle while waiting.
  f7c option B (real rest shape for film shells) approved by coordinator. l2op/f7e restarted (old 12-session cap; current vm_agent.py has none).
- 2026-11-14 ~19:40Z: user approved 898c69ae option (A) calibration, half-day box, must not slow other work; 898c69ae stays outside Usable (packet-on-packet parked).
- ~19:35Z: JOB POOL live: gs://rss-frozen1000-sync/jobpool/POOL.md; runners pool1@l4f k1, pool2@l4e k2, pool3@l4d k1 (f7eh stopped). All agents
  told to self-stage fixes into fixes_staged (release format) and use the pool. Evaluator runs up to 2 gates in parallel on l4i.
  User decisions: R150 option (a) plug mechanisms (tri2). Coordinator: band filter fix (a) for f7e; f7c seals from measured peel data.
  0ebed0ea gallery render + Overleaf push delegated to a local helper (report pending).
- ~20:10Z: NEW side experiment (user-approved): model comparison (Opus 5.5 + Gemini Argon, harness vs zero-shot, 5 simreal scenes)
  on l4m (started, labelled experiment=model-compare, IP 34.177.96.56). Brief: state/STATE_modelcompare.md. Not started yet:
  waiting for the user to place the Gemini key on l4m; then start VM agent `mcmp` there; test plan to user before runs.

## ===== HANDOVER to coordinator 3 (written 20:29Z 2026-11-14 by coordinator 2) =====
Start here; everything above is history. Keep the session small; delegate; read reports with short tails.
### Watch (MUST stay armed)
Run quiet_watch.sh via the Monitor tool (streaming, 30-min expiry): command
  bash /tmp/claude-1001/-/c7cbb294-f4ea-48b2-8784-be09b3873a5b/scratchpad/vmagent/quiet_watch.sh 2>&1 | grep --line-buffered -v '^$'
Re-arm on EVERY expiry notice. Handle each REQUEST/DECISION/WAITING the same turn (memory feedback-no-blocked-agents).
### Live agents (registry /tmp/claude-1001/-/c7cbb294-f4ea-48b2-8784-be09b3873a5b/scratchpad/vmagent/agents.tsv; agentctl.sh in ~/rss_coordinator/tools)
VM agents: tri1@l4h, tri2@l4, l2op@l4b, l2v@l4e (DONE), f7c@l4g, f7d@l4k, f7e@l4k, film@l4j, pool1@l4f, pool2@l4e, pool3@l4d,
mcmp@l4m (model-compare experiment, Phase 1; test plan comes to the user before runs). f7eh retired.
Local laptop roles (old subagents end with this session; respawn lean from state/ if needed): release agent (state/STATE_release.md),
deploy owner 1zb (state/STATE_1zb.md), evaluator (state/STATE_evaluator.md).
### In flight at handover
- Gate S (level1 carrier a4b32b18) on l4i alone; gate T (doab_eval 6cb7a08e) rerun on l4m under ~/gateT (evaluator). Due ~21:00-21:15Z.
  On PASS: 1zb deploys (level1 --base 38e81019; doab_eval --base 9aaf819a), inject Video_74b66f; remove HOLD on l4i after S.
  Gates ONE AT A TIME from now (parallel overloaded l4i; a kill was classifier-denied once, then done by exact PIDs with user OK).
- Releases: loop6 until 2026-11-15T06:00Z; screw batch batch1914/drive.sh: 109/178 released at handover (aborts = duplicates + GX011068/GX011116).
- f7c: option B (real rest shape) + measured seal strengths (A) for 5 bag scenes -> film agent re-exports with the film fix.
- f7e: band filter fix (a) + pre-strain, 28-scene comparison; 898c69ae calibration (A, half-day box, behind other work; stays outside Usable).
- f7d: GX011415 caster rolling resistance (exporter). tri1: staging, GX011128 re-pack, b1c4600e level1 plug joints, band mechanism_state.
- tri2: staging, cloth selfCollision rebase+comparison, R150 plug mechanisms (user approved option a), d69e0064/raw_81aae pouch goals.
- l2op: screw-twist fix with palm-clearance (706f regression) -> re-test -> gate; level2.py volbind deploy request.
### USER-APPROVED, NOT YET IMPLEMENTED (do these first; give to one VM agent "ops" on a light VM, or the deploy owner for laptop parts)
1. Auto-stop idle VMs (<~20% load 30 min, no agent session/pool job; never stop l4i during gates or VMs hosting a live agent session)
   and auto-start when jobpool queue backs up. Script on the laptop (gcloud is laptop-only; don't switch accounts).
2. Reserve STATIC external IPs for all rss-fix VMs (no more ~/.ssh/config churn).
3. Update-on-start: a started VM syncs live deploy md5s (OWNERS.md / shared_deploy) before taking work.
4. Consolidate half-loaded VMs (l4d/l4g/l4j ran ~12/32) and stop freed ones.
5. SPOT VMs for pool runners (user approved creating them): start with up to 6 Spot g2-standard-32 L4 runners from the l4 image,
   label pool=spot, auto-stopped when the queue is empty; jobs must be re-runnable on preemption.
6. Level 2 acceleration (user wants L2 done too): move bulk L2 runs off l4i to the job pool / Spot runners (per-scene L2 runs are
   independent); l4i = gates only; chain release -> L1 re-score -> L2 run automatically, like the l1rs service.
### Numbers at handover
L1 905 VALID / 94 NOT_VALID / 1 NOT_RUN at the last status CSV (before ~30 triage/crease releases were re-scored). Gallery: 1,000/1,000 on Overleaf (9f5dea2).
- ~21:50Z OPS LIVE: static IPs (11 + 6), vm_sync.sh, pool_runner.sh (bash jobs only: 'Runner: bash'), 6 Spot runners rss-pool-s1..s6
  (image rss-l4-pool-img-20261114; zones a/b/c), autoscale.sh PID 3437151 (log ~/rss_coordinator/autoscale.log; keep-list tools/autoscale_keep.txt),
  orch.py now also uses s1-s6 for L1 (PID 3516812; backups .bak_spot/.bak_l2hook), L2 chain l2_feed.tsv -> l2_feeder.sh PID 3517095 -> l2op's l2_queue.sh
  (pending: l2_queue must emit 'Runner: bash'). Consolidation candidates: l4h (tri1, 2%) and l4g (f7c, 3%) -> move agents, stop 2 VMs (~$100/day).
  Gate S deployed (level1 a4b32b18); gate T FAILED (2 crease cases), triage. Evaluator action flagged "Cloud Storage Mass Delete" ~21:45Z: under investigation.
- ~23:00Z: laptop bucket relay for release scripts moved rss-fix-l4h -> rss-fix-l4f (same compute SA; l4h stopped by consolidation). l4f in autoscale_keep.txt. Lesson: check service dependencies before stopping a VM.
- ~00:45Z user-approved pipeline efficiency: (1) fixers publish via film kit to out/ (one export per fix), (2) orch reuses VERIFY L1 when bundle+goal+grader md5s match, (3) film physics-diff skip for re-exports, (4) delta release + delta-aware rollback. Owners: film, ops, film, release agent.
- ~01:50Z autoscale restarted with cost guards (idle Spot stop after 2 checks; idle_budget = ceil(bash)/2+ceil(L1 want)/2 - busy; cap 16; hourly ~/rss_coordinator/spot_cost.log). s13-s16 created by coordinator (user-approved). l4m STOPPED (experiment done, 10 builds in gs scratch/mcmp/results).
- ~03:20Z user approved Phase 4: harness builds of the 5 set-B clips (naive figure) with Opus + Gemini on l4m (mcmp), after the zero-shot Phase 3. Inputs gs scratch/mcmp/in_setB/. Stop l4m when mcmp DONE.
- 03:50Z: agentctl send wakes DONE/stopped agents; quiet_watch NOLOOP-UNREAD alert. tri2 pass 2 and mcmp Phase 4 restarted ~03:48Z (lost ~1.75 h / ~1 h).
- 05:05Z user approved: tri3@l4k k2 (pass-2 second half) and fg1@l4k k1 (film-goal rework on realistic film). Film-material fix option A approved; bec580c8 not re-exported until its goal is redone.
- 05:35Z user extended release loop to 2026-11-15T18:00Z (loop7).
- 07:15Z user: L2-only scenes count as L1 VALID labelled L2_ONLY (ops making orch record it; release agent's l2only.py rule).
- ~10:25Z user-approved: bash pool_runner installed on fixed VMs l4 (3 jobs), l4e/l4j/l4k (5), l4i (4, pauses on HOLD/gates); all LOAD15_FRAC=0.8, 1 Isaac slot kept for re-scores; @reboot cron. Config ~/rss/pool_runner/config.

## ===== STATE at 2026-11-15 ~15:45Z (coordinator 2, user asleep since ~10:40Z) =====
Read ~/rss_coordinator/morning_log_20261115.md for everything since the user went to sleep (decisions to review are marked).
- Watch: Monitor with `bash ~/rss_coordinator/tools/quiet_watch.sh 2>&1 | grep --line-buffered -v '^$'`, re-arm every 30 min.
- VM agents: tri1@l4f tri2@l4 tri3@l4k fg1@l4k f7c@l4j f7d@l4k f7e@l4k film@l4j l2op@l4b l2a@l4 l2b@l4 l2c@l4e l2d@l4e;
  pool LLM runners pool1-3 (LLM-only jobs); bash pool_runner on 16 Spot (s1-s16) + l4/l4e/l4j(5)/l4k(2)/l4i(4, pauses for gates).
  Local roles (this session's subagents; respawn from state/ in a new session): release agent, deploy owner 1zb, evaluator, ops.
- Release loop7 until 2026-11-15T18:00Z (extend by precedent if work still flowing). Kit v5 (KIT_POOL=1) is the publish route.
- Gates pending: l2b level2.py 11678400+run_gap fda5ed13; l2op ext_patches 48d2757f (l2op must confirm md5); l2d planner f2858083+primitives f62ec852;
  gate W = mech_runtime fe9961e8 (tape peel) on l4i (HOLD deploy until it passes; then 1zb deploys); tri1 b_set doab_eval (after W).
- Held releases: GX011526 (tri1 goal fix: goal pose vs world-coord points; tri1 also checking level1 apply_goal for a general bug),
  019fea70 t0156 (film not ACCEPTED), 0953fb97 (fg1 republish kit v5), GX011212 (resubmitted).
- User items pending: model-comparison tables (Desktop preview, NOT pushed); review of overnight decisions in morning_log.

- orch.py now re-scores released fixes with their released goal (ops 19:00Z, .bak_stagedgoal); PID 3809028.
- MUST-CLOSE (user 2026-11-15 18:15Z): stack-collapse fixes for shipped fc14daef (tri3 twin + fg1 goal) and 8b05e381 (tri1). Leave in Usable until re-released; confirm scan.py clean + L1 + release.
