Batch_04 is finished: 115 scenes, all linted. I couldn't use the 142 sids in the prompt. `batch_04` holds 115, so I covered those.

**Counts:** 369 CORE, 572 DETAIL and 13 PROCESS checks across the 115 scenes. The lint found no bad JSON, no missing measures, no history-only CORE checks and no scenes with zero CORE checks. The name check for rule (c) found no unresolved names. The only unresolved ones are the explicit `NEEDS_NAME` placeholders listed below.

**Top NEEDS_MEASURE uses:**
1. `NEEDS_MEASURE:on` (62, mostly the `OnTop` predicates in the eval scenes that have no `task.json`)
2. `NEEDS_MEASURE:count` (58, covering counts in a region or compartment, counts on a surface, counts apart from or outside something, and orientation counts)
3. `NEEDS_MEASURE:side_of` (1, tray set to the right in `d2919ee29613`)

There is no "closed", "apart" or "outside" measure; those are expressed as `count` with args.

**Needs human attention:**
- **Missing names (`NEEDS_NAME`):** these scenes have a CORE outcome with no usable region or joint name, so I flagged it instead of guessing.
  - Table or desk region for hardware: `bb15a8926986`, `bf036a05b465`, `d64d8e6b8aa6`, `ea8a915eea9f`, `f6fe3701c544`, `f8a56768d6de` (all `egoinfinity__Video_` prefix).
  - Toner-bay region or drawer joint: `e32e6641f94e`, `e9676a18c09e`, `f5ba7223ceb2`.
  - Per-compartment regions: `eval_1__0a8734b471044db199b502995367ee52`.
  - `eval_1__b786b02b7140455399d4c08c0adf72cb` is flagged for a similar gap: part 1's "rightmost compartment" has no name of its own.
- **Ambiguous instruction:**
  - `eval_1__c5a56d60b76b446bb2d54b5832b5f32d`: the instruction says 12 spools but the checks cover 10 new ones.
  - `eval_1__a176627b349448d986a061aa612e60ba`: the chips end up held, so the end state is only "off the table".
  - `eval_1__ae1ba99185eb49d1a0503b9f2d95299c`: which tags go to which stack is decided by name.
  - `eval_1__6a56e9ab28b14b029c57a17ddff77969`: "next to the dustpan" has a placeholder threshold, `NEEDS_VALUE`.
  - `eval_1__GX011579_402110b7df75`: five of the original checks (7–11), which use raw prim paths, have unclear meaning. I kept them as DETAIL.
- **Printers (`ed2a305838d7`, `f0cf6e1afc2a`, `e32e6641f94e`, `e9676a18c09e`, `df8655086bac`):** I kept the cover and drawer closure checks as CORE because the instruction names them. They already hold at the start.

**Not modelled:** printer sleep and power state, band tension, strings tied together, chip crumbs.

**Method notes:**
- 41 eval scenes have no `task.json` or `task_rss.json`, so I converted their `task_definition.json` predicates into checks.
- I added `tools/`-style helpers in `b04/`: `ev.py` and `build2.py` handle all three source formats, and `lint2.py` is the lint.

**Outputs:**
- Per-scene files: `/tmp/claude-1001/-/0b030740-fe43-4f0f-942e-9f3271f6eedf/scratchpad/rewrite/out/<sid>/task.json`
- Changes table: `…/rewrite/out/batch_04_changes.tsv` (115 rows)
- Specs and helpers: `…/rewrite/b04/` (`s1.py` to `s11.py`, `ev.py`, `build2.py`, `lint2.py`)

I did not touch the robot, run any simulation or commit anything, and I printed no secrets.
