# G + ridden stand-in never gets deformable contact (hypothesis test only)
import sys, runpy
import robosimstudio.engines.superdex.bridge as BR
_c = BR.SuperdexBridge._contacts_of
def co(self, actor, world, enable):
    if enable and any(m.twin is actor or (m.parked is not None and m.actor is actor) for m in self.mirrors) or (enable and getattr(actor, "_f7c2_twin", False)):
        print("KLNC skip enable", flush=True); return
    return _c(self, actor, world, enable)
_s = BR.SuperdexBridge._settle_ridden
def sr(self, targets):
    for m in self.mirrors:
        if m.twin is not None:
            try: m.twin._f7c2_twin = True
            except Exception: pass
    return _s(self, targets)
BR.SuperdexBridge._contacts_of = co; BR.SuperdexBridge._settle_ridden = sr
sys.argv = sys.argv[1:]; runpy.run_path(sys.argv[0], run_name="__main__")
