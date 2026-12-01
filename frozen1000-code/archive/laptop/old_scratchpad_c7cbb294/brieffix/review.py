from pathlib import Path
NAS = Path('/mnt/nas/Finished_Scenes/rss')
SP = Path('/tmp/claude-1001/-/c7cbb294-f4ea-48b2-8784-be09b3873a5b/scratchpad')
R = [  # scene, host, class, reason
 ('egoinfinity__GX011434_5bca1f79a34d', 'E (claude)', 'SOFTENED_RIGID',
  'molded_housing_1 (hard black molded plastic housing) built as rss.sponge soft foam block -> renders as a plain white slab; '
  'the housing stack and beige parts bin from the video are not visible in the comparison either. Housing and sprue must be rigid.'),
 ('egoinfinity__37473b916b03427b9f9b0a033a731312', 'E (claude)', 'SOFTENED_RIGID+SHAPE_MISMATCH',
  'hand_broom_bristles built as rss.sponge (soft foam block) -> white square block in place of the grey bristle brush head; '
  'crumpled_tissue built as a flat 5x7 rss.paper square instead of a crumpled wad.'),
 ('egoinfinity__d31767576e7c46a1a37d6686d76f4c76', 'E (claude)', 'SHAPE_MISMATCH',
  'tissue is a flat rss.paper square on the counter; the video shows a crumpled tissue wad. Broom, dustpan are plain boxes (no grey bristles).'),
 ('egoinfinity__b32cd410e9914b2bbe59bd3ad10e8e2c', 'E (claude)', 'SHAPE_MISMATCH',
  'green_towel built as one flat 0.22x0.28 m rss.sheet (scene.py says so itself); the video shows a bunched/crumpled terry hand towel. '
  'Chip fragments are flat orange tiles.'),
 ('egoinfinity__8435c2a298a249e292291837267632d8', 'E (claude)', 'SHAPE_MISMATCH',
  'the hang-tag pile is a few scattered flat cards on a plain surface; the video shows a dense heaped pile of black/white hang tags '
  'with strings inside a printed red sack flanked by white sacks. (White soft surfaces are the tiled renderer and not by themselves a defect.)'),
 ('egoinfinity__311adfe4959848cbb7e4526e8da8134a', 'E (claude)', 'SHAPE_MISMATCH',
  'central pile is ~40 scattered flat cards with no strings; video shows a dense mixed pile of tags with white strings, black logo tags, '
  'translucent strips and a tall stack of white tag cards on the right; tote/sacks not in view. Isaac passed only after repair softened 7 tags (relaxed tolerance).'),
 ('egoinfinity__Video_c3fe6b8131f0', 'E (claude)', 'OK (by soft/rigid and shape check)',
  'no rigid part made soft and the paper stack is correctly a flat stack; printer is a box approximation. Marked for review because the '
  'user rejected the Claude-built eval rebuilds as not matching the videos; needs a visual acceptance before it can replace the eval scene.'),
 ('egoinfinity__GX011303_e7fae0cef481', 'D (codex)', 'SOFTENED_RIGID',
  'cardboard_box_1 (strapped corrugated box, rigid in reality) is built as a ClothSpec soft mesh (carton.obj, card material). '
  'Visually close to the video, but the box must be a rigid body.'),
 ('egoinfinity__1b940a0fa16342f79b60d1a5be3b0eb8', 'D (codex)', 'SHAPE_MISMATCH',
  'red_plastic_bag is a flat square sheet on the mat; the video shows a bunched, billowing red bag. Phone-case piles are laid out as neat '
  'separate stacks rather than the overlapping piles of the video. Isaac round-trip exited 1 on the first try.'),
 ('egoinfinity__4e6cbab3efdd4532a63f81884eddeae3', 'D (codex)', 'SHAPE_MISMATCH',
  'tag pile is ~25 tags spread flat over the printed sheet; the video shows a dense heap of hundreds of black/white hang tags with strings '
  'inside the printed sack.'),
 ('egoinfinity__04e8f42b17a84c1db7a5d2df6c342c88', 'D (codex)', 'OK',
  'tags/label piles are soft paper, pile shape and printed sack match the video reasonably; no rigid part made soft.'),
]
rerun, nr = [], []
for sid, host, cls, why in R:
    if cls == 'OK':
        continue
    rerun.append(f"{sid}\t{host.split()[0]}\t{cls}: {why}")
    d = NAS / sid
    if d.is_dir():
        (d / 'NEEDS_REVIEW.md').write_text(f"""# NEEDS REVIEW ({sid})

Written 2026-11-07 (UTC) by the eval-rebuild brief fix review (user-approved). Nothing was deleted or changed in this folder.

- Built on: {host}
- Review class: **{cls}**
- Problem: {why}

Background: this eval rebuild was built from a brief that told the agent to make *every* object in the old EgoInfinity
packager's rigid_fallback list a soft body, including objects that are rigid in reality, and it did not ask for the video's
shapes (crumpled tissue, bunched towel). The user reviewed the Claude-built eval scenes and rejected them as not matching
the videos. The brief has been corrected (soft vs rigid split, shape/appearance matching).

Status: does NOT replace the eval scene. eval_status.py keeps the eval scene's own status and marks
rss_rebuild_state = needs_review until this rebuild is re-run or reviewed and accepted. Listed in
scratchpad/eval_rerun.txt; the operator decides whether to re-run.
""")
        nr.append(sid)
(SP / 'eval_rerun.txt').write_text('# scene_id\thost\treason (2026-11-07 review; operator decides re-runs)\n' + '\n'.join(rerun) + '\n')
print('NEEDS_REVIEW written:', len(nr)); print('\n'.join(nr))
