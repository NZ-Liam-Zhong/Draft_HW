"""Contact sheet of the rendered pinch frames: python3 contact_sheet.py <screens dir> <frame tag> <out.png> [variants...]"""
import sys
from pathlib import Path

from PIL import Image, ImageDraw

root, tag, out = Path(sys.argv[1]), sys.argv[2], sys.argv[3]
names = sys.argv[4:] or sorted(p.name for p in root.iterdir() if p.is_dir())
tiles = []
for n in names:
    f = root / n / f"{tag}.png"
    if f.exists():
        im = Image.open(f).convert("RGB").resize((640, 360))
        ImageDraw.Draw(im).rectangle([0, 0, 260, 26], fill=(0, 0, 0))
        ImageDraw.Draw(im).text((6, 6), n, fill=(255, 255, 255))
        tiles.append(im)
cols = 3
rows = (len(tiles) + cols - 1) // cols
sheet = Image.new("RGB", (640 * cols, 360 * rows), (40, 40, 40))
for i, im in enumerate(tiles):
    sheet.paste(im, ((i % cols) * 640, (i // cols) * 360))
sheet.save(out)
print(out, len(tiles))
