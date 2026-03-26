from __future__ import annotations

import math
from typing import Iterable

import qrcode
from PIL import Image, ImageColor, ImageDraw
from qrcode.constants import ERROR_CORRECT_H


def hex_to_rgb(value: str) -> tuple[int, int, int]:
    return ImageColor.getrgb(value)


def blend(color_a: tuple[int, int, int], color_b: tuple[int, int, int], ratio: float) -> tuple[int, int, int]:
    ratio = max(0.0, min(1.0, ratio))
    return tuple(int(a + (b - a) * ratio) for a, b in zip(color_a, color_b))


def is_in_finder(x: int, y: int, size: int) -> bool:
    finder_positions = ((0, 0), (size - 7, 0), (0, size - 7))
    for left, top in finder_positions:
        if left <= x < left + 7 and top <= y < top + 7:
            return True
    return False


def generate_matrix(data: str) -> list[list[bool]]:
    qr = qrcode.QRCode(
        version=None,
        error_correction=ERROR_CORRECT_H,
        box_size=10,
        border=0,
    )
    qr.add_data(data)
    qr.make(fit=True)
    return qr.get_matrix()


def _draw_background_pattern(draw: ImageDraw.ImageDraw, size_px: int, bg_rgb: tuple[int, int, int], pattern: str) -> None:
    accent = blend(bg_rgb, (0, 0, 0), 0.08)
    if pattern == "dots":
        gap = max(18, size_px // 20)
        radius = max(2, gap // 8)
        for y in range(gap // 2, size_px, gap):
            for x in range(gap // 2, size_px, gap):
                draw.ellipse((x - radius, y - radius, x + radius, y + radius), fill=accent)
    elif pattern == "grid":
        gap = max(24, size_px // 16)
        for pos in range(0, size_px, gap):
            draw.line((pos, 0, pos, size_px), fill=accent, width=1)
            draw.line((0, pos, size_px, pos), fill=accent, width=1)
    elif pattern == "diagonal":
        gap = max(28, size_px // 14)
        for offset in range(-size_px, size_px, gap):
            draw.line((offset, 0, offset + size_px, size_px), fill=accent, width=2)
    elif pattern == "waves":
        gap = max(30, size_px // 10)
        amplitude = max(6, gap // 4)
        for start_y in range(gap, size_px, gap):
            points = []
            for x in range(0, size_px + 1, 10):
                y = start_y + int(math.sin(x / gap * math.pi) * amplitude)
                points.append((x, y))
            draw.line(points, fill=accent, width=2)


def _module_color(
    style: dict,
    x: int,
    y: int,
    width: int,
    height: int,
) -> tuple[int, int, int]:
    if not style["gradient_enabled"]:
        return hex_to_rgb(style["foreground"])

    start = hex_to_rgb(style["gradient_start"])
    end = hex_to_rgb(style["gradient_end"])
    diagonal = ((x / max(width - 1, 1)) + (y / max(height - 1, 1))) / 2
    return blend(start, end, diagonal)


def _draw_module(
    draw: ImageDraw.ImageDraw,
    shape: str,
    bounds: tuple[float, float, float, float],
    color: tuple[int, int, int],
) -> None:
    x1, y1, x2, y2 = bounds
    if shape == "circle":
        draw.ellipse(bounds, fill=color)
        return
    if shape == "diamond":
        cx = (x1 + x2) / 2
        cy = (y1 + y2) / 2
        draw.polygon(((cx, y1), (x2, cy), (cx, y2), (x1, cy)), fill=color)
        return
    if shape == "rounded":
        radius = max(1, int((x2 - x1) * 0.28))
        draw.rounded_rectangle(bounds, radius=radius, fill=color)
        return
    draw.rectangle(bounds, fill=color)


def _draw_finder_eye(
    draw: ImageDraw.ImageDraw,
    left: float,
    top: float,
    module_px: float,
    style: dict,
    color: tuple[int, int, int],
) -> None:
    eye_shape = style["eye_shape"]
    outer = (left, top, left + module_px * 7, top + module_px * 7)
    middle = (left + module_px, top + module_px, left + module_px * 6, top + module_px * 6)
    inner = (left + module_px * 2, top + module_px * 2, left + module_px * 5, top + module_px * 5)
    bg = hex_to_rgb(style["background"])

    if eye_shape == "circle":
        draw.ellipse(outer, fill=color)
        draw.ellipse(middle, fill=bg)
        draw.ellipse(inner, fill=color)
    elif eye_shape == "rounded":
        radius_outer = max(3, int(module_px * 1.6))
        radius_inner = max(2, int(module_px * 0.9))
        draw.rounded_rectangle(outer, radius=radius_outer, fill=color)
        draw.rounded_rectangle(middle, radius=radius_outer, fill=bg)
        draw.rounded_rectangle(inner, radius=radius_inner, fill=color)
    else:
        draw.rectangle(outer, fill=color)
        draw.rectangle(middle, fill=bg)
        draw.rectangle(inner, fill=color)


def render_qr(data: str, style: dict, image_size: int = 900) -> Image.Image:
    matrix = generate_matrix(data)
    count = len(matrix)
    padding_modules = float(style["padding_modules"])
    module_area = image_size / (count + padding_modules * 2)
    qr_offset = module_area * padding_modules
    scale = max(0.55, min(1.0, float(style["module_scale"])))
    module_size = module_area * scale
    module_inset = (module_area - module_size) / 2

    bg = hex_to_rgb(style["background"])
    image = Image.new("RGB", (image_size, image_size), bg)
    draw = ImageDraw.Draw(image)
    _draw_background_pattern(draw, image_size, bg, style["background_pattern"])

    for y, row in enumerate(matrix):
        for x, filled in enumerate(row):
            if not filled or is_in_finder(x, y, count):
                continue
            left = qr_offset + x * module_area + module_inset
            top = qr_offset + y * module_area + module_inset
            color = _module_color(style, x, y, count, count)
            _draw_module(draw, style["module_shape"], (left, top, left + module_size, top + module_size), color)

    finder_positions = ((0, 0), (count - 7, 0), (0, count - 7))
    for finder_left, finder_top in finder_positions:
        left = qr_offset + finder_left * module_area
        top = qr_offset + finder_top * module_area
        finder_color = _module_color(style, finder_left + 3, finder_top + 3, count, count)
        _draw_finder_eye(draw, left, top, module_area, style, finder_color)

    return image


def list_background_patterns() -> Iterable[str]:
    return ("none", "dots", "grid", "diagonal", "waves")


def list_module_shapes() -> Iterable[str]:
    return ("square", "rounded", "circle", "diamond")


def list_eye_shapes() -> Iterable[str]:
    return ("square", "rounded", "circle")
