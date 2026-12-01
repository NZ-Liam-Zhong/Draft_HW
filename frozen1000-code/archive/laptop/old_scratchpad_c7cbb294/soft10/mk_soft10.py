"""soft10 rebuild-prep 2026-11-13: build m34 briefs for the 10 eval packages whose TASK objects were rigid stand-ins for
soft objects (user decision 2026-11-13: rebuild from clip in RSS, IDs kept, soft objects modelled soft).
Runs on the laptop (reads the copied task_definition.json files only) -> soft10_briefs.json (merged on l4k)."""
import json
from pathlib import Path

S = Path(__file__).resolve().parent
C = "00_READY/single_arm_workflows-2026-10-13/B_partial/wiping_cleaning/caryx/"
W = "00_READY/sample_2h_workflows/"

TISSUE = """- Every crumpled tissue / paper scrap is SOFT: a crumpled thin soft body (SuperDex soft body with a crumpled, lobed
  shape, very light, low stiffness) or a crumpled rss.paper / rss.sheet, whichever the library sweeps and contains
  stably. Never a rigid body, never a rigid fallback. Size, shape and weight from the clip (facial tissue: a few grams)."""

BROOM = """- The hand broom's BRISTLES are SOFT and attached to the handle: a bundle of `rss.rod` filaments (or a few rod tufts)
  each fixed at its root to the rigid broom head with `attach=(("start", "<broom head>"),)`, or a SuperDex soft-body
  bristle block joined to the rigid head (`rss.join` with the soft part; the library sees which side is soft). The
  bristles must bend when pushed along the surface and sweep the tissue(s); the handle/head stays rigid. Not a rigid
  stand-in. Keep the rod count modest (a sweeping tuft, not hundreds of strands) so the scene stays fast and stable.
  Rods with a rigid part stay on the same solver as that part (see the prompt's rod rules; do not split them)."""

RINGS = """- The 33 rings (as the earlier package: 10 black, 11 blue, 12 red; recount from the clip, and keep every one the clip
  shows): the clip file is "sorting bottle caps by color". DECIDE THEIR MATERIAL FROM THE CLIP and say what you saw in
  REPORT.md under "MATERIAL DECISION": if they are rubber/foam/soft (they squash or flex in the hand), model them as
  SOFT (SuperDex soft bodies). If they are hard plastic caps (they do not deform), model them as rigid hard-plastic
  bodies and say so plainly with the evidence (time stamps). The earlier package called them "foam/plastic" and made
  them rigid stand-ins without deciding; that is what this rebuild fixes."""

PADS = """- The seven molded pads (pad_1..pad_7, black-and-white or grey-and-white, contoured, with a cutout handle) are SOFT
  VOLUMES: SuperDex soft bodies (foam/fabric-covered foam: they flex and bend in the hand in the clip), with the
  cutout handle as a real opening. Never rigid stand-ins. The clip file is "folding fabric covers": look at whether
  they are foam pads with a fabric cover and say what you saw in REPORT.md.
- The green woven sack (sack_1) holding the pads is cloth (rss.sheet / bag film), open, as the clip shows; it is the
  source container and is not moved. The blue crate is a rigid open container with real walls and floor.
- Stacked soft pads need about 1 mm between them at the start and must settle stably (no interpenetration, no jitter)."""

TOWEL = """- The striped towel (towel_1) under the dustpan is CLOTH (rss.sheet), lying flat on the table as in the clip."""

COMMON = """SOFT TASK OBJECTS (user rule 2026-11-13: soft task objects are modelled SOFT, never as rigid fallbacks):
The earlier package built these soft objects as RIGID STAND-INS (rigid fallback). That is why it is rebuilt:
{objs}
They MUST be modelled soft with RSS's soft domains:
{blocks}
- If the library truly cannot represent one of them soft, say so plainly in REPORT.md under "SOFT NOT MODELLED" with
  the reason; never substitute a rigid body silently.

CHECKS (user rule: model every mechanism/material the task needs; no voter-only or dropped checks):
- task.json success MUST keep EVERY original success condition above as a measured check (containment / on-top /
  upright / released / distance as fits); only trivial threshold tweaks for soft bodies (a soft body's position is its
  node centroid; containment of a soft body may use its nodes). No condition dropped, none turned into a comment or a
  voter-only check. holds_at_start set on every check: the start must NOT already satisfy the task.
- Rest check: every soft body lies settled at the start (not hovering, not interpenetrating; ~1 mm between soft
  pieces); the goal state (soft objects in their destination, tools put down) must also hold at rest for 1.5 s.
  Run the Isaac try script before you finish: delivery checks the scene in Isaac."""


def mk(fid, cohort, src, kind_objs, blocks, window=None, extra=""):
    td = json.loads((S / "td" / fid / "task_definition.json").read_text())
    fin = "\n".join(f"- {x}" for x in td.get("original_final_success_conditions") or [])
    fail = "\n".join(f"- {x}" for x in (td.get("original_failure_conditions") or [])[:6]) or "- (none listed)"
    stages = "\n".join(f"- {s.get('action')}" for s in td.get("original_stages") or [])[:1500] or \
        "\n".join(f"- {e.get('time_s')} s: {e.get('observation')}" for e in (td.get("original_task_evidence") or [])
                  if isinstance(e, dict))[:1500]
    objs = []
    for k, v in (td.get("native_object_bindings") or {}).items():
        if v:
            objs.append(f"- {k}: {(v.get('source_description') or '')[:150]} ({v.get('source_physics_type') or '-'}"
                        f"{', static' if v.get('dynamic') is False else ''})")
    core = f"""PREVIOUS ATTEMPTS (benchmark rebuild, user decision 2026-11-13). This clip is benchmark scene {cohort}__{fid}.
It was built before by the older EgoInfinity packager; that package used RIGID stand-ins for the soft task objects, so
the task could not be tested with the real materials. You build it fresh as an RSS twin. The scene ID stays the same:
this is the SAME task.

THE TASK (keep it exactly; task.json "instruction" must be this sentence, unchanged):
{td.get('task')}

Original success conditions (ALL must be in task.json as measured checks; only trivial threshold tweaks allowed):
{fin}
{extra}
Original failure conditions:
{fail}

What the person does (original stages):
{stages}

{COMMON.format(objs=kind_objs, blocks=chr(10).join(blocks))}

Objects in the original task definition (build each as it really is; you may add what the clip shows):
{chr(10).join(objs)[:2000]}
{{WINDOW_NOTE}}"""
    e = {"frozen_scene_id": f"{cohort}__{fid}", "pkg": None, "kind": "soft", "task": td.get("task"), "source": src,
         "added_by": "soft10 rebuild-prep (rigid fallback for soft task objects; user decision 2026-11-13)",
         "brief_core": core}
    if window:
        e["window_s"] = window
    return e


SW = "sweeping"
out = {
    "2401e39859114669bfbbf23ba8108c09": mk("2401e39859114669bfbbf23ba8108c09", "eval_1", C + "EM1-1461.r3d",
        "- tissue_1..tissue_5 (crumpled tissues)\n- broom_1 (the hand broom: its bristles)", [TISSUE, BROOM]),
    "2995586ea7d4433388afed79d43503d5": mk("2995586ea7d4433388afed79d43503d5", "eval_1", C + "EM1-1502.r3d",
        "- crumpled_tissue_1..crumpled_tissue_3\n- the hand broom's bristle bundle (compliant_bristle_bundle)", [TISSUE, BROOM]),
    "6a55d63c76624e40af8963df00c058db": mk("6a55d63c76624e40af8963df00c058db", "eval_1", C + "EM1-1508.r3d",
        "- crumpled_tissue\n- (the hand broom's bristles: model them soft too, as below)", [TISSUE, BROOM]),
    "6ea801efd05f425c9cc214812aec6d45": mk("6ea801efd05f425c9cc214812aec6d45", "eval_1", C + "EM1-1498.r3d",
        "- hand_broom_1 bristles (the earlier package bound them rigid)\n- (the crumpled tissues: model them soft too)", [TISSUE, BROOM]),
    "86103c97131641ec8caf2cd2d58b427e": mk("86103c97131641ec8caf2cd2d58b427e", "eval_1",
        W + "25_sorting_bottle_caps_by_color/25_sorting_bottle_caps_by_color_01.mp4",
        "- all 33 rings (black_ring_001..010, blue_ring_001..011, red_ring_001..012)", [RINGS], window=[0.0, 39.25],
        extra="- EVERY ring is checked individually: each blue ring inside dest_bin_blue, each red ring inside dest_bin_red,\n"
              "  each black ring inside dest_bin_black (the earlier checks missed blue_ring_011, red_ring_011, red_ring_012:\n"
              "  every ring gets its check), and none left in the central mixed bin.\n"),
    "9c52c67308cd42889489eebdb7563dda": mk("9c52c67308cd42889489eebdb7563dda", "eval_1", C + "EM1-1445.r3d",
        "- hand_broom flexible bristles (the earlier package bound them rigid)\n- (the crumpled tissue: model it soft too)", [TISSUE, BROOM]),
    "a7e5fe5e97d7438ea8dd6a551b93a975": mk("a7e5fe5e97d7438ea8dd6a551b93a975", "eval_1", C + "EM1-1364.r3d",
        "- paper_scrap_1 (crumpled white tissue/paper scrap)\n- (the hand broom's bristles: model them soft too)", [TISSUE, BROOM]),
    "ca7775494bf64b1fa88ff5dbcebf0d3a": mk("ca7775494bf64b1fa88ff5dbcebf0d3a", "eval_1", C + "EM1-1333.r3d",
        "- tissue_1, tissue_2 (crumpled tissues)\n- broom_1 bristles\n- towel_1 (cloth, also a rigid stand-in before)", [TISSUE, BROOM, TOWEL]),
    "fe5f0e5ed62c40d9839b5d814c700572": mk("fe5f0e5ed62c40d9839b5d814c700572", "eval_1", C + "EM1-1514.r3d",
        "- broom_filaments (the hand broom's fanned bristles; bound rigid before)\n- (the crumpled tissues: model them soft too)", [TISSUE, BROOM]),
    "82bc321230714ff59cf3605e49e915be": mk("82bc321230714ff59cf3605e49e915be", "eval_4",
        W + "13_folding_fabric_covers/13_folding_fabric_covers_02.mp4",
        "- pad_1..pad_7 (molded foam pads)\n- sack_1 (green woven sack: cloth, also a rigid stand-in before)", [PADS], window=[0.0, 27.5],
        extra="- (pad_4 is the grey pad: placed in a separate part of crate_1 from the black stack, as the clip shows at 11.5 s.)\n"),
}
(S / "soft10_briefs.json").write_text(json.dumps(out, indent=1, ensure_ascii=False))
print(len(out), {k[:8]: len(v["brief_core"]) for k, v in out.items()})
