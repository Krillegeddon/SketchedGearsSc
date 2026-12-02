# Performance: 60T belt with a free versus fixed centre point

Measured on 2026-12-01 in SolidCraft CLI 0.53.0, SketchedGears 0.1.4, on the development computer. No changes were made to the user's open CAD document or the plugin's production code.

## Results

Identical inputs: 60 teeth, module `5 mm / PI`, backing 2 mm, tooth height 1.2 mm and centre point (-38, 5) in a new sketch. The only changed condition was a native Fix constraint on the centre point.

| Condition | plugin.run |
| --- | ---: |
| Free centre point | 25,455.660 ms |
| Fixed centre point | 468.944 ms |
| Fixed centre point, separate rerun after the free-point run | 445.183 ms |

[Machine-readable report](performance-60t-report.json). Raw profiles and trace files are available locally in `test-output/performance/`, which is ignored by Git.

The free-point run reproduces the user's report of over 20 seconds. The fixed-point run is approximately 54 times faster. This shows that centre-point freedom and the coupled native sketch solve are decisive, despite identical profile mathematics and tooth count.

## Where the time goes

Profiling the free centre point gives:

- `plugin.run`: 25.456 s total.
- Two `sketch.pattern.circular`: 9.022 s combined.
- Six `sketch.circle.center`: 16.065 s combined.
- Explicitly measured `sketch solve` spans: 12.573 s, 108 calls throughout the script. Several occur inside the pattern/circle commands above; these times must not be added again.
- `sketch profiles`: 20 ms total. This is not primarily contour identification or solid modelling.
- The plugin's own profiled self span: approximately 218 ms, which also includes component/host boundary work; it is not a pure mathematics measurement.

The belt's toothed contour consists of **1,200 line segments** (20 per tooth), plus two reference/outer circles, four input circles and helper points. The port makes many separate native mutation calls that evaluate/solve the sketch. With a free centre point, the coupled solver group becomes much more expensive. In particular, late pattern/circle steps dominate once the complete contour exists.

As a separate check, the generated Rust function `generated::belt` was compiled natively with `rustc -O` and run 100,000 times with black_box. This took 53.373 ms total, about **0.534 microseconds per master-sector model**. This test excludes WebAssembly, expression compilation, the 60 native copies and the CAD solver, and must not be presented as the time for creating the entire belt. It only confirms that trigonometry in the pure profile core is very small compared with the CAD work.

## Practical conclusion

This is a problem in the combination of the port's current solver-driven representation and the host's handling of a free centre point. It is not a reasonable cost for just 60 tooth profiles.

A temporary workaround is to fix the centre point before creation. **This locks the point's position** and must be a deliberate user choice. The plugin has not been changed to fix the user's point automatically.

A lasting optimization needs to reduce unnecessary native recomputation and keep the generated profile easy to place without making the whole contour an expensive general solver problem. Merely optimizing numerical sine/cosine calculations does not address the measured bottleneck. This measurement does not mean such an optimization has already been implemented.
