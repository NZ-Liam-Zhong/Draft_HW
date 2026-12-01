# Fidelity ledger

| object | scene.py names | present | count (video / scene) | shape matched | colour matched | notes |
|---|---|---|---|---|---|---|
| metal_bracket_001 | metal_bracket_001 | Y | 1 / 1 | Y | Y | Rigid two-hole stamped plate with raised strap; selected target. |
| metal_bracket_002 | metal_bracket_002 | Y | 1 / 1 | Y | Y | Rigid two-hole stamped plate with raised strap; selected target. |
| metal_bracket_003 | metal_bracket_003 | Y | 1 / 1 | Y | Y | Rigid two-hole stamped plate with raised strap; selected target. |
| metal_bracket_004 | metal_bracket_004 | Y | 1 / 1 | Y | Y | Rigid two-hole stamped plate with raised strap; selected target. |
| metal_bracket_005 | metal_bracket_005 | Y | 1 / 1 | Y | Y | Rigid two-hole stamped plate with raised strap; selected target. |
| metal_bracket_006 | metal_bracket_006 | Y | 1 / 1 | Y | Y | Rigid two-hole stamped plate with raised strap; selected target. |
| metal_bracket_007 | metal_bracket_007 | Y | 1 / 1 | Y | Y | Rigid two-hole stamped plate with raised strap; selected target. |
| metal_bracket_008 | metal_bracket_008 | Y | 1 / 1 | Y | Y | Rigid two-hole stamped plate with raised strap; selected target. |
| metal_bracket_009 | metal_bracket_009 | Y | 1 / 1 | Y | Y | Rigid two-hole stamped plate with raised strap; selected target. |
| metal_bracket_010 | metal_bracket_010 | Y | 1 / 1 | Y | Y | Rigid two-hole stamped plate with raised strap; selected target. |
| metal_bracket_011 | metal_bracket_011 | Y | 1 / 1 | Y | Y | Rigid two-hole stamped plate with raised strap; selected target. |
| metal_bracket_012 | metal_bracket_012 | Y | 1 / 1 | Y | Y | Rigid two-hole stamped plate with raised strap; selected target. |
| metal_bracket_013 | metal_bracket_013 | Y | 1 / 1 | Y | Y | Rigid two-hole stamped plate with raised strap; selected target. |
| metal_bracket_014 | metal_bracket_014 | Y | 1 / 1 | Y | Y | Rigid two-hole stamped plate with raised strap; selected target. |
| metal_bracket_015 | metal_bracket_015 | Y | 1 / 1 | Y | Y | Rigid two-hole stamped plate with raised strap; selected target. |
| metal_brackets (remaining pile) | metal_bracket_016 ... metal_bracket_060; bag_bracket_001 ... bag_bracket_012 | Y | ~55–85 / 57 | Y | Y | Count estimated under wrapping. Pile arrangement being refined; each part stays free and rigid. |
| pink_basket | pink_basket | Y | 1 / 1 | Y | Y | Rounded perforated rim and tapered lattice; rectangular shell colliders inside. |
| plastic_bag | plastic_bag | Y | 1 / 1 | N | N | Real open deformable bag, stays around contents; rim flatter and more opaque in RTX than reference. |
| workbench | workbench; bench_leg_0 ... bench_leg_3 | Y | 1 / 1 | Y | N | DURAPLEX print recreated procedurally; texture seams corrected in latest build, brown tone being judged. |
| clear individual wrappers | clear_wrapper_00 ... clear_wrapper_23 | Y | ~20–40 / 24 | Y | N | Separate crinkled sewn film sleeves; translucency renders too white. |
| flattened cartons | flat_carton_00 ... flat_carton_07 | Y | ~8 / 8 | N | Y | Separate flexible corrugated-card sheets; creases and flap outlines remain simplified. |
| blue pouches | blue_pouch_00 ... blue_pouch_02 | Y | ~3 / 3 | Y | N | Real flat sewn bags; cyan is too bright and printed ink hard to see. |
| orange scissors | scissors_handles; scissors_blades | Y | 1 / 1 | Y | Y | Open oval orange handles and crossed silver blades; untouched fixture. |
| packing tape rolls | tape_roll_0 ... tape_roll_1; tape_core_0 ... tape_core_1 | Y | 2 / 2 | Y | Y | Hollow amber and dark rolls with coloured paper cores; untouched. |
| open narrow carton | narrow_carton | Y | 1 / 1 | Y | Y | Open brown carton with outward flaps. |
| papers inside narrow carton | narrow_carton_contents_0 ... narrow_carton_contents_4 | Y | ~5 / 5 | Y | N | Five real paper sheets; tiny black printing omitted. |
| large shipping carton and inner boxes | shipping_carton; product_box_0 ... product_box_5 | Y | 1 + ~6 / 1 + 6 | Y | N | Open carton and pale green boxes; small printed graphics remain omitted. |
| white packing sheets | white_packing_sheet_0 ... white_packing_sheet_1 | Y | ~2 / 2 | Y | Y | Separate flexible sheets; coarse surface misses fine foam texture. |
| stool | stool_seat; stool_leg_0 ... stool_leg_3 | Y | 1 / 1 | Y | N | Round wood seat, four dark legs; woodgrain is simplified. |
| wire cart and cartons | wire_cart; cart_box_0 ... cart_box_7 | Y | 1 + ~8 / 1 + 8 | Y | N | Wire-grid basket and stacked boxes; printed labels simplified. |
| floor shipping cartons | floor_carton_0 ... floor_carton_2 | Y | ~3 / 3 | Y | N | Brown boxes; logos omitted. |
| floor packing scraps | floor_strip_00 ... floor_strip_27 | Y | ~25–40 / 28 | Y | Y | Independent curled flexible strips, count estimated. |
| yellow cut cords | yellow_cord_0 ... yellow_cord_1 | Y | 2 / 2 | Y | Y | Two free capsule-chain rods resting on floor, no anchors. |
| concrete floor | concrete_floor | Y | 1 / 1 | Y | N | Grey procedural mottling; cracks not yet recreated. |

## Known differences

- The transparent films look more opaque than in the clip; they remain deformable film with stated translucent finishes.
- The scene has all major object groups, but small printing, cardboard crease profiles and exact occluded counts remain approximations.
- Robot replaces the camera wearer and partly occludes the left packing supplies. No human geometry or robot routine is included.

### Compare round 1 — cmp_001_beside.png, cmp_001_look.png

Basket is too square, too low in the frame and lacks the rounded tapered rim. The bracket pile is too sparse in appearance; wrapping is absent. Bag collapses to a narrow white strip and spills contents: shape and rest are not matched. Camera is too oblique and shows too much of the robot; scene needs brighter neutral light. Background packing supplies remain missing.

### Compare round 2 — cmp_002_beside.png, cmp_002_look.png

The camera is closer to the overhead view, but basket is still 43 px right and 26 px low. Smooth bracket plates now show their holes; the stack is too orderly. The rest check passed (1.84 mm maximum), but the bag had migrated during construction and no longer enclosed the destination brackets. This is a fidelity failure being fixed, not accepted as success. Background remains to be imported.

### Compare round 3 — cmp_003_beside.png, cmp_003_look.png

Bag now remains around its existing contents, but its rim lies flatter and looks more opaque than the reference. Basket corners are now rounded. All major packing supplies, stool and wire cart are present. Source brackets still look too regularly stacked; next arrangement uses 30 per layer at varying angles. Worktop has a repeated texture seam, now replaced with an oversize crop of the generated pattern. Left scissors and printed pouches are partly obscured by the robot. Floor strips and yellow cords are being added.

### Compare round 4 — cmp_004_beside.png, cmp_004_look.png

Basket framing is 0.94x reference width, 1.02x height, offset 7 px right and 13 px high. Rim and pile are more faithful but packing remains too orderly. Worktop no longer has texture seams; its colour is still too light. Bag and sleeves remain visually too opaque. All observed object groups are present. The full rest check revealed floor pieces crossing the added robot pedestals; those initial overlaps are being corrected.
