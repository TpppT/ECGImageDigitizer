from __future__ import annotations

from collections import deque

from PIL import Image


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
    mask: list[list[bool]],
    left: int,
    top: int,
    right: int,
    bottom: int,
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


def median(values: list[int]) -> int:
    ordered = sorted(values)
    return ordered[len(ordered) // 2]


def build_column_background(
    image: Image.Image,
    dark_mask: list[list[bool]],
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
            image.getpixel((x, y))
            for y in range(height)
            if not dark_mask[y][x]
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
