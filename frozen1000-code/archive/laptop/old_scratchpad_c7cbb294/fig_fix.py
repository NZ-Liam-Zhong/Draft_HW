import numpy as np
from PIL import Image, ImageDraw, ImageFont
SRC='/home/test/Desktop/GenBench-_Figure_1.png'
im=Image.open(SRC).convert('RGBA')
X=[123,472,820]; Y=[2361,2681]; TW,TH=330,300; R=24
old={(0,0):'runtime',(0,1):'openaoe',(0,2):'caryx',(1,0):'reka',(1,1):'holoassist',(1,2):'simreal'}
tiles={v:im.crop((X[c],Y[r],X[c]+TW,Y[r]+TH)) for (r,c),v in old.items()}
new=[('openaoe','OpenAOE','464'),('caryx','Caryx','197'),('holoassist','HoloAssist','154'),
     ('runtime','Runtime','142'),('reka','Reka','31'),('simreal','SimReal','3')]
bold=ImageFont.truetype('/usr/share/fonts/truetype/ubuntu/Ubuntu-B.ttf',42)
light=ImageFont.truetype('/usr/share/fonts/truetype/ubuntu/Ubuntu-L.ttf',42)
mask=Image.new('L',(TW,TH),0); ImageDraw.Draw(mask).rounded_rectangle([0,0,TW-1,TH-1],radius=R,fill=255)
# white background patch for each slot
out=im.copy()
for k,(key,name,cnt) in enumerate(new):
    r,c=divmod(k,3); t=tiles[key].copy()
    # erase the old label: replace the label rows with a mirrored, blurred copy of the picture just above them
    from PIL import ImageFilter
    L0=TH-100; src=t.crop((0,L0-100,TW,L0)).transpose(Image.FLIP_TOP_BOTTOM).filter(ImageFilter.GaussianBlur(6))
    fm=Image.new('L',(TW,100),255); fd=ImageDraw.Draw(fm)
    for y in range(40): fd.line([(0,y),(TW,y)],fill=int(255*y/40))
    t.paste(src,(0,L0),fm)
    # darken the bottom band (covers the old label) with a smooth gradient, like the original
    band=np.zeros((TH,TW),np.float32); y0=int(TH*0.45)
    for y in range(y0,TH): band[y,:]=0.86*((y-y0)/(TH-y0))**0.9
    arr=np.asarray(t).astype(np.float32); arr[...,:3]*= (1-band[...,None]); t=Image.fromarray(arr.clip(0,255).astype(np.uint8),'RGBA')
    d=ImageDraw.Draw(t); tx,ty=20,TH-74
    d.text((tx,ty),name,font=bold,fill=(255,255,255,255)); w=d.textlength(name+' ',font=bold)
    d.text((tx+w,ty),cnt,font=light,fill=(255,255,255,235))
    slot=Image.new('RGBA',(TW,TH),(255,255,255,255)); slot.paste(t,(0,0),mask)
    out.paste(slot,(X[c],Y[r]))
out.save('/home/test/Desktop/GenBench-_Figure_1_fixed.png')
out.crop((80,2110,1200,3060)).convert('RGB').save('fig_panel_fixed.png')
print('ok')
