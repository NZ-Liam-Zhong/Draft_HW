"""GenBench Figure 1 updated to the frozen 1,000-scene evaluation set (2026-11-11).
Input: ~/Desktop/GenBench-_Figure_1_fixed.png (tiles already relabelled). Output: ~/Desktop/GenBench-_Figure_1_frozen1000.png.
Numbers come from the frozen list (frozen-1000-20261110.json) joined with the scene records (see fig_data_frozen1000.json)."""
import json
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

SRC = '/home/test/Desktop/GenBench-_Figure_1_fixed.png'
OUT = '/home/test/Desktop/GenBench-_Figure_1_frozen1000.png'
FONT = 'fonts/Figtree.ttf'
DARK, GREY, PURPLE = (16, 24, 40), (71, 84, 103), (124, 58, 237)
im = Image.open(SRC).convert('RGBA')
A = np.asarray(im.convert('RGB')).astype(int)


def font(size, weight):
    f = ImageFont.truetype(FONT, size); f.set_variation_by_name(weight); return f


def fit(height, weight, probe='0'):
    """Font size whose digit height equals `height` px."""
    for s in range(10, 400):
        f = font(s, weight); b = f.getbbox(probe)
        if b[3] - b[1] >= height:
            return f
    return f


def erase(box, pad=4, color=(255, 255, 255, 255)):
    x0, y0, x1, y1 = box
    ImageDraw.Draw(im).rectangle([x0 - pad, y0 - pad, x1 + pad, y1 + pad], fill=color)


def draw_runs(x, base_y, runs):
    """runs: [(text, font, colour)], drawn left to right with a shared digit baseline."""
    d = ImageDraw.Draw(im)
    for text, f, col in runs:
        top = f.getbbox('0')[3]  # baseline offset of digits
        d.text((x, base_y - top), text, font=f, fill=col)
        x += d.textlength(text, font=f)
    return x


def text_rows(x0, y0, x1, y1, thr=200):
    a = A[y0:y1, x0:x1]; m = a.max(2) < thr; ys, xs = np.where(m)
    return (x0 + xs.min(), y0 + ys.min(), x0 + xs.max(), y0 + ys.max())


D = json.load(open('gallery/fig_data_frozen1000.json'))

# --- top band: big numbers (Figtree Black, digit height 85 px, baseline y=192) -----------------------------
big = fit(85, b'Black')
for box, txt in (((2685, 103, 2997, 204), D['scenes']), ((3149, 103, 3483, 204), D['hours']),
                 ((3584, 103, 3719, 204), D['families']), ((4298, 103, 4681, 204), D['checks'])):
    erase(box)
    draw_runs(box[0], 192, [(txt, big, DARK)])

# --- panel 1 subtitle -------------------------------------------------------------------------------------
sub_b, sub_r = fit(33, b'ExtraBold'), fit(33, b'Medium')
erase((128, 2280, 735, 2330))
draw_runs(128, 2316, [(D['sources'], sub_b, DARK), (' sources · median clip ', sub_r, GREY), (D['median'] + ' s', sub_b, DARK)])

# --- panel 2 subtitle -------------------------------------------------------------------------------------
erase((1304, 2280, 2150, 2330))
draw_runs(1304, 2316, [(D['actions'], sub_b, DARK), (' actions · ', sub_r, GREY), (D['objects'], sub_b, DARK),
                       (' objects · ', sub_r, GREY), (D['materials'], sub_b, DARK), (' materials', sub_r, GREY)])

# --- panel 2 bars: track x 1835..2200, rows centred on these y; numbers right-aligned at x=2321 -----------
rows = (2390, 2467, 2543, 2619, 2695, 2771, 2847)
full = im.crop((1835, rows[0] - 21, 2201, rows[0] + 21))  # the longest bar is full width: its gradient
track_col = tuple(A[rows[1], 2190]) + (255,)
num_f = fit(31, b'Black')
vals = D['family_counts']; vmax = max(vals)
for yc, v in zip(rows, vals):
    erase((1835, yc - 21, 2200, yc + 21), pad=0)
    track = Image.new('RGBA', (366, 42), (255, 255, 255, 255)); td = ImageDraw.Draw(track)
    td.rounded_rectangle([0, 1, 365, 40], radius=20, fill=track_col)
    w = max(42, int(round(366 * v / vmax)))
    bar = full.resize((w, 42), Image.LANCZOS)
    mask = Image.new('L', (w, 42), 0); ImageDraw.Draw(mask).rounded_rectangle([0, 1, w - 1, 40], radius=20, fill=255)
    track.paste(bar, (0, 0), mask)
    im.paste(track, (1835, yc - 21))
    erase((2235, yc - 22, 2330, yc + 22), pad=0)
    d = ImageDraw.Draw(im); t = str(v); tw = d.textlength(t, font=num_f)
    draw_runs(2321 - tw, yc + 15, [(t, num_f, DARK)])

# --- panel 2 row labels (order follows the counts; Arial-metric Liberation Sans, cap height 31 px, baseline yc+16) ---
if D.get('family_labels'):
    lab_f = None
    for sz in range(20, 80):
        f = ImageFont.truetype('/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf', sz); b = f.getbbox('P')
        if b[3] - b[1] >= 31:
            lab_f = f; break
    for yc, t in zip(rows, D['family_labels']):
        erase((1296, yc - 34, 1828, yc + 30), pad=0)
        draw_runs(1302, yc + 16, [(t, lab_f, (15, 23, 42))])

# --- panel 2 "+N more" lines --------------------------------------------------------------------------------
erase((1300, 2908, 2240, 3016))
x = draw_runs(1302, 2948, [(f"+{D['more']} more:", sub_b, PURPLE), (' ' + D['more_list'][0], sub_r, GREY)])
draw_runs(1302, 3004, [(D['more_list'][1], sub_r, GREY)])

# --- panel 4 chips: monospace numbers rebuilt from the figure's own digit glyphs ----------------------------
# chip number boxes (abs px) and their old strings, in reading order
CHIPS = [((3940, 2815, 4080, 2870), '4,890', 'containment'), ((4340, 2815, 4480, 2870), '2,785', 'mechanism'),
         ((3872, 2904, 4006, 2960), '1,897', 'distance'), ((4180, 2904, 4280, 2960), '522', 'joint'),
         ((4500, 2904, 4600, 2960), '327', 'upright')]
glyph, jobs = {}, []
for (x0, y0, x1, y1), old, key in CHIPS:
    a = A[y0:y1, x0:x1]; ink = (a[..., 2] > 180) & (a[..., 0] < 120)        # the blue digits
    cols = np.where(ink.any(0))[0]
    runs, s0 = [], cols[0]
    for c0, c1 in zip(cols[:-1], cols[1:]):
        if c1 != c0 + 1: runs.append((s0, c0)); s0 = c1
    runs.append((s0, cols[-1]))
    assert len(runs) == len(old), (old, len(runs))
    bg = tuple(A[y0 + 3, x0 + 3]) + (255,)
    rows = np.where(ink.any(1))[0]; gy0, gy1 = rows.min() - 2, rows.max() + 3
    centres = []
    for ch, (r0, r1) in zip(old, runs):
        g = im.crop((x0 + r0 - 2, y0 + gy0, x0 + r1 + 3, y0 + gy1))
        ga = np.asarray(g.convert('RGB')).astype(int)
        alpha = np.clip((bg[0] - ga[..., 0]) * 255 / max(1, bg[0] - 37), 0, 255).astype(np.uint8)  # how far from chip bg toward the blue
        glyph.setdefault(ch, (g, Image.fromarray(alpha, 'L')))
        centres.append(x0 + (r0 + r1) / 2)
    jobs.append(((x0 + cols[0] - 3, y0 + gy0, x0 + cols[-1] + 4, y0 + gy1), centres, y0 + gy0, key, bg))
for (ex0, ey0, ex1, ey1), centres, gy, key, bg in jobs:
    ImageDraw.Draw(im).rectangle([ex0, ey0, ex1, ey1], fill=bg)
    new = D['chips'][key]
    assert len(new) == len(centres), (key, new)
    for ch, c in zip(new, centres):
        g, m = glyph[ch]
        im.paste(g, (int(round(c - g.width / 2)), gy), m)
im.save(OUT)
print('saved', OUT)
