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
export GEMINI_MODEL=gemini-2.5-flash   # optional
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

Numbers below are from `scripts/demo.sh` / `truthvis evaluate --backend mock` on the committed 50-task set (seed 42). The mock backend measures pixels. It is not a multimodal model. Gemini and OpenAI were **not run** in this environment. Their cells are empty on purpose.

| Backend | Image | Correct | Accuracy |
| --- | --- | ---: | ---: |
| mock (`mock-pixel-1`) | with image | 40/50 | 80.0% |
| mock (`mock-pixel-1`) | no image | 9/50 | 18.0% |
| Gemini | with image | — | not run (no `GEMINI_API_KEY`) |
| OpenAI-compatible | with image | — | not run (no `OPENAI_API_KEY`) |

Mock accuracy by template (with image):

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
| `no_image_baseline.json` | Mock, question text only: 9/50 (18.0%). |
| `real_models.json` | Gemini and OpenAI marked `not_run`. No invented scores. |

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
