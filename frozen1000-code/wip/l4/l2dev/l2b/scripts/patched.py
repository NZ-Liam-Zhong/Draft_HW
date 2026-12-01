import runpy,sys
ns=runpy.run_path(sys.argv[1])
src=open(sys.argv[2]).read()
out=ns['apply'](src, ns['PLANNER'], 'planner_lib')
open(sys.argv[3],'w').write(out)
compile(out,'planner_patched','exec'); print('ok')
