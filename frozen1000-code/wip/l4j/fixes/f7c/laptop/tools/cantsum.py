import sys,json
for f in sys.argv[1:]:
    for d in json.load(open(f)):
        print(f.split('/')[-1], d["name"], "s", d["s"], "it", d.get("iters"), "hz", d.get("hz"), "Sb %.3g" % d["Sb"], "droop", d["droop_m"], "D %.3g" % d["D_meas"], "tgt %.3g" % (d["E"]*d["h"]**3/(12*(1-d["nu"]**2))), "coef %.3f" % d["coef"])
