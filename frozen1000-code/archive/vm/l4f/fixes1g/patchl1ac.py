import sys
s=open(sys.argv[1]).read()
old='''                    for b in [r for r in sc.rigid if r.startswith(scope)]:
                        bp, bq = sc.usd_pose(b)'''
assert s.count(old)==1
new='''                    for b in [r for r in sc.rigid if r.startswith(scope)]:
                        if b in (goal.get("poses") or {}):
                            continue  # fixer1ac TEST: a strip the goal poses explicitly stays where the goal puts it
                        bp, bq = sc.usd_pose(b)'''
open(sys.argv[2],"w").write(s.replace(old,new))
