
# ============================================================
# MERIDIANA FREECAD - PARAMETRI GENERALI
# ============================================================

import datetime
import math
from copy import deepcopy
from pprint import pprint

try:
    from profili_local import PROFILI, PROFILO_ATTIVO
except ModuleNotFoundError as error:
    if error.name != "profili_local":
        raise
    from profili import PROFILI, PROFILO_ATTIVO


PARAMETRI = {

    # --------------------------------------------------------
    # POSIZIONE GEOGRAFICA
    # --------------------------------------------------------
    # Latitudine geografica in gradi decimali (-90, 90).
    # Nord positivo, Sud negativo.
    #
    # Longitudine geografica in gradi decimali (-180, 180).
    # Est positivo, Ovest negativo.
    #
    "latitudine": 41.890251,
    "longitudine": 12.492373,

    # Dati descrittivi per lo specchietto informativo. None indica
    # un dato non disponibile e viene riportato come tale.
    # Altitudine in metri sul livello del mare.
    "localita": "Colosseo, Roma",
    "paese": "Italia",
    "altitudine": 48.0,
    "autore": None,
    "anno_realizzazione": None,
    
    # --------------------------------------------------------
    # INCLINAZIONI DEL QUADRANTE
    # --------------------------------------------------------

    # Inclinazione del piano rispetto all'orizzontale: da 0
    # (orizzontale) a 90 (verticale).
    "inclinazione": 90.0,

    # Declinazione: azimut della normale del quadrante misurato dal
    # meridiano sud, da -180 a 180 gradi. 0 = Sud, +90 = Est,
    # -90 = Ovest, +-180 = Nord.
    "declinazione": 0.0,

    # --------------------------------------------------------
    # DIMENSIONI QUADRANTE (mm)
    # --------------------------------------------------------

    # Larghezza del quadrante lungo l'asse X, in mm.
    "larghezza": 600.0,

    # Altezza del quadrante lungo l'asse Y, in mm.
    "altezza": 0.0,

    # Spessore della piastra, in mm.
    "spessore_piastra": 1.0,

    # --------------------------------------------------------
    # POSIZIONE PROIEZIONE PUNTA GNOMONE
    # --------------------------------------------------------

    # Quota verticale della proiezione della punta.
    # E' una frazione dell'altezza: 0 = bordo inferiore,
    # 1 = bordo superiore.
    "posizione_y_punta_gnomone": 90.0,

    # Posizione orizzontale della proiezione della punta come frazione
    # della larghezza: 0 = bordo sinistro, 1 = destro.
    "posizione_x_punta_gnomone": 0.5,

    # --------------------------------------------------------
    # GNOMONE (mm)
    # --------------------------------------------------------

    # Altezza dello gnomone dal quadrante, in mm.
    "altezza_gnomone": 60.0,

    # Raggio del cilindro dello gnomone, in mm.
    "raggio_gnomone": 1.0,

    # Raggio dei punti di riferimento dello gnomone, in mm.
    "raggio_punti_riferimento_gnomone": 0.5,

    # Soglia angolare per la scelta del gnomone.
    # Angolo effettivo <= soglia: nodus rettangolare.
    # Angolo effettivo > soglia: stilo classico.
    "angolo_limite_nodus_rettangolare": 1.0,

    # --------------------------------------------------------
    # CURVE CALENDARIALI
    # --------------------------------------------------------

    # Anno usato per declinazione solare, analemmi e date.
    "anno": 2026,

    # Elenco delle curve calendariali da disegnare.
    # Ogni elemento e':
    # (etichetta, mese, giorno, declinazione_gradi).
    #
    # Se declinazione_gradi e' None, viene calcolata dalla
    # data. Se e' un numero, viene usata quella declinazione
    # in gradi; 0.0 rappresenta la curva teorica degli
    # equinozi.
    #
    # Le date non devono essere duplicate.
    "definizioni_curve_calendariali": [

        ("EQUI PRIMAVERA", 3, 20, 0.0),
        
        ("SOLSTIZIO ESTIVO", 6, 21, None),

        ("EQUI AUTUNNO", 9, 23, 0.0),

        ("SOLSTIZIO INVERNALE", 12, 21, None),

    ],

    # Numero di campioni per ogni curva calendariale.
    # Valori maggiori producono curve piu' regolari ma
    # richiedono piu' tempo per la generazione.
    "campioni_curve": 100,

    # Se True, estende le curve secondo la geometria solare
    # anche oltre i periodi di illuminazione effettiva.
    # I tratti fuori dalla piastra vengono comunque esclusi.
    "disegna_curve_oltre_illuminazione": True,

    # Elenco degli istanti da rappresentare con un punto.
    # Ogni elemento e':
    # (mese, giorno, ora, minuto).
    "istanti_da_rappresentare": [
        (3,7, 12, 00),
        (11,18,12,00),
        (8, 2, 12, 00),
        (7, 17, 12, 00),
        (12,31,12,00),
        (11,12,12,00)
    ],

    # Diametro dei punti sul quadrante, in mm.
    "diametro_punti_data": 0.2,

    # --------------------------------------------------------
    # LEMNISCATE ORARIE
    # --------------------------------------------------------

    # Se True, disegna le lemniscate orarie.
    "crea_lemniscate_orarie": True,

    # Se True, crea una lemniscata separata per ogni ora
    # in cui la superficie e' illuminata almeno un giorno
    # dell'anno. Se False, usa solo ora_lemniscata.
    "lemniscate_per_ogni_ora_illuminata": True,

    # Se True, disegna l'intera lemniscata geometrica, anche nei
    # tratti in cui il Sole non illumina la superficie.
    # I tratti fuori dalla piastra vengono comunque esclusi.
    "disegna_lemniscate_oltre_illuminazione": False,

    # Ora della singola lemniscata, in ore decimali.
    # None seleziona automaticamente:
    # SUD = 12
    # EST = 9
    # OVEST = 15
    # ORIZZONTALE = 12
    "ora_lemniscata": 12,

    # Intervallo tra gli analemmi quando sono attive tutte
    # le ore illuminate. Valori ammessi: 60, 30, 15 oppure
    # 5 minuti.
    "passo_lemniscate_minuti": 30,

    # Numero di campioni nell'arco di ogni giorno per ciascun
    # lemniscata. 1 mantiene un campione al giorno.
    "campioni_giornalieri_lemniscata": 4,

    # Periodo della lemniscata:
    # anno_intero, solstizio_invernale_estivo oppure
    # solstizio_estivo_invernale. Gli estremi sono inclusi.
    "periodo_lemniscata": "anno_intero",

    # Riferimento temporale di linee orarie e lemniscate:
    # solare_medio_locale, CET oppure CEST.
    "riferimento_orario": "CET",

    # Meridiano centrale del fuso, in gradi di longitudine.
    # Usato solo con CET o CEST; per l'Italia e' 15 gradi Est.
    "meridiano_centrale_fuso": 15.0,

    # --------------------------------------------------------
    # CREAZIONE OGGETTI
    # --------------------------------------------------------

    # Se True, crea le linee orarie.
    "crea_linee_orarie": True,

    # Se True, crea la piastra del quadrante.
    "crea_piastra": True,

    # Se True, crea lo gnomone 3D.
    "crea_gnomone": True,

    # Se True, evidenzia in 2D i punti di attacco e la proiezione
    # della punta dello gnomone.
    "crea_riferimento_gnomone": True,

    # Se True, esporta il quadrante in un PDF a scala 1:1.
    "esporta_pdf_scala_1_1": True,

    # Percorso del PDF esportato, relativo o assoluto.
    "percorso_pdf": "/Users/dpellizz/Downloads/meridiana_1_1.pdf",

    # Margine su ciascun lato della pagina PDF, in mm.
    "margine_pdf": 15.0,

    # Se True, esporta il quadrante in un SVG a scala 1:1.
    "esporta_svg_scala_1_1": True,

    # Percorso dell'SVG esportato, relativo o assoluto.
    "percorso_svg": "/Users/dpellizz/Downloads/meridiana_1_1.svg",

    # Se True, crea titolo e informazioni descrittive.
    "crea_etichette_descrittive": False,

    # Se True, crea le etichette delle ore.
    "crea_etichette_ore": False,

    # Se True, crea le etichette di equinozi, solstizi e date
    # calendariali.
    "crea_etichette_curve": False,

    # --------------------------------------------------------
    # VISUALIZZAZIONE
    # --------------------------------------------------------

    # Quota Z comune di linee, curve e testi stampabili, in mm.
    "quota_z_geometrie": 0.0,

    # Spessore grafico delle linee in FreeCAD.
    "spessore_linee": 5.0,

    # Spessore della linea di collegamento dei riferimenti dello
    # gnomone in FreeCAD.
    "spessore_riferimento_gnomone": 1.0,

    # Spessore delle sole linee orarie. La linea di mezzogiorno
    # e' disegnata 0.8 piu' spessa.
    "spessore_linee_orarie": 0.5,

    # Se True, le linee orarie sono tratteggiate.
    "linee_orarie_tratteggiate": True,

    # Se True, ogni linea oraria e' limitata al tratto compreso tra
    # le ombre dei due solstizi. Per EST e OVEST questo e' gia'
    # il comportamento standard.
    "limita_linee_orarie_ai_solstizi": True,

    # Lunghezza del tratto e dello spazio del tratteggio, in mm.
    "tratto_linee_orarie": 10.0,
    "spazio_linee_orarie": 5.0,

    # Spessore grafico degli analemmi in FreeCAD.
    "spessore_lemniscate": 2.0,

    # Distanza aggiuntiva delle etichette dalle geometrie, in mm.
    "margine_etichette": 1.0,

    # Dimensione delle etichette di ore e curve, in mm.
    "dimensione_testo": 5.0,

    # Dimensione del titolo e delle informazioni del quadrante, in mm.
    "dimensione_titolo": 5.0,

    # Se True, stampa nel report le ore illuminate e le
    # principali scelte geometriche e temporali.
    "modalita_diagnostica": False,

    # Colore RGB della piastra, componenti tra 0 e 1.
    "colore_piastra": (1.00, 1.00, 1.00),

    # Colore RGB delle linee orarie.
    #"colore_linee_orarie": (0.12, 0.20, 0.38),
    "colore_linee_orarie": (0.0, 0.0, 0.0),

    # Colore RGB della linea di mezzogiorno.
    "colore_mezzogiorno": (0.80, 0.12, 0.08),

    # Colore RGB delle curve calendariali.
    #"colore_curve_calendariali": (0.15, 0.48, 0.24),
    "colore_curve_calendariali": (0.0, 0.0, 0.0),

    # Colore RGB degli analemmi.
    #"colore_lemniscate": (0.75, 0.08, 0.60),
    "colore_lemniscate": (1.0, 0.00, 0.00),

    # Colori RGB per distinguere mezzore, quarti d'ora e intervalli
    # di cinque minuti quando vengono disegnati più analemmi.
    "colore_lemniscate_mezzore": (0.10, 0.35, 0.80),
    "colore_lemniscate_15_minuti": (0.15, 0.60, 0.25),
    "colore_lemniscate_5_minuti": (0.45, 0.45, 0.45),

    # Colore RGB dello gnomone.
    "colore_gnomone": (0.72, 0.72, 0.76),

}


# ============================================================
# CONFIGURAZIONE ORGANIZZATA
# ============================================================

CONFIGURAZIONE = {
    "luogo": {
        "latitudine": PARAMETRI["latitudine"],
        "longitudine": PARAMETRI["longitudine"],
        "localita": PARAMETRI["localita"],
        "paese": PARAMETRI["paese"],
        "altitudine": PARAMETRI["altitudine"],
    },
    "realizzazione": {
        "autore": PARAMETRI["autore"],
        "anno_realizzazione": PARAMETRI["anno_realizzazione"],
    },
    "quadrante": {
        "inclinazione": PARAMETRI["inclinazione"],
        "declinazione": PARAMETRI["declinazione"],
        "larghezza": PARAMETRI["larghezza"],
        "altezza": PARAMETRI["altezza"],
        "spessore_piastra": PARAMETRI["spessore_piastra"],
    },
    "gnomone": {
        "altezza_gnomone": PARAMETRI[
            "altezza_gnomone"
        ],
        "raggio": PARAMETRI["raggio_gnomone"],
        "raggio_punti_riferimento": PARAMETRI[
            "raggio_punti_riferimento_gnomone"
        ],
        "angolo_limite_nodus_rettangolare": PARAMETRI[
            "angolo_limite_nodus_rettangolare"
        ],
        "posizione_punta": {
            "posizione_x": PARAMETRI["posizione_x_punta_gnomone"],
            "posizione_y": PARAMETRI["posizione_y_punta_gnomone"],
        },
    },
    "curve_calendariali": {
        "definizioni": [
            {
                "etichetta": etichetta,
                "mese": mese,
                "giorno": giorno,
                "declinazione": declinazione,
            }
            for etichetta, mese, giorno, declinazione
            in PARAMETRI["definizioni_curve_calendariali"]
        ],
        "campioni": PARAMETRI["campioni_curve"],
        "oltre_illuminazione": PARAMETRI[
            "disegna_curve_oltre_illuminazione"
        ],
    },
    "punti_data": {
        "istanti": PARAMETRI["istanti_da_rappresentare"],
        "diametro": PARAMETRI["diametro_punti_data"],
    },
    "lemniscate": {
        "abilitato": PARAMETRI["crea_lemniscate_orarie"],
        "per_ogni_ora_illuminata": PARAMETRI[
            "lemniscate_per_ogni_ora_illuminata"
        ],
        "oltre_illuminazione": PARAMETRI[
            "disegna_lemniscate_oltre_illuminazione"
        ],
        "ora": PARAMETRI["ora_lemniscata"],
        "passo_minuti": PARAMETRI["passo_lemniscate_minuti"],
        "campioni_giornalieri": PARAMETRI[
            "campioni_giornalieri_lemniscata"
        ],
        "periodo": PARAMETRI["periodo_lemniscata"],
    },
    "tempo": {
        "anno": PARAMETRI["anno"],
        "riferimento_orario": PARAMETRI["riferimento_orario"],
        "meridiano_centrale_fuso": PARAMETRI["meridiano_centrale_fuso"],
    },
    "output": {
        "linee_orarie": PARAMETRI["crea_linee_orarie"],
        "piastra": PARAMETRI["crea_piastra"],
        "gnomone": PARAMETRI["crea_gnomone"],
        "riferimento_gnomone": PARAMETRI["crea_riferimento_gnomone"],
    },
    "pdf": {
        "esporta_scala_1_1": PARAMETRI["esporta_pdf_scala_1_1"],
        "percorso": PARAMETRI["percorso_pdf"],
        "margine": PARAMETRI["margine_pdf"],
    },
    "svg": {
        "esporta_scala_1_1": PARAMETRI["esporta_svg_scala_1_1"],
        "percorso": PARAMETRI["percorso_svg"],
    },
    "etichette": {
        "descrittive": PARAMETRI["crea_etichette_descrittive"],
        "linee_orarie": PARAMETRI["crea_etichette_ore"],
        "curve_calendariali": PARAMETRI["crea_etichette_curve"],
    },
    "stile": {
        "quota_z_geometrie": PARAMETRI["quota_z_geometrie"],
        "spessore_linee": PARAMETRI["spessore_linee"],
        "spessore_riferimento_gnomone": PARAMETRI[
            "spessore_riferimento_gnomone"
        ],
        "spessore_linee_orarie": PARAMETRI["spessore_linee_orarie"],
        "linee_orarie_tratteggiate": PARAMETRI["linee_orarie_tratteggiate"],
        "limita_linee_orarie_ai_solstizi": PARAMETRI["limita_linee_orarie_ai_solstizi"],
        "tratto_linee_orarie": PARAMETRI["tratto_linee_orarie"],
        "spazio_linee_orarie": PARAMETRI["spazio_linee_orarie"],
        "spessore_lemniscate": PARAMETRI["spessore_lemniscate"],
        "margine_etichette": PARAMETRI["margine_etichette"],
        "dimensione_testo": PARAMETRI["dimensione_testo"],
        "dimensione_titolo": PARAMETRI["dimensione_titolo"],
    },
    "diagnostica": {
        "abilitata": PARAMETRI["modalita_diagnostica"],
    },
    "colori": {
        "piastra": PARAMETRI["colore_piastra"],
        "linee_orarie": PARAMETRI["colore_linee_orarie"],
        "mezzogiorno": PARAMETRI["colore_mezzogiorno"],
        "curve_calendariali": PARAMETRI["colore_curve_calendariali"],
        "lemniscate": PARAMETRI["colore_lemniscate"],
        "lemniscate_mezzore": PARAMETRI["colore_lemniscate_mezzore"],
        "lemniscate_15_minuti": PARAMETRI["colore_lemniscate_15_minuti"],
        "lemniscate_5_minuti": PARAMETRI["colore_lemniscate_5_minuti"],
        "gnomone": PARAMETRI["colore_gnomone"],
    },
}

def _unisci_configurazione(base, modifiche):

    risultato = deepcopy(base)

    for nome, valore in modifiche.items():

        if nome not in risultato:
            raise ValueError(
                "Chiave di configurazione non riconosciuta: "
                + nome
            )

        if (
            isinstance(risultato[nome], dict)
            and isinstance(valore, dict)
        ):
            risultato[nome] = _unisci_configurazione(
                risultato[nome],
                valore
            )
        else:
            risultato[nome] = valore

    return risultato


def _verifica_numero(
    valore,
    nome,
    minimo=None,
    massimo=None,
    intero=False,
):

    tipo_valido = (
        isinstance(valore, int)
        if intero
        else isinstance(valore, (int, float))
    )

    if (
        isinstance(valore, bool)
        or not tipo_valido
        or not math.isfinite(valore)
        or (minimo is not None and valore < minimo)
        or (massimo is not None and valore > massimo)
    ):
        raise ValueError(nome + " non valido")

    return valore


def _verifica_data(mese, giorno, anno, nome):

    if (
        isinstance(mese, bool)
        or not isinstance(mese, int)
        or isinstance(giorno, bool)
        or not isinstance(giorno, int)
    ):
        raise ValueError(nome + " non valida")

    try:
        return datetime.date(anno, mese, giorno)
    except ValueError as errore:
        raise ValueError(nome + " non valida") from errore


def _appiattisci_configurazione(configurazione):

    luogo = configurazione["luogo"]
    realizzazione = configurazione["realizzazione"]
    quadrante = configurazione["quadrante"]
    gnomone = configurazione["gnomone"]
    posizione_punta = gnomone["posizione_punta"]
    curve = configurazione["curve_calendariali"]
    punti = configurazione["punti_data"]
    lemniscate = configurazione["lemniscate"]
    tempo = configurazione["tempo"]
    output = configurazione["output"]
    pdf = configurazione["pdf"]
    svg = configurazione["svg"]
    etichette = configurazione["etichette"]
    stile = configurazione["stile"]
    diagnostica = configurazione["diagnostica"]
    colori = configurazione["colori"]

    definizioni_curve_calendariali = [
        (
            voce["etichetta"],
            voce["mese"],
            voce["giorno"],
            voce["declinazione"],
        )
        for voce in curve["definizioni"]
    ]

    return {
        "latitudine": luogo["latitudine"],
        "longitudine": luogo["longitudine"],
        "localita": luogo["localita"],
        "paese": luogo["paese"],
        "altitudine": luogo["altitudine"],
        "autore": realizzazione["autore"],
        "anno_realizzazione": realizzazione["anno_realizzazione"],
        "anno": tempo["anno"],
        "inclinazione": quadrante["inclinazione"],
        "declinazione": quadrante["declinazione"],
        "larghezza": quadrante["larghezza"],
        "altezza": quadrante["altezza"],
        "spessore_piastra": quadrante["spessore_piastra"],
        "posizione_x_punta_gnomone": posizione_punta["posizione_x"],
        "posizione_y_punta_gnomone": posizione_punta["posizione_y"],
        "altezza_gnomone": gnomone[
            "altezza_gnomone"
        ],
        "raggio_gnomone": gnomone["raggio"],
        "raggio_punti_riferimento_gnomone": gnomone[
            "raggio_punti_riferimento"
        ],
        "angolo_limite_nodus_rettangolare": gnomone[
            "angolo_limite_nodus_rettangolare"
        ],
        "definizioni_curve_calendariali": definizioni_curve_calendariali,
        "campioni_curve": curve["campioni"],
        "disegna_curve_oltre_illuminazione": curve[
            "oltre_illuminazione"
        ],
        "istanti_da_rappresentare": punti["istanti"],
        "diametro_punti_data": punti["diametro"],
        "crea_lemniscate_orarie": lemniscate["abilitato"],
        "lemniscate_per_ogni_ora_illuminata": lemniscate[
            "per_ogni_ora_illuminata"
        ],
        "disegna_lemniscate_oltre_illuminazione": lemniscate[
            "oltre_illuminazione"
        ],
        "ora_lemniscata": lemniscate["ora"],
        "passo_lemniscate_minuti": lemniscate["passo_minuti"],
        "campioni_giornalieri_lemniscata": lemniscate[
            "campioni_giornalieri"
        ],
        "periodo_lemniscata": lemniscate["periodo"],
        "riferimento_orario": tempo["riferimento_orario"],
        "meridiano_centrale_fuso": tempo["meridiano_centrale_fuso"],
        "crea_linee_orarie": output["linee_orarie"],
        "crea_piastra": output["piastra"],
        "crea_gnomone": output["gnomone"],
        "crea_riferimento_gnomone": output["riferimento_gnomone"],
        "esporta_pdf_scala_1_1": pdf["esporta_scala_1_1"],
        "percorso_pdf": pdf["percorso"],
        "margine_pdf": pdf["margine"],
        "esporta_svg_scala_1_1": svg["esporta_scala_1_1"],
        "percorso_svg": svg["percorso"],
        "crea_etichette_descrittive": etichette["descrittive"],
        "crea_etichette_ore": etichette["linee_orarie"],
        "crea_etichette_curve": etichette["curve_calendariali"],
        "quota_z_geometrie": stile["quota_z_geometrie"],
        "spessore_linee": stile["spessore_linee"],
        "spessore_riferimento_gnomone": stile[
            "spessore_riferimento_gnomone"
        ],
        "spessore_linee_orarie": stile["spessore_linee_orarie"],
        "linee_orarie_tratteggiate": stile["linee_orarie_tratteggiate"],
        "limita_linee_orarie_ai_solstizi": stile["limita_linee_orarie_ai_solstizi"],
        "tratto_linee_orarie": stile["tratto_linee_orarie"],
        "spazio_linee_orarie": stile["spazio_linee_orarie"],
        "spessore_lemniscate": stile["spessore_lemniscate"],
        "margine_etichette": stile["margine_etichette"],
        "dimensione_testo": stile["dimensione_testo"],
        "dimensione_titolo": stile["dimensione_titolo"],
        "modalita_diagnostica": diagnostica["abilitata"],
        "colore_piastra": colori["piastra"],
        "colore_linee_orarie": colori["linee_orarie"],
        "colore_mezzogiorno": colori["mezzogiorno"],
        "colore_curve_calendariali": colori["curve_calendariali"],
        "colore_lemniscate": colori["lemniscate"],
        "colore_lemniscate_mezzore": colori["lemniscate_mezzore"],
        "colore_lemniscate_15_minuti": colori["lemniscate_15_minuti"],
        "colore_lemniscate_5_minuti": colori["lemniscate_5_minuti"],
        "colore_gnomone": colori["gnomone"],
    }


# ============================================================
# VALIDAZIONE E LETTURA PARAMETRI
# ============================================================

def get_parametri(**modifiche):

    nome_profilo = modifiche.pop("profilo", None)

    if nome_profilo is not None:
        if (
            not isinstance(nome_profilo, str)
            or nome_profilo not in PROFILI
        ):
            raise ValueError(
                "Profilo non valido: %s"
                % nome_profilo
            )

    configurazione_base = CONFIGURAZIONE

    if nome_profilo is not None:
        configurazione_base = _unisci_configurazione(
            configurazione_base,
            PROFILI[nome_profilo]
        )

    nomi_piatti = {
        nome for nome in modifiche
        if nome in PARAMETRI
    }
    nomi_annidati = set(modifiche) - nomi_piatti

    if nomi_piatti and nomi_annidati:
        raise ValueError(
            "Non combinare parametri piatti e configurazione annidata"
        )

    if nomi_piatti:
        if nome_profilo is None:
            p = deepcopy(PARAMETRI)
        else:
            p = _appiattisci_configurazione(
                configurazione_base
            )
        p.update(modifiche)
    else:
        configurazione = _unisci_configurazione(
            configurazione_base,
            modifiche
        )
        p = _appiattisci_configurazione(configurazione)

    # Linee orarie e lemniscate condividono lo stesso riferimento.
    p["riferimento_temporale_lemniscate"] = p["riferimento_orario"]
    p["riferimento_linee_orarie"] = p["riferimento_orario"]

    _verifica_numero(
        p["inclinazione"],
        "Inclinazione: usare gradi tra 0 e 90",
        0.0,
        90.0,
    )
    _verifica_numero(
        p["declinazione"],
        "Declinazione: usare gradi tra -180 e 180",
        -180.0,
        180.0,
    )

    inclinazione = p["inclinazione"]
    declinazione = p["declinazione"]
    p["tipo_quadrante"] = (
        "VERTICALE" if inclinazione == 90.0 else "ORIZZONTALE"
    )
    if inclinazione == 90.0:
        if declinazione == 0:
            orientamento = "SUD"
        elif declinazione == 90:
            orientamento = "EST"
        elif declinazione == -90:
            orientamento = "OVEST"
        elif abs(declinazione) == 180:
            orientamento = "NORD"
        else:
            orientamento = "VERTICALE"
    elif inclinazione == 0 and declinazione == 0:
        orientamento = "ORIZZONTALE"
    else:
        orientamento = "ORIZZONTALE_INCLINATO"
    p["orientamento_quadrante"] = orientamento

    # Coordinate geografiche

    _verifica_numero(p["latitudine"], "Latitudine", -90.0, 90.0)
    _verifica_numero(p["longitudine"], "Longitudine", -180.0, 180.0)
    if not -90.0 < p["latitudine"] < 90.0:
        raise ValueError("Latitudine non valida")

    # Dimensioni

    _verifica_numero(p["larghezza"], "Larghezza quadrante", 0.0)
    _verifica_numero(p["altezza"], "Altezza quadrante", 0.0)
    _verifica_numero(p["spessore_piastra"], "Spessore piastra", 0.0)

    # Posizione attacco

    _verifica_numero(
        p["posizione_x_punta_gnomone"],
        "Quota attacco orizzontale",
        0.0,
        1.0,
    )
    _verifica_numero(
        p["posizione_y_punta_gnomone"],
        "Quota attacco verticale",
        0.0,
        1.0,
    )
    if not (
        0.0 < p["posizione_x_punta_gnomone"] < 1.0
        and 0.0 < p["posizione_y_punta_gnomone"] < 1.0
    ):
        raise ValueError("Quote attacco: usare valori compresi tra 0 e 1")

    # Gnomone

    altezza = _verifica_numero(
        p["altezza_gnomone"],
        "Altezza gnomone",
        0.0,
    )
    _verifica_numero(p["raggio_gnomone"], "Raggio gnomone", 0.0)
    _verifica_numero(
        p["raggio_punti_riferimento_gnomone"],
        "Raggio riferimento gnomone",
        0.0,
    )
    _verifica_numero(
        p["angolo_limite_nodus_rettangolare"],
        "Soglia angolare nodus rettangolare",
        0.0,
        90.0,
    )

    altezza = p["altezza_gnomone"]
    latitudine = math.radians(p["latitudine"])
    segno_nord = 1.0 if p["latitudine"] >= 0 else -1.0
    asse_terrestre = (
        0.0,
        segno_nord * math.cos(abs(latitudine)),
        math.sin(abs(latitudine)),
    )
    normale_inclinazione = math.radians(p["inclinazione"])
    declinazione = math.radians(p["declinazione"])
    normale = (
        math.sin(normale_inclinazione) * math.sin(declinazione),
        -math.sin(normale_inclinazione) * math.cos(declinazione),
        math.cos(normale_inclinazione),
    )
    componente_normale = abs(sum(
        asse_terrestre[indice] * normale[indice]
        for indice in range(3)
    ))
    soglia_rettangolare = math.sin(math.radians(
        p["angolo_limite_nodus_rettangolare"]
    ))
    if componente_normale <= soglia_rettangolare:
        p["lunghezza_gnomone"] = altezza
    else:
        p["lunghezza_gnomone"] = altezza / componente_normale
    p["distanza_nodus_parete"] = altezza

    _verifica_numero(
        p["diametro_punti_data"],
        "Diametro punti",
        0.0,
    )

    if not isinstance(p["istanti_da_rappresentare"], (list, tuple)):
        raise ValueError("Formato istanti_da_rappresentare non valido")

    istanti_verificati = set()

    for voce in p["istanti_da_rappresentare"]:

        if (
            not isinstance(voce, (list, tuple))
            or len(voce) != 4
            or any(
                isinstance(valore, bool) or not isinstance(valore, int)
                for valore in voce
            )
        ):
            raise ValueError(
                "Formato istanti_da_rappresentare non valido: "
                "(mese, giorno, ora, minuto)"
            )

        mese, giorno, ora, minuto = voce

        data = _verifica_data(
            mese,
            giorno,
            p["anno"],
            "Data punto",
        )

        if not 0 <= ora <= 23 or not 0 <= minuto <= 59:
            raise ValueError("Ora punto non valida")

        istante = (data, ora, minuto)

        if istante in istanti_verificati:
            raise ValueError("Date punti duplicate")

        istanti_verificati.add(istante)

    # Lemniscata automatica

    orari_lemniscata = {

        "SUD": 12.0,
        "EST": 9.0,
        "OVEST": 15.0,
        "VERTICALE": 12.0,
        "NORD": 12.0,
        "ORIZZONTALE": 12.0,
        "ORIZZONTALE_INCLINATO": 12.0,

    }

    if p["ora_lemniscata"] is None:

        p["ora_lemniscata"] = orari_lemniscata[p["orientamento_quadrante"]]

    _verifica_numero(
        p["ora_lemniscata"],
        "Ora lemniscata",
        0.0,
    )
    if p["ora_lemniscata"] > 24:
        raise ValueError("Ora lemniscata non valida")

    # Campionamento

    _verifica_numero(
        p["campioni_curve"],
        "Campioni curve insufficienti",
        20,
        intero=True,
    )

    _verifica_numero(p["anno"], "Anno", 1, 9999, intero=True)

    if not isinstance(p["disegna_curve_oltre_illuminazione"], bool):
        raise ValueError("Estensione curve non valida")

    if not isinstance(p["crea_lemniscate_orarie"], bool):
        raise ValueError("Parametro crea_lemniscate_orarie non valido")

    if not isinstance(p["crea_linee_orarie"], bool):
        raise ValueError("Parametro crea_linee_orarie non valido")

    if not isinstance(p["crea_piastra"], bool):
        raise ValueError("Parametro crea_piastra non valido")

    if not isinstance(p["lemniscate_per_ogni_ora_illuminata"], bool):
        raise ValueError("Parametro lemniscate_per_ogni_ora_illuminata non valido")

    if not isinstance(p["disegna_lemniscate_oltre_illuminazione"], bool):
        raise ValueError("Parametro disegna_lemniscate_oltre_illuminazione non valido")

    if p["periodo_lemniscata"] not in (
        "anno_intero",
        "solstizio_invernale_estivo",
        "solstizio_estivo_invernale"
    ):
        raise ValueError("Periodo lemniscata non valido")

    if p["passo_lemniscate_minuti"] not in (60, 30, 15, 5):
        raise ValueError(
            "Passo lemniscata ammesso: 60, 30, 15 oppure 5 minuti"
        )

    _verifica_numero(
        p["campioni_giornalieri_lemniscata"],
        "Campioni giornalieri lemniscata insufficienti",
        1,
        intero=True,
    )

    if not isinstance(p["crea_etichette_descrittive"], bool):
        raise ValueError(
            "Parametro crea_etichette_descrittive non valido"
        )

    if not isinstance(p["crea_gnomone"], bool):
        raise ValueError("Parametro crea_gnomone non valido")

    if not isinstance(p["crea_riferimento_gnomone"], bool):
        raise ValueError(
            "Parametro crea_riferimento_gnomone non valido"
        )

    if not isinstance(p["esporta_pdf_scala_1_1"], bool):
        raise ValueError("Parametro esporta_pdf_scala_1_1 non valido")

    if (
        not isinstance(p["percorso_pdf"], str)
        or not p["percorso_pdf"].strip()
    ):
        raise ValueError("Parametro percorso_pdf non valido")

    _verifica_numero(p["margine_pdf"], "Margine PDF", 0.0)

    if not isinstance(p["esporta_svg_scala_1_1"], bool):
        raise ValueError("Parametro esporta_svg_scala_1_1 non valido")

    if (
        not isinstance(p["percorso_svg"], str)
        or not p["percorso_svg"].strip()
    ):
        raise ValueError("Parametro percorso_svg non valido")

    if not isinstance(p["crea_etichette_ore"], bool):
        raise ValueError("Parametro crea_etichette_ore non valido")

    if not isinstance(p["crea_etichette_curve"], bool):
        raise ValueError("Parametro crea_etichette_curve non valido")

    if not isinstance(p["linee_orarie_tratteggiate"], bool):
        raise ValueError("Parametro linee_orarie_tratteggiate non valido")

    if not isinstance(p["modalita_diagnostica"], bool):
        raise ValueError("Parametro modalita_diagnostica non valido")

    _verifica_numero(p["margine_etichette"], "Margine etichette", 0.0)

    for nome in ("dimensione_testo", "dimensione_titolo"):

        _verifica_numero(p[nome], "Dimensione testo: " + nome, 0.0)

    if not isinstance(p["limita_linee_orarie_ai_solstizi"], bool):
        raise ValueError(
            "limita_linee_orarie_ai_solstizi deve essere True o False"
        )

    for nome in ("tratto_linee_orarie", "spazio_linee_orarie"):

        _verifica_numero(p[nome], "Tratteggio: " + nome, 0.0)

    for nome in (
        "spessore_linee",
        "spessore_riferimento_gnomone",
        "spessore_linee_orarie",
        "spessore_lemniscate"
    ):

        _verifica_numero(p[nome], "Spessore: " + nome, 0.0)

    _verifica_numero(
        p["meridiano_centrale_fuso"],
        "Meridiano di riferimento",
        -180.0,
        180.0,
    )

    # Verifica date

    if not p["definizioni_curve_calendariali"]:
        raise ValueError("Specificare almeno una curva calendariale")

    date_verificate = set()

    for voce in p["definizioni_curve_calendariali"]:

        if not isinstance(voce, (list, tuple)):
            raise ValueError(
                "Formato definizioni_curve_calendariali non valido"
            )

        if len(voce) == 3:
            etichetta, mese, giorno = voce
            declinazione_gradi = None

        elif len(voce) == 4:
            (
                etichetta,
                mese,
                giorno,
                declinazione_gradi
            ) = voce

        else:
            raise ValueError("Formato definizioni_curve_calendariali non valido")

        if not isinstance(etichetta, str) or not etichetta.strip():
            raise ValueError("Etichetta curva non valida")

        data = _verifica_data(
            mese,
            giorno,
            p["anno"],
            "Data curva",
        )

        if data in date_verificate:
            raise ValueError("Date curve duplicate")

        date_verificate.add(data)

        if declinazione_gradi is not None:
            _verifica_numero(
                declinazione_gradi,
                "Declinazione curva",
            )

    # Equazione del tempo

    if p["riferimento_orario"] not in (
        "solare_medio_locale",
        "CET",
        "CEST"
    ):

        raise ValueError("Riferimento orario non valido")

    colori = (
        "colore_piastra",
        "colore_linee_orarie",
        "colore_mezzogiorno",
        "colore_curve_calendariali",
        "colore_lemniscate",
        "colore_lemniscate_mezzore",
        "colore_lemniscate_15_minuti",
        "colore_lemniscate_5_minuti",
        "colore_gnomone"
    )

    _verifica_numero(
        p["quota_z_geometrie"],
        "Quota Z geometrie",
    )

    for nome in colori:

        colore = p[nome]

        if (
            not isinstance(colore, (tuple, list))
            or len(colore) != 3
        ):
            raise ValueError("Colore non valido: " + nome)

        for componente in colore:
            _verifica_numero(
                componente,
                "Componente colore: " + nome,
                0.0,
                1.0,
            )

    return p


def profili_disponibili():

    return tuple(PROFILI)


def stampa_parametri(**modifiche):

    nome_profilo = modifiche.pop("profilo", None)

    if (
        nome_profilo is not None
        and nome_profilo not in PROFILI
    ):
        raise ValueError(
            "Profilo non valido: %s"
            % nome_profilo
        )

    configurazione = _unisci_configurazione(
        CONFIGURAZIONE,
        PROFILI.get(nome_profilo, {}) if nome_profilo else {}
    )

    configurazione = _unisci_configurazione(
        configurazione,
        modifiche
    )

    pprint(configurazione, sort_dicts=False)
