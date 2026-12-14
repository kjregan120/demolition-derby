# Demolition Derby

**[▶ Play it at demolition-derby.zerosparse.com](https://demolition-derby.zerosparse.com)**

A demolition derby for the browser. Race a dusk figure 8 whose straights cross in the middle, or be the
last car running in the floodlit Bowl. Cars dent where they're hit, glass cracks, wings tear off, and
radiators steam, smoke and burn.

## Controls

| | Keyboard | Gamepad |
|---|---|---|
| Throttle / brake, then reverse | W / S or ↑ / ↓ | RT / LT |
| Steer | A / D or ← / → | Left stick |
| Handbrake | Space | A |
| Camera (chase, far chase, hood, bumper) | C | Y |
| Look back | V or B | B |
| Flip the car over (in a race: back onto the track) | R | |
| Horn · pause · mute · fps | H · Esc · M · F3 | |

**Phones and tablets** get on-screen controls: put your left thumb down anywhere on the left and slide
to steer; GAS, BRAKE and HANDBRAKE sit on the right; CAM, LOOK BACK, FLIP and HORN along the bottom, and
pause in the top corner. Play in landscape. On iPhone, "Add to Home Screen" from Safari's share menu runs
the game full screen. Phones start on Low graphics and tablets on Medium, and the game steps the graphics
down by itself if the frame rate stays under 40, until you pick a level in the pause menu.

Sound starts on the first click, tap or key press, since browsers block audio until then.

## The game

- **Figure 8 race** (the default): a dirt track at a county fair at dusk, with two banked loops and two
  straights that cross at 90°, so the field drives through its own traffic twice a lap. Each straight has
  a jump just after the crossing. Race 3, 5, 10 or 15 laps; you start from the back of the grid.
- **Derby:** a round dirt arena under floodlights. You and 1–11 AI cars start around the rim
  facing the middle. Last car running wins, or the most points when the 4-minute clock runs out.
- **Total Destruction:** the Bowl, but every other car is out to get you.
- **Garage:** five cars (hypercar, wedge, rally truck, endurance prototype, streamliner), each with its
  own handling. Pick a paint colour, a neon accent, racing stripes and a door number. The endurance car
  also comes in a Zero Sparse sponsor skin.
- **Points:** spin a car 90° for 2, 180° for 4, 360° for 10; wreck one for 10. The last car running gets
  a 10-point bonus.
- **Damage** is tracked in four zones plus the four wheels, shown on the HUD. A smashed front steams,
  smokes, loses power and finally wrecks the car; rear damage costs speed; side and wheel damage pulls the
  steering. Bodies dent where they're hit, paint scrapes to bare metal, lights go dark, and wings,
  splitters, mirrors and spats tear off and stay on the ground.
- **AI drivers** each have their own aggression and caution. In a race they brake for the loops, pass,
  and at the crossing either lift or T-bone you. In the Bowl they go for rear quarters to spin you, back
  into cars to save their radiators, and pin you to the wall. Difficulty is Rookie, Amateur or Pro.

## The cars

All five cars are original models, built by Python scripts that run in Blender, so every car can be
rebuilt or changed from source. They are free to reuse under the MIT license (see [License](#license)).

- `public/models/cars/`: the built cars (`<id>.glb`) and `cars.json`.
- `scripts/cars/<id>.py`: one design script per car; `scripts/carkit.py` and `scripts/build_car.py` are
  the shared build tools.
- `scripts/skins/`: sponsor skins, decal sets moulded onto a car.
- [`ASSETS.md`](ASSETS.md): what the game expects from a car model, how to build one, and how skins work.

## Development

```bash
npm install
npm run dev        # http://127.0.0.1:5190
npm run build      # static build in dist/
npm run typecheck
```

Building a car needs Blender 5.2:
`bash scripts/blender.sh -b --python scripts/build_car.py -- <id> --preview`.

`dev/testkit.ts` adds helpers on `window.__ddt` in dev builds: crash tests
(`__ddt.duel('rally'); __ddt.headOn(12)`), headless races (`await __ddt.race(); __ddt.sim(60)`) and
screenshots (`__ddt.shot('name')`).

### Code map (`src`)

| Folder | What |
|---|---|
| `car/vehicle.ts` | Raycast vehicle: spring/damper suspension and a stick-then-slide tyre model on a Rapier body. |
| `car/car.ts` | A car in the arena: visuals, physics body, damage state, loose parts, skins, effects. |
| `car/damage.ts` | Denting (vertex displacement with crumple, crush limits and crease-preserving normals), zones. |
| `car/materials.ts` | Paint shader that shows bare metal, rust and mud from damage. |
| `car/carAsset.ts` | Loads the car models (with a placeholder if one fails to load). |
| `car/decals.ts` | Projects door and hood numbers onto the bodies. |
| `car/specs.ts` | Handling, toughness and default liveries of the five cars; sponsor skins. |
| `game/match.ts` | One round: fixed 120 Hz physics, impacts from Rapier contact events, scoring, round flow. |
| `game/race.ts` | Lap counting, positions, the flag, respawns and towing on the Figure 8. |
| `ai/driver.ts`, `ai/racer.ts` | The derby AI and the racing AI. |
| `arena/bowl.ts`, `arena/stadium*` | The Bowl: floor, bank and wall, stands, crowd, floodlights, scoreboard, sky. |
| `arena/figure8/` | The Figure 8 track and its county-fair speedway. |
| `audio/` | Procedural engine, crash, glass, scrape and crowd sound (Web Audio, no samples). |
| `fx/` | Particles (sparks, smoke, fire, steam, dust, glass), skid marks, debris. |
| `ui/` | HUD and menus. |

The simulation is built for host-authoritative multiplayer (fixed 120 Hz step, every car driven by a
`DriverInput`, damage replayable from seeded impact events); networking itself is not written yet.

## Credits

Based on [drcollect/demolition-derby](https://github.com/drcollect/demolition-derby) by Patrick Hable
(MIT), copied without its git history; its original car models were not open source and are not
included. [`BRIEF.md`](BRIEF.md) has the original research and design.

Built with [Three.js](https://threejs.org), [Rapier](https://rapier.rs) and [Vite](https://vite.dev).

## License

[MIT](LICENSE), for everything here: the game, the car models, the build scripts and the documentation.
The original copyright notice is kept, as the license requires. The Zero Sparse name and logo on the
endurance car's sponsor skin are trademarks; the license does not grant their use to brand other products.
