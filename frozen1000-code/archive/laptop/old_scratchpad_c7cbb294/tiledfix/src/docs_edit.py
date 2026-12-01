from pathlib import Path
L = Path("/home/rss/rss/dev/tiled/lib/robosimstudio"); S = Path("/home/rss/rss/dev/tiled/stage/robosimstudio_materials")
def rep(p, old, new):
    t = p.read_text(); assert t.count(old) == 1, (p, old[:60], t.count(old)); p.write_text(t.replace(old, new))
rep(L/"core/render/finish.py", """**Only the path-traced backend honours a finish today.** The tiled tracer,
pyrender and pybullet keep drawing colour alone, which is why a finish never
changes a recorded observation; it changes the picture a person looks at. That
asymmetry is deliberate and documented rather than papered over: a policy
evaluated on tiled pixels sees exactly what it saw before this module existed.""",
"""**Only the path-traced backend honours a whole finish.** The tiled tracer
honours one part of it, on deformables only: a sheet, bag or soft block draws
its finish's diffuse texture (or else its colour), with the path tracer's UVs
(:mod:`robosimstudio.solvers.render.tiled_soft`). Rigid shapes on tiled, and
everything under pyrender and pybullet, keep drawing colour alone, so a finish
never changes a rigid pixel of a recorded observation; it changes the picture a
person looks at. That asymmetry is deliberate and documented rather than papered
over: a policy evaluated on tiled pixels sees the rigid world exactly as it did
before this module existed (its soft bodies stopped being white on 2026-11-07).""")
rep(L/"core/render/palette.py", """Only a chain of capsules actually receives this. A cloth is not a shape, so the tiled tracer
never looks up a colour for one and draws it white regardless, whatever a cloth
spec states. One small consolation of the
new value: at 0.88 the two backends disagree about a deformable by 0.12 rather
than by 0.08 of nothing, since tiled was going to draw 1.0 either way.""",
"""A cloth is not a shape, so Newton's tiled tracer never looks up a colour for one and drew it
white whatever its spec stated, until the tiled backend learned to repaint deformables in their
own colour (:mod:`robosimstudio.solvers.render.tiled_soft`, 2026-11-07).""")
rep(L/"solvers/render/__init__.py", """with, and ``tiled``, Newton's tiled ray tracer, which draws the colliders alone
and serves""", """with, and ``tiled``, Newton's tiled ray tracer, which draws the colliders and the
deformables (in their own colour and texture: :mod:`.tiled_soft`) and serves""")
rep(L/"solvers/render/__init__.py", """``tiled`` -- Newton's tiled ray tracer, colliders only -- stays""",
"""``tiled`` -- Newton's tiled ray tracer, colliders and deformables only -- stays""")
rep(S/"cloth.py", """        color: Display RGB in [0, 1]. The tiled ray tracer ignores it and draws deformables white.""",
"""        color: Display RGB in [0, 1]. Both renderers draw it; under a finish with a texture the
            texture replaces it, on the tiled ray tracer as on the path tracer.""")
print("docs edited")
