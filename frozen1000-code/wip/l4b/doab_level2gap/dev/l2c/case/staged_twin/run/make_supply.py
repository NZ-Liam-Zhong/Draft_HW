from pathlib import Path
src=Path('run/make_assets.py').read_text();exec(src[:src.index('parts=shell();')])
p=[(box((.102,.080,.0015),(0,0,.00075)),(.73,.77,.70))]
for x in [-.0505,.0505]:p.append((box((.0013,.081,.026),(x,0,.014)),(.75,.80,.73)))
for y in [-.0395,.0395]:p.append((box((.101,.0013,.026),(0,y,.014)),(.75,.80,.73)))
rng=np.random.default_rng(9)
for i in range(30):
 x=-.041+i*.0028;y=rng.uniform(-.005,.005);z=.005+(i%3)*.004;ang=.18+rng.uniform(-.12,.12)
 m=cyl(.00065,.058,(x,y,z),axis=(math.sin(ang),math.cos(ang),0),n=8);p.append((m,(.65,.43,.20)))
 for side in [-1,1]:
  pos=(x+side*.031*math.sin(ang),y+side*.031*math.cos(ang),z)
  m=sphere(.0018,pos,(1,2.7,1));p.append((m,(.89,.88,.80)))
obj('swab_supply_box',p)
proxy('swab_supply_box',[box((.102,.080,.0015),(0,0,.00075))]+[box((.0013,.081,.026),(x,0,.014)) for x in [-.0505,.0505]]+[box((.101,.0013,.026),(0,y,.014)) for y in [-.0395,.0395]])
# a compressed, unseen stack keeps the wrapper's full packet shape
p=[(box((.126,.058,.021),(0,0,.0105)),(.77,.83,.69)),(box((.061,.036,.003),(-.036,0,.025)),(.67,.76,.58)),(box((.050,.026,.0015),(-.036,0,.027)),(.81,.86,.72))]
obj('packet_contents',p);proxy('packet_contents',[box((.126,.058,.021),(0,0,.0105)),box((.061,.036,.005),(-.036,0,.025))])
# procedural wrapper printing only, no reference pixels
im=Image.new('RGB',(1024,512),(153,192,151));d=ImageDraw.Draw(im)
for i in range(13):
 x=i*95-120;d.polygon([(x,0),(x+170,0),(x+290,512),(x+200,512)],fill=(175+(i%3)*5,207,169))
d.rounded_rectangle((330,150,700,370),radius=40,fill=(191,215,178),outline=(126,167,116),width=5)
d.text((765,390),'80',fill=(56,89,53),stroke_width=1)
im.save(ROOT/'packet_print.png')
print('supply assets generated')
