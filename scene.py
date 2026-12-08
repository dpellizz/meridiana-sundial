"""Primitive grafiche indipendenti da FreeCAD."""

from dataclasses import dataclass, field
from typing import Optional, Sequence


Color = tuple[float, float, float]


@dataclass(frozen=True)
class Style:
    color: Color = (0.0, 0.0, 0.0)
    width: float = 1.0
    dash: Optional[tuple[float, float]] = None


@dataclass
class Item:
    layer: str
    style: Style


@dataclass
class Line(Item):
    x1: float = 0.0
    y1: float = 0.0
    x2: float = 0.0
    y2: float = 0.0


@dataclass
class Polyline(Item):
    points: list[tuple[float, float]] = field(default_factory=list)


@dataclass
class Circle(Item):
    x: float = 0.0
    y: float = 0.0
    radius: float = 0.0
    fill: Optional[Color] = None


@dataclass
class Rectangle(Item):
    x: float = 0.0
    y: float = 0.0
    width: float = 0.0
    height: float = 0.0
    fill: Optional[Color] = None


@dataclass
class Text(Item):
    value: str = ""
    x: float = 0.0
    y: float = 0.0
    size: float = 12.0
    bold: bool = False


class Scene:
    def __init__(self, width: float, height: float):
        self.width = width
        self.height = height
        self.items: list[Item] = []

    def add(self, item: Item) -> Item:
        self.items.append(item)
        return item

    def lines(self, layer: str) -> list[Line]:
        return [item for item in self.items if isinstance(item, Line) and item.layer == layer]

    def polylines(self, layer: str) -> list[Polyline]:
        return [
            item for item in self.items
            if isinstance(item, Polyline) and item.layer == layer
        ]

    def texts(self, layer: str) -> list[Text]:
        return [item for item in self.items if isinstance(item, Text) and item.layer == layer]
