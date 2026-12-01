egoinfinity__d0f2729 band (missing-34 rebuild, parked on l4k "L1 CHECK DEFECT after 2 repairs"): fixer round 4, 2026-11-13, user band rule.
- rubber_band_1 is a closed loop at the stack cross-section perimeter + 1.5 mm (inextensible Isaac capsule chain, no stretch), put round the stack middle.
- Deciding check: encircles(rubber_band_1, gathered_stack) >= 0.9; gathered_stack is a RegionSpec riding tag_stack_1_00 with the full stack height (a single 0.8 mm card let any loop pass).
- Each finished bundle's encircles is about its whole-bundle region (<bundle>_gathered), not its bottom card (that card's 1 mm axis flipped with the SVD sign and disagreed at the start).
- Pile region z floor 0.011 -> 0.005 m: it was calibrated for 16-tag bundles (11.5 mm); this scene's bundles are 12 tags (9.0 mm as exported). Same xy.
- MuJoCo contact_ke 6e4 -> 6e5 (kd 500 -> 1500): the cards settled into one another and Isaac pushed them apart at the start (tag_stack_1_06 10.7 mm/s on a resting stack). Start now agrees.
- Goal: make_goal.py from the l4k Level 1 run, re-run on the new bundle (band stood round the stack middle on bundle 002, stack resting on its cord).
- Re-exported: gates pass. Start agrees; L1 30/30 stable, no joint breaks (doab_eval acf5b8cc).
