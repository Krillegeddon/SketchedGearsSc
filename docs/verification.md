# Verification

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
