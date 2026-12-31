<div align="center">

# Printable 3D Models

**An agent skill that finds out why a 3D print will fail before you print it.**

[![Install with npx skills](https://img.shields.io/badge/install-npx%20skills-1a2128)](https://skills.sh/Zxchz/printable-3d-models)
[![License: MIT](https://img.shields.io/badge/license-MIT-4d96e8)](LICENSE)

```bash
npx skills add Zxchz/printable-3d-models
```

</div>

![A grip bump in the model, the first printed layer that loses most of it, and the second layer printed over air](docs/layer-one.svg)

AI agents can already write CAD code that exports a clean STL. Then the magnet falls out, the nut doesn't fit, or a small detail never gets printed. This skill makes the agent slice the part, check every fit against real print error, and print a small test piece before you spend hours on the full thing.

It works with any agent that reads `SKILL.md` files and can run Python, such as Claude Code, Codex or Cursor.

## Where AI models fall short on STLs

| The gap | Evidence | What this skill does |
|---|---|---|
| **Parts that don't work together** | On the [MUSE benchmark](https://arxiv.org/html/2605.28579v2), the best model scored 49% on manufacturability and 54% on assemblability | Measures overlaps, gaps and insertion paths, bought hardware included |
| **Passing the checks, failing the job** | In [CADAgentBench](https://arxiv.org/pdf/2612.06015), about two thirds of the top design agents' failures had passed every check the agent could see | Has the agent write the spec before the model, and forbids changing a test to pass it |
| **Print advice from memory** | In [one study](https://arxiv.org/html/2608.22128), advice from an LLM alone led to a good print in 9 of 24 trials. Adding measured geometry and a materials database made it 18 of 24 | Measures the actual mesh and the actual toolpaths |
| **Guessed fits** | On a real print, a 5 mm magnet was loose in a 4.91 mm hole, and still loose at 4.71 mm | Fails any fit smaller than the print error, until a test piece proves it |

These studies tested other systems, not this skill.

## What it does that I couldn't find elsewhere

I had the code of 17 public 3D printing and CAD skill repos searched on December 30, 2026. Many are good. None appeared to have these:

1. **It compares the sliced plastic with your model.** Other skills slice, and one draws the layers for the agent to look at. This one subtracts one from the other and fails the part if a detail got no plastic or a hole was filled in.
2. **It catches details lost to first-layer trim.** Slicers shrink layer 1 slightly, which can remove the base of small ribs and bumps. That's the picture above.
3. **It proves a magnet pause.** It adds the pause to a Bambu Studio project, slices that same file again, and reports which layer the printer stops after.
4. **It blocks fits you can't undo.** A one-way snap fails until a test piece has covered it.
5. **It has a script that cuts the test piece out of your real part,** so the walls, ribs and depth match. [flowful's cad-skill](https://github.com/flowful-ai/cad-skill) recommends the same idea as advice.
6. **It installs its own slicer** on a Linux machine with no screen, including ARM machines through emulation.

If you know a skill that already does one of these, open an issue and I'll correct this list.

## What you get

| Script | Question it answers |
|---|---|
| `check_print.py` | Is the mesh closed, on the bed, thick enough and supported? |
| `check_assembly.py` | Do the parts and hardware go together, move, and stay in? |
| `slice_check.py` | What does the slicer really print, and what did it drop? |
| `add_pause.py` | Does the printer stop at the right layer for magnets? |
| `fit_test.py` | What small piece settles this fit in minutes? |
| `render.py` | Does it look right from every side, and cut open? |
| `selftest.py` | Do the checkers still catch planted faults? |

![Render sheet with six outside views and two cuts through a magnet puck](docs/render-sheet.png)

Five short reference pages cover print rules, fits and hardware, strength, CAD code, and failed prints. The agent reads only the ones it needs.

## Try it

```text
Make me a 40 mm fidget base that holds eight 6x3 magnets in a ring.
No glue. I want to be able to take them out. Bambu X2D, PLA.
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

- **It hasn't been proven to reduce failed prints.** The scripts catch the faults planted in `selftest.py`, but nobody has run a controlled comparison with and without the skill.
- It can't predict exact fit, feel, sound or layer bonding on your printer. That's what the test piece is for.
- It doesn't simulate several loose magnets pulling on each other, or parts that bend.
- The slicer check is for filament printers. Bambu profiles are the best tested. Other brands go through the profiles that ship with Bambu Studio.
- The ARM setup was tested by imitating an ARM machine, not on a real one.
- It isn't an engineering sign-off. Don't rely on it for anything that could hurt someone.

If you only need CAD, [text-to-cad](https://github.com/earthtojake/text-to-cad) covers far more ground. For a simpler build-and-check loop, look at [print3d-kit](https://github.com/skurzynowski/print3d-kit).

## Help improve it

The most useful thing you can send is a real result: printer, filament, the size you drew, and how it fit. Open an issue and it can go into the [results table](skills/printable-3d-models/references/fits-and-hardware.md#results-from-real-prints), which counts for more than any published number.

## License

[MIT](LICENSE). Bambu Studio is downloaded from its own GitHub releases and keeps its own license.
