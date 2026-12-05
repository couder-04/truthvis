"""Run a backend over a generated task set and cache responses on disk."""

from __future__ import annotations

import hashlib
import os
import re
import time
import json
from pathlib import Path

from truthvis.backends import make_backend
from truthvis.generate import load_tasks
from truthvis.grader import grade
from truthvis.spec import DIFFICULTIES, TEMPLATES

_SECRET_RE = re.compile(r"AIza[0-9A-Za-z_-]{10,}")
_KEY_QUERY_RE = re.compile(r"(?i)(api[_-]?key|key|token|bearer)(=|: *|%3D)[^\s&'\"]+")


def _scrub(text: str) -> str:
    text = _SECRET_RE.sub("[REDACTED]", text)
    return _KEY_QUERY_RE.sub(r"\1=[REDACTED]", text)




def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    digest.update(path.read_bytes())
    return digest.hexdigest()


def _cache_path(cache_dir: Path, backend: str, model: str, with_image: bool, question: str, image_sha: str) -> Path:
    raw = json.dumps([backend, model, with_image, question, image_sha], separators=(",", ":"))
    digest = hashlib.sha256(raw.encode("utf-8")).hexdigest()
    return cache_dir / backend / f"{digest}.json"


def _bucket(items: list[dict], key: str, labels: tuple[str, ...]) -> dict[str, dict]:
    buckets = {label: {"correct": 0, "n": 0} for label in labels}
    for item in items:
        label = item[key]
        if label not in buckets:
            buckets[label] = {"correct": 0, "n": 0}
        buckets[label]["n"] += 1
        buckets[label]["correct"] += int(item["correct"])
    for stats in buckets.values():
        stats["accuracy"] = (stats["correct"] / stats["n"]) if stats["n"] else None
    return buckets


def _matrix(items: list[dict]) -> dict[str, dict[str, dict]]:
    table: dict[str, dict[str, dict]] = {}
    for template in TEMPLATES:
        table[template] = {}
        for difficulty in DIFFICULTIES:
            table[template][difficulty] = {"correct": 0, "n": 0, "accuracy": None}
    for item in items:
        cell = table.setdefault(item["template"], {}).setdefault(
            item["difficulty"], {"correct": 0, "n": 0, "accuracy": None}
        )
        cell["n"] += 1
        cell["correct"] += int(item["correct"])
    for by_diff in table.values():
        for cell in by_diff.values():
            cell["accuracy"] = (cell["correct"] / cell["n"]) if cell["n"] else None
    return table


def run_backend(backend, tasks: list[dict], out_dir: Path, with_image: bool, cache_dir: Path) -> dict:
    items = []
    mode = "with_image" if with_image else "no_image"
    print(f"Evaluating {backend.name} ({backend.model}) {mode} on {len(tasks)} tasks", flush=True)
    for index, task in enumerate(tasks, start=1):
        print(f"  {mode} {index}/{len(tasks)} {task['id']}", flush=True)
        image_path = out_dir / task["image"]
        image_sha = _sha256(image_path) if with_image else "none"
        cache = _cache_path(cache_dir, backend.name, backend.model, with_image, task["question"], image_sha)
        cached = None
        if cache.exists():
            cached = json.loads(cache.read_text(encoding="utf-8"))
        if cached and not cached.get("error"):
            prediction = cached["prediction"]
            error = None
        else:
            error = None
            try:
                prediction = backend.answer(
                    task["question"],
                    image_path if with_image else None,
                    task if with_image else None,
                )
            except Exception as exc:  # noqa: BLE001 - record and continue the sweep
                prediction = ""
                error = _scrub(f"{type(exc).__name__}: {exc}")
            cache.parent.mkdir(parents=True, exist_ok=True)
            cache.write_text(
                json.dumps(
                    {
                        "error": error,
                        "id": task["id"],
                        "prediction": prediction,
                        "question": task["question"],
                    },
                    indent=2,
                    sort_keys=True,
                )
                + "\n",
                encoding="utf-8",
            )
            if getattr(backend, "name", "") != "mock":
                time.sleep(float(os.environ.get("TRUTHVIS_CALL_DELAY", "4")))
        correct = grade(prediction, task) if not error else False
        items.append(
            {
                "answer": task["answer"],
                "correct": correct,
                "difficulty": task["difficulty"],
                "error": error,
                "family": task["family"],
                "id": task["id"],
                "image": task["image"],
                "prediction": prediction,
                "question": task["question"],
                "template": task["template"],
            }
        )
    correct_n = sum(1 for item in items if item["correct"])
    return {
        "accuracy": (correct_n / len(items)) if items else 0.0,
        "backend": backend.name,
        "by_difficulty": _bucket(items, "difficulty", DIFFICULTIES),
        "by_template": _bucket(items, "template", TEMPLATES),
        "correct": correct_n,
        "items": items,
        "matrix": _matrix(items),
        "model": backend.model,
        "n": len(items),
        "with_image": with_image,
    }


def _write(path: Path, payload: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, indent=2, sort_keys=True) + "\n", encoding="utf-8")


def evaluate(out_dir: Path | str, backend_name: str, model: str | None = None, limit: int | None = None) -> dict:
    out = Path(out_dir)
    tasks = load_tasks(out)
    if limit is not None:
        tasks = tasks[:limit]
    backend = make_backend(backend_name, model)
    cache_dir = out / "eval" / "cache"
    with_image = run_backend(backend, tasks, out, True, cache_dir)
    no_image = run_backend(backend, tasks, out, False, cache_dir)
    _write(out / "eval" / "results_with_image.json", with_image)
    _write(out / "eval" / "results_no_image.json", no_image)
    note = (
        "No-image baseline from the same backend. The model sees only the question text. "
        "This file records a real run of that baseline. It is not a stand-in for a different model."
    )
    if backend.name == "mock":
        note += " The mock backend is a pixel measurer, not a multimodal AI model."
    _write(
        out / "evidence" / "no_image_baseline.json",
        {
            "accuracy": no_image["accuracy"],
            "backend": no_image["backend"],
            "by_difficulty": no_image["by_difficulty"],
            "by_template": no_image["by_template"],
            "correct": no_image["correct"],
            "model": no_image["model"],
            "n": no_image["n"],
            "note": note,
            "with_image": False,
            "with_image_accuracy": with_image["accuracy"],
        },
    )
    _write_real_model_placeholders(
        out / "evidence" / "real_models.json",
        ran_backend=backend.name,
        with_image=with_image,
        no_image=no_image,
    )
    return {"no_image": no_image, "with_image": with_image}


def _write_real_model_placeholders(path: Path, ran_backend: str, with_image: dict, no_image: dict) -> None:
    """Keep real-model entries either measured or explicitly not run. Never invent a score."""
    existing = {}
    if path.exists():
        existing = json.loads(path.read_text(encoding="utf-8"))

    def placeholder(name: str, hint: str) -> dict:
        prior = existing.get(name)
        if isinstance(prior, dict) and prior.get("status") == "ran":
            return prior
        return {"accuracy": None, "reason": hint, "status": "not_run"}

    payload = {
        "gemini": placeholder(
            "gemini",
            "Not run in this environment. Set GEMINI_API_KEY and run truthvis evaluate --backend gemini.",
        ),
        "openai": placeholder(
            "openai",
            "Not run in this environment. Set OPENAI_API_KEY and OPENAI_BASE_URL, then run truthvis evaluate --backend openai.",
        ),
    }
    if ran_backend in payload:
        payload[ran_backend] = _real_model_record(with_image, no_image)
    _write(path, payload)


def _real_model_record(with_image: dict, no_image: dict) -> dict:
    failures = [
        {
            "answer": item["answer"],
            "difficulty": item["difficulty"],
            "id": item["id"],
            "prediction": item["prediction"],
            "question": item["question"],
            "template": item["template"],
        }
        for item in with_image["items"]
        if not item["correct"]
    ]
    return {
        "accuracy": with_image["accuracy"],
        "by_difficulty": with_image["by_difficulty"],
        "by_template": with_image["by_template"],
        "correct": with_image["correct"],
        "failures": failures,
        "model": with_image["model"],
        "n": with_image["n"],
        "no_image": {
            "accuracy": no_image["accuracy"],
            "by_difficulty": no_image["by_difficulty"],
            "by_template": no_image["by_template"],
            "correct": no_image["correct"],
            "n": no_image["n"],
        },
        "no_image_accuracy": no_image["accuracy"],
        "status": "ran",
    }
