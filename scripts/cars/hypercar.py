"""Hypercar: a low, wide mid-engine car with a teardrop canopy, raised front fenders, wide rear haunches,
black side intakes with accent light lines, and a fastback window over the engine. Original design for
this game.

Parts that tear off: splitter, canards, mirrors, rear wing.
"""
import math

import bmesh

import carkit as K

ID = 'hypercar'

AXLE_F, AXLE_R = 1.38, -1.37
RF, RR = 0.34, 0.36          # wheel radius front / rear
TWF, TWR = 0.27, 0.32        # tyre width front / rear
TRACK_F, TRACK_R = 0.85, 0.86


def hsec(zb, w, mid, belt, crown, cw, deck, cs, top):
    """Half section, 9 points from bottom centre to top centre (x >= 0), mirrored to a 16-point loop.
    Faces per side: 0 floor, 1 rocker, 2 lower side, 3 upper side, 4 fender shoulder, 5 fender inner slope,
    6 canopy side, 7 roof."""
    half = [(0.0, zb), (w - 0.12, zb), (w, zb + 0.12), (w + 0.02, mid), (w - 0.04, belt),
            (w - 0.24, crown), (cw, deck), (cw - 0.10, cs), (0.0, top)]
    return half + [(-x, y) for x, y in reversed(half[1:-1])]


def side_face(i):
    """Loop face index -> (per-side face number, side +1 left / -1 right)."""
    return (i, 1) if i < 8 else (15 - i, -1)


def face_mat(tag, i):
    f, _ = side_face(i)
    if f == 0:
        return 'Underbody'
    if f == 1:
        return 'Carbon'
    if f == 6 and tag == 'cab':
        return 'Trim'
    if f == 7 and tag in ('screen', 'rear_win'):
        return 'Trim'
    if f == 7 and tag == 'cab':
        return 'Carbon'
    return 'Paint'


def stations():
    return [
        (-2.30, hsec(0.30, 0.92, 0.48, 0.74, 0.78, 0.55, 0.80, 0.80, 0.80), 'tail'),
        (-2.15, hsec(0.16, 0.98, 0.48, 0.76, 0.80, 0.58, 0.84, 0.85, 0.85), 'deck'),
        (-1.37, hsec(0.14, 1.02, 0.50, 0.80, 0.86, 0.60, 0.86, 0.90, 0.92), 'rear_win'),
        (-0.25, hsec(0.12, 1.00, 0.45, 0.70, 0.74, 0.64, 0.74, 1.04, 1.12), 'cab'),
        (0.55, hsec(0.12, 1.00, 0.45, 0.70, 0.74, 0.64, 0.74, 1.04, 1.12), 'screen'),
        (1.15, hsec(0.13, 0.98, 0.42, 0.70, 0.74, 0.58, 0.72, 0.74, 0.74), 'hood'),
        (1.40, hsec(0.13, 1.00, 0.42, 0.75, 0.79, 0.55, 0.64, 0.64, 0.63), 'hood'),
        (1.95, hsec(0.14, 0.98, 0.40, 0.62, 0.64, 0.52, 0.56, 0.54, 0.53), 'nose'),
        (2.30, hsec(0.20, 0.88, 0.34, 0.40, 0.42, 0.45, 0.40, 0.39, 0.38), None),
    ]


def faces_of(faces, tag, f, side=None):
    out = []
    for i, fl in faces[tag].items():
        n, s = side_face(i)
        if n == f and (side is None or s == side):
            out += fl
    return out


def wheel_into(part, to_space, side, radius, width):
    """Low-profile slick on a ten-spoke rim. side: +1 if the outer face is +axial."""
    hw, s = width / 2, side
    rim_r = radius - 0.09
    tyre = [(-hw, rim_r, False), (-hw, radius - 0.035, False), (-hw + 0.025, radius, False),
            (hw - 0.025, radius, False), (hw, radius - 0.035, False), (hw, rim_r, False)]
    part.revolve(tyre, 40, to_space, ['Tire'], closed=True)
    barrel = [(-s * (hw - 0.02), rim_r - 0.01, False), (s * (hw - 0.005), rim_r - 0.01, False),
              (s * (hw - 0.005), rim_r + 0.008, False), (s * (hw - 0.025), rim_r + 0.008, False)]
    part.revolve(barrel, 40, to_space, ['Rim'], closed=True)
    part.revolve([(-s * (hw - 0.04), rim_r - 0.012, False), (-s * (hw - 0.045), rim_r - 0.012, False)],
                 24, to_space, ['Trim'], cap_start='Trim')  # dark disc behind the spokes
    hub = [(s * (hw - 0.06), 0.0, False), (s * (hw - 0.06), 0.065, False), (s * (hw - 0.02), 0.06, False)]
    part.revolve(hub[1:], 20, to_space, ['Metal', 'Metal'], cap_end='Metal')
    for k in range(10):
        a = 2 * math.pi * k / 10
        c, sn = math.cos(a), math.sin(a)
        p0 = to_space(s * (hw - 0.035), 0.06 * c, 0.06 * sn)
        p1 = to_space(s * (hw - 0.03), (rim_r - 0.02) * c, (rim_r - 0.02) * sn)
        part.tube(p0, p1, 0.016, 'Rim', seg=6)


def build(root):
    obs = []
    body = K.Part('Body')
    faces = K.loft(body, stations(), face_mat, cap_rear='Paint', cap_front='Grille')
    bmesh.ops.recalc_face_normals(body.bm, faces=body.bm.faces[:])
    body.bm.normal_update()
    glass = [
        K.glass_from_faces('Glass_Front', faces_of(faces, 'screen', 7), inset=0.05),
        K.glass_from_faces('Glass_Rear', faces_of(faces, 'rear_win', 7), inset=0.08),
        K.glass_from_faces('Glass_L', faces_of(faces, 'cab', 6, 1), inset=0.04),
        K.glass_from_faces('Glass_R', faces_of(faces, 'cab', 6, -1), inset=0.04),
    ]
    # wheel arches, cut through the outer part of the body on both sides
    arches = []
    for z, r, x0 in ((AXLE_F, RF + 0.035, 0.69), (AXLE_R, RR + 0.04, 0.67)):  # x0: just inside the tyre
        y = RF if z > 0 else RR
        for side in (1, -1):
            arches.append(((side * x0, y, z), (side * 1.40, y, z), r))
    K.boolean_cut(body, arches)

    for side in (1, -1):
        body.box((side * 1.005, 0.50, -0.70), (0.05, 0.22, 0.46), 'Void')        # side intake
        body.box((side * 0.99, 0.18, 0.0), (0.06, 0.05, 1.9), 'Carbon')          # side skirt
    for x in (-0.6, -0.3, 0.0, 0.3, 0.6):
        body.box((x, 0.20, -2.24), (0.02, 0.14, 0.22), 'Carbon')                  # diffuser fins
    for z in (-1.60, -1.74, -1.88, -2.02):
        deck = 0.85 + (z + 2.15) / 0.78 * 0.07  # deck height between the -2.15 and -1.37 stations
        body.box((0, deck + 0.004, z), (0.70, 0.02, 0.06), 'Void')                # engine louvres
    for x in (-0.12, 0.12):
        body.tube((x, 0.36, -2.22), (x, 0.36, -2.36), 0.05, 'Metal', seg=12)       # exhausts
    obs.append(K.to_object(body, root, max_edge=0.18))
    for g in glass:
        obs.append(K.to_object(g, root, max_edge=0.25))

    # accent lines above the side intakes (the game colours Glow with the car's neon accent)
    for i, side in enumerate((1, -1)):
        g = K.Part(f'Glow_{i + 1}')
        g.box((side * 1.03, 0.635, -0.72), (0.02, 0.022, 0.56), 'Glow')
        obs.append(K.to_object(g, root))

    for i, side in enumerate((1, -1)):
        p = K.Part(f'Light_F{i + 1}')
        p.box((side * 0.70, 0.565, 2.08), (0.30, 0.03, 0.20), 'Headlight', tilt=32)
        obs.append(K.to_object(p, root))
        p = K.Part(f'Light_R{i + 1}')
        p.box((side * 0.52, 0.68, -2.305), (0.52, 0.045, 0.02), 'Taillight')
        obs.append(K.to_object(p, root))

    sp = K.Part('Loose_Splitter')
    sp.box((0, 0.13, 2.27), (1.70, 0.03, 0.26), 'Carbon')
    obs.append(K.to_object(sp, root, max_edge=0.2))
    for name, side in (('Loose_CanardL', 1), ('Loose_CanardR', -1)):
        c = K.Part(name)
        c.box((side * 0.86, 0.33, 2.17), (0.16, 0.02, 0.14), 'Carbon')
        c.box((side * 0.88, 0.26, 2.14), (0.13, 0.02, 0.12), 'Carbon')
        obs.append(K.to_object(c, root))
    for name, side in (('Loose_MirrorL', 1), ('Loose_MirrorR', -1)):
        m = K.Part(name)
        m.tube((side * 0.64, 0.82, 0.50), (side * 0.80, 0.86, 0.45), 0.018, 'Carbon')
        m.box((side * 0.84, 0.87, 0.44), (0.10, 0.08, 0.14), 'Paint')
        obs.append(K.to_object(m, root))
    wing = K.Part('Loose_Wing')
    for x in (-0.38, 0.38):
        wing.box((x, 0.98, -2.05), (0.03, 0.30, 0.12), 'Carbon')                  # struts
    wing.box((0, 1.14, -2.10), (1.76, 0.035, 0.32), 'Carbon')                     # main plane
    wing.box((0, 1.19, -2.22), (1.76, 0.025, 0.12), 'Carbon')                     # flap
    for x in (-0.89, 0.89):
        wing.box((x, 1.13, -2.12), (0.02, 0.20, 0.40), 'Carbon')                  # endplates
    obs.append(K.to_object(wing, root, max_edge=0.2))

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
