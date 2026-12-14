"""Build derby cars from their design scripts in scripts/cars/<id>.py.

  scripts/blender.sh -b --python scripts/build_car.py -- rally            # build one car
  scripts/blender.sh -b --python scripts/build_car.py -- rally --preview  # also render previews

Writes public/models/cars/<id>.glb, updates cars.json there, saves blend/car-<id>.blend and, with
--preview, renders/<id>-*.png (blend/ and renders/ are gitignored).
"""
import importlib
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(HERE)
sys.path[:0] = [HERE, os.path.join(HERE, 'cars')]

import bpy  # noqa: E402

import carkit as K  # noqa: E402


def main():
    args = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
    preview = '--preview' in args
    ids = [a for a in args if not a.startswith('--')]
    if not ids:
        sys.exit('usage: build_car.py -- <car id> [...] [--preview]')
    for car_id in ids:
        design = importlib.import_module(car_id)
        K.reset()
        root = K.make_root(car_id)
        obs, wheels = design.build(root)
        obs += K.apply_skins(car_id, root, obs)  # decals from scripts/skins/*.py for this car
        path, entry = K.export(car_id, root, os.path.join(REPO, 'public', 'models', 'cars'), wheels)
        os.makedirs(os.path.join(REPO, 'blend'), exist_ok=True)
        bpy.ops.wm.save_as_mainfile(filepath=os.path.join(REPO, 'blend', f'car-{car_id}.blend'))
        print(f'[build_car] {car_id}: {path}')
        for k, v in entry.items():
            if k != 'parts':
                print(f'[build_car]   {k}: {v}')
        for ob in sorted(obs, key=lambda o: o.name):
            print(f'[build_car]   {ob.name:16s} {K.triangles(ob):6d} tris  {[m.name for m in ob.data.materials]}')
        if preview:
            for f in K.render_previews(os.path.join(REPO, 'renders'), car_id, design.PREVIEWS):
                print(f'[build_car] preview {f}')


main()
