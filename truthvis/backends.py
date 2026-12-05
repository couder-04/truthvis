"""Pluggable multimodal backends.

The mock backend measures pixels. It does not read the stored answer. Real
backends are called only when the matching API key is set.
"""

from __future__ import annotations

import base64
import json
import os
import time
import urllib.error
import urllib.request
from pathlib import Path

from truthvis.pixels import pixel_answer

PROMPT = (
    "Answer the question about the image. "
    "Reply with only the final answer: a category name, a number, yes, or no. "
    "No explanation.\n"
    "Question: {question}"
)



def _retryable(exc: Exception) -> bool:
    text = f"{type(exc).__name__}: {exc}".lower()
    markers = ("429", "500", "502", "503", "504", "resource exhausted", "unavailable", "timeout", "timed out", "temporarily")
    return any(marker in text for marker in markers)


class BackendError(RuntimeError):
    pass


class MockBackend:
    """Offline stand-in. With an image it measures pixels; without one it guesses."""

    name = "mock"
    model = "mock-pixel-1"

    def answer(self, question: str, image_path: Path | None, task: dict | None = None) -> str:
        if image_path is None or task is None:
            return _blind_guess(question)
        if not task.get("pixel_check"):
            return "unknown"
        # Drop the answer so a future edit cannot silently pass it through.
        facts = task["facts"]
        predicted = pixel_answer(task["template"], facts, image_path)
        if predicted is None:
            return "unknown"
        if task["answer_type"] == "number" and task["template"] != "gauge_read":
            return str(predicted)
        if task["template"] == "gauge_read":
            return str(int(round(float(predicted))))
        return str(predicted)


class GeminiBackend:
    name = "gemini"

    def __init__(self, model: str | None = None) -> None:
        if not os.environ.get("GEMINI_API_KEY"):
            raise BackendError("GEMINI_API_KEY is not set")
        self.model = model or os.environ.get("GEMINI_MODEL", "gemini-3.5-flash-lite")

    def answer(self, question: str, image_path: Path | None, task: dict | None = None) -> str:
        from google import genai
        from google.genai import types

        client = genai.Client(api_key=os.environ["GEMINI_API_KEY"])
        parts: list = [types.Part.from_text(text=PROMPT.format(question=question))]
        if image_path is not None:
            parts.insert(
                0,
                types.Part.from_bytes(data=Path(image_path).read_bytes(), mime_type="image/png"),
            )
        last_error: Exception | None = None
        for attempt in range(8):
            try:
                response = client.models.generate_content(model=self.model, contents=parts)
                return (response.text or "").strip()
            except Exception as exc:  # noqa: BLE001 - classify, then retry or re-raise
                last_error = exc
                if not _retryable(exc) or attempt == 7:
                    raise
                time.sleep(min(60.0, (2 ** attempt) + 0.5))
        raise last_error  # pragma: no cover


class OpenAIBackend:
    name = "openai"

    def __init__(self, model: str | None = None) -> None:
        if not os.environ.get("OPENAI_API_KEY"):
            raise BackendError("OPENAI_API_KEY is not set")
        self.model = model or os.environ.get("OPENAI_MODEL", "gpt-4o-mini")
        self.base_url = os.environ.get("OPENAI_BASE_URL", "https://api.openai.com/v1").rstrip("/")

    def answer(self, question: str, image_path: Path | None, task: dict | None = None) -> str:
        content: list[dict] = [{"type": "text", "text": PROMPT.format(question=question)}]
        if image_path is not None:
            encoded = base64.standard_b64encode(Path(image_path).read_bytes()).decode("ascii")
            content.append(
                {"type": "image_url", "image_url": {"url": f"data:image/png;base64,{encoded}"}}
            )
        body = json.dumps(
            {
                "max_tokens": 64,
                "messages": [{"role": "user", "content": content}],
                "model": self.model,
                "temperature": 0,
            }
        ).encode("utf-8")
        request = urllib.request.Request(
            f"{self.base_url}/chat/completions",
            data=body,
            headers={
                "Authorization": f"Bearer {os.environ['OPENAI_API_KEY']}",
                "Content-Type": "application/json",
            },
            method="POST",
        )
        try:
            with urllib.request.urlopen(request, timeout=90) as response:
                payload = json.loads(response.read().decode("utf-8"))
        except urllib.error.HTTPError as exc:
            detail = exc.read().decode("utf-8", errors="replace")[:500]
            raise BackendError(f"OpenAI-compatible request failed ({exc.code}): {detail}") from exc
        return str(payload["choices"][0]["message"]["content"]).strip()


def _blind_guess(question: str) -> str:
    text = question.lower()
    if "how many" in text:
        return "1"
    if "gauge" in text or "value" in text or "maximum" in text:
        return "50"
    if text.startswith("is "):
        return "yes"
    return "A"


def make_backend(name: str, model: str | None = None):
    key = name.lower()
    if key == "mock":
        return MockBackend()
    if key == "gemini":
        return GeminiBackend(model)
    if key in {"openai", "openai-compatible", "groq", "openrouter"}:
        return OpenAIBackend(model)
    raise BackendError(f"Unknown backend {name!r}. Use mock, gemini, or openai.")
