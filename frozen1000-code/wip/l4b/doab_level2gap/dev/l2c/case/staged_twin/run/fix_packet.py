from pathlib import Path
src=Path('run/make_assets.py').read_text();exec(src[:src.index('parts=shell();')])
p=[(box((.09,.03,.005),(0,0,.0085)),(.61,.73,.56)),(box((.14,.06,.010),(0,0,.016)),(.61,.73,.56)),(box((.12,.05,.006),(0,0,.024)),(.61,.73,.56))]
obj('packet_contents',p)
for old in ROOT.glob('packet_contents_col_*.obj'):old.unlink()
proxy('packet_contents',[m for m,c in p])
