from hh import *
from ev import load
P='eval_1__'
reg=load(P+'8752272df3db47fc9b4b738500f72b23')[0]['success']['checks'][0]['args']['b']
UP=dict(upright=True,tilt_deg_max=25)
L=[
S(P+'7514e0c57496471990e1e710a030e20c',core=[0],detail=[2],dropped=[1]),
S(P+'7a27c4321cc5422f9dbbcb629c97dceb',core=[0],detail=[1,2],dropped=[3]),
S(P+'7b2a89199d3a45ef816765bb3b37e63d',core=[cnt("part_1..part_7","yellow_bin_tray first compartment",4,**UP),cnt("part_1..part_7","yellow_bin_tray second compartment",3,**UP)],dropped=list(range(14)),
 notes="compartment regions are the inside_first/second_compartment args of the orig checks; parts interchangeable; one-at-a-time PROCESS (no measure)"),
S(P+'7ef6ee907b5d436ca9f98a8e27ea339d',core=[cnt("part_1..part_6","yellow_bin middle compartment",4,**UP),cnt("part_1..part_6","yellow_bin fourth compartment",2,**UP)],dropped=list(range(12)),notes="orig upright tolerance 0.6428 (~50 deg) tightened to 25 deg per table"),
S(P+'842483a2751448829f6538342f8ae238',core=[0,2],detail=[1,3],notes="lower socket named"),
S(P+'85ef5a7dc3f34f38a1b0b93fe6f44d7b',core=[0],detail=[1,2,3]),
S(P+'8686c06e095f4c538500aa9e933d195c',core=[ck("NEEDS_MEASURE:count",">=",2,group="tag_1..tag_10",on="left_tag_stack_1"),ck("NEEDS_MEASURE:count",">=",8,group="tag_1..tag_10",on="center_tag_stack_1"),20],
 detail=[i for i in range(1,20,2)],dropped=[i for i in range(0,20,2)],notes="tags interchangeable: counted; height supports DETAIL; one-at-a-time PROCESS (no measure)"),
S(P+'8752272df3db47fc9b4b738500f72b23',core=[cnt("loose_black_tag_00..22",reg,23),288],detail=list(range(23,58))+list(range(58,214))+list(range(214,250))+[250,251,252],dropped=list(range(0,23))+list(range(253,288)),
 not_modelled=["band_tension"],notes="stack region count + band encircles; per-tag distances/preserved tags (white_label/bundled) DETAIL; speeds -> settle rule; 'aligned' DETAIL"),
S(P+'89871d57bd354d3d9b49e240e5799bf4',core=[0,1],detail=[3],dropped=[2]),
S(P+'89ab691d73424bc8b8e69c85ae974187',core=[0,2],detail=[4,5],dropped=[1,3]),
S(P+'913adc0e20f2494eacb88f1d03613b00',core=[0,1],detail=[4],dropped=[2,3]),
S(P+'93721b0e12f84290b436cc8a55f2c06a',core=[0,2],detail=[1,3]),
S(P+'95971454ace44cd981e880267e2986cc',core=[0],detail=[2],dropped=[1]),
S(P+'989f4202e90c4d1999a8fb484f200cbb',core=[0,1],dropped=[2,3]),
]
save('s7.json',L)
