# ============================================================
# TEMPLATE DEI PROFILI DELLE MERIDIANE
# ============================================================

# Questo file contiene una configurazione di esempio.
# Per una configurazione personale:
#   1. copiare questo file in profili_local.py;
#   2. modificare luogo, quadrante e gnomone;
#   3. lasciare invariata la struttura dei dizionari.
#
# profili_local.py viene preferito automaticamente quando presente.

LUOGO_ESEMPIO = {
    # Coordinate geografiche del luogo in gradi decimali.
    "latitudine": 0.0,
    "longitudine": 0.0,
    # Dati opzionali: None viene mostrato come "non specificato" nello specchietto.
    "localita": None,
    "paese": None,
    "altitudine": None,
}

REALIZZAZIONE_ESEMPIO = {
    # Dati opzionali dello specchietto informativo.
    "autore": None,
    "anno_realizzazione": None,
}

PROFILI = {
    # Il nome del profilo viene usato per selezionare la configurazione.
    "esempio": {
        "luogo": {
            **LUOGO_ESEMPIO,
        },
        "realizzazione": {
            **REALIZZAZIONE_ESEMPIO,
        },
        "quadrante": {
            # Inclinazione del quadrante rispetto al piano orizzontale.
            "inclinazione_nord": -90.0,
            # Orientamento del quadrante: Est positivo, Ovest negativo.
            "inclinazione_est": 0.0,
            "larghezza": 300.0,
            "altezza": 300.0,
        },
        "gnomone": {
            "altezza_gnomone": 90.0,
            "raggio": 1.0,
            "posizione_punta": {
                # Posizioni normalizzate: 0.0 = bordo, 1.0 = bordo opposto.
                "posizione_x": 0.5,
                "posizione_y": 0.5,
            },
        },
    },
    # Per aggiungere altri profili, duplicare la voce precedente e
    # assegnarle un nome univoco.
}

# Profilo usato da avvia_meridiana.FCMacro.
# None mantiene il comportamento della configurazione generale.
PROFILO_ATTIVO = "esempio"
