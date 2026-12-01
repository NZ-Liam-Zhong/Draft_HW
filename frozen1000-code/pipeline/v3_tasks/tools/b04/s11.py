from hh import *
from ev import load
P='eval_1__'
UP=dict(upright=True,tilt_deg_max=25)
reg=load(P+'d0f2729536564397b44cf4f5f9d7b982')[0]['success']['checks'][2]['args']['b']
L=[
S(P+'d0f2729536564397b44cf4f5f9d7b982',core=[0,cnt("tag_stack_1_00..11",reg,12)],detail=[1,14,15,16]+list(range(18,30)),process=[17],dropped=list(range(2,14)),not_modelled=["band_tension","strings_tied_together"],notes="band encircles stack (CORE) + bundled stack onto left pile region (count of 12 tags); other bundled piles preserved DETAIL"),
S(P+'d315eaa1973c4f00874677c74f77555f',core=[0],detail=[2],dropped=[1]),
S(P+'d675bfcb7a2042f4a53ad81120774a4b',core=[0,2],detail=[1,3],notes="top receptacle slot named"),
S(P+'d7a1059019d84201b88324c72c0efb75',core=[cnt("impeller_part_1..12","yellow_tray compartment 1",3,**UP),cnt("impeller_part_1..12","yellow_tray compartment 2",5,**UP),cnt("impeller_part_1..12","yellow_tray compartment 3",4,**UP)],dropped=list(range(24))),
]
save('s11.json',L)
