# Handoff: SolidCraft port

## Timing pitch UI: 0.1.7, 2026-12-03

The belt, pulley and distance forms now use **Pitch**, default `5 mm`. Module remains the internal representation and legacy API input; ordinary gear/rack/internal-gear Module fields are unchanged. New `pitch` expressions are converted once into module expressions. The editor converts saved module inputs back to pitch, including old objects and externally changed native dimensions. Shared source expressions are retained.

Validation: seven local manifest tests; an isolated Rust expression roundtrip test; native host cases including all three pitch commands and invalid zero pitch; targeted native creation, pitch editing and legacy module editing for belt/pulley/distance via `tools/verify_pitch.py`. See [host report](plugin-test-report-0.1.7.json) and [pitch report](pitch-report-0.1.7.json). Interactive desktop clicks and the parallel Fusion UI are not verified here. Local installer: `dist/sketched-gears-sc-0.1.7.zip`; no installation, commit, push or release publication was performed.

## Local line selections: 0.1.6, 2026-12-01

SolidCraft's picker can deliver `{type:"sketch_curve",id:"l1010"}` in the active sketch. The backend required the external variant with a sketch owner. The preselection hook normalized the document selection but skipped an already populated form field. This explains both the geometry rejection and “Reference: unknown”.

Shared normalization in the dialog helper text, backend and object editor attaches local point/curve references to the active sketch only when the owner is missing. An explicit owner is preserved, and standard owner, existence and straight-line validation remains. New native cases cover local Distance selection, local Rack/Gear references, Distance preselection and an incorrect explicit owner. The desktop click workflow and the host's filter for active sketch points are unchanged.

## Line endpoints and finished sketches: 0.1.5, 2026-12-01

The “Edit a 2D sketch” error was caused by an unconditional active-sketch requirement. The backend and dialog hook now accept a reference with an existing sketch owner even when no editor is active. Execution opens the owner's existing sketch through sketch.edit. A different active sketch is still rejected. No automatic fixing or new placement point is introduced.

Three targeted CLI checks pass: open sketch/start point, finished sketch/start point and finished sketch/endpoint. They check that only the original sketch exists, that it opens, that the original line remains and that the selected point is retained as the anchor at its exact original position. [Report](endpoint-report-0.1.5.json). Test program: tools/verify_endpoints.py.

Active sketch points are still filtered out by SolidCraft 0.53.0's plugin picker. Preselection is required there. This filter does not apply to a finished sketch; desktop clicks after opening the dialog have not been verified here. These tests did not modify the user's open document.

## Measured performance, 2026-12-01

The user reported over 20 s for a 60T belt. Reproduced in new headless documents: free centre point 25.456 s, fixed 0.469 s and a separate fixed rerun 0.445 s. Native profiles show that late pattern/circle commands and the sketch solver dominate, not profile trigonometry. See performance-60t.md and performance-60t-report.json. No production code or user sketch was changed in this measurement. Fixing the centre point is a possible temporary workaround but locks the position; do not add automatic Fix as a hidden "optimization". A lasting representation/solver optimization has not yet been implemented.

## Current status: no Name fields, 0.1.4, 2026-12-01

The user has created a Belt in the desktop app. Direct point selection after opening the dialog still does not work; this is the same known SolidCraft picker limitation. Preselection is still required. This version does not change the host picker.

The Name field has been removed from all creation forms and the Object Name text field has been removed from the editor. Internal IDs are generated as unused Gear01/Gear02, Belt01/Belt02, etc. An internal name/prefix key remains in metadata and native calculation references; it is not a user field. The backend API's explicit prefix is still used in older fixtures, but normal creation requires no name. The Edit command requires an `object` selection of a centre/start point or master geometry in the active sketch, finds exactly one saved definition and opens its profile form. Shared anchors require a master contour to distinguish objects.

A positive edit test also discovered that the old live_params called expr.evaluate from a read entry, which the host rejects. It now reads only document.inspect and native carrier dimensions. New metadata saves the carrier expression; as long as it is unchanged, the original user expression is preserved. Direct native changes are displayed through the decoded current value. Older records without an expression snapshot are displayed as current literals. Profile validation still happens on Apply in the edit entry that writes parameters.

tools/verify_identity.py tests two nameless objects, distinct curves/dimensions, no User Parameters and selecting the second object through geometry. Positive headless editing reaches forms.open and receives the expected interactive_required (a GUI form cannot be opened in CLI). This does not verify that the desktop form has been clicked through.

In parallel, the Fusion repository received 0.14.4 without Name fields, automatic GS prefixes, 104 local tests and a clean ZIP. No commit/push or change to the user's open CAD document was made in this change.

## Diagnostics 0.1.3, 2026-12-01

The user received "reference must belong to active sketch" with Point 1 - Sketch1 in the form. The document was read through the running app's authenticated local control channel: Gears.sc had Sketch1 id 2 with p1, but Sketch2 id 3 was active. The selection was ExternalSketchPoint {sketch:2,id:p1}. This was a real sketch mismatch, not a floating-point/JSON ID comparison. Why Sketch2 had been created is undetermined; do not change the check to silently allow a different sketch.

The Belt dialog was closed, empty Sketch2 was finished (the host then removes an empty sketch), and Sketch1 was opened with ui.editFeature. The document was not saved and no point/geometry was deleted. A Belt form was opened on p1 in Sketch1, but working Preview/Run was NOT verified in the desktop app: subsequent UI state changed and a screenshot showed plugin settings. Do not keep clicking through stale ui.handles; always read the current UI/screenshot first. No actual Belt was created by these checks.

New 0.1.3 improves diagnostics: the backend names the reference's sketch and active sketch; the dialog hook displays corresponding helper text. Placement and profile logic are unchanged. The negative native belt-other-sketch case now requires error text to mention active sketch 'Other'. Current package: dist/sketched-gears-sc-0.1.3.zip.

## Current status on 2026-12-01: 0.1.2

The user wants the original active-sketch workflow: no sketch picker, no new plane, no Centre X/Y. Radial objects require exactly one centre point as the sole placement reference in the active sketch. Rack requires line + start/back; distance requires an existing line. The backend never creates a new sketch or placement point and leaves the sketch open.

SolidCraft 0.53.0 has a concrete host limitation: plugin fields of type `sketch_point` receive the EXTERNAL_POINTS mask, and the viewport's `only_other_points` filters out the active sketch itself. Ordinary preselection is also Sel::SketchPoint, which does not match EXTERNAL_POINTS. We do not change the installed host. Instead, a new `dialog@0.1` hook in `src/dialog.rs` converts the document's preselection to ExternalSketchPoint with the active sketch ID and fills the required native field through a default patch. User workflow: Esc out of the drawing tool, select a point, open the command. To change it: Cancel and select another point, staying in the sketch. No extra launcher/menu is needed.

Selection fields have minItems=maxItems=1 and are included in required. Never reintroduce a static `default` on a selection field. A hook default is a different, supported mechanism. For editing/CLI partial updates, the hook retrieves saved references when object_id is supplied.

Package: `dist/sketched-gears-sc-0.1.2.zip`. Test fixtures now create an active sketch and real references themselves; old test scripts must not rely on the removed fallback. See the current verification report for what has been run on 0.53.0; historical 0.50 results are not fresh verification on 0.53.

Verified in 0.1.2: 26 native cases, five local contract tests and four targeted placement checks pass on 0.53.0. However, the full older CAD suite stops in a later-editing scenario with open contours; this is unresolved. A minimal comparison case passes, cause unknown. Large patterns with an unfixed centre can also reach 0.53's 4000-unknown limit; test cases with fixed centres pass. See verification.md. Do not lock the user's point automatically or call the historical 18 checks new 0.53 passes.

## Fix on 2026-12-01: 0.1.1

The user tried Belt in the desktop app and received "This entry needs to be run from the agent or CLI". Cause: `default: []` on selection fields. `selection_field` has a different keyword allowlist from scalar fields and does not allow `default`. This applies to both the examined 0.50.0 code and the previously pinned upstream code. All eight selection fields are fixed in the generator; a dedicated regression test covers the case. The previous test_native_forms was too permissive for array fields.

Current package: `dist/sketched-gears-sc-0.1.1.zip`. Geometry/backend are unchanged. Actual desktop clicks still need confirmation from the user; CLI tests are not UI verification. The installed CLI is now 0.53.0. The following is the history of the initial port.

Updated 2026-11-30. Repository: `/home/krillegeddon/source/SketchedGearsSc`. The Fusion repository in `GearSketcher` was left unchanged.

## Delivered

- SketchedGears **0.1.0** as a native SolidCraft command plugin, compiled Rust/Wasm component.
- Six creation commands: standard involute gear, rack, internal ring gear, trapezoidal belt, timing pulley and nominal distance line.
- Editor through **Edit SketchedGears Object** and the object's name. It opens the corresponding standard form with saved values. CLI/MCP uses entry + `object_id`.
- Native input dimensions, coordinate expressions and associative sketch patterns. No automatic User Parameters and no update callbacks.
- Persistent metadata in `storage@0.1`, format 1. Native geometry works without the plugin; the editor requires the installed plugin.
- Timing 8–512 is supported even for odd tooth counts, using two interleaved partial patterns. Standard gears/rings max 128, racks 1–128.
- Work on `main`. No commit, push, PR or published release. The ZIP is a local trial version.

Completed package: **`dist/sketched-gears-sc-0.1.0.zip`**. Install through Preferences → Plugins → Install plugin…; do not select the entire repository archive.

## Verification and documentation

Read the [README](../README.md), [verification](verification.md) and [API research/design decisions](solidcraft-api-research.md).

The host used was SolidCraft CLI **0.50.0** on Linux. Package checks, native plugin cases and real CAD integrations are included in the project. The full detailed report is in `verification-report.json`. `test-output/` contains saved `.sc` documents and results; these are local and Git-ignored.

Desktop clicks, Windows/macOS and test prints have not been completed. The next user test should start with ZIP installation and desktop create/edit/cancel/Undo plus a custom shared parameter. This is not a verified manufacturing model; the original limitations apply.

## Important decisions to preserve

- No automatic User Parameters, no gear symbols/Custom Graphics.
- Timing belt, timing pulley and Distance Line are independent. No belt reference in pulleys or object lookup in the distance formula.
- Original default profile: 5 mm pitch through Module `5 mm / PI`, backing 2 mm, height 1.2 mm, clearance 0.1 mm. The profile is a custom 40° trapezoid, not T5/HTD/GT2 certified.
- Backlash means tooth thinning for a single object. Rack has no fillet.
- Profile inputs are native **text fields**. Union types and regex patterns would prevent SolidCraft's desktop form from rendering, even if the manifest is otherwise accepted. The title must be in `input_schema.title`.
- Carrier diameter encodes dimensionless internal values with an offset. Mathematical lengths are cm, angles rad; host geometry is mm.
- Coordinate expressions may read point coordinates; ordinary dimension expressions may not. Back Point's live depth therefore uses a native helper point.
- Full sketch inspection of large contours can exceed 1 MiB. The final check uses `sketch.solve`; the normal editor uses compact document parameters.
- Sketch names must be resolved to the host's **numeric sketch ID** when storing objects. Saving the user's text name as identity caused a later-editing error for the second object in a shared sketch; this is fixed and integration-tested.

## Code map

- `reference/`: unchanged mathematics from Fusion 0.14.3, only for generation and checking.
- `tools/generate_models.py` → `src/generated.rs`: calculation graph to numerical Rust and native expressions. Do not manually edit generated.rs.
- `src/model.rs`: graph, validation and token-based expression expansion.
- `src/inputs.rs`: fields, units and native evaluation.
- `src/backend.rs`: placement/reference frames, input dimensions, sketches, patterns, distance solver, metadata and editing.
- `src/lib.rs`: Wasm entry and forms.open.
- `tools/make_manifest.py` → `sketched-gears-sc/plugin.json`.
- `wit/plugin.wit`: exact copy of the upstream contract, with source revision and licenses alongside.
- `sketched-gears-sc/tests/`: run by the host's plugin test.
- `tools/verify_host.py`: real Extrude/volume/persistence/reference regressions.
- `tools/build.sh`, `tools/package.py`: build/check and ZIP/check/SHA respectively. They do not install or publish anything.

Rust is now in `~/.cargo/bin`. The build script sets its own PATH. `solidcraft-cli` is the existing AppImage wrapper in `~/.local/bin`.

## Remaining improvements

- Interactive verification of desktop forms and a smoother object picker than the name text field.
- Possible selective reading of large sketches when SolidCraft provides such an API; reference selection currently requires inspecting the entire sketch.
- Physical mechanical testing when the printer works.

No automation or background execution is scheduled after this session. All work and artifacts are local in the repository.
