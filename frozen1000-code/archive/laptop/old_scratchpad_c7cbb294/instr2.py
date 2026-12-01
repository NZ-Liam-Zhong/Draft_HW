import sys
p=sys.argv[1]; s=open(p).read()
a="""    ok = sc.state == until
    return P._res(world, t0, "engaged" if ok else "stalled",
                  f"fingertip twist"""
b="""    ok = sc.state == until
    _l2g_log({"ev": "end", "t": world.t, "state": sc.state, "ang_deg": math.degrees(ang), "n": n, "states": states})
    if os.environ.get("L2G_EXIT_AFTER") == "1":
        sys.stdout.flush()
        os._exit(3)
    return P._res(world, t0, "engaged" if ok else "stalled",
                  f"fingertip twist"""
assert a in s; s=s.replace(a,b,1); open(p,'w').write(s); print('ok')
