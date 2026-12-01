import sys, types, os
sys.modules.setdefault("pxr", types.ModuleType("pxr"))
sys.path.insert(0, sys.argv[1]); import level1 as l1
for k in ("DOAB_NO_WARM", "DOAB_POSE_MAP_TIMEOUT_S", "DOAB_POSE_MAP_RETRY_TIMEOUT_S"):
    os.environ.pop(k, None)
print("COLDTEST no flags: the warm worker may run it", "PASS" if not l1._cold_run() else "FAIL")
os.environ["DOAB_POSE_MAP_TIMEOUT_S"] = "2400"
print("COLDTEST a pose-map limit set for this run forces a cold run", "PASS" if l1._cold_run() else "FAIL")
os.environ.pop("DOAB_POSE_MAP_TIMEOUT_S"); os.environ["DOAB_NO_WARM"] = "1"
print("COLDTEST DOAB_NO_WARM forces a cold run", "PASS" if l1._cold_run() else "FAIL")
