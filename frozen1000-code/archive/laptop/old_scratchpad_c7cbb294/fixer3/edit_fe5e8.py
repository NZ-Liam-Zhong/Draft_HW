import sys
p=sys.argv[1]; s=open(p).read()
old="""    p=_old_ring(radius,inner,height,at,color,n)
    p=[(*part,False) for part in p]  # seventh field controls visibility only
"""
new="""    # fixer3 2026-11-13: the collider follows the skin's head recess (radius 2*inner over the top half; +0.2 mm
    # so a seated screw head's box corners, 4.8 mm, clear it): one full-height bore left no seated pose for the screw
    p=_old_ring(radius,inner,height/2,(at[0],at[1],at[2]-height/4),color,n)
    p+=_old_ring(radius,inner*2.0+.0002,height/2,(at[0],at[1],at[2]+height/4),color,n)
    p=[(*part,False) for part in p]  # seventh field controls visibility only
"""
assert s.count(old)==1; open(p,"w").write(s.replace(old,new)); print("ok")
