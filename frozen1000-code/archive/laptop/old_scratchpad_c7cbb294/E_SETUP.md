# Machine E (RSS real2sim batch): setup 2026-11-06

3x RTX 4080 SUPER 32 GB, driver 595.91, 48-core cgroup, 503 GB RAM. Use it for builds, Isaac export + checks and
library development only. **Do not run creation jobs (Codex/Azure/Gemini) on E**: no agent credentials were copied here.

## Layout (same absolute paths as C, so the venv and scripts work unchanged)
| path | what | where it lives |
|---|---|---|
| user `rss`, uid/gid 1000 | same as C | |
| `/home/rss` | home | root disk; `.cache .nv .nvidia-omniverse .local/share/ov` -> `rss-home/agent-home/*` (local); `.nvm` -> shared/nvm |
| `/home/rss/rss` -> `/root/autodl-tmp/rss-home` | E's working tree: results, sources, attempts, trial, runner/{logs,scripts}, dev, diag | **E local disk** (NOT hosts/E on the shared disk) |
| `rss-home/isaac` -> `/root/autodl-tmp/isaac` | Isaac Sim 6.2.0 conda env (37 GB, 283,913 files), copied from C | E local disk, root-owned, used read-only |
| `rss-home/robosimstudio` -> `/root/autodl-fs/rss/shared/robosimstudio` | shared checkout, used in place (as on C) | shared disk |
| `rss-home/rss_real2sim_pipeline` -> `/root/autodl-fs/rss/shared/rss_real2sim_pipeline` | shared pipeline (runner.py, rss_isaac_export) | shared disk |
| `/opt/rss/venv` (= shared `robosimstudio/.venv` symlink) | RoboSimStudio venv copied from C (5.3 GB, 25,053 files); its python is `/autodl-fs/data/rss/uv-python/cpython-3.12.16` (shared) | E root disk |
| `/opt/rss/venv/lib/python3.12/site-packages/ovrtx/bin/cache` | shader cache, owned by rss (writable) | E root disk |

System changes: `chmod 701 /root` (so rss can reach /root/autodl-tmp, as on C); apt `libvulkan1 vulkan-tools rsync`.

## Renderer
E has **no NVIDIA Vulkan**: there is no /dev/nvidia-modeset, and vulkaninfo shows only llvmpipe. The path-traced
(RTX/ovrtx) renderer fails with "Failed to create OVRTX renderer". Use `ROBOSIMSTUDIO_RENDERER=tiled`, as on C;
the scripts below set it by default. Test: `~/rss/dev/render_test.sh tiled|default <gpu>`.

## Run (as rss: `su - rss`)
Keep twin folders on local disk, e.g. `~/rss/sources/<scene>/twin`, not in the shared checkout's
examples/live/twins. A twin outside the checkout runs its `./ctl` through `$PYTHON`, which the scripts set to the venv.

- Headless build + `./ctl check --steps 100` (the way runner.final_check does it):
  `~/rss/runner/build_check_e.sh ~/rss/sources/<scene>/twin <gpu> [port]` -> `<scene>/e_ctl_check.json`
- Isaac export + gates, exactly as `runner.isaac_export()` (settle 100, roundtrip, isaac_check, grain_check):
  `~/rss/runner/export_e.sh ~/rss/sources/<scene>/twin ~/rss/trial/<scene>/isaac <gpu> [settle]`
  -> `<out>/{validation,roundtrip,isaac_check,grain_check}.json`, logs in `<out>.logs/`
- Long jobs from the laptop:
  `ssh -f -n rss-e 'su - rss -c "nohup setsid bash <script> ... > log 2>&1 < /dev/null &"'`
- Raw commands: cwd `~/rss/robosimstudio`, env `CUDA_VISIBLE_DEVICES=N OMNI_KIT_ACCEPT_EULA=YES PXR_WORK_THREAD_LIMIT=1
  PYTHONPATH=~/rss/rss_real2sim_pipeline:~/rss/robosimstudio ROBOSIMSTUDIO_RENDERER=tiled`
  - `.venv/bin/python -m rss_isaac_export <twin> --out <out> --settle 100`
  - `.venv/bin/python -m rss_isaac_export.roundtrip <out>`
  - `~/rss/isaac/bin/python ~/rss/rss_real2sim_pipeline/rss_isaac_export/isaac_check.py <out> --gpu 0`
  - `~/rss/isaac/bin/python ~/rss/rss_real2sim_pipeline/rss_isaac_export/grain_check.py <out> --gpu 0`
- `~/rss/runner/` also holds copies of C's runner helper scripts. Many of them are C-specific (GPU numbers, exportd, the creation pilot): read one before you run it.

## Verified 2026-11-06 (caryx__EM1-0310, a copy of the NAS twin without run/)
- The venv imports robosimstudio, newton, superdex and ovrtx; warp sees 3 GPUs.
- Build + ctl check PASS (load 178 s, tiled renderer).
- Export took 18 s and roundtrip 87 s; isaac_check took 20 s and grain_check under 1 s. All four reported ok=True.
- max_rest_drift was 7.5038e-06 m, identical to the delivered isaac_check.json; all 17 of 17 bodies were measured.

## Shared-disk rule
/autodl-fs/data has a hard 200k-file quota that is shared with other projects. Keep E's files on E's local disk (50 GB, about 13 GB free).
To move a big tree, write it as ONE tar on the shared disk, unpack it locally, then delete the tar.
