import json
from pathlib import Path

import pytest

from truthvis.answers import canonical
from truthvis.backends import BackendError, MockBackend, make_backend
from truthvis.cli import main
from truthvis.evaluate import evaluate
from truthvis.generate import generate, load_tasks
from truthvis.oracle import recompute
from truthvis.pixels import pixel_answer
from truthvis.spec import DIFFICULTIES, TEMPLATES
from truthvis.verify import verify


def _l1(a, b) -> int:
    return abs(a[0] - b[0]) + abs(a[1] - b[1]) + abs(a[2] - b[2])


def test_answers_match_independent_oracle():
    # Every template/difficulty cell, without rendering.
    from truthvis.scenes import build_scene
    import random

    for index, template in enumerate(TEMPLATES):
        for difficulty in DIFFICULTIES:
            rng = random.Random(1000 + index * 17 + len(difficulty))
            facts, _question = build_scene(template, difficulty, rng)
            assert canonical(template, facts) == recompute(template, facts)


def test_generation_is_deterministic(tmp_path: Path):
    first = tmp_path / "a"
    second = tmp_path / "b"
    generate(5, 6, first)
    generate(5, 6, second)
    tasks_a = (first / "tasks.jsonl").read_bytes()
    tasks_b = (second / "tasks.jsonl").read_bytes()
    assert tasks_a == tasks_b
    for task in load_tasks(first):
        assert (first / task["image"]).read_bytes() == (second / task["image"]).read_bytes()


def test_full_cell_oracles_and_questions(tmp_path: Path):
    out = tmp_path / "out"
    generate(11, 27, out)
    tasks = load_tasks(out)
    seen = {(task["template"], task["difficulty"]) for task in tasks}
    assert seen == {(template, difficulty) for template in TEMPLATES for difficulty in DIFFICULTIES}
    for task in tasks:
        assert recompute(task["template"], task["facts"]) == task["answer"]
        sidecar = json.loads((out / task["sidecar"]).read_text(encoding="utf-8"))
        assert sidecar["answer"] == task["answer"]
        assert sidecar["question"] == task["question"]
        if task["answer_type"] == "number":
            assert task["answer"] not in task["question"]
        if task["pixel_check"]:
            predicted = pixel_answer(task["template"], task["facts"], out / task["image"])
            assert predicted is not None
            if task["answer_type"] == "number":
                atol = 2.0 if task["template"] == "gauge_read" else 0.51
                assert abs(float(predicted) - float(task["answer"])) <= atol
            else:
                assert predicted == task["answer"]
        colors = task["facts"].get("colors") or []
        for i, left in enumerate(colors):
            for right in colors[i + 1 :]:
                assert _l1(left, right) >= 90


def test_pixel_oracle_ignores_stored_values(tmp_path: Path):
    out = tmp_path / "out"
    generate(3, 27, out)
    task = next(item for item in load_tasks(out) if item["template"] == "bar_tallest")
    original = pixel_answer(task["template"], task["facts"], out / task["image"])
    tampered = json.loads(json.dumps(task["facts"]))
    tampered["values"] = list(reversed(tampered["values"]))
    assert pixel_answer(task["template"], tampered, out / task["image"]) == original
    assert original == task["answer"]


def test_mock_ignores_answer_key_and_needs_the_image(tmp_path: Path):
    out = tmp_path / "out"
    generate(9, 18, out)
    tasks = load_tasks(out)
    backend = MockBackend()
    blinded = dict(tasks[0])
    blinded["answer"] = "ZZZ"
    blinded["aliases"] = ["ZZZ"]
    if blinded["pixel_check"]:
        predicted = backend.answer(blinded["question"], out / blinded["image"], blinded)
        assert predicted != "ZZZ"
        assert predicted == tasks[0]["answer"] or blinded["answer_type"] == "number"
    result = evaluate(out, "mock")
    assert result["with_image"]["accuracy"] > result["no_image"]["accuracy"]
    assert result["with_image"]["accuracy"] > 0.5
    assert result["no_image"]["n"] == len(tasks)


def test_verify_repeatability_mutation_and_oracles(tmp_path: Path):
    out = tmp_path / "out"
    generate(4, 12, out)
    summary = verify(out)
    assert summary["ok"]
    assert summary["oracle_ok"]
    assert summary["repeatability_match"]
    assert summary["mutation_ok"]
    evidence = json.loads((out / "evidence" / "oracle_score.json").read_text(encoding="utf-8"))
    assert evidence["graph_oracle_agreement"] == 1.0
    assert evidence["pixel_oracle_agreement"] == 1.0
    diversity = json.loads((out / "evidence" / "diversity.json").read_text(encoding="utf-8"))
    assert diversity["near_duplicate_pairs"] == 0
    assert diversity["exact_duplicate_pairs"] == 0


def test_cli_generate_and_backends_require_keys(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    out = tmp_path / "cli"
    code = main(["generate", "--seed", "2", "--n", "2", "--out", str(out)])
    assert code == 0
    assert (out / "tasks.jsonl").exists()
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    with pytest.raises(BackendError):
        make_backend("gemini")
    with pytest.raises(BackendError):
        make_backend("openai")
    with pytest.raises(BackendError):
        make_backend("nope")
