"""Helpers for building derby cars in Blender from code (run inside Blender, see build_car.py).

Coordinates: car designs are written in GAME space, metres: x = the car's left, y = up, z = forward
(the nose), origin on the ground halfway between the axles. V() converts to Blender space (nose at -Y,
Z up); the glTF exporter's Y-up conversion then gives back game space in the GLB.

The model contract the game expects is in ASSETS.md.
"""
import json
import math
import os

import bmesh
import bpy
from mathutils import Matrix, Vector


def V(x, y, z):
    """Game space (x left, y up, z forward) -> Blender space."""
    return Vector((x, -z, y))


# Preview colours only: the game replaces every material by name.
MAT_COLORS = {
    'Paint': (0.10, 0.28, 0.85), 'Trim': (0.035, 0.035, 0.035), 'Metal': (0.55, 0.55, 0.57),
    'Steel': (0.32, 0.32, 0.34), 'Underbody': (0.04, 0.04, 0.04), 'Grille': (0.015, 0.015, 0.015),
    'Glass': (0.18, 0.26, 0.30), 'Headlight': (1.0, 0.97, 0.85), 'Taillight': (0.85, 0.04, 0.03),
    'Glow': (1.0, 0.55, 0.1), 'Tire': (0.025, 0.025, 0.025), 'Rim': (0.62, 0.62, 0.64),
    'Chrome': (0.85, 0.85, 0.85), 'Void': (0.0, 0.0, 0.0), 'Carbon': (0.05, 0.05, 0.06),
    'Helmet': (0.92, 0.92, 0.9), 'Interior': (0.07, 0.07, 0.08),
}
EMISSIVE = {'Headlight', 'Taillight', 'Glow'}


def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def material(name):
    m = bpy.data.materials.get(name)
    if m:
        return m
    m = bpy.data.materials.new(name)
    c = MAT_COLORS.get(name, (0.5, 0.5, 0.5))
    m.diffuse_color = (*c, 1.0)
    try:
        m.use_nodes = True
    except Exception:
        pass
    bsdf = m.node_tree.nodes.get('Principled BSDF') if m.node_tree else None
    if bsdf:
        bsdf.inputs['Base Color'].default_value = (*c, 1.0)
        if name in EMISSIVE:
            bsdf.inputs['Emission Color'].default_value = (*c, 1.0)
            bsdf.inputs['Emission Strength'].default_value = 2.0
        if name in ('Metal', 'Chrome', 'Rim', 'Steel'):
            bsdf.inputs['Metallic'].default_value = 0.9
            bsdf.inputs['Roughness'].default_value = 0.35
    return m


class Part:
    """One named object of the car, built in a bmesh with one material slot per material name."""

    def __init__(self, name):
        self.name = name
        self.bm = bmesh.new()
        self.mats = []
        self.sheets = False  # open surfaces (glass): don't recalc normals

    def slot(self, m):
        if m not in self.mats:
            self.mats.append(m)
        return self.mats.index(m)

    def _paint(self, faces, m):
        i = self.slot(m)
        for f in faces:
            f.material_index = i

    # ---- primitives (all positions in game space) ----
    def box(self, center, size, m, tilt=0.0):
        """tilt: degrees about the car's x axis; positive tips the front edge down (to sit on a sloped nose)."""
        mtx = (Matrix.Translation(V(*center)) @ Matrix.Rotation(math.radians(tilt), 4, 'X')
               @ Matrix.Diagonal((size[0], size[2], size[1], 1.0)))
        r = bmesh.ops.create_cube(self.bm, size=1.0, matrix=mtx)
        self._paint({f for v in r['verts'] for f in v.link_faces}, m)

    def sphere(self, center, r, m, seg=16, squash=(1.0, 1.0, 1.0)):
        """squash: scale along game x, y, z."""
        mtx = Matrix.Translation(V(*center)) @ Matrix.Diagonal((squash[0], squash[2], squash[1], 1.0))
        res = bmesh.ops.create_uvsphere(self.bm, u_segments=seg, v_segments=seg // 2, radius=r, matrix=mtx)
        self._paint({f for v in res['verts'] for f in v.link_faces}, m)

    def prism(self, outline, x0, x1, m):
        """Extrude a closed (z, y) outline across x0..x1 (a side panel, a fender skirt)."""
        a = [self.bm.verts.new(V(x0, y, z)) for z, y in outline]
        b = [self.bm.verts.new(V(x1, y, z)) for z, y in outline]
        n = len(outline)
        i = self.slot(m)
        for k in range(n):
            j = (k + 1) % n
            self.bm.faces.new((a[k], a[j], b[j], b[k])).material_index = i
        self.bm.faces.new(a).material_index = i
        self.bm.faces.new(list(reversed(b))).material_index = i

    def tube(self, p0, p1, r, m, seg=10, r1=None):
        a, b = V(*p0), V(*p1)
        d = b - a
        rot = d.to_track_quat('Z', 'Y').to_matrix().to_4x4()
        mtx = Matrix.Translation((a + b) / 2) @ rot
        res = bmesh.ops.create_cone(self.bm, cap_ends=True, cap_tris=False, segments=seg, radius1=r,
                                    radius2=r if r1 is None else r1, depth=d.length, matrix=mtx)
        self._paint({f for v in res['verts'] for f in v.link_faces}, m)

    def revolve(self, profile, seg, to_space, mats, knob=None, cap_start=None, cap_end=None, closed=False):
        """Revolve a profile [(axial, radius, is_tread)] around an axis.
        to_space(axial, u, v) -> game-space tuple, (u, v) being the radial plane.
        mats: one material per profile segment. knob(k) -> radius offset for tread points at step k."""
        rings = []
        for k in range(seg):
            a = 2 * math.pi * k / seg
            ring = []
            for ax, rad, tread in profile:
                rr = rad + (knob(k) if (tread and knob) else 0.0)
                ring.append(self.bm.verts.new(V(*to_space(ax, rr * math.cos(a), rr * math.sin(a)))))
            rings.append(ring)
        n = len(profile)
        segs = n if closed else n - 1
        for k in range(seg):
            r0, r1 = rings[k], rings[(k + 1) % seg]
            for i in range(segs):
                j = (i + 1) % n
                f = self.bm.faces.new((r0[i], r0[j], r1[j], r1[i]))
                f.material_index = self.slot(mats[i % len(mats)])
        if cap_start:
            f = self.bm.faces.new([r[0] for r in rings])
            f.material_index = self.slot(cap_start)
        if cap_end:
            f = self.bm.faces.new([r[-1] for r in rings])
            f.material_index = self.slot(cap_end)


def section(zb, w, belt, wt, top, ch=0.07, cb=0.09):
    """A closed 12-point cross-section loop (x, y), symmetric. Index map:
    0 bottom centre, 1/11 bottom edge, 2/10 lower side, 3/9 belt, 4/8 shoulder, 5/7 roof edge, 6 roof centre.
    Face i spans point i -> i+1: 0,11 floor; 1,10 rocker chamfer; 2,9 side; 3,8 greenhouse;
    4,7 roof chamfer; 5,6 roof."""
    belt = min(belt, top - ch - 0.02)
    half = [(0.0, zb), (w - cb, zb), (w, zb + cb), (w, belt), (wt, top - ch), (wt - ch, top), (0.0, top)]
    right = [(-x, y) for x, y in reversed(half[1:-1])]
    return half + right


def loft(part, stations, face_mat, cap_rear, cap_front):
    """stations: [(z_forward, loop, tag)], rear to front; tag names the segment to the next station.
    face_mat(tag, i) -> material name. Returns {tag: {i: [faces]}} for picking glass later."""
    rings = [[part.bm.verts.new(V(x, y, z)) for x, y in loop] for z, loop, _ in stations]
    n = len(stations[0][1])
    faces = {}
    for s in range(len(rings) - 1):
        tag = stations[s][2]
        for i in range(n):
            j = (i + 1) % n
            f = part.bm.faces.new((rings[s][i], rings[s][j], rings[s + 1][j], rings[s + 1][i]))
            f.material_index = part.slot(face_mat(tag, i))
            faces.setdefault(tag, {}).setdefault(i, []).append(f)
    part.bm.faces.new(rings[0]).material_index = part.slot(cap_rear)
    part.bm.faces.new(rings[-1]).material_index = part.slot(cap_front)
    return faces


def glass_from_faces(name, faces, offset=0.012, inset=0.05):
    """A glass pane that copies body faces, lifted off the surface and shrunk to leave a frame."""
    g = Part(name)
    g.sheets = True
    vs = list({id(v): v for f in faces for v in f.verts}.values())
    centre = sum((v.co for v in vs), Vector()) / len(vs)
    normal = sum((f.normal for f in faces), Vector()).normalized()
    new = {}
    for v in vs:
        d = centre - v.co
        d -= normal * d.dot(normal)  # shrink within the pane's plane
        new[id(v)] = g.bm.verts.new(v.co + normal * offset + (d.normalized() * min(inset, d.length * 0.4) if d.length > 1e-6 else Vector()))
    for f in faces:
        nf = g.bm.faces.new([new[id(v)] for v in f.verts])
        nf.material_index = g.slot('Glass')
    g.bm.normal_update()
    for f in g.bm.faces:
        if f.normal.dot(normal) < 0:
            f.normal_flip()
    return g


def boolean_cut(part, cutters, cut_mat='Underbody'):
    """Cut cylinders out of a closed part (wheel arches). cutters: [(p0, p1, radius)] in game space.
    The new faces (the wheel wells) get cut_mat. Face references into part.bm are invalid afterwards."""
    bmesh.ops.recalc_face_normals(part.bm, faces=part.bm.faces[:])
    me = bpy.data.meshes.new('_cut_src')
    part.bm.to_mesh(me)
    for m in part.mats:
        me.materials.append(material(m))
    ob = bpy.data.objects.new('_cut_src', me)
    cutter = Part('_cutter')
    for p0, p1, r in cutters:
        cutter.tube(p0, p1, r, cut_mat, seg=40)
    cme = bpy.data.meshes.new('_cutter')
    cutter.bm.to_mesh(cme)
    cutter.bm.free()
    cme.materials.append(material(cut_mat))
    cob = bpy.data.objects.new('_cutter', cme)
    for o in (ob, cob):
        bpy.context.scene.collection.objects.link(o)
    cob.hide_render = True
    mod = ob.modifiers.new('arches', 'BOOLEAN')
    mod.operation = 'DIFFERENCE'
    mod.solver = 'EXACT'
    mod.object = cob
    mod.material_mode = 'TRANSFER'
    bpy.context.view_layer.update()
    ev = ob.evaluated_get(bpy.context.evaluated_depsgraph_get())
    res = bpy.data.meshes.new_from_object(ev)
    bm = bmesh.new()
    bm.from_mesh(res)
    part.bm.free()
    part.bm = bm
    part.mats = [m.name for m in res.materials]
    for o in (ob, cob):
        bpy.data.objects.remove(o)
    for m in (me, cme, res):
        bpy.data.meshes.remove(m)


def densify(bm, max_len):
    """Triangulate, then split long edges until no edge is longer than max_len, so dents look smooth."""
    bmesh.ops.triangulate(bm, faces=bm.faces[:])
    for _ in range(14):
        long = [e for e in bm.edges if e.calc_length() > max_len]
        if not long:
            break
        bmesh.ops.subdivide_edges(bm, edges=long, cuts=1, use_grid_fill=False)
        bmesh.ops.triangulate(bm, faces=[f for f in bm.faces if len(f.verts) > 3])


def to_object(part, root, location=(0, 0, 0), max_edge=None, sharp_deg=38):
    bm = part.bm
    bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=1e-5)
    if not part.sheets:
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    if max_edge:
        densify(bm, max_edge)
    else:
        bmesh.ops.triangulate(bm, faces=[f for f in bm.faces if len(f.verts) > 4])
    bm.normal_update()
    lim = math.radians(sharp_deg)
    for f in bm.faces:
        f.smooth = True
    for e in bm.edges:
        if len(e.link_faces) != 2 or e.calc_face_angle(0) > lim:
            e.smooth = False
        elif e.link_faces[0].material_index != e.link_faces[1].material_index:
            e.smooth = False
    me = bpy.data.meshes.new(part.name)
    bm.to_mesh(me)
    bm.free()
    for m in part.mats:
        me.materials.append(material(m))
    ob = bpy.data.objects.new(part.name, me)
    bpy.context.scene.collection.objects.link(ob)
    ob.parent = root
    ob.location = V(*location)
    return ob


def make_root(car_id):
    root = bpy.data.objects.new(f'Car_{car_id}', None)
    bpy.context.scene.collection.objects.link(root)
    return root


def triangles(ob):
    return sum(len(p.vertices) - 2 for p in ob.data.polygons)


def game_bbox(obs):
    lo = Vector((1e9, 1e9, 1e9))
    hi = -lo
    for ob in obs:
        for c in ob.bound_box:
            w = ob.matrix_world @ Vector(c)
            g = Vector((w.x, w.z, -w.y))
            lo = Vector(map(min, lo, g))
            hi = Vector(map(max, hi, g))
    return lo, hi


def export(car_id, root, out_dir, wheels):
    """Write <id>.glb and update cars.json. wheels: {name: (x, y, z, radius)} in game space."""
    os.makedirs(out_dir, exist_ok=True)
    kids = list(root.children)
    bpy.ops.object.select_all(action='DESELECT')
    root.select_set(True)
    for k in kids:
        k.select_set(True)
    path = os.path.join(out_dir, f'{car_id}.glb')
    bpy.ops.export_scene.gltf(filepath=path, export_format='GLB', use_selection=True, export_apply=True,
                              export_yup=True, export_normals=True, export_materials='EXPORT',
                              export_cameras=False, export_lights=False, export_animations=False)
    lo, hi = game_bbox(kids)
    fl, fr, rl, rr = (wheels[n] for n in ('Wheel_FL', 'Wheel_FR', 'Wheel_RL', 'Wheel_RR'))
    entry = {
        'id': car_id,
        'file': f'{car_id}.glb',
        'length': round(hi.z - lo.z, 3),
        'width': round(hi.x - lo.x, 3),
        'height': round(hi.y - lo.y, 3),
        'wheelbase': round(fl[2] - rl[2], 3),
        'trackFront': round(fl[0] - fr[0], 3),
        'trackRear': round(rl[0] - rr[0], 3),
        'wheelRadiusFront': fl[3],
        'wheelRadiusRear': rl[3],
        'triangles': sum(triangles(k) for k in kids),
        'parts': sorted(k.name for k in kids),
    }
    mpath = os.path.join(out_dir, 'cars.json')
    manifest = []
    if os.path.exists(mpath):
        with open(mpath, encoding='utf-8') as f:
            manifest = json.load(f)
    ids = [e.get('id') for e in manifest]
    if car_id in ids:
        manifest[ids.index(car_id)] = entry  # keep the order, so a rebuild doesn't reshuffle the file
    else:
        manifest.append(entry)
    with open(mpath, 'w', encoding='utf-8', newline='\n') as f:
        json.dump(manifest, f, indent=1)
        f.write('\n')
    return path, entry


def render_previews(out_dir, car_id, views):
    """Quick Workbench renders for checking the design. views: {name: (camera_pos_game, target_game)}."""
    os.makedirs(out_dir, exist_ok=True)
    sc = bpy.context.scene
    sc.render.engine = 'BLENDER_WORKBENCH'
    sc.display.shading.light = 'STUDIO'
    sc.display.shading.color_type = 'TEXTURE'  # material colours, plus image textures on skins
    sc.display.shading.show_shadows = True
    sc.display.shading.show_cavity = True
    sc.render.resolution_x, sc.render.resolution_y = 1200, 800
    sc.render.image_settings.file_format = 'PNG'
    ground = bpy.data.meshes.new('ground')
    gb = bmesh.new()
    bmesh.ops.create_grid(gb, x_segments=1, y_segments=1, size=12)
    gb.to_mesh(ground)
    gob = bpy.data.objects.new('ground', ground)
    ground.materials.append(material('Ground'))
    bpy.data.materials['Ground'].diffuse_color = (0.55, 0.47, 0.36, 1)
    sc.collection.objects.link(gob)
    cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam'))
    cam.data.lens = 50
    sc.collection.objects.link(cam)
    sc.camera = cam
    out = []
    for name, (pos, target) in views.items():
        cam.location = V(*pos)
        d = V(*target) - cam.location
        cam.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler()
        sc.render.filepath = os.path.join(out_dir, f'{car_id}-{name}.png')
        bpy.ops.render.render(write_still=True)
        out.append(sc.render.filepath)
    return out


# ---------------------------------------------------------------------------------------------------
# Skins: image decals moulded onto the body. Each decal is its own object, Skin_<skin>_<n>, with a
# textured material; the game shows a skin's decals only when the player picks that skin.
# ---------------------------------------------------------------------------------------------------

def decal_material(name, image_path):
    m = bpy.data.materials.get(name)
    if m:
        return m
    m = bpy.data.materials.new(name)
    try:
        m.use_nodes = True
    except Exception:
        pass
    nt = m.node_tree
    bsdf = nt.nodes.get('Principled BSDF')
    tex = nt.nodes.new('ShaderNodeTexImage')
    tex.image = bpy.data.images.load(image_path, check_existing=True)
    tex.interpolation = 'Linear'
    nt.links.new(tex.outputs['Color'], bsdf.inputs['Base Color'])
    nt.links.new(tex.outputs['Alpha'], bsdf.inputs['Alpha'])
    bsdf.inputs['Roughness'].default_value = 0.4
    for attr, val in (('surface_render_method', 'BLENDED'), ('blend_method', 'BLEND')):
        try:
            setattr(m, attr, val)
        except Exception:
            pass
    return m


def decal(name, body_ob, root, image_path, center, direction, right, width, height, cells=32, offset=0.004):
    """Project an image onto the body. Game space: center is the decal's middle (a point near the surface),
    direction points into the body, right is the image's left-to-right direction; width/height in metres.
    Rays are cast from outside along direction; grid cells that miss the body or face away are dropped."""
    from mathutils.bvhtree import BVHTree
    bvh = BVHTree.FromObject(body_ob, bpy.context.evaluated_depsgraph_get())
    c, d, r = V(*center), V(*direction).normalized(), V(*right).normalized()
    u = (-d).cross(r).normalized()  # image up
    r = u.cross(-d).normalized()
    nx = cells
    ny = max(2, round(cells * height / width))
    bm = bmesh.new()
    uv = bm.loops.layers.uv.new('UVMap')
    grid = {}
    for j in range(ny + 1):
        for i in range(nx + 1):
            s, t = i / nx, j / ny
            p = c + r * (s - 0.5) * width + u * (t - 0.5) * height
            loc, nrm, _, _ = bvh.ray_cast(p - d * 1.5, d, 3.0)
            if loc is None:
                continue
            if nrm.dot(-d) < 0:
                nrm = -nrm
            if nrm.dot(-d) < 0.25:
                continue
            grid[i, j] = (bm.verts.new(loc + nrm * offset), (s, t))
    for j in range(ny):
        for i in range(nx):
            q = [grid.get(k) for k in ((i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1))]
            if not all(q):
                continue
            f = bm.faces.new([v for v, _ in q])
            for loop, (_, st) in zip(f.loops, q):
                loop[uv].uv = st
    bm.normal_update()
    for f in bm.faces:
        if f.normal.dot(-d) < 0:
            f.normal_flip()
    for f in bm.faces:
        f.smooth = True
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    me.materials.append(decal_material('Skin_' + os.path.splitext(os.path.basename(image_path))[0], image_path))
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    ob.parent = root
    return ob


def apply_skins(car_id, root, obs):
    """Run every scripts/skins/<skin>.py whose CAR is this car. Returns the decal objects."""
    import importlib
    here = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'skins')
    body = next(o for o in obs if o.name == 'Body')
    out = []
    for f in sorted(os.listdir(here)):
        if not f.endswith('.py'):
            continue
        mod = importlib.import_module('skins.' + f[:-3])
        if getattr(mod, 'CAR', None) != car_id:
            continue
        for n, spec in enumerate(mod.DECALS):
            img = os.path.join(here, mod.ID, spec['image'])
            out.append(decal(f'Skin_{mod.ID}_{n + 1}', body, root, img, spec['center'], spec['direction'],
                             spec['right'], spec['width'], spec['height']))
    return out
