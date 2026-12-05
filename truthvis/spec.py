"""Shared template, difficulty, and geometry constants.

Geometry constants describe where the renderer draws. Pixel checks use them
as a coordinate frame. They are not answers.
"""

from __future__ import annotations

TEMPLATES: tuple[str, ...] = (
    "bar_tallest",
    "bar_shortest",
    "bar_value",
    "line_max",
    "pie_largest",
    "table_cell",
    "gauge_read",
    "count_objects",
    "spatial_relation",
)

FAMILY: dict[str, str] = {
    "bar_tallest": "bar",
    "bar_shortest": "bar",
    "bar_value": "bar",
    "line_max": "line",
    "pie_largest": "pie",
    "table_cell": "table",
    "gauge_read": "gauge",
    "count_objects": "count",
    "spatial_relation": "spatial",
}

ANSWER_TYPE: dict[str, str] = {
    "bar_tallest": "category",
    "bar_shortest": "category",
    "bar_value": "number",
    "line_max": "number",
    "pie_largest": "category",
    "table_cell": "number",
    "gauge_read": "number",
    "count_objects": "number",
    "spatial_relation": "boolean",
}

# Pixel measurement is cheap and stable for these templates.
PIXEL_CHECK: dict[str, bool] = {
    "bar_tallest": True,
    "bar_shortest": True,
    "bar_value": True,
    "line_max": False,
    "pie_largest": True,
    "table_cell": False,
    "gauge_read": True,
    "count_objects": True,
    "spatial_relation": True,
}

DIFFICULTIES: tuple[str, ...] = ("easy", "medium", "hard")

# Matplotlib figure is 6.4 x 4.8 in at 100 dpi -> 640 x 480 px.
FIG_W = 640
FIG_H = 480
DPI = 100
Y_MAX = 100

# add_axes([left, bottom, width, height]) in figure fractions.
BAR_AX = (0.14, 0.20, 0.80, 0.68)
LINE_AX = (0.12, 0.16, 0.68, 0.70)
PIE_AX = (0.08, 0.10, 0.84, 0.74)

# Gauge drawn with Pillow. Center and radius are part of the renderer contract.
GAUGE_CX = 320
GAUGE_CY = 270
GAUGE_R = 150
GAUGE_NEEDLE = (220, 30, 40)

DISTINCT_COLORS: tuple[tuple[int, int, int], ...] = (
    (31, 119, 180),
    (255, 127, 14),
    (44, 160, 44),
    (214, 39, 40),
    (148, 103, 189),
    (140, 86, 75),
    (227, 119, 194),
    (127, 127, 127),
    (188, 189, 34),
    (23, 190, 207),
)

# Muted palette. Pairwise L1 distance is at least 100 so masks stay separable,
# while hues stay closer together than the distinct set.
SIMILAR_COLORS: tuple[tuple[int, int, int], ...] = (
    (46, 78, 168),
    (52, 168, 176),
    (138, 72, 176),
    (150, 164, 86),
    (48, 86, 78),
    (196, 84, 92),
)

DIFFICULTY: dict[str, dict] = {
    "easy": {
        "font": 14,
        "rotation": 0,
        "clutter": 0,
        "similar_colors": False,
        "gap": 14,
        "n_bar": 4,
        "n_pie": 4,
        "n_series": 1,
        "n_points": 5,
        "n_rows": 3,
        "n_cols": 3,
        "n_objects": 7,
        "obj_size": 46,
        "n_distractors": 1,
        "gauge_digital": True,
    },
    "medium": {
        "font": 12,
        "rotation": 18,
        "clutter": 1,
        "similar_colors": False,
        "gap": 7,
        "n_bar": 6,
        "n_pie": 5,
        "n_series": 2,
        "n_points": 7,
        "n_rows": 4,
        "n_cols": 4,
        "n_objects": 12,
        "obj_size": 36,
        "n_distractors": 3,
        "gauge_digital": False,
    },
    "hard": {
        "font": 10,
        "rotation": 28,
        "clutter": 2,
        "similar_colors": True,
        "gap": 4,
        "n_bar": 6,
        "n_pie": 6,
        "n_series": 2,
        "n_points": 8,
        "n_rows": 5,
        "n_cols": 5,
        "n_objects": 18,
        "obj_size": 28,
        "n_distractors": 5,
        "gauge_digital": False,
    },
}

TITLES: tuple[str, ...] = (
    "Regional output",
    "Weekly volume",
    "Batch yield",
    "Site totals",
    "Survey counts",
    "Cycle index",
    "Inventory",
    "Scorecard",
)

PIE_NAMES: tuple[str, ...] = (
    "North",
    "South",
    "East",
    "West",
    "Central",
    "Coast",
)

TABLE_ROWS: tuple[str, ...] = (
    "North",
    "South",
    "East",
    "West",
    "Central",
    "Coast",
)

TABLE_COLS: tuple[str, ...] = (
    "Spring",
    "Summer",
    "Fall",
    "Winter",
    "Annual",
)

LINE_NAMES: tuple[str, ...] = ("Alpha", "Beta", "Gamma")

COUNT_PAIRS: tuple[tuple[str, str, tuple[int, int, int]], ...] = (
    ("red", "circle", (220, 40, 40)),
    ("blue", "square", (40, 90, 210)),
    ("green", "triangle", (36, 160, 70)),
    ("orange", "circle", (230, 140, 30)),
    ("purple", "square", (140, 60, 180)),
)

SPATIAL_STYLES: tuple[tuple[str, str, tuple[int, int, int]], ...] = (
    ("red", "square", (210, 40, 40)),
    ("blue", "circle", (36, 92, 210)),
    ("green", "triangle", (30, 150, 70)),
    ("orange", "square", (220, 130, 30)),
    ("purple", "circle", (130, 50, 180)),
    ("teal", "triangle", (20, 140, 150)),
)


def tolerance_for(template: str) -> dict[str, float]:
    if template == "gauge_read":
        return {"atol": 2.0, "rtol": 0.0}
    if template == "count_objects":
        return {"atol": 0.0, "rtol": 0.0}
    if ANSWER_TYPE[template] == "number":
        return {"atol": 0.51, "rtol": 0.0}
    return {"atol": 0.0, "rtol": 0.0}


def axes_pixel_box(rect: tuple[float, float, float, float]) -> tuple[int, int, int, int]:
    """Return left, top, width, height in image pixels, origin at the top-left."""
    left_f, bottom_f, width_f, height_f = rect
    left = int(round(left_f * FIG_W))
    width = int(round(width_f * FIG_W))
    height = int(round(height_f * FIG_H))
    top = int(round(FIG_H - (bottom_f + height_f) * FIG_H))
    return left, top, width, height
