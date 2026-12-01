import sys
p=sys.argv[1]; s=open(p).read()
old1="""    scene.add(rss.body(name=f'screw_{i+1:02d}', asset=AssetSpec(path=str(A/'screw.obj'),material_colors=True,approximate='bounding_box'),"""
new1="""    # fixer3 2026-11-13: the two task screws get the shaft+head pair (a bounding box cannot pass the 3.6 mm bore)
    _col=dict(collision_paths=(str(A/'screw_shaft_collision.obj'),str(A/'screw_head_collision.obj'))) if i+1 in (4,5) else dict(approximate='bounding_box')
    scene.add(rss.body(name=f'screw_{i+1:02d}', asset=AssetSpec(path=str(A/'screw.obj'),material_colors=True,**_col),"""
old2="""                   at=(.0024,.005,.035),quat=_seated_quat,"""
new2="""                   at=(.0024,.004,.035),quat=_seated_quat,  # fixer3: 1 mm out, so its seated pose (travel .001 in) leaves the head on the plate face"""
for o,n in ((old1,new1),(old2,new2)):
    assert s.count(o)==1,o; s=s.replace(o,n)
open(p,"w").write(s); print("ok")
