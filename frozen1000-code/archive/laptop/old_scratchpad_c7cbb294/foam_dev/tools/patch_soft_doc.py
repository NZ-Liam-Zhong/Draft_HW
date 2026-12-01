import sys
p = sys.argv[1]; s = open(p).read()
old = '''            doc="Penalty onset distance when this body is the collider; None is the engine's 1 mm.",'''
new = '''            doc="Penalty onset distance when this body is the collider; None is the engine's 1 mm. On SuperDex a soft "
            "body's SDF ignores it: another deformable rests at or just inside this body's surface whatever it says "
            "(measured 2026-11-07, -1 to 4 mm), so it cannot hold a stack apart -- stack soft bodies in contact.",'''
assert s.count(old) == 1
s = s.replace(old, new)
old2 = '''        contact_padding: SuperDex ``penalty_threshold_extra_padding`` [m], an anti-tunnelling margin
            for fast colliders. It applies because a soft actor has no collider of its own.'''
new2 = '''        contact_padding: SuperDex ``penalty_threshold_extra_padding`` [m], an anti-tunnelling margin
            for fast colliders. It applies because a soft actor has no collider of its own. Neither it nor
            ``contact_threshold`` keeps two soft bodies apart: a soft collider's contact starts at its surface, and
            only ``contact_smoothing`` moves it, inward (the SuperDex bridge caps that at 0.1 mm for soft colliders).'''
assert s.count(old2) == 1
s = s.replace(old2, new2)
open(p, "w").write(s)
print("ok")
