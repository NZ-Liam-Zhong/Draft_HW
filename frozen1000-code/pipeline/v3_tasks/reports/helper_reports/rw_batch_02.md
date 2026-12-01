All four forks are running on their chunks of the batch. I'm waiting for them to finish before I compile the report.

**batch_02: all 120 scenes rewritten to rubric v3.** The task listed 120 sids. The final lint pass reported 0 issues. The name check (rule c) is built into that lint, and it also found 0 issues. No simulation, robot or NAS write was involved.

**Totals:** 282 CORE, 482 DETAIL and 22 PROCESS checks. The change table has exactly 120 rows, with no duplicate scenes.

**NEEDS_MEASURE uses** (83 `count`, 28 other):
1. `count`: 83
2. `closed`: 6, lid-to-mouth gap geometry on ring cases and boxes
3. `tool_contact`: 3 (PROCESS)
4. `on`: 3
5. `side_of`: 2
6. `outside`: 2
7. `on_support`: 2
8. `held_at_end`: 2 (PROCESS)
9. `stacked`, `hung_on`, `contact_with`, `apart`: 1 each

Where a `count` check is NEEDS_MEASURE, the per-item checks stay as DETAIL where possible, so there is an interim that tolerates permutations.

**NO_CORE (3 scenes):**
- `GX011063_16f57b0b922d`: drill-press power and machining are not modelled, and the retract check already holds at the start.
- `GX011187_3a3f68cfc2e6`: the slant board has no seat region for the bracket (`NEEDS_NAME:support_bracket`), the fold-flat end state equals the start, and the timer is not modelled.
- `GX011127_cac55dfd2113`: the band is already hung on the hook at the start, so only history shows the task.

**NEEDS_NAME (2 scenes):** `f800d4558dfd…` needs the top paper-drawer slide joint to "close it". `GX011187` is listed above.

**Human attention:**
- **Cardboard flaps:** these carton and box scenes have a rigid flap hinge in the twin, but I treated "close/fold/tuck flaps" as not modelled and moved the hinge to DETAIL. They need a ruling on whether the hinge should be CORE instead.
  - `e943303a…`, `ef29e1f3…`, `febb2c4b…`
  - `GX011421`, `GX011422`
  - `GX011206`, `GX011216`
  - `GX011111`, `GX011112`, `GX011115`, `GX011116`, `GX011117`, `GX011109`, `GX011136`
  - `GX011110`, where only the lid hinge stays CORE
- **Ambiguous instructions:**
  - `GX011275`: lift-only task, so the `count` of rods above height 1.01 is really a held pose and may belong in PROCESS.
  - `GX011295`: "corresponding engine block" is ambiguous, so I accepted either pan-to-engine assignment.
  - `GX011212`: wrap, latch and measure have no accumulator, so they are not gated.
- **Guessed thresholds:**
  - `GX011106`: the "beside" check uses 0.25 m.
  - Mated-pose distances of 0.05–0.12 m in the head/attachment, adapter/outlet and connector/gun scenes carry a "calibrate" note.
  - `GX011148`: the 1.0 rad lid-open threshold is my own choice.
- **Weak against the negative control** (new CORE check starts near passing):
  - `GX011092`: the start distance of the cover-removal check is unverified.
  - `GX011145`: the first wristband already starts on the mat.
  - Door-closed checks that hold at the start, kept because the instruction names them: `GX011309`, `GX011477`, `GX011453`.
  - `fe5f0e5e…`: broom on table, kept under pilot correction (b).
- **Not named by item:** `GX011110` names carton_4 and carton_1, so it is not permutation-tolerant.
- **Twins not ready** (per the original notes): `GX011415`, `GX011421`, `GX011472`.
- **Gaps with no CORE check:** sleeve-over-cap in `ed17ffdc…`, pin-clip-on-card in `ef6fe8df…`, and liner-inside-rim in `ea83fcee…`.

**Paths** (under `/tmp/claude-1001/-/0b030740-fe43-4f0f-942e-9f3271f6eedf/scratchpad/rewrite/`):
- Per-scene output: `out/<sid>/task.json`
- Change table: `out/batch_02_changes.tsv`
- Specs: `spec_chunk0{0..3}_*.json`
- Tools: `tools/` (dump, build, lint)
