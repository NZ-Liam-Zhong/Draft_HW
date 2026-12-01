"""mkvar.py: build the 'rods on MuJoCo' variants of the real scenes into /home/rss/rss/dev/cable/mj/<scene>/twin.
Each: copy the twin (rf/ = the failed retrofit, orig/ = the delivered scene), apply exact text edits, append lines."""
import shutil, sys
from pathlib import Path
D = Path("/home/rss/rss/dev/cable")
V = {
 "openaoe__raw_019fd4f6-25db-422b-85d3-6c34d2ccd4ef_seg_1": ("rf", [
   ("physics=rss.MUJOCO_500HZ.with_backend('rod',_soft).with_backend('paper',_soft)",
    "physics=rss.MUJOCO_500HZ.with_backend('paper',_soft)  # rods on MuJoCo with the parts (cable-solver coupling)")], []),
 "openaoe__raw_019fe064-01a1-419a-a58d-47644ac4e0ce_seg_1__t0068": ("rf", [
   ("    ('*',rss.backend('vbd',rigid_body_contact_buffer_size=2048))))",
    "    ('*',rss.backend('mujoco',enable_multiccd=True,nconmax=2048,njmax=2048))))  # rods on MuJoCo too")], []),
 "openaoe__raw_019fd4de-f012-4932-9118-43b18e95d500_seg_1__t0068": ("rf", [
   ("physics=rss.MUJOCO_500HZ.with_backend('rod',_soft).with_backend('stripped_lead',_soft).with_backend('paper',_soft)",
    "physics=rss.MUJOCO_500HZ.with_backend('paper',_soft)  # rods on MuJoCo with the parts")], []),
 "openaoe__raw_019fd9ec-2e3d-472f-bfa3-9a774c34e41e_seg_2__t0000": ("rf", [
   ("physics=rss.MUJOCO_500HZ.with_backend('rod',_soft).with_backend('cloth',_soft)",
    "physics=rss.MUJOCO_500HZ.with_backend('cloth',_soft)  # rods on MuJoCo with the parts")], []),
 "caryx__EM1-1076": ("orig", [
   ('''physics = replace(
    rss.GENERIC,
    collision=rss.CollisionSpec(
        contact_matching="sticky", contact_ke=1.0e5, contact_kd=20.0, rigid_gap=0.0002
    ),
)''', '''physics = rss.MUJOCO_500HZ  # the charger, its moulded cable and the plug in one MuJoCo island''')],
   ['scene.add(rss.plug("charger_outlet_plug", "charger", "target_socket_rear", break_force=12.0, state="unplugged",',
    '    mated=(0.0, 0.048, 0.0, 0.5, -0.5, -0.5, 0.5), insert_axis=(0.0, 1.0, 0.0)))']),
 "openaoe__raw_019ff39f-d699-4ded-93ef-5abe8925c213_seg_1": ("orig", [
   ("physics=rss.GENERIC.with_backend('*',rss.backend('vbd',rigid_body_contact_buffer_size=1024))",
    "physics=rss.MUJOCO_500HZ.with_backend('cloth',rss.backend('vbd',rigid_body_contact_buffer_size=1024))  # soldered leads, chassis and screws in one MuJoCo island")],
   ["for _i in range(1, 7):",
    "    scene.add(rss.screw(name=f'service_screw_{_i:02d}_joint', part=f'service_screw_{_i:02d}', into='amplifier_chassis',",
    "                        pitch=0.0005, thread_len=0.006, crack_torque=0.4))"]),
 "egoinfinity__ccc77899-835b-4ea8-b548-054a8e6cb075_4a75f61f3974": ("orig", [
   ("scene=rss.Scene(cell='void',name='smartwatch_charging',",
    "scene=rss.Scene(cell='void',name='smartwatch_charging',physics=rss.MUJOCO_500HZ.with_backend('cloth',rss.backend('vbd',rigid_body_contact_buffer_size=1024)).with_backend('soft',rss.backend('superdex',substeps=2)),")],
   ["for _t in ('1_2_1', '1_2_2', '1_2_3', '2_2_1', '2_2_2', '2_2_3'):",
    "    scene.add(rss.snap(name=f'seat_{_t}', a=f'charger_{_t}', b=f'loaded_watch_{_t}', break_force=2.0, state='snapped'))"]),

 "holoassist__z140-aug-16-22-gladom_disassemble": ("rf", [
   ('scene.add(rss.RodSpec(name="rack_cable",entity="gladom_room_cable",nodes=rack_nodes,radius=.0022,',
    'scene.add(rss.RodSpec(name="rack_cable",entity="gladom_room_cable",nodes=rack_nodes,radius=.0022,anchors=("end",),')], []),
}
V["anchor2__holoassist__z140-aug-16-22-gladom_disassemble"] = ("rf", [
   ('scene.add(rss.RodSpec(name="rack_cable",entity="gladom_room_cable",nodes=rack_nodes,radius=.0022,',
    'scene.add(rss.RodSpec(name="rack_cable",entity="gladom_room_cable",nodes=rack_nodes,radius=.0022,anchors=("start","end"),')], [])
V["noscrew__openaoe__raw_019ff39f-d699-4ded-93ef-5abe8925c213_seg_1"] = ("orig", V["openaoe__raw_019ff39f-d699-4ded-93ef-5abe8925c213_seg_1"][1], [])
only = sys.argv[1:]
for sc, (kind, edits, extra) in V.items():
    if only and sc not in only:
        continue
    src, dst = D / kind / sc.split("__", 1)[1] / "twin" if sc.split("__", 1)[0] in ("noscrew", "anchor2") else D / kind / sc / "twin", D / "mj" / sc / "twin"
    if dst.exists():
        shutil.rmtree(dst)
    shutil.copytree(src, dst, ignore=shutil.ignore_patterns("run"))
    p = dst / "scene.py"; s = p.read_text()
    for a, b in edits:
        assert s.count(a) == 1, (sc, a[:60], s.count(a))
        s = s.replace(a, b)
    if extra:
        s = s.rstrip("\n") + "\n# cable-solver coupling test: the mechanism the retrofit could not add\n" + "\n".join(extra) + "\n"
    p.write_text(s)
    print("variant", sc)
