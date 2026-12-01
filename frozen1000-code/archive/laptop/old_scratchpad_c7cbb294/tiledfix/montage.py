import sys
from PIL import Image, ImageDraw
# montage.py out.png label1=img1 label2=img2 ... (one row)
out, items = sys.argv[1], [a.split("=",1) for a in sys.argv[2:]]
ims = [Image.open(p).convert("RGB") for _, p in items]
h = min(i.height for i in ims); ims = [i.resize((int(i.width*h/i.height), h)) for i in ims]
W = sum(i.width for i in ims); canvas = Image.new("RGB", (W, h+28), (255,255,255)); x=0; d=ImageDraw.Draw(canvas)
for (lab,_), im in zip(items, ims):
    canvas.paste(im, (x, 28)); d.text((x+6, 8), lab, fill=(0,0,0)); x += im.width
canvas.save(out)
