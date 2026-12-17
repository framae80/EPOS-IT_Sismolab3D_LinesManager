# SismoLab3D Lines Manager: a QGIS plugin for linking seismic line traces to scanned documents

**Software version:** 0.4.0 (experimental)  
**Report date:** 17 December 2026

**Authors:**

- Maesano, Francesco Emanuele (Istituto Nazionale di Geofisica e Vulcanologia, Roma; ORCID [0000-0002-5652-1548](https://orcid.org/0000-0002-5652-1548))
- Vico, Giuseppe (Istituto Nazionale di Geofisica e Vulcanologia, Roma; ORCID [0000-0002-2040-0154](https://orcid.org/0000-0002-2040-0154))

**License:** GNU General Public License v3.0 ([LICENSE](LICENSE))  
**Repository:** <https://github.com/framae80/EPOS-IT_Sismolab3D_LinesManager>  
**DOI:** <https://doi.org/10.5281/zenodo.25338805>

## Summary

SismoLab3D Lines Manager is a QGIS plugin for managing archives of scanned seismic lines. Given a vector layer of line traces in which each line carries a barcode, it answers two questions:

1. **Is there a scan of this line on disk?** The plugin matches the barcodes of the selected lines to file names in a local folder tree, reports the result for each line, and opens the matching files.
2. **Which lines does the inventory list as scanned?** The plugin reads an Excel table, selects the corresponding lines on the map, and exports them as a shapefile.

The plugin does not modify the line layer's data, the scan archive or the Excel table. It writes only its own settings and the shapefiles that the user asks it to export.

**Keywords:** QGIS plugin, seismic reflection, legacy data, scanned documents, barcode, data inventory, PyQGIS

## Background

Legacy seismic data are often kept as paper sections that are later scanned. Three sources then describe the same lines: the map of the traces, the folder of scanned files and the spreadsheet that tracks progress. Checking them against each other by hand is slow and error-prone. SismoLab3D Lines Manager uses the barcode as a shared key to compare them from within QGIS.

A related activity at the SismoLab-3D research infrastructure of INGV is the EPOS-IT project "Accessibilità dei dati di sottosuolo in Italia" (accessibility of subsurface data in Italy). It has produced a prototype service for discovering Controlled Source Seismic data in Italy, compliant with the metadata model of the European Plate Observing System (EPOS) community ([Maesano et al., 2026](https://doi.org/10.5281/zenodo.24565807)). That service describes which seismic data exist and at which confidentiality level. SismoLab3D Lines Manager works at a different level: it helps the curators of an archive check line by line, on their own computer, which scans are available. The two tools are independent, and the plugin does not connect to the service.

## Requirements

| Item | Requirement |
|---|---|
| QGIS | 3.34 or later, including QGIS 4 (see [Verification](#verification) for the versions checked) |
| Python packages | None beyond those shipped with QGIS |
| Excel support | GDAL `XLSX` and `XLS` drivers |
| Operating system | Developed and tested on Windows |

### Input data

- **Line layer:** a vector layer loaded in QGIS, with a barcode field and, optionally, a line name field. Text and numeric barcode fields are accepted, but a text field is needed to preserve leading zeros.
- **Scan archive:** a local folder, searched with all its subfolders. Recognised extensions are `.pdf`, `.tif`, `.tiff`, `.jpg` and `.jpeg`. Each file must be named after its barcode, for example `ABC123.pdf`.
- **Inventory table (optional):** an Excel file (`.xlsx`, `.xlsm` or `.xls`) with column names in the first row, a barcode column and a column recording whether the line has been scanned.

## Installation

1. Copy the `SismoLab3DLinesManager` folder into the plugin folder of the QGIS profile. On Windows, the default profile uses the path below; for QGIS 4, replace `QGIS3` with `QGIS4`.

   ```text
   %APPDATA%\QGIS\QGIS3\profiles\default\python\plugins\
   ```

2. Restart QGIS.
3. In **Plugins > Manage and Install Plugins**, enable **SismoLab3D Lines Manager**. As the plugin is flagged as experimental, it may be necessary to enable **Show also experimental plugins** in the settings.

## Usage

The interface is in Italian. English equivalents are given in parentheses.

### Checking scans on disk

1. Open the panel from the toolbar or the plugin menu.
2. Choose the line layer in `Layer tracce` (line layer), the barcode field in `Campo barcode` and, if useful, the name field in `Campo nome linea` (line name field).
3. Set the archive folder in `Root scansioni` (scan root folder).
4. Select one or more lines on the map. The report updates with the selection.
5. Press `Apri` (open) to view a file in the system's default application.

Each selected line receives one of these statuses:

| Status shown | Meaning |
|---|---|
| `Scansionata` | One matching file was found |
| `Scansionata (multipla)` | Several matching files were found; each has its own button |
| `Non trovata` | No matching file was found |
| `Barcode mancante` | The line has no barcode |

The folder index is kept in memory. After adding or removing files, press `Aggiorna` (refresh) to rebuild it.

### Using an inventory table

1. Under `Tabella esterna` (external table), press `Carica...` (load) and choose the Excel file.
2. Choose the sheet, the barcode column and the column that records scanning. A column named `Barcode` is proposed automatically.
3. Enter the value that means "scanned". The default is `ok`.
4. Press `Seleziona scansionate` (select scanned) to select all matching lines in the layer. This replaces the current selection.
5. Press `Esporta shapefile...` (export shapefile) to save the lines that are both currently selected and marked as scanned.

After a selection, the panel reports how many table rows are marked as scanned, how many lines were selected, and the Excel row numbers of scanned entries with no matching line. It also reports barcodes repeated in the layer and barcodes with contradictory table rows.

The "scanned" status in this workflow comes only from the table. It is not checked against the files on disk.

## Matching rules

Both workflows require an exact match after ignoring letter case and leading or trailing spaces. Leading zeros are significant: `00123` and `123` are different barcodes. Whole numbers stored in decimal fields are read without the decimal part, so `1001.0` is treated as `1001`.

| Case | Scan files | Inventory table |
|---|---|---|
| Compared with the layer barcode | File name without extension | Barcode column |
| Several matches for one barcode | All files are listed | One row marked as scanned is sufficient |
| Barcode repeated in the layer | Each line is reported | All lines with that barcode are selected |

## Export

The exported shapefile is UTF-8 encoded and keeps the attributes and coordinate reference system of the source layer. The plugin refuses to overwrite the shapefile that the layer was loaded from, and checks whether an existing output file is in use before writing.

The shapefile format limits field names to 10 characters and text values to 254 bytes, so longer ones are shortened.

## Software design

The plugin is written in Python with PyQGIS and Qt. Figure 1 shows how its files work together.

![Diagram of the plugin. QGIS loads __init__.py, which creates plugin.py. plugin.py coordinates dock_widget.py, settings.py, scans.py and external_table.py, which read and write the user's data.](figures/architecture.svg)

**Figure 1.** Plugin files (blue) and the data they use (orange). `plugin.py` receives the user's requests from the panel, calls the module that handles them and returns the results to the panel. It also selects the matching lines in the line layer. `external_table.py` uses the barcode matching function defined in `scans.py`, so both workflows follow the same rules.

| Module | Role |
|---|---|
| `plugin.py` | QGIS integration and coordination between the interface and the data functions |
| `dock_widget.py` | User interface |
| `scans.py` | Scan archive indexing and selection report |
| `external_table.py` | Excel reading, comparison with the layer, shapefile export |
| `settings.py` | Storage of user preferences through `QgsSettings` |

The archive is indexed once as a dictionary from barcode to file paths, so changing the selection does not require another folder search. The Excel file is read again at each selection or export, so saved edits are always taken into account.

The plugin contains no networking code. Preferences, including the paths of the scan folder and Excel file, are stored in the local QGIS profile.

## Verification

Version 0.4.0 was checked with a script that ran the plugin code on a small synthetic dataset: nine lines, five scan files and a six-row `.xlsx` table. The data included upper and lower case variants, extra spaces, leading zeros, empty and null barcodes, repeated barcodes and contradictory table rows. Two further lines tested barcodes stored in a decimal field. The interface was run without a display, using a simulated QGIS main window.

| QGIS | Qt | GDAL | Matching and export functions | Panel workflow |
|---|---|---|---|---|
| 3.40.0 | 5.15.13 | 3.9.3 | Completed | Completed |
| 3.44.16 | 5.15.13 | 3.13.3 | Completed | Completed |
| 4.4.0 | 6.11.1 | 3.13.3 | Completed | Completed |

The results followed the rules described above in all three versions.

These checks did not cover `.xls` or `.xlsm` files, large archives, QGIS 3.34 itself, or operating systems other than Windows. The script is not part of the repository, which has no automated test suite.

## Known limitations

- **File naming:** names with suffixes, such as `ABC123_p1.pdf`, are not matched to `ABC123`.
- **Large or remote archives:** indexing runs in the main QGIS process, so the interface may stop responding while a large or slow folder is read.
- **Content:** matching relies on file names only. The plugin does not open scans to check that they are readable or show the expected line.
- **Report export:** the on-screen scan report cannot be saved to a file.
- **Language:** the interface is available only in Italian.

## Possible developments

- Export of the scan report to CSV or Excel
- Configurable file naming rules
- A persistent catalogue for large archives
- An automated test suite and an English interface

## License

Copyright (C) 2026 Francesco Emanuele Maesano and Giuseppe Vico.

SismoLab3D Lines Manager is free software, distributed under the terms of the GNU General Public License, version 3. It is provided without any warranty. The full text is in the [LICENSE](LICENSE) file.

## Data availability

This software is distributed without seismic data, scanned documents or inventory tables. Users must have the right to use the data they process with it.

## Use of AI tools

AI coding assistants were used in developing this software. OpenAI Codex was used to write plugin code. Claude (Anthropic) was used for the corrections and QGIS 4 support introduced in version 0.4.0, for the checks described under [Verification](#verification), and to draft this report. The authors are responsible for the software and the content of this report.

## How to cite

> Maesano, F. E., & Vico, G. (2026). *SismoLab3D Lines Manager: a QGIS plugin for linking seismic line traces to scanned documents* (Version 0.4.0) [Computer software]. Zenodo. <https://doi.org/10.5281/zenodo.25338805>

## References

- QGIS Development Team. *QGIS Geographic Information System*. QGIS Association. <https://www.qgis.org>
- GDAL/OGR contributors. *GDAL/OGR Geospatial Data Abstraction software Library*. Open Source Geospatial Foundation. <https://gdal.org>
- Maesano, F. E., Vico, G., Maffucci, R., Buttinelli, M., Basili, R., & Vallone, R. (2026). *A prototype EPOS-compliant discovery service for Controlled Source Seismic data in Italy* (Technical report, Version 1.1). Zenodo. <https://doi.org/10.5281/zenodo.24565807>
