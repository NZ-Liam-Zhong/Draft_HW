import sys
p = sys.argv[1]; s = open(p).read()
if "SUPERDEX_THREADS" not in s:
    old = "export RSS_CODEX_PROXY=http://127.0.0.1:18888 RSS_EXTERNAL_SANDBOX=1\n"
    new = old + ("# Thread caps (2026-11-05): the container has a 51-core quota but reports 208 cores; uncapped, each twin page\n"
                 "# made ~1,180 threads and 12 pages starved the CPU (agents ran 25 commands an hour). 4 per page.\n"
                 "export ROBOSIMSTUDIO_SUPERDEX_THREADS=4 OMP_NUM_THREADS=4 OPENBLAS_NUM_THREADS=4 MKL_NUM_THREADS=4 NUMBA_NUM_THREADS=4\n")
    assert s.count(old) == 1; s = s.replace(old, new, 1); open(p, "w").write(s)
print("ok")
