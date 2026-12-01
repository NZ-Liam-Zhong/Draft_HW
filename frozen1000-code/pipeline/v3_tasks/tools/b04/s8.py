from hh import *
P='eval_1__'
UP=dict(upright=True,tilt_deg_max=25)
L=[
S(P+'9a922be829c44e118f47d015544dad5a',core=[0,2],detail=[1],dropped=[3,4]),
S(P+'9abab3209e0242c291a7b5999744d88c',core=[0,{"from":2,"args":{"b":"outlet_slot_left_0"}}],detail=[1,3,2],notes="left socket named -> outlet_slot_left_0 (exists in manifest); orig wall_outlet distance DETAIL"),
S(P+'9e7e56f915c7454bae307c7f55c4489a',core=[cnt("black_part_1..black_part_8","yellow_bin_2 first compartment",5),cnt("black_part_1..black_part_8","yellow_bin_2 second compartment",3)],detail=[0],dropped=list(range(1,9)),
 notes="'stack' = in compartment; retrieve empty bin from right shelf has no check (implied); compartment regions are inside_first/second_compartment_of args"),
S(P+'9eb78310ca064d6c88d4f3e7d67cc07a',core=[0,1],detail=[2,3,4,5,6]),
S(P+'a176627b349448d986a061aa612e60ba',core=[ck("NEEDS_MEASURE:count",">=",6,group="chip_fragment_001..006",outside="table",fraction=0.9)],detail=list(range(6,19)),dropped=list(range(6)),
 notes="HUMAN: 'into hand/end-effector' ends with chips held; end-state = off table; floor/towel exclusions DETAIL"),
S(P+'a4d1df05148f4714928050899004f8b7',core=[0,1],detail=[4,5],dropped=[2,3]),
S(P+'a751cc7a83f6469eab0708bd99310ebc',core=[0,1],detail=[4],dropped=[2,3]),
S(P+'a76bc407851141188e385dbdc098d108',core=[0,{"from":2,"args":{"b":"outlet_slot_left_0"}}],detail=[1,3,2],notes="left socket named -> outlet_slot_left_0 (manifest)"),
S(P+'ae1ba99185eb49d1a0503b9f2d95299c',core=[ck("NEEDS_MEASURE:count",">=",4,group="scattered_logo_tag_001..004",on="logo_tag_stack"),ck("NEEDS_MEASURE:count",">=",8,group="scattered_blank_face_tag_001..008",on="rightmost_tag_stack"),ck("NEEDS_MEASURE:count",">=",12,group="all 12 tags",orientation="hang_slot_top",tilt_deg_max=30)],
 detail=[i for i in range(1,24,2)]+[i for i in range(25,48,2)],dropped=[i for i in range(0,24,2)]+[i for i in range(24,48,2)],notes="tags sorted by visible face onto 2 stacks (counted); hang-slot orientation named -> CORE count; face_up DETAIL; HUMAN: which tags are logo vs blank is by name"),
S(P+'b646bcb9783e46a495a89cfa5e4ceeb3',core=[cnt("part_1..part_6","yellow_tray leftmost compartment",6,**UP)],detail=list(range(6,18)),dropped=list(range(6)),notes="row alignment/tight upright DETAIL; one-at-a-time PROCESS"),
S(P+'b786b02b7140455399d4c08c0adf72cb',core=[0,1,cnt("plastic_part_2..3","yellow_bin_2 leftmost compartment",2)],detail=[4,6],dropped=[2,3,5],core_missing="part_1 'rightmost compartment' of bin_1 not separately named (containment in bin only)",notes="bin_2 retrieval implied"),
S(P+'bc88601b9d214c30af69c9da6462cf73',core=[0,1],detail=[4],dropped=[2,3]),
]
save('s8.json',L)
