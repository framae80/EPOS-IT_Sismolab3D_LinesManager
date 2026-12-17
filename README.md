# SismoLab3D Lines Manager

Plugin QGIS per verificare se le linee sismiche selezionate in un layer vettoriale hanno una scansione disponibile in un archivio locale, usando il barcode come chiave di confronto.

## Stato attuale

La v0.4.0 del plugin fa queste cose:

- apre un dock laterale in QGIS;
- permette di scegliere il layer delle tracce sismiche;
- permette di scegliere il campo barcode e, opzionalmente, il campo nome linea;
- permette di selezionare la cartella root delle scansioni;
- indicizza ricorsivamente le scansioni con estensioni `.pdf`, `.tif`, `.tiff`, `.jpg`, `.jpeg`;
- confronta i barcode delle feature selezionate con i nomi file delle scansioni;
- mostra un report con stato della linea e pulsanti per aprire i file trovati;
- gestisce barcode mancanti, scansioni assenti e casi con file multipli per lo stesso barcode;
- carica una tabella Excel esterna, seleziona le linee marcate come scansionate e le esporta in shapefile.

Il plugin non modifica shapefile, layer o archivio scansioni. Salva solo le preferenze locali tramite `QgsSettings`.

## Struttura del progetto

Cartella principale del plugin:

- `SismoLab3DLinesManager/__init__.py`: entrypoint QGIS con `classFactory`.
- `SismoLab3DLinesManager/metadata.txt`: metadati del plugin.
- `SismoLab3DLinesManager/plugin.py`: wiring principale del plugin, lifecycle QGIS, refresh layer e report.
- `SismoLab3DLinesManager/dock_widget.py`: interfaccia del dock.
- `SismoLab3DLinesManager/scans.py`: indicizzazione scansioni e costruzione del report.
- `SismoLab3DLinesManager/external_table.py`: lettura della tabella Excel, confronto con il layer ed esportazione shapefile.
- `SismoLab3DLinesManager/settings.py`: persistenza delle impostazioni locali.
- `sync_to_qgis_profile.ps1`: script per copiare il plugin nella cartella operativa di QGIS.

## Come usarlo in QGIS

1. Caricare in QGIS il layer vettoriale con le tracce sismiche.
2. Aprire il plugin `SismoLab3D Lines Manager`.
3. Scegliere il layer corretto.
4. Scegliere il campo barcode.
5. Scegliere, se utile, il campo nome linea.
6. Impostare la root delle scansioni.
7. Selezionare una o piu linee nel layer.
8. Leggere il report nel dock e usare `Apri` per visualizzare i file trovati.

Il report si aggiorna quando cambia la selezione. Il pulsante `Aggiorna` forza la ricostruzione dell'indice delle scansioni.

## Tabella esterna (Excel)

1. Nel riquadro `Tabella esterna` premere `Carica...` e scegliere il file (`.xlsx`, `.xlsm`, `.xls`). La prima riga deve contenere i nomi delle colonne.
2. Scegliere il foglio e la colonna barcode della tabella (proposta in automatico se si chiama `Barcode`). Nel layer si usa sempre il `Campo barcode` scelto in alto.
   Se un barcode e ripetuto nel layer vengono selezionate tutte le sue linee. Le righe scansionate il cui barcode non esiste nel layer sono elencate per numero di riga Excel.
3. Scegliere il campo che indica se la linea e stata scansionata e il valore che vale come vero (predefinito `ok`).
4. `Seleziona scansionate` seleziona nel layer tutte le linee scansionate secondo la tabella.
5. `Esporta shapefile...` salva le linee attualmente selezionate che risultano scansionate; quelle selezionate ma non scansionate sono escluse.

Il confronto ignora maiuscole e spazi esterni, e tratta numeri e testo allo stesso modo (`123` = `123.0`). Gli zeri iniziali contano: `00123` e `123` sono diversi. Se un barcode compare in piu righe, basta una riga con il valore vero. Il file Excel viene riletto a ogni operazione.

## Logica di matching

- Il barcode viene normalizzato con `strip()` e confronto case-insensitive; i valori NULL contano come barcode mancante e i numeri interi salvati come decimali (`123.0`) valgono `123`.
- Il file viene considerato compatibile se il nome file senza estensione coincide con il barcode.
- La ricerca e ricorsiva sotto la cartella root.
- Se esistono piu file con lo stesso basename, il plugin li mostra tutti.

Esempio:

- barcode nel layer: `ABC123`
- file validi: `ABC123.pdf`, `abc123.tif`, `ABC123.jpg`

## Sincronizzazione verso il profilo QGIS

Lo script:

- `sync_to_qgis_profile.ps1`

copia il contenuto di `SismoLab3DLinesManager/` in:

- `%APPDATA%\QGIS\QGIS3\profiles\default\python\plugins\SismoLab3DLinesManager`

Per sincronizzare una nuova modifica basta rieseguire lo script. Se PowerShell blocca l'esecuzione script, usare il bypass solo per quella chiamata.

## Assunzioni correnti

- QGIS target: da `3.34` a `4.x`
- uso principale su Windows;
- barcode presente in un campo configurabile del layer;
- archivio scansioni locale e read-only;
- nessun database interno persistente nella v1 oltre alle impostazioni QGIS.

## Limiti attuali

- non esiste ancora un database SQLite o un catalogo persistente delle scansioni;
- non c'e ancora una funzione di esportazione report;
- non c'e ancora un filtro avanzato per tipo linea, campagna o altri attributi;
- non e stata ancora aggiunta una suite di test automatizzati;
- la UI e costruita in Python puro, non con `.ui` Qt Designer.

## Possibili sviluppi futuri

- aggiungere esportazione CSV o Excel del report;
- aggiungere anteprima metadati file o percorso completo copiabile;
- aggiungere supporto a piu regole di matching oltre al basename uguale al barcode;
- aggiungere un catalogo persistente SQLite per accelerare archivi grandi;
- aggiungere azioni batch su selezioni multiple;
- aggiungere test automatici con ambiente QGIS/PyQGIS dedicato.

## Note per chi ci lavorera dopo

- Il punto di ingresso principale e `SismoLab3DLinesManager/plugin.py`.
- La logica di dominio e concentrata in `SismoLab3DLinesManager/scans.py`.
- Se si cambia il comportamento del dock, la maggior parte delle modifiche passa da `SismoLab3DLinesManager/dock_widget.py`.
- Se si aggiungono nuove preferenze persistenti, conviene estendere `SismoLab3DLinesManager/settings.py`.
- Dopo ogni modifica, sincronizzare di nuovo il plugin nel profilo QGIS con `sync_to_qgis_profile.ps1`.
