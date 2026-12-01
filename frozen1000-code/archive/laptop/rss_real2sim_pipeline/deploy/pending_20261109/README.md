# Runner and prompt as deployed on 2026-11-09 (rebuilt locally during the AutoDL outage)

The live copies are on AutoDL's shared disk at /autodl-fs/data/rss/shared/rss_real2sim_pipeline/runner/.
These were rebuilt on the laptop in case that disk is lost.

- rebuilt/runner.py: the 2026-11-07 runner (rigidfix) plus patch_pagedown.py.
  - It writes twin/.page_port.
  - final_check records page_was_down.
- rebuilt/prompt.md: the 2026-11-07 prompt plus three edits:
  - the cable edits (scratchpad cable/deploy/apply_prompt.py);
  - the three lint rules (patch_prompts_3rules.py);
  - the crashed-page restart rule (patch_pagedown.py).
  - It was checked line by line against a prompt an agent actually received on 2026-11-09
    (NAS egoinfinity__GX011574_5ebbae78be99/logs/prompt_build.txt). The only differences are per-scene fields.
- rebuilt/prompt_mechanisms.md: the same cable and lint edits.
  - There is no rendered retrofit prompt to compare it against.
- Not here: the library patches (cable: scratchpad cable/patches/08,09) and the linter (scratchpad lint/src).
  Both are backed up in ~/rss_operator_backup_20261109/scratchpad/.

If the shared disk survives, use its copies and ignore these files.
