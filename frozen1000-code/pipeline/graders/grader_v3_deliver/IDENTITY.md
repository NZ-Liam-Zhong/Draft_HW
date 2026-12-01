# Identity proof (gv3 id1-id4, 12 released scenes, md5 = release table; live level1 e065b31a + doab_eval aae64bd7 vs dev 41aaeebb + 679a827c)
A=live, B=dev, A2=live again; dual = one live sim with dev doab_eval measuring the same state at all 41 samples.
```
egoinfinity__6899141aafdd41e298a1194e814aa69 AB_bytes=False AA2_bytes=False pass_vec_A=B=True A=A2=True verdict=True/True/True n_checks=22 dual=41x22 mism=0 err=0
egoinfinity__91ab9c2539bd46ebaf0843b5df371db AB_bytes=False AA2_bytes=False pass_vec_A=B=True A=A2=True verdict=True/True/True n_checks=18 dual=41x18 mism=0 err=0
egoinfinity__GX011526_83140aaf8abb           AB_bytes=True AA2_bytes=True pass_vec_A=B=True A=A2=True verdict=True/True/True n_checks=4 dual=41x4 mism=0 err=0
egoinfinity__45889e3c4f184b02a632ef3b4188d58 AB_bytes=True AA2_bytes=True pass_vec_A=B=True A=A2=True verdict=True/True/True n_checks=3 dual=41x3 mism=0 err=0
egoinfinity__7af68b325b2e4943b5fbde4eb70b8ec AB_bytes=True AA2_bytes=True pass_vec_A=B=True A=A2=True verdict=True/True/True n_checks=17 dual=41x17 mism=0 err=0
openaoe__raw_019fdeed-dc57-4d19-94d7-5a58184 AB_bytes=True AA2_bytes=True pass_vec_A=B=True A=A2=True verdict=True/True/True n_checks=9 dual=41x9 mism=0 err=0
caryx__EM1-0316                              AB_bytes=True AA2_bytes=True pass_vec_A=B=True A=A2=True verdict=True/True/True n_checks=2 dual=41x2 mism=0 err=0
egoinfinity__3f3b9721fe6c44d2a71d1e187b24583 AB_bytes=True AA2_bytes=False pass_vec_A=B=True A=A2=True verdict=True/True/True n_checks=7 dual=41x7 mism=0 err=0
egoinfinity__fcf71dbdd2ef4d87811873388324f9e AB_bytes=False AA2_bytes=False pass_vec_A=B=True A=A2=True verdict=True/True/True n_checks=10 dual=41x10 mism=0 err=0
caryx__EM1-0369                              AB_bytes=True AA2_bytes=True pass_vec_A=B=True A=A2=True verdict=True/True/True n_checks=2 dual=41x2 mism=0 err=0
egoinfinity__39fc7ea2ff37451cbf281fb23d3f42a AB_bytes=False AA2_bytes=False pass_vec_A=B=True A=A2=True verdict=True/True/True n_checks=115 dual=41x115 mism=0 err=0
egoinfinity__GX011176_b33677db29e3           AB_bytes=True AA2_bytes=True pass_vec_A=B=True A=A2=True verdict=True/True/True n_checks=8 dual=41x8 mism=0 err=0
```
Result: dual same-state mismatches 0 on 12/12 scenes (217 checks x 41 samples = 8897 check evaluations; 22+18+4+3+17+9+2+7+10+2+115+8). Verdict + per-check pass vectors A=B=A2 on 12/12. Bytes AB-identical on 8/12; the 4 others (bag/film scenes 6899141a, 91ab9c25, fcf71dbd, 39fc7ea2) also differ live-vs-live (A vs A2: deformable physics noise, 4th-decimal detail values), so their byte differences are the noise floor, not the code (3f3b9721: AB identical, A2 differs).

## Structural vs numeric diffs (pool/struct_cmp.py, added by the second gv3 run)
struct = non-numeric differences excluding the *_motion_after_settle ranking lists; numeric = differing numbers (max abs; the 2-4 are integer film-point counts).

| scene | AB struct / numeric (max abs) | AA2 struct / numeric (max abs) |
|---|---|---|
| egoinfinity__6899141aafdd41e298a1194e814aa69e | 0 / 69 (0.001) | 0 / 68 (0.002) |
| egoinfinity__91ab9c2539bd46ebaf0843b5df371dbd | 0 / 122 (2) | 0 / 149 (4) |
| egoinfinity__GX011526_83140aaf8abb | 0 / 0 (0) | 0 / 0 (0) |
| egoinfinity__45889e3c4f184b02a632ef3b4188d586 | 0 / 0 (0) | 0 / 0 (0) |
| egoinfinity__7af68b325b2e4943b5fbde4eb70b8ec1 | 0 / 0 (0) | 0 / 0 (0) |
| openaoe__raw_019fdeed-dc57-4d19-94d7-5a58184cfac5_seg_1__t0070 | 0 / 0 (0) | 0 / 0 (0) |
| caryx__EM1-0316 | 0 / 0 (0) | 0 / 0 (0) |
| egoinfinity__3f3b9721fe6c44d2a71d1e187b245839 | 0 / 0 (0) | 0 / 2 (1e-06) |
| egoinfinity__fcf71dbdd2ef4d87811873388324f9e9 | 0 / 101 (4) | 0 / 93 (2) |
| caryx__EM1-0369 | 0 / 0 (0) | 0 / 0 (0) |
| egoinfinity__39fc7ea2ff37451cbf281fb23d3f42a8 | 20 / 252 (0.00168) | 20 / 292 (0.0012) |
| egoinfinity__GX011176_b33677db29e3 | 0 / 0 (0) | 0 / 0 (0) |

39fc7: the 20 struct diffs are numbers printed inside a 'box' description string; same count live vs live.
