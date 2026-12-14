"""Wedge: a faceted wedge-profile sports car. One straight line from a sharp, low nose up to a flat
kammback tail, a crease down each flank, a raked flat windscreen, a lift-off targa roof panel, rubber
bumpers, a ducktail, slot headlights in the nose and twin square tail-light clusters. Original design for
this game.

Parts that tear off: targa roof, front and rear bumpers, ducktail, mirrors.
"""
import math

import bmesh

import carkit as K

ID = 'wedge'

AXLE_F, AXLE_R = 1.30, -1.30
RF, RR = 0.31, 0.34
TWF, TWR = 0.23, 0.28
TRACK_F, TRACK_R = 0.80, 0.81


def hsec(zb, w, crease, belt, cw, cwt, top):
    """Half section, 8 points bottom centre -> top centre, mirrored to a 14-point loop.
    Faces per side: 0 floor, 1 rocker, 2 lower flank, 3 upper flank, 4 deck edge, 5 greenhouse, 6 roof."""
    half = [(0.0, zb), (w - 0.06, zb), (w, zb + 0.08), (w + 0.015, crease), (w - 0.03, belt),
            (cw, belt + 0.01), (cwt, top - 0.03), (0.0, top)]
    return half + [(-x, y) for x, y in reversed(half[1:-1])]


def side_face(i):
    return (i, 1) if i < 7 else (13 - i, -1)


def face_mat(tag, i):
    f, _ = side_face(i)
    if f == 0:
        return 'Underbody'
    if f == 1:
        return 'Trim'
    if f == 5 and tag == 'cab':
        return 'Trim'
    if f == 6 and tag in ('screen', 'rear_win', 'cab'):
        return 'Trim'  # glass behind the windscreen/rear window, roof opening under the targa panel
    return 'Paint'


def stations():
    return [
        (-2.20, hsec(0.30, 0.90, 0.62, 0.90, 0.72, 0.60, 0.93), 'tail'),
        (-2.14, hsec(0.20, 0.94, 0.62, 0.92, 0.74, 0.62, 0.95), 'deck'),
        (-0.85, hsec(0.17, 0.95, 0.60, 0.90, 0.74, 0.62, 0.97), 'rear_win'),
        (-0.35, hsec(0.16, 0.95, 0.58, 0.86, 0.74, 0.60, 1.15), 'cab'),
        (0.45, hsec(0.16, 0.95, 0.56, 0.84, 0.74, 0.60, 1.14), 'screen'),
        (1.05, hsec(0.16, 0.94, 0.52, 0.76, 0.72, 0.60, 0.78), 'hood'),
        (1.95, hsec(0.20, 0.92, 0.44, 0.56, 0.70, 0.56, 0.58), 'nose'),
        (2.20, hsec(0.26, 0.84, 0.38, 0.46, 0.64, 0.52, 0.48), None),
    ]


def faces_of(faces, tag, f, side=None):
    out = []
    for i, fl in faces[tag].items():
        n, s = side_face(i)
        if n == f and (side is None or s == side):
            out += fl
    return out


def wheel_into(part, to_space, side, radius, width):
    """Tyre on a flat dial rim with a ring of round vents. side: +1 if the outer face is +axial."""
    hw, s = width / 2, side
    rim_r = radius - 0.11
    tyre = [(-hw, rim_r, False), (-hw, radius - 0.04, False), (-hw + 0.03, radius, False),
            (hw - 0.03, radius, False), (hw, radius - 0.04, False), (hw, rim_r, False)]
    part.revolve(tyre, 40, to_space, ['Tire'], closed=True)
    face = s * (hw - 0.02)
    rim = [(-s * (hw - 0.03), rim_r, False), (face, rim_r, False), (face, rim_r - 0.03, False),
           (face + s * 0.008, 0.06, False)]
    part.revolve(rim, 32, to_space, ['Rim', 'Rim', 'Rim'], cap_end='Metal')
    part.revolve([(-s * (hw - 0.03), rim_r, False), (-s * (hw - 0.03), 0.02, False)], 24, to_space,
                 ['Trim'], cap_end='Trim')  # back of the rim
    for k in range(8):  # vents in the dial
        a = 2 * math.pi * (k + 0.5) / 8
        u, v = 0.13 * math.cos(a), 0.13 * math.sin(a)
        part.tube(to_space(face + s * 0.004, u, v), to_space(face + s * 0.012, u, v), 0.032, 'Trim', seg=8)


def build(root):
    obs = []
    body = K.Part('Body')
    faces = K.loft(body, stations(), face_mat, cap_rear='Paint', cap_front='Grille')
    bmesh.ops.recalc_face_normals(body.bm, faces=body.bm.faces[:])
    body.bm.normal_update()
    glass = [
        K.glass_from_faces('Glass_Front', faces_of(faces, 'screen', 6), inset=0.05),
        K.glass_from_faces('Glass_Rear', faces_of(faces, 'rear_win', 6), inset=0.06),
        K.glass_from_faces('Glass_L', faces_of(faces, 'cab', 5, 1), inset=0.04),
        K.glass_from_faces('Glass_R', faces_of(faces, 'cab', 5, -1), inset=0.04),
    ]
    arches = []
    for z, r, y, x0 in ((AXLE_F, RF + 0.035, RF, 0.66), (AXLE_R, RR + 0.04, RR, 0.64)):
        for side in (1, -1):
            arches.append(((side * x0, y, z), (side * 1.40, y, z), r))
    K.boolean_cut(body, arches)

    for side in (1, -1):
        body.box((side * 0.962, 0.70, -0.62), (0.03, 0.12, 0.40), 'Void')       # flank scoop
    body.box((0, 0.36, 2.205), (1.20, 0.05, 0.02), 'Void')                       # lower intake slot
    for x in (-0.22, 0.22):
        body.tube((x, 0.30, -2.18), (x, 0.30, -2.30), 0.04, 'Metal', seg=12)     # exhausts
    obs.append(K.to_object(body, root, max_edge=0.18))
    for g in glass:
        obs.append(K.to_object(g, root, max_edge=0.25))

    for i, side in enumerate((1, -1)):
        p = K.Part(f'Light_F{i + 1}')
        p.box((side * 0.42, 0.43, 2.205), (0.40, 0.06, 0.02), 'Headlight')
        obs.append(K.to_object(p, root))
    for i, side in enumerate((1, -1)):  # twin square clusters, three lamps each
        p = K.Part(f'Light_R{i + 1}')
        for x in (0.40, 0.56, 0.72):
            p.box((side * x, 0.78, -2.205), (0.13, 0.13, 0.02), 'Taillight')
        obs.append(K.to_object(p, root))

    roof = K.Part('Loose_TargaRoof')
    roof.box((0, 1.155, 0.05), (1.10, 0.03, 0.72), 'Paint')
    obs.append(K.to_object(roof, root, max_edge=0.2))
    bf = K.Part('Loose_BumperF')
    bf.box((0, 0.30, 2.23), (1.70, 0.12, 0.10), 'Trim')
    obs.append(K.to_object(bf, root, max_edge=0.2))
    br = K.Part('Loose_BumperR')
    br.box((0, 0.36, -2.235), (1.74, 0.12, 0.10), 'Trim')
    obs.append(K.to_object(br, root, max_edge=0.2))
    duck = K.Part('Loose_Ducktail')
    duck.box((0, 0.962, -2.10), (1.50, 0.04, 0.20), 'Paint', tilt=10)
    obs.append(K.to_object(duck, root, max_edge=0.2))
    for name, side in (('Loose_MirrorL', 1), ('Loose_MirrorR', -1)):
        m = K.Part(name)
        m.tube((side * 0.70, 0.88, 0.40), (side * 0.86, 0.92, 0.38), 0.018, 'Trim')
        m.box((side * 0.90, 0.93, 0.37), (0.08, 0.09, 0.15), 'Trim')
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
