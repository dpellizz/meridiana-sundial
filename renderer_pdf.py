"""Esportazione PDF vettoriale minimale, senza dipendenze esterne."""

from scene import Circle, Line, Polyline, Rectangle, Scene, Text


def _pt(mm):
    return mm * 72.0 / 25.4


def _color(color):
    return " ".join("%.6f" % max(0, min(1, value)) for value in color)


def _escape(text):
    return text.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")


def _content(scene, margin):
    commands = ["q", "1 0 0 -1 0 %.6f cm" % _pt(scene.height + margin)]
    for item in scene.items:
        color = _color(item.style.color)
        commands.append("%s RG" % color)
        commands.append("%.6f w" % _pt(item.style.width))
        if item.style.dash:
            commands.append("[%.6f %.6f] 0 d" % tuple(_pt(value) for value in item.style.dash))
        else:
            commands.append("[] 0 d")
        if isinstance(item, Line):
            commands.append("%.6f %.6f m %.6f %.6f l S" %
                            (_pt(item.x1 + margin), _pt(item.y1 + margin),
                             _pt(item.x2 + margin), _pt(item.y2 + margin)))
        elif isinstance(item, Polyline) and len(item.points) >= 2:
            x, y = item.points[0]
            commands.append("%.6f %.6f m" % (_pt(x + margin), _pt(y + margin)))
            for x, y in item.points[1:]:
                commands.append("%.6f %.6f l" % (_pt(x + margin), _pt(y + margin)))
            commands.append("S")
        elif isinstance(item, Circle):
            x, y, radius = _pt(item.x + margin), _pt(item.y + margin), _pt(item.radius)
            k = 0.5522847498 * radius
            commands.append(
                "%.6f %.6f m %.6f %.6f %.6f %.6f %.6f %.6f c "
                "%.6f %.6f %.6f %.6f %.6f %.6f c "
                "%.6f %.6f %.6f %.6f %.6f %.6f c "
                "%.6f %.6f %.6f %.6f %.6f %.6f c S" %
                (x + radius, y, x + radius, y + k, x + k, y + radius, x, y + radius,
                 x - k, y + radius, x - radius, y + k, x - radius, y,
                 x - radius, y - k, x - k, y - radius, x, y - radius,
                 x + k, y - radius, x + radius, y - k, x + radius, y)
            )
        elif isinstance(item, Rectangle):
            commands.append("%.6f %.6f %.6f %.6f re" %
                            (_pt(item.x + margin), _pt(item.y + margin),
                             _pt(item.width), _pt(item.height)))
            if item.fill:
                commands.append("%s rg f" % _color(item.fill))
                commands.append("%s RG %.6f w S" %
                                (_color(item.style.color), _pt(item.style.width)))
            else:
                commands.append("S")
        elif isinstance(item, Text):
            commands.extend([
                "BT",
                "/F1 %.6f Tf" % _pt(item.size),
                "%.6f %.6f Td" % (_pt(item.x + margin), _pt(item.y + margin)),
                "(%s) Tj" % _escape(item.value),
                "ET",
            ])
    commands.append("Q")
    return "\n".join(commands).encode("ascii", "replace")


def export_pdf(scene: Scene, path, margin=0.0):
    width = _pt(scene.width + 2 * margin)
    height = _pt(scene.height + 2 * margin)
    stream = _content(scene, margin)
    objects = [
        b"<< /Type /Catalog /Pages 2 0 R >>",
        b"<< /Type /Pages /Kids [3 0 R] /Count 1 >>",
        ("<< /Type /Page /Parent 2 0 R /MediaBox [0 0 %.6f %.6f] "
         "/Resources << /Font << /F1 5 0 R >> >> /Contents 4 0 R >>" %
         (width, height)).encode(),
        b"<< /Length %d >>\nstream\n" % len(stream) + stream + b"\nendstream",
        b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>",
    ]
    output = bytearray(b"%PDF-1.4\n%\xe2\xe3\xcf\xd3\n")
    offsets = [0]
    for number, obj in enumerate(objects, start=1):
        offsets.append(len(output))
        output.extend(("%d 0 obj\n" % number).encode())
        output.extend(obj)
        output.extend(b"\nendobj\n")
    xref = len(output)
    output.extend(("xref\n0 %d\n0000000000 65535 f \n" % (len(objects) + 1)).encode())
    output.extend(b"".join(("%010d 00000 n \n" % offset).encode() for offset in offsets[1:]))
    output.extend(("trailer\n<< /Size %d /Root 1 0 R >>\nstartxref\n%d\n%%%%EOF\n" %
                   (len(objects) + 1, xref)).encode())
    with open(path, "wb") as file:
        file.write(output)
