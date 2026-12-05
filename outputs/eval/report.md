# TruthVis evaluation report

Backend `gemini` (`gemini-3.5-flash-lite`) on 50 tasks.

## Accuracy

| Setting | Correct | Accuracy |
| --- | ---: | ---: |
| With image | 47/50 | 94.0% |
| No image (question text only) | 3/50 | 6.0% |

The no-image row is a control. A system that ignores the picture should land near that row.

## Per template and difficulty

| Template | easy | medium | hard |
| --- | --- | --- | --- |
| bar_tallest | 2/2 (100.0%) | 2/2 (100.0%) | 2/2 (100.0%) |
| bar_shortest | 2/2 (100.0%) | 2/2 (100.0%) | 2/2 (100.0%) |
| bar_value | 1/1 (100.0%) | 2/2 (100.0%) | 2/2 (100.0%) |
| line_max | 2/2 (100.0%) | 2/2 (100.0%) | 2/2 (100.0%) |
| pie_largest | 2/2 (100.0%) | 2/2 (100.0%) | 2/2 (100.0%) |
| table_cell | 1/1 (100.0%) | 1/1 (100.0%) | 2/2 (100.0%) |
| gauge_read | 2/2 (100.0%) | 1/2 (50.0%) | 1/2 (50.0%) |
| count_objects | 1/2 (50.0%) | 2/2 (100.0%) | 2/2 (100.0%) |
| spatial_relation | 2/2 (100.0%) | 1/1 (100.0%) | 2/2 (100.0%) |


### By template

| Template | Correct | Accuracy |
| --- | ---: | ---: |
| bar_tallest | 6/6 | 100.0% |
| bar_shortest | 6/6 | 100.0% |
| bar_value | 5/5 | 100.0% |
| line_max | 6/6 | 100.0% |
| pie_largest | 6/6 | 100.0% |
| table_cell | 4/4 | 100.0% |
| gauge_read | 4/6 | 66.7% |
| count_objects | 5/6 | 83.3% |
| spatial_relation | 5/5 | 100.0% |

### By difficulty

| Difficulty | Correct | Accuracy |
| --- | ---: | ---: |
| easy | 15/16 | 93.8% |
| medium | 15/16 | 93.8% |
| hard | 17/18 | 94.4% |

## Validation

- Graph oracle agreement: 50/50 (100.0%).
- Pixel oracle agreement: 40/40 (100.0%).
- Repeatability: regenerate seed 42 matched 50 SHA-256 image hashes: True.
- Mutation: tampered answer caught=True, tampered image caught=True.
- Diversity: 9 templates, 3 difficulties, 0 near-duplicate pairs (identical PNG or identical scene graph), minimum 32×32 thumbnail MAE 0.179.

## Real multimodal models

- `gemini` (gemini-3.5-flash-lite): 94.0% with image on 50 tasks; no image 6.0%.
- `openai`: Not run in this environment. Set OPENAI_API_KEY and OPENAI_BASE_URL, then run truthvis evaluate --backend openai.

The table at the top is the backend named in this report. Mock scores, when present, come from the offline pixel backend and are not Gemini or OpenAI scores.

## Sample failures

| Id | Template | Difficulty | Expected | Predicted |
| --- | --- | --- | --- | --- |
| tv-42-0004 | gauge_read | medium | 13 | 20 |
| tv-42-0020 | count_objects | easy | 2 | 3 |
| tv-42-0026 | gauge_read | hard | 7 | 17 |
