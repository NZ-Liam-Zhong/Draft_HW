# c06c7816 fix (goal only; fixer1x layout tweak, staged by fixer1ah 2026-11-14)
Row: eight wallets into eight mailers; L1 did not show a valid goal.
Cause (fixer1x): stacked mailers. mailer_02 (tilted 2.7 deg, wallet 30 mm along its normal) tented 33.5 mm under mailer_04 only 38 mm
above it; the tent reached wallet_04 (-1.81 mm).
Recorded layout tweak (minor, keeps intent): column B mailers 04/06/08 and their wallets raised 6 mm in the goal; packer clear_m 0.003
(cfg1x/<sid>.y6c.json, run y6c). Same items, same bags, same checks, thresholds unchanged; the upper mailers settle on the draped film.
Gate PASS (all tents clear). The earlier L1 0/8 wallet containments were an evaluator false negative (bag normal tilted 2-6.5 deg by the
sagging export-start mailer stack), fixed in Release M (bag support test on the plane of the bottom film under the item).
L1: standalone level1.py on the ACCEPTED film bundle film_reexport/out/<sid>/isaac scene.usda 07fbb805, twin unchanged, Release M
(level1 242f62f7, doab_eval 9187b244): PASS 16/16, stable.
