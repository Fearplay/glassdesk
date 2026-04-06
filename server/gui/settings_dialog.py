from PyQt6.QtWidgets import (
    QDialog, QVBoxLayout, QFormLayout, QSpinBox, QSlider,
    QComboBox, QDialogButtonBox, QLabel,
)
from PyQt6.QtCore import Qt

from server.capture.screen import ScreenCapture


class SettingsDialog(QDialog):
    def __init__(self, current: dict, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Settings")
        self.setMinimumWidth(320)

        layout = QVBoxLayout(self)
        form = QFormLayout()

        self._monitor = QComboBox()
        monitors = ScreenCapture.list_monitors()
        for i, m in enumerate(monitors):
            label = f"Monitor {i + 1}  ({m['width']}x{m['height']})"
            self._monitor.addItem(label, i + 1)
        cur_mon = current.get("monitor", 1)
        idx = max(0, min(cur_mon - 1, len(monitors) - 1))
        self._monitor.setCurrentIndex(idx)
        form.addRow("Monitor:", self._monitor)

        self._port = QSpinBox()
        self._port.setRange(1024, 65535)
        self._port.setValue(current.get("port", 8443))
        form.addRow("Port:", self._port)

        self._quality = QSlider(Qt.Orientation.Horizontal)
        self._quality.setRange(1, 100)
        self._quality.setValue(current.get("quality", 50))
        self._quality_label = QLabel(str(self._quality.value()))
        self._quality.valueChanged.connect(
            lambda v: self._quality_label.setText(str(v))
        )
        quality_row = QVBoxLayout()
        quality_row.addWidget(self._quality)
        quality_row.addWidget(self._quality_label)
        form.addRow("JPEG Quality:", quality_row)

        self._max_fps = QSpinBox()
        self._max_fps.setRange(1, 30)
        self._max_fps.setValue(current.get("max_fps", 15))
        form.addRow("Max FPS:", self._max_fps)

        self._input_mode = QComboBox()
        self._input_mode.addItems(["Full Control", "View Only"])
        if current.get("input_mode") == "view":
            self._input_mode.setCurrentIndex(1)
        form.addRow("Input Mode:", self._input_mode)

        self._max_clients = QSpinBox()
        self._max_clients.setRange(1, 5)
        self._max_clients.setValue(current.get("max_clients", 2))
        form.addRow("Max Clients:", self._max_clients)

        layout.addLayout(form)

        buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel
        )
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)

    def get_values(self) -> dict:
        return {
            "monitor": self._monitor.currentData() or 1,
            "port": self._port.value(),
            "quality": self._quality.value(),
            "max_fps": self._max_fps.value(),
            "input_mode": "view" if self._input_mode.currentIndex() == 1 else "full",
            "max_clients": self._max_clients.value(),
        }
