# Fix-divergence audit, 2026-11-16

Every copy of the key files (rss_isaac_export/*, film pipe + kit, robosimstudio mechanisms/specs/bridge/mirror/feedback,
isaac_doab L1 + level2 + level2gap) was collected from the 8 running fixed VMs (l4, l4b, l4d, l4e, l4f, l4i, l4j, l4k;
including .bak/.pre history, pool job dirs, agent staging, dev toolkits), the 6 published film kits, ~/dev,
~/rss_operator_backup_20261109, ~/rss_real2sim_pipeline and old_scratchpad_c7cbb294 (2,000+ files, ~600 variants).
"Novel hunk" = lines in a side copy that are in neither live/backup nor any deployed history. ~920 hunks, reviewed
per file and grouped by change (verdicts_*.tsv here). Classes: (a) superseded/old/debug/per-job, (b) real change that
never landed, (c) WIP not yet gated. l4g and l4h were NOT audited (stopped VMs; starting them was not permitted).

| area | a | b | c |
|---|---|---|---|
| exporter + film pipe + kit (usd_export, validate, isaac_check, roundtrip, fr_*, publish_fix) | 229 | 0 | 19 |
| robosimstudio (mechanisms, specs, compiler, bridge, mirror, feedback) | 125 | 0 | 46 |
| L1 evaluator (level1, doab_eval, twin_info, measure_start) | 151 | 0 | 7 |
| L2 (level2, mech_runtime, primitives, planner*, gap_connector, mech_prims, run_gap, author, ext_patches) | 274 | 20 | 71 |

Film pipe vs fleet exporter: 12/13 modules byte-identical; usd_export differs exactly by tools/soft_contact.patch
(fleet 629ca18c + patch = film 05fb206e). Intended (STATE_film.md, kit README); nothing missing on either side.

## (b) written after an approved decision, never gated/deployed (deploy only via the gate)
1. level2.py `yam_home()` / `--yam-home`: fold scene YAM arms with their own drives before the gripper starts when the
   twin's REPORT says the YAM replaces the hands (DECISION 2026-11-15 option A). Source wip/l4b/doab_level2gap/dev/l2op_yam
   (+ yam_home_on_1c1af7d5.diff). Ask l2op whether option A was dropped; else rebase onto live 56585f70 and gate.
2. gap_connector.py + mech_prims.py l2c slide-to-free (`_slide_free`), plus auto clear_blockers and bag staging height
   (DECISION A 2026-11-14T23:31Z). Only flat_retry/jdisp were merged. Source wip/l4e/l2dev/l2c/ov_{bag,slide,auto,bagdiag}.
   Confirm with l2c, rebase on gap_connector 61961c7e / mech_prims 7b7a0571, drop L2CDIAG logging, gate.

## (c) WIP candidates (newest per lane; all preserved under wip/)
- robosimstudio A1c fed-pin fix (feedback.py direct wrench + bridge `_implicit_pulls`): wip/l4j/fixes/f7c/rssfb/stage.
  Evaluator conditional PASS 19:55Z, held after tri2 census (light/soft scenes). Re-gate after the low-k hand-back fix.
- f7c2 arms: latest real arm stageCS (A1c + dynamic mirror + implicit ridden contacts; mirror.py) wip/l4j/fixes/f7c2/stageCS;
  stageS shell contact samples (pool f7c2ss*), stageSm (+0.5 mm smoothing). No gate passed yet. stageCd = debug only.
- f7e soft-pile static friction (898c69ae): usd_export + soft_friction.py + mech_runtime `_FrictionStick` + level1/doab_eval
  hooks, wip/l4k/fixes/f7e/fric/deploy_fric (rebase_629ca18c). Held for per-row attachment fix; gate as one package.
- f7c tape snaps (GX011112, `_tape_snaps`) + whole-pair attachment filter: wip/l4j/fixes/f7c/gx112/pool/pkgdir3/pipe_new.
  Built on film pipe 05fb206e: split soft_contact.patch out before a fleet deploy.
- coiled spring cords `_rod_coil` (019ff5d7): wip/l4j/film_reexport_x2/pipe. Re-gate after tri6's goal, then port to fleet.
- L2: l2a th3 (bag release + thin items), l2a twist_parallel_rise (fixes 1ddaa twist regression; in evaluator pool 7af7be81),
  l2d `_round_samples` round-collider planner (8fad11ec at gate), l2op_film thin-sheet slide, l2op_hex driven tool,
  l2h moved-groups `slide_to_edge(edge=)` (check EM1-0770/0796 graphs: live slide_to_edge rejects `edge=`),
  l2c `_press_pose_search`, l2d snapf/gc, l2a softpalm / bag lip-strip (ask owners if still wanted).
