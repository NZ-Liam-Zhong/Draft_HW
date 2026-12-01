import sys;p=sys.argv[1];s=open(p).read()
old="_TILT = math.radians(30.0)"
assert s.count(old)==1
s=s.replace(old,"""# fixer1ah variant r56: in Isaac the soft filled bags fold over wherever they stand above their support (30 deg: the
# back bags fold over the 64 mm rim, the front bags tip forward flat). Recline until the back bag top end rests on
# the rim: cos(tilt) = (rim - bottom) / length.
_TILT = math.acos((0.072 - 0.014) / 0.105)""")
open(p,"w").write(s);print("ok")
