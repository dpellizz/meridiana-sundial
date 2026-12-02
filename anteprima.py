"""Anteprima interattiva opzionale con PySide6."""

from __future__ import annotations

import json
import sys
from copy import deepcopy

from renderer_pdf import export_pdf
from renderer_svg import export_svg
from scene import Circle, Line, Polyline, Rectangle, Text
from standalone_backend import generate_scene


PARAMETRI_ANTEPRIMA = {
    "luogo": {
        "latitudine": None,
        "longitudine": None,
    },
    "quadrante": {
        "inclinazione_nord": None,
        "inclinazione_est": None,
        "larghezza": None,
        "altezza": None,
    },
    "gnomone": {
        "altezza_gnomone": None,
        "raggio": None,
        "raggio_punti_riferimento": None,
        "angolo_limite_nodus_rettangolare": None,
        "posizione_punta": {
            "posizione_x": None,
            "posizione_y": None,
        },
    },
    "curve_calendariali": {
        "definizioni": None,
        "campioni": None,
        "oltre_illuminazione": None,
    },
    "punti_data": {
        "istanti": None,
        "diametro": None,
    },
    "lemniscate": {
        "abilitato": None,
        "per_ogni_ora_illuminata": None,
        "oltre_illuminazione": None,
        "ora": None,
        "passo_minuti": None,
        "campioni_giornalieri": None,
        "periodo": None,
    },
    "tempo": {
        "anno": None,
        "riferimento_orario": None,
        "meridiano_centrale_fuso": None,
    },
    "output": {
        "linee_orarie": None,
        "piastra": None,
        "gnomone": None,
        "riferimento_gnomone": None,
    },
    "etichette": {
        "descrittive": None,
        "linee_orarie": None,
        "curve_calendariali": None,
    },
    "stile": {
        "spessore_linee": None,
        "spessore_riferimento_gnomone": None,
        "spessore_linee_orarie": None,
        "linee_orarie_tratteggiate": None,
        "limita_linee_orarie_ai_solstizi": None,
        "tratto_linee_orarie": None,
        "spazio_linee_orarie": None,
        "spessore_lemniscate": None,
        "margine_etichette": None,
        "dimensione_testo": None,
        "dimensione_titolo": None,
    },
    "colori": {
        "piastra": None,
        "linee_orarie": None,
        "mezzogiorno": None,
        "curve_calendariali": None,
        "lemniscate": None,
        "lemniscate_mezzore": None,
        "lemniscate_5_minuti": None,
        "gnomone": None,
    },
}


def _filtra_configurazione(configurazione, schema):
    filtrata = {}
    for key, sotto_schema in schema.items():
        valore = configurazione[key]
        filtrata[key] = (
            _filtra_configurazione(valore, sotto_schema)
            if isinstance(sotto_schema, dict)
            else valore
        )
    return filtrata


def main():
    try:
        from PySide6 import QtCore, QtGui, QtWidgets
    except ImportError as error:
        raise RuntimeError(
            "L'anteprima richiede PySide6. Installare il pacchetto con "
            "'python -m pip install PySide6'."
        ) from error

    from parametri import (
        CONFIGURAZIONE,
        PROFILI,
        PROFILO_ATTIVO,
        _unisci_configurazione,
    )

    class Preview(QtWidgets.QWidget):
        def __init__(self):
            super().__init__()
            self.scene = None
            self.zoom = 1.0
            self.setMinimumSize(500, 500)

        def set_scene(self, scene):
            self.scene = scene
            self.zoom = 1.0
            self.update()

        def wheelEvent(self, event):
            self.zoom *= 1.15 if event.angleDelta().y() > 0 else 1 / 1.15
            self.zoom = max(0.1, min(self.zoom, 20.0))
            self.update()

        def paintEvent(self, _event):
            painter = QtGui.QPainter(self)
            painter.setRenderHint(QtGui.QPainter.Antialiasing)
            painter.fillRect(self.rect(), QtGui.QColor("white"))
            if self.scene is None:
                return

            margin = 20.0
            scale = min(
                (self.width() - 2 * margin) / self.scene.width,
                (self.height() - 2 * margin) / self.scene.height,
            ) * self.zoom
            origin_x = (self.width() - self.scene.width * scale) / 2
            origin_y = (self.height() - self.scene.height * scale) / 2

            def point(x, y):
                return QtCore.QPointF(
                    origin_x + x * scale,
                    origin_y + (self.scene.height - y) * scale,
                )

            for item in self.scene.items:
                color = QtGui.QColor.fromRgbF(*item.style.color)
                pen = QtGui.QPen(color, max(0.5, item.style.width * scale))
                painter.setPen(pen)
                if isinstance(item, Line):
                    painter.drawLine(point(item.x1, item.y1), point(item.x2, item.y2))
                elif isinstance(item, Polyline):
                    painter.drawPolyline(
                        QtGui.QPolygonF([point(x, y) for x, y in item.points])
                    )
                elif isinstance(item, Circle):
                    center = point(item.x, item.y)
                    radius = item.radius * scale
                    painter.drawEllipse(center, radius, radius)
                elif isinstance(item, Rectangle):
                    top_left = point(item.x, item.y + item.height)
                    painter.drawRect(QtCore.QRectF(
                        top_left.x(), top_left.y(),
                        item.width * scale, item.height * scale
                    ))
                elif isinstance(item, Text):
                    font = painter.font()
                    font.setPointSizeF(max(1.0, item.size * scale * 72 / 25.4))
                    painter.setFont(font)
                    painter.drawText(point(item.x, item.y), item.value)

    class Window(QtWidgets.QMainWindow):
        def __init__(self):
            super().__init__()
            self.setWindowTitle("Meridiana - anteprima")
            self.preview = Preview()
            self.timer = QtCore.QTimer(self)
            self.timer.setSingleShot(True)
            self.timer.setInterval(250)
            self.timer.timeout.connect(self.refresh)
            self.fields = {}

            panel = QtWidgets.QWidget()
            layout = QtWidgets.QHBoxLayout(panel)
            controls = QtWidgets.QWidget()
            controls_layout = QtWidgets.QVBoxLayout(controls)
            controls_layout.setContentsMargins(0, 0, 0, 0)
            self.controls_layout = controls_layout

            scroll = QtWidgets.QScrollArea()
            scroll.setWidgetResizable(True)
            scroll.setMinimumWidth(390)
            scroll.setWidget(controls)

            self.status = QtWidgets.QLabel()
            self.status.setWordWrap(True)
            svg_button = QtWidgets.QPushButton("Esporta SVG")
            pdf_button = QtWidgets.QPushButton("Esporta PDF")
            svg_button.clicked.connect(self.export_svg)
            pdf_button.clicked.connect(self.export_pdf)
            self.load_defaults()
            controls_layout.addWidget(self.status)
            controls_layout.addWidget(svg_button)
            controls_layout.addWidget(pdf_button)
            controls_layout.addStretch()
            layout.addWidget(scroll)
            layout.addWidget(self.preview, 1)
            self.setCentralWidget(panel)
            self.resize(1100, 700)

        def _make_field(self, path, value):
            if isinstance(value, bool):
                field = QtWidgets.QCheckBox()
                field.setChecked(value)
                field.stateChanged.connect(self.schedule_refresh)
            elif (
                path[0] == "colori"
                and isinstance(value, (list, tuple))
                and len(value) == 3
            ):
                field = QtWidgets.QPushButton()
                field.setProperty("color_value", tuple(value))
                field.clicked.connect(
                    lambda _checked=False, button=field:
                    self._choose_color(button)
                )
                self._update_color_button(field)
            elif isinstance(value, (int, float)) and not isinstance(value, bool):
                if isinstance(value, int):
                    field = QtWidgets.QSpinBox()
                    field.setRange(-1000000, 1000000)
                else:
                    field = QtWidgets.QDoubleSpinBox()
                    field.setRange(-1000000.0, 1000000.0)
                    field.setDecimals(6)
                field.setValue(value)
                field.valueChanged.connect(self.schedule_refresh)
            elif isinstance(value, str):
                field = QtWidgets.QLineEdit(value)
                field.textChanged.connect(self.schedule_refresh)
            else:
                field = QtWidgets.QLineEdit(json.dumps(value, ensure_ascii=False))
                field.setToolTip(
                    "Valore JSON: usare null per None e liste per tuple."
                )
                field.textChanged.connect(self.schedule_refresh)

            self.fields[path] = field
            return field

        def _update_color_button(self, field):
            red, green, blue = field.property("color_value")
            color = QtGui.QColor.fromRgbF(red, green, blue)
            field.setText(color.name().upper())
            field.setStyleSheet(
                "QPushButton { background-color: %s; }" % color.name()
            )

        def _choose_color(self, field):
            red, green, blue = field.property("color_value")
            initial = QtGui.QColor.fromRgbF(red, green, blue)
            color = QtWidgets.QColorDialog.getColor(
                initial, self, "Scegli colore"
            )
            if color.isValid():
                field.setProperty(
                    "color_value",
                    (
                        color.redF(),
                        color.greenF(),
                        color.blueF(),
                    ),
                )
                self._update_color_button(field)
                self.schedule_refresh()

        def _add_parameters(self, parent_layout, values, path=()):
            form = QtWidgets.QFormLayout()
            form.setFieldGrowthPolicy(
                QtWidgets.QFormLayout.ExpandingFieldsGrow
            )
            parent_layout.addLayout(form)
            for key, value in values.items():
                current_path = path + (key,)
                label = key.replace("_", " ").capitalize()
                if isinstance(value, dict):
                    group = QtWidgets.QGroupBox(label)
                    group_layout = QtWidgets.QVBoxLayout(group)
                    self._add_parameters(
                        group_layout, value, current_path
                    )
                    parent_layout.addWidget(group)
                else:
                    form.addRow(
                        label,
                        self._make_field(current_path, value),
                    )

        def load_defaults(self):
            defaults = deepcopy(CONFIGURAZIONE)
            if PROFILO_ATTIVO:
                defaults = _unisci_configurazione(
                    defaults, PROFILI[PROFILO_ATTIVO]
                )
            defaults = _filtra_configurazione(
                defaults, PARAMETRI_ANTEPRIMA
            )
            self._add_parameters(self.controls_layout, defaults)
            self.refresh()

        def _field_value(self, field):
            if isinstance(field, QtWidgets.QCheckBox):
                return field.isChecked()
            if isinstance(field, QtWidgets.QPushButton):
                return list(field.property("color_value"))
            if isinstance(field, (QtWidgets.QSpinBox, QtWidgets.QDoubleSpinBox)):
                return field.value()
            text = field.text()
            if isinstance(field, QtWidgets.QLineEdit):
                try:
                    return json.loads(text)
                except json.JSONDecodeError:
                    return text
            return text

        def values(self):
            values = {"profilo": PROFILO_ATTIVO}
            for path, field in self.fields.items():
                current = values
                for key in path[:-1]:
                    current = current.setdefault(key, {})
                current[path[-1]] = self._field_value(field)
            return values

        def schedule_refresh(self):
            self.timer.start()

        def refresh(self):
            try:
                scene, _params = generate_scene(**self.values())
                self.preview.set_scene(scene)
                self.status.setText("Anteprima aggiornata")
            except (ValueError, OSError, RuntimeError) as error:
                self.status.setText("Errore: %s" % error)

        def export_svg(self):
            path, _ = QtWidgets.QFileDialog.getSaveFileName(
                self, "Esporta SVG", "meridiana.svg", "SVG (*.svg)"
            )
            if not path or self.preview.scene is None:
                return
            export_svg(self.preview.scene, path)
            self.status.setText("SVG salvato: %s" % path)

        def export_pdf(self):
            path, _ = QtWidgets.QFileDialog.getSaveFileName(
                self, "Esporta PDF", "meridiana.pdf", "PDF (*.pdf)"
            )
            if not path or self.preview.scene is None:
                return
            params = generate_scene(**self.values())[1]
            export_pdf(self.preview.scene, path, params["margine_pdf"])
            self.status.setText("PDF salvato: %s" % path)

    app = QtWidgets.QApplication.instance() or QtWidgets.QApplication(sys.argv)
    window = Window()
    window.show()
    return app.exec()


if __name__ == "__main__":
    raise SystemExit(main())
