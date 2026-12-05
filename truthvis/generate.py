"""Seed-deterministic task generation."""

from __future__ import annotations

import json
import random
from pathlib import Path

from truthvis.answers import package
from truthvis.render import render_png
from truthvis.scenes import build_scene
from truthvis.spec import DIFFICULTIES, FAMILY, PIXEL_CHECK, TEMPLATES

GENERATOR_VERSION = "0.1.0"


def schedule(seed: int, n: int) -> list[tuple[str, str]]:
    """Cover every template and difficulty before repeating any pair."""
    cells = [(template, difficulty) for template in TEMPLATES for difficulty in DIFFICULTIES]
    rng = random.Random(seed)
    rng.shuffle(cells)
    planned = list(cells)
    extras: list[tuple[str, str]] = []
    pool = list(cells)
    rng.shuffle(pool)
    while len(planned) + len(extras) < n:
        extras.append(pool[len(extras) % len(pool)])
    return (planned + extras)[:n]


def task_id(seed: int, index: int) -> str:
    return f"tv-{seed}-{index:04d}"


def _write_json(path: Path, payload: dict) -> None:
    path.write_text(json.dumps(payload, indent=2, sort_keys=True) + "\n", encoding="utf-8")


def generate(seed: int, n: int, out_dir: Path | str) -> list[dict]:
    if n < 1:
        raise ValueError("n must be at least 1")
    out = Path(out_dir)
    image_dir = out / "images"
    image_dir.mkdir(parents=True, exist_ok=True)
    for stale in image_dir.iterdir():
        if stale.is_file():
            stale.unlink()
    tasks: list[dict] = []
    for index, (template, difficulty) in enumerate(schedule(seed, n)):
        rng = random.Random(seed * 1_000_003 + index * 9_176 + 17)
        facts, question = build_scene(template, difficulty, rng)
        packed = package(template, facts)
        ident = task_id(seed, index)
        image_rel = f"images/{ident}.png"
        sidecar_rel = f"images/{ident}.json"
        record = {
            "id": ident,
            "seed": seed,
            "index": index,
            "family": FAMILY[template],
            "template": template,
            "difficulty": difficulty,
            "question": question,
            "answer": packed["answer"],
            "answer_type": packed["answer_type"],
            "aliases": packed["aliases"],
            "tolerance": packed["tolerance"],
            "pixel_check": PIXEL_CHECK[template],
            "image": image_rel,
            "sidecar": sidecar_rel,
            "facts": facts,
        }
        render_png(template, facts, out / image_rel)
        _write_json(out / sidecar_rel, record)
        tasks.append(record)
    lines = [json.dumps(task, sort_keys=True, separators=(",", ":")) for task in tasks]
    (out / "tasks.jsonl").write_text("\n".join(lines) + "\n", encoding="utf-8")
    _write_json(
        out / "manifest.json",
        {
            "generator_version": GENERATOR_VERSION,
            "n": n,
            "seed": seed,
            "templates": list(TEMPLATES),
            "difficulties": list(DIFFICULTIES),
        },
    )
    return tasks


def load_tasks(out_dir: Path | str) -> list[dict]:
    path = Path(out_dir) / "tasks.jsonl"
    tasks = []
    for line in path.read_text(encoding="utf-8").splitlines():
        if line.strip():
            tasks.append(json.loads(line))
    return tasks
