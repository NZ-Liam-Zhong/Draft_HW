# fixer4i state (2026-11-14 ~01:40Z), machine rss-fix-l4m (asia-southeast1-c). Successor: read this, then ../fx4h/STATE_4h.md.

## Tools
- Scratchpad fx4i/: claim4i.py, st4i.py, resolve4i.py, reclaim4i.py (fixer4h -> fixer4i), patch_*.py, cfg_*.py, reg4i.sh.
- Every fixer4h row (17) was re-claimed as fixer4i.
- Film agent ae01b5308bd9551b6 knows fixer4i is the fb51a9f7 contact. Its offer: a re-export that writes top_layer/bottom_layer particle sets (hook-only change, about 45 min, new scene md5). Declined for now; the layout derivation works on 1e9d6d2b.

## Packer isaac_pack_4h.py (l4m ~/rss/fixes/fx4h/), now 3982c740 (backup .bak_e41c = e41c9475)
These additions are cfg-gated:
- `topology_layers: {bag: {cells:[nx,ny], lip_cells:k, frame?:"z_up_layout", pack?:bool}}`
  - topo_layers() rebuilds the bag_mesh index layout (top grid first, then sewn nodes, then bottom).
  - It raises unless the rebuilt triangles exactly equal the USD faces.
  - When set, it is used for the pack layer split, the keep_length tent side, the relax side, and the fold's lip layer.
  - `pack: false` uses the layout for the fold only.
- `frame: "z_up_layout"`: n = world z, and u = the layout's closed end -> mouth. This replaces PCA on a creased rest.
- `clear_m_bags: {bag: m}`: per-bag tent clearance.
- Always on, diagnostic only: res layers[bag].worst_{top,all}_where.

Regression with the key unset, on 85eb and 3cf9 (inputs copied from l4g fixes1c to ~/rss/fixes/fx4i_reg):
- Both b911 and 4h (c2d14a3a; the only later change is the `pack` gate, which has no effect when the key is unset) give gate true and L1 pass, and their goal.json files are identical.
- The npys differ by at most 2-5e-5 m. b911 against itself gives 3.6-4.0e-5 m, so this is run-to-run noise.
- The deployed packer is NOT swapped. Bag fixers 1u, 1w, 1x and 1y have not been contacted yet; do that before any swap.

## fb51a9f7 (l4m ~/rss/fixes/egoinfinity__fb51a9f7eedf4d93a69f933dcc7d5662), pack_cfg.json (backup .bak6)
- topology_layers: bag_3..5 use pack + z_up_layout; bag_1/2 are fold only. robust_normal dropped. clear_m_bags bag_2 2.7 mm.
- Evidence: pack7 topology_layers shows the height split misplacing 146-165 top points on bag_3..5.
- pack12 (latest):
  - All 5 tents clear by 2.25-3.7 mm, with stretch <= 1.04.
  - The folds take exactly the 34-vertex 2-row lip on every bag.
- BLOCKER: the folded lips spring back in the settle (the tip moves 2.7-4.6 cm).
  - L1 tip-to-closed-end: bag_1 0.335, bag_2 0.306, bag_3 0.310, bag_5 0.311 (limit 0.30).
  - pack11 had bag_3 and bag_4 under 0.30 at times.
  - After the fold, bag_2's film enters box_05..08 (gate fails).
- Holding a 180 deg fold in a flat-rest film needs something to hold it: an attachment or adhesive mechanism, or a task change. That is the user's ask-first rule, so it went to the coordinator.
- Status row set to in_progress with this note.

## Others
- 20747e74: still waiting for Release L. l4m doab_eval is still 55662132 (K). The evaluator a61367a9 sends the L md5.
  - Then rerun ~/rss/fixes/eval_2__20747e7463e2441aa249ae5845497259 L1 plus start, stage (stage_eval4g.sh), and tell a9a5d1626ca41b2b5.
- 898c69ae: on hold for fixer 1r's exporter fix.
- raw_830e9248a4ce: rescore_pending.
- Families: nothing actionable. They are awaiting release, re-score pending, or hands-off.
