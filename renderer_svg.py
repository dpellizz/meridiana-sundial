"""Esportazione SVG vettoriale della Scene."""

from html import escape
from scene import Circle, Line, Polyline, Rectangle, Scene, Text


def _color(color):
    return "#%02x%02x%02x" % tuple(round(max(0, min(1, value)) * 255) for value in color)


def _y(scene, value):
    return scene.height - value


def export_svg(scene: Scene, path):
    lines = [
        '<?xml version="1.0" encoding="UTF-8"?>',
        '<svg xmlns="http://www.w3.org/2000/svg" '
        'width="%.6fmm" height="%.6fmm" viewBox="0 0 %.6f %.6f">' %
        (scene.width, scene.height, scene.width, scene.height),
    ]
    for item in scene.items:
        color = _color(item.style.color)
        width = "%.6f" % item.style.width
        dash = ""
        if item.style.dash:
            dash = ' stroke-dasharray="%.6f %.6f"' % item.style.dash
        if isinstance(item, Line):
            lines.append(
                '<line x1="%.6f" y1="%.6f" x2="%.6f" y2="%.6f" '
                'stroke="%s" stroke-width="%s"%s fill="none"/>' %
                (item.x1, _y(scene, item.y1), item.x2, _y(scene, item.y2),
                 color, width, dash)
            )
        elif isinstance(item, Polyline):
            points = " ".join("%.6f,%.6f" % (x, _y(scene, y)) for x, y in item.points)
            lines.append(
                '<polyline points="%s" stroke="%s" stroke-width="%s"%s fill="none"/>' %
                (points, color, width, dash)
            )
        elif isinstance(item, Circle):
            fill = _color(item.fill) if item.fill else "none"
            lines.append(
                '<circle cx="%.6f" cy="%.6f" r="%.6f" stroke="%s" '
                'stroke-width="%s" fill="%s"/>' %
                (item.x, _y(scene, item.y), item.radius, color, width, fill)
            )
        elif isinstance(item, Rectangle):
            fill = _color(item.fill) if item.fill else "none"
            lines.append(
                '<rect x="%.6f" y="%.6f" width="%.6f" height="%.6f" '
                'stroke="%s" stroke-width="%s" fill="%s"/>' %
                (item.x, _y(scene, item.y + item.height), item.width, item.height,
                 color, width, fill)
            )
        elif isinstance(item, Text):
            lines.append(
                '<text x="%.6f" y="%.6f" font-size="%.6f" '
                'fill="%s">%s</text>' %
                (item.x, _y(scene, item.y), item.size, color, escape(item.value))
            )
    lines.append("</svg>")
    with open(path, "w", encoding="utf-8") as output:
        output.write("\n".join(lines) + "\n")
