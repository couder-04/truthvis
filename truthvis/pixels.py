"""Measure an answer from pixels.

These routines do not read stored numeric values, object coordinates, or the
answer string. They use colors and category order (the legend) plus the image.
"""

from __future__ import annotations

import math
from pathlib import Path

import numpy as np
from PIL import Image

from truthvis.spec import BAR_AX, GAUGE_CX, GAUGE_CY, GAUGE_NEEDLE, Y_MAX, axes_pixel_box


def color_mask(rgb: np.ndarray, color: tuple[int, int, int] | list[int], tol: int) -> np.ndarray:
    target = np.array(list(color), dtype=np.int16)
    diff = np.abs(rgb.astype(np.int16) - target.reshape(1, 1, 3))
    return diff.sum(axis=2) <= tol


def _load(path: Path | str) -> np.ndarray:
    image = Image.open(path).convert("RGB")
    return np.asarray(image)


def _span(mask: np.ndarray, min_pixels: int = 3) -> int | None:
    if mask.ndim != 2:
        raise ValueError("mask must be 2-D")
    rows = np.where(mask.sum(axis=1) >= min_pixels)[0]
    if rows.size == 0:
        return None
    return int(rows.max() - rows.min() + 1)


def _bar_windows(facts: dict) -> tuple[list[tuple[int, int, int, int]], int]:
    count = len(facts["categories"])
    left, top, width, height = axes_pixel_box(BAR_AX)

    def x_to_px(data_x: float) -> float:
        return left + (data_x + 0.5) / count * width

    windows = []
    for index in range(count):
        x0 = int(round(x_to_px(index - 0.28)))
        x1 = int(round(x_to_px(index + 0.28)))
        windows.append((x0, x1, top, top + height))
    return windows, height


def _components(mask: np.ndarray) -> int:
    height, width = mask.shape
    seen = np.zeros_like(mask, dtype=bool)
    count = 0
    ys, xs = np.where(mask)
    for y, x in zip(ys.tolist(), xs.tolist()):
        if seen[y, x]:
            continue
        count += 1
        stack = [(y, x)]
        seen[y, x] = True
        while stack:
            cy, cx = stack.pop()
            for ny, nx in ((cy - 1, cx), (cy + 1, cx), (cy, cx - 1), (cy, cx + 1)):
                if 0 <= ny < height and 0 <= nx < width and mask[ny, nx] and not seen[ny, nx]:
                    seen[ny, nx] = True
                    stack.append((ny, nx))
    return count


def _centroid(mask: np.ndarray) -> tuple[float, float] | None:
    ys, xs = np.where(mask)
    if xs.size == 0:
        return None
    return float(xs.mean()), float(ys.mean())


def _bar_heights(rgb: np.ndarray, facts: dict) -> list[int | None]:
    windows, _height = _bar_windows(facts)
    heights: list[int | None] = []
    for color, (x0, x1, y0, y1) in zip(facts["colors"], windows):
        region = color_mask(rgb[y0:y1, x0:x1], color, tol=24)
        heights.append(_span(region))
    return heights


def _bar_value_estimate(rgb: np.ndarray, facts: dict) -> float | None:
    index = list(facts["categories"]).index(facts["query_category"])
    heights = _bar_heights(rgb, facts)
    span = heights[index]
    if span is None:
        return None
    _windows, height = _bar_windows(facts)
    if height <= 0:
        return None
    return span / height * Y_MAX


def _pie_largest(rgb: np.ndarray, facts: dict) -> str | None:
    counts: list[tuple[int, int]] = []
    for index, color in enumerate(facts["colors"]):
        counts.append((int(color_mask(rgb, color, tol=36).sum()), index))
    if not counts or counts[0][0] == 0 and all(c == 0 for c, _ in counts):
        return None
    counts.sort(key=lambda item: (-item[0], item[1]))
    if counts[0][0] == 0:
        return None
    return str(facts["categories"][counts[0][1]])


def _gauge_value(rgb: np.ndarray) -> float | None:
    mask = color_mask(rgb, GAUGE_NEEDLE, tol=40)
    ys, xs = np.where(mask)
    if xs.size < 8:
        return None
    dx = xs.astype(np.float64) - GAUGE_CX
    dy = -(ys.astype(np.float64) - GAUGE_CY)
    radius = np.hypot(dx, dy)
    keep = radius > 28
    if int(keep.sum()) < 8:
        return None
    angles = np.arctan2(dy[keep], dx[keep])
    mean = math.atan2(float(np.sin(angles).mean()), float(np.cos(angles).mean()))
    if mean < 0:
        mean += 2 * math.pi
    # Thickness can push a horizontal needle slightly past 0 or pi.
    if mean > math.pi:
        if mean > 2 * math.pi - 0.2:
            mean = 0.0
        else:
            mean = math.pi
    mean = min(math.pi, max(0.0, mean))
    return (1.0 - mean / math.pi) * 100.0


def pixel_answer(template: str, facts: dict, image_path: Path | str) -> str | None:
    rgb = _load(image_path)
    if template in {"bar_tallest", "bar_shortest"}:
        heights = _bar_heights(rgb, facts)
        if any(h is None for h in heights):
            return None
        if template == "bar_tallest":
            index = max(range(len(heights)), key=lambda i: (heights[i], -i))
        else:
            index = min(range(len(heights)), key=lambda i: (heights[i], i))
        return str(facts["categories"][index])
    if template == "bar_value":
        estimate = _bar_value_estimate(rgb, facts)
        if estimate is None:
            return None
        return str(int(round(estimate)))
    if template == "pie_largest":
        return _pie_largest(rgb, facts)
    if template == "gauge_read":
        estimate = _gauge_value(rgb)
        if estimate is None:
            return None
        return f"{estimate:.4f}"
    if template == "count_objects":
        mask = color_mask(rgb, facts["query_color"], tol=12)
        return str(_components(mask))
    if template == "spatial_relation":
        by_id = {obj["id"]: obj for obj in facts["objects"]}
        first = by_id[facts["query_a"]]
        second = by_id[facts["query_b"]]
        c1 = _centroid(color_mask(rgb, first["color"], tol=12))
        c2 = _centroid(color_mask(rgb, second["color"], tol=12))
        if c1 is None or c2 is None:
            return None
        if facts["relation"] == "left_of":
            return "yes" if c1[0] < c2[0] else "no"
        return "yes" if c1[1] < c2[1] else "no"
    return None
