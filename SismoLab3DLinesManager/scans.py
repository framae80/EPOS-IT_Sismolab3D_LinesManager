from dataclasses import dataclass
from pathlib import Path

from qgis.core import NULL


ALLOWED_EXTENSIONS = {".pdf", ".tif", ".tiff", ".jpg", ".jpeg"}


def display_text(value):
    """Testo di un attributo: NULL diventa vuoto e 123.0 diventa "123"."""
    if value is None or value == NULL:
        return ""
    if isinstance(value, float) and value.is_integer():
        value = int(value)
    return str(value).strip()


def normalize_barcode(value):
    """Rende confrontabili testo e numeri: 123, 123.0 e " 123 " coincidono."""
    return display_text(value).casefold()


@dataclass
class ReportRow:
    feature_id: int
    line_name: str
    barcode: str
    status: str
    files: list


class ScanIndexer:
    def __init__(self, root_path):
        self.root_path = Path(root_path) if root_path else None
        self.index = {}

    def build(self):
        self.index = {}
        if not self.root_path or not self.root_path.exists() or not self.root_path.is_dir():
            return self.index

        for path in self.root_path.rglob("*"):
            if not path.is_file():
                continue
            if path.suffix.casefold() not in ALLOWED_EXTENSIONS:
                continue
            barcode = normalize_barcode(path.stem)
            if not barcode:
                continue
            self.index.setdefault(barcode, []).append(path)

        for matches in self.index.values():
            matches.sort(key=lambda item: str(item).casefold())
        return self.index


def build_selection_report(layer, barcode_field, name_field, scan_index):
    rows = []
    summary = {
        "selected": 0,
        "scanned": 0,
        "missing": 0,
        "missing_barcode": 0,
        "duplicates": 0,
    }

    if layer is None or not barcode_field:
        return rows, summary

    features = list(layer.selectedFeatures())
    summary["selected"] = len(features)

    for feature in features:
        barcode_raw = feature[barcode_field] if barcode_field in feature.fields().names() else None
        barcode_display = display_text(barcode_raw)
        barcode_key = normalize_barcode(barcode_raw)

        if name_field and name_field in feature.fields().names():
            line_name = display_text(feature[name_field])
        else:
            line_name = ""

        if not barcode_key:
            rows.append(
                ReportRow(
                    feature_id=feature.id(),
                    line_name=line_name,
                    barcode=barcode_display,
                    status="Barcode mancante",
                    files=[],
                )
            )
            summary["missing_barcode"] += 1
            continue

        files = scan_index.get(barcode_key, [])
        if not files:
            rows.append(
                ReportRow(
                    feature_id=feature.id(),
                    line_name=line_name,
                    barcode=barcode_display,
                    status="Non trovata",
                    files=[],
                )
            )
            summary["missing"] += 1
            continue

        status = "Scansionata"
        if len(files) > 1:
            status = "Scansionata (multipla)"
            summary["duplicates"] += 1
        summary["scanned"] += 1
        rows.append(
            ReportRow(
                feature_id=feature.id(),
                line_name=line_name,
                barcode=barcode_display,
                status=status,
                files=files,
            )
        )

    return rows, summary
