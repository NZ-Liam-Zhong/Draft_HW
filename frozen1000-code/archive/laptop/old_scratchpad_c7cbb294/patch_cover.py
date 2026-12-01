import sys
p=sys.argv[1]; s=open(p).read()
old='''    txt = r["text"]; k = "clause: " + txt
'''
new='''    txt = r["text"]; k = "clause: " + txt
    l2 = [x for x in ((t.get("parse_corrections_fixer2") or {}).get("level2_clauses") or []) if x.get("text") == txt]   # fixer2f: coordinator-decided Level 2 (history/hold) clause
    if l2: cov[k] = "Level 2 clause (fixer2f parse correction): " + l2[0]["reason"]; continue
'''
assert s.count(old)==1; open(p,"w").write(s.replace(old,new)); print("patched")
