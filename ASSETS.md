# Car assets

The original car models were not open source and were removed. The cars here are new designs, built by
the scripts below, and are MIT licensed like the rest of the repo (see [`LICENSE`](LICENSE)).
A car without a model falls back to the placeholder built in code
(`placeholderTemplate()` in `src/car/carAsset.ts`).

A car is one `public/models/cars/<id>.glb` per id in `src/car/specs.ts`, plus an entry in
`public/models/cars/cars.json` (`[{ "id": ..., "file": "<id>.glb", ... }]`). A car that is missing
from `cars.json`, or whose GLB fails to load, uses the placeholder.

## Building the cars

Each car is a Python design script, `scripts/cars/<id>.py`, built with the helpers in `scripts/carkit.py`
(lofted body sections, tubes, boxes, revolved wheels, edge splitting for dents, glTF export):

```bash
scripts/blender.sh -b --python scripts/build_car.py -- rally             # build one car
scripts/blender.sh -b --python scripts/build_car.py -- rally --preview   # plus renders/rally-*.png
```

That writes `public/models/cars/<id>.glb`, updates `cars.json`, and saves `blend/car-<id>.blend` to
open in Blender (`blend/` and `renders/` are gitignored). Change the script and rebuild rather than editing
the GLB by hand. Designs are written in game space: x = the car's left, y = up, z = forward.

| Car | Status |
|---|---|
| `rally` | Built: desert truck, 22.8k triangles; tears off bull bar, snorkel, roof rack, spare, mirrors, mudflaps |
| `hypercar` | Built: low mid-engine car with teardrop canopy, side intakes with accent lines, 18k triangles; tears off splitter, canards, mirrors, rear wing |
| `wedge` | Built: faceted wedge with kammback tail, flank crease, lift-off targa roof, 13.4k triangles; tears off targa roof, bumpers, ducktail, mirrors |
| `endurance` | Built: open-cockpit prototype with tall fender pods, driver in a helmet behind a wraparound screen, rear wheel spats, stacked round lamps, 18.1k triangles (plus 5k for the Zero Sparse skin); tears off rear wing, roll hoop, spats, dive planes, mirrors |
| `streamliner` | Built: flat-sided salt-flat record car with chisel nose, small faceted canopy over the rear axle, rear wheel spats and a chopped tail with twin parachute canisters, 12.7k triangles; tears off both chute canisters, both spats, the nose pitot probe |

**Originality:** new cars must be our own designs. Don't base them on, trace or measure the removed
models, or on real makes and models.

## What the game expects

Units are metres. In Blender the nose points at −Y; in the GLB (Y-up) it points at **+Z**, and the car's
**left is +X**. The origin is on the ground, halfway between the axles. All parts are direct children of
an empty called `Car_<id>`.

| Object | What it is |
|---|---|
| `Body` | Everything that isn't listed below. It dents, and its vertices also shape the physics hull. |
| `Wheel_FL`, `Wheel_FR`, `Wheel_RL`, `Wheel_RR` | A whole wheel each. Origin at the wheel centre, axle along X, no rotation. |
| `Glass_Front`, `Glass_Rear`, `Glass_L`, `Glass_R`... | Glass. It cracks, then crazes into milky safety glass (none of these cars has an interior behind it). |
| `Light_F1..n`, `Light_R1..n` | Headlights and tail lights. They go dark when hit. |
| `Glow_1..n` | Neon accent strips in the car's accent colour (for example a light line along the body). |
| `Loose_*` | Parts that tear off and fall into the arena as debris. |
| `Number_*` (optional) | Number panels. If there are none, the game projects door and hood numbers onto `Body`. |

**Materials** are matched by name and replaced by the game's own:
`Paint` (the livery colour, stripes, scratches, rust and mud), `Trim`, `Carbon`, `Metal`, `Void`, `Glass`,
`Headlight`, `Taillight`, `Glow` (the accent colour, also usable on wheel rings), `Rim`, `Tire`.

**Denting:** the game moves vertices near each hit, so `Body` needs evenly spread vertices. Split long edges so there is a vertex at least every 20 cm. Budget: about 15k body triangles before densifying, and up to about
60k for the whole car.

## Liveries

Colours are not baked into the model. Each car has a default livery in `src/car/specs.ts` (paint,
neon accent, stripe style), and the garage lets the player change all three per car. AI cars get random
liveries.

## Skins

A skin is a set of image decals (logos, lettering) modelled onto one car. The paint job stays the game's;
the decals sit 4 mm above the body and dent with it.

- In the model each decal is its own part, `Skin_<skin>_<n>`, with UVs and a material whose base colour
  is a PNG with transparency (embedded in the GLB). The game keeps that image instead of replacing the
  material by name.
- The game shows a skin's parts only on cars whose livery has `skin: '<skin>'`; otherwise they are not
  created. Skins are listed in `SKINS` in `src/car/specs.ts`, each with the car it belongs to and the
  paint job it comes with. The garage shows a SKIN row for cars that have one, and every other AI car of
  that model wears it.
- To make one: draw the artwork (`dev/skin-art.html` draws the Zero Sparse set from the brand fonts and
  colours; open it on the dev server with `?save=1` and copy `.shots/skin/*.png` to
  `scripts/skins/<skin>/`), then list the decals in `scripts/skins/<skin>.py` (`CAR`, and for each decal
  the image, a centre point, the projection direction, the image's left-to-right direction and its size
  in metres, all in game space) and rebuild the car. `carkit.decal()` casts a grid of rays onto the
  finished body, so the decal follows its shape; cells that miss or face away are dropped.
- Keep decals off the door sides and the middle of the hood, where the game projects the car number,
  and off `Loose_*` parts, which can tear off.

| Skin | Car | Decals |
|---|---|---|
| `zerosparse` | `endurance` | ZS mark and ZERO SPARSE word mark on the rear deck, zerosparse.com along both rear pods, the ZS mark on both front pods, ARCADE & CODING across the nose; navy paint with the Zero Sparse blue accent. The Zero Sparse name and logo are trademarks of Zero Sparse: the MIT license covers the artwork files as copyright, but grants no right to use the marks to brand other products. |
