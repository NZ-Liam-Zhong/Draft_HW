import json
info={"568fcaea7541465e97eda800fa8e8967":("power_adapter_cable_rope","up to 155 mm (20 segments over 20 mm)","it0 155 mm, it1 53 mm, it2 8 mm","the whole-rope key power_adapter_cable_rope (moved rigidly) is replaced by the 24 per-segment paths"),
 "842483a2751448829f6538342f8ae238":("power_adapter_cable","73 mm","it0 73 mm, it1 16 mm",""),
 "4638b554a98d447786f9e44b00ccb09b":("power_adapter_cable_rope","over 50 mm (seg_008 107 mm in this rerun)","it0 107 mm, it1 50 mm, it2 26 mm","the 24 seg_NNN name keys are replaced by their full paths")}
for F,(rope,before,its,extra) in info.items():
    s="eval_1__"+F; d=json.load(open(s+"/fx4c/vf/l1/level1_result.json")); w=d["worst_motion_after_settle"][0]
    first=open(s+"/out/doability/DOABILITY_L1.md").read().split("\n")[2][:300]
    t=f"""# {F} (rss rebuild {s}): fixer4c, 2026-11-13 (band-rope-cable)

Scene: unchanged (released rebuild). The fix is the goal state only.

## Why it failed before
L1 rerun 2026-11-13: NOT SHOWN. All {len(d['checks'])} checks passed and held, but the run was not stable. The free cable
({rope}, 24 segments) was hand-posed, and it kept settling after the 0.5 s settle: {before}, over the 50 mm rope
tolerance. L1 report: "{first}"

## Goal used (l1_ref/goal.json = fx4c/goal_fin.json)
- Start: the L1 agent's goal (out/doability/goal.json), unchanged for the adapter and the mechanisms.
- The cable's segment poses are replaced by where Isaac settles them, using fx4b_tools/relax.py (each pass runs a
  diagnostic copy of level1.py that only dumps poses, then copies the final segment poses into the goal).
  Passes: {its}; then one extra pass for margin.{(' Also, '+extra+'.') if extra else ''}
- Goal-pose tweak (minor, keeps intent): the cable rests in its own settled shape, not a hand-built one. The checks,
  thresholds, scene and mechanisms are unchanged.

## Verification (rss-fix-l4m; doab_eval f2e5e8bc, level1 ab0530a5, measure_start 842f1873)
- L1 (official level1.py): pass={d['pass']}, stable={d['stable']}, {sum(c['pass'] for c in d['checks'])}/{len(d['checks'])}, joint breaks {d.get('joint_breaks')}.
  Worst motion after settle {w['m']*1000:.1f} mm ({w['body'].rsplit('/',1)[1]}).
- Start: stable, every check agrees with holds_at_start.
"""
    open(s+"/FIX.md","w").write(t); print(F, d["pass"])
