---
name: printable-3d-models
description: Turns a description of any object into a 3D-printable model (STL, 3MF, STEP) meant to work on the first full print. Use whenever someone wants to 3D print something, asks for an STL, 3MF or CAD part, wants a model made printable, or sends a failed print, even if they never say "printable". Covers brackets, holders, boxes, enclosures, replacement parts, hinges, snaps, gears, fidgets, figurines, signs, and parts that take screws, magnets or bearings. Use it together with 3D Builds or any other CAD tool. Works out requirements, designs around printer error, and checks everything in software, with a real slicer run, so nobody has to print a test.
---

# Printable 3D models

The person describes an object. They should be able to print your file once and have it work. A closed mesh is the easy part. First prints usually fail for other reasons: a requirement nobody wrote down, a fit that only works if the printer is perfect, a step that hands can't do, or a detail the slicer dropped. All four can be found before any plastic is used.

**You do the testing, in software.** Always deliver the full, finished print file. Don't ask for a test print, a fit coupon or a trial piece, and don't hold a file back until one is reported, because that spends their time and filament on a question the design should have settled. When something can't be proven, change the design until it no longer matters. Make a test piece only if they ask for one.

No printer is perfect, so a first print can't be guaranteed. Get the odds as high as you can, then say in one or two lines what is still uncertain.

The steps and numbers here are starting points. Leave them when you have a better reason. Two things stay fixed, since breaking them hides faults from the person: don't weaken a target to make it pass, and run the final checks on the exact files you send.

Run `bash scripts/setup.sh` once. Work in your own folder and call the scripts by full path, since the skill folder may be read-only. Setup installs Python packages and Bambu Studio (about 190 MB). If the slicer can't be installed, carry on and say plainly that nothing was sliced.

If the 3D Builds artifact type is available, design there and follow its instructions, then export the STLs and run the checks below on them. Don't repeat what it already settled. Without it, use build123d and read `references/cad-code.md`.

## 1. Write down what "works" means

Turn the request into a list of requirements before you model anything. Include what they didn't say but would be annoyed to miss: a phone stand must not tip with the phone in it, a box lid must come off again, a hook must take the bag's strap. `references/kinds-of-models.md` lists what usually matters for each kind of object.

For each requirement, note where it came from (they said it, you looked it up, or you assumed it) and how you will prove it: a measurement on the mesh, a movement sweep, a sum, a slice, a picture. This list decides when you are finished.

- **What makes it good is a requirement too:** how it feels, sounds, looks, how big and heavy it is. If it copies something that exists, get those from the original.
- **Look things up** rather than recalling them: real sizes of the phone, screw, bottle or board it must fit, and how well-liked printed versions of the object solve the hard part. Copy the reasoning, not the model.
- **Ask only what you can't find or design around,** all at once, and usually one or two things: a size only they can measure, or a choice that changes the whole object. Otherwise assume something sensible and say so.
- Check the conversation and memory for their printer, nozzle, material and past print results.

## 2. Pick a concept that forgives errors

This decides more than any later check. Sketch two or three ways to do the job and count what has to go right in each: every tight fit, support, pause, glued joint, loose piece and careful hand movement. Prefer the one with the shortest list that still delivers what makes the object good.

For each place where parts meet or something moves, make the function independent of the last 0.2 mm:

| Instead of | Use |
|---|---|
| A press fit that must hold | A loose pocket closed by a lid, lip, screw or slot |
| Two faces that must meet exactly | A screw or wedge that pulls them together, or a gap where nobody sees it |
| A hole that must match | A slot, a taper, or a hole for a standard bolt |
| A long close-fitting surface | Three short contact pads with clearance between |
| A thin tab, pin or upright arm | A thicker one, a metal screw or pin, or the arm printed lying down |
| Support on a surface that shows or slides | Another orientation, a 45° slope, or a split |
| Bought hardware of unsure size | A pocket that takes the whole range on sale |

If no version of a feature tolerates normal error, that feature is the wrong idea. Choose the bed face early, since it decides strength, supports and accuracy. The main load should run along the layers.

Read what the job needs:

| The part has | Read |
|---|---|
| any new object | its section in `references/kinds-of-models.md` |
| walls, overhangs, text, bed contact | `references/print-rules.md` |
| parts that fit, turn or slide, screws, nuts, inserts, magnets, bearings | `references/fits-and-hardware.md` |
| load, snaps, hinges, springs, gears | `references/strength-and-mechanisms.md` |
| slicer settings, a warning to interpret, or a failed print | `references/slicing-and-failures.md` |

Write the numbers down before modelling, because numbers written afterwards only describe what you happened to draw: `spec.json` for sizes, bodies and key holes (format: `check_print.py -h`), and `assembly.json` if there is more than one part or any hardware (format: `check_assembly.py -h`).

Then lock them, together with your requirement list and any load test you set up in another CAD tool:

```bash
python3 scripts/lock_checks.py lock requirements.json spec.json assembly.json slam.test.txt
```

This is here because an agent once moved the load in a strength test until a weak part passed. The checks now fail when a locked target changes. When one fails, change the model. If the target itself was wrong, `accept` the change with a reason. The old value, new value and reason then stay in every report, and go in your reply.

A check that can't fail proves nothing, even if nobody touched it. So run each load test, and any check you write yourself, once on a version that should fail, such as the same part at half the thickness. If that passes too, the test is wrong: fix the test before you trust it.

## 3. Print it in software

```bash
python3 scripts/check_print.py part.stl --printer X2D --expect spec.json
python3 scripts/slice_check.py part.stl --printer "Bambu Lab X2D" --process "0.20mm Standard" --filament "Bambu PLA Basic" --picture layers.png --at 0.2 0.4 5
python3 scripts/virtual_print.py part.stl --printer "Bambu Lab X2D" --filament "Bambu PLA Basic"
python3 scripts/check_assembly.py assembly.json
python3 scripts/render.py part.stl -o look.png --cut x=0 --cut z=3
```

Use their printer and filament, and the orientation it will print in. `virtual_print.py` takes the place of a test print. It rebuilds the part from the slicer's toolpaths twice, once with everything too big and once too small. `check_assembly.py` then repeats every fit, movement and hold on both, with the hardware off its nominal size too. A single-piece, non-moving part doesn't need those two.

Fix every FAIL. For a WARN, fix it or know why it doesn't matter here. If the same check fails twice, change the idea instead of the number. After the last edit run everything again, because late fixes bring new faults.

**Then look at the pictures:** is it what they asked for, from every side, and would they be pleased with it? Are pockets open where something goes in and closed where it stays? Are the small details there on layers 1 and 2? Zoom with `--only`. Take sizes from the scripts, never from a picture.

## 4. Use it in your head

The scripts can't see everything, so go through its life in order:

- **Build:** can hands and tools reach? Do all the pieces go in, with every earlier one in place? Is it obvious which way round? What happens if a piece goes in wrong? Fewer steps mean fewer failed prints.
- **Ordinary use:** the real hand, load, heat and surface, a thousand times. Does it tip, bind, rattle, pinch or wear?
- **Mishaps:** a drop, a hard pull, a hot car. What breaks, and does it matter?

Work out loads with numbers, then stop when it is strong enough for its job. **Extra margin has a price.** Thicker, heavier, glued or buried is often a worse object, so weigh each fix against what makes the thing good and don't trade that away for a rare mishap that would only cost a reprint. Tell them about the trade instead.

For something with moving parts, several pieces or a print of several hours, get a second opinion if you can start a separate agent. Give it the person's own words and the files, not your reasoning, and ask it to find what would stop the first print from working. Name any load position, limit or contact area you chose yourself, and have it work those out from scratch. That is how the moved load above was caught. Check its claims before acting on them, since a reviewer can be wrong or too cautious.

Finally, run `python3 scripts/lock_checks.py final part.stl lid.stl assembly.json` with every file you will send. It fails if a check never ran, ran on an older version of a file, or failed, and it shows any target that changed. Then go through the requirement list. Each line needs its proof or a plain "not proven".

## 5. Hand over the finished files

Send one obvious file to print, on the bed in the right orientation. If it needs a pause, make it with `scripts/add_pause.py`. Remove older versions, any copy without the pause, and the `.fat` and `.thin` files, which exist only for checking. Send STEP too if they may edit it. In the reply, keep it short:

- what it is and what you assumed
- material, print time and grams, and only the settings that differ from the stock profile
- the assembly steps, if any
- any target you changed after locking it, and why
- what is still uncertain and how likely it is to matter. Geometry you measured is a fact. Feel, sound, strength and wear are estimates

## When a print fails

Read `references/slicing-and-failures.md`. Find the cause first: compare their photo with the sliced layers, and ask for one measurement if that would settle it. Fix the cause in a way that no longer depends on that number, keep what already works, and reprint only the part that changed. Use what they report as real data about their printer from then on.
