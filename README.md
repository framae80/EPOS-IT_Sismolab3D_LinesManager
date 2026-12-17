# SismoLab3D Lines Manager

A QGIS plugin that links seismic line traces to their scanned documents, using the barcode of each line as the key.

- **Find scans on disk:** select lines on the map, see which ones have a scan in a local folder, and open the files.
- **Use an Excel inventory:** select the lines that a table marks as scanned, and export them as a shapefile.

The plugin does not modify the line layer's data, the scan archive or the Excel table. The interface is in Italian.

**Version:** 0.4.0 (experimental) | **License:** [GPL v3](LICENSE) | **Full documentation:** [technical report](REPORT.md)

![Diagram of the plugin files and the data they read and write](figures/architecture.svg)

## Requirements

- QGIS 3.34 or later, including QGIS 4. Version 0.4.0 was checked on Windows with QGIS 3.40, 3.44 and 4.4.
- A vector layer of line traces with a barcode field.
- Scans named after the barcode, for example `ABC123.pdf`. Recognised formats are PDF, TIFF and JPEG.
- Optionally, an Excel table with a barcode column and a column that marks the scanned lines.

No additional Python packages are needed.

## Installation

1. Download this repository (**Code > Download ZIP**) and extract it.
2. Copy the `SismoLab3DLinesManager` folder into the plugin folder of your QGIS profile. On Windows, the default is:

   ```text
   %APPDATA%\QGIS\QGIS3\profiles\default\python\plugins\
   ```

   For QGIS 4, replace `QGIS3` with `QGIS4`.
3. Restart QGIS and enable **SismoLab3D Lines Manager** in **Plugins > Manage and Install Plugins**. You may need to enable **Show also experimental plugins** in the settings.

## Quick start

**Find scans on disk**

1. Open the panel and choose the line layer (`Layer tracce`) and its barcode field (`Campo barcode`).
2. Choose the scan folder (`Root scansioni`). Subfolders are included.
3. Select lines on the map. The panel lists the result for each line, with an `Apri` (open) button for each file found.

Press `Aggiorna` (refresh) after adding or removing scans.

**Use an Excel inventory**

1. Under `Tabella esterna` (external table), press `Carica...` (load) and choose the file.
2. Choose the sheet, the barcode column, the column that marks scanned lines and the value that means "scanned" (`ok` by default).
3. Press `Seleziona scansionate` (select scanned) to select the matching lines.
4. Press `Esporta shapefile...` (export shapefile) to save the selected lines that are marked as scanned.

Matching ignores letter case and surrounding spaces, but leading zeros count: `00123` and `123` are different. See the [report](REPORT.md#matching-rules) for the full rules and the [known limitations](REPORT.md#known-limitations).

## Development

| Path | Content |
|---|---|
| `SismoLab3DLinesManager/` | The plugin; `plugin.py` is the main module |
| `REPORT.md`, `figures/` | Technical report and its figure |
| `sync_to_qgis_profile.ps1` | Replaces the plugin in the default QGIS 3 profile on Windows with the version in this folder |

The role of each module is described in the [software design](REPORT.md#software-design) section of the report. There is no automated test suite yet.

## Authors and citation

Francesco Emanuele Maesano ([ORCID](https://orcid.org/0000-0002-5652-1548)) and Giuseppe Vico ([ORCID](https://orcid.org/0000-0002-2040-0154)), Istituto Nazionale di Geofisica e Vulcanologia, Roma.

To cite the plugin, use the DOI [10.5281/zenodo.25338805](https://doi.org/10.5281/zenodo.25338805); the full reference is under [How to cite](REPORT.md#how-to-cite). The use of AI tools in its development is described in the [report](REPORT.md#use-of-ai-tools).

## License

Copyright (C) 2026 Francesco Emanuele Maesano and Giuseppe Vico. Distributed under the [GNU General Public License v3.0](LICENSE), without any warranty.
