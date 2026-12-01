"""z095_build.py TWIN : MARIUS crossing as a half-lap (fixer2, 2026-11-13; coordinator-approved).
Assets: leg_frame_a.obj / leg_frame_b.obj (visual: A's crossbar centre keeps its lower half, B's its upper half) and
new crossbar collision boxes per frame (frame_lap_{a,b}_NN.obj) with real bores: centre bolt bore 7 mm square through
the lap, each end mount = 1.5 mm near wall with a 5.6 mm bore + an 11 mm head pocket above it (the frame is a tube:
the screw goes in through the far wall and bears on the near wall). Tube pieces unchanged. scene.py: frames use their
own mesh/proxies; screws, bolt, nut and spacers collide as components (CoACD for the concave ones); the nut seats
flush on B's lap (bolt z -0.0165: the 22 mm shank now passes 14 mm of laps)."""
import json, sys
from pathlib import Path
import numpy as np
T = Path(sys.argv[1]); A = T / "assets"
def box(lo, hi):
    (x0, y0, z0), (x1, y1, z1) = lo, hi
    v = [(x, y, z) for x in (x0, x1) for y in (y0, y1) for z in (z0, z1)]
    f = [(1, 2, 4, 3), (5, 7, 8, 6), (1, 5, 6, 2), (3, 4, 8, 7), (1, 3, 7, 5), (2, 6, 8, 4)]
    return "".join("v %.5f %.5f %.5f\n" % p for p in v) + "".join("f %d %d %d %d\n" % q for q in f)
Z0, ZM, Z1, YW = 0.033, 0.040, 0.047, 0.010
NW = 0.0345            # near wall top (1.5 mm)
def lap_boxes(half):   # half: "low" (A) or "high" (B) at the centre
    bx = []
    zc = (Z0, ZM) if half == "low" else (ZM, Z1)
    for s in (-1, 1):
        a, b = sorted((s * 0.0105, s * 0.1105)); bx.append(((a, -YW, Z0), (b, YW, Z1)))          # full bar
        a, b = sorted((s * 0.1215, s * 0.125)); bx.append(((a, -YW, Z0), (b, YW, Z1)))            # end stub
        c = s * 0.116; m0, m1 = c - 0.0055, c + 0.0055; r = 0.0028
        bx += [((m0, -YW, Z0), (c - r, YW, NW)), ((c + r, -YW, Z0), (m1, YW, NW)),                 # near wall, bore
               ((c - r, -YW, Z0), (c + r, -r, NW)), ((c - r, r, Z0), (c + r, YW, NW)),
               ((m0, -YW, NW), (m1, -0.0055, Z1)), ((m0, 0.0055, NW), (m1, YW, Z1))]               # head pocket sides
    r = 0.0035
    bx += [((-0.0105, -YW, zc[0]), (-r, YW, zc[1])), ((r, -YW, zc[0]), (0.0105, YW, zc[1])),
           ((-r, -YW, zc[0]), (r, -r, zc[1])), ((-r, r, zc[0]), (r, YW, zc[1]))]                   # centre lap, bolt bore
    return bx
man = json.loads((A / "manifest.json").read_text())
tubes = [p for p in man["leg_proxies"] if "frame_tube" in p]
for tag, half in (("a", "low"), ("b", "high")):
    names = []
    for i, (lo, hi) in enumerate(lap_boxes(half)):
        n = f"frame_lap_{tag}_{i:02d}.obj"; (A / n).write_text(box(lo, hi)); names.append("assets/" + n)
    man[f"leg_proxies_{tag}"] = tubes + names
    # visual: clamp the crossbar centre to its half
    out = []
    for line in (A / "leg_frame.obj").read_text().splitlines():
        if line.startswith("v "):
            p = line.split(); x, y, z = map(float, p[1:4])
            if abs(x) < 0.0105 and abs(y) <= 0.0102 and Z0 - 1e-4 <= z <= Z1 + 1e-4:
                z = min(z, ZM) if half == "low" else max(z, ZM)
                line = "v %.6f %.6f %.6f" % (x, y, z) + ("" if len(p) <= 4 else " " + " ".join(p[4:]))
        out.append(line)
    (A / f"leg_frame_{tag}.obj").write_text("\n".join(out) + "\n")
(A / "manifest.json").write_text(json.dumps(man, indent=1))
s = (T / "scene.py").read_text()
rep = [
 ("def asset(name,file,at,mass,color=None,proxies=(),quat=(0,0,0,1),approx=None,finish=SATIN,materials=False):",
  "def asset(name,file,at,mass,color=None,proxies=(),quat=(0,0,0,1),approx=None,finish=SATIN,materials=False,collider=None):"),
 ("    return scene.add(rss.body(name=name,asset=spec,at=at,quat=quat,mass=mass,color=color,\n                             friction=.72,ke=1.e5,kd=1.e3,finish=finish))",
  "    kw={'collider':collider} if collider else {}\n    return scene.add(rss.body(name=name,asset=spec,at=at,quat=quat,mass=mass,color=color,\n                             friction=.72,ke=1.e5,kd=1.e3,finish=finish,**kw))"),
 ("leg_frame_a=asset('leg_frame_a','leg_frame.obj',(-.20,.12,.7502),.62,WHITE,\n                  manifest['leg_proxies'],quat_xyz(math.pi/2))",
  "# Half-lap crossing (fixer2 2026-11-13): A keeps the lower half of its crossbar centre, B the upper half, so the\n# crossed frames sit at one height and all four ends reach their spacers (one shared mesh stacked B 14 mm high).\nleg_frame_a=asset('leg_frame_a','leg_frame_a.obj',(-.20,.12,.7502),.62,WHITE,\n                  manifest['leg_proxies_a'],quat_xyz(math.pi/2))"),
 ("leg_frame_b=asset('leg_frame_b','leg_frame.obj',(-.195,.12,.7706),.62,WHITE,\n                  manifest['leg_proxies'],quat_xyz(math.pi/2))",
  "leg_frame_b=asset('leg_frame_b','leg_frame_b.obj',(-.195,.12,.7706),.62,WHITE,\n                  manifest['leg_proxies_b'],quat_xyz(math.pi/2))"),
 ("    asset(f'seat_screw_{i}','seat_screw.obj',(x,y,.7444),.006,METAL,\n          quat=quat_xyz(0,math.pi/2,ang),approx='bounding_box',finish=METALLIC)",
  "    asset(f'seat_screw_{i}','seat_screw.obj',(x,y,.7444),.006,METAL,\n          quat=quat_xyz(0,math.pi/2,ang),collider='components',finish=METALLIC)  # head + shank, not one 8.8 mm box"),
 ("    asset(f'seat_spacer_{i}','spacer.obj',(x,y,.752),.003,WHITE,approx='convex_hull')",
  "    asset(f'seat_spacer_{i}','spacer.obj',(x,y,.752),.003,WHITE,collider='components')  # open bore (a hull sealed it)"),
 ("central_bolt=asset('central_bolt','central_bolt.obj',(.205,-.10,.7539),.009,METAL,\n                  quat=quat_xyz(0,math.pi/2,1.1),approx='bounding_box',finish=METALLIC)",
  "central_bolt=asset('central_bolt','central_bolt.obj',(.205,-.10,.7539),.009,METAL,\n                  quat=quat_xyz(0,math.pi/2,1.1),collider='components',finish=METALLIC)"),
 ("central_nut=asset('central_nut','central_nut.obj',(.205,-.17,.7505),.004,METAL,\n                 approx='convex_hull',finish=METALLIC)",
  "central_nut=asset('central_nut','central_nut.obj',(.205,-.17,.7505),.004,METAL,\n                 collider='components',finish=METALLIC)"),
 ("    state='loose', mated=(0., 0., -.0195, 0., 0., 0., 1.)))",
  "    state='loose', mated=(0., 0., -.0165, 0., 0., 0., 1.)))  # flush on B's lap: 14 mm of laps (fixer2)"),
]
for a, b in rep:
    assert a in s, a[:60]
    s = s.replace(a, b)
(T / "scene.py").write_text(s); print("built", len(lap_boxes("low")), "lap boxes per frame")
