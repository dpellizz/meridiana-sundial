"""Esportazione PDF vettoriale minimale, senza dipendenze esterne."""

from scene import Circle, Line, Polyline, Rectangle, Scene, Text


def _pt(mm):
    return mm * 72.0 / 25.4


def _color(color):
    return " ".join("%.6f" % max(0, min(1, value)) for value in color)


def _escape(text):
    return text.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")


def _content(scene, margin):
    commands = ["q"]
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
                commands.append("%s rg B" % _color(item.fill))
            else:
                commands.append("S")
        elif isinstance(item, Text):
            commands.extend([
                "BT",
                "/%s %.6f Tf" % ("F2" if item.bold else "F1", _pt(item.size)),
                "%.6f %.6f Td" % (_pt(item.x + margin), _pt(item.y + margin)),
                "(%s) Tj" % _escape(item.value),
                "ET",
            ])
    commands.append("Q")
    return "\n".join(commands).encode("cp1252", "replace")


def export_pdf(scene: Scene, path, margin=0.0, pagine_aggiuntive=()):
    """Scrive la scena come prima pagina, seguita dalle pagine aggiuntive."""
    pagine = [(scene, margin)] + [(extra, 0.0) for extra in pagine_aggiuntive]
    prima_pagina = 3
    font_regolare = prima_pagina + 2 * len(pagine)
    font_grassetto = font_regolare + 1
    kids = " ".join("%d 0 R" % (prima_pagina + 2 * i) for i in range(len(pagine)))
    objects = [
        b"<< /Type /Catalog /Pages 2 0 R >>",
        ("<< /Type /Pages /Kids [%s] /Count %d >>" % (kids, len(pagine))).encode(),
    ]
    for i, (pagina, pagina_margin) in enumerate(pagine):
        width = _pt(pagina.width + 2 * pagina_margin)
        height = _pt(pagina.height + 2 * pagina_margin)
        stream = _content(pagina, pagina_margin)
        objects.append(
            ("<< /Type /Page /Parent 2 0 R /MediaBox [0 0 %.6f %.6f] "
             "/Resources << /Font << /F1 %d 0 R /F2 %d 0 R >> >> /Contents %d 0 R >>" %
             (width, height, font_regolare, font_grassetto, prima_pagina + 2 * i + 1)).encode()
        )
        objects.append(b"<< /Length %d >>\nstream\n" % len(stream) + stream + b"\nendstream")
    objects.extend([
        b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica /Encoding /WinAnsiEncoding >>",
        b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica-Bold /Encoding /WinAnsiEncoding >>",
    ])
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
