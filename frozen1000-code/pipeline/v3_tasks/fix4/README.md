# Fix round 4 (Level 1 fix round, 2026-11-29) + task simplifications

Result (FIX4.md, 23:24Z): L1 824 PASS / 100 FAIL / 76 NOT_RUN -> 857 PASS / 68 EXCLUDED / 12 PENDING / 63 NOT_RUN.
fix4a = diagnosis + task/check edits + crash retries (opus helper, key 1); fix4b = goal repair (opus helper, key 2).

- `PROMPT_fix4.md`, `PROMPT_fix4b.md`: the helpers' prompts (method record).
- `FIX4.md` (final report, incl. DECISIONS), `FIX4.tsv` (one row per scene, 128 rows, merged), `FIX4b.tsv` (fix4b's own rows).
- `reports/`: fix4.md (fix4a progress log), fix4b.md (fix4b report).
- `SIMPLIFY_LIST.md`: the user-approved task simplifications of 2026-11-29 (CORE -> DETAIL / not_modelled / changed task) with
  proposed paper text changes (paper file `supp_scene_ids.csv` not edited; paper push needs the user's OK).
- `fx4/edits.tsv`: log of every task.json check edit (backups `v3_pre_fix4/` stay in the bucket/scratchpad).
  `fx4/tools/`: classify, digest, collect, merge, apply_fix4, apply_fix4b_backs, l1show. `fx4/jobs/`: the robust-only evidence job
  files 3_v3h_r01..r06 + `fx4_wrap.sh` (gs `jobpool/inputs/v3h/fx4_wrap.sh`).
- `fix4work/`: simplification scripts (simp_apply / simp_validate / simp_show), round-4 apply script `r4_scripts/apply.py` and its
  change record `r4/r4_changes.json`. Per-scene downloads, evidence runs (npy, scene copies) and scans are not included.
- Edited tasks are already in `../tasks/` (pulled from `gs://rss-frozen1000-sync/scratch/rewrite_v3/v3/`, 2026-11-30 snapshot);
  repaired goals: `../goals/`.
