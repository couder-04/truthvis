"""Write the markdown report and a static HTML dashboard."""

from __future__ import annotations

import html
import json
from pathlib import Path

from truthvis.spec import DIFFICULTIES, TEMPLATES


def _load(path: Path) -> dict | None:
    if not path.exists():
        return None
    return json.loads(path.read_text(encoding="utf-8"))


def _pct(value: float | None) -> str:
    if value is None:
        return "—"
    return f"{100.0 * value:.1f}%"


def _matrix_md(matrix: dict) -> str:
    header = "| Template | " + " | ".join(DIFFICULTIES) + " |\n"
    sep = "| --- | " + " | ".join("---" for _ in DIFFICULTIES) + " |\n"
    lines = [header, sep]
    for template in TEMPLATES:
        cells = []
        for difficulty in DIFFICULTIES:
            cell = matrix.get(template, {}).get(difficulty, {})
            if not cell or not cell.get("n"):
                cells.append("—")
            else:
                cells.append(f"{cell['correct']}/{cell['n']} ({_pct(cell['accuracy'])})")
        lines.append("| " + template + " | " + " | ".join(cells) + " |\n")
    return "".join(lines)


def _failures(items: list[dict], limit: int = 12) -> list[dict]:
    return [item for item in items if not item["correct"]][:limit]


def write_report(out_dir: Path | str) -> Path:
    out = Path(out_dir)
    with_image = _load(out / "eval" / "results_with_image.json")
    no_image = _load(out / "eval" / "results_no_image.json")
    oracle = _load(out / "evidence" / "oracle_score.json")
    repeatability = _load(out / "evidence" / "repeatability.json")
    mutation = _load(out / "evidence" / "mutation.json")
    diversity = _load(out / "evidence" / "diversity.json")
    real_models = _load(out / "evidence" / "real_models.json")
    if with_image is None or no_image is None:
        raise FileNotFoundError("Run truthvis evaluate before truthvis report")

    md_path = out / "eval" / "report.md"
    html_path = out / "eval" / "dashboard.html"
    md_path.write_text(
        _markdown(with_image, no_image, oracle, repeatability, mutation, diversity, real_models),
        encoding="utf-8",
    )
    html_path.write_text(
        _dashboard(with_image, no_image, oracle, diversity),
        encoding="utf-8",
    )
    return md_path


def _markdown(with_image, no_image, oracle, repeatability, mutation, diversity, real_models) -> str:
    lines = [
        "# TruthVis evaluation report",
        "",
        f"Backend `{with_image['backend']}` (`{with_image['model']}`) on {with_image['n']} tasks.",
        "",
        "## Accuracy",
        "",
        "| Setting | Correct | Accuracy |",
        "| --- | ---: | ---: |",
        f"| With image | {with_image['correct']}/{with_image['n']} | {_pct(with_image['accuracy'])} |",
        f"| No image (question text only) | {no_image['correct']}/{no_image['n']} | {_pct(no_image['accuracy'])} |",
        "",
        "The no-image row is a control. A system that ignores the picture should land near that row.",
        "",
        "## Per template and difficulty",
        "",
        _matrix_md(with_image["matrix"]),
        "",
        "### By template",
        "",
        "| Template | Correct | Accuracy |",
        "| --- | ---: | ---: |",
    ]
    for template in TEMPLATES:
        stats = with_image["by_template"].get(template, {})
        if not stats or not stats.get("n"):
            continue
        lines.append(f"| {template} | {stats['correct']}/{stats['n']} | {_pct(stats['accuracy'])} |")
    lines.extend(
        [
            "",
            "### By difficulty",
            "",
            "| Difficulty | Correct | Accuracy |",
            "| --- | ---: | ---: |",
        ]
    )
    for difficulty in DIFFICULTIES:
        stats = with_image["by_difficulty"].get(difficulty, {})
        if not stats or not stats.get("n"):
            continue
        lines.append(f"| {difficulty} | {stats['correct']}/{stats['n']} | {_pct(stats['accuracy'])} |")
    lines.extend(["", "## Validation", ""])
    if oracle:
        lines.append(
            f"- Graph oracle agreement: {oracle['graph_oracle_agree']}/{oracle['n']} "
            f"({_pct(oracle['graph_oracle_agreement'])})."
        )
        lines.append(
            f"- Pixel oracle agreement: {oracle['pixel_oracle_agree']}/{oracle['pixel_oracle_checked']} "
            f"({_pct(oracle['pixel_oracle_agreement'])})."
        )
    if repeatability:
        lines.append(
            f"- Repeatability: regenerate seed {repeatability['seed']} "
            f"matched {repeatability['n_files']} SHA-256 image hashes: {repeatability['match']}."
        )
    if mutation:
        lines.append(
            f"- Mutation: tampered answer caught={mutation['answer_tamper_caught']}, "
            f"tampered image caught={mutation['image_tamper_caught']}."
        )
    if diversity:
        lines.append(
            f"- Diversity: {diversity['templates_covered']} templates, "
            f"{diversity['difficulties_covered']} difficulties, "
            f"{diversity['near_duplicate_pairs']} near-duplicate pairs "
            f"(identical PNG or identical scene graph), "
            f"minimum 32×32 thumbnail MAE {diversity['min_thumbnail_mae']}."
        )
    lines.extend(["", "## Real multimodal models", ""])
    if real_models:
        for name in ("gemini", "openai"):
            row = real_models.get(name, {})
            if row.get("status") == "not_run" or row.get("accuracy") is None:
                lines.append(f"- `{name}`: {row.get('reason', 'not run')}")
            else:
                no_acc = row.get("no_image_accuracy")
                extra = f"; no image {_pct(no_acc)}" if no_acc is not None else ""
                lines.append(
                    f"- `{name}` ({row.get('model', '')}): {_pct(row.get('accuracy'))} "
                    f"with image on {row.get('n')} tasks{extra}."
                )
    else:
        lines.append("- No real-model run is recorded. Scores above are from the backend named in this report.")
    lines.extend(
        [
            "",
            "The table at the top is the backend named in this report. Mock scores, when present, come from the offline pixel backend and are not Gemini or OpenAI scores.",
            "",
            "## Sample failures",
            "",
        ]
    )
    failures = _failures(with_image["items"])
    if not failures:
        lines.append("No failures in this run.")
    else:
        lines.append("| Id | Template | Difficulty | Expected | Predicted |")
        lines.append("| --- | --- | --- | --- | --- |")
        for item in failures:
            lines.append(
                f"| {item['id']} | {item['template']} | {item['difficulty']} | "
                f"{item['answer']} | {item['prediction'] or '∅'} |"
            )
    lines.append("")
    return "\n".join(lines)


def _dashboard(with_image, no_image, oracle, diversity) -> str:
    def cell(template: str, difficulty: str) -> str:
        stats = with_image["matrix"].get(template, {}).get(difficulty, {})
        if not stats or not stats.get("n"):
            return "<td>—</td>"
        acc = stats["accuracy"] or 0
        tone = "good" if acc >= 0.8 else "mid" if acc >= 0.4 else "bad"
        return f"<td class='{tone}'>{stats['correct']}/{stats['n']}<br><span>{_pct(acc)}</span></td>"

    body_rows = []
    for template in TEMPLATES:
        tds = "".join(cell(template, difficulty) for difficulty in DIFFICULTIES)
        body_rows.append(f"<tr><th>{html.escape(template)}</th>{tds}</tr>")
    cards = []
    for item in _failures(with_image["items"], limit=12):
        cards.append(
            "<figure>"
            f"<img src='../{html.escape(item['image'])}' alt='{html.escape(item['id'])}'>"
            f"<figcaption><strong>{html.escape(item['id'])}</strong> "
            f"{html.escape(item['template'])} / {html.escape(item['difficulty'])}<br>"
            f"Q: {html.escape(item['question'])}<br>"
            f"Expected <code>{html.escape(str(item['answer']))}</code> "
            f"got <code>{html.escape(str(item['prediction']))}</code></figcaption>"
            "</figure>"
        )
    gallery = "".join(cards) or "<p>No failures in this run.</p>"
    oracle_line = "Oracle report not found."
    if oracle:
        oracle_line = (
            f"Graph oracle {oracle['graph_oracle_agree']}/{oracle['n']}. "
            f"Pixel oracle {oracle['pixel_oracle_agree']}/{oracle['pixel_oracle_checked']}."
        )
    diversity_line = ""
    if diversity:
        diversity_line = (
            f"Templates {diversity['templates_covered']}, difficulties {diversity['difficulties_covered']}, "
            f"near-duplicates {diversity['near_duplicate_pairs']}."
        )
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<title>TruthVis dashboard</title>
<style>
  body {{ font-family: Georgia, "DejaVu Serif", serif; margin: 32px auto; max-width: 1100px; color: #1c1915; background: #f7f4ee; }}
  h1 {{ font-weight: 600; letter-spacing: -0.03em; }}
  .lede {{ font-size: 1.05rem; max-width: 46rem; }}
  .stats {{ display: flex; gap: 16px; flex-wrap: wrap; }}
  .stat {{ background: white; border: 1px solid #e2d9cc; padding: 14px 18px; min-width: 180px; }}
  .stat b {{ display: block; font-size: 1.6rem; }}
  table {{ border-collapse: collapse; background: white; width: 100%; }}
  th, td {{ border: 1px solid #e2d9cc; padding: 8px 10px; text-align: center; vertical-align: middle; }}
  th {{ background: #efe8dc; }}
  td.good {{ background: #e5f2e5; }}
  td.mid {{ background: #f8efd4; }}
  td.bad {{ background: #f8e2dc; }}
  td span {{ color: #555; font-size: 0.85rem; }}
  .gallery {{ display: grid; grid-template-columns: repeat(auto-fill, minmax(240px, 1fr)); gap: 14px; }}
  figure {{ margin: 0; background: white; border: 1px solid #e2d9cc; }}
  img {{ width: 100%; height: auto; display: block; background: white; }}
  figcaption {{ padding: 8px 10px; font-family: "DejaVu Sans", sans-serif; font-size: 0.82rem; line-height: 1.35; }}
  code {{ font-family: "DejaVu Sans Mono", monospace; }}
  .note {{ font-family: "DejaVu Sans", sans-serif; font-size: 0.9rem; color: #444; }}
</style>
</head>
<body>
<h1>TruthVis</h1>
<p class="lede">Accuracy of <code>{html.escape(with_image['backend'])}</code> ({html.escape(with_image['model'])}) on synthetic visual questions with checked answers.</p>
<div class="stats">
  <div class="stat"><b>{_pct(with_image['accuracy'])}</b>with image ({with_image['correct']}/{with_image['n']})</div>
  <div class="stat"><b>{_pct(no_image['accuracy'])}</b>no-image baseline ({no_image['correct']}/{no_image['n']})</div>
</div>
<p class="note">{html.escape(oracle_line)} {html.escape(diversity_line)}</p>
<h2>Template × difficulty</h2>
<table>
<thead><tr><th>Template</th>{''.join(f'<th>{html.escape(name)}</th>' for name in DIFFICULTIES)}</tr></thead>
<tbody>
{''.join(body_rows)}
</tbody>
</table>
<h2>Failure gallery</h2>
<div class="gallery">
{gallery}
</div>
</body>
</html>
"""
