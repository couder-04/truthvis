"""Check oracles, repeatability, mutation, and diversity."""

from __future__ import annotations

import hashlib
import json
import tempfile
from pathlib import Path

import numpy as np
from PIL import Image

from truthvis.generate import generate, load_tasks
from truthvis.grader import grade
from truthvis.oracle import recompute
from truthvis.pixels import pixel_answer
from truthvis.spec import PIXEL_CHECK


def _write(path: Path, payload: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, indent=2, sort_keys=True) + "\n", encoding="utf-8")


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    digest.update(path.read_bytes())
    return digest.hexdigest()


def _pixel_agrees(template: str, gold: str, pixel: str | None, task: dict) -> bool:
    if pixel is None:
        return False
    if task["answer_type"] == "number":
        probe = dict(task)
        probe["answer"] = gold
        return grade(pixel, probe)
    return str(pixel) == str(gold)


def oracle_report(tasks: list[dict], out_dir: Path) -> dict:
    mismatches = []
    graph_ok = 0
    pixel_ok = 0
    pixel_n = 0
    for task in tasks:
        gold = recompute(task["template"], task["facts"])
        if gold != str(task["answer"]):
            mismatches.append(
                {
                    "id": task["id"],
                    "kind": "graph",
                    "template": task["template"],
                    "stored": task["answer"],
                    "oracle": gold,
                }
            )
        else:
            graph_ok += 1
        if task.get("pixel_check"):
            pixel_n += 1
            pixel = pixel_answer(task["template"], task["facts"], out_dir / task["image"])
            if _pixel_agrees(task["template"], gold, pixel, task):
                pixel_ok += 1
            else:
                mismatches.append(
                    {
                        "id": task["id"],
                        "kind": "pixel",
                        "template": task["template"],
                        "stored": gold,
                        "pixel": pixel,
                    }
                )
    return {
        "graph_oracle_agree": graph_ok,
        "graph_oracle_agreement": graph_ok / len(tasks) if tasks else 0.0,
        "mismatches": mismatches,
        "n": len(tasks),
        "ok": not mismatches,
        "pixel_oracle_agree": pixel_ok,
        "pixel_oracle_agreement": (pixel_ok / pixel_n) if pixel_n else 1.0,
        "pixel_oracle_checked": pixel_n,
    }


def repeatability_report(seed: int, n: int, out_dir: Path) -> dict:
    original = []
    for task in load_tasks(out_dir):
        original.append(
            {
                "answer": task["answer"],
                "id": task["id"],
                "image": task["image"],
                "question": task["question"],
                "sha256": _sha256(out_dir / task["image"]),
                "template": task["template"],
            }
        )
    with tempfile.TemporaryDirectory(prefix="truthvis-") as tmp:
        tmp_path = Path(tmp)
        generate(seed, n, tmp_path)
        regenerated = []
        for task in load_tasks(tmp_path):
            regenerated.append(
                {
                    "answer": task["answer"],
                    "id": task["id"],
                    "image": task["image"],
                    "question": task["question"],
                    "sha256": _sha256(tmp_path / task["image"]),
                    "template": task["template"],
                }
            )
    match = original == regenerated
    return {
        "algorithm": "sha256",
        "files": original,
        "match": match,
        "n": n,
        "n_files": len(original),
        "seed": seed,
    }


def mutation_report(tasks: list[dict], out_dir: Path) -> dict:
    target = tasks[0]
    tampered = dict(target)
    tampered["answer"] = "__tampered__"
    graph = recompute(tampered["template"], tampered["facts"])
    answer_caught = graph != tampered["answer"]

    pixel_task = next(task for task in tasks if task.get("pixel_check"))
    image_path = out_dir / pixel_task["image"]
    with tempfile.TemporaryDirectory(prefix="truthvis-mut-") as tmp:
        white_path = Path(tmp) / "white.png"
        with Image.open(image_path) as image:
            blank = Image.new("RGB", image.size, "white")
            blank.save(white_path)
        gold = recompute(pixel_task["template"], pixel_task["facts"])
        pixel = pixel_answer(pixel_task["template"], pixel_task["facts"], white_path)
        image_caught = not _pixel_agrees(pixel_task["template"], gold, pixel, pixel_task)
    return {
        "answer_tamper_caught": answer_caught,
        "answer_task": target["id"],
        "image_tamper": "replaced the image with a white canvas",
        "image_tamper_caught": image_caught,
        "image_task": pixel_task["id"],
        "ok": bool(answer_caught and image_caught),
        "pixel_on_tampered_image": pixel,
    }


def _thumb(path: Path) -> np.ndarray:
    image = Image.open(path).convert("RGB").resize((32, 32), Image.Resampling.BOX)
    return np.asarray(image, dtype=np.int16)


def diversity_report(tasks: list[dict], out_dir: Path) -> dict:
    by_template: dict[str, int] = {}
    by_difficulty: dict[str, int] = {}
    by_family: dict[str, int] = {}
    digests = []
    for task in tasks:
        by_template[task["template"]] = by_template.get(task["template"], 0) + 1
        by_difficulty[task["difficulty"]] = by_difficulty.get(task["difficulty"], 0) + 1
        by_family[task["family"]] = by_family.get(task["family"], 0) + 1
        digests.append(hashlib.sha256((out_dir / task["image"]).read_bytes()).hexdigest())
    thumbs = [_thumb(out_dir / task["image"]) for task in tasks]
    fact_keys = [json.dumps(task["facts"], sort_keys=True) for task in tasks]
    min_mae = 255.0
    exact = 0
    identical_facts = 0
    for i in range(len(thumbs)):
        for j in range(i + 1, len(thumbs)):
            if digests[i] == digests[j]:
                exact += 1
            if fact_keys[i] == fact_keys[j]:
                identical_facts += 1
            mae = float(np.abs(thumbs[i] - thumbs[j]).mean())
            min_mae = min(min_mae, mae)
    if len(thumbs) < 2:
        min_mae = 255.0
    return {
        "by_difficulty": by_difficulty,
        "by_family": by_family,
        "by_template": by_template,
        "definition": "A near-duplicate is an identical PNG or an identical scene graph. Thumbnail MAE is reported separately because thin gauges and dense tables can look alike at 32x32 while encoding different answers.",
        "difficulties_covered": len(by_difficulty),
        "exact_duplicate_pairs": exact,
        "identical_scene_graphs": identical_facts,
        "min_thumbnail_mae": round(min_mae, 3),
        "n": len(tasks),
        "near_duplicate_pairs": exact + identical_facts,
        "templates_covered": len(by_template),
    }


def verify(out_dir: Path | str) -> dict:
    out = Path(out_dir)
    tasks = load_tasks(out)
    manifest = json.loads((out / "manifest.json").read_text(encoding="utf-8"))
    oracle = oracle_report(tasks, out)
    repeatability = repeatability_report(int(manifest["seed"]), int(manifest["n"]), out)
    mutation = mutation_report(tasks, out)
    diversity = diversity_report(tasks, out)
    evidence = out / "evidence"
    _write(evidence / "oracle_score.json", oracle)
    _write(evidence / "repeatability.json", repeatability)
    _write(evidence / "mutation.json", mutation)
    _write(evidence / "diversity.json", diversity)
    ok = bool(oracle["ok"] and repeatability["match"] and mutation["ok"])
    summary = {
        "diversity_templates": diversity["templates_covered"],
        "mutation_ok": mutation["ok"],
        "ok": ok,
        "oracle_ok": oracle["ok"],
        "pixel_checked": oracle["pixel_oracle_checked"],
        "repeatability_match": repeatability["match"],
    }
    _write(evidence / "summary.json", summary)
    return summary


def pixel_templates() -> list[str]:
    return [name for name, enabled in PIXEL_CHECK.items() if enabled]
