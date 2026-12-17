from pathlib import Path

from qgis.PyQt.QtCore import Qt
from qgis.PyQt.QtWidgets import QAction
from qgis.core import QgsMapLayerType, QgsProject, QgsVectorLayer

from .dock_widget import SismoLab3DLinesManagerDockWidget
from .external_table import (
    ExternalTableError,
    export_shapefile,
    match_layer,
    read_scanned_keys,
    read_structure,
)
from .scans import ScanIndexer, build_selection_report
from .settings import SettingsStore


class SismoLab3DLinesManagerPlugin:
    def __init__(self, iface):
        self.iface = iface
        self.action = None
        self.dock_widget = None
        self.settings = SettingsStore()
        self.scan_index = {}
        self.indexed_root_path = None
        self._selection_layer = None

    def initGui(self):
        self.action = QAction("SismoLab3D Lines Manager", self.iface.mainWindow())
        self.action.triggered.connect(self.run)
        self.iface.addPluginToMenu("&SismoLab3D Lines Manager", self.action)
        self.iface.addToolBarIcon(self.action)
        QgsProject.instance().layersAdded.connect(self._refresh_layers)
        QgsProject.instance().layersRemoved.connect(self._refresh_layers)

    def unload(self):
        project = QgsProject.instance()
        try:
            project.layersAdded.disconnect(self._refresh_layers)
            project.layersRemoved.disconnect(self._refresh_layers)
        except TypeError:
            pass

        self._disconnect_selection_layer()

        if self.dock_widget is not None:
            self.iface.removeDockWidget(self.dock_widget)
            self.dock_widget.deleteLater()
            self.dock_widget = None

        if self.action is not None:
            self.iface.removePluginMenu("&SismoLab3D Lines Manager", self.action)
            self.iface.removeToolBarIcon(self.action)
            self.action.deleteLater()
            self.action = None

    def run(self):
        if self.dock_widget is None:
            self.dock_widget = SismoLab3DLinesManagerDockWidget(self.iface.mainWindow())
            self.dock_widget.layerChanged.connect(self._on_layer_changed)
            self.dock_widget.barcodeFieldChanged.connect(self._on_barcode_field_changed)
            self.dock_widget.nameFieldChanged.connect(self._on_name_field_changed)
            self.dock_widget.rootPathChanged.connect(self._on_root_path_changed)
            self.dock_widget.refreshRequested.connect(self._refresh_all)
            self.dock_widget.tablePathChanged.connect(self._load_table)
            self.dock_widget.selectScannedRequested.connect(self._select_scanned)
            self.dock_widget.exportScannedRequested.connect(self._export_scanned)
            self.iface.addDockWidget(Qt.DockWidgetArea.RightDockWidgetArea, self.dock_widget)
            self._restore_settings()
            self._refresh_layers()

        self.dock_widget.show()
        self.dock_widget.raise_()
        self.refresh_report()

    def _restore_settings(self):
        self.dock_widget.set_root_path(self.settings.get_root_path())
        options = self.settings.get_table_options()
        self.dock_widget.true_value_edit.setText(options["true_value"])
        table_path = self.settings.get_table_path()
        if table_path:
            self._load_table(table_path)

    def _refresh_layers(self, *args):
        if self.dock_widget is None:
            return

        layers = self._vector_layers()
        selected_layer_id = self.settings.get_layer_id()
        current_id = self.dock_widget.selected_layer_id()
        if current_id:
            selected_layer_id = current_id

        self.dock_widget.set_layers(layers, selected_layer_id)

        active_layer = self._get_layer_by_id(self.dock_widget.selected_layer_id())
        if active_layer is None and layers:
            active_layer = layers[0]
            self.dock_widget.set_layers(layers, active_layer.id())
            self.settings.set_layer_id(active_layer.id())

        self._update_field_choices(active_layer)
        self._connect_selection_layer(active_layer)

    def _vector_layers(self):
        layers = []
        for layer in QgsProject.instance().mapLayers().values():
            if isinstance(layer, QgsVectorLayer) and layer.type() == QgsMapLayerType.VectorLayer:
                layers.append(layer)
        layers.sort(key=lambda item: item.name().casefold())
        return layers

    def _get_layer_by_id(self, layer_id):
        if not layer_id:
            return None
        layer = QgsProject.instance().mapLayer(layer_id)
        if isinstance(layer, QgsVectorLayer):
            return layer
        return None

    def _update_field_choices(self, layer):
        if self.dock_widget is None:
            return

        field_names = layer.fields().names() if layer is not None else []
        self.dock_widget.set_field_choices(
            field_names,
            self.settings.get_barcode_field(),
            self.settings.get_name_field(),
        )
        self.settings.set_barcode_field(self.dock_widget.barcode_field_combo.currentData() or "")
        self.settings.set_name_field(self.dock_widget.name_field_combo.currentData() or "")

    def _connect_selection_layer(self, layer):
        if layer == self._selection_layer:
            return

        self._disconnect_selection_layer()
        self._selection_layer = layer
        if self._selection_layer is not None:
            self._selection_layer.selectionChanged.connect(self._on_selection_changed)

    def _disconnect_selection_layer(self):
        if self._selection_layer is None:
            return
        try:
            self._selection_layer.selectionChanged.disconnect(self._on_selection_changed)
        except TypeError:
            pass
        self._selection_layer = None

    def _on_layer_changed(self, layer_id):
        self.settings.set_layer_id(layer_id)
        layer = self._get_layer_by_id(layer_id)
        self._update_field_choices(layer)
        self._connect_selection_layer(layer)
        self.refresh_report()

    def _on_barcode_field_changed(self, field_name):
        self.settings.set_barcode_field(field_name)
        self.refresh_report()

    def _on_name_field_changed(self, field_name):
        self.settings.set_name_field(field_name)
        self.refresh_report()

    def _on_root_path_changed(self, root_path):
        self.settings.set_root_path(root_path)
        self._rebuild_scan_index()
        self.refresh_report()

    def _on_selection_changed(self, *args):
        self.refresh_report()

    def _rebuild_scan_index(self):
        root_path = self.settings.get_root_path()
        self.scan_index = ScanIndexer(root_path).build()
        self.indexed_root_path = root_path

    def _refresh_all(self):
        self._rebuild_scan_index()
        self.refresh_report()

    def _load_table(self, path):
        try:
            structure = read_structure(path)
        except ExternalTableError as exc:
            self.dock_widget.set_table_status(str(exc))
            return
        self.settings.set_table_path(path)
        self.dock_widget.set_table(path, structure, self.settings.get_table_options())
        self.dock_widget.set_table_status("Tabella caricata. Scegli i campi da confrontare.")

    def _match_table(self):
        """Rilegge il file e lo confronta con il layer, cosi i dati sono sempre aggiornati."""
        layer = self._get_layer_by_id(self.dock_widget.selected_layer_id())
        if layer is None:
            raise ExternalTableError("Seleziona un layer vettoriale.")
        path = self.dock_widget.table_path_edit.text()
        if not path:
            raise ExternalTableError("Carica una tabella Excel.")
        options = self.dock_widget.table_options()
        barcode_field = self.settings.get_barcode_field()
        if not barcode_field:
            raise ExternalTableError("Seleziona il campo barcode del layer.")
        if not options["table_key"] or not options["scanned_field"]:
            raise ExternalTableError("Scegli la colonna barcode e il campo scansione della tabella.")

        self.settings.set_table_options(options)
        keys = read_scanned_keys(
            path, options["sheet"], options["table_key"], options["scanned_field"], options["true_value"]
        )
        feature_ids, missing, extra = match_layer(layer, barcode_field, keys.ok)
        return layer, keys, feature_ids, missing, extra

    def _select_scanned(self):
        try:
            layer, keys, feature_ids, missing, extra = self._match_table()
        except ExternalTableError as exc:
            self.dock_widget.set_table_status(str(exc))
            return

        layer.selectByIds(feature_ids)
        not_found = sorted(missing + keys.empty_rows)
        message = (
            f"Righe scansionate: {keys.ok_rows} su {keys.rows} | "
            f"Linee selezionate: {len(feature_ids)} | Righe scansionate non trovate nel layer: {len(not_found)}"
        )
        if extra:
            message += f" | Linee in piu per barcode ripetuti nel layer: {extra}"
        if keys.conflicts:
            message += f" | Barcode con righe sia scansionate sia no (considerati scansionati): {keys.conflicts}"
        tooltip = ""
        if not_found:
            rows = ", ".join(str(row) for row in not_found[:30])
            message += f"\nControlla il barcode nelle righe Excel: {rows}"
            if len(not_found) > 30:
                message += "..."
                tooltip = "Righe Excel non trovate: " + ", ".join(str(row) for row in not_found)
        self.dock_widget.set_table_status(message, tooltip)

    def _export_scanned(self):
        try:
            layer, _, feature_ids, _, _ = self._match_table()
            selected = set(layer.selectedFeatureIds())
            if not selected:
                raise ExternalTableError("Nessuna linea selezionata nel layer.")
            to_export = selected.intersection(feature_ids)
            if not to_export:
                raise ExternalTableError("Nessuna delle linee selezionate risulta scansionata nella tabella.")

            table_folder = Path(self.dock_widget.table_path_edit.text()).parent
            path = self.dock_widget.ask_export_path(str(table_folder / "linee_scansionate.shp"))
            if not path:
                return
            if not path.casefold().endswith(".shp"):
                path += ".shp"
            export_shapefile(layer, to_export, path)
        except ExternalTableError as exc:
            self.dock_widget.set_table_status(str(exc))
            return

        message = f"Esportate {len(to_export)} linee in {path}"
        skipped = len(selected) - len(to_export)
        if skipped:
            message += f" ({skipped} selezionate ma non scansionate, escluse)"
        self.dock_widget.set_table_status(message)

    def refresh_report(self):
        if self.dock_widget is None:
            return

        layer = self._get_layer_by_id(self.dock_widget.selected_layer_id())
        barcode_field = self.settings.get_barcode_field()
        name_field = self.settings.get_name_field()
        root_path = self.settings.get_root_path()

        if layer is None:
            self.dock_widget.clear_report("Seleziona un layer vettoriale.")
            return

        if not barcode_field:
            self.dock_widget.clear_report("Seleziona il campo barcode.")
            return

        if not root_path:
            self.dock_widget.clear_report("Seleziona la cartella root delle scansioni.")
            return
        if not Path(root_path).is_dir():
            self.dock_widget.clear_report("La cartella root selezionata non esiste o non e valida.")
            return

        if root_path != self.indexed_root_path:
            self._rebuild_scan_index()

        rows, summary = build_selection_report(layer, barcode_field, name_field, self.scan_index)
        if summary["selected"] == 0:
            self.dock_widget.clear_report("Nessuna feature selezionata nel layer corrente.")
            return

        self.dock_widget.populate_report(rows, summary)
