from pathlib import Path

from qgis.PyQt.QtCore import Qt, pyqtSignal, QUrl
from qgis.PyQt.QtGui import QDesktopServices
from qgis.PyQt.QtWidgets import (
    QComboBox,
    QDockWidget,
    QFileDialog,
    QFormLayout,
    QGroupBox,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMessageBox,
    QPushButton,
    QSizePolicy,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)


class SismoLab3DLinesManagerDockWidget(QDockWidget):
    layerChanged = pyqtSignal(str)
    barcodeFieldChanged = pyqtSignal(str)
    nameFieldChanged = pyqtSignal(str)
    rootPathChanged = pyqtSignal(str)
    refreshRequested = pyqtSignal()
    tablePathChanged = pyqtSignal(str)
    selectScannedRequested = pyqtSignal()
    exportScannedRequested = pyqtSignal()

    def __init__(self, parent=None):
        super().__init__("SismoLab3D Lines Manager", parent)
        self.setObjectName("SismoLab3DLinesManagerDockWidget")

        container = QWidget(self)
        self.setWidget(container)

        layout = QVBoxLayout(container)
        layout.setContentsMargins(8, 8, 8, 8)
        layout.setSpacing(8)

        self.layer_combo = QComboBox()
        self.barcode_field_combo = QComboBox()
        self.name_field_combo = QComboBox()

        self.root_path_edit = QLineEdit()
        self.root_path_edit.setPlaceholderText("Cartella root scansioni")
        browse_button = QPushButton("Sfoglia")
        refresh_button = QPushButton("Aggiorna")

        layout.addWidget(QLabel("Layer tracce"))
        layout.addWidget(self.layer_combo)
        layout.addWidget(QLabel("Campo barcode"))
        layout.addWidget(self.barcode_field_combo)
        layout.addWidget(QLabel("Campo nome linea"))
        layout.addWidget(self.name_field_combo)
        layout.addWidget(QLabel("Root scansioni"))

        root_row = QHBoxLayout()
        root_row.addWidget(self.root_path_edit, 1)
        root_row.addWidget(browse_button)
        layout.addLayout(root_row)

        actions_row = QHBoxLayout()
        actions_row.addStretch(1)
        actions_row.addWidget(refresh_button)
        layout.addLayout(actions_row)

        self.status_label = QLabel("Configura layer, campi e cartella per iniziare.")
        self.status_label.setWordWrap(True)
        layout.addWidget(self.status_label)

        self.table = QTableWidget(0, 4)
        self.table.setHorizontalHeaderLabels(["Nome linea", "Barcode", "Stato", "File"])
        self.table.horizontalHeader().setStretchLastSection(True)
        self.table.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        self.table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self.table.verticalHeader().setVisible(False)
        layout.addWidget(self.table, 1)
        layout.addWidget(self._build_table_group())

        self.layer_combo.currentIndexChanged.connect(self._emit_layer_changed)
        self.barcode_field_combo.currentIndexChanged.connect(self._emit_barcode_field_changed)
        self.name_field_combo.currentIndexChanged.connect(self._emit_name_field_changed)
        self.root_path_edit.editingFinished.connect(self._emit_root_path_changed)
        browse_button.clicked.connect(self._browse_root_path)
        refresh_button.clicked.connect(self.refreshRequested)

    def _build_table_group(self):
        self._table_structure = {}

        self.table_path_edit = QLineEdit()
        self.table_path_edit.setReadOnly(True)
        self.table_path_edit.setPlaceholderText("File Excel (.xlsx, .xls)")
        browse_button = QPushButton("Carica...")
        path_row = QHBoxLayout()
        path_row.addWidget(self.table_path_edit, 1)
        path_row.addWidget(browse_button)

        self.sheet_combo = QComboBox()
        self.table_key_combo = QComboBox()
        self.scanned_field_combo = QComboBox()
        self.true_value_edit = QLineEdit("ok")

        select_button = QPushButton("Seleziona scansionate")
        select_button.setToolTip("Seleziona nel layer tutte le linee scansionate secondo la tabella.")
        export_button = QPushButton("Esporta shapefile...")
        export_button.setToolTip(
            "Esporta le linee attualmente selezionate nel layer che risultano scansionate nella tabella."
        )
        buttons_row = QHBoxLayout()
        buttons_row.addWidget(select_button)
        buttons_row.addWidget(export_button)

        self.table_status_label = QLabel("Carica una tabella Excel.")
        self.table_status_label.setWordWrap(True)

        group = QGroupBox("Tabella esterna")
        form = QFormLayout(group)
        form.addRow("File", path_row)
        form.addRow("Foglio", self.sheet_combo)
        form.addRow("Barcode nella tabella", self.table_key_combo)
        form.addRow("Campo scansione", self.scanned_field_combo)
        form.addRow("Valore scansionata", self.true_value_edit)
        form.addRow(buttons_row)
        form.addRow(self.table_status_label)

        browse_button.clicked.connect(self._browse_table)
        self.sheet_combo.currentIndexChanged.connect(lambda index: self._update_table_columns())
        select_button.clicked.connect(lambda checked=False: self.selectScannedRequested.emit())
        export_button.clicked.connect(lambda checked=False: self.exportScannedRequested.emit())
        return group

    def set_table(self, path, structure, options):
        self._table_structure = structure
        self.table_path_edit.setText(path)
        self.table_path_edit.setToolTip(path)
        self._set_combo_items(self.sheet_combo, list(structure), options["sheet"], include_empty=False)
        self._update_table_columns(options["table_key"], options["scanned_field"])

    def table_options(self):
        return {
            "sheet": self.sheet_combo.currentData() or "",
            "table_key": self.table_key_combo.currentData() or "",
            "scanned_field": self.scanned_field_combo.currentData() or "",
            "true_value": self.true_value_edit.text().strip(),
        }

    def set_table_status(self, message, tooltip=""):
        self.table_status_label.setText(message)
        self.table_status_label.setToolTip(tooltip)

    def ask_export_path(self, suggested_path):
        path, _ = QFileDialog.getSaveFileName(
            self, "Esporta linee scansionate", suggested_path, "ESRI Shapefile (*.shp)"
        )
        return path

    def _update_table_columns(self, table_key="", scanned_field=""):
        columns = self._table_structure.get(self.sheet_combo.currentData(), [])
        # La chiave e sempre il barcode: proposta la colonna omonima, se esiste.
        if "barcode" in [name.strip().casefold() for name in columns]:
            table_key = next(name for name in columns if name.strip().casefold() == "barcode")
        self._set_combo_items(self.table_key_combo, columns, table_key, include_empty=False)
        # Nessuna scelta implicita: la prima colonna e quasi sempre la chiave.
        self._set_combo_items(self.scanned_field_combo, columns, scanned_field, include_empty=True)

    def _browse_table(self):
        path, _ = QFileDialog.getOpenFileName(
            self, "Carica tabella Excel", self.table_path_edit.text(), "Excel (*.xlsx *.xlsm *.xls)"
        )
        if path:
            self.tablePathChanged.emit(path)

    def set_layers(self, layers, selected_layer_id=""):
        current_signal = self.layer_combo.blockSignals(True)
        self.layer_combo.clear()
        self.layer_combo.addItem("Seleziona un layer...", "")
        target_index = 0

        for layer in layers:
            self.layer_combo.addItem(layer.name(), layer.id())
            if layer.id() == selected_layer_id:
                target_index = self.layer_combo.count() - 1

        self.layer_combo.setCurrentIndex(target_index)
        self.layer_combo.blockSignals(current_signal)

    def selected_layer_id(self):
        return self.layer_combo.currentData() or ""

    def set_field_choices(self, field_names, barcode_field="", name_field=""):
        self._set_combo_items(self.barcode_field_combo, field_names, barcode_field, include_empty=False)
        self._set_combo_items(self.name_field_combo, [""] + field_names, name_field, include_empty=True)

    def set_root_path(self, root_path):
        self.root_path_edit.setText(root_path or "")

    def root_path(self):
        return self.root_path_edit.text().strip()

    def set_status_message(self, message):
        self.status_label.setText(message)

    def populate_report(self, rows, summary):
        self.table.setRowCount(len(rows))
        for row_index, row in enumerate(rows):
            self.table.setItem(row_index, 0, QTableWidgetItem(row.line_name))
            self.table.setItem(row_index, 1, QTableWidgetItem(row.barcode))
            self.table.setItem(row_index, 2, QTableWidgetItem(row.status))
            self.table.setCellWidget(row_index, 3, self._build_files_cell(row.files))

        self.table.resizeColumnsToContents()
        self.set_status_message(
            "Selezionate: {selected} | Scansionate: {scanned} | Non trovate: {missing} | "
            "Barcode mancanti: {missing_barcode} | Multiple: {duplicates}".format(**summary)
        )

    def clear_report(self, message):
        self.table.setRowCount(0)
        self.set_status_message(message)

    def _set_combo_items(self, combo, items, selected_value, include_empty):
        signal_state = combo.blockSignals(True)
        combo.clear()
        if include_empty:
            combo.addItem("(Nessuno)", "")

        target_index = 0
        for item in items:
            if include_empty and item == "":
                continue
            combo.addItem(item, item)
            if item == selected_value:
                target_index = combo.count() - 1
        combo.setCurrentIndex(target_index)
        combo.blockSignals(signal_state)

    def _build_files_cell(self, files):
        container = QWidget()
        layout = QHBoxLayout(container)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(4)
        layout.addStretch(1)

        if not files:
            label = QLabel("-")
            label.setAlignment(Qt.AlignmentFlag.AlignCenter)
            layout.addWidget(label)
            return container

        for path in files:
            button = QPushButton("Apri")
            button.setSizePolicy(QSizePolicy.Policy.Fixed, QSizePolicy.Policy.Fixed)
            button.setToolTip(str(path))
            button.clicked.connect(lambda checked=False, path_str=str(path): self._open_file(path_str))
            layout.addWidget(button)

        return container

    def _browse_root_path(self):
        path = QFileDialog.getExistingDirectory(self, "Seleziona cartella root scansioni", self.root_path())
        if not path:
            return
        self.root_path_edit.setText(path)
        self._emit_root_path_changed()

    def _emit_layer_changed(self):
        self.layerChanged.emit(self.selected_layer_id())

    def _emit_root_path_changed(self):
        self.rootPathChanged.emit(self.root_path())

    def _emit_barcode_field_changed(self):
        self.barcodeFieldChanged.emit(self.barcode_field_combo.currentData() or "")

    def _emit_name_field_changed(self):
        self.nameFieldChanged.emit(self.name_field_combo.currentData() or "")

    def _open_file(self, path_str):
        path = Path(path_str)
        if not path.exists():
            QMessageBox.warning(self, "File non disponibile", f"Il file non esiste piu:\n{path}")
            return
        QDesktopServices.openUrl(QUrl.fromLocalFile(str(path)))
