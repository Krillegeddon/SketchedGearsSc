# Original mathematics

Unmodified API-free modules from the user's Fusion plugin, SketchedGears 0.14.3:
<https://github.com/Krillegeddon/SketchedGears/tree/aff718780926570dedcebbf1e8f194b5e50ac853/SketchedGears>.

Copied on 2026-11-30 from the local checkout `/home/krillegeddon/source/GearSketcher`. They are used for code generation and independent numerical CAD verification. No Autodesk modules are imported. The runtime plugin contains Rust/Wasm and does not need these Python files.

Changes to the mathematics should be made deliberately here and followed by `python3 tools/generate_models.py`, rather than by manually editing `src/generated.rs`.

`length_geometry.py` is additionally frozen from Fusion commit `e6cb725` (2026-12-06). It supplies the independent oracle for Length Constraint..
