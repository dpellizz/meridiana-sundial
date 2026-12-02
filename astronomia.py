
# ============================================================
# MERIDIANA FREECAD - ASTRONOMIA
# ============================================================

import math
import calendar


# ============================================================
# ANGOLO ANNUALE
# ============================================================

def angolo_gamma(giorno, anno):
    """Converte il giorno dell'anno in un angolo (radianti, 0 - 2*pi).

    E' la variabile di base delle serie di Fourier usate per
    declinazione ed equazione del tempo.
    """

    giorni_anno = 366 if calendar.isleap(anno) else 365

    return (
        2.0 * math.pi * (giorno - 1)
        / giorni_anno
    )


# ============================================================
# DECLINAZIONE SOLARE
# Risultato in radianti
# ============================================================

def declinazione_solare(giorno, anno):
    """Declinazione del Sole in radianti (circa +-23,44 gradi).

    Approssimazione di Spencer: serie di Fourier con 3 armoniche.
    """

    g = angolo_gamma(giorno, anno)

    delta = (

        0.006918

        - 0.399912 * math.cos(g)

        + 0.070257 * math.sin(g)

        - 0.006758 * math.cos(2 * g)

        + 0.000907 * math.sin(2 * g)

        - 0.002697 * math.cos(3 * g)

        + 0.001480 * math.sin(3 * g)

    )

    return delta


# ============================================================
# EQUAZIONE DEL TEMPO
# Risultato in minuti
# ============================================================

def equazione_del_tempo(giorno, anno):
    """Differenza in minuti tra tempo solare apparente e medio.

    Oscilla tra circa -14 e +16 minuti; e' all'origine della
    forma a "8" della lemniscata.
    """

    g = angolo_gamma(giorno, anno)

    # 229.18 = 1440 / (2*pi): da radianti a minuti
    E = 229.18 * (

        0.000075

        + 0.001868 * math.cos(g)

        - 0.032077 * math.sin(g)

        - 0.014615 * math.cos(2 * g)

        - 0.040849 * math.sin(2 * g)

    )

    return E


# ============================================================
# VETTORE SOLARE
#
# EST, NORD, ALTO
# Angolo orario positivo nel pomeriggio.
# ============================================================

def vettore_sole(declinazione, angolo_orario, latitudine):
    """Versore del Sole in coordinate locali (est, nord, alto).

    Trasforma declinazione e angolo orario (radianti) in coordinate
    orizzontali, in base alla latitudine (gradi).
    """

    phi = math.radians(latitudine)

    delta = declinazione
    H = angolo_orario

    est = (
        -math.cos(delta) * math.sin(H)
    )

    nord = (

        math.cos(phi) * math.sin(delta)

        - math.sin(phi)
        * math.cos(delta)
        * math.cos(H)

    )

    alto = (

        math.sin(phi) * math.sin(delta)

        + math.cos(phi)
        * math.cos(delta)
        * math.cos(H)

    )

    return est, nord, alto


# ============================================================
# ANGOLO ORARIO PER LA LEMNISCATA
# ============================================================

def correzione_riferimento_minuti(parametri, riferimento):
    """Correzione in minuti rispetto al tempo solare medio locale.

    Include la differenza tra longitudine del luogo e meridiano del
    fuso (4 minuti per grado) e, per "CEST", l'ora legale (-60 min).
    """

    if riferimento == "solare_medio_locale":
        return 0.0

    minuti = 4.0 * (
        parametri["longitudine"]
        - parametri["meridiano_centrale_fuso"]
    )

    if riferimento == "CEST":
        minuti -= 60.0

    return minuti


def angolo_orario_ora(ora, parametri):
    """Angolo orario (radianti) di un'ora data, senza equazione del tempo.

    Usato per le linee orarie, che non dipendono dal giorno.
    """

    minuti = (
        (ora - 12.0) * 60.0
        + correzione_riferimento_minuti(
            parametri,
            parametri["riferimento_linee_orarie"]
        )
    )

    return math.radians(minuti * 0.25)


def angolo_orario_lemniscata(giorno, parametri):
    """Angolo orario (radianti) del Sole all'ora fissa della lemniscata.

    Include l'equazione del tempo del giorno, quindi varia durante
    l'anno e disegna la lemniscata.
    """

    anno = parametri["anno"]

    ora = parametri["ora_lemniscata"]

    E = equazione_del_tempo(
        giorno,
        anno
    )

    # Riferimento: tempo solare medio locale

    minuti = (ora - 12.0) * 60.0 + E

    minuti += correzione_riferimento_minuti(
        parametri,
        parametri["riferimento_temporale_lemniscate"]
    )

    # 15 gradi per ora = 0.25 gradi per minuto

    return math.radians(minuti * 0.25)


# ============================================================
# CONVERSIONE ORA SOLARE APPARENTE -> ORA CIVILE
# ============================================================

def conversione_ora_civile(ora_solare, giorno, parametri):
    """Converte un'ora solare apparente (ore decimali) in ora civile.

    Sottrae l'equazione del tempo e la correzione del riferimento
    scelto per la lemniscata.
    """

    E = equazione_del_tempo(
        giorno,
        parametri["anno"]
    )

    riferimento = parametri["riferimento_temporale_lemniscate"]

    correzione_riferimento = correzione_riferimento_minuti(
        parametri,
        riferimento
    )

    return (

        ora_solare

        - E / 60.0

        - correzione_riferimento / 60.0

    )
