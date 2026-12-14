"""Streamliner: a flat-sided salt-flat record car. Long chisel nose with the front wheels in arches,
slab sides, a small faceted canopy set far back over the rear axle with a headrest fairing behind it,
rear wheel spats, and a chopped flat tail carrying twin parachute canisters. A pitot probe sticks out
of the nose. Original design for this game.

Parts that tear off: both parachute canisters, both rear wheel spats, the pitot probe.
"""
import math

import bmesh

import carkit as K

ID = 'streamliner'

AXLE_F, AXLE_R = 1.70, -1.40
RF, RR = 0.28, 0.32
TWF, TWR = 0.20, 0.26
TRACK_F, TRACK_R = 0.70, 0.72


def hsec(zb, w, mid, belt, crown, cw, deck, cs, top):
    """9-point half section (as the endurance car): faces per side 0 floor, 1 rocker, 2 lower side,
    3 upper side, 4 shoulder, 5 deck edge, 6 canopy side, 7 canopy top."""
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
    return 'Paint'


def stations():
    return [
        (-2.30, hsec(0.22, 0.80, 0.42, 0.66, 0.71, 0.40, 0.74, 0.80, 0.82), 'tail'),
        (-1.40, hsec(0.14, 0.87, 0.44, 0.72, 0.77, 0.42, 0.80, 0.90, 0.94), 'fairing'),   # headrest fairing
        (-1.22, hsec(0.14, 0.87, 0.44, 0.72, 0.77, 0.42, 0.80, 1.00, 1.04), 'canopy'),
        (-0.80, hsec(0.14, 0.87, 0.44, 0.71, 0.76, 0.42, 0.79, 1.01, 1.05), 'screen'),
        (-0.30, hsec(0.14, 0.87, 0.44, 0.70, 0.75, 0.42, 0.77, 0.80, 0.81), 'hood'),
        (0.80, hsec(0.14, 0.86, 0.42, 0.67, 0.71, 0.40, 0.73, 0.74, 0.75), 'hood'),
        (AXLE_F, hsec(0.14, 0.80, 0.38, 0.62, 0.66, 0.36, 0.68, 0.68, 0.68), 'nose'),
        (2.45, hsec(0.15, 0.66, 0.30, 0.44, 0.47, 0.30, 0.47, 0.47, 0.47), 'tip'),
        (2.70, hsec(0.16, 0.50, 0.30, 0.34, 0.35, 0.22, 0.35, 0.35, 0.35), None),       # chisel tip
    ]


def faces_of(faces, tag, f, side=None):
    out = []
    for i, fl in faces[tag].items():
        n, s = side_face(i)
        if n == f and (side is None or s == side):
            out += fl
    return out


def spat(name, side):
    """A skirt over the rear wheel opening, following the arch."""
    p = K.Part(name)
    r = RR + 0.07
    outline = [(AXLE_R + r * math.cos(math.radians(a)), max(0.15, RR + r * math.sin(math.radians(a))))
               for a in range(-15, 196, 15)]
    x0 = side * 0.895
    p.prism(outline, x0, x0 + side * 0.022, 'Paint')
    return p


def wheel_into(part, to_space, side, radius, width):
    """Narrow tyre on a polished rim with eight thin straight spokes. side: +1 if the outer face is +axial."""
    hw, s = width / 2, side
    rim_r = radius - 0.07
    tyre = [(-hw, rim_r, False), (-hw, radius - 0.03, False), (-hw + 0.02, radius, False),
            (hw - 0.02, radius, False), (hw, radius - 0.03, False), (hw, rim_r, False)]
    part.revolve(tyre, 40, to_space, ['Tire'], closed=True)
    barrel = [(-s * (hw - 0.02), rim_r - 0.01, False), (s * (hw - 0.005), rim_r - 0.01, False),
              (s * (hw - 0.005), rim_r + 0.008, False), (s * (hw - 0.02), rim_r + 0.008, False)]
    part.revolve(barrel, 40, to_space, ['Chrome'], closed=True)
    part.revolve([(-s * (hw - 0.05), rim_r - 0.012, False), (-s * (hw - 0.055), rim_r - 0.012, False)],
                 24, to_space, ['Trim'], cap_start='Trim')
    for k in range(8):
        a = 2 * math.pi * (k + 0.5) / 8
        c, sn = math.cos(a), math.sin(a)
        part.tube(to_space(s * (hw - 0.06), 0.05 * c, 0.05 * sn),
                  to_space(s * (hw - 0.03), (rim_r - 0.015) * c, (rim_r - 0.015) * sn), 0.01, 'Rim', seg=6)
    part.revolve([(s * (hw - 0.07), 0.0, False), (s * (hw - 0.07), 0.055, False), (s * (hw - 0.02), 0.03, False)],
                 20, to_space, ['Chrome', 'Chrome'], cap_end='Chrome')  # domed hub


def build(root):
    obs = []
    body = K.Part('Body')
    faces = K.loft(body, stations(), face_mat, cap_rear='Paint', cap_front='Paint')
    bmesh.ops.recalc_face_normals(body.bm, faces=body.bm.faces[:])
    body.bm.normal_update()
    glass = [
        K.glass_from_faces('Glass_Front', faces_of(faces, 'screen', 7), inset=0.04),
        K.glass_from_faces('Glass_L', faces_of(faces, 'canopy', 6, 1), inset=0.03),
        K.glass_from_faces('Glass_R', faces_of(faces, 'canopy', 6, -1), inset=0.03),
    ]
    arches = []
    for z, r, y, x0 in ((AXLE_F, RF + 0.03, RF, 0.58), (AXLE_R, RR + 0.035, RR, 0.58)):  # x0 just inside the tyre
        for side in (1, -1):
            arches.append(((side * x0, y, z), (side * 1.40, y, z), r))
    K.boolean_cut(body, arches)
    for side in (1, -1):
        body.box((side * 0.875, 0.50, 0.25), (0.03, 0.05, 0.34), 'Void', tilt=0)     # NACA-style side scoop
        body.box((side * 0.30, 0.62, -2.31), (0.20, 0.20, 0.02), 'Void')              # chute bay recesses
    body.box((0, 0.24, 2.705), (0.30, 0.06, 0.02), 'Grille')                          # nose intake
    body.box((0, 0.17, -2.26), (1.30, 0.05, 0.12), 'Underbody', tilt=-10)            # tail floor lip
    obs.append(K.to_object(body, root, max_edge=0.18))
    for g in glass:
        obs.append(K.to_object(g, root, max_edge=0.25))

    for i, side in enumerate((1, -1)):
        p = K.Part(f'Light_F{i + 1}')
        p.box((side * 0.30, 0.30, 2.703), (0.20, 0.04, 0.02), 'Headlight')          # slot lamps in the chisel face
        obs.append(K.to_object(p, root))
        p = K.Part(f'Light_R{i + 1}')
        p.box((side * 0.68, 0.48, -2.305), (0.05, 0.24, 0.02), 'Taillight')         # vertical tail strips
        obs.append(K.to_object(p, root))
    g = K.Part('Glow_1')
    g.box((0, 0.165, 2.60), (0.80, 0.015, 0.03), 'Glow')                             # under-nose accent
    obs.append(K.to_object(g, root))
    g = K.Part('Glow_2')
    g.box((0, 0.30, -2.305), (0.90, 0.025, 0.02), 'Glow')                            # tail accent
    obs.append(K.to_object(g, root))

    for name, side in (('Loose_ChuteL', 1), ('Loose_ChuteR', -1)):
        c = K.Part(name)
        c.tube((side * 0.30, 0.62, -2.30), (side * 0.30, 0.62, -2.58), 0.085, 'Steel', seg=14)
        c.tube((side * 0.30, 0.62, -2.58), (side * 0.30, 0.62, -2.62), 0.085, 'Paint', seg=14, r1=0.05)
        obs.append(K.to_object(c, root))
    for name, side in (('Loose_SpatL', 1), ('Loose_SpatR', -1)):
        obs.append(K.to_object(spat(name, side), root, max_edge=0.2))
    p = K.Part('Loose_Pitot')
    p.tube((0.0, 0.40, 2.45), (0.0, 0.40, 2.98), 0.012, 'Metal', seg=8)
    p.tube((0.0, 0.40, 2.40), (0.0, 0.40, 2.46), 0.03, 'Metal', seg=8, r1=0.012)
    obs.append(K.to_object(p, root))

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
    'front': ((5.0, 2.0, 6.6), (0, 0.5, 0.3)),
    'rear': ((-4.8, 2.2, -6.2), (0, 0.5, -0.2)),
    'side': ((9.0, 0.9, 0.2), (0, 0.55, 0.2)),
    'top': ((0.01, 9.5, 0.2), (0, 0.55, 0.2)),
}
