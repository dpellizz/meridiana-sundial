"""Anteprima interattiva opzionale con PySide6."""

from __future__ import annotations

import json
import sys
import traceback
from copy import deepcopy

from renderer_svg import export_svg
from scene import Circle, Line, Polyline, Rectangle, Text
from specchietto import esporta_pdf_con_specchietto
from standalone_backend import generate_scene


PARAMETRI_ANTEPRIMA = {
    "luogo": {
        "latitudine": None,
        "longitudine": None,
    },
    "quadrante": {
        "inclinazione": None,
        "declinazione": None,
        "larghezza": None,
        "altezza": None,
    },
    "gnomone": {
        "altezza_gnomone": None,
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
        "lemniscate_15_minuti": None,
        "lemniscate_5_minuti": None,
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

    decimal_locale = QtCore.QLocale(
        QtCore.QLocale.Language.Italian, QtCore.QLocale.Country.Italy
    )
    decimal_locale.setNumberOptions(
        QtCore.QLocale.NumberOption.OmitGroupSeparator
    )

    class Preview(QtWidgets.QWidget):
        def __init__(self):
            super().__init__()
            self.scene = None
            self.zoom = 1.0
            self.setMinimumSize(800, 600)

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
                    if item.fill:
                        painter.setBrush(QtGui.QBrush(
                            QtGui.QColor.fromRgbF(*item.fill)
                        ))
                    else:
                        painter.setBrush(QtCore.Qt.NoBrush)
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
            profile_layout = QtWidgets.QHBoxLayout()
            profile_layout.addWidget(QtWidgets.QLabel("Profilo:"))
            self.profile_combo = QtWidgets.QComboBox()
            self.profile_combo.addItem("Configurazione generale", None)
            for profile_name in PROFILI:
                self.profile_combo.addItem(profile_name, profile_name)
            active_profile_index = self.profile_combo.findData(PROFILO_ATTIVO)
            if active_profile_index >= 0:
                self.profile_combo.setCurrentIndex(active_profile_index)
            profile_layout.addWidget(self.profile_combo, 1)
            controls_layout.addLayout(profile_layout)
            self.parameters_container = QtWidgets.QWidget()
            self.parameters_layout = QtWidgets.QVBoxLayout(
                self.parameters_container
            )
            self.parameters_layout.setContentsMargins(0, 0, 0, 0)
            controls_layout.addWidget(self.parameters_container)

            scroll = QtWidgets.QScrollArea()
            scroll.setWidgetResizable(True)
            scroll.setMinimumWidth(390)
            scroll.setWidget(controls)

            self.error_details = QtWidgets.QPlainTextEdit()
            self.error_details.setReadOnly(True)
            self.error_details.setMaximumHeight(180)
            self.error_details.hide()
            svg_button = QtWidgets.QPushButton("Esporta SVG")
            pdf_button = QtWidgets.QPushButton("Esporta PDF")
            svg_button.clicked.connect(self.export_svg)
            pdf_button.clicked.connect(self.export_pdf)
            self.profile_combo.currentIndexChanged.connect(
                self.profile_changed
            )
            self.load_defaults()
            controls_layout.addWidget(self.error_details)
            controls_layout.addWidget(svg_button)
            controls_layout.addWidget(pdf_button)
            controls_layout.addStretch()
            layout.addWidget(scroll)
            layout.addWidget(self.preview, 1)
            self.setCentralWidget(panel)
            self.resize(1100, 700)

        def _make_table_field(self, path, value):
            is_curve_table = path[-2:] == ("curve_calendariali", "definizioni")
            headers = (
                ["Etichetta", "Mese", "Giorno", "Declinazione"]
                if is_curve_table
                else ["Mese", "Giorno", "Ora", "Minuti"]
            )
            table = QtWidgets.QTableWidget(0, len(headers))
            table.setHorizontalHeaderLabels(headers)
            table.setMinimumHeight(120)
            table.setAlternatingRowColors(True)
            table.horizontalHeader().setStretchLastSection(True)

            def add_row(row):
                row_index = table.rowCount()
                table.insertRow(row_index)
                for column, cell_value in enumerate(row):
                    if (
                        is_curve_table
                        and column == 3
                        and cell_value is None
                    ):
                        cell_value = "automatica"
                    item = QtWidgets.QTableWidgetItem(
                        "" if cell_value is None else str(cell_value)
                    )
                    table.setItem(row_index, column, item)

            for row in value:
                if is_curve_table:
                    row = (
                        row["etichetta"],
                        row["mese"],
                        row["giorno"],
                        row["declinazione"],
                    )
                add_row(row)

            buttons = QtWidgets.QWidget()
            buttons_layout = QtWidgets.QHBoxLayout(buttons)
            buttons_layout.setContentsMargins(0, 0, 0, 0)
            add_button = QtWidgets.QPushButton("Aggiungi")
            remove_button = QtWidgets.QPushButton("Elimina")
            buttons_layout.addWidget(add_button)
            buttons_layout.addWidget(remove_button)
            buttons_layout.addStretch()

            def add_default_row():
                add_row(
                    ("", 1, 1, 0.0)
                    if is_curve_table
                    else (1, 1, 12, 0)
                )
                self.schedule_refresh()

            def remove_selected_rows():
                rows = sorted(
                    {index.row() for index in table.selectedIndexes()},
                    reverse=True,
                )
                for row_index in rows:
                    table.removeRow(row_index)
                if rows:
                    self.schedule_refresh()

            add_button.clicked.connect(add_default_row)
            remove_button.clicked.connect(remove_selected_rows)
            table.itemChanged.connect(self.schedule_refresh)

            container = QtWidgets.QWidget()
            container_layout = QtWidgets.QVBoxLayout(container)
            container_layout.setContentsMargins(0, 0, 0, 0)
            container_layout.addWidget(table)
            container_layout.addWidget(buttons)
            container.table = table
            container.is_curve_table = is_curve_table
            return container

        def _make_field(self, path, value):
            if path[-2:] in (
                ("punti_data", "istanti"),
                ("curve_calendariali", "definizioni"),
            ):
                field = self._make_table_field(path, value)
                self.fields[path] = field
                return field
            elif path == ("lemniscate", "passo_minuti"):
                field = QtWidgets.QComboBox()
                steps = (
                    (60, "60 minuti"),
                    (30, "30 minuti"),
                    (15, "15 minuti"),
                    (5, "5 minuti"),
                )
                for minutes, label in steps:
                    field.addItem(label, minutes)
                field.setCurrentIndex(field.findData(value))
                field.currentIndexChanged.connect(self.schedule_refresh)
            elif path == ("lemniscate", "periodo"):
                field = QtWidgets.QComboBox()
                periods = (
                    ("Anno intero", "anno_intero"),
                    (
                        "Dal solstizio invernale a quello estivo",
                        "solstizio_invernale_estivo",
                    ),
                    (
                        "Dal solstizio estivo a quello invernale",
                        "solstizio_estivo_invernale",
                    ),
                )
                for label, period in periods:
                    field.addItem(label, period)
                field.setCurrentIndex(field.findData(value))
                field.currentIndexChanged.connect(self.schedule_refresh)
            elif path == ("tempo", "riferimento_orario"):
                field = QtWidgets.QComboBox()
                references = (
                    ("Ora solare media locale", "solare_medio_locale"),
                    ("CET - ora solare dell'Europa centrale", "CET"),
                    ("CEST - ora legale dell'Europa centrale", "CEST"),
                )
                for label, reference in references:
                    field.addItem(label, reference)
                field.setCurrentIndex(field.findData(value))
                field.currentIndexChanged.connect(self.schedule_refresh)
            elif isinstance(value, bool):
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
                integer_quadrant_fields = {
                    "larghezza",
                    "altezza",
                }
                inclinazione_field = path in (
                    ("quadrante", "inclinazione"),
                    ("quadrante", "declinazione"),
                )
                percentage_field = path in (
                    ("gnomone", "posizione_punta", "posizione_x"),
                    ("gnomone", "posizione_punta", "posizione_y"),
                )
                if percentage_field:
                    field = QtWidgets.QSpinBox()
                    field.setRange(0, 100)
                    field.setSuffix(" %")
                    field.setValue(round(value * 100))
                    field.setProperty("percentage_value", True)
                elif not inclinazione_field and (
                    isinstance(value, int)
                    or (
                        path[0] == "quadrante"
                        and path[-1] in integer_quadrant_fields
                    )
                    or path in (
                        ("lemniscate", "ora"),
                        ("tempo", "meridiano_centrale_fuso"),
                    )
                ):
                    field = QtWidgets.QSpinBox()
                    field.setRange(-1000000, 1000000)
                    if path == ("lemniscate", "ora"):
                        field.setRange(0, 24)
                else:
                    field = QtWidgets.QDoubleSpinBox()
                    field.setRange(-1000000.0, 1000000.0)
                    decimals = (
                        2
                        if (
                            path[0] == "gnomone"
                            or path[0] == "stile"
                            or path == ("punti_data", "diametro")
                            or inclinazione_field
                        )
                        else 6
                    )
                    field.setDecimals(decimals)
                    field.setLocale(decimal_locale)
                    if inclinazione_field:
                        field.setSingleStep(0.1)
                if not percentage_field:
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

        def _clear_parameters(self):
            self.fields.clear()
            while self.parameters_layout.count():
                item = self.parameters_layout.takeAt(0)
                if item.widget() is not None:
                    item.widget().deleteLater()
                elif item.layout() is not None:
                    while item.layout().count():
                        child = item.layout().takeAt(0)
                        if child.widget() is not None:
                            child.widget().deleteLater()

        def profile_changed(self, _index):
            self.load_defaults()

        def load_defaults(self):
            self._clear_parameters()
            defaults = deepcopy(CONFIGURAZIONE)
            profile_name = self.profile_combo.currentData()
            if profile_name:
                defaults = _unisci_configurazione(
                    defaults, PROFILI[profile_name]
                )
            defaults = _filtra_configurazione(
                defaults, PARAMETRI_ANTEPRIMA
            )
            self._add_parameters(self.parameters_layout, defaults)
            self.refresh()

        def _field_value(self, field):
            if hasattr(field, "table"):
                rows = []
                for row_index in range(field.table.rowCount()):
                    row = []
                    for column in range(field.table.columnCount()):
                        item = field.table.item(row_index, column)
                        text = item.text().strip() if item else ""
                        if column == 0 and field.is_curve_table:
                            row.append(text)
                        elif (
                            field.is_curve_table
                            and column == 3
                            and text.lower() in ("", "auto", "automatica")
                        ):
                            row.append(None)
                        else:
                            try:
                                row.append(json.loads(text))
                            except json.JSONDecodeError:
                                row.append(text)
                    rows.append(tuple(row))
                if field.is_curve_table:
                    return [
                        {
                            "etichetta": row[0],
                            "mese": row[1],
                            "giorno": row[2],
                            "declinazione": row[3],
                        }
                        for row in rows
                    ]
                return rows
            if isinstance(field, QtWidgets.QCheckBox):
                return field.isChecked()
            if isinstance(field, QtWidgets.QPushButton):
                return list(field.property("color_value"))
            if isinstance(field, QtWidgets.QComboBox):
                return field.currentData()
            if isinstance(field, (QtWidgets.QSpinBox, QtWidgets.QDoubleSpinBox)):
                if field.property("percentage_value"):
                    return field.value() / 100.0
                return field.value()
            text = field.text()
            if isinstance(field, QtWidgets.QLineEdit):
                try:
                    return json.loads(text)
                except json.JSONDecodeError:
                    return text
            return text

        def values(self):
            values = {"profilo": self.profile_combo.currentData()}
            for path, field in self.fields.items():
                current = values
                for key in path[:-1]:
                    current = current.setdefault(key, {})
                current[path[-1]] = self._field_value(field)
            return values

        def schedule_refresh(self):
            self.timer.start()

        def _set_status(self, message):
            self.statusBar().showMessage(message)

        def refresh(self):
            try:
                scene, _params = generate_scene(**self.values())
                self.preview.set_scene(scene)
            except (ValueError, OSError, RuntimeError) as error:
                self._show_error(error, expected=True)
            except Exception as error:
                self._show_error(error, expected=False)
            else:
                self.error_details.hide()
                self._set_status("Anteprima aggiornata")

        def _show_error(self, error, expected):
            if expected:
                self.error_details.hide()
                self._set_status("Errore: %s" % error)
                return
            details = "".join(traceback.format_exception(error))
            print(details, file=sys.stderr)
            self.error_details.setPlainText(details)
            self.error_details.show()
            self._set_status(
                "Errore imprevisto (%s): %s"
                % (type(error).__name__, error)
            )

        def export_svg(self):
            path, _ = QtWidgets.QFileDialog.getSaveFileName(
                self, "Esporta SVG", "meridiana.svg", "SVG (*.svg)"
            )
            if not path or self.preview.scene is None:
                return
            export_svg(self.preview.scene, path)
            self._set_status("SVG salvato: %s" % path)

        def export_pdf(self):
            path, _ = QtWidgets.QFileDialog.getSaveFileName(
                self, "Esporta PDF", "meridiana.pdf", "PDF (*.pdf)"
            )
            if not path or self.preview.scene is None:
                return
            params = generate_scene(**self.values())[1]
            esporta_pdf_con_specchietto(self.preview.scene, params, path)
            self._set_status("PDF salvato: %s" % path)

    app = QtWidgets.QApplication.instance() or QtWidgets.QApplication(sys.argv)
    window = Window()
    window.show()
    return app.exec()


if __name__ == "__main__":
    raise SystemExit(main())
