"""Specchietto informativo della meridiana, riutilizzabile senza FreeCAD."""

import math
import textwrap

from astronomia import correzione_riferimento_minuti
from renderer_pdf import export_pdf
from scene import Line, Scene, Style, Text

LARGHEZZA_A4 = 210.0
ALTEZZA_A4 = 297.0
MARGINE_PAGINA = 15.0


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


def formatta_inclinazione(gradi):
    return "%g°" % gradi


def righe_gnomone(p, nodus_rettangolare):
    if nodus_rettangolare:
        return [
            "Altezza del nodus dal quadrante: %.1f mm"
            % p["distanza_nodus_parete"],
            "Larghezza della barra: %.1f mm" % p["lunghezza_gnomone"],
            "Diametro della barra: %.1f mm" % (2.0 * p["raggio_gnomone"]),
        ]

    if p["orientamento_quadrante"] not in ("SUD", "ORIZZONTALE"):
        return None

    lunghezza = p["lunghezza_gnomone"]
    latitudine = abs(p["latitudine"])
    phi = math.radians(latitudine)

    if p["orientamento_quadrante"] == "SUD":
        cateto_orizzontale = lunghezza * math.sin(phi)
        cateto_verticale = lunghezza * math.cos(phi)
        riferimento_angolo = "verticale"
        riferimento_complementare = "quadrante"
    else:
        cateto_orizzontale = lunghezza * math.cos(phi)
        cateto_verticale = lunghezza * math.sin(phi)
        riferimento_angolo = "quadrante"
        riferimento_complementare = "verticale"

    return [
        "Lunghezza: %.1f mm" % lunghezza,
        "Cateto orizzontale: %.1f mm" % cateto_orizzontale,
        "Cateto verticale: %.1f mm" % cateto_verticale,
        "Angolo dalla %s: %.1f gradi"
        % (riferimento_angolo, latitudine),
        "Angolo dal %s: %.1f gradi"
        % (riferimento_complementare, 90.0 - latitudine),
    ]


def righe_specchietto(p, nodus_rettangolare):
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
            "CEST – Central European Summer Time (UTC+2)",
            "Durante l'ora legale aggiungere un'ora alla lettura",
            "La meridiana non applica automaticamente il passaggio da CET a CEST",
        ]
    else:
        civili = [
            "Lettura riferita al CEST (UTC+2)",
            "CEST – Central European Summer Time (UTC+2): ora di riferimento",
            "CET – Central European Time (UTC+1)",
            "Durante l'ora solare togliere un'ora alla lettura",
            "La meridiana non applica automaticamente il passaggio da CEST a CET",
        ]

    sezioni = [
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
                "Inclinazione: "
                + formatta_inclinazione(p["inclinazione"]),
                "Declinazione: "
                + formatta_inclinazione(p["declinazione"]),
                "Dimensioni quadrante: %g x %g mm"
                % (p["larghezza"], p["altezza"]),
                "Tipo di gnomone: " + (
                    "nodus rettangolare"
                    if nodus_rettangolare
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
    ]

    righe = righe_gnomone(p, nodus_rettangolare)
    if righe is not None:
        indice = [titolo for titolo, _ in sezioni].index(
            "CARATTERISTICHE DEL QUADRANTE"
        ) + 1
        sezioni.insert(indice, ("GNOMONE", righe))

    return tuple(sezioni)


def pagina_specchietto(p, nodus_rettangolare):
    """Costruisce una pagina A4 con il dettaglio dello specchietto."""
    scena = Scene(LARGHEZZA_A4, ALTEZZA_A4)
    stile = Style()
    colore_separatore = (0.6, 0.6, 0.6)
    larghezza_testo = 90
    passo_riga = 5.2
    y = ALTEZZA_A4 - MARGINE_PAGINA - 6.0

    def aggiungi_testo(valore, dimensione, grassetto=False):
        scena.add(Text(
            layer="specchietto",
            style=stile,
            value=valore,
            x=MARGINE_PAGINA,
            y=y,
            size=dimensione,
            bold=grassetto,
        ))

    aggiungi_testo("Specchietto informativo della meridiana", 6.0, True)
    y -= 9.0
    for indice, (titolo, righe) in enumerate(
        righe_specchietto(p, nodus_rettangolare)
    ):
        if indice > 0:
            y -= 3.0
        aggiungi_testo(titolo, 4.2, True)
        scena.add(Line(
            layer="specchietto",
            style=Style(color=colore_separatore, width=0.2),
            x1=MARGINE_PAGINA,
            y1=y - 1.5,
            x2=LARGHEZZA_A4 - MARGINE_PAGINA,
            y2=y - 1.5,
        ))
        y -= 6.0
        for riga in righe:
            for linea in textwrap.wrap(
                riga, larghezza_testo, subsequent_indent="   "
            ):
                aggiungi_testo(linea, 3.6)
                y -= passo_riga
    return scena


def esporta_pdf_con_specchietto(scene, p, percorso):
    # Import locale: geometria importa FreeCAD, quindi va usata solo dopo
    # che standalone_backend.generate_scene ha installato gli stub.
    from geometria import gnomone_rettangolare

    export_pdf(
        scene,
        percorso,
        p["margine_pdf"],
        [pagina_specchietto(p, gnomone_rettangolare(p))],
    )
