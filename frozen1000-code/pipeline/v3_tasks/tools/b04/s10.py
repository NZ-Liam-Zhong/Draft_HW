from hh import *
P='eval_1__'
UP=dict(upright=True,tilt_deg_max=25)
L=[
S(P+'da5f82daa1314fbaa437d8ad4eb8fbbd',core=[0,1],dropped=[2,3,4]),
S(P+'dcc7a2f51f444be6a6b4ea2982f89d4a',core=[0],detail=[2],dropped=[1]),
S(P+'e77b8baf86e146188f6bf05daa75271f',core=[cnt("part_1..part_7","yellow_bin_1 fourth compartment",2,**UP),cnt("part_1..part_7","yellow_bin_1 fifth compartment",5,**UP)],detail=list(range(14,21)),dropped=list(range(14)),notes="orig upright 0.6756 (~47 deg) -> 25 deg; one-at-a-time PROCESS"),
S(P+'f9e01332792d4791b3bd15b6daae2a26',core=[0],detail=[1,2],dropped=[3]),
S(P+'fe0a8759127e49c2adb759b6f993f1cf',core=[0,1],detail=[4],dropped=[2,3]),
S(P+'fe0df598f7cb497e98ee12a084b6902a',core=[0,1],detail=[3,4],dropped=[2]),
S(P+'ffde443b8de04300bf4b066aa5d5a547',core=[0],detail=[2],dropped=[1]),
S(P+'GX011449_cdd66942f7a2',core=[ck("NEEDS_MEASURE:count",">=",4,group="cardboard_box_1..4",on="conveyor_ramp")],detail=[1,3,5,7],dropped=[0,2,4,6],notes="boxes counted on ramp; one-at-a-time PROCESS (no measure)"),
S(P+'GX011579_402110b7df75',core=[ck("NEEDS_MEASURE:count",">=",2,group="strip_1,strip_2",on="machine_platen")],detail=[4,5,6,7,8,9,10,11],dropped=[0,1,2,3],notes="flush-against-back-guide = alignment DETAIL; checks 7-11 (asset prim paths) kept as DETAIL, meaning unclear"),
S('eval_2__0d3b710aee3549fdbae12dd42991c409',core=[0,1],detail=[2,3]),
S('eval_2__10a1be087d2441d3a8942b44cafa9fe0',core=[0],detail=[1,2]),
]
save('s10.json',L)
