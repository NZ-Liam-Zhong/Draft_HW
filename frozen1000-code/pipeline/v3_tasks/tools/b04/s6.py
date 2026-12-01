from hh import *
P='eval_1__'
NXT={"measure":"distance","args":{"a":"hand_broom_1","b":"dustpan_1"},"op":"<=","value":"NEEDS_VALUE:~one dustpan width","hold_s":1.0,"note":"'next to the dustpan'"}
L=[
S(P+'488fd3c1bdf048faa2c7e9c8957fc6f7',core=[0,2],detail=[1,5],process=[3]),
S(P+'4fa83479343b41f5938cd88a74d41c23',core=[ck("NEEDS_MEASURE:count",">=",7,group="chip_fragment_001..007",outside="table",fraction=0.9,note="bulk clear: >=90% of fragments")],dropped=list(range(7)),not_modelled=["crumb_residue"],notes="outside-region count; crumbs not modelled; sweeping = PROCESS tool-contact"),
S(P+'50d144c59d934d09ab1df68e10f601b4',core=[0,1],detail=[3],dropped=[2]),
S(P+'535f7809e01f43448f6ff90ecf687f8a',core=[cnt("tissue_1..4","dustpan_1",4,mode="soft: centroid + >=0.9 vertices"),6],detail=[4,5,7,8],dropped=[0,1,2,3]),
S(P+'568fcaea7541465e97eda800fa8e8967',core=[0,{"from":2,"args":{"b":"wall_outlet"},"value":0.04}],detail=[1,2,4],notes="instruction names no slot: any slot -> distance to wall_outlet; lower slot pinned = DETAIL"),
S(P+'56b5eda4b2a940fa80f0f59e87f2de0c',core=[0,2],detail=[4,5],dropped=[1,3]),
S(P+'5756b9474ae143af9ab30a5b55a8d61d',core=[0],detail=[2],dropped=[1]),
S(P+'61236527e2144abb8a795db340f63de2',core=[0],detail=[2],dropped=[1]),
S(P+'6222d7f1d70a4625a535435059f25a65',core=[0],detail=[2],dropped=[1]),
S(P+'6a56e9ab28b14b029c57a17ddff77969',core=[cnt("tissue_1..3","dustpan_1",3,mode="soft: centroid + >=0.9 vertices"),5,NXT],detail=[3,4,6],dropped=[0,1,2],notes="next-to threshold NEEDS_VALUE (one dustpan width)"),
S(P+'6be4e5b1519f41d989da09593740c336',core=[0,2],detail=[1,3],notes="right socket slot named"),
S(P+'6c1469c611c741659f7e08095b07cc5b',core=[0,1],detail=[3],dropped=[2]),
S(P+'6dc3280bd1e74eb99efaa67e5c96e0c0',core=[0],detail=[1],dropped=[2,3]),
S(P+'74fe261d173f4c3ba723090dad57a539',core=[0,2],detail=[1,3]),
]
save('s6.json',L)
