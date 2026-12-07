
# ============================================================
# MERIDIANA FREECAD - GENERATORE PRINCIPALE
# ============================================================

import FreeCAD as App
import Part

import math
import calendar
import datetime
import io
import os
import re
import tempfile

from parametri import get_parametri

from astronomia import (
    declinazione_solare,
    angolo_orario_lemniscata,
    angolo_orario_ora,
    correzione_riferimento_minuti
)

from geometria import (
    gnomone_rettangolare,
    punto_ombra,
    sole_illumina_superficie,
    punto_nel_quadrante,
    segmento_nel_quadrante,
    crea_linea,
    tratteggio_linee_orarie,
    crea_curva,
    crea_segmenti_curva,
    crea_testo as crea_testo_base,
    versori_quadrante,
    direzione_gnomone_generica,
    gnomone_rettangolare
)


def crea_etichetta_ora(
    doc,
    gruppo,
    ora,
    x,
    y,
    z,
    p,
    offset_x=0.0,
    offset_y=0.0
):

    dimensione = p["dimensione_testo"]
    larghezza = len(str(ora)) * dimensione * 0.6

    return crea_testo_nel_quadrante(
        doc,
        gruppo,
        "%02d" % ora,
        x - larghezza / 2.0 + offset_x,
        y - dimensione / 2.0 + offset_y,
        z,
        dimensione,
        p
    )


def crea_etichetta_curva(
    doc,
    gruppo,
    etichetta,
    punto,
    tangente_x,
    tangente_y,
    lato,
    z,
    p
):

    dimensione = p["dimensione_testo"]
    larghezza = len(etichetta) * dimensione * 0.6
    lunghezza = math.hypot(tangente_x, tangente_y)

    if lunghezza < 0.00001:
        normale_x = 0.0
        normale_y = 1.0

    else:
        normale_x = -tangente_y / lunghezza
        normale_y = tangente_x / lunghezza

    distanza = dimensione + 2.0 * p["margine_etichette"]

    return crea_testo_nel_quadrante(
        doc,
        gruppo,
        etichetta,
        punto.x - larghezza / 2.0 + lato * distanza * normale_x,
        punto.y - dimensione / 2.0 + lato * distanza * normale_y,
        z,
        dimensione,
        p
    )


def testo_specchietto(p):
    blocchi = []
    for titolo, righe in righe_specchietto(p):
        blocchi.append("\n".join([titolo] + righe))
    return "\n\n".join(blocchi)


def aggiungi_nota_specchietto_pdf(percorso, p, pagina_altezza, margine):
    try:
        from pypdf import PdfReader, PdfWriter
        from pypdf.annotations import Text
    except ImportError:
        raise RuntimeError(
            "La nota dello specchietto nel PDF richiede il modulo pypdf"
        )

    punti_per_mm = 72.0 / 25.4
    lato_icona = 12.0
    x_icona = margine * punti_per_mm
    y_icona = (pagina_altezza - margine) * punti_per_mm - lato_icona

    nota = Text(
        rect=(
            x_icona,
            y_icona,
            x_icona + lato_icona,
            y_icona + lato_icona,
        ),
        text=testo_specchietto(p),
        open=True,
    )

    with open(percorso, "rb") as file_pdf:
        lettore = PdfReader(io.BytesIO(file_pdf.read()))

    scrittore = PdfWriter(clone_from=lettore)
    scrittore.add_annotation(page_number=0, annotation=nota)

    buffer_pdf = io.BytesIO()
    scrittore.write(buffer_pdf)
    with open(percorso, "wb") as file_pdf:
        file_pdf.write(buffer_pdf.getvalue())


def esporta_pdf_1_1(doc, p):

    try:
        import FreeCADGui as Gui
        vista = Gui.getDocument(doc.Name).activeView()
        vista.viewTop()
    except Exception as errore:
        raise RuntimeError(
            "Impossibile impostare la vista ortogonale per il PDF"
        ) from errore

    try:
        import importSVG
    except ImportError as errore:
        raise RuntimeError(
            "L'esportazione PDF richiede il modulo importSVG"
        ) from errore

    larghezza = p["larghezza"]
    altezza = p["altezza"]
    margine = p["margine_pdf"]
    percorso = p["percorso_pdf"]
    svg_path = None
    impostazioni_svg = App.ParamGet(
        "User parameter:BaseApp/Preferences/Mod/Draft"
    )
    stile_svg_originale = impostazioni_svg.GetInt(
        "svg_export_style",
        0
    )
    pagina_larghezza = larghezza + 2.0 * margine
    pagina_altezza = altezza + 2.0 * margine

    try:
        impostazioni_svg.SetInt("svg_export_style", 1)

        with tempfile.NamedTemporaryFile(
            suffix=".svg",
            delete=False
        ) as file_template:
            svg_path = file_template.name

        def geometria_nel_quadrante(oggetto):

            margine = 0.000001
            riquadro = oggetto.Shape.BoundBox

            return (
                riquadro.XMin >= -margine
                and riquadro.XMax <= larghezza + margine
                and riquadro.YMin >= -margine
                and riquadro.YMax <= altezza + margine
            )

        def centro_nel_quadrante(oggetto):

            margine = 0.000001
            centro = oggetto.Shape.BoundBox.Center

            return (
                -margine <= centro.x <= larghezza + margine
                and
                -margine <= centro.y <= altezza + margine
            )

        sorgenti = [
            oggetto
            for oggetto in doc.Objects
            if hasattr(oggetto, "Shape")
            and not oggetto.Shape.isNull()
            and not hasattr(oggetto, "Text")
            and (
                (
                    not getattr(
                        oggetto,
                        "EscludiDaInquadratura",
                        False
                    )
                    and geometria_nel_quadrante(oggetto)
                )
                or (
                    getattr(
                        oggetto,
                        "IncludiNelPDF",
                        False
                    )
                    and centro_nel_quadrante(oggetto)
                )
            )
            and not getattr(
                oggetto,
                "Label",
                ""
            ).startswith(
                "Gnomone - "
            )
        ]
        if not sorgenti:
            raise RuntimeError(
                "Nessun oggetto geometrico disponibile per il PDF"
            )

        sorgenti_valide = []
        oggetti_non_esportabili = []
        for oggetto in sorgenti:
            percorso_verifica = None
            try:
                with tempfile.NamedTemporaryFile(
                    suffix=".svg",
                    delete=False
                ) as file_verifica:
                    percorso_verifica = file_verifica.name
                importSVG.export([oggetto], percorso_verifica)
                sorgenti_valide.append(oggetto)
            except Exception as errore:
                etichetta = getattr(
                    oggetto,
                    "Label",
                    getattr(oggetto, "Name", "<senza etichetta>")
                )
                oggetti_non_esportabili.append(
                    "%s: %s" % (etichetta, errore)
                )
            finally:
                if (
                    percorso_verifica is not None
                    and os.path.exists(percorso_verifica)
                ):
                    os.unlink(percorso_verifica)

        if oggetti_non_esportabili:
            print(
                "Oggetti esclusi dal PDF perché non esportabili:"
            )
            for descrizione in oggetti_non_esportabili:
                print(" - " + descrizione)

        if not sorgenti_valide:
            raise RuntimeError(
                "Nessun oggetto geometrico esportabile nel PDF"
            )

        importSVG.export(sorgenti_valide, svg_path)

        with open(svg_path, encoding="utf-8") as file_svg:
            contenuto_svg = file_svg.read()

        contenuto_svg = re.sub(
            r'(<svg\b[^>]*\bwidth=")[^"]*(")',
            r'\g<1>%.6fmm\g<2>' % larghezza,
            contenuto_svg,
            count=1
        )
        contenuto_svg = re.sub(
            r'(<svg\b[^>]*\bheight=")[^"]*(")',
            r'\g<1>%.6fmm\g<2>' % altezza,
            contenuto_svg,
            count=1
        )
        contenuto_svg, sostituzioni_rapporto = re.subn(
            r'(\bpreserveAspectRatio=")[^"]*(")',
            r'\g<1>none\g<2>',
            contenuto_svg,
            count=1
        )
        if sostituzioni_rapporto == 0:
            contenuto_svg = re.sub(
                r'(<svg\b)',
                r'\1 preserveAspectRatio="none"',
                contenuto_svg,
                count=1
            )

        with open(svg_path, "w", encoding="utf-8") as file_svg:
            file_svg.write(contenuto_svg)

        try:
            from PySide import QtCore, QtGui, QtSvg
            from PySide.QtPrintSupport import QPrinter
        except ImportError:
            from PySide6 import QtCore, QtGui, QtSvg
            from PySide6.QtPrintSupport import QPrinter

        renderer = QtSvg.QSvgRenderer(svg_path)
        if not renderer.isValid():
            raise RuntimeError("SVG del quadrante non valido")

        printer = QPrinter(QPrinter.HighResolution)
        printer.setOutputFormat(QPrinter.PdfFormat)
        printer.setOutputFileName(percorso)
        printer.setFullPage(True)

        if hasattr(QtGui, "QPageSize"):
            printer.setPageSize(
                QtGui.QPageSize(
                    QtCore.QSizeF(pagina_larghezza, pagina_altezza),
                    QtGui.QPageSize.Millimeter
                )
            )
        else:
            printer.setPaperSize(
                QtCore.QSizeF(pagina_larghezza, pagina_altezza),
                QPrinter.Millimeter
            )

        painter = QtGui.QPainter(printer)
        try:
            dpi = printer.resolution()
            fattore_mm = dpi / 25.4
            area_quadrante = QtCore.QRectF(
                margine * fattore_mm,
                margine * fattore_mm,
                larghezza * fattore_mm,
                altezza * fattore_mm
            )
            tolleranza_mm = 0.01
            larghezza_renderizzata = (
                area_quadrante.width() / fattore_mm
            )
            altezza_renderizzata = (
                area_quadrante.height() / fattore_mm
            )
            if (
                abs(larghezza_renderizzata - larghezza)
                > tolleranza_mm
                or abs(altezza_renderizzata - altezza)
                > tolleranza_mm
            ):
                raise RuntimeError(
                    "Dimensioni del quadrante nel PDF non valide: "
                    "%.3f x %.3f mm invece di %.3f x %.3f mm"
                    % (
                        larghezza_renderizzata,
                        altezza_renderizzata,
                        larghezza,
                        altezza,
                    )
                )
            renderer.render(
                painter,
                area_quadrante
            )
        finally:
            painter.end()

        with open(percorso, "rb") as file_pdf:
            contenuto_pdf = file_pdf.read()

        corrispondenza = re.search(
            rb"/MediaBox\s*\[\s*"
            rb"([-+]?[0-9]*\.?[0-9]+)\s+"
            rb"([-+]?[0-9]*\.?[0-9]+)\s+"
            rb"([-+]?[0-9]*\.?[0-9]+)\s+"
            rb"([-+]?[0-9]*\.?[0-9]+)\s*\]",
            contenuto_pdf
        )
        if corrispondenza is None:
            raise RuntimeError(
                "Impossibile verificare le dimensioni della pagina PDF"
            )

        x_min, y_min, x_max, y_max = (
            float(valore) for valore in corrispondenza.groups()
        )
        punti_per_mm = 72.0 / 25.4
        tolleranza_pagina_mm = 0.2
        larghezza_pdf = (x_max - x_min) / punti_per_mm
        altezza_pdf = (y_max - y_min) / punti_per_mm
        aggiungi_nota_specchietto_pdf(
            percorso,
            p,
            pagina_altezza,
            margine
        )

    finally:
        impostazioni_svg.SetInt(
            "svg_export_style",
            stile_svg_originale
        )
        if svg_path is not None and os.path.exists(svg_path):
            os.unlink(svg_path)


def esporta_svg_1_1(doc, p):

    try:
        import importSVG
    except ImportError as errore:
        raise RuntimeError(
            "L'esportazione SVG richiede il modulo importSVG"
        ) from errore

    larghezza = p["larghezza"]
    altezza = p["altezza"]
    percorso = p["percorso_svg"]
    impostazioni_svg = App.ParamGet(
        "User parameter:BaseApp/Preferences/Mod/Draft"
    )
    stile_svg_originale = impostazioni_svg.GetInt(
        "svg_export_style",
        0
    )

    def nel_quadrante(oggetto):
        margine = 0.000001
        riquadro = oggetto.Shape.BoundBox
        return (
            riquadro.XMin >= -margine
            and riquadro.XMax <= larghezza + margine
            and riquadro.YMin >= -margine
            and riquadro.YMax <= altezza + margine
        )

    def punto_attacco(oggetto):
        return getattr(oggetto, "Label", "") == "Punti attacco gnomone"

    sorgenti = [
        oggetto
        for oggetto in doc.Objects
        if (
            hasattr(oggetto, "Shape")
            and not oggetto.Shape.isNull()
            and not hasattr(oggetto, "Text")
            and not hasattr(oggetto, "Group")
            and not getattr(oggetto, "Label", "").startswith("Gnomone - ")
            and (
                (
                    not getattr(oggetto, "EscludiDaInquadratura", False)
                    and nel_quadrante(oggetto)
                )
                or (
                    punto_attacco(oggetto)
                    and getattr(oggetto, "IncludiNelPDF", False)
                    and nel_quadrante(oggetto)
                )
            )
        )
    ]
    if not sorgenti:
        raise RuntimeError(
            "Nessun oggetto geometrico disponibile per l'SVG"
        )

    try:
        impostazioni_svg.SetInt("svg_export_style", 1)
        sorgenti_valide = []
        oggetti_non_esportabili = []
        for oggetto in sorgenti:
            percorso_verifica = None
            try:
                with tempfile.NamedTemporaryFile(
                    suffix=".svg",
                    delete=False
                ) as file_verifica:
                    percorso_verifica = file_verifica.name
                importSVG.export([oggetto], percorso_verifica)
                sorgenti_valide.append(oggetto)
            except Exception as errore:
                etichetta = getattr(
                    oggetto,
                    "Label",
                    getattr(oggetto, "Name", "<senza etichetta>")
                )
                oggetti_non_esportabili.append(
                    "%s: %s" % (etichetta, errore)
                )
            finally:
                if (
                    percorso_verifica is not None
                    and os.path.exists(percorso_verifica)
                ):
                    os.unlink(percorso_verifica)

        if oggetti_non_esportabili:
            print(
                "Oggetti esclusi dall'SVG perché non esportabili:"
            )
            for descrizione in oggetti_non_esportabili:
                print(" - " + descrizione)

        if not sorgenti_valide:
            raise RuntimeError(
                "Nessun oggetto geometrico esportabile nell'SVG"
            )

        importSVG.export(sorgenti_valide, percorso)

        with open(percorso, encoding="utf-8") as file_svg:
            contenuto_svg = file_svg.read()

        contenuto_svg = re.sub(
            r'(<svg\b[^>]*\bwidth=")[^"]*(")',
            r'\g<1>%.6fmm\g<2>' % larghezza,
            contenuto_svg,
            count=1
        )
        contenuto_svg = re.sub(
            r'(<svg\b[^>]*\bheight=")[^"]*(")',
            r'\g<1>%.6fmm\g<2>' % altezza,
            contenuto_svg,
            count=1
        )
        contenuto_svg, sostituzioni_rapporto = re.subn(
            r'(\bpreserveAspectRatio=")[^"]*(")',
            r'\g<1>none\g<2>',
            contenuto_svg,
            count=1
        )
        if sostituzioni_rapporto == 0:
            contenuto_svg = re.sub(
                r'(<svg\b)',
                r'\1 preserveAspectRatio="none"',
                contenuto_svg,
                count=1
            )

        with open(percorso, "w", encoding="utf-8") as file_svg:
            file_svg.write(contenuto_svg)
    finally:
        impostazioni_svg.SetInt(
            "svg_export_style",
            stile_svg_originale
        )


# ============================================================
# CREAZIONE GRUPPI
# ============================================================

def crea_testo_nel_quadrante(
    doc,
    gruppo,
    testo,
    x,
    y,
    z,
    dimensione,
    p
):

    larghezza_stimata = len(str(testo)) * dimensione * 0.6
    margine = p["margine_etichette"]

    x = max(
        margine,
        min(
            x,
            p["larghezza"] - larghezza_stimata - margine
        )
    )

    y = max(
        margine,
        min(
            y,
            p["altezza"] - dimensione - margine
        )
    )

    return crea_testo_base(
        doc,
        gruppo,
        testo,
        x,
        y,
        z,
        dimensione
    )


def crea_gruppo(doc, genitore, nome, etichetta):

    gruppo = doc.addObject(
        "App::DocumentObjectGroup",
        nome
    )

    gruppo.Label = etichetta

    genitore.addObject(gruppo)

    return gruppo


# ============================================================
# PIASTRA
# ============================================================

def crea_piastra(doc, gruppo, p):

    shape = Part.makeBox(

        p["larghezza"],
        p["altezza"],
        p["spessore_piastra"],

        App.Vector(
            0,
            0,
            -p["spessore_piastra"]
        )

    )

    obj = doc.addObject(
        "Part::Feature",
        "Piastra"
    )

    obj.Label = "Piastra quadrante"

    obj.Shape = shape

    obj.ViewObject.ShapeColor = p["colore_piastra"]

    gruppo.addObject(obj)

    return obj


# ============================================================
# COORDINATE PROIEZIONE PUNTA E ATTACCO GNOMONE
# ============================================================

def coordinate_proiezione_punta(p):

    x = p["larghezza"] * p["posizione_x_punta_gnomone"]

    y = p["altezza"] * p["posizione_y_punta_gnomone"]

    return x, y


def coordinate_attacco(p):

    x, y = coordinate_proiezione_punta(p)
    phi = math.radians(p["latitudine"])
    orientamento = p["orientamento_quadrante"]

    rettangolare = gnomone_rettangolare(p)
    if rettangolare:
        return x, y

    if orientamento in (
        "SUD",
        "EST",
        "OVEST",
        "NORD",
        "VERTICALE",
        "ORIZZONTALE",
        "ORIZZONTALE_INCLINATO",
    ):
        normale, asse_x, asse_y = versori_quadrante(p)
        gnomone = direzione_gnomone_generica(p)
        return (
            x - p["lunghezza_gnomone"] * sum(
                gnomone[i] * asse_x[i] for i in range(3)
            ),
            y - p["lunghezza_gnomone"] * sum(
                gnomone[i] * asse_y[i] for i in range(3)
            ),
        )

    if orientamento == "SUD":
        y += p["lunghezza_gnomone"] * math.sin(phi)

    elif orientamento == "ORIZZONTALE":
        segno_nord = 1.0 if p["latitudine"] >= 0 else -1.0
        y -= (
            segno_nord
            * p["lunghezza_gnomone"]
            * math.cos(phi)
        )

    return x, y


def punti_attacco_gnomone(p, x0, y0):

    lunghezza = p["lunghezza_gnomone"]

    rettangolare = gnomone_rettangolare(p)
    if rettangolare:
        _, asse_x, asse_y = versori_quadrante(p)
        gnomone = direzione_gnomone_generica(p)
        dx = sum(gnomone[i] * asse_x[i] for i in range(3))
        dy = sum(gnomone[i] * asse_y[i] for i in range(3))
        centro_x = x0
        centro_y = y0
        lunghezza_direzione = math.hypot(dx, dy)
        dx /= lunghezza_direzione
        dy /= lunghezza_direzione
        return (
            (
                centro_x - dx * lunghezza / 2.0,
                centro_y - dy * lunghezza / 2.0
            ),
            (
                centro_x + dx * lunghezza / 2.0,
                centro_y + dy * lunghezza / 2.0
            )
        )

    return ((x0, y0),)


# ============================================================
# INTERSEZIONE RETTA CON BORDO QUADRANTE
# ============================================================

def punto_bordo_retta(x0, y0, dx, dy, p):

    candidati = []

    eps = 0.000001

    if dx > eps:

        candidati.append(
            (p["larghezza"] - x0) / dx
        )

    elif dx < -eps:

        candidati.append(
            (0.0 - x0) / dx
        )

    if dy > eps:

        candidati.append(
            (p["altezza"] - y0) / dy
        )

    elif dy < -eps:

        candidati.append(
            (0.0 - y0) / dy
        )

    validi = []

    for t in candidati:

        if t <= eps:
            continue

        x = x0 + t * dx
        y = y0 + t * dy

        if (

            -0.0001 <= x <= p["larghezza"] + 0.0001

            and

            -0.0001 <= y <= p["altezza"] + 0.0001

        ):

            validi.append((t, x, y))

    if not validi:
        return None

    validi.sort(key=lambda item: item[0])

    return validi[0][1], validi[0][2]


# ============================================================
# VERIFICA ORE ILLUMINATE
# ============================================================

def ora_illuminata(p, angolo_orario):

    giorni_anno = (
        366 if calendar.isleap(p["anno"]) else 365
    )

    for giorno in range(1, giorni_anno + 1):

        delta = declinazione_solare(
            giorno,
            p["anno"]
        )

        if sole_illumina_superficie(
            p,
            delta,
            angolo_orario
        ):

            return True

    return False


def ore_illuminate(p):

    return [
        ora for ora in range(24)
        if ora_illuminata(
            p,
            angolo_orario_ora(ora, p)
        )
    ]


# ============================================================
# LINEE ORARIE - PARETE SUD
# ============================================================

def segmento_tra_solstizi(p, H, x0, y0):
    """Tratto della linea oraria compreso tra le ombre dei due solstizi.

    Restituisce il segmento ritagliato sul quadrante oppure None.
    """

    anno = p["anno"]

    giorno_inverno = datetime.date(
        anno, 12, 21
    ).timetuple().tm_yday

    giorno_estate = datetime.date(
        anno, 6, 21
    ).timetuple().tm_yday

    delta_inverno = declinazione_solare(giorno_inverno, anno)
    delta_estate = declinazione_solare(giorno_estate, anno)

    # Se il Sole non illumina la parete a uno dei solstizi,
    # il tratto e' limitato alle declinazioni illuminate.
    campioni = 41
    punti = []

    for i in range(campioni):

        delta = (
            delta_inverno
            + (delta_estate - delta_inverno) * i / (campioni - 1)
        )

        ombra = punto_ombra(p, delta, H)

        if ombra is not None:
            punti.append((x0 + ombra[0], y0 + ombra[1]))

    if len(punti) < 2:
        return None

    # I punti sono allineati sulla linea oraria
    punti.sort()

    segmento = segmento_nel_quadrante(
        punti[0][0],
        punti[0][1],
        punti[-1][0],
        punti[-1][1],
        p
    )

    if segmento is None:
        return None

    # L'estremo piu' vicino al piede dello gnomone viene per primo,
    # cosi' etichette e direzione restano coerenti con la linea intera.
    a, b = segmento
    if math.hypot(b[0] - x0, b[1] - y0) < math.hypot(a[0] - x0, a[1] - y0):
        a, b = b, a

    return a, b


def posizione_etichetta_oltre_solstizio(p, inizio, fine):
    """Centro dell'etichetta sul prolungamento del tratto orario.

    Il numero va oltre uno dei due solstizi, fuori dalla fascia in cui
    passano le lemniscate. Restituisce None se nessun estremo lascia
    spazio dentro il quadrante.
    """

    dx = fine[0] - inizio[0]
    dy = fine[1] - inizio[1]
    lunghezza = math.hypot(dx, dy)

    if lunghezza < 0.00001:
        return None

    distanza = p["dimensione_testo"] + 2.0 * p["margine_etichette"]

    for estremo, verso in ((fine, 1.0), (inizio, -1.0)):
        x = estremo[0] + verso * dx / lunghezza * distanza
        y = estremo[1] + verso * dy / lunghezza * distanza

        if punto_nel_quadrante(x, y, p):
            return x, y

    return None


def crea_etichetta_su_linea_ora(
    doc,
    gruppo,
    ora,
    inizio,
    fine,
    z,
    p
):

    if p["limita_linee_orarie_ai_solstizi"]:

        centro = posizione_etichetta_oltre_solstizio(
            p,
            inizio,
            fine
        )

        if centro is not None:

            crea_etichetta_ora(

                doc,
                gruppo,
                ora,
                centro[0],
                centro[1],
                z,
                p

            )
            return

    posizione = 0.90
    xt = inizio[0] + posizione * (fine[0] - inizio[0])

    yt = inizio[1] + posizione * (fine[1] - inizio[1])

    dx = fine[0] - inizio[0]
    dy = fine[1] - inizio[1]
    lunghezza = math.hypot(dx, dy)

    crea_etichetta_ora(

        doc,
        gruppo,
        ora,
        xt,
        yt,
        z,
        p,
        -dy / lunghezza * p["dimensione_testo"],
        dx / lunghezza * p["dimensione_testo"]

    )


def crea_linee_orarie_sud(
    doc,
    gruppo,
    p,
    x0,
    y0,
    disegna_linee=True
):

    phi = math.radians(p["latitudine"])

    z = p["quota_z_geometrie"]

    for ora in ore_illuminate(p):

        H = angolo_orario_ora(ora, p)

        theta = math.atan2(
            math.cos(phi) * math.sin(H),
            math.cos(H)
        )

        # X positivo verso Est,
        # Y positivo verso l'alto.

        dx = math.sin(theta)

        dy = -math.cos(theta)

        estremo = punto_bordo_retta(
            x0,
            y0,
            dx,
            dy,
            p
        )

        if estremo is None:
            continue

        x1, y1 = estremo

        colore = (
            p["colore_mezzogiorno"]
            if ora == 12
            else p["colore_linee_orarie"]
        )

        spessore = (
            p["spessore_linee_orarie"] + 0.8
            if ora == 12
            else p["spessore_linee_orarie"]
        )

        inizio = (x0, y0)
        fine = (x1, y1)

        if p["limita_linee_orarie_ai_solstizi"]:

            segmento = segmento_tra_solstizi(p, H, x0, y0)

            if segmento is None:
                continue

            inizio, fine = segmento

        segmento = segmento_nel_quadrante(
            inizio[0],
            inizio[1],
            fine[0],
            fine[1],
            p
        )
        if segmento is None:
            continue
        inizio, fine = segmento

        if disegna_linee:

            crea_linea(

                doc,
                gruppo,

                "Ora_%02d" % ora,

                App.Vector(inizio[0], inizio[1], z),
                App.Vector(fine[0], fine[1], z),

                colore,
                spessore,
                tratteggio_linee_orarie(p)

            )

        if p["crea_etichette_ore"]:

            crea_etichetta_su_linea_ora(
                doc,
                gruppo,
                ora,
                inizio,
                fine,
                z,
                p
            )


# ============================================================
# LINEE ORARIE - PARETI EST E OVEST
#
# A ogni ora si calcola la posizione dell'ombra
# durante tutto l'anno.
# ============================================================

def crea_linee_orarie_est_ovest(
    doc,
    gruppo,
    p,
    x0,
    y0,
    disegna_linee=True
):

    z = p["quota_z_geometrie"]

    anno = p["anno"]

    giorno_inverno = datetime.date(
        anno,
        12,
        21
    ).timetuple().tm_yday

    giorno_estate = datetime.date(
        anno,
        6,
        21
    ).timetuple().tm_yday

    delta_inverno = declinazione_solare(
        giorno_inverno,
        anno
    )

    delta_estate = declinazione_solare(
        giorno_estate,
        anno
    )

    # Per EST/OVEST si valutano tutte le ore. L'intervallo
    # configurato indica le ore illuminate, non le sole linee
    # geometricamente contenute nel quadrante.
    for ora in ore_illuminate(p):

        H = angolo_orario_ora(ora, p)

        # Le linee orarie sono parallele al gnomone. Si usano solo
        # le declinazioni che illuminano davvero il piano, evitando
        # di collegare un solstizio che si trova sul retro del quadrante.
        punti_illuminati = []
        for indice in range(81):
            delta = (
                delta_inverno
                + (delta_estate - delta_inverno) * indice / 80.0
            )
            if not sole_illumina_superficie(p, delta, H):
                continue
            ombra = punto_ombra(
                p,
                delta,
                H,
                controlla_illuminazione=False
            )
            if ombra is not None:
                punti_illuminati.append(ombra)

        if len(punti_illuminati) >= 2:
            ombra_inverno = punti_illuminati[0]
            ombra_estate = punti_illuminati[-1]

            segmento = segmento_nel_quadrante(
                x0 + ombra_inverno[0],
                y0 + ombra_inverno[1],
                x0 + ombra_estate[0],
                y0 + ombra_estate[1],
                p
            )

            if segmento is None:
                continue

            punto_inizio, punto_fine = segmento

            if math.hypot(
                punto_fine[0] - punto_inizio[0],
                punto_fine[1] - punto_inizio[1]
            ) <= 0.000001:
                continue

            if disegna_linee:

                crea_linea(
                    doc,
                    gruppo,
                    "Ora_%02d" % ora,
                    App.Vector(
                        punto_inizio[0],
                        punto_inizio[1],
                        z
                    ),
                    App.Vector(
                        punto_fine[0],
                        punto_fine[1],
                        z
                    ),
                    p["colore_mezzogiorno"]
                    if ora == 12 else p["colore_linee_orarie"],
                    p["spessore_linee_orarie"],
                    tratteggio_linee_orarie(p)
                )

            qx = (
                punto_inizio[0] + punto_fine[0]
            ) / 2.0

            qy = (
                punto_inizio[1] + punto_fine[1]
            ) / 2.0

            if p["crea_etichette_ore"]:

                centro = posizione_etichetta_oltre_solstizio(
                    p,
                    punto_inizio,
                    punto_fine
                )

                if centro is not None:

                    crea_etichetta_ora(

                        doc,
                        gruppo,
                        ora,
                        centro[0],
                        centro[1],
                        z,
                        p

                    )

                elif punto_nel_quadrante(qx, qy, p):

                    crea_etichetta_ora(

                        doc,
                        gruppo,
                        ora,
                        qx,
                        qy,
                        z,
                        p,
                        p["dimensione_testo"],
                        p["dimensione_testo"]

                    )


# ============================================================
# LINEE ORARIE - MERIDIANA ORIZZONTALE
#
# Le linee sono rette convergenti nel piede dello gnomone.
# X positivo EST, Y positivo NORD.
# ============================================================

def crea_linee_orarie_orizzontale(
    doc,
    gruppo,
    p,
    x0,
    y0,
    disegna_linee=True
):

    z = p["quota_z_geometrie"]

    for ora in ore_illuminate(p):

        H = angolo_orario_ora(ora, p)

        # La declinazione zero è sufficiente
        # per determinare la direzione della retta oraria.

        ombra = punto_ombra(
            p,
            0.0,
            H,
            controlla_illuminazione=False
        )

        if ombra is None:
            continue

        dx, dy = ombra

        lunghezza = math.hypot(dx, dy)

        if lunghezza < 0.00001:
            continue

        dx /= lunghezza

        dy /= lunghezza

        estremo = punto_bordo_retta(
            x0,
            y0,
            dx,
            dy,
            p
        )

        if estremo is None:
            continue

        x1, y1 = estremo

        colore = (
            p["colore_mezzogiorno"]
            if ora == 12
            else p["colore_linee_orarie"]
        )

        spessore = (
            p["spessore_linee_orarie"] + 0.8
            if ora == 12
            else p["spessore_linee_orarie"]
        )

        inizio = (x0, y0)
        fine = (x1, y1)

        if p["limita_linee_orarie_ai_solstizi"]:

            segmento = segmento_tra_solstizi(p, H, x0, y0)

            if segmento is None:
                continue

            inizio, fine = segmento

        segmento = segmento_nel_quadrante(
            inizio[0],
            inizio[1],
            fine[0],
            fine[1],
            p
        )
        if segmento is None:
            continue
        inizio, fine = segmento

        if disegna_linee:

            crea_linea(

                doc,
                gruppo,

                "Ora_%02d" % ora,

                App.Vector(inizio[0], inizio[1], z),
                App.Vector(fine[0], fine[1], z),

                colore,
                spessore,
                tratteggio_linee_orarie(p)

            )

        if p["crea_etichette_ore"]:

            crea_etichetta_su_linea_ora(
                doc,
                gruppo,
                ora,
                inizio,
                fine,
                z,
                p
            )


# ============================================================
# SELETTORE LINEE ORARIE
# ============================================================

def crea_linee_orarie(
    doc,
    gruppo,
    p,
    x0,
    y0,
    disegna_linee=True
):

    orientamento = p["orientamento_quadrante"]

    if orientamento == "SUD":

        crea_linee_orarie_sud(
            doc,
            gruppo,
            p,
            x0,
            y0,
            disegna_linee
        )

    elif orientamento in ("ORIZZONTALE", "ORIZZONTALE_INCLINATO"):

        crea_linee_orarie_orizzontale(
            doc,
            gruppo,
            p,
            x0,
            y0,
            disegna_linee
        )

    else:

        crea_linee_orarie_est_ovest(
            doc,
            gruppo,
            p,
            x0,
            y0,
            disegna_linee
        )


# ============================================================
# CURVE EQUINOZI E SOLSTIZI
# ============================================================

def crea_curve_calendariali(
    doc,
    gruppo,
    p,
    x0,
    y0
):

    z = p["quota_z_geometrie"]

    numero = p["campioni_curve"]

    colore = p["colore_curve_calendariali"]

    spessore = max(
        1.0,
        p["spessore_linee"] - 0.5
    )

    # Le curve calendariali vengono estese sull'intero
    # intervallo geometrico della giornata. I punti fuori
    # dal quadrante vengono poi eliminati.
    if p["tipo_quadrante"] in ("VERTICALE", "ORIZZONTALE"):

        H_inizio = math.radians(-89.9)
        H_fine = math.radians(89.9)
        estesa = p["disegna_curve_oltre_illuminazione"]

    for indice, voce in enumerate(p["definizioni_curve_calendariali"]):

        if len(voce) == 3:
            etichetta, mese, giorno_mese = voce
            declinazione_gradi = None

        else:
            (
                etichetta,
                mese,
                giorno_mese,
                declinazione_gradi
            ) = voce

        giorno = datetime.date(
            p["anno"],
            mese,
            giorno_mese
        ).timetuple().tm_yday

        if declinazione_gradi is None:
            delta = declinazione_solare(
                giorno,
                p["anno"]
            )

        else:
            delta = math.radians(
                declinazione_gradi
            )

        punti = []

        for i in range(numero):

            H = (

                H_inizio

                + (H_fine - H_inizio)
                * i / (numero - 1)

            )

            ombra = punto_ombra(
                p,
                delta,
                H,
                controlla_illuminazione=not estesa
            )

            if ombra is None:

                punti.append(None)

                continue

            x = x0 + ombra[0]

            y = y0 + ombra[1]

            if punto_nel_quadrante(x, y, p):

                punti.append(
                    App.Vector(x, y, z)
                )

            else:

                punti.append(None)

        nome = etichetta.replace(" ", "_")

        crea_segmenti_curva(

            doc,
            gruppo,

            "Calendario_" + nome,

            punti,

            colore,
            spessore

        )

        # Riferimento a metà curva visibile

        indici_validi = [
            indice_punto
            for indice_punto, punto in enumerate(punti)
            if punto is not None
        ]

        if not indici_validi:
            continue

        posizione = len(indici_validi) // 2
        indice_punto = indici_validi[posizione]
        q = punti[indice_punto]

        if (
            p["crea_etichette_curve"]
        ):

            indice_precedente = indici_validi[max(0, posizione - 1)]
            indice_successivo = indici_validi[
                min(len(indici_validi) - 1, posizione + 1)
            ]
            precedente = punti[indice_precedente]
            successivo = punti[indice_successivo]

            crea_etichetta_curva(

                doc,
                gruppo,
                etichetta,
                q,
                successivo.x - precedente.x,
                successivo.y - precedente.y,
                1.0 if indice % 2 == 0 else -1.0,
                z,
                p

            )


# ============================================================
# ANALemma
# ============================================================

def giorni_periodo_lemniscate(p):

    giorni_anno = (
        366 if calendar.isleap(p["anno"]) else 365
    )

    periodo = p["periodo_lemniscata"]

    if periodo == "anno_intero":
        giorni = range(1, giorni_anno + 1)

    else:
        solstizio_estivo = datetime.date(
            p["anno"], 6, 21
        ).timetuple().tm_yday

        solstizio_invernale = datetime.date(
            p["anno"], 12, 21
        ).timetuple().tm_yday

        if periodo == "solstizio_estivo_invernale":
            giorni = range(
                solstizio_estivo,
                solstizio_invernale + 1
            )

        else:
            # Questo intervallo attraversa il cambio di anno:
            # comprende dal solstizio invernale a fine anno e
            # dall'inizio dell'anno al solstizio estivo.
            giorni = list(range(
                solstizio_invernale,
                giorni_anno + 1
            )) + list(range(
                1,
                solstizio_estivo + 1
            ))

    campioni = p["campioni_giornalieri_lemniscata"]

    return [
        giorno + indice / campioni
        for giorno in giorni
        for indice in range(campioni)
    ]


def ore_lemniscate(p):

    if not p["lemniscate_per_ogni_ora_illuminata"]:
        return [p["ora_lemniscata"]]

    passo = p["passo_lemniscate_minuti"]

    return [
        minuti / 60.0
        for minuti in range(0, 24 * 60, passo)
        if ora_illuminata(
            p,
            angolo_orario_ora(minuti / 60.0, p)
        )
    ]


def suffisso_lemniscata(ora):

    minuti = round(ora * 60)

    if minuti % 60 == 0:
        return "%.0f" % ora

    return "%02d_%02d" % (
        minuti // 60,
        minuti % 60
    )


def colore_lemniscate(ora, p):

    minuti = round(ora * 60) % 60

    if minuti == 0:
        return p["colore_lemniscate"]

    if minuti == 30:
        return p["colore_lemniscate_mezzore"]

    if minuti % 15 == 0:
        return p["colore_lemniscate_15_minuti"]

    return p["colore_lemniscate_5_minuti"]


def crea_lemniscate_orarie(
    doc,
    gruppo,
    p,
    x0,
    y0
):

    if not p["crea_lemniscate_orarie"]:
        return

    anno = p["anno"]

    z = p["quota_z_geometrie"]

    orari = ore_lemniscate(p)

    for ora in orari:

        parametri_ora = p.copy()
        parametri_ora["ora_lemniscata"] = ora

        punti = []

        for giorno in giorni_periodo_lemniscate(p):

            delta = declinazione_solare(
                giorno,
                anno
            )

            H = angolo_orario_lemniscata(
                giorno,
                parametri_ora
            )

            ombra = punto_ombra(
                p,
                delta,
                H,
                controlla_illuminazione=not p["disegna_lemniscate_oltre_illuminazione"]
            )

            if ombra is None:

                punti.append(None)

                continue

            x = x0 + ombra[0]

            y = y0 + ombra[1]

            if punto_nel_quadrante(x, y, p):

                punti.append(
                    App.Vector(x, y, z)
                )

            else:

                punti.append(None)

        suffisso = suffisso_lemniscata(ora)

        crea_segmenti_curva(

            doc,
            gruppo,

            "Lemniscata_" + suffisso,

            punti,

            colore_lemniscate(ora, p),

            p["spessore_lemniscate"]

        )


# ============================================================
# PUNTI SU DATE E ORARI SPECIFICI
# ============================================================

def crea_punti_orari(doc, gruppo, p, x0, y0):

    for indice, voce in enumerate(p["istanti_da_rappresentare"], start=1):

        mese, giorno_mese, ora, minuto = voce

        giorno = datetime.date(
            p["anno"],
            mese,
            giorno_mese
        ).timetuple().tm_yday

        delta = declinazione_solare(
            giorno,
            p["anno"]
        )

        parametri_istante = p.copy()
        parametri_istante["ora_lemniscata"] = (
            ora + minuto / 60.0
        )

        H = angolo_orario_lemniscata(
            giorno,
            parametri_istante
        )

        ombra = punto_ombra(p, delta, H)

        if ombra is None:
            continue

        x = x0 + ombra[0]
        y = y0 + ombra[1]

        if not punto_nel_quadrante(x, y, p):
            continue

        nero = (0.0, 0.0, 0.0)
        centro = App.Vector(x, y, p["quota_z_geometrie"])
        normale = App.Vector(0, 0, 1)

        punto = Part.Face(
            Part.Wire(
                Part.makeCircle(
                    p["diametro_punti_data"] / 2.0,
                    centro,
                    normale
                )
            )
        )

        oggetto = doc.addObject(
            "Part::Feature",
            "Punto_orario_%02d" % indice
        )

        oggetto.Label = (
            "Punto %02d/%02d %02d:%02d"
            % (giorno_mese, mese, ora, minuto)
        )
        oggetto.Shape = punto
        oggetto.ViewObject.ShapeColor = nero
        oggetto.ViewObject.LineColor = nero
        oggetto.ViewObject.LineWidth = p["spessore_linee"]
        gruppo.addObject(oggetto)


def formatta_gradi_primi_secondi(valore, lettera_positiva, lettera_negativa):
    lettera = lettera_positiva if valore >= 0 else lettera_negativa
    decimi = int(round(abs(valore) * 36000.0))
    gradi, resto = divmod(decimi, 36000)
    primi, resto = divmod(resto, 600)
    secondi, decimo = divmod(resto, 10)
    return "%d° %02d' %02d.%d\" %s" % (
        gradi, primi, secondi, decimo, lettera
    )


def formatta_minuti_secondi(minuti):
    segno = "-" if minuti < 0 else ""
    secondi_totali = int(round(abs(minuti) * 60.0))
    primi, secondi = divmod(secondi_totali, 60)
    return "%s%d min %02d s" % (segno, primi, secondi)


def _testo_o_mancante(valore):
    if valore is None or valore == "":
        return "non specificato"
    return str(valore)


def descrivi_declinazione_parete(p):
    if p["tipo_quadrante"] != "VERTICALE":
        return "non applicabile (quadrante non verticale)"

    est = p["inclinazione_est"]
    if abs(est) < 1e-9:
        return "0.0° (parete rivolta a Sud)"
    if abs(abs(est) - 180.0) < 1e-9:
        return "180.0° (parete rivolta a Nord)"
    return "%.1f° verso %s" % (
        abs(est),
        "Est" if est > 0 else "Ovest"
    )


def righe_specchietto(p):

    riferimento = p["riferimento_orario"]

    if p["altitudine"] is None:
        altitudine = "non disponibile"
    else:
        altitudine = "%g m s.l.m." % p["altitudine"]

    if riferimento == "solare_medio_locale":
        tipo_ora = "tempo solare medio locale, letto sull'analemma"
        linee = "Linee orarie: tempo solare vero locale"
        correzione = "non applicata (nessun riferimento di fuso)"
    else:
        tipo_ora = "ora civile %s, letta sull'analemma" % (
            "CET (UTC+1)" if riferimento == "CET" else "CEST (UTC+2)"
        )
        linee = (
            "Linee orarie: tempo solare vero locale, "
            "riferito al meridiano del fuso"
        )
        # Parte longitudinale della correzione, senza l'ora legale.
        minuti = correzione_riferimento_minuti(p, "CET")
        if p["longitudine"] < p["meridiano_centrale_fuso"]:
            posizione = "a Ovest del meridiano del fuso"
        elif p["longitudine"] > p["meridiano_centrale_fuso"]:
            posizione = "a Est del meridiano del fuso"
        else:
            posizione = "sul meridiano del fuso"
        correzione = "%s (luogo %s)" % (
            formatta_minuti_secondi(minuti),
            posizione
        )

    if p["crea_lemniscate_orarie"]:
        analemma = "Analemma: presente"
        equazione = (
            "Equazione del tempo: applicata solo all'analemma, "
            "non alle linee orarie"
        )
    else:
        analemma = "Analemma: non disegnato"
        equazione = "Equazione del tempo: non applicata"

    if riferimento == "solare_medio_locale":
        civili = [
            "Nessun riferimento civile: lettura in tempo solare medio locale",
        ]
    elif riferimento == "CET":
        civili = [
            "Lettura riferita al CET (UTC+1)",
            "CET – Central European Time (UTC+1)",
            "CEST – Central European Summer Time (UTC+2): durante l'ora",
            "legale aggiungere un'ora alla lettura",
            "La meridiana non applica automaticamente il passaggio da CET a CEST",
        ]
    else:
        civili = [
            "Lettura riferita al CEST (UTC+2)",
            "CEST – Central European Summer Time (UTC+2): ora di riferimento",
            "CET – Central European Time (UTC+1):",
            "durante l'ora solare togliere un'ora alla lettura",
            "La meridiana non applica automaticamente il passaggio",
            "da CEST a CET",
        ]

    return (
        (
            "IDENTIFICAZIONE",
            [
                "Tipologia: meridiana solare",
                "Località: " + _testo_o_mancante(p["localita"]),
                "Paese: " + _testo_o_mancante(p["paese"]),
            ],
        ),
        (
            "DATI GEOGRAFICI",
            [
                "Latitudine: " + formatta_gradi_primi_secondi(
                    p["latitudine"], "N", "S"
                ),
                "Longitudine: " + formatta_gradi_primi_secondi(
                    p["longitudine"], "E", "O"
                ),
                "Altitudine: " + altitudine,
            ],
        ),
        (
            "RIFERIMENTO ASTRONOMICO",
            [
                "Tipo di ora indicata: " + tipo_ora,
                linee,
                analemma,
                equazione,
                "Correzione longitudinale: " + correzione,
            ],
        ),
        (
            "RIFERIMENTO ORARIO CIVILE",
            civili,
        ),
        (
            "CARATTERISTICHE DEL QUADRANTE",
            [
                "Orientamento parete: " + p["orientamento_quadrante"],
                "Declinazione parete: " + descrivi_declinazione_parete(p),
                "Dimensioni quadrante: %g x %g mm"
                % (p["larghezza"], p["altezza"]),
                "Tipo di gnomone: " + (
                    "nodus rettangolare"
                    if gnomone_rettangolare(p)
                    else "stilo classico"
                ),
            ],
        ),
        (
            "REALIZZAZIONE",
            [
                "Autore o progettista: " + _testo_o_mancante(p["autore"]),
                "Anno di realizzazione: "
                + _testo_o_mancante(p["anno_realizzazione"]),
            ],
        ),
    )


def crea_informazioni_gnomone(doc, gruppo, p, y_iniziale):

    if p["orientamento_quadrante"] not in ("SUD", "ORIZZONTALE"):
        return

    lunghezza = p["lunghezza_gnomone"]
    latitudine = abs(p["latitudine"])
    phi = math.radians(latitudine)

    if p["orientamento_quadrante"] == "SUD":
        cateto_orizzontale = lunghezza * math.sin(phi)
        cateto_verticale = lunghezza * math.cos(phi)
        angolo = latitudine
        riferimento_angolo = "verticale"
        angolo_complementare = 90.0 - angolo
        riferimento_complementare = "quadrante"
    else:
        cateto_orizzontale = lunghezza * math.cos(phi)
        cateto_verticale = lunghezza * math.sin(phi)
        angolo = latitudine
        riferimento_angolo = "quadrante"
        angolo_complementare = 90.0 - angolo
        riferimento_complementare = "verticale"

    righe = (
        "GNOMONE: lunghezza %.1f mm" % lunghezza,
        "Cateto orizzontale: %.1f mm" % cateto_orizzontale,
        "Cateto verticale: %.1f mm" % cateto_verticale,
        "Angolo dalla %s: %.1f gradi"
        % (riferimento_angolo, angolo),
        "Angolo dal %s: %.1f gradi"
        % (riferimento_complementare, angolo_complementare),
    )

    dimensione = p["dimensione_testo"]
    distanza = dimensione + 2.0
    y = y_iniziale - distanza

    for riga in righe:
        crea_testo_nel_quadrante(
            doc,
            gruppo,
            riga,
            25.0,
            y,
            p["quota_z_geometrie"],
            dimensione,
            p
        )
        y -= distanza


# ============================================================
# GNOMONE
# ============================================================

def crea_gnomone(doc, gruppo, p, x0, y0):

    phi = math.radians(p["latitudine"])

    lunghezza = p["lunghezza_gnomone"]

    raggio = p["raggio_gnomone"]

    orientamento = p["orientamento_quadrante"]

    rettangolare = gnomone_rettangolare(p)

    if rettangolare:
        _, asse_x, asse_y = versori_quadrante(p)
        gnomone_mondo = direzione_gnomone_generica(p)
        dx = sum(gnomone_mondo[i] * asse_x[i] for i in range(3))
        dy = sum(gnomone_mondo[i] * asse_y[i] for i in range(3))
        lunghezza_direzione = math.hypot(dx, dy)
        dx /= lunghezza_direzione
        dy /= lunghezza_direzione
        distanza = p["distanza_nodus_parete"]
        centro = App.Vector(
            x0,
            y0,
            distanza
        )
        direzione_barra = App.Vector(dx, dy, 0)
        punto1 = centro - direzione_barra * (lunghezza / 2.0)
        punto2 = centro + direzione_barra * (lunghezza / 2.0)
        asta = Part.makeCylinder(
            raggio,
            lunghezza,
            punto1,
            direzione_barra
        )
        supporto1 = Part.makeCylinder(
            raggio * 0.8,
            distanza,
            App.Vector(punto1.x, punto1.y, 0),
            App.Vector(0, 0, 1)
        )
        supporto2 = Part.makeCylinder(
            raggio * 0.8,
            distanza,
            App.Vector(punto2.x, punto2.y, 0),
            App.Vector(0, 0, 1)
        )
        nodus = Part.makeSphere(raggio * 1.8, centro)
        shape = Part.makeCompound([asta, supporto1, supporto2, nodus])

    elif orientamento in (
        "SUD",
        "EST",
        "OVEST",
        "NORD",
        "VERTICALE",
        "ORIZZONTALE",
        "ORIZZONTALE_INCLINATO",
    ):
        normale, asse_x, asse_y = versori_quadrante(p)
        gnomone_mondo = direzione_gnomone_generica(p)
        direzione = App.Vector(
            sum(gnomone_mondo[i] * asse_x[i] for i in range(3)),
            sum(gnomone_mondo[i] * asse_y[i] for i in range(3)),
            sum(gnomone_mondo[i] * normale[i] for i in range(3)),
        )
        base = App.Vector(x0, y0, 0)
        asta = Part.makeCylinder(raggio, lunghezza, base, direzione)
        punta = base + direzione * lunghezza
        shape = Part.makeCompound([asta, Part.makeSphere(raggio * 1.8, punta)])
    # --------------------------------------------------------
    # --------------------------------------------------------
    # SUD
    # --------------------------------------------------------

    elif orientamento == "SUD":

        direzione = App.Vector(

            0,

            -math.sin(phi),

            math.cos(phi)

        )

        base = App.Vector(
            x0,
            y0,
            0
        )

        shape = Part.makeCylinder(

            raggio,
            lunghezza,

            base,
            direzione

        )

    # --------------------------------------------------------
    # ORIZZONTALE
    # --------------------------------------------------------

    elif orientamento == "ORIZZONTALE":

        segno_nord = (
            1.0 if p["latitudine"] >= 0 else -1.0
        )

        direzione = App.Vector(

            0,

            segno_nord * math.cos(phi),

            abs(math.sin(phi))

        )

        base = App.Vector(
            x0,
            y0,
            0
        )

        asta = Part.makeCylinder(

            raggio,
            lunghezza,

            base,
            direzione

        )

        punta = base + direzione * lunghezza

        nodus = Part.makeSphere(

            raggio * 1.8,

            punta

        )

        shape = Part.makeCompound([
            asta,
            nodus
        ])

    # --------------------------------------------------------
    # EST / OVEST
    # --------------------------------------------------------

    else:

        if orientamento == "EST":

            dx = math.cos(phi)

        else:

            dx = -math.cos(phi)

        direzione = App.Vector(

            dx,
            math.sin(phi),
            0

        )

        distanza = p["distanza_nodus_parete"]

        centro = App.Vector(
            x0,
            y0,
            distanza
        )

        punto1 = centro - direzione * (
            lunghezza / 2.0
        )

        punto2 = centro + direzione * (
            lunghezza / 2.0
        )

        asta = Part.makeCylinder(

            raggio,
            lunghezza,

            punto1,
            direzione

        )

        supporto1 = Part.makeCylinder(

            raggio * 0.8,
            distanza,

            App.Vector(
                punto1.x,
                punto1.y,
                0
            ),

            App.Vector(0, 0, 1)

        )

        supporto2 = Part.makeCylinder(

            raggio * 0.8,
            distanza,

            App.Vector(
                punto2.x,
                punto2.y,
                0
            ),

            App.Vector(0, 0, 1)

        )

        nodus = Part.makeSphere(
            raggio * 1.8,
            centro
        )

        shape = Part.makeCompound([

            asta,
            supporto1,
            supporto2,
            nodus

        ])

    obj = doc.addObject(
        "Part::Feature",
        "Gnomone"
    )

    obj.Label = "Gnomone - " + orientamento

    obj.Shape = shape

    obj.ViewObject.ShapeColor = p["colore_gnomone"]

    gruppo.addObject(obj)

    return obj


def crea_riferimento_gnomone(doc, gruppo, p, x0, y0):

    z = p["quota_z_geometrie"] + 0.05
    proiezione = coordinate_proiezione_punta(p)
    punti_base = punti_attacco_gnomone(p, x0, y0)
    colore = (0.0, 0.0, 0.0)
    raggio = p["raggio_punti_riferimento_gnomone"]
    proiezione_interna = punto_nel_quadrante(
        proiezione[0],
        proiezione[1],
        p
    )
    attacchi_interni = all(
        punto_nel_quadrante(x, y, p)
        for x, y in punti_base
    )

    cerchi = [
        Part.makeCylinder(
            raggio,
            0.1,
            App.Vector(x, y, z),
            App.Vector(0, 0, 1)
        )
        for x, y in punti_base
    ]
    obj = doc.addObject(
        "Part::Feature",
        "RiferimentoGnomone"
    )

    obj.Label = "Punti attacco gnomone"
    obj.Shape = Part.makeCompound(cerchi)
    obj.ViewObject.ShapeColor = colore
    obj.ViewObject.LineColor = colore
    obj.ViewObject.LineWidth = p["spessore_linee"] + 0.5
    obj.addProperty(
        "App::PropertyBool",
        "EscludiDaInquadratura",
        "Visualizzazione"
    )
    obj.EscludiDaInquadratura = True
    obj.addProperty(
        "App::PropertyBool",
        "IncludiNelPDF",
        "Visualizzazione"
    )
    obj.IncludiNelPDF = attacchi_interni

    gruppo.addObject(obj)

    proiezione_obj = doc.addObject(
        "Part::Feature",
        "ProiezioneGnomone"
    )
    proiezione_obj.Label = "Proiezione punta gnomone"
    proiezione_obj.Shape = Part.makeCylinder(
        raggio,
        0.1,
        App.Vector(proiezione[0], proiezione[1], z),
        App.Vector(0, 0, 1)
    )
    proiezione_obj.ViewObject.ShapeColor = colore
    proiezione_obj.ViewObject.LineColor = colore
    proiezione_obj.ViewObject.LineWidth = p["spessore_linee"] + 0.5
    proiezione_obj.addProperty(
        "App::PropertyBool",
        "EscludiDaInquadratura",
        "Visualizzazione"
    )
    proiezione_obj.EscludiDaInquadratura = True
    proiezione_obj.addProperty(
        "App::PropertyBool",
        "IncludiNelPDF",
        "Visualizzazione"
    )
    proiezione_obj.IncludiNelPDF = True
    gruppo.addObject(proiezione_obj)

    punto_proiezione = App.Vector(
        proiezione[0],
        proiezione[1],
        z
    )
    for indice, (x, y) in enumerate(punti_base, start=1):
        punto_attacco = App.Vector(x, y, z)
        collegamento = crea_linea(
            doc,
            gruppo,
            "CollegamentoRiferimentoGnomone%d" % indice,
            punto_attacco,
            punto_proiezione,
            colore=colore,
            spessore=p["spessore_riferimento_gnomone"],
            tratteggio=(
                p["tratto_linee_orarie"],
                p["spazio_linee_orarie"]
            )
        )
        collegamento.addProperty(
            "App::PropertyBool",
            "EscludiDaInquadratura",
            "Visualizzazione"
        )
        collegamento.EscludiDaInquadratura = True
        collegamento.addProperty(
            "App::PropertyBool",
            "IncludiNelPDF",
            "Visualizzazione"
        )
        collegamento.IncludiNelPDF = (
            attacchi_interni
            and proiezione_interna
        )

    return obj


# ============================================================
# GENERAZIONE COMPLETA
# ============================================================

def crea(**modifiche):

    # Lettura parametri

    p = get_parametri(**modifiche)

    # Posizione attacco

    x0, y0 = coordinate_attacco(p)

    attacco_esterno = not (
        0 <= x0 <= p["larghezza"]
        and
        0 <= y0 <= p["altezza"]
    )

    if (
        p["orientamento_quadrante"] == "ORIZZONTALE"
        and abs(p["latitudine"]) < 0.0001
    ):

        raise ValueError(
            "La meridiana orizzontale richiede una latitudine diversa da zero"
        )

    # Nuovo documento

    doc = App.newDocument(
        "Meridiana_" + p["orientamento_quadrante"]
    )

    root = doc.addObject(
        "App::DocumentObjectGroup",
        "Meridiana"
    )

    root.Label = "MERIDIANA - " + p["orientamento_quadrante"]

    # Gruppi

    g_piastra = crea_gruppo(
        doc,
        root,
        "Quadrante",
        "01 - Quadrante"
    )

    g_ore = crea_gruppo(
        doc,
        root,
        "Ore",
        "02 - Linee orarie"
    )

    g_mesi = crea_gruppo(
        doc,
        root,
        "Mesi",
        "03 - Equinozi e solstizi"
    )

    g_lemniscata = crea_gruppo(
        doc,
        root,
        "Lemniscata",
        "04 - Lemniscate orarie"
    )

    g_punti = crea_gruppo(
        doc,
        root,
        "Punti",
        "05 - Punti orari"
    )

    g_gnomone = crea_gruppo(
        doc,
        root,
        "Gnomone",
        "06 - Gnomone"
    )

    # Piastra

    if p["crea_piastra"]:

        crea_piastra(
            doc,
            g_piastra,
            p
        )

    # Linee orarie

    crea_etichette_ore = p["crea_etichette_ore"]

    if p["crea_linee_orarie"] or crea_etichette_ore:

        crea_linee_orarie(
            doc,
            g_ore,
            p,
            x0,
            y0,
            p["crea_linee_orarie"]
        )

    # Curve stagionali

    crea_curve_calendariali(
        doc,
        g_mesi,
        p,
        x0,
        y0
    )

    # Lemniscata

    crea_lemniscate_orarie(
        doc,
        g_lemniscata,
        p,
        x0,
        y0
    )

    # Punti su date e orari specifici

    crea_punti_orari(
        doc,
        g_punti,
        p,
        x0,
        y0
    )

    # Gnomone

    if p["crea_riferimento_gnomone"]:

        crea_riferimento_gnomone(
            doc,
            g_gnomone,
            p,
            x0,
            y0
        )

    if p["crea_gnomone"]:

        crea_gnomone(
            doc,
            g_gnomone,
            p,
            x0,
            y0
        )

    # Titolo

    if p["crea_etichette_descrittive"]:

        crea_testo_nel_quadrante(

            doc,
            g_piastra,

            "MERIDIANA SOLARE",

            25,
            p["altezza"] - 40,

            p["quota_z_geometrie"],
            p["dimensione_titolo"],
            p

        )

        crea_informazioni_gnomone(
            doc,
            g_piastra,
            p,
            p["altezza"] - 125
        )

    # Ricalcolo

    doc.recompute()

    if p["esporta_pdf_scala_1_1"]:

        esporta_pdf_1_1(doc, p)

    if p["esporta_svg_scala_1_1"]:

        esporta_svg_1_1(doc, p)

    # Visualizzazione

    try:

        view = Gui.activeDocument().activeView()

        if p["orientamento_quadrante"] == "ORIZZONTALE":

            view.viewTop()

        else:

            view.viewAxonometric()

        riferimenti_nascosti = []
        for oggetto in doc.Objects:
            if (
                getattr(
                    oggetto,
                    "EscludiDaInquadratura",
                    False
                )
                and oggetto.ViewObject.Visibility
            ):
                oggetto.ViewObject.Visibility = False
                riferimenti_nascosti.append(oggetto)

        try:
            view.fitAll()
        finally:
            for oggetto in riferimenti_nascosti:
                oggetto.ViewObject.Visibility = True

    except Exception as errore:

        print("Visualizzazione:", errore)

    # Riepilogo

    phi = math.radians(p["latitudine"])

    print("")
    print("======================================")
    print("MERIDIANA GENERATA")
    print("======================================")

    print("Orientamento:", p["orientamento_quadrante"])

    print("Latitudine:", p["latitudine"])

    print("Longitudine:", p["longitudine"])

    print(
        "Quadrante:",
        p["larghezza"],
        "x",
        p["altezza"],
        "mm"
    )

    print("Punto attacco:", x0, y0)

    if attacco_esterno:
        print(
            "Avviso: il punto di attacco reale e' esterno "
            "al quadrante"
        )

    print("Ore disegnate:", ore_illuminate(p))

    print("Ora lemniscata:", p["ora_lemniscata"])

    print("Passo lemniscata:", p["passo_lemniscate_minuti"], "minuti")

    print("Periodo lemniscata:", p["periodo_lemniscata"])

    if p["modalita_diagnostica"]:

        print("Ore illuminate:", ore_illuminate(p))
        print(
            "Curve calendariali estese:",
            p["disegna_curve_oltre_illuminazione"]
        )
        print(
            "Analemmi estesi:",
            p["disegna_lemniscate_oltre_illuminazione"]
        )
        print(
            "Riferimento linee orarie:",
            p["riferimento_linee_orarie"]
        )

    if p["orientamento_quadrante"] == "SUD":

        print(
            "Sporgenza gnomone:",
            round(
                p["lunghezza_gnomone"] * math.cos(phi),
                2
            ),
            "mm"
        )

        print(
            "Abbassamento punta:",
            round(
                p["lunghezza_gnomone"] * math.sin(phi),
                2
            ),
            "mm"
        )

    elif p["orientamento_quadrante"] == "ORIZZONTALE":

        print(
            "Proiezione nord gnomone:",
            round(
                p["lunghezza_gnomone"] * math.cos(phi),
                2
            ),
            "mm"
        )

        print(
            "Altezza punta:",
            round(
                p["lunghezza_gnomone"] * abs(math.sin(phi)),
                2
            ),
            "mm"
        )

    else:

        print(
            "Stacco nodus:",
            p["distanza_nodus_parete"],
            "mm"
        )

        print(
            "Lunghezza asta polare:",
            p["lunghezza_gnomone"],
            "mm"
        )

    print("======================================")

    return doc
