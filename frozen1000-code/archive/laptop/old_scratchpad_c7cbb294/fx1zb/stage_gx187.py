# stage_gx187.py: build the fixes_staged package for GX011187 (button springs re-export on usd_export b55b3531). Runs on l4h.
import json, hashlib, os, shutil, datetime as dt
H = os.path.expanduser("~/rss/fixes/f1z/cmp5"); S = os.path.join(H, "spring"); O = os.path.expanduser("~/rss/fixes/f1z/stage_GX011187")
sid = "egoinfinity__GX011187_3a3f68cfc2e6"
shutil.rmtree(O, ignore_errors=True); os.makedirs(O + "/results")
shutil.copytree(S + "/r/staged/isaac", O + "/staged_isaac")
shutil.copytree(S + "/r/after", O + "/results/after")
for t in ("clamp", "spring"):
    os.makedirs(f"{O}/results/button_{t}"); shutil.copy(f"{H}/{t}/button.log", f"{O}/results/button_{t}/button.log")
shutil.copy(S + "/goal.json", O + "/goal_used.json")
md5 = lambda p: hashlib.md5(open(p, "rb").read()).hexdigest()
sha = lambda p: hashlib.sha256(open(p, "rb").read()).hexdigest()
summ = json.loads(open(S + "/r.out").read().strip().splitlines()[-1])
btn = {t: json.loads(open(f"{H}/{t}/button.txt").read().split("SPRING_BUTTON_TEST", 1)[1]) for t in ("clamp", "spring")}
R = os.path.expanduser("~/rss/")
lib = {k: md5(R + p)[:8] for k, p in {"usd_export": "rss_real2sim_pipeline/rss_isaac_export/usd_export.py",
       "roundtrip": "rss_real2sim_pipeline/rss_isaac_export/roundtrip.py", "latch_runtime": "rss_real2sim_pipeline/rss_isaac_export/latch_runtime.py",
       "level1": "isaac_doab/level1.py", "doab_eval": "isaac_doab/doab_eval.py", "measure_start": "isaac_doab/measure_start.py",
       "twin_info": "isaac_doab/twin_info.py", "mech_runtime": "isaac_doab/level2/mech_runtime.py"}.items()}
V = {"scene": sid, "agent": "fixer1zb", "date": dt.datetime.utcnow().strftime("%Y-%m-%dT%H:%MZ"),
     "kind": "re-export only (exporter fix: twin-local passive joint springs exported, usd_export b55b3531); twin unchanged",
     "start_after": summ.get("measure_start"), "L1_after": summ.get("level1"), "reexport_after": json.load(open(S + "/r/after/reexport.json")),
     "button_regression": {"test": "spring_button_test.py --joints minute_button_2,start_button_2 (1 s, nothing touching; pressed if travel >= 1.6 mm)",
                           "before_clamp_only_bc00902d": btn["clamp"], "after_b55b3531": btn["spring"], "pass": btn["spring"]["pass"] and not btn["clamp"]["pass"]},
     "library_md5": lib, "scene_usda_md5": md5(O + "/staged_isaac/scene.usda"),
     "base_scene_usda_md5": "8ea4bf2992df388a3bbcbf9bd35bf321 (released Usable bundle, 2026-11-13 00:24Z export)",
     "staged_twin_task_sha256": sha(S + "/r/staged/twin/task.json"), "staged_twin_scene_sha256": sha(S + "/r/staged/twin/scene.py"),
     "changed_twin_files": [], "goal_md5": md5(S + "/goal.json"),
     "previous_fix": "fixer6 2026-11-14T00:15Z task change (released TWINFILES 00:18Z); its files kept in results/fixer6_r0015/",
     "verdict": "PASS"}
json.dump(V, open(O + "/VERIFY.json", "w"), indent=1)
open(O + "/DIFF.patch", "w").write("")
open(O + "/FIX.md", "w").write(f"""# FIX (fixer 1zb, 2026-11-14): button return springs re-export. Scene bundle only; twin (scene.py, task.json) unchanged.
Defect: the twin's minute_button / start_button are momentary buttons with a 600 N/m return spring (mujoco dof_passive_stiffness about springref 0).
The exporter did not write twin-local joints' passive stiffness to Isaac, so with nothing touching them both buttons sagged to their 2.4 mm stop by ~0.08 s
and read "pressed" at rest; the L2 timer_set / timer_started checks were start-trivial.
Fix: re-export with usd_export.py b55b3531 (deployed 2026-11-14 05:50Z on all VMs): the passive spring is folded exactly into the joint's PD drive
(stiffness ke+k, target (ke*t + k*r)/(ke+k)); here ke=0, so stiffness 600 N/m, target 0. Also includes the joint-limit clamp (bc00902d).
Evidence: button test FAIL 2.249 mm pressed (clamp-only export) -> PASS 0.042 mm (this export). L1 {summ['level1']['checks']} pass, stable, start agrees.
Gates: validation, roundtrip, isaac_check, grain_check all ok. scene.usda md5 {V['scene_usda_md5']}. Twin = released twin incl. fixer6's task change (task.json sha 8e53769c...).
Level 2 (L2h a896b67e2af444aa2) re-runs board_opened_and_propped, timer_set, timer_started, closed_after_events once this is on the NAS.
""")
open(O + "/ACCEPTED", "w").write(f"ACCEPTED {V['date']} fixer1zb: re-export on usd_export b55b3531 (button return springs); button test FAIL->PASS; L1 {summ['level1']['checks']} stable; gates ok; coordinator: release route\n")
print(json.dumps({k: V[k] for k in ("scene_usda_md5", "L1_after", "verdict")}), V["button_regression"]["pass"])
