# Submission paste sheet

Copy each block into the matching form field. Checker scores and mock rows are from this repository. Gemini `gemini-3.5-flash-lite` scores are from a real run on the committed 50-task set. OpenAI was not run.

## Project title

TruthVis

## One-line summary

TruthVis generates synthetic visual questions with answers checked from the scene graph and from the pixels, then scores multimodal models against that key, including a no-image control.

## Problem

Multimodal benchmarks often trust a model’s own reading of an image, or a second model acting as judge. When the picture is real, the label can be wrong, ambiguous, or leaked by the question text. It is then unclear whether a failure is the model, the item, or the judge. Teams need visual items whose correct answer is known independently of any AI system, with enough controlled variation to see where vision succeeds and where it breaks.

## Solution

TruthVis draws a seed-locked scene graph and renders it to a PNG with Matplotlib and Pillow. Question templates fill their slots only from that graph: tallest or shortest bar, value of a named bar, maximum of a named line series, largest pie slice, table cell, gauge reading, colored-shape count, and left-of / above relations. Three difficulty levels change clutter, color separation, font size, label rotation, and value gaps. The stored answer is recomputed by a second function. On bar, pie, gauge, count, and spatial items, a pixel measurement must agree as well. A grader handles numeric tolerance and aliases such as “C”, “bar C”, and “Category C”. An evaluation harness plugs in Gemini, any OpenAI-compatible endpoint, or an offline mock, caches responses, and repeats every item with the image removed. Reports are a Markdown table and a static dashboard with a failure gallery.

## Tech stack

Python 3.11+, Matplotlib, Pillow, NumPy, pytest. Gemini via google-genai (`GEMINI_API_KEY`). OpenAI-compatible HTTP (`OPENAI_API_KEY`, `OPENAI_BASE_URL`, `OPENAI_MODEL`). No GPU. MIT license.

## USP

The label is not produced by a model and is not graded by a model. A separate oracle recomputes it from the scene graph, a pixel check confirms it where measurement is cheap, regeneration from the same seed must reproduce SHA-256 image hashes, and tampered images or answers are rejected. A no-image baseline shows the question text is not enough. The same harness accepts a real multimodal API without changing the items.

## Validation approach

On the committed 50-task set (seed 42), covering all 9 templates and 3 difficulties:

- Graph oracle agreement: 50/50 (100%).
- Pixel oracle agreement: 40/40 (100%) on bar, pie, gauge, count, and spatial items. Line charts and tables are graph-checked only.
- Repeatability: regenerating seed 42 matched all 50 PNG SHA-256 hashes.
- Mutation: replacing the stored answer, and replacing an image with a white canvas, were both caught.
- Diversity: 0 identical PNGs and 0 identical scene graphs.
- Offline mock, with image: 40/50 (80.0%). It scores 100% on pixel-checked templates and 0% on line maxima and table cells, because the mock does not read text.
- Offline mock, no image: 9/50 (18.0%).
- Gemini `gemini-3.5-flash-lite`, with image: 47/50 (94.0%). Misses: two analog gauges (`tv-42-0004` predicted 20 instead of 13; `tv-42-0026` predicted 17 instead of 7) and one count (`tv-42-0020` predicted 3 orange circles instead of 2).
- Gemini `gemini-3.5-flash-lite`, no image: 3/50 (6.0%). The three hits were yes/no spatial questions.
- OpenAI-compatible models: not run. No scores are claimed for them.

Evidence files: `outputs/evidence/oracle_score.json`, `repeatability.json`, `mutation.json`, `diversity.json`, `no_image_baseline.json`, `real_models.json`. Human-readable report: `outputs/eval/report.md` and `outputs/eval/dashboard.html`. Tests: `python -m pytest` (20 passed, no API keys).

## Author

Parth Tomar, IIT Patna.
