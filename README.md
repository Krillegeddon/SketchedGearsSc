# SketchedGears for SolidCraft

**Gears, racks and timing belts — directly in your sketch.**

SketchedGears creates standard parametric sketch objects in SolidCraft. Select an existing point or line, enter the profile dimensions, then extrude the result to the desired width. The geometry is based on [SketchedGears for Fusion](https://github.com/Krillegeddon/SketchedGears); neither Fusion nor Python is needed to use the plugin.

![A gear created with SketchedGears and extruded in SolidCraft](docs/solidcraft-gear.png)

[Install](#install) · [Get started](#get-started) · [Commands](#commands) · [Limitations](#limitations-and-test-status) · [Build from source](#build-from-source)

## Install

Current version: **0.1.6**. Tested with **SolidCraft CLI 0.53.0 on Linux**.

1. Download [sketched-gears-sc-0.1.6.zip](dist/sketched-gears-sc-0.1.6.zip).
2. Open **Preferences → Plugins → Install plugin…** in SolidCraft and select the ZIP file.
3. Open **Plugins → SketchedGears**, or the **SketchedGears** group on the Sketch tab.

The ZIP contains a ready-to-use WebAssembly plugin. GitHub's **Source code (zip)** contains source code and cannot be used as an installation package. The plugin works only in the open document and requests no file, network or application permissions.

## Get started

To create a gear or a circular timing belt:

1. Open your 2D sketch for editing and exit any active drawing tool with **Esc**.
2. Select an existing centre point. A line endpoint also works.
3. Open **Sketched Cogwheel** or **Sketched Timing Belt**. The point fills the required **Centre Point** field.
4. Enter the tooth count and dimensions, check the preview and select **Run**.
5. Finish the sketch and use SolidCraft's standard **Extrude**. For a belt or internal gear, select the ring region.

The result is created in the same sketch. The plugin creates no new sketch or placement point and does not choose an axial width for you. Objects receive automatic internal IDs; you do not need to enter names.

> **Select the point before opening the command.** In SolidCraft 0.53.0, the plugin's point picker filters out points in the sketch being edited. To change the point, select Cancel, select the other point and reopen the command. Lines can also be selected directly in the form.

If no sketch is being edited, a selected reference can still be used: Run opens the reference's existing sketch. However, any other active sketch must be finished first. Selecting points after opening the dialog with a finished sketch still needs confirmation in the desktop app.

## Commands

| Command | Creates | Placement |
| --- | --- | --- |
| **Sketched Cogwheel** | External involute gear | Centre Point |
| **Sketched Rack** | Straight rack | Pitch Line, Start Point and Back Point |
| **Sketched Internal Gear** | Internal ring gear | Centre Point |
| **Sketched Timing Belt** | Circular timing belt with trapezoidal teeth | Centre Point |
| **Sketched Timing Cogwheel** | Timing pulley with adjustable clearance | Centre Point |
| **Sketched Timing Distance Line** | Calculated centre distance for two timing pulleys | Existing straight Distance Line |
| **Edit SketchedGears Object** | Edits an existing object | Centre/start point or master contour |

All placement references are required and must belong to the same sketch. **List SketchedGears Objects** also provides object data for CLI/MCP. API entry names are `gear`, `rack`, `internal`, `belt`, `pulley`, `distance`, `edit` and `objects`.

### Dimensions and expressions

Profile fields accept numbers and SolidCraft expressions. Lengths without units are interpreted as **mm**, angles as **degrees**. Examples: `1.2`, `5 mm / PI`, `20 deg` or a custom parameter such as `DriveModule`.

No User Parameters are created automatically. To link several objects, create a parameter such as `DriveModule = 1 mm` yourself and use it in their Module fields. Sketch dimensions and coordinate expressions retain the link even with the plugin disabled. Keep the construction circles and helper points that carry the objects' inputs and calculations.

### Edit an object

Select the object's centre/start point or master contour and open **Edit SketchedGears Object**. If several objects share the same point, select a master contour. Change the profile values and select **Apply**.

The sketch, placement and internal identity are preserved. Move reference points with standard sketch tools. A successful plugin run is one Undo step; Cancel leaves the document unchanged.

### Racks

Select a **Pitch Line**, a **Start Point** on the line and a **Back Point** behind the teeth. Back Point determines the direction of travel, tooth side and backing depth. Its projection along the line selects the direction; its perpendicular distance controls the depth, which must exceed `1.25 × Module`. The order of the line's endpoints does not affect the result.

For preselection, select the line and both points before opening the command, with Start Point before Back Point. Back Point continues to control the depth after creation. Using a construction line prevents the pitch line from splitting the closed profile.

### Timing belts and pulleys

Defaults are Module `5 mm / PI`, Belt Thickness `2 mm` and Tooth Height `1.2 mm`. Match these three values between belt and pulley. The default belt has 64 teeth, the pulley has 12 teeth and pulley clearance is `0.1 mm`. The belt tooth count is not needed to create the pulley.

The profile is SketchedGears' own **40° trapezoidal profile**, not a certified T5, HTD or GT2 profile. The belt is drawn as a circular ring for printing; the pitch line is assumed to lie halfway through the backing. Material properties and actual fit need to be checked with a test print.

**Distance Line** calculates the centre distance for an open belt drive with two pulleys. Select an existing straight line and enter the module and the belt and pulley tooth counts. The line must be free to change length; existing fixes and conflicting dimensions are not removed. A belt that is too short is rejected. Run the command again on the same tagged line to reuse the definition. Idlers, stretch, crossed belts and pretension are not included in the calculation.

## Performance

**The centre point's degrees of freedom can make a large difference.** In an isolated SolidCraft test, a 60-tooth belt took about **25 seconds with a free centre point**, compared with **0.5 seconds with a fixed centre point**. These times apply to that specific test case, not all documents.

Constrain the placement with suitable dimensions or a fix when the design allows it. The plugin never fixes your reference points automatically. Large patterns with a free centre point can also reach SolidCraft's solver limit. [Measurements and explanation](docs/performance-60t.md).

## Limitations and test status

- **Tooth counts:** gears 8–128, racks 1–128 and timing belts/pulleys 8–512. Internal gears support up to 128 teeth; at 20° at least 34 are required, and at 14.5° at least 63.
- **Profile:** pressure angle greater than 0° and less than 45°. Flanks, tips and root fillets use line approximations. Undercut, tool-generated trochoids, profile shift and interference between a specific gear pair are not calculated. Backlash means tooth thinning for one object.
- **Rack:** sharp root corners. Reversing an existing object by moving Back Point across the line or across the perpendicular through the start point is not supported.
- **Dialogs:** calculated pitch/centre distances are returned in the run result but are not displayed as live information fields.
- **Verification:** version 0.1.6 passes 33 native host tests and six local tests. There are also targeted checks of line endpoints, placement and object identity. The older full geometry workflow was originally run on 0.50.0; it still stops in an editing scenario after Extrude on 0.53.0. The complete desktop workflow and physical fit have not been fully verified.

See [detailed test status](docs/verification.md) and the [0.1.6 host report](docs/plugin-test-report-0.1.6.json).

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

Targeted integration checks are in `tools/verify_identity.py`, `tools/verify_placement.py` and `tools/verify_endpoints.py`. They use temporary documents under `test-output/`. `tools/verify_host.py` contains the older full geometry workflow with the known limitation after Extrude described above.

For implementation and background, see [API research and design decisions](docs/solidcraft-api-research.md), [verification](docs/verification.md) and the [development handoff](docs/session-handoff.md).
