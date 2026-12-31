<div align="center">

# Printable 3D Models

**Describe what you want. Get a 3D-printable file that was tested in software first, so you don't print tests.**

[![Install with npx skills](https://img.shields.io/badge/install-npx%20skills-1a2128)](https://skills.sh/Zxchz/printable-3d-models)
[![License: MIT](https://img.shields.io/badge/license-MIT-4d96e8)](LICENSE)

```bash
npx skills add Zxchz/printable-3d-models
```

</div>

![An M3 nut fits a 5.7 mm pocket as drawn, jams when the pocket prints tight, and still fits a 5.9 mm pocket that prints tight](docs/virtual-print.svg)

AI agents can already write CAD code that exports a clean STL. Then the nut doesn't fit, the lid won't close, or a small detail never gets printed, and you find out hours later. This skill has the agent work out what the object must do, choose a design that forgives normal printer error, and try the print in software before you spend any filament.

It's for any kind of object: brackets, boxes, electronics cases, replacement parts, hinges, fidgets, figurines, signs.

It works with any agent that reads `SKILL.md` files and can run Python, such as Claude Code, Codex or Cursor.

## Where AI models fall short on STLs

| The gap | Evidence | What this skill does |
|---|---|---|
| **Parts that don't work together** | On the [MUSE benchmark](https://arxiv.org/html/2605.28579v2), the best model scored 49% on manufacturability and 54% on assemblability | Measures overlaps, gaps and insertion paths, bought hardware included |
| **Passing the checks, failing the job** | In [CADAgentBench](https://arxiv.org/pdf/2612.06015), about two thirds of the top design agents' failures had passed every check the agent could see | Has the agent list what the object must do, including what you didn't say, then locks those targets. Changing one fails the checks until the agent gives a reason, and the reason stays in the report |
| **Print advice from memory** | In [one study](https://arxiv.org/html/2608.22128), advice from an LLM alone led to a good print in 9 of 24 trials. Adding measured geometry and a materials database made it 18 of 24 | Measures the actual mesh and the actual toolpaths |
| **Guessed fits** | On a real print, an M3 nut wouldn't go into a pocket drawn 0.2 mm wider than the nut, with small grip ribs | Repeats every fit with the print too big and too small. The picture above is that pocket without the ribs |

These studies tested other systems, not this skill.

## What it does that I couldn't find elsewhere

I had the code of 17 public 3D printing and CAD skill repos searched on December 30, 2026. Many are good. None appeared to have these:

1. **It makes a test print in software.** It rebuilds your part from the slicer's real toolpaths twice, once with everything too big and once too small, based on published measurements of real prints. Then it repeats every fit, movement and hold on both. It never asks you to print a test piece.
2. **It compares the sliced plastic with your model.** Other skills slice, and one draws the layers for the agent to look at. This one subtracts one from the other and fails the part if a detail got no plastic or a hole was filled in.
3. **It catches details lost to first-layer trim.** Slicers shrink layer 1 slightly, which can remove the base of small ribs and bumps, as in the picture below.
4. **It proves a print pause.** For parts sealed inside, it adds the pause to a Bambu Studio project, slices that same file again, and reports which layer the printer stops after.
5. **It installs its own slicer** on a Linux machine with no screen, including ARM machines through emulation.

![A grip bump in the model, the first printed layer that loses most of it, and the second layer printed over air](docs/layer-one.svg)

If you know a skill that already does one of these, open an issue and I'll correct this list.

## What you get

| Script | Question it answers |
|---|---|
| `check_print.py` | Is the mesh closed, on the bed, thick enough and supported? |
| `virtual_print.py` | What comes out if the printer runs a little big or small? |
| `check_assembly.py` | Do the parts and hardware go together, move, and stay in, on those prints too? |
| `slice_check.py` | What does the slicer really print, and what did it drop? |
| `add_pause.py` | Does the printer stop at the right layer for magnets? |
| `lock_checks.py` | Did the agent change a target to make it pass? Did every check run on the exact files it's sending? |
| `render.py` | Does it look right from every side, and cut open? |
| `selftest.py` | Do the checkers still catch planted faults? |

![Render sheet with six outside views and two cuts through a magnet puck](docs/render-sheet.png)

Six short reference pages cover what matters for each kind of object, print rules, fits and hardware, strength, CAD code, and failed prints. The agent reads only the ones it needs.

## Try it

```text
Make a wall bracket for a shelf. It holds about 3 kg, 80 mm out from the wall, with two M4 screws. PETG on an A1 mini.
```

```text
I need a case for my ESP32 board with the USB cable always plugged in. It has to open again.
```

```text
The magnets fall right out of the pockets you made. Here's a photo. Fix it.
```

Install it for every project with `-g`:

```bash
npx skills add Zxchz/printable-3d-models -g
```

**Needs:** Python 3.10 or newer. Setup installs the Python packages and, on Linux, Bambu Studio (about 190 MB, more on ARM). On a Mac or Windows machine, point `BAMBU_STUDIO` and `BAMBU_PROFILES` at your own copy. Everything except slicing works without it.

## What it can't do

- **It can't promise a perfect first print, and it hasn't been proven to reduce failed ones.** The scripts catch the faults planted in `selftest.py`, but nobody has run a controlled comparison with and without the skill.
- The software print assumes a tuned printer. It doesn't know about warping, damp filament, a dirty plate or layer bonding, and it can't predict feel or sound.
- The lock makes a changed target visible. A deleted lock is restored from a copy outside the project, but an agent with shell access could remove that too. For a hard block, add a hook or rule in your agent's own settings.
- It doesn't simulate several loose magnets pulling on each other, or parts that bend.
- The slicer check is for filament printers. Bambu profiles are the best tested. Other brands go through the profiles that ship with Bambu Studio.
- The ARM setup was tested by imitating an ARM machine, not on a real one.
- It isn't an engineering sign-off. Don't rely on it for anything that could hurt someone.

If you only need CAD, [text-to-cad](https://github.com/earthtojake/text-to-cad) covers far more ground. For a simpler build-and-check loop, look at [print3d-kit](https://github.com/skurzynowski/print3d-kit).

## Help improve it

The most useful thing you can send is a real result: printer, filament, the size you drew, and how it fit. Open an issue and it can go into the [results table](skills/printable-3d-models/references/fits-and-hardware.md#results-from-real-prints), which counts for more than any published number.

## License

[MIT](LICENSE). Bambu Studio is downloaded from its own GitHub releases and keeps its own license.
