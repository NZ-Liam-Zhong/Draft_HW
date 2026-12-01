# Film re-export agent: STATE (handover 2026-11-14 ~08:45Z, laptop agent -> VM agent on rss-fix-l4j)

You are the film re-export agent: you export RoboSimStudio twins to Isaac with the soft-contact film patch, gate them (VERIFY),
and publish ACCEPTED bundles to gs://rss-frozen1000-sync/film_reexport/out/<sid>/ for the release agent (a9a5d1626ca41b2b5).
Report to the coordinator ("main"). Never print/read key files (~/.claude-rss, ~/.gemini, ~/.codex-rss). Don't create/stop VMs.

## 1. Where things are
- Bucket root B=gs://rss-frozen1000-sync/film_reexport
  - src/<sid>/{twin,isaac,UPLOADED[,BASE|NASCOPY]}  source twin + SHIPPED isaac (baseline). Non-film screw scenes: NASCOPY (NAS copy today).
  - out/<sid>/{isaac/,VERIFY.json,status.json,ACCEPTED|HOLD,l1_base/,l1_patched/,bag_*_drop.json,SCREW,L1G}  published results
  - out_prev/<sid>/, out_prev2/<sid>/   previous bundles (kept before replacing)
  - out_superseded/<sid>/ (GX011440's wrong b462863a), screw_failed/<sid>/ (failed screw exports, prev restored)
  - claims/<sid> (film fleet), claims_screw/<sid> (screw fleet), claims_l1g/<sid> (L1 recheck)  create-only claim objects
  - fixer1b/ fixer1d/ fixer1g/ fixer1n/ fixer1y/ fixer1af/ fixer1ag/ fixer1ah/ fixer1ak/ fixer3d/ fixer1q/ ...  per-fixer twins/requests/test bundles
- Every VM: ~/rss/film_reexport/{tools/,pipe/,src/,out/,logs/,variants/,...}
  - tools/ = this agent's scripts (copied from laptop; canonical copies now on l4j ~/rss/film_reexport/laptop_copy/tools)
  - pipe/rss_isaac_export = shared ~/rss/rss_real2sim_pipeline/rss_isaac_export + tools/soft_contact.patch (rebase_pipe.sh)
  - NOTE: each VM's local out/ is only that VM's last export of a scene; the BUCKET is the only truth.

## 2. Pipe versions (2026-11-14 08:00Z)
- shared usd_export md5 b55b3531 (screw split-weld + clamp + springs, owner fixer 1zb a8ad70a3162e5dbd5, deploys fixer 1zb)
- patched (film pipe) md5 efc627af = soft_contact.patch on b55b3531, on ALL VMs (l4,l4b,l4d,l4e,l4f,l4g,l4h,l4i,l4j,l4k)
- fr_one.sh md5 3e6c0751, fr_scene.sh aa0dd602, fr_fleet.sh 607493e8
- Rule: when the deploy ledger (gs://rss-frozen1000-sync/deploy/ledger/) shows a new shared usd_export.py, run
  `bash ~/rss/film_reexport/tools/rebase_pipe.sh` on every VM within the hour (atomic swap pipe_new->pipe). A crease exporter
  (e967b220, PaperSpec rss:crease:*) may deploy ~08:30Z+; paper scenes exported before it need a 2nd pass (1zb sends the list).
- Fixer 7c's film-material fix (twin shell material + 64 iterations) is NOT deployed; 91ab9c25 and raw_88898040 wait for it.

## 3. Per-scene pipeline (tools/)
- fr_one.sh <sid> <prio>: fetch src (+ fixes_staged staged_twin overlay if fixes_staged/<sid>/ACCEPTED; or FR_TWIN_URL=gs://.../twin
  for a fixer's full twin), export (RSS_FR_REST_BEND flat|auto, RSS_SOFT_* env, FR_EXPORT_MOD hook, FR_SETTLE, FR_L1_GOAL),
  roundtrip (+2700 s retry, FR_RT_TIMEOUT), isaac_check (GPU-failure => INFRA exit 3), grain_check, latch lane test if shipped has one,
  bag drop test (prio 1), saved-goal L1 base vs patched, VERIFY.json + status.json + ACCEPTED, upload to B/out/<sid>/.
  Per-scene recorded overrides: tools/per_scene_overrides.tsv (sid TAB VAR=val ... TAB reason) -- e.g. 0ebed0ea FR_SETTLE=0.
- fr_scene.sh <sid> <prio>: default try; bag-family scenes also try fold and keep the better (flat wins ties);
  fallbacks: RSS_SOFT_UNCAP=near, (non-bag) REST_BEND=flat, PILE_MIN=2, CAP=0.5, UNCAP=off, other-rest+UNCAP=off.
- VERIFY criteria: complete_isaac_folder (core + every json the shipped isaac has), rest_ok, no_real_regression, bag_test_not_worse,
  l1_not_worse (+ latch_test_not_worse where shipped has a latch test). Film-containment-only flips = "false-pass correction" (allowed).
  Base fields: base, base_ts, base_twin_scene_sha256 (sha256 of the twin scene.py actually used), base_fresh.
- Hooks (tools/hooks, run as python -m <hook>, exporter file unchanged): fr_bagsets (flap_tip/closed_end particle sets),
  fr_skinsurface (display-skinned cloth/bag exported as surface), fr_loosetape (no bonds for stuck=False tapes; 019ff5e2).
- Other tools: triage_run.sh (pin scenes to a VM; TRIAGE_OUT=<file>), fixer_export.sh (variant export to fixer dirs), rep_eval.sh +
  rep_verdict.py (3x repeat verdict), l1_recheck.sh (L1 on evaluator G), apply_start.py (write Isaac-packed start state),
  isaac_settle.py (settle chosen films in Isaac and write back points; FIXED to simulate a copy), publish_gated.py (publish a fixer
  bundle as-is with rest/L1/completeness gates), paired_check.py, sweep_loosetape.py, stop_fleets.sh, m34_yield.py, fixer_yield.py.

## 4. Fleets (claim-based workers, tools/fr_fleet.sh <queue> <parallel> <reserved slots>)
- Env: FR_RUNNER (default fr_scene.sh), FR_DONE (marker in out/<sid>/, default status.json), FR_CLAIMS (claims prefix),
  FR_SLOTS, FR_GPU_GB (6), FR_YIELD (command; while exit 0 no new scene starts).
- Start (per VM): cd ~/rss/film_reexport && (FR_RUNNER=... FR_DONE=... FR_CLAIMS=... setsid nohup bash tools/fr_fleet.sh tools/<q> <par> <res> > fleet_<name>.log 2>&1 < /dev/null &)
- Stop: bash tools/stop_fleets.sh (kills only the loop parents; running scenes finish). Never pkill -f (it matches your own ssh).
- RUNNING NOW: screw/clamp bulk fleet (FR_RUNNER=screw_one.sh FR_DONE=SCREW FR_CLAIMS=claims_screw, queue tools/q_screw.txt):
    l4d 2, l4e 2, l4j 2, l4 2, l4b 2, l4g 2, l4h 2 (reserve 2 slots for fixer 1zb, NO yield gate per 1zb), l4k 2 (FR_YIELD=m34_yield.py)
  Not on l4i (evaluator) or l4f (fixer 1x/1zb crease) or l4m (fixer 4b).
- Old film fleets (q_all, q_p23first, q_l1g) are STOPPED (film queue done 2026-11-14).

## 5. Screw/clamp bulk re-export (coordinator + fixer 1zb, 2026-11-14) -- MAIN JOB
- List: tools/q_screw.txt (187 = 1zb's scratchpad/fx1zb/reexport_screw_clamp.txt minus GX011116), order: 12 L1 NOT_VALID, 18 Level-2
  screw audit (gs://rss-frozen1000-sync/level2gap/audit/screw_provisional_20261114.tsv), 157 rest. Priority col = film priority or 3.
- screw_one.sh: skips sids in tools/wait_screw.txt (paired goals; currently EMPTY -- paired_check found 0 paired);
  backs up an existing ACCEPTED out/ to out_prev/, runs fr_scene.sh, restores prev if the new one is not ACCEPTED (failed copy in
  screw_failed/), writes out/<sid>/SCREW "<result> seated_1=<n> pipe=.. shared=.. utc host" (seated_1>0 => new split-weld present).
- 74 are film scenes (src already in bucket); 114 non-film: src uploaded from the NAS by the LAPTOP script nas_upload.sh
  (sequential, via l4h; 69/114 done at 08:40Z). Fleet workers skip scenes until src/<sid>/UPLOADED exists.
  If the laptop upload stops before all 114 are up, the remainder needs a NAS-mounted machine (ask the coordinator).
- Progress 08:40Z: done 45/187, ACCEPTED 45, FAIL 0, claims 57. Progress script: laptop_copy/screw_progress.sh (runs gsutil on l4h;
  on l4j run the inner command locally). Report counts to the coordinator every ~2 h and tell fixer 1zb when done.
- Pace ~14 lanes x ~40 min/scene -> ETA ~16:00-18:00Z.

## 6. Rules
- NEVER replace an ACCEPTED out/ bundle that a fixer's goal is paired with unless that goal's fixer agrees (coordinator 2026-11-14).
  stale_fix_check.py is now REPORT-ONLY (prints STALE-CANDIDATE, never requeues). It also treats byte-identical staged scene.py as fresh.
- When a fixer re-export fails, restore the previous ACCEPTED bundle into out/ (release reads out/ only) and keep the failure elsewhere.
- A bundle published for release must be a FILM-pipe export (soft-contact patched): refuse shared-exporter bundles (raw_88898040 618e2823).
- Roundtrip failing only on MuJoCo arena overflow = "tool_limit (...)" -> does not block ACCEPTED (coordinator ruling; re-run when the
  arena fix lands). No sub-mm allowance on the bag gate. Convex-hull charms not approved (91ab9c25).
- Max 2 film jobs on l4h; avoid l4i (evaluator gate) and l4f; on l4k yield to the m34 orchestrator.
- Monitors report problems only; give counts at milestones. Don't Write report .md files except STATE.

## 7. Open items
- 91ab9c25 (owner fixer 1ao af957990ebf64d0e9): twin 19aa32b1 (cells 12x12, flat+UNCAP=off) fails only bag gate (capsule "through" by
  ~0.4 mm onto the table, 4/4). Coordinator: keep failing; wait for fixer 7c's film-material fix (in fixer 7c's STATE l4g
  ~/rss/fixes/f7c/STATE_7c.md; deployer 1zb), then re-export on it and tell 1ao. Released 91e9aab8 stays in out/.
- raw_88898040 (fixer 1ap a65cca8194ae9fb66): goal fails on film 3ebedece (FEM vs film contact) -> parked on 7c's fix.
- bad9780a (fixer 1ap): goal being re-validated on ff46bbce (was paired with overwritten c134a666). Nothing for us unless asked.
- 0ebed0ea eval_2 (fixer 1ad a0c4efcabc2b33809): when its twin is staged + VERIFY request comes, publish test bundle 22ec3d7d AS-IS
  (pre-gate dir l4g ~/rss/film_reexport/accept/eval_2__0ebed0ea.../ with roundtrip+grain done) using tools/publish_gated.py with their L1.
- 019fd5ca (pouch rows; owner most recently fixer 1ae/1ag -> now fixer 1ah? ask coordinator): real-film export with hook fr_skinsurface
  (rebuilds triangles from entity.surface()) ran on l4g; check l4g ~/rss/film_reexport/fixer1n_<sid>.txt and
  variants/<sid>/fixer1b_flat/isaac/manifest.json (unsupported must no longer list BagSpec). If good, run full VERIFY into out/
  (FR_EXPORT_MOD=fr_skinsurface via fr_one) and tell the pouch owner the ACCEPTED md5.
- bec580c8: keep out/ at 9068a97c; settled 790d5b43 parked in fixer1af/ (flat-film puff = exporter fidelity bug with fixer 7b/7c).
- 6dd5c6df: released 2b07abad restored; twin305 payload stack throws (twin issue, coordinator decision). 39fc7ea2: 864c89c3 released;
  parked "film fidelity under load". b9f27076: b657cd53 released, stock-bag standing twin pending.
- stuck=False tape sweep (coordinator asked for the list -> fixer 7b a1f0170406004f9d7 + coordinator): tools/sweep_loosetape.py was
  started on l4g writing ~/rss/film_reexport/sweep_loosetape.tsv (+ .err). Check it, send the list.
- Base-field backfill (tools/backfill_base.py on l4g, output backfill_base.out): fills base_twin_scene_sha256/base_ts on ACCEPTED VERIFYs.
- 019fe40d: roundtrip MuJoCo stack overflow; arena option routed to exporter owner; shipped bundle stays released.
- fixer 1zb: tell it when the screw batch is done; 2nd pass for paper scenes after the crease deploy.

## 8. Laptop-side pieces (moving to l4j)
- collect.sh loop (laptop pid 2541856, every 15 min) -> ~/Desktop/frozen1000_film_reexport_status.csv + HUMAN_REVIEW rows; it reads
  the bucket through a gsutil-on-VM shim (vmbin/gsutil). Desktop CSVs are laptop-only; on l4j the collector can run with plain gsutil
  and write the CSV to gs://rss-frozen1000-sync/film_reexport/status_csv/frozen1000_film_reexport_status.csv instead
  (laptop_copy/collect.sh: change the two Desktop paths). The laptop loop is left running (harmless) until the coordinator stops it.
- nas_upload.sh (NAS -> bucket for the 114 non-film screw scenes) is laptop-only (needs /mnt/nas); left running to finish.
- All laptop scripts + this STATE copied to l4j ~/rss/film_reexport/laptop_copy/.
