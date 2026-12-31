# Strength and mechanisms

Use normal beam, contact and magnet formulas, or a stress test. This page only holds what is different about printed parts. The sums catch designs that are off by a factor of two. They don't certify anything.

## What printed plastic can take

Datasheet values, solid bars, room temperature, short load. XY is along the layers, Z pulls them apart.

| Material | Strength XY / Z (MPa) | Stiffness XY (GPa) | Softens near |
|---|---|---|---|
| PLA | 35 / 31 | 2.6 | 55 °C |
| PETG | 34 / 23 | 1.8 | 65 to 70 °C |
| ABS | 33 / 28 | 2.2 | 87 °C |
| ASA | 37 / 31 | 2.4 | 100 °C |
| PA6-GF (dry) | 75 / 27 | 2.9 | high |
| TPU 95A | 27 / 22 | 0.01 | n/a |

- **Don't design to the Z column.** Independent tests found upright PLA near 5 MPa against 55 on its edge. Use at most half the XY strength across layers, less for thin features, then a safety factor of 2 for steady and harmless, 4 for knocks or repeats. Those cover the unknowns already, so don't stack more on top.
- PLA creeps. Keep a constant load under a quarter of its strength, and never rely on a PLA spring or snap that stays bent.
- Add walls before infill. In one test, 6 walls at 15% matched 2 walls at 100%.
- PLA is brittle in a knock. **A static pass says nothing about a drop.** Estimate the drop too, and for a thing held in the hand assume waist height onto a hard floor.

## Testing honestly

- Set the load, where it acts and the target before running a test, and lock that file with `lock_checks.py`. Then run it once on a version you know is too weak. It has to fail, or the real result means nothing. Put the load where the parts really touch.
- If it fails, change the design. If you believe the test was wrong, say so in the reply, with both results. Moving the load until it passes hides the weak point from the person who will find it.
- Vary the thing most likely to be off: layer bonding, wall 0.1 mm thinner, weak or strong magnets.

## Snap arms

Strain = 1.5·h·y / L² (thickness h, deflection y, length L). Limits, from makers' rules of thumb:

| | PLA | PETG | ABS, ASA | Nylon |
|---|---|---|---|---|
| Opened once or twice | 1.5% | 2.5% | 2.5% | 3.5% |
| Opened often | 1% | 1.5% | 1.5% | 2.5% |

Print the arm lying down, or it splits at the root. Root fillet of at least h/2, and a stop so it can't be bent too far. Put it under `snaps` in `assembly.json`, which checks it with a thick arm and with a shallow hook. Prefer a snap that can be opened again, with a sloped back or a tool slot. If a one-way snap is the only thing keeping a part together, use a screw or make the closing face slide in and lock by shape.

## Moving parts

- Print-in-place joints: 0.3 to 0.5 per side, two or more layers up and down, nothing past 45° inside.
- Living hinges last only in TPU, PP or nylon.
- Gears: module 1 or more, 0.2 to 0.3 backlash, printed flat.
- Detents and clicks are hard to predict, so make them adjustable without a reprint: a screw that sets the preload, magnets that can be stacked or spaced, or a spring arm long enough that 0.2 mm changes little.
- Springs: a long, thin, low-strain arm gives nearly the same force when it prints 0.1 mm off. A short stiff one doesn't, since force goes with thickness cubed.
- Rattle comes from loose parts. Close the gap, clamp it, or put something soft between.
- Sweep the whole range with `check_assembly.py`, also with the clearance taken up to one side.

Sources: Bambu Lab data sheets for [PLA](https://wiki.bambulab.com/filament-acc/abs-asa-pc/bambu_pla_basic_technical_data_sheet.pdf) and [PA6-GF](https://wiki.bambulab.com/filament-acc/absgf-pa6gf/bambu_pa6-gf_technical_data_sheet.pdf), [upright vs on-edge PLA](https://link.springer.com/article/10.1007/s00170-020-06138-4), [PLA creep](https://arxiv.org/html/2302.11240v2), [Protolabs Network snap fits](https://www.hubs.com/knowledge-base/how-design-snap-fit-joints-3d-printing/), [CNC Kitchen walls vs infill](https://www.youtube.com/watch?v=AmEaNAwFSfI).
