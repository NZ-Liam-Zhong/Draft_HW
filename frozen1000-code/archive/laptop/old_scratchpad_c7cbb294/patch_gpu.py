import shutil
P = "/autodl-fs/data/rss/shared/rss_real2sim_pipeline/rss_isaac_export/"
HELP = ("# --gpu N is an index into the GPUs this process may already see (2026-11-06): the runner sets\n"
        "        # CUDA_VISIBLE_DEVICES to the job's GPU and passes --gpu 0; overwriting it with '0' put every\n"
        "        # Isaac check on physical GPU 0 (the C pilot's GPU). Only without a mask is N a physical GPU.\n")
for f, old, new in [
    ("isaac_check.py",
     '        os.environ["CUDA_VISIBLE_DEVICES"] = str(a.gpu)\n        config.update(active_cuda_gpus=[0], physics_gpu=0, multi_gpu=False)',
     '        ' + HELP + '        _vis = [x for x in os.environ.get("CUDA_VISIBLE_DEVICES", "").split(",") if x.strip()]\n'
     '        os.environ["CUDA_VISIBLE_DEVICES"] = _vis[a.gpu] if a.gpu < len(_vis) else str(a.gpu)\n'
     '        config.update(active_cuda_gpus=[0], physics_gpu=0, multi_gpu=False)'),
    ("grain_check.py",
     '    if a.gpu is not None:\n        os.environ["CUDA_VISIBLE_DEVICES"] = str(a.gpu)',
     '    if a.gpu is not None:\n        ' + HELP.replace("        #", "    #") +
     '        _vis = [x for x in os.environ.get("CUDA_VISIBLE_DEVICES", "").split(",") if x.strip()]\n'
     '        os.environ["CUDA_VISIBLE_DEVICES"] = _vis[a.gpu] if a.gpu < len(_vis) else str(a.gpu)')]:
    p = P + f; s = open(p).read(); assert s.count(old) == 1, f
    shutil.copy(p, p + ".bak_gpumask1106"); open(p, "w").write(s.replace(old, new)); print(f, "patched")
