# TruthVis — technical note

TruthVis is a closed-loop generator for visual question answering. A seeded scene graph is the only source of both the picture and the question. The stored answer is checked by a second implementation and, where a measurement is stable, by the pixels themselves. A model is scored only after those checks pass.

## Architecture

`truthvis generate --seed N --n K` draws a schedule that covers nine question templates and three difficulty levels before it repeats a pair. Each item gets its own RNG stream (`seed` and index), so item *i* does not depend on how many items follow it. The scene builder writes raw facts only: category names, integers, colors, and geometry. It does not ask a model to invent a question or an answer.

Rendering uses Matplotlib for bar, line, and pie charts and Pillow for tables, gauges, counts, and spatial layouts. Both paths emit a 640×480 RGB PNG through Pillow with fixed compression, so the hash is of the pixels rather than of encoder timestamps. The sidecar JSON stores the facts, the question, and the answer key.

Two checkers then run, and they do not share code:

1. **Graph oracle** (`truthvis/oracle.py`) recomputes the answer from the facts. The generator stored the answer using `truthvis/answers.py`. Verify requires the strings to match. A corrupted key fails even if the image is untouched.
2. **Pixel oracle** (`truthvis/pixels.py`) measures the image. Bar rank and bar value come from color masks inside each bar’s column. Pie rank comes from pixel counts per slice color. Gauge value comes from the mean angle of the needle pixels. Counts are connected components. Spatial questions compare color centroids. The pixel path does not read `values`, object coordinates, or the stored answer. It is applied to 40 of the 50 sample tasks. Line charts and tables are graph-checked only; reading a plotted series or a grid cell from pixels is not reliable enough to use as a gate.

The grader accepts numeric answers within a documented tolerance (0.51 for integer chart and table values, 2.0 for a needle reading, 0 for counts) and category aliases (`C`, `bar C`, `Category C`), including a short final-answer sentence.

## Why the answer is independently verified

A benchmark that asks a model to judge another model cannot separate a bad item from a bad judge. TruthVis never does that. The label is a pure function of the scene graph, recomputed by separate code, and for the chart, gauge, count, and spatial families it is also recovered from the raster. `truthvis verify` additionally regenerates the whole set from the seed and requires SHA-256 equality, then whitens one image and replaces one stored answer. Both tampered cases are rejected. On the committed sample: graph agreement 50/50, pixel agreement 40/40, hash match 50/50, both mutations caught.

## Variation

Difficulty is a set of knobs, not a prompt. Easy items use few marks, separated values (gap 14), large type, and distinct colors. Medium adds items, a smaller gap, mild rotation, and a second line series. Hard uses a muted palette whose colors are still far enough apart for a mask (pairwise L1 at least 100), gap 4, smaller type, 28° labels, and margin clutter. When a line chart has two series, the named series is not the one with the higher peak, so “the tallest line” is the wrong strategy. Background tint tracks difficulty but stays outside the measured marks.

The sample (seed 42, n = 50) spans all 9 templates, all 3 difficulties, and 7 families (17 bar, 6 line, 6 pie, 4 table, 6 gauge, 6 count, 5 spatial). There are 0 identical PNGs and 0 identical scene graphs.

## Findings and limitations

A real run of **Gemini `gemini-3.5-flash-lite`** on the same 50-task set scored **47/50 (94.0%)** with the image and **3/50 (6.0%)** with the question text only. Zero API errors. By difficulty with the image the scores were almost flat: easy 15/16 (93.8%), medium 15/16 (93.8%), hard 17/18 (94.4%). Without the image: easy 0/16, medium 1/16 (6.2%), hard 2/18 (11.1%).

With the image, every bar, line, pie, table, and spatial item was correct (38/38). The misses were:

- `tv-42-0004` (`gauge_read`, medium): analog needle, true value 13, model answered 20 (outside the ±2 gauge tolerance).
- `tv-42-0026` (`gauge_read`, hard): analog needle, true value 7, model answered 17.
- `tv-42-0020` (`count_objects`, easy): two orange circles plus other shapes; the model answered 3.

So gauge reading was 4/6 (66.7%) and counting was 5/6 (83.3%). The no-image control was 0% on every template except spatial yes/no questions (3/5, 60.0%), which is consistent with chance on a binary item rather than text leakage. The 88-point with-image versus no-image gap is the evidence that the questions need the picture.

The offline mock, a pixel measurer rather than a VLM, still scores **40/50 (80.0%)** with the image and **9/50 (18.0%)** without it. It is perfect on every pixel-checked template and scores 0/6 on line maxima and 0/4 on table cells, which matches the missing OCR. OpenAI-compatible models were not run; that is recorded in `outputs/evidence/real_models.json`.

Limitations: the set is synthetic charts and diagrams, not photographs. Pixel checks are not used for lines and tables. Gauge scoring allows ±2 because the needle is continuous, and analog needle reading is still the weakest Gemini skill on this set. PNG hashes are stable inside the pinned Matplotlib, NumPy, and Pillow versions; another FreeType build can change them, which is why `verify` regenerates in the same environment. Hard-mode colors are close for a person and still separable by a threshold, so the pixel checker is not a substitute for a model on that knob.

## Stack

Python 3.11+ (verified on 3.12.3), Matplotlib, Pillow, NumPy, pytest. Optional: `google-genai` for Gemini, and the standard library for any OpenAI-compatible chat-completions endpoint. CPU only. MIT license.
