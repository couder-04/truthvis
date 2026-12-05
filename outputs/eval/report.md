# TruthVis evaluation report

Backend `mock` (`mock-pixel-1`) on 50 tasks.

## Accuracy

| Setting | Correct | Accuracy |
| --- | ---: | ---: |
| With image | 40/50 | 80.0% |
| No image (question text only) | 9/50 | 18.0% |

The no-image row is a control. A system that ignores the picture should land near that row.

## Per template and difficulty

| Template | easy | medium | hard |
| --- | --- | --- | --- |
| bar_tallest | 2/2 (100.0%) | 2/2 (100.0%) | 2/2 (100.0%) |
| bar_shortest | 2/2 (100.0%) | 2/2 (100.0%) | 2/2 (100.0%) |
| bar_value | 1/1 (100.0%) | 2/2 (100.0%) | 2/2 (100.0%) |
| line_max | 0/2 (0.0%) | 0/2 (0.0%) | 0/2 (0.0%) |
| pie_largest | 2/2 (100.0%) | 2/2 (100.0%) | 2/2 (100.0%) |
| table_cell | 0/1 (0.0%) | 0/1 (0.0%) | 0/2 (0.0%) |
| gauge_read | 2/2 (100.0%) | 2/2 (100.0%) | 2/2 (100.0%) |
| count_objects | 2/2 (100.0%) | 2/2 (100.0%) | 2/2 (100.0%) |
| spatial_relation | 2/2 (100.0%) | 1/1 (100.0%) | 2/2 (100.0%) |


### By template

| Template | Correct | Accuracy |
| --- | ---: | ---: |
| bar_tallest | 6/6 | 100.0% |
| bar_shortest | 6/6 | 100.0% |
| bar_value | 5/5 | 100.0% |
| line_max | 0/6 | 0.0% |
| pie_largest | 6/6 | 100.0% |
| table_cell | 0/4 | 0.0% |
| gauge_read | 6/6 | 100.0% |
| count_objects | 6/6 | 100.0% |
| spatial_relation | 5/5 | 100.0% |

### By difficulty

| Difficulty | Correct | Accuracy |
| --- | ---: | ---: |
| easy | 13/16 | 81.2% |
| medium | 13/16 | 81.2% |
| hard | 14/18 | 77.8% |

## Validation

- Graph oracle agreement: 50/50 (100.0%).
- Pixel oracle agreement: 40/40 (100.0%).
- Repeatability: regenerate seed 42 matched 50 SHA-256 image hashes: True.
- Mutation: tampered answer caught=True, tampered image caught=True.
- Diversity: 9 templates, 3 difficulties, 0 near-duplicate pairs (identical PNG or identical scene graph), minimum 32×32 thumbnail MAE 0.179.

## Real multimodal models

- `gemini`: Not run in this environment. Set GEMINI_API_KEY and run truthvis evaluate --backend gemini.
- `openai`: Not run in this environment. Set OPENAI_API_KEY and OPENAI_BASE_URL, then run truthvis evaluate --backend openai.

Mock scores are measurements of the offline pixel backend. They are not Gemini or OpenAI scores.

## Sample failures

| Id | Template | Difficulty | Expected | Predicted |
| --- | --- | --- | --- | --- |
| tv-42-0000 | table_cell | medium | 30 | unknown |
| tv-42-0002 | line_max | easy | 70 | unknown |
| tv-42-0007 | line_max | medium | 70 | unknown |
| tv-42-0008 | table_cell | easy | 18 | unknown |
| tv-42-0010 | line_max | hard | 55 | unknown |
| tv-42-0017 | table_cell | hard | 82 | unknown |
| tv-42-0027 | line_max | easy | 57 | unknown |
| tv-42-0030 | line_max | medium | 59 | unknown |
| tv-42-0040 | table_cell | hard | 30 | unknown |
| tv-42-0047 | line_max | hard | 53 | unknown |
