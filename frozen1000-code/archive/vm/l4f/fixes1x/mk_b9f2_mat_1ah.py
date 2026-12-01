# mk_b9f2_mat.py SCENE MODE: MODE sf = 39fc7ea2 STOCK_FILM verbatim; sy = this twin's film with STOCK_FILM's shell_young only
import sys;p,mode=sys.argv[1:3];s=open(p).read()
old="""film = replace(CANVAS, thickness=0.0006, areal_density=0.12,
               shell_young=1.0e6, particle_radius=0.0025, friction=0.45)"""
assert s.count(old)==1, "film line changed"
if mode=="sf":
    new="""# fixer1ah (coordinator 2026-11-14, ruling 1 precedent of 39fc7ea2): the filled stock bags and the empty target bags are
# the same clear zip-lock bag (source t030/t065/t070: the empties are taken from the right-hand stack and the same bags,
# filled, stand in the left bin). Both use 39fc7ea2's STOCK_FILM (shell_young 1e7, thickness 1 mm, areal 0.3, particle
# radius 3.5 mm, friction 0.6) instead of the 1 MPa film, which cannot hold the source's lean in Isaac. Was:
# film = replace(CANVAS, thickness=0.0006, areal_density=0.12, shell_young=1.0e6, particle_radius=0.0025, friction=0.45)
film = replace(CANVAS, thickness=0.001, areal_density=0.3,
               shell_young=1.0e7, particle_radius=0.0035, friction=0.6)"""
else:
    new="""# fixer1ah (coordinator 2026-11-14, ruling 1 precedent of 39fc7ea2), stiffness-only variant: stock and target bags are the
# same clear zip-lock bag (source t030/t065/t070); both take STOCK_FILM's shell_young 1e7 (was 1e6), every other film value
# unchanged.
film = replace(CANVAS, thickness=0.0006, areal_density=0.12,
               shell_young=1.0e7, particle_radius=0.0025, friction=0.45)"""
s=s.replace(old,new); open(p,"w").write(s); print("ok",mode)
