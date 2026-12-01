import sys
p = sys.argv[1]
s = open(p).read()
old = s[s.index("# Existing packaged stock visible on the left"):s.index("# Stationary trays seen")]
new = """# Existing packaged stock visible on the left, distinct from the three targets.
# fixer1ag (coordinator ruling 2, b9f27076): the stock no longer lies flat (a recorded simplification). As in the
# source (t030/t065/t070) the filled stock bags stand mouth-up in the left bin, shingled in rows and leaning back
# on each other and on the bin back (+x) wall, 30 deg from vertical. Two rows of three (y = .16 / .30); the
# back bag of each row rests on the back-wall rim (its +x face meets the wall inner face at the rim height);
# each next bag is parallel, 12 mm (filled thickness + 2 mm) in front. Loops stand in the bag plane.
_TILT = math.radians(30.0)
_q = (0.0, -math.sin(math.pi/4 - _TILT/2), 0.0, math.cos(math.pi/4 - _TILT/2))   # local +x (mouth) -> (sin t, 0, cos t)
_ax = np.array([math.sin(_TILT), 0.0, math.cos(_TILT)])          # bottom -> mouth
_ny = np.array([0.0, 1.0, 0.0])
_nz = np.array([-math.cos(_TILT), 0.0, math.sin(_TILT)])         # bag face normal (local +z)
_L, _T, _ZB = 0.105, 0.010, 0.014                                # stock length, filled thickness, bottom edge height
_WALL_IN, _RIM = 0.26, 0.072                                     # left_bin back wall inner face x, rim height
_xb0 = _WALL_IN - (_RIM - _ZB) / math.cos(_TILT) * math.sin(_TILT) - 0.5 * _T * math.cos(_TILT)
_pitch = (_T + 0.002) / math.cos(_TILT)
_stock = [(_xb0 - k * _pitch, y) for y in (0.16, 0.30) for k in range(3)]
for i,(xb,y) in enumerate(_stock,1):
    name=f'stock_bag_{i}'
    c = np.array([xb, y, _ZB]) + 0.5 * _L * _ax
    scene.add(rss.bag(name=name,size=(0.105,0.095),cells=(14,12),
                      at=tuple(float(v) for v in c),quat=_q,lip=0.0075,lip_angle=0.1,
                      material=film,color=(0.94,0.97,1.0),opacity=0.23,finish=clear,
                      settle_frames=100,mass_damping=6.0))
    scene.add(rss.seal(f'stock_seal_{i}',name,state='closed',points=3,break_force=1.5))
    free_names.append(name)
    for j,(dx,dy) in enumerate([(-0.023,-0.023),(0.021,-0.018),(0.0,0.021)],1):
        p_ = c + dx * _ax + dy * _ny
        scene.add(band(name=f'stock_band_{i}_{j}', diameter=0.023, segments=12,
                       at=tuple(float(v) for v in p_), normal=tuple(float(v) for v in _nz),
                       material=rubber, color=colors[(i+j)%6],
                       skin=True, self_contact=True, skin_segments=4,
                       contact_gap=0.0002, contact_threshold=0.0002, contact_smoothing=0.0002,
                       allow_grasp_latch=False, filter_fingertip_scenery=False))
        free_names.append(f'stock_band_{i}_{j}')

"""
s = s.replace(old, new)
if "import math" not in s:
    s = "import math\n" + s if not s.startswith('"""') else s.replace('"""\n', '"""\nimport math\n', 1) if s.count('"""') else s
open(p, "w").write(s)
print("ok")
