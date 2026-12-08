# Meridiana — Parametric Sundial Generator

> **Una meridiana parametrica, astronomically calculated and ready for
> FreeCAD, SVG and PDF.**

Generate precise, printable sundials from solar geometry, equation of time
and real-world quadrants.

Questo progetto trasforma la geometria apparente del Sole in un quadrante
reale: linee orarie, curve calendariali, lemniscate orarie, punti di
riferimento e gnomone vengono calcolati a partire da luogo, orientamento e
dimensioni del quadrante.

Non è soltanto un disegno: è un piccolo laboratorio di astronomia applicata,
geometria descrittiva e fabbricazione digitale.

## Perché può interessarti

- **Precisione parametrica**: cambia latitudine, orientamento o dimensioni e
  rigenera il quadrante.
- **Più orientamenti**: sud, est, ovest, nord e quadranti orizzontali.
- **Lemniscate orarie**: una curva annuale per ciascuna ora media selezionata,
  con declinazione solare ed equazione del tempo.
- **Doppio percorso di lavoro**:
  - modello 3D e documento `.FCStd` dentro FreeCAD;
  - esportazione diretta 2D in SVG e PDF senza avviare FreeCAD.
- **Scala reale**: il PDF è generato in millimetri, pronto per stampa,
  incisione o lavorazione.
- **Profili riutilizzabili**: conserva configurazioni per luoghi e meridiane
  diverse.
- **Anteprima interattiva**: modifica i parametri e osserva il risultato
  prima dell'esportazione.

## Risultato

Il generatore può produrre:

```text
quadrante.svg       # grafica vettoriale
quadrante.pdf       # PDF vettoriale in scala 1:1
quadrante.FCStd     # documento FreeCAD, tramite la macro
```

Il PDF e l'SVG sono adatti a essere importati in software di grafica,
CAD o controllo numerico. Le coordinate del quadrante restano espresse in
millimetri lungo tutto il percorso di esportazione.

## Avvio rapido senza FreeCAD

È il modo più semplice per ottenere subito un disegno stampabile:

```bash
python3 genera_meridiana.py
```

Per scegliere un profilo e i percorsi di output:

```bash
python3 genera_meridiana.py \
    --profilo fanzolo_sud \
    --svg output/meridiana.svg \
    --pdf output/meridiana.pdf
```

Il programma usa il profilo attivo quando `--profilo` non viene specificato.
I profili disponibili nel progetto sono:

```text
fanzolo_sud
fanzolo_est
fanzolo_ovest
fanzolo_orizzontale
```

La generazione standalone non richiede FreeCAD, Qt o ReportLab: il renderer
SVG e il renderer PDF sono inclusi nel progetto.

## Dipendenze

Le dipendenze Python sono elencate in [`requirements.txt`](requirements.txt).
Il generatore standalone (`genera_meridiana.py`) non richiede pacchetti
esterni: il PDF viene scritto direttamente dal renderer del progetto.
Il file contiene solo `PySide6`, necessario per l'
[anteprima grafica](#anteprima-grafica):

```bash
python3 -m pip install -r requirements.txt
```

Il PDF esportato da FreeCAD non contiene lo specchietto.

## Anteprima grafica

Per aprire una finestra interattiva installare PySide6.

Con Homebrew:

```bash
brew install pyside
python3 -c "from PySide6 import QtWidgets; print('PySide6 OK')"
python3 anteprima.py
```

Oppure in un ambiente virtuale Python:

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install PySide6
python anteprima.py
```

La finestra mostra nella colonna sinistra i parametri utili alla geometria e
alla visualizzazione, organizzati negli stessi gruppi gerarchici di
[`parametri.py`](parametri.py). I parametri tecnici di esportazione e
diagnostica sono mantenuti fuori dall'anteprima. La colonna è scorrevole quando
i controlli non entrano nella finestra. I valori numerici, booleani e testuali
sono modificabili direttamente; liste e colori sono modificabili come valori
JSON (usare `null` per `None`), mentre i colori si scelgono con un color
picker. Le inclinazioni `inclinazione` e `declinazione` accettano
anche valori decimali, per esempio per inclinare il quadrante di un angolo
pari alla latitudine. Ogni modifica aggiorna automaticamente l'anteprima nella
colonna destra.

Sono inoltre disponibili:

- zoom con la rotellina sull'anteprima;
- esportazione SVG e PDF della scena visualizzata.

L'anteprima, l'SVG e il PDF condividono la stessa scena 2D. In questo modo
ciò che viene visualizzato è la stessa geometria che viene esportata.

## Uso con FreeCAD

La macro conserva il percorso di lavoro originale e genera anche il modello
3D del quadrante.

1. Creare una cartella, ad esempio `MeridianaFreeCAD`.
2. Copiare nella cartella:

   ```text
   parametri.py
   astronomia.py
   geometria.py
   meridiana.py
   avvia_meridiana.FCMacro
   ```

3. Avviare FreeCAD.
4. Aprire **Macro > Macros > Esegui**.
5. Selezionare `avvia_meridiana.FCMacro`.

Il documento FreeCAD contiene gruppi separati per:

```text
01 - Quadrante
02 - Linee orarie
03 - Equinozi e solstizi
04 - Lemniscate orarie
05 - Punti orari
06 - Gnomone
```

È possibile salvare il risultato da FreeCAD in formato `.FCStd`.

## Configurazione di base

I parametri generali sono in [`parametri.py`](parametri.py). Un esempio:

```python
"latitudine": 45.7546,
"longitudine": 11.9572,

"larghezza": 800.0,
"altezza": 1000.0,

"altezza_gnomone": 300.0,
```

Dopo aver salvato il file, è sufficiente rigenerare il quadrante.

### Luogo e realizzazione

Esempio di profilo in [`profili_local.py`](profili_local.py) o nel template
[`profili.py`](profili.py):

```python
"luogo": {
    "latitudine": 45.7154,
    "longitudine": 11.9579,
    "localita": "Nome della località",
    "paese": "Nome del paese",
    "altitudine": None,  # metri s.l.m., se noti
},
"realizzazione": {
    "autore": None,
    "anno_realizzazione": None,
},
```

I campi lasciati a `None` compaiono come "non specificato" (o "non disponibile"
per l'altitudine), senza valori inventati.

### Orientamento

Il piano base è orizzontale. L'orientamento si definisce con:

```python
"inclinazione": 0.0,
"declinazione": 0.0,
```

`inclinazione` è l'angolo tra il piano del quadrante e l'orizzontale, da `0`
a `90` gradi (valori positivi):

```text
  0°   piano orizzontale
 90°   piano verticale
```

`declinazione` è l'azimut della normale del quadrante, misurato dal meridiano
sud, da `-180` a `180` gradi:

```text
   0°   Sud
 +90°   Est
 -90°   Ovest
±180°   Nord
```

Esempi:

```python
# Sud
"inclinazione": 90.0,
"declinazione": 0.0,

# Est
"inclinazione": 90.0,
"declinazione": 90.0,

# Ovest
"inclinazione": 90.0,
"declinazione": -90.0,

# Nord
"inclinazione": 90.0,
"declinazione": 180.0,

# Piano inclinato di 45° rivolto a sud
"inclinazione": 45.0,
"declinazione": 0.0,
```

## Profili multipli

Per gestire più meridiane senza riscrivere ogni volta i parametri, usare
`profili_local.py`. Il file contiene solo i valori diversi dalla
configurazione generale.

```python
PROFILI = {
    "meridiana_1": {
        "luogo": {
            "latitudine": 45.759280,
            "longitudine": 11.956828,
        },
        "quadrante": {
            "inclinazione": 90.0,
            "declinazione": 0.0,
            "larghezza": 800.0,
            "altezza": 1000.0,
        },
        "gnomone": {
            "altezza_gnomone": 300.0,
        },
    },
}

PROFILO_ATTIVO = "meridiana_1"
```

Da console FreeCAD:

```python
import meridiana
meridiana.crea(profilo="meridiana_1")
```

Per conoscere i nomi disponibili:

```python
import parametri
parametri.profili_disponibili()
```

## Lemniscate orarie

Nel progetto, le **lemniscate orarie** sono le curve annuali dell'ombra
calcolate per una determinata ora media. Il calcolo considera:

- declinazione solare;
- equazione del tempo;
- riferimento temporale;
- illuminazione effettiva del quadrante;
- periodo dell'anno;
- orientamento della superficie.

I parametri principali sono:

```python
"crea_lemniscate_orarie": True,
"lemniscate_per_ogni_ora_illuminata": True,
"disegna_lemniscate_oltre_illuminazione": False,
"ora_lemniscata": 12,
"passo_lemniscate_minuti": 30,
"periodo_lemniscata": "anno_intero",
"spessore_lemniscate": 1.5,
```

Il passo può essere:

```text
60   una lemniscata ogni ora
30   una lemniscata ogni mezz'ora
15   una lemniscata ogni quindici minuti
5    una lemniscata ogni cinque minuti
```

Quando `lemniscate_per_ogni_ora_illuminata` è disattivo, viene generata
soltanto la curva relativa a `ora_lemniscata`.

I colori sono configurabili separatamente:

```python
"colore_lemniscate": (1.0, 0.0, 0.0),
"colore_lemniscate_mezzore": (0.10, 0.35, 0.80),
"colore_lemniscate_15_minuti": (0.15, 0.60, 0.25),
"colore_lemniscate_5_minuti": (0.45, 0.45, 0.45),
```

Ogni lemniscata usa il colore dell'intervallo più grande a cui appartiene
il suo orario: ore piene, mezzore, quarti d'ora, infine tutti gli altri orari.

Il periodo può essere:

```python
"anno_intero"
"solstizio_invernale_estivo"
"solstizio_estivo_invernale"
```

## Linee orarie e riferimento temporale

Linee orarie e lemniscate condividono il riferimento temporale:

```python
"riferimento_orario": "CET",
```

Valori disponibili:

```text
solare_medio_locale
CET
CEST
```

Con `CET` o `CEST`, il meridiano centrale del fuso si imposta con:

```python
"meridiano_centrale_fuso": 15.0,
```

## Gnomone e punti di riferimento

I parametri principali dello gnomone sono:

```python
"altezza_gnomone": 300.0,
"raggio_gnomone": 1.0,
"raggio_punti_riferimento_gnomone": 2.0,
"posizione_x_punta_gnomone": 0.5,
"posizione_y_punta_gnomone": 0.9,
"angolo_limite_nodus_rettangolare": 15.0,
```

L'angolo tra l'asse terrestre dello gnomone e il piano del quadrante
determina la geometria:

- sotto la soglia: nodus rettangolare;
- sopra la soglia: stilo classico.

Il punto di attacco reale viene calcolato automaticamente in base a
latitudine, orientamento e lunghezza dello gnomone.

## Testo, colori e stile

Tra i parametri più utili:

```python
"dimensione_testo": 5.0,
"dimensione_titolo": 20.0,
"spessore_linee": 5.0,
"spessore_linee_orarie": 0.5,
"spessore_lemniscate": 2.0,
"margine_etichette": 1.0,
```

Per un quadrante piccolo, ad esempio `200 x 200 mm`, possono essere
più adatti:

```python
"dimensione_testo": 6.0,
"dimensione_titolo": 10.0,
```

## Specchietto informativo

Lo specchietto riporta, in categorie separate:

- **Identificazione**: tipologia, località e paese.
- **Dati geografici**: latitudine e longitudine in gradi, primi e secondi con
  N/S ed E/O; altitudine, se disponibile.
- **Riferimento astronomico**: tipo di ora indicata, linee orarie in tempo solare
  vero locale, presenza dell'analemma, equazione del tempo e correzione
  longitudinale. La correzione compare solo quando è applicata.
- **Riferimento orario civile**: la lettura è riferita al CET (UTC+1). Durante
  l'ora legale (CEST, UTC+2) occorre aggiungere un'ora alla lettura. La
  meridiana non applica automaticamente il passaggio tra CET e CEST.
- **Caratteristiche del quadrante**: orientamento, declinazione della parete,
  dimensioni e tipo di gnomone.
- **Realizzazione**: autore o progettista e anno di realizzazione.

Lo specchietto non viene disegnato sul quadrante. Nei PDF esportati dal
generatore standalone e dall'anteprima compare nella **seconda pagina** (A4),
con il dettaglio dei parametri e le spiegazioni della meridiana. La prima
pagina contiene sempre il quadrante. Il PDF esportato da FreeCAD non include
lo specchietto.

## Architettura

Il progetto sta evolvendo verso una separazione netta tra calcolo,
visualizzazione ed esportazione:

```text
parametri
    ↓
astronomia + geometria
    ↓
scena 2D indipendente
    ├── anteprima PySide6
    ├── renderer SVG
    ├── renderer PDF
    └── backend FreeCAD
```

I moduli principali sono:

```text
astronomia.py          calcoli solari e temporali
geometria.py           proiezioni e geometria del quadrante
parametri.py           configurazione e validazione
meridiana.py           generatore FreeCAD
scene.py               primitive grafiche indipendenti
standalone_backend.py  generatore 2D senza FreeCAD
renderer_svg.py        esportazione SVG
renderer_pdf.py        esportazione PDF
specchietto.py         testo e seconda pagina A4 dello specchietto
genera_meridiana.py    comando standalone
anteprima.py           interfaccia grafica opzionale
```

## Contribuire

Questo progetto è un invito a incrociare astronomia, programmazione e
artigianato.

Idee, verifiche e contributi particolarmente utili:

- confronto con quadranti storici o costruiti sul campo;
- verifica dei risultati astronomici in luoghi e latitudini diverse;
- miglioramento dell'anteprima interattiva;
- nuovi renderer e formati di esportazione;
- supporto a font, incisione laser e macchine CNC;
- test automatici della geometria;
- traduzioni e miglioramenti della documentazione.

Se trovi un comportamento inatteso, apri una issue includendo:

1. profilo usato;
2. parametri rilevanti;
3. orientamento del quadrante;
4. output osservato;
5. output atteso.

Una buona meridiana nasce dai calcoli, ma migliora grazie a chi la osserva,
la costruisce e la mette alla prova.
