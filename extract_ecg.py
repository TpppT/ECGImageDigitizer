from __future__ import annotations

import argparse
import csv
from collections import deque
from pathlib import Path

from PIL import Image, ImageDraw


NEIGHBORS_8 = [
    (-1, -1),
    (0, -1),
    (1, -1),
    (-1, 0),
    (1, 0),
    (-1, 1),
    (0, 1),
    (1, 1),
]


def is_dark(rgb: tuple[int, int, int], threshold: int) -> bool:
    return sum(rgb) // 3 <= threshold


def find_frame_window(mask: list[list[bool]]) -> tuple[int, int, int, int]:
    height = len(mask)
    width = len(mask[0])

    top = 0
    while top < height and sum(mask[top]) >= width * 0.9:
        top += 1

    bottom = height - 1
    while bottom >= 0 and sum(mask[bottom]) >= width * 0.9:
        bottom -= 1

    left = 0
    while left < width and sum(mask[y][left] for y in range(height)) >= height * 0.9:
        left += 1

    right = width - 1
    while right >= 0 and sum(mask[y][right] for y in range(height)) >= height * 0.9:
        right -= 1

    return left, top, right, bottom


def connected_components(
    mask: list[list[bool]], left: int, top: int, right: int, bottom: int
) -> list[list[tuple[int, int]]]:
    visited = [[False] * len(mask[0]) for _ in range(len(mask))]
    components: list[list[tuple[int, int]]] = []

    for y in range(top, bottom + 1):
        for x in range(left, right + 1):
            if not mask[y][x] or visited[y][x]:
                continue

            queue = deque([(x, y)])
            visited[y][x] = True
            component: list[tuple[int, int]] = []

            while queue:
                px, py = queue.popleft()
                component.append((px, py))

                for dx, dy in NEIGHBORS_8:
                    nx = px + dx
                    ny = py + dy
                    if nx < left or nx > right or ny < top or ny > bottom:
                        continue
                    if visited[ny][nx] or not mask[ny][nx]:
                        continue
                    visited[ny][nx] = True
                    queue.append((nx, ny))

            components.append(component)

    return components


def component_bbox(component: list[tuple[int, int]]) -> tuple[int, int, int, int]:
    xs = [x for x, _ in component]
    ys = [y for _, y in component]
    return min(xs), min(ys), max(xs), max(ys)


def median(values: list[int]) -> int:
    ordered = sorted(values)
    return ordered[len(ordered) // 2]


def choose_tick_step(length: int) -> int:
    for step in (10, 20, 50, 100, 200):
        if length / step <= 8:
            return step
    return 200


def build_column_background(
    image: Image.Image, dark_mask: list[list[bool]]
) -> list[tuple[int, int, int]]:
    width, height = image.size
    columns: list[tuple[int, int, int]] = []
    global_pixels = [
        image.getpixel((x, y))
        for y in range(height)
        for x in range(width)
        if not dark_mask[y][x]
    ]
    global_fill = (
        median([rgb[0] for rgb in global_pixels]),
        median([rgb[1] for rgb in global_pixels]),
        median([rgb[2] for rgb in global_pixels]),
    )

    for x in range(width):
        pixels = [
            image.getpixel((x, y)) for y in range(height) if not dark_mask[y][x]
        ]
        if not pixels:
            columns.append(global_fill)
            continue
        columns.append(
            (
                median([rgb[0] for rgb in pixels]),
                median([rgb[1] for rgb in pixels]),
                median([rgb[2] for rgb in pixels]),
            )
        )

    return columns


def extract_trace_points(
    keep_mask: list[list[bool]],
    crop_left: int,
    crop_top: int,
    crop_right: int,
    crop_bottom: int,
) -> list[tuple[int, int]]:
    points: list[tuple[int, int]] = []
    for x in range(crop_left, crop_right + 1):
        ys = [y for y in range(crop_top, crop_bottom + 1) if keep_mask[y][x]]
        if not ys:
            continue
        center_y = median(ys)
        points.append((x - crop_left, crop_bottom - center_y))
    return points


def save_points_csv(points: list[tuple[int, int]], output_csv: Path) -> None:
    with output_csv.open("w", newline="", encoding="utf-8") as csv_file:
        writer = csv.writer(csv_file)
        writer.writerow(["x", "y"])
        writer.writerows(points)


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
        (plot_width + margin_left + margin_right, plot_height + margin_top + margin_bottom),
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
    draw.line((origin_x, origin_y, origin_x + plot_width - 1, origin_y), fill=(0, 0, 0), width=1)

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
        polyline = [
            (origin_x + x, origin_y - y)
            for x, y in points
        ]
        draw.line(polyline, fill=(0, 0, 0), width=1)

    canvas.save(output_axes)


def extract_ecg(
    input_path: Path,
    output_crop: Path,
    output_trace: Path,
    output_axes: Path,
    output_csv: Path,
) -> tuple[int, int, int, int]:
    image = Image.open(input_path).convert("RGB")
    width, height = image.size
    dark_mask = [
        [is_dark(image.getpixel((x, y)), threshold=30) for x in range(width)]
        for y in range(height)
    ]

    left, top, right, bottom = find_frame_window(dark_mask)
    components = connected_components(dark_mask, left, top, right, bottom)

    selected_components = [component for component in components if len(component) >= 100]
    if not selected_components:
        raise RuntimeError("No ECG components were detected.")

    keep_mask = [[False] * width for _ in range(height)]
    for component in selected_components:
        for x, y in component:
            keep_mask[y][x] = True

    xs = [x for component in selected_components for x, _ in component]
    ys = [y for component in selected_components for _, y in component]
    crop_left = max(min(xs) - 2, 0)
    crop_top = max(min(ys) - 2, 0)
    crop_right = min(max(xs) + 2, width - 1)
    crop_bottom = min(max(ys) + 2, height - 1)

    column_background = build_column_background(image, dark_mask)
    clean_image = Image.new("RGB", (width, height))
    for x in range(width):
        for y in range(height):
            clean_image.putpixel((x, y), column_background[x])
    for y in range(height):
        for x in range(width):
            if keep_mask[y][x]:
                clean_image.putpixel((x, y), image.getpixel((x, y)))

    cropped = clean_image.crop((crop_left, crop_top, crop_right + 1, crop_bottom + 1))
    cropped.save(output_crop)

    trace = Image.new(
        "RGBA",
        (crop_right - crop_left + 1, crop_bottom - crop_top + 1),
        (0, 0, 0, 0),
    )
    for y in range(crop_top, crop_bottom + 1):
        for x in range(crop_left, crop_right + 1):
            if keep_mask[y][x]:
                trace.putpixel((x - crop_left, y - crop_top), (0, 0, 0, 255))
    trace.save(output_trace)

    points = extract_trace_points(keep_mask, crop_left, crop_top, crop_right, crop_bottom)
    save_points_csv(points, output_csv)
    render_axes_preview(trace, points, output_axes)

    return crop_left, crop_top, crop_right, crop_bottom


def main() -> None:
    parser = argparse.ArgumentParser(description="Extract ECG waveform from an image.")
    parser.add_argument("input", type=Path, help="Input image path")
    parser.add_argument(
        "--output-crop",
        type=Path,
        help="Output path for the cropped ECG image",
    )
    parser.add_argument(
        "--output-trace",
        type=Path,
        help="Output path for the transparent ECG trace image",
    )
    parser.add_argument(
        "--output-axes",
        type=Path,
        help="Output path for the ECG image with coordinate axes",
    )
    parser.add_argument(
        "--output-csv",
        type=Path,
        help="Output path for the extracted ECG coordinates as CSV",
    )
    args = parser.parse_args()

    input_path = args.input.resolve()
    stem = input_path.stem
    output_crop = args.output_crop or input_path.with_name(f"{stem}_ecg_crop.png")
    output_trace = args.output_trace or input_path.with_name(f"{stem}_ecg_trace.png")
    output_axes = args.output_axes or input_path.with_name(f"{stem}_ecg_axes.png")
    output_csv = args.output_csv or input_path.with_name(f"{stem}_ecg_points.csv")

    bbox = extract_ecg(input_path, output_crop, output_trace, output_axes, output_csv)
    print(f"crop_bbox={bbox}")
    print(f"crop_output={output_crop}")
    print(f"trace_output={output_trace}")
    print(f"axes_output={output_axes}")
    print(f"csv_output={output_csv}")


if __name__ == "__main__":
    main()
