# Release agent state (Frozen-1000 → NAS Usable_Scenes_1278)

Owner of: `/mnt/nas/Finished_Scenes/Usable_Scenes_1278/` and its index files
(`FROZEN1000_PATHS.csv`, `MANIFEST.csv`, `MOVE_LOG.tsv`, `RELEASE_LOG.tsv`, `REMOVED.csv`).
Nobody else writes them. Every index write is tmp file + `os.replace`.
Backups of indexes from before any release: `*.bak_release1112` (in Usable).

All paths below: `S=/tmp/claude-1001/-/c7cbb294-f4ea-48b2-8784-be09b3873a5b/scratchpad/release`.

## Environment
- Laptop gcloud auth is EXPIRED. `S/bin/gcloud` is a shim (first on PATH in the loop) that routes
  `storage ls/cat/cp/rsync` and `compute ssh rss-fix-l4h` over plain ssh to
  `rss-fix-l4h.asia-southeast1-c.domino-514406` (bucket → VM tmp → rsync). Do not touch gcloud config.
  Interactive use: `export PATH=$S/bin:$PATH`.
- NAS is CIFS: never walk the tree; only known paths / one top-level `listdir`.
  `copy_file_range` can come up short → every copier falls back to a plain copy and re-checks size.
- Everything runs at `nice -n 19`. Laptop thermal rule: pause if CPU package > 90 °C until < 75 °C (built into cycle).

## Locks
- `S/.release.lock` (flock): taken by EVERY release script for its whole run → NAS writes are serialised.
- `S/.cycle.lock` (flock -n): one cycle at a time (`cycle.sh`, `extra_cycle.sh`).
- `S/.fixpass.lock`: `fixpass.sh` (fix phases only, no film) can run beside a film-heavy cycle.
- Desktop CSVs (`frozen1000_fixes_status.csv` etc.) are shared: only read them, or edit under
  `flock ~/Desktop/.<name>.lock` with tmp + mv (done once for the ROUND-TRIP notes).

## Loop
- Current: `scripts/loop5.sh S` (runs `cycle.sh` then `extra_cycle.sh`, then sleeps 2700 s), deadline 2026-11-14T20:00Z.
- Log: `S/loop.log` (`=== cycle …` … `CYCLE_END`). Last cycle extract: `S/last_cycle.txt`.
- Stop: `touch S/STOP` (checked at loop top), or kill `loop5.sh` while it sleeps (check `flock -n S/.cycle.lock true` first).
- Start: `nohup nice -n 19 S/scripts/loop5.sh S >> S/loop.log 2>&1 &` (edit END inside the script).
- Do NOT edit `cycle.sh` / `extra_cycle.sh` while a cycle runs (bash reads scripts incrementally); Python scripts are safe to edit any time.
- Do NOT use `pgrep -f` with a string that appears in your own command line (self-match). Use flock or exact `ps -eo args` compares.
- Counts report: `python3 -I S/scripts/counts.py` (ROUND-TRIP rows counted separately).

## Cycle phases (`cycle.sh`)
1. List ALL `fixes_staged/*/ACCEPTED` → `accepted_markers.txt`. **The marker is authoritative** (CSV status informational).
   eval_*/bare-hash stagings are excluded here (they go through eval/rebuild routes). Prints `NEW accepted count N`.
2. Fix route (VM-staged): fetch meta → `vm_manifest.py` hashes `rss-fix-l4h:~/rss/fixes/<sid>/{shipped,staged}` (and `~/rss/fixes2`)
   → `precheck.py` → `batch.sh` → `release_one.py` per GO scene.
3. Rebuild/film scan `scan_new.py` → `release_rebuild.py` (REBUILD_GO) and `release_film.py` (FILM_GO), pairs → PAIR_GO.
4. Repoint scan `scan_repoint.py` → `repoint.py`.
5. Eval retrofits (`release_eval.py`) for ACCEPTED eval stagings; from-fix rebuilds for missing IDs.
`extra_cycle.sh`: park failed `.new_tmp`; goal-only retries (`goal_pending.txt` → `release_goal.py`);
twin-file / bucket-only fixes (`twinfile_pending.txt` + precheck "not found" → `release_twinfiles.py` or
`assemble_inplace.py --isaac-staged --no-goal`); assemble+move retries (`assemble_pending.txt` → `assemble_move.py`);
film+goal pairs (PAIR_GO in `scan.out` → `assemble_inplace.py`); in-place retries (`inplace_pending.txt`);
PAIR_STALE listing (`pair_wait.json`, > 2 cycles); per-cycle backup move (`move_backups.py`, see below).

## Release scripts (all in `S/scripts/`, all fail-closed, all log one RELEASE_LOG row)
| script | what | key gates |
|---|---|---|
| release_one.py | VM-staged fix, in place or `movefix` (rss/→Usable, eval_N/→Usable) | precheck issues empty; NAS old sha == VM shipped (or VERIFY base for 2nd fix); staged sha == VM staged; `RELEASE_TAG` env for 2nd-fix backup tag |
| precheck.py | gate table → precheck.json | ACCEPTED, VERIFY PASS (3 VERIFY schemas), DIFF.patch ⊆ changed twin files (twin_* paths, dict changed_files, empty DIFF rejected with fixer name), block list, require_token, HOLD, manual/hard holds, fixer2 root `~/rss/fixes2`, film-vs-fix (isaac change on film scene → hold) |
| release_twinfiles.py S NAME [STAGE] | bucket-only twin/doab file fixes | each DIFF hunk applied to the LIVE NAS file must reproduce the staged file; NAS scene.usda == VERIFY.scene_usda_md5; `RELEASE_CAT` env overrides log type |
| release_goal.py S NAME [STAGE] [--replace-goal] | goal-only → `level1/doability/goal.json` + .npy beside it + `level1/doability/level1/level1_result.json` | NAS isaac/scene.usda md5 == VERIFY.scene_usda_md5; level1_result pass; no overwrite unless --replace-goal (old sha logged, `.pre_goal2_*`) |
| release_film.py S SID [--rebase] | replace isaac/ with film_reexport/out | ACCEPTED (new vs `film_acc/<sid>`), no HOLD, VERIFY PASS, pipe in `film_pipe_ok.txt` (+cf4c0f97) for rebase; scan adds film-vs-fix base check and false-pass pairing |
| assemble_inplace.py S SID [STAGE] [--no-goal] [--isaac-staged] | atomic in-place twin + isaac (film or staged) [+ goal] | film base == twin; goal md5 == film (or film VERIFY FR_L1_GOAL = this goal); twin DIFF patch-verified; binary changed_files copied; refuses uncovered twin changes; staged-isaac refused if scene has a FILM release and isaac differs |
| assemble_move.py S SID [STAGE] [--isaac-staged] | rss/<sid> → Usable in one rename with fix (+film/staged isaac, +goal) | same gates; original kept as `rss/<sid>.pre_move_20261113` |
| release_rebuild.py S ID [--from-fix] [--place-only] [--replace] [--mech-confirmed] [--target-name/--cohort/--frozen-id] | rebuilds | L1 GOAL VALID, isaac pass, mechanism modelled (null ok only if task has no mechanism_state, or --mech-confirmed after a read-only check); duplicate guard; `--place-only` puts `egoinfinity__<id>` without FROZEN change (then `repoint.py`) |
| repoint.py S FID | FROZEN row → egoinfinity__<id>; moves rss/ copy in; **supersedes in-Usable eval package** to `Finished_Scenes/Superseded_Eval_20261113/` (MANIFEST status superseded) | never leaves zero folders |
| release_eval.py S NAME | E retrofit (in place or eval_N/ → Usable) | VERIFY PASS, coverage true, every check measured, L1 count == task checks, BENCHMARK_STATUS ready, physics via review_json OR requal_native (+clean overlap_q, scene unchanged), shipped/ == NAS |
| move_asis.py | verified-no-edit rss/ scene → Usable | caller verifies L1 GOAL VALID in results CSVs |
| drop_note.py | removes stale SOFT_MOTION_NOTE.md after every release | — |
| rollback.py S NAME [--dry-run] | undo latest release of NAME (never deletes; parks released copy in `Finished_Scenes/Rolledback_20261113/`) | resolves backups via BACKUP_MOVE rows → Usable_Backups_1278 |
| move_backups.py S [--apply] | rename `.pre_*`, `.bak_*`, `.new_tmp` dirs out of Usable → `Finished_Scenes/Usable_Backups_1278/` (unique `.mN` suffix on clash), one BACKUP_MOVE row each | takes both locks (MB_CYCLE_LOCK_HELD=1 when called from extra_cycle) |

## Lists / queues (in S)
- `released.txt`, `released_film.txt`, `released_goal.txt`, `released_rebuilds.txt` — done markers.
- `block_prefix.txt` — do-not-release (prefix match, all paths). Current: 91ab9c25, GX011526, d6784057, 0ebed0ea, egoinfinity__raw_81aae0002258 (+ any added later).
- `hard_hold.txt`, `manual_hold.txt` — legacy holds; `require_token.txt` — cable scenes need `5f93a911` in VERIFY.
- `repoint_hold.txt`, `pair_drop.txt` (39fc7ea2 parked on film 910e46da), `pair_wait.json`.
- `goal_pending.txt` (NAME [STAGE]), `twinfile_pending.txt`, `assemble_pending.txt` (SID [STAGE]), `inplace_pending.txt`.
- `film_pipe_ok.txt` — approved film pipes: 6927dc60, 32d233d1, b55b3531 (cf4c0f97 implicit).
- `film_acc/<sid>` — ACCEPTED text last released (re-release only on change).

## Rules agreed with the coordinator (see RELEASE_LOG RULE_NOTE rows)
- Fixes: only ACCEPTED + VERIFY PASS; NAS file must equal the fix's base; full backup always.
- FILM: film-vs-fix ordering (film base == current fixed twin); false-pass films only as a pair with their replacement goal; never let a fix's staged isaac overwrite a film.
- Rebuilds of in-Usable eval packages: place egoinfinity__<id>, repoint, supersede the eval package out.
- ROUND-TRIP tasks (L1 holds at start by design): label in RELEASE_LOG + status CSV; counted separately.
- Duplicate-ID guard: never two folders for one benchmark ID in Usable.

## Open items (as of 2026-11-14 ~08:00Z)
- Holds: raw_88898040 (film 3ebedece vs goal 618e2823; fixer 1ap, blocked on film fidelity f7c);
  GX011440 new film b462863a vs released goal (fixer 6b); 39fc7ea2 parked until film fix (fixer 7c);
  reka__76c672b0 (stick state, needs PASS); 019fe5d1 released; GX011116 waiting on crease (fixer 6b/7b).
- FROZEN rows outside Usable: 0ebed0ea, 898c69ae, GX011574, GX011116, ea83fcee, 019fea70, raw_7543ceeac700.
- ~225 screw/clamp film re-exports (b55b3531) arriving over the day → normal FILM route.
- Backups are moved to `Usable_Backups_1278` each cycle; rollback uses BACKUP_MOVE mapping.

## Update 2026-11-14 ~23:45Z (release agent)
- Relay: `S/bin/gcloud` reads its host from `S/relay_host.txt` (now rss-fix-l4f; l4h stopped; same service account). "rss-fix-l4h" in scripts is the logical relay name.
- Loop: `scripts/loop6.sh` (END 2026-11-15T06:00Z) replaced loop5 at 20:14Z, PID 3156227.
- film_pipe_ok.txt: + e967b220, c3dacc18, cb476c1d, 77febf09, ec82a535.
- scan_new.py: SCREW-ACCEPTED row from status.json; SCAN_ONLY filter; release order = class 1 (L1_STATUS NOT_VALID / outside Usable, with l1rs flips) > 2 (ACCEPTED fixes_staged) > 3 (film CSV prio 1>2>3) > 4.
- Suffixed stagings (`<sid>__tri1/__tri2/__f7d`) go by hand or via the queue files with STAGE: assemble_inplace [--isaac-staged], release_twinfiles + release_goal (chain only on rc 0), assemble_move.
- rollback.py refuses `*ABORTED_partial*` backups (019feb95_t0275 partial, NOT a restore source).
- GX011526 / GX011519: the user DECIDED both on 11-13 (11526 = deploy the stick as-built-bonds export; 11519 = option b, per-press stamped-body record). Held only until the fixed stagings arrive (f7c tapestick: live 77febf09 already exports 11526's bonds; f7d stamp library in the evaluator's level1 gate), then release as usual.
- Waiting on film re-exports of fixed twins: 04e8f42b, 8435c2a2, GX011128, GX011415, 019ff662, 019fea70 (in assemble_pending), z140 gladom (base hash). 019feb95_t0275__tri2: DIFF uses staged_twin_tmp/ paths (tri2 to regenerate). b1c4600e: rod-plug deploy.
