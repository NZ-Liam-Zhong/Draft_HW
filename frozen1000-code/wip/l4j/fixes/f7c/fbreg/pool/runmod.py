# run a module as __main__ without putting cwd on sys.path (python -m prepends cwd, which shadowed the staged robosimstudio)
import runpy, sys
mod = sys.argv[1]; sys.argv = [mod] + sys.argv[2:]
runpy.run_module(mod, run_name='__main__', alter_sys=True)
