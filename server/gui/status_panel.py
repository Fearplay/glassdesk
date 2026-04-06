from PyQt6.QtWidgets import QWidget, QVBoxLayout, QLabel, QFrame
from PyQt6.QtCore import Qt


class StatusPanel(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setMinimumWidth(200)

        layout = QVBoxLayout(self)
        layout.setAlignment(Qt.AlignmentFlag.AlignTop)
        layout.setSpacing(12)

        title = QLabel("Server Status")
        title.setStyleSheet("font-size: 15px; font-weight: bold; color: #e0e0e8;")
        layout.addWidget(title)

        sep = QFrame()
        sep.setFrameShape(QFrame.Shape.HLine)
        sep.setStyleSheet("color: #2a2a3a;")
        layout.addWidget(sep)

        self._address_label = self._make_row(layout, "Address:", "Not started")
        self._clients_label = self._make_row(layout, "Clients:", "0")
        self._fps_label = self._make_row(layout, "FPS:", "0.0")
        self._bandwidth_label = self._make_row(layout, "Bandwidth:", "0 KB/s")

        layout.addStretch()

    @staticmethod
    def _make_row(layout: QVBoxLayout, title: str, default: str) -> QLabel:
        lbl_title = QLabel(title)
        lbl_title.setStyleSheet("color: #8888a0; font-size: 12px;")
        layout.addWidget(lbl_title)

        lbl_val = QLabel(default)
        lbl_val.setStyleSheet("color: #e0e0e8; font-size: 14px; font-weight: bold; margin-bottom: 4px;")
        layout.addWidget(lbl_val)
        return lbl_val

    def set_address(self, addr: str) -> None:
        self._address_label.setText(addr)

    def set_clients(self, count: int) -> None:
        self._clients_label.setText(str(count))

    def set_fps(self, fps: float) -> None:
        self._fps_label.setText(f"{fps:.1f}")

    def set_bandwidth(self, bytes_per_sec: float) -> None:
        if bytes_per_sec < 1024:
            self._bandwidth_label.setText(f"{bytes_per_sec:.0f} B/s")
        elif bytes_per_sec < 1024 * 1024:
            self._bandwidth_label.setText(f"{bytes_per_sec / 1024:.1f} KB/s")
        else:
            self._bandwidth_label.setText(f"{bytes_per_sec / 1024 / 1024:.2f} MB/s")
