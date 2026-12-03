"""Backend 2D senza dipendenze da FreeCAD.

Il backend espone il sottoinsieme di App/Part/Draft usato dal generatore
esistente e trasforma le primitive ricevute in una Scene.
"""

from __future__ import annotations

import sys
import types
from dataclasses import dataclass

from scene import Circle, Line, Polyline, Rectangle, Scene, Style, Text


class Vector:
    def __init__(self, x=0.0, y=0.0, z=0.0):
        self.x, self.y, self.z = float(x), float(y), float(z)

    def __add__(self, other):
        return Vector(self.x + other.x, self.y + other.y, self.z + other.z)

    def __sub__(self, other):
        return Vector(self.x - other.x, self.y - other.y, self.z - other.z)

    def __mul__(self, value):
        return Vector(self.x * value, self.y * value, self.z * value)

    __rmul__ = __mul__

    @property
    def Length(self):
        return (self.x**2 + self.y**2 + self.z**2) ** 0.5

    def normalize(self):
        length = self.Length
        if length:
            self.x /= length
            self.y /= length
            self.z /= length


class Shape:
    def __init__(self, kind="empty", data=None):
        self.kind = kind
        self.data = data
        self.isNull = lambda: False

    @property
    def BoundBox(self):
        points = []
        if self.kind == "line":
            points = self.data
        elif self.kind == "circle":
            center, radius = self.data
            return BoundBox(
                center.x - radius, center.y - radius,
                center.x + radius, center.y + radius
            )
        elif self.kind == "box":
            origin, width, height = self.data
            return BoundBox(origin.x, origin.y, origin.x + width, origin.y + height)
        if points:
            return BoundBox(
                min(point.x for point in points),
                min(point.y for point in points),
                max(point.x for point in points),
                max(point.y for point in points),
            )
        return BoundBox(0, 0, 0, 0)


@dataclass
class BoundBox:
    XMin: float
    YMin: float
    XMax: float
    YMax: float

    @property
    def Center(self):
        return Vector((self.XMin + self.XMax) / 2, (self.YMin + self.YMax) / 2)


class BSplineCurve:
    def __init__(self):
        self.points = []

    def interpolate(self, Points):
        self.points = list(Points)

    def toShape(self):
        return Shape("polyline", self.points)


class FakeObject:
    def __init__(self, name, type_name):
        self.Name = name
        self.Label = name
        self.TypeId = type_name
        self.Shape = Shape()
        self.ViewObject = types.SimpleNamespace(
            LineColor=(0.0, 0.0, 0.0),
            ShapeColor=(0.0, 0.0, 0.0),
            LineWidth=1.0,
            Visibility=True,
        )

    def addProperty(self, *_args):
        return None


class FakeGroup(FakeObject):
    def __init__(self, name, type_name):
        super().__init__(name, type_name)
        self.objects = []

    def addObject(self, obj):
        self.objects.append(obj)


class FakeDocument:
    Name = "MeridianaStandalone"

    def __init__(self, scene):
        self.scene = scene
        self.Objects = []
        self._groups = {}

    def addObject(self, type_name, name):
        obj = FakeGroup(name, type_name) if "Group" in type_name else FakeObject(name, type_name)
        self.Objects.append(obj)
        self._groups[name] = obj
        return obj

    def recompute(self):
        return None


class PartModule(types.ModuleType):
    def makeLine(self, p1, p2):
        return Shape("line", (p1, p2))

    def makeCompound(self, shapes):
        return Shape("compound", shapes)

    def makeBox(self, width, height, _depth, origin):
        return Shape("box", (origin, width, height))

    def makeCylinder(self, radius, _height, base, _direction):
        return Shape("circle", (base, radius))

    def makeSphere(self, radius, center):
        return Shape("circle", (center, radius))

    def makeCircle(self, radius, center, _normal):
        return Shape("circle", (center, radius))

    def Wire(self, shape):
        return shape

    def Face(self, shape):
        return shape

    def BSplineCurve(self):
        return BSplineCurve()


def _install_modules(scene):
    current_document = FakeDocument(scene)

    app = types.ModuleType("FreeCAD")
    app.Vector = Vector
    app.ActiveDocument = current_document
    app.newDocument = lambda _name: current_document
    app.ParamGet = lambda _path: types.SimpleNamespace(
        GetInt=lambda _name, default=0: default,
        SetInt=lambda _name, _value: None,
    )
    gui = types.SimpleNamespace(
        activeDocument=lambda: types.SimpleNamespace(
            activeView=lambda: types.SimpleNamespace(
                viewTop=lambda: None,
                viewAxonometric=lambda: None,
                fitAll=lambda: None,
            )
        )
    )
    part = PartModule("Part")

    draft = types.ModuleType("Draft")

    def make_text(values, position):
        obj = FakeObject("Text", "DraftText")
        obj.Text = list(values)
        obj.Position = position
        obj.ViewObject.FontSize = 12.0
        obj.ViewObject.TextColor = (0.05, 0.05, 0.05)
        current_document.Objects.append(obj)
        return obj

    draft.make_text = make_text
    sys.modules["FreeCAD"] = app
    sys.modules["Part"] = part
    sys.modules["Draft"] = draft
    return current_document, gui


def _style(obj):
    color = getattr(obj.ViewObject, "LineColor", (0.0, 0.0, 0.0))
    width = float(getattr(obj.ViewObject, "LineWidth", 1.0))
    dash = None
    return Style(color=color, width=width, dash=dash)


def _layer(obj):
    label = getattr(obj, "Label", "")
    if "Ora" in label:
        return "Linee orarie"
    if "Lemniscata" in label:
        return "Lemniscate orarie"
    if "Calendario" in label:
        return "Curve calendariali"
    if "Punto" in label or "Gnomone" in label:
        return "Riferimenti"
    if "Text" in getattr(obj, "TypeId", ""):
        return "Testi"
    return "Quadrante"


def _capture_object(scene, obj):
    style = _style(obj)
    layer = _layer(obj)
    shape = obj.Shape

    if shape.kind == "line":
        p1, p2 = shape.data
        scene.add(Line(layer, style, p1.x, p1.y, p2.x, p2.y))
    elif shape.kind == "compound":
        for child in shape.data:
            child_object = FakeObject(obj.Name, obj.TypeId)
            child_object.Label = obj.Label
            child_object.Shape = child
            child_object.ViewObject = obj.ViewObject
            _capture_object(scene, child_object)
    elif shape.kind == "polyline":
        scene.add(Polyline(layer, style, [(p.x, p.y) for p in shape.data]))
    elif shape.kind == "circle":
        center, radius = shape.data
        scene.add(Circle(layer, style, center.x, center.y, radius, style.color))
    elif shape.kind == "box":
        origin, width, height = shape.data
        fill = getattr(obj.ViewObject, "ShapeColor", style.color)
        scene.add(Rectangle(layer, style, origin.x, origin.y, width, height, fill))
    elif hasattr(obj, "Text"):
        position = obj.Position
        text = "\n".join(str(value) for value in obj.Text)
        scene.add(Text(
            "Testi",
            Style(getattr(obj.ViewObject, "TextColor", style.color), 0.0),
            text,
            position.x,
            position.y,
            float(getattr(obj.ViewObject, "FontSize", 12.0)),
        ))


def generate_scene(**changes):
    """Genera una Scene usando la logica matematica esistente."""
    from parametri import PARAMETRI, PROFILO_ATTIVO, get_parametri

    if "profilo" not in changes and PROFILO_ATTIVO:
        changes["profilo"] = PROFILO_ATTIVO

    params = get_parametri(**changes)
    scene = Scene(params["larghezza"], params["altezza"])
    document, gui = _install_modules(scene)

    import meridiana

    meridiana.App = sys.modules["FreeCAD"]
    meridiana.Part = sys.modules["Part"]
    meridiana.Gui = gui
    disabled = dict(changes)
    if any(
        key not in PARAMETRI and key != "profilo"
        for key in changes
    ):
        disabled["pdf"] = dict(
            disabled.get("pdf", {}),
            esporta_scala_1_1=False,
        )
        disabled["svg"] = dict(
            disabled.get("svg", {}),
            esporta_scala_1_1=False,
        )
        disabled["output"] = dict(
            disabled.get("output", {}),
            gnomone=False,
        )
    else:
        disabled.update(
            esporta_pdf_scala_1_1=False,
            esporta_svg_scala_1_1=False,
            crea_gnomone=False,
        )
    meridiana.crea(**disabled)

    for obj in document.Objects:
        _capture_object(scene, obj)
    return scene, params
