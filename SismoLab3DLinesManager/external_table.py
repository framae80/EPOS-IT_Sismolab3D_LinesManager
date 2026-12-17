from contextlib import contextmanager
from dataclasses import dataclass, field
from pathlib import Path

from osgeo import gdal
from qgis.core import (
    QgsCoordinateTransformContext,
    QgsFeatureRequest,
    QgsVectorFileWriter,
)

from .scans import normalize_barcode


# Prima riga sempre trattata come intestazione: senza FORCE, GDAL non la
# riconosce quando tutte le colonne sono testuali e genera Field1, Field2...
_GDAL_OPTIONS = {
    "OGR_XLSX_HEADERS": "FORCE",
    "OGR_XLS_HEADERS": "FORCE",
}


class ExternalTableError(Exception):
    """Errore con un messaggio mostrabile all'utente."""


@dataclass
class TableKeys:
    ok: dict = field(default_factory=dict)  # barcode normalizzato -> [righe Excel]
    rows: int = 0
    ok_rows: int = 0
    empty_rows: list = field(default_factory=list)  # righe ok senza barcode
    conflicts: int = 0  # chiavi ripetute, con righe sia ok sia non ok


@contextmanager
def _open_workbook(path):
    if not Path(path).is_file():
        raise ExternalTableError(f"Il file non esiste: {path}")

    previous = {key: gdal.GetThreadLocalConfigOption(key) for key in _GDAL_OPTIONS}
    for key, value in _GDAL_OPTIONS.items():
        gdal.SetThreadLocalConfigOption(key, value)
    dataset = None
    try:
        try:
            dataset = gdal.OpenEx(str(path), gdal.OF_VECTOR, allowed_drivers=["XLSX", "XLS"])
        except RuntimeError as exc:
            raise ExternalTableError(f"Impossibile leggere il file Excel: {exc}") from exc
        if dataset is None:
            raise ExternalTableError("Impossibile leggere il file Excel.")
        yield dataset
    finally:
        dataset = None
        for key, value in previous.items():
            gdal.SetThreadLocalConfigOption(key, value)


def read_structure(path):
    """Restituisce {nome foglio: [nomi colonne]} nell'ordine del file."""
    with _open_workbook(path) as dataset:
        structure = {}
        for index in range(dataset.GetLayerCount()):
            sheet = dataset.GetLayerByIndex(index)
            definition = sheet.GetLayerDefn()
            structure[sheet.GetName()] = [
                definition.GetFieldDefn(i).GetName() for i in range(definition.GetFieldCount())
            ]
        return structure


def read_scanned_keys(path, sheet_name, key_field, scanned_field, true_value):
    expected = normalize_barcode(true_value)
    if not expected:
        raise ExternalTableError("Indica il valore che identifica una linea scansionata.")

    with _open_workbook(path) as dataset:
        sheet = dataset.GetLayerByName(sheet_name)
        if sheet is None:
            raise ExternalTableError(f"Foglio non trovato nel file: {sheet_name}")
        definition = sheet.GetLayerDefn()
        key_index = definition.GetFieldIndex(key_field)
        scanned_index = definition.GetFieldIndex(scanned_field)
        if key_index < 0 or scanned_index < 0:
            raise ExternalTableError("Le colonne scelte non sono piu presenti nel file: ricaricalo.")

        result = TableKeys()
        not_ok = set()
        sheet.ResetReading()
        row = sheet.GetNextFeature()
        while row is not None:
            result.rows += 1
            is_ok = normalize_barcode(row.GetField(scanned_index)) == expected
            result.ok_rows += is_ok
            key = normalize_barcode(row.GetField(key_index))
            if is_ok and key:
                result.ok.setdefault(key, []).append(row.GetFID())
            elif is_ok:
                result.empty_rows.append(row.GetFID())
            else:
                not_ok.add(key)
            row = sheet.GetNextFeature()

        result.conflicts = len(not_ok.intersection(result.ok))
        return result


def match_layer(layer, key_field, keys):
    """Confronta tutte le feature del layer con le chiavi ok.

    Restituisce (id delle feature corrispondenti, righe Excel ok assenti dal
    layer, numero di feature in piu dovute a barcode ripetuti nel layer).
    """
    field_index = layer.fields().lookupField(key_field)
    if field_index < 0:
        raise ExternalTableError("Il campo chiave scelto non esiste nel layer.")

    request = QgsFeatureRequest()
    request.setFlags(QgsFeatureRequest.NoGeometry)
    request.setSubsetOfAttributes([field_index])

    feature_ids = []
    found = set()
    for feature in layer.getFeatures(request):
        key = normalize_barcode(feature[field_index])
        if key in keys:
            feature_ids.append(feature.id())
            found.add(key)
    missing = sorted(row for key, rows in keys.items() if key not in found for row in rows)
    return feature_ids, missing, len(feature_ids) - len(found)


def export_shapefile(layer, feature_ids, output_path):
    target = Path(output_path)
    source = layer.source().split("|")[0]
    if source and Path(source).suffix.casefold() == ".shp" and _same_path(source, target):
        raise ExternalTableError("Non puoi sovrascrivere lo shapefile di origine.")

    # Su Windows un file aperto non si puo rinominare. Va verificato prima di
    # scrivere, altrimenti GDAL elimina .shx e .prj e poi fallisce sul .shp.
    for existing in (target, target.with_suffix(".dbf")):
        try:
            if existing.exists():
                existing.rename(existing)
        except OSError as exc:
            raise ExternalTableError(
                f"Il file {existing.name} e in uso: rimuovi il layer dal progetto o scegli un altro nome."
            ) from exc

    subset = layer.materialize(QgsFeatureRequest().setFilterFids(list(feature_ids)))

    options = QgsVectorFileWriter.SaveVectorOptions()
    options.driverName = "ESRI Shapefile"
    options.fileEncoding = "UTF-8"
    options.layerName = target.stem
    error, message, *_ = QgsVectorFileWriter.writeAsVectorFormatV3(
        subset, str(target), QgsCoordinateTransformContext(), options
    )
    if error != QgsVectorFileWriter.NoError:
        raise ExternalTableError(f"Esportazione non riuscita: {message}")


def _same_path(first, second):
    try:
        return Path(first).resolve() == Path(second).resolve()
    except OSError:
        return False
