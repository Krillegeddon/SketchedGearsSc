# SketchedGears for SolidCraft

**Gears, racks and timing belts — directly in your sketch.**

SketchedGears creates standard parametric sketch objects in SolidCraft. Select an existing point or line, enter the profile dimensions, then extrude the result to the desired width. The geometry is based on [SketchedGears for Fusion](https://github.com/Krillegeddon/SketchedGears); neither Fusion nor Python is needed to use the plugin.

![A gear created with SketchedGears and extruded in SolidCraft](docs/solidcraft-gear.png)

[Install](#install) · [Get started](#get-started) · [Commands](#commands) · [Gears](#cogwheel) · [Racks](#rack) · [Timing belts](#timing-belt-and-timing-pulley) · [Centre distance](#length-constraint) · [Internal gears](#internal-gear) · [Limitations](#limitations-and-test-status) · [Build from source](#build-from-source)

## Install

Current version: **0.1.13**. Tested with **SolidCraft CLI 0.60.2 on Linux**.

1. Download [sketched-gears-sc-0.1.13.zip](dist/sketched-gears-sc-0.1.13.zip).
2. Open **Preferences → Plugins → Install plugin…** in SolidCraft and select the ZIP file.
3. Use the individual command buttons in the **SketchedGears** group in the Sketch editor.

Requires **SolidCraft 0.58.3 or later**. The command buttons appear side by side in the Sketch editor only. Each opens its command form directly. List Objects remains available through the API.

The ZIP contains a ready-to-use WebAssembly plugin. GitHub's **Source code (zip)** contains source code and cannot be used as an installation package. The plugin works only in the open document and requests no file, network or application permissions.

## Get started

To create a gear or a circular timing belt:

1. Open your 2D sketch for editing and exit any active drawing tool with **Esc**.
2. Select an existing centre point. A line endpoint also works.
3. Open **Cogwheel** or **Timing Belt**. The point fills the required **Centre Point** field.
4. Enter the tooth count and dimensions, check the preview and select **Run**.
5. Finish the sketch and use SolidCraft's standard **Extrude**. For a belt or internal gear, select the ring region.

The result is created in the same sketch. The plugin creates no new sketch or placement point and does not choose an axial width for you. Objects receive automatic internal IDs; you do not need to enter names.

> **Select the point before opening the command.** In SolidCraft 0.53.0, the plugin's point picker filters out points in the sketch being edited. To change the point, select Cancel, select the other point and reopen the command. Lines can also be selected directly in the form.

If no sketch is being edited, a selected reference can still be used: Run opens the reference's existing sketch. However, any other active sketch must be finished first. Selecting points after opening the dialog with a finished sketch still needs confirmation in the desktop app.

## Commands

| Command | Creates | Placement |
| --- | --- | --- |
| **Cogwheel** | External involute gear | Centre Point |
| **Rack** | Straight rack | Pitch Line, Start Point and Back Point |
| **Internal Gear** | Internal ring gear | Centre Point |
| **Timing Belt** | Circular timing belt with trapezoidal teeth | Centre Point |
| **Timing Pulley** | Timing pulley with adjustable clearance | Centre Point |
| **Length Constraint** | Ordinary line length dimension for two timing pulleys, with signed adjustment | Existing straight line |
| **Edit Object** | Edits an existing object | Centre/start point or master contour |

All placement references are required and must belong to the same sketch. **List SketchedGears Objects** also provides object data for CLI/MCP. API entry names are `gear`, `rack`, `internal`, `belt`, `pulley`, `length`, `edit` and `objects`.

### Dimensions and expressions

Profile fields accept numbers and SolidCraft expressions. Lengths without units are interpreted as **mm**, angles as **degrees**. Examples: `1.2`, `5 mm`, `20 deg` or a custom parameter such as `DriveModule`.

No User Parameters are created automatically. To link several objects, create a parameter such as `DriveModule = 1 mm` yourself and use it in their Module fields. Sketch dimensions and coordinate expressions retain the link even with the plugin disabled. Keep the construction circles and helper points that carry the objects' inputs and calculations.

## Cogwheel

Create an external involute spur gear from an existing centre point:

1. Edit a 2D sketch, exit the drawing tool and select the centre point.
2. Open **Sketched Gears → Cogwheel**, or use the Sketch editor's SketchedGears group.
3. Enter the five profile values below and select **Run**.
4. Finish the sketch, select the closed gear profile and **Extrude** to the desired width.
5. Draw a shaft hole yourself if needed; the plugin does not add one.

| Field | Default | Meaning |
| --- | --- | --- |
| Number Of Teeth | `24` | Integer from 8 to 128. |
| Module | `1 mm` | Positive metric module. Pitch diameter is module × tooth count. |
| Root Fillet Radius | `0.15 mm` | Positive radius for the line-approximated root fillet; it must fit the adjacent segments. |
| Pressure Angle | `20 deg` | Greater than 0° and less than 45°, subject to contour validity. |
| Backlash | `0 mm` | Nonnegative tooth thinning for this gear along its pitch circle. |

For example, 24 teeth and module 1 mm give a **24 mm pitch diameter**. Changing tooth count at the same module changes diameter; changing module scales the gear. Calculated Pitch Diameter is returned in the run result rather than shown as a live read-only field in the form. The construction pitch circle is a reference, not the gear's outside edge.

To mesh two gears, use the same module and pressure angle. Their nominal centre distance is `(d1 + d2) / 2`, where d1 and d2 are their pitch diameters. For 24 and 36 teeth at module 1 mm, this is **30 mm**. Position the centre points with ordinary sketch tools and constraints; the plugin does not assemble or animate a gear pair.

Backlash reduces tooth thickness symmetrically on both flanks without changing pitch, tip or root diameters. It applies to **one gear**, not the whole pair. At nominal centre distance, 0.05 mm on each gear gives a nominal total circular backlash of 0.10 mm. This ideal relation does not check manufacturing tolerances or interference.

**Low tooth counts need care.** 8- and 10-tooth contours can be generated, but tool-generated undercut and profile shift are not modelled. A closed contour is not proof of an interference-free gear pair. The model uses sampled involute flanks and line-approximated root fillets, not a manufacturing tool simulation.

![Mathematical gear preview showing the circular pattern and enlarged master tooth](docs/gear-preview.svg)

*Mathematical illustration, not a SolidCraft screenshot. This example uses a 40 mm pitch diameter and 24 teeth; its module differs from the default.*

## Rack

A rack uses three references in the same sketch: **Pitch Line**, **Start Point** and **Back Point**.

1. Draw a straight **Pitch Line**, preferably as construction geometry so it does not split the final profile.
2. Place a **Start Point** on the line. It marks the first rising flank's crossing of the pitch line, not the outer edge of the rack.
3. Place a **Back Point** behind the teeth, offset both along and across the line from Start Point.
4. Preselect the line and both points, with Start Point before Back Point, then open **Rack**. Line selection is also available in the form; use preselection for points in the active sketch.
5. Enter **Number Of Teeth**, **Module**, **Pressure Angle** and **Backlash**, then select **Run**.
6. Finish the sketch and extrude its closed profile.

| Field | Default | Meaning |
| --- | --- | --- |
| Number Of Teeth | `8` | Integer from 1 to 128. |
| Module | `1 mm` | Linear pitch is `π × Module`. |
| Pressure Angle | `20 deg` | Straight flank angle; must produce valid tip and root widths. |
| Backlash | `0 mm` | Nonnegative tooth thinning along the pitch line for this rack. |

For a horizontal pitch line, Back Point to the right of Start Point makes the rack extend right; to the left makes it extend left. Back Point above the line makes the teeth point down, and vice versa. For a rotated or vertical line, the same rule uses projections along and across the line. Reversing the line's endpoint order does not change the result.

Back Point's perpendicular distance sets the backing depth and must exceed **1.25 × Module**. Its distance along the line selects direction, not rack length. At module 1 mm, each tooth pitch is approximately 3.142 mm; the pattern's total span is tooth count × pitch. The first root corner lies slightly behind Start Point.

The rack has **sharp root corners and no Root Fillet Radius field**. Three normal lines close its backing and ends. Original reference lines retain their construction status. Back Point continues to control depth after creation. Moving it across the pitch line or across the perpendicular through Start Point to reverse an existing rack is unsupported; recreate the rack for the opposite direction.

![Mathematical rack preview identifying Pitch Line, Start Point, Back Point and travel direction](docs/rack-preview.svg)

*Mathematical illustration of a six-tooth rack, not a SolidCraft screenshot. Blue is the master tooth; the pattern extends right and the teeth point down.*

## Timing Belt and Timing Pulley

Use **Timing Belt** and **Timing Pulley** together for a belt drive. The standard Cogwheel, Rack and Internal Gear use different tooth profiles.

### Create the belt

1. Edit your sketch, exit the drawing tool and select an existing centre point.
2. Open **Timing Belt**.
3. Set the belt tooth count, pitch, backing thickness and tooth height, then select **Run**.
4. Finish the sketch and select the **ring region between the toothed inner contour and outer circle** for Extrude. The empty centre is not the belt material.
5. Set the axial belt width through Extrude; Belt Thickness is the radial backing thickness.

| Belt field | Default | Meaning |
| --- | --- | --- |
| Number Of Teeth | `64` | Integer from 8 to 512; controls pitch length and circular print diameter. |
| Pitch | `5 mm` | Distance between teeth along the pitch line; default 5 mm. |
| Belt Thickness | `2 mm` | Continuous backing, excluding the teeth. |
| Tooth Height | `1.2 mm` | Tooth height measured inward from the backing. |

The belt is drawn as a circular ring for printing. Its pitch line is assumed to lie halfway through the backing. With the defaults, pitch length is **320 mm** and pitch diameter is approximately **101.859 mm**. This is the backing centreline diameter, not the outside diameter.

### Create the pulley

1. Select the pulley's own centre point and open **Timing Pulley**.
2. Enter **Number Of Teeth**, **Pitch**, **Belt Thickness**, **Tooth Height** and **Clearance**.
3. Match pitch, backing thickness and tooth height to the belt. Select **Run**, finish the sketch and extrude the closed pulley profile.
4. Add a shaft hole or other hub geometry yourself if needed.

| Pulley field | Default | Meaning |
| --- | --- | --- |
| Number Of Teeth | `12` | Integer from 8 to 512, subject to contour validity. |
| Pitch | `5 mm` | Must match the belt. |
| Belt Thickness | `2 mm` | The belt's backing thickness, not pulley body width. |
| Tooth Height | `1.2 mm` | Must match the belt. |
| Clearance | `0.1 mm` | Nonnegative radial relief and nominal groove widening per side. |

Belt Thickness is needed on the pulley because its tooth tips lie at `pitch radius − belt thickness/2 − clearance`. The pulley pitch circle therefore lies outside its tooth tips. Clearance is not an exact constant normal offset along every curved flank.

The pulley does not need a belt object or belt tooth count. Belt and pulleys are independent: editing one does not automatically edit the others. To keep profile dimensions synchronized, use shared User Parameter expressions as described below. The belt must still be long enough to pass around the chosen pulleys; a 64-tooth belt cannot wrap around a 200-tooth pulley.

![Mathematical timing-family preview with a 64-tooth belt and 12- and 200-tooth pulleys](docs/timing-preview.svg)

*Mathematical illustration at different display scales, not a SolidCraft screenshot or an assembled drive. This example uses pitch approximately 6.283 mm; the default pitch is `5 mm`.*

### Profile and physical fit

Each timing tooth consists of **two exact concentric circular arcs and two straight flanks**. The land arc spans the complete gap to the next tooth, rather than being split at the pitch-sector boundary. Six construction lines control the two master teeth, independent of tooth count. The straight flanks are an intentional approximation of the previously sampled bent flanks; corner radii, widths and pitch are retained.

The timing family uses SketchedGears' own **40° trapezoidal profile**. It is T-inspired, not a certified T5, HTD or GT2 profile, and does not promise compatibility with purchased parts. There are no Pressure Angle, Backlash or Root Fillet fields for timing objects.

The model preserves length along the assumed backing centreline as the belt bends around different pulleys. This is a geometric model, not a verified TPU material model. Tooth stiffness, deformation, shrinkage and pretension can affect real fit. Validate material and clearance with test prints before relying on the drive.

## Length Constraint

This command sets an existing line's length to the approximate **centre distance between two pulleys**, using belt pitch length. It creates one ordinary native length dimension, without helper geometry or a stored SketchedGears object.

1. Draw a straight normal or construction line in the intended sketch.
2. Select the line and open **Length Constraint**, directly below Timing Belt.
3. Enter **Pitch**, **Belt Number Of Teeth**, **Pulley 1 Number Of Teeth**, **Pulley 2 Number Of Teeth** and **Length Adjustment**, then select **Run**.
4. Read **Centre Distance** in the run result. It is not a live information field in the dialog.
5. Attach pulley centre points to the endpoints using ordinary sketch constraints if desired.

The defaults are pitch `5 mm`, belt 64 teeth, pulleys 12/24 teeth and adjustment `0 mm`. Counts must be positive integers; they are not limited by the profile-generation tooth-count ranges. No belt or pulley objects need to exist.

The same approximate open-belt formula as Fusion is written into the native dimension:

```text
free = BeltTeeth - (Pulley1Teeth + Pulley2Teeth) / 2
centre = Pitch / 4 * (free + sqrt(free * free - 2 * ((Pulley2Teeth - Pulley1Teeth) / PI)^2)) + Adjustment
```

For **pitch 5 mm, belt 64T and pulleys 12T/24T**, the result is approximately **114.602149 mm**. **Length Adjustment** changes centre distance: `-0.5 mm` brings the centres closer for slack; `+0.5 mm` moves them farther apart. It does not adjust total belt length. Inputs must leave positive centre distance and non-overlapping pitch circles when the command runs.

Shared parameter expressions remain in the dimension and update without the plugin. To change the formula later, edit that dimension directly or rerun Length Constraint on the line. An existing driving aligned line/endpoint dimension is reused. Fixed, projected or zero-length lines are rejected; remove conflicting horizontal/vertical endpoint dimensions yourself. Original construction status and placement references are retained.

This is an approximate open belt around two pulleys, without idlers, crossing, stretch or pretension. It does not calculate belt tension, load capacity or minimum teeth in mesh. Later parameter edits are ordinary native expression edits; the command's physical validity checks run again when the command is rerun.

![Mathematical open-belt diagram showing the pitch path and the selected centre-distance line](docs/length-preview.svg)

*Mathematical pitch geometry, not a SolidCraft screenshot. The green line is centre-to-centre distance, not the straight tangent span of the belt.*

## Internal Gear

Create a rigid ring gear with internal involute teeth:

1. Edit the sketch, exit the drawing tool and select an existing centre point.
2. Open **Internal Gear**.
3. Enter **Number Of Teeth**, **Module**, **Root Fillet Radius**, **Pressure Angle**, **Backlash** and **Back Thickness**, then select **Run**.
4. Finish the sketch and extrude the **ring region between the toothed inner contour and outer circle**. Do not select the centre region as the gear material.

Defaults are **64 teeth**, module **1 mm**, root fillet radius **0.15 mm**, pressure angle **20°**, backlash **0 mm** and back thickness **2 mm**. Back Thickness is radial material outside the tooth roots, not axial width; set axial width with Extrude.

Use the same module and pressure angle as the mating external gear. Nominal centre distance is `(ring pitch diameter − pinion pitch diameter) / 2`. A 64-tooth ring and a 24-tooth pinion at module 1 mm therefore have centres **20 mm apart**, not coincident centres. With fixed axes, an internal gear pair rotates in the same direction.

The model requires tooth tips outside the base circle: at 20°, at least **34 teeth**; at 14.5°, at least **63**. The upper limit is **128 teeth**. Positive module, root fillet radius and Back Thickness are required, and the contour must remain valid.

Contour validation does not check interference with a specific mating gear. Small pinions or small tooth-count differences can cause interference even when both individual contours are valid. Root fillets and flanks use line approximations; this is not a certified manufacturing model.

![Mathematical internal-gear preview with a 64-tooth ring and 24-tooth pinion at a 20 mm centre distance](docs/internal-gear-preview.svg)

*Mathematical illustration, not a SolidCraft screenshot. Orange circles show pitch diameters; blue dots show the separate centres.*

## Edit objects and share parameters

### Edit an existing object

1. Edit the object's sketch and select its **centre/start point or master contour**.
2. Open **Edit Object**.
3. Change the profile values in the form and select **Apply**.
4. Check the updated profile and any downstream Extrude.

If several objects share one anchor, select a master contour to identify the intended object. Length Constraint uses an ordinary dimension and is edited directly or by rerunning its command. The sketch, placement references and internal identity are preserved. Move reference points with ordinary sketch tools. A successful plugin run is one Undo step; Cancel leaves the document unchanged.

Editing changes native input dimensions; native constraints and associative patterns update the contour. Master contour curves are retained. This reduces reference replacement, but does not guarantee every possible downstream edit: the known limitation after Extrude is described under [test status](#limitations-and-test-status).

Version 0.1.13 uses a new four-curve timing contour. Create a new belt or pulley after installing it; earlier timing objects are not migrated.

### Link dimensions across objects

No User Parameters are created automatically. Create your own shared parameters in SolidCraft and enter their names in the corresponding profile fields:

| Shared parameter example | Use in |
| --- | --- |
| `DrivePitch = 5 mm` | Pitch on the belt, pulleys and Length Constraint |
| `BeltThickness = 2 mm` | Belt Thickness on the belt and pulleys |
| `ToothHeight = 1.2 mm` | Tooth Height on the belt and pulleys |
| `BeltTeeth = 64` | Belt Number Of Teeth on Length Constraint; Number Of Teeth on the belt |
| `SmallWheelTeeth = 12` | Pulley 1 Number Of Teeth on Length Constraint; Number Of Teeth on the small pulley |
| `LargeWheelTeeth = 24` | Pulley 2 Number Of Teeth on Length Constraint; Number Of Teeth on the large pulley |

These are parameters you create deliberately, not automatic links inferred from object placement. Native dimensions and expressions keep working with the plugin disabled; its custom editing forms require the plugin. Keep the construction circles and helper points that carry inputs and calculations.

## Performance

The four-curve timing contour reduces a 100-tooth belt from 2,000 straight segments to 200 arcs and 200 straight flanks. Native parameter changes through 100/101 teeth are verified with a free centre. The two interleaved patterns use an independent direction reference so a constrained-centre 511→512 change remains within the host's solver-group limit.

SolidCraft still has numerical and connected-group limits for larger free sketches. Free-centre 100→256 and 255→256 changes failed in isolated CLI 0.60.2 tests, while the 100-tooth cases passed. Fixing the centre is not required for the verified 100-tooth workflow.

The older [60-tooth performance measurements](docs/performance-60t.md) concern the previous sampled contour, not this four-curve version.

## Limitations and test status

- **Tooth counts:** gears 8–128, racks 1–128 and timing belts/pulleys 8–512. Internal gears support up to 128 teeth; at 20° at least 34 are required, and at 14.5° at least 63.
- **Profile:** pressure angle greater than 0° and less than 45°. Flanks, tips and root fillets use line approximations. Undercut, tool-generated trochoids, profile shift and interference between a specific gear pair are not calculated. Backlash means tooth thinning for one object.
- **Rack:** sharp root corners. Reversing an existing object by moving Back Point across the line or across the perpendicular through the start point is not supported.
- **Dialogs:** calculated pitch/centre distances are returned in the run result but are not displayed as live information fields.
- **Verification:** version 0.1.13 tests cover every timing curve and analytic enclosed area after native count/pitch/thickness edits through 100/101 teeth, free-centre dragging and reopen, plus 511→512 with a constrained centre. The native host and local manifest suites also pass. Downstream editing of an existing belt Extrude still has a profile-selector failure on 0.60.2; the corrected sketch itself can be extruded. The complete desktop workflow and physical fit have not been fully verified. See [detailed verification](docs/verification.md).

See [detailed test status](docs/verification.md) and the [0.1.13 host report](docs/plugin-test-report-0.1.13.json).

## Troubleshooting

| Symptom | What to check |
| --- | --- |
| Cannot pick a point while a sketch is active | Exit the drawing tool with Esc, select the point first, then open the command. To change it, Cancel and reopen with another point selected. |
| Reference belongs to another sketch | Use references from the intended sketch. Finish a different active sketch before running against a reference in a finished sketch. |
| Rack points in the wrong direction | Check Back Point's position along and across Pitch Line. Recreate an existing rack to reverse its direction or tooth side. |
| Extrude fills the centre of a belt or ring gear | Select the ring region between the inner contour and outer circle. |
| Length Constraint fails to change length | Check existing fixes and dimensions, and make sure the belt is long enough for non-overlapping pitch circles. |
| A large pattern is slow or reaches a solver limit | Check the centre point's degrees of freedom and the [performance notes](#performance). Fix placement only when your design permits it. |
| Editing after Extrude leaves an invalid result | Review the known 0.53.0 limitation in [verification](docs/verification.md); not every downstream edit is verified. |

## Build from source

Requires Rust, the `wasm32-unknown-unknown` target, `wasm-tools`, Python 3 and `solidcraft-cli` on PATH.

```bash
. "$HOME/.cargo/env"
rustup target add wasm32-unknown-unknown
cargo install wasm-tools --version 1.263.0 --locked
./tools/build.sh
python3 tools/package.py
```

The build creates the component in `sketched-gears-sc/`. Packaging creates the installation ZIP and SHA-256 checksum in `dist/` and checks the package with SolidCraft CLI.

Run the basic checks with:

```bash
python3 -m unittest discover -s tests -v
solidcraft-cli plugin test sketched-gears-sc --require-cases
```

Targeted integration checks are in `tools/verify_identity.py`, `tools/verify_placement.py` and `tools/verify_endpoints.py`. Timing pitch checks are in `tools/verify_pitch.py`; Length Constraint checks are in `tools/verify_length.py`. They use temporary documents under `test-output/`. `tools/verify_host.py` contains the older full geometry workflow with the known limitation after Extrude described above.

`python3 tools/verify_timing_dependencies.py` checks every timing curve and profile area against an independent analytic oracle, including free centres, native parameter edits through 100/101 teeth, reopen, 511→512 with a fixed centre, and extrusion of the edited contour. Large free sketches remain subject to the host's solver limits.

For implementation and background, see [API research and design decisions](docs/solidcraft-api-research.md), [verification](docs/verification.md) and the [development handoff](docs/session-handoff.md).

Documentation diagrams are generated from the frozen reference models with `python3 tools/render_doc_previews.py`. They illustrate the mathematics; `docs/solidcraft-gear.png` is the actual SolidCraft rendering.
