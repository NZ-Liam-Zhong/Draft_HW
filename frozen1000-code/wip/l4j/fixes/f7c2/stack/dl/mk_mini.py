# mk_mini.py BASE OUT R NI NJ : mini twin = work_surface + loose_half_a/_b only, card mesh NIxNJ cells per card, particle_radius R (m)
import sys, shutil, re, pathlib
base, out, R, ni, nj = sys.argv[1], sys.argv[2], sys.argv[3], int(sys.argv[4]), int(sys.argv[5])
shutil.rmtree(out, ignore_errors=True); shutil.copytree(base, out, ignore=shutil.ignore_patterns('run'))
g = pathlib.Path(out, 'geometry.py'); s = g.read_text()
s = s.replace("def cards_mesh(name, count=16, angle=68, pitch=0.0017):", "def cards_mesh(name, count=16, angle=68, pitch=0.0017, ni=3, nj=6):")
s = s.replace("for j in range(7):\n            for i in range(4):\n                u=i*.05/3", "for j in range(nj+1):\n            for i in range(ni+1):\n                u=i*.05/ni")
s = s.replace("vertices.append(((k*pitch if angle else 0)+u*math.cos(a), j*.10/6,", "vertices.append(((k*pitch if angle else 0)+u*math.cos(a), j*.10/nj,")
s = s.replace("for j in range(6):\n            for i in range(3):\n                v=base+j*4+i\n                faces.extend([(v,v+1,v+5),(v,v+5,v+4)])",
              "for j in range(nj):\n            for i in range(ni):\n                v=base+j*(ni+1)+i\n                faces.extend([(v,v+1,v+ni+2),(v,v+ni+2,v+ni+1)])")
assert s.count('ni') >= 6, 'geometry patch failed'
g.write_text(s)
sc = pathlib.Path(out, 'scene.py').read_text()
head = sc.split("bundle('white_bundle_1'")[0]
head = head.replace("scene.add(rss.robot('yam_bimanual'", "#scene.add(rss.robot('yam_bimanual'")
head = head.replace("def bundle(name,x,y,count=16,angle=68,pitch=.0017,bound=True):\n    path,v=cards_mesh(name,count,angle,pitch)",
  "def bundle(name,x,y,count=16,angle=68,pitch=.0017,bound=True,ni=3,nj=6,mat=None):\n    path,v=cards_mesh(name,count,angle,pitch,ni,nj)")
head = head.replace("material=card,color=(1,1,1),finish=Finish(roughness=.85,texture=str(Path('assets/tag_print_rotated.png')",
                    "material=mat or card,color=(1,1,1),finish=Finish(roughness=.85,texture=str(Path('assets/tag_print_rotated.png')")
assert 'mat or card' in head and 'ni,nj)' in head
head += "scene.add(rss.box(name='probe_block',half=(.01,.01,.01),at=(.25,-.15,.761)))\n"
head += f"loose_card=replace(card,particle_radius={R})\n"
head += f"bundle('loose_half_a',-.005,-.13,count=12,angle=0,pitch=.0017,bound=False,ni={ni},nj={nj},mat=loose_card)\n"
head += f"bundle('loose_half_b',.052,-.13,count=12,angle=0,pitch=.0017,bound=False,ni={ni},nj={nj},mat=loose_card)\n"
pathlib.Path(out, 'scene.py').write_text(head)
