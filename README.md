<p align="center"><img src=".github/banner.svg" width="100%" alt="TruthVis: Do vision models really look at the picture?" /></p>

# TruthVis

TruthVis builds synthetic visual questions whose answers are known before any model sees the image. A second checker recomputes each answer from the scene graph, and a pixel measurement agrees on the templates where that measurement is reliable. The same harness then scores a multimodal model, including a no-image control that shows the question cannot be answered from text alone.

Author: **Parth Tomar** (IIT Patna). Built for the Innodata AI Hackathon (hack2skill), track Visual Task Factory.

## Five-minute setup

Requires Python 3.11 or newer. This repository was verified on Python 3.12.3.

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -U pip
python -m pip install -r requirements.txt
python -m pip install -e . --no-deps
```

## One-command demo

No API key is required. The demo uses the offline `mock` backend.

```bash
bash scripts/demo.sh
```

That generates 50 tasks from seed 42, checks them, scores the mock backend with and without the image, and writes:

- `outputs/eval/report.md`
- `outputs/eval/dashboard.html`
- `outputs/evidence/`

## Run with Docker

The image installs the pinned dependencies and, by default, runs the pytest suite plus the offline (no-key) pipeline. No API key is baked into the image.

```bash
docker build -t truthvis .
docker run --rm -v "$PWD/docker-outputs:/app/outputs" truthvis
```

Mount a separate host directory (as above), not the committed `outputs/` folder, so a mock run does not overwrite the recorded Gemini report.

To optionally score Gemini, pass the key at run time only:

```bash
docker run --rm \
  -e GEMINI_API_KEY \
  -e GEMINI_MODEL=gemini-3.5-flash-lite \
  -v "$PWD/docker-outputs:/app/outputs" \
  truthvis
```

`-e GEMINI_API_KEY` forwards the variable from your shell. Do not write the key into the Dockerfile, a compose file, or the image.

## Commands

```bash
truthvis generate --seed 42 --n 50 --out outputs
truthvis verify --out outputs
truthvis evaluate --backend mock --out outputs
truthvis report --out outputs
python -m pytest
```

`verify` regenerates the set from the seed, checks SHA-256 hashes, recomputes every answer, measures pixels where that is reliable, and tampers one answer and one image to confirm the checks catch both.

## Plug in a real model

Copy `.env.example` to `.env` and export the variables. Nothing in `.env` is read automatically; export them in the shell. Do not commit keys.

Gemini:

```bash
export GEMINI_API_KEY=...
export GEMINI_MODEL=gemini-3.5-flash-lite   # optional; default in this repo
truthvis evaluate --backend gemini --out outputs
truthvis report --out outputs
```

OpenAI-compatible endpoint (Groq, OpenRouter, OpenAI, or a local server):

```bash
export OPENAI_API_KEY=...
export OPENAI_BASE_URL=https://api.groq.com/openai/v1
export OPENAI_MODEL=meta-llama/llama-4-scout-17b-16e-instruct
truthvis evaluate --backend openai --out outputs
truthvis report --out outputs
```

Responses are cached under `outputs/eval/cache/` (gitignored). Evaluate also runs the same questions with the image removed and writes `outputs/evidence/no_image_baseline.json`.

## Results

All figures below are from the committed 50-task set (seed 42). Graph and pixel oracles, repeatability, and mutation checks are unchanged. The **Gemini** rows are a real `gemini-3.5-flash-lite` run (`truthvis evaluate --backend gemini --model gemini-3.5-flash-lite`). The **mock** rows are the offline pixel measurer, not a multimodal model. OpenAI-compatible models were not run.

| Backend | Image | Correct | Accuracy |
| --- | --- | ---: | ---: |
| Gemini (`gemini-3.5-flash-lite`) | with image | 47/50 | 94.0% |
| Gemini (`gemini-3.5-flash-lite`) | no image | 3/50 | 6.0% |
| mock (`mock-pixel-1`) | with image | 40/50 | 80.0% |
| mock (`mock-pixel-1`) | no image | 9/50 | 18.0% |
| OpenAI-compatible | with image | — | not run (no `OPENAI_API_KEY`) |

Gemini accuracy by template:

| Template | With image | No image |
| --- | ---: | ---: |
| bar_tallest | 6/6 (100.0%) | 0/6 (0.0%) |
| bar_shortest | 6/6 (100.0%) | 0/6 (0.0%) |
| bar_value | 5/5 (100.0%) | 0/5 (0.0%) |
| line_max | 6/6 (100.0%) | 0/6 (0.0%) |
| pie_largest | 6/6 (100.0%) | 0/6 (0.0%) |
| table_cell | 4/4 (100.0%) | 0/4 (0.0%) |
| spatial_relation | 5/5 (100.0%) | 3/5 (60.0%) |
| count_objects | 5/6 (83.3%) | 0/6 (0.0%) |
| gauge_read | 4/6 (66.7%) | 0/6 (0.0%) |

Gemini by difficulty (with image): easy 15/16 (93.8%), medium 15/16 (93.8%), hard 17/18 (94.4%). Without the image: easy 0/16 (0.0%), medium 1/16 (6.2%), hard 2/18 (11.1%). The three no-image hits were all yes/no spatial questions, where chance is 50%.

The three with-image misses:

- `tv-42-0004` (`gauge_read`, medium): analog gauge, true value 13, model answered 20.
- `tv-42-0026` (`gauge_read`, hard): analog gauge, true value 7, model answered 17.
- `tv-42-0020` (`count_objects`, easy): two orange circles were present; the model answered 3.

Charts, tables, and spatial items were all correct when the image was shown. The 88-point gap between the with-image and no-image scores shows the questions are not answered from the text alone.

Mock accuracy by template (with image), from `scripts/demo.sh`:

| Template | Correct | Accuracy |
| --- | ---: | ---: |
| bar_tallest, bar_shortest, bar_value | 17/17 | 100% |
| pie_largest | 6/6 | 100% |
| gauge_read | 6/6 | 100% |
| count_objects | 6/6 | 100% |
| spatial_relation | 5/5 | 100% |
| line_max | 0/6 | 0% |
| table_cell | 0/4 | 0% |

The mock has no OCR, so line charts and tables are expected failures. Every pixel-checked template scored 100%, and the graph oracle agreed on all 50 tasks. By difficulty the mock scored 81.2% easy (13/16), 81.2% medium (13/16), and 77.8% hard (14/18). The gaps track how many line and table items landed in each bin, not a measured VLM difficulty curve.

Validation evidence in `outputs/evidence/`:

| File | Result |
| --- | --- |
| `oracle_score.json` | Graph oracle 50/50. Pixel oracle 40/40. |
| `repeatability.json` | Regenerating seed 42 reproduced all 50 PNG SHA-256 hashes. |
| `mutation.json` | A replaced answer and a whitened image were both caught. |
| `diversity.json` | 9 templates, 3 difficulties, 7 scene families, 0 identical images, 0 identical scene graphs. |
| `no_image_baseline.json` | Gemini `gemini-3.5-flash-lite`, question text only: 3/50 (6.0%). With image: 47/50 (94.0%). |
| `real_models.json` | Gemini run recorded. OpenAI marked `not_run`. No invented scores. |

## What a task contains

Each item is a PNG plus a sidecar JSON scene graph. `outputs/tasks.jsonl` is the index. Questions are filled from that graph by templates, not by a model. Nine templates cover bar charts (tallest, shortest, value of a named category), line charts (maximum of a named series), pie charts (largest slice), tables (cell lookup), gauges, counting colored shapes, and spatial relations (left of / above). Difficulty changes clutter, color separation, font size, label rotation, and how close the values are.

## Repository layout

```
truthvis/           scene graph, templates, rendering, oracles, grader, CLI
tests/              generators, oracle, grader, determinism, verify (no API keys)
scripts/demo.sh     fresh venv and the full mock pipeline
outputs/images/     50 sample PNGs and sidecar JSON
outputs/tasks.jsonl sample task index
outputs/eval/       report.md, dashboard.html
outputs/evidence/   repeatability, oracle, mutation, diversity, baselines
TECHNICAL.md        one-page architecture note for the submission form
SUBMISSION.md       paste-ready form fields
```

## Tests

```bash
source .venv/bin/activate
python -m pytest
```

20 tests, no network and no API keys. The last run in this environment: **20 passed**.

## License

MIT. Copyright 2026 Parth Tomar.
