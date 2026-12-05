# Verification

## Timing pitch UI: 0.1.7, 2026-12-03

The belt, pulley and distance forms now use **Pitch**, default `5 mm`. Module remains the internal representation and legacy API input; ordinary gear/rack/internal-gear Module fields are unchanged. New `pitch` expressions are converted once into module expressions. The editor converts saved module inputs back to pitch, including old objects and externally changed native dimensions. Shared source expressions are retained.

Validation: seven local manifest tests; an isolated Rust expression roundtrip test; native host cases including all three pitch commands and invalid zero pitch; targeted native creation, pitch editing and legacy module editing for belt/pulley/distance via `tools/verify_pitch.py`. See [host report](plugin-test-report-0.1.7.json) and [pitch report](pitch-report-0.1.7.json). Interactive desktop clicks and the parallel Fusion UI are not verified here. Local installer: `dist/sketched-gears-sc-0.1.7.zip`; no installation, commit, push or release publication was performed.

## Local line selections: 0.1.6, 2026-12-01

33 native host cases and six local tests pass. [Host report](plugin-test-report-0.1.6.json).

SolidCraft's picker can deliver `{type:"sketch_curve",id:"l1010"}` in the active sketch. The backend required the external variant with a sketch owner. The preselection hook normalized the document selection but skipped an already populated form field. This explains both the geometry rejection and “Reference: unknown”.

Shared normalization in the dialog helper text, backend and object editor attaches local point/curve references to the active sketch only when the owner is missing. An explicit owner is preserved, and standard owner, existence and straight-line validation remains. New native cases cover local Distance selection, local Rack/Gear references, Distance preselection and an incorrect explicit owner. The desktop click workflow and the host's filter for active sketch points are unchanged.

## Line endpoints and finished sketches: 0.1.5, 2026-12-01

The “Edit a 2D sketch” error was caused by an unconditional active-sketch requirement. The backend and dialog hook now accept a reference with an existing sketch owner even when no editor is active. Execution opens the owner's existing sketch through sketch.edit. A different active sketch is still rejected. No automatic fixing or new placement point is introduced.

28 native host cases and six local tests pass. [Host report](plugin-test-report-0.1.5.json).

Three targeted CLI checks pass: open sketch/start point, finished sketch/start point and finished sketch/endpoint. They check that only the original sketch exists, that it opens, that the original line remains and that the selected point is retained as the anchor at its exact original position. [Report](endpoint-report-0.1.5.json). Test program: tools/verify_endpoints.py.

Active sketch points are still filtered out by SolidCraft 0.53.0's plugin picker. Preselection is required there. This filter does not apply to a finished sketch; desktop clicks after opening the dialog have not been verified here. These tests did not modify the user's open document.

## Name fields removed: 0.1.4, 2026-12-01

26 native cases and six local tests pass. [Host report](plugin-test-report-0.1.4.json). Two targeted identity/editor cases pass: [report](identity-report-0.1.4.json).

Name is no longer a field in any form. The editor selects through geometry. Six local manifest contract tests check, among other things, the absence of name text fields. tools/verify_identity.py checks two consecutive nameless creations, separate internal IDs, separate curves/input dimensions, zero User Parameters and geometry selection for editing the second object. The CLI's interactive_required is expected when opening the GUI form itself.

Point selection after opening the dialog is still unresolved. The user has confirmed that a belt could be created using preselection. Historical limitations and the earlier 0.53 regression below must not be marked resolved by the name change.

Current package: [0.1.4](../dist/sketched-gears-sc-0.1.4.zip).

## Diagnostics 0.1.3, 2026-12-01

26 native cases and five local tests pass. [Host report](plugin-test-report-0.1.3.json). ZIP checked by the host.

Live inspection of the user's document confirmed different sketch IDs: p1 belonged to Sketch1 (id 2), while Sketch2 (id 3) was active. The generic error text was correct but insufficient. 0.1.3 names both and displays an explanatory hint on an already populated reference field. The native wrong-sketch regression test now also checks the active sketch name. Successful desktop Preview/Run remains unverified; no actual Belt was created and the user document was not saved.

## Active sketch and required centre: 0.1.2, 2026-12-01

- **26 native plugin cases pass on CLI 0.53.0**, including missing centre, no active sketch, reference from another sketch and normalization of a local point preselection. [Report](plugin-test-report-0.1.2.json).
- **Four placement checks pass**: gear, belt, pulley and internal are created at the exact selected point (-38, 5), the same sketch ID is retained, no sketch is added and the existing sketch remains active. The belt case uses a free centre point; the others use fixed test points. [Report](placement-report-0.1.2.json), [run script](../tools/verify_placement.py).
- **Five local tests pass**, including required/minItems/maxItems, absence of all previous placement fields and prohibition of automatic sketch.create in the plugin allowlist.
- The new ZIP package is checked by SolidCraft, and manifest/component match the build folder byte for byte. CRC and SHA-256 are checked.
- Actual desktop clicks have not been verified here. The active-sketch point workflow is **preselection before opening**, because the host's direct plugin point picker filters out the active sketch. The plugin fills the native field through a dialog hook, not a new coordinate field.

### Separate, still unresolved observations on host 0.53.0

The older full CAD suite is **not entirely passing in this run**. A scenario changing tooth count, module, fillet, angle and backlash simultaneously after Extrude produced open contour ends during parameters.change. A minimal comparison script with equivalent changes passed, including with the 0.1.1 component; the cause is undetermined. The historical 18 passing checks below refer to 0.50.0 and must not be presented as a new complete 0.53 verification. The full suite remains in tools/verify_host.py and reports the failure rather than skipping it.

Large patterns with an unfixed reference point also hit 0.53's limit of 4000 unknowns in a connected solver group. Equivalent native creation cases with a fixed test point pass. The plugin does **not** fix the user's centre point automatically to hide the limitation.

Current package: [0.1.2](../dist/sketched-gears-sc-0.1.2.zip).

## Fix in 0.1.1, 2026-12-01

Selection fields must not have `default` in SolidCraft desktop forms. This was missed by the previous local schema test and discovered during the user's first Belt test. The generator and all eight selection fields are fixed. Local form tests now cover four cases and distinguish scalar fields from selection fields. Geometry/backend are unchanged. Package validation, all 22 native host cases and four local tests pass with installed CLI 0.53.0. [Host report](plugin-test-report-0.1.1.json). Desktop execution has not yet been verified here.

Current package: [0.1.1](../dist/sketched-gears-sc-0.1.1.zip).

## Earlier geometry verification for 0.1.0

Date: 2026-11-30. Host: **solidcraft-cli 0.50.0**, Linux x86_64. Rust 1.100.1, wit-bindgen 0.63.0, wasm-tools 1.263.0.

## Checks performed

- **Package validation:** the completed Wasm component and manifest are accepted by `solidcraft-cli plugin check`. The same check is run on the completed ZIP file.
- **22 native plugin cases:** `solidcraft-cli plugin test sketched-gears-sc --require-cases`. All eight entries are covered, no skipped cases. [Saved host report](plugin-test-report.json). Includes all creation commands, gears 8/128T, racks 1/128T, ring 128T, timing pulleys 8/511T, belt 512T, explicit mm/deg expressions and rejection of invalid profile/distance inputs.
- **3 local contract tests:** manifest size, native form-renderer limitations, absence of external permissions/automatic User Parameters and test cases for every entry.
- **18 integration checks in a real CAD engine:** `python3 tools/verify_host.py`. See the [machine-readable report](verification-report.json).

Integration checks use real `plugin.run`, `solid.extrude`, `parameters.change`, `inspect.measure`, native sketch tools and `.sc` files. There is no simulated SolidCraft backend in this verification.

## What the integration checks

For **all five closed-profile families**: create, extrude 3 mm, change all profile inputs, compare volume again, save and reopen. The body must be closed. Volume is compared with the original API-free Python contours, with relative tolerance `2e-8` and absolute tolerance `1e-6 mm³`. The rings' outer circle is treated analytically. No new User Parameters may exist.

In addition:

1. Distance Line from an offset start point, four changed inputs and comparison with the original nominal centre distance.
2. A custom `DriveModule` is changed after Extrude without another plugin run; native geometry and the body must follow.
3. Rack is created from an existing pitch line, start point and Back Point. Moving Back Point changes depth and body volume. An editor change preserves the link.
4. Distance Line dimensions an existing sketch line.
5. Cogwheel uses an existing centre point in an active sketch; centre of mass is checked against the point.
6. An input dimension is changed directly through native parameters; a later tooth-count change in the editor must not reset it.
7. Two independent gears share a sketch and Extrude. Editing one changes only the intended profile's contribution to volume.
8. Four rack frames: vertical line, 37° line, backward travel and opposite tooth side, with volume compared to the original mathematics.
9. The rack's native pattern changes from one to five teeth after Extrude.
10. The Distance command is rerun on the same tagged line. The number of curves/definitions must not increase.

## Artifacts

- [Installation package](../dist/sketched-gears-sc-0.1.0.zip) and [SHA-256](../dist/sketched-gears-sc-0.1.0.zip.sha256).
- [Native test cases](../sketched-gears-sc/tests/).
- [Integration test](../tools/verify_host.py).
- `test-output/` contains locally saved designs, run scripts and JSON results. This folder is ignored by Git but remains available for inspection.
- The [gear image](solidcraft-gear.png) is an actual SolidCraft rendering of an extruded test body, not a mathematical SVG or generated illustration.

## Not verified here

- Desktop form layout, preselection, Preview, Cancel and Undo/Redo through interactive clicks.
- Windows/macOS hosts. The component format is platform-independent, but execution here was on Linux.
- Physical printing, the TPU neutral line, belt fit, strength or interference between a specific gear pair.
- Arbitrary very large mixed sketches; the host response limit can still block reference inspection.

Further manual checks: install the ZIP, try all menus, create/edit two objects in the same sketch, cancel an edit, test Undo/Redo and save/open with the plugin disabled. Add a custom shared parameter and change it through SolidCraft's standard parameter dialog.
