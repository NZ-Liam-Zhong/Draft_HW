
## Mechanism primitives (use them)
For screws, nuts, snaps, hinges, drawers and buttons call the tested primitives in `~/rss/isaac_doab/level2/primitives.py`
(see "Primitives" in `level2/README.md`) instead of writing your own turning / pressing loops:
`import primitives as P` then e.g. `r = P.screw_out(g, world, "<screw mechanism>"); log(r)`. They take every parameter
from the manifest, keep the palm clear, and return `status` engaged / no_engage / stalled / needs_tool / guard:<reason>
with a reason. If one returns something other than engaged, log the result, report its reason in DOABILITY_L2OP.md and only
then try your own approach for that step. Use your own code for transport (pick and place) and for anything the
primitives do not cover.
