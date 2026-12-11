# Handoff: SolidCraft port

## Current version: 0.1.13, 2026-12-11

User explicitly approved two real circular arcs and two straight flanks per timing tooth, and explicitly said backward compatibility is unnecessary because testing is in empty designs. Removed the migration code. Recreate older timing objects; new objects use `geometry.placement = four_curve_timing_v1`.

The frozen sampled reference is unchanged. `tools/generate_models.py` selects its four flank corners and adds the next tooth's left root corner. `emit_timing` creates two flank lines and two native centre-point arcs; the land arc is not split at the sector boundary. Both timing belts and pulleys use this representation. `reference/timing_arc_geometry.py` is an independent numeric oracle, including exact arc contributions to Green's-theorem area.

The first master uses relative XY dimensions; an arc's end Y is left to its intrinsic radius equation, avoiding redundant dimensions. The second uses radii and angles from a separate 1 mm +X construction reference. Do not reference the first master's spokes for those angles: that couples the two patterns and makes even fixed-centre 512 exceed the solver limit. Current construction needs only six helper lines. Both interleaved patterns stay under 500 instances.

Free-centre count edits 60→100→101→99→8→100→60, shared pitch/backing changes, centre dragging and reopen are covered. Constrained-centre 511→512 and edited-contour extrusion are covered. Free-centre 100→256 and 255→256 still produce native numerical conflicts on CLI 0.60.2, despite being below the connected-group limit. Do not claim arbitrary free-centre counts work. Existing Extrude selector problems remain separate. No desktop install, document changes, commit or push.

## Version 0.1.12, 2026-12-10

Fixed native timing tooth edits with a free centre. `backend::emit_timing` uses relative native XY dimensions for the first master, and radius/relative-angle dimensions on construction spokes for the second. Keep the two original partial circular patterns. Absolute coordinate fixes were stale when the solver moved a free centre; fixing the user's centre is not an acceptable remedy. Do not replace the second master's angular constraints with unsigned XY offsets: an offset reaches zero at eight teeth and can choose the wrong side when growing again. A nested three-pattern prototype also failed the 511→512 check and was discarded.

Existing timing objects upgrade once through Edit Object → Apply (or the belt/pulley entry with explicit existing values). `geometry.placement = relative_dimensions_v1` marks converted objects. Release only the old master/second seed points, add native constraints while keeping all existing curves/patterns/input carriers, then restore the centre's pre-upgrade position by a native drag, never a Fix. Skip no-op input writes. Old calculation helpers are retained to avoid deleting possible user references. New objects need no coordinate-expression helpers.

`tools/verify_timing_dependencies.py` checks actual segment endpoints against frozen references, free-centre motion, native edits, reopen, 511→512 with a fixed centre, edited-contour extrusion volumes and migration/idempotence from the retained 0.1.11 ZIP. Tested on CLI 0.60.2. Existing belt Extrude selectors still fail after count changes; that separate problem is not repaired. Large free patterns still hit the host's solver-group limit. No desktop installation or user-document edits were made.

## Version 0.1.11, 2026-12-08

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
