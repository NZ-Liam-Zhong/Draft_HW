# IN-SIM PACKING routine (pack tool, 2026-11-29). Run by level2 (overlay with --pre-attach) as
#   level2.py --pre-attach pack_pins.py --routine pack_routine.py [--start-state pack_start.json], env PACK_PLAN=plan.json
# Built from the l2op object-level bag test (bag_routine.py v2.9 ff89b27d: pins, mouth open, wrench-servo item drive,
# film-layer retarget, close-before-release, body pin) and extended to: several items per bag (slots, deepest first),
# several bags, a packed bag carried to its destination by its pins, and a packed bag put into another bag.
# NO robot (the parked floating gripper never moves): this makes a GOAL STATE, it is not a doability proof.
# Per bag: open the mouth (bottom lip +6 mm on flat bags, top lip sized to the thickest item) -> per item: bring it in
# front of the mouth (single rigid bodies: pose write to the entry point; bodies with links/passengers: driven up/over/
# down), straight insert along the bag's inward axis to its slot by a force-capped wrench servo (|F| <= m(g+2) +
# E t 0.10 w = one film layer at 10 % strain), let go -> lips back down, 1 s -> [carry the closed bag by its pins to the
# base goal's place] -> release lips, 2 s, release the sealed end, 1 s. Then every pin is off, 1 s settle, and the whole
# scene state is written to <out>/final_state/ (poses + every film's points); pack.py turns it into a goal and settles it.
import json, math, os, sys, time
from pathlib import Path
import numpy as np
import carb
from pxr import Gf, UsdGeom, UsdUtils, PhysicsSchemaTools, UsdPhysics
from scipy.spatial.transform import Rotation as Rot
from scipy.sparse import coo_matrix as _coo
from scipy.sparse.csgraph import dijkstra as _dij


def _arg(k, d=None):
    v = sys.argv
    return v[v.index(k) + 1] if k in v and v.index(k) + 1 < len(v) else d


OUT = Path(_arg("--out", "."))
PLAN = json.loads(Path(os.environ["PACK_PLAN"]).read_text())
try:
    PINS = json.loads(Path(os.environ["PACK_PLAN"] + ".pins.json").read_text())
except Exception:  # noqa: BLE001
    PINS = {}
ST, DT = world._stage, world._s.dt
PXS = world._s.sim
MAN = getattr(world._s, "manifest", None) or {}
if not MAN:
    try:
        MAN = json.loads((Path(_arg("--bundle")) / "manifest.json").read_text())
    except Exception:  # noqa: BLE001
        MAN = {}


def _stage_id():
    try:
        import omni.usd
        ctx = omni.usd.get_context()
        if ctx.get_stage() is not None and ctx.get_stage().GetRootLayer() == ST.GetRootLayer():
            return ctx.get_stage_id()
    except Exception:  # noqa: BLE001
        pass
    return UsdUtils.StageCache.Get().Insert(ST).ToLongInt()


SID = _stage_id()
R = {"dt": DT, "events": [], "bags": {}, "items": {}}
T_W0 = time.time()


def ev(*m):
    s = " ".join(map(str, m)); R["events"].append(f"t={world.t:.3f} {s}"); log(s)


def Rz(th):
    c, s = math.cos(th), math.sin(th)
    return np.array([[c, -s, 0], [s, c, 0], [0, 0, 1.0]])


def qmul(a, b):
    ax, ay, az, aw = a; bx, by, bz, bw = b
    return (aw*bx + ax*bw + ay*bz - az*by, aw*by - ax*bz + ay*bw + az*bx, aw*bz + ax*by - ay*bx + az*bw, aw*bw - ax*bx - ay*by - az*bz)


def conj(q):
    return (-q[0], -q[1], -q[2], q[3])


def slerp(a, b, s):
    a, b = np.array(a, float), np.array(b, float)
    if a @ b < 0:
        b = -b
    d = min(1.0, float(a @ b)); th = math.acos(d)
    if th < 1e-6:
        return tuple(a)
    return tuple((math.sin((1 - s) * th) * a + math.sin(s * th) * b) / math.sin(th))


def bpose(path):
    tf = world._physx.get_rigidbody_transformation(path)
    if tf and tf.get("ret_val"):
        return np.array(tf["position"], float), tuple(map(float, tf["rotation"]))
    p, q = world.pose(path)
    return np.array(p, float), tuple(q)


def prim_pts(prim):
    m = UsdGeom.Xformable(prim).ComputeLocalToWorldTransform(0)
    M = np.array([[m[i][j] for j in range(4)] for i in range(4)])
    return np.asarray(prim.GetAttribute("points").Get(), float) @ M[:3, :3] + M[3, :3]


def _mass(path):
    try:
        v = UsdPhysics.MassAPI(ST.GetPrimAtPath(path)).GetMassAttr().Get()
        return float(v) if v and v > 0 else 0.05
    except Exception:  # noqa: BLE001
        return 0.05


_BBC = UsdGeom.BBoxCache(0, ["default", "render", "proxy", "guide"])


def link_corners_world(lp):
    pr = ST.GetPrimAtPath(lp)
    bb = _BBC.ComputeUntransformedBound(pr).ComputeAlignedRange()
    lo, hi = np.array(bb.GetMin(), float), np.array(bb.GetMax(), float)
    if not np.all(np.isfinite(lo)) or np.any(hi < lo):
        lo, hi = -np.full(3, 0.01), np.full(3, 0.01)
    m = UsdGeom.Xformable(pr).ComputeLocalToWorldTransform(0)
    sc = np.array([np.linalg.norm([m[i][j] for j in range(3)]) for i in range(3)])
    C = np.array([[x, y, z] for x in (lo[0], hi[0]) for y in (lo[1], hi[1]) for z in (lo[2], hi[2])]) * sc
    p, q = bpose(lp)
    return C @ Rot.from_quat(q).as_matrix().T + p


def link_points_world(lp):
    """mesh points of a rigid link (all Mesh descendants), world frame at the link's live PhysX pose"""
    pr = ST.GetPrimAtPath(lp)
    m = UsdGeom.Xformable(pr).ComputeLocalToWorldTransform(0)
    Mi = np.linalg.inv(np.array([[m[i][j] for j in range(4)] for i in range(4)]))
    out = []
    from pxr import Usd as _Usd
    for q_ in _Usd.PrimRange(pr):
        if q_.IsA(UsdGeom.Mesh) and q_.GetAttribute("points").Get() is not None and len(q_.GetAttribute("points").Get()):
            mm = UsdGeom.Xformable(q_).ComputeLocalToWorldTransform(0)
            Mm = np.array([[mm[i][j] for j in range(4)] for i in range(4)]) @ Mi     # mesh -> link (row vectors), keeps scale
            P = np.asarray(q_.GetAttribute("points").Get(), float)
            out.append(P @ Mm[:3, :3] + Mm[3, :3])
    if not out:
        return link_corners_world(lp)
    L = np.vstack(out)
    sc = np.array([np.linalg.norm([m[i][j] for j in range(3)]) for i in range(3)])  # link's own scale (Mi removed it)
    p, q = bpose(lp)
    return (L * sc) @ Rot.from_quat(q).as_matrix().T + p


# ------------------------------------------------------------------ bags
class Bag:
    def __init__(self, k, s):
        self.k, self.s, self.name = k, s, s["bag"]
        self.prim = ST.GetPrimAtPath(s["bag_prim"])
        self.N, self.D, self.Mc = np.array(s["n"], float), np.array(s["inward"], float), np.array(s["mouth_centre"], float)
        self.A = np.cross(self.N, self.D); self.A /= max(np.linalg.norm(self.A), 1e-9)
        self.depth, self.mw = float(s["bag_depth_m"]), float(s["mouth_width_m"])
        self.flat = abs(float(self.N[2])) > 0.7
        self.P0 = self.pts(); self.c0 = self.P0.mean(0)
        fc = list(self.prim.GetAttribute("faceVertexCounts").Get()); fi = list(self.prim.GetAttribute("faceVertexIndices").Get())
        E_, k_ = set(), 0
        for c in fc:
            f = fi[k_:k_ + c]; k_ += c
            for i in range(c):
                a_, b_ = int(f[i]), int(f[(i + 1) % c]); E_.add((min(a_, b_), max(a_, b_)))
        self.E = np.array(sorted(E_))
        self.L0 = np.linalg.norm(self.P0[self.E[:, 0]] - self.P0[self.E[:, 1]], axis=1)
        G = _coo((np.r_[self.L0, self.L0], (np.r_[self.E[:, 0], self.E[:, 1]], np.r_[self.E[:, 1], self.E[:, 0]])),
                 shape=(len(self.P0), len(self.P0))).tocsr()
        TOPF, BOTF = s["lips"]["top"]["full"], s["lips"]["bottom"]["full"]
        dT = _dij(G, indices=sorted(set(TOPF)), min_only=True); dB = _dij(G, indices=sorted(set(BOTF)), min_only=True)
        self.layer_top = dT < dB
        self.pins = {}
        for lip in ("top", "bottom", "body"):
            pr = ST.GetPrimAtPath(f"/World/Doab/PackPin_{k}_{lip}")
            if pr:
                tr = pr.GetAttribute("xformOp:translate")
                self.pins[lip] = {"tr": tr, "or": pr.GetAttribute("xformOp:orient"), "home": np.array(tr.Get(), float), "lift": 0.0,
                                  "att": ST.GetPrimAtPath(f"/World/Doab/PackPin_{k}_{lip}/attachment"), "on": True,
                                  "vtx": s["lips"][lip]["vtx"]}
        if "top" not in self.pins or "bottom" not in self.pins:
            raise RuntimeError(f"bag {self.name}: lip pins missing (pre-attach pack_pins.py not run?)")
        self.yaw, self.t = 0.0, np.zeros(3)
        self.open_state = None
        self.film = self._film_material()
        # tray (pack_pins.py): kinematic plate under the bag; parked 5 m below until the bag is up on its pins
        self.tray = None
        ti = PINS.get(f"{self.name}:tray"); tp = ST.GetPrimAtPath(f"/World/Doab/PackTray_{k}")
        if ti and tp:
            self.tray = {"tr": tp.GetAttribute("xformOp:translate"), "or": tp.GetAttribute("xformOp:orient"), "home": np.array(ti["home"], float),
                         "half": np.array(ti["half"], float), "q": tuple(ti["q"]), "drop": 5.0, "path": f"/World/Doab/PackTray_{k}"}
        self.R = R["bags"].setdefault(self.name, {"items": [], "mouth_mm": round(self.mw * 1000, 1), "depth_mm": round(self.depth * 1000, 1),
                                                   "flat": self.flat, "film": self.film})
        self.ign = (s["bag_prim"],) + tuple("/root/Mechanisms/" + str(n) for n in (s.get("seal_mechs") or []))

    def pts(self):
        return prim_pts(self.prim)

    def X(self, p):
        return self.c0 + Rz(self.yaw) @ (np.asarray(p, float) - self.c0) + self.t

    def kin(self):
        q = Rot.from_euler("z", self.yaw).as_quat()
        for p in self.pins.values():
            if p["on"]:
                pos = self.X(p["home"] + self.N * p["lift"])
                p["tr"].Set(Gf.Vec3d(*map(float, pos)))
                p["or"].Set(Gf.Quatd(float(q[3]), Gf.Vec3d(float(q[0]), float(q[1]), float(q[2]))))
        tr = getattr(self, "tray", None)
        if tr is not None:
            pos = self.X(tr["home"]) - np.array([0, 0, tr["drop"]])
            tq = (Rot.from_euler("z", self.yaw) * Rot.from_quat(tr["q"])).as_quat()
            tr["tr"].Set(Gf.Vec3d(*map(float, pos)))
            tr["or"].Set(Gf.Quatd(float(tq[3]), Gf.Vec3d(float(tq[0]), float(tq[1]), float(tq[2]))))

    def tray_up(self):
        """bring the plate up under the lifted bag: jump to 6 cm (or the film's sag + 1 cm) below its place, then rise at 2 cm/s"""
        tr = self.tray
        if tr is None:
            return None
        P = self.pts(); sag = float(((self.X(tr["home"]) - P) @ self.N).max())      # how far the lowest film point hangs below the plate's place
        tr["drop"] = max(0.06, sag + 0.015); world.step(2)
        n = max(1, int(tr["drop"] / 0.02 / DT)); d0 = tr["drop"]
        for i in range(n):
            tr["drop"] = d0 * (1 - (i + 1) / n); world.step(1)
        world.wait(0.3)
        return {"sag_mm": round(sag * 1000, 1)}

    def tray_park(self):
        if self.tray is not None:
            self.tray["drop"] = 5.0; world.step(2)

    def hand_over(self, stopped):
        """give the bag to what is under the plate, and bring the pins down to their home height above it. set_down stops
        with the plate ~6 mm above its flush place (probe box 1.5-3.5 mm under the plate centre, plate centre 2.5 mm under
        the film), so the pins still hold the lips and the sealed end ~6 mm too high: left there, the film sags on to the
        support between them and is strained (E t = 27 kN/m: 1 % strain is ~18 N on a 70 mm bag) -- p1h: on release the
        bag was shot 90 mm and flipped. Static / kinematic support: plate and pins go down together at 5 mm/s, the plate
        on through the support. Dynamic support (or none found): the plate is taken away first, then the pins lower."""
        z0 = float(self.t[2]); z_home = (z0 - 0.006) if stopped else z0
        info = {"t_z_stop_mm": round(z0 * 1000, 1), "pins_to_mm": round((z_home + 0.0005) * 1000, 1)}
        if self.tray is not None:
            hits = self.tray_probe()
            dyn = [str(h) for h in hits if world.is_dynamic_collider(str(h)) or str(h).startswith("/root/Deformables")]
            info.update(under=[str(h) for h in list(hits)[:4]], dynamic_under=dyn[:4])
            if hits and not dyn:
                info["mode"] = "plate sunk through static support, pins lowered with it"
                n = max(1, int(0.012 / 0.005 / DT))
                for i in range(n):
                    f = (i + 1) / n
                    self.tray["drop"] = 0.012 * f
                    self.t = np.array([self.t[0], self.t[1], z0 + (z_home + 0.0005 - z0) * min(1.0, 2 * f)])
                    world.step(1)
            else:
                info["mode"] = "plate taken away (support dynamic or none found), pins lowered after"
            self.tray_park()
        if abs(float(self.t[2]) - (z_home + 0.0005)) > 1e-5:
            self.carry(self.yaw, np.array([self.t[0], self.t[1], z_home + 0.0005]), 0.005)
        world.wait(0.5)
        return info

    def tray_probe(self, below=0.0025):
        """colliders (not this bag / its seals / the pack apparatus / pack items) in a plate-sized box just under the plate"""
        tr = self.tray
        c = self.X(tr["home"]) - np.array([0, 0, tr["drop"]]) - self.N * below
        tq = (Rot.from_euler("z", self.yaw) * Rot.from_quat(tr["q"])).as_quat()
        ign = ("/World/Doab",) + self.ign + tuple(l for I in self.items for l in I.links) + tuple(p for I in self.items for p in I.passengers)
        return world.overlap(tuple(map(float, c)), tuple(map(float, tr["half"])), tuple(map(float, tq)), ignore=ign)

    def set_down(self, yaw, txy, z_to, speed=0.008):
        """lower pins + plate until something is just under the plate (or z_to is reached); returns what stopped it"""
        hit = None
        while self.t[2] > z_to + 1e-6:
            if self.tray is not None:
                h = self.tray_probe()
                if h:
                    hit = [str(x) for x in list(h)[:4]]; break
            self.carry(yaw, np.array([txy[0], txy[1], max(z_to, self.t[2] - 0.001)]), speed)
        return hit

    def _film_material(self):
        out = {}
        try:
            r = self.prim.GetRelationship("material:binding:physics")
            tg = r.GetTargets() if r else []
            mp = ST.GetPrimAtPath(tg[0]) if tg else None
            if mp:
                out["material"] = str(mp.GetPath())
                for k, names in (("E", ("omniphysics:youngsModulus", "physxDeformableSurfaceMaterial:youngsModulus", "physxDeformableBodyMaterial:youngsModulus")),
                                 ("t", ("omniphysics:surfaceThickness", "physxDeformableSurfaceMaterial:thickness"))):
                    for a_ in names:
                        at = mp.GetAttribute(a_)
                        if at and at.Get() is not None:
                            out[k] = float(at.Get()); break
        except Exception as e:  # noqa: BLE001
            out["error"] = f"{type(e).__name__}: {e}"
        return out

    def gap_mm(self):
        P = self.pts()
        a_, b_ = P[self.s["lips"]["top"]["full"]].mean(0), P[self.s["lips"]["bottom"]["full"]].mean(0)
        return round(float(np.linalg.norm(a_ - b_)) * 1000, 1)

    def stretch(self):
        P = self.pts()
        st = np.linalg.norm(P[self.E[:, 0]] - P[self.E[:, 1]], axis=1) / np.maximum(self.L0, 1e-6)
        return round(float(st.max()), 3), round(float(np.percentile(st, 99)), 3)

    def lift(self, lip, to_m, speed):
        if lip not in self.pins:
            return
        p = self.pins[lip]; cur = p["lift"]
        n = max(1, int(abs(to_m - cur) / speed / DT))
        for i in range(n):
            p["lift"] = cur + (to_m - cur) * (i + 1) / n
            world.step(1)

    def carry(self, yaw, t, speed):
        y0, t0 = self.yaw, self.t.copy(); t = np.asarray(t, float)
        n = max(1, int(max(np.linalg.norm(t - t0), abs(yaw - y0) * 0.15) / speed / DT))
        for i in range(n):
            s = (i + 1) / n
            self.yaw, self.t = y0 + (yaw - y0) * s, t0 + (t - t0) * s
            world.step(1)

    def release(self, which=None):
        for k, p in self.pins.items():
            if (which is None or k in which) and p["on"]:
                p["att"].GetAttribute("omniphysics:attachmentEnabled").Set(False); p["on"] = False
        ev(f"bag {self.name}: pins released {which or 'all'}")

    def open(self, hn_max, pile=False):
        blift = 0.006 if self.flat else 0.0
        lift = max(min(0.06, max(0.025, 2 * hn_max + 0.015)), blift + 2 * hn_max + 0.012)
        if pile:
            lift = min(0.08, lift + 2 * hn_max)
        g0 = self.gap_mm()
        if blift > 0:
            self.lift("bottom", blift, 0.01)
        self.lift("top", lift, 0.02)
        world.wait(0.3)
        self.open_state = {"lift": lift, "blift": blift}
        self.R["open"] = {"top_lift_mm": round(lift * 1000, 1), "bottom_lift_mm": round(blift * 1000, 1), "lip_gap_mm_before": g0,
                          "lip_gap_mm": self.gap_mm(), "stretch_max_p99": self.stretch()}
        ev(f"bag {self.name}: open", json.dumps(self.R["open"]))

    def close(self):
        if self.open_state is None:
            return
        if self.open_state["blift"] > 0:
            self.lift("bottom", 0.0, 0.01)
        self.lift("top", 0.0, 0.01)
        world.wait(1.0)
        self.R["closed_lip_gap_mm"] = self.gap_mm()
        self.open_state = None

    def pocket(self, I):
        """where an item's centre is relative to the two film layers (in-plane radius 15 mm, along the bag normal)"""
        try:
            c = I.centre(); P = self.pts(); r = P - c; h = r @ self.N; inpl = np.linalg.norm(r - np.outer(h, self.N), axis=1)
            m = inpl < 0.015
            lo, hi = P.min(0), P.max(0)
            return {"above": int((h[m] > 0).sum()), "below": int((h[m] <= 0).sum()),
                    "top_layer_below": int((h[m & self.layer_top] <= 0).sum()), "bottom_layer_above": int((h[m & ~self.layer_top] > 0).sum()),
                    "in_bag_box": bool(np.all(c >= lo - 0.002) and np.all(c <= hi + 0.002)),
                    "depth_mm": round(float((c - self.X(self.Mc)) @ (Rz(self.yaw) @ self.D)) * 1000, 1), "z": round(float(c[2]), 4)}
        except Exception as e:  # noqa: BLE001
            return {"error": f"{type(e).__name__}: {e}"}

    def stage(self, tag):
        self.R.setdefault("stages", {})[tag] = {"t": round(world.t, 2), "items": {I.name: self.pocket(I) for I in self.items}}
        ev(f"bag {self.name} [{tag}]: " + "; ".join(f"{k} up{v.get('above')}/dn{v.get('below')} d{v.get('depth_mm')}" for k, v in self.R["stages"][tag]["items"].items()))

    def bottom_height(self, c, rad=0.025):
        """height along N (relative to point c) of the lower film near c (current points)"""
        P = self.pts(); r = P - c; h = r @ self.N; inpl = np.linalg.norm(r - np.outer(h, self.N), axis=1)
        m = inpl < rad
        hh = h[m] if m.sum() >= 3 else h[np.argsort(inpl)[:10]]
        return float(hh.min())

    def retarget(self, T0, hn, clear_m=0.001, rmax=0.015):
        """slot centre NOW (bag_routine v2.7): T0 (start frame, mouth-plane height) moved in-plane with the bottom-layer
        particles that started under it, and along N mid-pocket if the gap fits the item, else lower layer + half item + 1 mm."""
        P = self.pts(); T0 = np.asarray(T0, float)
        r_ = self.P0 - T0; inp = np.linalg.norm(r_ - np.outer(r_ @ self.N, self.N), axis=1)
        info = {}
        for rad in (0.025, 0.04, 0.06):
            TOPN = np.where((inp < rad) & self.layer_top)[0]; BOTN = np.where((inp < rad) & ~self.layer_top)[0]
            if len(TOPN) >= 3 and len(BOTN) >= 3:
                break
        info.update(n_top=int(len(TOPN)), n_bot=int(len(BOTN)), rad_mm=rad * 1000)
        if len(TOPN) < 3 or len(BOTN) < 3:
            p = T0 + self.N * (self.bottom_height(T0) + hn + 0.002)
            info["rule"] = "few layer particles: lowest film near the slot + half item + 2 mm"
            return p, info
        disp = (P[BOTN] - self.P0[BOTN]).mean(0); shift = disp - self.N * float(disp @ self.N)
        c = T0 + shift

        def _near(ix):
            r = P[ix] - c; h = r @ self.N; m = np.linalg.norm(r - np.outer(h, self.N), axis=1) < rmax
            return h[m] if m.sum() >= 2 else h[np.argsort(np.linalg.norm(r - np.outer(h, self.N), axis=1))[:4]]
        hB, hT = _near(BOTN), _near(TOPN)
        crossed = bool(np.median(hB) > np.median(hT))
        lo_, hi_ = (hT, hB) if crossed else (hB, hT)
        hb, ht = float(np.percentile(lo_, 75)), float(np.percentile(hi_, 25))
        gap = ht - hb; fits = gap >= 2 * hn + 0.002
        off = 0.5 * (hb + ht) if fits else hb + hn + clear_m
        p = c + self.N * off
        info.update(shift_mm=[round(float(x) * 1000, 1) for x in shift], lower_mm=round(hb * 1000, 1), upper_mm=round(ht * 1000, 1),
                    layers_crossed=crossed, gap_mm=round(gap * 1000, 1), rule="mid" if fits else "lower+half+1mm")
        return p, info


class Soft:
    """a film pack item (card, sleeve): carried as it lies by ONE kinematic pin tied to all its vertices (pack_pins.py)"""
    def __init__(self, bi, ii, info):
        self.name, self.info = info["name"], info
        self.prim = ST.GetPrimAtPath(info["prim"])
        self.s = {"bag_prim": info["prim"], "bag": self.name}
        self.ign = (info["prim"],)
        pr = ST.GetPrimAtPath(f"/World/Doab/PackSoft_{bi}_{ii}")
        if not pr:
            raise RuntimeError(f"soft item {self.name}: pin missing")
        tr = pr.GetAttribute("xformOp:translate")
        self.pins = {"body": {"tr": tr, "or": pr.GetAttribute("xformOp:orient"), "home": np.array(tr.Get(), float), "lift": 0.0,
                              "att": ST.GetPrimAtPath(f"/World/Doab/PackSoft_{bi}_{ii}/attachment"), "on": True}}
        self.P0 = self.pts(); self.c0 = self.P0.mean(0)
        vt = np.linalg.svd(self.P0 - self.c0)[2]
        d = vt[0] - np.array([0, 0, vt[0][2]]); self.D = d / max(np.linalg.norm(d), 1e-9)
        self.N = np.array([0, 0, 1.0])
        self.yaw, self.t = 0.0, np.zeros(3)

    pts = Bag.pts; X = Bag.X; kin = Bag.kin; carry = Bag.carry; release = Bag.release


# ------------------------------------------------------------------ items
NAMED_DYN = {n: world.paths[n] for n in world.names() if n in world.dynamic}


class Item:
    def __init__(self, info, bag):
        self.info, self.name, self.kind = info, info["name"], info["kind"]
        self.body = info["body"]; self.links = list(info.get("links") or [self.body])
        self.ip = PhysicsSchemaTools.sdfPathToInt(self.body)
        # passengers: named loose bodies resting in / on this item at the start (ring in a case, pins on a card)
        C = np.vstack([link_corners_world(l) for l in self.links]); lo, hi = C.min(0) - 0.003, C.max(0) + 0.003
        self.passengers = []
        for n, p in NAMED_DYN.items():
            if p in self.links or p.startswith(info.get("prim", self.body) + "/") or n in ALL_ITEM_NAMES:
                continue
            c, _ = bpose(p)
            if np.all(c >= lo) and np.all(c <= hi):
                self.passengers.append(p)
        self.mass = sum(_mass(l) for l in self.links) + sum(_mass(p) for p in self.passengers)
        di = UsdPhysics.MassAPI(ST.GetPrimAtPath(self.body)).GetDiagonalInertiaAttr().Get()
        self.imin = float(min(di)) if di and min(di) > 0 else self.mass * 1e-4
        self.teleportable = not info.get("articulated")     # free rigid bodies (and their passengers) take a USD pose write
        p, q = self.pose()
        Rb = Rot.from_quat(q).as_matrix()
        # item shape = its mesh points (all links) in the root body frame; boxes fall back to bound corners
        Wp = np.vstack([link_points_world(l) for l in self.links])
        Lp = (Wp - p) @ Rb
        if len(Lp) > 3000:
            Lp = Lp[:: len(Lp) // 3000 + 1]
        self.Lp = Lp
        self.HL = (Lp.max(0) - Lp.min(0)) / 2; self.COFF = (Lp.max(0) + Lp.min(0)) / 2
        # insert orientation: yaw about the bag normal to the narrowest across-mouth extent that fits the depth
        best = None
        for th in sorted(np.radians(np.arange(-90, 91, 5)), key=abs):
            Rn = Rot.from_rotvec(bag.N * th).as_matrix()
            Xc = Lp @ (Rn @ Rb).T
            wa, wd, wn = float(np.ptp(Xc @ bag.A)), float(np.ptp(Xc @ bag.D)), float(np.ptp(Xc @ bag.N))
            ok = wd <= 0.95 * bag.depth
            if best is None or (ok and not best[5]) or (ok == best[5] and wa < best[2] - 0.001):
                mid = lambda ax: 0.5 * float((Xc @ ax).max() + (Xc @ ax).min())
                best = (th, Rn, wa, wd, wn, ok, bag.A * mid(bag.A) + bag.D * mid(bag.D) + bag.N * mid(bag.N))
        self.yaw_deg = round(math.degrees(best[0])); self.wa, self.wd, self.wn = best[2], best[3], best[4]
        self.tq = tuple(Rot.from_matrix(best[1] @ Rb).as_quat())
        self.coff_w = best[6]          # box centre minus body origin, world frame, at the insert orientation tq
        if "E" in bag.film and "t" in bag.film:
            self.f_film10 = bag.film["E"] * bag.film["t"] * 0.10 * min(self.wa, bag.mw)
            self.f_cap = self.mass * (9.81 + 2.0) + self.f_film10
        else:
            self.f_film10 = None; self.f_cap = 20.0
        self.R = {"name": self.name, "kind": self.kind, "body": self.body, "mass_kg": round(self.mass, 4), "passengers": self.passengers,
                  "size_across_depth_n_mm": [round(x * 1000, 1) for x in (self.wa, self.wd, self.wn)], "yaw_deg": self.yaw_deg,
                  "f_cap_N": round(self.f_cap, 2), "teleport": self.teleportable}

    def pose(self):
        return bpose(self.body)

    def centre(self):
        p, q = self.pose()
        return p + Rot.from_quat(q).as_matrix() @ (Rot.from_quat(self.tq).as_matrix().T @ self.coff_w)


def F(ip, f, at):
    PXS.apply_force_at_pos(SID, ip, carb.Float3(*map(float, f)), carb.Float3(*map(float, at)), "Force")


def couple(ip, tau, at):
    tn = float(np.linalg.norm(tau))
    if tn < 1e-12:
        return
    ax = tau / tn; u = np.cross(ax, [1, 0, 0]); u = u if np.linalg.norm(u) > 0.1 else np.cross(ax, [0, 1, 0]); u /= np.linalg.norm(u)
    fd = np.cross(ax, u); r = 0.01; f = tn / (2 * r)
    F(ip, fd * f, at + u * r); F(ip, -fd * f, at - u * r)


T_RAMP = 2.0


def drive_leg(I, p_a, p_b, q_a, q_b, speed, tag, stall_mm=30.0, stall_s=1.0):
    """bag_routine v2.9 drive: dead-beat velocity servo by direct wrench + integral push, |F| <= I.f_cap."""
    p_a, p_b = np.array(p_a, float), np.array(p_b, float)
    Lg = float(np.linalg.norm(p_b - p_a)); n = max(1, int(Lg / speed / DT)); u = (p_b - p_a) / max(Lg, 1e-9)
    p, q = I.pose(); prev_p, prev_q = p, q; v = np.zeros(3); w = np.zeros(3); bad = 0; worst = 0.0; done_frac = 0.0
    M, CAP = I.mass, I.f_cap
    Ii = np.zeros(3); KI = CAP / (0.03 * T_RAMP); peak = 0.0; hist = []
    for i in range(n + int(0.5 / DT)):
        s = min(1.0, (i + 1) / n)
        tp = p_a + (p_b - p_a) * s; tq = slerp(q_a, q_b, s)
        vp = u * speed if i < n else np.zeros(3)
        vdes = vp + (tp - p) / 0.05
        e_ = tp - p
        if np.linalg.norm(e_) > 0.005:
            Ii = Ii + KI * e_ * DT
            In = float(np.linalg.norm(Ii))
            if In > CAP:
                Ii = Ii * CAP / In
        else:
            Ii = Ii * 0.98
        f = M * (vdes - v) / DT * 0.5 + np.array([0, 0, 9.81 * M]) + Ii
        fn = float(np.linalg.norm(f))
        if fn > CAP:
            f = f * CAP / fn
        dq = qmul(tq, conj(q)); dq = dq if dq[3] >= 0 else tuple(-x for x in dq)
        wdes = np.array(dq[:3]) * 2 / 0.1
        tau = I.imin * (wdes - w) / DT * 0.5
        F(I.ip, f, p); couple(I.ip, tau, p)
        vpred = v + (f / M - np.array([0, 0, 9.81])) * DT
        world.step(1)
        p, q = I.pose()
        v = (p - prev_p) / DT
        d2 = qmul(q, conj(prev_q)); d2 = d2 if d2[3] >= 0 else tuple(-x for x in d2); w = np.array(d2[:3]) * 2 / DT
        prev_p, prev_q = p, q
        fc = M * (v - vpred) / DT
        hist.append(fc); hist[:] = hist[-10:]
        avg = np.mean(hist, axis=0); peak = max(peak, float(-(avg @ u)))
        err = float(np.linalg.norm(tp - p)); worst = max(worst, err)
        done_frac = max(done_frac, float(np.clip((p - p_a) @ u / max(Lg, 1e-9), 0, 1)))
        bad = bad + 1 if err > stall_mm / 1000 else 0
        if bad * DT > stall_s + T_RAMP:
            ev(f"{I.name} {tag}: STALL err {err*1000:.1f} mm at {done_frac*100:.0f}% (push {fn:.1f} N, cap {CAP:.1f} N)")
            return False, {"leg": tag, "reached": False, "done_frac": round(done_frac, 3), "err_mm": round(err * 1000, 1),
                           "peak_resist_N": round(peak, 2), "stalled": True}
    err = float(np.linalg.norm(p_b - p))
    return err < 0.015, {"leg": tag, "reached": err < 0.015, "done_frac": round(done_frac, 3), "err_mm": round(err * 1000, 1),
                         "worst_err_mm": round(worst * 1000, 1), "peak_resist_N": round(peak, 2)}


def teleport(I, p, q):
    """pose write through USD (level1.set_world_pose, velocities zeroed); PhysX takes it at the next step. The item's
    links and passengers move by the same rigid transform as its root body.
    (The tensor rigid-body view is NOT used: once a simulation view exists, apply_force_at_pos wrenches are ignored.)"""
    sys.path.insert(0, str(Path(_arg("--doab-dir") or (Path.home() / "rss" / "isaac_doab"))))
    import level1 as _l1
    p0, q0 = I.pose()
    Rd = Rot.from_quat(q).as_matrix() @ Rot.from_quat(q0).as_matrix().T
    for b_ in [I.body] + [l for l in I.links if l != I.body] + list(I.passengers):
        bp, bq = bpose(b_)
        _l1.set_world_pose(ST, b_, Rd @ (bp - p0) + np.asarray(p, float), tuple(Rot.from_matrix(Rd @ Rot.from_quat(bq).as_matrix()).as_quat()))
    world.step(1)


def box_clear(I, c, q, ign):
    return not world.overlap(tuple(map(float, c)), tuple(map(float, I.HL + 0.003)), tuple(map(float, q)), ignore=ign)


def transit(I, B, pre, tq):
    """body origin -> pre. Single rigid bodies: pose write (path is not what a goal state is about). Others: driven
    up / over / down at the first height whose swept box is clear (else the highest tried)."""
    Rm = Rot.from_quat(tq).as_matrix()
    ign = ("/World/Doab", I.info.get("prim", I.body)) + tuple(I.links) + tuple(I.passengers) + B.ign
    if I.teleportable:
        try:
            hits = world.overlap(tuple(map(float, pre + Rm @ I.COFF)), tuple(map(float, I.HL + 0.002)), tuple(map(float, tq)), ignore=ign)
            teleport(I, pre, tq)
            pp, _ = I.pose()
            if np.linalg.norm(pp - pre) < 0.004:
                return {"mode": "pose_write", "entry_box_hits": [str(h) for h in hits][:6]}
            ev(f"{I.name}: pose write not effective ({np.linalg.norm(pp - pre)*1000:.1f} mm off) -> driven transit")
        except Exception as e:  # noqa: BLE001
            ev(f"{I.name}: pose write failed ({type(e).__name__}: {e}) -> driven transit")
    p0, q0 = I.pose()

    def clear(a_, b_, qa, qb, step=0.015):
        a_, b_ = np.array(a_, float), np.array(b_, float)
        n_ = max(1, int(math.ceil(np.linalg.norm(b_ - a_) / step)))
        for k_ in range(n_ + 1):
            qk = slerp(qa, qb, k_ / n_)
            if not box_clear(I, a_ + (b_ - a_) * k_ / n_ + Rot.from_quat(qk).as_matrix() @ I.COFF, qk, ign):
                return False
        return True
    zs_ok = None
    zl = [max(p0[2], pre[2]) + dz for dz in (0.06, 0.10, 0.16, 0.24, 0.34)]
    for zs in zl:
        a1, a2 = np.array([p0[0], p0[1], zs]), np.array([pre[0], pre[1], zs])
        if clear(a1, a2, q0, tq):
            zs_ok = zs; break
    zs = zs_ok if zs_ok is not None else zl[-1]
    a1, a2 = np.array([p0[0], p0[1], zs]), np.array([pre[0], pre[1], zs])
    legs = []
    for tag, pa, pb, qa, qb, sp in (("up", p0, a1, q0, q0, 0.06), ("over", a1, a2, q0, tq, 0.08), ("down", a2, pre, tq, tq, 0.04)):
        ok, inf = drive_leg(I, pa, pb, qa, qb, sp, tag)
        legs.append(inf)
        if not ok:
            break
    return {"mode": "driven", "z": round(zs, 3), "swept_clear": zs_ok is not None, "legs": legs}


def assign_slots(B, items):
    """shelf layout in the bag plane: rows from the sealed end toward the mouth, items side by side across the mouth.
    slot = (across offset from the mouth centre, depth of the item centre along the inward axis).
    Seam margins: the two films meet at the sealed end and at the side seams, so a part of height h jammed against a
    seam strains the film (p1j e5d9d: the 19 mm bracket ended 8 mm past the sealed end's rest place and a film node was
    pressed into it). A part keeps its own height from the sealed end and half its height from the side seams."""
    hmax = max([I.wn for I in items] + [0.0])
    Wm = B.mw - max(0.012, hmax); rows = [[]]; x = 0.0
    for I in items:
        if rows[-1] and x + I.wa > Wm + 1e-6:
            rows.append([]); x = 0.0
        rows[-1].append(I); I.slot = [x + I.wa / 2, 0.0]; x += I.wa + 0.004
    s_end = B.depth
    for row in rows:
        margin = max(0.008, max(I.wn for I in row)); row_h = max(I.wd for I in row)
        w = sum(i.wa for i in row) + 0.004 * (len(row) - 1)
        fits = (s_end - margin - row_h) >= 0.004
        for I in row:
            I.pile = not fits
            if fits:
                I.slot = (I.slot[0] - w / 2, s_end - margin - I.wd / 2)
            else:      # no room left in depth: the middle of the pocket (it will lie on / against what is there)
                I.slot = (I.slot[0] - w / 2, max(I.wd / 2 + 0.004, min(B.depth - margin - I.wd / 2, 0.5 * B.depth)))
        if fits:
            s_end = s_end - margin - row_h + max(0.0, margin - 0.004) * 0 - 0.004
    # insertion order: rows from the sealed end, in a row the outer slots first (the middle lane stays free)
    order = [i for row in rows for i in sorted(row, key=lambda i: -abs(i.slot[0]))]
    items[:] = order


def insert_item(B, I):
    hn = I.wn / 2; o = B.open_state
    entry_n = (o["blift"] + hn + 0.004) if o["blift"] > 0 else o["lift"] / 2
    a_, s_ = I.slot
    # entry through the MIDDLE of the mouth (the lips are only held open over their middle 60 %), then, once the item
    # is wholly inside, across to its slot. START frame points (the bag is packed while held up on its pins).
    base = B.Mc + B.A * a_
    # straight in along its own lane when the slot lies under the held-open stretch of the top lip (p1k: items sent
    # through the middle and then across pushed the earlier ones 20 mm deeper); else through the middle gate
    tv = B.P0[B.s["lips"]["top"]["vtx"]]; half_open = float(np.abs((tv - B.Mc) @ B.A).max())
    lane = abs(a_) > 0.003 and abs(a_) + I.wa / 2 > half_open - 0.002
    I.R["entry"] = "middle gate" if lane else "own lane"
    base_in = B.Mc if lane else base
    pre_c = B.X(base_in - B.D * (I.wd / 2 + 0.03) + B.N * entry_n)
    pre = pre_c - I.coff_w
    I.R["slot_across_depth_mm"] = [round(a_ * 1000, 1), round(s_ * 1000, 1)]; I.R["pile"] = I.pile
    I.R["fits_mouth"] = bool(I.wa <= B.mw - 0.004)
    I.R["transit"] = transit(I, B, pre, I.tq)
    tgt_c, inf = B.retarget(base + B.D * s_, hn)
    I.R["retarget"] = inf
    tgt = tgt_c - I.coff_w
    p_now, _ = I.pose()
    ok, leg = drive_leg(I, p_now, pre, I.tq, I.tq, 0.03, "to_entry") if np.linalg.norm(p_now - pre) > 0.004 else (True, None)
    if lane:
        s_g = min(s_, I.wd / 2 + 0.008)
        gate_c, _ = B.retarget(B.Mc + B.D * s_g, hn)
        gate = gate_c - I.coff_w
        ok, leg0 = drive_leg(I, pre, gate, I.tq, I.tq, 0.02, "insert_gate")
        I.R["insert_gate"] = leg0
        ok, leg = drive_leg(I, gate, tgt, I.tq, I.tq, 0.02, "insert")
        leg["done_frac"] = round(min(leg0["done_frac"], leg["done_frac"]) if not leg0["reached"] else leg["done_frac"], 3)
    else:
        ok, leg = drive_leg(I, pre, tgt, I.tq, I.tq, 0.02, "insert")
    I.R["insert"] = leg
    world.wait(0.3)
    c = I.centre()
    I.R["after_release"] = {"centre": [round(float(x), 4) for x in c], "dist_to_slot_mm": round(float(np.linalg.norm(c - tgt_c)) * 1000, 1),
                            "depth_in_bag_mm": round(float((c - B.X(B.Mc)) @ B.D) * 1000, 1), "stretch_max_p99": B.stretch()}
    ev(f"{I.name} -> {B.name}: insert reached {leg['reached']} frac {leg['done_frac']} resist {leg['peak_resist_N']} N "
       f"(cap {I.f_cap:.1f}) depth {I.R['after_release']['depth_in_bag_mm']} mm")


def insert_bag(B, inner):
    """a packed, still pinned bag carried by its pins into the open bag B (sealed end first when it fits).
    inner's pin transform is x = c0 + Rz(yaw)(p - c0) + t; its live points minus t are its (deformed) start-frame shape."""
    S = inner.pts() - inner.t
    best = None
    for yaw in (math.atan2(float(np.cross(inner.D, B.D)[2]), float(inner.D @ B.D)) + k * math.pi / 2 for k in (0, 1, -1, 2)):
        X = (S - inner.c0) @ Rz(yaw).T
        wa, wd, wn = float(np.ptp(X @ B.A)), float(np.ptp(X @ B.D)), float(np.ptp(X @ B.N))
        ok = wa <= B.mw - 0.008 and wd <= B.depth
        if best is None or (ok and not best[4]) or (ok == best[4] and wa < best[1] - 0.003):
            best = (yaw, wa, wd, wn, ok)
    yaw, wa, wd, wn, ok = best
    o = B.open_state
    s_ = B.depth - 0.008 - wd / 2 if wd < B.depth - 0.012 else B.depth / 2
    X = (S - inner.c0) @ Rz(yaw).T
    Xc = inner.c0 + X.mean(0)                                   # inner centroid after the yaw, before any translation
    lowN = float((X @ B.N).min() - X.mean(0) @ B.N)             # its lowest film point relative to the centroid, along N (< 0)
    entry_c = B.X(B.Mc - B.D * (wd / 2 + 0.03) + B.N * (o["blift"] + 0.004 - lowN))
    slot_c0 = B.X(B.Mc + B.D * s_)
    slot_c = slot_c0 + B.N * (B.bottom_height(slot_c0) + 0.003 - lowN)
    info = {"yaw_deg": round(math.degrees(yaw), 1), "size_across_depth_n_mm": [round(x * 1000, 1) for x in (wa, wd, wn)], "fits": ok}
    t1 = entry_c - Xc
    zt = max(t1[2], inner.t[2]) + 0.10
    if getattr(inner, "tray_park", None):
        inner.tray_park()
    inner.carry(0.0, np.array([inner.t[0], inner.t[1], zt]), 0.06)
    inner.carry(yaw, np.array([t1[0], t1[1], zt]), 0.08)
    inner.carry(yaw, t1, 0.04)
    inner.carry(yaw, t1 + B.D * (s_ + wd / 2 + 0.03), 0.02)
    inner.carry(yaw, slot_c - Xc, 0.01)
    world.wait(0.3)
    inner.release(("top", "bottom")); world.wait(0.5); inner.release(("body",)); world.wait(0.5)
    info["depth_in_bag_mm"] = round(float((inner.pts().mean(0) - B.X(B.Mc)) @ B.D) * 1000, 1)
    ev(f"bag {inner.name} -> bag {B.name}: {json.dumps(info)}")
    return info


def pack_height(B, rigid, inner):
    """lift for packing: the first height at which the lifted bag box and the entry corridor in front of its mouth are free"""
    ign = ("/World/Doab",) + B.ign + tuple(l for I in rigid for l in I.links) + tuple(p for I in rigid for p in I.passengers) \
        + tuple(ib.s["bag_prim"] for ib in inner) + tuple(x for ib in inner for x in ib.ign)
    lo, hi = B.P0.min(0), B.P0.max(0)
    wd = max([I.wd for I in rigid] + [0.05]); hn = max([I.wn for I in rigid] + [0.02])
    yaw = math.atan2(B.D[1], B.D[0]); q = tuple(Rot.from_euler("z", yaw).as_quat())
    tried = []
    for H in (0.10, 0.15, 0.20, 0.28, 0.36, 0.45):
        up = np.array([0, 0, H])
        h1 = world.overlap(tuple(map(float, (lo + hi) / 2 + up - np.array([0, 0, 0.02]))), tuple(map(float, (hi - lo) / 2 + np.array([0.01, 0.01, 0.045]))), ignore=ign)
        cc = B.Mc - B.D * (wd + 0.04) / 2 + up + np.array([0, 0, 0.02])
        h2 = world.overlap(tuple(map(float, cc)), (float((wd + 0.04) / 2), float(B.mw / 2), float(hn / 2 + 0.03)), q, ignore=ign)
        tried.append((H, [str(x) for x in list(h1)[:3]], [str(x) for x in list(h2)[:3]]))
        if not h1 and not h2:
            B.R["pack_height_search"] = tried
            return H
    B.R["pack_height_search"] = tried
    return 0.20


def measure_checks():
    out = []
    try:
        cks = json.loads(Path(os.environ["PACK_TASK"]).read_text())["success"]["checks"]
    except Exception:  # noqa: BLE001
        return out
    for i, c in enumerate(cks):
        try:
            m = world.scene.measure(c) if world.scene is not None else {"error": "no doab_eval scene"}
        except Exception as e:  # noqa: BLE001
            m = {"error": f"{type(e).__name__}: {e}"}
        m = json.loads(json.dumps(m, default=str))
        row = {"i": i, "measure": c.get("measure"), "value": m.get("value"), "pass": m.get("ok", m.get("pass")),
               "detail": {k: m[k] for k in list(m)[:8] if k not in ("value",)} if isinstance(m, dict) else m}
        # diagnosis only: why each failing item of a count(containment in a pack bag) fails (the grader's own detail)
        try:
            sub = (c.get("args") or {}).get("check") or {}
            dd = ((m.get("detail") or {}).get("detail") or m.get("detail") or {}) if isinstance(m, dict) else {}
            if c.get("measure") in ("count", "fraction") and sub.get("measure") == "containment" and dd.get("failing"):
                bsub = (sub.get("args") or {}).get("b"); why = {}
                for k_, it in enumerate(dd["failing"][:6]):
                    b_ = bsub if isinstance(bsub, str) else PLAN["pairs"].get(it)
                    mm = json.loads(json.dumps(world.scene.measure({"measure": "containment", "args": {"a": it, "b": b_}}), default=str))
                    d2 = (mm.get("detail") or {}).get("detail") or mm.get("detail") or {}
                    why[it] = {"b": b_, "value": mm.get("value"), "centre": d2.get("centre"), "film_points_inside_item": d2.get("film_points_inside_item"),
                               "film_supports_item": d2.get("film_supports_item"), "item_bottom": d2.get("item_bottom"), "film_under_min": d2.get("film_under_min"),
                               "film_points_under": d2.get("film_points_under")}
                row["why_failing"] = why
        except Exception as e:  # noqa: BLE001
            row["why_failing"] = f"{type(e).__name__}: {e}"
        out.append(row)
    return out


def all_state():
    poses, links = {}, {}
    for nm, path in NAMED_DYN.items():
        try:
            p, q = bpose(path); poses[nm] = [*map(float, p), *map(float, q)]
        except Exception:  # noqa: BLE001
            pass
    return poses


POSE0 = all_state()
CLOTH = [c for c in ((MAN.get("cloth") or {}).keys() or [b["bag_prim"] for b in PLAN["bags"]]) if ST.GetPrimAtPath(c) and ST.GetPrimAtPath(c).GetAttribute("points").Get() is not None]
PTS0 = {c: prim_pts(ST.GetPrimAtPath(c)) for c in CLOTH}


def dump_final(tag="final_state"):
    d = OUT / tag; d.mkdir(parents=True, exist_ok=True)
    P1 = all_state(); g = {"poses": {}, "links": {}, "deformables": {}, "t": world.t}
    for nm, v in P1.items():
        v0 = POSE0.get(nm)
        moved = v0 is None or np.linalg.norm(np.array(v[:3]) - np.array(v0[:3])) > 0.002 or abs(float(np.dot(v[3:], v0[3:]))) < math.cos(math.radians(1.0))
        g["poses"][nm] = {"pose": v, "moved": bool(moved), "finite": bool(np.all(np.isfinite(v)))}
    for B in BAGS:
        for I in B.items:
            if len(I.links) > 1:
                g["links"][I.name] = {l: [*map(float, bpose(l)[0]), *map(float, bpose(l)[1])] for l in I.links}
    # the bags' seal / stick strips (rigid bodies riding the lips) and the seals' state as the mechanism runtime has it:
    # the goal must give them as they ARE, else level1 re-places the strips by a lip fit and mates a seal that is open
    g["strips"], g["mech_states"] = {}, {}
    for B in BAGS:
        for sn in (B.s.get("seal_mechs") or []):
            scope = "/root/Mechanisms/" + str(sn)
            pr = ST.GetPrimAtPath(scope)
            if pr:
                from pxr import Usd as _Usd
                for q_ in _Usd.PrimRange(pr):
                    if q_.HasAPI(UsdPhysics.RigidBodyAPI):
                        try:
                            pp, qq = bpose(str(q_.GetPath())); g["strips"][str(q_.GetPath())] = [*map(float, pp), *map(float, qq)]
                        except Exception:  # noqa: BLE001
                            pass
            try:
                g["mech_states"][sn] = world.mechanism_state(sn)
            except Exception as e:  # noqa: BLE001
                g["mech_states"][sn] = None
    for c in CLOTH:
        W = prim_pts(ST.GetPrimAtPath(c)); nm = c.rsplit("/", 1)[1]
        np.save(d / f"{nm}_points.npy", W)
        dsp = np.linalg.norm(W - PTS0[c], axis=1)
        g["deformables"][c] = {"file": f"{nm}_points.npy", "n": int(len(W)), "p95_moved_mm": round(float(np.percentile(dsp, 95)) * 1000, 2),
                               "finite": bool(np.all(np.isfinite(W)))}
    (d / "state.json").write_text(json.dumps(g, indent=1))
    return g


# ------------------------------------------------------------------ run
BAGS, BAGMAP, SOFTS = [], {}, []
ALL_ITEM_NAMES = {i["name"] for b in PLAN["bags"] for i in b["items"]}
try:
    for k, s in enumerate(PLAN["bags"]):
        B = Bag(k, s); BAGS.append(B); BAGMAP[B.name] = B; B.items = []
    SOFTMAP = {}
    for B in BAGS:
        for ii, info in enumerate(B.s["items"]):
            if info["kind"] == "soft" and info.get("cloth") and ST.GetPrimAtPath(f"/World/Doab/PackSoft_{B.k}_{ii}"):
                SOFTMAP[(B.k, info["name"])] = Soft(B.k, ii, info); SOFTS.append(SOFTMAP[(B.k, info["name"])])
    world._s.kin.append(lambda t: [b.kin() for b in BAGS + SOFTS])
    for B in BAGS:
        rigid, inner, skipped = [], [], []
        for info in B.s["items"]:
            if info["kind"] in ("rigid", "multi", "chain") and not info.get("kinematic"):
                rigid.append(Item(info, B))
            elif info["kind"] == "bag" and info["name"] in BAGMAP:
                inner.append(BAGMAP[info["name"]])
            elif info["kind"] == "soft" and (B.k, info["name"]) in SOFTMAP:
                inner.append(SOFTMAP[(B.k, info["name"])])
            else:
                skipped.append({"name": info["name"], "kind": info["kind"], "why": "not a rigid body the wrench drive can insert"})
        rigid.sort(key=lambda I: -(I.wa * I.wd))
        assign_slots(B, rigid)
        B.items = rigid; B.R["skipped"] = skipped
        if skipped:
            ev(f"bag {B.name}: skipped items {skipped}")
        if not rigid and not inner:
            B.release(); continue
        hn_max = max([I.wn / 2 for I in rigid] + [float(np.ptp((ib.pts() - ib.c0) @ B.N)) / 2 + 0.004 for ib in inner])
        # pack in free air: the bag is held up on its three pins (two hands) clear of the clutter round its mouth
        H = pack_height(B, rigid, inner)
        B.carry(0.0, np.array([0, 0, H]), 0.06); world.wait(0.3)
        B.R["pack_height_mm"] = round(H * 1000, 1)
        B.R["tray"] = B.tray_up()
        B.open(hn_max, pile=any(I.pile for I in rigid))
        for ib in inner:
            B.R.setdefault("inner_bags", {})[ib.name] = insert_bag(B, ib)
        for I in rigid:
            try:
                insert_item(B, I)
            except Exception as e:  # noqa: BLE001
                if type(e).__name__ == "BudgetExceeded":
                    raise
                I.R["error"] = f"{type(e).__name__}: {e}"; ev(f"{I.name}: ERROR {I.R['error']}")
            B.R["items"].append(I.R)
        B.R["checks_held_open"] = [(c["i"], c["value"]) for c in measure_checks() if c["measure"] in ("containment", "count", "fraction")]
        B.stage("held_open")
        B.close()
        B.stage("closed")
        if B.s.get("parent_bag") and B.s["parent_bag"] in BAGMAP:
            ev(f"bag {B.name}: closed, kept on its pins for {B.s['parent_bag']}")
            continue
        dst = B.s.get("dest")
        if not dst or os.environ.get("PACK_NO_CARRY"):
            B.carry(0.0, np.array([0, 0, 0.03]), 0.04)
            hit = B.set_down(0.0, (0.0, 0.0), 0.003)                         # back down where it lay
            B.R["set_down"] = {"t_z_mm": round(float(B.t[2]) * 1000, 1), "stopped_by": hit}
        else:
            dz = float(dst.get("dz") or 0.0); H = max(H, dz + 0.12); yw = float(dst["yaw"]); dxy = (float(dst["dxy"][0]), float(dst["dxy"][1]))
            B.carry(0.0, np.array([0, 0, H]), 0.06)
            B.carry(yw, np.array([dxy[0], dxy[1], H]), 0.08)
            B.carry(yw, np.array([dxy[0], dxy[1], max(dz + 0.05, min(H, dz + 0.05))]), 0.04)
            # never lower than 12 mm under the base goal film's own height (the probe does not see films: a second-layer
            # bag must not be pressed into the one under it)
            hit = B.set_down(yw, dxy, (dz - 0.012) if B.tray is not None else dz + 0.003)
            B.R["carried"] = {"yaw_deg": round(math.degrees(yw), 1), "dxy_mm": [round(x * 1000, 1) for x in dxy], "plan_dz_mm": round(dz * 1000, 1),
                              "t_z_mm": round(float(B.t[2]) * 1000, 1), "stopped_by": hit, "from": dst.get("from"),
                              "centroid_after": [round(float(x), 4) for x in B.pts().mean(0)]}
            ev(f"bag {B.name}: carried {json.dumps(B.R['carried'])}")
        world.wait(0.3)
        B.R["hand_over"] = B.hand_over(bool(hit))
        B.stage("lowered")
        B.release(("top", "bottom")); world.wait(2.0)
        B.R["checks_body_held"] = [(c["i"], c["value"]) for c in measure_checks() if c["measure"] in ("containment", "count", "fraction")]
        B.release(("body",)); world.wait(1.0)
        B.stage("released")
    R["ok"] = True
except Exception as e:  # noqa: BLE001
    import traceback
    R["ok"] = False; R["error"] = f"{type(e).__name__}: {e}"; R["traceback"] = traceback.format_exc()[-3000:]
    log("PACK ERROR", R["error"])
    world._s.deadline = None
for B in BAGS + SOFTS:
    try:
        if getattr(B, "tray_park", None):
            B.tray_park()
        B.release()
    except Exception:  # noqa: BLE001
        pass
try:
    world.wait(2.0)
    R["checks_final"] = measure_checks()
    st_ = dump_final()
    R["final_state"] = {"poses": len(st_["poses"]), "deformables": len(st_["deformables"]),
                        "non_finite": [k for k, v in list(st_["poses"].items()) + list(st_["deformables"].items()) if not v["finite"]]}
except Exception as e:  # noqa: BLE001
    R["dump_error"] = f"{type(e).__name__}: {e}"
R["wall_s"] = round(time.time() - T_W0, 1); R["sim_s"] = round(world.t, 2)
(OUT / "pack_run.json").write_text(json.dumps(R, indent=1, default=str))
log("PACK RESULT ok", R.get("ok"), "final checks", [(c["i"], c["measure"], c["value"], c["pass"]) for c in R.get("checks_final") or []], R.get("error") or "")
