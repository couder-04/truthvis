"""Build scene-graph facts and the question text from a seed RNG.

Questions are filled from the scene graph only. No model is involved.
"""

from __future__ import annotations

import random

from truthvis.spec import (
    COUNT_PAIRS,
    DIFFICULTY,
    DISTINCT_COLORS,
    LINE_NAMES,
    PIE_NAMES,
    SIMILAR_COLORS,
    SPATIAL_STYLES,
    TABLE_COLS,
    TABLE_ROWS,
    TITLES,
    Y_MAX,
)


def _colors(rng: random.Random, count: int, similar: bool) -> list[list[int]]:
    palette = SIMILAR_COLORS if similar else DISTINCT_COLORS
    shift = rng.randrange(len(palette))
    chosen = [list(palette[(shift + i) % len(palette)]) for i in range(count)]
    return chosen


def _spaced_values(rng: random.Random, count: int, gap: int, lo: int, hi: int) -> list[int]:
    if count <= 0:
        return []
    span = hi - lo
    gap = min(gap, max(1, span // max(1, count - 1)))
    picks: list[int] = []
    cursor = lo
    for left in range(count):
        remain = count - left - 1
        ceiling = hi - remain * gap
        if ceiling < cursor:
            ceiling = cursor
        picks.append(rng.randint(cursor, ceiling))
        cursor = picks[-1] + gap
    rng.shuffle(picks)
    return picks


def _title(rng: random.Random) -> str:
    return rng.choice(TITLES)


def _question(template: str, facts: dict) -> str:
    if template == "bar_tallest":
        return "Which bar is the tallest?"
    if template == "bar_shortest":
        return "Which bar is the shortest?"
    if template == "bar_value":
        return f"What is the value of category {facts['query_category']}?"
    if template == "line_max":
        return f"What is the maximum value of series {facts['query_series']}?"
    if template == "pie_largest":
        return "Which slice is the largest?"
    if template == "table_cell":
        return f"What is the value in row {facts['query_row']}, column {facts['query_col']}?"
    if template == "gauge_read":
        return "What value does the gauge show?"
    if template == "count_objects":
        shape = facts["query_shape"]
        plural = shape if shape.endswith("s") else f"{shape}s"
        return f"How many {facts['query_color_name']} {plural} are in the image?"
    relation = "to the left of" if facts["relation"] == "left_of" else "above"
    by_id = {obj["id"]: obj for obj in facts["objects"]}
    first = by_id[facts["query_a"]]
    second = by_id[facts["query_b"]]
    return (
        f"Is the {first['color_name']} {first['shape']} {relation} "
        f"the {second['color_name']} {second['shape']}?"
    )


def _grid_slots(count: int, size: int, width: int = 640, height: int = 480) -> list[tuple[int, int, int, int]]:
    margin = 20
    gap = 12
    cell = size + gap
    cols = max(1, (width - 2 * margin) // cell)
    rows = max(1, (height - 2 * margin) // cell)
    slots = []
    for row in range(rows):
        for col in range(cols):
            x = margin + col * cell
            y = margin + row * cell
            if x + size < width and y + size < height:
                slots.append((x, y, x + size, y + size))
    if len(slots) < count:
        raise RuntimeError(f"Need {count} slots, found {len(slots)}")
    return slots


def build_scene(template: str, difficulty: str, rng: random.Random) -> tuple[dict, str]:
    spec = DIFFICULTY[difficulty]
    if template in {"bar_tallest", "bar_shortest", "bar_value"}:
        facts = _bar_facts(spec, rng)
    elif template == "line_max":
        facts = _line_facts(spec, rng)
    elif template == "pie_largest":
        facts = _pie_facts(spec, rng)
    elif template == "table_cell":
        facts = _table_facts(spec, rng)
    elif template == "gauge_read":
        facts = _gauge_facts(spec, rng)
    elif template == "count_objects":
        facts = _count_facts(spec, rng)
    elif template == "spatial_relation":
        facts = _spatial_facts(spec, rng)
    else:
        raise KeyError(template)
    return facts, _question(template, facts)


def _bar_facts(spec: dict, rng: random.Random) -> dict:
    count = spec["n_bar"]
    categories = [chr(ord("A") + i) for i in range(count)]
    values = _spaced_values(rng, count, spec["gap"], 8, 92)
    return {
        "categories": categories,
        "values": values,
        "colors": _colors(rng, count, spec["similar_colors"]),
        "query_category": rng.choice(categories),
        "y_max": Y_MAX,
        "font_size": spec["font"],
        "rotation": spec["rotation"],
        "clutter": spec["clutter"],
        "title": _title(rng),
        "footnote": "Internal draft" if spec["clutter"] else "",
    }


def _line_facts(spec: dict, rng: random.Random) -> dict:
    n_series = spec["n_series"]
    n_points = spec["n_points"]
    colors = _colors(rng, n_series, spec["similar_colors"])
    series = []
    for index in range(n_series):
        ys = [rng.randint(8, 72) for _ in range(n_points)]
        series.append(
            {
                "name": LINE_NAMES[index],
                "xs": list(range(n_points)),
                "ys": ys,
                "color": colors[index],
            }
        )
    if n_series >= 2:
        query = series[0]["name"]
        peak0 = max(series[0]["ys"])
        peak1 = max(series[1]["ys"])
        if peak1 <= peak0 + 5:
            slot = series[1]["ys"].index(peak1)
            series[1]["ys"][slot] = min(96, peak0 + max(8, spec["gap"]))
    else:
        query = series[0]["name"]
    return {
        "series": series,
        "query_series": query,
        "y_max": Y_MAX,
        "font_size": spec["font"],
        "rotation": spec["rotation"],
        "clutter": spec["clutter"],
        "title": _title(rng),
        "footnote": "Internal draft" if spec["clutter"] else "",
    }


def _pie_facts(spec: dict, rng: random.Random) -> dict:
    count = spec["n_pie"]
    categories = list(PIE_NAMES[:count])
    values = _spaced_values(rng, count, spec["gap"], 8, 40)
    return {
        "categories": categories,
        "values": values,
        "colors": _colors(rng, count, spec["similar_colors"]),
        "startangle": rng.randrange(0, 360),
        "font_size": spec["font"],
        "rotation": spec["rotation"],
        "clutter": spec["clutter"],
        "title": _title(rng),
        "footnote": "Internal draft" if spec["clutter"] else "",
    }


def _table_facts(spec: dict, rng: random.Random) -> dict:
    rows = list(TABLE_ROWS[: spec["n_rows"]])
    columns = list(TABLE_COLS[: spec["n_cols"]])
    values = [[rng.randint(11, 98) for _ in columns] for _ in rows]
    return {
        "rows": rows,
        "columns": columns,
        "values": values,
        "query_row": rng.choice(rows),
        "query_col": rng.choice(columns),
        "font_size": spec["font"] + 2,
        "rotation": spec["rotation"],
        "clutter": spec["clutter"],
        "title": _title(rng),
        "footnote": "Internal draft" if spec["clutter"] else "",
    }


def _gauge_facts(spec: dict, rng: random.Random) -> dict:
    return {
        "value": rng.randint(6, 94),
        "font_size": spec["font"] + 1,
        "clutter": spec["clutter"],
        "digital": bool(spec["gauge_digital"]),
        "title": _title(rng),
        "footnote": "Internal draft" if spec["clutter"] else "",
    }


def _count_facts(spec: dict, rng: random.Random) -> dict:
    size = spec["obj_size"]
    slots = _grid_slots(spec["n_objects"], size)
    chosen = rng.sample(slots, spec["n_objects"])
    objects = []
    for box in chosen:
        color_name, shape, color = rng.choice(COUNT_PAIRS)
        x0, y0, x1, y1 = box
        objects.append(
            {
                "shape": shape,
                "color_name": color_name,
                "color": list(color),
                "x": x0,
                "y": y0,
                "w": x1 - x0,
                "h": y1 - y0,
            }
        )
    present = {(obj["color_name"], obj["shape"]) for obj in objects}
    query_color_name, query_shape = rng.choice(sorted(present))
    query_color = next(
        obj["color"]
        for obj in objects
        if obj["color_name"] == query_color_name and obj["shape"] == query_shape
    )
    return {
        "objects": objects,
        "query_color_name": query_color_name,
        "query_shape": query_shape,
        "query_color": list(query_color),
        "font_size": spec["font"],
        "clutter": spec["clutter"],
        "title": _title(rng),
    }


def _spatial_facts(spec: dict, rng: random.Random) -> dict:
    size = 68 if spec["clutter"] == 0 else 58
    relation = rng.choice(("left_of", "above"))
    if relation == "left_of":
        ax = rng.randint(30, 150)
        bx = rng.randint(400, 520)
        ay = rng.randint(40, 340)
        by = rng.randint(40, 340)
    else:
        ax = rng.randint(40, 500)
        bx = rng.randint(40, 500)
        top = rng.randint(30, 90)
        bottom = rng.randint(300, 380)
        if rng.random() < 0.5:
            ay, by = top, bottom
        else:
            ay, by = bottom, top
    styles = list(SPATIAL_STYLES)
    rng.shuffle(styles)
    a_style, b_style = styles[0], styles[1]
    objects = [
        _spatial_obj("A", a_style, ax, ay, size),
        _spatial_obj("B", b_style, bx, by, size),
    ]
    occupied = [(ax, ay, size, size), (bx, by, size, size)]
    slots = _grid_slots(spec["n_distractors"] + 8, 48)
    rng.shuffle(slots)
    distractors = 0
    style_i = 2
    for x0, y0, x1, y1 in slots:
        if distractors >= spec["n_distractors"]:
            break
        box = (x0, y0, x1 - x0, y1 - y0)
        if _hits(box, occupied, pad=8):
            continue
        style = styles[style_i % len(styles)]
        style_i += 1
        # Keep query colors unique to those two objects.
        if style[2] == a_style[2] or style[2] == b_style[2]:
            continue
        objects.append(_spatial_obj(f"D{distractors}", style, x0, y0, 48))
        occupied.append((x0, y0, 48, 48))
        distractors += 1
    return {
        "objects": objects,
        "query_a": "A",
        "query_b": "B",
        "relation": relation,
        "font_size": spec["font"] + 2,
        "clutter": spec["clutter"],
        "title": _title(rng),
    }


def _spatial_obj(obj_id: str, style: tuple, x: int, y: int, size: int) -> dict:
    color_name, shape, color = style
    return {
        "id": obj_id,
        "color_name": color_name,
        "shape": shape,
        "color": list(color),
        "x": int(x),
        "y": int(y),
        "w": int(size),
        "h": int(size),
    }


def _hits(box: tuple[int, int, int, int], occupied: list[tuple[int, int, int, int]], pad: int) -> bool:
    x, y, w, h = box
    for ox, oy, ow, oh in occupied:
        if x < ox + ow + pad and x + w + pad > ox and y < oy + oh + pad and y + h + pad > oy:
            return True
    return False
