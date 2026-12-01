import sys, runpy
import robosimstudio.engines.superdex.bridge as BR
_t = BR.SuperdexBridge.tick; N = [0, 0]
def tick(self, state, dt):
    N[0] += 1
    if self.rig.teleport:
        N[1] += 1
        if N[1] <= 5 or N[0] % 100 == 0: print("TPDBG tick", N[0], "teleport, total", N[1], flush=True)
    return _t(self, state, dt)
BR.SuperdexBridge.tick = tick
sys.argv = sys.argv[1:]; runpy.run_path(sys.argv[0], run_name="__main__")
print("TPDBG ticks", N)
