from pathlib import Path
src=Path('run/make_assets.py').read_text();exec(src[:src.index('parts=shell();')])
p=[(box((.180,.080,.024),(0,0,.012)),(.61,.73,.56))]
obj('packet_contents',p)
for old in ROOT.glob('packet_contents_col_*.obj'):old.unlink()
proxy('packet_contents',[m for m,c in p])
