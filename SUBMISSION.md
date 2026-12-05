# Submission paste sheet

Copy each block into the matching field on the hack2skill Participant Dashboard. The official public FAQ asks for a working solution, source code, setup instructions, sample outputs, validation evidence, and a brief technical explanation. Exact field labels are only visible after you register and open the dashboard; the blocks below are named so they can be pasted into whatever the form calls them.

**Track:** Visual Task Factory (Challenge 02)

**Author:** Parth Tomar, IIT Patna

**Intended repo (make this public at submission time):** https://github.com/couder-04/truthvis

Checker scores and mock rows are from this repository. Gemini `gemini-3.5-flash-lite` scores are from a real run on the committed 50-task set. OpenAI was not run.

---

## Project title

```
TruthVis
```

## Short description / one-line summary

```
TruthVis generates synthetic visual questions with answers checked from the scene graph and from the pixels, then scores multimodal models against that key, including a no-image control.
```

## Problem

```
Multimodal benchmarks often trust a model’s own reading of an image, or a second model acting as judge. When the picture is real, the label can be wrong, ambiguous, or leaked by the question text. It is then unclear whether a failure is the model, the item, or the judge. Teams need visual items whose correct answer is known independently of any AI system, with enough controlled variation to see where vision succeeds and where it breaks.
```

## Approach / solution

```
TruthVis draws a seed-locked scene graph and renders it to a PNG with Matplotlib and Pillow. Question templates fill their slots only from that graph: tallest or shortest bar, value of a named bar, maximum of a named line series, largest pie slice, table cell, gauge reading, colored-shape count, and left-of / above relations. Three difficulty levels change clutter, color separation, font size, label rotation, and value gaps. The stored answer is recomputed by a second function. On bar, pie, gauge, count, and spatial items, a pixel measurement must agree as well. A grader handles numeric tolerance and aliases such as “C”, “bar C”, and “Category C”. An evaluation harness plugs in Gemini, any OpenAI-compatible endpoint, or an offline mock, caches responses, and repeats every item with the image removed. Reports are a Markdown table and a static dashboard with a failure gallery.
```

## Results

```
On the committed 50-task set (seed 42), covering all 9 templates and 3 difficulties:

• Graph oracle agreement: 50/50 (100%).
• Pixel oracle agreement: 40/40 (100%) on bar, pie, gauge, count, and spatial items. Line charts and tables are graph-checked only.
• Repeatability: regenerating seed 42 matched all 50 PNG SHA-256 hashes.
• Mutation: replacing the stored answer, and replacing an image with a white canvas, were both caught.
• Diversity: 0 identical PNGs and 0 identical scene graphs.
• Offline mock, with image: 40/50 (80.0%). It scores 100% on pixel-checked templates and 0% on line maxima and table cells, because the mock does not read text.
• Offline mock, no image: 9/50 (18.0%).
• Gemini gemini-3.5-flash-lite, with image: 47/50 (94.0%). Misses: two analog gauges (tv-42-0004 predicted 20 instead of 13; tv-42-0026 predicted 17 instead of 7) and one count (tv-42-0020 predicted 3 orange circles instead of 2).
• Gemini gemini-3.5-flash-lite, no image: 3/50 (6.0%). The three hits were yes/no spatial questions.
• OpenAI-compatible models: not run. No scores are claimed for them.

Evidence files: outputs/evidence/oracle_score.json, repeatability.json, mutation.json, diversity.json, no_image_baseline.json, real_models.json. Human-readable report: outputs/eval/report.md and outputs/eval/dashboard.html. Chart: outputs/eval/accuracy_by_template.png. Tests: python -m pytest (20 passed, no API keys).
```

## Tech stack

```
Python 3.11+, Matplotlib, Pillow, NumPy, pytest. Gemini via google-genai (GEMINI_API_KEY). OpenAI-compatible HTTP (OPENAI_API_KEY, OPENAI_BASE_URL, OPENAI_MODEL). No GPU. MIT license.
```

## Repository link

```
https://github.com/couder-04/truthvis
```

This is the intended public URL. The repository is not on GitHub yet (it could not be created or pushed from this machine: the Cursor GitHub tools cannot create repos or commit files, and the box has no `gh` or git push credentials). After the private repo is created and you flip it public for the judges, paste the same link.

## Setup and demo instructions

```
Requires Python 3.11 or newer. No API key is required for the official demo (offline mock backend).

python3 -m venv .venv
source .venv/bin/activate
python -m pip install -U pip
python -m pip install -r requirements.txt
python -m pip install -e . --no-deps
bash scripts/demo.sh

That generates 50 tasks from seed 42, verifies oracles, repeatability, and mutation checks, scores the mock backend with and without the image, and writes outputs/eval/report.md, outputs/eval/dashboard.html, and outputs/evidence/.

To score a real Gemini model instead:

export GEMINI_API_KEY=your_key
export GEMINI_MODEL=gemini-3.5-flash-lite
truthvis evaluate --backend gemini --out outputs
truthvis report --out outputs

Do not commit .env. Nothing in .env is read automatically; export the variables in the shell.
```

## USP / originality (if the form has this field)

```
The label is not produced by a model and is not graded by a model. A separate oracle recomputes it from the scene graph, a pixel check confirms it where measurement is cheap, regeneration from the same seed must reproduce SHA-256 image hashes, and tampered images or answers are rejected. A no-image baseline shows the question text is not enough. The same harness accepts a real multimodal API without changing the items.
```

## Longer technical explanation (if the form has a large write-up box)

Reuse the Approach, Results, and USP blocks above, or paste TECHNICAL.md from the repo. The short version:

```
TruthVis is a seed-deterministic visual-task factory. A scene graph is sampled from nine templates and three difficulties, rendered to a PNG, and stored with a question whose slots come only from that graph. A graph oracle recomputes the answer; a pixel oracle must agree on bar, pie, gauge, count, and spatial items. verify() regenerates the set, checks SHA-256 hashes, and tampers one answer and one image to prove the checks catch both. evaluate() scores Gemini, an OpenAI-compatible endpoint, or an offline mock, then repeats every item with the image removed. On the committed seed-42 set, oracles agree 100%, hashes match, Gemini 3.5 Flash-Lite scores 47/50 with the image and 3/50 without, and the mock scores 40/50 with the image and 9/50 without. Failures are concentrated in analog gauge reading and one object-count item, which is the kind of diagnostic the factory is meant to surface.
```

---

## How this maps to the judging criteria

- **Working implementation (25%).** `bash scripts/demo.sh` is a one-command, no-key run. The package is pip-installable, `python -m pytest` has 20 passing tests, and the CLI covers generate, verify, evaluate, and report. Committed sample images, evidence JSON, a Markdown report, and a static dashboard are in the repo.
- **Accuracy and validation (25%).** Graph oracle 50/50, pixel oracle 40/40, seed-42 SHA-256 repeatability, mutation checks, and a no-image control. A real Gemini run (47/50 vs 3/50) and an offline mock (40/50 vs 9/50) are both reported, including the three Gemini misses.
- **Meaningful variation (20%).** Nine templates and three difficulties (clutter, color separation, font size, label rotation, value gaps). Diversity check: no identical PNGs and no identical scene graphs in the 50-item set.
- **Originality and engineering (15%).** Dual oracles (graph + pixels) rather than a model-as-judge; seed-locked hashes; alias-aware grader; pluggable backends with response caching; no-image ablations without changing the items.
- **Practical impact and clarity (15%).** The factory shows where a frontier VLM still fails (analog gauges, a close object count) versus where text leakage would have hidden the problem (6% no-image vs 94% with image). README, TECHNICAL.md, this paste sheet, and a two-minute demo script plus a recorded mock-backend terminal demo are ready for reviewers.

---

## Files to upload if the dashboard allows attachments

From the repo (or the copies in `/workspace/truthvis_share/`):

- `outputs/eval/report.md` — human-readable scores
- `outputs/eval/dashboard.html` — static failure gallery
- `outputs/eval/accuracy_by_template.png` — per-template chart
- `outputs/evidence/` — oracle, repeatability, mutation, diversity, and model JSON
- `/workspace/truthvis_share/demo_2min.mp4` — recorded mock-backend demo (and `demo_highlights.gif`) if the form asks for a video. A spoken 2-minute script is in `/workspace/truthvis_share/DEMO_SCRIPT.md`.

The public FAQ does not list a demo video as a required field, but the dashboard may still have one. Use the MP4 if it does.
