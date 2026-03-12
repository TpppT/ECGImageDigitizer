from __future__ import annotations

import csv
from pathlib import Path

from PIL import Image

from ecg_algorithms import (
    build_column_background,
    connected_components,
    extract_trace_points,
    find_frame_window,
    is_dark,
)
from ecg_visualization import (
    StepOutputs,
    render_axes_preview,
    render_binary_mask,
    render_components_preview,
    render_frame_window_preview,
    render_selected_components_preview,
)


def save_points_csv(points: list[tuple[int, int]], output_csv: Path) -> None:
    with output_csv.open("w", newline="", encoding="utf-8") as csv_file:
        writer = csv.writer(csv_file)
        writer.writerow(["x", "y"])
        writer.writerows(points)


def extract_ecg(
    input_path: Path,
    output_crop: Path,
    output_trace: Path,
    output_axes: Path,
    output_csv: Path,
    step_outputs: StepOutputs,
) -> tuple[int, int, int, int]:
    image = Image.open(input_path).convert("RGB")
    width, height = image.size
    dark_mask = [
        [is_dark(image.getpixel((x, y)), threshold=30) for x in range(width)]
        for y in range(height)
    ]
    render_binary_mask(dark_mask, step_outputs.dark_mask)

    left, top, right, bottom = find_frame_window(dark_mask)
    render_frame_window_preview(
        image,
        (left, top, right, bottom),
        step_outputs.frame_window,
    )
    components = connected_components(dark_mask, left, top, right, bottom)
    render_components_preview(
        width,
        height,
        components,
        (left, top, right, bottom),
        step_outputs.components,
    )

    selected_components = [component for component in components if len(component) >= 100]
    if not selected_components:
        raise RuntimeError("No ECG components were detected.")

    keep_mask = [[False] * width for _ in range(height)]
    for component in selected_components:
        for x, y in component:
            keep_mask[y][x] = True
    render_selected_components_preview(
        dark_mask,
        keep_mask,
        step_outputs.selected_components,
    )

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
    clean_image.save(step_outputs.clean_background)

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
