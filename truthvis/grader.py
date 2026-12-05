"""Grade a model string against a stored answer.

Numeric answers use absolute and relative tolerance. Category answers accept
aliases such as ``C``, ``bar C``, and ``Category C``.
"""

from __future__ import annotations

import re

_YES = {"yes", "true", "y"}
_NO = {"no", "false", "n"}
_PREFIXES = (
    "the answer is ",
    "answer: ",
    "final answer: ",
    "the ",
    "bar ",
    "category ",
    "slice ",
    "series ",
    "option ",
)


def _normalize(text: str) -> str:
    line = text.strip().splitlines()[0] if text.strip() else ""
    line = line.strip().lower()
    line = line.replace(",", "")
    line = line.strip(" .\"'`:*")
    return line


def _strip_prefixes(text: str) -> str:
    changed = True
    while changed:
        changed = False
        for prefix in _PREFIXES:
            if text.startswith(prefix):
                text = text[len(prefix) :].strip()
                changed = True
    return text


def _tokens(text: str) -> list[str]:
    return re.findall(r"[a-z0-9]+(?:\.[0-9]+)?", text.lower())


def _numbers(text: str) -> list[float]:
    cleaned = text.replace(",", "")
    return [float(match) for match in re.findall(r"-?\d+(?:\.\d+)?", cleaned)]


def _close(pred: float, gold: float, atol: float, rtol: float) -> bool:
    return abs(pred - gold) <= (atol + rtol * abs(gold))


def grade(prediction: str, task: dict) -> bool:
    """Return True when ``prediction`` matches ``task`` within the task rules."""
    answer_type = task["answer_type"]
    gold = str(task["answer"]).strip()
    pred = prediction or ""
    if answer_type == "number":
        nums = _numbers(pred)
        if not nums:
            return False
        chosen = nums[-1]
        tol = task.get("tolerance") or {"atol": 0.51, "rtol": 0.0}
        return _close(chosen, float(gold), float(tol["atol"]), float(tol["rtol"]))
    if answer_type == "boolean":
        tokens = _tokens(pred)
        yn = [tok for tok in tokens if tok in _YES or tok in _NO]
        if not yn:
            return False
        said_yes = yn[0] in _YES
        return said_yes == (gold.lower() == "yes")
    gold_n = gold.lower()
    aliases = {gold_n}
    for alias in task.get("aliases") or []:
        aliases.add(_strip_prefixes(_normalize(str(alias))))
    norm = _strip_prefixes(_normalize(pred))
    if norm in aliases or norm == gold_n:
        return True
    tokens = _tokens(pred)
    if tokens and tokens[-1] == gold_n:
        return True
    if re.search(rf"\b(?:bar|category|series|slice|option)\s+{re.escape(gold_n)}\b", pred.lower()):
        return True
    if len(gold_n) >= 3 and re.search(rf"\b{re.escape(gold_n)}\b", pred.lower()):
        return True
    # A single-letter label counts only when it is the only such label mentioned.
    if len(gold_n) == 1:
        letters = [alias for alias in aliases if len(alias) == 1]
        found = [alias for alias in letters if alias in tokens]
        if found == [gold_n]:
            return True
    return False
