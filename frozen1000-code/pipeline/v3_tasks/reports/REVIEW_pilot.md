# Independent review of pilot rewrite (25 sampled scenes, seed 7)

Agreement % = share of the CORE checks I would gate that the rewrite gates, with a penalty for extra gates. CRIT = critical flag.

| sid | my CORE outcomes | agree | CRIT | note |
|---|---|---|---|---|
| caryx__EM1-0745 | lid on jar and screwed closed | 60 | no | The rewrite gates only `lid_screw==seated`. Rule 4 says a mechanism_state alone is not geometric, so the lid-to-mouth distance should stay CORE and was demoted. |
| caryx__EM1-0379 | camera in dish, face up | 100 | no | |
| caryx__EM1-0535 | camera on plate, face up | 100 | no | Distance loosened from 0.032 to 0.055, which is fine. |
| caryx__EM1-0590 | bottle in bowl, upright | 100 | no | |
| caryx__EM1-1076 | charger plugged in the socket | 100 | no | |
| caryx__EM1-0340 | bottle in bowl, upright | 100 | no | |
| caryx__EM1-0629 | bottle on plate, upright | 100 | no | |
| caryx__EM1-0310 | bottle in dish, upright | 90 | no | Keeps a lowest_point>=0.005 height check as CORE. It is a weak "on the dish" proxy; the dish distance is the only real placement check. |
| caryx__EM1-0378 | camera in bowl, face up | 100 | no | |
| caryx__EM1-1368 | 5 scraps in dustpan, dustpan set on table | 100 | no | Uses NEEDS_MEASURE count and `on`. |
| caryx__EM1-1361 | scrap in dustpan, dustpan on table | 100 | no | |
| caryx__EM1-0357 | camera on plate, lens up | 100 | no | |
| caryx__EM1-0699 | lid unscrewed, lid on the table beside the jar | 85 | no | The "beside" distance is demoted to DETAIL. Rule 6 allows this because `lid_rest_area` covers the placement. |
| caryx__EM1-1362 | paper in dustpan, dustpan on table | 100 | no | |
| caryx__EM1-0409 | camera in bowl, face up | 100 | no | |
| egoinfinity__24ec2953 | 12 tags snapped and in the box | 90 | no | Gates tag_body in the box plus the snap. Pins are DETAIL, which is reasonable. Items are named per index, not counted. |
| egoinfinity__3cf90ff9 | tie around card, card and tie in sleeve, 5 sleeves in box | 100 | no | Uses `encircles`. I could not confirm that `encircles` appears in released task.json vocabulary. |
| egoinfinity__17877abc | 30 clips counted into 3 tubs, 3 lids snapped, stacked in order on the right | 85 | no | Lid-snap checks have `holds_at_start:true` (a FLAG-N pattern). Both the right-zone check and the height check gate the stack. |
| egoinfinity__49c4b4d9 | 10 clips in the tub, lid closed, tub on the right | 100 | no | |
| egoinfinity__073134bf | 11 keys snapped | 100 | no | |
| egoinfinity__54e41b59 | paper in tray 1, new toner seated, old toner out, tray closed, door closed | 60 | **YES** | The rewrite writes `joint_closed` with joint names `tray_1` and `front_door`. `tray_1` is not in the scene files; the tray joints appear as `lower_tray_N_slide`. The scene text says only "passive tray/doors". These should be NEEDS_NAME. The old-toner removal is demoted to DETAIL, though "replace" arguably gates it. |
| egoinfinity__11ce18cd | rice in the pan, mug back on the table | 75 | no | Gates mug-empty at the start. Mug height has `holds_at_start:true`. Pouring twice is PROCESS, which is correct. |
| egoinfinity__58def560 | 3 tissues in the dustpan, dustpan and broom on the table | 100 | no | |
| egoinfinity__3f607527 | any 3 sunglasses on the upper lane | 100 | no | |
| egoinfinity__16a5a5c9 | 10 sunglasses folded and in the tray | 100 | no | |

## Totals
- **Mean CORE agreement: about 93%.**
- **CRITICAL flags: 1** (egoinfinity__54e41b59, invented joint names).
- No modelled main outcome is missing from CORE, and no not-modelled effect gates. The 54e41b59 flag applies only because its tray and door names are invented.

## Top 3 disagreement patterns
1. **Closure by a state alone.** Screw or snap states gate without geometry (0745), and some `holds_at_start:true` mechanism or settle checks gate (17877, 11ce, 58def). Fix: keep the mated-pose distance as CORE with any closure state, and demote or drop any CORE check that holds at start unless it qualifies a failing change-check on the same object.
2. **Invented names under NEEDS_MEASURE.** The rewrite writes plausible joint or region names, e.g. `tray_1`. Fix: grep every name in task.json, scene.py and manifest.json. If it is not found, write `NEEDS_NAME:<what>` and list the scene for human attention.
3. **Named-per-item instead of counted, plus redundant duplicate CORE for one meaning.** Examples are 24ec, 17877 (zone and height both gating the stack) and 0310 (lowest_point). Fix: use one CORE count per interchangeable group and one per meaning, and move the extras to DETAIL.
