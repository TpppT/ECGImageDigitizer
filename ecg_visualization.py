from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from PIL import Image, ImageDraw


COMPONENT_COLORS = [
    (231, 76, 60),
    (52, 152, 219),
    (46, 204, 113),
    (241, 196, 15),
    (155, 89, 182),
    (230, 126, 34),
    (26, 188, 156),
    (127, 140, 141),
]


@dataclass(frozen=True)
class StepOutputs:
    dark_mask: Path
    frame_window: Path
    components: Path
    selected_components: Path
    clean_background: Path


def choose_tick_step(length: int) -> int:
    for step in (10, 20, 50, 100, 200):
        if length / step <= 8:
            return step
    return 200


def render_binary_mask(mask: list[list[bool]], output_path: Path) -> None:
    height = len(mask)
    width = len(mask[0])
    preview = Image.new("RGB", (width, height), (255, 255, 255))
    for y in range(height):
        for x in range(width):
            if mask[y][x]:
                preview.putpixel((x, y), (0, 0, 0))
    preview.save(output_path)


def render_frame_window_preview(
    image: Image.Image,
    bbox: tuple[int, int, int, int],
    output_path: Path,
) -> None:
    preview = image.convert("RGBA")
    width, height = preview.size
    left, top, right, bottom = bbox
    overlay = Image.new("RGBA", preview.size, (0, 0, 0, 0))
    overlay_draw = ImageDraw.Draw(overlay)
    if top > 0:
        overlay_draw.rectangle((0, 0, width - 1, top - 1), fill=(255, 255, 255, 170))
    if bottom < height - 1:
        overlay_draw.rectangle(
            (0, bottom + 1, width - 1, height - 1),
            fill=(255, 255, 255, 170),
        )
    if left > 0:
        overlay_draw.rectangle((0, top, left - 1, bottom), fill=(255, 255, 255, 170))
    if right < width - 1:
        overlay_draw.rectangle(
            (right + 1, top, width - 1, bottom),
            fill=(255, 255, 255, 170),
        )
    preview = Image.alpha_composite(preview, overlay)
    draw = ImageDraw.Draw(preview)
    draw.rectangle(bbox, outline=(255, 0, 0), width=2)
    preview.convert("RGB").save(output_path)


def render_components_preview(
    width: int,
    height: int,
    components: list[list[tuple[int, int]]],
    bbox: tuple[int, int, int, int],
    output_path: Path,
) -> None:
    preview = Image.new("RGB", (width, height), (255, 255, 255))
    for index, component in enumerate(components):
        color = COMPONENT_COLORS[index % len(COMPONENT_COLORS)]
        for x, y in component:
            preview.putpixel((x, y), color)
    draw = ImageDraw.Draw(preview)
    draw.rectangle(bbox, outline=(0, 0, 0), width=1)
    preview.save(output_path)


def render_selected_components_preview(
    dark_mask: list[list[bool]],
    keep_mask: list[list[bool]],
    output_path: Path,
) -> None:
    height = len(dark_mask)
    width = len(dark_mask[0])
    preview = Image.new("RGB", (width, height), (255, 255, 255))
    for y in range(height):
        for x in range(width):
            if keep_mask[y][x]:
                preview.putpixel((x, y), (0, 0, 0))
            elif dark_mask[y][x]:
                preview.putpixel((x, y), (190, 190, 190))
    preview.save(output_path)


def render_axes_preview(
    trace: Image.Image,
    points: list[tuple[int, int]],
    output_axes: Path,
) -> None:
    margin_left = 40
    margin_right = 12
    margin_top = 12
    margin_bottom = 28
    plot_width, plot_height = trace.size
    canvas = Image.new(
        "RGB",
        (
            plot_width + margin_left + margin_right,
            plot_height + margin_top + margin_bottom,
        ),
        (255, 255, 255),
    )
    draw = ImageDraw.Draw(canvas)

    for y in range(plot_height):
        for x in range(plot_width):
            if trace.getpixel((x, y))[3] > 0:
                canvas.putpixel((margin_left + x, margin_top + y), (0, 0, 0))

    origin_x = margin_left
    origin_y = margin_top + plot_height - 1
    draw.line((origin_x, margin_top, origin_x, origin_y), fill=(0, 0, 0), width=1)
    draw.line(
        (origin_x, origin_y, origin_x + plot_width - 1, origin_y),
        fill=(0, 0, 0),
        width=1,
    )

    x_step = choose_tick_step(plot_width)
    for x in range(0, plot_width, x_step):
        px = origin_x + x
        draw.line((px, origin_y, px, origin_y + 4), fill=(0, 0, 0), width=1)
        draw.text((px - 6, origin_y + 6), str(x), fill=(0, 0, 0))
    if (plot_width - 1) % x_step > x_step // 2:
        px = origin_x + plot_width - 1
        draw.line((px, origin_y, px, origin_y + 4), fill=(0, 0, 0), width=1)
        draw.text((px - 12, origin_y + 6), str(plot_width - 1), fill=(0, 0, 0))

    y_step = choose_tick_step(plot_height)
    for y in range(0, plot_height, y_step):
        py = origin_y - y
        draw.line((origin_x - 4, py, origin_x, py), fill=(0, 0, 0), width=1)
        draw.text((4, py - 6), str(y), fill=(0, 0, 0))
    if (plot_height - 1) % y_step > y_step // 2:
        py = origin_y - (plot_height - 1)
        draw.line((origin_x - 4, py, origin_x, py), fill=(0, 0, 0), width=1)
        draw.text((4, py - 6), str(plot_height - 1), fill=(0, 0, 0))

    draw.text((origin_x + plot_width - 14, origin_y + 14), "x", fill=(0, 0, 0))
    draw.text((8, margin_top), "y", fill=(0, 0, 0))

    if len(points) >= 2:
        polyline = [(origin_x + x, origin_y - y) for x, y in points]
        draw.line(polyline, fill=(0, 0, 0), width=1)

    canvas.save(output_axes)


def build_step_outputs(steps_dir: Path) -> StepOutputs:
    return StepOutputs(
        dark_mask=steps_dir / "01_dark_mask.png",
        frame_window=steps_dir / "02_frame_window.png",
        components=steps_dir / "03_components.png",
        selected_components=steps_dir / "04_selected_components.png",
        clean_background=steps_dir / "05_clean_background.png",
    )
