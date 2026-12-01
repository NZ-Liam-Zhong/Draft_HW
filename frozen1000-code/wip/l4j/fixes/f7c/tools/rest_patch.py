"""fx7c: rest_patch.py IN OUT -- DECISION B hunk: restShapeDefault by default for SuperDex shells (RSS_SUPERDEX_SHELL_REST=0 opts out)."""
import sys
s = open(sys.argv[1]).read()
a = s.index('        if shell is not None and __import__("os").environ.get("RSS_SUPERDEX_SHELL_REST", "0") == "1":')
b = s.index('            rest_mode = "rest"\n            self.counts["cloth_superdex_rest_shape"] += 1\n', a)
new = '''        if shell is not None and __import__("os").environ.get("RSS_SUPERDEX_SHELL_REST", "1") != "0":
            # SuperDex's Koiter shell bends about its BUILT shape (rest curvature = the rest layout), so restShapeDefault is
            # its exact counterpart. With the calibrated (real) bending, PhysX's flat rest angles pry closed bags and
            # parcels open (bec580c8 rest puff 39-43 mm -> 2.4 mm; 6dd5c6df payload drift 390 -> 42 mm; b9f27076 bands
            # escaping the bags). PhysX takes a fold across +-180 deg by the short path (2-panel hinge, 140/160 deg rest
            # pushed to 175-200 deg: back to rest, tools/hinge.py), and ignores explicit restAdjTriPairs/restBendAngles
            # (110.4), so the default rest shape is the whole model. RSS_SUPERDEX_SHELL_REST=0: PhysX's flat angles.
'''
s = s[:a] + new + s[b:]
o = "its exact counterpart, restShapeDefault, is opt-in (RSS_SUPERDEX_SHELL_REST=1, see _surface_deformable)."
assert o in s
s = s.replace(o, "its exact counterpart, restShapeDefault, is written for them (RSS_SUPERDEX_SHELL_REST=0 opts out, see _surface_deformable).")
open(sys.argv[2], "w").write(s)
