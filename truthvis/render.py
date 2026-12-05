"""Render a scene graph to a deterministic RGB image."""

from __future__ import annotations

from pathlib import Path

import matplotlib

matplotlib.use("Agg", force=True)
import matplotlib.pyplot as plt
import numpy as np
from PIL import Image, ImageDraw, ImageFont

from truthvis.spec import (
    BAR_AX,
    DPI,
    FAMILY,
    FIG_H,
    FIG_W,
    GAUGE_CX,
    GAUGE_CY,
    GAUGE_NEEDLE,
    GAUGE_R,
    LINE_AX,
    PIE_AX,
    Y_MAX,
)

_FONT_CANDIDATES = (
    Path(matplotlib.get_data_path()) / "fonts/ttf/DejaVuSans.ttf",
    Path("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"),
)

plt.rcParams.update(
    {
        "font.family": "DejaVu Sans",
        "figure.facecolor": "white",
        "savefig.facecolor": "white",
        "axes.facecolor": "white",
        "text.antialiased": True,
        "patch.antialiased": False,
        "lines.antialiased": False,
        "axes.linewidth": 1.0,
    }
)


def _font(size: int) -> ImageFont.FreeTypeFont:
    for path in _FONT_CANDIDATES:
        if path.exists():
            return ImageFont.truetype(str(path), size=max(8, int(size)))
    return ImageFont.load_default()


def save_rgb(path: Path, rgb: np.ndarray) -> None:
    if rgb.shape != (FIG_H, FIG_W, 3):
        raise ValueError(f"Expected {(FIG_H, FIG_W, 3)}, got {rgb.shape}")
    path.parent.mkdir(parents=True, exist_ok=True)
    image = Image.fromarray(np.ascontiguousarray(rgb), mode="RGB")
    image.save(path, format="PNG", compress_level=6)


def _figure_rgb(fig: plt.Figure) -> np.ndarray:
    fig.canvas.draw()
    width, height = fig.canvas.get_width_height()
    buffer = np.asarray(fig.canvas.buffer_rgba())
    rgb = np.array(buffer[..., :3], copy=True)
    if rgb.shape[0] != height or rgb.shape[1] != width:
        rgb = rgb[:height, :width]
    if rgb.shape[1] != FIG_W or rgb.shape[0] != FIG_H:
        raise ValueError(f"Canvas is {rgb.shape}, expected {(FIG_H, FIG_W, 3)}")
    return rgb


def _new_figure(facts: dict) -> plt.Figure:
    fig = plt.figure(figsize=(FIG_W / DPI, FIG_H / DPI), dpi=DPI)
    fig.patch.set_facecolor(tuple(channel / 255 for channel in _background(facts)))
    return fig


def _rgb01(color: list[int]) -> tuple[float, float, float]:
    return (color[0] / 255.0, color[1] / 255.0, color[2] / 255.0)


def _clutter_text(fig: plt.Figure, facts: dict) -> None:
    if facts.get("clutter", 0) <= 0:
        return
    fig.text(0.5, 0.02, facts.get("footnote") or "Internal draft", ha="center", va="bottom", fontsize=7, color="#666666")
    if facts.get("clutter", 0) >= 2:
        fig.text(0.99, 0.98, "rev 3", ha="right", va="top", fontsize=7, color="#888888")


def _render_bars(facts: dict) -> np.ndarray:
    fig = _new_figure(facts)
    try:
        ax = fig.add_axes(list(BAR_AX))
        ax.set_facecolor("white")
        xs = np.arange(len(facts["categories"]))
        ax.bar(
            xs,
            facts["values"],
            width=0.72,
            color=[_rgb01(c) for c in facts["colors"]],
            edgecolor="none",
            zorder=2,
        )
        ax.set_xlim(-0.5, len(facts["categories"]) - 0.5)
        ax.set_ylim(0, facts["y_max"])
        ax.set_xticks(xs)
        ax.set_xticklabels(
            facts["categories"],
            fontsize=facts["font_size"],
            rotation=facts["rotation"],
            ha="right" if facts["rotation"] else "center",
        )
        ax.tick_params(axis="y", labelsize=facts["font_size"])
        ax.set_ylabel("Value", fontsize=facts["font_size"])
        ax.set_title(facts["title"], fontsize=facts["font_size"] + 2)
        ax.set_axisbelow(True)
        _clutter_text(fig, facts)
        return _figure_rgb(fig)
    finally:
        plt.close(fig)


def _render_lines(facts: dict) -> np.ndarray:
    fig = _new_figure(facts)
    try:
        ax = fig.add_axes(list(LINE_AX))
        ax.set_facecolor("white")
        for series in facts["series"]:
            ax.plot(
                series["xs"],
                series["ys"],
                color=_rgb01(series["color"]),
                marker="o",
                linewidth=2.0,
                markersize=5 if facts["font_size"] >= 11 else 3.5,
                label=series["name"],
            )
        xs = facts["series"][0]["xs"]
        ax.set_xlim(min(xs) - 0.3, max(xs) + 0.3)
        ax.set_ylim(0, facts["y_max"])
        ax.set_xlabel("Step", fontsize=facts["font_size"])
        ax.set_ylabel("Value", fontsize=facts["font_size"])
        ax.tick_params(labelsize=facts["font_size"])
        ax.set_title(facts["title"], fontsize=facts["font_size"] + 2)
        ax.legend(
            loc="upper left",
            bbox_to_anchor=(1.02, 1.0),
            frameon=False,
            fontsize=facts["font_size"],
            borderaxespad=0.0,
        )
        ax.set_axisbelow(True)
        ax.grid(True, axis="y", color="#dddddd", linewidth=0.6)
        _clutter_text(fig, facts)
        return _figure_rgb(fig)
    finally:
        plt.close(fig)


def _render_pies(facts: dict) -> np.ndarray:
    fig = _new_figure(facts)
    try:
        ax = fig.add_axes(list(PIE_AX))
        ax.set_facecolor("white")
        wedges, texts = ax.pie(
            facts["values"],
            colors=[_rgb01(c) for c in facts["colors"]],
            labels=facts["categories"],
            startangle=facts["startangle"],
            counterclock=False,
            labeldistance=1.08,
            wedgeprops={"linewidth": 0, "edgecolor": "none", "antialiased": False},
            textprops={"fontsize": facts["font_size"], "color": "#222222"},
        )
        del wedges
        if facts["rotation"]:
            for text in texts:
                text.set_rotation(facts["rotation"] / 3)
        ax.set_title(facts["title"], fontsize=facts["font_size"] + 2)
        _clutter_text(fig, facts)
        return _figure_rgb(fig)
    finally:
        plt.close(fig)


def _background(facts: dict) -> tuple[int, int, int]:
    # Difficulty tint lives outside the measured marks. Axes and table cells stay white.
    return {
        0: (255, 255, 255),
        1: (226, 236, 244),
        2: (255, 236, 214),
    }.get(int(facts.get("clutter", 0)), (255, 255, 255))


def _blank(facts: dict) -> Image.Image:
    return Image.new("RGB", (FIG_W, FIG_H), _background(facts))


def _paste_text(base: Image.Image, text: str, xy: tuple[int, int], font: ImageFont.ImageFont, fill: tuple[int, int, int], angle: float = 0) -> None:
    if angle:
        dummy = Image.new("RGBA", (8, 8))
        draw = ImageDraw.Draw(dummy)
        bbox = draw.textbbox((0, 0), text, font=font)
        tw, th = bbox[2] - bbox[0] + 4, bbox[3] - bbox[1] + 4
        layer = Image.new("RGBA", (tw, th), (255, 255, 255, 0))
        ImageDraw.Draw(layer).text((2, 2), text, font=font, fill=fill + (255,))
        layer = layer.rotate(angle, expand=True, resample=Image.Resampling.BICUBIC)
        base.paste(layer, xy, layer)
        return
    ImageDraw.Draw(base).text(xy, text, font=font, fill=fill)


def _render_table(facts: dict) -> np.ndarray:
    image = _blank(facts)
    draw = ImageDraw.Draw(image)
    font = _font(facts["font_size"])
    small = _font(max(8, facts["font_size"] - 1))
    draw.text((24, 16), facts["title"], font=_font(facts["font_size"] + 3), fill=(20, 20, 20))
    rows = facts["rows"]
    cols = facts["columns"]
    left, top = 28, 64
    width = FIG_W - 48
    height = FIG_H - 110
    cell_w = width / (len(cols) + 1)
    cell_h = height / (len(rows) + 1)
    header_fill = (236, 240, 244)
    draw.rectangle((left, top, left + width, top + cell_h), fill=header_fill, outline=(40, 40, 40))
    for c, name in enumerate(cols):
        x = left + (c + 1) * cell_w
        draw.rectangle((x, top, x + cell_w, top + cell_h), outline=(40, 40, 40), fill=header_fill)
        _paste_text(image, name, (int(x + 8), int(top + cell_h * 0.25)), small, (20, 20, 20), angle=facts["rotation"] / 2)
    for r, name in enumerate(rows):
        y = top + (r + 1) * cell_h
        zebra = (248, 249, 251) if r % 2 == 0 and facts["clutter"] == 0 else (255, 255, 255)
        draw.rectangle((left, y, left + cell_w, y + cell_h), outline=(40, 40, 40), fill=(236, 240, 244))
        draw.text((int(left + 8), int(y + cell_h * 0.28)), name, font=font, fill=(20, 20, 20))
        for c, value in enumerate(facts["values"][r]):
            x = left + (c + 1) * cell_w
            draw.rectangle((x, y, x + cell_w, y + cell_h), outline=(40, 40, 40), fill=zebra)
            label = str(value)
            draw.text((int(x + cell_w * 0.35), int(y + cell_h * 0.28)), label, font=font, fill=(20, 20, 20))
    if facts["clutter"]:
        draw.text((24, FIG_H - 28), facts.get("footnote") or "Internal draft", font=small, fill=(110, 110, 110))
    if facts["clutter"] >= 2:
        draw.line((FIG_W - 80, 20, FIG_W - 20, 20), fill=(180, 180, 180), width=3)
        draw.text((FIG_W - 78, 26), "rev 3", font=small, fill=(140, 140, 140))
    return np.asarray(image)


def _render_gauge(facts: dict) -> np.ndarray:
    image = _blank(facts)
    draw = ImageDraw.Draw(image)
    font = _font(facts["font_size"] + 2)
    small = _font(facts["font_size"])
    draw.text((24, 16), facts["title"], font=_font(facts["font_size"] + 4), fill=(20, 20, 20))
    cx, cy, radius = GAUGE_CX, GAUGE_CY, GAUGE_R
    bbox = (cx - radius, cy - radius, cx + radius, cy + radius)
    draw.arc(bbox, start=180, end=360, fill=(30, 30, 30), width=4)
    ticks = (0, 25, 50, 75, 100) if facts["clutter"] < 2 else (0, 50, 100)
    for tick in ticks:
        angle = math_pi_from_value(tick)
        outer = radius + 2
        inner = radius - 12
        x0, y0 = _polar(cx, cy, inner, angle)
        x1, y1 = _polar(cx, cy, outer, angle)
        draw.line((x0, y0, x1, y1), fill=(30, 30, 30), width=3)
        lx, ly = _polar(cx, cy, radius + 22, angle)
        label = str(tick)
        draw.text((lx - 10, ly - 8), label, font=small, fill=(20, 20, 20))
    if facts["clutter"]:
        draw.arc((cx - radius + 18, cy - radius + 18, cx + radius - 18, cy + radius - 18), start=200, end=250, fill=(190, 190, 190), width=6)
        draw.text((24, FIG_H - 28), facts.get("footnote") or "Internal draft", font=small, fill=(110, 110, 110))
    angle = math_pi_from_value(facts["value"])
    end = _polar(cx, cy, radius - 28, angle)
    draw.line((cx, cy, end[0], end[1]), fill=GAUGE_NEEDLE, width=8)
    draw.ellipse((cx - 8, cy - 8, cx + 8, cy + 8), fill=(30, 30, 30))
    if facts["digital"]:
        label = str(int(facts["value"]))
        draw.rectangle((cx - 36, cy + 28, cx + 36, cy + 64), fill="white")
        draw.text((cx - 16, cy + 34), label, font=font, fill=(20, 20, 20))
    return np.asarray(image)


def math_pi_from_value(value: float) -> float:
    """0 maps to pi (left) and 100 maps to 0 (right), in math radians."""
    import math

    return math.pi * (1.0 - float(value) / Y_MAX)


def _polar(cx: float, cy: float, radius: float, angle: float) -> tuple[float, float]:
    import math

    return cx + radius * math.cos(angle), cy - radius * math.sin(angle)


def _draw_shape(draw: ImageDraw.ImageDraw, shape: str, box: tuple[int, int, int, int], color: tuple[int, int, int]) -> None:
    x0, y0, x1, y1 = box
    if shape == "circle":
        draw.ellipse((x0, y0, x1, y1), fill=color)
    elif shape == "square":
        draw.rectangle((x0, y0, x1, y1), fill=color)
    else:
        draw.polygon(((x0 + x1) / 2, y0, x0, y1, x1, y1), fill=color)


def _render_count(facts: dict) -> np.ndarray:
    image = _blank(facts)
    draw = ImageDraw.Draw(image)
    draw.text((20, 12), facts["title"], font=_font(facts["font_size"] + 4), fill=(20, 20, 20))
    if facts["clutter"]:
        rng_dots = facts["clutter"] * 18
        # Deterministic specks from the object coordinates, not a new RNG.
        for index, obj in enumerate(facts["objects"]):
            if index >= rng_dots:
                break
            sx = 8 + (obj["x"] * 3 + index * 17) % (FIG_W - 16)
            sy = 8 + (obj["y"] * 5 + index * 13) % 36
            draw.rectangle((sx, sy, sx + 4, sy + 4), fill=(188, 188, 188))
        draw.text((20, FIG_H - 26), "Internal draft", font=_font(9), fill=(120, 120, 120))
    for obj in facts["objects"]:
        box = (obj["x"], obj["y"], obj["x"] + obj["w"], obj["y"] + obj["h"])
        _draw_shape(draw, obj["shape"], box, tuple(obj["color"]))
    return np.asarray(image)


def _render_spatial(facts: dict) -> np.ndarray:
    image = _blank(facts)
    draw = ImageDraw.Draw(image)
    font = _font(facts["font_size"])
    draw.text((20, 12), facts["title"], font=_font(facts["font_size"] + 3), fill=(20, 20, 20))
    if facts["clutter"] >= 2:
        draw.line((0, FIG_H - 18, FIG_W, FIG_H - 18), fill=(210, 210, 210), width=4)
        draw.text((20, FIG_H - 16), "Internal draft", font=_font(9), fill=(120, 120, 120))
    for obj in facts["objects"]:
        box = (obj["x"], obj["y"], obj["x"] + obj["w"] - 1, obj["y"] + obj["h"] - 1)
        _draw_shape(draw, obj["shape"], box, tuple(obj["color"]))
        label = obj["id"] if obj["id"] in {"A", "B"} else ""
        if label:
            draw.text((obj["x"], max(0, obj["y"] - facts["font_size"] - 4)), label, font=font, fill=(20, 20, 20))
    return np.asarray(image)


_MPL = {
    "bar": _render_bars,
    "line": _render_lines,
    "pie": _render_pies,
}
_PIL = {
    "table": _render_table,
    "gauge": _render_gauge,
    "count": _render_count,
    "spatial": _render_spatial,
}


def render_png(template: str, facts: dict, path: Path) -> None:
    family = FAMILY[template]
    if family in _MPL:
        rgb = _MPL[family](facts)
    else:
        rgb = _PIL[family](facts)
    save_rgb(path, rgb)
