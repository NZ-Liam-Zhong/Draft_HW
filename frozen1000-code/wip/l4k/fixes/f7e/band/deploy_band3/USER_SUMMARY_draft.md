Rubber bands and closed loops (draft; numbers to finalize after the remaining pool runs)
Closed elastic loops (rubber bands, tag cords) were exported slack and, where they wrapped around an object,
the contact between the band and that object was switched off (the exporter mistook "wraps around" for "threaded
through"). Now a band that was stretched in the real scene is exported with that stretch, a band keeps touching the
objects it wraps (only cords really passing through a hole are still exempt), and every closed loop is tagged as a
measurable "band" mechanism. In a 16-card bundle test the band now holds the end card against a pull of 0.07-0.08 N
(before: 0.03 N, about the card's own weight). On the affected scenes Level 1 results are unchanged
(1873b5fd 11/11, 347354e9 21/21, 8752272d 289/289, d0f27295 30/30, 8b05e381 2/8 as before), and scenes without
closed loops export byte-identically.
