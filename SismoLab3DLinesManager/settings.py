from qgis.core import QgsSettings


class SettingsStore:
    PREFIX = "SismoLab3DLinesManager/"

    KEY_LAYER_ID = PREFIX + "layer_id"
    KEY_BARCODE_FIELD = PREFIX + "barcode_field"
    KEY_NAME_FIELD = PREFIX + "name_field"
    KEY_ROOT_PATH = PREFIX + "root_path"
    KEY_TABLE_PATH = PREFIX + "table_path"
    TABLE_OPTIONS_PREFIX = PREFIX + "table_options/"
    TABLE_OPTIONS_DEFAULTS = {
        "sheet": "",
        "table_key": "",
        "scanned_field": "",
        "true_value": "ok",
    }

    def __init__(self):
        self._settings = QgsSettings()

    def get_layer_id(self):
        return self._settings.value(self.KEY_LAYER_ID, "", type=str)

    def set_layer_id(self, value):
        self._settings.setValue(self.KEY_LAYER_ID, value or "")

    def get_barcode_field(self):
        return self._settings.value(self.KEY_BARCODE_FIELD, "", type=str)

    def set_barcode_field(self, value):
        self._settings.setValue(self.KEY_BARCODE_FIELD, value or "")

    def get_name_field(self):
        return self._settings.value(self.KEY_NAME_FIELD, "", type=str)

    def set_name_field(self, value):
        self._settings.setValue(self.KEY_NAME_FIELD, value or "")

    def get_root_path(self):
        return self._settings.value(self.KEY_ROOT_PATH, "", type=str)

    def set_root_path(self, value):
        self._settings.setValue(self.KEY_ROOT_PATH, value or "")

    def get_table_path(self):
        return self._settings.value(self.KEY_TABLE_PATH, "", type=str)

    def set_table_path(self, value):
        self._settings.setValue(self.KEY_TABLE_PATH, value or "")

    def get_table_options(self):
        return {
            name: self._settings.value(self.TABLE_OPTIONS_PREFIX + name, default, type=str)
            for name, default in self.TABLE_OPTIONS_DEFAULTS.items()
        }

    def set_table_options(self, options):
        for name in self.TABLE_OPTIONS_DEFAULTS:
            self._settings.setValue(self.TABLE_OPTIONS_PREFIX + name, options.get(name) or "")
