# wip/ and archive/ (added 2026-11-16, backup completeness audit)

Nothing here is deployed or imported by live code. Paths keep their origin: `wip/<vm>/<path under ~/rss>`,
`archive/vm/<vm>/<path under ~/rss>`, `archive/laptop/<source>/<path>`. Only files whose content differs from every
live/backup file were copied (byte-identical duplicates skipped; *.bak*/.orig/out dirs, _pylib copies and files
over 1.5 MB excluded; secrets scan clean).

- wip/: agents' in-progress work and candidate arms (agents/*, fixes/f7*, fx7d, m34, fixkit, l2dev/l2a-d,
  doab_level2gap/dev/*, l2gap_dev, film_reexport_x*/f7c lanes, pool job toolkits that carry candidates).
  The gated/ungated candidate lanes are listed in docs/divergence/DIVERGENCE.md.
- archive/vm/: older VM experiments (isaac_doab_* snapshots' unique files, isaac_doab/regress*, filmtest,
  prim_test, fixes1g/fixes1x/fixes1ap, eval2_dbg, other one-off dirs).
- archive/laptop/: ~/dev forks (cloth, rods, rodfix, sealfix, integration*, stage*, rss_mechanisms, gemini),
  ~/rss_real2sim_pipeline (laptop copy: pending_20261109, older runner/exporter), prod_code_20261109 (2 files
  not identical elsewhere), old_scratchpad_c7cbb294 (previous coordinator: fx*, f1*/f2*, l2h, l2op*, release, lint,
  static_scan, evr3, ...). Per-scene twin files (dirs named after scene ids) are scene data and were not copied.
