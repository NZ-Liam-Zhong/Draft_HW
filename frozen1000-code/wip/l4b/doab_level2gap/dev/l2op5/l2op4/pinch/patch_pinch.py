# L2g 2026-11-14: edge_pinch on thin parts. P.grip returns 0 ("nothing") for contact widths < 1.5 mm and
# Gripper.holding() needs > 4 mm, so a 1 mm membrane pinched at its edge was always discarded ("no edge pinch with
# room for the lower pad", 019fea70 g1). Thin grip: same no-creep algorithm, minimum contact width from the part's
# thickness; held = contact width kept and (when lifting) the part rose with the jaws. Rejection reasons counted.
import sys
p = sys.argv[1]; s = open(p).read()
def rep(old, new):
    global s
    assert s.count(old) == 1, old[:80]; s = s.replace(old, new)
rep('''        tried = 0
        cands = self._pinch_pts(n) if "/Deformables/" in path else P._pinch_candidates(self.world, path)
        for tcp, qq, w_open, th, u in cands:
            tried += 1
            if tried > 400:
                break
            if not (P._clear(self.world, tcp, qq, w_open, (path,)) and P._clear(self.world, tcp, qq, 0.0, (), palm_only=True)
                    and P._clear(self.world, tcp, qq, th + 0.002, (path,))):
                continue
            pre = P._add(tcp, P._mul(u, 0.05))
            if not P._sweep_clear(self.world, pre, qq, tcp, qq, w_open, (path,)):
                continue
            gr.open(width=w_open, wait=0.3)
            if not P._travel(gr, self.world, pre, qq, w_open, (path,)):
                continue
            gr.move_to(tcp, qq, speed=0.02)
            if not P.grip(gr, self.world, force=float(force)):
                gr.open(width=w_open, wait=0.3)
                gr.move_to(pre, qq, speed=0.03)
                continue
            z0 = self.world.pose(n)[0][2]
            if lift:
                self._safe_move(gr, (0.0, 0.0, float(lift)), speed=0.02, steps=(1.0, 0.75, 0.5))
                self.world.wait(0.3)
            dz = self.world.pose(n)[0][2] - z0
            return {"held": bool(gr.holding()), "width": round(gr.width(), 4), "lift_dz": round(dz, 4)}
        raise OpFailure("grasp", f"{n}: no edge pinch with room for the lower pad ({tried} edge poses tried)")''',
'''        tried = 0
        why = {"clear": 0, "sweep": 0, "travel": 0, "grip": 0}
        cands = self._pinch_pts(n) if "/Deformables/" in path else P._pinch_candidates(self.world, path)
        for tcp, qq, w_open, th, u in cands:
            tried += 1
            if tried > 400:
                break
            if not (P._clear(self.world, tcp, qq, w_open, (path,)) and P._clear(self.world, tcp, qq, 0.0, (), palm_only=True)
                    and P._clear(self.world, tcp, qq, th + 0.002, (path,))):
                why["clear"] += 1
                continue
            pre = P._add(tcp, P._mul(u, 0.05))
            if not P._sweep_clear(self.world, pre, qq, tcp, qq, w_open, (path,)):
                why["sweep"] += 1
                continue
            gr.open(width=w_open, wait=0.3)
            if not P._travel(gr, self.world, pre, qq, w_open, (path,)):
                why["travel"] += 1
                continue
            gr.move_to(tcp, qq, speed=0.02)
            min_w = max(0.0004, 0.5 * float(th))     # a thin part: contact width ~ its thickness, not >= 1.5 mm
            wc = self._thin_grip(gr, float(force), min_w)
            if not wc:
                why["grip"] += 1
                gr.open(width=w_open, wait=0.3)
                gr.move_to(pre, qq, speed=0.03)
                continue
            z0 = self.world.pose(n)[0][2]
            if lift:
                self._safe_move(gr, (0.0, 0.0, float(lift)), speed=0.02, steps=(1.0, 0.75, 0.5))
                self.world.wait(0.3)
            dz = self.world.pose(n)[0][2] - z0
            held = gr.width() >= min_w and (not lift or dz > 0.5 * float(lift))
            return {"held": bool(held), "width": round(gr.width(), 4), "contact_width": round(wc, 5),
                    "min_width": round(min_w, 5), "lift_dz": round(dz, 4)}
        raise OpFailure("grasp", f"{n}: no edge pinch with room for the lower pad ({tried} edge poses tried; "
                                 f"rejected: {why})")

    def _thin_grip(self, gr, force, min_w, max_in=0.0005, timeout=0.6):
        """P.grip for a thin part: close at the normal ramp until the pads stop, then hold by position at contact
        width - 2*delta (no creep through the part). Contact below min_w = the pads met (nothing): 0."""
        G = sys.modules.get("gripper")
        world = self.world
        gr.close(force=force, wait=False)
        dt = world._s.dt
        cs = getattr(G, "CLOSE_SPEED", 0.05)
        prev, wc, slow = gr.width(), None, 0
        for i in range(int(timeout / dt)):
            world.step(1)
            w = gr.width()
            if i > 2 and prev - w < 0.3 * cs * dt * 2:
                slow += 1
                if slow >= 2:
                    wc = w
                    break
            else:
                slow = 0
            prev = w
        if wc is None or wc < min_w:
            gr.open(width=0.0, wait=0.05)
            return 0.0
        delta = min(force / getattr(G, "DRIVE_K", 2000.0), max_in, 0.25 * wc)
        gr.open(width=max(0.0, wc - 2 * delta), wait=0.25)
        return wc''')
open(p, "w").write(s)
