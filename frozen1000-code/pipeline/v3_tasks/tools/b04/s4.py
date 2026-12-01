from hh import *
P='eval_1__'
L=[
S(P+'0620b475aaf7430fa3159cd207313e77',core=[cnt("tissue_1..3","dustpan",3,mode="soft: centroid inside + >=0.9 vertices"),5],detail=[3,4,6,7],dropped=[0,1,2],notes="3 tissue containments -> count; broom back on table = footprint region; dustpan preserved/upright DETAIL"),
S(P+'08de7af01bc34bdaa46cb6bc0b5fe7b4',core=[cnt("part_1..part_6","yellow_bin_compartment_3",5),cnt("part_1..part_6","yellow_bin_compartment_4",1)],detail=[6,7,8,9,10],dropped=[0,1,2,3,4,5],notes="parts interchangeable: counted not named; row alignment DETAIL; one-at-a-time PROCESS (no measure)"),
S(P+'09b9eb3424e9498bba5d30a2be2f90e2',core=[0,1],detail=[2,3],notes="bottle upright named; bowl-on-table preservation DETAIL"),
S(P+'0a8734b471044db199b502995367ee52',core=[cnt("part_1..part_6","NEEDS_NAME:yellow tray compartment 1",4),cnt("part_1..part_6","NEEDS_NAME:yellow tray compartment 2",2)],detail=[0,1,3,8],dropped=[2,4,5,6,7,9],
 core_missing="per-compartment regions NEEDS_NAME (only whole yellow_bin_tray exists); fallback total cnt in yellow_bin_tray = 6",notes="HUMAN: compartment split needs region names"),
S(P+'0e4b68eb71d54302b98ad51141db9f58',core=[0,2],detail=[1,4],notes="plug state + mated distance; power not named; hands_clear -> settle rule"),
S(P+'0e6f96dd0cba47b4bb619578ae4fc415',core=[0,2],detail=[1,3]),
S(P+'112768bda8b341c286ca377317c917bd',core=[0,cnt("part_1..part_2","yellow_bin_1 fifth compartment",2),cnt("part_3..part_4","yellow_bin_2 leftmost compartment",2)],detail=[1],dropped=[2,3,4,5],notes="bin_2 retrieved off right shelf has no check (implied by parts in it); compartment regions are inside_* args of orig checks"),
S(P+'1187734f056046b2812aa8fd7b07605b',core=[0],detail=[1,2],notes="bowl preservation DETAIL"),
S(P+'12eb6859c4a04478acec85e5a03f1647',core=[0],detail=[1,2]),
S(P+'1a860e423b1a451ebe1a63d7fa4a5c82',core=[0,5],detail=[1,2,3,4,7,8],notes="any open socket; other adapters preserved DETAIL (unnamed)"),
]
save('s4.json',L)
