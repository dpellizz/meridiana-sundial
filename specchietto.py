"""Specchietto informativo della meridiana, riutilizzabile senza FreeCAD."""

import io

from astronomia import correzione_riferimento_minuti
from renderer_pdf import export_pdf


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
    )


def testo_specchietto(p, nodus_rettangolare):
    blocchi = []
    for titolo, righe in righe_specchietto(p, nodus_rettangolare):
        blocchi.append("\n".join([titolo] + righe))
    return "\n\n".join(blocchi)


def aggiungi_nota_specchietto_pdf(
    percorso, p, nodus_rettangolare, pagina_altezza, margine
):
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
        text=testo_specchietto(p, nodus_rettangolare),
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


def esporta_pdf_con_specchietto(scene, p, percorso):
    # Import locale: geometria importa FreeCAD, quindi va usata solo dopo
    # che standalone_backend.generate_scene ha installato gli stub.
    from geometria import gnomone_rettangolare

    margine = p["margine_pdf"]
    export_pdf(scene, percorso, margine)
    aggiungi_nota_specchietto_pdf(
        percorso,
        p,
        gnomone_rettangolare(p),
        scene.height + 2 * margine,
        margine,
    )
