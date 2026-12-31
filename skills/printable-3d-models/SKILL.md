---
name: printable-3d-models
description: Designs, checks and fixes 3D-printable models (STL, 3MF, STEP) so that they print and fit the first time. Use whenever someone wants to 3D print something, asks for an STL, 3MF or CAD part, wants a model made printable, needs parts, magnets, screws, nuts or bearings to fit, or sends a failed print, even if they never say "printable". Use it together with 3D Builds or any other CAD tool. Runs geometry, assembly and real Bambu Studio slicer checks and makes small test prints for tight fits.
---

# Printable 3D models

A closed, watertight mesh is the easy part. What usually sends people back to the printer is different: a fit guessed from a number, hardware that can't be put in or won't stay in, and small details that the slicer drops. Each wasted print costs the person hours, and they judge the work by the object in their hand. So settle those three things before handing over a file.

The numbers and steps here are starting points. Leave any of them when you have a better reason, and say why. Four things are fixed, because these are where good-looking designs have gone wrong: don't send a file with an unproven fit that can't be undone, don't change a test to make it pass, run the checks on the exact file you send, and say what is still a guess.

Run `bash scripts/setup.sh` once at the start. Work in your own folder and call the scripts by their full path, since the skill folder may be read-only. Setup installs the Python packages and Bambu Studio (about 190 MB). On an ARM machine it runs the slicer under emulation, which is slower. If the slicer is refused, carry on and say plainly in the final reply that nothing was sliced.

## With 3D Builds or another CAD tool

If the 3D Builds artifact type is available, design there and follow its own instructions, including its print and fit guides. Then export each part as an STL and run the checks below on those files. It has its own print checks, and these add a real slicer run and tolerance checks. Where the two disagree, find out why before you deliver. Don't repeat here what it has already settled, such as weights or stress. Without 3D Builds, use build123d and read `references/cad-code.md`.

## 1. Settle what the design depends on

Look in the conversation and memory first. Ask only for what is missing and would change the part:

- printer, nozzle and material
- the real size of anything it must fit. Listings and standards give nominal sizes, so ask for a caliper reading when the fit matters
- which way the force goes, and what must move, click or come apart
- what they won't accept, such as glue, supports, many screws or loose small parts
- what makes the thing good: its size, weight, sound, how hard it pulls or how it looks, taken from the original if there is one

Keep that last list. Every fix pushes on it, since stronger usually means thicker, heavier or louder. If a fix takes the design clearly away from it, look for another fix or ask, rather than reporting the drift at the end.

Then write two files **before modelling**, because numbers written afterwards only describe what you happened to draw:

- `spec.json`: outside size, number of bodies, and key holes of each part (format: `python3 scripts/check_print.py -h`)
- `assembly.json`, if there is more than one part or any hardware: gaps, press fits, how each piece goes in, and what stops it coming out (format: `python3 scripts/check_assembly.py -h`)

## 2. Choose how it prints, then shape it

Pick the face that sits on the bed first, since it decides strength, supports and hole accuracy. Layers pull apart far more easily than they snap, so lay the part down so that the main load runs along the layers. If no orientation works without supports on a surface that matters, split the part.

Read what the job needs:

| The part has | Read |
|---|---|
| anything at all: walls, overhangs, text, bed contact | `references/print-rules.md` |
| parts that fit, turn or slide, or magnets, nuts, screws, inserts, bearings | `references/fits-and-hardware.md` |
| load, snaps, hinges, springs, gears | `references/strength-and-mechanisms.md` |
| build123d code | `references/cad-code.md` |
| slicer settings, a warning to interpret, or a failed print | `references/slicing-and-failures.md` |

**Hold hardware by shape, not by friction.** A lid, lip, slot, screw or sealed pocket still works when the print is 0.1 mm off. A press fit lives or dies on that 0.1 mm.

## 3. Check, fix, and check again

```bash
python3 scripts/check_print.py part.stl --printer X2D --expect spec.json
python3 scripts/check_assembly.py assembly.json
python3 scripts/slice_check.py part.stl --printer "Bambu Lab X2D" --process "0.20mm Standard" --filament "Bambu PLA Basic" --picture layers.png --at 0.2 0.4 5
python3 scripts/render.py part.stl -o look.png --cut x=0 --cut z=3
```

Check the files you will send, in the orientation they will print, with the person's own printer and filament. Fix every FAIL. If you are sure that one is a false alarm, tell the person which and why. For each WARN, fix it or know why it doesn't matter here. After the last edit, run all of it again, because late fixes are where new faults come in. If a change breaks something that passed before, undo it.

If the same check fails twice, the idea is wrong rather than the number. Change the idea.

**Look at both pictures** and answer these, zooming with `--only` where you can't tell:

1. Does it look like what they asked for, from every side?
2. In the cuts, is every pocket open where something must go in and closed where it must stay in?
3. Is anything red (a steep underside) on a surface that matters?
4. In the layer picture, are the ribs, bumps, small holes and thin walls really there, on layer 1 and on layer 2?

Take sizes from the scripts, not from the pictures.

## 4. Put it together in your head, with their hands

The scripts check one part moving at a time. Go through the whole build in order and look for what they miss:

- Can fingers and the screwdriver reach? Is there a flat side to press on?
- **Use the full number of pieces.** One magnet staying put proves nothing about twelve, because each new magnet pulls on the ones already in. Consider pull between neighbours, polarity, and what holds each piece before the lid goes on.
- Does anything rattle, fall out when turned over, or only stay in while it is held?
- Can it be opened again, and what happens if a piece goes in the wrong way?
- What does a drop onto a hard floor do to it, and does anything dangerous come out?

## 5. Print the risky fit first

Make a test piece if the design relies on a press fit, snap, thread, print-in-place joint, tight sliding fit or sealed-in part that hasn't been proven on this printer and filament. **It must cover the riskiest step, above all anything permanent.** Testing the easy fit and leaving out the one-way snap settles the wrong question. "Stop the main print if the magnet won't drop in" is not a test piece either.

```bash
python3 scripts/fit_test.py crop part.stl --box X0 Y0 Z0 X1 Y1 Z1 -o fit-test.stl   # the real feature, cut out
python3 scripts/fit_test.py holes --round 6 --depth 3.2 --sizes 5.9 6.0 6.1 6.2 6.3 -o fit-test.stl
```

Prefer the cut-out, since walls, ribs, depth and direction all change the size. Include enough of the part to test it under real conditions, with neighbouring magnets in place. Run the test piece through the checks as well. If the untested step is permanent, send the test piece alone and hold back the full part until they report. Otherwise send both, and say clearly which to print first, what a good fit feels like, and which size to report back. When they answer, put that number in the design. If it is a lasting fact about their printer, offer to remember it.

Skip this for loose fits and plain parts. People hate reprints, so keep it to minutes and make it answer everything at once.

## 6. Hand it over

Finish the drop, strength and safety checks before you send print files, not after, because people start printing as soon as they have a file. Send files that sit on the bed in the right orientation. If the print needs a pause, make it with `scripts/add_pause.py`. There should be one obvious file to print: remove or clearly mark older versions and any copy that lacks the pause. Send STEP too if they may edit it. In the reply, give:

- what to print first, with the material and only the settings that differ from the stock profile
- print time and grams, if it was sliced
- **what was measured and what is still a guess.** Checked geometry is a fact. Fit, feel, sound, strength and how long it lasts are estimates until someone prints it, so never write that it "will" fit or hold.

## When a print fails

Read `references/slicing-and-failures.md`. Find the cause before you change anything: compare their photo with the sliced layers, and ask for one measurement if that would settle it. Fix the cause, reprint only the part that changed, and keep what already works. If a fit fails twice, stop adjusting it and hold the piece by shape instead.
