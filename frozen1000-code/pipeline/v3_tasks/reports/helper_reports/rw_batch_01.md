I rewrote all 95 scenes in batch_01 (your list says 100, but it has 95 sids). I ran no simulation and made no robot, NAS-write, GCP or git calls. Lint passed with no failures: valid JSON, every check has a measure, no CORE check is history-only, and no scene is left without a CORE check. Every name I added exists in the scene's `task.json`; the check on the other names is a substring match, not exact.

**Counts across the 95 scenes**
- CORE: 299 checks.
- DETAIL: 457 checks.
- PROCESS: 10 checks, all printer wake/sleep or "hold the dustpan steady".
- Folded into the settle rule: 43 speed and hands_clear checks, kept under `settle_rule_folded`.
- Not-modelled labels: seal 12 (plus zip 4), power_state 9, flap_fold 7, wipe 2. The rest are single uses: paper fold, elastic tension, bag roll, weighing, untangle, string straighten, carton fold/tuck, string wrap/fasten, box-close flaps, pin clamp.

**NEEDS_MEASURE uses**
1. `count`: 160. Interchangeable items become one count with an `interim` note that any assignment passes.
2. `mated_pose`: 30. This is auto-added next to every snap, latch or seat CORE check, per correction (e).
3. `side_of`: 4. Used for the 8b05 row, 94b3 "right side" and 93f6 "strings at top".

No other missing measure came up.

**Judgement calls**
- Tool-on-table clauses ("leave both tools resting on the table") stay CORE even though they hold at the start, because correction (b) names them.
- Flap hinge checks on cardboard boxes and cartons moved to DETAIL with a `flap_fold` label; this includes "open the cardboard box".

**Scenes needing human attention**
- **9b91, c1026f6a:** "close the cassette/drawer/cover" has no usable joint. I wrote `NEEDS_NAME` placeholders (9b91: cassette has no joint in the manifest; c102: arg names for `/Asset/paper_tray_1` and `/Asset/front_cover` are unconfirmed). 9b91 has 1 placeholder, c102 has 2.
- **b972174a:** the per-compartment "5 each" has no region names, so it's `NEEDS_NAME`; the total count of 17 is kept.
- **a583c548:** "lift and align the front panel for insertion" has no target pose.
- **8be6936c:** "roll the bag closed" is not modelled, and "sort and weigh" is ambiguous.
- **916b2e03:** "begin inserting ten more" has no gating target, and "close box 1" has no check.
- **8b05e381:** the hangtag row semantics ("far left", "left end") rest on `side_of`.
- **93f66181:** "strings at the top" is unmeasured.
- **94b35784:** "flush beside" is only approximated by distance plus `side_of`.
- **6e9caff2:** the rice amount is unspecified; I kept the original ≥5% check.
- **e0c9e555, 9502d061:** the pins-on-card clip and band-around-stack are proxied by containment.
- **63eb4b3d:** the pin clamp is only a proximity proxy.
- **e819b4ff:** I added an `encircles` check for the string on a guess that the string supports it.

**Outputs** (local only)
- Scene files: `/tmp/claude-1001/-/0b030740-fe43-4f0f-942e-9f3271f6eedf/scratchpad/rewrite/out/<sid>/task.json`
- Change log: `.../rewrite/out/batch_01_changes.tsv`
- Builder, spec and lint: `.../rewrite/tools/` (`build.py`, `spec.py`, `lint.py`)
