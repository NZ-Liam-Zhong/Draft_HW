# SPDX-License-Identifier: Apache-2.0
"""Minimal foam-stack probe (dev/foam). Parameters from the environment (all metres):
N pads of 019fe9aa's foam.npz (74x156x6 mm, one tet layer), centre pitch PITCH, material as the twin's
foam_material with contact_threshold THR, contact_smoothing SMOOTH, contact_padding PAD, sdf_resolution SDF,
contact_penalty PEN. SETTLE = settle_frames per pad."""
import os
from dataclasses import replace
from pathlib import Path
import robosimstudio as rss
from robosimstudio.specs import AssetSpec
from robosimstudio_materials.soft import sponge, FIRM_FOAM

E = os.environ.get
ASSET = E("FOAM_ASSET", "/home/rss/rss/dev/foam/scenes/019fe9aa/twin/assets/foam.npz")
N = int(E("N", "4")); PITCH = float(E("PITCH", ".0062"))
kw = dict(young=8e4, density=100., mass_damping=3.,
          contact_padding=float(E("PAD", ".0002")), contact_threshold=float(E("THR", ".0002")),
          contact_smoothing=float(E("SMOOTH", ".0002")), sdf_resolution=float(E("SDF", ".00075")))
if E("PEN"): kw["contact_penalty"] = float(E("PEN"))
if E("SDFPAD"): pass
mat = replace(FIRM_FOAM, **kw)
scene = rss.Scene(cell='bench_075', name='foam_stack_probe',
    physics=rss.TAPE_60HZ.with_backend("*", rss.backend("vbd", rigid_body_contact_buffer_size=1024, rigid_compliant_alm=True))
        .with_backend("soft", rss.backend("superdex", substeps=2, newton_iterations=8, linear_iterations=100)))
Z0 = float(E("Z0", ".004"))
for k in range(N):
    scene.add(sponge(name=f'pad_{k:02d}', asset=AssetSpec(path=ASSET), at=(0., 0., Z0 + k * PITCH),
                     material=mat, settle_frames=int(E("SETTLE", "40"))))
