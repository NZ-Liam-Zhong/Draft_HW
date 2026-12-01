# palm_overhead_r: planner_lib aa1a08f1 on base 4cf66e0a (l2op pending), test toolkit l2tk_b9c5d859 (= l2op 45fea946 + this file)
## Cluster (overhead robot arm palm hits; FAIL on live 340c8a/23ca8515)
| group | result |
|---|---|
| 04293b g1 | strict |
| 2770f5 g0 | strict |
| 371bd3 g0 | strict |
| 8a3fd8 g0 | strict (baseline 340c8a: palm on robot arm) |
| cd304c g0 | strict |
| f817d1 g0 | strict (baseline 340c8a: palm on robot arm) |
| 2d0b67 g12 | strict |
| 595c1f g4 | FAIL no_grasp at first op, SAME on l2op 45fea946 alone (job l2a_rb2_595c1f_g4_45fea9) -> base, not this diff; strict on 340c8a + v1 |
| 690f84 g18, b55038 g0, d8e65c g1, EM1-0366 g0, 4452a8 g3 | infra (op_start probe / no twin), requeued as rh3_* |
| cd9cc2 g1 | pending |
## Controls (strict on live), same toolkit
| 16877b g0 | strict |  1e8670 g1 | strict |  4486ab g1 | strict |  4f9243 g0 | strict |  4f9243 g2 | strict |  595c1f g13 | strict |
| 595c1f g10, 8f13a9 g0 | pending |
Earlier rounds of the same logic on live base (v2 a5ad9105): oh1/oh3 cluster 16 strict, ctl1/v4c/v5c controls all strict except 833f6d g0 (chaotic 6 g part, also fails on base).
