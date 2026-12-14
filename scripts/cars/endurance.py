"""Endurance: an open-cockpit endurance prototype. Tall front and rear fender pods with a low centre
section between them, a driver's helmet behind a small wraparound screen, a roll hoop over a headrest
hump, rear wheel spats, a wide rear wing carried on endplates from the rear pods, and stacked round
lamps in the front pods. Original design for this game.

Parts that tear off: rear wing, roll hoop, both rear wheel spats, dive planes, mirrors.
"""
import math

import bmesh

import carkit as K

ID = 'endurance'

AXLE_F, AXLE_R = 1.42, -1.38
RF, RR = 0.33, 0.35
TWF, TWR = 0.26, 0.32
TRACK_F, TRACK_R = 0.82, 0.82


def hsec(zb, w, mid, belt, crown, cw, deck, cs, top):
    """Same 9-point half section as the hypercar: faces per side 0 floor, 1 rocker, 2 lower side, 3 upper
    side, 4 pod shoulder, 5 pod inner slope, 6 centre-section edge (cockpit wall), 7 centre top (tub floor)."""
    half = [(0.0, zb), (w - 0.12, zb), (w, zb + 0.12), (w + 0.02, mid), (w - 0.04, belt),
            (w - 0.24, crown), (cw, deck), (cw - 0.10, cs), (0.0, top)]
    return half + [(-x, y) for x, y in reversed(half[1:-1])]


def side_face(i):
    return (i, 1) if i < 8 else (15 - i, -1)


def face_mat(tag, i):
    f, _ = side_face(i)
    if f == 0:
        return 'Underbody'
    if f == 1:
        return 'Carbon'
    if tag == 'cockpit' and f in (6, 7):
        return 'Interior'
    return 'Paint'


def stations():
    return [
        (-2.35, hsec(0.30, 0.88, 0.45, 0.66, 0.70, 0.45, 0.66, 0.66, 0.66), 'tail'),
        (-2.20, hsec(0.16, 0.95, 0.45, 0.70, 0.76, 0.48, 0.70, 0.71, 0.72), 'deck'),
        (-1.38, hsec(0.14, 0.98, 0.48, 0.80, 0.86, 0.48, 0.70, 0.74, 0.78), 'deck'),
        (-0.55, hsec(0.13, 0.96, 0.45, 0.72, 0.76, 0.46, 0.68, 0.80, 0.86), 'headrest'),  # headrest hump
        (-0.50, hsec(0.13, 0.96, 0.45, 0.72, 0.76, 0.46, 0.68, 0.60, 0.50), 'cockpit'),   # open tub
        (0.35, hsec(0.13, 0.96, 0.45, 0.72, 0.76, 0.46, 0.68, 0.60, 0.50), 'cowl_step'),
        (0.40, hsec(0.13, 0.96, 0.44, 0.72, 0.76, 0.46, 0.68, 0.70, 0.72), 'hood'),
        (1.42, hsec(0.13, 0.96, 0.42, 0.76, 0.84, 0.44, 0.58, 0.58, 0.58), 'nose'),       # front pods
        (2.10, hsec(0.14, 0.94, 0.34, 0.50, 0.55, 0.42, 0.40, 0.38, 0.37), 'tip'),
        (2.35, hsec(0.18, 0.86, 0.32, 0.36, 0.38, 0.40, 0.33, 0.32, 0.31), None),
    ]


def windscreen(name):
    """A low wraparound screen on the cowl, raked back."""
    g = K.Part(name)
    g.sheets = True
    n = 10
    bottom, top = [], []
    for k in range(n + 1):
        a = math.radians(-62 + 124 * k / n)
        x, z = 0.44 * math.sin(a), 0.36 + 0.10 * math.cos(a)
        bottom.append(g.bm.verts.new(K.V(x, 0.70, z)))
        top.append(g.bm.verts.new(K.V(x * 0.96, 0.88, z - 0.11)))
    i = g.slot('Glass')
    for k in range(n):
        g.bm.faces.new((bottom[k], bottom[k + 1], top[k + 1], top[k])).material_index = i
    g.bm.normal_update()
    for f in g.bm.faces:  # face forward and out
        if f.normal.dot(K.V(0, 0.4, 1)) < 0:
            f.normal_flip()
    return g


def spat(name, side):
    """A skirt over the rear wheel opening, following the arch."""
    p = K.Part(name)
    r, cz, cy = RR + 0.06, AXLE_R, RR
    outline = [(cz + r * math.cos(math.radians(a)), max(0.16, cy + r * math.sin(math.radians(a))))
               for a in range(-15, 196, 15)]
    x0 = side * 0.975
    p.prism(outline, x0, x0 + side * 0.022, 'Paint')
    return p


def wheel_into(part, to_space, side, radius, width):
    """Tyre on a five-spoke centre-lock rim. side: +1 if the outer face is +axial."""
    hw, s = width / 2, side
    rim_r = radius - 0.085
    tyre = [(-hw, rim_r, False), (-hw, radius - 0.035, False), (-hw + 0.025, radius, False),
            (hw - 0.025, radius, False), (hw, radius - 0.035, False), (hw, rim_r, False)]
    part.revolve(tyre, 40, to_space, ['Tire'], closed=True)
    barrel = [(-s * (hw - 0.02), rim_r - 0.01, False), (s * (hw - 0.005), rim_r - 0.01, False),
              (s * (hw - 0.005), rim_r + 0.006, False), (s * (hw - 0.025), rim_r + 0.006, False)]
    part.revolve(barrel, 40, to_space, ['Rim'], closed=True)
    part.revolve([(-s * (hw - 0.04), rim_r - 0.012, False), (-s * (hw - 0.045), rim_r - 0.012, False)],
                 24, to_space, ['Trim'], cap_start='Trim')
    for k in range(5):
        a = 2 * math.pi * k / 5
        c, sn = math.cos(a), math.sin(a)
        for off in (-0.1, 0.1):  # two bars per spoke: a wide, flat spoke
            ca, sa = math.cos(a + off), math.sin(a + off)
            part.tube(to_space(s * (hw - 0.04), 0.07 * c, 0.07 * sn),
                      to_space(s * (hw - 0.03), (rim_r - 0.02) * ca, (rim_r - 0.02) * sa), 0.014, 'Rim', seg=6)
    part.tube(to_space(s * (hw - 0.05), 0, 0), to_space(s * (hw + 0.005), 0, 0), 0.06, 'Metal', seg=6)  # centre lock


def build(root):
    obs = []
    body = K.Part('Body')
    K.loft(body, stations(), face_mat, cap_rear='Paint', cap_front='Grille')
    arches = []
    for z, r, y, x0 in ((AXLE_F, RF + 0.035, RF, 0.68), (AXLE_R, RR + 0.04, RR, 0.66)):
        for side in (1, -1):
            arches.append(((side * x0, y, z), (side * 1.40, y, z), r))
    K.boolean_cut(body, arches)
    for side in (1, -1):
        body.box((side * 0.99, 0.17, 0.0), (0.05, 0.05, 1.7), 'Carbon')            # side skirt
        body.box((side * 0.985, 0.50, -0.95), (0.03, 0.16, 0.34), 'Void')         # radiator outlet
    body.box((0, 0.22, -2.30), (1.40, 0.06, 0.30), 'Underbody', tilt=-14)        # diffuser floor
    body.tube((0, 0.42, -2.30), (0, 0.42, -2.42), 0.055, 'Metal', seg=12)         # exhaust
    obs.append(K.to_object(body, root, max_edge=0.18))
    obs.append(K.to_object(windscreen('Glass_Front'), root, max_edge=0.25))

    drv = K.Part('Driver')
    drv.sphere((0, 0.80, -0.22), 0.14, 'Helmet', squash=(0.9, 1.0, 1.08))
    drv.box((0, 0.81, -0.105), (0.18, 0.06, 0.03), 'Void', tilt=-20)            # visor
    drv.box((0, 0.62, -0.30), (0.30, 0.10, 0.22), 'Interior')                    # shoulders
    obs.append(K.to_object(drv, root))

    for i, x in enumerate((0.64, 0.46, -0.64, -0.46)):  # stacked pairs on the black nose panel
        p = K.Part(f'Light_F{i + 1}')
        p.tube((x, 0.28, 2.345), (x, 0.28, 2.37), 0.05, 'Headlight', seg=12)
        obs.append(K.to_object(p, root))
    for i, side in enumerate((1, -1)):
        p = K.Part(f'Light_R{i + 1}')
        for x in (0.52, 0.68):
            p.tube((side * x, 0.52, -2.36), (side * x, 0.52, -2.33), 0.06, 'Taillight', seg=12)
        obs.append(K.to_object(p, root))
        g = K.Part(f'Glow_{i + 1}')
        g.box((side * 0.985, 0.60, 0.05), (0.02, 0.05, 0.16), 'Glow')               # position light
        obs.append(K.to_object(g, root))

    wing = K.Part('Loose_Wing')
    for side in (1, -1):
        wing.box((side * 0.86, 0.94, -2.14), (0.02, 0.28, 0.46), 'Carbon')          # endplates on the pods
    wing.box((0, 1.04, -2.12), (1.70, 0.035, 0.36), 'Carbon', tilt=-6)
    wing.box((0, 1.075, -2.29), (1.70, 0.02, 0.06), 'Carbon', tilt=-40)            # gurney flap
    obs.append(K.to_object(wing, root, max_edge=0.2))
    hoop = K.Part('Loose_RollHoop')
    for side in (1, -1):
        hoop.tube((side * 0.24, 0.66, -0.44), (side * 0.22, 0.98, -0.44), 0.025, 'Metal')
    hoop.tube((-0.22, 0.98, -0.44), (0.22, 0.98, -0.44), 0.025, 'Metal')
    obs.append(K.to_object(hoop, root))
    for name, side in (('Loose_SpatL', 1), ('Loose_SpatR', -1)):
        obs.append(K.to_object(spat(name, side), root, max_edge=0.2))
    for name, side in (('Loose_DivePlaneL', 1), ('Loose_DivePlaneR', -1)):
        d = K.Part(name)
        d.box((side * 0.93, 0.30, 2.02), (0.14, 0.015, 0.20), 'Carbon', tilt=12)
        obs.append(K.to_object(d, root))
    for name, side in (('Loose_MirrorL', 1), ('Loose_MirrorR', -1)):
        m = K.Part(name)
        m.tube((side * 0.62, 0.80, 0.60), (side * 0.62, 0.92, 0.58), 0.016, 'Carbon')
        m.box((side * 0.63, 0.95, 0.57), (0.14, 0.06, 0.09), 'Paint')
        obs.append(K.to_object(m, root))

    wheels = {}
    for name, (x, z, r, tw) in {'Wheel_FL': (TRACK_F, AXLE_F, RF, TWF), 'Wheel_FR': (-TRACK_F, AXLE_F, RF, TWF),
                                'Wheel_RL': (TRACK_R, AXLE_R, RR, TWR), 'Wheel_RR': (-TRACK_R, AXLE_R, RR, TWR)}.items():
        side = 1.0 if x > 0 else -1.0
        wp = K.Part(name)
        wheel_into(wp, lambda ax, u, v: (ax, v, u), side, r, tw)
        obs.append(K.to_object(wp, root, location=(x, r, z)))
        wheels[name] = (x, r, z, r)
    return obs, wheels


PREVIEWS = {
    'front': ((5.0, 2.0, 6.2), (0, 0.55, 0.2)),
    'rear': ((-4.8, 2.2, -6.0), (0, 0.55, -0.2)),
    'side': ((8.5, 0.9, 0.0), (0, 0.6, 0.0)),
    'top': ((0.01, 9.0, 0.0), (0, 0.6, 0.0)),
}
