# Soft objects fixed (2026-11-05, hand-reviewed)

Re-exported with the soft-object fix (Isaac now uses the cloth/foam/paper's real material). A small change to scene.py (8 lines: adjust.diff; the agent's account is the '## Isaac adjustment' section of twin/REPORT.md) makes it pass Isaac. Previous twin: twin.pre_adjust/.
Hand review: Soft-motion fix (2026-11-06), delivered automatically: its soft pieces moved more than the new 100 mm limit in Isaac; the agent raised the soft-contact distance and re-spaced the layers (see the diff). Automatic guard: passes Isaac strict under the new rule, no objects removed, no stiffness reduced.
Previous export: isaac.pre_softfix/.
