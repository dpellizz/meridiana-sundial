"""Genera SVG e PDF senza avviare FreeCAD."""

import argparse

from renderer_svg import export_svg
from specchietto import esporta_pdf_con_specchietto
from standalone_backend import generate_scene


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--profilo", default=None)
    parser.add_argument("--svg", default=None)
    parser.add_argument("--pdf", default=None)
    args = parser.parse_args()

    changes = {}
    if args.profilo:
        changes["profilo"] = args.profilo
    scene, params = generate_scene(**changes)
    svg_path = args.svg or params["percorso_svg"]
    pdf_path = args.pdf or params["percorso_pdf"]
    export_svg(scene, svg_path)
    esporta_pdf_con_specchietto(scene, params, pdf_path)
    print("SVG generato:", svg_path)
    print("PDF generato:", pdf_path)


if __name__ == "__main__":
    main()
