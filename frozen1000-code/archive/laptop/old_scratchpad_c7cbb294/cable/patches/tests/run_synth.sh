#!/bin/bash
# run_synth.sh: the synthetic cable-on-host suite (tests/synth/scene.py), RSS probe (300 steps) per configuration,
# then Isaac export + gates for four of them. Run as rss on E from /home/rss/rss/dev/cable. ~15 min on 3 GPUs.
# Columns: tag gpu PHYS ATTACH POSE [MECH]; CABLE_HOST=mass,hx,hy,hz.
D=/home/rss/rss/dev/cable; cd $D
L=.02,.006,.06,.006; G=.02,.01,.01,.01
run() { CABLE_HOST=${H:-.3,.06,.04,.02} bash tests/synth.sh "$@"; }
( run T_m_table 0 mujoco none on_table; run T_m_onhost 0 mujoco none on_host; H=$L run T_m_under_light 0 mujoco none under_host
  run T_split_under_heavy 0 split none under_host ) &
( run T_m_under_heavy 1 mujoco none under_host; run T_m_lib 1 mujoco lib on_table; run T_m_weld 1 mujoco weld on_table
  H=$L run T_split_under_light 1 split none under_host; run T_s_weldrev 1 split weld_rev on_table ) &
( run T_m_weldrev 2 mujoco weld_rev on_table; run T_m_lib_mech 2 mujoco lib on_table 1; H=$G run T_m_hang_lib 2 mujoco lib hang
  H=$G run T_s_hang_lib 2 split lib hang; H=$G run T_g_hang_lib 2 generic lib hang ) &
wait
S=$D/synth; O=$D/out
( CABLE_PHYS=mujoco CABLE_ATTACH=lib CABLE_POSE=on_table CABLE_MECH=1 bash tests/exp.sh $S/T_m_lib_mech/twin $O/T_m_lib_mech/isaac 0 dev > $O/exp_T_m_lib_mech.log 2>&1 ) &
( CABLE_PHYS=mujoco CABLE_ATTACH=lib CABLE_POSE=hang CABLE_HOST=$G bash tests/exp.sh $S/T_m_hang_lib/twin $O/T_m_hang_lib/isaac 1 dev > $O/exp_T_m_hang_lib.log 2>&1 ) &
( CABLE_PHYS=mujoco CABLE_ATTACH=weld_rev CABLE_POSE=on_table bash tests/exp.sh $S/T_m_weldrev/twin $O/T_m_weldrev/isaac 2 dev > $O/exp_T_m_weldrev.log 2>&1
  CABLE_PHYS=mujoco CABLE_ATTACH=none CABLE_POSE=under_host CABLE_HOST=.3,.06,.04,.02 bash tests/exp.sh $S/T_m_under_heavy/twin $O/T_m_under_heavy/isaac 2 dev > $O/exp_T_m_under_heavy.log 2>&1 ) &
wait
/autodl-fs/data/rss/shared/robosimstudio/.venv/bin/python tests/summarize.py synth > $O/synth_summary.json
echo SYNTH_DONE
