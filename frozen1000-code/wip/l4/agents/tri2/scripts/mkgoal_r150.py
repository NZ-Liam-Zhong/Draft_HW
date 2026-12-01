#!/usr/bin/env python3
"""mkgoal_r150.py <run_dir>: goal_fix.json for R150 = prev goal (tower on chair, cards/cover seated) + the five rear
cables plugged: capsule 0 at its rss.plug mated pose in the goal socket pose, the chain led straight out of the port
(+x of the case, the tower's rear), hanging straight down (usb first clears the plug below it), to the carpet and laid along it (+x).
Capsule frames are parallel-transported (zero twist between neighbours, as the rope joints rest)."""
import json, sys, math
import numpy as np

D = sys.argv[1]
OFF = np.array([0.0, 0.0, 0.77])          # twin world -> exported USD world (cell surface_z)
FLOOR_Z = 0.006                           # carpet top (USD world)
rest = json.load(open(f'{D}/twin/assets/rest_cables.json'))['cables']
goal = json.load(open(f'{D}/prev/doability/goal.json'))
P = goal['poses']
SOCK = {'computer_case': '/root/Robots/computer_case_assembly/computer_case', 'graphics_card': '/root/Objects/graphics_card'}
# must match twin_fix/scene.py PLUGS
PLUGS = {'power_cable': ('computer_case', (.025, 0., 0.), .0035, 0.),
         'display_cable': ('graphics_card', (.147, 0., .001), .0027, 0.),
         'network_cable': ('computer_case', (.017, .087, .0845), .0023, 0.),
         'usb_cable': ('computer_case', (.024, .084, .0525), .002, .03),
         'peripheral_cable': ('computer_case', (.032, .111, .0525), .002, 0.)}

def qmul(a, b):
    ax, ay, az, aw = a; bx, by, bz, bw = b
    return np.array((aw*bx+ax*bw+ay*bz-az*by, aw*by-ax*bz+ay*bw+az*bx, aw*bz+ax*by-ay*bx+az*bw, aw*bw-ax*bx-ay*by-az*bz))
def qinv(q): return np.array((-q[0], -q[1], -q[2], q[3]))
def qrot(q, v): return qmul(qmul(q, np.r_[v, 0.]), qinv(q))[:3]
def qmin(a, b):
    a = a/np.linalg.norm(a); b = b/np.linalg.norm(b); c = float(a @ b)
    if c > 1-1e-12: return np.array((0., 0., 0., 1.))
    ax = np.cross(a, b); q = np.r_[ax, 1.+c]; return q/np.linalg.norm(q)
def qz_to(d): return qmin(np.array((0., 0., 1.)), d)
QPORT = np.array((.5, .5, .5, .5))

def path_dirs(n_seg, L, start, d0, run, z_floor):
    """node positions: from start along d0 (horizontal) for `run`, quarter bend r=.05 down, straight down to z_floor,
    then along d0 on the floor."""
    nodes = [start]; pos = start.copy(); s_run = 0.0; R = .01; down = np.array((0., 0., -1.))
    phase = 'run' if run > 0 else 'bend'; ang = 0.0
    for i in range(n_seg):
        l = L[i]
        if phase == 'run':
            pos = pos + d0*l; s_run += l
            if s_run >= run: phase = 'bend'
        elif phase == 'bend':
            dang = l/R; ang = min(ang + dang, math.pi/2)
            d = math.cos(ang)*d0 + math.sin(ang)*down
            pos = pos + d*l
            if ang >= math.pi/2 - 1e-9: phase = 'drop'
        elif phase == 'drop':
            if pos[2] - l <= z_floor:
                # land: finish this segment as the turn onto the floor along d0
                h = pos[2] - z_floor; h = max(h, 0.0); w = math.sqrt(max(l*l - h*h, 0.0))
                pos = pos + down*h + d0*w; phase = 'floor'
            else:
                pos = pos + down*l
        else:
            pos = pos + d0*l
        nodes.append(pos.copy())
    return np.array(nodes)

out_capsules = {}
for name, (sock, at, r, run) in PLUGS.items():
    sp = np.asarray(P[SOCK[sock]][:3], float); sq = np.asarray(P[SOCK[sock]][3:7], float)
    n = np.asarray(rest[name]['nodes'], float); L = np.linalg.norm(np.diff(n, axis=0), axis=1)
    qb = qz_to(n[1]-n[0]); fb = qmul(qinv(qb), np.asarray(rest[name]['fitting_world_quat'], float))
    qm = qmul(QPORT, qinv(fb))                         # mated quat in the socket frame
    c0 = sp + qrot(sq, np.asarray(at, float)); q0 = qmul(sq, qm)
    d0 = qrot(q0, np.array((0., 0., 1.)))               # capsule z: out of the port
    d0h = d0.copy(); d0h[2] = 0; d0h /= np.linalg.norm(d0h)
    node0 = c0 - d0*L[0]/2; node1 = c0 + d0*L[0]/2
    rest_nodes = path_dirs(len(L)-1, L[1:], node1, d0h, run, FLOOR_Z + r + .001)
    nodes = np.vstack([node0[None], rest_nodes])
    q = q0; caps = []
    for i in range(len(L)):
        d = nodes[i+1]-nodes[i]
        if i > 0:
            dprev = nodes[i]-nodes[i-1]; q = qmul(qmin(dprev, d), q)
        caps.append((0.5*(nodes[i]+nodes[i+1]), q/np.linalg.norm(q), r, nodes[i], nodes[i+1]))
    out_capsules[name] = caps
    for i, (c, qq, _, _, _) in enumerate(caps):
        P[f'/root/Objects/{name}_edge_body_{i}'] = [float(v) for v in c] + [float(v) for v in qq]
# clearance between cables (segment-segment distance)
def segdist(p1, q1, p2, q2):
    from itertools import product
    best = 1e9
    for t in np.linspace(0, 1, 9):
        a = p1 + (q1-p1)*t
        u = q2-p2; s = np.clip(((a-p2)@u)/(u@u), 0, 1); best = min(best, np.linalg.norm(a-(p2+u*s)))
    return best
names = list(out_capsules); worst = []
for i in range(len(names)):
    for j in range(i+1, len(names)):
        m = min(segdist(a[3], a[4], b[3], b[4]) for a in out_capsules[names[i]] for b in out_capsules[names[j]])
        worst.append((round(m, 4), names[i], names[j]))
print('min inter-cable clearance (centreline):', sorted(worst)[:4])
for name, caps in out_capsules.items():
    zs = [c[0][2] for c in caps]; print(name, 'caps', len(caps), 'c0', np.round(caps[0][0], 4), 'lowest z', round(min(zs), 4), 'end', np.round(caps[-1][0], 3))
goal.setdefault('mechanisms', {})
for name in PLUGS: goal['mechanisms'][f'{name}_plug'] = 'plugged'
goal['_note'] = 'tri2 R150: prev L1 goal + five rear cables plugged (mkgoal_r150.py)'
json.dump(goal, open(f'{D}/goal_fix.json', 'w'), indent=1)
print('wrote', f'{D}/goal_fix.json', len(P), 'poses')
