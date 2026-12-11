# Verification

## Version 0.1.13 — four-curve timing teeth, 2026-12-11

The requested approximation uses two native concentric arcs and two straight flanks per tooth. The old twenty-segment contour is no longer emitted. Six construction lines control the two masters. The frozen sampled reference remains unchanged; `reference/timing_arc_geometry.py` independently calculates corner coordinates, radii and exact profile areas for the new contour.

`tools/verify_timing_dependencies.py` checks both belts and pulleys through native count changes 60→100→101→99→8→100→60 with a free centre, shared pitch/backing changes, centre dragging and save/reopen. It checks every normal curve, arc radius/centre, arc/line counts, two translational degrees of freedom and analytic profile area. It also checks 511→512 with a fixed centre and closed-solid volume when extruding the edited contour. Backward compatibility was explicitly excluded; no old-object migration is implemented.

Native limitations remain: isolated free-centre 100→256 and 255→256 changes produce numerical constraint conflicts on CLI 0.60.2. The source masters must use independent angular references; coupling the second master to the first through angular spokes causes fixed-centre 512 to exceed 4000 unknowns. Existing Extrude-profile selector errors are not repaired.

Results on CLI 0.60.2: 38 native host cases, seven local manifest tests, 24 targeted geometry checks and both Pitch/Edit Object scenarios pass. The targeted checks inspect 9,760 tooth curves; maximum endpoint/radius/centre error is below 0.000000265 mm. A 100-tooth belt has 400 tooth curves, 601 sketch points and two free translational degrees of freedom. The component and ZIP pass package checks. Reports: [native cases](plugin-test-report-0.1.13.json), [timing geometry](timing-dependencies-report-0.1.13.json).

## Version 0.1.12 — free timing centres, 2026-12-10

SolidCraft CLI 0.60.2 reproduces the reported 60→70 failure with the 0.1.11 package: the free centre moves during solving while expression-fixed helper and tooth points retain stale absolute coordinates. A solved status and the reported pitch diameter do not establish that the teeth are correct.

Timing objects now use native dimensions relative to the selected centre. The interleaved second master uses construction spokes, radius dimensions and relative angular dimensions; it has no absolute coordinate fixes and avoids the unsigned Cartesian-dimension branch ambiguity at eight teeth. Both original partial patterns are retained.

`tools/verify_timing_dependencies.py` compares every normal tooth segment with the independent reference model after 60→70→61→8→65→60, shared pitch/backing changes, centre dragging and save/reopen for belts and pulleys. Free centres retain two degrees of freedom. It also checks 511→512 with a fixed centre, solid volume when extruding the edited contour, and a one-time migration of actually corrupted 0.1.11 geometry. Migration retains existing curve IDs, placement and expressions; repeating Apply adds no more geometry. The legacy fixture is extracted from the retained 0.1.11 installation ZIP.

Results: 38 native host cases, seven local manifest tests and all 28 targeted checks pass. The targeted checks compare 48,640 tooth segments; the maximum endpoint error is below 0.000000083 mm. See the [geometry report](timing-dependencies-report-0.1.12.json). The component and installation ZIP pass package validation.

The host still rejects very large free patterns at its 4000-unknown connected-group limit. This change does not fix existing Extrude profile selectors: an explicit belt-ring Extrude followed by 60→70 still fails to find its old curve set on 0.60.2. Extruding the corrected 70-tooth sketch works. No automatic Extrude repair or desktop installation is included.

## Native pulley tooth edits — 2026-12-08

User edits the ordinary tooth-count dimension/parameter, not Edit Object. `tools/reproduce_pulley_profile.py` reproduces 16 → 12 → 16 → 15 → 12 after an explicitly selected-profile Extrude in an isolated CLI document. SolidCraft stores the selected contour as 320 curve IDs at 16 teeth; at 12 teeth the current contour has 240. The exact selector becomes stale and the host falls back to the profile with overlapping curves, emitting the reported warning. In this isolated case the Extrude has no feature error, stays closed and has the independently calculated correct volume. This does not prove that the user's entire document or later operations are correct.

The stale selector and warning survive save/reopen. Reselecting the current profile through native timeline.edit clears the warning while preserving the Extrude feature. The native parameter workflow does not invoke plugin editing code. design.changed listeners are read-only and cannot edit the selector, so automatic repair after native edits is not supported by this plugin API. No new plugin version was issued for this investigation. The separate belt-ring selection problem is deferred at the user's request.

## Version 0.1.11 — individual Sketch buttons

Validated with SolidCraft CLI 0.58.3: Wasm build, plugin folder/ZIP checks, seven local manifest tests and 38 native host cases. Seven interactive entries each declare only a Sketch ribbon slot; every entry opts out of Model. The launcher and custom group icon are removed. Desktop rendering was not tested. Geometry is unchanged from 0.1.8 below.

Report: [host cases](plugin-test-report-0.1.11.json).

## Version 0.1.8 — 2026-12-08

Tested with SolidCraft CLI 0.53.0 on Linux:

- Seven local manifest/form tests pass.
- 38 native host cases pass, covering all eight entries, profile limits, invalid inputs, placement, preselection, units and Length Constraint.
- Four targeted checks in `tools/verify_length.py` pass: the approximate Fusion formula checked against its frozen Python implementation; signed adjustments and shared parameter updates; one native dimension without helper geometry or metadata; rerun and existing line/endpoint dimension reuse; unchanged anchor/construction state; save/reopen; finished-sketch handling; and counts outside profile-generation limits.
- Two targeted timing pitch scenarios in `tools/verify_pitch.py` pass, including creation, pitch editing and explicit module API editing for belts and pulleys.
- Wasm component and installation ZIP pass SolidCraft's package checks.

Reports: [host cases](plugin-test-report-0.1.8.json), [length scenarios](length-report-0.1.8.json).

The broader geometry workflow originally ran on 0.50.0. On 0.53.0 it has a known failure in an editing scenario after Extrude; full downstream editing is not verified. Desktop clicks, Windows/macOS and physical fit have not been tested. Large patterns with free centre points can be slow or hit the solver limit; see [performance measurements](performance-60t.md).

A general native `cargo test` invocation cannot link the Wasm WIT export names as a Linux shared library. Actual plugin verification runs the Wasm component in SolidCraft CLI.

```bash
python3 -m unittest discover -s tests -v
solidcraft-cli plugin test sketched-gears-sc --require-cases
python3 tools/verify_length.py
python3 tools/verify_pitch.py
```
