"""Rally truck: a short, tall desert truck with a narrow body, black fender flares over exposed knobbly
tyres, a crew cab and a flat rear deck carrying a spare. Original design for this game.

Parts that tear off: bull bar, snorkel, roof rack, spare wheel, mirrors, mudflaps.
"""
import math

import bmesh

import carkit as K

ID = 'rally'

R = 0.47        # wheel radius
TW = 0.32       # tyre width
TRACK = 0.86    # wheel centre x
AXLE = 1.50     # axle z (wheelbase 3.0)

WIN = {'win1', 'win2'}       # side windows (greenhouse faces 3 and 8)
ROOF_GLASS = {'screen', 'rear_win'}  # windscreen and cab back window (roof faces 5 and 6)


def face_mat(tag, i):
    if i in (0, 11):
        return 'Underbody'
    if i in (1, 10):
        return 'Trim'  # black rocker cladding
    if i in (3, 8) and tag in WIN:
        return 'Trim'
    if i in (5, 6) and tag in ROOF_GLASS:
        return 'Trim'
    return 'Paint'


def body_stations():
    S = K.section
    deck = dict(zb=0.58, w=0.66, belt=1.18, wt=0.62, top=1.30)
    cab = dict(zb=0.58, w=0.66, belt=1.18, wt=0.56, top=1.86)
    return [
        (-2.15, S(0.70, 0.62, 1.14, 0.58, 1.26), 'tail'),
        (-2.10, S(**deck), 'deck'),
        (-0.56, S(**deck), 'rear_win'),   # vertical cab back wall: rear window
        (-0.52, S(**cab), 'c_pillar'),
        (-0.46, S(**cab), 'win2'),
        (0.02, S(**cab), 'b_pillar'),
        (0.10, S(**cab), 'win1'),
        (0.52, S(**cab), 'a_pillar'),
        (0.58, S(**cab), 'screen'),       # raked windscreen down to the cowl
        (1.10, S(0.58, 0.66, 1.18, 0.62, 1.30), 'hood'),
        (1.95, S(0.62, 0.66, 1.14, 0.62, 1.24), 'nose'),
        (2.08, S(0.72, 0.62, 1.06, 0.58, 1.15), None),
    ]


def fender(part, axle_z, side):
    """A box-section arch over the wheel, outboard of the body."""
    x0, x1 = side * 0.64, side * (TRACK + TW / 2 + 0.035)
    rin, rout = R + 0.06, R + 0.14
    a0, a1, n = math.radians(-8), math.radians(188), 18
    rings = []
    for k in range(n + 1):
        a = a0 + (a1 - a0) * k / n
        c, s = math.cos(a), math.sin(a)
        pts = [(x0, rin), (x1, rin), (x1, rout), (x0, rout)]
        rings.append([part.bm.verts.new(K.V(x, R + rr * s, axle_z + rr * c)) for x, rr in pts])
    m = part.slot('Trim')
    for k in range(n):
        for i in range(4):
            j = (i + 1) % 4
            part.bm.faces.new((rings[k][i], rings[k][j], rings[k + 1][j], rings[k + 1][i])).material_index = m
    part.bm.faces.new(rings[0]).material_index = m
    part.bm.faces.new(rings[-1]).material_index = m


def wheel_into(part, to_space, side=1.0, radius=R, width=TW):
    """Knobbly tyre, dished rim and beadlock ring. side: +1 if the outer face is +axial."""
    hw = width / 2
    s = side
    tyre = [(-hw, 0.30, False), (-hw, radius - 0.075, False), (-hw + 0.03, radius - 0.02, True),
            (-hw + 0.065, radius, True), (hw - 0.065, radius, True), (hw - 0.03, radius - 0.02, True),
            (hw, radius - 0.075, False), (hw, 0.30, False)]
    part.revolve(tyre, 48, to_space, ['Tire'], knob=lambda k: 0.0 if (k // 2) % 2 == 0 else -0.024, closed=True)
    rim = [(-s * (hw - 0.03), 0.10, False), (-s * (hw - 0.03), 0.30, False), (s * (hw - 0.012), 0.30, False),
           (s * (hw - 0.04), 0.255, False), (s * (hw - 0.07), 0.13, False), (s * (hw - 0.02), 0.085, False)]
    part.revolve(rim, 32, to_space, ['Rim', 'Rim', 'Rim', 'Rim', 'Metal'], cap_start='Rim', cap_end='Metal')
    ring = [(s * (hw - 0.01), 0.295, False), (s * (hw + 0.012), 0.295, False),
            (s * (hw + 0.012), 0.34, False), (s * (hw - 0.01), 0.34, False)]
    part.revolve(ring, 32, to_space, ['Metal'], closed=True)


def build(root):
    obs = []
    # ---------------- body ----------------
    body = K.Part('Body')
    faces = K.loft(body, body_stations(), face_mat, cap_rear='Paint', cap_front='Grille')
    for side in (1, -1):
        for z in (AXLE, -AXLE):
            fender(body, z, side)
        body.tube((side * 0.72, 0.55, -0.95), (side * 0.72, 0.55, 0.95), 0.045, 'Metal')  # rock sliders
        for z in (-0.85, 0.85):
            body.tube((side * 0.62, 0.55, z), (side * 0.72, 0.55, z), 0.035, 'Metal')
        body.tube((side * 0.44, 0.98, 2.065), (side * 0.44, 0.98, 2.095), 0.118, 'Chrome', seg=16)  # bezels
    body.box((0, 0.68, 2.12), (1.50, 0.22, 0.16), 'Steel')      # front bumper
    body.box((0, 0.60, 1.90), (1.10, 0.05, 0.42), 'Steel')      # skid plate
    body.box((0, 0.68, -2.17), (1.40, 0.20, 0.14), 'Steel')     # rear bumper
    body.box((0, 1.02, 2.081), (0.46, 0.20, 0.02), 'Metal')     # grille slats frame
    for y in (0.94, 1.0, 1.06, 1.12):
        body.box((0, y, 2.09), (0.42, 0.025, 0.02), 'Metal')
    bmesh.ops.recalc_face_normals(body.bm, faces=[f for f in body.bm.faces])
    body.bm.normal_update()

    glass = [
        K.glass_from_faces('Glass_Front', faces['screen'][5] + faces['screen'][6], inset=0.06),
        K.glass_from_faces('Glass_Rear', faces['rear_win'][5] + faces['rear_win'][6], inset=0.07),
        K.glass_from_faces('Glass_L1', faces['win1'][3]),
        K.glass_from_faces('Glass_R1', faces['win1'][8]),
        K.glass_from_faces('Glass_L2', faces['win2'][3]),
        K.glass_from_faces('Glass_R2', faces['win2'][8]),
    ]
    obs.append(K.to_object(body, root, max_edge=0.18))
    for g in glass:
        obs.append(K.to_object(g, root, max_edge=0.25))

    # ---------------- lights ----------------
    for i, side in enumerate((1, -1)):
        p = K.Part(f'Light_F{i + 1}')
        p.tube((side * 0.44, 0.98, 2.07), (side * 0.44, 0.98, 2.105), 0.10, 'Headlight', seg=16)
        obs.append(K.to_object(p, root))
        p = K.Part(f'Light_F{i + 3}')
        p.box((side * 0.56, 0.70, 2.205), (0.16, 0.09, 0.03), 'Headlight')
        obs.append(K.to_object(p, root))
        p = K.Part(f'Light_R{i + 1}')
        p.box((side * 0.50, 1.02, -2.158), (0.12, 0.20, 0.02), 'Taillight')
        obs.append(K.to_object(p, root))

    # ---------------- parts that tear off ----------------
    bar = K.Part('Loose_BullBar')
    for side in (1, -1):
        bar.tube((side * 0.42, 0.72, 2.24), (side * 0.42, 1.14, 2.24), 0.035, 'Metal')
        bar.tube((side * 0.42, 1.14, 2.24), (side * 0.66, 0.80, 2.18), 0.03, 'Metal')
    bar.tube((-0.46, 1.14, 2.24), (0.46, 1.14, 2.24), 0.035, 'Metal')
    bar.tube((-0.42, 0.92, 2.24), (0.42, 0.92, 2.24), 0.03, 'Metal')
    obs.append(K.to_object(bar, root))

    sn = K.Part('Loose_Snorkel')  # right side (-x), up the A-pillar
    sn.tube((-0.70, 1.02, 1.20), (-0.70, 1.30, 1.10), 0.05, 'Trim')
    sn.tube((-0.70, 1.30, 1.10), (-0.62, 1.86, 0.62), 0.05, 'Trim')
    sn.box((-0.62, 1.93, 0.64), (0.12, 0.10, 0.18), 'Trim')
    obs.append(K.to_object(sn, root))

    rack = K.Part('Loose_RoofRack')
    for side in (1, -1):
        rack.tube((side * 0.46, 1.98, -0.42), (side * 0.46, 1.98, 0.46), 0.022, 'Metal')
        for z in (-0.36, 0.40):
            rack.tube((side * 0.46, 1.86, z), (side * 0.46, 1.98, z), 0.02, 'Metal')
    for z in (-0.42, 0.02, 0.46):
        rack.tube((-0.48, 1.98, z), (0.48, 1.98, z), 0.02, 'Metal')
    rack.box((0.2, 2.07, -0.15), (0.34, 0.16, 0.42), 'Trim')
    rack.box((-0.22, 2.06, 0.12), (0.30, 0.14, 0.36), 'Steel')
    obs.append(K.to_object(rack, root))

    spare = K.Part('Loose_Spare')  # lying flat on the rear deck
    cx, cy, cz = 0.0, 1.30 + TW / 2 + 0.01, -1.36
    wheel_into(spare, lambda ax, u, v: (cx + v, cy + ax, cz + u), side=1.0, radius=0.44)
    obs.append(K.to_object(spare, root))

    for name, side in (('Loose_MirrorL', 1), ('Loose_MirrorR', -1)):
        mp = K.Part(name)
        mp.tube((side * 0.62, 1.30, 0.98), (side * 0.80, 1.38, 0.98), 0.02, 'Trim')
        mp.box((side * 0.84, 1.38, 0.96), (0.06, 0.13, 0.18), 'Trim')
        obs.append(K.to_object(mp, root))

    for name, side in (('Loose_MudflapL', 1), ('Loose_MudflapR', -1)):
        mf = K.Part(name)
        mf.box((side * TRACK, 0.40, -2.02), (0.30, 0.38, 0.015), 'Trim')
        obs.append(K.to_object(mf, root))

    # ---------------- wheels: origin at the wheel centre, axle along x ----------------
    wheels = {}
    for name, (x, z) in {'Wheel_FL': (TRACK, AXLE), 'Wheel_FR': (-TRACK, AXLE),
                         'Wheel_RL': (TRACK, -AXLE), 'Wheel_RR': (-TRACK, -AXLE)}.items():
        side = 1.0 if x > 0 else -1.0
        wp = K.Part(name)
        wheel_into(wp, lambda ax, u, v: (ax, v, u), side=side)
        obs.append(K.to_object(wp, root, location=(x, R, z)))
        wheels[name] = (x, R, z, R)
    return obs, wheels


PREVIEWS = {
    'front': ((5.2, 2.4, 6.4), (0, 0.9, 0.2)),
    'rear': ((-5.0, 2.6, -6.2), (0, 0.9, -0.2)),
    'side': ((8.5, 1.3, 0.0), (0, 0.95, 0.0)),
    'top': ((0.01, 9.0, 0.0), (0, 0.9, 0.0)),
}
