# Soft-object defect (2026-11-06)

This scene passed the Isaac check under the old rule, which only failed soft pieces that DROPPED more than 50 mm. Under the corrected rule (a soft piece may not move more than 100 mm strict / 150 mm relaxed at rest), it fails: its soft piece `loose_tag_02` moves 425 mm in Isaac's 1.5 s rest check.
Do not use its Isaac export for soft-object tasks until it is re-fixed. The RoboSimStudio twin itself is unchanged. This note is removed when a fixed export is delivered.
