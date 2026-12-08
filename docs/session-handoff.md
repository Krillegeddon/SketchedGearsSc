# Handoff: SolidCraft port

## Current version: 0.1.11, 2026-12-08

User requested restoration of individual side-by-side command buttons, only in the Sketch editor. Removed the launcher entry/dialog and custom group icon. Seven interactive entries each have one Sketch ribbon slot with their readable command label and `model_group: false`. List Objects is API-only, also excluded from the Model group. No runtime.ribbon_groups declaration. Each button opens its existing command form directly. Minimum host version remains 0.58.3. No geometry changes.

## Native pulley profile warning — 2026-12-08

User changed tooth count through an ordinary dimension/parameter. Reproduced the exact warning: an explicit Extrude profile stores every current outer curve ID. Changing teeth changes the pattern's boundary set; SolidCraft falls back to overlap and retains the old selector. In the isolated 16→12 test the body remains closed and has correct volume, despite the warning. `tools/reproduce_pulley_profile.py` checks down/up/odd counts, reopen and native profile reselect. Native reselect clears the warning. No automatic native-edit fix or new installer was delivered: plugin design listeners are read-only. Do not present an Edit Object-only repair as fixing the user's native-parameter workflow. A temporary prototype was removed. Belt disk problem remains explicitly deferred.

## Geometry version: 0.1.8, 2026-12-08

Compared Fusion weekend commit `e6cb725` with SolidCraft `93f5ff9`. Pitch UI was already present. Added Length Constraint (`length` entry), the same approximate single-dimension formula, signed Length Adjustment, native expression linkage and reuse of existing aligned line/endpoint dimensions. No helper geometry, metadata or automatic User Parameters. Creation command names match Fusion: Cogwheel, Rack, Internal Gear, Timing Belt, Timing Pulley and Edit Object. Length Constraint follows Timing Belt.

The user confirmed that no compatibility with discarded test documents is needed. There is only one centre-length command, Length Constraint. Superseded installers and reports were removed. Fusion recompute guards, projected-centre workarounds and Extrude profile rebinding were excluded.

Validation: seven local form tests, 38 native host cases, four targeted length scenarios and two timing pitch scenarios. See verification.md and the 0.1.8 reports. Built local ZIP; no install, commit, push or publication. Desktop interaction and physical fit were not tested.

## Host behaviour to preserve

- SolidCraft CLI 0.53.0, Linux. Native forms have string scalar fields and required selection arrays without static defaults.
- Active-sketch point pickers exclude active sketch points in this host version. Preselect a point before opening the command. The dialog hook normalizes local references and fills pick defaults from preselection.
- No new sketch or placement point. A selected reference in a finished sketch reopens that existing sketch. Reject a reference owned by a different active sketch.
- No automatic User Parameters or automatic Fix constraints. A free belt centre can be much slower; see performance-60t.md.
- Objects receive automatic internal IDs. Edit Object selects the centre/start point or master contour; shared anchors require a master contour.
- The editor's read entry must not call expr.evaluate. Read native dimension values through document.inspect and retain saved source expressions while carrier expressions match.
- Native carrier dimensions encode internal cm/rad values with an offset. Coordinate expressions and ordinary dimensions have different allowed dependencies; rack backing depth uses a helper point.
- Downstream Extrude editing has a known limitation in 0.53.0. Do not claim complete desktop or physical verification.

## Code and checks

- `reference/`: frozen API-free Fusion mathematics; `length_geometry.py` is the independent Length Constraint oracle.
- `tools/generate_models.py` generates `src/generated.rs`; do not edit the generated file manually.
- `src/inputs.rs`, `src/model.rs`, `src/backend.rs`: evaluation, expression graph, placement, geometry, native dimensions and object editing.
- `src/length.rs`: ordinary line length expression and signed adjustment; edit the native dimension or rerun the command.
- `src/dialog.rs`, `src/lib.rs`: native preselection hook, entry dispatch and object forms.
- `tools/make_manifest.py` generates the manifest. `tools/build.sh` builds/checks Wasm; `tools/package.py` creates/checks ZIP and checksum.
- `tools/verify_length.py`, `tools/verify_pitch.py`: current targeted checks in isolated temporary documents. Native host fixtures live under `sketched-gears-sc/tests/`.
- `tools/verify_identity.py`, `tools/verify_placement.py`, `tools/verify_endpoints.py`: existing targeted host workflows. `tools/verify_host.py` retains the broader geometry workflow with the known downstream edit limitation.

No background automation is scheduled. Changes remain local and uncommitted.
