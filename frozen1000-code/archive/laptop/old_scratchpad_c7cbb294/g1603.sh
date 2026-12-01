set -e
cd ~/rss/fixes/egoinfinity__GX011603_c4c0e498b527
python3 ../fixv.py report egoinfinity__GX011603_c4c0e498b527 >/dev/null
cat > FIX.md <<'MD'
GX011603 (punch press, channel strips): staged, NOT accepted. Three parts.
(1) Library extension (staged; _exporter/components_collider.diff; prototype _exporter/decomp_pkg): collider='components'. Each solid of the mesh, split by triangles joined across manifold edges, collides as its own convex hull, with a CoACD fallback for a concave solid. The channel strips (source_strip_01..10, active_strip) use it in scene.py, replacing 'aabb'. Built exactly: web, two rails and the centre rib as 4 pieces; rest drift 0.1 mm, the same as aabb. Newton's own 'coacd' gave 1 inflated hull (18.8 mm wide vs 14 mm), and the strips pushed each other off the rests. Re-exported: validation, Isaac check and grain pass (roundtrip false), and start agreement holds.
(2) Evaluator fix (staged; _exporter/doab_eval_history_near.diff): the minimum_while_near near test measured its distance with the ram check's -0.0225 as _cur_value. That switched it to slab-gap mode, so a strip sitting 2 mm from press_slot read 0.222 m and the ram check could never register.
(3) Threshold, PROPOSED for coordinator decision: joint_position(ram_slide) <= -0.0225 -> -0.0205. USD geometry with the strip on the die: web top .782, centre rib top .784, rails .786. The 4x4 mm punch tip (bottom .805 at ram 0) sits right over the 1.4 mm rib, with the die's 4 mm gap below it. Measured with the strip on the die and the evaluator fix: the ram rests on the strip at -0.0192 (shipped aabb) and -0.0210 (components). The author's -0.0225 assumes the tip reaches the web, which the rib prevents. -0.0205 keeps the author's 0.5 mm margin above contact. It needs (1) as well, since aabb stops at -0.019.
The staged task.json still has -0.0225 (not applied until decided).
MD
mkdir -p _pub; cp goal_swaponly.json _pub/; cp -r swaponly_hist_shipped swaponly_hist_staged _pub/ 2>/dev/null || true
G=gs://rss-frozen1000-sync/fixes_staged/egoinfinity__GX011603_c4c0e498b527
gsutil -q cp DIFF.patch FIX.md VERIFY.json $G/
gsutil -q cp staged/twin/scene.py $G/staged_twin/scene.py
gsutil -q -m rsync -r staged/isaac $G/staged_isaac
gsutil -q -m cp -r _pub $G/
X=gs://rss-frozen1000-sync/fixes_staged/_exporter
gsutil -q cp ../_exporter/components_collider.diff ../_exporter/doab_eval_history_near.diff $X/
gsutil ls $G | head
