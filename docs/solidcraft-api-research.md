# SolidCraft: API research and port design decisions

The timing UI now accepts **Pitch** directly (default **5 mm**) for belts, pulleys and Distance Line. The editor displays pitch for existing timing objects as well. The internal geometry and stored module values described below remain module-based: `module = pitch / PI`. User expressions are converted at the UI boundary and remain linked. Standard gear/rack/internal-gear Module fields are unchanged.

## Line endpoints and finished sketches: 0.1.5, 2026-12-01

The “Edit a 2D sketch” error was caused by an unconditional active-sketch requirement. The backend and dialog hook now accept a reference with an existing sketch owner even when no editor is active. Execution opens the owner's existing sketch through sketch.edit. A different active sketch is still rejected. No automatic fixing or new placement point is introduced.

Three targeted CLI checks pass: open sketch/start point, finished sketch/start point and finished sketch/endpoint. They check that only the original sketch exists, that it opens, that the original line remains and that the selected point is retained as the anchor at its exact original position. [Report](endpoint-report-0.1.5.json). Test program: tools/verify_endpoints.py.

Active sketch points are still filtered out by SolidCraft 0.53.0's plugin picker. Preselection is required there. This filter does not apply to a finished sketch; desktop clicks after opening the dialog have not been verified here. These tests did not modify the user's open document.

## Change in 0.1.4: nameless forms and geometry selection

Name has been removed from all forms. Unused internal prefixes are assigned automatically at creation, and Object Name in the editor is replaced by a required `object` selection of a centre/start point or master contour. Metadata retains an internal identity for safe native references. The editor's read entry must not use expr.evaluate on the tested host, since that command is classified as edit; live_params therefore reads dimension values/expressions directly through document.inspect and preserves saved input when the carrier expression is unchanged.

## Changed placement workflow in 0.1.2, 2026-12-01

The user's requirements supersede the earlier fallback choices below: only required references in the active sketch, no automatic sketches/placement points and no plane/coordinate fields. Dialog@0.1 fills native selections from the document's preselection.

The verified reason the point picker does not accept the active sketch is in [0.53.0 plugin_menu.rs](https://github.com/tangency-labs/solidcraft/blob/v0.53.0/crates/ui-egui/src/plugin_menu.rs) (`sketch_point` → EXTERNAL_POINTS) and [viewport.rs](https://github.com/tangency-labs/solidcraft/blob/v0.53.0/crates/ui-egui/src/viewport.rs) (`only_other_points` excludes active_sketch). An ordinary preselection is also Sel::SketchPoint and does not match the mask. The hook normalizes preselection to `{type: external_sketch_point, sketch: active_id, id}`. Static schema defaults on selections are forbidden, but the hook's validated default patch is supported by the host. Direct click selection in the same active sketch remains a host limitation; the user selects before opening.

The following describes the research and historical choices in 0.1.0; the fallback rows no longer apply.

Researched on 2026-11-30. Primary sources are SolidCraft's own code and documentation, not implementations of other gear plugins.

## Sources and reproducibility

- [Official authoring guide](https://github.com/tangency-labs/solidcraft/blob/65234679510808016cf6caf62474b50ecd1e0657/docs/book/src/dev/plugins.md).
- [Plugin API, capability system and native forms](https://github.com/tangency-labs/solidcraft/blob/65234679510808016cf6caf62474b50ecd1e0657/docs/plugins.md).
- [WIT contract](https://github.com/tangency-labs/solidcraft/blob/65234679510808016cf6caf62474b50ecd1e0657/crates/craft-plugin/wit/plugin.wit), copied to `wit/plugin.wit`. Package `craft:plugin@0.2.0`, world `command-plugin`.
- [Native form renderer and supported schema keys](https://github.com/tangency-labs/solidcraft/blob/65234679510808016cf6caf62474b50ecd1e0657/crates/ui-egui/src/plugin_menu.rs).
- Installed host actually used: `solidcraft-cli 0.50.0`, Linux x86_64 AppImage. The manifest's minimum host version is 0.50.0. The copied WIT file from the later source revision above can be linked by this host; package checks and executable tests verify this. Older hosts are not promised.
- Fusion source: `Krillegeddon/SketchedGears`, commit `aff718780926570dedcebbf1e8f194b5e50ac853`, manifest version 0.14.3. The five API-free mathematics modules are frozen in `reference/`.
- Built here with Rust 1.100.1, wit-bindgen 0.63.0 and wasm-tools 1.263.0. Cargo.lock locks Rust dependencies.

Command contracts can be read from the same host, for example `solidcraft-cli commands --id sketch.pattern.circular`. This was decisive: current documentation describes `limits.host_calls`, among other things, which 0.50.0 does not accept. That key is therefore absent from the manifest.

## Architecture

A plugin is `plugin.json` plus a WebAssembly **component**, not ordinary core wasm. Rust is compiled for `wasm32-unknown-unknown`, and `wasm-tools component new` wraps the module. Neither WASI nor networking is used.

Capabilities: `commands@0.2`, `storage@0.1`, `forms@0.1`. Every command used is explicitly listed in the manifest allowlist. No external permissions are requested. `storage.set` holds object data in the open document's plugin storage. It follows saving/opening and Undo and is preserved even without the plugin. The host's `plugin.run` wraps everything in a transaction and rolls back on failure.

`tools/generate_models.py` reads the original expression graphs and generates two representations in `src/generated.rs`: numerical Rust for validation and native SolidCraft expressions for persistence. Involute, root fillet and timing profile mathematics thus have one source. The generator converts cm/rad to dimensionless calculations; the adapter makes mm/unit conversion explicit at the host boundary. Native trigonometric functions receive radian units and inverse trigonometric results are divided by `1 rad`.

`src/inputs.rs` evaluates user expressions with `expr.evaluate`, without creating parameters. `src/model.rs` expands generated identifiers token by token and binds previously created helper points. `src/backend.rs` creates input dimensions, coordinate expressions, contour lines, patterns, calculated distance and metadata. `src/lib.rs` exposes commands and opens prefilled native forms through `forms.open`.

## Why this differs from Fusion

| Choice | Reason and consequence |
| --- | --- |
| Rust/Wasm instead of Fusion Python | SolidCraft executes sandboxed WebAssembly components. The Python original is needed only for generation and verification. |
| Native text fields for profile expressions | The native form renderer renders neither the `number|string` union type nor regex `pattern` on a text field. String fields with string defaults and backend validation are therefore used. Schema `title` belongs on the form, not the entry: entry `label` is reserved for file formats. |
| Menu names and forms through the manifest | SolidCraft does not allow a copy of Fusion's own dialog widgets. The Sketch tab gets the SketchedGears group; the same features are available in Plugins. |
| Editor opens by object name | Saved operations' own forms can be opened through forms@0.1. This version uses names instead of Fusion's Object dropdown/Pick Object. CLI/MCP can list objects through `objects`. |
| Calculated information fields after execution | Pitch Diameter and Centre Distance are returned in the run result; the initial port lacks Fusion's live read-only information fields in the dialog. SolidCraft's dialog hook can be added later without changing native geometry. The saved geometry report updates during plugin editing; it is a run report, not a callback-driven live view of later external parameter changes. |
| Extra name for Distance Line | Provides a clear persistent identity in the same editor and storage as other objects. No automatic link between belt, pulley and line is introduced. |
| Existing sketch or new XY/XZ/YZ sketch | Allows working defaults even in an empty document. With point/line selection, the plugin works in their sketch. |
| Coordinate expressions instead of two distance dimensions per contour point | SolidCraft has native expressions such as `p1.x` and `p1.y`. They create a fixation that continues to follow source points and parameters without a callback. |
| Inputs in small construction-circle diameter dimensions | Preserves the absence of automatic User Parameters and supports zero backlash/clearance through a positive offset. Codec: `diameter = 0.1*(index+1) mm + 0.1 mm * internal_value`; internal lengths are cm, angles rad. |
| Long calculations materialized in helper points | A native coordinate string is limited to 4096 bytes. Early binding of long DAG nodes keeps root fillet expressions short and preserves native dependencies. |
| Two timing patterns | A circular sketch pattern allows at most 500 instances. Two partial, interleaved patterns with `ceil(z/2)` and `floor(z/2)` instances support the full 8–512 range, including odd z and changes between even/odd. The step is `720/z` degrees; the second master tooth is offset by `360/z`. |
| Back Point depth through a helper point | Point coordinates are allowed in coordinate expressions but not in an ordinary dimension expression. The reference rack's depth therefore follows an expression-driven helper point rather than an extra height dimension that would lose the link. The rack's pattern direction references the pitch line natively. |
| Distance solver in nine native circle dimensions | Preserves the original initial value + eight Newton steps without a plugin callback. SolidCraft 0.50 lacks the expression comparisons/`if` used in Fusion. A `sqrt(L - L_min + epsilon)` domain condition preserves invalidity checking when a later parameter change makes the belt too short. |
| Compact solver report after creation | Full `sketch.inspect` of a large ring gear exceeded the host's 1 MiB response limit. `sketch.solve` is sufficient for the final check; the normal editor reads compact document/parameter data. Reference selection still requires full sketch inspection. |

## Same model, same mechanical limitations

Profile resolution, tooth thinning, module relationships, internal base-circle limits, the trapezoid's 40° angle and the timing model's neutral line come from the original. Neither the port nor the original replaces manufacturing calculations. No trochoids, profile shifts or checks against a specific mating gear are added.

A later edit changes only native input-dimension expressions. The host's coordinate dependencies and patterns update the contour. Master lines are not deleted and the object's sketch is not changed. This has been verified with Extrude, all profile inputs and reopening. If the user edits an input dimension directly, the editor reads its live value when it no longer matches the saved source expression.

## Remaining limitations

- Desktop forms, preselection, Preview, Cancel and Undo/Redo need interactive testing. CLI tests are not screenshot/UI verification.
- Native size/memory/response limits also apply to the plugin. Selecting references in a very large sketch can still hit the 1 MiB limit for `sketch.inspect`; a separate smaller sketch is the workaround.
- Sketch names, original references and object names cannot be changed in the object's editing form. Move the user's original points with sketch tools.
- Moving Back Point across the line or across the perpendicular through the start point does not reverse an existing rack. Tooth side/direction are chosen at creation.
- No promise of physically working TPU fit or an interference-free gear pair. These require separate testing.
