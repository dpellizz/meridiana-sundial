
# ============================================================
# MERIDIANA FREECAD - GEOMETRIA
# ============================================================

import FreeCAD as App
import Part
import math

from astronomia import vettore_sole


def versori_quadrante(parametri):
    """Restituisce normale, asse X e asse Y del piano del quadrante."""
    inclinazione = math.radians(parametri["inclinazione"])
    est = math.radians(parametri["declinazione"])
    normale = (
        math.sin(inclinazione) * math.sin(est),
        -math.sin(inclinazione) * math.cos(est),
        math.cos(inclinazione),
    )
    asse_x = (math.cos(est), math.sin(est), 0.0)
    asse_y = (
        -math.cos(inclinazione) * math.sin(est),
        math.cos(inclinazione) * math.cos(est),
        math.sin(inclinazione),
    )

    return normale, asse_x, asse_y


def direzione_gnomone_generica(parametri):
    latitudine = math.radians(parametri["latitudine"])
    segno_nord = 1.0 if parametri["latitudine"] >= 0 else -1.0
    asse_terrestre = (
        0.0,
        segno_nord * math.cos(abs(latitudine)),
        math.sin(abs(latitudine)),
    )
    normale, _, _ = versori_quadrante(parametri)
    if _prodotto(asse_terrestre, normale) < 0.0:
        return tuple(-componente for componente in asse_terrestre)
    return asse_terrestre


def angolo_gnomone_quadrante(parametri):
    normale, _, _ = versori_quadrante(parametri)
    gnomone = direzione_gnomone_generica(parametri)
    componente_normale = abs(_prodotto(gnomone, normale))
    componente_normale = min(1.0, max(0.0, componente_normale))
    return math.degrees(math.asin(componente_normale))


def gnomone_rettangolare(parametri):
    angolo = angolo_gnomone_quadrante(parametri)
    return angolo <= parametri["angolo_limite_nodus_rettangolare"]


def _prodotto(vettore_a, vettore_b):
    return sum(a * b for a, b in zip(vettore_a, vettore_b))


def _punto_ombra_piano_inclinato(parametri, est, nord, alto):
    normale, asse_x, asse_y = versori_quadrante(parametri)
    lunghezza = parametri["lunghezza_gnomone"]

    # Il gnomone è inclinato tra la normale del quadrante e la verticale
    # (verticale) oppure verso Nord (orizzontale), in funzione della latitudine.
    gnomone = direzione_gnomone_generica(parametri)

    rettangolare = gnomone_rettangolare(parametri)
    if rettangolare:
        nodus = tuple(
            parametri["distanza_nodus_parete"] * componente
            for componente in normale
        )
    else:
        nodus = tuple(lunghezza * componente for componente in gnomone)
    sole = (est, nord, alto)
    denominatore = _prodotto(sole, normale)
    if abs(denominatore) <= 0.00001:
        return None

    parametro = _prodotto(nodus, normale) / denominatore
    punto = tuple(
        nodus[indice] - parametro * sole[indice]
        for indice in range(3)
    )
    return _prodotto(punto, asse_x), _prodotto(punto, asse_y)


# ============================================================
# CALCOLO DEL PUNTO D'OMBRA
#
# Restituisce X,Y relative al piede dello gnomone.
# Restituisce None se il Sole non illumina la superficie,
# salvo quando controlla_illuminazione è False.
# ============================================================

def sole_illumina_superficie(
    parametri,
    declinazione,
    angolo_orario
):

    est, nord, alto = vettore_sole(
        declinazione,
        angolo_orario,
        parametri["latitudine"]
    )

    if alto <= 0.00001:
        return False

    orientamento = parametri["orientamento_quadrante"]

    if orientamento == "SUD":
        return -nord > 0.00001

    if orientamento == "EST":
        return est > 0.00001

    if orientamento == "OVEST":
        return -est > 0.00001

    if orientamento in (
        "SUD",
        "EST",
        "OVEST",
        "NORD",
        "VERTICALE",
        "ORIZZONTALE",
        "ORIZZONTALE_INCLINATO",
    ):
        normale, _, _ = versori_quadrante(parametri)
        return _prodotto((est, nord, alto), normale) > 0.00001

    if orientamento == "ORIZZONTALE":
        return True

    raise ValueError(
        "Orientamento non riconosciuto"
    )


def punto_ombra(
    parametri,
    declinazione,
    angolo_orario,
    controlla_illuminazione=True
):

    phi = math.radians(parametri["latitudine"])

    orientamento = parametri["orientamento_quadrante"]

    L = parametri["lunghezza_gnomone"]

    H = angolo_orario
    delta = declinazione

    est, nord, alto = vettore_sole(
        delta,
        H,
        parametri["latitudine"]
    )

    if (
        controlla_illuminazione
        and not sole_illumina_superficie(parametri, delta, H)
    ):
        return None

    return _punto_ombra_piano_inclinato(parametri, est, nord, alto)

    # Il Sole deve essere sopra l'orizzonte

    # --------------------------------------------------------
    # MERIDIANA SUD
    # --------------------------------------------------------

    if orientamento == "SUD":

        # Normale esterna della parete verso sud

        D = -nord

        if controlla_illuminazione and D <= 0.00001:
            return None

        if not controlla_illuminazione and abs(D) <= 0.00001:
            return None

        # Altezza della punta dello gnomone

        K = L * math.cos(phi) / D

        # X positivo verso EST nella vista frontale

        x = K * math.cos(delta) * math.sin(H)

        # Y positivo verso l'alto

        y = -L * math.sin(phi) - K * alto

        return x, y

    # --------------------------------------------------------
    # MERIDIANA ORIZZONTALE
    #
    # X positivo EST
    # Y positivo NORD
    # --------------------------------------------------------

    if orientamento == "ORIZZONTALE":

        segno_nord = (
            1.0 if parametri["latitudine"] >= 0 else -1.0
        )

        # Coordinate della punta dello gnomone

        tip_y = (
            L * math.cos(phi) * segno_nord
        )

        tip_z = (
            L * abs(math.sin(phi))
        )

        if tip_z <= 0.00001:
            return None

        # Intersezione del raggio con il piano orizzontale

        t = tip_z / alto

        x = -t * est

        y = tip_y - t * nord

        return x, y

    # --------------------------------------------------------
    # MERIDIANA EST
    # --------------------------------------------------------

    distanza = parametri["distanza_nodus_parete"]

    if orientamento == "EST":

        normale = est

        orizzontale = nord

    # --------------------------------------------------------
    # MERIDIANA OVEST
    # --------------------------------------------------------

    elif orientamento == "OVEST":

        normale = -est

        orizzontale = -nord

    else:

        raise ValueError(
            "Orientamento non riconosciuto"
        )

    if controlla_illuminazione and normale <= 0.00001:
        return None

    if not controlla_illuminazione and abs(normale) <= 0.00001:
        return None

    x = -distanza * orizzontale / normale
    y = -distanza * alto / normale

    return x, y


# ============================================================
# CONTROLLO DEI LIMITI DEL QUADRANTE
# ============================================================

def punto_nel_quadrante(x, y, parametri):

    return (

        0.0 <= x <= parametri["larghezza"]

        and

        0.0 <= y <= parametri["altezza"]

    )


def segmento_nel_quadrante(
    x1,
    y1,
    x2,
    y2,
    parametri
):

    """Limita un segmento ai bordi del quadrante."""

    larghezza = parametri["larghezza"]
    altezza = parametri["altezza"]
    dx = x2 - x1
    dy = y2 - y1
    t_min = 0.0
    t_max = 1.0

    for componente, coordinata, bordo_minimo, bordo_massimo in (
        (dx, x1, 0.0, larghezza),
        (dy, y1, 0.0, altezza)
    ):

        if abs(componente) < 0.000000001:

            if coordinata < bordo_minimo or coordinata > bordo_massimo:
                return None

            continue

        t1 = (bordo_minimo - coordinata) / componente
        t2 = (bordo_massimo - coordinata) / componente

        if t1 > t2:
            t1, t2 = t2, t1

        t_min = max(t_min, t1)
        t_max = min(t_max, t2)

        if t_min > t_max:
            return None

    return (
        (x1 + t_min * dx, y1 + t_min * dy),
        (x1 + t_max * dx, y1 + t_max * dy)
    )


# ============================================================
# CREAZIONE LINEA
# ============================================================

def segmenti_tratteggiati(p1, p2, tratto, spazio):
    """Spezza il segmento p1-p2 in tratti di lunghezza `tratto`
    separati da spazi di lunghezza `spazio` (mm).

    Il tratteggio e' simmetrico: parte e termina con un tratto.
    """

    direzione = p2 - p1
    lunghezza = direzione.Length

    if lunghezza <= tratto:
        return [Part.makeLine(p1, p2)]

    direzione.normalize()

    # Numero di tratti che entrano, con spazi di larghezza uniforme
    n = int((lunghezza + spazio) // (tratto + spazio))
    n = max(n, 1)
    if n == 1:
        return [Part.makeLine(p1, p2)]
    passo = (lunghezza - tratto) / (n - 1)

    return [
        Part.makeLine(
            p1 + direzione * (i * passo),
            p1 + direzione * (i * passo + tratto)
        )
        for i in range(n)
    ]


def tratteggio_linee_orarie(p):
    """Restituisce (tratto, spazio) o None se le linee orarie
    sono continue."""

    if not p["linee_orarie_tratteggiate"]:
        return None

    return (p["tratto_linee_orarie"], p["spazio_linee_orarie"])


def crea_linea(
    doc,
    gruppo,
    nome,
    p1,
    p2,
    colore=(0, 0, 0),
    spessore=1.0,
    tratteggio=None
):

    if tratteggio is None:
        shape = Part.makeLine(p1, p2)
    else:
        shape = Part.makeCompound(
            segmenti_tratteggiati(p1, p2, *tratteggio)
        )

    obj = doc.addObject(
        "Part::Feature",
        nome
    )

    obj.Shape = shape

    obj.ViewObject.LineColor = colore

    obj.ViewObject.LineWidth = spessore

    gruppo.addObject(obj)

    return obj


# ============================================================
# CREAZIONE CURVA BSPLINE
# ============================================================

def crea_curva(
    doc,
    gruppo,
    nome,
    punti,
    colore=(0, 0.5, 0),
    spessore=2.0
):

    punti_puliti = []

    for punto in punti:

        if not punti_puliti:

            punti_puliti.append(punto)

            continue

        if (
            punto - punti_puliti[-1]
        ).Length > 0.001:

            punti_puliti.append(punto)

    if len(punti_puliti) < 2:
        return None

    if len(punti_puliti) == 2:

        shape = Part.makeLine(
            punti_puliti[0],
            punti_puliti[1]
        )

    else:

        spline = Part.BSplineCurve()

        spline.interpolate(
            Points=punti_puliti
        )

        shape = spline.toShape()

    obj = doc.addObject(
        "Part::Feature",
        nome
    )

    obj.Shape = shape

    obj.ViewObject.LineColor = colore

    obj.ViewObject.LineWidth = spessore

    gruppo.addObject(obj)

    return obj


# ============================================================
# CREAZIONE CURVE SUDDIVISE IN SEGMENTI
# Evita collegamenti artificiali fuori dal quadrante.
# ============================================================

def crea_segmenti_curva(
    doc,
    gruppo,
    nome,
    punti,
    colore,
    spessore
):

    segmenti = []

    segmento = []

    for punto in punti:

        if punto is None:

            if len(segmento) >= 2:
                segmenti.append(segmento)

            segmento = []

        else:

            segmento.append(punto)

    if len(segmento) >= 2:
        segmenti.append(segmento)

    risultato = []

    for indice, segmento in enumerate(segmenti):

        obj = crea_curva(
            doc,
            gruppo,
            nome + "_" + str(indice + 1),
            segmento,
            colore,
            spessore
        )

        if obj:
            risultato.append(obj)

    return risultato


# ============================================================
# CREAZIONE TESTI
# ============================================================

def crea_testo(
    doc,
    gruppo,
    testo,
    x,
    y,
    z=1.0,
    dimensione=12
):

    try:

        import Draft

        obj = Draft.make_text(
            [str(testo)],
            App.Vector(x, y, z)
        )

        gruppo.addObject(obj)

        try:
            obj.ViewObject.FontSize = dimensione
        except Exception:
            pass

        try:
            obj.ViewObject.TextColor = (
                0.05, 0.05, 0.05
            )
        except Exception:
            pass

        return obj

    except Exception as errore:

        print(
            "Impossibile creare testo:",
            testo,
            errore
        )

        return None
